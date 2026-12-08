from __future__ import annotations

import json
import re
from html.parser import HTMLParser
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    HRFlowable,
    KeepTogether,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


ROOT = Path(__file__).resolve().parent
HTML_PATH = ROOT / "index.html"
PDF_PATH = ROOT / "output" / "pdf" / "before-you-repair-guide.pdf"
ROOT_PDF_PATH = ROOT / "before-you-repair-guide.pdf"

INK = colors.HexColor("#1D1D1F")
SECONDARY = colors.HexColor("#6E6E73")
RULE = colors.HexColor("#D2D2D7")
PALE = colors.HexColor("#F5F5F7")


def clean_text(value: str) -> str:
    return (value.replace("–", "-").replace("—", "-").replace("−", "-")
            .replace("·", " | ").replace("’", "'").replace("“", '"').replace("”", '"'))


def esc(value: str) -> str:
    return clean_text(value).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


class SourceLinks(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.in_sources = False
        self.source_depth = 0
        self.in_anchor = False
        self.in_strong = False
        self.href = ""
        self.label: list[str] = []
        self.heading: list[str] = []
        self.paragraph_links: list[tuple[str, str]] = []
        self.references: list[tuple[str, str]] = []
        self.price_groups: list[tuple[str, list[tuple[str, str]]]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = dict(attrs)
        if tag == "div" and "source-content" in (attributes.get("class") or "").split():
            self.in_sources = True
            self.source_depth = 1
            return
        if self.in_sources and tag == "div":
            self.source_depth += 1
        if self.in_sources and tag == "p":
            self.heading = []
            self.paragraph_links = []
        if self.in_sources and tag == "strong":
            self.in_strong = True
        if self.in_sources and tag == "a":
            self.in_anchor = True
            self.href = attributes.get("href") or ""
            self.label = []

    def handle_endtag(self, tag: str) -> None:
        if self.in_sources and tag == "strong":
            self.in_strong = False
        if self.in_anchor and tag == "a":
            label = clean_text("".join(self.label)).strip()
            if self.href and label:
                self.paragraph_links.append((label, self.href))
            self.in_anchor = False
        if self.in_sources and tag == "p" and self.paragraph_links:
            heading = clean_text("".join(self.heading)).strip()
            if heading:
                self.price_groups.append((heading, self.paragraph_links[:]))
            else:
                self.references.extend(self.paragraph_links)
        if self.in_sources and tag == "div":
            self.source_depth -= 1
            if self.source_depth <= 0:
                self.in_sources = False

    def handle_data(self, data: str) -> None:
        if self.in_anchor:
            self.label.append(data)
        if self.in_strong:
            self.heading.append(data)


def load_content() -> tuple[list[dict], list[tuple[str, str]], list[tuple[str, list[tuple[str, str]]]]]:
    html = HTML_PATH.read_text(encoding="utf-8")
    match = re.search(r'<script id="repair-data" type="application/json">(.*?)</script>', html, re.S)
    if not match:
        raise RuntimeError("Could not find repair data in index.html")
    devices = json.loads(match.group(1))
    parser = SourceLinks()
    parser.feed(html)
    return devices, parser.references, parser.price_groups


styles = getSampleStyleSheet()
styles.add(ParagraphStyle(
    name="GuideTitle", parent=styles["Title"], fontName="Helvetica-Bold", fontSize=35,
    leading=37, textColor=INK, alignment=TA_LEFT, spaceAfter=5, leftIndent=0,
))
styles.add(ParagraphStyle(
    name="Intro", parent=styles["Normal"], fontName="Helvetica", fontSize=10,
    leading=14, textColor=INK, spaceAfter=8,
))
styles.add(ParagraphStyle(
    name="Device", parent=styles["Heading2"], fontName="Helvetica-Bold", fontSize=16,
    leading=19, textColor=INK, spaceBefore=9, spaceAfter=7, keepWithNext=True,
))
styles.add(ParagraphStyle(
    name="CaseTitle", parent=styles["Heading3"], fontName="Helvetica-Bold", fontSize=11.5,
    leading=14, textColor=INK, spaceBefore=4, spaceAfter=2, keepWithNext=True,
))
styles.add(ParagraphStyle(
    name="BodySmall", parent=styles["Normal"], fontName="Helvetica", fontSize=8.5,
    leading=11, textColor=INK, spaceAfter=4,
))
styles.add(ParagraphStyle(
    name="MutedSmall", parent=styles["Normal"], fontName="Helvetica", fontSize=8,
    leading=10.5, textColor=SECONDARY, spaceAfter=4,
))
styles.add(ParagraphStyle(
    name="PriceLabel", parent=styles["Normal"], fontName="Helvetica-Bold", fontSize=7.5,
    leading=9, textColor=SECONDARY, spaceAfter=2,
))
styles.add(ParagraphStyle(
    name="PriceAmount", parent=styles["Normal"], fontName="Helvetica-Bold", fontSize=12,
    leading=14, textColor=INK, spaceAfter=2,
))
styles.add(ParagraphStyle(
    name="Advice", parent=styles["Normal"], fontName="Helvetica", fontSize=8,
    leading=10.5, textColor=INK,
))
styles.add(ParagraphStyle(
    name="ExampleTitle", parent=styles["Heading3"], fontName="Helvetica-Bold", fontSize=13,
    leading=16, textColor=INK, spaceAfter=4, keepWithNext=True,
))
styles.add(ParagraphStyle(
    name="Source", parent=styles["Normal"], fontName="Helvetica", fontSize=7.4,
    leading=10, textColor=SECONDARY, spaceAfter=3,
))
styles.add(ParagraphStyle(
    name="SourceHeading", parent=styles["Heading3"], fontName="Helvetica-Bold", fontSize=9,
    leading=12, textColor=INK, spaceBefore=7, spaceAfter=4, keepWithNext=True,
))


def link_paragraph(label: str, url: str) -> Paragraph:
    return Paragraph(f'<link href="{esc(url)}" color="#1D1D1F">{esc(label)}</link>', styles["Source"])


def make_case(issue: dict) -> list:
    causes = "; ".join(esc(cause[:1].lower() + cause[1:].rstrip(".")) for cause in issue["causes"]) + "."
    price_cells = []
    for label, amount, note in (
        ("Part price", issue["part"], issue["partNote"]),
        ("Repair cost", issue["repair"], issue["repairNote"]),
        ("New-device reference", issue["replacement"], issue["replacementNote"]),
    ):
        price_cells.append([
            Paragraph(label, styles["PriceLabel"]),
            Paragraph(esc(amount), styles["PriceAmount"]),
            Paragraph(esc(note), styles["MutedSmall"]),
        ])
    prices = Table([price_cells], colWidths=[2.16 * inch, 2.16 * inch, 2.16 * inch])
    prices.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 9),
        ("LEFTPADDING", (1, 0), (1, 0), 9),
        ("LEFTPADDING", (2, 0), (2, 0), 9),
        ("LINEBEFORE", (1, 0), (-1, -1), 0.45, RULE),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
    ]))
    advice = Table([[
        Paragraph("Quick advice", styles["PriceLabel"]),
        Paragraph(esc(issue["advice"]), styles["Advice"]),
    ]], colWidths=[0.92 * inch, 5.56 * inch])
    advice.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LINEABOVE", (0, 0), (-1, -1), 0.45, RULE),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 1),
    ]))
    block = [
        Paragraph(esc(issue["title"]), styles["CaseTitle"]),
        Paragraph(esc(issue["symptom"]), styles["MutedSmall"]),
        Paragraph("<b>Possible causes</b>  " + causes, styles["BodySmall"]),
        prices,
        Spacer(1, 3),
        advice,
        Spacer(1, 5),
        HRFlowable(width="100%", thickness=0.45, color=RULE, spaceBefore=0, spaceAfter=2),
    ]
    return [KeepTogether(block)]


def footer(canvas, document) -> None:
    canvas.saveState()
    width, _ = letter
    canvas.setStrokeColor(RULE)
    canvas.setLineWidth(0.45)
    canvas.line(document.leftMargin, 0.48 * inch, width - document.rightMargin, 0.48 * inch)
    canvas.setFont("Helvetica", 7)
    canvas.setFillColor(SECONDARY)
    canvas.drawString(document.leftMargin, 0.31 * inch, "U.S. DOLLARS  |  REFERENCE ONLY")
    canvas.drawRightString(width - document.rightMargin, 0.31 * inch, f"PAGE {document.page}")
    canvas.restoreState()


def build() -> None:
    devices, references, price_groups = load_content()
    if len(devices) != 5 or sum(len(device["issues"]) for device in devices) != 20:
        raise RuntimeError("Expected five device categories and twenty cases")
    if len(references) != 4:
        raise RuntimeError("Expected four portfolio references and separate price-check links")
    if not price_groups:
        raise RuntimeError("Expected separately grouped price-check sources")

    PDF_PATH.parent.mkdir(parents=True, exist_ok=True)
    ROOT_PDF_PATH.parent.mkdir(parents=True, exist_ok=True)

    doc = SimpleDocTemplate(
        str(PDF_PATH), pagesize=letter,
        rightMargin=0.65 * inch, leftMargin=0.65 * inch,
        topMargin=0.62 * inch, bottomMargin=0.68 * inch,
        title="Before You Repair - A Simple Guide to Common Device Problems",
        author="Before You Repair",
    )
    story = [
        Paragraph("Before You Repair", styles["GuideTitle"]),
        Paragraph("Find the problem, check the cost, know your options.", styles["Intro"]),
        Paragraph("Prices are reference ranges in U.S. dollars. Exact prices depend on the model, coverage, parts, location, and service provider. Ask for an estimate before approving a repair.", styles["MutedSmall"]),
        Spacer(1, 8),
        HRFlowable(width="100%", thickness=0.65, color=INK, spaceBefore=1, spaceAfter=8),
    ]

    for device in devices:
        story.append(Paragraph(esc(device["name"]), styles["Device"]))
        for issue in device["issues"]:
            story.extend(make_case(issue))

    story.extend([
        Spacer(1, 5),
        Paragraph("Before you book", styles["CaseTitle"]),
        Paragraph("Restart the device and check its settings.", styles["BodySmall"]),
        Paragraph("Try a known-good cable, charger, or outlet.", styles["BodySmall"]),
        Paragraph("Ask what the estimate includes before you agree.", styles["BodySmall"]),
        Paragraph("Real Repair Examples", styles["GuideTitle"]),
        Spacer(1, 10),
        Paragraph("The $460 Laptop Repair", styles["ExampleTitle"]),
        Paragraph("My laptop originally cost about $1,100. It had a cooling problem and other internal damage. The estimate was almost $460, not including shipping, so I chose to replace it.", styles["BodySmall"]),
        Spacer(1, 9),
        HRFlowable(width="100%", thickness=0.45, color=RULE, spaceAfter=11),
        Paragraph("The Broken Camera Glass", styles["ExampleTitle"]),
        Paragraph("For my cracked iPhone camera glass, the Apple Store quoted about $200 for a repair involving the back of the phone. I later found the glass part online for less than $1.50. That part price did not include a complete repair.", styles["BodySmall"]),
        Paragraph("What parts and labor does the quote include?", styles["MutedSmall"]),
        Spacer(1, 14),
        HRFlowable(width="100%", thickness=0.65, color=INK, spaceAfter=8),
        Paragraph("Sources &amp; references", styles["SourceHeading"]),
        Paragraph("New Text genre references", styles["SourceHeading"]),
        link_paragraph(*references[0]),
        link_paragraph(*references[1]),
        Paragraph("Other's Texts", styles["SourceHeading"]),
        link_paragraph(*references[2]),
        link_paragraph(*references[3]),
    ])

    grouped_columns = [price_groups[0::2], price_groups[1::2]]
    price_table_rows = []
    for row_index in range(max(len(grouped_columns[0]), len(grouped_columns[1]))):
        row = []
        for column in grouped_columns:
            if row_index < len(column):
                heading, group_links = column[row_index]
                cell = [Paragraph(esc(heading), styles["SourceHeading"])]
                cell.extend(link_paragraph(label, url) for label, url in group_links)
                row.append(cell)
            else:
                row.append(Paragraph("", styles["Source"]))
        price_table_rows.append(row)
    price_table = Table(price_table_rows, colWidths=[3.22 * inch, 3.22 * inch])
    price_table.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 12),
        ("TOPPADDING", (0, 0), (-1, -1), 1),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 1),
    ]))
    story.append(price_table)
    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    ROOT_PDF_PATH.write_bytes(PDF_PATH.read_bytes())


if __name__ == "__main__":
    build()
