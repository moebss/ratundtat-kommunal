"""HTML-RIS-Konnektor (SessionNet, ALLRIS, SD.NET) & DSGVO-gesicherter Bürgeranfragen-Assistent."""

from __future__ import annotations
import datetime as dt
import re
from typing import Any, Dict, List
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup

from .municipal_knowledge import (
    BUNDESLAENDER,
    classify_policy_domain,
    detect_state_code,
    resolve_legal_framework,
)
from .ris_indexer import search_archive, upsert_archive_entry
from .sources_engine import anonymize_pii, safe_http_get


REF_RE = re.compile(
    r"\b(?:DS|VO|BV|AN|AF|WP|DRS)\.?\s*[-/]?\s*\d{1,5}(?:[-/]\d{2,4})?\b|\b20\d{2}/\d{2,5}(?:-\d+)?\b",
    re.IGNORECASE,
)
DATE_DE_RE = re.compile(r"\b(\d{2}\.\d{2}\.20\d{2})\b")


def detect_ris_vendor(url: str, html_text: str) -> str:
    combined = f"{url} {html_text[:4000]}".lower()
    if "sessionnet" in combined or "vo0050" in combined or "si0050" in combined or "somacos" in combined:
        return "SessionNet (Somacos)"
    if "allris" in combined or "vo020" in combined or "cc e-gov" in combined:
        return "ALLRIS (CC e-gov)"
    if "sdnet" in combined or "sd.net" in combined or "sternberg" in combined or "rim" in combined:
        return "SD.NET (Sternberg)"
    return "Kommunales RIS (HTML)"


def parse_ris_html_entries(base_url: str, html_text: str, max_items: int = 50) -> Dict[str, Any]:
    """Extract council paper links, references, dates, and titles from SessionNet / ALLRIS / SD.NET HTML pages."""
    vendor = detect_ris_vendor(base_url, html_text)
    soup = BeautifulSoup(html_text, "html.parser")
    entries: List[Dict[str, Any]] = []
    seen_titles = set()

    # Strategy 1: Table rows (standard across SessionNet, ALLRIS, and SD.NET Vorlagenlisten)
    for tr in soup.find_all("tr"):
        row_text = re.sub(r"\s+", " ", tr.get_text(" ", strip=True))
        if len(row_text) < 18:
            continue
        links = tr.find_all("a", href=True)
        if not links:
            continue

        # Pick the most descriptive link in the row
        best_a = max(links, key=lambda a: len(a.get_text(" ", strip=True)))
        title = re.sub(r"\s+", " ", best_a.get_text(" ", strip=True))
        if len(title) < 8:
            title = row_text[:140]

        href = urljoin(base_url, best_a["href"]) if base_url else best_a["href"]
        ref_m = REF_RE.search(row_text)
        ref = ref_m.group(0).strip() if ref_m else "RIS-Vorlage"
        date_m = DATE_DE_RE.search(row_text)
        if date_m:
            dd, mm, yyyy = date_m.group(1).split(".")
            iso_date = f"{yyyy}-{mm}-{dd}"
        else:
            iso_date = dt.date.today().isoformat()

        key = f"{ref}|{title[:80]}".lower()
        if key in seen_titles:
            continue
        seen_titles.add(key)

        entries.append(
            {
                "reference": ref,
                "title": title[:180],
                "date": iso_date,
                "url": href,
                "body_text": row_text[:1200],
                "paper_type": vendor,
            }
        )
        if len(entries) >= max_items:
            break

    # Strategy 2: Fallback link scanning for modern card/list SD.NET layouts
    if not entries:
        for a in soup.find_all("a", href=True):
            txt = re.sub(r"\s+", " ", a.get_text(" ", strip=True))
            href_low = a["href"].lower()
            if len(txt) < 15:
                continue
            if any(k in href_low for k in ("vo0050", "vo020", "vorlage", "paper", "drucksache", ".pdf")):
                href = urljoin(base_url, a["href"]) if base_url else a["href"]
                ref_m = REF_RE.search(txt)
                ref = ref_m.group(0).strip() if ref_m else "RIS-Vorlage"
                key = f"{ref}|{txt[:80]}".lower()
                if key in seen_titles:
                    continue
                seen_titles.add(key)
                entries.append(
                    {
                        "reference": ref,
                        "title": txt[:180],
                        "date": dt.date.today().isoformat(),
                        "url": href,
                        "body_text": txt[:1200],
                        "paper_type": vendor,
                    }
                )
                if len(entries) >= max_items:
                    break

    return {"vendor": vendor, "entries": entries}


def sync_ris_html_to_archive(
    city: str,
    url: str = "",
    raw_html: str = "",
    max_items: int = 50,
) -> Dict[str, Any]:
    """Fetch a public SessionNet / ALLRIS / SD.NET listing URL (or parse raw HTML) and index entries into FTS5."""
    if not city.strip():
        raise ValueError("Bitte die Kommune angeben.")

    final_url = url.strip()
    if raw_html.strip():
        html_text = raw_html
    elif final_url:
        headers = {
            "User-Agent": "RatsPilot-KommunalAgent/1.2 (+Kommunaler-RIS-Adapter)",
            "Accept": "text/html,application/xhtml+xml;q=0.9,*/*;q=0.8",
        }
        raw_bytes, _, final_url = safe_http_get(final_url, headers=headers, timeout=12)
        html_text = raw_bytes.decode("utf-8", errors="replace")
    else:
        raise ValueError("Bitte eine öffentliche RIS-Übersichts-URL (SessionNet, ALLRIS oder SD.NET) angeben.")

    parsed = parse_ris_html_entries(final_url, html_text, max_items=max_items)
    vendor = parsed["vendor"]
    entries = parsed["entries"]
    host = urlparse(final_url).netloc if final_url else city

    indexed = 0
    for item in entries:
        ok = upsert_archive_entry(
            city=city,
            source_type="ris_html",
            reference=item["reference"],
            paper_type=vendor,
            title=item["title"],
            publisher=f"{vendor} ({host})",
            url=item["url"],
            doc_date=item["date"],
            body_text=item["body_text"],
            page_no=1,
        )
        if ok:
            indexed += 1

    return {
        "vendor": vendor,
        "indexed_count": indexed,
        "endpoint": final_url,
        "entries_preview": entries[:6],
        "message": (
            f"{indexed} Vorlagen aus {vendor} dauerhaft im FTS5-Archiv für {city} indiziert."
            if indexed
            else f"Seite geladen ({vendor}), aber keine typischen Vorlagen-Tabellenzeilen erkannt. Alternativ Einzel-Vorlagenlink oder PDF nutzen."
        ),
    }


def extract_inquiry_subject(cleaned_inquiry: str, fallback_title: str = "Bürgeranliegen vor Ort") -> str:
    """Extract a concise, readable council motion subject from a free-text citizen inquiry."""
    txt = (cleaned_inquiry or "").strip()
    if not txt:
        return fallback_title

    # 1. Explicit Betreff / Thema line wins immediately
    m_subj = re.search(r"(?im)^\s*(?:betreff|thema|anliegen)\s*:\s*(.+)$", txt)
    if m_subj:
        cand = re.sub(r"\[[A-ZÄÖÜ\- ]+GESCHWÄRZT\]", "", m_subj.group(1)).strip(" -–—,:;.")
        if len(cand) >= 6:
            return cand[:85].rsplit(" ", 1)[0] if len(cand) > 85 else cand

    # 2. Strip sign-offs and greeting lines
    txt = re.split(
        r"(?im)^\s*(?:mit\s+freundlichen\s+grüßen|freundliche\s+grüße|viele\s+grüße|beste\s+grüße|hochachtungsvoll|mfg)\b",
        txt,
    )[0]
    lines = []
    for raw_line in txt.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if re.match(r"(?i)^(?:sehr\s+geehrte|guten\s+tag|hallo\b|liebe[rs]?\b|moin\b)", line):
            # If greeting has content after comma on the same line, only drop greeting prefix
            after = re.sub(r"(?i)^(?:sehr\s+geehrte[^,\n]*|guten\s+tag[^,\n]*|hallo[^,\n]*|liebe[rs]?[^,\n]*),\s*", "", line)
            if after and after != line and len(after) > 15:
                lines.append(after)
            continue
        lines.append(line)

    body = " ".join(lines)
    # Remove redaction placeholders & empty parens left behind
    body = re.sub(r"\[[A-ZÄÖÜ\- ]+GESCHWÄRZT\]", "", body)
    body = re.sub(r"\(\s*[,;/\- ]*\s*\)", "", body)
    body = re.sub(r"\s{2,}", " ", body).strip()

    # 3. Strip reporter/intro clauses ("Frau X aus der Y-Straße meldet, dass ...", "Ich möchte melden, dass ...")
    body = re.sub(
        r"(?i)^(?:frau|herr|familie|ein[e]?\s+bürger(?:in)?|anwohner(?:in)?)\b[^.!\n]{0,140}?\b"
        r"(?:meldet|berichtet|schreibt|beschwert\s+sich|weist\s+darauf\s+hin|bittet\s+darum|teilt\s+mit|fragt)\s*,\s*(?:dass\s+)?",
        "",
        body,
    )
    body = re.sub(
        r"(?i)^(?:ich\s+(?:möchte|will|würde\s+gerne)\s+(?:melden|darauf\s+hinweisen|berichten|anregen|bitten)|"
        r"hiermit\s+(?:melde|berichte)\s+ich|mir\s+ist\s+aufgefallen|wir\s+möchten\s+melden)\s*,?\s*(?:dass\s+)?",
        "",
        body,
    )

    # Take first substantive sentence (skip pure personal-intro / contact-details sentences)
    sentences = [s.strip() for s in re.split(r"[.!?]+", body) if len(s.strip()) >= 6]
    first_sentence = ""
    for cand in sentences:
        if re.search(r"(?i)\b(?:mein\s+name\s+ist|ich\s+heiße|meine\s+anschrift|rückruf\s+unter|tel\.|mobil\s*:)\b", cand):
            continue
        first_sentence = cand
        break
    if not first_sentence and sentences:
        first_sentence = sentences[0]
    if len(first_sentence) > 65 and " und " in first_sentence:
        part0 = first_sentence.split(" und ", 1)[0].strip()
        if len(part0) >= 22:
            first_sentence = part0

    # Clean subordinate clause trailing auxiliaries ("... defekt ist" -> "... defekt")
    first_sentence = re.sub(r"\s+\b(?:ist|sind|war|waren|wird|werden)\s*$", "", first_sentence, flags=re.IGNORECASE)
    first_sentence = first_sentence.strip(" -–—,:;.")
    if len(first_sentence) < 6:
        return fallback_title

    first_sentence = first_sentence[0].upper() + first_sentence[1:]
    if len(first_sentence) > 85:
        cut = first_sentence[:85].rsplit(" ", 1)[0].rstrip(" ,;:-")
        return cut or first_sentence[:85]
    return first_sentence


def draft_citizen_reply(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Scrub GDPR PII from a citizen email, match against local FTS5 archive, and draft a factual reply."""
    city = (payload.get("city") or "").strip()
    if not city:
        raise ValueError("Bitte die Kommune / den Landkreis angeben.")

    raw_inquiry = (payload.get("inquiry_text") or "").strip()
    if not raw_inquiry:
        raise ValueError("Bitte die Bürgeranfrage einfügen.")

    state_code = detect_state_code(city, payload.get("state_code"))
    if not state_code:
        raise ValueError(f"Bundesland für '{city}' bitte explizit auswählen.")

    state_info = BUNDESLAENDER[state_code]
    council_type = (payload.get("council_type") or state_info["councils"][0]).strip()
    faction_name = (payload.get("faction_name") or "Fraktion vor Ort").strip()
    legal_fw = resolve_legal_framework(state_code, council_type)

    cleaned_inquiry, pii_counts = anonymize_pii(raw_inquiry)
    total_pii = sum(pii_counts.values())

    domain_info = classify_policy_domain(cleaned_inquiry)
    suggested_subject = extract_inquiry_subject(cleaned_inquiry, domain_info["title"])
    archive_hits = search_archive(city=city, query=cleaned_inquiry, limit=4)

    today_de = dt.date.today().strftime("%d.%m.%Y")
    sources_list: List[Dict[str, Any]] = []
    for idx, hit in enumerate(archive_hits, start=1):
        sources_list.append(
            {
                "id": f"Q{idx}",
                "title": hit["title"],
                "publisher": hit["publisher"],
                "date": hit["date"],
                "url": hit.get("url") or "",
                "quote": hit.get("excerpt") or "",
            }
        )

    internal_hints: List[str] = []
    if sources_list:
        archive_block = "\n".join(
            f"- **{s['title']}** ({s['date']}) [{s['id']}]: {s['quote'][:240]}"
            for s in sources_list[:3]
        )
        status_paragraph = (
            f"Zu Ihrem Anliegen gibt es im {council_type} {city} bzw. in den vorliegenden Ratsunterlagen bereits "
            f"konkrete Anknüpfungspunkte:\n\n{archive_block}\n\n"
            f"Wir nehmen Ihren Hinweis gerne mit in die nächste Beratung des zuständigen Fachausschusses "
            f"({domain_info['committee']}) und haken bei der Verwaltung zum aktuellen Umsetzungsstand nach."
        )
    else:
        internal_hints.append(
            f"Noch kein Beschluss im Archiv hinterlegt — Sachstand per Anfrage ({legal_fw['inquiry_basis']}) bei der Verwaltung klären."
        )
        status_paragraph = (
            f"Wir haben Ihr Anliegen mit unseren vorliegenden Ratsunterlagen für {city} abgeglichen. "
            f"Zu diesem konkreten Punkt liegt uns aktuell noch kein abschließender Sachstandsbericht der Verwaltung vor. "
            f"Gerne nehmen wir Ihren Hinweis daher in unsere nächste Fraktionssitzung auf, um den Sachstand für den zuständigen "
            f"Fachausschuss ({domain_info['committee']}) bei der Verwaltung anzufragen."
        )

    competency_paragraph = ""
    if domain_info.get("competency_note"):
        internal_hints.append(domain_info["competency_note"])

    if "Geteilte Zuständigkeit" in domain_info["competency_status"]:
        competency_paragraph = (
            "\nJe nachdem, ob es sich vor Ort um eine Gemeindestraße oder eine übergeordnete Straße (Kreis-, Landes- oder Bundesstraße) handelt, "
            "liegt die Zuständigkeit bei der Stadtverwaltung, der Straßenverkehrsbehörde oder dem jeweiligen Straßenbaulastträger. "
            "Soweit eine übergeordnete Stelle zuständig ist, geben wir Ihren Hinweis gerne an diese weiter.\n"
        )
    elif "Abgrenzung Pflicht" in domain_info["competency_status"]:
        competency_paragraph = (
            f"\nBitte beachten Sie, dass einzelne Teilbereiche gesetzlich in der Zuständigkeit übergeordneter Behörden (z. B. Kreis oder Land) liegen. "
            f"Wir prüfen gerne, was wir vor Ort im {council_type} direkt anstoßen können, und weisen bei Bedarf die zuständigen Stellen auf die Situation hin.\n"
        )

    reply_markdown = f"""# Antwortentwurf auf Bürgeranfrage ({city})

**Absender:** {faction_name} im {council_type} {city}  
**Datum:** {today_de}  
**Themenfeld:** {domain_info['title']}  
**Zuständiger Ausschuss:** {domain_info['committee']}

---

Sehr geehrte Damen und Herren,

vielen Dank für Ihre Nachricht und Ihren konkreten Hinweis aus {city}. Rückmeldungen aus der Bürgerschaft helfen uns sehr, Probleme vor Ort frühzeitig in die Beratungen im {council_type} einzubringen.

{status_paragraph}
{competency_paragraph}
Sobald uns eine verbindliche Rückmeldung der Verwaltung bzw. neue Beratungsergebnisse aus dem {domain_info['committee']} vorliegen, informieren wir Sie gerne erneut.

Mit freundlichen Grüßen  
**{faction_name}**  
im {council_type} {city}
"""

    return {
        "meta": {
            "city": city,
            "state_code": state_code,
            "state_name": state_info["name"],
            "council_type": council_type,
            "faction_name": faction_name,
            "law_short": legal_fw["law_short"],
            "domain_title": domain_info["title"],
            "committee": domain_info["committee"],
            "competency_status": domain_info["competency_status"],
            "internal_hint": " ".join(internal_hints).strip(),
            "suggested_subject": suggested_subject,
            "pii_redacted_count": total_pii,
            "pii_breakdown": pii_counts,
        },
        "cleaned_inquiry": cleaned_inquiry,
        "archive_sources": sources_list,
        "reply_markdown": reply_markdown,
    }
