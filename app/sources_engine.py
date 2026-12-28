"""Quellen-Extraktion (PDF mit Seitenzahl, Web-URL mit SSRF-Schutz, OParl-RIS), DSGVO-/NÖ-Filter & Zitat-Suche."""

from __future__ import annotations
import base64
import datetime as dt
import io
import ipaddress
import re
import socket
from typing import Any, Dict, List, Tuple
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup
from pypdf import PdfReader

from .municipal_knowledge import OPARL_PRESETS, resolve_oparl_endpoint

MAX_DOWNLOAD_BYTES = 60 * 1024 * 1024  # 60 MB limit for remote URLs (e.g. full budget PDFs)
MAX_PDF_BYTES = 120 * 1024 * 1024      # 120 MB limit for uploaded municipal budgets
MAX_PDF_PAGES = 2000                   # Full municipal budgets often span 500-1500+ pages


# --- SSRF Protection for Remote HTTP/HTTPS Fetches ---

def validate_public_url(url: str) -> str:
    """Validate that a URL uses http/https and resolves exclusively to public, non-internal IPs."""
    cleaned = (url or "").strip()
    parsed = urlparse(cleaned)
    if parsed.scheme not in ("http", "https"):
        raise ValueError("Nur http:// oder https:// URLs sind erlaubt.")
    hostname = (parsed.hostname or "").strip().lower()
    if not hostname:
        raise ValueError("Ungültige URL: Hostname fehlt.")
    if hostname in ("localhost", "localhost.localdomain") or hostname.endswith(".local") or hostname.endswith(".internal"):
        raise ValueError("Sicherheitsblockade (SSRF): Lokale oder interne Hostnamen sind nicht zulässig.")

    # Direct IP literal check
    try:
        ip_obj = ipaddress.ip_address(hostname)
        if not ip_obj.is_global:
            raise ValueError(f"Sicherheitsblockade (SSRF): Nicht-öffentliche IP-Adresse ({hostname}) blockiert.")
        return cleaned
    except ValueError as exc:
        if "SSRF" in str(exc):
            raise

    # DNS resolution check (reject any private/loopback/link-local/reserved address)
    try:
        addr_infos = socket.getaddrinfo(hostname, parsed.port or (443 if parsed.scheme == "https" else 80))
    except socket.gaierror as exc:
        raise ValueError(f"Hostname '{hostname}' konnte nicht aufgelöst werden: {exc}") from exc

    if not addr_infos:
        raise ValueError(f"Keine IP-Adresse für '{hostname}' gefunden.")

    for info in addr_infos:
        ip_str = info[4][0]
        ip_obj = ipaddress.ip_address(ip_str)
        if not ip_obj.is_global:
            raise ValueError(
                f"Sicherheitsblockade (SSRF): Host '{hostname}' löst auf nicht-öffentliche IP ({ip_str}) auf."
            )

    return cleaned


def safe_http_get(url: str, headers: Dict[str, str], timeout: int = 12, max_bytes: int = MAX_DOWNLOAD_BYTES) -> Tuple[bytes, str, str]:
    """Perform SSRF-safe HTTP GET with manual redirect validation and strict byte limit."""
    current_url = validate_public_url(url)
    for _ in range(5):
        resp = requests.get(current_url, headers=headers, timeout=timeout, stream=True, allow_redirects=False)
        if resp.status_code in (301, 302, 303, 307, 308):
            location = resp.headers.get("Location")
            resp.close()
            if not location:
                raise ValueError("Fehlerhafte Weiterleitung ohne Ziel-URL.")
            current_url = validate_public_url(urljoin(current_url, location))
            continue

        resp.raise_for_status()
        content_type = (resp.headers.get("Content-Type") or "").lower()
        chunks: List[bytes] = []
        total = 0
        for chunk in resp.iter_content(chunk_size=65536):
            if not chunk:
                continue
            total += len(chunk)
            if total > max_bytes:
                resp.close()
                raise ValueError(f"Datei überschreitet das Sicherheitslimit von {max_bytes // (1024 * 1024)} MB.")
            chunks.append(chunk)
        resp.close()
        return b"".join(chunks), content_type, current_url

    raise ValueError("Zu viele HTTP-Weiterleitungen.")


# --- Enhanced DSGVO / PII Anonymizer & Non-Public (NÖ) Detector ---

EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
IBAN_RE = re.compile(r"\b[A-Z]{2}\d{2}(?:\s?\d{4}){4,5}(?:\s?\d{1,2})?\b")
PHONE_RE = re.compile(
    r"(?<!\d)(?:\+49|0049|0)\s*(?:\(0\)\s*)?(?:\(\d{2,5}\)|\d{2,5})(?:[\s/\-]+\d{2,9}){1,4}(?!\d)"
)
_PUBLIC_OFFICE_TITLES = {
    "bürgermeister", "bürgermeisterin", "oberbürgermeister", "oberbürgermeisterin",
    "landrat", "landrätin", "stadtrat", "stadträtin", "gemeinderat", "gemeinderätin",
    "ratsmitglied", "kreistagsmitglied", "vorsitzende", "vorsitzender", "vorsitzenden",
    "fraktionsvorsitzende", "fraktionsvorsitzender", "beigeordnete", "beigeordneter",
    "kämmerer", "kämmerin", "dezernent", "dezernentin", "kollege", "kollegin", "kollegen",
}
PERSON_SALUTATION_RE = re.compile(
    r"\b(Herr|Herrn|Frau|Familie)\s+((?:(?:Dr\.|Prof\.|Dipl\.-Ing\.|med\.|jur\.|rer\.\s*nat\.)\s+)*(?:(?:von|van|de)\s+)?[A-ZÄÖÜ][a-zäöüß]+(?:-[A-ZÄÖÜa-zäöüß]+)*(?:[ \t]+[A-ZÄÖÜ][a-zäöüß]+(?:-[A-ZÄÖÜa-zäöüß]+)*){0,2})\b"
)
PERSON_INTRO_RE = re.compile(
    r"\b(mein\s+Name\s+ist|ich\s+heiße)\s+((?:(?:Dr\.|Prof\.)\s+)*[A-ZÄÖÜ][a-zäöüß]+(?:-[A-ZÄÖÜa-zäöüß]+)*(?:[ \t]+[A-ZÄÖÜ][a-zäöüß]+(?:-[A-ZÄÖÜa-zäöüß]+)*){0,2})\b",
    re.IGNORECASE,
)
PERSON_SIGNOFF_RE = re.compile(
    r"((?:mit\s+freundlichen\s+grüßen|freundliche\s+grüße|viele\s+grüße|herzliche\s+grüße|hochachtungsvoll|mfg)[,!]?[ \t]*\r?\n[ \t]*)((?:(?:Dr\.|Prof\.)\s+)*[A-ZÄÖÜ][a-zäöüß]+(?:-[A-ZÄÖÜa-zäöüß]+)*(?:[ \t]+[A-ZÄÖÜ][a-zäöüß]+(?:-[A-ZÄÖÜa-zäöüß]+)*){1,2})\b",
    re.IGNORECASE,
)
STREET_ADDRESS_RE = re.compile(
    r"(?:"
    r"\b(?:Am|An\s+der|An\s+den|Auf\s+dem|Auf\s+der|Im|In\s+der|In\s+den|Unter\s+den|Zum|Zur)\s+[A-ZÄÖÜ][a-zäöüß\-]{2,}(?:[ \t]+[A-ZÄÖÜ][a-zäöüß\-]{2,})?[ \t]+\d{1,4}[a-zA-Z]?\b"
    r"|\b[A-ZÄÖÜ][a-zäöüß\-]{2,}(?:(?:[ \t]+[A-ZÄÖÜ][a-zäöüß\-]{2,})?[ \t]+(?:Straße|Strasse|Str\.|Weg|Allee|Platz|Gasse|Ring|Damm|Ufer|Chaussee|Markt)|(?:straße|strasse|str\.|weg|allee|platz|gasse|ring|damm|ufer|markt))[ \t]+\d{1,4}[a-zA-Z]?\b"
    r")"
)
PLZ_CITY_RE = re.compile(
    r"\b(\d{5})[ \t]+([A-ZÄÖÜ][A-Za-zÄÖÜäöüß\-]{2,}(?:[\-][A-ZÄÖÜ][A-Za-zÄÖÜäöüß\-]{2,})?)\b"
)
DOB_RE = re.compile(
    r"\b(geb\.|geboren\s+am|geburtsdatum\s*:?)\s*(\d{1,2}\.\d{1,2}\.(?:19|20)\d{2}|\d{1,2}\.\d{1,2}\.\d{2})\b",
    re.IGNORECASE,
)
PLATE_RE = re.compile(r"\b[A-ZÄÖÜ]{1,3}-[A-Z]{1,2}\s?\d{1,4}[EH]?\b")
TAX_ID_RE = re.compile(
    r"\b(Steuer-?ID|Steueridentifikationsnummer|IdNr\.?)\s*[:\-]?\s*(?:\d[\s\-]?){11}\b",
    re.IGNORECASE,
)

NON_PUBLIC_RE = re.compile(
    r"(?:"
    r"\bnicht[\s\-]*öffentlich\w*"
    r"|\bnö(?:\s*-\s*teil|\s+vorlage\w*|\s+sitzung\w*)?\b"
    r"|\(\s*nö\s*\)"
    r"|\bvertraulich\w*"
    r"|\bverschwiegenheit\w*"
    r"|(?:§|\bparagraf\w*)\s*(?:30|48\s*abs\.?\s*2|20|52)\b(?:\s*(?:abs\.?\s*\d+\s*)?(?:go|gemo|baygo|hgo|nkomvg|kvg|ksvg|bezvg)(?:\s*nrw|\s*bw|\s*rlp|\s*sh|\s*lsa)?)?"
    r")",
    re.IGNORECASE,
)


def detect_non_public_markers(text: str) -> List[str]:
    """Detect hints that a document or text originates from a non-public (NÖ) council session."""
    normalized = re.sub(r"-\s*[\r\n]+\s*", "", text or "")
    return sorted({m.group(0).strip() for m in NON_PUBLIC_RE.finditer(normalized)})


def anonymize_pii(text: str) -> Tuple[str, Dict[str, int]]:
    """Mask emails, phone numbers, IBANs, names (with titles, intros, sign-offs), addresses, PLZ, DOBs, plates, and tax IDs."""
    counts = {
        "emails": 0,
        "phones": 0,
        "ibans": 0,
        "names": 0,
        "addresses": 0,
        "dobs": 0,
        "plates": 0,
        "tax_ids": 0,
    }

    def _sub_email(_m: re.Match[str]) -> str:
        counts["emails"] += 1
        return "[E-MAIL GESCHWÄRZT]"

    def _sub_iban(_m: re.Match[str]) -> str:
        counts["ibans"] += 1
        return "[IBAN GESCHWÄRZT]"

    def _sub_phone(m: re.Match[str]) -> str:
        raw = m.group(0).strip()
        if re.match(r"^\d{4}[\-/]\d{2,4}$", raw):
            return raw
        counts["phones"] += 1
        return "[TELEFON GESCHWÄRZT]"

    def _sub_name(m: re.Match[str]) -> str:
        salutation = m.group(1)
        captured = (m.group(2) or "").strip()
        first_word = captured.split()[0].lower().rstrip(".,;:") if captured else ""
        if first_word in _PUBLIC_OFFICE_TITLES:
            return m.group(0)
        counts["names"] += 1
        return f"{salutation} [NAME GESCHWÄRZT]"

    def _sub_intro(m: re.Match[str]) -> str:
        counts["names"] += 1
        return f"{m.group(1)} [NAME GESCHWÄRZT]"

    def _sub_signoff(m: re.Match[str]) -> str:
        captured = (m.group(2) or "").strip()
        if any(w.lower() in _PUBLIC_OFFICE_TITLES or "fraktion" in w.lower() for w in captured.split()):
            return m.group(0)
        counts["names"] += 1
        return f"{m.group(1)}[NAME GESCHWÄRZT]"

    def _sub_addr(_m: re.Match[str]) -> str:
        counts["addresses"] += 1
        return "[ADRESSE GESCHWÄRZT]"

    def _sub_dob(m: re.Match[str]) -> str:
        counts["dobs"] += 1
        return f"{m.group(1)} [DATUM GESCHWÄRZT]"

    def _sub_plate(_m: re.Match[str]) -> str:
        counts["plates"] += 1
        return "[KENNZEICHEN GESCHWÄRZT]"

    def _sub_tax(m: re.Match[str]) -> str:
        counts["tax_ids"] += 1
        return f"{m.group(1)}: [STEUER-ID GESCHWÄRZT]"

    cleaned = EMAIL_RE.sub(_sub_email, text or "")
    cleaned = IBAN_RE.sub(_sub_iban, cleaned)
    cleaned = TAX_ID_RE.sub(_sub_tax, cleaned)
    cleaned = PHONE_RE.sub(_sub_phone, cleaned)
    cleaned = PERSON_SIGNOFF_RE.sub(_sub_signoff, cleaned)
    cleaned = PERSON_INTRO_RE.sub(_sub_intro, cleaned)
    cleaned = PERSON_SALUTATION_RE.sub(_sub_name, cleaned)
    cleaned = STREET_ADDRESS_RE.sub(_sub_addr, cleaned)
    cleaned = PLZ_CITY_RE.sub(_sub_addr, cleaned)
    cleaned = DOB_RE.sub(_sub_dob, cleaned)
    cleaned = PLATE_RE.sub(_sub_plate, cleaned)
    return cleaned, counts


# --- PDF Extraction (page-accurate with size/page caps) ---

def extract_pdf_bytes(filename: str, raw_bytes: bytes) -> Dict[str, Any]:
    if len(raw_bytes) > MAX_PDF_BYTES:
        raise ValueError(f"PDF '{filename}' überschreitet das Limit von {MAX_PDF_BYTES // (1024 * 1024)} MB.")

    reader = PdfReader(io.BytesIO(raw_bytes))
    total_pages = len(reader.pages)
    if total_pages > MAX_PDF_PAGES:
        raise ValueError(
            f"PDF '{filename}' hat {total_pages} Seiten (Limit: {MAX_PDF_PAGES} Seiten). Bitte relevante Kapitel aufteilen."
        )

    pages: List[Dict[str, Any]] = []
    full_preview_parts: List[str] = []
    non_public_hits: List[str] = []

    for idx, page in enumerate(reader.pages, start=1):
        txt = (page.extract_text() or "").strip()
        txt = re.sub(r"\s+", " ", txt)
        if txt:
            non_public_hits.extend(detect_non_public_markers(txt))
            cleaned_txt, _ = anonymize_pii(txt)
            pages.append({"page": idx, "text": cleaned_txt})
            if len(full_preview_parts) < 5:
                full_preview_parts.append(f"[S. {idx}] {cleaned_txt[:450]}")

    total_chars = sum(len(p["text"]) for p in pages)
    if not pages:
        raise ValueError(
            f"In „{filename}“ wurde kein lesbarer Text gefunden – das PDF ist vermutlich ein reiner Bild-Scan. "
            "Tipp: PDF zuerst mit Texterkennung (OCR, z. B. PDF24/Adobe) speichern oder wichtige Textstellen direkt einfügen."
        )

    return {
        "source_type": "pdf",
        "title": filename,
        "publisher": "Hochgeladenes PDF-Dokument",
        "url": "",
        "date": dt.date.today().isoformat(),
        "page_count": total_pages,
        "char_count": total_chars,
        "pages": pages,
        "excerpt": " … ".join(full_preview_parts)[:900],
        "non_public_markers": sorted(set(non_public_hits)),
    }


def extract_pdf_base64(filename: str, content_base64: str) -> Dict[str, Any]:
    """Extract text page by page from a base64-encoded PDF and build source chunks."""
    if "," in content_base64 and content_base64.strip().startswith("data:"):
        content_base64 = content_base64.split(",", 1)[1]
    raw_bytes = base64.b64decode(content_base64)
    return extract_pdf_bytes(filename, raw_bytes)


# --- URL / Web Extraction (SSRF-safe) ---

def fetch_url_source(url: str) -> Dict[str, Any]:
    """Fetch a public webpage or PDF URL safely and extract structured, citable text."""
    headers = {
        "User-Agent": "RatsPilot-KommunalAgent/1.1 (+Kommunale-Quellenrecherche)",
        "Accept": "text/html,application/xhtml+xml,application/pdf,application/json;q=0.9,*/*;q=0.8",
    }
    raw_bytes, content_type, final_url = safe_http_get(url, headers=headers, timeout=12)
    parsed = urlparse(final_url)
    today = dt.date.today().isoformat()
    domain = parsed.netloc

    if "application/pdf" in content_type or parsed.path.lower().endswith(".pdf"):
        pdf_data = extract_pdf_bytes(parsed.path.rsplit("/", 1)[-1] or "Dokument.pdf", raw_bytes)
        pdf_data["url"] = final_url
        pdf_data["publisher"] = f"{domain} (PDF-Abruf am {today})"
        return pdf_data

    html_text = raw_bytes.decode("utf-8", errors="replace")
    soup = BeautifulSoup(html_text, "html.parser")
    for tag in soup(["script", "style", "noscript", "nav", "footer", "header", "aside"]):
        tag.decompose()

    title = (soup.title.string.strip() if soup.title and soup.title.string else domain)
    paragraphs = []
    for p in soup.find_all(["h1", "h2", "h3", "p", "li"]):
        t = re.sub(r"\s+", " ", p.get_text(" ", strip=True))
        if len(t) >= 40:
            paragraphs.append(t)

    joined = "\n".join(paragraphs[:100])
    if not joined:
        joined = re.sub(r"\s+", " ", soup.get_text(" ", strip=True))[:15000]

    non_public_hits = detect_non_public_markers(joined)
    cleaned, pii_stats = anonymize_pii(joined[:25000])
    return {
        "source_type": "url",
        "title": title[:160],
        "publisher": f"{domain} (abgerufen am {today})",
        "url": final_url,
        "date": today,
        "char_count": len(cleaned),
        "pages": [{"page": 1, "text": cleaned}],
        "excerpt": cleaned[:700],
        "pii_redacted": sum(pii_stats.values()),
        "non_public_markers": non_public_hits,
    }


# --- OParl RIS Multi-Page Fetch & Search (SSRF-safe) ---

def _resolve_target_oparl_url(city: str, custom_oparl_url: str = "") -> Tuple[str, Dict[str, Any]]:
    target_url = (custom_oparl_url or "").strip()
    matched_preset: Dict[str, Any] = {}
    if not target_url:
        try:
            from .storage import get_profile
            prof = get_profile()
            prof_ext = prof.get("extended") or {}
            stored_url = str(prof_ext.get("oparl_url") or "").strip()
            prof_city = str(prof.get("city") or "").strip().lower()
            if stored_url and (not city or not prof_city or prof_city == city.strip().lower()):
                target_url = stored_url
        except Exception:
            pass
    if not target_url:
        match = resolve_oparl_endpoint(city)
        if match.get("found"):
            matched_preset = match
            target_url = str(match.get("papers_url") or match.get("system_url") or "").strip()
    return target_url, matched_preset


def fetch_oparl_pages(
    city: str,
    custom_oparl_url: str = "",
    max_pages: int = 3,
) -> Dict[str, Any]:
    """Fetch multiple pages from a public OParl papers endpoint with SSRF protection."""
    target_url, matched_preset = _resolve_target_oparl_url(city, custom_oparl_url)

    if not target_url:
        return {
            "connected": False,
            "endpoint": "",
            "pages_fetched": 0,
            "items": [],
            "publisher": "",
            "message": (
                f"Für '{city}' ist kein öffentlicher OParl-Endpunkt hinterlegt. "
                "Sie können eine eigene Ratsportal-Adresse im Fraktionsprofil eintragen oder Vorlagen direkt als PDF/Link hochladen."
            ),
        }

    headers = {"User-Agent": "RatsPilot-KommunalAgent/1.2", "Accept": "application/json"}
    all_items: List[Dict[str, Any]] = []
    current_url = target_url
    pages_fetched = 0
    publisher = matched_preset["label"] if matched_preset else f"OParl-RIS ({urlparse(target_url).netloc})"

    try:
        # OParl Auto-Discovery: if URL points to /system or /body, resolve -> body -> paper automatically
        raw_first, _, resolved_url = safe_http_get(current_url, headers=headers, timeout=10)
        first_payload = __import__("json").loads(raw_first.decode("utf-8", errors="replace"))
        if isinstance(first_payload, dict) and first_payload.get("type", "").endswith("/System"):
            body_url = first_payload.get("body")
            if isinstance(body_url, str) and body_url:
                b_raw, _, _ = safe_http_get(body_url, headers=headers, timeout=10)
                b_payload = __import__("json").loads(b_raw.decode("utf-8", errors="replace"))
                bodies = b_payload.get("data") if isinstance(b_payload, dict) else b_payload
                if isinstance(bodies, list) and bodies and isinstance(bodies[0], dict) and bodies[0].get("paper"):
                    current_url = str(bodies[0]["paper"])
                    raw_first, _, resolved_url = safe_http_get(current_url, headers=headers, timeout=10)
                    first_payload = __import__("json").loads(raw_first.decode("utf-8", errors="replace"))
        elif isinstance(first_payload, dict) and first_payload.get("type", "").endswith("/Body") and first_payload.get("paper"):
            current_url = str(first_payload["paper"])
            raw_first, _, resolved_url = safe_http_get(current_url, headers=headers, timeout=10)
            first_payload = __import__("json").loads(raw_first.decode("utf-8", errors="replace"))

        payload = first_payload
        final_url = resolved_url
        while True:
            pages_fetched += 1
            if isinstance(payload, dict) and isinstance(payload.get("data"), list):
                all_items.extend(x for x in payload["data"] if isinstance(x, dict))
                links = payload.get("links") if isinstance(payload.get("links"), dict) else {}
                next_url = links.get("next")
                current_url = str(next_url) if next_url and str(next_url) != final_url else ""
            elif isinstance(payload, list):
                all_items.extend(x for x in payload if isinstance(x, dict))
                break
            else:
                break

            if not current_url or pages_fetched >= max(1, min(max_pages, 10)):
                break
            raw_bytes, _, final_url = safe_http_get(current_url, headers=headers, timeout=10)
            payload = __import__("json").loads(raw_bytes.decode("utf-8", errors="replace"))
    except Exception as exc:
        if not all_items:
            return {
                "connected": False,
                "endpoint": target_url,
                "pages_fetched": pages_fetched,
                "items": [],
                "publisher": publisher,
                "message": f"OParl-Endpunkt ({target_url}) nicht erreichbar oder blockiert: {exc}",
            }

    return {
        "connected": True,
        "endpoint": target_url,
        "pages_fetched": pages_fetched,
        "items": all_items,
        "publisher": publisher,
        "message": f"{len(all_items)} Drucksachen über {pages_fetched} OParl-Seite(n) abgerufen.",
    }


def search_oparl_papers(
    city: str,
    query: str,
    custom_oparl_url: str = "",
    max_results: int = 5,
    max_pages: int = 3,
) -> Dict[str, Any]:
    """Query a real OParl papers endpoint across multiple pages and return matching council papers."""
    fetched = fetch_oparl_pages(city=city, custom_oparl_url=custom_oparl_url, max_pages=max_pages)
    if not fetched["connected"]:
        return {
            "connected": False,
            "endpoint": fetched["endpoint"],
            "message": fetched["message"],
            "papers": [],
        }

    items = fetched["items"]
    publisher = fetched["publisher"]
    terms = [t.lower() for t in re.split(r"\W+", query or "") if len(t) >= 3]
    scored: List[Tuple[int, Dict[str, Any]]] = []

    for item in items:
        name = str(item.get("name") or item.get("title") or "").strip()
        ref = str(item.get("reference") or "").strip()
        ptype = str(item.get("paperType") or "Drucksache").strip()
        date_str = str(item.get("date") or item.get("modified") or item.get("created") or "")[:10]
        web_url = str(item.get("web") or item.get("id") or "")
        main_file = item.get("mainFile") if isinstance(item.get("mainFile"), dict) else {}
        access_url = str(main_file.get("accessUrl") or web_url)
        extracted_text = str(main_file.get("text") or "")

        if not name:
            continue
        haystack = f"{name} {ref} {ptype} {extracted_text}".lower()
        score = sum(3 if t in name.lower() else 1 for t in terms if t in haystack) if terms else 1
        if terms and score == 0:
            continue
        scored.append(
            (
                score,
                {
                    "source_type": "oparl",
                    "title": f"{ptype} {ref}: {name}".strip(": "),
                    "reference": ref or "o. Nr.",
                    "paper_type": ptype,
                    "publisher": publisher,
                    "url": access_url,
                    "date": date_str or dt.date.today().isoformat(),
                    "excerpt": (
                        f"Ratsinformationssystem-Eintrag ({ptype}, Drucksache {ref or 'o. Nr.'}, Datum {date_str or 'k. A.'}): {name}."
                        + (f" Auszug: {extracted_text[:400]}" if extracted_text else "")
                    ),
                    "pages": [
                        {
                            "page": 1,
                            "text": f"{ptype} {ref} ({date_str}): {name}. {extracted_text[:3000]}",
                        }
                    ],
                },
            )
        )

    scored.sort(key=lambda x: x[0], reverse=True)
    results = [entry for _, entry in scored[:max_results]]

    return {
        "connected": True,
        "endpoint": fetched["endpoint"],
        "total_scanned": len(items),
        "pages_fetched": fetched["pages_fetched"],
        "message": (
            f"{len(results)} passende Drucksachen aus {len(items)} geprüften OParl-Einträgen ({fetched['pages_fetched']} Seiten) gefunden."
            if results
            else f"OParl-Verbindung erfolgreich ({len(items)} Einträge auf {fetched['pages_fetched']} Seiten geprüft), kein direkter Stichworttreffer."
        ),
        "papers": results,
    }


def fetch_oparl_meetings(
    city: str,
    custom_oparl_url: str = "",
    max_meetings: int = 12,
) -> Dict[str, Any]:
    """Discover and fetch upcoming council/committee meetings & agenda items via OParl (/system -> body -> meeting)."""
    import json as _json
    target_url, matched_preset = _resolve_target_oparl_url(city, custom_oparl_url)
    if not target_url:
        return {
            "connected": False,
            "endpoint": "",
            "meetings": [],
            "message": f"Für '{city}' ist kein OParl-Endpunkt hinterlegt. Trage ihn im Fraktionsprofil ein oder importiere die Tagesordnung direkt als Text/PDF.",
        }

    headers = {"User-Agent": "RatUndTat-Kommunal/1.6", "Accept": "application/json"}
    try:
        raw_first, _, _ = safe_http_get(target_url, headers=headers, timeout=10)
        first_payload = _json.loads(raw_first.decode("utf-8", errors="replace"))
        meeting_url = ""
        if isinstance(first_payload, dict) and str(first_payload.get("type", "")).endswith("/System"):
            body_url = first_payload.get("body")
            if isinstance(body_url, str) and body_url:
                b_raw, _, _ = safe_http_get(body_url, headers=headers, timeout=10)
                b_payload = _json.loads(b_raw.decode("utf-8", errors="replace"))
                bodies = b_payload.get("data") if isinstance(b_payload, dict) else b_payload
                if isinstance(bodies, list) and bodies and isinstance(bodies[0], dict):
                    meeting_url = str(bodies[0].get("meeting") or "")
        elif isinstance(first_payload, dict) and str(first_payload.get("type", "")).endswith("/Body"):
            meeting_url = str(first_payload.get("meeting") or "")
        elif isinstance(first_payload, dict) and isinstance(first_payload.get("data"), list):
            meeting_url = target_url

        if not meeting_url:
            return {
                "connected": False,
                "endpoint": target_url,
                "meetings": [],
                "message": "Der OParl-Endpunkt stellt keine Sitzungsliste (/meeting) bereit.",
            }

        m_raw, _, _ = safe_http_get(meeting_url, headers=headers, timeout=10)
        m_payload = _json.loads(m_raw.decode("utf-8", errors="replace"))
        raw_items = m_payload.get("data") if isinstance(m_payload, dict) else m_payload
        if not isinstance(raw_items, list):
            raw_items = []

        today_iso = dt.date.today().isoformat()
        parsed_meetings: List[Dict[str, Any]] = []
        for m in raw_items:
            if not isinstance(m, dict):
                continue
            start_iso = str(m.get("start") or "")
            if len(start_iso) < 10:
                continue
            s_date = start_iso[:10]
            if s_date < today_iso:
                continue
            s_time = start_iso[11:16] if len(start_iso) >= 16 and start_iso[10] in ("T", " ") else "18:00"
            title = str(m.get("name") or "Sitzung").strip()[:160]
            loc_obj = m.get("location")
            location = str(loc_obj.get("description") or loc_obj.get("room") or "") if isinstance(loc_obj, dict) else ""
            agenda_items: List[Dict[str, Any]] = []
            for ag in (m.get("agendaItem") or [])[:50]:
                if not isinstance(ag, dict):
                    continue
                ag_title = str(ag.get("name") or "").strip()[:240]
                ag_num = str(ag.get("number") or "").strip()[:30]
                is_pub = ag.get("public")
                is_no = (is_pub is False)
                if ag_title or ag_num:
                    agenda_items.append({
                        "top": f"TOP {ag_num}".strip() if ag_num and not ag_num.lower().startswith("top") else (ag_num or "TOP"),
                        "title": ag_title,
                        "position": "Offen",
                        "speaker": "",
                        "ref": "",
                        "is_non_public": is_no,
                        "notes": "",
                        "result": "",
                    })
            parsed_meetings.append({
                "ics_uid": str(m.get("id") or "")[:120],
                "title": title,
                "committee": title,
                "session_date": s_date,
                "start_time": s_time,
                "location": location[:160],
                "agenda_items": agenda_items,
            })

        parsed_meetings.sort(key=lambda x: (x["session_date"], x["start_time"]))
        chosen = parsed_meetings[:max_meetings]
        return {
            "connected": True,
            "endpoint": target_url,
            "meetings": chosen,
            "message": f"{len(chosen)} anstehende Sitzung(en) aus dem Ratsinformationssystem (OParl) geladen.",
        }
    except Exception as exc:
        return {
            "connected": False,
            "endpoint": target_url,
            "meetings": [],
            "message": f"OParl-Sitzungen konnten nicht geladen werden: {exc}",
        }


# --- Citation & Snippet Matching ---

STOPWORDS_DE = {
    "und", "oder", "der", "die", "das", "den", "dem", "des", "ein", "eine", "einer",
    "einem", "einen", "für", "mit", "auf", "aus", "von", "bei", "nach", "über", "unter",
    "durch", "sowie", "auch", "wird", "werden", "sind", "ist", "hat", "haben", "kann",
    "können", "soll", "sollen", "stadt", "gemeinde", "antrag", "thema", "fraktion",
}


def extract_relevant_snippets(
    sources: List[Dict[str, Any]],
    topic: str,
    max_snippets_per_source: int = 2,
) -> List[Dict[str, Any]]:
    """Assign stable citation IDs (Q1, Q2, ...) and extract page-accurate passages."""
    keywords = [
        w.lower()
        for w in re.findall(r"[A-Za-zÄÖÜäöüß0-9\-]{3,}", topic or "")
        if w.lower() not in STOPWORDS_DE
    ]

    normalized_sources: List[Dict[str, Any]] = []

    for idx, src in enumerate(sources, start=1):
        qid = f"Q{idx}"
        pages = src.get("pages") or []
        raw_excerpt = (src.get("excerpt") or src.get("content") or "").strip()
        if not pages and raw_excerpt:
            cleaned, _ = anonymize_pii(raw_excerpt)
            pages = [{"page": 1, "text": cleaned}]

        best_passages: List[Tuple[int, int, str]] = []
        for p in pages:
            pno = int(p.get("page") or 1)
            ptext = str(p.get("text") or "")
            sentences = re.split(r"(?<=[.!?])\s+", ptext)
            window: List[str] = []
            for sent in sentences:
                sent = sent.strip()
                if not sent:
                    continue
                window.append(sent)
                if sum(len(s) for s in window) >= 240:
                    chunk = " ".join(window)[:460]
                    score = sum(2 for kw in keywords if kw in chunk.lower())
                    best_passages.append((score, pno, chunk))
                    window = []
            if window:
                chunk = " ".join(window)[:460]
                score = sum(2 for kw in keywords if kw in chunk.lower())
                best_passages.append((score, pno, chunk))

        best_passages.sort(key=lambda item: (item[0], -item[1]), reverse=True)
        chosen = best_passages[:max_snippets_per_source] if best_passages else [(0, 1, raw_excerpt[:460])]

        snippets = [
            {
                "page": pno,
                "quote": quote,
                "matched_keywords": score > 0,
            }
            for score, pno, quote in chosen
            if quote
        ]

        primary_page = snippets[0]["page"] if snippets else 1
        source_type = src.get("source_type") or "manual"
        page_suffix = (
            f", S. {primary_page}"
            if source_type in ("pdf", "archive_pdf") and (src.get("page_count", 1) >= 1)
            else ""
        )

        normalized_sources.append(
            {
                "id": qid,
                "source_type": source_type,
                "title": src.get("title") or f"Quelle {idx}",
                "publisher": src.get("publisher") or "Benutzerquelle",
                "url": src.get("url") or "",
                "date": src.get("date") or dt.date.today().isoformat(),
                "citation_label": f"{src.get('title') or f'Quelle {idx}'}{page_suffix}",
                "snippets": snippets,
                "primary_quote": snippets[0]["quote"] if snippets else raw_excerpt[:420],
                "primary_page": primary_page,
                "non_public_markers": src.get("non_public_markers") or [],
            }
        )

    return normalized_sources
