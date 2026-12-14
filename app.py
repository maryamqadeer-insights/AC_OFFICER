"""PDF / Word banane ka shared code (app.py aur daily_agent.py dono use karte hain)."""
import io
from fpdf import FPDF
from docx import Document


def clean(text):
    t = str(text if text is not None else "")
    rep = {"\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"',
           "\u2013": "-", "\u2014": "-", "\u2026": "...", "\u00a0": " "}
    for k, v in rep.items():
        t = t.replace(k, v)
    return t.encode("latin-1", "replace").decode("latin-1")


def _list(x):
    return x if isinstance(x, list) else []


def _join(x):
    return ", ".join(str(i) for i in x) if isinstance(x, list) else str(x or "")


def build_sections(ed):
    """Edition dict -> [(heading, [lines])]"""
    out = []

    items = []
    for n in _list(ed.get("news_summaries")):
        if isinstance(n, dict):
            items.append(f"{n.get('headline', '')}: {n.get('summary', '')} [Exam angle: {n.get('exam_angle', '')}]")
        else:
            items.append(str(n))
    out.append(("News & Editorial Summaries", items))

    items = []
    for c in _list(ed.get("current_affairs")):
        if isinstance(c, dict):
            items.append(f"{c.get('topic', '')} - Essay angle: {c.get('essay_angle', '')}")
        else:
            items.append(str(c))
    out.append(("Current Affairs & Essay Angles", items))

    items = []
    for p in _list(ed.get("precis_section")):
        if isinstance(p, dict):
            items.append(f"Passage: {p.get('passage', '')}")
            items.append(f"Precis: {p.get('precis', '')}")
        else:
            items.append(str(p))
    out.append(("Precis Writing", items))

    items = []
    for v in _list(ed.get("vocabulary_section")):
        if isinstance(v, dict):
            items.append(f"{v.get('word', '')} - {v.get('meaning', '')} | Synonyms: {_join(v.get('synonyms'))} "
                         f"| Antonyms: {_join(v.get('antonyms'))} | Example: {v.get('example', '')}")
        else:
            items.append(str(v))
    out.append(("Vocabulary, Synonyms & Antonyms", items))

    out.append(("Other CSS Notes", [str(x) for x in _list(ed.get("extra_css_notes"))]))
    return out


def make_pdf(ed):
    pdf = FPDF()
    pdf.set_auto_page_break(True, 15)
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 16)
    pdf.multi_cell(0, 10, clean(f"AC OFFICER - Daily CSS Study Notes - {ed.get('edition_date', '')}"),
                   new_x="LMARGIN", new_y="NEXT")
    for heading, items in build_sections(ed):
        pdf.ln(3)
        pdf.set_font("Helvetica", "B", 13)
        pdf.multi_cell(0, 8, clean(heading), new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", "", 10)
        for it in items:
            pdf.multi_cell(0, 6, clean("- " + it), new_x="LMARGIN", new_y="NEXT")
            pdf.ln(1)
    return bytes(pdf.output())


def make_docx(ed):
    doc = Document()
    doc.add_heading(f"AC OFFICER - Daily CSS Study Notes - {ed.get('edition_date', '')}", 0)
    for heading, items in build_sections(ed):
        doc.add_heading(heading, 1)
        for it in items:
            doc.add_paragraph(it, style="List Bullet")
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()
