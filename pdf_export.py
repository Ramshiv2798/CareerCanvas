import logging
import os
from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import HRFlowable, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

log = logging.getLogger(__name__)

FONT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts")
# First pair that exists is used. Put Noto Sans in fonts/ for the best coverage.
FONT_CANDIDATES = [
    (os.path.join(FONT_DIR, "NotoSans-Regular.ttf"), os.path.join(FONT_DIR, "NotoSans-Bold.ttf")),
    (r"C:\Windows\Fonts\arial.ttf", r"C:\Windows\Fonts\arialbd.ttf"),
    ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
     "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
]
_FONTS = None

LAYOUTS = {
    "classic": {"accent": "#1e3a8a", "banner": False, "rules": True, "upper": False},
    "modern": {"accent": "#0f766e", "banner": True, "rules": False, "upper": True},
    "minimal": {"accent": "#111827", "banner": False, "rules": False, "upper": True},
}


def _get_fonts():
    global _FONTS
    if _FONTS is not None:
        return _FONTS
    for regular, bold in FONT_CANDIDATES:
        if os.path.exists(regular):
            pdfmetrics.registerFont(TTFont("AppFont", regular))
            if os.path.exists(bold):
                pdfmetrics.registerFont(TTFont("AppFont-Bold", bold))
                _FONTS = ("AppFont", "AppFont-Bold")
            else:
                _FONTS = ("AppFont", "AppFont")
            return _FONTS
    log.warning("No Unicode font found in fonts/. Using Helvetica; non-Latin text will not show.")
    _FONTS = ("Helvetica", "Helvetica-Bold")
    return _FONTS


def _e(text):
    return escape(str(text or "")).replace("\n", "<br/>")


def _join(*parts, sep=" | "):
    return sep.join(p for p in parts if p)


def _range(item, start_key, end_key):
    return " – ".join(p for p in (item.get(start_key), item.get(end_key)) if p)


def _bullets(text):
    return [line.strip() for line in (text or "").splitlines() if line.strip()]


def build_resume_pdf(resume, email, sections, template="classic"):
    regular, bold = _get_fonts()
    layout = LAYOUTS.get(template, LAYOUTS["classic"])
    accent = colors.HexColor(layout["accent"])
    ink = colors.HexColor("#1f2937")
    muted = colors.HexColor("#4b5563")
    width = A4[0] - 100  # matches the 50pt left and right margins

    st = {
        "name": ParagraphStyle("name", fontName=bold, fontSize=22, leading=26,
                               textColor=accent, spaceAfter=2),
        "headline": ParagraphStyle("headline", fontName=regular, fontSize=11, leading=14,
                                   textColor=ink),
        "contact": ParagraphStyle("contact", fontName=regular, fontSize=9, leading=12,
                                  textColor=muted),
        "head": ParagraphStyle("head", fontName=bold, fontSize=11, leading=14,
                               textColor=accent, spaceBefore=10, spaceAfter=4),
        "title": ParagraphStyle("title", fontName=bold, fontSize=10.5, leading=13,
                                textColor=ink, spaceBefore=4),
        "meta": ParagraphStyle("meta", fontName=regular, fontSize=9, leading=12,
                               textColor=muted),
        "body": ParagraphStyle("body", fontName=regular, fontSize=10, leading=13,
                               textColor=ink, spaceAfter=3),
        "bullet": ParagraphStyle("bullet", fontName=regular, fontSize=10, leading=13,
                                 textColor=ink, leftIndent=12, bulletIndent=2, spaceAfter=2),
    }

    name = resume.get("full_name") or "Your name"
    contact = _join(email, resume.get("phone"), resume.get("location"))
    story = []

    if layout["banner"]:
        cells = [Paragraph(_e(name), ParagraphStyle("bn", parent=st["name"], textColor=colors.white))]
        if resume.get("headline"):
            cells.append(Paragraph(_e(resume["headline"]),
                                   ParagraphStyle("bh", parent=st["headline"], textColor=colors.white)))
        if contact:
            cells.append(Paragraph(_e(contact),
                                   ParagraphStyle("bc", parent=st["contact"], textColor=colors.white)))
        banner = Table([[cells]], colWidths=[width])
        banner.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), accent),
            ("LEFTPADDING", (0, 0), (-1, -1), 12),
            ("RIGHTPADDING", (0, 0), (-1, -1), 12),
            ("TOPPADDING", (0, 0), (-1, -1), 10),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
        ]))
        story.append(banner)
    else:
        story.append(Paragraph(_e(name), st["name"]))
        if resume.get("headline"):
            story.append(Paragraph(_e(resume["headline"]), st["headline"]))
        if contact:
            story.append(Paragraph(_e(contact), st["contact"]))
        if layout["rules"]:
            story.append(HRFlowable(width="100%", thickness=1, color=accent,
                                    spaceBefore=6, spaceAfter=4))
    story.append(Spacer(1, 6))

    def heading(text):
        out = [Paragraph(_e(text.upper() if layout["upper"] else text), st["head"])]
        if layout["rules"]:
            out.append(HRFlowable(width="100%", thickness=0.8, color=accent,
                                  spaceBefore=0, spaceAfter=4))
        return out

    def bullets(text):
        return [Paragraph("&bull; " + _e(line), st["bullet"]) for line in _bullets(text)]

    if resume.get("summary"):
        story += heading("Summary")
        story.append(Paragraph(_e(resume["summary"]), st["body"]))

    if sections.get("experience"):
        story += heading("Experience")
        for item in sections["experience"]:
            story.append(Paragraph(_e(_join(item.get("role"), item.get("company"), sep=" at ")),
                                   st["title"]))
            meta = _join(_range(item, "start_date", "end_date"), item.get("location"), sep=" · ")
            if meta:
                story.append(Paragraph(_e(meta), st["meta"]))
            story += bullets(item.get("description"))

    if sections.get("education"):
        story += heading("Education")
        for item in sections["education"]:
            story.append(Paragraph(_e(item.get("school")), st["title"]))
            degree = _join(item.get("degree"), item.get("field"), sep=" in ")
            meta = _join(degree, _range(item, "start_year", "end_year"), sep=" · ")
            if meta:
                story.append(Paragraph(_e(meta), st["meta"]))

    if sections.get("projects"):
        story += heading("Projects")
        for item in sections["projects"]:
            story.append(Paragraph(_e(item.get("title")), st["title"]))
            meta = _join(item.get("technologies"), item.get("url"), sep=" · ")
            if meta:
                story.append(Paragraph(_e(meta), st["meta"]))
            story += bullets(item.get("description"))

    if sections.get("certifications"):
        story += heading("Certifications")
        for item in sections["certifications"]:
            story.append(Paragraph(_e(item.get("name")), st["title"]))
            meta = _join(item.get("issuer"), item.get("issued_on"), item.get("url"), sep=" · ")
            if meta:
                story.append(Paragraph(_e(meta), st["meta"]))

    if sections.get("skills"):
        story += heading("Skills")
        skills = ", ".join(
            s["name"] + (f" ({s['level']})" if s.get("level") else "")
            for s in sections["skills"] if s.get("name")
        )
        story.append(Paragraph(_e(skills), st["body"]))

    buf = BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=50, rightMargin=50,
                            topMargin=45, bottomMargin=45, title=f"{name} - Resume")
    doc.build(story)
    buf.seek(0)
    return buf