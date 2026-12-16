"""Nutzerfreundliches 1-Klick-Onboarding: automatische Bibliotheks-Befüllung nach Kommune & Partei + legaler robots.txt-Crawler."""

from __future__ import annotations
import datetime as dt
import re
from typing import Any, Dict, List
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser

from bs4 import BeautifulSoup

from .federal_connectors import seed_four_level_sample_budgets, seed_profile_base_sources
from .municipal_knowledge import BUNDESLAENDER, OPARL_PRESETS, resolve_county_for_city, resolve_oparl_endpoint
from .profile_context import PARTY_PROFILES
from .ris_indexer import sync_oparl_to_archive, upsert_archive_entry
from .sources_engine import anonymize_pii, safe_http_get, validate_public_url
from .storage import get_profile, save_profile

# Offizielle kommunalpolitische Fachvereinigungen / Grundsatzportale (öffentlich, überparteilich abgedeckt)
PARTY_MUNICIPAL_RESOURCES: Dict[str, List[Dict[str, str]]] = {
    "cdu_csu": [
        {
            "title": "KPV – Kommunalpolitische Vereinigung der CDU und CSU Deutschlands",
            "url": "https://www.kpv.de/",
            "excerpt": "Kommunalpolitische Leitlinien, Arbeitshilfen für Stadt- und Gemeinderäte sowie kommunale Finanz- und Infrastrukturpositionen der Union.",
        },
    ],
    "spd": [
        {
            "title": "Bundes-SGK – Sozialdemokratische Gemeinschaft für Kommunalpolitik",
            "url": "https://www.bundes-sgk.de/",
            "excerpt": "Kommunalpolitische Positionen, Daseinsvorsorge, bezahlbares Wohnen, Bildung und Musteranträge der sozialdemokratischen Kommunalpolitik.",
        },
    ],
    "gruene": [
        {
            "title": "BGKOMM – Bundesvereinigung Grüne Kommunalpolitik",
            "url": "https://bgkomm.de/",
            "excerpt": "Arbeitshilfen, Klimaanpassung, Verkehrswende, kommunale Wärmeplanung und kommunalpolitische Beschlüsse von Bündnis 90/Die Grünen.",
        },
    ],
    "fdp": [
        {
            "title": "VLK – Vereinigung Liberaler Kommunalpolitiker",
            "url": "https://www.vlk-bund.de/",
            "excerpt": "Liberale Kommunalpolitik: Bürokratieabbau, digitale Verwaltung, solide Haushaltsführung und kommunale Wirtschaftsförderung.",
        },
    ],
    "freie_waehler": [
        {
            "title": "FREIE WÄHLER – Bundesverband Kommunalpolitik",
            "url": "https://www.freiewaehler.eu/",
            "excerpt": "Sachorientierte, unabhängige Kommunalpolitik, Stärkung von Städten und Gemeinden, Vereinen und soliden Kommunalfinanzen.",
        },
    ],
}

MUNICIPAL_DISCOVERY_KEYWORDS = (
    "ratsinfo", "ris", "haushalt", "satzung", "stadtentwicklung", "klima",
    "presse", "bekanntmachung", "buergerinfo", "oparl", "sessionnet", "allris", "sdnet",
)


def check_robots_allowed(url: str, user_agent: str = "RatsPilot-KommunalAgent") -> bool:
    """Legally check robots.txt before fetching a public webpage (SSRF-safe)."""
    safe = validate_public_url(url)
    parsed = urlparse(safe)
    robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
    rp = RobotFileParser()
    try:
        raw, _, _ = safe_http_get(
            robots_url,
            headers={"User-Agent": f"{user_agent}/1.4"},
            timeout=6,
            max_bytes=512 * 1024,
        )
        rp.parse(raw.decode("utf-8", errors="replace").splitlines())
        return rp.can_fetch(user_agent, safe)
    except Exception:
        # If robots.txt does not exist (404), standard convention allows public crawling of public pages
        return True


def categorize_municipal_links(html_text: str, base_url: str) -> Dict[str, List[Dict[str, str]]]:
    """Extract and categorize public municipal links into budgets, statutes, press/RSS, and OParl/RIS."""
    soup = BeautifulSoup(html_text or "", "html.parser")
    out: Dict[str, List[Dict[str, str]]] = {
        "budget_links": [],
        "statute_links": [],
        "press_links": [],
        "oparl_links": [],
    }
    seen = set()
    for a in soup.find_all("a", href=True):
        href = urljoin(base_url, a["href"]).split("#", 1)[0]
        if not href.startswith(("http://", "https://")) or href in seen:
            continue
        label = re.sub(r"\s+", " ", a.get_text(" ", strip=True))[:120] or href
        hay = f"{href} {label}".lower()
        entry = {"url": href, "label": label, "is_pdf": href.lower().endswith(".pdf")}
        if any(k in hay for k in ("haushaltsplan", "haushaltssatzung", "doppelhaushalt", "haushalt", "stellenplan")):
            seen.add(href)
            out["budget_links"].append(entry)
        elif any(k in hay for k in ("hauptsatzung", "geschäftsordnung", "geschaeftsordnung", "ortsrecht", "satzung")):
            seen.add(href)
            out["statute_links"].append(entry)
        elif any(k in hay for k in ("oparl", "ratsinfo", "sessionnet", "allris", "sdnet", "buergerinfo")):
            seen.add(href)
            out["oparl_links"].append(entry)
        elif any(k in hay for k in ("pressemitteilung", "presse", "bekanntmachung", "rss", "aktuelles")):
            seen.add(href)
            out["press_links"].append(entry)
    for k in out:
        out[k] = out[k][:6]
    return out


def scrape_public_municipality_site(
    city: str,
    website_url: str,
    max_pages: int = 4,
) -> Dict[str, Any]:
    """Legally crawl up to max_pages public official municipal pages (respecting robots.txt & SSRF guard)."""
    url = validate_public_url(website_url)
    if not check_robots_allowed(url):
        return {
            "scraped_count": 0,
            "discovered_links": [],
            "message": f"Abruf übersprungen: robots.txt von {urlparse(url).netloc} untersagt automatisierten Abruf.",
        }

    headers = {
        "User-Agent": "RatsPilot-KommunalAgent/1.4 (+Oeffentliche-Kommunalrecherche; robots.txt-konform)",
        "Accept": "text/html,application/xhtml+xml;q=0.9,*/*;q=0.8",
    }
    try:
        raw, ctype, final_url = safe_http_get(url, headers=headers, timeout=10, max_bytes=4 * 1024 * 1024)
    except Exception as exc:
        return {
            "scraped_count": 0,
            "discovered_links": [],
            "message": f"Stadt-Webseite nicht erreichbar: {exc}",
        }

    if "text/html" not in ctype:
        return {"scraped_count": 0, "discovered_links": [], "message": "Ziel ist keine HTML-Webseite."}

    html = raw.decode("utf-8", errors="replace")
    soup = BeautifulSoup(html, "html.parser")
    base_host = urlparse(final_url).netloc

    # Discover public links to RIS, Haushalt, Satzungen, Presse
    candidates: List[Dict[str, str]] = []
    seen = {final_url}
    for a in soup.find_all("a", href=True):
        href = urljoin(final_url, a["href"]).split("#", 1)[0]
        if href in seen or not href.startswith(("http://", "https://")):
            continue
        link_text = re.sub(r"\s+", " ", a.get_text(" ", strip=True))
        hay = f"{href} {link_text}".lower()
        if any(kw in hay for kw in MUNICIPAL_DISCOVERY_KEYWORDS):
            seen.add(href)
            candidates.append({"url": href, "label": link_text[:100] or href})
        if len(candidates) >= max_pages * 3:
            break

    today = dt.date.today().isoformat()
    scraped = 0

    def _index_html(page_url: str, page_html: str) -> bool:
        s = BeautifulSoup(page_html, "html.parser")
        for tag in s(["script", "style", "noscript", "nav", "footer", "aside"]):
            tag.decompose()
        title = (s.title.string.strip() if s.title and s.title.string else urlparse(page_url).netloc)[:160]
        text = re.sub(r"\s+", " ", s.get_text(" ", strip=True))[:8000]
        if len(text) < 80:
            return False
        cleaned, _ = anonymize_pii(text)
        return upsert_archive_entry(
            city=city,
            source_type="ris_html",
            reference="Stadt-Portal",
            paper_type="Öffentliche Kommunal-Webseite",
            title=title,
            publisher=f"{urlparse(page_url).netloc} (robots.txt-geprüft)",
            url=page_url,
            doc_date=today,
            body_text=cleaned,
            page_no=1,
            level="kommune",
            is_budget=("haushalt" in f"{title} {page_url}".lower()),
        )

    if _index_html(final_url, html):
        scraped += 1

    # Follow up to (max_pages - 1) relevant same-host or RIS links legally
    for cand in candidates:
        if scraped >= max_pages:
            break
        c_url = cand["url"]
        try:
            c_host = urlparse(c_url).netloc
            if c_host != base_host and not any(k in c_url.lower() for k in ("ris", "ratsinfo", "sessionnet", "allris", "sdnet", "oparl")):
                continue
            if not check_robots_allowed(c_url):
                continue
            c_raw, c_type, c_final = safe_http_get(c_url, headers=headers, timeout=8, max_bytes=3 * 1024 * 1024)
            if "text/html" in c_type and _index_html(c_final, c_raw.decode("utf-8", errors="replace")):
                scraped += 1
        except Exception:
            continue

    categorized = categorize_municipal_links(html, final_url)
    return {
        "scraped_count": scraped,
        "discovered_links": candidates[:8],
        "discovered_documents": categorized,
        "message": f"{scraped} öffentliche Seiten von {base_host} robots.txt-konform in die Bibliothek übernommen.",
    }


def run_auto_onboarding(
    city: str,
    state_code: str,
    party_id: str = "",
    website_url: str = "",
    include_sample_budgets: bool = True,
    try_oparl_sync: bool = False,
) -> Dict[str, Any]:
    """One-click setup: seeds state portals, newspapers, party resources, optional OParl & legal city crawl."""
    c = (city or "Kerpen").strip()
    st = (state_code or "NW").upper()
    if st not in BUNDESLAENDER:
        st = "NW"
    steps_log: List[str] = []
    total_added = 0

    # 1. State base portals & regional newspapers
    base_res = seed_profile_base_sources(city=c, state_code=st)
    total_added += base_res["seeded_count"]
    steps_log.append(f"Basisquellen & Regionalzeitungen ({st}): {base_res['seeded_count']} Einträge")

    # 2. Party / municipal association base resources (if selected)
    party_added = 0
    today = dt.date.today().isoformat()
    p_label = (PARTY_PROFILES.get(party_id) or {}).get("label", "")
    for res in PARTY_MUNICIPAL_RESOURCES.get(party_id, []):
        ok = upsert_archive_entry(
            city=c,
            source_type="base_source",
            reference=p_label or "Fraktions-Grundlage",
            paper_type="Basisquelle · Kommunalpolitik",
            title=res["title"],
            publisher=p_label or "Kommunalpolitische Grundlage",
            url=res["url"],
            doc_date=today,
            body_text=res["excerpt"],
            page_no=1,
            level="bund",
        )
        if ok:
            party_added += 1
    if party_added:
        total_added += party_added
        steps_log.append(f"Kommunalpolitik-Grundlagen ({p_label}): {party_added} Eintrag/Einträge")

    # 3. Optional 4-level sample budgets so budget navigator & radar work immediately
    if include_sample_budgets:
        b_res = seed_four_level_sample_budgets(city=c, state_code=st)
        total_added += b_res["indexed_count"]
        steps_log.append(f"4-Ebenen-Haushaltsstruktur (Beispiel): {b_res['indexed_count']} Ebenen")

    # 4. Automatic OParl endpoint & supervising county (Landkreis) resolution
    oparl_match = resolve_oparl_endpoint(c, st)
    county_match = resolve_county_for_city(c, st)
    discovered_oparl_url = str(oparl_match.get("system_url") or "")
    discovered_portal_url = str(oparl_match.get("portal_url") or "")
    discovered_county = str(county_match.get("county_name") or "")
    discovered_county_oparl = str(county_match.get("county_oparl_url") or "")
    discovered_docs: Dict[str, List[Dict[str, str]]] = {
        "budget_links": [],
        "statute_links": [],
        "press_links": [],
        "oparl_links": [],
    }

    # 5. Optional legal robots.txt-checked crawl of official municipal website (also discovers budgets, statutes, press & OParl)
    if (website_url or "").strip():
        sc = scrape_public_municipality_site(city=c, website_url=website_url.strip(), max_pages=4)
        total_added += sc.get("scraped_count", 0)
        steps_log.append(f"Stadt-Webseite: {sc.get('message')}")
        if isinstance(sc.get("discovered_documents"), dict):
            discovered_docs = sc["discovered_documents"]
        if not discovered_oparl_url:
            for lnk in (discovered_docs.get("oparl_links") or sc.get("discovered_links") or []):
                u = str(lnk.get("url") or "")
                if "oparl" in u.lower():
                    discovered_oparl_url = u
                    break

    # Persist resolved OParl, RIS portal & county directly into faction profile
    if discovered_oparl_url or discovered_portal_url or discovered_county:
        try:
            cur_prof = get_profile()
            cur_ext = dict(cur_prof.get("extended") or {})
            if discovered_oparl_url:
                cur_ext["oparl_url"] = discovered_oparl_url
            if discovered_portal_url:
                cur_ext["ris_portal_url"] = discovered_portal_url
            if discovered_county:
                cur_ext["county_name"] = discovered_county
            if discovered_county_oparl:
                cur_ext["county_oparl_url"] = discovered_county_oparl
            save_profile({**cur_prof, "city": c, "state_code": st, "extended": cur_ext})
            if discovered_oparl_url:
                steps_log.append(f"Ratsportal eurer Stadt automatisch verbunden ({c})")
            if discovered_county:
                steps_log.append(f"Zuständiger Landkreis automatisch zugeordnet: {discovered_county}")
        except Exception:
            pass
    else:
        steps_log.append(
            f"Für {c} ist kein offenes Ratsportal hinterlegt — Vorlagen und Tagesordnungen lassen sich jederzeit als PDF oder Text einlesen."
        )

    if try_oparl_sync and discovered_oparl_url:
        op = sync_oparl_to_archive(city=c, custom_oparl_url=discovered_oparl_url, max_pages=2)
        total_added += op.get("indexed_count", 0)
        steps_log.append(f"Ratsportal-Abruf: {op.get('message')}")

    return {
        "city": c,
        "state_code": st,
        "party_id": party_id,
        "total_added": total_added,
        "oparl_endpoint": discovered_oparl_url,
        "ris_portal_url": discovered_portal_url,
        "oparl_found": bool(discovered_oparl_url),
        "county_name": discovered_county,
        "county_oparl_url": discovered_county_oparl,
        "discovered_documents": discovered_docs,
        "steps": steps_log,
        "message": (
            f"Einrichtung für {c} abgeschlossen ({total_added} Einträge bereitgestellt"
            + (f"; Kreis {discovered_county} zugeordnet" if discovered_county else "")
            + ("; Ratsportal automatisch verbunden)." if discovered_oparl_url else ").")
        ),
    }
