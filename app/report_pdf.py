import io
import re
from html import escape

from pypdf import PdfReader
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    PageBreak,
    PageTemplate,
    Paragraph,
)


BODY = ParagraphStyle("Body", fontName="Helvetica", fontSize=10.5, leading=12.8, spaceAfter=4, textColor=colors.black)
SMALL = ParagraphStyle("Source", parent=BODY, fontSize=10, leading=11.5, spaceAfter=3)
HEADING = ParagraphStyle("Section", fontName="Helvetica-Bold", fontSize=13.5, leading=15.5, spaceBefore=4, spaceAfter=4, keepWithNext=True)
ITEM_HEAD = ParagraphStyle("ItemHead", fontName="Helvetica-Bold", fontSize=10.5, leading=12.5, spaceBefore=3, spaceAfter=2, keepWithNext=True)
_DASH_TRANSLATION = str.maketrans({
    "\u2010": "-",
    "\u2011": "-",
    "\u2012": "-",
    "\u2013": "-",
    "\u2014": "-",
    "\u2015": "-",
    "\u2212": "-",
    "\ufe58": "-",
    "\ufe63": "-",
    "\uff0d": "-",
})


def _safe(value) -> str:
    text = str(value if value not in (None, "") else "Unavailable")
    return escape(text.translate(_DASH_TRANSLATION)).replace("\n", " ")


def _brief(value, limit: int) -> str:
    text = str(value if value not in (None, "") else "Unavailable").strip()
    if len(text) > limit:
        text = text[:limit].rsplit(" ", 1)[0].rstrip(" ,;:-") + "..."
    return _safe(text)


def _link(label: str, url: str) -> str:
    if not isinstance(url, str) or not url.startswith(("https://", "http://")):
        return ""
    return _safe(label)


def _sources(items) -> str:
    if not isinstance(items, list):
        return ""
    links = [_link(item.get("label", item.get("source", "Source")), item.get("url", "")) for item in items if isinstance(item, dict)]
    return "Sources: " + "; ".join(x for x in links if x) if any(links) else "Sources unavailable"


def _section(title: str, story: list):
    story.append(Paragraph(_safe(title.upper()), HEADING))


def _weather(report: dict, story: list):
    _section("Weather", story)
    weather = report.get("weather", [])
    if not isinstance(weather, list):
        weather = []
    for place in weather[:2]:
        if not isinstance(place, dict):
            continue
        story.append(Paragraph(_safe(place.get("location", "Location")), ITEM_HEAD))
        line = (
            f"High/low: {_safe(place.get('high'))} / {_safe(place.get('low'))} · "
            f"{_brief(place.get('conditions'), 70)}<br/>"
            f"Precipitation: {_brief(place.get('precipitation'), 70)} · Wind: {_brief(place.get('wind'), 45)}<br/>"
            f"Sunrise/sunset: {_safe(place.get('sunrise'))} / {_safe(place.get('sunset'))}<br/>"
            f"Hourly: {_brief(place.get('hourly'), 100)}<br/>"
            f"Plan: {_brief(place.get('recommendation'), 75)}"
        )
        story.append(Paragraph(line, BODY))
        if place.get("sources"):
            story.append(Paragraph(_sources(place["sources"]), SMALL))


def _news(report: dict, story: list):
    items = report.get("news", [])
    groups = [
        ("National & International", {"National", "International"}),
        ("Raleigh & Triangle", {"Triangle", "Raleigh", "Local"}),
        ("Business & Technology", {"Business", "Technology", "Economic"}),
    ]
    if not isinstance(items, list):
        items = []
    remaining = items[:]
    for title, categories in groups:
        selected = [x for x in remaining if isinstance(x, dict) and x.get("section") in categories]
        if not selected:
            continue
        _section(title, story)
        for item in selected:
            remaining.remove(item)
            story.append(Paragraph(_brief(item.get("headline"), 85), ITEM_HEAD))
            story.append(Paragraph(f"{_brief(item.get('summary'), 100)} <i>{_safe(item.get('date'))}; {_safe(item.get('kind'))}.</i>", BODY))
            source = _link(item.get("source", "Source"), item.get("url", ""))
            story.append(Paragraph("Source: " + source if source else "Source unavailable", SMALL))
    if remaining:
        _section("More News", story)
        for item in remaining:
            if not isinstance(item, dict):
                continue
            story.append(Paragraph(_brief(item.get("headline"), 85), ITEM_HEAD))
            story.append(Paragraph(f"{_brief(item.get('summary'), 100)} <i>{_safe(item.get('date'))}; {_safe(item.get('kind'))}.</i>", BODY))
            source = _link(item.get("source", "Source"), item.get("url", ""))
            story.append(Paragraph("Source: " + source if source else "Source unavailable", SMALL))


def _markets(report: dict, story: list):
    data = report.get("markets", {})
    if not isinstance(data, dict):
        data = {}
    _section("Markets", story)
    story.append(Paragraph(f"Status: {_safe(data.get('market_status'))}. Retrieved: {_safe(data.get('retrieved_at'))}.", BODY))
    for label, key in (("Live / intraday", "live_values"), ("Latest completed close", "latest_close")):
        values = data.get(key, [])
        if not isinstance(values, list):
            values = []
        if not values:
            continue
        if key == "live_values":
            available = [
                value for value in values[:3]
                if isinstance(value, dict) and value.get("value") not in (None, "", "unavailable")
            ]
            if not available:
                story.append(Paragraph(f"{label}: unavailable (market closed).", BODY))
                continue
            names = {
                "S&P 500 (^GSPC)": "S&P 500",
                "Nasdaq Composite (^IXIC)": "Nasdaq",
                "Dow Jones Industrial Average (^DJI)": "Dow",
            }
            parts = [f"{names.get(value.get('index'), _brief(value.get('index'), 18))}: {_safe(value.get('value'))}" for value in available]
            story.append(Paragraph(f"{label}: " + "; ".join(parts), BODY))
            continue
        if key == "latest_close":
            short_names = {
                "S&P 500 (^GSPC)": "S&P 500",
                "Nasdaq Composite (^IXIC)": "Nasdaq",
                "Dow Jones Industrial Average (^DJI)": "Dow",
            }
            parts = []
            for value in values[:3]:
                if not isinstance(value, dict):
                    continue
                name = short_names.get(value.get("index"), _brief(value.get("index"), 18))
                parts.append(f"{name}: {_safe(value.get('value'))} ({_safe(value.get('change_percent'))})")
            close_date = _safe(values[0].get("date")) if isinstance(values[0], dict) else ""
            if parts:
                story.append(Paragraph(f"<b>{label} ({close_date}):</b> " + "; ".join(parts), BODY))
            continue
        story.append(Paragraph(label, ITEM_HEAD))
        for value in values[:3]:
            if isinstance(value, dict):
                fields = ("index", "value", "change_percent", "date")
                story.append(Paragraph(" · ".join(f"{_safe(key.replace('_', ' '))}: {_safe(value[key])}" for key in fields if key in value), BODY))
    for key, label in (("notable_moves", "Notable moves"), ("economic_developments", "Economy")):
        if data.get(key):
            story.append(Paragraph(f"<b>{label}:</b> {_brief(data[key], 80)}", BODY))


def _week(report: dict, story: list):
    _section("This Week", story)
    events = report.get("this_week", [])
    if isinstance(events, list):
        for item in events[:8]:
            if not isinstance(item, dict):
                continue
                source = _link(item.get("source", "Source"), item.get("url", ""))
                source_text = f" · {source}" if source else ""
                story.append(Paragraph(f"<b>{_safe(item.get('date'))} {_safe(item.get('time_and_zone'))}:</b> {_brief(item.get('event'), 120)}{source_text}", BODY))
            story.append(Paragraph(f"Calendar: {_brief(report.get('calendar_note', 'Unavailable'), 100)}", SMALL))


def _sports(report: dict, story: list):
    data = report.get("sports", {})
    if not isinstance(data, dict):
        data = {}
    _section("Sports", story)
    games = data.get("nba_games", [])
    if isinstance(games, list):
        if not games:
            story.append(Paragraph(_brief(data.get("note", "No NBA games or verified recaps available."), 140), BODY))
        for game in games[:6]:
            if not isinstance(game, dict):
                continue
            recap = _link("Official recap", game.get("recap_url", ""))
            story.append(Paragraph(f"<b>{_brief(game.get('matchup'), 70)}: {_brief(game.get('score'), 40)}.</b> {_brief(game.get('takeaway'), 100)} {recap}", BODY))
    if data.get("nc_state"):
        story.append(Paragraph(f"<b>NC State:</b> {_brief(data['nc_state'], 180)}", BODY))
    if data.get("other_major"):
        story.append(Paragraph(f"<b>Other:</b> {_brief(data['other_major'], 140)}", BODY))
    if data.get("sources"):
        story.append(Paragraph(_sources(data["sources"]), SMALL))


def _header(canvas, doc):
    canvas.saveState()
    width, height = letter
    canvas.setFillColor(colors.black)
    canvas.setFont("Helvetica-Bold", 25)
    canvas.drawCentredString(width / 2, height - 34, "THE MORNING EDITION")
    canvas.setFont("Helvetica", 10)
    canvas.drawCentredString(width / 2, height - 50, doc.edition_label)
    canvas.setLineWidth(0.7)
    canvas.line(0.48 * inch, height - 58, width - 0.48 * inch, height - 58)
    canvas.setFont("Helvetica", 10)
    canvas.drawRightString(width - 0.48 * inch, 0.25 * inch, f"{doc.page}")
    if doc.page == 2:
        canvas.setFont("Helvetica-Bold", 10.5)
        canvas.drawString(0.5 * inch, 1.7 * inch, "JOURNAL")
        prompt = doc.journal_prompt or "What is one meaningful thing you want to focus on today, and why?"
        prompt_paragraph = Paragraph(_safe(prompt), BODY)
        prompt_paragraph.wrapOn(canvas, letter[0] - 1 * inch, 0.3 * inch)
        prompt_paragraph.drawOn(canvas, 0.5 * inch, 1.38 * inch)
        canvas.setLineWidth(0.4)
        for y in (1.13, 0.91, 0.69, 0.47, 0.25):
            canvas.line(0.5 * inch, y * inch, width - 0.5 * inch, y * inch)
    canvas.restoreState()


def create_pdf(report: dict, output_path: str) -> dict:
    buffer = io.BytesIO()
    doc = BaseDocTemplate(
        buffer,
        pagesize=letter,
        leftMargin=0.48 * inch,
        rightMargin=0.48 * inch,
        topMargin=0.9 * inch,
        bottomMargin=0.42 * inch,
        title="The Morning Edition",
        author="Morning Edition",
    )
    doc.edition_label = report.get("edition_label", report.get("edition_date", ""))
    doc.journal_prompt = re.sub(r"\s+", " ", str(report.get("journal_prompt", ""))).strip()
    width = letter[0] - 0.96 * inch
    gap = 0.22 * inch
    col_width = (width - gap) / 2
    left_x = 0.48 * inch
    right_x = left_x + col_width + gap
    first_bottom, second_bottom = 0.42 * inch, 1.75 * inch
    first_height, second_height = letter[1] - 0.9 * inch - first_bottom, letter[1] - 0.9 * inch - second_bottom
    first_frames = [
        Frame(left_x, first_bottom, col_width, first_height, leftPadding=0, rightPadding=2, topPadding=0, bottomPadding=0, id="p1l"),
        Frame(right_x, first_bottom, col_width, first_height, leftPadding=2, rightPadding=0, topPadding=0, bottomPadding=0, id="p1r"),
    ]
    second_frames = [
        Frame(left_x, second_bottom, col_width, second_height, leftPadding=0, rightPadding=2, topPadding=0, bottomPadding=0, id="p2l"),
        Frame(right_x, second_bottom, col_width, second_height, leftPadding=2, rightPadding=0, topPadding=0, bottomPadding=0, id="p2r"),
    ]
    doc.addPageTemplates([
        PageTemplate(id="first", frames=first_frames, onPage=_header),
        PageTemplate(id="second", frames=second_frames, onPage=_header),
    ])
    story = []
    _weather(report, story)
    _news(report, story)
    _markets(report, story)
    from reportlab.platypus import NextPageTemplate
    story.extend([NextPageTemplate("second"), PageBreak()])
    _week(report, story)
    _sports(report, story)
    _section("Daily Learning", story)
    learning = report.get("learning", {})
    if isinstance(learning, dict):
        story.append(Paragraph(f"<b>{_brief(learning.get('topic'), 70)}:</b> {_brief(learning.get('text'), 300)}", BODY))
    _section("Today's Suggestion", story)
    story.append(Paragraph(_brief(report.get("suggestion"), 180), BODY))
    doc.build(story)
    pdf_bytes = buffer.getvalue()
    reader = PdfReader(io.BytesIO(pdf_bytes))
    if len(reader.pages) != 2:
        raise RuntimeError(f"PDF layout produced {len(reader.pages)} pages; exactly two are required")
    for page in reader.pages:
        box = page.mediabox
        if abs(float(box.width) - 612) > 0.5 or abs(float(box.height) - 792) > 0.5:
            raise RuntimeError("PDF page size is not US Letter portrait")
    with open(output_path, "wb") as file:
        file.write(pdf_bytes)
    return {"pages": 2, "page_size": "US Letter portrait", "body_font_pt": 10.5, "bytes": len(pdf_bytes)}
