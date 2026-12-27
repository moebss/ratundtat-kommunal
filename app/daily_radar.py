"""Automatisiertes Tages-Radar & Multi-Ebenen-Briefing (Kommune, Kreis, Land, Bund) mit Hintergrund-Scheduler."""

from __future__ import annotations
import datetime as dt
import html as html_lib
import json
import pathlib
import re
import sqlite3
import threading
import time
import urllib.parse
import xml.etree.ElementTree as ET
from typing import Any, Dict, List, Optional

from .federal_connectors import fetch_bundestag_dip_papers
from .municipal_knowledge import (
    BUNDESLAENDER,
    FEDERAL_LEVELS,
    classify_policy_domain,
    detect_state_code,
    get_domain_measures,
)
from .ris_connectors import sync_ris_html_to_archive
from .saas_security import get_current_faction_id
from .ris_indexer import search_archive, sync_oparl_to_archive
from .sources_engine import safe_http_get, validate_public_url
from .storage import get_profile, list_tracked_motions

RADAR_DB_PATH = pathlib.Path(__file__).resolve().parent.parent / "data" / "ratspilot.db"
_SCHEDULER_STARTED = False
_SCHEDULER_LOCK = threading.Lock()


def _conn() -> sqlite3.Connection:
    RADAR_DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(RADAR_DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS radar_config (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            enabled INTEGER NOT NULL DEFAULT 0,
            run_time TEXT NOT NULL DEFAULT '07:30',
            topics_csv TEXT NOT NULL DEFAULT '',
            oparl_url TEXT NOT NULL DEFAULT '',
            ris_html_url TEXT NOT NULL DEFAULT '',
            bund_dip_key TEXT NOT NULL DEFAULT '',
            last_run_date TEXT NOT NULL DEFAULT '',
            updated_at TEXT NOT NULL DEFAULT ''
        )
        """
    )
    try:
        conn.execute("ALTER TABLE radar_config ADD COLUMN webhook_url TEXT NOT NULL DEFAULT ''")
    except sqlite3.OperationalError:
        pass
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS daily_briefings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT NOT NULL,
            briefing_date TEXT NOT NULL,
            city TEXT NOT NULL,
            topics_count INTEGER NOT NULL DEFAULT 0,
            payload_json TEXT NOT NULL
        )
        """
    )
    try:
        conn.execute("ALTER TABLE daily_briefings ADD COLUMN faction_id TEXT NOT NULL DEFAULT 'local-demo'")
    except sqlite3.OperationalError:
        pass
    return conn


DEFAULT_RADAR_CONFIG: Dict[str, Any] = {
    "enabled": False,
    "run_time": "07:30",
    "topics_csv": "",
    "oparl_url": "",
    "ris_html_url": "",
    "bund_dip_key": "",
    "webhook_url": "",
    "last_run_date": "",
    "updated_at": "",
}


def get_radar_config(mask_secrets: bool = False) -> Dict[str, Any]:
    with _conn() as conn:
        row = conn.execute("SELECT * FROM radar_config WHERE id = 1").fetchone()
        if not row:
            d = dict(DEFAULT_RADAR_CONFIG)
        else:
            d = dict(row)
            d.pop("id", None)
            d["enabled"] = bool(d.get("enabled"))
    d["has_bund_dip_key"] = bool((d.get("bund_dip_key") or "").strip())
    d["has_webhook_url"] = bool((d.get("webhook_url") or "").strip())
    if mask_secrets:
        d["bund_dip_key"] = ""
        d["webhook_url"] = ""
    return d


def save_radar_config(data: Dict[str, Any]) -> Dict[str, Any]:
    now = dt.datetime.now().isoformat(timespec="seconds")
    cur = get_radar_config(mask_secrets=False)
    merged = {**cur, **{k: v for k, v in data.items() if k in DEFAULT_RADAR_CONFIG}}
    # Preserve existing secrets if UI sent empty string without explicit clear flag
    if not str(data.get("bund_dip_key") or "").strip() and not data.get("clear_bund_dip_key"):
        merged["bund_dip_key"] = cur.get("bund_dip_key", "")
    if not str(data.get("webhook_url") or "").strip() and not data.get("clear_webhook_url"):
        merged["webhook_url"] = cur.get("webhook_url", "")
    elif str(data.get("webhook_url") or "").strip():
        validate_public_url(str(data["webhook_url"]).strip())
    run_time = str(merged.get("run_time") or "07:30").strip()
    if not re.match(r"^([01]\d|2[0-3]):[0-5]\d$", run_time):
        raise ValueError("Bitte geben Sie eine gültige Uhrzeit zwischen 00:00 und 23:59 an (z. B. 07:30).")
    merged["run_time"] = run_time
    merged["enabled"] = bool(merged.get("enabled"))
    merged["updated_at"] = now

    with _conn() as conn:
        conn.execute(
            """
            INSERT INTO radar_config (
                id, enabled, run_time, topics_csv, oparl_url, ris_html_url, bund_dip_key, webhook_url, last_run_date, updated_at
            )
            VALUES (1, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                enabled = excluded.enabled,
                run_time = excluded.run_time,
                topics_csv = excluded.topics_csv,
                oparl_url = excluded.oparl_url,
                ris_html_url = excluded.ris_html_url,
                bund_dip_key = excluded.bund_dip_key,
                webhook_url = excluded.webhook_url,
                last_run_date = excluded.last_run_date,
                updated_at = excluded.updated_at
            """,
            (
                1 if merged["enabled"] else 0,
                merged["run_time"],
                str(merged.get("topics_csv") or "").strip(),
                str(merged.get("oparl_url") or "").strip(),
                str(merged.get("ris_html_url") or "").strip(),
                str(merged.get("bund_dip_key") or "").strip(),
                str(merged.get("webhook_url") or "").strip(),
                str(merged.get("last_run_date") or "").strip(),
                now,
            ),
        )
        conn.commit()
    return get_radar_config(mask_secrets=True)


def send_briefing_webhook(briefing: Dict[str, Any], override_url: str = "") -> Dict[str, Any]:
    """Send a compact daily briefing summary to a configured Slack/Discord/n8n/Mattermost webhook (SSRF-safe)."""
    cfg = get_radar_config(mask_secrets=False)
    target = (override_url or cfg.get("webhook_url") or "").strip()
    if not target:
        raise ValueError("Keine Webhook-URL konfiguriert. Bitte zuerst im Tages-Radar hinterlegen.")
    safe_url = validate_public_url(target)

    meta = briefing.get("meta") or {}
    lines = [
        f"**RatsPilot Tages-Briefing ({meta.get('city', '')} · {meta.get('briefing_date', '')})**",
        f"Neue Treffer seit letztem Briefing: {meta.get('new_hits_count', 0)}",
    ]
    for imp in (briefing.get("impulses") or [])[:5]:
        sm = imp.get("suggested_measure") or {}
        lines.append(f"• {imp.get('topic')}: {sm.get('title') or imp.get('committee')}")
    summary_text = "\n".join(lines)[:1900]

    resp = __import__("requests").post(
        safe_url,
        json={"text": summary_text, "content": summary_text, "briefing_id": briefing.get("id")},
        timeout=10,
    )
    resp.raise_for_status()
    return {"sent": True, "status_code": resp.status_code, "message": "Tages-Briefing erfolgreich an Webhook gesendet."}


STATE_NEWS_RSS: Dict[str, tuple[str, str]] = {
    "BW": ("SWR Aktuell Baden-Württemberg", "https://www.swr.de/~rss/swraktuell/swraktuell-bw-100.xml"),
    "BY": ("BR24 Bayern", "https://www.br.de/nachrichten/feed/rss/bayern"),
    "BE": ("rbb24 Berlin", "https://www.rbb24.de/aktuell/index.xml/feed=rss.xml"),
    "BB": ("rbb24 Brandenburg", "https://www.rbb24.de/brandenburg/index.xml/feed=rss.xml"),
    "HB": ("buten un binnen Bremen", "https://www.butenunbinnen.de/feed/rss/index.xml"),
    "HH": ("NDR Hamburg", "https://www.ndr.de/nachrichten/hamburg/index-rss.xml"),
    "HE": ("hessenschau", "https://www.hessenschau.de/index.rss"),
    "MV": ("NDR Mecklenburg-Vorpommern", "https://www.ndr.de/nachrichten/mecklenburg-vorpommern/index-rss.xml"),
    "NI": ("NDR Niedersachsen", "https://www.ndr.de/nachrichten/niedersachsen/index-rss.xml"),
    "NW": ("WDR Aktuell NRW", "https://www1.wdr.de/uebersicht-100.feed"),
    "RP": ("SWR Aktuell Rheinland-Pfalz", "https://www.swr.de/~rss/swraktuell/swraktuell-rp-100.xml"),
    "SL": ("SR.de Saarland", "https://www.sr.de/sr/home/nachrichten/index~rss.xml"),
    "SN": ("MDR Sachsen", "https://www.mdr.de/nachrichten/sachsen/index-rss.xml"),
    "ST": ("MDR Sachsen-Anhalt", "https://www.mdr.de/nachrichten/sachsen-anhalt/index-rss.xml"),
    "SH": ("NDR Schleswig-Holstein", "https://www.ndr.de/nachrichten/schleswig-holstein/index-rss.xml"),
    "TH": ("MDR Thüringen", "https://www.mdr.de/nachrichten/thueringen/index-rss.xml"),
}

MUNICIPAL_NEWS_KEYWORDS = (
    "stadtrat", "gemeinderat", "kreistag", "bürgermeister", "landrat", "kommune", "haushalt",
    "schule", "kita", "grundschule", "verkehr", "bus", "bahn", "radweg", "tempo 30", "straße",
    "brücke", "bau", "wohnen", "miete", "klima", "hitze", "hochwasser", "feuerwehr", "pflege",
    "krankenhaus", "sport", "verein", "gebühren", "grundsteuer", "energie", "wärme", "digital",
    "sicherheit", "ordnungsamt", "polizei", "innenstadt", "spielplatz", "park", "grünfläche",
)


def _strip_html(text: str) -> str:
    cleaned = re.sub(r"<[^>]+>", " ", text or "")
    cleaned = html_lib.unescape(cleaned)
    return re.sub(r"\s+", " ", cleaned).strip()


def _parse_rss_xml(xml_text: str, default_source: str) -> List[Dict[str, str]]:
    items: List[Dict[str, str]] = []
    try:
        root = ET.fromstring(xml_text)
    except Exception:
        return []

    # RSS 2.0 <item>
    for el in root.findall(".//item"):
        raw_title = (el.findtext("title") or "").strip()
        link = (el.findtext("link") or "").strip()
        pub = (el.findtext("pubDate") or el.findtext("date") or "").strip()
        desc = _strip_html(el.findtext("description") or "")
        src_el = el.find("source")
        source_name = (src_el.text.strip() if (src_el is not None and src_el.text) else "") or default_source
        # Google News titles often end with " - Zeitungsname"
        title = raw_title
        if " - " in raw_title and source_name == default_source:
            parts = raw_title.rsplit(" - ", 1)
            if len(parts[0]) >= 12 and len(parts[1]) <= 60:
                title = parts[0].strip()
                source_name = parts[1].strip()
        if title:
            items.append({
                "title": title[:180],
                "url": link,
                "source": source_name[:80],
                "published_at": pub[:32],
                "summary": desc[:260],
            })

    # Atom <entry>
    if not items:
        ns = {"a": "http://www.w3.org/2005/Atom"}
        for el in root.findall(".//a:entry", ns) or root.findall(".//entry"):
            title = _strip_html(el.findtext("a:title", "", ns) or el.findtext("title") or "")
            link_el = el.find("a:link", ns) or el.find("link")
            link = (link_el.attrib.get("href", "") if link_el is not None else "").strip()
            pub = (el.findtext("a:updated", "", ns) or el.findtext("updated") or "").strip()
            desc = _strip_html(el.findtext("a:summary", "", ns) or el.findtext("summary") or "")
            if title:
                items.append({
                    "title": title[:180],
                    "url": link,
                    "source": default_source[:80],
                    "published_at": pub[:32],
                    "summary": desc[:260],
                })
    return items


def fetch_local_news_items(
    city: str,
    state_code: str = "NW",
    custom_rss_url: str = "",
    max_items: int = 6,
) -> Dict[str, Any]:
    """Fetch current local & regional newspaper/broadcaster headlines via public RSS feeds."""
    feeds: List[tuple[str, str]] = []
    if custom_rss_url and custom_rss_url.strip():
        feeds.append(("Eigener Zeitungs-Feed", custom_rss_url.strip()))

    c_clean = (city or "").strip()
    state_name = BUNDESLAENDER.get(state_code, BUNDESLAENDER["NW"])["name"]
    county_name = ""
    try:
        from .municipal_knowledge import resolve_county_for_city
        cm = resolve_county_for_city(c_clean, state_code)
        county_name = str(cm.get("county_name") or "")
    except Exception:
        pass
    if c_clean:
        q_local = urllib.parse.quote_plus(f'"{c_clean}" (Stadtrat OR Gemeinderat OR Haushalt OR Schule OR Verkehr OR Bauausschuss)')
        feeds.append((f"Lokalpresse ({c_clean})", f"https://news.google.com/rss/search?q={q_local}&hl=de&gl=DE&ceid=DE:de"))
    if county_name and county_name.lower() != c_clean.lower():
        q_cnty = urllib.parse.quote_plus(f'"{county_name}" (Kreistag OR Haushalt OR ÖPNV OR Schule)')
        feeds.append((f"Kreis-News ({county_name})", f"https://news.google.com/rss/search?q={q_cnty}&hl=de&gl=DE&ceid=DE:de"))

    state_feed = STATE_NEWS_RSS.get(state_code)
    if state_feed:
        feeds.append(state_feed)

    collected: List[Dict[str, str]] = []
    feeds_ok: List[str] = []
    feeds_failed: List[str] = []
    seen_titles = set()
    rss_headers = {"User-Agent": "RatUndTat-Kommunal/1.6 (+RSS-Lokalradar)", "Accept": "application/rss+xml,application/xml,text/xml,*/*"}

    for label, url in feeds:
        try:
            raw_bytes, _, _ = safe_http_get(url, headers=rss_headers, timeout=6, max_bytes=1_500_000)
            parsed = _parse_rss_xml(raw_bytes.decode("utf-8", errors="replace"), default_source=label)
            if parsed:
                feeds_ok.append(label)
                for it in parsed[:15]:
                    key = re.sub(r"[^a-z0-9äöüß]+", "", it["title"].lower())[:60]
                    if not key or key in seen_titles:
                        continue
                    seen_titles.add(key)
                    collected.append(it)
        except Exception:
            feeds_failed.append(label)

    # Rank items: city mention + municipal policy relevance first
    c_low = c_clean.lower()

    def _score(item: Dict[str, str]) -> int:
        blob = f"{item['title']} {item['summary']}".lower()
        sc = 0
        if c_low and c_low in blob:
            sc += 5
        for kw in MUNICIPAL_NEWS_KEYWORDS:
            if kw in blob:
                sc += 2
        return sc

    collected.sort(key=_score, reverse=True)
    top = collected[: max(1, min(max_items, 10))]
    note = (
        f"{len(top)} tagesaktuelle Meldungen aus {', '.join(feeds_ok)} geladen."
        if top
        else "Aktuell konnten keine Live-Nachrichten geladen werden (z. B. ohne Internetverbindung). Ihre gespeicherten Themen und Unterlagen wurden normal ausgewertet."
    )
    return {
        "items": top,
        "feeds_ok": feeds_ok,
        "feeds_failed": feeds_failed,
        "note": note,
    }


def _resolve_radar_topics(cfg: Dict[str, Any], profile: Dict[str, Any], override_topics: Optional[List[str]] = None) -> List[str]:
    if override_topics:
        cleaned = [t.strip() for t in override_topics if t and t.strip()]
        if cleaned:
            return cleaned[:8]
    if cfg.get("topics_csv"):
        cleaned = [t.strip() for t in cfg["topics_csv"].split(",") if t.strip()]
        if cleaned:
            return cleaned[:8]
    ext = (profile or {}).get("extended") or {}
    schwerpunkte = [s.get("topic", "").strip() for s in (ext.get("schwerpunkte") or []) if s.get("topic")]
    if schwerpunkte:
        return schwerpunkte[:8]
    return [
        "Hitzeschutz & Trinkwasserbrunnen",
        "Schulwegsicherheit & Tempo 30",
        "Ganztagsausbau & Grundschulen",
    ]


def run_daily_radar(
    city_override: str = "",
    topics_override: Optional[List[str]] = None,
    sync_live: bool = False,
    include_news: bool = True,
    custom_rss_url: str = "",
) -> Dict[str, Any]:
    """Generate a daily multi-level topic briefing with live local newspaper headlines, motion impulses, budget hits, and overdue items."""
    cfg = get_radar_config()
    profile = get_profile()
    city = (city_override or profile.get("city") or "Kerpen").strip()
    state_code = detect_state_code(city, profile.get("state_code")) or "NW"
    state_name = BUNDESLAENDER[state_code]["name"]
    faction_name = profile.get("faction_name") or "Ratsfraktion vor Ort"
    topics = _resolve_radar_topics(cfg, profile, topics_override)

    sync_log: List[str] = []
    if sync_live:
        if cfg.get("oparl_url"):
            res = sync_oparl_to_archive(city=city, custom_oparl_url=cfg["oparl_url"], max_pages=2)
            sync_log.append(f"OParl: {res.get('message')}")
        if cfg.get("ris_html_url"):
            try:
                res = sync_ris_html_to_archive(city=city, url=cfg["ris_html_url"], max_items=30)
                sync_log.append(f"RIS-HTML: {res.get('message')}")
            except Exception as exc:
                sync_log.append(f"RIS-HTML Fehler: {exc}")
        if cfg.get("bund_dip_key") and topics:
            res = fetch_bundestag_dip_papers(query=topics[0], api_key=cfg["bund_dip_key"], limit=5)
            sync_log.append(f"Bundestag DIP: {res.get('message')}")

    # Fetch live local & regional newspaper/broadcaster headlines and turn them into concrete municipal impulses
    news_impulses: List[Dict[str, Any]] = []
    news_meta: Dict[str, Any] = {"items": [], "feeds_ok": [], "note": ""}
    if include_news:
        news_meta = fetch_local_news_items(
            city=city,
            state_code=state_code,
            custom_rss_url=custom_rss_url,
            max_items=5,
        )
        if news_meta.get("note"):
            sync_log.append(news_meta["note"])
        for nitem in news_meta.get("items") or []:
            domain = classify_policy_domain(f"{nitem['title']} {nitem['summary']}")
            measures = get_domain_measures(domain["id"], nitem["title"], limit=1)
            lib_hits = search_archive(city=city, query=nitem["title"], limit=3, include_higher_levels=True)
            news_impulses.append({
                "headline": nitem["title"],
                "source": nitem["source"],
                "url": nitem["url"],
                "published_at": nitem["published_at"],
                "summary": nitem["summary"],
                "domain_title": domain["title"],
                "committee": domain["committee"],
                "competency_status": domain["competency_status"],
                "suggested_measure": measures[0] if measures else None,
                "library_hits": [
                    {
                        "title": h["title"],
                        "level_label": FEDERAL_LEVELS.get(h.get("level", "kommune"), FEDERAL_LEVELS["kommune"])["label"],
                        "is_budget": bool(h.get("is_budget")),
                        "excerpt": h["excerpt"][:180],
                    }
                    for h in lib_hits[:2]
                ],
            })

    today_iso = dt.date.today().isoformat()
    today_de = dt.date.today().strftime("%d.%m.%Y")

    # Delta check: timestamp of previous briefing to highlight genuinely NEW hits
    prev_briefings = list_daily_briefings(limit=1)
    prev_ts = prev_briefings[0]["created_at"] if prev_briefings else ""
    new_hits_count = 0

    impulses: List[Dict[str, Any]] = []
    for topic in topics:
        domain = classify_policy_domain(topic)
        measures = get_domain_measures(domain["id"], topic, limit=2)
        archive_hits = search_archive(city=city, query=topic, limit=5, include_higher_levels=True)
        budget_hits = [h for h in archive_hits if h.get("is_budget") or "haushalt" in (h.get("paper_type") or "").lower()]
        paper_hits = [h for h in archive_hits if h not in budget_hits]

        def _fmt_hit(h: Dict[str, Any]) -> Dict[str, Any]:
            nonlocal new_hits_count
            idx_at = str(h.get("indexed_at") or "")
            is_new = bool(not prev_ts or (idx_at and idx_at > prev_ts))
            if is_new:
                new_hits_count += 1
            return {
                "level": h.get("level", "kommune"),
                "level_label": FEDERAL_LEVELS.get(h.get("level", "kommune"), FEDERAL_LEVELS["kommune"])["label"],
                "title": h["title"],
                "date": h["date"],
                "url": h.get("url", ""),
                "excerpt": h["excerpt"][:240],
                "is_new": is_new,
            }

        top_measure = measures[0] if measures else None
        impulses.append(
            {
                "topic": topic,
                "domain_title": domain["title"],
                "committee": domain["committee"],
                "competency_status": domain["competency_status"],
                "suggested_measure": top_measure,
                "budget_hits": [_fmt_hit(h) for h in budget_hits[:3]],
                "paper_hits": [_fmt_hit(h) for h in paper_hits[:3]],
                "legal_funding_sources": domain.get("verified_sources", [])[:2],
            }
        )

    # Include overdue / soon-due motions from Controlling Tracker
    tracked = list_tracked_motions()
    due_motions = [m for m in tracked if m.get("due_state") in ("ueberfaellig", "bald_faellig")]

    # Build clean Markdown briefing
    md_lines = [
        f"# Tages-Radar & Themen-Briefing ({city} · {today_de})",
        "",
        f"**Fraktion:** {faction_name} · **Kommune:** {city} ({state_name}) · **Überwachte Themen:** {len(topics)}",
        "",
        "---",
    ]
    if news_impulses:
        md_lines.append("### Tagesaktuelle Themen aus Lokalpresse & Regionalnachrichten")
        for nidx, ni in enumerate(news_impulses, start=1):
            md_lines.append(f"- **{nidx}. {ni['headline']}** (*{ni['source']}*) → {ni['committee']}")
            if ni.get("suggested_measure"):
                sm = ni["suggested_measure"]
                md_lines.append(f"  - Mögliche Initiative ({sm['instrument']}): **{sm['title']}**")
        md_lines.append("")

    if due_motions:
        md_lines.append("### Fällige Wiedervorlagen im Beschluss-Tracker")
        for dm in due_motions:
            md_lines.append(
                f"- **{dm['title']}** ({dm['status']}, Wiedervorlage: {dm['followup_date']}, DS: {dm.get('reference') or 'o. Nr.'}) → Sachstandsanfrage prüfen"
            )
        md_lines.append("")

    for idx, imp in enumerate(impulses, start=1):
        md_lines.append(f"## {idx}. Thema: {imp['topic']}")
        md_lines.append(f"- **Ausschuss:** {imp['committee']} · **Zuständigkeit:** {imp['competency_status']}")
        if imp.get("suggested_measure"):
            sm = imp["suggested_measure"]
            md_lines.append(f"- **Konkrete Antragsidee ({sm['instrument']}):** **{sm['title']}** — {sm['summary']}")
            md_lines.append(f"- **Vor Ort klären:** {sm['open_facts']}")
        if imp["budget_hits"]:
            md_lines.append("- **Passende Haushaltsstellen (4-Ebenen-Index):**")
            for bh in imp["budget_hits"]:
                md_lines.append(f"  - *[{bh['level_label']}]* **{bh['title']}**: {bh['excerpt']}")
        if imp["paper_hits"]:
            md_lines.append("- **Passende Drucksachen / Vorlagen:**")
            for ph in imp["paper_hits"]:
                md_lines.append(f"  - *[{ph['level_label']}]* **{ph['title']}** ({ph['date']})")
        md_lines.append("")

    briefing = {
        "meta": {
            "city": city,
            "state_code": state_code,
            "state_name": state_name,
            "faction_name": faction_name,
            "briefing_date": today_iso,
            "generated_at": dt.datetime.now().isoformat(timespec="seconds"),
            "previous_briefing_at": prev_ts,
            "new_hits_count": new_hits_count,
            "news_count": len(news_impulses),
            "news_note": news_meta.get("note", ""),
            "sync_log": sync_log,
        },
        "topics": topics,
        "news_impulses": news_impulses,
        "impulses": impulses,
        "due_motions": due_motions,
        "markdown": "\n".join(md_lines),
    }

    fid = get_current_faction_id()
    now = dt.datetime.now().isoformat(timespec="seconds")
    with _conn() as conn:
        cur = conn.execute(
            """
            INSERT INTO daily_briefings (faction_id, created_at, briefing_date, city, topics_count, payload_json)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (fid, now, today_iso, city, len(topics), json.dumps(briefing, ensure_ascii=False, separators=(",", ":"))),
        )
        # Keep only the 30 most recent briefings per faction to keep SQLite lean
        conn.execute(
            "DELETE FROM daily_briefings WHERE faction_id = ? AND id NOT IN (SELECT id FROM daily_briefings WHERE faction_id = ? ORDER BY id DESC LIMIT 30)",
            (fid, fid),
        )
        conn.commit()
        briefing["id"] = int(cur.lastrowid)

    save_radar_config({"last_run_date": today_iso})
    return briefing


def list_daily_briefings(limit: int = 20) -> List[Dict[str, Any]]:
    fid = get_current_faction_id()
    with _conn() as conn:
        rows = conn.execute(
            """
            SELECT id, created_at, briefing_date, city, topics_count
            FROM daily_briefings
            WHERE faction_id = ?
            ORDER BY id DESC
            LIMIT ?
            """,
            (fid, limit),
        ).fetchall()
    return [dict(r) for r in rows]


def get_daily_briefing(briefing_id: int) -> Optional[Dict[str, Any]]:
    fid = get_current_faction_id()
    with _conn() as conn:
        row = conn.execute(
            "SELECT id, payload_json FROM daily_briefings WHERE id = ? AND faction_id = ?",
            (briefing_id, fid),
        ).fetchone()
        if not row:
            return None
        data = json.loads(row["payload_json"])
        data["id"] = row["id"]
        return data


def _scheduler_loop() -> None:
    while True:
        try:
            cfg = get_radar_config()
            if cfg.get("enabled"):
                now = dt.datetime.now()
                today = now.date().isoformat()
                hhmm = now.strftime("%H:%M")
                if cfg.get("last_run_date") != today and hhmm >= (cfg.get("run_time") or "07:30"):
                    run_daily_radar(sync_live=True)
        except Exception:
            pass
        time.sleep(60)


def start_radar_scheduler() -> None:
    global _SCHEDULER_STARTED
    with _SCHEDULER_LOCK:
        if _SCHEDULER_STARTED:
            return
        t = threading.Thread(target=_scheduler_loop, name="ratspilot-daily-radar", daemon=True)
        t.start()
        _SCHEDULER_STARTED = True
