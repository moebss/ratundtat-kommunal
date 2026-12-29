"""Lokale SQLite-Ablage für Fraktionsvorgänge, persistentes Fraktionsprofil & Beschluss-Controlling."""

from __future__ import annotations
import datetime as dt
import json
import pathlib
import re
import sqlite3
import urllib.parse
from typing import Any, Dict, List, Optional

from .profile_context import sanitize_extended
from .saas_security import get_current_faction_id

DB_PATH = pathlib.Path(__file__).resolve().parent.parent / "data" / "ratspilot.db"


def _conn() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=NORMAL")
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS dossiers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT NOT NULL,
            city TEXT NOT NULL,
            state_code TEXT NOT NULL,
            council_type TEXT NOT NULL,
            faction_name TEXT NOT NULL,
            topic TEXT NOT NULL,
            payload_json TEXT NOT NULL
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS faction_profile (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            city TEXT NOT NULL DEFAULT 'Kerpen',
            state_code TEXT NOT NULL DEFAULT 'NW',
            council_type TEXT NOT NULL DEFAULT 'Rat der Stadt',
            faction_name TEXT NOT NULL DEFAULT 'Ratsfraktion vor Ort',
            letterhead_address TEXT NOT NULL DEFAULT '',
            signatory_name TEXT NOT NULL DEFAULT '',
            motion_deadline_days INTEGER NOT NULL DEFAULT 14,
            manifesto_notes TEXT NOT NULL DEFAULT '',
            updated_at TEXT NOT NULL DEFAULT ''
        )
        """
    )
    try:
        conn.execute("ALTER TABLE faction_profile ADD COLUMN extended_json TEXT NOT NULL DEFAULT '{}'")
    except sqlite3.OperationalError:
        pass  # column already exists
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS tracked_motions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            city TEXT NOT NULL,
            council_type TEXT NOT NULL,
            title TEXT NOT NULL,
            motion_type TEXT NOT NULL,
            reference TEXT NOT NULL DEFAULT '',
            committee TEXT NOT NULL DEFAULT '',
            status TEXT NOT NULL DEFAULT 'Entwurf',
            session_date TEXT NOT NULL DEFAULT '',
            followup_date TEXT NOT NULL DEFAULT '',
            notes TEXT NOT NULL DEFAULT ''
        )
        """
    )
    try:
        conn.execute("ALTER TABLE tracked_motions ADD COLUMN session_id INTEGER")
    except sqlite3.OperationalError:
        pass
    for col_def in (
        "owner TEXT NOT NULL DEFAULT ''",
        "draft_text TEXT NOT NULL DEFAULT ''",
        "admin_reply TEXT NOT NULL DEFAULT ''",
        "history_log TEXT NOT NULL DEFAULT ''",
    ):
        try:
            conn.execute(f"ALTER TABLE tracked_motions ADD COLUMN {col_def}")
        except sqlite3.OperationalError:
            pass
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS calendar_sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT NOT NULL,
            city TEXT NOT NULL DEFAULT '',
            title TEXT NOT NULL,
            committee TEXT NOT NULL DEFAULT '',
            session_date TEXT NOT NULL,
            start_time TEXT NOT NULL DEFAULT '18:00',
            location TEXT NOT NULL DEFAULT '',
            notes TEXT NOT NULL DEFAULT '',
            ics_uid TEXT NOT NULL DEFAULT ''
        )
        """
    )
    for tbl in ("dossiers", "tracked_motions", "calendar_sessions"):
        try:
            conn.execute(f"ALTER TABLE {tbl} ADD COLUMN faction_id TEXT NOT NULL DEFAULT 'local-demo'")
        except sqlite3.OperationalError:
            pass
    for col_def in (
        "attendance_notes TEXT NOT NULL DEFAULT ''",
        "agenda_json TEXT NOT NULL DEFAULT '[]'",
    ):
        try:
            conn.execute(f"ALTER TABLE calendar_sessions ADD COLUMN {col_def}")
        except sqlite3.OperationalError:
            pass
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS contacts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            faction_id TEXT NOT NULL DEFAULT 'local-demo',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            name TEXT NOT NULL,
            category TEXT NOT NULL DEFAULT 'fraktion',
            role_or_department TEXT NOT NULL DEFAULT '',
            committee TEXT NOT NULL DEFAULT '',
            email TEXT NOT NULL DEFAULT '',
            phone TEXT NOT NULL DEFAULT '',
            notes TEXT NOT NULL DEFAULT ''
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS motion_comments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            faction_id TEXT NOT NULL DEFAULT 'local-demo',
            motion_id INTEGER NOT NULL,
            created_at TEXT NOT NULL,
            author_name TEXT NOT NULL DEFAULT '',
            body TEXT NOT NULL
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS faction_tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            faction_id TEXT NOT NULL DEFAULT 'local-demo',
            created_at TEXT NOT NULL,
            title TEXT NOT NULL,
            assignee TEXT NOT NULL DEFAULT '',
            due_date TEXT NOT NULL DEFAULT '',
            session_id INTEGER,
            done INTEGER NOT NULL DEFAULT 0
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS faction_profiles_tenant (
            faction_id TEXT PRIMARY KEY,
            city TEXT NOT NULL DEFAULT 'Kerpen',
            state_code TEXT NOT NULL DEFAULT 'NW',
            council_type TEXT NOT NULL DEFAULT 'Rat der Stadt',
            faction_name TEXT NOT NULL DEFAULT 'Ratsfraktion vor Ort',
            letterhead_address TEXT NOT NULL DEFAULT '',
            signatory_name TEXT NOT NULL DEFAULT '',
            motion_deadline_days INTEGER NOT NULL DEFAULT 14,
            manifesto_notes TEXT NOT NULL DEFAULT '',
            updated_at TEXT NOT NULL DEFAULT '',
            extended_json TEXT NOT NULL DEFAULT '{}'
        )
        """
    )
    # Migrate legacy singleton faction_profile row into 'local-demo' tenant once
    has_demo = conn.execute(
        "SELECT 1 FROM faction_profiles_tenant WHERE faction_id = 'local-demo'"
    ).fetchone()
    if not has_demo:
        legacy = conn.execute("SELECT * FROM faction_profile WHERE id = 1").fetchone()
        if legacy:
            ld = dict(legacy)
            conn.execute(
                """
                INSERT OR IGNORE INTO faction_profiles_tenant (
                    faction_id, city, state_code, council_type, faction_name, letterhead_address,
                    signatory_name, motion_deadline_days, manifesto_notes, updated_at, extended_json
                )
                VALUES ('local-demo', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    ld.get("city", "Kerpen"), ld.get("state_code", "NW"), ld.get("council_type", "Rat der Stadt"),
                    ld.get("faction_name", "Ratsfraktion vor Ort"), ld.get("letterhead_address", ""),
                    ld.get("signatory_name", ""), ld.get("motion_deadline_days", 14),
                    ld.get("manifesto_notes", ""), ld.get("updated_at", ""), ld.get("extended_json", "{}"),
                ),
            )
            conn.commit()
    return conn


# --- Dossiers ---

def save_dossier(result: Dict[str, Any]) -> int:
    fid = get_current_faction_id()
    meta = result.get("meta") or {}
    now = dt.datetime.now().isoformat(timespec="seconds")
    # Strip heavy raw page dumps from attached sources to keep SQLite compact
    compact_payload = dict(result)
    if isinstance(compact_payload.get("sources"), list):
        compact_payload["sources"] = [
            {k: v for k, v in s.items() if k != "pages"} if isinstance(s, dict) else s
            for s in compact_payload["sources"]
        ]
    with _conn() as conn:
        cur = conn.execute(
            """
            INSERT INTO dossiers (faction_id, created_at, city, state_code, council_type, faction_name, topic, payload_json)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                fid,
                now,
                str(meta.get("city") or ""),
                str(meta.get("state_code") or "NW"),
                str(meta.get("council_type") or "Stadtrat"),
                str(meta.get("faction_name") or "Fraktion"),
                str(meta.get("topic") or ""),
                json.dumps(compact_payload, ensure_ascii=False, separators=(",", ":")),
            ),
        )
        # Keep only the 25 most recent history entries per faction to prevent unbounded DB growth
        conn.execute(
            "DELETE FROM dossiers WHERE faction_id = ? AND id NOT IN (SELECT id FROM dossiers WHERE faction_id = ? ORDER BY id DESC LIMIT 25)",
            (fid, fid),
        )
        conn.commit()
        return int(cur.lastrowid)


def list_dossiers(limit: int = 25) -> List[Dict[str, Any]]:
    fid = get_current_faction_id()
    with _conn() as conn:
        rows = conn.execute(
            """
            SELECT id, created_at, city, state_code, council_type, faction_name, topic
            FROM dossiers
            WHERE faction_id = ?
            ORDER BY id DESC
            LIMIT ?
            """,
            (fid, limit),
        ).fetchall()
        return [dict(r) for r in rows]


def get_dossier(dossier_id: int) -> Optional[Dict[str, Any]]:
    fid = get_current_faction_id()
    with _conn() as conn:
        row = conn.execute(
            "SELECT id, created_at, payload_json FROM dossiers WHERE id = ? AND faction_id = ?",
            (dossier_id, fid),
        ).fetchone()
        if not row:
            return None
        data = json.loads(row["payload_json"])
        data["saved_id"] = row["id"]
        data["saved_at"] = row["created_at"]
        return data


def delete_dossier(dossier_id: int) -> bool:
    fid = get_current_faction_id()
    with _conn() as conn:
        cur = conn.execute("DELETE FROM dossiers WHERE id = ? AND faction_id = ?", (dossier_id, fid))
        conn.commit()
        return cur.rowcount > 0


# --- Persistent Faction Profile ---

DEFAULT_PROFILE: Dict[str, Any] = {
    "city": "Kerpen",
    "state_code": "NW",
    "council_type": "Rat der Stadt",
    "faction_name": "Ratsfraktion vor Ort",
    "letterhead_address": "",
    "signatory_name": "",
    "motion_deadline_days": 14,
    "manifesto_notes": "",
    "updated_at": "",
}


def _load_extended(raw: Any) -> Dict[str, Any]:
    try:
        return sanitize_extended(json.loads(raw or "{}"))
    except (TypeError, ValueError):
        return sanitize_extended({})


def get_profile() -> Dict[str, Any]:
    fid = get_current_faction_id()
    with _conn() as conn:
        row = conn.execute("SELECT * FROM faction_profiles_tenant WHERE faction_id = ?", (fid,)).fetchone()
        if not row:
            return {**DEFAULT_PROFILE, "extended": sanitize_extended({})}
        d = dict(row)
        d.pop("faction_id", None)
        d["extended"] = _load_extended(d.pop("extended_json", "{}"))
        return d


def save_profile(data: Dict[str, Any]) -> Dict[str, Any]:
    fid = get_current_faction_id()
    now = dt.datetime.now().isoformat(timespec="seconds")
    merged = {**DEFAULT_PROFILE, **{k: v for k, v in data.items() if k in DEFAULT_PROFILE}}
    merged["motion_deadline_days"] = max(1, min(int(merged.get("motion_deadline_days") or 14), 60))
    merged["updated_at"] = now
    extended = sanitize_extended(data.get("extended"))

    # Auto-resolve public OParl endpoint & supervising county (Landkreis) if none is explicitly stored yet
    try:
        from .municipal_knowledge import resolve_county_for_city, resolve_oparl_endpoint
        if not (extended.get("oparl_url") or "").strip():
            om = resolve_oparl_endpoint(str(merged["city"]), str(merged["state_code"]))
            if om.get("found"):
                extended["oparl_url"] = str(om.get("system_url") or "")
                if not (extended.get("ris_portal_url") or "").strip():
                    extended["ris_portal_url"] = str(om.get("portal_url") or "")
        cm = resolve_county_for_city(str(merged["city"]), str(merged["state_code"]))
        if cm.get("found"):
            extended["county_name"] = cm["county_name"]
            if cm.get("county_oparl_url"):
                extended["county_oparl_url"] = cm["county_oparl_url"]
    except Exception:
        pass

    with _conn() as conn:
        conn.execute(
            """
            INSERT INTO faction_profiles_tenant (
                faction_id, city, state_code, council_type, faction_name, letterhead_address,
                signatory_name, motion_deadline_days, manifesto_notes, updated_at, extended_json
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(faction_id) DO UPDATE SET
                city = excluded.city,
                state_code = excluded.state_code,
                council_type = excluded.council_type,
                faction_name = excluded.faction_name,
                letterhead_address = excluded.letterhead_address,
                signatory_name = excluded.signatory_name,
                motion_deadline_days = excluded.motion_deadline_days,
                manifesto_notes = excluded.manifesto_notes,
                updated_at = excluded.updated_at,
                extended_json = excluded.extended_json
            """,
            (
                fid,
                str(merged["city"]).strip(),
                str(merged["state_code"]).strip().upper() or "NW",
                str(merged["council_type"]).strip(),
                str(merged["faction_name"]).strip(),
                str(merged["letterhead_address"]).strip(),
                str(merged["signatory_name"]).strip(),
                merged["motion_deadline_days"],
                str(merged["manifesto_notes"]).strip(),
                now,
                json.dumps(extended, ensure_ascii=False),
            ),
        )
        conn.commit()
    merged["extended"] = extended
    return merged


# --- Motion Controlling / Tracker ---

VALID_STATUSES = (
    "Entwurf",
    "In Abstimmung",
    "Freigegeben",
    "Eingereicht",
    "Im Ausschuss",
    "Beschlossen",
    "Umgesetzt",
    "Abgelehnt",
)


def _compute_due_state(status: str, followup_date: str) -> str:
    if status in ("Umgesetzt", "Abgelehnt") or not followup_date:
        return "erledigt" if status in ("Umgesetzt", "Abgelehnt") else "offen"
    try:
        due = dt.date.fromisoformat(followup_date[:10])
    except ValueError:
        return "offen"
    today = dt.date.today()
    delta = (due - today).days
    if delta < 0:
        return "ueberfaellig"
    if delta <= 14:
        return "bald_faellig"
    return "im_zeitplan"


def create_tracked_motion(data: Dict[str, Any]) -> Dict[str, Any]:
    fid = get_current_faction_id()
    now = dt.datetime.now().isoformat(timespec="seconds")
    ts_de = dt.datetime.now().strftime("%d.%m.%Y %H:%M")
    status = str(data.get("status") or "Entwurf")
    if status not in VALID_STATUSES:
        status = "Entwurf"
    followup = str(data.get("followup_date") or "").strip()
    if not followup:
        followup = (dt.date.today() + dt.timedelta(days=180)).isoformat()
    owner = str(data.get("owner") or "").strip()
    init_log = f"{ts_de}: Angelegt ({status})"
    if owner:
        init_log += f" · Zuständig: {owner}"

    with _conn() as conn:
        cur = conn.execute(
            """
            INSERT INTO tracked_motions (
                faction_id, created_at, updated_at, city, council_type, title, motion_type,
                reference, committee, status, session_date, followup_date, notes,
                owner, draft_text, admin_reply, history_log
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                fid,
                now,
                now,
                str(data.get("city") or "").strip(),
                str(data.get("council_type") or "Rat der Stadt").strip(),
                str(data.get("title") or "").strip(),
                str(data.get("motion_type") or "Prüfantrag").strip(),
                str(data.get("reference") or "").strip(),
                str(data.get("committee") or "").strip(),
                status,
                str(data.get("session_date") or "").strip(),
                followup,
                str(data.get("notes") or "").strip(),
                owner,
                str(data.get("draft_text") or "").strip()[:50000],
                str(data.get("admin_reply") or "").strip()[:15000],
                init_log,
            ),
        )
        conn.commit()
        mid = int(cur.lastrowid)
    return get_tracked_motion(mid) or {}


def list_tracked_motions(city: Optional[str] = None) -> List[Dict[str, Any]]:
    fid = get_current_faction_id()
    with _conn() as conn:
        if city and city.strip():
            rows = conn.execute(
                "SELECT * FROM tracked_motions WHERE faction_id = ? AND lower(city) = lower(?) ORDER BY id DESC",
                (fid, city.strip()),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM tracked_motions WHERE faction_id = ? ORDER BY id DESC",
                (fid,),
            ).fetchall()
        c_rows = conn.execute(
            "SELECT * FROM motion_comments WHERE faction_id = ? ORDER BY id ASC",
            (fid,),
        ).fetchall()
    comments_by_mid: Dict[int, List[Dict[str, Any]]] = {}
    for cr in c_rows:
        cd = dict(cr)
        comments_by_mid.setdefault(int(cd["motion_id"]), []).append(cd)
    out = []
    for r in rows:
        item = dict(r)
        item["due_state"] = _compute_due_state(item["status"], item["followup_date"])
        item["comments"] = comments_by_mid.get(int(item["id"]), [])
        out.append(item)
    return out


def get_tracked_motion(motion_id: int) -> Optional[Dict[str, Any]]:
    fid = get_current_faction_id()
    with _conn() as conn:
        row = conn.execute(
            "SELECT * FROM tracked_motions WHERE id = ? AND faction_id = ?",
            (motion_id, fid),
        ).fetchone()
        if not row:
            return None
        c_rows = conn.execute(
            "SELECT * FROM motion_comments WHERE motion_id = ? AND faction_id = ? ORDER BY id ASC",
            (motion_id, fid),
        ).fetchall()
        item = dict(row)
        item["due_state"] = _compute_due_state(item["status"], item["followup_date"])
        item["comments"] = [dict(c) for c in c_rows]
        return item


def add_motion_comment(motion_id: int, author_name: str, body: str) -> Optional[Dict[str, Any]]:
    motion = get_tracked_motion(motion_id)
    if not motion:
        return None
    txt = (body or "").strip()
    if not txt:
        raise ValueError("Bitte geben Sie einen Kommentar ein.")
    author = (author_name or "").strip()[:100] or "Fraktionsmitglied"
    fid = get_current_faction_id()
    now = dt.datetime.now().isoformat(timespec="seconds")
    ts_de = dt.datetime.now().strftime("%d.%m.%Y %H:%M")
    with _conn() as conn:
        cur = conn.execute(
            """
            INSERT INTO motion_comments (faction_id, motion_id, created_at, author_name, body)
            VALUES (?, ?, ?, ?, ?)
            """,
            (fid, motion_id, ts_de, author, txt[:2000]),
        )
        conn.execute(
            "UPDATE tracked_motions SET updated_at = ? WHERE id = ? AND faction_id = ?",
            (now, motion_id, fid),
        )
        conn.commit()
        cid = int(cur.lastrowid)
        row = conn.execute("SELECT * FROM motion_comments WHERE id = ?", (cid,)).fetchone()
    return dict(row) if row else None


def delete_motion_comment(motion_id: int, comment_id: int) -> bool:
    fid = get_current_faction_id()
    with _conn() as conn:
        cur = conn.execute(
            "DELETE FROM motion_comments WHERE id = ? AND motion_id = ? AND faction_id = ?",
            (comment_id, motion_id, fid),
        )
        conn.commit()
        return cur.rowcount > 0


def update_tracked_motion(motion_id: int, updates: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    existing = get_tracked_motion(motion_id)
    if not existing:
        return None
    allowed = ("status", "reference", "committee", "session_date", "followup_date", "notes", "title", "owner", "draft_text", "admin_reply")
    merged = {
        k: (updates[k] if k in updates and updates[k] is not None else existing.get(k, ""))
        for k in allowed
    }
    if merged["status"] not in VALID_STATUSES:
        merged["status"] = existing["status"]
    now = dt.datetime.now().isoformat(timespec="seconds")
    ts_de = dt.datetime.now().strftime("%d.%m.%Y %H:%M")

    history_lines: List[str] = [ln for ln in str(existing.get("history_log") or "").splitlines() if ln.strip()]
    if not history_lines:
        created_short = str(existing.get("created_at") or "")[:10] or dt.date.today().isoformat()
        history_lines.append(f"{created_short}: Angelegt ({existing.get('status') or 'Entwurf'})")

    if merged["status"] != existing.get("status"):
        history_lines.append(f"{ts_de}: Status → {merged['status']} (vorher: {existing.get('status')})")
    new_owner = str(merged["owner"] or "").strip()
    old_owner = str(existing.get("owner") or "").strip()
    if new_owner != old_owner:
        history_lines.append(f"{ts_de}: Zuständig → {new_owner or 'nicht zugewiesen'}")
    new_reply = str(merged["admin_reply"] or "").strip()
    old_reply = str(existing.get("admin_reply") or "").strip()
    if new_reply and new_reply != old_reply:
        history_lines.append(f"{ts_de}: Verwaltungsantwort hinterlegt")
    if str(merged["session_date"] or "").strip() != str(existing.get("session_date") or "").strip() and merged["session_date"]:
        history_lines.append(f"{ts_de}: Sitzungstermin → {merged['session_date']}")

    history_log = "\n".join(history_lines[-40:])

    fid = get_current_faction_id()
    with _conn() as conn:
        conn.execute(
            """
            UPDATE tracked_motions
            SET updated_at = ?, status = ?, reference = ?, committee = ?,
                session_date = ?, followup_date = ?, notes = ?, title = ?,
                owner = ?, draft_text = ?, admin_reply = ?, history_log = ?
            WHERE id = ? AND faction_id = ?
            """,
            (
                now,
                merged["status"],
                merged["reference"],
                merged["committee"],
                merged["session_date"],
                merged["followup_date"],
                merged["notes"],
                merged["title"],
                new_owner,
                str(merged["draft_text"] or "").strip()[:50000],
                new_reply[:15000],
                history_log,
                motion_id,
                fid,
            ),
        )
        conn.commit()
    return get_tracked_motion(motion_id)


def delete_tracked_motion(motion_id: int) -> bool:
    fid = get_current_faction_id()
    with _conn() as conn:
        conn.execute("DELETE FROM motion_comments WHERE motion_id = ? AND faction_id = ?", (motion_id, fid))
        cur = conn.execute("DELETE FROM tracked_motions WHERE id = ? AND faction_id = ?", (motion_id, fid))
        conn.commit()
        return cur.rowcount > 0


# --- Sitzungskalender, Antrags-Zuordnung & Google/ICS Sync ---

def _build_google_calendar_url(
    title: str,
    session_date: str,
    start_time: str,
    location: str,
    details: str,
) -> str:
    try:
        d_obj = dt.date.fromisoformat(session_date)
    except ValueError:
        d_obj = dt.date.today()
    hh, mm = 18, 0
    if re.match(r"^([01]\d|2[0-3]):[0-5]\d$", start_time or ""):
        hh, mm = int(start_time[:2]), int(start_time[3:5])
    start_dt = dt.datetime(d_obj.year, d_obj.month, d_obj.day, hh, mm)
    end_dt = start_dt + dt.timedelta(hours=2)
    dates_param = f"{start_dt.strftime('%Y%m%dT%H%M00')}/{end_dt.strftime('%Y%m%dT%H%M00')}"
    params = urllib.parse.urlencode({
        "action": "TEMPLATE",
        "text": title,
        "dates": dates_param,
        "location": location or "",
        "details": details[:1400],
    })
    return f"https://calendar.google.com/calendar/render?{params}"


def _normalize_agenda_items(raw: Any) -> List[Dict[str, Any]]:
    if isinstance(raw, str):
        try:
            raw = json.loads(raw)
        except Exception:
            raw = []
    if not isinstance(raw, list):
        return []
    out: List[Dict[str, Any]] = []
    valid_pos = {"Offen", "Zustimmung", "Änderungsantrag", "Ablehnung", "Enthaltung"}
    valid_res = {"", "Beschlossen", "Vertagt", "Abgelehnt", "Zur Kenntnis"}
    for item in raw[:80]:
        if not isinstance(item, dict):
            continue
        top = str(item.get("top") or "").strip()[:30]
        title = str(item.get("title") or "").strip()[:240]
        pos = str(item.get("position") or "Offen").strip()
        if pos not in valid_pos:
            pos = "Offen"
        speaker = str(item.get("speaker") or "").strip()[:100]
        ref = str(item.get("ref") or "").strip()[:60]
        is_non_public = bool(item.get("is_non_public", False))
        notes = str(item.get("notes") or "").strip()[:400]
        result = str(item.get("result") or "").strip()[:40]
        if result not in valid_res:
            result = ""
        if top or title:
            out.append({
                "top": top,
                "title": title,
                "position": pos,
                "speaker": speaker,
                "ref": ref,
                "is_non_public": is_non_public,
                "notes": notes,
                "result": result,
            })
    return out


_AGENDA_REF_RE = re.compile(
    r"\b(?:DS|VO|BV|AN|AF|WP|DRS|VL)\.?\s*[-/]?\s*\d{1,5}(?:[-/]\d{2,4})?\b|\b20\d{2}/\d{2,5}(?:-\d+)?\b",
    re.IGNORECASE,
)
_AGENDA_TOP_LINE_RE = re.compile(
    r"^\s*(?:TOP\s*)?(\d{1,2}(?:\.\d{1,2})?)\s*(?:[.):\-–—]|\s{2,}|\s+(?=[A-ZÄÖÜ]))\s*(.+?)\s*$",
    re.IGNORECASE,
)


def parse_agenda_text(raw_text: str) -> List[Dict[str, Any]]:
    """Parse pasted municipal council agenda text or extracted invitation PDF text into structured TOP items."""
    text = (raw_text or "").strip()
    if not text:
        return []
    items: List[Dict[str, Any]] = []
    is_no = False
    for raw_line in text.splitlines():
        line = re.sub(r"\s+", " ", raw_line).strip()
        if not line or len(line) < 3:
            continue
        low = line.lower()
        if any(k in low for k in ("nichtöffentlicher teil", "nicht öffentlicher teil", "nichtöffentliche sitzung", "nicht öffentliche sitzung", "ii. nichtöffentlich", "b) nichtöffentlich", "nö-teil")):
            is_no = True
            continue
        if any(k in low for k in ("öffentlicher teil", "öffentliche sitzung", "i. öffentlich", "a) öffentlich")) and "nicht" not in low:
            is_no = False
            continue
        m = _AGENDA_TOP_LINE_RE.match(line)
        if m:
            num = m.group(1).strip()
            rest = m.group(2).strip()
            # Ignore pure dates like "12.05.2026"
            if re.match(r"^\d{2}\.\d{2}\.\d{2,4}", line):
                continue
            ref_m = _AGENDA_REF_RE.search(rest)
            ref = ref_m.group(0).strip() if ref_m else ""
            item_no = is_no or ("(nö)" in low) or ("nichtöffentlich" in low)
            items.append({
                "top": f"TOP {num}",
                "title": rest[:240],
                "position": "Offen",
                "speaker": "",
                "ref": ref,
                "is_non_public": item_no,
                "notes": "",
                "result": "",
            })
        elif items and not re.match(r"^(?:seite\s+\d+|gez\.|mit freundlichen|einladung|tagesordnung)", low):
            # Continuation of previous TOP line (e.g. ref number or wrapped title on next line)
            ref_m = _AGENDA_REF_RE.search(line)
            if ref_m and not items[-1]["ref"]:
                items[-1]["ref"] = ref_m.group(0).strip()
            elif len(items[-1]["title"]) < 140 and len(line) < 120:
                items[-1]["title"] = f"{items[-1]['title']} {line}".strip()[:240]
    return _normalize_agenda_items(items)


def create_calendar_session(data: Dict[str, Any]) -> Dict[str, Any]:
    title = str(data.get("title") or "").strip()
    session_date = str(data.get("session_date") or "").strip()
    if not title:
        raise ValueError("Bitte geben Sie einen Namen für die Sitzung bzw. den Ausschuss an.")
    try:
        dt.date.fromisoformat(session_date)
    except ValueError as exc:
        raise ValueError("Bitte geben Sie ein gültiges Sitzungsdatum im Format JJJJ-MM-TT an.") from exc
    start_time = str(data.get("start_time") or "18:00").strip()
    if not re.match(r"^([01]\d|2[0-3]):[0-5]\d$", start_time):
        start_time = "18:00"
    now = dt.datetime.now().isoformat(timespec="seconds")
    city = str(data.get("city") or get_profile().get("city") or "Kommune").strip()
    committee = str(data.get("committee") or title).strip()
    location = str(data.get("location") or "").strip()
    notes = str(data.get("notes") or "").strip()
    attendance_notes = str(data.get("attendance_notes") or "").strip()[:500]
    agenda_json = json.dumps(_normalize_agenda_items(data.get("agenda_items", [])), ensure_ascii=False)
    ics_uid = str(data.get("ics_uid") or "").strip()

    fid = get_current_faction_id()
    with _conn() as conn:
        if ics_uid:
            existing = conn.execute(
                "SELECT id FROM calendar_sessions WHERE ics_uid = ? AND faction_id = ?",
                (ics_uid, fid),
            ).fetchone()
            if existing:
                conn.execute(
                    """
                    UPDATE calendar_sessions
                    SET title = ?, committee = ?, session_date = ?, start_time = ?, location = ?, notes = ?
                    WHERE id = ? AND faction_id = ?
                    """,
                    (title, committee, session_date, start_time, location, notes, existing["id"], fid),
                )
                conn.commit()
                return get_calendar_session(int(existing["id"])) or {}
        cur = conn.execute(
            """
            INSERT INTO calendar_sessions (
                faction_id, created_at, city, title, committee, session_date, start_time,
                location, notes, ics_uid, attendance_notes, agenda_json
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (fid, now, city, title, committee, session_date, start_time, location, notes, ics_uid, attendance_notes, agenda_json),
        )
        conn.commit()
        return get_calendar_session(int(cur.lastrowid)) or {}


def _is_sachkundig_role() -> bool:
    try:
        from .saas_security import get_current_tenant
        t = get_current_tenant()
        return bool(t.get("authenticated") and t.get("member_role") == "sachkundig")
    except Exception:
        return False


def _enrich_session(
    row_dict: Dict[str, Any],
    motions_by_session: Dict[int, List[Dict[str, Any]]],
    deadline_days: int,
    filter_for_role: bool = True,
) -> Dict[str, Any]:
    sid = int(row_dict["id"])
    attached = motions_by_session.get(sid, [])
    all_agenda_items = _normalize_agenda_items(row_dict.get("agenda_json") or "[]")
    if filter_for_role and _is_sachkundig_role():
        agenda_items = [ag for ag in all_agenda_items if not ag.get("is_non_public")]
        non_public_hidden_count = len(all_agenda_items) - len(agenda_items)
    else:
        agenda_items = all_agenda_items
        non_public_hidden_count = 0
    attendance_notes = str(row_dict.get("attendance_notes") or "").strip()
    today = dt.date.today()
    deadline_str = ""
    days_until_session = None
    days_until_deadline = None
    deadline_state = "ok"
    try:
        s_date = dt.date.fromisoformat(row_dict["session_date"])
        d_date = s_date - dt.timedelta(days=max(0, int(deadline_days)))
        deadline_str = d_date.isoformat()
        days_until_session = (s_date - today).days
        days_until_deadline = (d_date - today).days
        if days_until_session < 0:
            deadline_state = "vergangen"
        elif days_until_deadline < 0:
            deadline_state = "ueberfaellig"
        elif days_until_deadline <= 7:
            deadline_state = "bald"
        else:
            deadline_state = "ok"
    except ValueError:
        pass

    details_parts = []
    if deadline_str:
        details_parts.append(f"Antragsfrist (laut Geschäftsordnung): {deadline_str}")
    if attendance_notes:
        details_parts.append(f"Teilnahme / Vertretung: {attendance_notes}")
    if agenda_items:
        details_parts.append("Tagesordnung & Fraktionslinie:")
        for ag in agenda_items:
            if ag.get("is_non_public"):
                details_parts.append(f"- {ag.get('top') or 'TOP'}: [Nichtöffentlich § 30 GO]")
            else:
                sp = f" · Redner/in: {ag['speaker']}" if ag.get("speaker") else ""
                details_parts.append(f"- {ag.get('top') or 'TOP'}: {ag.get('title')} [{ag.get('position')}]{sp}")
    if attached:
        details_parts.append("Zugeordnete Anträge / Anfragen:")
        for m in attached:
            details_parts.append(f"- [{m.get('motion_type')}] {m.get('title')} ({m.get('status')})")
    if row_dict.get("notes"):
        details_parts.append(f"Notizen: {row_dict['notes']}")

    clean_row = {k: v for k, v in row_dict.items() if k != "agenda_json"}
    if not filter_for_role:
        clean_row["agenda_json"] = row_dict.get("agenda_json") or "[]"
    return {
        **clean_row,
        "attendance_notes": attendance_notes,
        "agenda_items": agenda_items,
        "non_public_hidden_count": non_public_hidden_count,
        "deadline_date": deadline_str,
        "days_until_session": days_until_session,
        "days_until_deadline": days_until_deadline,
        "deadline_state": deadline_state,
        "attached_motions": attached,
        "google_calendar_url": _build_google_calendar_url(
            title=row_dict["title"],
            session_date=row_dict["session_date"],
            start_time=row_dict.get("start_time") or "18:00",
            location=row_dict.get("location") or "",
            details="\n".join(details_parts),
        ),
    }


def get_calendar_session(session_id: int, filter_for_role: bool = True) -> Optional[Dict[str, Any]]:
    fid = get_current_faction_id()
    prof = get_profile()
    deadline_days = int(prof.get("motion_deadline_days") or 14)
    with _conn() as conn:
        row = conn.execute(
            "SELECT * FROM calendar_sessions WHERE id = ? AND faction_id = ?",
            (session_id, fid),
        ).fetchone()
        if not row:
            return None
        m_rows = conn.execute(
            "SELECT id, title, motion_type, status, reference, committee FROM tracked_motions WHERE session_id = ? AND faction_id = ? ORDER BY id DESC",
            (session_id, fid),
        ).fetchall()
    return _enrich_session(dict(row), {session_id: [dict(m) for m in m_rows]}, deadline_days, filter_for_role=filter_for_role)


def list_calendar_sessions(city: Optional[str] = None) -> List[Dict[str, Any]]:
    fid = get_current_faction_id()
    prof = get_profile()
    deadline_days = int(prof.get("motion_deadline_days") or 14)
    with _conn() as conn:
        if city and city.strip():
            rows = conn.execute(
                "SELECT * FROM calendar_sessions WHERE faction_id = ? AND lower(city) = lower(?) ORDER BY session_date ASC, start_time ASC",
                (fid, city.strip()),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM calendar_sessions WHERE faction_id = ? ORDER BY session_date ASC, start_time ASC",
                (fid,),
            ).fetchall()
        m_rows = conn.execute(
            "SELECT id, title, motion_type, status, reference, committee, session_id FROM tracked_motions WHERE faction_id = ? AND session_id IS NOT NULL ORDER BY id DESC",
            (fid,),
        ).fetchall()

    by_sid: Dict[int, List[Dict[str, Any]]] = {}
    for m in m_rows:
        sid = m["session_id"]
        if sid is not None:
            by_sid.setdefault(int(sid), []).append(dict(m))

    return [_enrich_session(dict(r), by_sid, deadline_days) for r in rows]


def delete_calendar_session(session_id: int) -> bool:
    fid = get_current_faction_id()
    with _conn() as conn:
        conn.execute("UPDATE tracked_motions SET session_id = NULL WHERE session_id = ? AND faction_id = ?", (session_id, fid))
        cur = conn.execute("DELETE FROM calendar_sessions WHERE id = ? AND faction_id = ?", (session_id, fid))
        conn.commit()
        return cur.rowcount > 0


def update_calendar_session(session_id: int, updates: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    existing = get_calendar_session(session_id, filter_for_role=False)
    if not existing:
        return None
    title = str(updates.get("title") if updates.get("title") is not None else existing["title"]).strip()
    if not title:
        raise ValueError("Bitte geben Sie einen Namen für die Sitzung bzw. den Ausschuss an.")
    session_date = str(updates.get("session_date") if updates.get("session_date") is not None else existing["session_date"]).strip()
    try:
        dt.date.fromisoformat(session_date)
    except ValueError as exc:
        raise ValueError("Bitte geben Sie ein gültiges Sitzungsdatum im Format JJJJ-MM-TT an.") from exc
    start_time = str(updates.get("start_time") if updates.get("start_time") is not None else existing.get("start_time", "18:00")).strip()
    if not re.match(r"^([01]\d|2[0-3]):[0-5]\d$", start_time):
        start_time = existing.get("start_time", "18:00")
    location = str(updates.get("location") if updates.get("location") is not None else existing.get("location", "")).strip()
    notes = str(updates.get("notes") if updates.get("notes") is not None else existing.get("notes", "")).strip()
    committee = str(updates.get("committee") if updates.get("committee") is not None else existing.get("committee") or title).strip()
    attendance_notes = str(
        updates.get("attendance_notes") if updates.get("attendance_notes") is not None else existing.get("attendance_notes", "")
    ).strip()[:500]
    if updates.get("agenda_items") is not None:
        norm_items = _normalize_agenda_items(updates["agenda_items"])
        if _is_sachkundig_role():
            # Sachkundige Bürger sehen keine NÖ-TOPs: öffentliche Änderungen übernehmen, bestehende NÖ-TOPs unverändert bewahren!
            public_items = [{**ag, "is_non_public": False} for ag in norm_items if not ag.get("is_non_public")]
            preserved_no = [ag for ag in (existing.get("agenda_items") or []) if ag.get("is_non_public")]
            norm_items = public_items + preserved_no
        agenda_json = json.dumps(norm_items, ensure_ascii=False)
    else:
        agenda_json = existing.get("agenda_json") or "[]"

    fid = get_current_faction_id()
    with _conn() as conn:
        conn.execute(
            """
            UPDATE calendar_sessions
            SET title = ?, committee = ?, session_date = ?, start_time = ?, location = ?, notes = ?,
                attendance_notes = ?, agenda_json = ?
            WHERE id = ? AND faction_id = ?
            """,
            (title, committee, session_date, start_time, location, notes, attendance_notes, agenda_json, session_id, fid),
        )
        conn.execute(
            "UPDATE tracked_motions SET session_date = ? WHERE session_id = ? AND faction_id = ?",
            (session_date, session_id, fid),
        )
        conn.commit()
    return get_calendar_session(session_id)


def assign_motion_to_session(motion_id: int, session_id: Optional[int]) -> Optional[Dict[str, Any]]:
    motion = get_tracked_motion(motion_id)
    if not motion:
        return None
    sess = get_calendar_session(session_id) if session_id else None
    if session_id and not sess:
        raise ValueError("Sitzung nicht gefunden.")
    now = dt.datetime.now().isoformat(timespec="seconds")
    ts_de = dt.datetime.now().strftime("%d.%m.%Y %H:%M")
    history_lines = [ln for ln in str(motion.get("history_log") or "").splitlines() if ln.strip()]
    if sess:
        history_lines.append(f"{ts_de}: Sitzung zugeordnet ({sess['title']}, {sess['session_date']})")
    else:
        history_lines.append(f"{ts_de}: Sitzungszuordnung aufgehoben")
    history_log = "\n".join(history_lines[-40:])
    fid = get_current_faction_id()
    with _conn() as conn:
        if sess:
            conn.execute(
                """
                UPDATE tracked_motions
                SET session_id = ?, session_date = ?, committee = COALESCE(NULLIF(committee, ''), ?), updated_at = ?, history_log = ?
                WHERE id = ? AND faction_id = ?
                """,
                (session_id, sess["session_date"], sess["committee"], now, history_log, motion_id, fid),
            )
        else:
            conn.execute(
                "UPDATE tracked_motions SET session_id = NULL, updated_at = ?, history_log = ? WHERE id = ? AND faction_id = ?",
                (now, history_log, motion_id, fid),
            )
        conn.commit()
    return get_tracked_motion(motion_id)


def import_ics_text(ics_text: str, city: str = "") -> Dict[str, Any]:
    """Parse standard iCalendar (.ics) VEVENT entries (Google Calendar, Outlook, ALLRIS/SessionNet) into calendar_sessions."""
    if not ics_text or "BEGIN:VEVENT" not in ics_text.upper():
        raise ValueError("Die Datei bzw. der Link enthält keine gültigen Kalendertermine (.ics / VEVENT).")

    # Unfold folded iCalendar lines (CRLF + space/tab)
    unfolded = re.sub(r"\r?\n[ \t]", "", ics_text)
    events = re.findall(r"BEGIN:VEVENT(.*?)END:VEVENT", unfolded, flags=re.S | re.I)
    imported = 0
    for block in events[:120]:
        fields: Dict[str, str] = {}
        for line in block.splitlines():
            if ":" not in line:
                continue
            k, v = line.split(":", 1)
            key = k.split(";", 1)[0].strip().upper()
            fields[key] = v.strip()

        summary = fields.get("SUMMARY", "").replace("\\,", ",").replace("\\n", " ").strip()
        dtstart = fields.get("DTSTART", "")
        if not summary or not dtstart:
            continue
        m_date = re.match(r"^(\d{4})(\d{2})(\d{2})(?:T(\d{2})(\d{2}))?", dtstart)
        if not m_date:
            continue
        s_date = f"{m_date.group(1)}-{m_date.group(2)}-{m_date.group(3)}"
        s_time = f"{m_date.group(4)}:{m_date.group(5)}" if m_date.group(4) else "18:00"
        location = fields.get("LOCATION", "").replace("\\,", ",").strip()
        desc = fields.get("DESCRIPTION", "").replace("\\n", "\n").replace("\\,", ",").strip()
        uid = fields.get("UID", "").strip()
        create_calendar_session({
            "city": city,
            "title": summary[:160],
            "committee": summary[:120],
            "session_date": s_date,
            "start_time": s_time,
            "location": location[:160],
            "notes": desc[:500],
            "ics_uid": uid[:120],
        })
        imported += 1

    return {
        "imported_count": imported,
        "message": f"{imported} Sitzungstermin(e) aus dem Kalender (.ics) übernommen.",
    }


def export_sessions_ics(city: Optional[str] = None, include_deadlines: bool = True) -> str:
    """Export all stored sessions (and optional Antragsfrist reminders) as RFC 5545 .ics."""
    sessions = list_calendar_sessions(city=city)

    def _esc(val: str) -> str:
        return (val or "").replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")

    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//RatUndTat Kommunal//Sitzungskalender//DE",
        "CALSCALE:GREGORIAN",
        "X-WR-CALNAME:RatUndTat Sitzungskalender",
    ]
    now_stamp = dt.datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")

    for s in sessions:
        try:
            d_obj = dt.date.fromisoformat(s["session_date"])
        except ValueError:
            continue
        st = s.get("start_time") or "18:00"
        hh, mm = (int(st[:2]), int(st[3:5])) if re.match(r"^([01]\d|2[0-3]):[0-5]\d$", st) else (18, 0)
        start_dt = dt.datetime(d_obj.year, d_obj.month, d_obj.day, hh, mm)
        end_dt = start_dt + dt.timedelta(hours=2)
        motions = s.get("attached_motions") or []
        desc_lines = []
        if s.get("deadline_date"):
            desc_lines.append(f"Antragsfrist: {s['deadline_date']}")
        if s.get("attendance_notes"):
            desc_lines.append(f"Teilnahme / Vertretung: {s['attendance_notes']}")
        if s.get("agenda_items"):
            desc_lines.append("Tagesordnung & Fraktionslinie:")
            for ag in s["agenda_items"]:
                if ag.get("is_non_public"):
                    desc_lines.append(f"- {ag.get('top') or 'TOP'}: [Nichtöffentlich § 30 GO]")
                else:
                    sp = f" ({ag['speaker']})" if ag.get("speaker") else ""
                    desc_lines.append(f"- {ag.get('top') or 'TOP'}: {ag.get('title')} [{ag.get('position')}]{sp}")
        if motions:
            desc_lines.append("Zugeordnete Anträge:")
            for m in motions:
                desc_lines.append(f"- [{m.get('motion_type')}] {m.get('title')}")
        if s.get("notes"):
            desc_lines.append(s["notes"])

        lines.extend([
            "BEGIN:VEVENT",
            f"UID:ratspilot-session-{s['id']}@ratspilot.local",
            f"DTSTAMP:{now_stamp}",
            f"DTSTART:{start_dt.strftime('%Y%m%dT%H%M00')}",
            f"DTEND:{end_dt.strftime('%Y%m%dT%H%M00')}",
            f"SUMMARY:{_esc(s['title'])}",
            f"LOCATION:{_esc(s.get('location') or '')}",
            f"DESCRIPTION:{_esc(chr(10).join(desc_lines))}",
            "END:VEVENT",
        ])

        if include_deadlines and s.get("deadline_date"):
            try:
                dl_obj = dt.date.fromisoformat(s["deadline_date"])
                lines.extend([
                    "BEGIN:VEVENT",
                    f"UID:ratspilot-deadline-{s['id']}@ratspilot.local",
                    f"DTSTAMP:{now_stamp}",
                    f"DTSTART;VALUE=DATE:{dl_obj.strftime('%Y%m%d')}",
                    f"DTEND;VALUE=DATE:{(dl_obj + dt.timedelta(days=1)).strftime('%Y%m%d')}",
                    f"SUMMARY:{_esc('Antragsfrist: ' + s['title'])}",
                    f"DESCRIPTION:{_esc('Spätester Antragseingang für ' + s['title'] + ' am ' + s['session_date'])}",
                    "END:VEVENT",
                ])
            except ValueError:
                pass

    lines.append("END:VCALENDAR")

    def _fold_ics_line(line: str) -> str:
        # RFC 5545 § 3.1: fold content lines exceeding 75 UTF-8 octets using CRLF + single space without splitting multi-byte chars
        if len(line.encode("utf-8")) <= 75:
            return line
        chunks: List[str] = []
        cur = ""
        cur_bytes = 0
        limit = 75
        for ch in line:
            b = len(ch.encode("utf-8"))
            if cur_bytes + b > limit:
                chunks.append(cur)
                cur = ch
                cur_bytes = b
                limit = 74  # leading space takes 1 octet on continuation lines
            else:
                cur += ch
                cur_bytes += b
        if cur:
            chunks.append(cur)
        return "\r\n ".join(chunks)

    return "\r\n".join(_fold_ics_line(ln) for ln in lines) + "\r\n"


# --- Storage Stats & Optimization (Pruning + FTS5 Optimize + VACUUM) ---

def _db_file_bytes(path: pathlib.Path) -> int:
    total = 0
    for suffix in ("", "-wal", "-shm"):
        p = pathlib.Path(str(path) + suffix)
        if p.exists():
            total += p.stat().st_size
    return total


def get_storage_stats() -> Dict[str, Any]:
    from .ris_indexer import INDEX_DB_PATH
    fid = get_current_faction_id()
    app_bytes = _db_file_bytes(DB_PATH)
    idx_bytes = _db_file_bytes(INDEX_DB_PATH)
    total_bytes = app_bytes + idx_bytes
    with _conn() as conn:
        dossiers_cnt = conn.execute("SELECT COUNT(*) FROM dossiers WHERE faction_id = ?", (fid,)).fetchone()[0]
        motions_cnt = conn.execute("SELECT COUNT(*) FROM tracked_motions WHERE faction_id = ?", (fid,)).fetchone()[0]
        sessions_cnt = conn.execute("SELECT COUNT(*) FROM calendar_sessions WHERE faction_id = ?", (fid,)).fetchone()[0]
        try:
            briefings_cnt = conn.execute("SELECT COUNT(*) FROM daily_briefings WHERE faction_id = ?", (fid,)).fetchone()[0]
        except sqlite3.OperationalError:
            briefings_cnt = 0
    return {
        "app_db_kb": round(app_bytes / 1024, 1),
        "library_db_kb": round(idx_bytes / 1024, 1),
        "total_kb": round(total_bytes / 1024, 1),
        "total_mb": round(total_bytes / (1024 * 1024), 2),
        "dossiers_count": dossiers_cnt,
        "briefings_count": briefings_cnt,
        "motions_count": motions_cnt,
        "sessions_count": sessions_cnt,
    }


def optimize_storage() -> Dict[str, Any]:
    """Prune old history/briefings for the current faction, optimize FTS5 index, and VACUUM both SQLite databases."""
    from .ris_indexer import INDEX_DB_PATH
    fid = get_current_faction_id()
    before_bytes = _db_file_bytes(DB_PATH) + _db_file_bytes(INDEX_DB_PATH)
    pruned_dossiers = 0
    pruned_briefings = 0

    with _conn() as conn:
        cur1 = conn.execute(
            "DELETE FROM dossiers WHERE faction_id = ? AND id NOT IN (SELECT id FROM dossiers WHERE faction_id = ? ORDER BY id DESC LIMIT 10)",
            (fid, fid),
        )
        pruned_dossiers = cur1.rowcount or 0
        try:
            cur2 = conn.execute(
                "DELETE FROM daily_briefings WHERE faction_id = ? AND id NOT IN (SELECT id FROM daily_briefings WHERE faction_id = ? ORDER BY id DESC LIMIT 20)",
                (fid, fid),
            )
            pruned_briefings = cur2.rowcount or 0
        except sqlite3.OperationalError:
            pass
        conn.commit()
        conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        conn.execute("VACUUM")

    if INDEX_DB_PATH.exists():
        iconn = sqlite3.connect(str(INDEX_DB_PATH))
        try:
            iconn.execute("INSERT INTO archive_fts(archive_fts) VALUES('optimize')")
            iconn.commit()
            iconn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
            iconn.execute("VACUUM")
        finally:
            iconn.close()

    after_bytes = _db_file_bytes(DB_PATH) + _db_file_bytes(INDEX_DB_PATH)
    freed_kb = max(0.0, round((before_bytes - after_bytes) / 1024, 1))
    stats = get_storage_stats()
    return {
        **stats,
        "pruned_dossiers": pruned_dossiers,
        "pruned_briefings": pruned_briefings,
        "freed_kb": freed_kb,
        "message": f"Speicher optimiert: {freed_kb} KB freigegeben (aktuell gesamt {stats['total_mb']} MB).",
    }


VALID_CONTACT_CATEGORIES = ("fraktion", "sachkundig", "verwaltung", "presse_vereine")


def create_contact(data: Dict[str, Any]) -> Dict[str, Any]:
    name = str(data.get("name") or "").strip()
    if not name:
        raise ValueError("Bitte geben Sie einen Namen für den Kontakt oder die Stelle an.")
    cat = str(data.get("category") or "fraktion").strip().lower()
    if cat not in VALID_CONTACT_CATEGORIES:
        cat = "fraktion"
    fid = get_current_faction_id()
    now = dt.datetime.now().isoformat(timespec="seconds")
    with _conn() as conn:
        cur = conn.execute(
            """
            INSERT INTO contacts (
                faction_id, created_at, updated_at, name, category,
                role_or_department, committee, email, phone, notes
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                fid,
                now,
                now,
                name[:160],
                cat,
                str(data.get("role_or_department") or "").strip()[:160],
                str(data.get("committee") or "").strip()[:200],
                str(data.get("email") or "").strip()[:160],
                str(data.get("phone") or "").strip()[:80],
                str(data.get("notes") or "").strip()[:1000],
            ),
        )
        conn.commit()
        cid = int(cur.lastrowid)
    return get_contact(cid) or {}


def get_contact(contact_id: int) -> Optional[Dict[str, Any]]:
    fid = get_current_faction_id()
    with _conn() as conn:
        row = conn.execute(
            "SELECT * FROM contacts WHERE id = ? AND faction_id = ?",
            (contact_id, fid),
        ).fetchone()
    return dict(row) if row else None


def list_contacts(category: Optional[str] = None, query: Optional[str] = None) -> List[Dict[str, Any]]:
    fid = get_current_faction_id()
    where = ["faction_id = ?"]
    params: List[Any] = [fid]
    if category and category.strip().lower() in VALID_CONTACT_CATEGORIES:
        where.append("category = ?")
        params.append(category.strip().lower())
    q = (query or "").strip().lower()
    if q:
        where.append(
            "(lower(name) LIKE ? OR lower(role_or_department) LIKE ? OR lower(committee) LIKE ? OR lower(email) LIKE ? OR lower(notes) LIKE ?)"
        )
        params.extend([f"%{q}%"] * 5)
    with _conn() as conn:
        rows = conn.execute(
            f"SELECT * FROM contacts WHERE {' AND '.join(where)} ORDER BY category ASC, name COLLATE NOCASE ASC",
            params,
        ).fetchall()
    return [dict(r) for r in rows]


def update_contact(contact_id: int, updates: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    existing = get_contact(contact_id)
    if not existing:
        return None
    name = str(updates.get("name") if updates.get("name") is not None else existing["name"]).strip()
    if not name:
        raise ValueError("Bitte geben Sie einen Namen für den Kontakt an.")
    cat = str(updates.get("category") if updates.get("category") is not None else existing["category"]).strip().lower()
    if cat not in VALID_CONTACT_CATEGORIES:
        cat = existing["category"]
    role_dept = str(
        updates.get("role_or_department") if updates.get("role_or_department") is not None else existing.get("role_or_department", "")
    ).strip()[:160]
    committee = str(
        updates.get("committee") if updates.get("committee") is not None else existing.get("committee", "")
    ).strip()[:200]
    email = str(updates.get("email") if updates.get("email") is not None else existing.get("email", "")).strip()[:160]
    phone = str(updates.get("phone") if updates.get("phone") is not None else existing.get("phone", "")).strip()[:80]
    notes = str(updates.get("notes") if updates.get("notes") is not None else existing.get("notes", "")).strip()[:1000]
    now = dt.datetime.now().isoformat(timespec="seconds")
    fid = get_current_faction_id()
    with _conn() as conn:
        conn.execute(
            """
            UPDATE contacts
            SET updated_at = ?, name = ?, category = ?, role_or_department = ?,
                committee = ?, email = ?, phone = ?, notes = ?
            WHERE id = ? AND faction_id = ?
            """,
            (now, name[:160], cat, role_dept, committee, email, phone, notes, contact_id, fid),
        )
        conn.commit()
    return get_contact(contact_id)


def delete_contact(contact_id: int) -> bool:
    fid = get_current_faction_id()
    with _conn() as conn:
        cur = conn.execute("DELETE FROM contacts WHERE id = ? AND faction_id = ?", (contact_id, fid))
        conn.commit()
        return cur.rowcount > 0


# --- Fraktions-Aufgaben (To-Dos aus Fraktionssitzungen ohne formellen Antrag) ---

def list_tasks(include_done: bool = True, session_id: Optional[int] = None) -> List[Dict[str, Any]]:
    fid = get_current_faction_id()
    where = ["faction_id = ?"]
    params: List[Any] = [fid]
    if not include_done:
        where.append("done = 0")
    if session_id is not None:
        where.append("session_id = ?")
        params.append(int(session_id))
    with _conn() as conn:
        rows = conn.execute(
            f"SELECT * FROM faction_tasks WHERE {' AND '.join(where)} ORDER BY done ASC, CASE WHEN due_date = '' THEN '9999-12-31' ELSE due_date END ASC, id DESC",
            params,
        ).fetchall()
    return [
        {**dict(r), "done": bool(r["done"])}
        for r in rows
    ]


def create_task(data: Dict[str, Any]) -> Dict[str, Any]:
    title = str(data.get("title") or "").strip()
    if not title:
        raise ValueError("Bitte beschreiben Sie kurz die Aufgabe.")
    fid = get_current_faction_id()
    now = dt.datetime.now().isoformat(timespec="seconds")
    due = str(data.get("due_date") or "").strip()[:20]
    assignee = str(data.get("assignee") or "").strip()[:120]
    sid = data.get("session_id")
    sid_int = int(sid) if sid not in (None, "", 0) else None
    with _conn() as conn:
        cur = conn.execute(
            """
            INSERT INTO faction_tasks (faction_id, created_at, title, assignee, due_date, session_id, done)
            VALUES (?, ?, ?, ?, ?, ?, 0)
            """,
            (fid, now, title[:240], assignee, due, sid_int),
        )
        conn.commit()
        tid = int(cur.lastrowid)
        row = conn.execute("SELECT * FROM faction_tasks WHERE id = ? AND faction_id = ?", (tid, fid)).fetchone()
    return {**dict(row), "done": bool(row["done"])} if row else {}


def update_task(task_id: int, updates: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    fid = get_current_faction_id()
    with _conn() as conn:
        existing = conn.execute("SELECT * FROM faction_tasks WHERE id = ? AND faction_id = ?", (task_id, fid)).fetchone()
        if not existing:
            return None
        ed = dict(existing)
        title = str(updates.get("title") if updates.get("title") is not None else ed["title"]).strip()[:240]
        if not title:
            raise ValueError("Bitte geben Sie einen Text für die Aufgabe an.")
        assignee = str(updates.get("assignee") if updates.get("assignee") is not None else ed["assignee"]).strip()[:120]
        due_date = str(updates.get("due_date") if updates.get("due_date") is not None else ed["due_date"]).strip()[:20]
        done_val = int(bool(updates["done"])) if updates.get("done") is not None else int(ed["done"])
        conn.execute(
            "UPDATE faction_tasks SET title = ?, assignee = ?, due_date = ?, done = ? WHERE id = ? AND faction_id = ?",
            (title, assignee, due_date, done_val, task_id, fid),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM faction_tasks WHERE id = ? AND faction_id = ?", (task_id, fid)).fetchone()
    return {**dict(row), "done": bool(row["done"])} if row else None


def delete_task(task_id: int) -> bool:
    fid = get_current_faction_id()
    with _conn() as conn:
        cur = conn.execute("DELETE FROM faction_tasks WHERE id = ? AND faction_id = ?", (task_id, fid))
        conn.commit()
        return cur.rowcount > 0


def seed_showcase_demo(force: bool = False) -> Dict[str, Any]:
    """Populate a realistic, ready-to-click municipal faction showcase (sessions, TOPs, motions, tasks, contacts, budget)."""
    existing_sessions = list_calendar_sessions()
    existing_motions = list_tracked_motions()
    has_upcoming = any(
        s.get("days_until_session") is not None and s["days_until_session"] >= 0
        for s in existing_sessions
    )
    if not force and (has_upcoming or existing_motions):
        return {
            "seeded": False,
            "message": "Es sind bereits eigene aktuelle Sitzungen oder Anträge vorhanden.",
        }

    if force:
        demo_sess_titles = {"Bau- und Verkehrsausschuss", "Rat der Stadt"}
        for s in existing_sessions:
            if (s.get("title") or "").strip() in demo_sess_titles and s.get("id"):
                delete_calendar_session(int(s["id"]))
        demo_mot_titles = {
            "Sichere Querungshilfe & Tempo 30 vor der Grundschule West",
            "Sanierungsplan für Schultoiletten an allen Grundschulen",
            "Trinkwasserbrunnen am Bahnhof und im Stadtpark",
        }
        for m in existing_motions:
            if (m.get("title") or "").strip() in demo_mot_titles and m.get("id"):
                delete_tracked_motion(int(m["id"]))
        demo_task_titles = {
            "Vertretung im Bauausschuss beim Ratsbüro melden",
            "Elternbeirat Grundschule West wegen Tempo-30-Antrag anrufen",
            "Pressemitteilung zur Radweg-Sanierung vorbereiten",
        }
        for t in list_tasks(include_done=True):
            if (t.get("title") or "").strip() in demo_task_titles and t.get("id"):
                delete_task(int(t["id"]))

    prof = get_profile()
    city = str(prof.get("city") or "Kerpen").strip()
    state_code = str(prof.get("state_code") or "NW").strip().upper() or "NW"
    def _next_council_day(base: dt.date, min_days: int) -> str:
        d = base + dt.timedelta(days=min_days)
        for _ in range(40):
            in_xmas_recess = (d.month == 12 and d.day >= 23) or (d.month == 1 and d.day <= 6)
            is_holiday = (d.month == 5 and d.day == 1) or (d.month == 10 and d.day == 3)
            # Kommunale Räte & Ausschüsse tagen fast immer Di (1), Mi (2) oder Do (3)
            if not in_xmas_recess and not is_holiday and d.weekday() in (1, 2, 3):
                return d.isoformat()
            d += dt.timedelta(days=1)
        return d.isoformat()

    def _next_workday(base: dt.date, min_days: int) -> str:
        d = base + dt.timedelta(days=min_days)
        for _ in range(20):
            is_off = (
                d.weekday() >= 5
                or (d.month == 1 and d.day == 1)
                or (d.month == 12 and d.day in (24, 25, 26, 31))
                or (d.month == 5 and d.day == 1)
                or (d.month == 10 and d.day == 3)
            )
            if not is_off:
                return d.isoformat()
            d += dt.timedelta(days=1)
        return d.isoformat()

    today = dt.date.today()
    s1_date = _next_council_day(today, 16)
    s2_date = _next_council_day(dt.date.fromisoformat(s1_date), 12)
    overdue_date = (today - dt.timedelta(days=12)).isoformat()
    due_soon_date = _next_workday(today, 3)

    # 1. Realistic Contacts (Fraktion, Sachkundige, Ratsbüro, Kämmerei)
    existing_names = {c.get("name", "").lower() for c in list_contacts()}
    sample_contacts = [
        {
            "name": "Lisa Schneider",
            "category": "fraktion",
            "role_or_department": "Fraktionsvorsitzende",
            "committee": "Haupt- und Finanzausschuss, Rat",
            "email": "l.schneider@muster-fraktion.de",
            "phone": "0171 4401201",
            "notes": "Spricht zu Haushalt & Verkehr.",
        },
        {
            "name": "Markus Weber",
            "category": "fraktion",
            "role_or_department": "Stellv. Fraktionsvorsitzender",
            "committee": "Bau- und Verkehrsausschuss",
            "email": "m.weber@muster-fraktion.de",
            "phone": "0172 8832104",
            "notes": "Vertritt Lisa Schneider im Hauptausschuss.",
        },
        {
            "name": "Sabine Klein",
            "category": "sachkundig",
            "role_or_department": "Sachkundige Bürgerin",
            "committee": "Schul- und Kitaausschuss",
            "email": "s.klein@muster-fraktion.de",
            "phone": "0176 5510922",
            "notes": "Ansprechpartnerin für Elternbeiräte.",
        },
        {
            "name": "Ratsbüro / Sitzungsdienst",
            "category": "verwaltung",
            "role_or_department": "Einreichung Anträge & Vertretungen",
            "committee": "Rat & alle Fachausschüsse",
            "email": "ratsbuero@muster-kommune.de",
            "phone": "02237 58-100",
            "notes": "Anträge fristgerecht per E-Mail als PDF/Word einreichen.",
        },
        {
            "name": "Kämmerei / Haushaltsabteilung",
            "category": "verwaltung",
            "role_or_department": "Finanzen & Produktkonten",
            "committee": "Haupt- und Finanzausschuss",
            "email": "kaemmerei@muster-kommune.de",
            "phone": "02237 58-210",
            "notes": "Rückfragen zu Deckungsvorschlägen & Fördermitteln.",
        },
    ]
    contacts_added = 0
    for c in sample_contacts:
        if c["name"].lower() not in existing_names:
            create_contact(c)
            contacts_added += 1

    # 2. Two realistic upcoming sessions with rich TOPs, Ampel-Votum, Redner & NÖ
    sess1 = create_calendar_session({
        "city": city,
        "title": "Bau- und Verkehrsausschuss",
        "committee": "Bau- und Verkehrsausschuss",
        "session_date": s1_date,
        "start_time": "18:00",
        "location": "Rathaus, Großer Sitzungssaal",
        "attendance_notes": "Regulär: Markus Weber, Lisa Schneider (Vertretung bei Ausfall: Sabine Klein)",
        "agenda_items": [
            {
                "top": "TOP 1",
                "title": "Sanierung Schulweg & Radweg Nordstraße",
                "ref": "DS 0214/2026",
                "position": "Zustimmung",
                "speaker": "Markus Weber",
                "is_non_public": False,
                "notes": "Wichtige Schulwegsicherheit; Förderquote 80 % aus Landesprogramm hervorheben.",
                "result": "",
            },
            {
                "top": "TOP 2",
                "title": "Erhöhung der Parkgebühren im Ortskern",
                "ref": "DS 0219/2026",
                "position": "Änderungsantrag",
                "speaker": "Lisa Schneider",
                "is_non_public": False,
                "notes": "Erste 30 Minuten Brötchentaste kostenfrei erhalten, damit Einzelhandel nicht leidet.",
                "result": "",
            },
            {
                "top": "TOP 3",
                "title": "Neubau Kita Süd – Kostenfortschreibung (+420.000 EUR)",
                "ref": "DS 0223/2026",
                "position": "Offen",
                "speaker": "Sabine Klein",
                "is_non_public": False,
                "notes": "Nachfragen zu Folgekosten, Zeitplan und Deckung im Produktkonto 0601.",
                "result": "",
            },
            {
                "top": "TOP 4",
                "title": "Rückbau von 12 öffentlichen Sitzbänken am Marktplatz",
                "ref": "DS 0225/2026",
                "position": "Ablehnung",
                "speaker": "Markus Weber",
                "is_non_public": False,
                "notes": "Seniorenbeirat wurde nicht beteiligt — Aufenthaltsqualität erhalten.",
                "result": "",
            },
            {
                "top": "TOP 5",
                "title": "Grundstücksankauf Erweiterungsfläche Grundschule West",
                "ref": "DS 0228/2026",
                "position": "Zustimmung",
                "speaker": "Lisa Schneider",
                "is_non_public": True,
                "notes": "Nichtöffentlich (§ 30 GO): Kaufpreis im Rahmen des Bodenrichtwerts.",
                "result": "",
            },
        ],
    })
    create_calendar_session({
        "city": city,
        "title": "Rat der Stadt",
        "committee": "Rat der Stadt",
        "session_date": s2_date,
        "start_time": "17:30",
        "location": "Rathaus, Ratssaal",
        "attendance_notes": "Vollständige Fraktion eingeplant",
        "agenda_items": [
            {
                "top": "TOP 1",
                "title": "Haushaltssatzung & Stellenplan 2026",
                "ref": "DS 0200/2026",
                "position": "Änderungsantrag",
                "speaker": "Lisa Schneider",
                "is_non_public": False,
                "notes": "Eigene Schwerpunkte: Schultoiletten, Radwege, solide Finanzen.",
                "result": "",
            },
            {
                "top": "TOP 2",
                "title": "Bericht der Verwaltung zum Stand der Schultoiletten-Sanierung",
                "ref": "DS 0231/2026",
                "position": "Offen",
                "speaker": "Sabine Klein",
                "is_non_public": False,
                "notes": "Konkrete Fertigstellungstermine je Schule abfragen.",
                "result": "",
            },
        ],
    })

    # 3. Three realistic tracked motions (1 in Abstimmung + comment, 1 Beschlossen + overdue, 1 Eingereicht + admin reply)
    m1 = create_tracked_motion({
        "city": city,
        "title": "Sichere Querungshilfe & Tempo 30 vor der Grundschule West",
        "motion_type": "Prüfantrag",
        "status": "In Abstimmung",
        "owner": "Markus Weber",
        "committee": "Bau- und Verkehrsausschuss",
        "reference": "Entwurf-01",
        "session_date": s1_date,
        "notes": "Verwaltung soll Querungshilfe und zeitlich begrenztes Tempo 30 prüfen inkl. Kostenschätzung.",
        "draft_text": f"# Prüfantrag: Sichere Querungshilfe & Tempo 30 vor der Grundschule West\n\n**An den Bürgermeister / die Bürgermeisterin der Stadt {city}**\n\n## Beschlussvorschlag\nDie Verwaltung wird beauftragt, bis zur übernächsten Sitzung des Bau- und Verkehrsausschusses die Einrichtung einer Querungshilfe sowie von Tempo 30 vor der Grundschule West zu prüfen und die voraussichtlichen Kosten darzustellen.\n\n## Begründung\nElternbeirat und Anwohner melden regelmäßig gefährliche Überholmanöver zum Schulbeginn. Die Maßnahme stärkt die Schulwegsicherheit ohne großen baulichen Aufwand.",
    })
    if m1.get("id") and sess1.get("id"):
        assign_motion_to_session(int(m1["id"]), int(sess1["id"]))
        add_motion_comment(int(m1["id"]), "Lisa Schneider", "Sehr guter Entwurf — bitte noch kurz mit dem Elternbeirat abstimmen, dann geben wir ihn am Montag frei.")

    create_tracked_motion({
        "city": city,
        "title": "Sanierungsplan für Schultoiletten an allen Grundschulen",
        "motion_type": "Beschlussantrag",
        "status": "Beschlossen",
        "owner": "Sabine Klein",
        "committee": "Schul- und Kitaausschuss",
        "reference": "DS 0142/2025",
        "followup_date": overdue_date,
        "notes": "Einstimmig beschlossen — Verwaltung sollte nach 6 Monaten den Maßnahmenplan vorlegen.",
        "draft_text": f"# Beschlussantrag: Sanierungsplan Schultoiletten\n\nDer Rat der Stadt {city} beschließt die Erstellung eines verbindlichen Prioritäten- und Zeitplans für die Sanierung der Schultoiletten an allen städtischen Grundschulen.",
    })

    m3 = create_tracked_motion({
        "city": city,
        "title": "Trinkwasserbrunnen am Bahnhof und im Stadtpark",
        "motion_type": "Anfrage",
        "status": "Eingereicht",
        "owner": "Lisa Schneider",
        "committee": "Umweltausschuss",
        "reference": "DS 0198/2026",
        "notes": "Anfrage zu Fördermöglichkeiten über Landesprogramm Klimaanpassung.",
    })
    if m3.get("id"):
        update_tracked_motion(int(m3["id"]), {
            "admin_reply": "Verwaltung teilt mit: Zwei Standorte (Bahnhofsvorplatz & Stadtpark) sind technisch geeignet; Förderantrag beim Land (80 % Quote) ist für Q2 in Vorbereitung.",
        })

    # 4. Three realistic operational faction tasks
    create_task({"title": "Vertretung im Bauausschuss beim Ratsbüro melden", "assignee": "Lisa Schneider", "due_date": due_soon_date})
    create_task({"title": "Elternbeirat Grundschule West wegen Tempo-30-Antrag anrufen", "assignee": "Sabine Klein", "due_date": due_soon_date})
    create_task({"title": "Pressemitteilung zur Radweg-Sanierung vorbereiten", "assignee": "Markus Weber", "due_date": s1_date})

    # 5. Seed sample budget & base sources so Fraktions-Gedächtnis works immediately
    try:
        from .federal_connectors import seed_four_level_sample_budgets
        seed_four_level_sample_budgets(city=city, state_code=state_code)
    except Exception:
        pass

    return {
        "seeded": True,
        "city": city,
        "contacts_added": contacts_added,
        "message": f"Muster-Fraktion für {city} geladen: 2 Sitzungen mit TOPs, 3 Anträge, 3 Aufgaben, Kontakte & Beispiel-Haushalt stehen bereit.",
    }


def get_weekly_overview() -> Dict[str, Any]:
    """Home overview ('Übersicht') for a Fraktionsgeschäftsführer:
    upcoming sessions, active & expired deadlines, open drafts, submitted motions, overdue followups,
    actionable hints, contact summary, and latest regional news briefing."""
    prof = get_profile()
    sessions = list_calendar_sessions()
    motions = list_tracked_motions()
    contacts = list_contacts()
    open_tasks = list_tasks(include_done=False)

    upcoming_sessions = [
        s for s in sessions
        if s.get("days_until_session") is not None and 0 <= s["days_until_session"] <= 60
    ][:6]
    urgent_deadlines = [
        s for s in sessions
        if s.get("days_until_deadline") is not None
        and s.get("days_until_session") is not None
        and s["days_until_session"] >= 0
        and 0 <= s["days_until_deadline"] <= 14
    ][:5]
    expired_deadlines = [
        s for s in sessions
        if s.get("days_until_deadline") is not None
        and s.get("days_until_session") is not None
        and s["days_until_session"] >= 0
        and s["days_until_deadline"] < 0
    ][:5]
    due_motions = [
        m for m in motions if m.get("due_state") in ("ueberfaellig", "bald_faellig")
    ][:6]
    open_drafts = [
        m for m in motions if m.get("status") in ("Entwurf", "In Abstimmung", "Freigegeben")
    ][:6]
    submitted_motions = [
        m for m in motions if m.get("status") in ("Eingereicht", "Im Ausschuss")
    ][:6]

    latest_briefing = None
    try:
        from .daily_radar import get_daily_briefing, list_daily_briefings
        b_list = list_daily_briefings()
        if b_list:
            latest_briefing = get_daily_briefing(int(b_list[0]["id"]))
    except Exception:
        latest_briefing = None

    checklist_summary = {"completed_count": 0, "total_count": 6, "percent": 0}
    try:
        from .ris_indexer import get_document_checklist
        cl = get_document_checklist(prof.get("city") or "")
        checklist_summary = {
            "completed_count": cl.get("completed_count", 0),
            "total_count": cl.get("total_count", 6),
            "percent": cl.get("percent", 0),
        }
    except Exception:
        pass

    def _fmt_de(iso_str: Any) -> str:
        s = str(iso_str or "").strip()
        if len(s) >= 10 and s[4] == "-" and s[7] == "-":
            return f"{s[8:10]}.{s[5:7]}.{s[0:4]}"
        return s

    hints: List[Dict[str, str]] = []
    if urgent_deadlines:
        s0 = urgent_deadlines[0]
        d_rem = s0.get("days_until_deadline", 0)
        tag_lbl = "Tag" if d_rem == 1 else "Tagen"
        when_txt = "heute" if d_rem == 0 else f"in {d_rem} {tag_lbl} ({_fmt_de(s0.get('deadline_date'))})"
        hints.append({
            "kind": "deadline",
            "level": "warn",
            "text": f"Antragsfrist für „{s0['title']}“ endet {when_txt}.",
            "target_mode": "kalender",
            "action_label": "Zu Sitzungen",
        })
    if expired_deadlines:
        n_exp = len(expired_deadlines)
        s_lbl = "anstehenden Sitzung" if n_exp == 1 else f"{n_exp} anstehenden Sitzungen"
        hints.append({
            "kind": "expired_deadline",
            "level": "danger",
            "text": f"Bei {'einer ' + s_lbl if n_exp == 1 else s_lbl} ist die reguläre Antragsfrist abgelaufen (Anfrage oder Dringlichkeit nach Geschäftsordnung prüfen).",
            "target_mode": "kalender",
            "action_label": "Sitzung prüfen",
        })
    if due_motions:
        n_due = len(due_motions)
        due_txt = (
            "1 Vorgang hat das Wiedervorlage-Datum erreicht — Sachstand bei der Verwaltung abfragen."
            if n_due == 1
            else f"{n_due} Vorgänge haben das Wiedervorlage-Datum erreicht — Sachstand bei der Verwaltung abfragen."
        )
        hints.append({
            "kind": "due_motion",
            "level": "danger",
            "text": due_txt,
            "target_mode": "tracker",
            "action_label": "Sachstand prüfen",
        })
    unassigned_open = [m for m in open_drafts if not (m.get("owner") or "").strip()]
    if unassigned_open:
        n_un = len(unassigned_open)
        un_txt = (
            "1 offener Entwurf ohne zuständige Person — Zuständigkeit für die Fraktionssitzung festlegen."
            if n_un == 1
            else f"{n_un} offene Entwürfe ohne zuständige Person — Zuständigkeit für die Fraktionssitzung festlegen."
        )
        hints.append({
            "kind": "unassigned",
            "level": "info",
            "text": un_txt,
            "target_mode": "tracker",
            "action_label": "Zuweisen",
        })
    if checklist_summary["completed_count"] < 2:
        hints.append({
            "kind": "setup_docs",
            "level": "info",
            "text": f"Unterlagen-Basis: {checklist_summary['completed_count']} von {checklist_summary['total_count']} Kerndokumenten hinterlegt (Haushaltsplan & Wahlprogramm verbessern alle Entwürfe).",
            "target_mode": "bibliothek",
            "action_label": "Unterlagen öffnen",
        })
    if not contacts:
        hints.append({
            "kind": "setup_contacts",
            "level": "info",
            "text": "Kontaktbuch ist noch leer — hinterlegen Sie Fraktionsmitglieder sowie wichtige Stellen (z. B. Ratsbüro, Kämmerei) für schnelle Vertretungen.",
            "target_mode": "kontakte",
            "action_label": "Kontakte anlegen",
        })

    has_items = bool(upcoming_sessions or urgent_deadlines or expired_deadlines or due_motions or open_drafts or submitted_motions)
    return {
        "today": dt.date.today().isoformat(),
        "profile_summary": {
            "city": prof.get("city", "Kerpen"),
            "state_code": prof.get("state_code", "NW"),
            "council_type": prof.get("council_type", "Rat der Stadt"),
            "faction_name": prof.get("faction_name", "Ratsfraktion"),
            "motion_deadline_days": prof.get("motion_deadline_days", 14),
        },
        "has_items": has_items,
        "upcoming_sessions": upcoming_sessions,
        "urgent_deadlines": urgent_deadlines,
        "expired_deadlines": expired_deadlines,
        "due_motions": due_motions,
        "open_drafts": open_drafts,
        "submitted_motions": submitted_motions,
        "open_tasks": open_tasks[:10],
        "hints": hints,
        "checklist": checklist_summary,
        "latest_briefing": latest_briefing,
        "counts": {
            "sessions": len(upcoming_sessions),
            "deadlines": len(urgent_deadlines),
            "expired_deadlines": len(expired_deadlines),
            "due_motions": len(due_motions),
            "open_drafts": len(open_drafts),
            "submitted_motions": len(submitted_motions),
            "contacts": len(contacts),
            "open_tasks": len(open_tasks),
        },
    }
