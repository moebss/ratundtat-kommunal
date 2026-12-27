"""Multi-Tenant Auth (Lokal PBKDF2 + Supabase GoTrue), eigene Fraktions-Umgebungen, Nutzerprofile & App-Einstellungen."""

from __future__ import annotations
import datetime as dt
import hashlib
import hmac
import json
import os
import pathlib
import secrets
import sqlite3
from typing import Any, Dict, List, Optional

import requests

from .sources_engine import validate_public_url

AUTH_DB_PATH = pathlib.Path(__file__).resolve().parent.parent / "data" / "ratspilot.db"

DEFAULT_APP_SETTINGS: Dict[str, Any] = {
    "auth_mode": "local",  # 'local' | 'supabase'
    "supabase_url": os.environ.get("SUPABASE_URL", ""),
    "supabase_anon_key": os.environ.get("SUPABASE_ANON_KEY", ""),
    "default_framing": "aus",
    "default_auto_archive": True,
    "default_auto_save_pdf": True,
    "default_llm_provider": "local",
    "compact_ui": False,
    "font_scale": "normal",  # 'normal' | 'large'
}


def _conn() -> sqlite3.Connection:
    AUTH_DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(AUTH_DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS factions (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            city TEXT NOT NULL DEFAULT 'Kerpen',
            state_code TEXT NOT NULL DEFAULT 'NW',
            invite_code TEXT UNIQUE NOT NULL,
            created_at TEXT NOT NULL
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id TEXT PRIMARY KEY,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            display_name TEXT NOT NULL,
            role_title TEXT NOT NULL DEFAULT 'Ratsmitglied',
            preferred_committee TEXT NOT NULL DEFAULT '',
            personal_signature TEXT NOT NULL DEFAULT '',
            faction_id TEXT NOT NULL,
            member_role TEXT NOT NULL DEFAULT 'mitglied',
            auth_provider TEXT NOT NULL DEFAULT 'local',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS sessions (
            token TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            faction_id TEXT NOT NULL,
            created_at TEXT NOT NULL,
            expires_at TEXT NOT NULL
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS app_settings (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            settings_json TEXT NOT NULL DEFAULT '{}',
            updated_at TEXT NOT NULL DEFAULT ''
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS faction_settings (
            faction_id TEXT PRIMARY KEY,
            settings_json TEXT NOT NULL DEFAULT '{}',
            updated_at TEXT NOT NULL DEFAULT ''
        )
        """
    )
    return conn


def _hash_password(password: str, salt: Optional[str] = None) -> str:
    s = salt or secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), s.encode("utf-8"), 120_000)
    return f"pbkdf2_sha256${s}${dk.hex()}"


def _verify_password(password: str, stored: str) -> bool:
    try:
        _, salt, expected = stored.split("$", 2)
        candidate = _hash_password(password, salt).split("$", 2)[2]
        return hmac.compare_digest(candidate, expected)
    except Exception:
        return False


def _make_invite_code(name: str) -> str:
    prefix = "".join(ch for ch in (name or "FRK").upper() if ch.isalnum())[:4] or "FRK"
    return f"{prefix}-{secrets.token_hex(3).upper()}"


# --- General App Settings (Global Auth/Supabase) & Tenant-Isolated Faction Preferences ---

_FACTION_SCOPED_SETTING_KEYS = (
    "default_framing",
    "default_auto_archive",
    "default_auto_save_pdf",
    "default_llm_provider",
    "compact_ui",
    "font_scale",
)
_GLOBAL_SERVER_SETTING_KEYS = (
    "auth_mode",
    "supabase_url",
    "supabase_anon_key",
)


def _active_faction_id(explicit_fid: Optional[str] = None) -> str:
    if explicit_fid:
        return explicit_fid.strip() or "local-demo"
    try:
        from .saas_security import get_current_faction_id
        return get_current_faction_id()
    except Exception:
        return "local-demo"


def get_app_settings(mask_secrets: bool = True, faction_id: Optional[str] = None) -> Dict[str, Any]:
    fid = _active_faction_id(faction_id)
    with _conn() as conn:
        row = conn.execute("SELECT settings_json, updated_at FROM app_settings WHERE id = 1").fetchone()
        frow = conn.execute("SELECT settings_json, updated_at FROM faction_settings WHERE faction_id = ?", (fid,)).fetchone()
    global_stored = json.loads(row["settings_json"]) if row else {}
    faction_stored = json.loads(frow["settings_json"]) if frow else {}

    merged = dict(DEFAULT_APP_SETTINGS)
    for k in _GLOBAL_SERVER_SETTING_KEYS:
        if k in global_stored:
            merged[k] = global_stored[k]
    # Fallback to global_stored only for local-demo legacy installs if faction_settings not yet written
    for k in _FACTION_SCOPED_SETTING_KEYS:
        if k in faction_stored:
            merged[k] = faction_stored[k]
        elif fid == "local-demo" and k in global_stored:
            merged[k] = global_stored[k]

    merged["has_supabase_key"] = bool((merged.get("supabase_anon_key") or "").strip())
    merged["supabase_configured"] = bool(
        (merged.get("supabase_url") or "").strip() and merged["has_supabase_key"]
    )
    if mask_secrets:
        merged["supabase_anon_key"] = ""
    merged["updated_at"] = (frow["updated_at"] if frow else "") or (row["updated_at"] if row else "")
    return merged


def save_app_settings(data: Dict[str, Any], faction_id: Optional[str] = None) -> Dict[str, Any]:
    fid = _active_faction_id(faction_id)
    cur = get_app_settings(mask_secrets=False, faction_id=fid)
    merged = {**cur}
    for k in DEFAULT_APP_SETTINGS:
        if k in data and data[k] is not None:
            merged[k] = data[k]
    if not str(data.get("supabase_anon_key") or "").strip() and not data.get("clear_supabase_key"):
        merged["supabase_anon_key"] = cur.get("supabase_anon_key", "")
    sb_url = str(merged.get("supabase_url") or "").strip().rstrip("/")
    if sb_url:
        validate_public_url(sb_url)
    merged["supabase_url"] = sb_url
    if merged.get("auth_mode") not in ("local", "supabase"):
        merged["auth_mode"] = "local"
    if merged.get("font_scale") not in ("normal", "large"):
        merged["font_scale"] = "normal"

    now = dt.datetime.now().isoformat(timespec="seconds")
    global_payload = {k: merged[k] for k in _GLOBAL_SERVER_SETTING_KEYS}
    faction_payload = {k: merged[k] for k in _FACTION_SCOPED_SETTING_KEYS}
    with _conn() as conn:
        # Only overwrite server-wide auth/supabase config if caller explicitly sent global keys
        if any(k in data for k in (*_GLOBAL_SERVER_SETTING_KEYS, "clear_supabase_key")):
            conn.execute(
                """
                INSERT INTO app_settings (id, settings_json, updated_at)
                VALUES (1, ?, ?)
                ON CONFLICT(id) DO UPDATE SET settings_json = excluded.settings_json, updated_at = excluded.updated_at
                """,
                (json.dumps(global_payload, ensure_ascii=False), now),
            )
        conn.execute(
            """
            INSERT INTO faction_settings (faction_id, settings_json, updated_at)
            VALUES (?, ?, ?)
            ON CONFLICT(faction_id) DO UPDATE SET settings_json = excluded.settings_json, updated_at = excluded.updated_at
            """,
            (fid, json.dumps(faction_payload, ensure_ascii=False), now),
        )
        conn.commit()
    return get_app_settings(mask_secrets=True, faction_id=fid)


# --- Optional Supabase GoTrue Verification ---

def _supabase_auth_request(endpoint_path: str, payload: Dict[str, Any], settings: Dict[str, Any]) -> Dict[str, Any]:
    sb_url = (settings.get("supabase_url") or "").rstrip("/")
    sb_key = (settings.get("supabase_anon_key") or "").strip()
    if not sb_url or not sb_key:
        raise ValueError("Supabase URL und Anon Key sind noch nicht in den Einstellungen hinterlegt.")
    url = validate_public_url(f"{sb_url}{endpoint_path}")
    resp = requests.post(
        url,
        headers={"apikey": sb_key, "Content-Type": "application/json"},
        json=payload,
        timeout=12,
    )
    data = resp.json() if resp.content else {}
    if resp.status_code >= 400:
        msg = data.get("error_description") or data.get("msg") or data.get("message") or "Supabase Auth Fehler"
        raise ValueError(f"Supabase Auth: {msg}")
    return data


# --- Registration, Login, Session, Personal User Profile, Faction Members ---

def _create_session(conn: sqlite3.Connection, user_id: str, faction_id: str) -> str:
    token = secrets.token_urlsafe(32)
    now = dt.datetime.now()
    expires = now + dt.timedelta(days=14)
    conn.execute(
        "INSERT INTO sessions (token, user_id, faction_id, created_at, expires_at) VALUES (?, ?, ?, ?, ?)",
        (token, user_id, faction_id, now.isoformat(timespec="seconds"), expires.isoformat(timespec="seconds")),
    )
    return token


def register_user(data: Dict[str, Any]) -> Dict[str, Any]:
    """Register a user and either create a new isolated faction workspace or join via invite code."""
    email = str(data.get("email") or "").strip().lower()
    password = str(data.get("password") or "")
    display_name = str(data.get("display_name") or "").strip()
    if not email or "@" not in email:
        raise ValueError("Bitte eine gültige E-Mail-Adresse angeben.")
    if len(password) < 6:
        raise ValueError("Das Passwort muss mindestens 6 Zeichen lang sein.")
    if not display_name:
        display_name = email.split("@")[0]

    settings = get_app_settings(mask_secrets=False)
    auth_provider = "local"
    if settings.get("auth_mode") == "supabase" and settings.get("supabase_configured"):
        _supabase_auth_request("/auth/v1/signup", {"email": email, "password": password}, settings)
        auth_provider = "supabase"

    invite_code = str(data.get("invite_code") or "").strip().upper()
    faction_name = str(data.get("faction_name") or "").strip() or "Neue Ratsfraktion"
    city = str(data.get("city") or "Kerpen").strip()
    state_code = str(data.get("state_code") or "NW").strip().upper()
    role_title = str(data.get("role_title") or "Ratsmitglied").strip()
    now = dt.datetime.now().isoformat(timespec="seconds")

    with _conn() as conn:
        if conn.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone():
            raise ValueError("Diese E-Mail-Adresse ist bereits registriert. Bitte anmelden.")

        if invite_code:
            fac = conn.execute("SELECT * FROM factions WHERE invite_code = ?", (invite_code,)).fetchone()
            if not fac:
                raise ValueError(f"Einladungscode '{invite_code}' wurde nicht gefunden.")
            faction_id = fac["id"]
            member_role = "mitglied"
        else:
            faction_id = f"fac_{secrets.token_hex(6)}"
            code = _make_invite_code(faction_name)
            conn.execute(
                "INSERT INTO factions (id, name, city, state_code, invite_code, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                (faction_id, faction_name, city, state_code, code, now),
            )
            member_role = "vorsitz"

        user_id = f"usr_{secrets.token_hex(6)}"
        pw_hash = _hash_password(password)
        conn.execute(
            """
            INSERT INTO users (
                id, email, password_hash, display_name, role_title, preferred_committee,
                personal_signature, faction_id, member_role, auth_provider, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, '', ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id, email, pw_hash, display_name, role_title,
                f"{display_name}, {role_title}", faction_id, member_role, auth_provider, now, now,
            ),
        )
        token = _create_session(conn, user_id, faction_id)
        conn.commit()

    return {"token": token, **get_session_context(token)}


def login_user(email: str, password: str) -> Dict[str, Any]:
    em = (email or "").strip().lower()
    if not em or not password:
        raise ValueError("Bitte E-Mail und Passwort angeben.")

    settings = get_app_settings(mask_secrets=False)
    use_sb = settings.get("auth_mode") == "supabase" and settings.get("supabase_configured")
    if use_sb:
        _supabase_auth_request("/auth/v1/token?grant_type=password", {"email": em, "password": password}, settings)

    with _conn() as conn:
        user = conn.execute("SELECT * FROM users WHERE email = ?", (em,)).fetchone()
        if not user:
            raise ValueError("Konto nicht gefunden. Bitte zuerst registrieren.")
        if not use_sb and not _verify_password(password, user["password_hash"]):
            raise ValueError("E-Mail oder Passwort ist nicht korrekt.")
        token = _create_session(conn, user["id"], user["faction_id"])
        conn.commit()

    return {"token": token, **get_session_context(token)}


def logout_session(token: str) -> None:
    if not token:
        return
    with _conn() as conn:
        conn.execute("DELETE FROM sessions WHERE token = ?", (token,))
        conn.commit()


def get_session_context(token: Optional[str]) -> Dict[str, Any]:
    """Return authenticated user, their isolated faction workspace, and faction members (or guest context)."""
    if not token:
        return {"authenticated": False, "user": None, "faction": None, "members": []}
    with _conn() as conn:
        sess = conn.execute("SELECT * FROM sessions WHERE token = ?", (token,)).fetchone()
        if not sess:
            return {"authenticated": False, "user": None, "faction": None, "members": []}
        if sess["expires_at"] < dt.datetime.now().isoformat(timespec="seconds"):
            conn.execute("DELETE FROM sessions WHERE token = ?", (token,))
            conn.commit()
            return {"authenticated": False, "user": None, "faction": None, "members": []}

        user = conn.execute(
            """
            SELECT id, email, display_name, role_title, preferred_committee,
                   personal_signature, faction_id, member_role, auth_provider, created_at
            FROM users WHERE id = ?
            """,
            (sess["user_id"],),
        ).fetchone()
        if not user:
            return {"authenticated": False, "user": None, "faction": None, "members": []}

        fac = conn.execute("SELECT * FROM factions WHERE id = ?", (user["faction_id"],)).fetchone()
        members = conn.execute(
            "SELECT id, display_name, email, role_title, member_role FROM users WHERE faction_id = ? ORDER BY created_at ASC",
            (user["faction_id"],),
        ).fetchall()

    return {
        "authenticated": True,
        "user": dict(user),
        "faction": dict(fac) if fac else None,
        "members": [dict(m) for m in members],
    }


def update_user_profile(token: str, data: Dict[str, Any]) -> Dict[str, Any]:
    ctx = get_session_context(token)
    if not ctx["authenticated"]:
        raise ValueError("Bitte zuerst anmelden, um das persönliche Nutzerprofil zu bearbeiten.")
    uid = ctx["user"]["id"]
    now = dt.datetime.now().isoformat(timespec="seconds")

    display_name = str(data.get("display_name") or ctx["user"]["display_name"]).strip()
    role_title = str(data.get("role_title") or ctx["user"]["role_title"]).strip()
    preferred_committee = str(data.get("preferred_committee") if data.get("preferred_committee") is not None else ctx["user"]["preferred_committee"]).strip()
    personal_signature = str(data.get("personal_signature") if data.get("personal_signature") is not None else ctx["user"]["personal_signature"]).strip()

    with _conn() as conn:
        conn.execute(
            """
            UPDATE users
            SET display_name = ?, role_title = ?, preferred_committee = ?, personal_signature = ?, updated_at = ?
            WHERE id = ?
            """,
            (display_name, role_title, preferred_committee, personal_signature, now, uid),
        )
        conn.commit()
    return get_session_context(token)


VALID_MEMBER_ROLES = ("vorsitz", "geschaeftsstelle", "mitglied", "sachkundig")


def _require_faction_admin(token: str) -> Dict[str, Any]:
    ctx = get_session_context(token)
    if not ctx["authenticated"]:
        raise ValueError("Bitte zuerst anmelden.")
    role = (ctx["user"] or {}).get("member_role", "mitglied")
    if role not in ("vorsitz", "geschaeftsstelle"):
        raise PermissionError("Diese Aktion ist nur für Fraktionsvorsitz oder Geschäftsführung erlaubt.")
    return ctx


def rotate_invite_code(token: str) -> Dict[str, Any]:
    """Generate a new invite code for the faction so old leaked codes immediately stop working."""
    ctx = _require_faction_admin(token)
    fid = ctx["faction"]["id"]
    new_code = _make_invite_code(ctx["faction"]["name"])
    with _conn() as conn:
        conn.execute("UPDATE factions SET invite_code = ? WHERE id = ?", (new_code, fid))
        conn.commit()
    updated = get_session_context(token)
    updated["message"] = f"Neuer Einladungscode erstellt: {new_code} (der alte Code ist sofort ungültig)."
    return updated


def update_member_role(token: str, target_user_id: str, new_role: str) -> Dict[str, Any]:
    """Change a faction member's role (vorsitz / geschaeftsstelle / mitglied / sachkundig)."""
    ctx = _require_faction_admin(token)
    role_clean = (new_role or "").strip().lower()
    if role_clean not in VALID_MEMBER_ROLES:
        raise ValueError(f"Ungültige Rolle. Erlaubt: {', '.join(VALID_MEMBER_ROLES)}.")
    fid = ctx["faction"]["id"]
    with _conn() as conn:
        target = conn.execute(
            "SELECT id, member_role FROM users WHERE id = ? AND faction_id = ?",
            (target_user_id, fid),
        ).fetchone()
        if not target:
            raise ValueError("Mitglied in dieser Fraktion nicht gefunden.")
        if target["member_role"] == "vorsitz" and role_clean != "vorsitz":
            vorsitz_cnt = conn.execute(
                "SELECT COUNT(*) FROM users WHERE faction_id = ? AND member_role = 'vorsitz'", (fid,)
            ).fetchone()[0]
            if vorsitz_cnt <= 1:
                raise ValueError("Mindestens eine Person mit Rolle „vorsitz“ muss in der Fraktion bleiben.")
        conn.execute(
            "UPDATE users SET member_role = ?, updated_at = ? WHERE id = ?",
            (role_clean, dt.datetime.now().isoformat(timespec="seconds"), target_user_id),
        )
        conn.commit()
    return get_session_context(token)


def remove_faction_member(token: str, target_user_id: str) -> Dict[str, Any]:
    """Remove a departing member from the faction and immediately revoke all their active sessions."""
    ctx = _require_faction_admin(token)
    if target_user_id == ctx["user"]["id"]:
        raise ValueError("Sie können sich nicht selbst entfernen.")
    fid = ctx["faction"]["id"]
    with _conn() as conn:
        target = conn.execute(
            "SELECT id, display_name, member_role FROM users WHERE id = ? AND faction_id = ?",
            (target_user_id, fid),
        ).fetchone()
        if not target:
            raise ValueError("Mitglied in dieser Fraktion nicht gefunden.")
        if target["member_role"] == "vorsitz":
            vorsitz_cnt = conn.execute(
                "SELECT COUNT(*) FROM users WHERE faction_id = ? AND member_role = 'vorsitz'", (fid,)
            ).fetchone()[0]
            if vorsitz_cnt <= 1:
                raise ValueError("Der einzige Fraktionsvorsitz kann nicht entfernt werden.")
        # Immediately revoke all active sessions of the departing user
        conn.execute("DELETE FROM sessions WHERE user_id = ?", (target_user_id,))
        conn.execute("DELETE FROM users WHERE id = ? AND faction_id = ?", (target_user_id, fid))
        conn.commit()
        removed_name = target["display_name"]
    updated = get_session_context(token)
    updated["message"] = f"„{removed_name}“ wurde aus der Fraktion entfernt und alle aktiven Sitzungen wurden sofort gesperrt."
    return updated


def change_user_password(token: str, current_password: str, new_password: str) -> Dict[str, Any]:
    """Verify current password, store new PBKDF2-SHA256 hash, and revoke other active sessions of this user."""
    ctx = get_session_context(token)
    if not ctx.get("authenticated") or not ctx.get("user"):
        raise PermissionError("Bitte melden Sie sich zuerst an, um Ihr Passwort zu ändern.")
    if len(new_password or "") < 6:
        raise ValueError("Das neue Passwort muss mindestens 6 Zeichen lang sein.")
    uid = ctx["user"]["id"]
    with _conn() as conn:
        row = conn.execute("SELECT password_hash FROM users WHERE id = ?", (uid,)).fetchone()
        if not row or not _verify_password(current_password or "", row["password_hash"]):
            raise ValueError("Das aktuelle Passwort stimmt nicht.")
        new_hash = _hash_password(new_password)
        now = dt.datetime.now().isoformat(timespec="seconds")
        conn.execute("UPDATE users SET password_hash = ?, updated_at = ? WHERE id = ?", (new_hash, now, uid))
        # Revoke all OTHER sessions of this user so stolen sessions become invalid immediately
        conn.execute("DELETE FROM sessions WHERE user_id = ? AND token != ?", (uid, token))
        conn.commit()
    return {"changed": True, "message": "Passwort erfolgreich geändert. Alle anderen Geräte wurden vorsorglich abgemeldet."}
