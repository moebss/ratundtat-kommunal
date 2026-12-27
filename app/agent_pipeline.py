"""Ideenableitung & Antrags-/Anfragen-Generator mit strikter Quellenbindung für Kommunalfraktionen."""

from __future__ import annotations
import datetime as dt
import json
import re
from typing import Any, Dict, List, Optional

import requests

from .llm_router import build_system_prompt, resolve_llm_config
from .municipal_knowledge import (
    BUNDESLAENDER,
    classify_policy_domain,
    detect_state_code,
    get_domain_measures,
    resolve_legal_framework,
)
from .ris_indexer import search_archive
from .saas_security import check_and_log_ai_usage
from .profile_context import build_framing_note, build_profile_sources, compute_insights
from .storage import get_profile
from .sources_engine import (
    anonymize_pii,
    detect_non_public_markers,
    extract_relevant_snippets,
)


LEGAL_CHECK_NOTICE = (
    "Rechtsgrundlagen prüfen: Die zitierten Paragrafen der Gemeinde-/Kreisordnung und der Fachgesetze stammen "
    "aus der Wissensbasis der App und wurden NICHT automatisch gegen den aktuellen Gesetzestext geprüft – "
    "vor Einreichung bei {url} abgleichen."
)


def _build_source_registry(
    city: str,
    state_info: Dict[str, Any],
    legal_fw: Dict[str, str],
    domain_info: Dict[str, Any],
    topic: str,
    user_sources: List[Dict[str, Any]],
    include_legal_sources: bool = True,
    profile_sources: Optional[List[Dict[str, Any]]] = None,
) -> List[Dict[str, Any]]:
    """Combine user-provided local sources with verified municipal/county law & funding sources."""
    combined_raw: List[Dict[str, Any]] = []

    for src in user_sources:
        if not isinstance(src, dict):
            continue
        title = (src.get("title") or "").strip()
        excerpt = (src.get("excerpt") or src.get("content") or "").strip()
        pages = src.get("pages") or []
        if not title and not excerpt and not pages:
            continue
        combined_raw.append(
            {
                "source_type": src.get("source_type") or "manual",
                "title": title or "Lokale Fraktionsquelle",
                "publisher": src.get("publisher") or f"Lokalquelle ({city})",
                "url": src.get("url") or "",
                "date": src.get("date") or dt.date.today().isoformat(),
                "page_count": src.get("page_count") or len(pages) or 1,
                "pages": pages,
                "excerpt": excerpt,
                "non_public_markers": src.get("non_public_markers") or [],
            }
        )

    for psrc in profile_sources or []:
        combined_raw.append(dict(psrc))

    if include_legal_sources:
        combined_raw.append(
            {
                "source_type": "law",
                "title": f"{legal_fw['law_title']} – Antrags- und Fragerecht ({legal_fw['scope']})",
                "publisher": f"Landesrecht {state_info['name']}",
                "url": legal_fw["source_url"],
                "date": dt.date.today().isoformat(),
                "page_count": 1,
                "excerpt": (
                    f"Antragsrecht: {legal_fw['motion_basis']}. "
                    f"Fragerecht/Auskunft: {legal_fw['inquiry_basis']}. "
                    f"Haushaltsgrundsatz: {legal_fw['budget_basis']}."
                ),
            }
        )
        for vsrc in domain_info.get("verified_sources", []):
            combined_raw.append(
                {
                    "source_type": "funding_law",
                    "title": vsrc["title"],
                    "publisher": vsrc["publisher"],
                    "url": vsrc["url"],
                    "date": dt.date.today().isoformat(),
                    "page_count": 1,
                    "excerpt": vsrc["excerpt"],
                }
            )

    return extract_relevant_snippets(combined_raw, topic=topic)


def _format_bibliography(sources: List[Dict[str, Any]]) -> str:
    lines = ["### Quellen- und Rechtsverzeichnis"]
    for s in sources:
        url_part = f" — {s['url']}" if s.get("url") else ""
        quote_short = (s.get("primary_quote") or "")[:200].strip()
        lines.append(
            f"- **[{s['id']}] {s['citation_label']}** ({s['publisher']}){url_part}\n"
            f"  > Belegstelle: *„{quote_short}“*"
        )
    return "\n".join(lines)


def _generate_local_grounded(
    city: str,
    state_info: Dict[str, Any],
    council_type: str,
    faction_name: str,
    topic: str,
    cleaned_context: str,
    domain_info: Dict[str, Any],
    sources: List[Dict[str, Any]],
    profile_ctx: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Deterministic, zero-hallucination synthesis engine using exact source IDs."""
    today_de = dt.date.today().strftime("%d.%m.%Y")

    user_srcs = [s for s in sources if s["source_type"] not in ("law", "funding_law", "profile")]
    profile_srcs = [s for s in sources if s["source_type"] == "profile"]
    law_srcs = [s for s in sources if s["source_type"] == "law"]
    domain_srcs = [s for s in sources if s["source_type"] == "funding_law"]

    law_id = law_srcs[0]["id"] if law_srcs else sources[0]["id"]
    funding_ids = [s["id"] for s in domain_srcs]
    local_ids = [s["id"] for s in user_srcs]

    primary_ref_ids = local_ids[:2] if local_ids else (funding_ids[:1] or [law_id])
    primary_refs_str = "".join(f"[{qid}]" for qid in primary_ref_ids)
    funding_ref_str = "".join(f"[{qid}]" for qid in funding_ids[:2]) or f"[{law_id}]"

    # Build concrete evidence block directly quoting uploaded/fetched sources
    evidence_paragraphs: List[str] = []
    for us in user_srcs[:3]:
        quote = (us.get("primary_quote") or "").strip()
        evidence_paragraphs.append(
            f"- Aus **{us['citation_label']}** [{us['id']}]: *„{quote}“*"
        )
    for ds in domain_srcs[:2]:
        evidence_paragraphs.append(
            f"- Fach- und Förderrahmen **{ds['title']}** [{ds['id']}]: {ds['primary_quote']}"
        )
    evidence_md = "\n".join(evidence_paragraphs)

    context_sentence = (
        f"Ausgangspunkt vor Ort in {city}: {cleaned_context.strip()} "
        if cleaned_context.strip()
        else f"Für {city} besteht im Themenfeld „{topic}“ konkreter kommunaler Handlungs- und Klärungsbedarf. "
    )

    if not user_srcs:
        local_source_hint = (
            f"[OFFEN: Lokale Drucksachennummer oder Haushaltsstelle aus dem Ratsinformationssystem {city} ergänzen]"
        )
    else:
        local_source_hint = (
            f"Lokale Quellengrundlage: {', '.join(s['citation_label'] + ' [' + s['id'] + ']' for s in user_srcs[:3])}."
        )

    # Concrete curated municipal measures derived from domain & topic + source citations
    curated = get_domain_measures(domain_info["id"], topic, limit=3)
    ideas: List[Dict[str, Any]] = []
    for idx, m in enumerate(curated, start=1):
        refs = list(dict.fromkeys(primary_ref_ids + funding_ids[:1] + [law_id]))
        refs_str = "".join(f"[{q}]" for q in refs)
        ideas.append(
            {
                "id": f"idea-{idx}",
                "title": m["title"],
                "instrument": m["instrument"],
                "effort_horizon": m["effort_horizon"],
                "summary": f"{m['summary']} (Bezug {city}: {refs_str})",
                "source_ids": refs,
                "open_facts": m["open_facts"],
            }
        )
    ideas.append(
        {
            "id": f"idea-{len(ideas) + 1}",
            "title": f"Bestands- und Zuständigkeitsabfrage zu „{topic}“ in {city}",
            "instrument": "Anfrage an die Verwaltung",
            "effort_horizon": "Sofort umsetzbar (nächste Sitzung, ohne Haushaltsmehrbelastung)",
            "summary": (
                f"Nutzung des kommunalen Auskunfts- und Fragerechts gemäß {state_info['inquiry_basis']} [{law_id}], "
                f"um aktuelle Fallzahlen, bestehende Verwaltungsplanungen, zuständige Baulast-/Kostenträger und bereits "
                f"abgerufene Fördermittel zum Thema „{topic}“ verbindlich abzufragen {primary_refs_str}."
            ),
            "source_ids": list(dict.fromkeys([law_id] + primary_ref_ids)),
            "open_facts": f"Aktueller Sachstand der Fachverwaltung {city} sowie etwaige Vorbeschlüsse der letzten Wahlperiode.",
        }
    )

    bib_md = _format_bibliography(sources)

    open_verifications = [
        LEGAL_CHECK_NOTICE.format(url=state_info.get("source_url", "dem Landesrecht-Portal")),
        f"Haushaltsstelle / Produktkonto im aktuellen Haushaltsplan von {city} prüfen.",
        f"Im Ratsinformationssystem von {city} gegenprüfen, ob ein inhaltsgleicher Antrag in den letzten 6–12 Monaten behandelt wurde (Sperrfrist der Geschäftsordnung beachten).",
        "Konkrete Kostenschätzung durch Kämmerei / Fachamt einholen (keine ungeprüften Schätzzahlen im Beschlusstext nennen).",
    ]
    if "Geteilte Zuständigkeit" in domain_info["competency_status"] or "Abgrenzung Pflicht" in domain_info["competency_status"]:
        open_verifications.insert(
            0,
            f"Zuständigkeitsabgrenzung vor Einreichung prüfen: {domain_info['competency_status']}",
        )

    # --- Fraktionsprofil: Anknüpfung, Strategie, rote Linien, Haushaltslage ---
    insights = profile_ctx or {}
    profile_ids = [s["id"] for s in profile_srcs]
    profile_refs_str = "".join(f"[{q}]" for q in profile_ids)
    strategy = insights.get("strategy")
    red_lines_hit = insights.get("red_lines_hit") or []
    profile_hints = insights.get("hints") or []

    profile_md = ""
    if profile_srcs:
        profile_lines = "\n".join(f"- {s['primary_quote']} [{s['id']}]" for s in profile_srcs)
        profile_md = f"\n**Programmatische Anknüpfung (Eigenangaben der Fraktion, keine Tatsachenbelege):**\n{profile_lines}\n"
    framing = insights.get("framing") or {}
    if framing.get("paragraph"):
        profile_md += (
            f"\n**Politischer Schwerpunkt ({framing.get('party_label', faction_name)} – Akzentuierung: {framing.get('active')}):**  \n"
            f"{framing['paragraph']}\n"
        )

    if profile_srcs or strategy or profile_hints:
        anchor = f"Das Anliegen knüpft an die Fraktionsposition an {profile_refs_str}. " if profile_srcs else ""
        advice = (strategy or {}).get("advice", "")
        hint_text = " ".join(f"{h}." if not h.endswith(".") else h for h in profile_hints)
        ideas.append(
            {
                "id": "idea-5",
                "title": "Abstimmung in der Fraktion & Ansprache möglicher Unterstützer",
                "instrument": (strategy or {}).get("preferred_instrument", "Fraktionsinterne Abstimmung"),
                "effort_horizon": "Vor Einreichung (Fraktionssitzung / Bündnisgespräche)",
                "summary": f"{anchor}{advice} {hint_text}".strip(),
                "source_ids": profile_ids or [law_id],
                "open_facts": (
                    f"Rote Linie berührt: {'; '.join(red_lines_hit)} – intern klären."
                    if red_lines_hit
                    else "Abstimmung mit Fraktionsvorstand; ggf. Bündnispartner ansprechen."
                ),
            }
        )

    if red_lines_hit:
        open_verifications.insert(
            0, f"Rote Linie der Fraktion berührt – vor Einreichung intern klären: {'; '.join(red_lines_hit)}"
        )
    if insights.get("haushaltssicherung"):
        open_verifications.append(
            "Kommune befindet sich laut Fraktionsprofil in der Haushaltssicherung: neue freiwillige Ausgaben sind "
            "genehmigungspflichtig – kostenneutrale Deckung oder reinen Prüfantrag bevorzugen."
        )
    if insights.get("haushaltslinie") == "Konsolidierung":
        open_verifications.append(
            "Haushaltslinie der Fraktion ist Konsolidierung: Deckungsvorschlag im Antrag ausdrücklich benennen."
        )

    # Clean internal warning prefixes out of official parliamentary motion prose (full warning stays in competency_check.explanation)
    official_competency_prose = re.sub(
        r"^\s*(?:ZUSTÄNDIGKEITSFALLE\s+BEACHTEN|WICHTIGER?\s+HINWEIS|ACHTUNG)\s*:\s*",
        "",
        domain_info.get("competency_note") or "",
        flags=re.IGNORECASE,
    ).strip()
    # Strip trailing exclamation-mark coaching sentences intended only for councillors
    official_competency_prose = official_competency_prose.replace("!", ".")

    # Document 1: Anfrage an die Verwaltung
    doc_anfrage = f"""# Anfrage an die Verwaltung ({council_type} {city})

**Absender:** {faction_name} im {council_type} {city}  
**Gremium / Ausschuss:** {council_type} / {domain_info['committee']}  
**Datum:** {today_de}  
**Rechtsgrundlage:** {state_info['inquiry_basis']} [{law_id}]  
**Betreff:** Sachstand, Zuständigkeiten und Fördermöglichkeiten zum Thema „{topic}“ in {city}

---

### Sachverhalt

{context_sentence}{local_source_hint}

Auf Grundlage der vorliegenden Quellen und Fachvorgaben {primary_refs_str} {funding_ref_str} bitten wir die Verwaltung um schriftliche Beantwortung der folgenden Fragen zur nächsten Sitzung des zuständigen Fachausschusses ({domain_info['committee']}):

### Fragen an die Verwaltung

1. **Aktueller Sachstand:** Welche Erkenntnisse, Bestandsdaten oder laufenden Planungen liegen der Verwaltung in {city} zum Thema „{topic}“ derzeit vor? {primary_refs_str}
2. **Bisherige Beschlusslage:** Welche Beschlüsse des Gremiums ({council_type}) oder der Fachausschüsse wurden hierzu in den vergangenen fünf Jahren gefasst und wie ist deren konkreter Umsetzungsstand? `[OFFEN: Frühere Drucksachennummern durch Verwaltung benennen lassen]`
3. **Zuständigkeit & Schnittstellen:** Inwieweit liegt die Umsetzung vollständig im eigenen Wirkungskreis der Kommune {city} und an welchen Stellen ist eine Abstimmung mit übergeordneten Behörden (Kreis, Landesbehörden oder Drittträgern) erforderlich? [{law_id}]
4. **Kosten & Haushaltsansatz:** Welche Mittel stehen hierfür im laufenden Haushaltsplan unter welchem Produktkonto bereit bzw. mit welchem Finanzbedarf rechnet die Verwaltung? `[OFFEN: Haushaltsstelle / Kostenschätzung durch Kämmerei]`
5. **Fördermittelabruf:** Wurden für Maßnahmen im Bereich „{topic}“ bereits Fördermittel geprüft oder beantragt – insbesondere im Rahmen einschlägiger Bundes- und Landesprogramme {funding_ref_str} – und welche Antragsfristen bestehen aktuell?

---

{bib_md}
"""

    # Document 2: Prüfantrag
    doc_pruefantrag = f"""# Prüfantrag ({council_type} {city})

**Antragsteller:** {faction_name} im {council_type} {city}  
**Beratungsfolge:** {domain_info['committee']} → {council_type}  
**Datum:** {today_de}  
**Rechtsgrundlage:** {state_info['motion_basis']} [{law_id}]  
**Betreff:** Prüfauftrag zur Umsetzung von Maßnahmen im Bereich „{topic}“ unter Nutzung von Förderprogrammen

---

### Beschlussvorschlag

Der {council_type} beauftragt die Verwaltung, bis zur übernächsten Sitzung des Fachausschusses ({domain_info['committee']}) zu prüfen und schriftlich darzustellen:

1. mit welchen konkreten, kurzfristig realisierbaren Maßnahmen das Thema **„{topic}“** in {city} wirksam adressiert werden kann (inklusive Priorisierung besonders betroffener Standorte bzw. Zielgruppen),
2. welche **Investitions- und laufenden Folgekosten** hierfür entstehen `[OFFEN: Kostenschätzung durch Fachverwaltung]`,
3. welche **Landes-, Bundes- oder EU-Förderprogramme** {funding_ref_str} zur Kofinanzierung herangezogen werden können und wie hoch der verbleibende kommunale Eigenanteil ausfällt,
4. innerhalb welches Zeitrahmens eine gestufte Umsetzung (z. B. Start über ein Pilotvorhaben) erfolgen kann.

---

### Begründung

{context_sentence}

**Quellen- und Faktenlage:**
{evidence_md}

**Kommunalrechtliche Einordnung ({state_info['name']}):**  
{official_competency_prose} [{law_id}]
{profile_md}
Durch die Ausgestaltung als **Prüfantrag** wird sichergestellt, dass vor einer haushaltswirksamen Endentscheidung ({state_info['budget_basis']} [{law_id}]) belastbare Kostenzahlen der Fachverwaltung sowie sämtliche Förderoptionen {funding_ref_str} transparent auf dem Tisch liegen.

---

{bib_md}
"""

    # Document 3: Beschlussantrag
    doc_beschlussantrag = f"""# Beschlussantrag ({council_type} {city})

**Antragsteller:** {faction_name} im {council_type} {city}  
**Beratungsfolge:** {domain_info['committee']} → Haupt- und Finanzausschuss → {council_type}  
**Datum:** {today_de}  
**Rechtsgrundlage:** {state_info['motion_basis']} [{law_id}]  
**Betreff:** Konkrete Umsetzung eines Maßnahmenpakets zu „{topic}“ in {city}

---

### Beschlussvorschlag

Der {council_type} beschließt:

1. **Umsetzungsauftrag:** Die Verwaltung wird beauftragt, für {city} ein konkretes Umsetzungskonzept zum Thema **„{topic}“** auszuarbeiten und mit einer priorisierten ersten Umsetzungsstufe an `[OFFEN: Konkrete Standorte / Einrichtungen in {city} benennen]` zu beginnen {primary_refs_str}.
2. **Fördermittelakquise:** Die Verwaltung wird beauftragt, unverzüglich entsprechende Förderanträge aus den einschlägigen Förderprogrammen zu stellen {funding_ref_str}.
3. **Finanzierungsvorbehalt / Deckung:** Die Finanzierung des kommunalen Eigenanteils in Höhe von `[OFFEN: Betrag in EUR nach Kostenschätzung der Kämmerei eintragen]` erfolgt im Rahmen der verfügbaren Mittel bei Produktkonto `[OFFEN: Haushaltsstelle eintragen]` bzw. wird für die kommenden Haushaltsplanberatungen angemeldet ({state_info['budget_basis']} [{law_id}]).
4. **Berichtspflicht:** Die Verwaltung berichtet dem Fachausschuss ({domain_info['committee']}) spätestens sechs Monate nach Beschlussfassung über den Stand der Förderanträge und der baulichen bzw. organisatorischen Umsetzung.

---

### Sachverhalt und Begründung

{context_sentence}

Die Notwendigkeit und Umsetzbarkeit ergibt sich aus den vorliegenden Unterlagen und Rechtsgrundlagen:
{evidence_md}

Zur kommunalen Zuständigkeit: {official_competency_prose}
{profile_md}
---

{bib_md}
"""

    # Document 4: Kurzrede & Pressemitteilung (natural local language, zero consulting jargon)
    first_source_title = sources[0]["citation_label"] if sources else state_info["law_short"]
    first_source_id = sources[0]["id"] if sources else law_id
    doc_oeffentlichkeit = f"""# Öffentlichkeitsarbeit & Redebeitrag ({city})

## 1. Pressemitteilung (Entwurf)

**{faction_name} bringt Initiative zu „{topic}“ in den {council_type} {city} ein**

**{city}, {today_de}.** Mit einer neuen Initiative im {council_type} will die {faction_name} konkrete Verbesserungen beim Thema „{topic}“ vor Ort erreichen. Ziel ist es, bestehende Probleme in {city} nicht weiter aufzuschieben, sondern auf Basis nachvollziehbarer Fakten und verfügbarer Förderprogramme anzugehen.

{context_sentence.strip()} Gestützt auf vorliegende Auswertungen – darunter {first_source_title} [{first_source_id}] – fordert die Fraktion die Verwaltung auf, konkrete Umsetzungsschritte, Kosten und Förderzuschüsse {funding_ref_str} transparent vorzulegen.

„Uns geht es um pragmatische Lösungen, die im Alltag der Menschen in {city} spürbar helfen und gleichzeitig verantwortungsvoll mit dem städtischen Haushalt umgehen“, erklärt die {faction_name}. „Wo Bund und Land Fördermittel bereitstellen {funding_ref_str}, sollte {city} diese Chancen konsequent nutzen.“

Das Thema soll in der kommenden Sitzung des Fachausschusses ({domain_info['committee']}) beraten werden.

---

## 2. Redeleitfaden für die Sitzung (ca. 2 Minuten Redezeit)

* **Einstieg (Problem vor Ort benennen):**  
  Sehr geehrte/r Vorsitzende/r, sehr geehrte Kolleginnen und Kollegen, wer in {city} unterwegs ist, kennt das Thema „{topic}“ aus eigener Anschauung. {cleaned_context[:220] if cleaned_context else 'Hier besteht konkreter Handlungsbedarf vor Ort.'}
* **Beleg statt Bauchgefühl:**  
  Wir stützen unseren Vorstoß bewusst auf konkrete Grundlagen: {first_source_title} [{first_source_id}] zeigt deutlich, wo die Ansatzpunkte liegen.
* **Finanzierbarkeit & Fördermittel:**  
  Uns ist die Haushaltslage von {city} bewusst ({state_info['law_short']} [{law_id}]). Genau deshalb verlangen wir keine ungedeckten Schnellschüsse, sondern die gezielte Prüfung der vorhandenen Förderprogramme {funding_ref_str} und eine ehrliche Kostendarstellung durch die Verwaltung.
* **Bitte um Zustimmung:**  
  Lassen Sie uns im {domain_info['committee']} die Fakten auf den Tisch holen und Schritt für Schritt mit den dringendsten Standorten starten. Wir bitten um Ihre Zustimmung.

---

{bib_md}
"""

    cited_ids = sorted(
        set(re.findall(r"\[(Q\d+)\]", doc_anfrage + doc_pruefantrag + doc_beschlussantrag + doc_oeffentlichkeit)),
        key=lambda x: int(x[1:]),
    )

    return {
        "engine_used": "Vorlagen-Modus (ohne externe KI, 100 % lokal)",
        "competency_check": {
            "domain_title": domain_info["title"],
            "committee": domain_info["committee"],
            "status": domain_info["competency_status"],
            "explanation": domain_info["competency_note"],
            "legal_basis_motion": state_info["motion_basis"],
            "legal_basis_inquiry": state_info["inquiry_basis"],
        },
        "ideas": ideas,
        "documents": {
            "anfrage": doc_anfrage,
            "pruefantrag": doc_pruefantrag,
            "beschlussantrag": doc_beschlussantrag,
            "oeffentlichkeit": doc_oeffentlichkeit,
        },
        "audit": {
            "total_sources": len(sources),
            "user_sources_count": len(user_srcs),
            "legal_funding_sources_count": len(law_srcs) + len(domain_srcs),
            "profile_sources_count": len(profile_srcs),
            "cited_source_ids": cited_ids,
            "open_verifications": open_verifications,
        },
        "profile_insights": insights,
    }


def _call_optional_llm(
    llm_config: Dict[str, Any],
    city: str,
    state_info: Dict[str, Any],
    council_type: str,
    faction_name: str,
    topic: str,
    cleaned_context: str,
    domain_info: Dict[str, Any],
    sources: List[Dict[str, Any]],
    profile_ctx: Optional[Dict[str, Any]] = None,
) -> Optional[Dict[str, Any]]:
    """Optional external/local LLM call with strict source ID validation and PII-cleaned inputs."""
    provider = (llm_config.get("provider") or "local").strip().lower()
    if provider == "local":
        return None

    api_key = (llm_config.get("api_key") or "").strip()
    model = (llm_config.get("model") or "").strip()
    base_url = (llm_config.get("base_url") or "").strip()

    if provider in ("openai", "gemini", "openrouter", "mistral") and not api_key:
        raise ValueError(f"Für den KI-Anbieter '{provider}' wurde kein API-Key angegeben (oder wähle 'Eingebaute Vorlagen').")

    valid_ids = {s["id"] for s in sources}
    sources_prompt_block = "\n".join(
        f"[{s['id']}] ({s['source_type']}) {s['citation_label']} ({s['publisher']}) | URL: {s.get('url') or 'lokal'} | Zitat: {s.get('primary_quote')}"
        for s in sources
    )

    pc = profile_ctx or {}
    profile_prompt = ""
    if pc.get("used") or (pc.get("framing") or {}).get("active"):
        strat = pc.get("strategy") or {}
        fr = pc.get("framing") or {}
        framing_line = (
            f"- Programmatische Akzentuierung ({fr.get('active')} · {fr.get('party_label')}): {fr.get('focus')} "
            f"(Nur für politische Begründung/Rede nutzen, niemals Tatsachen oder Quellen verfälschen!)\n"
            if fr.get("active")
            else ""
        )
        profile_prompt = (
            "\nFRAKTIONSPROFIL (Eigenangaben, KEINE Tatsachenbelege):\n"
            f"- Rolle/Strategie: {strat.get('advice') or 'keine Angabe'}\n"
            f"- Rote Linien (nicht verletzen, bei Berührung als [OFFEN: intern klären] markieren): {'; '.join(pc.get('red_lines_hit') or []) or 'keine berührt'}\n"
            f"- Haushaltslinie: {pc.get('haushaltslinie') or 'k. A.'}; Haushaltssicherung: {'ja' if pc.get('haushaltssicherung') else 'nein/unbekannt'}\n"
            f"- Hinweise: {' | '.join(pc.get('hints') or []) or 'keine'}\n"
            f"- Gewünschter Ton: {pc.get('tone') or 'sachlich'}\n"
            f"{framing_line}"
        )

    base_md_rules = build_system_prompt()
    system_prompt = (
        f"{base_md_rules}\n\n"
        "ZUSÄTZLICHE TECHNISCHE AUSGABEREGELN:\n"
        "- Quellen vom Typ (profile) sind Positionen der Fraktion und dürfen NUR als Fraktionsposition, nie als Tatsachenbeleg zitiert werden.\n"
        "- Antworte ausschließlich als valides JSON-Objekt mit den Schlüsseln: "
        "'ideas' (Liste von 4 Objekten mit id, title, instrument, effort_horizon, summary, source_ids, open_facts) und "
        "'documents' (Objekt mit Schlüsseln 'anfrage', 'pruefantrag', 'beschlussantrag', 'oeffentlichkeit' als Markdown-Strings)."
    )

    user_prompt = (
        f"Kommune: {city} ({state_info['name']})\n"
        f"Gremium: {council_type}\n"
        f"Fraktion: {faction_name}\n"
        f"Gemeindeordnung: {state_info['law_title']} | Antragsrecht: {state_info['motion_basis']} | Fragerecht: {state_info['inquiry_basis']}\n"
        f"Zuständiger Ausschuss: {domain_info['committee']}\n"
        f"Zuständigkeitshinweis: {domain_info['competency_status']} – {domain_info['competency_note']}\n"
        f"Thema: {topic}\n"
        f"Lokaler Kontext (DSGVO-bereinigt): {cleaned_context or 'Keine Zusatznotiz'}\n"
        f"{profile_prompt}\n"
        f"VERFÜGBARE QUELLEN (NUR DIESE [Q-IDs] ZITIEREN!):\n{sources_prompt_block}"
    )

    raw_json_text = ""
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
            timeout=45,
        )
        resp.raise_for_status()
        data = resp.json()
        raw_json_text = data["candidates"][0]["content"]["parts"][0]["text"]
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
            m = model or "openai/gpt-4o-mini"
            headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
        elif provider == "ollama":
            endpoint = (base_url or "http://127.0.0.1:11434/v1").rstrip("/") + "/chat/completions"
            m = model or "llama3.1"
            headers = {"Content-Type": "application/json"}
        else:
            raise ValueError(f"Unbekannter Provider: {provider}")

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
            timeout=60,
        )
        resp.raise_for_status()
        raw_json_text = resp.json()["choices"][0]["message"]["content"]

    parsed = json.loads(raw_json_text)
    bib_md = _format_bibliography(sources)

    # Validate & sanitize citations so non-existent Q-IDs can never slip through
    def _clean_citations(txt: str) -> str:
        def _repl(match: re.Match[str]) -> str:
            qid = match.group(1)
            return f"[{qid}]" if qid in valid_ids else "[OFFEN: Quelle prüfen]"

        cleaned = re.sub(r"\[(Q\d+)\]", _repl, txt or "")
        if "Quellen- und Rechtsverzeichnis" not in cleaned:
            cleaned = f"{cleaned.rstrip()}\n\n---\n\n{bib_md}\n"
        return cleaned

    docs = parsed.get("documents") or {}
    sanitized_docs = {
        k: _clean_citations(str(docs.get(k) or ""))
        for k in ("anfrage", "pruefantrag", "beschlussantrag", "oeffentlichkeit")
    }

    sanitized_ideas = []
    for idx, idea in enumerate(parsed.get("ideas") or [], start=1):
        sids = [qid for qid in (idea.get("source_ids") or []) if qid in valid_ids]
        if not sids and sources:
            sids = [sources[0]["id"]]
        sanitized_ideas.append(
            {
                "id": f"idea-{idx}",
                "title": str(idea.get("title") or f"Handlungsoption {idx}"),
                "instrument": str(idea.get("instrument") or "Prüfantrag"),
                "effort_horizon": str(idea.get("effort_horizon") or "Kurz- bis mittelfristig"),
                "summary": _clean_citations(str(idea.get("summary") or "")).split("\n\n---\n\n")[0],
                "source_ids": sids,
                "open_facts": str(idea.get("open_facts") or "Durch Fachverwaltung zu beziffern."),
            }
        )

    all_doc_text = "\n".join(sanitized_docs.values())
    cited_ids = sorted(
        {qid for qid in re.findall(r"\[(Q\d+)\]", all_doc_text) if qid in valid_ids},
        key=lambda x: int(x[1:]),
    )
    open_markers = list(dict.fromkeys(re.findall(r"\[OFFEN:[^\]]+\]", all_doc_text)))
    user_srcs = [s for s in sources if s["source_type"] not in ("law", "funding_law", "profile")]

    return {
        "engine_used": f"Live-KI ({provider.upper()} – {model or 'Standardmodell'}) mit harter Quellen-Validierung",
        "competency_check": {
            "domain_title": domain_info["title"],
            "committee": domain_info["committee"],
            "status": domain_info["competency_status"],
            "explanation": domain_info["competency_note"],
            "legal_basis_motion": state_info["motion_basis"],
            "legal_basis_inquiry": state_info["inquiry_basis"],
        },
        "ideas": sanitized_ideas,
        "documents": sanitized_docs,
        "audit": {
            "total_sources": len(sources),
            "user_sources_count": len(user_srcs),
            "legal_funding_sources_count": len([s for s in sources if s["source_type"] in ("law", "funding_law")]),
            "profile_sources_count": len([s for s in sources if s["source_type"] == "profile"]),
            "cited_source_ids": cited_ids,
            "open_verifications": (
                open_markers
                or [f"Haushaltsstelle im aktuellen Haushaltsplan von {city} vor Einreichung ergänzen."]
            )
            + [LEGAL_CHECK_NOTICE.format(url=state_info.get("source_url", "dem Landesrecht-Portal"))],
        },
        "profile_insights": pc,
    }


def generate_faction_dossier(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Full end-to-end pipeline: GDPR & NÖ check -> Jurisdiction (GO/KrO) -> FTS5 Archive -> Grounded Drafts."""
    city = (payload.get("city") or "").strip()
    if not city:
        raise ValueError("Bitte einen Ort / eine Kommune angeben.")

    topic = (payload.get("topic") or "").strip()
    if not topic:
        raise ValueError("Bitte ein Thema oder Anliegen angeben.")

    state_code = detect_state_code(city, payload.get("state_code"))
    if not state_code:
        raise ValueError(
            f"Das Bundesland für '{city}' wurde nicht automatisch erkannt. "
            "Bitte wähle das Bundesland explizit aus, damit die korrekte Gemeinde-/Kreisordnung zitiert wird."
        )

    state_info = BUNDESLAENDER[state_code]
    council_type = (payload.get("council_type") or state_info["councils"][0]).strip()
    legal_fw = resolve_legal_framework(state_code, council_type)
    # Effective state_info merged with resolved Kreisordnung/Gemeindeordnung citations
    effective_law_info = {
        **state_info,
        "law_short": legal_fw["law_short"],
        "law_title": legal_fw["law_title"],
        "motion_basis": legal_fw["motion_basis"],
        "inquiry_basis": legal_fw["inquiry_basis"],
        "budget_basis": legal_fw["budget_basis"],
        "source_url": legal_fw["source_url"],
    }

    faction_name = (payload.get("faction_name") or "Fraktion vor Ort").strip()

    raw_context = (payload.get("local_context") or "").strip()
    non_public_markers = list(detect_non_public_markers(f"{topic} {raw_context}"))

    cleaned_context, pii_stats = anonymize_pii(raw_context)
    cleaned_topic, topic_pii = anonymize_pii(topic)
    total_pii = sum(pii_stats.values()) + sum(topic_pii.values())

    user_sources = list(payload.get("sources") or [])
    for s in user_sources:
        if isinstance(s, dict):
            non_public_markers.extend(s.get("non_public_markers") or [])
            non_public_markers.extend(detect_non_public_markers(str(s.get("excerpt") or "")))
    non_public_markers = sorted(set(non_public_markers))

    # Hard block for external Cloud LLMs if non-public (NÖ) session markers are detected
    llm_config = payload.get("llm_config") or {"provider": "local"}
    provider = (llm_config.get("provider") or "local").strip().lower()
    if non_public_markers and provider not in ("local", "ollama", ""):
        raise ValueError(
            "Verschwiegenheits- & DSGVO-Schutz: In den Eingaben oder Unterlagen wurden Hinweise auf nichtöffentliche "
            f"Sitzungsvorlagen erkannt ({', '.join(non_public_markers)}). Die Übermittlung an externe Cloud-KI-Anbieter "
            f"({provider}) ist technisch gesperrt. Bitte nutzen Sie den lokalen Modus."
        )

    # Classify policy domain primarily from user's topic + local context BEFORE pulling archive hits so tangential archive snippets cannot hijack domain classification
    explicit_source_text = " ".join(
        str(s.get("title") or "") + " " + str(s.get("excerpt") or "")
        for s in user_sources
        if isinstance(s, dict)
    )
    domain_info = classify_policy_domain(cleaned_topic, f"{cleaned_context} {explicit_source_text}")

    # Auto-enrich with local SQLite FTS5 municipal & 4-level archive hits (only keep hits that match the core topic, not generic location words like 'Grundschulen' alone)
    auto_search_archive = bool(payload.get("auto_search_archive", True))
    archive_hits_added = 0
    if auto_search_archive:
        existing_titles = {str(s.get("title") or "").strip().lower() for s in user_sources if isinstance(s, dict)}
        generic_place_words = {
            "stadt", "gemeinde", "kreis", "ortsteil", "grundschule", "grundschulen", "schule", "schulen",
            "bahnhof", "rathaus", "marktplatz", "ortschaft", "mehr", "neue", "neuer", "neues", "prüfung",
        }
        topic_words = [w.lower() for w in re.findall(r"[A-Za-zÄÖÜäöüß]{4,}", cleaned_topic)]
        specific_words = [w for w in topic_words if w not in generic_place_words]
        archive_hits = search_archive(city=city, query=cleaned_topic, limit=6, include_higher_levels=True)
        for hit in archive_hits:
            h_title = hit["title"].strip().lower()
            if h_title in existing_titles:
                continue
            hay = f"{h_title} {(hit.get('excerpt') or '').lower()}"
            if specific_words and not any(sw[:6] in hay for sw in specific_words):
                continue
            user_sources.append(hit)
            existing_titles.add(h_title)
            archive_hits_added += 1
            if archive_hits_added >= 4:
                break

    include_legal = bool(payload.get("include_legal_sources", True))

    use_profile = bool(payload.get("use_profile", True))
    framing_intensity = str(payload.get("framing_intensity") or "aus").strip().lower()
    profile = get_profile() if use_profile else None
    profile_raw_sources = build_profile_sources(profile, cleaned_topic, cleaned_context)
    profile_ctx = compute_insights(profile, cleaned_topic, cleaned_context, domain_info["committee"])
    framing = build_framing_note(profile, framing_intensity) if use_profile else {"active": "", "party_label": "", "focus": "", "paragraph": ""}
    profile_ctx["framing"] = framing
    if framing.get("active"):
        profile_ctx["used"] = True

    sources = _build_source_registry(
        city=city,
        state_info=state_info,
        legal_fw=legal_fw,
        domain_info=domain_info,
        topic=cleaned_topic,
        user_sources=user_sources,
        include_legal_sources=include_legal,
        profile_sources=profile_raw_sources,
    )

    if not sources:
        raise ValueError(
            "Keine Quellen vorhanden. Bitte mindestens eine eigene Quelle hinzufügen oder die automatischen Rechts-/Förderquellen aktivieren."
        )

    effective_llm = resolve_llm_config(llm_config, tier="pro")
    faction_id = str(payload.get("_faction_id") or "local-demo")
    user_id = str(payload.get("_user_id") or "")
    if effective_llm.get("provider") not in ("local", "ollama") and non_public_hits:
        effective_llm = {"provider": "local", "api_key": "", "model": "", "base_url": "", "source": "local_no_guard"}

    if effective_llm.get("provider") not in ("local", "ollama"):
        check_and_log_ai_usage(
            faction_id=faction_id,
            task_kind="generate",
            provider=effective_llm["provider"],
            model=effective_llm.get("model", ""),
            user_id=user_id,
            enforce_limit=(effective_llm.get("source") == "central_server"),
        )
    else:
        check_and_log_ai_usage(
            faction_id=faction_id,
            task_kind="generate",
            provider="local",
            model="local-templates",
            user_id=user_id,
            enforce_limit=False,
        )

    synthesized = _call_optional_llm(
        llm_config=effective_llm,
        city=city,
        state_info=effective_law_info,
        council_type=council_type,
        faction_name=faction_name,
        topic=cleaned_topic,
        cleaned_context=cleaned_context,
        domain_info=domain_info,
        sources=sources,
        profile_ctx=profile_ctx,
    )
    if synthesized is None:
        synthesized = _generate_local_grounded(
            city=city,
            state_info=effective_law_info,
            council_type=council_type,
            faction_name=faction_name,
            topic=cleaned_topic,
            cleaned_context=cleaned_context,
            domain_info=domain_info,
            sources=sources,
            profile_ctx=profile_ctx,
        )

    return {
        "meta": {
            "city": city,
            "state_code": state_code,
            "state_name": state_info["name"],
            "legal_scope": legal_fw["scope"],
            "law_short": legal_fw["law_short"],
            "law_title": legal_fw["law_title"],
            "law_url": legal_fw["source_url"],
            "council_type": council_type,
            "faction_name": faction_name,
            "topic": cleaned_topic,
            "local_context_cleaned": cleaned_context,
            "pii_redacted_count": total_pii,
            "pii_breakdown": pii_stats,
            "non_public_markers": non_public_markers,
            "archive_hits_added": archive_hits_added,
            "profile_used": bool(profile_ctx.get("used")),
            "generated_at": dt.datetime.now().isoformat(timespec="seconds"),
        },
        "sources": sources,
        **synthesized,
    }
