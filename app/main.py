"""FastAPI-Backend für RatUndTat – KI-Arbeitsbereich für kommunale Fraktionen."""

from __future__ import annotations
import pathlib
import re
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

# Load project .env BEFORE reading module-level environment variables
from .saas_security import (
    CURRENT_TENANT,
    check_login_rate_limit,
    get_faction_usage,
    is_auth_required,
    load_local_env,
    require_admin_role,
    resolve_tenant_context,
)
load_local_env()

from .agent_pipeline import generate_faction_dossier
from .auth_tenants import (
    change_user_password,
    get_app_settings,
    get_session_context,
    login_user,
    logout_session,
    register_user,
    remove_faction_member,
    rotate_invite_code,
    save_app_settings,
    update_member_role,
    update_user_profile,
)
from .budget_navigator import build_followup_inquiry, search_budget_navigator
from .daily_radar import (
    get_daily_briefing,
    get_radar_config,
    list_daily_briefings,
    run_daily_radar,
    save_radar_config,
    send_briefing_webhook,
    start_radar_scheduler,
)
from .docx_export import build_parliamentary_docx
from .federal_connectors import (
    fetch_bundestag_dip_papers,
    get_profile_starter_pack,
    list_level_overview,
    seed_four_level_sample_budgets,
    seed_profile_base_sources,
    upload_level_budget_pdf,
)
from .llm_router import get_central_llm_status
from .memory_engine import ask_faction_memory, chat_faction_memory
from .municipal_knowledge import (
    BUNDESLAENDER,
    CIVIC_GLOSSARY,
    MUNICIPALITY_CATALOG,
    OPARL_PRESETS,
    detect_state_code,
    locate_nearest_municipality,
    resolve_county_for_city,
    resolve_oparl_endpoint,
)
from .onboarding_engine import run_auto_onboarding
from .profile_context import PARTY_PROFILES, completeness
from .ris_connectors import draft_citizen_reply, sync_ris_html_to_archive
from .ris_indexer import (
    delete_library_doc,
    find_related_library_docs,
    get_document_checklist,
    get_library_doc,
    index_categorized_pdf,
    index_manifesto_pdf,
    list_library,
    save_draft_to_library,
    clear_city_archive,
    get_archive_stats,
    index_pdf_to_archive,
    index_ris_url_to_archive,
    search_archive,
    seed_sample_archive,
    sync_oparl_to_archive,
)
from .sources_engine import (
    anonymize_pii,
    extract_pdf_base64,
    fetch_oparl_meetings,
    fetch_url_source,
    safe_http_get,
    search_oparl_papers,
)
from .storage import (
    add_motion_comment,
    assign_motion_to_session,
    create_calendar_session,
    create_contact,
    create_task,
    create_tracked_motion,
    delete_calendar_session,
    delete_contact,
    delete_dossier,
    delete_motion_comment,
    delete_task,
    delete_tracked_motion,
    export_sessions_ics,
    get_calendar_session,
    get_dossier,
    get_profile,
    get_storage_stats,
    get_tracked_motion,
    get_weekly_overview,
    import_ics_text,
    list_calendar_sessions,
    list_contacts,
    list_dossiers,
    list_tasks,
    list_tracked_motions,
    optimize_storage,
    parse_agenda_text,
    save_dossier,
    save_profile,
    seed_showcase_demo,
    update_calendar_session,
    update_contact,
    update_task,
    update_tracked_motion,
)
from .vorlage_analyzer import analyze_vorlage

STATIC_DIR = pathlib.Path(__file__).resolve().parent / "static"

app = FastAPI(
    title="RatUndTat – Kommunaler Fraktions-Agent",
    description="Quellengebundene Ideenableitung, Zuständigkeitsprüfung und Antragsentwürfe für kommunale Fraktionen.",
    version="1.0.0",
)

app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

PUBLIC_API_PATHS = {
    "/api/health",
    "/api/config",
    "/api/saas/status",
    "/api/auth/login",
    "/api/auth/register",
    "/api/auth/me",
}


@app.middleware("http")
async def _enforce_saas_auth_middleware(request: Request, call_next):
    """Bind tenant context (faction_id + member_role), enforce RATUNDTAT_REQUIRE_AUTH, and attach HTTP security headers."""
    path = request.url.path
    tok = None
    if path.startswith("/api/"):
        try:
            tenant = resolve_tenant_context(
                x_session_token=request.headers.get("x-session-token"),
                authorization=request.headers.get("authorization"),
            )
            tok = CURRENT_TENANT.set(tenant)
        except PermissionError as exc:
            if path not in PUBLIC_API_PATHS:
                return JSONResponse(status_code=401, content={"detail": str(exc)})
    try:
        response = await call_next(request)
    finally:
        if tok is not None:
            CURRENT_TENANT.reset(tok)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=(self)")
    return response


@app.get("/api/health")
def api_health() -> Dict[str, Any]:
    """Lightweight health check for Docker, Reverse Proxy & Uptime Monitoring."""
    import sqlite3 as _sq
    from .storage import DB_PATH as _APP_DB
    db_ok = True
    try:
        c = _sq.connect(str(_APP_DB))
        try:
            c.execute("SELECT 1").fetchone()
        finally:
            c.close()
    except Exception:
        db_ok = False
    return {
        "status": "ok" if db_ok else "degraded",
        "app": "RatUndTat Kommunal",
        "db": "ok" if db_ok else "error",
        "version": app.version,
    }


@app.on_event("startup")
def _startup_scheduler() -> None:
    start_radar_scheduler()


DEMO_SCENARIOS: List[Dict[str, Any]] = [
    {
        "id": "hitze-kerpen",
        "label": "Beispiel 1: Hitzeschutz an Bushaltestellen & Trinkbrunnen (NRW)",
        "city": "Kerpen",
        "state_code": "NW",
        "council_type": "Rat der Stadt",
        "faction_name": "Ratsfraktion vor Ort",
        "topic": "Beschattung stark genutzter Bushaltestellen und Errichtung öffentlicher Trinkwasserbrunnen in den Ortskernen",
        "local_context": (
            "Mehrere ältere Bürgerinnen und Bürger (u. a. Zuschrift von max.mustermann@beispiel.de, Tel. 02237 123456) "
            "weisen darauf hin, dass an zentralen Umsteigehaltestellen wie Sindorf Bahnhof und Horrem Bahnhof im Hochsommer "
            "wartende Fahrgäste ohne Schatten direkter Sonneneinstrahlung ausgesetzt sind."
        ),
        "sources": [
            {
                "source_type": "manual",
                "title": "Kommunaler Klimaanpassungs- und Freiraumbericht (Auszug Bestandsaufnahme Haltestellen)",
                "publisher": "Fachbereich Stadtplanung & Umwelt (Vorlagenauszug)",
                "url": "",
                "date": "2026-06-15",
                "excerpt": (
                    "Bei der Bestandsaufnahme von 68 stark frequentierten ÖPNV-Haltepunkten im Stadtgebiet verfügen bislang "
                    "lediglich 19 Standorte über bauliche Verschattungselemente oder schattenspendende Straßenbäume. "
                    "An versiegelten Vorplätzen wurden im Juli Oberflächentemperaturen von über 46 °C gemessen. "
                    "Anschlüsse an das Trinkwassernetz liegen an fünf zentralen Markt- und Bahnhofsvorplätzen in unmittelbarer Nähe vor."
                ),
            }
        ],
    },
    {
        "id": "schulweg-freiburg",
        "label": "Beispiel 2: Tempo 30 & sichere Querungen auf Schulwegen (BW)",
        "city": "Freiburg im Breisgau",
        "state_code": "BW",
        "council_type": "Gemeinderat",
        "faction_name": "Gemeinderatsfraktion",
        "topic": "Lückenschluss Tempo 30 und sichere Fußgängerüberwege auf hochfrequentierten Grundschulwegen",
        "local_context": (
            "Elternbeiräte zweier Grundschulen berichten über gefährliche Querungssituationen zu Schulbeginn zwischen 7:30 und 8:15 Uhr, "
            "weil zwischen zwei bestehenden Tempo-30-Abschnitten ein 350 Meter langes Teilstück weiterhin mit Tempo 50 ausgewiesen ist."
        ),
        "sources": [
            {
                "source_type": "manual",
                "title": "Elternbeirats- und Schulwegprotokoll Grundschulbezirk West (Verkehrszählung Herbst)",
                "publisher": "Schulweg-Arbeitskreis / Verkehrsbegehung vor Ort",
                "url": "",
                "date": "2026-10-12",
                "excerpt": (
                    "Zwischen 07:30 und 08:10 Uhr queren täglich rund 180 Grundschulkinder die Sammelstraße auf Höhe der Einmündung Sportplatz. "
                    "Aufgrund fehlender Querungshilfen und Sichtbehinderungen durch parkende Lieferfahrzeuge kam es laut Protokoll der Begehung "
                    "wiederholt zu Beinahe-Unfällen."
                ),
            }
        ],
    },
    {
        "id": "ganztag-schule-celle",
        "label": "Beispiel 3: Schultoiletten-Sanierung & Ganztagsräume Grundschulen (NI)",
        "city": "Celle",
        "state_code": "NI",
        "council_type": "Rat der Stadt",
        "faction_name": "Stadtratsfraktion",
        "topic": "Sanierungsfahrplan für sanitäre Anlagen und Mensa-/Ruheräume an städtischen Grundschulen zum Ganztagsrechtsanspruch",
        "local_context": (
            "Mit dem stufenweisen Rechtsanspruch auf Ganztagsbetreuung ab dem Schuljahr 2026/2027 steigen die Nutzungszeiten der "
            "städtischen Grundschulgebäude bis in den späten Nachmittag deutlich an."
        ),
        "sources": [
            {
                "source_type": "manual",
                "title": "Gebäudewirtschaftsbericht Städtische Schulliegenschaften (Kapitel Sanitär & Mensen)",
                "publisher": "Eigenbetrieb Gebäudewirtschaft",
                "url": "",
                "date": "2026-09-01",
                "excerpt": (
                    "An vier von elf Grundschulstandorten stammen die Sanitärstränge aus den Baujahren 1974–1982 und weisen "
                    "erheblichen Instandhaltungsrückstand auf. Zudem reicht die Essensausgabekapazität an zwei Standorten derzeit "
                    "nur für eine Betreuungsquote von 45 % im Zweischichtbetrieb aus."
                ),
            }
        ],
    },
]


class PdfExtractRequest(BaseModel):
    filename: str
    content_base64: str


class UrlExtractRequest(BaseModel):
    url: str


class OparlSearchRequest(BaseModel):
    city: str
    query: str = ""
    custom_oparl_url: str = ""


class AnonymizeRequest(BaseModel):
    text: str


class GenerateDossierRequest(BaseModel):
    city: str
    state_code: Optional[str] = None
    council_type: Optional[str] = None
    faction_name: str = "Fraktion vor Ort"
    topic: str
    local_context: str = ""
    sources: List[Dict[str, Any]] = Field(default_factory=list)
    include_legal_sources: bool = True
    auto_search_archive: bool = True
    use_profile: bool = True
    framing_intensity: str = "aus"
    save_to_history: bool = True
    llm_config: Dict[str, Any] = Field(default_factory=lambda: {"provider": "local"})


class ArchiveSearchRequest(BaseModel):
    city: str
    query: str = ""
    limit: int = 8


class ArchiveIndexPdfRequest(BaseModel):
    city: str
    filename: str
    content_base64: str
    paper_type: str = "Haushalt / Vorlage (PDF)"
    reference: str = ""


class ArchiveIndexUrlRequest(BaseModel):
    city: str
    url: str
    paper_type: str = "RIS-Vorlage / Webseite"
    reference: str = ""


class ArchiveSyncOparlRequest(BaseModel):
    city: str
    custom_oparl_url: str = ""
    max_pages: int = 5


class ArchiveSeedRequest(BaseModel):
    city: str = "Kerpen"


class DocxExportRequest(BaseModel):
    markdown_text: str
    meta: Dict[str, Any] = Field(default_factory=dict)
    doc_kind: str = "pruefantrag"
    letterhead_address: str = ""
    signatory_name: str = ""


class VorlageAnalyzeRequest(BaseModel):
    city: str
    state_code: Optional[str] = None
    council_type: Optional[str] = None
    faction_name: str = "Fraktion vor Ort"
    title: str = ""
    reference: str = ""
    filename: str = ""
    pdf_base64: str = ""
    raw_text: str = ""
    is_non_public: bool = False
    use_profile: bool = True
    llm_config: Optional[Dict[str, Any]] = None


class RisHtmlSyncRequest(BaseModel):
    city: str
    url: str = ""
    raw_html: str = ""
    max_items: int = 50


class CitizenReplyRequest(BaseModel):
    city: str
    state_code: Optional[str] = None
    council_type: Optional[str] = None
    faction_name: str = "Fraktion vor Ort"
    inquiry_text: str


class FactionProfileRequest(BaseModel):
    city: str = "Kerpen"
    state_code: str = "NW"
    council_type: str = "Rat der Stadt"
    faction_name: str = "Ratsfraktion vor Ort"
    letterhead_address: str = ""
    signatory_name: str = ""
    motion_deadline_days: int = 14
    manifesto_notes: str = ""
    extended: Dict[str, Any] = Field(default_factory=dict)
    seed_base_sources: bool = True


class TrackedMotionCreateRequest(BaseModel):
    city: str
    council_type: str = "Rat der Stadt"
    title: str
    motion_type: str = "Prüfantrag"
    reference: str = ""
    committee: str = ""
    status: str = "Entwurf"
    session_date: str = ""
    followup_date: str = ""
    notes: str = ""
    owner: str = ""
    draft_text: str = ""
    admin_reply: str = ""


class TrackedMotionUpdateRequest(BaseModel):
    status: Optional[str] = None
    reference: Optional[str] = None
    committee: Optional[str] = None
    session_date: Optional[str] = None
    followup_date: Optional[str] = None
    notes: Optional[str] = None
    title: Optional[str] = None
    owner: Optional[str] = None
    draft_text: Optional[str] = None
    admin_reply: Optional[str] = None


class MemberRoleUpdateRequest(BaseModel):
    member_role: str


class BudgetSearchRequest(BaseModel):
    city: str
    query: str
    pdf_base64: str = ""
    filename: str = ""


class LevelBudgetUploadRequest(BaseModel):
    level: str = "kommune"
    entity_name: str = ""
    fiscal_year: str = "2026"
    filename: str
    content_base64: str


class BundestagDipRequest(BaseModel):
    query: str
    api_key: str = ""
    limit: int = 8


class RadarConfigRequest(BaseModel):
    enabled: bool = False
    run_time: str = "07:30"
    topics_csv: str = ""
    oparl_url: str = ""
    ris_html_url: str = ""
    bund_dip_key: str = ""
    clear_bund_dip_key: bool = False
    webhook_url: str = ""
    clear_webhook_url: bool = False


class RadarRunRequest(BaseModel):
    city: str = ""
    topics: List[str] = Field(default_factory=list)
    sync_live: bool = False
    include_news: bool = True
    custom_rss_url: str = ""


class FourLevelSeedRequest(BaseModel):
    city: str = "Kerpen"
    state_code: str = "NW"


class RegisterRequest(BaseModel):
    email: str
    password: str
    display_name: str = ""
    role_title: str = "Ratsmitglied"
    faction_name: str = ""
    city: str = "Kerpen"
    state_code: str = "NW"
    invite_code: str = ""


class LoginRequest(BaseModel):
    email: str
    password: str


class UserProfileUpdateRequest(BaseModel):
    display_name: Optional[str] = None
    role_title: Optional[str] = None
    preferred_committee: Optional[str] = None
    personal_signature: Optional[str] = None


class AppSettingsRequest(BaseModel):
    auth_mode: Optional[str] = None
    supabase_url: Optional[str] = None
    supabase_anon_key: Optional[str] = None
    clear_supabase_key: bool = False
    default_framing: Optional[str] = None
    default_auto_archive: Optional[bool] = None
    default_auto_save_pdf: Optional[bool] = None
    default_llm_provider: Optional[str] = None
    compact_ui: Optional[bool] = None
    font_scale: Optional[str] = None


class AutoOnboardingRequest(BaseModel):
    city: str = "Kerpen"
    state_code: str = "NW"
    party_id: str = ""
    website_url: str = ""
    include_sample_budgets: bool = True
    try_oparl_sync: bool = False


class WebhookTestRequest(BaseModel):
    webhook_url: str = ""


class ManifestoUploadRequest(BaseModel):
    city: str = "Kerpen"
    faction_name: str = "Fraktion vor Ort"
    filename: str
    content_base64: str


class TypedPdfUploadRequest(BaseModel):
    city: str = "Kerpen"
    category: str = "sonstiges"
    filename: str
    content_base64: str
    level: str = "kommune"
    fiscal_year: str = "2026"
    entity_name: str = ""
    faction_name: str = "Fraktion vor Ort"


class CalendarSessionCreateRequest(BaseModel):
    city: str = ""
    title: str
    committee: str = ""
    session_date: str
    start_time: str = "18:00"
    location: str = ""
    notes: str = ""
    attendance_notes: str = ""
    agenda_items: List[Dict[str, Any]] = Field(default_factory=list)


class CalendarAssignRequest(BaseModel):
    motion_id: int
    session_id: Optional[int] = None


class CalendarImportIcsRequest(BaseModel):
    city: str = ""
    ics_text: str = ""
    ics_url: str = ""


class SaveDraftToLibraryRequest(BaseModel):
    city: str = "Kerpen"
    title: str
    doc_kind: str = "pruefantrag"
    markdown_text: str
    faction_name: str = "Fraktion vor Ort"


@app.get("/")
def serve_index() -> FileResponse:
    return FileResponse(str(STATIC_DIR / "index.html"))


@app.get("/api/config")
def get_config() -> Dict[str, Any]:
    prof = get_profile()
    return {
        "bundeslaender": list(BUNDESLAENDER.values()),
        "municipalities": [
            {
                "name": m["name"],
                "state_code": m["state_code"],
                "state_name": BUNDESLAENDER[m["state_code"]]["name"],
                "kind": m["kind"],
                "council": m["council"],
            }
            for m in MUNICIPALITY_CATALOG
        ],
        "oparl_presets": OPARL_PRESETS,
        "demos": DEMO_SCENARIOS,
        "glossary": CIVIC_GLOSSARY,
        "party_profiles": list(PARTY_PROFILES.values()),
        "archive_stats": get_archive_stats(),
        "profile": {**prof, "completeness": completeness(prof)},
        "starter_pack": get_profile_starter_pack(prof.get("city", ""), prof.get("state_code", "NW")),
        "app_settings": get_app_settings(mask_secrets=True),
    }


@app.get("/api/detect-state")
def api_detect_state(city: str) -> Dict[str, Any]:
    code = detect_state_code(city)
    if not code:
        return {"detected": False, "state_code": None, "state": None}
    return {"detected": True, "state_code": code, "state": BUNDESLAENDER[code]}


@app.get("/api/geo/locate")
def api_geo_locate(lat: float, lon: float) -> Dict[str, Any]:
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise HTTPException(status_code=400, detail="Ungültige Standortkoordinaten.")
    return locate_nearest_municipality(lat, lon)


@app.post("/api/sources/pdf")
def api_extract_pdf(req: PdfExtractRequest) -> Dict[str, Any]:
    try:
        return extract_pdf_base64(req.filename, req.content_base64)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/sources/url")
def api_extract_url(req: UrlExtractRequest) -> Dict[str, Any]:
    try:
        return fetch_url_source(req.url)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"URL konnte nicht geladen werden: {exc}") from exc


@app.post("/api/sources/oparl")
def api_search_oparl(req: OparlSearchRequest) -> Dict[str, Any]:
    return search_oparl_papers(
        city=req.city,
        query=req.query,
        custom_oparl_url=req.custom_oparl_url,
    )


@app.post("/api/anonymize")
def api_anonymize(req: AnonymizeRequest) -> Dict[str, Any]:
    cleaned, counts = anonymize_pii(req.text)
    return {"cleaned_text": cleaned, "counts": counts, "total_redacted": sum(counts.values())}


@app.post("/api/generate")
def api_generate(
    req: GenerateDossierRequest,
    x_session_token: Optional[str] = Header(default=None),
    authorization: Optional[str] = Header(default=None),
) -> Dict[str, Any]:
    try:
        tenant = resolve_tenant_context(x_session_token, authorization)
        payload = req.model_dump() if hasattr(req, "model_dump") else req.dict()
        payload["_faction_id"] = tenant["faction_id"]
        payload["_user_id"] = tenant["user_id"]
        result = generate_faction_dossier(payload)
        if req.save_to_history:
            saved_id = save_dossier(result)
            result["saved_id"] = saved_id
        return result
    except PermissionError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Fehler bei der Generierung: {exc}") from exc


@app.get("/api/dossiers")
def api_list_dossiers() -> Dict[str, Any]:
    return {"items": list_dossiers()}


@app.get("/api/dossiers/{dossier_id}")
def api_get_dossier(dossier_id: int) -> Dict[str, Any]:
    item = get_dossier(dossier_id)
    if not item:
        raise HTTPException(status_code=404, detail="Vorgang nicht gefunden.")
    return item


@app.delete("/api/dossiers/{dossier_id}")
def api_delete_dossier(dossier_id: int) -> Dict[str, Any]:
    deleted = delete_dossier(dossier_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Vorgang nicht gefunden.")
    return {"deleted": True}


# --- Local FTS5 Municipal Archive & RIS Indexer Endpoints ---

@app.get("/api/archive/stats")
def api_archive_stats(city: Optional[str] = None) -> Dict[str, Any]:
    return get_archive_stats(city=city)


@app.post("/api/archive/search")
def api_archive_search(req: ArchiveSearchRequest) -> Dict[str, Any]:
    items = search_archive(city=req.city, query=req.query, limit=req.limit)
    return {"city": req.city, "count": len(items), "items": items}


@app.post("/api/archive/index-pdf")
def api_archive_index_pdf(req: ArchiveIndexPdfRequest) -> Dict[str, Any]:
    try:
        return index_pdf_to_archive(
            city=req.city,
            filename=req.filename,
            content_base64=req.content_base64,
            paper_type=req.paper_type,
            reference=req.reference,
        )
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/archive/index-url")
def api_archive_index_url(req: ArchiveIndexUrlRequest) -> Dict[str, Any]:
    try:
        return index_ris_url_to_archive(
            city=req.city,
            url=req.url,
            reference=req.reference,
            paper_type=req.paper_type,
        )
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/archive/sync-oparl")
def api_archive_sync_oparl(req: ArchiveSyncOparlRequest) -> Dict[str, Any]:
    return sync_oparl_to_archive(
        city=req.city,
        custom_oparl_url=req.custom_oparl_url,
        max_pages=req.max_pages,
    )


@app.post("/api/archive/seed-sample")
def api_archive_seed(req: ArchiveSeedRequest) -> Dict[str, Any]:
    return seed_sample_archive(city=req.city)


@app.delete("/api/archive/{city}")
def api_archive_clear(city: str) -> Dict[str, Any]:
    try:
        require_admin_role()
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    removed = clear_city_archive(city)
    return {"city": city, "removed": removed}


# --- DOCX Letterhead Export, Vorlage Analyzer, RIS HTML Sync & Citizen Reply ---

@app.post("/api/export/docx")
def api_export_docx(
    req: DocxExportRequest,
    x_session_token: Optional[str] = Header(default=None),
) -> Response:
    try:
        prof = get_profile()
        sess = get_session_context(x_session_token)
        user_sig = (sess.get("user") or {}).get("personal_signature", "") if sess.get("authenticated") else ""
        docx_bytes = build_parliamentary_docx(
            markdown_text=req.markdown_text,
            meta=req.meta,
            doc_kind=req.doc_kind,
            letterhead_address=req.letterhead_address or prof.get("letterhead_address", ""),
            signatory_name=req.signatory_name or user_sig or prof.get("signatory_name", ""),
        )
        city_slug = (str(req.meta.get("city") or "kommune").lower().replace(" ", "-"))
        filename = f"{req.doc_kind}-{city_slug}.docx"
        return Response(
            content=docx_bytes,
            media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"DOCX-Export fehlgeschlagen: {exc}") from exc


@app.post("/api/vorlage/analyze")
def api_analyze_vorlage(req: VorlageAnalyzeRequest) -> Dict[str, Any]:
    try:
        payload = req.model_dump() if hasattr(req, "model_dump") else req.dict()
        return analyze_vorlage(payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Vorlagen-Prüfung fehlgeschlagen: {exc}") from exc


@app.post("/api/archive/sync-ris-html")
def api_sync_ris_html(req: RisHtmlSyncRequest) -> Dict[str, Any]:
    try:
        return sync_ris_html_to_archive(
            city=req.city,
            url=req.url,
            raw_html=req.raw_html,
            max_items=req.max_items,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"RIS-Abruf fehlgeschlagen: {exc}") from exc


@app.post("/api/citizen/reply")
def api_citizen_reply(req: CitizenReplyRequest) -> Dict[str, Any]:
    try:
        payload = req.model_dump() if hasattr(req, "model_dump") else req.dict()
        return draft_citizen_reply(payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Antwortentwurf fehlgeschlagen: {exc}") from exc


# --- Library (all indexed PDFs / links / RIS entries) ---

@app.get("/api/library")
def api_library(
    city: Optional[str] = None,
    q: str = "",
    type: str = "",
    level: str = "",
    only_budgets: bool = False,
    limit: int = 200,
) -> Dict[str, Any]:
    items = list_library(
        city=city,
        query=q,
        source_type=type,
        level=level,
        only_budgets=only_budgets,
        limit=limit,
    )
    return {"count": len(items), "items": items}


@app.get("/api/library/checklist")
def api_library_checklist(city: str = "") -> Dict[str, Any]:
    return get_document_checklist(city=city)


def _infer_pdf_category_from_filename(filename: str, fallback: str = "sitzungsvorlage") -> str:
    low = (filename or "").lower()
    if any(k in low for k in ("vorlage", "drucksache", "tagesordnung", "einladung")) or re.search(r"\bds[\s_\-]?\d", low):
        return "sitzungsvorlage"
    if any(k in low for k in ("haushalt", "stellenplan", "etat", "nachtragshaushalt")):
        return "haushalt"
    if any(k in low for k in ("wahlprogramm", "koalition", "leitbild", "programm")):
        return "wahlprogramm"
    if any(k in low for k in ("satzung", "geschäftsordnung", "geschaeftsordnung", "gescho", "hauptsatzung")):
        return "geschaeftsordnung"
    if any(k in low for k in ("konzept", "entwicklungsplan", "verkehrsplan", "klimaplan")):
        return "fachkonzept"
    if any(k in low for k in ("antrag", "beschluss", "niederschrift", "protokoll")):
        return "beschluss"
    return fallback


@app.post("/api/library/upload-typed-pdf")
def api_library_upload_typed_pdf(req: TypedPdfUploadRequest) -> Dict[str, Any]:
    cat = (req.category or "auto").strip().lower()
    if cat in ("", "auto"):
        cat = _infer_pdf_category_from_filename(req.filename, fallback="sitzungsvorlage")
    elif cat == "haushalt" and re.search(r"(?:vorlage|drucksache|\bds[\s_\-]?\d)", (req.filename or ""), re.IGNORECASE):
        # Schutz vor versehentlicher Fehl-Ablage einer Sitzungsvorlage als Haushaltsplan
        cat = "sitzungsvorlage"
    try:
        if cat == "haushalt":
            entity = (req.entity_name or req.city or "Kommune").strip()
            res = upload_level_budget_pdf(
                level=req.level or "kommune",
                entity_name=entity,
                fiscal_year=req.fiscal_year or "2026",
                filename=req.filename,
                content_base64=req.content_base64,
            )
            res["category"] = "haushalt"
            return res
        if cat == "wahlprogramm":
            res = index_manifesto_pdf(
                city=req.city,
                faction_name=req.faction_name,
                filename=req.filename,
                content_base64=req.content_base64,
            )
            res["category"] = "wahlprogramm"
            return res
        return index_categorized_pdf(
            city=req.city,
            category=cat,
            filename=req.filename,
            content_base64=req.content_base64,
            level=req.level or "kommune",
        )
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/library/{doc_id}")
def api_library_doc(doc_id: int) -> Dict[str, Any]:
    doc = get_library_doc(doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Dokument nicht gefunden.")
    doc["related"] = find_related_library_docs(doc_id, limit=5)
    return doc


@app.post("/api/profile/manifesto-pdf")
def api_upload_manifesto_pdf(req: ManifestoUploadRequest) -> Dict[str, Any]:
    try:
        return index_manifesto_pdf(
            city=req.city,
            faction_name=req.faction_name,
            filename=req.filename,
            content_base64=req.content_base64,
        )
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.delete("/api/library/{doc_id}")
def api_library_delete(doc_id: int) -> Dict[str, Any]:
    removed = delete_library_doc(doc_id)
    if not removed:
        raise HTTPException(status_code=404, detail="Dokument nicht gefunden.")
    return {"removed_pages": removed}


# --- Faction Profile, Motion Controlling Tracker & Budget Navigator ---

@app.get("/api/profile")
def api_get_profile() -> Dict[str, Any]:
    prof = get_profile()
    prof["completeness"] = completeness(prof)
    return prof


@app.put("/api/profile")
def api_save_profile(req: FactionProfileRequest) -> Dict[str, Any]:
    try:
        require_admin_role()
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    payload = req.model_dump() if hasattr(req, "model_dump") else req.dict()
    seed_flag = bool(payload.pop("seed_base_sources", True))
    saved = save_profile(payload)
    saved["completeness"] = completeness(saved)
    if seed_flag:
        seeded = seed_profile_base_sources(saved.get("city", ""), saved.get("state_code", "NW"))
        saved["base_sources_seeded"] = seeded["seeded_count"]
        saved["starter_pack"] = seeded["items"]
    else:
        saved["base_sources_seeded"] = 0
        saved["starter_pack"] = get_profile_starter_pack(saved.get("city", ""), saved.get("state_code", "NW"))
    return saved


@app.get("/api/tracker")
def api_list_tracker(city: Optional[str] = None) -> Dict[str, Any]:
    items = list_tracked_motions(city=city)
    return {"count": len(items), "items": items}


@app.post("/api/tracker")
def api_create_tracker(req: TrackedMotionCreateRequest) -> Dict[str, Any]:
    payload = req.model_dump() if hasattr(req, "model_dump") else req.dict()
    if not payload.get("title"):
        raise HTTPException(status_code=400, detail="Bitte einen Titel für den Antrag angeben.")
    return create_tracked_motion(payload)


@app.patch("/api/tracker/{motion_id}")
def api_update_tracker(motion_id: int, req: TrackedMotionUpdateRequest) -> Dict[str, Any]:
    payload = req.model_dump(exclude_none=True) if hasattr(req, "model_dump") else req.dict(exclude_none=True)
    updated = update_tracked_motion(motion_id, payload)
    if not updated:
        raise HTTPException(status_code=404, detail="Vorgang im Tracker nicht gefunden.")
    return updated


@app.delete("/api/tracker/{motion_id}")
def api_delete_tracker(motion_id: int) -> Dict[str, Any]:
    try:
        require_admin_role()
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    if not delete_tracked_motion(motion_id):
        raise HTTPException(status_code=404, detail="Vorgang im Tracker nicht gefunden.")
    return {"deleted": True}


@app.post("/api/tracker/{motion_id}/followup")
def api_tracker_followup(motion_id: int) -> Dict[str, Any]:
    motion = get_tracked_motion(motion_id)
    if not motion:
        raise HTTPException(status_code=404, detail="Vorgang im Tracker nicht gefunden.")
    return build_followup_inquiry(motion, get_profile())


class MotionCommentCreateRequest(BaseModel):
    author_name: str = ""
    body: str


@app.post("/api/tracker/{motion_id}/comments")
def api_tracker_add_comment(motion_id: int, req: MotionCommentCreateRequest) -> Dict[str, Any]:
    try:
        created = add_motion_comment(motion_id, req.author_name, req.body)
        if not created:
            raise HTTPException(status_code=404, detail="Antrag nicht gefunden.")
        return created
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.delete("/api/tracker/{motion_id}/comments/{comment_id}")
def api_tracker_delete_comment(motion_id: int, comment_id: int) -> Dict[str, Any]:
    if not delete_motion_comment(motion_id, comment_id):
        raise HTTPException(status_code=404, detail="Kommentar nicht gefunden.")
    return {"deleted": True}


@app.post("/api/budget/search")
def api_budget_search(req: BudgetSearchRequest) -> Dict[str, Any]:
    try:
        return search_budget_navigator(
            city=req.city,
            query=req.query,
            pdf_base64=req.pdf_base64,
            filename=req.filename,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Haushalts-Suche fehlgeschlagen: {exc}") from exc


# --- 4-Level Budgets & Federal/State/County/Municipal Interfaces + Daily Radar ---

@app.get("/api/levels/overview")
def api_levels_overview(city: str = "", state_code: str = "NW") -> Dict[str, Any]:
    return list_level_overview(city=city, state_code=state_code)


@app.post("/api/levels/budget-pdf")
def api_levels_budget_pdf(req: LevelBudgetUploadRequest) -> Dict[str, Any]:
    try:
        return upload_level_budget_pdf(
            level=req.level,
            entity_name=req.entity_name,
            fiscal_year=req.fiscal_year,
            filename=req.filename,
            content_base64=req.content_base64,
        )
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/levels/seed-budgets")
def api_levels_seed_budgets(req: FourLevelSeedRequest) -> Dict[str, Any]:
    return seed_four_level_sample_budgets(city=req.city, state_code=req.state_code)


@app.post("/api/levels/bundestag-dip")
def api_levels_bundestag_dip(req: BundestagDipRequest) -> Dict[str, Any]:
    return fetch_bundestag_dip_papers(query=req.query, api_key=req.api_key, limit=req.limit)


@app.get("/api/radar/config")
def api_radar_get_config() -> Dict[str, Any]:
    return get_radar_config(mask_secrets=True)


@app.put("/api/radar/config")
def api_radar_save_config(req: RadarConfigRequest) -> Dict[str, Any]:
    try:
        payload = req.model_dump() if hasattr(req, "model_dump") else req.dict()
        return save_radar_config(payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/radar/briefings/{briefing_id}/webhook")
def api_radar_send_webhook(briefing_id: int) -> Dict[str, Any]:
    item = get_daily_briefing(briefing_id)
    if not item:
        raise HTTPException(status_code=404, detail="Tages-Briefing nicht gefunden.")
    try:
        return send_briefing_webhook(item)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Webhook-Versand fehlgeschlagen: {exc}") from exc


@app.get("/api/backup/zip")
def api_backup_zip() -> Response:
    """Create a consistent online SQLite backup ZIP containing ratspilot.db, ris_index.db, and metadata."""
    try:
        require_admin_role()
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    import datetime as _dt
    import io as _io
    import json as _json
    import sqlite3 as _sqlite3
    import tempfile as _tempfile
    import zipfile as _zipfile
    from .ris_indexer import INDEX_DB_PATH
    from .storage import DB_PATH

    buf = _io.BytesIO()
    with _zipfile.ZipFile(buf, "w", compression=_zipfile.ZIP_DEFLATED) as zf:
        included = []
        with _tempfile.TemporaryDirectory() as tmpdir:
            for db_path in (DB_PATH, INDEX_DB_PATH):
                if db_path.exists():
                    snap = pathlib.Path(tmpdir) / db_path.name
                    src_conn = _sqlite3.connect(str(db_path))
                    dst_conn = _sqlite3.connect(str(snap))
                    try:
                        src_conn.backup(dst_conn)
                        # Never export active session tokens or stored secrets in backup snapshots
                        if db_path == DB_PATH:
                            for tbl in ("sessions", "app_settings"):
                                try:
                                    dst_conn.execute(f"DELETE FROM {tbl}")
                                except _sqlite3.OperationalError:
                                    pass
                            try:
                                dst_conn.execute("UPDATE radar_config SET bund_dip_key = '', webhook_url = ''")
                            except _sqlite3.OperationalError:
                                pass
                            dst_conn.commit()
                    finally:
                        dst_conn.close()
                        src_conn.close()
                    zf.write(str(snap), arcname=db_path.name)
                    included.append(db_path.name)
        meta = {
            "app": "RatUndTat Kommunal",
            "exported_at": _dt.datetime.now().isoformat(timespec="seconds"),
            "files": included,
            "sanitized": True,
        }
        zf.writestr("backup_info.json", _json.dumps(meta, ensure_ascii=False, indent=2))

    stamp = _dt.date.today().isoformat()
    return Response(
        content=buf.getvalue(),
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="ratundtat-backup-{stamp}.zip"'},
    )


@app.get("/api/overview/week")
def api_weekly_overview() -> Dict[str, Any]:
    return get_weekly_overview()


@app.get("/api/backup/handover.zip")
def api_backup_handover_zip() -> Response:
    """Create a 100% human-readable handover ZIP (Word report + Excel-CSV tables + ICS calendar)."""
    try:
        require_admin_role()
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    import csv as _csv
    import datetime as _dt
    import io as _io
    import zipfile as _zipfile

    prof = get_profile()
    ext = prof.get("extended") or {}
    motions = list_tracked_motions()
    sessions = list_calendar_sessions()
    contacts = list_contacts()
    today_str = _dt.date.today().strftime("%d.%m.%Y")

    # 1. Human-readable Word Handover Report
    md_lines = [
        f"# Übergabebericht – {prof.get('faction_name', 'Ratsfraktion')} ({prof.get('city', '')})",
        f"**Erstellt am:** {today_str} · **Gremium:** {prof.get('council_type', 'Rat')} · **Antragsfrist laut Geschäftsordnung:** {prof.get('motion_deadline_days', 14)} Tage",
        "",
        "## 1. Fraktions-Kontaktdaten & Ausschüsse",
        f"- **Briefkopf / Geschäftsstelle:** {prof.get('letterhead_address') or 'nicht hinterlegt'}",
        f"- **Unterschriftszeile:** {prof.get('signatory_name') or 'nicht hinterlegt'}",
        f"- **Ausschüsse & Besetzung:** {ext.get('ausschuesse') or 'nicht hinterlegt'}",
        "",
        f"## 2. Anstehende Sitzungen & Antragsfristen ({len(sessions)})",
    ]
    if sessions:
        for s in sessions:
            att = ", ".join(m.get("title", "") for m in (s.get("attached_motions") or [])) or "keine"
            vert = f" | Vertretung/Teilnahme: {s['attendance_notes']}" if s.get("attendance_notes") else ""
            md_lines.append(
                f"- **{s['session_date']} ({s.get('start_time', '18:00')} Uhr) – {s['title']}** | Antragsfrist: {s.get('deadline_date') or '–'} | Ort: {s.get('location') or '–'} | Anträge: {att}{vert}"
            )
            for ag in (s.get("agenda_items") or []):
                sp = f", Redner/in: {ag['speaker']}" if ag.get("speaker") else ""
                md_lines.append(f"  - {ag.get('top') or 'TOP'}: {ag.get('title')} (Fraktionslinie: {ag.get('position')}{sp})")
    else:
        md_lines.append("- Keine Sitzungen eingetragen.")

    md_lines.extend(["", f"## 3. Laufende Anträge & Beschlüsse ({len(motions)})"])
    if motions:
        for m in motions:
            md_lines.append(
                f"- **[{m.get('status')}] {m.get('title')}** ({m.get('motion_type')}, Zuständig: {m.get('owner') or 'offen'}, Ausschuss: {m.get('committee') or '–'}, Wiedervorlage: {m.get('followup_date') or '–'})"
            )
            if m.get("admin_reply"):
                md_lines.append(f"  - Antwort der Verwaltung: {m['admin_reply'][:300]}")
    else:
        md_lines.append("- Keine laufenden Anträge im Beschluss-Tracker.")

    md_lines.extend(["", f"## 4. Kontakte – Fraktion & Verwaltung ({len(contacts)})"])
    if contacts:
        for c in contacts:
            cat_lbl = {
                "fraktion": "Fraktion",
                "sachkundig": "Sachkundige/r Bürger/in",
                "verwaltung": "Verwaltung / Amt",
                "presse_vereine": "Presse & Vereine",
            }.get(c.get("category") or "fraktion", "Kontakt")
            md_lines.append(
                f"- **[{cat_lbl}] {c.get('name')}** ({c.get('role_or_department') or '–'}{', ' + c['committee'] if c.get('committee') else ''}) | Tel.: {c.get('phone') or '–'} | E-Mail: {c.get('email') or '–'}"
            )
    else:
        md_lines.append("- Noch keine Kontakte im Kontaktbuch hinterlegt.")

    docx_bytes = build_parliamentary_docx(
        markdown_text="\n".join(md_lines),
        meta={
            "city": prof.get("city", ""),
            "council_type": prof.get("council_type", "Rat der Stadt"),
            "faction_name": prof.get("faction_name", "Ratsfraktion"),
            "topic": f"Übergabebericht ({today_str})",
        },
        doc_kind="uebergabebericht",
        letterhead_address=prof.get("letterhead_address", ""),
        signatory_name=prof.get("signatory_name", ""),
    )

    # 2. Excel-ready UTF-8-BOM CSV for Motions
    m_csv = _io.StringIO()
    mw = _csv.writer(m_csv, delimiter=";")
    mw.writerow(["ID", "Titel", "Typ", "Status", "Zuständig", "Ausschuss", "Drucksache", "Sitzungsdatum", "Wiedervorlage", "Notizen", "Antwort Verwaltung"])
    for m in motions:
        mw.writerow([
            m.get("id", ""), m.get("title", ""), m.get("motion_type", ""), m.get("status", ""),
            m.get("owner", ""), m.get("committee", ""), m.get("reference", ""),
            m.get("session_date", ""), m.get("followup_date", ""), m.get("notes", ""), m.get("admin_reply", ""),
        ])

    # 3. Excel-ready UTF-8-BOM CSV for Sessions
    s_csv = _io.StringIO()
    sw = _csv.writer(s_csv, delimiter=";")
    sw.writerow(["Datum", "Uhrzeit", "Gremium/Sitzung", "Antragsfrist", "Ort", "Teilnahme / Vertretung", "Tagesordnung & Fraktionslinie", "Zugeordnete Anträge"])
    for s in sessions:
        ag_txt = "; ".join(
            f"{ag.get('top') or 'TOP'} {ag.get('title')} [{ag.get('position')}{' / ' + ag['speaker'] if ag.get('speaker') else ''}]"
            for ag in (s.get("agenda_items") or [])
        )
        sw.writerow([
            s.get("session_date", ""), s.get("start_time", ""), s.get("title", ""),
            s.get("deadline_date", ""), s.get("location", ""),
            s.get("attendance_notes", ""), ag_txt,
            "; ".join(m.get("title", "") for m in (s.get("attached_motions") or [])),
        ])

    # 4. ICS Calendar & 5. Contacts CSV
    ics_body = export_sessions_ics(include_deadlines=True)
    c_csv = _io.StringIO()
    cw = _csv.writer(c_csv, delimiter=";")
    cw.writerow(["Kategorie", "Name", "Funktion / Amt", "Ausschuss / Zuständigkeit", "Telefon", "E-Mail", "Notizen"])
    for c in contacts:
        cw.writerow([
            c.get("category", ""), c.get("name", ""), c.get("role_or_department", ""),
            c.get("committee", ""), c.get("phone", ""), c.get("email", ""), c.get("notes", ""),
        ])

    buf = _io.BytesIO()
    with _zipfile.ZipFile(buf, "w", compression=_zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("01_Uebergabebericht.docx", docx_bytes)
        zf.writestr("02_Antraege_und_Beschluesse.csv", ("\ufeff" + m_csv.getvalue()).encode("utf-8"))
        zf.writestr("03_Sitzungskalender_und_Fristen.csv", ("\ufeff" + s_csv.getvalue()).encode("utf-8"))
        zf.writestr("04_Sitzungskalender.ics", ics_body.encode("utf-8"))
        zf.writestr("05_Kontakte_Fraktion_und_Verwaltung.csv", ("\ufeff" + c_csv.getvalue()).encode("utf-8"))

    stamp = _dt.date.today().isoformat()
    return Response(
        content=buf.getvalue(),
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="ratundtat-uebergabe-{stamp}.zip"'},
    )


# --- Multi-Tenant Auth (Local + Supabase), Personal User Profile & General App Settings ---

@app.post("/api/auth/register")
def api_auth_register(req: RegisterRequest) -> Dict[str, Any]:
    try:
        payload = req.model_dump() if hasattr(req, "model_dump") else req.dict()
        return register_user(payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/auth/login")
def api_auth_login(req: LoginRequest, request: Request) -> Dict[str, Any]:
    try:
        client_ip = request.client.host if request.client else "local"
        check_login_rate_limit(client_ip)
        return login_user(req.email, req.password)
    except ValueError as exc:
        code = 429 if "Zu viele Anmeldeversuche" in str(exc) else 401
        raise HTTPException(status_code=code, detail=str(exc)) from exc


@app.post("/api/auth/logout")
def api_auth_logout(x_session_token: Optional[str] = Header(default=None)) -> Dict[str, Any]:
    logout_session(x_session_token or "")
    return {"logged_out": True}


@app.get("/api/auth/me")
def api_auth_me(x_session_token: Optional[str] = Header(default=None)) -> Dict[str, Any]:
    return get_session_context(x_session_token)


@app.put("/api/auth/user-profile")
def api_update_user_profile(
    req: UserProfileUpdateRequest,
    x_session_token: Optional[str] = Header(default=None),
) -> Dict[str, Any]:
    try:
        payload = req.model_dump(exclude_none=True) if hasattr(req, "model_dump") else req.dict(exclude_none=True)
        return update_user_profile(x_session_token or "", payload)
    except ValueError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc


@app.post("/api/auth/rotate-invite")
def api_auth_rotate_invite(x_session_token: Optional[str] = Header(default=None)) -> Dict[str, Any]:
    try:
        return rotate_invite_code(x_session_token or "")
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc


@app.patch("/api/auth/members/{user_id}/role")
def api_auth_update_member_role(
    user_id: str,
    req: MemberRoleUpdateRequest,
    x_session_token: Optional[str] = Header(default=None),
) -> Dict[str, Any]:
    try:
        return update_member_role(x_session_token or "", user_id, req.member_role)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str


@app.post("/api/auth/change-password")
def api_auth_change_password(
    req: ChangePasswordRequest,
    x_session_token: Optional[str] = Header(default=None),
) -> Dict[str, Any]:
    try:
        return change_user_password(x_session_token or "", req.current_password, req.new_password)
    except PermissionError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.delete("/api/auth/members/{user_id}")
def api_auth_remove_member(
    user_id: str,
    x_session_token: Optional[str] = Header(default=None),
) -> Dict[str, Any]:
    try:
        return remove_faction_member(x_session_token or "", user_id)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/settings")
def api_get_settings() -> Dict[str, Any]:
    return get_app_settings(mask_secrets=True)


@app.put("/api/settings")
def api_save_settings(req: AppSettingsRequest) -> Dict[str, Any]:
    try:
        require_admin_role()
        payload = req.model_dump(exclude_none=True) if hasattr(req, "model_dump") else req.dict(exclude_none=True)
        return save_app_settings(payload)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/supabase/schema")
def api_download_supabase_schema() -> Response:
    schema_path = pathlib.Path(__file__).resolve().parent.parent / "supabase" / "schema.sql"
    if not schema_path.exists():
        raise HTTPException(status_code=404, detail="Supabase-Schema nicht gefunden.")
    return Response(
        content=schema_path.read_text(encoding="utf-8"),
        media_type="text/sql; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="ratundtat-supabase-rls-schema.sql"'},
    )


@app.post("/api/onboarding/auto-setup")
def api_auto_onboarding(req: AutoOnboardingRequest) -> Dict[str, Any]:
    try:
        return run_auto_onboarding(
            city=req.city,
            state_code=req.state_code,
            party_id=req.party_id,
            website_url=req.website_url,
            include_sample_budgets=req.include_sample_budgets,
            try_oparl_sync=req.try_oparl_sync,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Schnell-Einrichtung fehlgeschlagen: {exc}") from exc


@app.post("/api/radar/webhook-test")
def api_radar_webhook_test(req: WebhookTestRequest) -> Dict[str, Any]:
    try:
        dummy_briefing = {
            "id": 0,
            "meta": {"city": get_profile().get("city", "Kommune"), "briefing_date": "Test", "new_hits_count": 1},
            "impulses": [{"topic": "Test-Verbindung", "suggested_measure": {"title": "RatUndTat Webhook funktioniert ✓"}}],
        }
        return send_briefing_webhook(dummy_briefing, override_url=req.webhook_url)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Webhook-Test fehlgeschlagen: {exc}") from exc


@app.post("/api/radar/run")
def api_radar_run(req: RadarRunRequest) -> Dict[str, Any]:
    try:
        return run_daily_radar(
            city_override=req.city,
            topics_override=req.topics or None,
            sync_live=req.sync_live,
            include_news=req.include_news,
            custom_rss_url=req.custom_rss_url,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Tages-Radar fehlgeschlagen: {exc}") from exc


@app.get("/api/radar/briefings")
def api_radar_list_briefings() -> Dict[str, Any]:
    items = list_daily_briefings()
    return {"count": len(items), "items": items}


@app.get("/api/radar/briefings/{briefing_id}")
def api_radar_get_briefing(briefing_id: int) -> Dict[str, Any]:
    item = get_daily_briefing(briefing_id)
    if not item:
        raise HTTPException(status_code=404, detail="Tages-Briefing nicht gefunden.")
    return item


# --- Sitzungskalender, Antrags-Zuordnung & Google/ICS Sync ---

@app.get("/api/calendar/sessions")
def api_calendar_list_sessions(city: Optional[str] = None) -> Dict[str, Any]:
    items = list_calendar_sessions(city=city)
    return {"count": len(items), "items": items}


@app.post("/api/calendar/sessions")
def api_calendar_create_session(req: CalendarSessionCreateRequest) -> Dict[str, Any]:
    try:
        payload = req.model_dump() if hasattr(req, "model_dump") else req.dict()
        return create_calendar_session(payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


class CalendarSessionUpdateRequest(BaseModel):
    title: Optional[str] = None
    committee: Optional[str] = None
    session_date: Optional[str] = None
    start_time: Optional[str] = None
    location: Optional[str] = None
    notes: Optional[str] = None
    attendance_notes: Optional[str] = None
    agenda_items: Optional[List[Dict[str, Any]]] = None


@app.patch("/api/calendar/sessions/{session_id}")
def api_calendar_update_session(session_id: int, req: CalendarSessionUpdateRequest) -> Dict[str, Any]:
    try:
        payload = req.model_dump(exclude_none=True) if hasattr(req, "model_dump") else req.dict(exclude_none=True)
        updated = update_calendar_session(session_id, payload)
        if not updated:
            raise HTTPException(status_code=404, detail="Sitzung nicht gefunden.")
        return updated
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.delete("/api/calendar/sessions/{session_id}")
def api_calendar_delete_session(session_id: int) -> Dict[str, Any]:
    try:
        require_admin_role()
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    if not delete_calendar_session(session_id):
        raise HTTPException(status_code=404, detail="Sitzung nicht gefunden.")
    return {"deleted": True}


@app.post("/api/calendar/assign")
def api_calendar_assign(req: CalendarAssignRequest) -> Dict[str, Any]:
    try:
        updated = assign_motion_to_session(req.motion_id, req.session_id)
        if not updated:
            raise HTTPException(status_code=404, detail="Antrag im Beschluss-Tracker nicht gefunden.")
        return updated
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/calendar/import-ics")
def api_calendar_import_ics(req: CalendarImportIcsRequest) -> Dict[str, Any]:
    try:
        raw_ics = (req.ics_text or "").strip()
        if not raw_ics and (req.ics_url or "").strip():
            raw_bytes, _, _ = safe_http_get(
                req.ics_url.strip(),
                headers={"User-Agent": "RatUndTat-Kommunal/1.6", "Accept": "text/calendar,*/*"},
                timeout=10,
                max_bytes=2_000_000,
            )
            raw_ics = raw_bytes.decode("utf-8", errors="replace")
        if not raw_ics:
            raise ValueError("Bitte lade eine .ics-Kalenderdatei hoch oder gib eine gültige Kalender-Adresse (.ics) an.")
        return import_ics_text(raw_ics, city=req.city)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Kalender konnte nicht geladen werden: {exc}") from exc


class AgendaImportRequest(BaseModel):
    agenda_text: str = ""
    filename: str = ""
    content_base64: str = ""
    replace: bool = False


class OparlImportMeetingsRequest(BaseModel):
    city: str = ""
    custom_oparl_url: str = ""


@app.post("/api/calendar/sessions/{session_id}/import-agenda")
def api_calendar_import_agenda(session_id: int, req: AgendaImportRequest) -> Dict[str, Any]:
    existing = get_calendar_session(session_id)
    if not existing:
        raise HTTPException(status_code=404, detail="Sitzung nicht gefunden.")
    raw_text = (req.agenda_text or "").strip()
    if not raw_text and (req.content_base64 or "").strip():
        try:
            pdf_src = extract_pdf_base64(req.filename or "tagesordnung.pdf", req.content_base64)
            raw_text = "\n".join(str(p.get("text") or "") for p in (pdf_src.get("pages") or []))
        except Exception as exc:
            raise HTTPException(status_code=400, detail=f"PDF-Tagesordnung konnte nicht gelesen werden: {exc}") from exc
    if not raw_text:
        raise HTTPException(status_code=400, detail="Bitte füge den Text der Tagesordnung ein oder lade die Einladung als PDF hoch.")
    parsed = parse_agenda_text(raw_text)
    if not parsed:
        raise HTTPException(
            status_code=400,
            detail="Keine nummerierten Tagesordnungspunkte (z. B. 'TOP 1 ...' oder '1. ...') erkannt. Bitte Format prüfen.",
        )
    merged = parsed if req.replace else (list(existing.get("agenda_items") or []) + parsed)
    updated = update_calendar_session(session_id, {"agenda_items": merged})
    return {
        "imported_count": len(parsed),
        "session": updated,
        "message": f"{len(parsed)} Tagesordnungspunkt(e) automatisch erkannt und übernommen.",
    }


@app.post("/api/calendar/import-oparl")
def api_calendar_import_oparl(req: OparlImportMeetingsRequest) -> Dict[str, Any]:
    prof = get_profile()
    target_city = (req.city or prof.get("city") or "").strip()
    res = fetch_oparl_meetings(city=target_city, custom_oparl_url=req.custom_oparl_url, max_meetings=12)
    if not res.get("connected"):
        return {**res, "imported_count": 0}
    imported = 0
    for m in res.get("meetings") or []:
        try:
            create_calendar_session({**m, "city": target_city})
            imported += 1
        except Exception:
            continue
    return {
        "connected": True,
        "endpoint": res.get("endpoint", ""),
        "imported_count": imported,
        "message": f"{imported} anstehende Sitzung(en) inkl. Tagesordnung aus dem Ratsinformationssystem (OParl) übernommen.",
    }


@app.get("/api/oparl/resolve")
def api_oparl_resolve(city: str = "", state_code: str = "") -> Dict[str, Any]:
    op = resolve_oparl_endpoint(city=city, state_code=state_code)
    cm = resolve_county_for_city(city=city, state_code=state_code)
    return {
        **op,
        "county_found": bool(cm.get("found")),
        "county_name": cm.get("county_name", ""),
        "county_oparl_url": cm.get("county_oparl_url", ""),
    }


class MemoryAskRequest(BaseModel):
    question: str
    city: str = ""
    llm_config: Optional[Dict[str, Any]] = None


@app.post("/api/memory/ask")
def api_memory_ask(req: MemoryAskRequest) -> Dict[str, Any]:
    try:
        return ask_faction_memory(question=req.question, city=req.city, llm_config=req.llm_config)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Fraktions-Gedächtnis konnte nicht abgefragt werden: {exc}") from exc


class MemoryChatRequest(BaseModel):
    message: str
    history: List[Dict[str, str]] = Field(default_factory=list)
    city: str = ""
    llm_config: Optional[Dict[str, Any]] = None


@app.post("/api/memory/chat")
def api_memory_chat(req: MemoryChatRequest) -> Dict[str, Any]:
    try:
        return chat_faction_memory(
            message=req.message,
            history=req.history,
            city=req.city,
            llm_config=req.llm_config,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Fraktions-Chat fehlgeschlagen: {exc}") from exc


class QuicklinkAddRequest(BaseModel):
    label: str
    url: str


@app.get("/api/quicklinks")
def api_get_quicklinks() -> Dict[str, Any]:
    prof = get_profile()
    city = str(prof.get("city") or "Kerpen").strip()
    state_code = str(prof.get("state_code") or "NW").strip().upper()
    ext = prof.get("extended") or {}

    auto_links: List[Dict[str, Any]] = []
    op = resolve_oparl_endpoint(city, state_code)
    portal_url = str(ext.get("ris_portal_url") or op.get("portal_url") or "").strip()
    if portal_url:
        auto_links.append({"label": f"Ratsportal {city}", "url": portal_url, "kind": "auto"})

    cm = resolve_county_for_city(city, state_code)
    if cm.get("found") and cm.get("county_portal_url"):
        auto_links.append({"label": f"Kreisportal {cm['county_name']}", "url": cm["county_portal_url"], "kind": "auto"})

    bl = BUNDESLAENDER.get(state_code) or BUNDESLAENDER["NW"]
    if bl.get("law_url"):
        auto_links.append({"label": bl.get("law_short") or "Gemeindeordnung", "url": bl["law_url"], "kind": "auto"})

    custom_links = [
        {"label": ql["label"], "url": ql["url"], "kind": "custom", "index": idx}
        for idx, ql in enumerate(ext.get("quicklinks") or [])
    ]
    return {"city": city, "auto": auto_links, "custom": custom_links, "items": auto_links + custom_links}


@app.post("/api/quicklinks")
def api_add_quicklink(req: QuicklinkAddRequest) -> Dict[str, Any]:
    lbl = (req.label or "").strip()[:80]
    url = (req.url or "").strip()[:400]
    if not lbl or not url.startswith(("http://", "https://")):
        raise HTTPException(status_code=400, detail="Bitte geben Sie einen Namen und eine gültige Internetadresse (https://…) an.")
    prof = get_profile()
    ext = dict(prof.get("extended") or {})
    cur = list(ext.get("quicklinks") or [])
    cur.append({"label": lbl, "url": url})
    ext["quicklinks"] = cur[:15]
    save_profile({**prof, "extended": ext})
    return api_get_quicklinks()


@app.delete("/api/quicklinks/{idx}")
def api_delete_quicklink(idx: int) -> Dict[str, Any]:
    prof = get_profile()
    ext = dict(prof.get("extended") or {})
    cur = list(ext.get("quicklinks") or [])
    if idx < 0 or idx >= len(cur):
        raise HTTPException(status_code=404, detail="Quicklink nicht gefunden.")
    cur.pop(idx)
    ext["quicklinks"] = cur
    save_profile({**prof, "extended": ext})
    return api_get_quicklinks()


class TaskCreateRequest(BaseModel):
    title: str
    assignee: str = ""
    due_date: str = ""
    session_id: Optional[int] = None


class TaskUpdateRequest(BaseModel):
    title: Optional[str] = None
    assignee: Optional[str] = None
    due_date: Optional[str] = None
    done: Optional[bool] = None


@app.get("/api/tasks")
def api_list_tasks(include_done: bool = True, session_id: Optional[int] = None) -> Dict[str, Any]:
    items = list_tasks(include_done=include_done, session_id=session_id)
    return {"count": len(items), "items": items}


@app.post("/api/tasks")
def api_create_task(req: TaskCreateRequest) -> Dict[str, Any]:
    try:
        payload = req.model_dump() if hasattr(req, "model_dump") else req.dict()
        return create_task(payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.patch("/api/tasks/{task_id}")
def api_update_task(task_id: int, req: TaskUpdateRequest) -> Dict[str, Any]:
    try:
        payload = req.model_dump(exclude_none=True) if hasattr(req, "model_dump") else req.dict(exclude_none=True)
        updated = update_task(task_id, payload)
        if not updated:
            raise HTTPException(status_code=404, detail="Aufgabe nicht gefunden.")
        return updated
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.delete("/api/tasks/{task_id}")
def api_delete_task(task_id: int) -> Dict[str, Any]:
    if not delete_task(task_id):
        raise HTTPException(status_code=404, detail="Aufgabe nicht gefunden.")
    return {"deleted": True}


class DemoShowcaseRequest(BaseModel):
    force: bool = False


@app.post("/api/demo/seed-showcase")
def api_demo_seed_showcase(req: DemoShowcaseRequest) -> Dict[str, Any]:
    if req.force:
        try:
            require_admin_role()
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
    return seed_showcase_demo(force=req.force)


@app.get("/api/info/vorstand-infoblatt.docx")
def api_vorstand_infoblatt_docx() -> Response:
    """Generate a 1-page Word briefing for the faction board covering features, GDPR, and technical NÖ protection."""
    import datetime as _dt
    prof = get_profile()
    city = prof.get("city") or "unserer Kommune"
    faction = prof.get("faction_name") or "Ratsfraktion"
    council = prof.get("council_type") or "Rat der Stadt"
    today_de = _dt.date.today().strftime("%d.%m.%Y")
    md = "\n".join([
        f"# Informationsblatt für Fraktionsvorstand & Geschäftsführung",
        f"**Thema:** Einsatz von *RatUndTat Kommunal* für die digitale Fraktionsarbeit ({faction}, {city})  ",
        f"**Stand:** {today_de}",
        "",
        "## 1. Wofür nutzt die Fraktion RatUndTat?",
        "- **Sitzungen & Ratssaal-Spickzettel:** Tagesordnungen (Text/PDF/Ratsportal) werden eingelesen, das Fraktionsvotum pro TOP sowie Redner/innen und Vertretungen festgehalten und als kompakter Spickzettel (Handy & Word) bereitgestellt.",
        "- **Verwaltungsvorlagen gegenlesen:** Kosten, Fristen, Risiken, 5 Ausschussfragen und Änderungsanträge werden seitengenau geprüft und automatisch mit unserem Haushalt sowie früheren Anträgen abgeglichen.",
        "- **Anträge, Anfragen & Beschluss-Controlling:** Förmliche Entwürfe passend zur Gemeindeordnung inkl. Briefkopf-Export (.docx), Wiedervorlage-Erinnerung, Sachstandsanfrage und Bürgerantworten.",
        "- **Fraktions-Gedächtnis & Amtsübergabe:** Zentrale Suche über alle Unterlagen, Haushaltspläne, Anträge und Kontakte — inkl. 1-Klick-Übergabepaket (.zip) für Vertretung oder Wechsel.",
        "",
        "## 2. Datenschutz (DSGVO) & technischer Schutz nichtöffentlicher Unterlagen (§ 30 GO)",
        "- **Strikte Mandantentrennung:** Jede Fraktion arbeitet in einer eigenen, getrennten Umgebung mit Rollenrechten (Fraktionsleitung / Mitglied / Sachkundige Bürger).",
        "- **Technisch erzwungene NÖ-Sperre:** Erkennt das System nichtöffentliche oder vertrauliche Unterlagen (z. B. *nichtöffentlich*, *NÖ*, *§ 30 GO*), werden externe Cloud-KI-Aufrufe **technisch blockiert** — die Auswertung erfolgt ausschließlich lokal. Sachkundige Bürger sehen keine als NÖ gekennzeichneten Fraktionsunterlagen.",
        "- **Automatische Schwärzung:** Personenbezogene Daten in Bürgeranfragen (Namen, Adressen, Telefonnummern, E-Mails, IBAN) werden vor der Weiterverarbeitung automatisch geschwärzt.",
        "- **EU-Betrieb & Auftragsverarbeitung:** Konzipiert für den Betrieb auf Servern in Deutschland/EU (optional mit EU-Sprachmodell, z. B. Mistral Frankreich) auf Basis eines AV-Vertrags nach Art. 28 DSGVO.",
        "",
        "## 3. Hinweis zur Finanzierung & Prüfung vor Ort",
        "- Digitale Arbeitsmittel für Geschäftsführung, Sitzungsvorbereitung und Antragsarbeit sind regelmäßig Sachaufwand der Fraktionsarbeit. Die konkrete Abrechnungsfähigkeit aus kommunalen Fraktionszuwendungen ist anhand der örtlichen Zuwendungsrichtlinien der Kommune zu prüfen.",
    ])
    docx_bytes = build_parliamentary_docx(
        markdown_text=md,
        meta={"city": city, "council_type": council, "faction_name": faction, "topic": "Vorstands-Infoblatt Datenschutz & Einsatz"},
        doc_kind="infoblatt",
        letterhead_address=prof.get("letterhead_address", ""),
        signatory_name=prof.get("signatory_name", ""),
    )
    return Response(
        content=docx_bytes,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"Content-Disposition": 'attachment; filename="RatUndTat-Infoblatt-Fraktionsvorstand.docx"'},
    )


@app.get("/api/calendar/export.ics")
def api_calendar_export_ics(city: Optional[str] = None, include_deadlines: bool = True) -> Response:
    ics_body = export_sessions_ics(city=city, include_deadlines=include_deadlines)
    return Response(
        content=ics_body.encode("utf-8"),
        media_type="text/calendar; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="ratundtat-sitzungskalender.ics"'},
    )


@app.post("/api/library/save-draft")
def api_library_save_draft(req: SaveDraftToLibraryRequest) -> Dict[str, Any]:
    try:
        return save_draft_to_library(
            city=req.city,
            title=req.title,
            doc_kind=req.doc_kind,
            markdown_text=req.markdown_text,
            faction_name=req.faction_name,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/storage/stats")
def api_storage_stats() -> Dict[str, Any]:
    return get_storage_stats()


@app.post("/api/storage/optimize")
def api_storage_optimize() -> Dict[str, Any]:
    try:
        require_admin_role()
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    return optimize_storage()


@app.get("/api/saas/status")
def api_saas_status(
    x_session_token: Optional[str] = Header(default=None),
    authorization: Optional[str] = Header(default=None),
) -> Dict[str, Any]:
    try:
        tenant = resolve_tenant_context(x_session_token, authorization)
    except PermissionError:
        tenant = {"authenticated": False, "provider": "none", "faction_id": "local-demo", "faction_name": ""}
    settings = get_app_settings(mask_secrets=True)
    return {
        "require_auth": is_auth_required(),
        "auth_mode": settings.get("auth_mode", "local"),
        "supabase_configured": bool(settings.get("supabase_configured")),
        "central_llm": get_central_llm_status(),
        "tenant": tenant,
        "usage": get_faction_usage(tenant["faction_id"]),
    }


# --- Kontaktbuch (Fraktionsmitglieder, Sachkundige Bürger, Verwaltung & Ämter, Presse & Vereine) ---

class ContactCreateRequest(BaseModel):
    name: str
    category: str = "fraktion"
    role_or_department: str = ""
    committee: str = ""
    email: str = ""
    phone: str = ""
    notes: str = ""


class ContactUpdateRequest(BaseModel):
    name: Optional[str] = None
    category: Optional[str] = None
    role_or_department: Optional[str] = None
    committee: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    notes: Optional[str] = None


@app.get("/api/contacts")
def api_list_contacts(category: Optional[str] = None, q: Optional[str] = None) -> Dict[str, Any]:
    items = list_contacts(category=category, query=q)
    return {"count": len(items), "items": items}


@app.post("/api/contacts")
def api_create_contact(req: ContactCreateRequest) -> Dict[str, Any]:
    try:
        payload = req.model_dump() if hasattr(req, "model_dump") else req.dict()
        return create_contact(payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.patch("/api/contacts/{contact_id}")
def api_update_contact(contact_id: int, req: ContactUpdateRequest) -> Dict[str, Any]:
    try:
        payload = req.model_dump(exclude_none=True) if hasattr(req, "model_dump") else req.dict(exclude_none=True)
        updated = update_contact(contact_id, payload)
        if not updated:
            raise HTTPException(status_code=404, detail="Kontakt nicht gefunden.")
        return updated
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.delete("/api/contacts/{contact_id}")
def api_delete_contact(contact_id: int) -> Dict[str, Any]:
    if not delete_contact(contact_id):
        raise HTTPException(status_code=404, detail="Kontakt nicht gefunden.")
    return {"deleted": True}
