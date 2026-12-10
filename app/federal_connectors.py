"""4-Ebenen-Schnittstellen (Bund-DIP, Landtag, Kreis, Kommune) & Ebenen-Haushaltsverwaltung."""

from __future__ import annotations
import datetime as dt
import json
from typing import Any, Dict, List
from urllib.parse import urlencode

from .municipal_knowledge import (
    BUNDESLAENDER,
    FEDERAL_BASE_SOURCES,
    FEDERAL_LEVELS,
    STATE_BASE_SOURCES,
)
from .ris_connectors import sync_ris_html_to_archive
from .ris_indexer import (
    _conn as _archive_conn,
    bulk_upsert_archive_entries,
    index_pdf_to_archive,
    index_ris_url_to_archive,
    sync_oparl_to_archive,
    upsert_archive_entry,
)
from .sources_engine import extract_pdf_base64, safe_http_get

# Offizieller öffentlicher Test-/Standard-Key der Bundestags-DIP-API (oder eigener Key)
BUNDESTAG_DIP_BASE = "https://search.dip.bundestag.de/api/v1/drucksache"


def fetch_bundestag_dip_papers(
    query: str,
    api_key: str = "",
    limit: int = 8,
    save_to_archive: bool = True,
) -> Dict[str, Any]:
    """Fetch public Bundestag Drucksachen via the official DIP API (SSRF-safe)."""
    key = (api_key or "").strip()
    if not key:
        return {
            "connected": False,
            "level": "bund",
            "count": 0,
            "items": [],
            "message": (
                "Für die Live-Abfrage der Bundestags-DIP-API (search.dip.bundestag.de/api/v1/drucksache) "
                "bitte deinen kostenlosen DIP-API-Key eintragen (oder Bundesdrucksachen/Bundeshaushalt per PDF/URL hinterlegen)."
            ),
        }

    params = {"f.titel": query.strip()} if query.strip() else {}
    url = f"{BUNDESTAG_DIP_BASE}?{urlencode(params)}" if params else BUNDESTAG_DIP_BASE
    headers = {
        "Authorization": f"ApiKey {key}",
        "Accept": "application/json",
        "User-Agent": "RatsPilot-KommunalAgent/1.3",
    }

    try:
        raw, _, _ = safe_http_get(url, headers=headers, timeout=12)
        payload = json.loads(raw.decode("utf-8", errors="replace"))
    except Exception as exc:
        return {
            "connected": False,
            "level": "bund",
            "count": 0,
            "items": [],
            "message": f"Bundestag DIP-API derzeit nicht erreichbar: {exc}",
        }

    docs = (payload.get("documents") or [])[:limit]
    items: List[Dict[str, Any]] = []
    for doc in docs:
        ref = str(doc.get("dokumentnummer") or "BT-Drs.")
        title = str(doc.get("titel") or "Bundestags-Drucksache")
        datum = str(doc.get("datum") or dt.date.today().isoformat())[:10]
        dtype = str(doc.get("drucksachetyp") or "Drucksache")
        fundstelle = doc.get("fundstelle") if isinstance(doc.get("fundstelle"), dict) else {}
        pdf_url = str(fundstelle.get("pdf_url") or "")
        body = f"Bundestag {dtype} {ref} ({datum}): {title}."
        entry = {
            "level": "bund",
            "reference": f"BT-Drs. {ref}",
            "title": title,
            "paper_type": dtype,
            "publisher": "Deutscher Bundestag (DIP API)",
            "url": pdf_url,
            "date": datum,
            "excerpt": body,
        }
        items.append(entry)
        if save_to_archive:
            upsert_archive_entry(
                city="Bund",
                source_type="bund_dip",
                reference=entry["reference"],
                paper_type=dtype,
                title=title,
                publisher=entry["publisher"],
                url=pdf_url,
                doc_date=datum,
                body_text=body,
                page_no=1,
                level="bund",
            )

    return {
        "connected": True,
        "level": "bund",
        "count": len(items),
        "items": items,
        "message": f"{len(items)} Bundestags-Drucksachen über DIP API geladen und indiziert.",
    }


def upload_level_budget_pdf(
    level: str,
    entity_name: str,
    fiscal_year: str,
    filename: str,
    content_base64: str,
) -> Dict[str, Any]:
    """Index EVERY page of a full budget PDF permanently under one of the 4 federal levels in one fast transaction."""
    lvl = level if level in FEDERAL_LEVELS else "kommune"
    extracted = extract_pdf_base64(filename, content_base64)
    pages = extracted.get("pages") or []
    entity = entity_name.strip() or FEDERAL_LEVELS[lvl]["label"]
    year = (fiscal_year or str(dt.date.today().year)).strip()
    batch = [
        {
            "city": entity,
            "source_type": "archive_pdf",
            "reference": f"Haushalt {year} S. {int(p.get('page') or 1)}",
            "paper_type": f"Haushalt {year} ({FEDERAL_LEVELS[lvl]['label']})",
            "title": f"Haushalt {year} – {entity} ({filename})",
            "publisher": f"Aktueller Haushalt {year} · {FEDERAL_LEVELS[lvl]['label']}",
            "url": "",
            "doc_date": f"{year}-01-01",
            "body_text": p.get("text") or "",
            "page_no": int(p.get("page") or 1),
            "level": lvl,
            "is_budget": True,
        }
        for p in pages
    ]
    count = bulk_upsert_archive_entries(batch)
    total_pdf = extracted.get("page_count", count)
    return {
        "level": lvl,
        "entity": entity,
        "fiscal_year": year,
        "indexed_pages": count,
        "total_pdf_pages": total_pdf,
        "message": f"Kompletter Haushalt {year} ({entity}: alle {count} Textseiten von {total_pdf} PDF-Seiten) auf Ebene '{FEDERAL_LEVELS[lvl]['label']}' hinterlegt.",
    }


def list_level_overview(city: str = "", state_code: str = "NW") -> Dict[str, Any]:
    """Return status of stored budgets & parliamentary papers across all 4 federal levels."""
    with _archive_conn() as conn:
        rows = conn.execute(
            """
            SELECT level,
                   COUNT(*) AS total_entries,
                   SUM(CASE WHEN is_budget = 1 THEN 1 ELSE 0 END) AS budget_pages,
                   MAX(indexed_at) AS last_sync
            FROM archive_docs
            GROUP BY level
            """
        ).fetchall()
    by_level = {r["level"]: dict(r) for r in rows}

    levels_out: List[Dict[str, Any]] = []
    for key in ("kommune", "kreis", "land", "bund"):
        meta = FEDERAL_LEVELS[key]
        stats = by_level.get(key) or {"total_entries": 0, "budget_pages": 0, "last_sync": None}
        levels_out.append(
            {
                **meta,
                "total_entries": int(stats["total_entries"] or 0),
                "budget_pages": int(stats["budget_pages"] or 0),
                "last_sync": stats["last_sync"] or "",
            }
        )

    state_name = BUNDESLAENDER.get(state_code.upper(), BUNDESLAENDER["NW"])["name"]
    return {
        "city": city,
        "state_name": state_name,
        "levels": levels_out,
    }


def seed_four_level_sample_budgets(city: str = "Kerpen", state_code: str = "NW") -> Dict[str, Any]:
    """Seed multi-section sample budget chapters across all 4 federal levels so realistic multi-page budgets are visible."""
    c = city.strip() or "Kerpen"
    st = BUNDESLAENDER.get((state_code or "NW").upper(), BUNDESLAENDER["NW"])["name"]
    entries = [
        # Kommune: 4 Teilhaushalte (Seiten 1–4)
        (c, "kommune", 1, "HH 2026 / Produkt 01.01", "Haushalt 2026 (Kommune)", f"Stadthaushalt 2026 {c}",
         f"Teilhaushalt 01 – Innere Verwaltung & Bürgerservice {c}: 480.000 EUR für digitale Terminvergabe, Ratsinformationssystem und Bürgerbüro."),
        (c, "kommune", 2, "HH 2026 / Produkt 03.01", "Haushalt 2026 (Kommune)", f"Stadthaushalt 2026 {c}",
         f"Teilhaushalt 03 – Schulträgeraufgaben & Ganztag {c}: 2,1 Mio. EUR für Sanierung von Grundschulen, Schultoiletten und OGS-Mensaräumen (Kofinanzierung GaFöG)."),
        (c, "kommune", 3, "HH 2026 / Produkt 12.01", "Haushalt 2026 (Kommune)", f"Stadthaushalt 2026 {c}",
         f"Teilhaushalt 12 – Verkehrsflächen & Mobilität {c}: 1,35 Mio. EUR für Gemeindestraßen, Schulwegsicherheit (Tempo 30, Zebrastreifen) und barrierefreie Haltestellen."),
        (c, "kommune", 4, "HH 2026 / Produkt 13.01", "Haushalt 2026 (Kommune)", f"Stadthaushalt 2026 {c}",
         f"Teilhaushalt 13 – Stadtgrün, Spielplätze & Hitzeschutz {c}: 285.000 EUR für Stadtbäume, Entsiegelung und Spielplätze; 65.000 EUR Eigenanteil für Trinkwasserbrunnen und Haltestellen-Verschattung."),
        # Kreis: 2 Teilhaushalte (Seiten 1–2)
        (f"Kreis ({c})", "kreis", 1, "KHH 2026 / Produkt 12.02", "Kreishaushalt 2026 (Kreis)", f"Kreishaushalt 2026 ({c})",
         "Teilhaushalt Verkehr & ÖPNV: 1,4 Mio. EUR für Radweg-Lückenschlüsse an Kreisstraßen sowie 420.000 EUR Zuschuss für barrierefreie ÖPNV-Umsteigepunkte und Schülerverkehr."),
        (f"Kreis ({c})", "kreis", 2, "KHH 2026 / Produkt 06.01", "Kreishaushalt 2026 (Kreis)", f"Kreishaushalt 2026 ({c})",
         "Teilhaushalt Jugend, Soziales & Rettungsdienst: 3,8 Mio. EUR für Jugendhilfe, Kitas im Kreisgebiet und Katastrophenschutz."),
        # Land: 2 Einzelpläne (Seiten 1–2)
        (st, "land", 1, "LHH 2026 / EPl 07", f"Landeshaushalt 2026 ({st})", f"Landeshaushalt {st} 2026",
         f"Landeshaushalt {st} 2026 – Städtebauförderung & Klimaanpassung: Landesmittel für Lebendige Zentren, Entsiegelung und kommunale Klimaanpassungskonzepte."),
        (st, "land", 2, "LHH 2026 / EPl 10", f"Landeshaushalt 2026 ({st})", f"Landeshaushalt {st} 2026",
         f"Landeshaushalt {st} 2026 – Schulbau, Ganztag & Radverkehr: Landeszuweisungen für Ganztagsausbau an Grundschulen (GaFöG) und kommunale Radwege."),
        # Bund: 2 Einzelpläne (Seiten 1–2)
        ("Bund", "bund", 1, "BHH 2026 / BMWSB & BMUV", "Bundeshaushalt 2026 (Bund)", "Bundeshaushalt 2026 – Kommunalförderung",
         "Bundeshaushalt 2026: Bundesfinanzhilfen für Städtebauförderung, DAS-Klimaanpassung (KAnG) und Kommunalrichtlinie (NKI LED-Beleuchtung)."),
        ("Bund", "bund", 2, "BHH 2026 / BMDV & BMFSFJ", "Bundeshaushalt 2026 (Bund)", "Bundeshaushalt 2026 – Kommunalförderung",
         "Bundeshaushalt 2026: Sonderprogramm Stadt und Land (Radverkehr) sowie Bundes-Investitionsprogramm Ganztagsausbau an Grundschulen."),
    ]
    batch = [
        {
            "city": ent,
            "source_type": "demo_archive",
            "reference": ref,
            "paper_type": ptype,
            "title": title,
            "publisher": f"Beispiel-Haushalt 2026 ({FEDERAL_LEVELS[lvl]['label']})",
            "url": "",
            "doc_date": "2026-01-15",
            "body_text": body,
            "page_no": pno,
            "level": lvl,
            "is_budget": True,
        }
        for ent, lvl, pno, ref, ptype, title, body in entries
    ]
    count = bulk_upsert_archive_entries(batch)
    return {"indexed_count": count, "message": f"{count} Haushalts-Kapitel über alle 4 Ebenen (Kommune, Kreis, Land, Bund) hinterlegt."}


def get_profile_starter_pack(city: str, state_code: str) -> List[Dict[str, Any]]:
    """Build a curated, politically neutral list of official base sources & regional newspapers for the user's state."""
    code = (state_code or "NW").upper()
    bl = BUNDESLAENDER.get(code, BUNDESLAENDER["NW"])
    st_pack = STATE_BASE_SOURCES.get(code, STATE_BASE_SOURCES["NW"])
    state_name = bl["name"]
    c = (city or "").strip() or state_name

    items: List[Dict[str, Any]] = [
        {
            "source_type": "base_source",
            "level": "land",
            "entity": state_name,
            "reference": bl["law_short"],
            "paper_type": "Basisquelle · Landesrecht",
            "title": f"{bl['law_title']} (Offizielles Landesrechtsportal)",
            "publisher": f"Landesrecht {state_name}",
            "url": bl["source_url"],
            "excerpt": f"Offizielle Rechtsgrundlage für {c} ({state_name}): Antragsrecht ({bl['motion_basis']}), Fragerecht ({bl['inquiry_basis']}).",
        },
        {
            "source_type": "base_source",
            "level": "land",
            "entity": state_name,
            "reference": "Statistikamt",
            "paper_type": "Basisquelle · Amtliche Statistik",
            "title": st_pack["statistics"][0],
            "publisher": f"Amtliche Landesstatistik ({state_name})",
            "url": st_pack["statistics"][1],
            "excerpt": f"Amtliche Daten für {c} und alle Kommunen in {state_name}: Bevölkerung, Altersstruktur, Kitas, Schulen, Finanzen und Verkehr.",
        },
        {
            "source_type": "base_source",
            "level": "land",
            "entity": state_name,
            "reference": "Förderbank",
            "paper_type": "Basisquelle · Landesförderung",
            "title": st_pack["funding"][0],
            "publisher": f"Landesförderbank ({state_name})",
            "url": st_pack["funding"][1],
            "excerpt": f"Übersicht über zinsgünstige Kredite und Landes-Zuschüsse für Kommunen in {state_name} (Schulbau, Infrastruktur, Klimaanpassung, Wohnen).",
        },
        {
            "source_type": "base_source",
            "level": "land",
            "entity": state_name,
            "reference": "Landtag",
            "paper_type": "Basisquelle · Landtags-Drucksachen",
            "title": st_pack["parliament"][0],
            "publisher": f"Landtag {state_name}",
            "url": st_pack["parliament"][1],
            "excerpt": f"Offizielle Parlamentsdatenbank für Drucksachen, Kleine Anfragen und Landesgesetze mit Auswirkung auf Kommunen in {state_name}.",
        },
    ]

    for m_title, m_url in st_pack.get("media", []):
        items.append(
            {
                "source_type": "media_source",
                "level": "kommune",
                "entity": c,
                "reference": "Regionalpresse",
                "paper_type": "Zeitung / Regionalmedium",
                "title": m_title,
                "publisher": f"Regionalberichterstattung ({state_name})",
                "url": m_url,
                "excerpt": f"Regionale Berichterstattung und Lokalthemen aus {state_name} / Region {c} als Anstoß für kommunalpolitische Recherchen und Anfragen.",
            }
        )

    for fb in FEDERAL_BASE_SOURCES:
        items.append(
            {
                "source_type": "base_source",
                "level": fb["level"],
                "entity": "Bund",
                "reference": "Bundesportal",
                "paper_type": "Basisquelle · Bund",
                "title": fb["title"],
                "publisher": fb["publisher"],
                "url": fb["url"],
                "excerpt": fb["excerpt"],
            }
        )

    return items


def seed_profile_base_sources(city: str, state_code: str) -> Dict[str, Any]:
    """Idempotently store the state's base portals & regional newspapers in the local library."""
    items = get_profile_starter_pack(city=city, state_code=state_code)
    today = dt.date.today().isoformat()
    count = 0
    for it in items:
        ok = upsert_archive_entry(
            city=it["entity"],
            source_type=it["source_type"],
            reference=it["reference"],
            paper_type=it["paper_type"],
            title=it["title"],
            publisher=it["publisher"],
            url=it["url"],
            doc_date=today,
            body_text=it["excerpt"],
            page_no=1,
            level=it["level"],
            is_budget=("haushalt" in it["title"].lower()),
        )
        if ok:
            count += 1
    return {
        "seeded_count": count,
        "items": items,
        "message": f"{count} Basisquellen, Förderportale & Regionalzeitungen für {state_code.upper()} in der Bibliothek hinterlegt.",
    }
