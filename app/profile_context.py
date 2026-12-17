"""Erweitertes Fraktionsprofil: Bereinigung, Themen-Matching, Strategiehinweise, rote Linien.

Profilangaben sind Eigenangaben der Fraktion (Positionen), keine belegten Tatsachen.
Sie werden daher als Quellentyp "profile" geführt und im Text als "Eigenangabe" gekennzeichnet.
"""

from __future__ import annotations
import datetime as dt
import re
from typing import Any, Dict, List, Optional, Tuple

from .sources_engine import STOPWORDS_DE, anonymize_pii

EXT_TEXT_KEYS = (
    "leitbild",
    "programm_kernforderungen",
    "rote_linien",
    "ausschuesse",
    "ortsteile_zielgruppen",
    "erfolge_projekte",
    "netzwerk_partner",
    "ton_stil",
    "oparl_url",
    "ris_portal_url",
    "county_name",
    "county_oparl_url",
)
ROLLEN = ("", "Mehrheit / Koalition", "Opposition", "Wechselnde Mehrheiten")
HAUSHALTSLINIEN = ("", "Konsolidierung", "Ausgewogen", "Investitionsorientiert")
FRAMING_LEVELS = ("aus", "dezent", "deutlich")
PRIO_LABEL = {1: "hoch", 2: "mittel", 3: "niedrig"}
MAX_TEXT = 6000

# Neutrale, sachliche kommunalpolitische Schwerpunkte je Partei / Wählergruppe
PARTY_PROFILES: Dict[str, Dict[str, str]] = {
    "": {
        "id": "",
        "label": "Überparteilich / Neutral (kein Partei-Fokus)",
        "focus": "",
        "dezent": "",
        "deutlich": "",
    },
    "cdu_csu": {
        "id": "cdu_csu",
        "label": "CDU / CSU",
        "focus": "Solide Haushaltsführung, Stärkung lokaler Wirtschaft und Mittelstand, Sicherheit & Ordnung, funktionierende Infrastruktur und verlässliche Familienpolitik.",
        "dezent": "Dabei legen wir Wert auf eine wirtschaftlich tragfähige Umsetzung, Verlässlichkeit für Familien sowie die Schonung des kommunalen Haushalts.",
        "deutlich": "Für uns stehen pragmatische Lösungen ohne unnötige Bürokratie im Mittelpunkt: Maßnahmen müssen haushaltspolitisch verantwortbar sein, die örtliche Wirtschaft und Infrastruktur stärken und im Alltag spürbar Ordnung und Verlässlichkeit schaffen.",
    },
    "spd": {
        "id": "spd",
        "label": "SPD",
        "focus": "Soziale Gerechtigkeit, bezahlbarer Wohnraum, starke öffentliche Daseinsvorsorge, gute Bildung und Betreuungsangebote sowie gesellschaftlicher Zusammenhalt.",
        "dezent": "Besonderes Augenmerk legen wir darauf, dass die Maßnahme sozial ausgewogen gestaltet wird und allen Bürgerinnen und Bürgern unabhängig vom Einkommen zugutekommt.",
        "deutlich": "Unser Maßstab ist eine starke öffentliche Daseinsvorsorge und soziale Gerechtigkeit vor Ort: Kommunale Investitionen müssen gezielt dort ankommen, wo Familien, Beschäftigte und Menschen mit kleinerem Einkommen konkret entlastet werden.",
    },
    "gruene": {
        "id": "gruene",
        "label": "Bündnis 90 / Die Grünen",
        "focus": "Konsequenter Klimaschutz und Klimaanpassung, nachhaltige Mobilität (ÖPNV, Rad- und Fußverkehr), Naturschutz, soziale Teilhabe und offene Bürgerbeteiligung.",
        "dezent": "Gleichzeitig soll die Umsetzung konsequent klimafreundlich, ressourcenschonend und mit frühzeitiger Einbindung der Bürgerschaft erfolgen.",
        "deutlich": "Kommunale Entscheidungen müssen heute konsequent auf Klimaanpassung, nachhaltige Mobilität und den Schutz unserer natürlichen Lebensgrundlagen ausgerichtet sein — nur so bleiben Lebensqualität und Zukunftsfähigkeit der Kommune langfristig gesichert.",
    },
    "fdp": {
        "id": "fdp",
        "label": "FDP",
        "focus": "Bürokratieabbau, digitale und schnelle Verwaltung, Haushaltsdisziplin ohne Steuererhöhungen, Technologieoffenheit sowie beste Rahmenbedingungen für Unternehmen und Eigeninitiative.",
        "dezent": "Wichtig ist uns eine schlanke, unbürokratische und technologieoffene Umsetzung ohne zusätzliche Abgabenbelastung für Bürgerinnen, Bürger und Betriebe.",
        "deutlich": "Die Kommune muss schneller, digitaler und effizienter werden statt neue Bürokratie aufzubauen: Wir setzen auf technologieoffene, wirtschaftlich tragfähige Lösungen, strikte Haushaltsdisziplin und eine spürbare Entlastung von Bürgerinnen, Bürgern und Mittelstand.",
    },
    "freie_waehler": {
        "id": "freie_waehler",
        "label": "Freie Wähler / Unabhängige Wählergemeinschaft (UWG)",
        "focus": "Sachorientierte Ortspolitik unabhängig von Bundes- oder Landesparteien, solide Kommunalfinanzen, Stärkung von Ehrenamt und Vereinen sowie pragmatische Lösungen direkt vor Ort.",
        "dezent": "Uns geht es um eine sachorientierte, überparteiliche Lösung mit gesundem Menschenverstand, die zu den konkreten Gegebenheiten vor Ort passt.",
        "deutlich": "Kommunalpolitik braucht Pragmatismus statt Parteipolitik: Wir setzen auf nachvollziehbare, bodenständige Lösungen, solide Finanzen und eine enge Einbindung der Vereine, Betriebe und Bürgerinnen und Bürger vor Ort.",
    },
    "eigene_liste": {
        "id": "eigene_liste",
        "label": "Eigene lokale Liste / Bürgerinitiative",
        "focus": "Ausrichtung ausschließlich am im Profil hinterlegten eigenen Leitbild und den lokalen Schwerpunkten.",
        "dezent": "Die Begründung orientiert sich gezielt an den im Fraktionsprofil hinterlegten lokalen Schwerpunkten.",
        "deutlich": "Die Argumentation betont klar die im eigenen Fraktionsprofil formulierten lokalen Schwerpunkte und Werte.",
    },
}

GENERIC_WORDS = {
    "dass", "diese", "dieser", "dieses", "wurde", "werden", "bereits", "damit", "sowie",
    "mehr", "wird", "sollen", "sollte", "unsere", "unser", "ihre", "ihrer", "haben",
    "auch", "noch", "oder", "gegen", "eine", "einer", "einen", "keine", "kein",
}
_WORD_RE = re.compile(r"[A-Za-zÄÖÜäöüß]{4,}")


def _s(value: Any, limit: int = MAX_TEXT) -> str:
    return str(value or "").strip()[:limit]


def _int(value: Any, lo: int, hi: int) -> int:
    try:
        n = int(float(str(value).strip()))
    except (TypeError, ValueError):
        return 0
    return max(lo, min(n, hi))


def sanitize_extended(data: Any) -> Dict[str, Any]:
    """Return a clean, size-limited extended profile dict (unknown keys are dropped)."""
    data = data if isinstance(data, dict) else {}
    out: Dict[str, Any] = {k: _s(data.get(k)) for k in EXT_TEXT_KEYS}

    rolle = _s(data.get("rolle"), 60)
    out["rolle"] = rolle if rolle in ROLLEN else ""
    linie = _s(data.get("haushaltslinie"), 60)
    out["haushaltslinie"] = linie if linie in HAUSHALTSLINIEN else ""
    partei = _s(data.get("partei"), 40)
    out["partei"] = partei if partei in PARTY_PROFILES else ""
    out["sitze_fraktion"] = _int(data.get("sitze_fraktion"), 0, 500)
    out["sitze_gesamt"] = _int(data.get("sitze_gesamt"), 0, 500)
    out["einwohner"] = _int(data.get("einwohner"), 0, 10_000_000)
    out["haushaltssicherung"] = bool(data.get("haushaltssicherung"))

    schwerpunkte: List[Dict[str, Any]] = []
    for item in (data.get("schwerpunkte") or [])[:30]:
        if not isinstance(item, dict):
            continue
        topic = _s(item.get("topic"), 120)
        if not topic:
            continue
        schwerpunkte.append(
            {
                "topic": topic,
                "position": _s(item.get("position"), 600),
                "prioritaet": _int(item.get("prioritaet"), 1, 3) or 2,
            }
        )
    out["schwerpunkte"] = schwerpunkte
    quicklinks: List[Dict[str, str]] = []
    for ql in (data.get("quicklinks") or [])[:15]:
        if isinstance(ql, dict):
            lbl = _s(ql.get("label"), 80)
            url = _s(ql.get("url"), 400)
            if lbl and url.startswith(("http://", "https://")):
                quicklinks.append({"label": lbl, "url": url})
    out["quicklinks"] = quicklinks
    return out


def stems(text: str) -> set:
    """Crude German word stems (first 5 letters) for robust keyword overlap."""
    result = set()
    for w in _WORD_RE.findall(text or ""):
        wl = w.lower()
        if wl in STOPWORDS_DE or wl in GENERIC_WORDS:
            continue
        result.add(wl[:5])
    return result


def _lines(text: str) -> List[str]:
    return [ln.strip(" -•\t") for ln in (text or "").splitlines() if ln.strip(" -•\t")]


def _sentences(text: str) -> List[str]:
    parts = re.split(r"(?<=[.!?])\s+|\n+", text or "")
    return [p.strip(" -•\t") for p in parts if len(p.strip()) >= 12]


def _best_sentences(text: str, topic_stems: set, limit: int = 2) -> List[str]:
    scored: List[Tuple[int, str]] = []
    for sent in _sentences(text):
        overlap = len(stems(sent) & topic_stems)
        if overlap:
            scored.append((overlap, sent))
    scored.sort(key=lambda x: -x[0])
    return [s[:420] for _, s in scored[:limit]]


def _ext(profile: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    return (profile or {}).get("extended") or {}


def match_schwerpunkte(ext: Dict[str, Any], topic_stems: set) -> List[Dict[str, Any]]:
    hits: List[Tuple[int, int, Dict[str, Any]]] = []
    for item in ext.get("schwerpunkte") or []:
        t_stems = stems(item["topic"])
        overlap = len(t_stems & topic_stems)
        if not overlap:
            overlap = 1 if len(stems(item.get("position", "")) & topic_stems) >= 2 else 0
        if overlap:
            hits.append((item.get("prioritaet", 2), -overlap, item))
    hits.sort(key=lambda x: (x[0], x[1]))
    return [h[2] for h in hits]


_GENERIC_MOD_STEMS = {
    "erhöh", "erhoh", "senku", "senke", "abbau", "ausba",
    "absch", "einfü", "einfu", "kürzu", "kurzu", "mehrk", "wenig", "keine",
}


def match_red_lines(ext: Dict[str, Any], topic_stems: set) -> List[str]:
    hit: List[str] = []
    for line in _lines(ext.get("rote_linien", "")):
        ls = stems(line)
        if not ls:
            continue
        ls_core = ls - _GENERIC_MOD_STEMS
        if ls_core and not (topic_stems & ls_core):
            continue
        need = 2 if len(ls) >= 3 else 1
        if len(ls & topic_stems) >= need:
            hit.append(line)
    return hit


def compute_strategy(ext: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    rolle = ext.get("rolle") or ""
    own = int(ext.get("sitze_fraktion") or 0)
    total = int(ext.get("sitze_gesamt") or 0)
    if not rolle and not (own and total):
        return None

    majority = total // 2 + 1 if total else 0
    gap = max(0, majority - own) if (own and total) else None
    share = round(100 * own / total, 1) if (own and total) else None

    if rolle == "Opposition":
        instrument = "Anfrage / Prüfantrag"
        advice = (
            "Als Opposition sind Anfrage und Prüfantrag die realistischsten Instrumente; "
            "ein Beschlussantrag braucht Bündnispartner"
        )
        if gap:
            advice += f" (für eine Mehrheit fehlen {gap} Stimme(n))"
        advice += "."
    elif rolle == "Mehrheit / Koalition":
        instrument = "Beschlussantrag (vorher mit Koalitionspartnern abstimmen)"
        advice = (
            "Mit Gestaltungsmehrheit ist ein Beschlussantrag möglich; "
            "vor Einreichung die Abstimmung mit den Koalitionspartnern klären."
        )
    elif rolle == "Wechselnde Mehrheiten":
        instrument = "Prüfantrag mit früher Ansprache möglicher Partner"
        advice = (
            "Bei wechselnden Mehrheiten lohnt es, mögliche Unterstützer früh anzusprechen "
            "und zunächst mit einem Prüfantrag eine breite Basis zu suchen."
        )
        if gap:
            advice += f" Für eine Mehrheit fehlen {gap} Stimme(n)."
    else:
        instrument = "Prüfantrag"
        advice = f"Für eine Mehrheit werden {majority} von {total} Stimmen benötigt." if majority else ""

    return {
        "rolle": rolle,
        "sitze_fraktion": own,
        "sitze_gesamt": total,
        "mehrheit_benoetigt": majority or None,
        "fehlende_stimmen": gap,
        "anteil_prozent": share,
        "preferred_instrument": instrument,
        "advice": advice,
    }


def build_profile_sources(
    profile: Optional[Dict[str, Any]],
    topic: str,
    context: str = "",
) -> List[Dict[str, Any]]:
    """Create citable 'profile' sources only from profile parts that match the topic."""
    if not profile:
        return []
    ext = _ext(profile)
    t_stems = stems(f"{topic} {context}")
    if not t_stems:
        return []

    faction = profile.get("faction_name") or "Fraktion"
    date = (profile.get("updated_at") or "")[:10] or dt.date.today().isoformat()
    publisher = f"Eigenangabe {faction} (Fraktionsprofil)"
    sources: List[Dict[str, Any]] = []

    def _add(title: str, excerpt: str) -> None:
        cleaned, _ = anonymize_pii(excerpt)
        sources.append(
            {
                "source_type": "profile",
                "title": title,
                "publisher": publisher,
                "url": "",
                "date": date,
                "page_count": 1,
                "excerpt": cleaned,
            }
        )

    for m in match_schwerpunkte(ext, t_stems)[:2]:
        pos = m.get("position") or "keine Position hinterlegt"
        _add(
            f"Fraktionsprofil – Schwerpunkt „{m['topic']}“",
            f"Schwerpunkt der Fraktion: {m['topic']} (Priorität {PRIO_LABEL.get(m.get('prioritaet', 2), 'mittel')}). Position: {pos}",
        )

    prog_text = "\n".join(
        [ext.get("leitbild", ""), ext.get("programm_kernforderungen", ""), profile.get("manifesto_notes", "")]
    )
    prog = _best_sentences(prog_text, t_stems, 2)
    if prog:
        _add("Fraktionsprofil – Programm / Leitbild", " ".join(prog))

    done = _best_sentences(ext.get("erfolge_projekte", ""), t_stems, 2)
    if done:
        _add("Fraktionsprofil – Bisherige Initiativen", " ".join(done))

    return sources[:4]


def compute_insights(
    profile: Optional[Dict[str, Any]],
    topic: str,
    context: str = "",
    committee: str = "",
) -> Dict[str, Any]:
    """Structured hints shown next to the draft (strategy, red lines, partners, committee seat)."""
    empty = {
        "used": False,
        "matched_schwerpunkte": [],
        "strategy": None,
        "red_lines_hit": [],
        "hints": [],
        "haushaltssicherung": False,
        "haushaltslinie": "",
        "tone": "",
    }
    if not profile:
        return empty
    ext = _ext(profile)
    if not ext and not profile.get("manifesto_notes"):
        return empty

    t_stems = stems(f"{topic} {context}")
    matched = match_schwerpunkte(ext, t_stems) if t_stems else []
    red = match_red_lines(ext, t_stems) if t_stems else []
    strategy = compute_strategy(ext)

    hints: List[str] = []
    if committee:
        c_stems = stems(committee)
        for line in _lines(ext.get("ausschuesse", "")):
            if len(stems(line) & c_stems) >= 1:
                hints.append(f"Vertretung im zuständigen Ausschuss laut Profil: {line}")
                break
    partners = _lines(ext.get("netzwerk_partner", ""))
    matching_partners = [p for p in partners if len(stems(p) & t_stems) >= 1] if t_stems else []
    chosen = matching_partners[:3] or partners[:3]
    if chosen:
        label = "Passende Partner vor Ort" if matching_partners else "Mögliche Partner vor Ort (Profil)"
        hints.append(f"{label}: {'; '.join(chosen)}")
    areas = [a for a in _lines(ext.get("ortsteile_zielgruppen", "")) if t_stems and len(stems(a) & t_stems) >= 1]
    if areas:
        hints.append(f"Betroffene Ortsteile/Zielgruppen laut Profil: {'; '.join(areas[:3])}")

    used = bool(matched or red or strategy or hints or ext.get("haushaltssicherung") or ext.get("haushaltslinie"))
    return {
        "used": used,
        "matched_schwerpunkte": matched[:3],
        "strategy": strategy,
        "red_lines_hit": red,
        "hints": hints,
        "haushaltssicherung": bool(ext.get("haushaltssicherung")),
        "haushaltslinie": ext.get("haushaltslinie", ""),
        "tone": ext.get("ton_stil", ""),
    }


def scan_pages_for_profile(profile: Optional[Dict[str, Any]], pages: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Find passages in a document (e.g. Verwaltungsvorlage) touching Schwerpunkte or red lines."""
    result: Dict[str, Any] = {"schwerpunkte": [], "red_lines": []}
    if not profile:
        return result
    ext = _ext(profile)

    for item in ext.get("schwerpunkte") or []:
        t_stems = stems(item["topic"])
        if not t_stems:
            continue
        need = min(2, len(t_stems))
        found = False
        for p in pages:
            for sent in _sentences(str(p.get("text") or "")):
                if len(stems(sent) & t_stems) >= need:
                    result["schwerpunkte"].append(
                        {
                            "topic": item["topic"],
                            "position": item.get("position", ""),
                            "prioritaet": item.get("prioritaet", 2),
                            "page": int(p.get("page") or 1),
                            "quote": sent[:360],
                        }
                    )
                    found = True
                    break
            if found:
                break

    for line in _lines(ext.get("rote_linien", "")):
        ls = stems(line)
        if not ls:
            continue
        ls_core = ls - _GENERIC_MOD_STEMS
        need = 2 if len(ls) >= 3 else 1
        found = False
        for p in pages:
            for sent in _sentences(str(p.get("text") or "")):
                ss = stems(sent)
                if ls_core and not (ss & ls_core):
                    continue
                if len(ss & ls) >= need:
                    result["red_lines"].append(
                        {"line": line, "page": int(p.get("page") or 1), "quote": sent[:360]}
                    )
                    found = True
                    break
            if found:
                break
    return result


def build_framing_note(profile: Optional[Dict[str, Any]], intensity: str = "aus") -> Dict[str, str]:
    """Return optional political framing text for Begründung/Presse/Rede without touching factual citations."""
    level = (intensity or "aus").strip().lower()
    if level not in ("dezent", "deutlich") or not profile:
        return {"active": "", "party_label": "", "focus": "", "paragraph": ""}
    ext = _ext(profile)
    pid = ext.get("partei") or ""
    pinfo = PARTY_PROFILES.get(pid) or PARTY_PROFILES[""]
    custom_leitbild = (ext.get("leitbild") or "").strip()

    if not pid and not custom_leitbild:
        return {"active": "", "party_label": "", "focus": "", "paragraph": ""}

    base_text = pinfo.get(level, "")
    if pid == "eigene_liste" and custom_leitbild:
        base_text = f"Aus Sicht unserer Liste gilt: {custom_leitbild[:260]}"
    elif not base_text and custom_leitbild:
        base_text = f"Gemäß unserem Leitbild gilt: {custom_leitbild[:260]}"

    return {
        "active": level,
        "party_label": pinfo["label"] if pid else (profile.get("faction_name") or "Fraktion"),
        "focus": pinfo["focus"] or custom_leitbild[:220],
        "paragraph": base_text,
    }


def completeness(profile: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """Share of filled profile sections plus the missing ones (for the UI meter)."""
    ext = _ext(profile)
    checks = [
        ("Leitbild", bool(ext.get("leitbild"))),
        ("Programm-Kernforderungen", bool(ext.get("programm_kernforderungen") or (profile or {}).get("manifesto_notes"))),
        ("Schwerpunktthemen", bool(ext.get("schwerpunkte"))),
        ("Rote Linien", bool(ext.get("rote_linien"))),
        ("Rolle & Sitze", bool(ext.get("rolle") and ext.get("sitze_fraktion") and ext.get("sitze_gesamt"))),
        ("Ausschüsse", bool(ext.get("ausschuesse"))),
        ("Ortsteile / Zielgruppen", bool(ext.get("ortsteile_zielgruppen"))),
        ("Bisherige Initiativen", bool(ext.get("erfolge_projekte"))),
        ("Netzwerk / Partner", bool(ext.get("netzwerk_partner"))),
        ("Haushaltslinie", bool(ext.get("haushaltslinie"))),
        ("Briefkopf & Unterschrift", bool((profile or {}).get("letterhead_address") and (profile or {}).get("signatory_name"))),
    ]
    filled = sum(1 for _, ok in checks if ok)
    return {
        "percent": round(100 * filled / len(checks)),
        "missing": [name for name, ok in checks if not ok],
    }
