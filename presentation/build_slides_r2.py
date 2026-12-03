"""Round 2 12–15 minute deck (official structure)."""

from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

OUT = Path(__file__).resolve().parent / "round2_presentation.pptx"
NAVY = RGBColor(0x12, 0x2B, 0x3A)
GOLD = RGBColor(0xC4, 0x8A, 0x2B)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
INK = RGBColor(0x1A, 0x1A, 0x1A)
MUTED = RGBColor(0x5A, 0x64, 0x6A)
TOTAL = 10


def _blank(prs):
    return prs.slides.add_slide(prs.slide_layouts[6])


def _bar(slide):
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.14))
    shape.fill.solid()
    shape.fill.fore_color.rgb = NAVY
    shape.line.fill.background()


def _footer(slide, n: int):
    box = slide.shapes.add_textbox(Inches(0.55), Inches(7.18), Inches(12.2), Inches(0.25))
    p = box.text_frame.paragraphs[0]
    p.text = f"QuoteGround  ·  Round 2  ·  {n}/{TOTAL}"
    p.font.size = Pt(11)
    p.font.color.rgb = MUTED
    p.font.name = "Calibri"


def _title(slide, text: str):
    box = slide.shapes.add_textbox(Inches(0.55), Inches(0.35), Inches(12.2), Inches(0.7))
    p = box.text_frame.paragraphs[0]
    p.text = text
    p.font.size = Pt(26)
    p.font.bold = True
    p.font.color.rgb = NAVY
    p.font.name = "Calibri"


def _lines(slide, lines: list[str], top=1.2, size=20):
    box = slide.shapes.add_textbox(Inches(0.55), Inches(top), Inches(12.2), Inches(5.6))
    tf = box.text_frame
    tf.word_wrap = True
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = line
        p.font.size = Pt(size)
        p.font.color.rgb = INK
        p.font.name = "Calibri"
        p.space_after = Pt(12)


def _notes(slide, text: str):
    slide.notes_slide.notes_text_frame.text = text


def build() -> None:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    s = _blank(prs)
    bg = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(7.5))
    bg.fill.solid()
    bg.fill.fore_color.rgb = NAVY
    bg.line.fill.background()
    t = s.shapes.add_textbox(Inches(0.7), Inches(2.2), Inches(12), Inches(1))
    p = t.text_frame.paragraphs[0]
    p.text = "QuoteGround"
    p.font.size = Pt(44)
    p.font.bold = True
    p.font.color.rgb = WHITE
    t2 = s.shapes.add_textbox(Inches(0.7), Inches(3.3), Inches(12), Inches(2))
    tf = t2.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = "Cited RFQ drafts from live Business Central"
    p.font.size = Pt(24)
    p.font.color.rgb = GOLD
    p = tf.add_paragraph()
    p.text = "Nuno Almeida  ·  Inside-sales RFQ assistant  ·  Round 2 MVP"
    p.font.size = Pt(18)
    p.font.color.rgb = WHITE
    _notes(
        s,
        "KEEP same use case. Live BC + mailbox HITL. Not an ERP replacement. Human still sends.",
    )

    s = _blank(prs)
    _bar(s)
    _title(s, "Buyers decide before the quote exists")
    _lines(
        s,
        [
            "A typical RFQ still takes a day to three days.",
            "Buyers often pick a favourite in about four hours.",
            "Sales copies ERP into email. Wrong specs ship the wrong part.",
            "That is time and error cost already on the payroll.",
        ],
    )
    _footer(s, 2)
    _notes(s, "Problem slide. Peer feedback risk: wrong price/stock/spec damages trust.")

    s = _blank(prs)
    _bar(s)
    _title(s, "The AI drafts. BC proves. Sales sends.")
    _lines(
        s,
        [
            "Sales forwards an RFQ to the QuoteGround mailbox.",
            "Classify → extract request/attachments → live BC read → internal review email.",
            "If BC has no item, QuoteGround cannot quote. No invented SKU. No CSV on the live path.",
            "For inside sales — not an ERP replacement. Customer is never emailed automatically.",
        ],
    )
    _footer(s, 3)
    _notes(s, "Answer peer feedback: target user = inside sales; differentiation = fail-closed citations + HITL mailbox.")

    s = _blank(prs)
    _bar(s)
    _title(s, "Proven live mailbox path")
    _lines(
        s,
        [
            "Controlled live PDF test: items 1896-S and 1906-S from sample_rfq.pdf.",
            "Live BC: ATHENS Desk USD 1,000.80 / 510; Pedestal USD 433.60 / 508.",
            "Pictures displayed as visual context. Traceability cites live BC item ids.",
            "LLM drafts reply language; BC facts remain validated. Internal email only.",
        ],
    )
    _footer(s, 4)
    _notes(
        s,
        "Demo here. Backup video if live fails. Automated suite: pytest. n8n schedules POST /poll-once; Python quotes.",
    )

    s = _blank(prs)
    _bar(s)
    _title(s, "ROI is honest: time first, wins later")
    _lines(
        s,
        [
            "Build ~€45k. Run ~€400 / month.",
            "12 months, time-only: payback not yet. About −€21k net.",
            "36 months, time-only: about +€28k if 25% of quoting hours return.",
            "Error euros and win-rate are not booked until the pilot measures them.",
        ],
    )
    _footer(s, 5)
    _notes(s, "Peer ask: measure prep time and accuracy in the pilot. Do not invent conversion lifts.")

    s = _blank(prs)
    _bar(s)
    _title(s, "Top risks are manageable")
    _lines(
        s,
        [
            "Invented specs — retrieve or refuse; facts validated against BC.",
            "Customer send — QuoteGround emails only the forwarding sales rep.",
            "BC down — technical failure. CSV is not used on the live path.",
        ],
    )
    _footer(s, 6)
    _notes(s, "Do not read all risks. Point to roi_risk_assessment.md.")

    s = _blank(prs)
    _bar(s)
    _title(s, "Compliance: internal draft, not a black box")
    _lines(
        s,
        [
            "AI Act: internal HITL quoting — not Annex III on this scope. Not legal advice.",
            "GDPR: class data is synthetic. Production RFQ emails need a DPA and minimisation.",
            "This can be piloted because a human still owns the customer quote.",
            "Gap: lawyer review before real customer mailboxes in production.",
        ],
    )
    _footer(s, 7)
    _notes(s, "Complete: deployable as a pilot because HITL + retrieve-only + no customer auto-send.")

    s = _blank(prs)
    _bar(s)
    _title(s, "60-day pilot, then decide")
    _lines(
        s,
        [
            "One pod. One product family. Read-only BC. Dedicated mailbox.",
            "Success: cited drafts, zero invented SKUs on the gold set, time sample.",
            "Measure: prep time, accuracy, correct refusals. Stop if it invents prices.",
            "Automatic internal processing; never automatic customer send.",
        ],
    )
    _footer(s, 8)
    _notes(s, "Direct answer to Round 1 peer feedback: narrow scope + measurable outcomes.")

    s = _blank(prs)
    _bar(s)
    _title(s, "MVP: mailbox to internal review")
    _lines(
        s,
        [
            "Python pipeline + Graph mailbox + Streamlit/API harness.",
            "PDF/Word/Excel request text. Pictures visual-only. LLM optional.",
            "Every commercial figure cites live BC. Local audit keeps cited_items.",
        ],
    )
    _footer(s, 9)
    _notes(s, "Show internal email Traceability if time. Peer feedback wanted a working MVP — this is it.")

    s = _blank(prs)
    _bar(s)
    _title(s, "Ask: approve the 60-day pilot design")
    _lines(
        s,
        [
            "Value: faster cited drafts without invented parts.",
            "Compliance: human still sends to the customer.",
            "Next step: keep the mailbox poller running, one family, measure hours and refusals.",
        ],
    )
    _footer(s, 10)
    _notes(s, "Stop. Q&A. Backup recording if live Graph fails.")

    try:
        prs.save(OUT)
    except PermissionError:
        alt = OUT.with_name("round2_presentation_v2.pptx")
        prs.save(alt)
        print("wrote", alt)
        return
    print("wrote", OUT)


if __name__ == "__main__":
    build()
