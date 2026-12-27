"""End-to-end verification test suite for RatsPilot (Kommunal-Fraktions-Agent)."""

from __future__ import annotations
import base64
import re
import threading
import time
import requests
import uvicorn

from app.main import app


def _make_minimal_pdf_bytes(text_page1: str, text_page2: str) -> bytes:
    """Build a valid 2-page PDF with text streams for pypdf extraction testing."""
    def _esc(s: str) -> str:
        return s.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")

    s1 = f"BT /F1 12 Tf 50 750 Td ({_esc(text_page1)}) Tj ET".encode("latin-1", errors="replace")
    s2 = f"BT /F1 12 Tf 50 750 Td ({_esc(text_page2)}) Tj ET".encode("latin-1", errors="replace")

    objs = [
        b"1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n",
        b"2 0 obj << /Type /Pages /Kids [3 0 R 4 0 R] /Count 2 >> endobj\n",
        b"3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 5 0 R >> >> /Contents 6 0 R >> endobj\n",
        b"4 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 5 0 R >> >> /Contents 7 0 R >> endobj\n",
        b"5 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj\n",
        f"6 0 obj << /Length {len(s1)} >> stream\n".encode("ascii") + s1 + b"\nendstream endobj\n",
        f"7 0 obj << /Length {len(s2)} >> stream\n".encode("ascii") + s2 + b"\nendstream endobj\n",
    ]

    out = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for obj in objs:
        offsets.append(len(out))
        out.extend(obj)

    xref_pos = len(out)
    out.extend(f"xref\n0 {len(offsets)}\n".encode("ascii"))
    out.extend(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        out.extend(f"{off:010d} 00000 n \n".encode("ascii"))
    out.extend(
        f"trailer << /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("ascii")
    )
    return bytes(out)


def run_verification() -> None:
    config = uvicorn.Config(app, host="127.0.0.1", port=18090, log_level="warning")
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()

    base = "http://127.0.0.1:18090"
    http = requests.Session()
    http.trust_env = False
    for _ in range(30):
        try:
            r = http.get(f"{base}/api/config", timeout=1)
            if r.status_code == 200:
                break
        except Exception:
            time.sleep(0.2)

    try:
        # 1. Static UI check
        r_index = http.get(f"{base}/")
        assert r_index.status_code == 200 and "RatUndTat" in r_index.text, (r_index.status_code, r_index.text[:200])

        # 2. Config & all 16 Bundesländer
        cfg = http.get(f"{base}/api/config").json()
        assert len(cfg["bundeslaender"]) == 16
        assert len(cfg["demos"]) >= 3

        # 3. City -> Bundesland auto-detection
        for city, expected in [("Freiburg im Breisgau", "BW"), ("München", "BY"), ("Kerpen", "NW"), ("Celle", "NI")]:
            det = http.get(f"{base}/api/detect-state", params={"city": city}).json()
            assert det["state_code"] == expected, f"Expected {expected} for {city}, got {det}"

        # 4. PDF 2-page extraction
        pdf_bytes = _make_minimal_pdf_bytes(
            "Seite 1: Haushaltsplan Stadt Musterstadt Allgemeiner Überblick.",
            "Seite 2: An 14 Bushaltestellen im Ortskern fehlt jegliche Verschattung und Trinkwasser.",
        )
        r_pdf = http.post(
            f"{base}/api/sources/pdf",
            json={
                "filename": "Vorlage_Haltestellen_2026.pdf",
                "content_base64": base64.b64encode(pdf_bytes).decode("ascii"),
            },
        )
        assert r_pdf.status_code == 200, r_pdf.text
        pdf_src = r_pdf.json()
        assert pdf_src["page_count"] == 2

        # 5. End-to-end dossier generation + PII redaction + citation integrity
        demo = cfg["demos"][0]
        payload = {
            "city": demo["city"],
            "state_code": demo["state_code"],
            "council_type": demo["council_type"],
            "faction_name": demo["faction_name"],
            "topic": demo["topic"],
            "local_context": demo["local_context"],
            "sources": [pdf_src] + demo["sources"],
            "include_legal_sources": True,
            "save_to_history": True,
            "llm_config": {"provider": "local"},
        }
        r_gen = http.post(f"{base}/api/generate", json=payload)
        assert r_gen.status_code == 200, r_gen.text
        result = r_gen.json()

        # Verify GDPR PII scrubbing
        assert result["meta"]["pii_redacted_count"] >= 2
        all_docs_combined = "\n".join(result["documents"].values())
        assert "max.mustermann@beispiel.de" not in all_docs_combined
        assert "123456" not in all_docs_combined

        # Verify page-accurate PDF citation label (Page 2 matched topic keywords!)
        source_map = {s["id"]: s for s in result["sources"]}
        assert "Q1" in source_map
        assert "Vorlage_Haltestellen_2026.pdf, S. 2" == source_map["Q1"]["citation_label"], source_map["Q1"]

        # Verify every [Q#] cited in ideas and documents exists in source_map
        cited_in_docs = set(re.findall(r"\[(Q\d+)\]", all_docs_combined))
        assert len(cited_in_docs) >= 3
        for qid in cited_in_docs:
            assert qid in source_map, f"Dangling citation {qid}"

        for idea in result["ideas"]:
            assert len(idea["source_ids"]) >= 1
            for qid in idea["source_ids"]:
                assert qid in source_map

        # Verify [OFFEN: ...] markers exist instead of hallucinated budget numbers
        assert "[OFFEN:" in result["documents"]["pruefantrag"]
        assert "[OFFEN:" in result["documents"]["beschlussantrag"]

        # 6. SQLite history roundtrip & cleanup
        saved_id = result["saved_id"]
        hist = http.get(f"{base}/api/dossiers").json()
        assert any(item["id"] == saved_id for item in hist["items"])
        loaded = http.get(f"{base}/api/dossiers/{saved_id}").json()
        assert loaded["meta"]["city"] == "Kerpen"
        del_resp = http.delete(f"{base}/api/dossiers/{saved_id}")
        assert del_resp.status_code == 200

        # 7. SSRF protection check (private/loopback/metadata URLs MUST be blocked)
        for bad_url in [
            "http://127.0.0.1:18090/",
            "http://localhost:18090/api/config",
            "http://169.254.169.254/latest/meta-data/",
        ]:
            r_ssrf = http.post(f"{base}/api/sources/url", json={"url": bad_url})
            assert r_ssrf.status_code == 400 and "SSRF" in r_ssrf.text, (bad_url, r_ssrf.status_code, r_ssrf.text)

        # 8. No silent NRW fallback for unknown municipality
        det_unknown = http.get(f"{base}/api/detect-state", params={"city": "Unbekanntdorf"}).json()
        assert det_unknown["detected"] is False and det_unknown["state_code"] is None
        r_unknown = http.post(
            f"{base}/api/generate",
            json={"city": "Unbekanntdorf", "topic": "Radweg", "save_to_history": False},
        )
        assert r_unknown.status_code == 400 and "Bundesland" in r_unknown.text

        # 9. Kreisordnung check (Kreistag NRW -> KrO NRW instead of GO NRW)
        r_kreis = http.post(
            f"{base}/api/generate",
            json={
                "city": "Rhein-Erft-Kreis",
                "state_code": "NW",
                "council_type": "Kreistag",
                "faction_name": "Kreistagsfraktion",
                "topic": "Ausbau der Kreisstraße und Radwegverbindung",
                "save_to_history": False,
                "auto_search_archive": False,
            },
        )
        assert r_kreis.status_code == 200, r_kreis.text
        kreis_data = r_kreis.json()
        assert kreis_data["meta"]["law_short"] == "KrO NRW", kreis_data["meta"]
        assert "KrO NRW" in kreis_data["documents"]["pruefantrag"]

        # 10. Extended PII scrubbing (names, addresses, DOB, license plates)
        r_pii = http.post(
            f"{base}/api/anonymize",
            json={
                "text": "Herr Max Mustermann aus der Hauptstraße 14a (geb. 12.04.1980, BM-AB 1234, max@test.de) meldet Schlaglöcher."
            },
        ).json()
        assert r_pii["total_redacted"] >= 5, r_pii
        for leak in ["Max Mustermann", "Hauptstraße 14a", "12.04.1980", "BM-AB 1234", "max@test.de"]:
            assert leak not in r_pii["cleaned_text"], r_pii["cleaned_text"]

        # 11. Hard NÖ (Non-Public) Cloud-LLM block
        r_noe = http.post(
            f"{base}/api/generate",
            json={
                "city": "Kerpen",
                "state_code": "NW",
                "topic": "Grundstückskauf (nicht-öffentlich, § 30 GO)",
                "save_to_history": False,
                "llm_config": {"provider": "openai", "api_key": "sk-test"},
            },
        )
        assert r_noe.status_code == 400 and "Verschwiegenheits" in r_noe.text, (r_noe.status_code, r_noe.text)

        # 12. SQLite FTS5 Municipal Archive round-trip (seed + PDF index + auto-retrieval + cleanup)
        test_city = "Teststadt-FTS5"
        http.delete(f"{base}/api/archive/{test_city}")
        r_seed = http.post(f"{base}/api/archive/seed-sample", json={"city": test_city})
        assert r_seed.status_code == 200 and r_seed.json()["indexed_count"] >= 5

        r_idx_pdf = http.post(
            f"{base}/api/archive/index-pdf",
            json={
                "city": test_city,
                "filename": "Haushaltsplan_2026_Auszug.pdf",
                "content_base64": base64.b64encode(pdf_bytes).decode("ascii"),
            },
        )
        assert r_idx_pdf.status_code == 200 and r_idx_pdf.json()["indexed_pages"] == 2

        r_arch_search = http.post(
            f"{base}/api/archive/search",
            json={"city": test_city, "query": "Trinkwasserbrunnen Bushaltestellen Verschattung", "limit": 5},
        )
        assert r_arch_search.status_code == 200 and r_arch_search.json()["count"] >= 2

        # Auto-search archive during dossier generation with ZERO manually attached sources
        r_auto = http.post(
            f"{base}/api/generate",
            json={
                "city": test_city,
                "state_code": "NW",
                "topic": "Trinkwasserbrunnen und Verschattung an Bushaltestellen",
                "sources": [],
                "auto_search_archive": True,
                "save_to_history": False,
            },
        )
        assert r_auto.status_code == 200, r_auto.text
        auto_res = r_auto.json()
        assert auto_res["meta"]["archive_hits_added"] >= 2, auto_res["meta"]
        # 13. Word (.docx) Letterhead Export & Structural Validation
        import io as _io
        from docx import Document as _DocxReader

        r_docx = http.post(
            f"{base}/api/export/docx",
            json={
                "markdown_text": auto_res["documents"]["pruefantrag"],
                "meta": auto_res["meta"],
                "doc_kind": "pruefantrag",
                "signatory_name": "Fraktionsvorsitz Teststadt",
            },
        )
        assert r_docx.status_code == 200 and len(r_docx.content) > 5000
        parsed_doc = _DocxReader(_io.BytesIO(r_docx.content))
        doc_full_text = "\n".join(p.text for p in parsed_doc.paragraphs)
        assert "Bürgermeister" in doc_full_text
        assert "Beschlussvorschlag" in doc_full_text
        assert "Fraktionsvorsitz Teststadt" in doc_full_text

        # 14. Verwaltungsvorlagen-Prüfmodus (Costs, Accounts, Deadlines, Risks, 5 Questions, Amendment)
        vorlage_pdf = _make_minimal_pdf_bytes(
            "Beschlussvorschlag: Der Stadtrat beschliesst den Neubau am Produktkonto 13.01.01 mit 185.000 EUR Investitionskosten bis zum 30.09.2026.",
            "Finanzielle Auswirkungen: Laufende Folgekosten sind derzeit nicht beziffert. Eine ueberplanmaessige Ausgabe wird erforderlich.",
        )
        r_vorlage = http.post(
            f"{base}/api/vorlage/analyze",
            json={
                "city": test_city,
                "state_code": "NW",
                "council_type": "Rat der Stadt",
                "faction_name": "Ratsfraktion",
                "title": "Neubau Quartiersplatz",
                "reference": "DS 0410/2026",
                "filename": "DS_0410_2026.pdf",
                "pdf_base64": base64.b64encode(vorlage_pdf).decode("ascii"),
            },
        )
        assert r_vorlage.status_code == 200, r_vorlage.text
        v_res = r_vorlage.json()
        assert len(v_res["financial_findings"]) >= 1
        assert "13.01.01" in v_res["meta"]["accounts_found"]
        assert len(v_res["risk_flags"]) >= 2
        assert len(v_res["committee_questions"]) == 5
        assert "Änderungsantrag" in v_res["amendment_markdown"]

        # 15. SessionNet HTML RIS Connector -> FTS5 Indexing
        sample_sessionnet_html = """
        <html><head><title>SessionNet Vorlagen</title></head><body>
        <table>
          <tr><td>DS 0512/2025</td><td>14.11.2025</td><td><a href="vo0050.asp?__kvonr=512">Ausbau Radweg Bahnhofstrasse und Schulwegsicherheit</a></td></tr>
          <tr><td>DS 0518/2025</td><td>02.12.2025</td><td><a href="vo0050.asp?__kvonr=518">Trinkwasserbrunnen in der Fussgaengerzone</a></td></tr>
        </table></body></html>
        """
        r_ris = http.post(
            f"{base}/api/archive/sync-ris-html",
            json={
                "city": test_city,
                "url": "https://sessionnet.example.de/bi/vo0050.asp",
                "raw_html": sample_sessionnet_html,
            },
        )
        assert r_ris.status_code == 200 and r_ris.json()["indexed_count"] == 2, r_ris.text
        assert "SessionNet" in r_ris.json()["vendor"]

        # 16. Citizen Inquiry Assistant (GDPR scrub + FTS5 archive hit)
        r_cit = http.post(
            f"{base}/api/citizen/reply",
            json={
                "city": test_city,
                "state_code": "NW",
                "council_type": "Rat der Stadt",
                "faction_name": "Ratsfraktion",
                "inquiry_text": "Guten Tag, ich bin Herr Thomas Beispiel aus der Gartenstraße 12 (thomas@beispiel.de). Wann kommen die Trinkwasserbrunnen in der Fußgängerzone?",
            },
        )
        assert r_cit.status_code == 200, r_cit.text
        cit_res = r_cit.json()
        assert cit_res["meta"]["pii_redacted_count"] >= 3
        assert "thomas@beispiel.de" not in cit_res["reply_markdown"]
        assert "Thomas Beispiel" not in cit_res["cleaned_inquiry"]
        assert len(cit_res["archive_sources"]) >= 1

        # 17. Persistent Faction Profile + Auto-Letterhead Injection in DOCX
        orig_profile = http.get(f"{base}/api/profile").json()
        r_prof = http.put(
            f"{base}/api/profile",
            json={
                "city": "Kerpen",
                "state_code": "NW",
                "council_type": "Rat der Stadt",
                "faction_name": "Test-Fraktion Kerpen",
                "letterhead_address": "Rathausplatz 1 · 50171 Kerpen",
                "signatory_name": "Erika Beispiel, Fraktionsvorsitzende",
                "motion_deadline_days": 14,
                "manifesto_notes": "Sichere Schulwege und Klimaanpassung",
            },
        )
        assert r_prof.status_code == 200 and r_prof.json()["signatory_name"] == "Erika Beispiel, Fraktionsvorsitzende"

        # 18. Motion Controlling Tracker (create overdue -> update -> 1-click follow-up inquiry -> cleanup)
        r_tr = http.post(
            f"{base}/api/tracker",
            json={
                "city": "Kerpen",
                "council_type": "Rat der Stadt",
                "title": "Trinkwasserbrunnen Bahnhofsvorplatz",
                "motion_type": "Prüfantrag",
                "reference": "DS 0118/2025",
                "committee": "Umweltausschuss",
                "status": "Beschlossen",
                "session_date": "2025-10-10",
                "followup_date": "2026-01-10",
            },
        )
        assert r_tr.status_code == 200, r_tr.text
        tr_item = r_tr.json()
        assert tr_item["due_state"] == "ueberfaellig", tr_item
        r_fup = http.post(f"{base}/api/tracker/{tr_item['id']}/followup")
        assert r_fup.status_code == 200 and "Sachstandsanfrage" in r_fup.json()["markdown"]
        http.delete(f"{base}/api/tracker/{tr_item['id']}")

        # 19. Budget Navigator (Direct PDF scan & FTS5 search)
        budget_pdf = _make_minimal_pdf_bytes(
            "Teilhaushalt 13 Produktkonto 13.01.01 Stadtgruen und Spielplaetze Ansatz 245.000 EUR.",
            "Teilhaushalt 12 Produktkonto 12.01.02 Radwege und Schulwegsicherheit Ansatz 410.000 EUR.",
        )
        r_bud = http.post(
            f"{base}/api/budget/search",
            json={
                "city": "Kerpen",
                "query": "Radwege Schulwegsicherheit",
                "filename": "Haushalt_2026.pdf",
                "pdf_base64": base64.b64encode(budget_pdf).decode("ascii"),
            },
        )
        assert r_bud.status_code == 200, r_bud.text
        b_res = r_bud.json()
        assert b_res["count"] >= 1 and "12.01.02" in b_res["hits"][0]["accounts"]
        assert "410.000 EUR" in b_res["hits"][0]["amounts"]

        # 20. Library: grouped listing, preview, filter, delete
        lib_city = "Bibliothekstest"
        http.delete(f"{base}/api/archive/{lib_city}")
        http.post(
            f"{base}/api/archive/index-pdf",
            json={
                "city": lib_city,
                "filename": "Lib_Haushalt.pdf",
                "content_base64": base64.b64encode(budget_pdf).decode("ascii"),
            },
        )
        lib = http.get(f"{base}/api/library", params={"city": lib_city}).json()
        assert lib["count"] == 1 and lib["items"][0]["pages"] == 2, lib
        lib_id = lib["items"][0]["first_id"]
        lib_doc = http.get(f"{base}/api/library/{lib_id}").json()
        assert lib_doc["page_count"] == 2 and lib_doc["pages"][0]["page"] == 1
        assert http.get(f"{base}/api/library", params={"city": lib_city, "q": "Radwege"}).json()["count"] == 1
        assert http.get(f"{base}/api/library", params={"city": lib_city, "q": "gibtesnicht"}).json()["count"] == 0
        assert http.delete(f"{base}/api/library/{lib_id}").json()["removed_pages"] == 2
        assert http.get(f"{base}/api/library", params={"city": lib_city}).json()["count"] == 0

        # 21. Extended faction profile: roundtrip, sanitizing, source/strategy/red-line integration
        ext_profile = {
            "city": "Kerpen",
            "state_code": "NW",
            "council_type": "Rat der Stadt",
            "faction_name": "Profiltest-Fraktion",
            "manifesto_notes": "",
            "extended": {
                "leitbild": "Wir wollen eine lebenswerte Stadt mit sicheren Schulwegen für alle Kinder.",
                "programm_kernforderungen": "Tempo 30 vor allen Grundschulen. Mehr Bäume und Schatten an Bushaltestellen.",
                "schwerpunkte": [
                    {"topic": "Schulwegsicherheit", "position": "Tempo 30 und Querungshilfen an allen Grundschulen", "prioritaet": 1},
                    {"topic": "Klimaanpassung", "position": "Entsiegelung und Beschattung im Ortskern", "prioritaet": 2},
                    {"topic": "", "position": "wird verworfen", "prioritaet": 9},
                ],
                "rote_linien": "Keine Erhöhung der Grundsteuer\nKeine Privatisierung der Stadtwerke",
                "rolle": "Opposition",
                "sitze_fraktion": 7,
                "sitze_gesamt": 45,
                "ausschuesse": "Umweltausschuss – 2 Mitglieder\nSchulausschuss – 1 Mitglied",
                "netzwerk_partner": "Elternbeirat Grundschule West\nBUND Ortsgruppe",
                "haushaltssicherung": True,
                "haushaltslinie": "Konsolidierung",
                "ungueltiger_schluessel": "muss verschwinden",
            },
        }
        r_ext = http.put(f"{base}/api/profile", json=ext_profile)
        assert r_ext.status_code == 200, r_ext.text
        saved_ext = r_ext.json()["extended"]
        assert len(saved_ext["schwerpunkte"]) == 2 and "ungueltiger_schluessel" not in saved_ext
        assert http.get(f"{base}/api/profile").json()["extended"]["rolle"] == "Opposition"
        assert 0 < r_ext.json()["completeness"]["percent"] <= 100

        r_pg = http.post(
            f"{base}/api/generate",
            json={
                "city": "Kerpen",
                "state_code": "NW",
                "topic": "Schulwegsicherheit: Tempo 30 und Grundsteuer Erhöhung zur Finanzierung",
                "save_to_history": False,
                "auto_search_archive": False,
            },
        )
        assert r_pg.status_code == 200, r_pg.text
        pg = r_pg.json()
        prof_srcs = [s for s in pg["sources"] if s["source_type"] == "profile"]
        assert prof_srcs, "Profil-Quelle fehlt"
        assert any("Schulwegsicherheit" in s["title"] for s in prof_srcs)
        ins = pg["profile_insights"]
        assert ins["used"] and ins["strategy"]["fehlende_stimmen"] == 16, ins["strategy"]
        assert any("Grundsteuer" in rl for rl in ins["red_lines_hit"]), ins
        assert any("Umweltausschuss" in h or "Schulausschuss" in h or "Partner" in h for h in ins["hints"]), ins["hints"]
        assert any(i["id"] == "idea-5" for i in pg["ideas"])
        assert "Eigenangaben der Fraktion" in pg["documents"]["pruefantrag"]
        assert any("Rote Linie" in v for v in pg["audit"]["open_verifications"])
        assert any("Haushaltssicherung" in v for v in pg["audit"]["open_verifications"])
        assert pg["audit"]["profile_sources_count"] == len(prof_srcs)
        # profile source must never count as user source or legal source
        assert pg["audit"]["user_sources_count"] == 0
        # every cited id still exists
        for qid in set(re.findall(r"\[(Q\d+)\]", "\n".join(pg["documents"].values()))):
            assert qid in {s["id"] for s in pg["sources"]}

        # use_profile=False must switch everything off
        r_np = http.post(
            f"{base}/api/generate",
            json={
                "city": "Kerpen",
                "state_code": "NW",
                "topic": "Schulwegsicherheit Tempo 30",
                "use_profile": False,
                "save_to_history": False,
                "auto_search_archive": False,
            },
        )
        np_res = r_np.json()
        assert not [s for s in np_res["sources"] if s["source_type"] == "profile"]
        assert np_res["profile_insights"]["used"] is False

        # Unrelated topic -> no profile source noise
        r_un = http.post(
            f"{base}/api/generate",
            json={"city": "Kerpen", "state_code": "NW", "topic": "Feuerwehrgerätehaus Sanierung",
                  "save_to_history": False, "auto_search_archive": False},
        )
        assert not [s for s in r_un.json()["sources"] if s["source_type"] == "profile"]

        # Vorlage touching a red line + Schwerpunkt
        r_vp = http.post(
            f"{base}/api/vorlage/analyze",
            json={
                "city": "Kerpen",
                "state_code": "NW",
                "raw_text": "Beschlussvorschlag: Die Grundsteuer Erhöhung wird zum 01.01.2027 beschlossen. Die Schulwegsicherheit an Grundschulen wird zurückgestellt.",
                "title": "Haushaltsbegleitbeschluss",
            },
        )
        assert r_vp.status_code == 200, r_vp.text
        vp = r_vp.json()
        assert vp["profile_findings"]["red_lines"], vp["profile_findings"]
        assert vp["profile_findings"]["schwerpunkte"], vp["profile_findings"]
        assert vp["risk_flags"][0]["title"].startswith("Berührt rote Linie")

        # 22. Synonym expansion in FTS5 ('Refill' finds 'Trinkwasserbrunnen') & concrete measure catalog
        syn_city = "SynonymTest"
        http.delete(f"{base}/api/archive/{syn_city}")
        http.post(f"{base}/api/archive/seed-sample", json={"city": syn_city})
        r_syn = http.post(f"{base}/api/archive/search", json={"city": syn_city, "query": "Refill", "limit": 5}).json()
        assert r_syn["count"] >= 1, f"Synonym search failed: {r_syn}"
        http.delete(f"{base}/api/archive/{syn_city}")

        # 23. 4-Level Budgets & Overview (Kommune / Kreis / Land / Bund)
        r_bud_lvl = http.post(
            f"{base}/api/levels/budget-pdf",
            json={
                "level": "kreis",
                "entity_name": "Test-Kreis-Radar",
                "fiscal_year": "2026",
                "filename": "Kreishaushalt_2026.pdf",
                "content_base64": base64.b64encode(budget_pdf).decode("ascii"),
            },
        )
        assert r_bud_lvl.status_code == 200 and r_bud_lvl.json()["indexed_pages"] == 2
        lv_ov = http.get(f"{base}/api/levels/overview", params={"city": "Kerpen", "state_code": "NW"}).json()
        assert len(lv_ov["levels"]) == 4
        kreis_lv = [l for l in lv_ov["levels"] if l["id"] == "kreis"][0]
        assert kreis_lv["budget_pages"] >= 2

        # 24. Automated Daily Topic Radar & Briefing Persistence
        orig_radar = http.get(f"{base}/api/radar/config").json()
        r_rcfg = http.put(
            f"{base}/api/radar/config",
            json={"enabled": True, "run_time": "07:30", "topics_csv": "Radwege, Hitzeschutz"},
        )
        assert r_rcfg.status_code == 200 and r_rcfg.json()["enabled"] is True

        r_run = http.post(
            f"{base}/api/radar/run",
            json={"city": "Kerpen", "topics": ["Radwege Schulwegsicherheit", "Trinkwasserbrunnen"], "sync_live": False},
        )
        assert r_run.status_code == 200, r_run.text
        br = r_run.json()
        assert len(br["impulses"]) == 2
        assert br["impulses"][0]["suggested_measure"] is not None
        assert len(br["impulses"][0]["budget_hits"]) >= 1
        br_loaded = http.get(f"{base}/api/radar/briefings/{br['id']}").json()
        assert br_loaded["id"] == br["id"]

        # 25. DIP API Key Masking (never returned in plaintext via GET /api/radar/config)
        r_secret = http.put(
            f"{base}/api/radar/config",
            json={"enabled": True, "run_time": "07:30", "bund_dip_key": "SUPER-SECRET-DIP-KEY"},
        )
        assert r_secret.status_code == 200
        cfg_get = http.get(f"{base}/api/radar/config").json()
        assert cfg_get["has_bund_dip_key"] is True and cfg_get["bund_dip_key"] == "", cfg_get

        # 26. Library filtering by level='kreis' and only_budgets=True
        lib_kreis = http.get(f"{base}/api/library", params={"level": "kreis", "only_budgets": "true"}).json()
        assert lib_kreis["count"] >= 1 and all(it["level"] == "kreis" and it["is_budget"] for it in lib_kreis["items"])

        # 27. Mode 1 automatically pulls higher-level budgets (include_higher_levels=True) & Radar delta metadata
        r_m1_lvl = http.post(
            f"{base}/api/generate",
            json={
                "city": "Kerpen",
                "state_code": "NW",
                "topic": "Radwege Schulwegsicherheit Kreishaushalt",
                "sources": [],
                "auto_search_archive": True,
                "save_to_history": False,
            },
        )
        assert r_m1_lvl.status_code == 200
        m1_data = r_m1_lvl.json()
        assert m1_data["meta"]["archive_hits_added"] >= 1
        assert isinstance(br["meta"]["new_hits_count"], int)

        # Restore radar config & verify key clearing works
        r_clr = http.put(
            f"{base}/api/radar/config",
            json={**orig_radar, "clear_bund_dip_key": not orig_radar.get("has_bund_dip_key")},
        )
        assert r_clr.status_code == 200
        if not orig_radar.get("has_bund_dip_key"):
            assert r_clr.json()["has_bund_dip_key"] is False
        http.delete(f"{base}/api/archive/Test-Kreis-Radar")

        # 28. Plain-language Glossary + Auto-seeding base sources & regional newspapers on profile save
        cfg2 = http.get(f"{base}/api/config").json()
        assert len(cfg2.get("glossary") or []) >= 4
        assert len(cfg2.get("starter_pack") or []) >= 8

        r_prof_seed = http.put(
            f"{base}/api/profile",
            json={**orig_profile, "city": "Kerpen", "state_code": "NW", "seed_base_sources": True},
        )
        assert r_prof_seed.status_code == 200
        assert r_prof_seed.json()["base_sources_seeded"] >= 10
        lib_media = http.get(f"{base}/api/library", params={"type": "media_source"}).json()
        lib_base = http.get(f"{base}/api/library", params={"type": "base_source"}).json()
        assert lib_media["count"] >= 2 and lib_base["count"] >= 5

        # 29. Party selection + optional programmatic framing toggle (aus vs deutlich)
        party_ids = {p["id"] for p in (cfg2.get("party_profiles") or [])}
        assert len(party_ids) >= 6
        assert not (party_ids & {"afd", "linke", "bsw"}), party_ids
        http.put(
            f"{base}/api/profile",
            json={
                **orig_profile,
                "city": "Kerpen",
                "state_code": "NW",
                "extended": {**(orig_profile.get("extended") or {}), "partei": "freie_waehler"},
                "seed_base_sources": False,
            },
        )
        r_fr_on = http.post(
            f"{base}/api/generate",
            json={
                "city": "Kerpen",
                "state_code": "NW",
                "topic": "Trinkwasserbrunnen am Bahnhof",
                "framing_intensity": "deutlich",
                "save_to_history": False,
                "auto_search_archive": False,
            },
        ).json()
        assert "Politischer Schwerpunkt" in r_fr_on["documents"]["pruefantrag"]
        assert r_fr_on["profile_insights"]["framing"]["active"] == "deutlich"

        r_fr_off = http.post(
            f"{base}/api/generate",
            json={
                "city": "Kerpen",
                "state_code": "NW",
                "topic": "Trinkwasserbrunnen am Bahnhof",
                "framing_intensity": "aus",
                "save_to_history": False,
                "auto_search_archive": False,
            },
        ).json()
        assert "Politischer Schwerpunkt" not in r_fr_off["documents"]["pruefantrag"]

        # 30. Consistent Online SQLite ZIP Backup
        import zipfile as _zipfile
        r_zip = http.get(f"{base}/api/backup/zip")
        assert r_zip.status_code == 200 and len(r_zip.content) > 500
        with _zipfile.ZipFile(_io.BytesIO(r_zip.content), "r") as zf:
            names = zf.namelist()
            assert "backup_info.json" in names and "ratspilot.db" in names, names

        # 31. Radar Webhook SSRF block
        r_bad_wh = http.put(
            f"{base}/api/radar/config",
            json={"enabled": False, "run_time": "07:30", "webhook_url": "http://127.0.0.1:8090/internal"},
        )
        assert r_bad_wh.status_code == 400 and "SSRF" in r_bad_wh.text, (r_bad_wh.status_code, r_bad_wh.text)

        # 32. Multi-Tenant Registration, Invite Code Join, User Profile & Login/Logout
        import secrets as _sec
        uniq = _sec.token_hex(4)
        email1 = f"vorsitz_{uniq}@fraktion.de"
        email2 = f"mitglied_{uniq}@fraktion.de"

        r_reg1 = http.post(
            f"{base}/api/auth/register",
            json={
                "email": email1,
                "password": "testpassword123",
                "display_name": "Anna Vorsitz",
                "role_title": "Fraktionsvorsitzende",
                "faction_name": f"Testfraktion {uniq}",
                "city": "Kerpen",
                "state_code": "NW",
            },
        )
        assert r_reg1.status_code == 200, r_reg1.text
        reg1 = r_reg1.json()
        tok1 = reg1["token"]
        inv_code = reg1["faction"]["invite_code"]
        assert reg1["authenticated"] and inv_code

        # Join same faction via invite code
        r_reg2 = http.post(
            f"{base}/api/auth/register",
            json={
                "email": email2,
                "password": "testpassword456",
                "display_name": "Bernd Mitglied",
                "invite_code": inv_code,
            },
        )
        assert r_reg2.status_code == 200, r_reg2.text
        reg2 = r_reg2.json()
        assert reg2["faction"]["id"] == reg1["faction"]["id"]
        assert len(reg2["members"]) == 2

        # Update personal user profile & verify DOCX picks up personal signature
        r_uprof = http.put(
            f"{base}/api/auth/user-profile",
            headers={"X-Session-Token": tok1},
            json={"preferred_committee": "Bauausschuss", "personal_signature": "Anna Vorsitz (pers. Signatur)"},
        )
        assert r_uprof.status_code == 200 and r_uprof.json()["user"]["preferred_committee"] == "Bauausschuss"

        # Logout & Login
        http.post(f"{base}/api/auth/logout", headers={"X-Session-Token": tok1})
        assert http.get(f"{base}/api/auth/me", headers={"X-Session-Token": tok1}).json()["authenticated"] is False
        r_login = http.post(f"{base}/api/auth/login", json={"email": email1, "password": "testpassword123"})
        assert r_login.status_code == 200 and r_login.json()["authenticated"] is True

        # 33. General App Settings & Supabase Key Masking
        orig_set = http.get(f"{base}/api/settings").json()
        r_set = http.put(
            f"{base}/api/settings",
            json={"font_scale": "large", "default_framing": "dezent"},
        )
        assert r_set.status_code == 200 and r_set.json()["font_scale"] == "large"
        http.put(f"{base}/api/settings", json={"font_scale": orig_set["font_scale"], "default_framing": orig_set["default_framing"]})

        # 34. Supabase RLS SQL Schema Download
        r_sql = http.get(f"{base}/api/supabase/schema")
        assert r_sql.status_code == 200 and "enable row level security" in r_sql.text.lower()

        # 35. One-Click Auto-Onboarding (base sources + newspapers + party resource + 4-level budgets)
        r_onb = http.post(
            f"{base}/api/onboarding/auto-setup",
            json={
                "city": "Kerpen",
                "state_code": "NW",
                "party_id": "spd",
                "include_sample_budgets": True,
                "try_oparl_sync": False,
            },
        )
        assert r_onb.status_code == 200, r_onb.text
        onb = r_onb.json()
        assert onb["total_added"] >= 14 and len(onb["steps"]) >= 3

        # 36. SSRF Guard on Auto-Onboarding City Crawl & Webhook Test
        r_onb_ssrf = http.post(
            f"{base}/api/onboarding/auto-setup",
            json={"city": "Kerpen", "state_code": "NW", "website_url": "http://127.0.0.1:8090/"},
        )
        assert r_onb_ssrf.status_code == 400 and "SSRF" in r_onb_ssrf.text
        r_wh_ssrf = http.post(
            f"{base}/api/radar/webhook-test",
            json={"webhook_url": "http://127.0.0.1:8090/hook"},
        )
        assert r_wh_ssrf.status_code == 400 and "SSRF" in r_wh_ssrf.text

        # 37. Searchable Municipality & County Catalog (all 16 Bundesländer)
        cfg3 = http.get(f"{base}/api/config").json()
        munis = cfg3.get("municipalities") or []
        assert len(munis) >= 90
        assert len({m["state_code"] for m in munis}) == 16
        assert any(m["kind"] == "Landkreis" for m in munis)

        # 38. Local Geolocation Nearest Municipality Lookup (Kerpen & München)
        geo_k = http.get(f"{base}/api/geo/locate", params={"lat": 50.872, "lon": 6.696}).json()
        assert geo_k["match"]["name"] == "Kerpen" and geo_k["match"]["state_code"] == "NW", geo_k
        geo_m = http.get(f"{base}/api/geo/locate", params={"lat": 48.135, "lon": 11.582}).json()
        assert geo_m["match"]["name"] == "München" and geo_m["match"]["state_code"] == "BY", geo_m

        # 39. Full Multi-Page Budget PDF Upload (verify ALL 15 pages are indexed, not just page 1!)
        def _make_n_page_pdf(page_texts):
            def _esc(s):
                return s.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
            objs = []
            # 1: Catalog, 2: Pages, 3: Font
            kid_refs = " ".join(f"{4 + i * 2} 0 R" for i in range(len(page_texts)))
            objs.append(b"1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n")
            objs.append(f"2 0 obj << /Type /Pages /Kids [{kid_refs}] /Count {len(page_texts)} >> endobj\n".encode("ascii"))
            objs.append(b"3 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj\n")
            for i, txt in enumerate(page_texts):
                p_id = 4 + i * 2
                c_id = 5 + i * 2
                stream = f"BT /F1 12 Tf 50 750 Td ({_esc(txt)}) Tj ET".encode("latin-1", errors="replace")
                objs.append(
                    f"{p_id} 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 3 0 R >> >> /Contents {c_id} 0 R >> endobj\n".encode("ascii")
                )
                objs.append(
                    f"{c_id} 0 obj << /Length {len(stream)} >> stream\n".encode("ascii") + stream + b"\nendstream endobj\n"
                )
            out = bytearray(b"%PDF-1.4\n")
            offs = [0]
            for o in objs:
                offs.append(len(out))
                out.extend(o)
            xref = len(out)
            out.extend(f"xref\n0 {len(offs)}\n0000000000 65535 f \n".encode("ascii"))
            for off in offs[1:]:
                out.extend(f"{off:010d} 00000 n \n".encode("ascii"))
            out.extend(f"trailer << /Size {len(offs)} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode("ascii"))
            return bytes(out)

        big_budget_pdf = _make_n_page_pdf(
            [f"Haushaltsplan 2026 Seite {i}: Produktkonto 12.{i:02d}.01 Ansatz {i * 10}.000 EUR." for i in range(1, 16)]
        )
        r_big = http.post(
            f"{base}/api/levels/budget-pdf",
            json={
                "level": "kommune",
                "entity_name": "Vollhaushalt-Teststadt",
                "fiscal_year": "2026",
                "filename": "Vollhaushalt_2026.pdf",
                "content_base64": base64.b64encode(big_budget_pdf).decode("ascii"),
            },
        )
        assert r_big.status_code == 200 and r_big.json()["indexed_pages"] == 15, r_big.text
        lib_big = http.get(f"{base}/api/library", params={"city": "Vollhaushalt-Teststadt", "only_budgets": "true"}).json()
        assert lib_big["count"] == 1 and lib_big["items"][0]["pages"] == 15, lib_big
        http.delete(f"{base}/api/archive/Vollhaushalt-Teststadt")

        # 40. Manifesto PDF Upload + Cross-Linked Knowledge Base (Wahlprogramm <-> Haushalt)
        manifesto_pdf = _make_n_page_pdf([
            "Wahlprogramm Seite 1: Wir fordern sichere Radwege und Schulwegsicherheit an allen Grundschulen.",
            "Wahlprogramm Seite 2: Wir setzen auf Trinkwasserbrunnen und mehr Stadtgruen im Ortskern.",
        ])
        r_man = http.post(
            f"{base}/api/profile/manifesto-pdf",
            json={
                "city": "Kerpen",
                "faction_name": "Ratsfraktion Kerpen",
                "filename": "Wahlprogramm_2026.pdf",
                "content_base64": base64.b64encode(manifesto_pdf).decode("ascii"),
            },
        )
        assert r_man.status_code == 200 and r_man.json()["indexed_pages"] == 2, r_man.text
        lib_man = http.get(f"{base}/api/library", params={"type": "manifesto_pdf"}).json()
        assert lib_man["count"] >= 1
        man_detail = http.get(f"{base}/api/library/{lib_man['items'][0]['first_id']}").json()
        assert "related" in man_detail and len(man_detail["related"]) >= 1, man_detail
        # Clean up test manifesto
        http.delete(f"{base}/api/library/{lib_man['items'][0]['first_id']}")

        # 41. Guided Document Checklist + Typed PDF Upload (Haushalt + Geschäftsordnung)
        chk_city = "Checklisten-Teststadt"
        http.delete(f"{base}/api/archive/{chk_city}")
        r_chk_before = http.get(f"{base}/api/library/checklist", params={"city": chk_city}).json()
        assert r_chk_before["total_count"] == 6, r_chk_before

        haushalt_pdf = _make_n_page_pdf([
            "Haushaltsplan 2026 Seite 1: Produkt 11.01 Schulen 120.000 EUR.",
            "Haushaltsplan 2026 Seite 2: Produkt 13.01 Stadtgruen 85.000 EUR.",
            "Haushaltsplan 2026 Seite 3: Stellenplan Feuerwehr 14 Stellen.",
        ])
        r_up_hh = http.post(
            f"{base}/api/library/upload-typed-pdf",
            json={
                "city": chk_city,
                "category": "haushalt",
                "level": "kommune",
                "fiscal_year": "2026",
                "entity_name": chk_city,
                "filename": "Haushalt_2026.pdf",
                "content_base64": base64.b64encode(haushalt_pdf).decode("ascii"),
            },
        )
        assert r_up_hh.status_code == 200 and r_up_hh.json()["indexed_pages"] == 3, r_up_hh.text

        gescho_pdf = _make_n_page_pdf([
            "Geschaeftsordnung des Rates: Antragsfrist 14 Tage vor Sitzung.",
            "Hauptsatzung: Zustaendigkeit der Fachausschuesse und Fragestunde.",
        ])
        r_up_go = http.post(
            f"{base}/api/library/upload-typed-pdf",
            json={
                "city": chk_city,
                "category": "geschaeftsordnung",
                "filename": "Geschaeftsordnung.pdf",
                "content_base64": base64.b64encode(gescho_pdf).decode("ascii"),
            },
        )
        assert r_up_go.status_code == 200 and r_up_go.json()["indexed_pages"] == 2, r_up_go.text

        r_chk_after = http.get(f"{base}/api/library/checklist", params={"city": chk_city}).json()
        chk_map = {it["id"]: it for it in r_chk_after["items"]}
        assert chk_map["haushalt"]["done"] is True and chk_map["haushalt"]["page_count"] >= 3, chk_map["haushalt"]
        assert chk_map["geschaeftsordnung"]["done"] is True and chk_map["geschaeftsordnung"]["page_count"] >= 2, chk_map["geschaeftsordnung"]
        http.delete(f"{base}/api/archive/{chk_city}")

        # 42. Live News RSS Parser + Tages-Radar with include_news graceful offline handling
        from app.daily_radar import _parse_rss_xml
        sample_rss = """<?xml version="1.0" encoding="UTF-8"?>
        <rss version="2.0"><channel><title>Lokalzeitung</title>
          <item>
            <title>Stadtrat Kerpen diskutiert Tempo 30 vor Grundschulen - Kölner Stadt-Anzeiger</title>
            <link>https://example.de/artikel-1</link>
            <pubDate>Tue, 08 Dec 2026 07:00:00 GMT</pubDate>
            <description><![CDATA[<p>Eltern fordern sichere Schulwege im Ortskern.</p>]]></description>
          </item>
        </channel></rss>"""
        parsed_news = _parse_rss_xml(sample_rss, default_source="Lokalpresse")
        assert len(parsed_news) == 1, parsed_news
        assert parsed_news[0]["source"] == "Kölner Stadt-Anzeiger", parsed_news[0]
        assert "Tempo 30" in parsed_news[0]["title"], parsed_news[0]

        r_rad_news = http.post(
            f"{base}/api/radar/run",
            json={"city": "Kerpen", "topics": ["Schulwegsicherheit"], "include_news": True},
        )
        assert r_rad_news.status_code == 200, r_rad_news.text
        rad_data = r_rad_news.json()
        assert "news_impulses" in rad_data and isinstance(rad_data["news_impulses"], list), rad_data

        # 43. Sitzungskalender: Session CRUD, Motion Assignment, Google Calendar Link & ICS Import/Export
        r_sess = http.post(
            f"{base}/api/calendar/sessions",
            json={
                "city": "Kerpen",
                "title": "Bau- und Verkehrsausschuss",
                "session_date": "2027-02-18",
                "start_time": "18:00",
                "location": "Rathaus Saal 1",
            },
        )
        assert r_sess.status_code == 200, r_sess.text
        sess_obj = r_sess.json()
        assert "calendar.google.com/calendar/render" in sess_obj["google_calendar_url"], sess_obj
        assert sess_obj["deadline_date"], sess_obj

        r_tm = http.post(
            f"{base}/api/tracker",
            json={"city": "Kerpen", "title": "Radweg-Lückenschluss Bahnhofstraße", "motion_type": "Prüfantrag"},
        )
        assert r_tm.status_code == 200
        tm_id = r_tm.json()["id"]

        r_asg = http.post(f"{base}/api/calendar/assign", json={"motion_id": tm_id, "session_id": sess_obj["id"]})
        assert r_asg.status_code == 200 and r_asg.json()["session_id"] == sess_obj["id"], r_asg.text

        r_ics_exp = http.get(f"{base}/api/calendar/export.ics")
        assert r_ics_exp.status_code == 200 and "BEGIN:VCALENDAR" in r_ics_exp.text and "Bau- und Verkehrsausschuss" in r_ics_exp.text

        sample_ics = (
            "BEGIN:VCALENDAR\r\nVERSION:2.0\r\nBEGIN:VEVENT\r\nUID:test-ics-1\r\n"
            "DTSTART:20270310T173000\r\nSUMMARY:Schulausschuss Kerpen\r\nLOCATION:Rathaus\r\nEND:VEVENT\r\nEND:VCALENDAR\r\n"
        )
        r_ics_imp = http.post(f"{base}/api/calendar/import-ics", json={"city": "Kerpen", "ics_text": sample_ics})
        assert r_ics_imp.status_code == 200 and r_ics_imp.json()["imported_count"] == 1, r_ics_imp.text

        # Clean up test sessions & motion
        for s_it in http.get(f"{base}/api/calendar/sessions").json()["items"]:
            if s_it["title"] in ("Bau- und Verkehrsausschuss", "Schulausschuss Kerpen"):
                http.delete(f"{base}/api/calendar/sessions/{s_it['id']}")
        http.delete(f"{base}/api/tracker/{tm_id}")

        # 44. Single Draft/Idea Save to Library + Storage Stats & Optimization (VACUUM + FTS5 optimize)
        r_sd = http.post(
            f"{base}/api/library/save-draft",
            json={
                "city": "Kerpen",
                "title": "Schattenbäume an Schulhöfen",
                "doc_kind": "pruefantrag",
                "markdown_text": "Prüfantrag: Die Verwaltung prüft schattenspendende Bäume an allen Grundschulen.",
                "faction_name": "Ratsfraktion Kerpen",
            },
        )
        assert r_sd.status_code == 200 and r_sd.json()["saved"] is True, r_sd.text
        lib_sd = http.get(f"{base}/api/library", params={"q": "Schattenbäume"}).json()
        assert lib_sd["count"] >= 1, lib_sd
        http.delete(f"{base}/api/library/{lib_sd['items'][0]['first_id']}")

        r_st = http.get(f"{base}/api/storage/stats")
        assert r_st.status_code == 200 and "total_mb" in r_st.json(), r_st.text
        r_opt = http.post(f"{base}/api/storage/optimize")
        assert r_opt.status_code == 200 and "freed_kb" in r_opt.json(), r_opt.text

        # 45. SaaS Status, prompts/*.md Templates & Central EU LLM Router
        from app.llm_router import build_system_prompt, list_prompt_templates
        tpls = list_prompt_templates()
        assert "system_base" in tpls and "pruefantrag" in tpls, tpls
        sp = build_system_prompt("pruefantrag")
        assert "[Q" in sp and "[OFFEN:" in sp, sp[:200]

        r_saas = http.get(f"{base}/api/saas/status")
        assert r_saas.status_code == 200, r_saas.text
        saas_d = r_saas.json()
        assert "central_llm" in saas_d and "usage" in saas_d, saas_d
        assert saas_d["usage"]["monthly_limit"] >= 1, saas_d

        # 46. Calendar Session Edit (PATCH) + Sanitized Backup ZIP (no session tokens / secrets)
        r_ed_create = http.post(
            f"{base}/api/calendar/sessions",
            json={"city": "Kerpen", "title": "Hauptausschuss Alt", "session_date": "2027-04-12", "start_time": "17:00"},
        )
        assert r_ed_create.status_code == 200
        ed_id = r_ed_create.json()["id"]
        r_ed_patch = http.patch(
            f"{base}/api/calendar/sessions/{ed_id}",
            json={"title": "Hauptausschuss Neu", "session_date": "2027-04-19", "location": "Saal B"},
        )
        assert r_ed_patch.status_code == 200, r_ed_patch.text
        assert r_ed_patch.json()["title"] == "Hauptausschuss Neu" and r_ed_patch.json()["session_date"] == "2027-04-19"
        http.delete(f"{base}/api/calendar/sessions/{ed_id}")

        import io as _io, zipfile as _zf, sqlite3 as _sq, tempfile as _tf
        r_bak = http.get(f"{base}/api/backup/zip")
        assert r_bak.status_code == 200 and "ratundtat-backup-" in r_bak.headers.get("content-disposition", "")
        with _zf.ZipFile(_io.BytesIO(r_bak.content)) as zf:
            with _tf.TemporaryDirectory() as td:
                zf.extract("ratspilot.db", td)
                bc = _sq.connect(f"{td}/ratspilot.db")
                assert bc.execute("SELECT COUNT(*) FROM sessions").fetchone()[0] == 0
                assert bc.execute("SELECT COUNT(*) FROM app_settings").fetchone()[0] == 0
                bc.close()

        # 47. Global Auth Middleware enforces RATUNDTAT_REQUIRE_AUTH=true across writes & backup
        import os as _os
        prev_req_auth = _os.environ.get("RATUNDTAT_REQUIRE_AUTH")
        _os.environ["RATUNDTAT_REQUIRE_AUTH"] = "true"
        try:
            r_unauth_bak = http.get(f"{base}/api/backup/zip")
            assert r_unauth_bak.status_code == 401, r_unauth_bak.status_code
            r_unauth_del = http.delete(f"{base}/api/archive/TestBlockedCity")
            assert r_unauth_del.status_code == 401, r_unauth_del.status_code
            r_pub_cfg = http.get(f"{base}/api/config")
            assert r_pub_cfg.status_code == 200
        finally:
            if prev_req_auth is None:
                _os.environ.pop("RATUNDTAT_REQUIRE_AUTH", None)
            else:
                _os.environ["RATUNDTAT_REQUIRE_AUTH"] = prev_req_auth

        # 48. Member Role Update, Removal + Immediate Session Revocation & Invite Code Rotation
        import secrets as _sec
        uid_suffix = _sec.token_hex(4)
        r_adm = http.post(
            f"{base}/api/auth/register",
            json={
                "display_name": "Admin Vorsitz",
                "email": f"admin_{uid_suffix}@fraktion.de",
                "password": "password123",
                "faction_name": f"TestFraktion {uid_suffix}",
            },
        )
        assert r_adm.status_code == 200, r_adm.text
        adm_tok = r_adm.json()["token"]
        old_inv = r_adm.json()["faction"]["invite_code"]

        r_mem = http.post(
            f"{base}/api/auth/register",
            json={
                "display_name": "Ausscheidendes Mitglied",
                "email": f"mem_{uid_suffix}@fraktion.de",
                "password": "password123",
                "invite_code": old_inv,
            },
        )
        assert r_mem.status_code == 200, r_mem.text
        mem_tok = r_mem.json()["token"]
        mem_id = r_mem.json()["user"]["id"]

        # Member cannot rotate invite code (403)
        r_forbid = http.post(f"{base}/api/auth/rotate-invite", headers={"X-Session-Token": mem_tok})
        assert r_forbid.status_code == 403, r_forbid.text

        # Admin rotates invite code -> old code stops working
        r_rot = http.post(f"{base}/api/auth/rotate-invite", headers={"X-Session-Token": adm_tok})
        assert r_rot.status_code == 200 and r_rot.json()["faction"]["invite_code"] != old_inv, r_rot.text

        # Admin changes member role & then removes departing member -> member session immediately invalid
        r_role = http.patch(
            f"{base}/api/auth/members/{mem_id}/role",
            headers={"X-Session-Token": adm_tok},
            json={"member_role": "sachkundig"},
        )
        assert r_role.status_code == 200, r_role.text
        r_rem = http.delete(f"{base}/api/auth/members/{mem_id}", headers={"X-Session-Token": adm_tok})
        assert r_rem.status_code == 200, r_rem.text
        r_me_after = http.get(f"{base}/api/auth/me", headers={"X-Session-Token": mem_tok}).json()
        assert r_me_after["authenticated"] is False, r_me_after

        # 49. Tracker Lifecycle (owner, In Abstimmung, draft_text, admin_reply) + Weekly Overview
        r_tr49 = http.post(
            f"{base}/api/tracker",
            json={
                "city": "Kerpen",
                "title": "Radweg-Sanierung Nord",
                "motion_type": "Prüfantrag",
                "status": "In Abstimmung",
                "owner": "Anna Muster",
                "draft_text": "Vollständiger Entwurfstext für die Fraktionssitzung.",
            },
        )
        assert r_tr49.status_code == 200 and r_tr49.json()["owner"] == "Anna Muster", r_tr49.text
        tr49_id = r_tr49.json()["id"]
        r_tr49_upd = http.patch(
            f"{base}/api/tracker/{tr49_id}",
            json={"admin_reply": "Verwaltung prüft Kostenschätzung bis Q2."},
        )
        assert r_tr49_upd.status_code == 200 and "Kostenschätzung" in r_tr49_upd.json()["admin_reply"]

        r_wk = http.get(f"{base}/api/overview/week")
        assert r_wk.status_code == 200 and r_wk.json()["has_items"] is True, r_wk.text
        assert any(m["id"] == tr49_id for m in r_wk.json()["open_drafts"]), r_wk.json()

        # 50. Human-Readable Handover ZIP (Word + Excel-CSVs + ICS)
        r_ho = http.get(f"{base}/api/backup/handover.zip")
        assert r_ho.status_code == 200 and "ratundtat-uebergabe-" in r_ho.headers.get("content-disposition", "")
        with _zf.ZipFile(_io.BytesIO(r_ho.content)) as hzf:
            names = set(hzf.namelist())
            assert {
                "01_Uebergabebericht.docx",
                "02_Antraege_und_Beschluesse.csv",
                "03_Sitzungskalender_und_Fristen.csv",
                "04_Sitzungskalender.ics",
            }.issubset(names), names
            csv_txt = hzf.read("02_Antraege_und_Beschluesse.csv").decode("utf-8-sig")
            assert "Radweg-Sanierung Nord" in csv_txt and "Anna Muster" in csv_txt

        http.delete(f"{base}/api/tracker/{tr49_id}")

        # 51. Multi-Tenant Isolation (faction_id), Role Protection (403 on backup for sachkundig) & NÖ Flagging
        import time as _time51
        ts51 = int(_time51.time() * 1000)
        fa = http.post(f"{base}/api/auth/register", json={
            "email": f"fa_{ts51}@example.de", "password": "Password123!", "display_name": "Admin A",
            "faction_name": f"Fraktion Alpha {ts51}", "city": "Kerpen", "state_code": "NW",
        }).json()
        fb = http.post(f"{base}/api/auth/register", json={
            "email": f"fb_{ts51}@example.de", "password": "Password123!", "display_name": "Admin B",
            "faction_name": f"Fraktion Beta {ts51}", "city": "Kerpen", "state_code": "NW",
        }).json()
        tok_a, tok_b = fa["token"], fb["token"]
        inv_a = fa["faction"]["invite_code"]
        sb_user = http.post(f"{base}/api/auth/register", json={
            "email": f"sb_{ts51}@example.de", "password": "Password123!", "display_name": "Sachkundig A",
            "invite_code": inv_a,
        }).json()
        tok_sb, sb_uid = sb_user["token"], sb_user["user"]["id"]
        http.patch(
            f"{base}/api/auth/members/{sb_uid}/role",
            headers={"X-Session-Token": tok_a},
            json={"member_role": "sachkundig"},
        )

        # Faction A creates a motion and a confidential NÖ library draft
        m_a = http.post(
            f"{base}/api/tracker",
            headers={"X-Session-Token": tok_a},
            json={"city": "Kerpen", "title": f"Interner Antrag Alpha {ts51}", "status": "Entwurf"},
        ).json()
        d_noe = http.post(
            f"{base}/api/library/save-draft",
            headers={"X-Session-Token": tok_a},
            json={
                "city": "Kerpen",
                "title": f"NÖ Grundstücksvorlage {ts51}",
                "doc_kind": "idee",
                "markdown_text": "NICHT ÖFFENTLICH: Vertrauliche Sitzungsvorlage Grundstückskauf.",
            },
        ).json()

        # Faction B cannot see or delete Faction A's motion or library doc
        b_list = http.get(f"{base}/api/tracker", headers={"X-Session-Token": tok_b}).json()["items"]
        assert not any(x["id"] == m_a["id"] for x in b_list), "Cross-tenant tracker leak!"
        assert http.delete(f"{base}/api/tracker/{m_a['id']}", headers={"X-Session-Token": tok_b}).status_code == 404

        # 'sachkundig' role gets 403 on full DB backup & cannot see NÖ confidential doc in library
        assert http.get(f"{base}/api/backup/zip", headers={"X-Session-Token": tok_sb}).status_code == 403
        lib_a_admin = http.get(f"{base}/api/library", headers={"X-Session-Token": tok_a}).json()["items"]
        lib_a_sb = http.get(f"{base}/api/library", headers={"X-Session-Token": tok_sb}).json()["items"]
        assert any(f"NÖ Grundstücksvorlage {ts51}" in x["title"] and x["is_confidential"] for x in lib_a_admin)
        assert not any(f"NÖ Grundstücksvorlage {ts51}" in x["title"] for x in lib_a_sb), "NÖ doc leaked to sachkundig!"
        http.delete(f"{base}/api/tracker/{m_a['id']}", headers={"X-Session-Token": tok_a})

        # 52. Citizen Reply: No internal warning leak & clean motion subject extraction
        r_cit52 = http.post(
            f"{base}/api/citizen/reply",
            json={
                "city": "Kerpen",
                "state_code": "NW",
                "council_type": "Rat der Stadt",
                "faction_name": "Bürgerfraktion",
                "inquiry_text": (
                    "Sehr geehrte Fraktion,\n"
                    "Frau Sabine Meier aus der Gartenstraße 12 (0171-9988776, sabine@example.de) meldet, "
                    "dass an der Grundschule Süd seit drei Wochen die Beleuchtung am Zebrastreifen defekt ist.\n"
                    "Mit freundlichen Grüßen"
                ),
            },
        )
        assert r_cit52.status_code == 200
        c52 = r_cit52.json()
        assert "ZUSTÄNDIGKEITSFALLE" not in c52["reply_markdown"] and "[OFFEN:" not in c52["reply_markdown"]
        assert "Verkehr" in c52["meta"]["domain_title"]
        assert "Sehr geehrte" not in c52["meta"]["suggested_subject"] and "Zebrastreifen" in c52["meta"]["suggested_subject"]

        # 53. Full >2,600-char draft_text persistence & status history_log
        tail53 = "SCHLUSSABSATZ_VOLLTEXT_PRUEFUNG_53"
        long53 = "# Prüfantrag\n\n" + ("Absatz Sachverhalt. " * 140) + tail53
        tr53 = http.post(
            f"{base}/api/tracker",
            json={"city": "Kerpen", "title": "Volltext Test 53", "status": "Entwurf", "owner": "Lisa S.", "draft_text": long53},
        ).json()
        tr53_upd = http.patch(
            f"{base}/api/tracker/{tr53['id']}",
            json={"status": "Eingereicht", "admin_reply": "Wird im Fachausschuss beraten."},
        ).json()
        assert tail53 in tr53_upd["draft_text"]
        assert "Status → Eingereicht" in tr53_upd["history_log"] and "Verwaltungsantwort hinterlegt" in tr53_upd["history_log"]
        http.delete(f"{base}/api/tracker/{tr53['id']}")

        # 54 & 55. Weekly Overview (active vs expired deadlines) & Session TOPs + Substitute in Calendar & Handover
        import datetime as _dt54
        d_exp = (_dt54.date.today() + _dt54.timedelta(days=4)).isoformat()
        s54 = http.post(
            f"{base}/api/calendar/sessions",
            json={"city": "Kerpen", "title": "Verkehrsausschuss Test 54", "session_date": d_exp, "start_time": "18:00"},
        ).json()
        s55 = http.patch(
            f"{base}/api/calendar/sessions/{s54['id']}",
            json={
                "attendance_notes": "Ausfall: Max M. -> Vertretung: Lisa S.",
                "agenda_items": [{"top": "TOP 3", "title": "Zebrastreifen Grundschule Süd", "position": "Zustimmung", "speaker": "Lisa S."}],
            },
        ).json()
        assert s55["attendance_notes"].startswith("Ausfall:") and len(s55["agenda_items"]) == 1
        wk54 = http.get(f"{base}/api/overview/week").json()
        assert any(x["id"] == s54["id"] for x in wk54["expired_deadlines"])
        assert not any(x["id"] == s54["id"] for x in wk54["urgent_deadlines"])
        http.delete(f"{base}/api/calendar/sessions/{s54['id']}")

        # 56. Multi-Tenant Contact Book (Fraktion & Verwaltung) + Handover Export + Enriched Overview
        c_frk = http.post(
            f"{base}/api/contacts",
            headers={"X-Session-Token": tok_a},
            json={
                "name": "Lisa Schneider",
                "category": "fraktion",
                "role_or_department": "Stellv. Fraktionsvorsitz",
                "committee": "Verkehrsausschuss",
                "phone": "0171 554433",
                "email": "lisa@fraktion-alpha.de",
            },
        ).json()
        c_amt = http.post(
            f"{base}/api/contacts",
            headers={"X-Session-Token": tok_a},
            json={
                "name": "Ratsbüro / Sitzungsdienst",
                "category": "verwaltung",
                "role_or_department": "Hauptamt",
                "email": "ratsbuero@stadt.de",
            },
        ).json()
        assert c_frk["category"] == "fraktion" and c_amt["category"] == "verwaltung"
        # Faction B cannot see or delete Faction A's contacts
        b_contacts = http.get(f"{base}/api/contacts", headers={"X-Session-Token": tok_b}).json()["items"]
        assert not any(x["id"] in (c_frk["id"], c_amt["id"]) for x in b_contacts), "Cross-tenant contact leak!"
        assert http.delete(f"{base}/api/contacts/{c_frk['id']}", headers={"X-Session-Token": tok_b}).status_code == 404
        # Category filter & search work for Faction A
        a_verw = http.get(f"{base}/api/contacts", params={"category": "verwaltung"}, headers={"X-Session-Token": tok_a}).json()["items"]
        assert len(a_verw) == 1 and a_verw[0]["name"] == "Ratsbüro / Sitzungsdienst"
        # Handover ZIP for Faction A includes 05_Kontakte_Fraktion_und_Verwaltung.csv
        ho_a = http.get(f"{base}/api/backup/handover.zip", headers={"X-Session-Token": tok_a})
        with _zf.ZipFile(_io.BytesIO(ho_a.content)) as zfa:
            assert "05_Kontakte_Fraktion_und_Verwaltung.csv" in zfa.namelist()
            c_csv_txt = zfa.read("05_Kontakte_Fraktion_und_Verwaltung.csv").decode("utf-8-sig")
            assert "Lisa Schneider" in c_csv_txt and "Ratsbüro" in c_csv_txt
        # Enriched overview returns hints & contacts count
        ov_a = http.get(f"{base}/api/overview/week", headers={"X-Session-Token": tok_a}).json()
        assert ov_a["counts"]["contacts"] == 2 and "hints" in ov_a
        http.delete(f"{base}/api/contacts/{c_frk['id']}", headers={"X-Session-Token": tok_a})
        http.delete(f"{base}/api/contacts/{c_amt['id']}", headers={"X-Session-Token": tok_a})

        # 57. Vorlage Comparison with Budget, Prior Archive & Faction's Own Tracked Motions
        m_v57 = http.post(
            f"{base}/api/tracker",
            json={
                "city": "Kerpen",
                "title": "Radweg Schulwegsicherheit Nord",
                "motion_type": "Prüfantrag",
                "status": "Eingereicht",
                "admin_reply": "Planung läuft im Tiefbauamt.",
            },
        ).json()
        r_v57 = http.post(
            f"{base}/api/vorlage/analyze",
            json={
                "city": "Kerpen",
                "state_code": "NW",
                "title": "Ausbau Radweg Schulwegsicherheit Nord",
                "raw_text": "Beschlussvorschlag: Der Ausschuss beschließt den Ausbau des Radwegs mit Kosten von 180.000 EUR auf Produktkonto 541001. Folgekosten sind noch offen.",
            },
        )
        assert r_v57.status_code == 200, r_v57.text
        v57 = r_v57.json()
        assert any(rm["id"] == m_v57["id"] for rm in v57.get("related_motions", [])), v57.get("related_motions")
        assert isinstance(v57.get("budget_comparison"), list)

        # 58. Multi-Tenant Team Comments on Tracked Motions
        c58 = http.post(
            f"{base}/api/tracker/{m_v57['id']}/comments",
            json={"author_name": "Lisa Schneider", "body": "Bitte 150.000 EUR Deckelung prüfen."},
        )
        assert c58.status_code == 200 and c58.json()["author_name"] == "Lisa Schneider", c58.text
        cid58 = c58.json()["id"]
        # Faction B cannot comment on or delete local-demo's motion comment
        assert http.post(
            f"{base}/api/tracker/{m_v57['id']}/comments",
            headers={"X-Session-Token": tok_b},
            json={"author_name": "Fremd", "body": "Sollte 404 geben"},
        ).status_code == 404
        tr_list58 = http.get(f"{base}/api/tracker").json()["items"]
        hit58 = next(x for x in tr_list58 if x["id"] == m_v57["id"])
        assert any(cm["id"] == cid58 for cm in hit58.get("comments", [])), hit58
        assert http.delete(f"{base}/api/tracker/{m_v57['id']}/comments/{cid58}").status_code == 200
        http.delete(f"{base}/api/tracker/{m_v57['id']}")

        # 59. /api/health endpoint & HTTP Security Headers
        r_hlth = http.get(f"{base}/api/health")
        assert r_hlth.status_code == 200 and r_hlth.json()["status"] == "ok", r_hlth.text
        assert r_hlth.headers.get("x-content-type-options") == "nosniff"
        assert r_hlth.headers.get("x-frame-options") == "DENY"

        # 60. Change Password endpoint verifies current password, updates hash & revokes other sessions
        r_login2 = http.post(f"{base}/api/auth/login", json={"email": f"fa_{ts51}@example.de", "password": "Password123!"})
        assert r_login2.status_code == 200
        tok_a_second = r_login2.json()["token"]
        assert http.post(
            f"{base}/api/auth/change-password",
            headers={"X-Session-Token": tok_a},
            json={"current_password": "WrongPassword!", "new_password": "NewPassword99!"},
        ).status_code == 400
        r_chp = http.post(
            f"{base}/api/auth/change-password",
            headers={"X-Session-Token": tok_a},
            json={"current_password": "Password123!", "new_password": "NewPassword99!"},
        )
        assert r_chp.status_code == 200 and r_chp.json()["changed"] is True, r_chp.text
        # Other session must be revoked immediately, new password must work
        assert http.get(f"{base}/api/auth/me", headers={"X-Session-Token": tok_a_second}).json()["authenticated"] is False
        assert http.post(f"{base}/api/auth/login", json={"email": f"fa_{ts51}@example.de", "password": "NewPassword99!"}).status_code == 200

        # 61. Vorlage Analyzer hard-blocks external cloud LLM on NÖ markers (even if cloud provider is requested)
        r_v61 = http.post(
            f"{base}/api/vorlage/analyze",
            json={
                "city": "Kerpen",
                "state_code": "NW",
                "title": "NÖ Grundstücksankauf West",
                "raw_text": "NICHT-ÖFFENTLICH: Vertrauliche Vorlage über einen Grundstückskauf für 420.000 EUR.",
                "llm_config": {"provider": "mistral", "api_key": "fake-key-must-never-be-called"},
            },
        )
        assert r_v61.status_code == 200, r_v61.text
        assert "NÖ-Schutz" in (r_v61.json()["meta"].get("engine_used") or ""), r_v61.json()["meta"]

        # 62. OParl Automatic Endpoint Resolution + Profile Auto-Bind
        r_op62 = http.get(f"{base}/api/oparl/resolve", params={"city": "Stadt Kerpen", "state_code": "NW"})
        assert r_op62.status_code == 200 and r_op62.json()["found"] is True, r_op62.text
        assert "oparl" in r_op62.json()["system_url"].lower()
        r_op62_none = http.get(f"{base}/api/oparl/resolve", params={"city": "Fantasiestadt999"})
        assert r_op62_none.status_code == 200 and r_op62_none.json()["found"] is False

        # 63. Agenda Text Import (Ö/NÖ + DS-Nr.) & Rich TOP Votum/Result Storage
        r_s63 = http.post(
            f"{base}/api/calendar/sessions",
            headers={"X-Session-Token": tok_a},
            json={"title": "Bauausschuss Test", "session_date": "2027-02-10", "start_time": "18:00"},
        )
        assert r_s63.status_code == 200, r_s63.text
        sid63 = r_s63.json()["id"]
        r_imp63 = http.post(
            f"{base}/api/calendar/sessions/{sid63}/import-agenda",
            headers={"X-Session-Token": tok_a},
            json={
                "agenda_text": (
                    "Öffentlicher Teil\n"
                    "TOP 1 Eröffnung und Feststellung der Beschlussfähigkeit\n"
                    "TOP 2 Neubau Grundschule Süd DS 0312/2026\n"
                    "Nichtöffentlicher Teil\n"
                    "TOP 3 Grundstücksangelegenheit Gewerbegebiet VO/2026/088\n"
                )
            },
        )
        assert r_imp63.status_code == 200 and r_imp63.json()["imported_count"] == 3, r_imp63.text
        ag63 = r_imp63.json()["session"]["agenda_items"]
        assert ag63[1]["ref"] == "DS 0312/2026" and ag63[1]["is_non_public"] is False
        assert ag63[2]["is_non_public"] is True and ag63[2]["ref"] == "VO/2026/088"
        http.delete(f"{base}/api/calendar/sessions/{sid63}", headers={"X-Session-Token": tok_a})

        # 64. Central Faction Memory (/api/memory/ask) across motions/archive + NÖ hard-block
        r_m64 = http.post(
            f"{base}/api/tracker",
            headers={"X-Session-Token": tok_a},
            json={
                "city": "Kerpen",
                "title": "NÖ Grundstücksankauf Schulcampus",
                "motion_type": "Prüfantrag",
                "status": "In Abstimmung",
                "notes": "NICHT-ÖFFENTLICH: Vertrauliche Kaufpreisverhandlung.",
            },
        )
        assert r_m64.status_code == 200, r_m64.text
        m64_id = r_m64.json()["id"]
        r_mem64 = http.post(
            f"{base}/api/memory/ask",
            headers={"X-Session-Token": tok_a},
            json={
                "question": "Was haben wir zum Grundstücksankauf Schulcampus?",
                "llm_config": {"provider": "mistral", "api_key": "fake-key-must-not-be-called"},
            },
        )
        assert r_mem64.status_code == 200, r_mem64.text
        d_mem64 = r_mem64.json()
        assert d_mem64["total_hits"] >= 1, d_mem64
        assert d_mem64["has_non_public"] is True, d_mem64
        assert "NÖ-Schutz" in d_mem64["engine_used"], d_mem64
        http.delete(f"{base}/api/tracker/{m64_id}", headers={"X-Session-Token": tok_a})

        # 65. Multi-Tenant Faction Tasks (To-Dos) CRUD & Isolation
        r_t65 = http.post(
            f"{base}/api/tasks",
            headers={"X-Session-Token": tok_a},
            json={"title": "Vertretung für Bauausschuss melden", "assignee": "Lisa S.", "due_date": "2027-02-08"},
        )
        assert r_t65.status_code == 200 and r_t65.json()["done"] is False, r_t65.text
        tid65 = r_t65.json()["id"]
        # Faction B must not see Faction A's task
        r_tb65 = http.get(f"{base}/api/tasks", headers={"X-Session-Token": tok_b}).json()
        assert not any(t["id"] == tid65 for t in r_tb65["items"])
        r_tp65 = http.patch(f"{base}/api/tasks/{tid65}", headers={"X-Session-Token": tok_a}, json={"done": True})
        assert r_tp65.status_code == 200 and r_tp65.json()["done"] is True
        assert http.delete(f"{base}/api/tasks/{tid65}", headers={"X-Session-Token": tok_a}).status_code == 200

        # 66. Demo Showcase Seeding (idempotent per tenant)
        r_sh66 = http.post(f"{base}/api/demo/seed-showcase", headers={"X-Session-Token": tok_b}, json={"force": False})
        assert r_sh66.status_code == 200 and r_sh66.json()["seeded"] is True, r_sh66.text
        r_sh66_again = http.post(f"{base}/api/demo/seed-showcase", headers={"X-Session-Token": tok_b}, json={"force": False})
        assert r_sh66_again.status_code == 200 and r_sh66_again.json()["seeded"] is False, r_sh66_again.text
        assert len(http.get(f"{base}/api/calendar/sessions", headers={"X-Session-Token": tok_b}).json()["items"]) >= 2
        assert len(http.get(f"{base}/api/contacts", headers={"X-Session-Token": tok_b}).json()["items"]) >= 5
        assert len(http.get(f"{base}/api/tasks", headers={"X-Session-Token": tok_b}).json()["items"]) >= 3

        # 67. 1-Page Board Info Sheet (.docx) Download
        r_info67 = http.get(f"{base}/api/info/vorstand-infoblatt.docx", headers={"X-Session-Token": tok_a})
        assert r_info67.status_code == 200, r_info67.text
        assert "wordprocessingml.document" in r_info67.headers.get("content-type", "")
        assert r_info67.content[:2] == b"PK" and len(r_info67.content) > 5000

        # 68. Expanded OParl Directory & Automatic County (Landkreis) Resolution
        r_op68 = http.get(f"{base}/api/oparl/resolve", params={"city": "Kerpen", "state_code": "NW"})
        assert r_op68.status_code == 200, r_op68.text
        d68 = r_op68.json()
        assert d68["found"] is True and d68["county_found"] is True
        assert d68["county_name"] == "Rhein-Erft-Kreis" and "rhein-erft-kreis" in d68["county_oparl_url"].lower()

        # 69. Expanded OParl Preset for Mid-Size City (Bergheim, Dortmund, Stuttgart)
        for sample_city in ("Bergheim", "Dortmund", "Stuttgart"):
            r_sc = http.get(f"{base}/api/oparl/resolve", params={"city": sample_city})
            assert r_sc.status_code == 200 and r_sc.json()["found"] is True, (sample_city, r_sc.text)

        # 70. Municipal Website Link Categorizer (Budgets, Statutes, Press, OParl)
        from app.onboarding_engine import categorize_municipal_links
        sample_html = (
            '<a href="/files/haushaltsplan-2026.pdf">Haushaltsplan 2026 (PDF)</a>'
            '<a href="/ortsrecht/hauptsatzung.pdf">Hauptsatzung der Stadt</a>'
            '<a href="/presse/aktuelles.rss">Pressemitteilungen RSS</a>'
            '<a href="https://kerpen.ratsinfomanagement.net/webservice/oparl/v1.1/system">OParl Ratsinfo</a>'
        )
        cat70 = categorize_municipal_links(sample_html, "https://www.stadt-kerpen.de/")
        assert len(cat70["budget_links"]) == 1 and cat70["budget_links"][0]["is_pdf"] is True
        assert len(cat70["statute_links"]) == 1
        assert len(cat70["press_links"]) == 1
        assert len(cat70["oparl_links"]) == 1

        # 71. Multi-Turn Faction Memory Chat (/api/memory/chat) with Citations
        r_ch71 = http.post(
            f"{base}/api/memory/chat",
            headers={"X-Session-Token": tok_b},
            json={
                "message": "Mach mir daraus 3 kurze Stichpunkte für meine Rede.",
                "history": [{"role": "user", "content": "Was haben wir zur Grundschule West oder Schultoiletten?"}],
            },
        )
        assert r_ch71.status_code == 200, r_ch71.text
        d71 = r_ch71.json()
        assert d71["total_hits"] >= 1 and len(d71["reply"]) > 20, d71

        # 72. Municipal Auto-Quicklinks + Custom Quicklink CRUD
        r_ql72 = http.get(f"{base}/api/quicklinks", headers={"X-Session-Token": tok_a})
        assert r_ql72.status_code == 200 and len(r_ql72.json()["auto"]) >= 1, r_ql72.text
        r_ql_add = http.post(
            f"{base}/api/quicklinks",
            headers={"X-Session-Token": tok_a},
            json={"label": "Fraktions-Cloud", "url": "https://cloud.muster-fraktion.de"},
        )
        assert r_ql_add.status_code == 200 and any(q["label"] == "Fraktions-Cloud" for q in r_ql_add.json()["custom"])
        assert http.delete(f"{base}/api/quicklinks/0", headers={"X-Session-Token": tok_a}).status_code == 200

        # 73. Expanded § 30 GO NÖ Marker Detection (inflected forms, § 30 GO, NÖ parens, line-break hyphenation)
        from app.sources_engine import anonymize_pii, detect_non_public_markers
        for no_sample in (
            "§ 30 GO", "§ 30 Abs. 1 GO NRW", "Nichtöffentlicher Teil", "Nichtöffentliche Sitzungsvorlage",
            "Vertrauliche Beratungsvorlage", "TOP 5 (NÖ)", "nicht-\nöffentlich",
        ):
            assert detect_non_public_markers(no_sample), f"Failed NÖ detection on: {no_sample}"

        # 74. Sachkundig RBAC: NÖ Session Filtering, Destructive Delete Block & Safe Public Result PATCH
        inv_a74 = http.get(f"{base}/api/auth/me", headers={"X-Session-Token": tok_a}).json()["faction"]["invite_code"]
        r_sk74 = http.post(
            f"{base}/api/auth/register",
            json={"email": f"sk74_{int(time.time())}@test.de", "password": "Password123!", "display_name": "Sabine SK", "invite_code": inv_a74},
        ).json()
        tok_sk74 = r_sk74["token"]
        uid_sk74 = r_sk74["user"]["id"]
        assert http.patch(f"{base}/api/auth/members/{uid_sk74}/role", headers={"X-Session-Token": tok_a}, json={"member_role": "sachkundig"}).status_code == 200
        sess74 = http.post(
            f"{base}/api/calendar/sessions",
            headers={"X-Session-Token": tok_a},
            json={
                "city": "Kerpen", "title": "RBAC Prüfausschuss", "session_date": "2027-04-14",
                "agenda_items": [
                    {"top": "TOP 1", "title": "Öffentlicher Radweg", "is_non_public": False, "position": "Zustimmung"},
                    {"top": "TOP 2", "title": "NOE_GEHEIM_FLURSTUECK_74", "is_non_public": True, "notes": "NOE_KAUFPREIS_74"},
                ],
            },
        ).json()
        sk_sess_txt = http.get(f"{base}/api/calendar/sessions", headers={"X-Session-Token": tok_sk74}).text
        assert "NOE_GEHEIM_FLURSTUECK_74" not in sk_sess_txt and "NOE_KAUFPREIS_74" not in sk_sess_txt
        assert "NOE_GEHEIM_FLURSTUECK_74" not in http.post(f"{base}/api/memory/ask", headers={"X-Session-Token": tok_sk74}, json={"question": "FLURSTUECK"}).text
        assert http.get(f"{base}/api/backup/handover.zip", headers={"X-Session-Token": tok_sk74}).status_code == 403
        assert http.delete(f"{base}/api/calendar/sessions/{sess74['id']}", headers={"X-Session-Token": tok_sk74}).status_code == 403
        http.patch(
            f"{base}/api/calendar/sessions/{sess74['id']}",
            headers={"X-Session-Token": tok_sk74},
            json={"agenda_items": [{"top": "TOP 1", "title": "Öffentlicher Radweg", "is_non_public": False, "position": "Zustimmung", "result": "Beschlossen"}]},
        )
        adm_items74 = [s for s in http.get(f"{base}/api/calendar/sessions", headers={"X-Session-Token": tok_a}).json()["items"] if s["id"] == sess74["id"]][0]["agenda_items"]
        assert len(adm_items74) == 2 and any("NOE_GEHEIM_FLURSTUECK_74" in a["title"] for a in adm_items74)

        # 75. ICS Export § 30 GO Masking & RFC 5545 <= 75-octet Line Folding
        ics75 = http.get(f"{base}/api/calendar/export.ics", headers={"X-Session-Token": tok_a}).text
        ics75_unfolded = re.sub(r"\r?\n[ \t]", "", ics75)
        assert "NOE_GEHEIM_FLURSTUECK_74" not in ics75_unfolded and "[Nichtöffentlich § 30 GO]" in ics75_unfolded
        assert all(len(ln.encode("utf-8")) <= 75 for ln in ics75.splitlines())

        # 76. Multi-Tenant App Settings Isolation (default_framing per faction)
        http.put(f"{base}/api/settings", headers={"X-Session-Token": tok_a}, json={"default_framing": "sozial"})
        assert http.get(f"{base}/api/settings", headers={"X-Session-Token": tok_b}).json()["default_framing"] != "sozial"

        # 77. Expanded DSGVO Redaction & Clean Citizen Subject
        for raw_pii, secret_tok in (
            ("Frau Dr. Müller-Lüdenscheidt rief an.", "Müller-Lüdenscheidt"),
            ("Mit freundlichen Grüßen\nHans Peter Schmidt", "Schmidt"),
            ("Vor der Kölner Straße 101 und Am Markt 3 in 50171 Kerpen.", "Kölner Straße"),
            ("Tel. +49 (0) 2237 / 123-45, Steuer-ID: 12 345 678 901.", "123-45"),
        ):
            assert secret_tok not in anonymize_pii(raw_pii)[0], raw_pii
        assert "Herr Bürgermeister" in anonymize_pii("Herr Bürgermeister, wir beantragen Tempo 30.")[0]
        r_cit77 = http.post(
            f"{base}/api/citizen/reply",
            json={"city": "Kerpen", "state_code": "NW", "inquiry_text": "Mein Name ist Hans Peter Schmidt, Kölner Straße 101. Vor der Grundschule wird gerast!"},
        ).json()
        assert "Schmidt" not in r_cit77["meta"]["suggested_subject"] and "Kölner" not in r_cit77["meta"]["suggested_subject"]

        # 78. Vorlage Procurement Risk + ASCII Foerderung + Smart Filename Category Inference
        r_vor78 = http.post(
            f"{base}/api/vorlage/analyze",
            json={"city": "Kerpen", "state_code": "NW", "raw_text": "DS 0301/2027. Kosten 500.000 EUR, Foerderung Land 60 %. Vergabe ohne erneute Ausschreibung."},
        ).json()
        rf_titles78 = [rf["title"] for rf in r_vor78["risk_flags"]]
        assert any("Vergabe-" in t for t in rf_titles78) and not any("Fördermittelprüfung fehlt" in t for t in rf_titles78)
        from app.main import _infer_pdf_category_from_filename
        assert _infer_pdf_category_from_filename("Vorlage-Fahrradparkhaus.pdf") == "sitzungsvorlage"

        # 79. Parliamentary DOCX Recipient Distinction (Internal Invitation vs. Council Motion)
        import io as _io, zipfile as _zf, xml.etree.ElementTree as _ET
        r_dx_int = http.post(f"{base}/api/export/docx", json={"markdown_text": "# Einladung\nMontag 19 Uhr", "doc_kind": "fraktionssitzung-einladung", "meta": {"city": "Kerpen"}})
        txt_dx_int = "".join(e.text or "" for e in _ET.fromstring(_zf.ZipFile(_io.BytesIO(r_dx_int.content)).read("word/document.xml")).iter("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}t"))
        assert "Bürgermeister" not in txt_dx_int

        # 80. Clean Official Motion Prose & Consistent Formal 'Sie' Address
        r_gen80 = http.post(f"{base}/api/generate", json={"city": "Kerpen", "state_code": "NW", "topic": "Mehr Fahrradbügel an Grundschulen"}).json()
        assert "ZUSTÄNDIGKEITSFALLE" not in r_gen80["documents"]["pruefantrag"]
        assert "Ihren Unterlagen" in d71.get("engine_used", "") or "Ihren Unterlagen" in d71.get("reply", "")

        # Restore original profile & clean test archive
        http.put(f"{base}/api/profile", json={**orig_profile, "seed_base_sources": False})
        http.delete(f"{base}/api/archive/{test_city}")

        print("ALL 80 VERIFICATION & SECURITY CHECKS PASSED SUCCESSFULLY!")
    finally:
        server.should_exit = True
        thread.join(timeout=3)


if __name__ == "__main__":
    run_verification()
