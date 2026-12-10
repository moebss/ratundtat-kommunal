"""Haushalts-Navigator ('Wo steckt welches Geld?') & Sachstands-Nachhak-Generator für das Beschluss-Controlling."""

from __future__ import annotations
import datetime as dt
import re
from typing import Any, Dict, List

from .municipal_knowledge import BUNDESLAENDER, detect_state_code, resolve_legal_framework
from .ris_indexer import search_archive
from .sources_engine import extract_pdf_base64

MONEY_RE = re.compile(
    r"\b\d{1,3}(?:\.\d{3})*(?:,\d{1,2})?\s*(?:€|EUR|Euro|TEUR|T€|Mio\.?\s*€|Mio\.?\s*EUR)\b",
    re.IGNORECASE,
)
ACCOUNT_RE = re.compile(
    r"\b(?:Produktkonto|Produktbereich|Produkt|Haushaltsstelle|Kostenstelle|Investitionsnummer)\s*[:\-]?\s*([A-Za-z0-9.\-/]{2,24})|\b(\d{2}\.\d{2}(?:\.\d{2})?)\b",
    re.IGNORECASE,
)


def _extract_accounts(text: str) -> List[str]:
    found: List[str] = []
    for m in ACCOUNT_RE.finditer(text or ""):
        val = (m.group(1) or m.group(2) or "").strip()
        # Avoid matching German dates like 15.01.2026 (we only want product codes)
        if val and not re.match(r"^(?:0[1-9]|[12]\d|3[01])\.(?:0[1-9]|1[0-2])$", val):
            if val not in found:
                found.append(val)
    return found[:6]


def search_budget_navigator(
    city: str,
    query: str,
    pdf_base64: str = "",
    filename: str = "",
) -> Dict[str, Any]:
    """Search either a directly uploaded budget PDF OR the local FTS5 archive for product accounts & EUR amounts."""
    q = (query or "").strip()
    if not q:
        raise ValueError("Bitte ein Suchstichwort für den Haushalts-Navigator angeben (z. B. Spielplätze, Stadtgrün, Radweg, Grundschule).")

    terms = [t.lower() for t in re.findall(r"[A-Za-zÄÖÜäöüß0-9\-]{3,}", q)]
    hits: List[Dict[str, Any]] = []

    if pdf_base64.strip():
        pdf_data = extract_pdf_base64(filename or "Haushaltsplan.pdf", pdf_base64)
        for p in pdf_data.get("pages") or []:
            pno = int(p.get("page") or 1)
            text = str(p.get("text") or "")
            low = text.lower()
            score = sum(1 for t in terms if t in low)
            if score == 0:
                continue
            amounts = MONEY_RE.findall(text)[:6]
            accounts = _extract_accounts(text)
            # Extract best matching excerpt around first hit
            first_pos = min((low.find(t) for t in terms if t in low), default=0)
            start = max(0, first_pos - 120)
            excerpt = text[start : start + 420].strip()
            hits.append(
                {
                    "source_type": "pdf",
                    "title": f"{pdf_data['title']}, S. {pno}",
                    "publisher": f"Haushaltsplan ({city})",
                    "page": pno,
                    "accounts": accounts,
                    "amounts": amounts,
                    "excerpt": excerpt,
                    "date": pdf_data["date"],
                    "score": score + (1 if amounts else 0) + (1 if accounts else 0),
                }
            )
        hits.sort(key=lambda h: h["score"], reverse=True)
        hits = hits[:12]
        mode_label = f"Direkt-Scan Haushalts-PDF ({pdf_data['page_count']} Seiten)"
    else:
        archive_hits = search_archive(city=city, query=q, limit=12)
        for item in archive_hits:
            text = " ".join(str(p.get("text") or "") for p in (item.get("pages") or [])) or str(item.get("excerpt") or "")
            amounts = MONEY_RE.findall(text)[:6]
            accounts = _extract_accounts(f"{item.get('reference', '')} {item.get('title', '')} {text}")
            pno = int((item.get("pages") or [{}])[0].get("page") or 1)
            hits.append(
                {
                    "source_type": item.get("source_type") or "archive_pdf",
                    "title": item.get("title") or "Archiv-Eintrag",
                    "publisher": item.get("publisher") or f"Archiv ({city})",
                    "page": pno,
                    "accounts": accounts,
                    "amounts": amounts,
                    "excerpt": text[:420].strip(),
                    "date": item.get("date") or "",
                    "url": item.get("url") or "",
                }
            )
        mode_label = f"Suche im lokalen FTS5-Rats- & Haushaltsarchiv ({city})"

    return {
        "city": city,
        "query": q,
        "mode": mode_label,
        "count": len(hits),
        "hits": hits,
    }


def build_followup_inquiry(motion: Dict[str, Any], profile: Dict[str, Any]) -> Dict[str, Any]:
    """Generate a formal follow-up inquiry ('Sachstandsanfrage') for a tracked motion."""
    city = motion.get("city") or profile.get("city") or "Kommune"
    state_code = detect_state_code(city, profile.get("state_code")) or "NW"
    state_info = BUNDESLAENDER[state_code]
    council_type = motion.get("council_type") or profile.get("council_type") or state_info["councils"][0]
    faction_name = profile.get("faction_name") or "Fraktion vor Ort"
    legal_fw = resolve_legal_framework(state_code, council_type)
    today_de = dt.date.today().strftime("%d.%m.%Y")

    ref_str = motion.get("reference") or "[OFFEN: Drucksachennummer eintragen]"
    session_str = motion.get("session_date") or "[OFFEN: Beschlussdatum eintragen]"
    committee = motion.get("committee") or "zuständiger Fachausschuss"

    md = f"""# Sachstandsanfrage / Wiedervorlage ({council_type} {city})

**Absender:** {faction_name} im {council_type} {city}  
**Gremium / Ausschuss:** {council_type} / {committee}  
**Datum:** {today_de}  
**Rechtsgrundlage:** {legal_fw['inquiry_basis']}  
**Bezug:** {motion.get('motion_type', 'Antrag')} „{motion.get('title')}“ (Drucksache: {ref_str}, Sitzung: {session_str})  
**Betreff:** Aktueller Umsetzungsstand zu „{motion.get('title')}“

---

### Sachverhalt

Der oben genannte Vorgang ({motion.get('motion_type')}, Status laut Fraktions-Controlling: **{motion.get('status')}**, Wiedervorlage: {motion.get('followup_date') or 'fällig'}) wurde im Gremium beraten bzw. beschlossen. {motion.get('notes') or ''}

Gemäß {legal_fw['inquiry_basis']} bitten wir die Verwaltung um schriftliche Beantwortung der folgenden Fragen zur kommenden Sitzung ({committee}):

### Fragen zum Umsetzungsstand

1. **Aktueller Stand:** Welche konkreten Umsetzungsschritte sind seit der Beratung am {session_str} erfolgt?
2. **Offene Punkte & Verzögerungen:** Welche Teilaufträge sind bislang noch nicht umgesetzt und welche konkreten Gründe (Personal, Vergabe, Genehmigungen, Dritte) liegen hierfür vor?
3. **Mittelabfluss & Fördermittel:** Welche Haushaltsmittel wurden bisher verausgabt und wurden ggf. vorgesehene Fördermittel bereits beantragt bzw. bewilligt?
4. **Verbindlicher Abschluss:** Bis zu welchem konkreten Datum rechnet die Verwaltung mit dem Abschluss der Maßnahme bzw. der Vorlage des ausstehenden Berichts?
"""
    return {
        "meta": {
            "city": city,
            "state_code": state_code,
            "council_type": council_type,
            "faction_name": faction_name,
            "law_short": legal_fw["law_short"],
        },
        "markdown": md,
    }
