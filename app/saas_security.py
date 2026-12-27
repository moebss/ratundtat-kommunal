"""SaaS-Sicherheits-, Mandanten- & KI-Kontingent-Schicht für RatUndTat.

Unterstützt sowohl den lokalen Einzelplatz-/Demo-Betrieb (Standard) als auch
den geschützten Multi-Tenant-SaaS-Betrieb mit Supabase-JWTs (`RATUNDTAT_REQUIRE_AUTH=true`).
"""

from __future__ import annotations
import contextvars
import datetime as dt
import os
import pathlib
import sqlite3
import time
from typing import Any, Dict, Optional

import requests

from .auth_tenants import get_app_settings, get_session_context

DB_PATH = pathlib.Path(__file__).resolve().parent.parent / "data" / "ratspilot.db"

DEFAULT_MONTHLY_AI_LIMIT = int(os.environ.get("RATUNDTAT_MONTHLY_AI_LIMIT", "100") or "100")

_DEFAULT_GUEST_TENANT: Dict[str, Any] = {
    "authenticated": False,
    "provider": "local_guest",
    "user_id": "guest",
    "faction_id": "local-demo",
    "faction_name": "Gast-Demo",
    "member_role": "vorsitz",
}

CURRENT_TENANT: contextvars.ContextVar[Dict[str, Any]] = contextvars.ContextVar(
    "ratundtat_current_tenant", default=_DEFAULT_GUEST_TENANT
)


def get_current_tenant() -> Dict[str, Any]:
    return CURRENT_TENANT.get() or _DEFAULT_GUEST_TENANT


def get_current_faction_id() -> str:
    return str(get_current_tenant().get("faction_id") or "local-demo")


def require_admin_role() -> None:
    """Enforce that authenticated users hold 'vorsitz' or 'geschaeftsstelle' role."""
    t = get_current_tenant()
    if t.get("authenticated") and t.get("member_role") not in ("vorsitz", "geschaeftsstelle"):
        raise PermissionError("Diese Aktion ist nur für Fraktionsvorsitz oder Geschäftsführung freigegeben.")

# Short-lived in-memory cache for verified Supabase JWTs (token -> (expires_ts, user_dict))
_JWT_CACHE: Dict[str, tuple[float, Dict[str, Any]]] = {}

# In-memory login brute-force protection: client_ip -> list of attempt timestamps
_LOGIN_ATTEMPTS: Dict[str, list[float]] = {}
LOGIN_RATE_WINDOW_SEC = 300.0
LOGIN_RATE_MAX_ATTEMPTS = 15


def load_local_env() -> bool:
    """Load key=value pairs from project root .env into os.environ (without overwriting existing vars)."""
    env_path = pathlib.Path(__file__).resolve().parent.parent / ".env"
    if not env_path.exists():
        return False
    for raw in env_path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        key = k.strip()
        val = v.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = val
    return True


def check_login_rate_limit(client_ip: str) -> None:
    """Raise ValueError if client_ip exceeded login attempt limit within window."""
    ip = (client_ip or "local").strip()
    now = time.time()
    recent = [t for t in _LOGIN_ATTEMPTS.get(ip, []) if now - t < LOGIN_RATE_WINDOW_SEC]
    if len(recent) >= LOGIN_RATE_MAX_ATTEMPTS:
        raise ValueError("Zu viele Anmeldeversuche. Bitte warten Sie 5 Minuten und versuchen Sie es dann erneut.")
    recent.append(now)
    _LOGIN_ATTEMPTS[ip] = recent


def is_auth_required() -> bool:
    return os.environ.get("RATUNDTAT_REQUIRE_AUTH", "false").strip().lower() in ("1", "true", "yes", "on")


def _conn() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=NORMAL")
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS ai_usage_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            faction_id TEXT NOT NULL,
            user_id TEXT NOT NULL DEFAULT '',
            task_kind TEXT NOT NULL DEFAULT 'generate',
            provider TEXT NOT NULL DEFAULT 'local',
            model TEXT NOT NULL DEFAULT '',
            month_key TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS faction_quotas (
            faction_id TEXT PRIMARY KEY,
            plan_tier TEXT NOT NULL DEFAULT 'starter',
            monthly_limit INTEGER NOT NULL DEFAULT 100,
            updated_at TEXT NOT NULL DEFAULT ''
        )
        """
    )
    return conn


def verify_supabase_bearer_jwt(bearer_token: str) -> Optional[Dict[str, Any]]:
    """Verify a Supabase JWT via GoTrue /auth/v1/user (cached 60s)."""
    tok = (bearer_token or "").strip()
    if not tok:
        return None
    cached = _JWT_CACHE.get(tok)
    if cached and cached[0] > time.time():
        return cached[1]
    settings = get_app_settings(mask_secrets=False)
    sb_url = (settings.get("supabase_url") or os.environ.get("SUPABASE_URL") or "").strip().rstrip("/")
    sb_key = (settings.get("supabase_anon_key") or os.environ.get("SUPABASE_ANON_KEY") or "").strip()
    if not sb_url or not sb_key:
        return None
    try:
        resp = requests.get(
            f"{sb_url}/auth/v1/user",
            headers={"apikey": sb_key, "Authorization": f"Bearer {tok}"},
            timeout=6,
        )
        if resp.status_code != 200:
            return None
        user = resp.json()
        _JWT_CACHE[tok] = (time.time() + 60.0, user)
        return user
    except Exception:
        return None


def resolve_tenant_context(
    x_session_token: Optional[str] = None,
    authorization: Optional[str] = None,
) -> Dict[str, Any]:
    """Resolve authenticated user + faction_id from X-Session-Token or Supabase Bearer JWT."""
    if x_session_token:
        sess = get_session_context(x_session_token)
        if sess.get("authenticated"):
            u = sess.get("user") or {}
            return {
                "authenticated": True,
                "provider": "session",
                "user_id": str(u.get("id") or ""),
                "faction_id": str((sess.get("faction") or {}).get("id") or "local-demo"),
                "faction_name": str((sess.get("faction") or {}).get("name") or ""),
                "member_role": str(u.get("member_role") or "mitglied"),
            }

    if authorization and authorization.lower().startswith("bearer "):
        jwt_tok = authorization.split(" ", 1)[1].strip()
        sb_user = verify_supabase_bearer_jwt(jwt_tok)
        if sb_user:
            meta = sb_user.get("user_metadata") or {}
            return {
                "authenticated": True,
                "provider": "supabase_jwt",
                "user_id": str(sb_user.get("id") or ""),
                "faction_id": str(meta.get("faction_id") or sb_user.get("id") or "supabase-user"),
                "faction_name": str(meta.get("faction_name") or ""),
                "member_role": str(meta.get("member_role") or "mitglied"),
            }

    if is_auth_required():
        raise PermissionError("Anmeldung erforderlich. Bitte melden Sie sich mit Ihrem Fraktionskonto an.")

    return dict(_DEFAULT_GUEST_TENANT)


def _current_month_key() -> str:
    return dt.date.today().strftime("%Y-%m")


def get_faction_usage(faction_id: str = "local-demo") -> Dict[str, Any]:
    fid = (faction_id or "local-demo").strip()
    mkey = _current_month_key()
    with _conn() as conn:
        qrow = conn.execute(
            "SELECT plan_tier, monthly_limit FROM faction_quotas WHERE faction_id = ?", (fid,)
        ).fetchone()
        plan_tier = qrow["plan_tier"] if qrow else "starter"
        limit = int(qrow["monthly_limit"]) if qrow else DEFAULT_MONTHLY_AI_LIMIT
        used_cloud = conn.execute(
            """
            SELECT COUNT(*) FROM ai_usage_logs
            WHERE faction_id = ? AND month_key = ? AND provider != 'local'
            """,
            (fid, mkey),
        ).fetchone()[0]
        used_total = conn.execute(
            "SELECT COUNT(*) FROM ai_usage_logs WHERE faction_id = ? AND month_key = ?",
            (fid, mkey),
        ).fetchone()[0]
    return {
        "faction_id": fid,
        "month": mkey,
        "plan_tier": plan_tier,
        "monthly_limit": limit,
        "used_cloud_calls": int(used_cloud),
        "used_total_calls": int(used_total),
        "remaining_cloud_calls": max(0, limit - int(used_cloud)),
    }


def check_and_log_ai_usage(
    faction_id: str,
    task_kind: str,
    provider: str,
    model: str = "",
    user_id: str = "",
    enforce_limit: bool = True,
) -> Dict[str, Any]:
    """Enforce monthly cloud AI quota per faction and record usage."""
    usage = get_faction_usage(faction_id)
    is_paid = (provider or "local").strip().lower() not in ("local", "ollama")
    if enforce_limit and is_paid and usage["used_cloud_calls"] >= usage["monthly_limit"]:
        raise ValueError(
            f"Monatliches KI-Kontingent erreicht ({usage['used_cloud_calls']}/{usage['monthly_limit']} Entwürfe). "
            "Sie können weiter kostenlos mit den eingebauten Vorlagen arbeiten oder den Tarif erweitern."
        )
    now = dt.datetime.now().isoformat(timespec="seconds")
    with _conn() as conn:
        conn.execute(
            """
            INSERT INTO ai_usage_logs (faction_id, user_id, task_kind, provider, model, month_key, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (faction_id or "local-demo", user_id or "", task_kind, provider, model, _current_month_key(), now),
        )
        conn.commit()
    return get_faction_usage(faction_id)
