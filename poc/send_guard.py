"""Recipient protection: To is only the authenticated forwarder. CC/BCC empty."""

from __future__ import annotations

from poc.email_ports import AuthzDecision, AuthorisationProvider
from poc.policy import mailbox_address
from poc.settings import load_quoteground_settings


def validate_outgoing(
    *,
    envelope: dict,
    authenticated_sender: str,
    original_customer: str | None,
    authorizer: AuthorisationProvider,
) -> tuple[bool, str]:
    settings = load_quoteground_settings()
    mailbox = settings.mailbox_address or mailbox_address()
    sender = (authenticated_sender or "").strip().lower()
    customer = (original_customer or "").strip().lower()
    to_list = [str(a).strip().lower() for a in (envelope.get("to") or [])]
    cc = envelope.get("cc") or []
    bcc = envelope.get("bcc") or []
    if cc or bcc:
        return False, "cc_or_bcc_not_empty"
    if len(to_list) != 1:
        return False, "to_must_be_single_recipient"
    recipient = to_list[0]
    if recipient != sender:
        return False, "recipient_not_authenticated_sender"
    if mailbox and recipient == mailbox:
        return False, "recipient_is_quoteground_mailbox"
    if customer and recipient == customer:
        return False, "recipient_is_customer"
    decision: AuthzDecision = authorizer.decide(recipient)
    if decision.unavailable:
        return False, "authorisation_unavailable"
    if not decision.authorised:
        return False, "recipient_not_authorised"
    if envelope.get("send_to_customer"):
        return False, "customer_send_flag"
    return True, "ok"
