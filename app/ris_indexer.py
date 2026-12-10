"""Lokaler SQLite-FTS5 Volltext-Indexer für kommunale Ratsinformationssysteme, Haushaltspläne & Satzungen."""

from __future__ import annotations
import datetime as dt
import hashlib
import pathlib
import re
import sqlite3
from typing import Any, Dict, List, Optional

from .municipal_knowledge import expand_synonyms
from .saas_security import get_current_faction_id, get_current_tenant
from .sources_engine import (
    STOPWORDS_DE,
    detect_non_public_markers,
    extract_pdf_base64,
    fetch_oparl_pages,
    fetch_url_source,
)

INDEX_DB_PATH = pathlib.Path(__file__).resolve().parent.parent / "data" / "ris_index.db"


def _norm_city(city: str) -> str:
    return re.sub(r"\s+", " ", (city or "").strip().lower())


def _compact_text(text: str) -> str:
    """Trim redundant spaces/blank lines before indexing to save 20-40% storage on large PDFs."""
    t = re.sub(r"[ \t]{2,}", " ", text or "")
    t = re.sub(r"\n{3,}", "\n\n", t)
    return t.strip()


def _conn() -> sqlite3.Connection:
    INDEX_DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(INDEX_DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=NORMAL")
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS archive_docs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            doc_uid TEXT UNIQUE NOT NULL,
            city_norm TEXT NOT NULL,
            city TEXT NOT NULL,
            source_type TEXT NOT NULL,
            reference TEXT NOT NULL,
            paper_type TEXT NOT NULL,
            title TEXT NOT NULL,
            publisher TEXT NOT NULL,
            url TEXT NOT NULL,
            doc_date TEXT NOT NULL,
            page_no INTEGER NOT NULL DEFAULT 1,
            body_text TEXT NOT NULL,
            indexed_at TEXT NOT NULL
        )
        """
    )
    try:
        conn.execute("ALTER TABLE archive_docs ADD COLUMN level TEXT NOT NULL DEFAULT 'kommune'")
    except sqlite3.OperationalError:
        pass
    try:
        conn.execute("ALTER TABLE archive_docs ADD COLUMN is_budget INTEGER NOT NULL DEFAULT 0")
    except sqlite3.OperationalError:
        pass
    try:
        conn.execute("ALTER TABLE archive_docs ADD COLUMN faction_id TEXT NOT NULL DEFAULT 'local-demo'")
    except sqlite3.OperationalError:
        pass
    try:
        conn.execute("ALTER TABLE archive_docs ADD COLUMN is_confidential INTEGER NOT NULL DEFAULT 0")
    except sqlite3.OperationalError:
        pass
    conn.execute(
        """
        CREATE VIRTUAL TABLE IF NOT EXISTS archive_fts USING fts5(
            title,
            reference,
            paper_type,
            body_text,
            content='archive_docs',
            content_rowid='id',
            tokenize='unicode61'
        )
        """
    )
    conn.execute(
        """
        CREATE TRIGGER IF NOT EXISTS archive_docs_ai AFTER INSERT ON archive_docs BEGIN
            INSERT INTO archive_fts(rowid, title, reference, paper_type, body_text)
            VALUES (new.id, new.title, new.reference, new.paper_type, new.body_text);
        END;
        """
    )
    conn.execute(
        """
        CREATE TRIGGER IF NOT EXISTS archive_docs_ad AFTER DELETE ON archive_docs BEGIN
            INSERT INTO archive_fts(archive_fts, rowid, title, reference, paper_type, body_text)
            VALUES ('delete', old.id, old.title, old.reference, old.paper_type, old.body_text);
        END;
        """
    )
    conn.execute(
        """
        CREATE TRIGGER IF NOT EXISTS archive_docs_au AFTER UPDATE ON archive_docs BEGIN
            INSERT INTO archive_fts(archive_fts, rowid, title, reference, paper_type, body_text)
            VALUES ('delete', old.id, old.title, old.reference, old.paper_type, old.body_text);
            INSERT INTO archive_fts(rowid, title, reference, paper_type, body_text)
            VALUES (new.id, new.title, new.reference, new.paper_type, new.body_text);
        END;
        """
    )
    return conn


def upsert_archive_entry(
    city: str,
    source_type: str,
    reference: str,
    paper_type: str,
    title: str,
    publisher: str,
    url: str,
    doc_date: str,
    body_text: str,
    page_no: int = 1,
    doc_uid: Optional[str] = None,
    level: str = "kommune",
    is_budget: bool = False,
    is_confidential: bool = False,
) -> bool:
    """Insert or update one indexed document/page in the FTS5 municipal archive."""
    c_norm = _norm_city(city)
    if not c_norm or not (title or body_text):
        return False

    fid = get_current_faction_id()
    lvl = level if level in ("kommune", "kreis", "land", "bund") else "kommune"
    budget_flag = 1 if is_budget else 0

    body_text = _compact_text(body_text)
    conf_flag = 1 if (is_confidential or bool(detect_non_public_markers(body_text) or detect_non_public_markers(title))) else 0
    raw_uid = doc_uid or hashlib.sha256(
        f"{c_norm}|{lvl}|{source_type}|{reference}|{title}|{page_no}".encode("utf-8")
    ).hexdigest()[:24]
    uid = raw_uid if fid == "local-demo" else f"{fid}|{raw_uid}"
    now = dt.datetime.now().isoformat(timespec="seconds")

    with _conn() as conn:
        existing = conn.execute("SELECT id FROM archive_docs WHERE doc_uid = ?", (uid,)).fetchone()
        if existing:
            conn.execute(
                """
                UPDATE archive_docs
                SET city = ?, source_type = ?, reference = ?, paper_type = ?, title = ?,
                    publisher = ?, url = ?, doc_date = ?, page_no = ?, body_text = ?, indexed_at = ?,
                    level = ?, is_budget = ?, faction_id = ?, is_confidential = ?
                WHERE doc_uid = ?
                """,
                (
                    city.strip(), source_type, reference, paper_type, title,
                    publisher, url, doc_date, page_no, body_text, now, lvl, budget_flag, fid, conf_flag, uid,
                ),
            )
        else:
            conn.execute(
                """
                INSERT INTO archive_docs (
                    doc_uid, city_norm, city, source_type, reference, paper_type,
                    title, publisher, url, doc_date, page_no, body_text, indexed_at, level, is_budget,
                    faction_id, is_confidential
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    uid, c_norm, city.strip(), source_type, reference, paper_type,
                    title, publisher, url, doc_date, page_no, body_text, now, lvl, budget_flag,
                    fid, conf_flag,
                ),
            )
        conn.commit()
    return True


def bulk_upsert_archive_entries(entries: List[Dict[str, Any]]) -> int:
    """Fast single-transaction batch upsert for full multi-hundred-page municipal budget PDFs."""
    if not entries:
        return 0
    fid = get_current_faction_id()
    now = dt.datetime.now().isoformat(timespec="seconds")
    count = 0
    with _conn() as conn:
        for e in entries:
            c_norm = _norm_city(e.get("city", ""))
            title = str(e.get("title") or "")
            body_text = _compact_text(str(e.get("body_text") or ""))
            if not c_norm or not (title or body_text):
                continue
            lvl = e.get("level", "kommune")
            if lvl not in ("kommune", "kreis", "land", "bund"):
                lvl = "kommune"
            budget_flag = 1 if e.get("is_budget") else 0
            conf_flag = 1 if (e.get("is_confidential") or bool(detect_non_public_markers(body_text) or detect_non_public_markers(title))) else 0
            source_type = str(e.get("source_type") or "archive_pdf")
            reference = str(e.get("reference") or "")
            paper_type = str(e.get("paper_type") or "")
            publisher = str(e.get("publisher") or "")
            url = str(e.get("url") or "")
            doc_date = str(e.get("doc_date") or dt.date.today().isoformat())
            page_no = int(e.get("page_no") or 1)
            raw_uid = e.get("doc_uid") or hashlib.sha256(
                f"{c_norm}|{lvl}|{source_type}|{reference}|{title}|{page_no}".encode("utf-8")
            ).hexdigest()[:24]
            uid = raw_uid if fid == "local-demo" else f"{fid}|{raw_uid}"

            existing = conn.execute("SELECT id FROM archive_docs WHERE doc_uid = ?", (uid,)).fetchone()
            if existing:
                conn.execute(
                    """
                    UPDATE archive_docs
                    SET city = ?, source_type = ?, reference = ?, paper_type = ?, title = ?,
                        publisher = ?, url = ?, doc_date = ?, page_no = ?, body_text = ?, indexed_at = ?,
                        level = ?, is_budget = ?, faction_id = ?, is_confidential = ?
                    WHERE doc_uid = ?
                    """,
                    (
                        str(e["city"]).strip(), source_type, reference, paper_type, title,
                        publisher, url, doc_date, page_no, body_text, now, lvl, budget_flag, fid, conf_flag, uid,
                    ),
                )
            else:
                conn.execute(
                    """
                    INSERT INTO archive_docs (
                        doc_uid, city_norm, city, source_type, reference, paper_type,
                        title, publisher, url, doc_date, page_no, body_text, indexed_at, level, is_budget,
                        faction_id, is_confidential
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        uid, c_norm, str(e["city"]).strip(), source_type, reference, paper_type,
                        title, publisher, url, doc_date, page_no, body_text, now, lvl, budget_flag,
                        fid, conf_flag,
                    ),
                )
            count += 1
        conn.commit()
    return count


def index_pdf_to_archive(
    city: str,
    filename: str,
    content_base64: str,
    paper_type: str = "Haushalt / Vorlage (PDF)",
    reference: str = "",
) -> Dict[str, Any]:
    """Index EVERY page of an uploaded PDF permanently into the city's archive in one fast transaction."""
    extracted = extract_pdf_base64(filename, content_base64)
    pages = extracted.get("pages") or []
    is_budget = "haushalt" in f"{filename} {paper_type}".lower()
    batch = [
        {
            "city": city,
            "source_type": "archive_pdf",
            "reference": reference or f"PDF S. {int(p.get('page') or 1)}",
            "paper_type": paper_type,
            "title": extracted["title"],
            "publisher": f"Bibliothek ({city}) – {paper_type}",
            "url": "",
            "doc_date": extracted["date"],
            "body_text": p.get("text") or "",
            "page_no": int(p.get("page") or 1),
            "level": "kommune",
            "is_budget": is_budget,
        }
        for p in pages
    ]
    count = bulk_upsert_archive_entries(batch)
    return {
        "indexed_pages": count,
        "total_pdf_pages": extracted.get("page_count", count),
        "title": extracted["title"],
        "non_public_markers": extracted.get("non_public_markers") or [],
        "message": f"Komplettes PDF '{extracted['title']}' ({count} von {extracted.get('page_count', count)} Seiten mit Text) in der Bibliothek für {city} gespeichert.",
    }


def index_ris_url_to_archive(
    city: str,
    url: str,
    reference: str = "",
    paper_type: str = "RIS-Vorlage / Webseite",
) -> Dict[str, Any]:
    """Fetch a public RIS / SessionNet / SD.NET / PDF URL safely and store it in the FTS5 archive."""
    extracted = fetch_url_source(url)
    pages = extracted.get("pages") or [{"page": 1, "text": extracted.get("excerpt") or ""}]
    count = 0
    for p in pages:
        pno = int(p.get("page") or 1)
        ok = upsert_archive_entry(
            city=city,
            source_type="archive_pdf" if extracted.get("source_type") == "pdf" else "ris_html",
            reference=reference or f"Web S. {pno}",
            paper_type=paper_type,
            title=extracted["title"],
            publisher=extracted["publisher"],
            url=extracted["url"],
            doc_date=extracted["date"],
            body_text=p.get("text") or "",
            page_no=pno,
        )
        if ok:
            count += 1
    return {
        "indexed_pages": count,
        "title": extracted["title"],
        "non_public_markers": extracted.get("non_public_markers") or [],
        "message": f"'{extracted['title']}' ({count} Abschnitt/Seite) im Archiv für {city} gespeichert.",
    }


def sync_oparl_to_archive(
    city: str,
    custom_oparl_url: str = "",
    max_pages: int = 5,
) -> Dict[str, Any]:
    """Pull multiple pages from an OParl endpoint and store all papers in the local FTS5 archive."""
    fetched = fetch_oparl_pages(city=city, custom_oparl_url=custom_oparl_url, max_pages=max_pages)
    if not fetched["connected"]:
        return {"connected": False, "indexed_count": 0, "message": fetched["message"]}

    count = 0
    for item in fetched["items"]:
        name = str(item.get("name") or item.get("title") or "").strip()
        if not name:
            continue
        ref = str(item.get("reference") or "o. Nr.").strip()
        ptype = str(item.get("paperType") or "Drucksache").strip()
        date_str = str(item.get("date") or item.get("modified") or item.get("created") or "")[:10]
        main_file = item.get("mainFile") if isinstance(item.get("mainFile"), dict) else {}
        url = str(main_file.get("accessUrl") or item.get("web") or item.get("id") or "")
        text = str(main_file.get("text") or "")
        body = f"{ptype} {ref} ({date_str}): {name}. {text[:6000]}".strip()

        ok = upsert_archive_entry(
            city=city,
            source_type="oparl_archive",
            reference=ref,
            paper_type=ptype,
            title=f"{ptype} {ref}: {name}".strip(": "),
            publisher=fetched["publisher"],
            url=url,
            doc_date=date_str or dt.date.today().isoformat(),
            body_text=body,
            page_no=1,
            doc_uid=f"oparl:{hashlib.sha256(str(item.get('id') or name).encode('utf-8')).hexdigest()[:20]}",
        )
        if ok:
            count += 1

    return {
        "connected": True,
        "indexed_count": count,
        "pages_fetched": fetched["pages_fetched"],
        "message": f"{count} OParl-Drucksachen über {fetched['pages_fetched']} Seite(n) dauerhaft für {city} indiziert.",
    }


def seed_sample_archive(city: str = "Kerpen") -> Dict[str, Any]:
    """Seed clearly labeled sample municipal archive entries so FTS5 search can be tested offline."""
    c = city.strip() or "Kerpen"
    samples = [
        (
            "DS 0118/2024",
            "Beschlussvorlage (Beispiel-Archiv)",
            f"Klimaanpassungskonzept {c} – Prioritätenliste Hitzeinseln & Trinkwasserbrunnen",
            "2024-09-18",
            f"Der Umweltausschuss der Stadt {c} hat im September 2024 beschlossen, ein Konzept zur Verschattung stark frequentierter Bushaltestellen und zur Aufstellung von mindestens 3 öffentlichen Trinkwasserbrunnen an Markt- und Bahnhofsplätzen zu prüfen. Die Umsetzung stand unter Haushaltsvorbehalt.",
        ),
        (
            "HH 2026 / Produkt 13.01",
            "Haushaltsplan (Beispiel-Archiv)",
            f"Teilhaushalt 13 – Natur- und Landschaftspflege / Stadtgrün {c}",
            "2026-01-15",
            f"Produktkonto 13.01.01 (Öffentliches Grün und Straßenbegleitgrün) weist für das Haushaltsjahr 2026 investive Mittel für Baumneupflanzungen sowie Fördermittel-Kofinanzierungen aus. Verpflichtungsermächtigungen für Haltestellen-Begrünung sind bislang nicht separat veranschlagt.",
        ),
        (
            "DS 0204/2025",
            "Antrag (Beispiel-Archiv)",
            f"Schulwegsicherheit und Tempo-30-Lückenschluss an Grundschulen in {c}",
            "2025-05-14",
            f"Die Verwaltung wurde beauftragt, nach der StVO-Novelle 2024 sämtliche Schulwege im Umkreis von 300 Metern um Grundschulen und Kitas auf fehlende Tempo-30-Abschnitte und Zebrastreifen zu prüfen und mit dem Straßenbaulastträger abzustimmen.",
        ),
        (
            "DS 0089/2025",
            "Mitteilungsvorlage (Beispiel-Archiv)",
            f"Gebäudewirtschaftsbericht Grundschulen & Ganztagsausbau (GaFöG) in {c}",
            "2025-11-04",
            f"Sachstandsbericht des Schulträgers {c} zur Vorbereitung auf den Ganztagsrechtsanspruch ab 2026/2027: Sanierungsbedarf bei Schultoiletten an vier Standorten sowie Erweiterungsbedarf bei Mensa- und Betreuungsräumen. Fördermittel des Bundes-Investitionsprogramms Ganztagsausbau sollen abgerufen werden.",
        ),
        (
            "GeschO § 3 / § 17",
            "Geschäftsordnung (Beispiel-Archiv)",
            f"Geschäftsordnung des Rates {c} – Antragsfristen und Anfragen",
            "2023-03-01",
            f"Anträge von Fraktionen zur Aufnahme in die Tagesordnung müssen spätestens 14 Tage vor der Sitzung schriftlich beim Bürgermeister eingehen. Anfragen zu Angelegenheiten der Gemeinde werden schriftlich oder in der Fragestunde beantwortet.",
        ),
    ]

    count = 0
    for ref, ptype, title, ddate, body in samples:
        ok = upsert_archive_entry(
            city=c,
            source_type="demo_archive",
            reference=ref,
            paper_type=ptype,
            title=title,
            publisher=f"Beispiel-Ratsarchiv ({c}) – Testdaten",
            url="",
            doc_date=ddate,
            body_text=body,
            page_no=1,
        )
        if ok:
            count += 1
    return {"indexed_count": count, "message": f"{count} Beispiel-Drucksachen für {c} in den FTS5-Index geladen."}


def search_archive(
    city: str,
    query: str,
    limit: int = 5,
    level: str = "",
    include_higher_levels: bool = False,
) -> List[Dict[str, Any]]:
    """Run BM25 full-text search (with synonym expansion) in the local SQLite FTS5 archive."""
    c_norm = _norm_city(city)
    if not c_norm and not level:
        return []

    raw_tokens = [
        t.lower()
        for t in re.findall(r"[A-Za-zÄÖÜäöüß0-9]{3,}", query or "")
        if t.lower() not in STOPWORDS_DE
    ]
    tokens = list(dict.fromkeys(expand_synonyms(raw_tokens)))[:18]

    fid = get_current_faction_id()
    role = get_current_tenant().get("member_role", "vorsitz")
    where_parts = ["d.faction_id = ?"]
    params: List[Any] = [fid]
    if role == "sachkundig":
        where_parts.append("d.is_confidential = 0")
    if level and level in ("kommune", "kreis", "land", "bund"):
        where_parts.append("d.level = ?")
        params.append(level)
        if level == "kommune" and c_norm:
            where_parts.append("d.city_norm = ?")
            params.append(c_norm)
    elif include_higher_levels and c_norm:
        where_parts.append("(d.city_norm = ? OR d.level IN ('kreis', 'land', 'bund'))")
        params.append(c_norm)
    elif c_norm:
        where_parts.append("d.city_norm = ?")
        params.append(c_norm)

    where_sql = " AND ".join(where_parts) if where_parts else "1=1"

    with _conn() as conn:
        if not tokens:
            rows = conn.execute(
                f"""
                SELECT d.* FROM archive_docs d
                WHERE {where_sql}
                ORDER BY d.doc_date DESC, d.id DESC
                LIMIT ?
                """,
                (*params, limit),
            ).fetchall()
        else:
            fts_query = " OR ".join(f'"{tok}"*' for tok in tokens)
            rows = conn.execute(
                f"""
                SELECT d.*, bm25(archive_fts) AS rank
                FROM archive_fts f
                JOIN archive_docs d ON d.id = f.rowid
                WHERE {where_sql} AND archive_fts MATCH ?
                ORDER BY rank ASC, d.doc_date DESC
                LIMIT ?
                """,
                (*params, fts_query, limit),
            ).fetchall()

    results: List[Dict[str, Any]] = []
    for r in rows:
        results.append(
            {
                "archive_id": r["id"],
                "level": r["level"] if "level" in r.keys() else "kommune",
                "is_budget": bool(r["is_budget"]) if "is_budget" in r.keys() else False,
                "indexed_at": r["indexed_at"] if "indexed_at" in r.keys() else "",
                "source_type": r["source_type"],
                "reference": r["reference"],
                "paper_type": r["paper_type"],
                "title": f"{r['title']} ({r['reference']})" if r["reference"] and r["reference"] not in r["title"] else r["title"],
                "publisher": r["publisher"],
                "url": r["url"],
                "date": r["doc_date"],
                "page_count": r["page_no"],
                "pages": [{"page": r["page_no"], "text": r["body_text"]}],
                "excerpt": r["body_text"][:500],
            }
        )
    return results


def get_archive_stats(city: Optional[str] = None) -> Dict[str, Any]:
    """Return total indexed document counts globally and for the requested city."""
    fid = get_current_faction_id()
    with _conn() as conn:
        total_all = conn.execute("SELECT COUNT(*) FROM archive_docs WHERE faction_id = ?", (fid,)).fetchone()[0]
        cities_rows = conn.execute(
            "SELECT city, COUNT(*) AS cnt FROM archive_docs WHERE faction_id = ? GROUP BY city_norm ORDER BY cnt DESC LIMIT 20",
            (fid,),
        ).fetchall()
        city_count = 0
        if city:
            city_count = conn.execute(
                "SELECT COUNT(*) FROM archive_docs WHERE faction_id = ? AND city_norm = ?",
                (fid, _norm_city(city)),
            ).fetchone()[0]
    return {
        "total_all": total_all,
        "city_count": city_count,
        "cities": [{"city": r["city"], "count": r["cnt"]} for r in cities_rows],
    }


def list_library(
    city: Optional[str] = None,
    query: str = "",
    source_type: str = "",
    level: str = "",
    only_budgets: bool = False,
    limit: int = 200,
) -> List[Dict[str, Any]]:
    """List indexed documents grouped per document with federal level and budget flags."""
    fid = get_current_faction_id()
    role = get_current_tenant().get("member_role", "vorsitz")
    where = ["faction_id = ?"]
    params: List[Any] = [fid]
    if role == "sachkundig":
        where.append("is_confidential = 0")
    if city and city.strip():
        where.append("city_norm = ?")
        params.append(_norm_city(city))
    if source_type.strip():
        where.append("source_type = ?")
        params.append(source_type.strip())
    if level.strip() and level.strip() in ("kommune", "kreis", "land", "bund"):
        where.append("level = ?")
        params.append(level.strip())
    if only_budgets:
        where.append("is_budget = 1")
    q = (query or "").strip().lower()
    if q:
        where.append("(lower(title) LIKE ? OR lower(reference) LIKE ? OR lower(body_text) LIKE ?)")
        params.extend([f"%{q}%"] * 3)
    where_sql = f"WHERE {' AND '.join(where)}" if where else ""

    with _conn() as conn:
        rows = conn.execute(
            f"""
            SELECT MIN(id) AS first_id, city, city_norm, source_type, title, publisher, url,
                   MIN(level) AS level, MAX(is_budget) AS is_budget, MAX(is_confidential) AS is_confidential,
                   MIN(reference) AS reference, MIN(paper_type) AS paper_type,
                   MIN(doc_date) AS doc_date, COUNT(*) AS pages,
                   SUM(length(body_text)) AS chars, MAX(indexed_at) AS indexed_at
            FROM archive_docs
            {where_sql}
            GROUP BY city_norm, source_type, title, url
            ORDER BY MAX(indexed_at) DESC, MIN(id) DESC
            LIMIT ?
            """,
            (*params, max(1, min(limit, 1000))),
        ).fetchall()
    return [dict(r) for r in rows]


def _doc_rows(conn: sqlite3.Connection, first_id: int) -> List[sqlite3.Row]:
    fid = get_current_faction_id()
    role = get_current_tenant().get("member_role", "vorsitz")
    head = conn.execute(
        "SELECT * FROM archive_docs WHERE id = ? AND faction_id = ?",
        (first_id, fid),
    ).fetchone()
    if not head:
        return []
    if role == "sachkundig" and int(head["is_confidential"] or 0) == 1:
        return []
    return conn.execute(
        """
        SELECT * FROM archive_docs
        WHERE faction_id = ? AND city_norm = ? AND source_type = ? AND title = ? AND url = ?
        ORDER BY page_no ASC, id ASC
        """,
        (fid, head["city_norm"], head["source_type"], head["title"], head["url"]),
    ).fetchall()


def get_library_doc(first_id: int) -> Optional[Dict[str, Any]]:
    with _conn() as conn:
        rows = _doc_rows(conn, first_id)
    if not rows:
        return None
    h = rows[0]
    return {
        "first_id": first_id,
        "city": h["city"],
        "source_type": h["source_type"],
        "title": h["title"],
        "publisher": h["publisher"],
        "url": h["url"],
        "date": h["doc_date"],
        "reference": h["reference"],
        "paper_type": h["paper_type"],
        "page_count": len(rows),
        "pages": [{"page": r["page_no"], "text": r["body_text"]} for r in rows],
    }


def index_manifesto_pdf(
    city: str,
    faction_name: str,
    filename: str,
    content_base64: str,
) -> Dict[str, Any]:
    """Index every page of a faction's election manifesto / coalition agreement PDF into the knowledge base."""
    extracted = extract_pdf_base64(filename, content_base64)
    pages = extracted.get("pages") or []
    fac = (faction_name or "Fraktion").strip()
    batch = [
        {
            "city": city,
            "source_type": "manifesto_pdf",
            "reference": f"Wahlprogramm S. {int(p.get('page') or 1)}",
            "paper_type": "Wahlprogramm / Fraktionsprogramm",
            "title": f"Wahlprogramm {fac} ({filename})",
            "publisher": f"Eigenes Programm · {fac} ({city})",
            "url": "",
            "doc_date": extracted["date"],
            "body_text": p.get("text") or "",
            "page_no": int(p.get("page") or 1),
            "level": "kommune",
            "is_budget": False,
        }
        for p in pages
    ]
    count = bulk_upsert_archive_entries(batch)
    return {
        "indexed_pages": count,
        "total_pdf_pages": extracted.get("page_count", count),
        "title": f"Wahlprogramm {fac} ({filename})",
        "message": f"Wahlprogramm „{filename}“ ({count} Seiten) in eurer Wissensdatenbank gespeichert und mit Anträgen & Vorlagen verknüpft.",
    }


TYPED_DOC_CATEGORIES: Dict[str, Dict[str, str]] = {
    "geschaeftsordnung": {
        "source_type": "satzung_pdf",
        "paper_type": "Hauptsatzung / Geschäftsordnung",
        "ref_prefix": "Satzung/GeschO",
        "label": "Hauptsatzung & Geschäftsordnung",
    },
    "fachkonzept": {
        "source_type": "konzept_pdf",
        "paper_type": "Fachkonzept / Kommunaler Plan",
        "ref_prefix": "Konzept",
        "label": "Fachkonzept / Plan",
    },
    "sitzungsvorlage": {
        "source_type": "vorlage_pdf",
        "paper_type": "Sitzungsvorlage / Tagesordnung",
        "ref_prefix": "Vorlage",
        "label": "Sitzungsvorlage / Tagesordnung",
    },
    "beschluss": {
        "source_type": "beschluss_pdf",
        "paper_type": "Ratsbeschluss / Eigener Antrag",
        "ref_prefix": "Beschluss",
        "label": "Ratsbeschluss / Eigener Antrag",
    },
}


def index_categorized_pdf(
    city: str,
    category: str,
    filename: str,
    content_base64: str,
    level: str = "kommune",
) -> Dict[str, Any]:
    """Index every page of a categorized core municipal PDF (Satzung, Konzept, Vorlage, Beschluss)."""
    cat = (category or "").strip().lower()
    meta = TYPED_DOC_CATEGORIES.get(cat)
    if not meta:
        return index_pdf_to_archive(city=city, filename=filename, content_base64=content_base64)

    lvl = level if level in ("kommune", "kreis", "land", "bund") else "kommune"
    extracted = extract_pdf_base64(filename, content_base64)
    pages = extracted.get("pages") or []
    batch = [
        {
            "city": city,
            "source_type": meta["source_type"],
            "reference": f"{meta['ref_prefix']} S. {int(p.get('page') or 1)}",
            "paper_type": meta["paper_type"],
            "title": extracted["title"],
            "publisher": f"{meta['label']} ({city})",
            "url": "",
            "doc_date": extracted["date"],
            "body_text": p.get("text") or "",
            "page_no": int(p.get("page") or 1),
            "level": lvl,
            "is_budget": False,
        }
        for p in pages
    ]
    count = bulk_upsert_archive_entries(batch)
    return {
        "indexed_pages": count,
        "total_pdf_pages": extracted.get("page_count", count),
        "category": cat,
        "source_type": meta["source_type"],
        "title": extracted["title"],
        "message": f"{meta['label']} „{filename}“ ({count} Seiten) dauerhaft in der Wissensdatenbank gespeichert.",
    }


def get_document_checklist(city: str = "") -> Dict[str, Any]:
    """Return live completion status for the 6 core document categories of a municipal faction."""
    fid = get_current_faction_id()
    c_norm = _norm_city(city)
    with _conn() as conn:
        if c_norm:
            rows = conn.execute(
                """
                SELECT source_type, paper_type, title, is_budget, level, COUNT(*) AS pages
                FROM archive_docs
                WHERE faction_id = ? AND (city_norm = ? OR level IN ('kreis', 'land', 'bund'))
                GROUP BY city_norm, source_type, title, url
                """,
                (fid, c_norm),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT source_type, paper_type, title, is_budget, level, COUNT(*) AS pages
                FROM archive_docs
                WHERE faction_id = ?
                GROUP BY city_norm, source_type, title, url
                """,
                (fid,),
            ).fetchall()

    counts = {k: {"docs": 0, "pages": 0} for k in (
        "haushalt", "wahlprogramm", "geschaeftsordnung", "fachkonzept", "sitzungsvorlage", "beschluss"
    )}

    for r in rows:
        st = (r["source_type"] or "").lower()
        pt = (r["paper_type"] or "").lower()
        tl = (r["title"] or "").lower()
        pg = int(r["pages"] or 1)
        is_b = bool(r["is_budget"])

        if is_b or "haushalt" in pt or "haushaltsplan" in tl:
            counts["haushalt"]["docs"] += 1
            counts["haushalt"]["pages"] += pg
        if st == "manifesto_pdf" or "wahlprogramm" in pt or "koalitionsvertrag" in tl:
            counts["wahlprogramm"]["docs"] += 1
            counts["wahlprogramm"]["pages"] += pg
        if st == "satzung_pdf" or "geschäftsordnung" in pt or "hauptsatzung" in pt or "geschäftsordnung" in tl or "hauptsatzung" in tl:
            counts["geschaeftsordnung"]["docs"] += 1
            counts["geschaeftsordnung"]["pages"] += pg
        if st == "konzept_pdf" or any(k in tl for k in ("konzept", "schulentwicklungsplan", "mobilitätsplan", "klimaschutz", "bedarfsplan", "flächennutzungsplan")):
            counts["fachkonzept"]["docs"] += 1
            counts["fachkonzept"]["pages"] += pg
        if st in ("vorlage_pdf", "ris_html") or "vorlage" in pt or "tagesordnung" in tl:
            counts["sitzungsvorlage"]["docs"] += 1
            counts["sitzungsvorlage"]["pages"] += pg
        if st in ("beschluss_pdf", "oparl_archive", "demo_archive") or "beschluss" in pt or "antrag" in pt:
            counts["beschluss"]["docs"] += 1
            counts["beschluss"]["pages"] += pg

    definitions = [
        {
            "id": "haushalt",
            "title": "Haushaltsplan & Stellenplan",
            "why": "Enthält alle Investitionen, Zuschüsse, Produktkonten und Personalstellen — unverzichtbar für Deckungsvorschläge und Änderungsanträge.",
            "example": "z. B. Haushaltsplan 2026 der Stadt oder des Landkreises (alle Seiten werden komplett eingelesen)",
            "priority": "Sehr wichtig",
        },
        {
            "id": "wahlprogramm",
            "title": "Wahlprogramm / Koalitionsvertrag",
            "why": "Eure eigenen Ziele, Versprechen und roten Linien — damit Anträge und Reden immer zu eurer politischen Linie passen.",
            "example": "z. B. Kommunalwahlprogramm, Kooperationsvereinbarung oder Fraktions-Leitbild als PDF",
            "priority": "Sehr wichtig",
        },
        {
            "id": "geschaeftsordnung",
            "title": "Hauptsatzung & Geschäftsordnung",
            "why": "Regelt Antragsfristen, Redezeiten, Ausschusszuständigkeiten, Fragestunden und wann ein Dringlichkeitsantrag zulässig ist.",
            "example": "z. B. Geschäftsordnung des Rates, Hauptsatzung oder Zuständigkeitsordnung",
            "priority": "Wichtig",
        },
        {
            "id": "fachkonzept",
            "title": "Fachkonzepte & kommunale Pläne",
            "why": "Liefert belastbare Zahlen und Prioritäten der Verwaltung, auf die ihr euch in Anträgen direkt berufen könnt.",
            "example": "z. B. Schulentwicklungsplan, Klimaschutzkonzept, Radverkehrskonzept, Feuerwehrbedarfsplan",
            "priority": "Wichtig",
        },
        {
            "id": "sitzungsvorlage",
            "title": "Aktuelle Tagesordnung & Sitzungsvorlagen",
            "why": "Die konkreten Beschlussvorschläge der Verwaltung für die nächste Rats- oder Ausschusssitzung.",
            "example": "z. B. Einladung/Tagesordnung oder einzelne Verwaltungsvorlagen als PDF",
            "priority": "Für Sitzungen",
        },
        {
            "id": "beschluss",
            "title": "Bisherige Anträge & Ratsbeschlüsse",
            "why": "Verhindert Doppelanträge und zeigt sofort, welche früheren Beschlüsse die Verwaltung noch nicht umgesetzt hat.",
            "example": "z. B. Niederschrift der letzten Ratssitzung, eigene frühere Anträge oder Ratsinfo-Import",
            "priority": "Hilfreich",
        },
    ]

    items = []
    done_count = 0
    for d in definitions:
        c_info = counts[d["id"]]
        is_done = c_info["docs"] > 0
        if is_done:
            done_count += 1
        items.append({
            **d,
            "done": is_done,
            "doc_count": c_info["docs"],
            "page_count": c_info["pages"],
        })

    total = len(items)
    return {
        "city": city,
        "completed_count": done_count,
        "total_count": total,
        "percent": round((done_count / total) * 100) if total else 0,
        "items": items,
    }


def find_related_library_docs(first_id: int, limit: int = 6) -> List[Dict[str, Any]]:
    """Find cross-linked documents in the knowledge base (e.g. Manifesto <-> Budget <-> Council Papers)."""
    doc = get_library_doc(first_id)
    if not doc:
        return []
    sample_text = f"{doc['title']} " + " ".join(p["text"][:400] for p in (doc.get("pages") or [])[:3])
    words = [
        w.lower()
        for w in re.findall(r"[A-Za-zÄÖÜäöüß]{4,}", sample_text)
        if w.lower() not in STOPWORDS_DE
    ]
    # Pick top frequent meaningful terms from this document
    freq: Dict[str, int] = {}
    for w in words:
        freq[w] = freq.get(w, 0) + 1
    top_terms = [w for w, _ in sorted(freq.items(), key=lambda x: -x[1])[:8]]
    if not top_terms:
        return []

    hits = search_archive(
        city=doc["city"],
        query=" ".join(top_terms),
        limit=limit * 3,
        include_higher_levels=True,
    )
    related: List[Dict[str, Any]] = []
    seen_titles = {doc["title"].strip().lower()}
    for h in hits:
        t_low = (h.get("title") or "").split(" (")[0].strip().lower()
        if not t_low or t_low in seen_titles:
            continue
        seen_titles.add(t_low)
        related.append(
            {
                "first_id": h.get("archive_id"),
                "title": h["title"],
                "source_type": h["source_type"],
                "level": h.get("level", "kommune"),
                "is_budget": h.get("is_budget", False),
                "date": h.get("date", ""),
                "excerpt": h.get("excerpt", "")[:220],
            }
        )
        if len(related) >= limit:
            break
    return related


def delete_library_doc(first_id: int) -> int:
    with _conn() as conn:
        rows = _doc_rows(conn, first_id)
        ids = [r["id"] for r in rows]
        for i in ids:
            conn.execute("DELETE FROM archive_docs WHERE id = ?", (i,))
        conn.commit()
    return len(ids)


def save_draft_to_library(
    city: str,
    title: str,
    doc_kind: str,
    markdown_text: str,
    faction_name: str = "Fraktion vor Ort",
) -> Dict[str, Any]:
    """Save a single generated/edited motion draft or idea cleanly into the cross-linked library."""
    t_clean = (title or "").strip()
    body = _compact_text(markdown_text)
    if not t_clean or not body:
        raise ValueError("Bitte Titel und Text angeben, um den Entwurf in der Bibliothek zu speichern.")
    kind_labels = {
        "pruefantrag": "Prüfantrag",
        "anfrage": "Anfrage",
        "beschlussantrag": "Beschlussantrag",
        "oeffentlichkeit": "Presse & Rede",
        "idee": "Antragsidee",
    }
    label = kind_labels.get((doc_kind or "").lower(), doc_kind or "Entwurf")
    today = dt.date.today().isoformat()
    ok = upsert_archive_entry(
        city=city or "Kommune",
        source_type="beschluss_pdf",
        reference=f"Entwurf · {label}",
        paper_type=f"Eigener Entwurf ({label})",
        title=f"{label}: {t_clean}",
        publisher=f"{faction_name or 'Fraktion'} ({city or 'Kommune'})",
        url="",
        doc_date=today,
        body_text=body[:12000],
        page_no=1,
        level="kommune",
        is_budget=False,
    )
    return {
        "saved": bool(ok),
        "title": f"{label}: {t_clean}",
        "message": f"„{label}: {t_clean}“ dauerhaft in eurer Bibliothek gespeichert (mit Querverweisen durchsuchbar).",
    }


def clear_city_archive(city: str) -> int:
    fid = get_current_faction_id()
    c_norm = _norm_city(city)
    with _conn() as conn:
        cur = conn.execute("DELETE FROM archive_docs WHERE faction_id = ? AND city_norm = ?", (fid, c_norm))
        conn.commit()
        return cur.rowcount
