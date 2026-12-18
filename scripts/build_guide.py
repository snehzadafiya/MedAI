"""Run with reportlab installed. Retain the page order used in the source register."""

import json
from pathlib import Path

from reportlab.lib.colors import HexColor
from reportlab.lib.utils import simpleSplit
from reportlab.pdfgen.canvas import Canvas

DATA = Path(__file__).resolve().parents[1] / "data"
pages = json.loads((DATA / "guides.json").read_text(encoding="utf-8"))
pdf = Canvas(
    str(DATA / "sample_documents/health-guide.pdf"), pagesize=(540, 670), invariant=1
)
pdf.setAuthor("MedAI")
pdf.setTitle("Health Guide")
pdf.setSubject("General health education | CC BY 4.0")
ink, green, muted = "#102f3a", "#00695d", "#415966"


def block(text, top, size, color, font="Helvetica", x=42, width=450):
    pdf.setFillColor(HexColor(color))
    pdf.setFont(font, size)
    for line in simpleSplit(text, font, size, width):
        pdf.drawString(x, top, line)
        top -= size * 1.4
    return top


for number, entry in enumerate(pages, 1):
    pdf.setFillColor(HexColor("#e2f6f0"))
    pdf.rect(0, 560, 540, 110, fill=1, stroke=0)
    block("MedAI", 619, 21, green, "Helvetica-Bold")
    block("HEALTH GUIDE", 592, 10, ink, "Helvetica-Bold")
    block(f"{number:02d}   /   {len(pages)}", 619, 12, green, x=449)
    block(entry["topic"].upper(), 508, 11, green, "Helvetica-Bold")
    bottom = block(entry["question"], 467, 26, ink, "Helvetica-Bold")
    bottom = block(entry["answer"], bottom - 15, 16, ink)
    assert bottom > 184, number
    pdf.setStrokeColor(HexColor("#bddad3"))
    pdf.line(42, 177, 498, 177)
    block("SOURCE", 148, 10, muted, "Helvetica-Bold")
    block(
        "Centers for Disease Control and Prevention", 123, 14, green, "Helvetica-Bold"
    )
    block(entry["url"], 104, 10, green)
    pdf.linkURL(entry["url"], (42, 99, 498, 138), relative=0)
    block(
        "General education only. For individual care, consult a qualified clinician.",
        62,
        11,
        muted,
    )
    block(
        "MedAI  /  CC BY 4.0     -     No CDC or U.S. government endorsement.",
        40,
        10,
        muted,
    )
    pdf.showPage()
pdf.save()
