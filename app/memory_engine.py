"""Zentrales Fraktions-Gedächtnis: 1 Fragezeile über Unterlagen, Haushalt, Anträge, Sitzungen & Kontakte mit Quellenbeleg."""

from __future__ import annotations
import re
from typing import Any, Dict, List, Optional

from .llm_router import call_llm_json, resolve_llm_config
from .ris_indexer import search_archive
from .saas_security import check_and_log_ai_usage, get_current_faction_id
from .sources_engine import STOPWORDS_DE, detect_non_public_markers
from .storage import get_profile, list_calendar_sessions, list_contacts, list_tracked_motions


def _extract_terms(question: str) -> List[str]:
    raw = re.findall(r"[A-Za-zÄÖÜäöüß0-9\-]{3,}", (question or "").lower())
    seen = set()
    terms: List[str] = []
    for w in raw:
        if w in STOPWORDS_DE or w in ("haben", "wurde", "steht", "gibt", "welche", "wann", "wer", "was", "wie", "unser", "unsere", "unserem", "eigentlich", "schon", "mal", "dazu", "beim"):
            continue
        if w not in seen:
            seen.add(w)
            terms.append(w)
    return terms[:10]


def _score_text(text: str, terms: List[str]) -> int:
    if not text or not terms:
        return 0
    low = text.lower()
    return sum(2 if re.search(rf"\b{re.escape(t)}", low) else (1 if t in low else 0) for t in terms)


def ask_faction_memory(
    question: str,
    city: str = "",
    llm_config: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Search across archive docs, budgets, tracked motions, sessions/TOPs, and contacts and return a source-grounded answer."""
    q = (question or "").strip()
    if len(q) < 2:
        raise ValueError("Bitte gib ein Stichwort oder eine Frage ein.")

    prof = get_profile()
    active_city = (city or prof.get("city") or "").strip()
    terms = _extract_terms(q)
    search_str = " ".join(terms) if terms else q

    # 1. Unterlagen & Haushaltspläne (FTS5, mandanten- & NÖ-gefiltert)
    archive_hits_raw = search_archive(city="", query=search_str, limit=10)
    budget_hits: List[Dict[str, Any]] = []
    doc_hits: List[Dict[str, Any]] = []
    has_non_public = False

    for h in archive_hits_raw:
        excerpt = str(h.get("excerpt") or "")[:360]
        title = str(h.get("title") or "Dokument")
        if detect_non_public_markers(f"{title} {excerpt}"):
            has_non_public = True
        entry = {
            "id": h.get("id"),
            "title": title,
            "reference": h.get("reference") or "",
            "paper_type": h.get("paper_type") or "",
            "page_no": h.get("page_no") or 1,
            "doc_date": h.get("doc_date") or "",
            "is_budget": bool(h.get("is_budget")),
            "excerpt": excerpt,
            "citation": f"{title}, S. {h.get('page_no') or 1}" + (f" ({h.get('doc_date')})" if h.get("doc_date") else ""),
        }
        if entry["is_budget"]:
            budget_hits.append(entry)
        else:
            doc_hits.append(entry)

    # 2. Eigene Anträge & Beschlüsse
    motion_hits: List[Dict[str, Any]] = []
    for m in list_tracked_motions():
        hay = " ".join([
            str(m.get("title") or ""),
            str(m.get("motion_type") or ""),
            str(m.get("reference") or ""),
            str(m.get("committee") or ""),
            str(m.get("owner") or ""),
            str(m.get("notes") or ""),
            str(m.get("draft_text") or "")[:1200],
            str(m.get("admin_reply") or "")[:800],
        ])
        sc = _score_text(hay, terms) if terms else (1 if q.lower() in hay.lower() else 0)
        if sc > 0:
            if detect_non_public_markers(hay[:1500]):
                has_non_public = True
            motion_hits.append({
                "score": sc,
                "id": m["id"],
                "title": m.get("title") or "",
                "motion_type": m.get("motion_type") or "Antrag",
                "status": m.get("status") or "Entwurf",
                "owner": m.get("owner") or "",
                "committee": m.get("committee") or "",
                "reference": m.get("reference") or "",
                "session_date": m.get("session_date") or "",
                "admin_reply": str(m.get("admin_reply") or "")[:240],
                "notes": str(m.get("notes") or "")[:240],
            })
    motion_hits.sort(key=lambda x: x["score"], reverse=True)
    motion_hits = motion_hits[:6]

    # 3. Sitzungen & Tagesordnungspunkte (TOPs)
    session_hits: List[Dict[str, Any]] = []
    for s in list_calendar_sessions():
        s_hay = f"{s.get('title', '')} {s.get('committee', '')} {s.get('location', '')} {s.get('notes', '')}"
        matched_tops: List[Dict[str, Any]] = []
        for ag in (s.get("agenda_items") or []):
            ag_hay = f"{ag.get('top', '')} {ag.get('title', '')} {ag.get('ref', '')} {ag.get('speaker', '')} {ag.get('notes', '')}"
            if (_score_text(ag_hay, terms) if terms else (q.lower() in ag_hay.lower())):
                if ag.get("is_non_public"):
                    has_non_public = True
                matched_tops.append(ag)
        sc = (_score_text(s_hay, terms) if terms else (1 if q.lower() in s_hay.lower() else 0)) + len(matched_tops) * 3
        if sc > 0:
            session_hits.append({
                "score": sc,
                "id": s["id"],
                "title": s.get("title") or "",
                "session_date": s.get("session_date") or "",
                "start_time": s.get("start_time") or "18:00",
                "matched_tops": matched_tops[:4],
            })
    session_hits.sort(key=lambda x: x["score"], reverse=True)
    session_hits = session_hits[:5]

    # 4. Kontakte (Fraktion, Sachkundige, Verwaltung, Presse/Vereine)
    contact_hits: List[Dict[str, Any]] = []
    for c in list_contacts():
        c_hay = f"{c.get('name', '')} {c.get('role_or_department', '')} {c.get('committee', '')} {c.get('notes', '')}"
        sc = _score_text(c_hay, terms) if terms else (1 if q.lower() in c_hay.lower() else 0)
        if sc > 0:
            contact_hits.append({
                "score": sc,
                "id": c["id"],
                "name": c.get("name") or "",
                "category": c.get("category") or "fraktion",
                "role_or_department": c.get("role_or_department") or "",
                "committee": c.get("committee") or "",
                "email": c.get("email") or "",
                "phone": c.get("phone") or "",
            })
    contact_hits.sort(key=lambda x: x["score"], reverse=True)
    contact_hits = contact_hits[:4]

    total_hits = len(budget_hits) + len(doc_hits) + len(motion_hits) + len(session_hits) + len(contact_hits)

    # Build concise, 100% source-grounded local summary bullets
    summary_bullets: List[str] = []
    if motion_hits:
        top_m = motion_hits[0]
        reply_hint = f" – Verwaltungsantwort: „{top_m['admin_reply'][:120]}“" if top_m.get("admin_reply") else ""
        summary_bullets.append(
            f"Eigene Anträge ({len(motion_hits)} Treffer): Zuletzt „{top_m['title']}“ [{top_m['motion_type']} · Status: {top_m['status']}"
            + (f" · Zuständig: {top_m['owner']}" if top_m.get("owner") else "")
            + f"]{reply_hint}"
        )
    if budget_hits:
        top_b = budget_hits[0]
        summary_bullets.append(
            f"Haushaltspläne ({len(budget_hits)} Fundstellen): Beleg in [{top_b['citation']}] – {top_b['excerpt'][:170]}"
        )
    if doc_hits:
        top_d = doc_hits[0]
        summary_bullets.append(
            f"Unterlagen & Wahlprogramm ({len(doc_hits)} Fundstellen): [{top_d['citation']}] – {top_d['excerpt'][:170]}"
        )
    if session_hits:
        top_s = session_hits[0]
        top_names = ", ".join(f"{ag.get('top', 'TOP')}: {ag.get('title', '')[:45]} ({ag.get('position', 'Offen')})" for ag in top_s.get("matched_tops", [])[:2])
        summary_bullets.append(
            f"Sitzungen & TOPs ({len(session_hits)} Treffer): {top_s['title']} am {top_s['session_date']}"
            + (f" ({top_names})" if top_names else "")
        )
    if contact_hits:
        top_c = contact_hits[0]
        summary_bullets.append(
            f"Ansprechpartner ({len(contact_hits)} Treffer): {top_c['name']}"
            + (f" ({top_c['role_or_department']})" if top_c.get("role_or_department") else "")
            + (f" · {top_c['phone'] or top_c['email']}" if (top_c.get("phone") or top_c.get("email")) else "")
        )

    # Optional EU-LLM synthesis (HARD BLOCKED whenever any NÖ document/TOP is in the hit set!)
    ai_answer = ""
    engine_used = "Lokal (Quellenabgleich)"
    effective_cfg = resolve_llm_config(llm_config)
    provider = str(effective_cfg.get("provider") or "local").lower()

    if total_hits > 0 and provider not in ("local", ""):
        if has_non_public and provider != "ollama":
            engine_used = "Lokal (NÖ-Schutz aktiv – keine Cloud-KI)"
        else:
            evidence_lines: List[str] = []
            for m in motion_hits[:4]:
                evidence_lines.append(f"[Antrag #{m['id']} | {m['status']}] {m['title']} (Ausschuss: {m['committee'] or '–'}, Zuständig: {m['owner'] or '–'}). Notiz: {m['notes']} Antwort: {m['admin_reply']}")
            for b in budget_hits[:4]:
                evidence_lines.append(f"[Haushalt: {b['citation']}] {b['excerpt']}")
            for d in doc_hits[:4]:
                evidence_lines.append(f"[Unterlage: {d['citation']}] {d['excerpt']}")
            for s in session_hits[:3]:
                tops_s = "; ".join(f"{ag.get('top')}: {ag.get('title')} [{ag.get('position')}]" for ag in s.get("matched_tops", []))
                evidence_lines.append(f"[Sitzung {s['session_date']} {s['title']}] {tops_s}")
            sys_prompt = (
                "Du bist das interne Fraktions-Gedächtnis einer kommunalen Ratsfraktion in Deutschland. "
                "Antworte knapp (3-5 Sätze, Alltagssprache), ausschließlich auf Basis der gelieferten Belege. "
                "Erfinde niemals Zahlen, Daten oder Beschlüsse. Nenne zu jeder Aussage die konkrete Quelle in eckigen Klammern. "
                'Gib JSON zurück: {"answer": "..."}.'
            )
            user_prompt = f"Kommune: {active_city}\nFrage: {q}\n\nBelege:\n" + "\n".join(evidence_lines[:14])
            llm_res = call_llm_json(effective_cfg, sys_prompt, user_prompt, timeout=30)
            if isinstance(llm_res, dict) and isinstance(llm_res.get("answer"), str) and llm_res["answer"].strip():
                ai_answer = llm_res["answer"].strip()[:1400]
                engine_used = f"KI-Synthese ({provider.upper()}, quellengebunden)"
                try:
                    check_and_log_ai_usage(get_current_faction_id(), provider=provider, action="memory_ask")
                except Exception:
                    pass

    return {
        "question": q,
        "city": active_city,
        "total_hits": total_hits,
        "has_non_public": has_non_public,
        "engine_used": engine_used,
        "ai_answer": ai_answer,
        "summary_bullets": summary_bullets,
        "budget_hits": budget_hits[:6],
        "doc_hits": doc_hits[:6],
        "motion_hits": motion_hits,
        "session_hits": session_hits,
        "contact_hits": contact_hits,
    }
