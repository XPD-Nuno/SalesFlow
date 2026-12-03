"""Outlook-compatible HTML for the internal sales-review email."""

from __future__ import annotations

import html
from decimal import Decimal, InvalidOperation

from poc.item_pictures import content_id_for

CUSTOMER_SUBJECT = "Your requested quotation"

# Outlook-safe palette (inline only; no flex/grid).
NAVY = "#1B3A4B"
NAVY_DARK = "#12262F"
GOLD = "#C4A35A"
OFFWHITE = "#F7F5F2"
WHITE = "#FFFFFF"
INK = "#1F2933"
MUTED = "#5C6B73"
LINE = "#D9E0E6"
ROW_ALT = "#F3F6F8"
WARN_BG = "#F8F1E3"
WARN_BORDER = "#C4A35A"
PLACEHOLDER_BG = "#EEF1F4"


def _esc(value: object) -> str:
    return html.escape("" if value is None else str(value), quote=True)


def _money(amount: object, currency: object) -> str:
    code = _esc(currency or "")
    try:
        number = Decimal(str(amount))
        formatted = f"{number:,.2f}"
    except (InvalidOperation, ValueError, TypeError):
        formatted = _esc(amount)
    if code:
        return f"{code} {formatted}"
    return formatted


def _qty(value: object) -> str:
    if value is None or value == "":
        return ""
    try:
        number = Decimal(str(value))
        if number == number.to_integral():
            return str(int(number))
        return f"{number}"
    except (InvalidOperation, ValueError, TypeError):
        return _esc(value)


def _clean_exceptions(exceptions: list[str] | None) -> list[str]:
    out = []
    for item in exceptions or []:
        text = str(item).strip()
        if not text:
            continue
        if text.lower() in {"none recorded", "none recorded."}:
            continue
        out.append(text)
    return out


def _td(content: str, *, align: str = "left", extra: str = "") -> str:
    return (
        f'<td align="{align}" valign="middle" style="padding:10px 12px;border-bottom:1px solid {LINE};'
        f'font-family:Arial,Helvetica,sans-serif;font-size:14px;color:{INK};{extra}">{content}</td>'
    )


def _picture_cell(line: dict) -> str:
    pic = line.get("picture") or {}
    item = str(line.get("item_id") or "")
    inner: str
    if pic.get("status") == "available" and pic.get("jpeg_bytes"):
        cid = _esc(pic.get("content_id") or content_id_for(item))
        inner = (
            f'<img src="cid:{cid}" width="56" height="56" alt="" border="0" '
            'style="display:block;width:56px;height:56px;border:0;" />'
        )
    else:
        inner = (
            f'<span style="font-family:Arial,Helvetica,sans-serif;font-size:11px;line-height:1.2;color:{MUTED};">'
            "No image</span>"
        )
    return (
        f'<table role="presentation" cellpadding="0" cellspacing="0" width="56" height="56" '
        f'style="width:56px;height:56px;background-color:{PLACEHOLDER_BG};border:1px solid {LINE};">'
        f'<tr><td align="center" valign="middle" width="56" height="56" bgcolor="{PLACEHOLDER_BG}" '
        f'style="width:56px;height:56px;background-color:{PLACEHOLDER_BG};">{inner}</td></tr></table>'
    )


def customer_quotation_html(*, customer_name: str, lines: list[dict]) -> str:
    name = _esc(customer_name or "there")
    rows = []
    for index, line in enumerate(lines):
        bg = WHITE if index % 2 == 0 else ROW_ALT
        item = _esc(line.get("item_id"))
        desc = _esc(line.get("description") or "")
        item_block = f'<strong style="color:{NAVY};">{item}</strong>'
        if desc:
            item_block += f'<br /><span style="font-size:12px;color:{MUTED};">{desc}</span>'
        rows.append(
            f'<tr style="background-color:{bg};">'
            f'<td align="center" valign="middle" width="72" style="padding:10px 8px;border-bottom:1px solid {LINE};">{_picture_cell(line)}</td>'
            f'{_td(item_block)}'
            f'{_td(_esc(_qty(line.get("qty"))), align="right", extra="white-space:nowrap;")}'
            f'{_td(_money(line.get("unit_price"), line.get("currency_code")), align="right", extra="white-space:nowrap;")}'
            f'{_td(_esc(line.get("inventory")), align="right", extra="white-space:nowrap;")}'
            "</tr>"
        )
    head = (
        f'<th align="left" style="padding:10px 8px;background-color:{NAVY};color:{WHITE};'
        f'font-family:Arial,Helvetica,sans-serif;font-size:11px;letter-spacing:0.04em;text-transform:uppercase;font-weight:normal;">Picture</th>'
        f'<th align="left" style="padding:10px 12px;background-color:{NAVY};color:{WHITE};'
        f'font-family:Arial,Helvetica,sans-serif;font-size:11px;letter-spacing:0.04em;text-transform:uppercase;font-weight:normal;">Item</th>'
        f'<th align="right" style="padding:10px 12px;background-color:{NAVY};color:{WHITE};'
        f'font-family:Arial,Helvetica,sans-serif;font-size:11px;letter-spacing:0.04em;text-transform:uppercase;font-weight:normal;">Quantity</th>'
        f'<th align="right" style="padding:10px 12px;background-color:{NAVY};color:{WHITE};'
        f'font-family:Arial,Helvetica,sans-serif;font-size:11px;letter-spacing:0.04em;text-transform:uppercase;font-weight:normal;">Unit price</th>'
        f'<th align="right" style="padding:10px 12px;background-color:{NAVY};color:{WHITE};'
        f'font-family:Arial,Helvetica,sans-serif;font-size:11px;letter-spacing:0.04em;text-transform:uppercase;font-weight:normal;">Availability</th>'
    )
    table = (
        '<table role="presentation" cellpadding="0" cellspacing="0" width="100%" '
        f'style="border-collapse:collapse;border:1px solid {LINE};">'
        f"<thead><tr>{head}</tr></thead><tbody>{''.join(rows)}</tbody></table>"
    )
    return (
        f'<table role="presentation" cellpadding="0" cellspacing="0" width="100%" style="font-family:Arial,Helvetica,sans-serif;">'
        f'<tr><td style="font-size:18px;font-weight:bold;color:{NAVY};padding:0 0 12px 0;">{_esc(CUSTOMER_SUBJECT)}</td></tr>'
        f'<tr><td style="font-size:14px;line-height:1.5;color:{INK};padding:0 0 8px 0;">Hi {name},</td></tr>'
        f'<tr><td style="font-size:14px;line-height:1.5;color:{INK};padding:0 0 16px 0;">'
        "Thank you for contacting us. Please find the requested information below.</td></tr>"
        f"<tr><td>{table}</td></tr>"
        f'<tr><td style="font-size:14px;line-height:1.5;color:{INK};padding:16px 0 8px 0;">'
        "The delivery date is not confirmed yet and will need to be agreed before the order is completed.</td></tr>"
        f'<tr><td style="font-size:14px;line-height:1.5;color:{INK};padding:0 0 8px 0;">'
        "Please let me know if you have any questions or would like us to proceed.</td></tr>"
        f'<tr><td style="font-size:14px;line-height:1.5;color:{INK};padding:0 0 12px 0;">Thank you!</td></tr>'
        f'<tr><td style="font-size:11px;line-height:1.4;color:{MUTED};padding:0;">'
        "Product pictures are visual context only. They are not evidence of item number, price, availability, or specification. "
        "Those values come only from the verified live catalogue lines in this draft.</td></tr>"
        "</table>"
    )


def _section_title(text: str) -> str:
    return (
        f'<td style="padding:20px 0 8px 0;font-family:Arial,Helvetica,sans-serif;font-size:11px;'
        f'letter-spacing:0.08em;text-transform:uppercase;color:{MUTED};font-weight:bold;">{_esc(text)}</td>'
    )


def _br_text(value: str) -> str:
    return "<br />".join(_esc(part) for part in str(value).splitlines())


def _meta_row(label: str, value: str, *, raw_html: bool = False) -> str:
    content = value if raw_html else _br_text(value)
    return (
        "<tr>"
        f'<td width="140" valign="top" style="padding:6px 12px 6px 0;font-family:Arial,Helvetica,sans-serif;'
        f'font-size:12px;color:{MUTED};white-space:nowrap;">{_esc(label)}</td>'
        f'<td valign="top" style="padding:6px 0;font-family:Arial,Helvetica,sans-serif;font-size:13px;'
        f'line-height:1.45;color:{INK};">{content}</td>'
        "</tr>"
    )


def _request_summary_html(view: dict) -> str:
    rows = []
    extracted = view.get("extracted_lines") or []
    if extracted:
        lines = []
        for item in extracted:
            qty = item.get("qty")
            qty_bit = f" · qty {_esc(qty)}" if qty is not None and qty != "" else ""
            source = item.get("source") or ""
            source_bit = f'<br /><span style="font-size:11px;color:{MUTED};">{_esc(source)}</span>' if source else ""
            lines.append(
                f"<strong>{_esc(item.get('item'))}</strong>{qty_bit}{source_bit}<br /><br />"
            )
        rows.append(_meta_row("Extracted RFQ", "".join(lines), raw_html=True))
    if view.get("from"):
        rows.append(_meta_row("From", str(view["from"])))
    if view.get("sent"):
        rows.append(_meta_row("Sent", str(view["sent"])))
    if view.get("original_subject"):
        rows.append(_meta_row("Subject", str(view["original_subject"])))
    elif view.get("forwarded_subject"):
        rows.append(_meta_row("Forwarded as", str(view["forwarded_subject"])))
    if view.get("sales_note"):
        rows.append(_meta_row("Sales note", str(view["sales_note"])))
    if view.get("email_message"):
        rows.append(_meta_row("Message", str(view["email_message"])))
    if not rows:
        return ""
    return (
        f"<tr>{_section_title('Request')}</tr>"
        f'<tr><td style="padding:0 0 4px 0;font-family:Arial,Helvetica,sans-serif;font-size:11px;color:{MUTED};">'
        "Item numbers and quantities below are from the forwarded email or attachments. "
        "Prices and availability come only from live catalogue lookup.</td></tr>"
        f'<tr><td style="padding:8px 12px;background-color:{OFFWHITE};border-left:3px solid {GOLD};">'
        f'<table role="presentation" cellpadding="0" cellspacing="0" width="100%">{"".join(rows)}</table>'
        "</td></tr>"
    )


def internal_review_html(
    *,
    original_request: str,
    verified_lines: list[dict],
    exceptions: list[str],
    customer_html: str,
    attachment_notes: list[str] | None = None,
    request_view: dict | None = None,
) -> str:
    notes = _clean_exceptions(exceptions)
    notes_block = ""
    if notes:
        items = "".join(
            f'<tr><td style="padding:0 0 6px 0;font-family:Arial,Helvetica,sans-serif;font-size:13px;line-height:1.45;color:{INK};">'
            f"&bull; {_esc(item)}</td></tr>"
            for item in notes
        )
        notes_block = (
            f"<tr>{_section_title('Needs attention')}</tr>"
            f'<tr><td><table role="presentation" cellpadding="0" cellspacing="0" width="100%">{items}</table></td></tr>'
        )
    request_block = ""
    if request_view:
        request_block = _request_summary_html(request_view)
    else:
        request = (original_request or "").strip()
        if request:
            request_block = (
                f"<tr>{_section_title('Request')}</tr>"
                f'<tr><td style="padding:10px 12px;background-color:{OFFWHITE};border-left:3px solid {GOLD};'
                f'font-family:Arial,Helvetica,sans-serif;font-size:13px;line-height:1.5;color:{INK};white-space:pre-wrap;">'
                f"{_esc(request)}</td></tr>"
            )
    attach_block = ""
    attach_notes = [str(item).strip() for item in (attachment_notes or []) if str(item).strip()]
    if attach_notes:
        items = "".join(
            f'<tr><td style="padding:0 0 6px 0;font-family:Arial,Helvetica,sans-serif;font-size:12px;line-height:1.45;color:{MUTED};">'
            f"&bull; {_esc(item)}</td></tr>"
            for item in attach_notes
        )
        attach_block = (
            f"<tr>{_section_title('Attachments read')}</tr>"
            f'<tr><td style="padding:0 0 4px 0;font-family:Arial,Helvetica,sans-serif;font-size:11px;color:{MUTED};">'
            "Text from attachments is treated as an untrusted customer request. "
            "It is not evidence of price, availability, or specification.</td></tr>"
            f'<tr><td><table role="presentation" cellpadding="0" cellspacing="0" width="100%">{items}</table></td></tr>'
        )
    trace_rows = []
    for line in verified_lines or []:
        src = line.get("source")
        if not src:
            continue
        price = _money(line.get("unit_price"), line.get("currency_code"))
        avail = _esc(line.get("inventory"))
        desc = _esc(line.get("description") or "")
        desc_bit = f"<br /><span style=\"color:{MUTED};\">{desc}</span>" if desc else ""
        trace_rows.append(
            f'<tr><td style="padding:8px 0;font-family:Arial,Helvetica,sans-serif;font-size:12px;line-height:1.45;color:{INK};'
            f'border-bottom:1px solid {LINE};">'
            f"<strong>{_esc(line.get('item_id'))}</strong>{desc_bit}<br />"
            f"Unit price {price} · Availability {avail}<br />"
            f'<span style="font-size:11px;color:{MUTED};">Live BC source: {_esc(src)}</span>'
            f'<br /><span style="font-size:11px;color:{MUTED};">'
            "Evidence: live Business Central Item API. "
            "Not from the email, attachment, picture, or language model.</span>"
            "</td></tr>"
        )
    trace_block = ""
    if trace_rows:
        trace_block = (
            f"<tr>{_section_title('Traceability')}</tr>"
            f'<tr><td style="padding:0 0 4px 0;font-family:Arial,Helvetica,sans-serif;font-size:11px;color:{MUTED};">'
            "These commercial figures were retrieved from live Business Central after the item numbers were extracted. "
            "The language model cannot invent or change them.</td></tr>"
            f'<tr><td><table role="presentation" cellpadding="0" cellspacing="0" width="100%">{"".join(trace_rows)}</table></td></tr>'
        )
    return (
        '<!DOCTYPE html>'
        '<html lang="en"><head><meta http-equiv="Content-Type" content="text/html; charset=UTF-8" />'
        "<title>QuoteGround review</title></head>"
        f'<body style="margin:0;padding:0;background-color:{OFFWHITE};">'
        '<table role="presentation" cellpadding="0" cellspacing="0" width="100%" bgcolor="#F7F5F2" style="background-color:#F7F5F2;">'
        "<tr><td align=\"center\" style=\"padding:24px 12px;\">"
        '<table role="presentation" cellpadding="0" cellspacing="0" width="640" style="width:640px;max-width:640px;">'
        f'<tr><td bgcolor="{NAVY}" style="background-color:{NAVY};padding:18px 24px;">'
        '<table role="presentation" width="100%" cellpadding="0" cellspacing="0"><tr>'
        f'<td style="font-family:Arial,Helvetica,sans-serif;font-size:18px;color:{WHITE};font-weight:bold;">QuoteGround</td>'
        f'<td align="right" style="font-family:Arial,Helvetica,sans-serif;font-size:11px;letter-spacing:0.08em;'
        f'text-transform:uppercase;color:{GOLD};">Internal review</td>'
        "</tr></table></td></tr>"
        f'<tr><td bgcolor="{WHITE}" style="background-color:{WHITE};padding:20px 24px 8px 24px;">'
        f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="border:1px solid {WARN_BORDER};background-color:{WARN_BG};">'
        f'<tr><td style="padding:12px 14px;font-family:Arial,Helvetica,sans-serif;font-size:13px;line-height:1.45;color:{NAVY_DARK};">'
        "<strong>Draft for sales review — not sent to the customer.</strong><br />"
        "QuoteGround has not emailed the customer and has not created a sales quote. "
        "Copy the suggested reply below only after you have checked the figures."
        "</td></tr></table></td></tr>"
        f'<tr><td bgcolor="{WHITE}" style="background-color:{WHITE};padding:8px 24px 24px 24px;">'
        "<table role=\"presentation\" width=\"100%\" cellpadding=\"0\" cellspacing=\"0\">"
        f"{request_block}{attach_block}{notes_block}"
        f"<tr>{_section_title('Suggested customer reply')}</tr>"
        f'<tr><td style="padding:4px 0 6px 0;font-family:Arial,Helvetica,sans-serif;font-size:12px;color:{MUTED};">'
        "Copy this block into your own message to the customer if you are happy with it.</td></tr>"
        f'<tr><td style="padding:16px 18px;border:1px solid {LINE};background-color:{WHITE};">{customer_html}</td></tr>'
        f"{trace_block}"
        "</table></td></tr>"
        f'<tr><td bgcolor="{NAVY_DARK}" style="background-color:{NAVY_DARK};padding:12px 24px;'
        f'font-family:Arial,Helvetica,sans-serif;font-size:11px;color:{GOLD};">'
        "QuoteGround sends this internal email only. A person must send any customer reply."
        "</td></tr>"
        "</table></td></tr></table></body></html>"
    )


def status_notice_html(*, heading: str, paragraphs: list[str]) -> str:
    blocks = "".join(
        f'<tr><td style="padding:0 0 12px 0;font-family:Arial,Helvetica,sans-serif;font-size:14px;line-height:1.5;color:{INK};">'
        f"{_esc(para)}</td></tr>"
        for para in paragraphs
        if str(para).strip()
    )
    return (
        '<!DOCTYPE html><html lang="en"><head><meta http-equiv="Content-Type" content="text/html; charset=UTF-8" /></head>'
        f'<body style="margin:0;padding:0;background-color:{OFFWHITE};">'
        '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" bgcolor="#F7F5F2">'
        '<tr><td align="center" style="padding:24px 12px;">'
        '<table role="presentation" width="640" cellpadding="0" cellspacing="0" style="width:640px;">'
        f'<tr><td bgcolor="{NAVY}" style="background-color:{NAVY};padding:18px 24px;font-family:Arial,Helvetica,sans-serif;'
        f'font-size:18px;color:{WHITE};font-weight:bold;">QuoteGround</td></tr>'
        f'<tr><td bgcolor="{WHITE}" style="background-color:{WHITE};padding:24px;">'
        "<table role=\"presentation\" width=\"100%\" cellpadding=\"0\" cellspacing=\"0\">"
        f'<tr><td style="padding:0 0 16px 0;font-family:Arial,Helvetica,sans-serif;font-size:16px;color:{NAVY};font-weight:bold;">'
        f"{_esc(heading)}</td></tr>{blocks}</table></td></tr>"
        f'<tr><td bgcolor="{NAVY_DARK}" style="background-color:{NAVY_DARK};padding:12px 24px;font-family:Arial,Helvetica,sans-serif;'
        f'font-size:11px;color:{GOLD};">Internal only. Nothing was sent to the customer.</td></tr>'
        "</table></td></tr></table></body></html>"
    )


def html_with_preview_images(markup: str, lines: list[dict]) -> str:
    """Replace cid: references with data URIs for a local browser preview only."""
    import base64

    out = markup
    for line in lines:
        pic = line.get("picture") or {}
        if pic.get("status") != "available" or not pic.get("jpeg_bytes"):
            continue
        item = str(line.get("item_id") or "item")
        cid = pic.get("content_id") or content_id_for(item)
        payload = base64.b64encode(pic["jpeg_bytes"]).decode("ascii")
        out = out.replace(f"cid:{cid}", f"data:image/jpeg;base64,{payload}")
    return out


def inline_attachments(lines: list[dict]) -> list[dict]:
    out = []
    for line in lines:
        pic = line.get("picture") or {}
        if pic.get("status") != "available" or not pic.get("jpeg_bytes"):
            continue
        item = str(line.get("item_id") or "item")
        cid = pic.get("content_id") or content_id_for(item)
        out.append(
            {
                "filename": f"{item}.jpg",
                "content_type": "image/jpeg",
                "content_bytes": pic["jpeg_bytes"],
                "content_id": cid,
                "is_inline": True,
            }
        )
    return out
