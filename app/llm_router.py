"""Zentrales Server-LLM-Routing & versionierte prompts/*.md-Vorlagen für RatUndTat.

Ermöglicht den SaaS-Betrieb mit einem zentralen EU-KI-Zugang (z. B. Mistral EU,
Google Gemini, OpenAI/Azure EU, OpenRouter oder lokales Ollama), ohne dass
Endkunden eigene API-Keys verwalten müssen.
"""

from __future__ import annotations
import json
import os
import pathlib
from typing import Any, Dict, Optional

import requests

PROMPTS_DIR = pathlib.Path(__file__).resolve().parent.parent / "prompts"

DEFAULT_MODELS_BY_PROVIDER: Dict[str, Dict[str, str]] = {
    "mistral": {"fast": "mistral-small-latest", "pro": "mistral-large-latest"},
    "gemini": {"fast": "gemini-2.5-flash", "pro": "gemini-2.5-pro"},
    "openai": {"fast": "gpt-4o-mini", "pro": "gpt-4o"},
    "openrouter": {"fast": "mistralai/mistral-small-3.1-24b-instruct", "pro": "anthropic/claude-3.7-sonnet"},
    "ollama": {"fast": "llama3.1:8b", "pro": "llama3.1:8b"},
}

DEFAULT_BASE_URLS: Dict[str, str] = {
    "mistral": "https://api.mistral.ai/v1/chat/completions",
    "openai": "https://api.openai.com/v1/chat/completions",
    "openrouter": "https://openrouter.ai/api/v1/chat/completions",
    "ollama": "http://127.0.0.1:11434/api/chat",
}


def load_prompt_template(name: str) -> str:
    """Load a versioned Markdown prompt template from prompts/<name>.md."""
    safe_name = "".join(ch for ch in (name or "") if ch.isalnum() or ch in ("_", "-"))
    if not safe_name:
        return ""
    path = PROMPTS_DIR / f"{safe_name}.md"
    if not path.exists():
        return ""
    return path.read_text(encoding="utf-8").strip()


def build_system_prompt(task_kind: str = "") -> str:
    """Combine system_base.md with an optional task-specific prompt template."""
    parts = [load_prompt_template("system_base")]
    if task_kind:
        task_md = load_prompt_template(task_kind)
        if task_md:
            parts.append(task_md)
    return "\n\n---\n\n".join(p for p in parts if p)


def list_prompt_templates() -> list[str]:
    if not PROMPTS_DIR.exists():
        return []
    return sorted(p.stem for p in PROMPTS_DIR.glob("*.md"))


def get_central_llm_status() -> Dict[str, Any]:
    """Return non-secret status of the central server LLM configuration."""
    provider = os.environ.get("RATUNDTAT_LLM_PROVIDER", "local").strip().lower() or "local"
    api_key = os.environ.get("RATUNDTAT_LLM_API_KEY", "").strip()
    configured = bool(provider != "local" and (api_key or provider == "ollama"))
    defaults = DEFAULT_MODELS_BY_PROVIDER.get(provider, {"fast": "", "pro": ""})
    return {
        "configured": configured,
        "provider": provider if configured else "local",
        "model_fast": os.environ.get("RATUNDTAT_LLM_MODEL_FAST", "").strip() or defaults["fast"],
        "model_pro": os.environ.get("RATUNDTAT_LLM_MODEL_PRO", "").strip() or defaults["pro"],
        "eu_endpoint": provider in ("mistral", "ollama") or "eu" in os.environ.get("RATUNDTAT_LLM_BASE_URL", "").lower(),
        "prompt_templates": list_prompt_templates(),
    }


def resolve_llm_config(
    request_llm_config: Optional[Dict[str, Any]] = None,
    tier: str = "pro",
) -> Dict[str, Any]:
    """Resolve effective LLM configuration:
    1. Explicit user BYOK config (if provider != 'local' and key/ollama provided)
    2. Central server LLM config from env vars (SaaS default, no customer API key needed)
    3. Built-in local deterministic templates ('local')
    """
    req = request_llm_config or {}
    req_provider = str(req.get("provider") or "local").strip().lower()
    req_key = str(req.get("api_key") or "").strip()

    if req_provider != "local" and (req_key or req_provider == "ollama"):
        return {
            "provider": req_provider,
            "api_key": req_key,
            "model": str(req.get("model") or "").strip(),
            "base_url": str(req.get("base_url") or "").strip(),
            "source": "byok",
        }

    srv_provider = os.environ.get("RATUNDTAT_LLM_PROVIDER", "local").strip().lower() or "local"
    srv_key = os.environ.get("RATUNDTAT_LLM_API_KEY", "").strip()
    if srv_provider != "local" and (srv_key or srv_provider == "ollama"):
        defaults = DEFAULT_MODELS_BY_PROVIDER.get(srv_provider, {"fast": "", "pro": ""})
        model = (
            os.environ.get("RATUNDTAT_LLM_MODEL_FAST", "").strip() or defaults["fast"]
            if tier == "fast"
            else os.environ.get("RATUNDTAT_LLM_MODEL_PRO", "").strip() or defaults["pro"]
        )
        return {
            "provider": srv_provider,
            "api_key": srv_key,
            "model": model,
            "base_url": os.environ.get("RATUNDTAT_LLM_BASE_URL", "").strip() or DEFAULT_BASE_URLS.get(srv_provider, ""),
            "source": "central_server",
        }

    return {"provider": "local", "api_key": "", "model": "", "base_url": "", "source": "local_templates"}


def call_llm_json(
    llm_cfg: Dict[str, Any],
    system_prompt: str,
    user_prompt: str,
    timeout: int = 45,
) -> Dict[str, Any]:
    """Call configured EU/Cloud or local Ollama LLM and parse strict JSON object output."""
    provider = str(llm_cfg.get("provider") or "local").strip().lower()
    api_key = str(llm_cfg.get("api_key") or "").strip()
    model = str(llm_cfg.get("model") or "").strip()
    base_url = str(llm_cfg.get("base_url") or "").strip()

    if provider == "local":
        raise ValueError("Kein LLM-Provider aktiv.")
    if provider != "ollama" and not api_key:
        raise ValueError(f"API-Key für Provider '{provider}' fehlt.")

    if provider == "gemini":
        m = model or "gemini-2.5-flash"
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent?key={api_key}"
        resp = requests.post(
            url,
            json={
                "systemInstruction": {"parts": [{"text": system_prompt}]},
                "contents": [{"parts": [{"text": user_prompt}]}],
                "generationConfig": {"responseMimeType": "application/json", "temperature": 0.2},
            },
            timeout=timeout,
        )
        resp.raise_for_status()
        raw_text = resp.json()["candidates"][0]["content"]["parts"][0]["text"]
    else:
        if provider == "mistral":
            endpoint = base_url if base_url.endswith("/chat/completions") else (base_url or "https://api.mistral.ai/v1").rstrip("/") + "/chat/completions"
            m = model or "mistral-large-latest"
            headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
        elif provider == "openai":
            endpoint = base_url if base_url.endswith("/chat/completions") else (base_url or "https://api.openai.com/v1").rstrip("/") + "/chat/completions"
            m = model or "gpt-4o-mini"
            headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
        elif provider == "openrouter":
            endpoint = base_url if base_url.endswith("/chat/completions") else (base_url or "https://openrouter.ai/api/v1").rstrip("/") + "/chat/completions"
            m = model or "mistralai/mistral-small-3.1-24b-instruct"
            headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
        elif provider == "ollama":
            endpoint = (base_url or "http://127.0.0.1:11434/v1").rstrip("/") + "/chat/completions"
            m = model or "llama3.1:8b"
            headers = {"Content-Type": "application/json"}
        else:
            raise ValueError(f"Unbekannter LLM-Provider: {provider}")

        session = requests.Session()
        if "127.0.0.1" in endpoint or "localhost" in endpoint:
            session.trust_env = False
        resp = session.post(
            endpoint,
            headers=headers,
            json={
                "model": m,
                "temperature": 0.2,
                "response_format": {"type": "json_object"},
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
            },
            timeout=timeout,
        )
        resp.raise_for_status()
        raw_text = resp.json()["choices"][0]["message"]["content"]

    cleaned = (raw_text or "").strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.strip("`")
        if cleaned.startswith("json"):
            cleaned = cleaned[4:].strip()
    parsed = json.loads(cleaned)
    if not isinstance(parsed, dict):
        raise ValueError("LLM-Antwort war kein JSON-Objekt.")
    return parsed
