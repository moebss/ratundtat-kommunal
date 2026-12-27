"""Unterschriftsreifer Word-Export (.docx) im deutschen Fraktions-Briefkopf-Format (DIN-orientiert)."""

from __future__ import annotations
import datetime as dt
import io
import re
from typing import Any, Dict

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor


PRIMARY_COLOR = RGBColor(0x1A, 0x4B, 0x84)
INK_COLOR = RGBColor(0x17, 0x21, 0x2B)
MUTED_COLOR = RGBColor(0x52, 0x60, 0x6D)
WARN_COLOR = RGBColor(0x9A, 0x5B, 0x00)
CITE_COLOR = RGBColor(0x0C, 0x5E, 0x47)


def _add_bottom_border(paragraph, color_hex: str = "1A4B84", size: str = "8") -> None:
    p_pr = paragraph._p.get_or_add_pPr()
    p_bdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), size)
    bottom.set(qn("w:space"), "4")
    bottom.set(qn("w:color"), color_hex)
    p_bdr.append(bottom)
    p_pr.append(p_bdr)


def _add_formatted_runs(paragraph, text: str) -> None:
    """Parse inline **bold**, [Q#] citations, and [OFFEN: ...] markers cleanly into Word runs."""
    pattern = re.compile(r"(\*\*[^*]+\*\*|\[Q\d+\]|\[OFFEN:[^\]]+\])")
    pos = 0
    for m in pattern.finditer(text):
        if m.start() > pos:
            r = paragraph.add_run(text[pos:m.start()])
            r.font.color.rgb = INK_COLOR
        token = m.group(0)
        if token.startswith("**") and token.endswith("**"):
            r = paragraph.add_run(token[2:-2])
            r.bold = True
            r.font.color.rgb = INK_COLOR
        elif token.startswith("[Q"):
            r = paragraph.add_run(token)
            r.bold = True
            r.font.color.rgb = CITE_COLOR
        elif token.startswith("[OFFEN:"):
            r = paragraph.add_run(token)
            r.bold = True
            r.font.color.rgb = WARN_COLOR
        pos = m.end()
    if pos < len(text):
        r = paragraph.add_run(text[pos:])
        r.font.color.rgb = INK_COLOR


def build_parliamentary_docx(
    markdown_text: str,
    meta: Dict[str, Any],
    doc_kind: str = "Antrag",
    letterhead_address: str = "",
    signatory_name: str = "",
) -> bytes:
    """Render a parliamentary Markdown draft into a print-ready German council .docx with letterhead."""
    doc = Document()

    # DIN A4 page margins (2.5 cm left, 2.0 cm right/top/bottom)
    for section in doc.sections:
        section.page_width = Cm(21.0)
        section.page_height = Cm(29.7)
        section.left_margin = Cm(2.5)
        section.right_margin = Cm(2.0)
        section.top_margin = Cm(2.0)
        section.bottom_margin = Cm(2.0)

    normal_style = doc.styles["Normal"]
    normal_style.font.name = "Calibri"
    normal_style.font.size = Pt(10.5)
    normal_style.font.color.rgb = INK_COLOR

    city = str(meta.get("city") or "Kommune").strip()
    council_type = str(meta.get("council_type") or "Stadtrat").strip()
    faction_name = str(meta.get("faction_name") or "Fraktion vor Ort").strip()
    is_county = "kreis" in council_type.lower() or "kreis" in city.lower()
    today_de = dt.date.today().strftime("%d.%m.%Y")

    # 1. Letterhead (Fraktions-Briefkopf)
    lh = doc.add_paragraph()
    lh.paragraph_format.space_after = Pt(2)
    r_title = lh.add_run(faction_name)
    r_title.bold = True
    r_title.font.size = Pt(14)
    r_title.font.color.rgb = PRIMARY_COLOR

    lh_sub = doc.add_paragraph()
    lh_sub.paragraph_format.space_after = Pt(10)
    sub_text = (
        letterhead_address.strip()
        if letterhead_address.strip()
        else f"Fraktion im {council_type} {city}  ·  Fraktionsgeschäftsstelle"
    )
    r_sub = lh_sub.add_run(sub_text)
    r_sub.font.size = Pt(8.5)
    r_sub.font.color.rgb = MUTED_COLOR
    _add_bottom_border(lh_sub)

    # 2. Recipient Block (nur für offizielle Eingaben an Verwaltung / Rat, nicht für interne Einladungen, Übergabe oder Presse)
    dk_low = (doc_kind or "antrag").strip().lower()
    internal_or_other = any(
        k in dk_low
        for k in ("fraktionssitzung", "einladung", "uebergabe", "übergabe", "infoblatt", "oeffentlichkeit", "buerger", "bürger", "briefing")
    )
    body_has_recipient = bool(re.search(r"(?m)^\s*\*?\*?An\s+(?:die|den)\s+(?:Bürgermeister|Oberbürgermeister|Landr)", markdown_text or ""))
    if not internal_or_other and not body_has_recipient:
        rec = doc.add_paragraph()
        rec.paragraph_format.space_before = Pt(8)
        rec.paragraph_format.space_after = Pt(8)
        recipient_lines = (
            f"An die Landrätin / den Landrat\n{city}\n– Kreistagsbüro / Sitzungsdienst –"
            if is_county
            else f"An die Bürgermeisterin / den Bürgermeister\nder Stadt / Gemeinde {city}\n– Ratsbüro / Sitzungsdienst –"
        )
        r_rec = rec.add_run(recipient_lines)
        r_rec.font.size = Pt(10.5)

    # 3. Date line right-aligned
    p_date = doc.add_paragraph()
    p_date.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p_date.paragraph_format.space_after = Pt(10)
    r_date = p_date.add_run(f"{city}, den {today_de}")
    r_date.font.size = Pt(10)
    r_date.font.color.rgb = MUTED_COLOR

    # 4. Body rendered from Markdown
    for raw_line in (markdown_text or "").splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if line == "---":
            p_hr = doc.add_paragraph()
            p_hr.paragraph_format.space_before = Pt(4)
            p_hr.paragraph_format.space_after = Pt(6)
            _add_bottom_border(p_hr, color_hex="D8DEE6", size="4")
            continue

        if line.startswith("# "):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(4)
            p.paragraph_format.space_after = Pt(6)
            r = p.add_run(line[2:].strip())
            r.bold = True
            r.font.size = Pt(13)
            r.font.color.rgb = PRIMARY_COLOR
            continue

        if line.startswith("## "):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(10)
            p.paragraph_format.space_after = Pt(4)
            r = p.add_run(line[3:].strip())
            r.bold = True
            r.font.size = Pt(11.5)
            r.font.color.rgb = PRIMARY_COLOR
            continue

        if line.startswith("### "):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(8)
            p.paragraph_format.space_after = Pt(3)
            r = p.add_run(line[4:].strip())
            r.bold = True
            r.font.size = Pt(10.8)
            r.font.color.rgb = PRIMARY_COLOR
            continue

        if line.startswith("> "):
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(0.8)
            p.paragraph_format.space_after = Pt(4)
            r = p.add_run(line[2:].strip().replace("*", ""))
            r.italic = True
            r.font.size = Pt(9.2)
            r.font.color.rgb = MUTED_COLOR
            continue

        if re.match(r"^[-*]\s+", line):
            p = doc.add_paragraph(style="List Bullet")
            p.paragraph_format.space_after = Pt(3)
            _add_formatted_runs(p, re.sub(r"^[-*]\s+", "", line))
            continue

        num_match = re.match(r"^(\d+\.)\s+(.*)$", line)
        if num_match:
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(0.6)
            p.paragraph_format.first_line_indent = Cm(-0.6)
            p.paragraph_format.space_after = Pt(4)
            r_num = p.add_run(f"{num_match.group(1)} ")
            r_num.bold = True
            _add_formatted_runs(p, num_match.group(2))
            continue

        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(5)
        _add_formatted_runs(p, line.replace("`", ""))

    # 5. Signature block (Unterschriftenzeile – nicht bei Pressemitteilungen, Infoblatt oder Übergabebericht)
    if not any(k in dk_low for k in ("oeffentlichkeit", "infoblatt", "uebergabe", "übergabe")):
        p_close = doc.add_paragraph()
        p_close.paragraph_format.space_before = Pt(16)
        p_close.paragraph_format.space_after = Pt(22)
        p_close.add_run("Mit freundlichen Grüßen")

        p_sig = doc.add_paragraph()
        p_sig.paragraph_format.space_after = Pt(2)
        r_line = p_sig.add_run("________________________________________\n")
        r_line.font.color.rgb = MUTED_COLOR
        sig_label = (
            signatory_name.strip()
            if signatory_name.strip()
            else f"Fraktionsvorsitz – {faction_name}"
        )
        r_sig = p_sig.add_run(sig_label)
        r_sig.bold = True

    # Footer with page note
    footer_p = doc.sections[0].footer.paragraphs[0]
    footer_p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    r_foot = footer_p.add_run(f"{faction_name} · {council_type} {city} · Erstellt am {today_de}")
    r_foot.font.size = Pt(8)
    r_foot.font.color.rgb = MUTED_COLOR

    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()
