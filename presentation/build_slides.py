"""Round 1 pitch: one direct message per slide."""

from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(__file__).resolve().parent / "round1_presentation.pptx"
NAVY = RGBColor(0x12, 0x2B, 0x3A)
TEAL = RGBColor(0x1B, 0x6B, 0x93)
GOLD = RGBColor(0xC4, 0x8A, 0x2B)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
INK = RGBColor(0x1A, 0x1A, 0x1A)
MUTED = RGBColor(0x5A, 0x64, 0x6A)
TOTAL = 8


def _blank(prs: Presentation):
    return prs.slides.add_slide(prs.slide_layouts[6])


def _bar(slide, color=NAVY):
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.14))
    shape.fill.solid()
    shape.fill.fore_color.rgb = color
    shape.line.fill.background()


def _footer(slide, n: int):
    box = slide.shapes.add_textbox(Inches(0.55), Inches(7.18), Inches(12.2), Inches(0.25))
    p = box.text_frame.paragraphs[0]
    p.text = f"QuoteGround  ·  Round 1  ·  {n}/{TOTAL}"
    p.font.size = Pt(11)
    p.font.color.rgb = MUTED
    p.font.name = "Calibri"


def _textbox(slide, left, top, width, height, text, size, color, bold=False, align=PP_ALIGN.LEFT):
    box = slide.shapes.add_textbox(left, top, width, height)
    tf = box.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = text
    p.font.size = Pt(size)
    p.font.bold = bold
    p.font.color.rgb = color
    p.font.name = "Calibri"
    p.alignment = align
    return tf


def _lines(slide, left, top, width, height, lines: list[str], size=22):
    box = slide.shapes.add_textbox(left, top, width, height)
    tf = box.text_frame
    tf.word_wrap = True
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = line
        p.font.size = Pt(size)
        p.font.color.rgb = INK
        p.font.name = "Calibri"
        p.space_after = Pt(14)


def _notes(slide, text: str):
    slide.notes_slide.notes_text_frame.text = text


def _picture(slide, path: Path, left, top, width, height):
    if path.exists():
        try:
            slide.shapes.add_picture(str(path), left, top, width, height)
            return True
        except Exception:
            pass
    box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height)
    box.fill.solid()
    box.fill.fore_color.rgb = RGBColor(0xEE, 0xF2, 0xF4)
    box.line.color.rgb = TEAL
    tf = box.text_frame
    tf.word_wrap = True
    tf.auto_size = None
    try:
        tf.paragraphs[0].alignment = PP_ALIGN.CENTER
        box.text_frame.paragraphs[0].space_before = Pt(80)
    except Exception:
        pass
    p = tf.paragraphs[0]
    p.text = f"Add {path.name}"
    p.font.size = Pt(14)
    p.font.color.rgb = MUTED
    p.alignment = PP_ALIGN.CENTER
    return False


def build() -> None:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    charts = ROOT / "charts"
    shots = ROOT / "n8n" / "screenshots"
    named = {p.stem.upper(): p for p in list(shots.glob("*.png")) + list(shots.glob("*.jpg"))}
    shot_01 = named.get("RFQ-01") or named.get("RFQ01") or shots / "RFQ-01.png"
    shot_05 = named.get("RFQ-05") or named.get("RFQ05") or shots / "RFQ-05.png"
    for p in shots.glob("*.png"):
        u = p.stem.upper()
        if "01" in u and shot_01.name == "RFQ-01.png" and not shot_01.exists():
            shot_01 = p
        if "05" in u and shot_05.name == "RFQ-05.png" and not shot_05.exists():
            shot_05 = p

    # 1
    s = _blank(prs)
    bg = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(7.5))
    bg.fill.solid()
    bg.fill.fore_color.rgb = NAVY
    bg.line.fill.background()
    _textbox(s, Inches(0.7), Inches(2.05), Inches(12), Inches(0.9), "QuoteGround", 48, WHITE, bold=True)
    _textbox(
        s,
        Inches(0.7),
        Inches(3.05),
        Inches(12),
        Inches(1.2),
        "We only quote what the ERP can prove.",
        28,
        GOLD,
        bold=True,
    )
    _textbox(
        s,
        Inches(0.7),
        Inches(4.4),
        Inches(12),
        Inches(1.4),
        "Nuno Almeida  ·  Ironhack Round 1\nPitch to Chleo  ·  wholesale  ·  ~280 people",
        18,
        WHITE,
    )
    _notes(s, "Name the product. Human still sends. Chleo is the school CEO persona.")

    # 2
    s = _blank(prs)
    _bar(s)
    _textbox(s, Inches(0.55), Inches(0.4), Inches(12.2), Inches(1.1), "The AI drafts. Sales sends. Nothing invented.", 28, NAVY, bold=True)
    _lines(
        s,
        Inches(0.55),
        Inches(1.7),
        Inches(12.2),
        Inches(5.0),
        [
            "1. Read the RFQ.",
            "2. Pull item, price, stock, lead time from Business Central.",
            "3. Put a source on every number.",
            "4. If the fact is missing — stop. Do not invent a part.",
            "5. A person reviews and sends.",
        ],
        size=24,
    )
    _footer(s, 2)
    _notes(s, "This is the answer to “what is the AI?” Demo is CRONUS. Electrical catalogue later. Same connector.")

    # 3
    s = _blank(prs)
    _bar(s)
    _textbox(s, Inches(0.55), Inches(0.32), Inches(12.2), Inches(0.7), "The buyer has already chosen.", 26, NAVY, bold=True)
    _picture(s, charts / "01_quote_speed_gap.png", Inches(0.7), Inches(1.1), Inches(12.0), Inches(5.55))
    _footer(s, 3)
    _notes(s, "Four-hour buyer window vs 24–72 hour quotes. Industry figures, not Chleo’s stopwatch.")

    # 4
    s = _blank(prs)
    _bar(s)
    _textbox(s, Inches(0.45), Inches(0.28), Inches(6.2), Inches(0.55), "Speed and accuracy win orders.", 20, NAVY, bold=True)
    _textbox(s, Inches(6.85), Inches(0.28), Inches(6.0), Inches(0.55), "Quoting is eating selling time.", 20, NAVY, bold=True)
    _picture(s, charts / "02_quote_conversion_band.png", Inches(0.35), Inches(0.95), Inches(6.3), Inches(5.7))
    _picture(s, charts / "03_sales_time_split.png", Inches(6.75), Inches(0.95), Inches(6.2), Inches(5.7))
    _footer(s, 4)
    _notes(s, "20–35% conversion band. About 29% of time is selling. Do not promise a win-rate lift.")

    # 5
    s = _blank(prs)
    _bar(s)
    _textbox(s, Inches(0.45), Inches(0.28), Inches(6.2), Inches(0.55), "Wrong quotes already cost money.", 20, NAVY, bold=True)
    _textbox(s, Inches(6.85), Inches(0.28), Inches(6.0), Inches(0.55), "You already pay for this time.", 20, NAVY, bold=True)
    _picture(s, charts / "04_quote_error_volume.png", Inches(0.35), Inches(0.95), Inches(6.3), Inches(5.7))
    _picture(s, charts / "05_quoting_capacity_cost.png", Inches(6.75), Inches(0.95), Inches(6.2), Inches(5.7))
    _footer(s, 5)
    _notes(s, "Say once: labelled scenario, not her ERP. ~€171k errors, ~€116k quoting time.")

    # 6
    s = _blank(prs)
    _bar(s)
    _textbox(s, Inches(0.55), Inches(0.32), Inches(12.2), Inches(0.65), "Draft when we have the item. Refuse when we do not.", 24, NAVY, bold=True)
    _picture(s, shot_01, Inches(0.35), Inches(1.05), Inches(6.3), Inches(5.55))
    _picture(s, shot_05, Inches(6.75), Inches(1.05), Inches(6.2), Inches(5.55))
    _textbox(s, Inches(0.4), Inches(6.65), Inches(12.5), Inches(0.35), "Left: RFQ-01 quoted.   Right: RFQ-05 stopped — no fake SKU.", 14, MUTED)
    _footer(s, 6)
    _notes(s, "Prefer live n8n. CRONUS proves the connector. Furniture is not Chleo’s catalogue.")

    # 7
    s = _blank(prs)
    _bar(s)
    _textbox(s, Inches(0.55), Inches(0.4), Inches(12.2), Inches(0.9), "If it invents a spec, it fails.", 28, NAVY, bold=True)
    _lines(
        s,
        Inches(0.55),
        Inches(1.55),
        Inches(12.2),
        Inches(5.0),
        [
            "Pass: every number has a source. Price and stock match the item.",
            "Fail: invented SKU, rating, or price.",
            "Honesty tests: IP65 on a desk. Unknown 4000-S. Fake furniture kit.",
            "Six CRONUS cases passed in Python. LangSmith is Round 2.",
        ],
        size=24,
    )
    _footer(s, 7)
    _notes(s, "C1–C4 must pass. Be honest if n8n refuse text was empty — status was still refuse.")

    # 8
    s = _blank(prs)
    _bar(s, GOLD)
    _textbox(s, Inches(0.55), Inches(0.4), Inches(12.2), Inches(0.9), "Pilot one product family. Not a go-live.", 28, NAVY, bold=True)
    _lines(
        s,
        Inches(0.55),
        Inches(1.55),
        Inches(12.2),
        Inches(5.0),
        [
            "About €45k to a 60-day pilot. About €400 a month to run.",
            "We will not book extra wins until the pilot measures them.",
            "Ask: one family, one sales pod.",
            "Keep mid-market BC-first — or narrow to the compatibility check?",
        ],
        size=24,
    )
    _footer(s, 8)
    _notes(s, "Stop. Take feedback.")

    dest = OUT
    try:
        prs.save(dest)
    except PermissionError:
        dest = OUT.with_name("round1_presentation_v2.pptx")
        prs.save(dest)
    print("wrote", dest)


if __name__ == "__main__":
    build()
