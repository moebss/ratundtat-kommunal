"""Verwaltungsvorlagen-Prüfmodus ('Vorlage gegenlesen'): Kosten, Fristen, Risiken, Ausschussfragen & Änderungsantrag."""

from __future__ import annotations
import datetime as dt
import re
from typing import Any, Dict, List

from .llm_router import build_system_prompt, call_llm_json, resolve_llm_config
from .municipal_knowledge import BUNDESLAENDER, detect_state_code, resolve_legal_framework
from .profile_context import scan_pages_for_profile
from .ris_indexer import search_archive
from .saas_security import check_and_log_ai_usage, get_current_faction_id
from .sources_engine import anonymize_pii, detect_non_public_markers, extract_pdf_base64
from .storage import get_profile, list_tracked_motions


MONEY_RE = re.compile(
    r"(?:\b\d{1,3}(?:\.\d{3})*(?:,\d{1,2})?\s*(?:€|EUR|Euro|TEUR|T€|Mio\.?\s*€|Mio\.?\s*EUR)\b)",
    re.IGNORECASE,
)
DATE_RE = re.compile(
    r"\b(?:\d{1,2}\.\d{1,2}\.20\d{2}|Q[1-4]\s*/?\s*20\d{2}|(?:Januar|Februar|März|April|Mai|Juni|Juli|August|September|Oktober|November|Dezember)\s+20\d{2})\b"
)
PRODUCT_ACCOUNT_RE = re.compile(
    r"\b(?:Produktkonto|Produktbereich|Haushaltsstelle|Kostenstelle|Investitionsnummer|PSP-Element)\s*[:\-]?\s*([A-Za-z0-9.\-/]{3,24})",
    re.IGNORECASE,
)

COST_KEYWORDS = (
    "folgekosten", "unterhaltung", "personalbedarf", "personalkosten", "abschreibung",
    "überplanmäßig", "außerplanmäßig", "verpflichtungsermächtigung", "eigenanteil",
    "mehrkosten", "kredit", "deckungs", "haushaltsmittel", "finanzielle auswirkungen",
)
DEADLINE_KEYWORDS = (
    "frist", "termin", "bindungsfrist", "stichtag", "spätestens", "bis zum",
    "inkrafttreten", "abruf", "förderzeitraum", "bewilligungszeitraum", "baubeginn", "fertigstellung",
)
DECISION_KEYWORDS = (
    "beschlussvorschlag", "beschlussentwurf", "beschließt", "wird beauftragt",
    "stimmt zu", "nimmt zur kenntnis", "ermächtigt",
)


def _split_sentences(text: str) -> List[str]:
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", text or "") if len(s.strip()) >= 20]


def analyze_vorlage(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Analyze an administration proposal (PDF base64 or pasted text) with page-accurate findings."""
    city = (payload.get("city") or "").strip()
    if not city:
        raise ValueError("Bitte die Kommune / den Landkreis angeben.")

    state_code = detect_state_code(city, payload.get("state_code"))
    if not state_code:
        raise ValueError(f"Bundesland für '{city}' bitte explizit auswählen.")

    state_info = BUNDESLAENDER[state_code]
    council_type = (payload.get("council_type") or state_info["councils"][0]).strip()
    faction_name = (payload.get("faction_name") or "Fraktion vor Ort").strip()
    legal_fw = resolve_legal_framework(state_code, council_type)

    vorlage_title = (payload.get("title") or "").strip()
    vorlage_ref = (payload.get("reference") or "").strip()

    pages: List[Dict[str, Any]] = []
    non_public_markers: List[str] = []
    if bool(payload.get("is_non_public")):
        non_public_markers.append("Nichtöffentlich (§ 30 GO)")
    pii_redacted_total = 0

    pdf_b64 = (payload.get("pdf_base64") or "").strip()
    raw_text = (payload.get("raw_text") or "").strip()

    if pdf_b64:
        filename = (payload.get("filename") or vorlage_title or "Verwaltungsvorlage.pdf").strip()
        pdf_data = extract_pdf_base64(filename, pdf_b64)
        pages = pdf_data["pages"]
        non_public_markers.extend(pdf_data.get("non_public_markers") or [])
        if not vorlage_title:
            vorlage_title = pdf_data["title"]
    elif raw_text:
        non_public_markers.extend(detect_non_public_markers(raw_text))
        cleaned, pii_counts = anonymize_pii(raw_text)
        pii_redacted_total = sum(pii_counts.values())
        pages = [{"page": 1, "text": cleaned}]
        if not vorlage_title:
            vorlage_title = cleaned.splitlines()[0][:100].strip() or "Verwaltungsvorlage"
    else:
        raise ValueError("Bitte entweder eine Verwaltungsvorlage als PDF hochladen oder den Text einfügen.")

    non_public_markers = sorted(set(non_public_markers))
    full_text_lower = " ".join(p["text"].lower() for p in pages)
    full_text_norm = (
        full_text_lower.replace("ä", "ae").replace("ö", "oe").replace("ü", "ue").replace("ß", "ss")
    )

    decision_points: List[Dict[str, Any]] = []
    financial_findings: List[Dict[str, Any]] = []
    deadline_findings: List[Dict[str, Any]] = []
    accounts_found: List[str] = []

    for p in pages:
        pno = int(p["page"])
        text = p["text"]
        for acc in PRODUCT_ACCOUNT_RE.findall(text):
            if acc not in accounts_found:
                accounts_found.append(acc)

        for sent in _split_sentences(text):
            s_low = sent.lower()
            if any(kw in s_low for kw in DECISION_KEYWORDS) and len(decision_points) < 6:
                decision_points.append({"page": pno, "quote": sent[:360]})

            money_hits = MONEY_RE.findall(sent)
            if (money_hits or any(kw in s_low for kw in COST_KEYWORDS)) and len(financial_findings) < 10:
                financial_findings.append(
                    {
                        "page": pno,
                        "amounts": money_hits[:4],
                        "quote": sent[:360],
                    }
                )

            date_hits = DATE_RE.findall(sent)
            if (date_hits or any(kw in s_low for kw in DEADLINE_KEYWORDS)) and len(deadline_findings) < 8:
                deadline_findings.append(
                    {
                        "page": pno,
                        "dates": date_hits[:4],
                        "quote": sent[:360],
                    }
                )

    # Risk / red-flag detection
    risk_flags: List[Dict[str, str]] = []
    if non_public_markers:
        risk_flags.append(
            {
                "severity": "hoch",
                "title": "Nicht-öffentliche Anteile / Verschwiegenheitspflicht erkannt",
                "detail": f"Begriffe gefunden: {', '.join(non_public_markers)}. Inhalte nicht öffentlich zitieren und nicht an externe Cloud-KI senden.",
            }
        )
    if not any(w in full_text_lower for w in ("alternative", "variante", "option", "vergleich")):
        risk_flags.append(
            {
                "severity": "mittel",
                "title": "Keine Alternativen- oder Variantenprüfung erkennbar",
                "detail": "Die Vorlage nennt keine geprüften Handlungsalternativen (z. B. kostengünstigere oder stufenweise Umsetzung).",
            }
        )
    if "folgekosten" in full_text_lower and any(
        w in full_text_lower for w in ("nicht beziffert", "nicht absehbar", "noch nicht", "später", "offen")
    ):
        risk_flags.append(
            {
                "severity": "hoch",
                "title": "Unbezifferte Folgekosten",
                "detail": "Folgekosten werden zwar erwähnt, aber nicht konkret beziffert — kritisch für die mittelfristige Finanzplanung.",
            }
        )
    elif "folgekosten" not in full_text_lower and financial_findings:
        risk_flags.append(
            {
                "severity": "mittel",
                "title": "Laufende Folgekosten / Unterhaltung nicht ausgewiesen",
                "detail": "Es werden zwar Ausgaben genannt, aber keine laufenden Betriebs-, Personal- oder Unterhaltungskosten dargestellt.",
            }
        )
    if not any(w in full_text_lower or w in full_text_norm for w in ("förder", "foerder", "zuschuss", "zuwendung", "kofinanzierung")):
        risk_flags.append(
            {
                "severity": "mittel",
                "title": "Fördermittelprüfung fehlt in der Vorlage",
                "detail": "Die Vorlage enthält keinen Hinweis darauf, ob Landes-, Bundes- oder EU-Förderprogramme geprüft wurden.",
            }
        )
    if any(
        w in full_text_lower or w in full_text_norm
        for w in (
            "ohne erneute ausschreibung",
            "ohne ausschreibung",
            "freihändig",
            "freihaendig",
            "direktvergabe",
            "dringlichkeitsentscheidung",
            "eilentscheidung",
        )
    ):
        risk_flags.append(
            {
                "severity": "hoch",
                "title": "Vergabe- bzw. Dringlichkeitsverfahren kritisch prüfen",
                "detail": "Die Vorlage sieht eine Vergabe ohne reguläre Ausschreibung oder eine Dringlichkeitsentscheidung vor — vergaberechtliche Begründung und Vergleichsangebote im Ausschuss nachfordern.",
            }
        )
    if any(w in full_text_lower or w in full_text_norm for w in ("überplanmäßig", "ueberplanmaessig", "außerplanmäßig", "ausserplanmaessig", "haushaltssicherung")):
        risk_flags.append(
            {
                "severity": "hoch",
                "title": "Über-/außerplanmäßige Ausgabe bzw. Haushaltssicherung betroffen",
                "detail": "Deckungsvorschlag und Zuständigkeit (Kämmerer vs. Hauptausschuss/Rat) besonders genau prüfen.",
            }
        )

    # Abgleich mit dem Fraktionsprofil (Schwerpunkte & rote Linien)
    profile_findings = {"schwerpunkte": [], "red_lines": []}
    if bool(payload.get("use_profile", True)):
        profile_findings = scan_pages_for_profile(get_profile(), pages)
        for rl in profile_findings["red_lines"]:
            risk_flags.insert(
                0,
                {
                    "severity": "hoch",
                    "title": f"Berührt rote Linie der Fraktion: {rl['line']}",
                    "detail": f"[S. {rl['page']}]: {rl['quote']}",
                },
            )

    # Cross-check against local FTS5 archive (Budgets + Prior Council Papers) & Faction's own tracked motions
    archive_query = f"{vorlage_title} {' '.join(accounts_found[:4])} {' '.join(d['quote'][:80] for d in decision_points[:2])}"
    all_archive_hits = search_archive(city=city, query=archive_query, limit=12, include_higher_levels=True)

    budget_comparison: List[Dict[str, Any]] = []
    related_archive: List[Dict[str, Any]] = []
    self_fname = (payload.get("filename") or "").strip().lower()
    self_title_low = (vorlage_title or "").strip().lower()
    for h in all_archive_hits:
        h_title_low = (h.get("title") or "").strip().lower()
        if (self_fname and self_fname in h_title_low) or (len(self_title_low) >= 8 and self_title_low == h_title_low):
            continue
        excerpt = h.get("excerpt") or ""
        if h.get("is_budget") or "haushalt" in (h.get("title") or "").lower():
            if len(budget_comparison) < 4:
                budget_comparison.append(
                    {
                        "title": h.get("title") or "Haushaltsstelle",
                        "publisher": h.get("publisher") or "",
                        "date": h.get("date") or "",
                        "level": h.get("level") or "kommune",
                        "accounts": PRODUCT_ACCOUNT_RE.findall(excerpt)[:4],
                        "amounts": MONEY_RE.findall(excerpt)[:4],
                        "excerpt": excerpt[:320],
                    }
                )
        else:
            if len(related_archive) < 4:
                related_archive.append(h)

    # Match against the faction's own tracked motions (to catch prior motions & admin replies!)
    query_tokens = {
        w.lower()
        for w in re.findall(r"[A-Za-zÄÖÜäöüß0-9]{4,}", f"{vorlage_title} {vorlage_ref}")
        if not w.isdigit()
        and w.lower() not in {"stadt", "gemeinde", "antrag", "vorlage", "beschluss", "verwaltung", "ausschuss", "drucksache", "neubau", "prüfung", "sitzung", "kosten"}
    }
    related_motions: List[Dict[str, Any]] = []
    if query_tokens:
        for tm in list_tracked_motions(city=city):
            hay = f"{tm.get('title', '')} {tm.get('reference', '')} {tm.get('committee', '')} {tm.get('notes', '')}".lower()
            overlap = sum(1 for tok in query_tokens if tok in hay)
            if overlap >= 1:
                related_motions.append(
                    {
                        "id": tm.get("id"),
                        "title": tm.get("title") or "",
                        "motion_type": tm.get("motion_type") or "",
                        "status": tm.get("status") or "",
                        "owner": tm.get("owner") or "",
                        "reference": tm.get("reference") or "",
                        "admin_reply": (tm.get("admin_reply") or "")[:240],
                        "overlap": overlap,
                    }
                )
        related_motions.sort(key=lambda x: -x["overlap"])
        related_motions = related_motions[:4]

    # Build 5 concrete committee questions grounded in extracted pages, budget & prior motions
    questions: List[str] = []
    if financial_findings:
        f0 = financial_findings[0]
        bud_ref = f" (vgl. Haushalt „{budget_comparison[0]['title']}“)" if budget_comparison else ""
        questions.append(
            f"Zu den finanziellen Auswirkungen auf [S. {f0['page']}]{bud_ref}: Wie hoch sind die jährlichen laufenden Folge-, Personal- und Unterhaltungskosten ab dem Folgejahr und über welches Produktkonto erfolgt die dauerhafte Deckung?"
        )
    else:
        questions.append(
            "Die Vorlage weist keine konkreten Kostenbeträge aus: Welche direkten Investitions- sowie laufenden Folgekosten entstehen für den Haushalt und auf welcher Haushaltsstelle werden sie verbucht?"
        )

    questions.append(
        "Welche konkreten Bundes-, Landes- oder EU-Förderprogramme wurden für dieses Vorhaben geprüft — und falls keine Fördermittel beantragt werden, aus welchen konkreten Gründen?"
    )
    questions.append(
        "Welche kostengünstigeren oder schrittweisen Umsetzungsalternativen (z. B. Pilotphase / Priorisierung) wurden verwaltungsintern geprüft und warum wurden sie verworfen?"
    )
    if deadline_findings:
        d0 = deadline_findings[0]
        questions.append(
            f"Zu den Terminen/Fristen auf [S. {d0['page']}]: Welche konkreten Konsequenzen oder Förderverluste drohen bei einer Vertagung um einen Sitzungszyklus, um offene Fragen vorab zu klären?"
        )
    else:
        questions.append(
            "Welcher verbindliche Zeitplan mit Meilensteinen und Berichtsterminen im Fachausschuss ist für die Umsetzung vorgesehen?"
        )

    if related_motions:
        rm0 = related_motions[0]
        questions.append(
            f"Wie berücksichtigt diese Vorlage unseren eigenen Vorgang „{rm0['title']}“ ({rm0['motion_type']}, Status: {rm0['status']}) — werden unsere dortigen Forderungen vollständig umgesetzt?"
        )
    elif related_archive:
        arch0 = related_archive[0]
        questions.append(
            f"Wie verhält sich die vorliegende Vorlage zum früheren Vorgang „{arch0['title']}“ ({arch0['date']}) aus dem Ratsarchiv — werden frühere Beschlüsse dadurch aufgehoben oder ergänzt?"
        )
    else:
        questions.append(
            f"Gibt es frühere Beschlüsse des {council_type} {city} oder der Fachausschüsse zu diesem Gegenstand, die durch die Vorlage berührt oder geändert werden?"
        )

    today_de = dt.date.today().strftime("%d.%m.%Y")
    ref_label = vorlage_ref or vorlage_title
    decision_quote_md = (
        f"> Auszug Verwaltungsvorlage ([S. {decision_points[0]['page']}]): *„{decision_points[0]['quote']}“*"
        if decision_points
        else "> *[OFFEN: Exakte Ziffer des Beschlussvorschlags der Verwaltungsvorlage ergänzen]*"
    )
    fin_summary_md = (
        "\n".join(f"- [S. {f['page']}]: {f['quote']}" for f in financial_findings[:3])
        if financial_findings
        else "- In der Vorlage wurden keine bezifferten Euro-Beträge extrahiert (`[OFFEN: Kostendarstellung durch Kämmerei anfordern]`)."
    )

    amendment_markdown = f"""# Änderungsantrag zur Verwaltungsvorlage ({council_type} {city})

**Antragsteller:** {faction_name} im {council_type} {city}  
**Bezug:** Verwaltungsvorlage „{ref_label}“  
**Datum:** {today_de}  
**Rechtsgrundlage:** {legal_fw['motion_basis']}  
**Betreff:** Ergänzung und Präzisierung des Beschlussvorschlags zu „{vorlage_title}“

---

### Ausgangslage (Bezugsvorlage)

{decision_quote_md}

### Änderungs- und Ergänzungsbeschluss

Der Beschlussvorschlag der Verwaltung zu **„{ref_label}“** wird wie folgt ergänzt:

1. **Transparenz zu Folgekosten & Deckung:** Vor Auftragsvergabe bzw. Mittelabruf legt die Verwaltung dem zuständigen Fachausschuss eine aufgeschlüsselte Übersicht der Investitions- sowie der jährlichen Folgekosten inklusive konkretem Deckungsvorschlag im Haushalt vor (`{', '.join(accounts_found) if accounts_found else '[OFFEN: Produktkonto benennen]'}`).
2. **Verpflichtende Fördermittelprüfung:** Die Verwaltung prüft vor Einsatz eigener Haushaltsmittel sämtliche einschlägigen Landes-, Bundes- und EU-Förderprogramme und berichtet dem Ausschuss über Ergebnis und Antragsfristen.
3. **Varianten- & Wirtschaftlichkeitsvergleich:** Sofern noch nicht erfolgt, stellt die Verwaltung kurz dar, welche Alternativen (inklusive einer gestuften Umsetzung) geprüft wurden.
4. **Umsetzungsbericht:** Die Verwaltung berichtet dem Fachausschuss spätestens sechs Monate nach Beschlussfassung schriftlich über Kostenentwicklung, Zeitplan und Zielerreichung.

---

### Begründung (mit Seitenbelegen aus der Vorlage)

Bei der Durchsicht der Verwaltungsvorlage „{vorlage_title}“ ({len(pages)} Seite(n)) zeigen sich folgende klärungsbedürftige Punkte:

{fin_summary_md}

Die beantragten Ergänzungen stellen sicher, dass der {council_type} auf Basis vollständiger Kosten-, Förder- und Alternativendaten entscheidet ({legal_fw['budget_basis']}).
"""

    # Optional EU-LLM enhancement for committee questions & amendment (TECHNICALLY BLOCKED for non-public / NÖ docs!)
    engine_used = "Lokal (seiten- & quellenbasiert)"
    eff_llm = resolve_llm_config(payload.get("llm_config"), tier="pro")
    provider = eff_llm.get("provider", "local")
    if non_public_markers and provider not in ("local", "ollama"):
        engine_used = "Lokal (NÖ-Schutz aktiv – keine Cloud-KI)"
    elif provider != "local":
        try:
            fid = get_current_faction_id()
            check_and_log_ai_usage(fid, task_kind="vorlage_analyze", provider=provider, model=eff_llm.get("model") or "")
            pages_excerpt = "\n\n".join(f"[S. {p['page']}] {p['text'][:1800]}" for p in pages[:6])
            bud_ctx = "\n".join(
                f"- Haushalt {b['title']} (Konten: {', '.join(b['accounts']) or 'k.A.'}, Beträge: {', '.join(b['amounts']) or 'k.A.'}): {b['excerpt'][:200]}"
                for b in budget_comparison[:3]
            ) or "Keine Haushaltsstellen im Bestand gefunden."
            mot_ctx = "\n".join(
                f"- Eigener Antrag „{rm['title']}“ ({rm['status']}): {rm.get('admin_reply') or 'keine Antwort hinterlegt'}"
                for rm in related_motions[:3]
            ) or "Keine passenden eigenen Anträge."
            sys_p = (
                build_system_prompt("beschlussantrag")
                + "\n\nAUFGABE: Prüfe die Verwaltungsvorlage für eine kommunale Fraktion. "
                "Erfinde KEINE Zahlen oder Fakten. Zitiere nur vorhandene Seiten [S. X]. "
                "Antworte strikt als JSON-Objekt mit 'committee_questions' (Liste aus genau 5 präzisen Rückfragen) "
                "und 'amendment_markdown' (ausformulierter Änderungsantrag als Markdown)."
            )
            usr_p = (
                f"Kommune: {city} ({state_info['name']}, {legal_fw['law_short']}) | Gremium: {council_type} | Fraktion: {faction_name}\n"
                f"Vorlage: {vorlage_title} ({vorlage_ref or 'o. Nr.'})\n"
                f"Erkannte Produktkonten: {', '.join(accounts_found) or 'keine'}\n"
                f"Haushaltsabgleich:\n{bud_ctx}\n"
                f"Eigene frühere Anträge:\n{mot_ctx}\n\n"
                f"AUSZUG VERWALTUNGSVORLAGE:\n{pages_excerpt}"
            )
            llm_out = call_llm_json(eff_llm, sys_p, usr_p, timeout=45)
            if isinstance(llm_out.get("committee_questions"), list) and len(llm_out["committee_questions"]) >= 3:
                questions = [str(q).strip() for q in llm_out["committee_questions"][:5] if str(q).strip()]
            if isinstance(llm_out.get("amendment_markdown"), str) and len(llm_out["amendment_markdown"].strip()) > 120:
                amendment_markdown = llm_out["amendment_markdown"].strip()
            engine_used = f"{provider.upper()} ({eff_llm.get('model') or 'Standard'})"
        except Exception:
            engine_used = "Lokal (Fallback – KI nicht erreichbar)"

    return {
        "meta": {
            "city": city,
            "state_code": state_code,
            "state_name": state_info["name"],
            "council_type": council_type,
            "faction_name": faction_name,
            "law_short": legal_fw["law_short"],
            "title": vorlage_title,
            "reference": vorlage_ref,
            "page_count": len(pages),
            "pii_redacted_count": pii_redacted_total,
            "non_public_markers": non_public_markers,
            "accounts_found": accounts_found,
            "engine_used": engine_used,
            "compare_counts": {
                "budgets": len(budget_comparison),
                "archive": len(related_archive),
                "motions": len(related_motions),
            },
        },
        "decision_points": decision_points,
        "financial_findings": financial_findings,
        "deadline_findings": deadline_findings,
        "risk_flags": risk_flags,
        "profile_findings": profile_findings,
        "budget_comparison": budget_comparison,
        "related_archive": related_archive,
        "related_motions": related_motions,
        "committee_questions": questions,
        "amendment_markdown": amendment_markdown,
    }
