"""Compose a new internal email to the forwarding sales rep only."""

from __future__ import annotations

from poc.policy import QUOTEGROUND_MARKER
from poc.quote_html import (
    customer_quotation_html,
    inline_attachments,
    internal_review_html,
    status_notice_html,
)
from poc.request_view import build_request_view


def internal_recipients(sales_rep: str) -> dict:
    to_addr = (sales_rep or "").strip().lower()
    return {"to": [to_addr] if to_addr else [], "cc": [], "bcc": []}


def assert_no_customer_recipients(envelope: dict, customer: str | None) -> None:
    bucket = [addr.lower() for addr in (envelope.get("to") or []) + (envelope.get("cc") or []) + (envelope.get("bcc") or [])]
    if customer and customer.lower() in bucket:
        raise ValueError("customer_must_not_be_a_recipient")


def subject_for(status: str, original_subject: str) -> str:
    original = (original_subject or "RFQ").replace("\n", " ").strip()[:120]
    mapping = {
        "ready_for_review": f"QuoteGround review: {original}",
        "cannot_quote": f"QuoteGround cannot quote: {original}",
        "not_rfq": f"QuoteGround not an RFQ: {original}",
        "unclear": f"QuoteGround manual review required: {original}",
        "technical_failure": f"QuoteGround technical failure: {original}",
    }
    return mapping.get(status, f"QuoteGround review: {original}")


def compose_internal_email(
    *,
    status: str,
    sales_rep: str,
    original_subject: str,
    original_request: str,
    verified_lines: list[dict] | None = None,
    exceptions: list[str] | None = None,
    customer_draft: str | None = None,
    stage: str | None = None,
    explanation: str | None = None,
    original_customer: str | None = None,
    attachment_notes: list[str] | None = None,
    request_view: dict | None = None,
) -> dict:
    envelope = internal_recipients(sales_rep)
    assert_no_customer_recipients(envelope, original_customer)
    body_parts: list[str] = []
    body_html = None
    attachments: list[dict] = []
    generated_draft = customer_draft
    view = request_view
    if status == "ready_for_review" and view is None:
        view = build_request_view(
            subject=original_subject,
            body=original_request or "",
            requested_lines=[
                {"item_number": line.get("item_id"), "quantity": line.get("qty")}
                for line in (verified_lines or [])
            ],
            original_customer=original_customer,
        )
    if status == "ready_for_review":
        generated_draft = customer_quotation_html(customer_name="there", lines=verified_lines or [])
        body_html = internal_review_html(
            original_request=original_request or "",
            verified_lines=verified_lines or [],
            exceptions=exceptions or [],
            customer_html=generated_draft,
            attachment_notes=attachment_notes or [],
            request_view=view,
        )
        attachments = inline_attachments(verified_lines or [])
    allow_customer_draft = status == "ready_for_review" and bool(generated_draft)

    if status == "ready_for_review":
        body_parts.append("INTERNAL WARNING: Editable draft for sales review. Not sent to the customer.")
        body_parts.append("")
        body_parts.append("Status: Draft quotation for sales review")
        body_parts.append("")
        body_parts.append("Request summary:")
        if view:
            if view.get("from"):
                body_parts.append(f"From: {view['from']}")
            if view.get("sent"):
                body_parts.append(f"Sent: {view['sent']}")
            if view.get("original_subject"):
                body_parts.append(f"Subject: {view['original_subject']}")
            if view.get("sales_note"):
                body_parts.append(f"Sales note: {view['sales_note']}")
            if view.get("email_message"):
                body_parts.append(f"Email message: {view['email_message']}")
            for item in view.get("extracted_lines") or []:
                body_parts.append(
                    f"- {item.get('item')} qty {item.get('qty')} ({item.get('source')})"
                )
        else:
            body_parts.append(original_request or "(none)")
        body_parts.append("")
        body_parts.append(
            "Verified catalogue facts from live Business Central "
            "(not from email, attachment, picture, or language model):"
        )
        for line in verified_lines or []:
            body_parts.append(
                f"- Qty {line.get('qty')}: {line.get('item_id')} | {line.get('description')} | "
                f"{line.get('unit_price')} {line.get('currency_code')} | inventory {line.get('inventory')} | "
                f"live BC source {line.get('source')}"
            )
        notes = [str(item).strip() for item in (exceptions or []) if str(item).strip() and str(item).strip().lower() not in {"none recorded", "none recorded."}]
        if notes:
            body_parts.append("")
            body_parts.append("Needs attention:")
            for item in notes:
                body_parts.append(f"- {item}")
        body_parts.append("")
        body_parts.append("Suggested customer subject: Your requested quotation")
        body_parts.append("Suggested customer reply is in the HTML part of this message (draft only, not sent).")
        body_parts.append("")
        body_parts.append(
            "Human-review warning: This draft has not been sent to the customer and has not created a BC sales quote. "
            "Verify all details before using it."
        )
    elif status == "cannot_quote":
        cannot_notes = exceptions or ["No item was verified from live BC."]
        body_parts.extend(
            [
                "Status: Cannot quote",
                "",
                "The customer request that was understood:",
                original_request or "(none)",
                "",
                "What BC could and could not verify:",
                *(f"- {item}" for item in cannot_notes),
                "",
                "Suggested next action: complete missing item numbers in BC or reply to the customer manually.",
                "No completed customer quotation was generated.",
            ]
        )
        body_html = status_notice_html(
            heading="Cannot quote",
            paragraphs=[
                original_request or "No request text was captured.",
                *[str(item) for item in cannot_notes],
                "Complete missing item numbers in Business Central or reply to the customer manually. No completed customer quotation was generated.",
            ],
        )
    elif status == "not_rfq":
        body_parts.extend(
            [
                "Status: Not an RFQ",
                "",
                explanation or "No quotation request was identified.",
                "No BC query was performed.",
                "No quote was generated.",
            ]
        )
        body_html = status_notice_html(
            heading="Not an RFQ",
            paragraphs=[
                explanation or "No quotation request was identified.",
                "No Business Central query was performed. No quote was generated.",
            ],
        )
    elif status == "unclear":
        body_parts.extend(
            [
                "Status: Manual review required",
                "",
                "The part of the message that appears relevant:",
                original_request or "(none)",
                "",
                explanation or "The request could not be isolated with certainty.",
                "No BC query was performed.",
                "No quote was generated.",
            ]
        )
        body_html = status_notice_html(
            heading="Manual review required",
            paragraphs=[
                original_request or "(none)",
                explanation or "The request could not be isolated with certainty.",
                "No Business Central query was performed. No quote was generated.",
            ],
        )
    else:
        body_parts.extend(
            [
                "Status: Technical failure",
                "",
                f"Processing stage that failed: {stage or 'unknown'}",
                explanation or "QuoteGround could not complete processing.",
                "No quote was generated.",
                "Safe next step: retry later or prepare the quotation manually in Business Central.",
            ]
        )
        body_html = status_notice_html(
            heading="Technical failure",
            paragraphs=[
                f"Processing stage that failed: {stage or 'unknown'}",
                explanation or "QuoteGround could not complete processing.",
                "No quote was generated. Retry later or prepare the quotation manually in Business Central.",
            ],
        )

    return {
        "to": envelope["to"],
        "cc": envelope["cc"],
        "bcc": envelope["bcc"],
        "subject": subject_for(status, original_subject),
        "body": "\n".join(body_parts),
        "body_html": body_html,
        "attachments": attachments,
        "headers": {"X-QuoteGround-Internal": "true"},
        "marker": QUOTEGROUND_MARKER,
        "customer_draft": generated_draft,
        "customer_draft_included": allow_customer_draft,
        "send_to_customer": False,
        "create_bc_sales_quote": False,
    }
