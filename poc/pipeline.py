"""QuoteGround live pipeline: classify → live BC only → internal review email. No CSV."""

from __future__ import annotations

from typing import Any, Callable

from poc.agent import DraftModelError, draft_quote
from poc.attachments import inspect_attachments
from poc.audit import append_audit, cited_items_from_retrieved
from poc.bc_client import BusinessCentralApiError, BusinessCentralClient, item_to_connector_row
from poc.bc_config import load_bc_environment
from poc.classify import classify_with_optional_llm
from poc.draft_validate import validate_draft
from poc.extract_rfq import extract_rfq, strip_unrelated
from poc.authz import build_authorisation_provider
from poc.intake import IncomingMessage, ProcessedStore, extract_original_customer, validate_intake
from poc.internal_email import compose_internal_email
from poc.policy import demo_sales_rep
from poc.request_view import build_request_view
from poc.send_guard import validate_outgoing


SOURCE_LIVE = "business_central:cronus"


def _row_unit_price(row: dict) -> float:
    for key in ("unit_price", "list_price", "list_price_eur"):
        if row.get(key) is not None:
            return float(row[key])
    return 0.0


def verified_lines_from_retrieved(retrieved: list[dict], extraction: dict) -> list[dict]:
    requested = extraction.get("requested_lines") or []
    verified = []
    for row in retrieved:
        qty = None
        for line in requested:
            if line.get("item_number") == row.get("sku"):
                qty = line.get("quantity")
        pic = dict(row.get("picture") or {})
        if pic.get("status") == "available" and pic.get("jpeg_bytes"):
            from poc.item_pictures import content_id_for

            pic["content_id"] = pic.get("content_id") or content_id_for(row["sku"])
        verified.append(
            {
                "qty": qty,
                "item_id": row.get("sku"),
                "description": row.get("description"),
                "unit_price": _row_unit_price(row),
                "currency_code": row.get("currency_code"),
                "inventory": row.get("stock_qty"),
                "source": f"{row.get('source_system')}:{row.get('source_id')}",
                "picture": pic,
            }
        )
    return verified


def facts_agent(retrieved: list[dict], extraction: dict, exceptions: list[str]) -> dict:
    """Structured lines from BC only. Used when the LLM is down or unusable."""
    lines = []
    for row in retrieved:
        qty = None
        for line in extraction.get("requested_lines") or []:
            if line.get("item_number") == row.get("sku"):
                qty = line.get("quantity")
        lines.append(
            {
                "item_id": row.get("sku") or row.get("item_id"),
                "qty": qty,
                "unit_price": _row_unit_price(row),
                "currency_code": row.get("currency_code"),
                "stock_qty": row.get("stock_qty"),
                "lead_time_days": row.get("lead_time_days"),
                "source": f"{row.get('source_system')}:{row.get('source_id')}",
            }
        )
    return {
        "status": "draft_with_exceptions" if exceptions else "draft",
        "exceptions": list(exceptions),
        "lines": lines,
        "llm_used": False,
    }


class TechnicalFailure(RuntimeError):
    def __init__(self, stage: str, explanation: str):
        super().__init__(explanation)
        self.stage = stage
        self.explanation = explanation


def lookup_live(item_numbers: list[str]) -> tuple[list[dict], str]:
    if not item_numbers:
        return [], "live_bc"
    env = load_bc_environment()
    client = BusinessCentralClient(env)
    company_id = client.resolve_company_id()
    currency, _src = client.resolve_currency_code(company_id)
    raw = client.search_items(company_id, numbers=item_numbers, display_contains=None)
    rows = [item_to_connector_row(item, SOURCE_LIVE, currency_code=currency) for item in raw]
    for row in rows:
        try:
            pic = client.get_item_picture(company_id, row["source_id"])
        except Exception:
            pic = {
                "status": "failed",
                "jpeg_bytes": None,
                "content_type": "image/jpeg",
                "reason": "technical_failure",
            }
        row["picture"] = pic
    by_sku = {row["sku"]: row for row in rows}
    return [by_sku[n] for n in item_numbers if n in by_sku], "live_bc"


def picture_failure_notes(retrieved: list[dict]) -> list[str]:
    """Non-blocking notes when a catalogue picture could not be loaded. Visual context only."""
    notes = []
    for row in retrieved or []:
        pic = row.get("picture") or {}
        if pic.get("status") != "failed":
            continue
        sku = row.get("sku") or row.get("item_id") or "item"
        reason = pic.get("reason") or "technical_failure"
        notes.append(
            f"Product picture for {sku} could not be loaded ({reason}). "
            "Quotation figures are unaffected; pictures are visual context only."
        )
    return notes


def _audit(message: IncomingMessage, **fields: Any) -> dict:
    return {
        "request_id": message.duplicate_key,
        "mailbox_message_id": message.mailbox_message_id or None,
        "sales_rep": message.sender_norm or None,
        "classification": fields.get("classification"),
        "bc_outcome": fields.get("bc_outcome"),
        "final_status": fields.get("final_status"),
        "internal_email_sent": fields.get("internal_email_sent", False),
        "error_category": fields.get("error_category"),
        "query_bc": fields.get("query_bc", False),
        "retrieval_source": fields.get("retrieval_source"),
        "llm_used": fields.get("llm_used"),
        "cited_items": fields.get("cited_items") or [],
    }


def _result(
    message: IncomingMessage,
    status: str,
    *,
    email: dict | None,
    query_bc: bool,
    retrieved: list | None = None,
    classification: dict | None = None,
    extraction: dict | None = None,
    error_category: str | None = None,
    bc_outcome: str | None = None,
    send_internal: bool = True,
    agent: dict | None = None,
    authorizer=None,
) -> dict:
    composed = email
    authz = authorizer or getattr(message, "_authorizer", None) or build_authorisation_provider()
    if send_internal and composed is None:
        composed = compose_internal_email(
            status=status if status in {"ready_for_review", "cannot_quote", "not_rfq", "unclear", "technical_failure"} else "technical_failure",
            sales_rep=message.sender_norm,
            original_subject=message.subject,
            original_request=(extraction or {}).get("cleaned_request") if extraction else message.body[:500],
            original_customer=message.original_customer_sender,
            explanation=error_category,
        )
    if send_internal and composed:
        try:
            from poc.internal_email import assert_no_customer_recipients

            assert_no_customer_recipients(composed, message.original_customer_sender)
            ok_send, send_reason = validate_outgoing(
                envelope=composed,
                authenticated_sender=message.sender_norm,
                original_customer=message.original_customer_sender,
                authorizer=authz,
            )
            if not ok_send:
                composed = None
                status = "internal_email_failed"
                send_internal = False
                error_category = send_reason
        except ValueError:
            composed = None
            status = "internal_email_failed"
            send_internal = False
            error_category = "recipient_guard"
    payload = {
        "state": status,
        "status": status,
        "query_bc": query_bc,
        "retrieved": retrieved or [],
        "retrieved_count": len(retrieved or []),
        "retrieval_source": "live_bc" if query_bc else None,
        "classification": classification,
        "extraction": extraction,
        "agent": agent,
        "internal_email": composed if send_internal else None,
        "human_must_review_before_send": True,
        "auto_send": False,
        "send_to_customer": False,
        "csv_used": False,
        "audit": _audit(
            message,
            classification=(classification or {}).get("classification") if classification else None,
            bc_outcome=bc_outcome,
            final_status=status,
            internal_email_sent=bool(send_internal and composed),
            error_category=error_category,
            query_bc=query_bc,
            retrieval_source="live_bc" if query_bc else None,
            llm_used=bool((agent or {}).get("llm_used")),
            cited_items=cited_items_from_retrieved(retrieved),
        ),
    }
    append_audit(payload["audit"])
    return payload


def process_message(
    message: IncomingMessage,
    *,
    store: ProcessedStore | None = None,
    bc_lookup: Callable[[list[str]], tuple[list[dict], str]] | None = None,
    drafter: Callable[..., dict] | None = None,
    authorizer=None,
) -> dict:
    auth = authorizer or build_authorisation_provider()
    message._authorizer = auth
    gate = validate_intake(message, store=store, authorizer=auth)
    if not gate["ok"]:
        return _result(
            message,
            gate["state"],
            email=None,
            query_bc=False,
            send_internal=False,
            error_category=gate["reason"],
            authorizer=auth,
        )
    if store:
        store.remember(message.duplicate_key)

    if not message.original_customer_sender:
        message.original_customer_sender = extract_original_customer(message.body)

    attach = inspect_attachments(message.attachments)
    attachment_notes = attach.get("notes") or []
    if message.attachments and not attach["ok"]:
        classification = {
            "classification": "unclear",
            "short_reason": f"Attachment could not be processed safely ({attach['reason']}).",
            "extracted_customer_request": "",
            "review_signal": "review",
            "manual_review_required": True,
        }
        email = compose_internal_email(
            status="unclear",
            sales_rep=message.sender_norm,
            original_subject=message.subject,
            original_request=message.body[:400],
            explanation=f"Attachment could not be processed: {', '.join(attach['rejected'])}. No BC query was performed.",
            original_customer=message.original_customer_sender,
        )
        if store:
            store.remember(message.duplicate_key)
        return _result(
            message,
            "unclear",
            email=email,
            query_bc=False,
            classification=classification,
            error_category=attach["reason"],
        )

    cleaned_body = strip_unrelated(message.body)
    classification = classify_with_optional_llm(message.subject, cleaned_body, attach.get("text") or "")
    label = classification["classification"]
    if label == "not_rfq":
        email = compose_internal_email(
            status="not_rfq",
            sales_rep=message.sender_norm,
            original_subject=message.subject,
            original_request="",
            explanation=classification["short_reason"],
            original_customer=message.original_customer_sender,
        )
        if store:
            store.remember(message.duplicate_key)
        return _result(message, "not_rfq", email=email, query_bc=False, classification=classification)
    if label == "unclear":
        email = compose_internal_email(
            status="unclear",
            sales_rep=message.sender_norm,
            original_subject=message.subject,
            original_request=classification.get("extracted_customer_request") or message.body[:400],
            explanation=classification["short_reason"],
            original_customer=message.original_customer_sender,
        )
        if store:
            store.remember(message.duplicate_key)
        return _result(message, "unclear", email=email, query_bc=False, classification=classification)

    extraction = extract_rfq(message.subject, message.body, attach.get("text") or "")
    numbers = [line["item_number"] for line in extraction["requested_lines"] if line.get("item_number")]
    if not numbers:
        email = compose_internal_email(
            status="cannot_quote",
            sales_rep=message.sender_norm,
            original_subject=message.subject,
            original_request=extraction.get("cleaned_request") or "",
            exceptions=["No item number was supplied. Description-only lines were not matched to a product."],
            original_customer=message.original_customer_sender,
        )
        if store:
            store.remember(message.duplicate_key)
        return _result(
            message,
            "cannot_quote",
            email=email,
            query_bc=False,
            classification=classification,
            extraction=extraction,
            bc_outcome="not_queried_missing_item_number",
        )

    lookup = bc_lookup or lookup_live
    try:
        retrieved, _source = lookup(numbers)
    except BusinessCentralApiError as exc:
        email = compose_internal_email(
            status="technical_failure",
            sales_rep=message.sender_norm,
            original_subject=message.subject,
            original_request=extraction.get("cleaned_request") or "",
            stage=exc.stage,
            explanation="Business Central could not be reached or returned an invalid response. No quote was generated.",
            original_customer=message.original_customer_sender,
        )
        if store:
            store.remember(message.duplicate_key)
        return _result(
            message,
            "technical_failure",
            email=email,
            query_bc=True,
            classification=classification,
            extraction=extraction,
            error_category=f"{exc.stage}:{exc.status_code}",
            bc_outcome="unavailable",
        )
    except Exception as exc:
        email = compose_internal_email(
            status="technical_failure",
            sales_rep=message.sender_norm,
            original_subject=message.subject,
            original_request=extraction.get("cleaned_request") or "",
            stage="bc_lookup",
            explanation="Business Central lookup failed. No quote was generated.",
            original_customer=message.original_customer_sender,
        )
        if store:
            store.remember(message.duplicate_key)
        return _result(
            message,
            "technical_failure",
            email=email,
            query_bc=True,
            classification=classification,
            extraction=extraction,
            error_category=type(exc).__name__,
            bc_outcome="unavailable",
        )

    found = {row["sku"] for row in retrieved}
    missing = [n for n in numbers if n not in found]
    exceptions = []
    for spec_line in extraction["requested_lines"]:
        for spec in spec_line.get("requested_specifications") or []:
            exceptions.append(f"Specification {spec} is not proved by the Business Central Item API.")
    if extraction.get("requested_delivery"):
        exceptions.append("Delivery requirement is not proved: Item API does not return lead time.")
    if any("competitor" in (message.body or "").lower() for _ in [0]):
        exceptions.append("Competitor pricing is not used and must not be matched.")
    if missing:
        exceptions.append("Not found in live BC: " + ", ".join(missing))
    unnamed = [line for line in extraction["requested_lines"] if not line.get("item_number")]
    if unnamed:
        exceptions.append("A requested line had no item number and was not substituted.")
    exceptions.extend(picture_failure_notes(retrieved))

    if not retrieved:
        email = compose_internal_email(
            status="cannot_quote",
            sales_rep=message.sender_norm,
            original_subject=message.subject,
            original_request=extraction.get("cleaned_request") or "",
            exceptions=exceptions or ["No requested item was found in live Business Central."],
            original_customer=message.original_customer_sender,
        )
        if store:
            store.remember(message.duplicate_key)
        return _result(
            message,
            "cannot_quote",
            email=email,
            query_bc=True,
            retrieved=[],
            classification=classification,
            extraction=extraction,
            bc_outcome="not_found",
        )

    rfq_for_model = extraction.get("cleaned_request") or message.body
    llm_note = None
    output = None
    try:
        drafted = (drafter or draft_quote)(rfq_for_model, retrieved)
        ok, reason = validate_draft(drafted, retrieved)
        if not ok:
            llm_note = (
                f"Language model output was discarded ({reason}). "
                "The quotation table is from live catalogue facts only."
            )
        elif drafted.get("status") == "refuse":
            llm_note = (
                "Language model returned refuse; live catalogue rows were still used for the sales draft."
            )
            output = facts_agent(
                retrieved,
                extraction,
                list(drafted.get("exceptions") or []) + exceptions,
            )
            output["exceptions"] = [llm_note] + list(output.get("exceptions") or [])
        else:
            output = dict(drafted)
            output["llm_used"] = True
            output["exceptions"] = list(output.get("exceptions") or []) + exceptions
    except DraftModelError as exc:
        reason = getattr(exc, "reason", None) or str(exc) or "llm_unavailable"
        if reason == "missing_api_key":
            llm_note = (
                "Language model unavailable (API key not configured). "
                "The quotation table is from live catalogue facts only."
            )
        else:
            llm_note = (
                "Language model unavailable. The quotation table is from live catalogue facts only."
            )

    if output is None:
        output = facts_agent(retrieved, extraction, exceptions)
        if llm_note:
            output["exceptions"] = [llm_note] + list(output.get("exceptions") or [])

    verified = verified_lines_from_retrieved(retrieved, extraction)
    request_view = build_request_view(
        subject=message.subject,
        body=message.body,
        attachment_text=attach.get("text") or "",
        requested_lines=extraction.get("requested_lines") or [],
        original_customer=message.original_customer_sender,
    )
    email = compose_internal_email(
        status="ready_for_review",
        sales_rep=message.sender_norm,
        original_subject=message.subject,
        original_request=rfq_for_model,
        verified_lines=verified,
        exceptions=output.get("exceptions") or exceptions,
        original_customer=message.original_customer_sender,
        attachment_notes=attachment_notes,
        request_view=request_view,
    )
    if store:
        store.remember(message.duplicate_key)
    return _result(
        message,
        "ready_for_review",
        email=email,
        query_bc=True,
        retrieved=retrieved,
        classification=classification,
        extraction=extraction,
        bc_outcome="ok" if not missing else "partial",
        agent=output,
        error_category=None if output.get("llm_used") else (llm_note and "llm_bypassed"),
    )


def run_quote(rfq_text: str, prefer_live: bool = True) -> dict:
    """Demo/CLI harness: treat pasted text as a forwarded RFQ from the demo sales rep.

    prefer_live is ignored. CSV is never used. The parameter remains only so old callers do not crash.
    """
    del prefer_live
    message = IncomingMessage(
        authenticated_sender=demo_sales_rep(),
        subject="RFQ",
        body=rfq_text,
        mailbox_message_id="",
        mailbox="",
    )
    return process_message(message)
