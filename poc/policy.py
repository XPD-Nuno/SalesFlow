"""QuoteGround operational policy: fail closed, live BC only, internal email only."""

from __future__ import annotations

from poc.settings import load_quoteground_settings

STATES = (
    "received",
    "duplicate_skipped",
    "sender_rejected",
    "classifying",
    "not_rfq",
    "unclear",
    "extracting",
    "querying_bc",
    "drafting",
    "ready_for_review",
    "cannot_quote",
    "technical_failure",
    "internal_email_sent",
    "internal_email_failed",
)

OUTCOMES = (
    "ready_for_review",
    "cannot_quote",
    "not_rfq",
    "unclear",
    "technical_failure",
    "duplicate_skipped",
    "sender_rejected",
    "internal_email_sent",
    "internal_email_failed",
)

QUOTEGROUND_MARKER = "X-QuoteGround-Internal: true"
QUOTEGROUND_SUBJECT_PREFIXES = (
    "QuoteGround review:",
    "QuoteGround cannot quote:",
    "QuoteGround manual review required:",
    "QuoteGround technical failure:",
    "QuoteGround not an RFQ:",
)

ALLOWED_ATTACHMENT_SUFFIXES = (".txt", ".csv", ".md", ".pdf", ".docx", ".xlsx")
DENIED_ATTACHMENT_SUFFIXES = (
    ".exe",
    ".bat",
    ".cmd",
    ".js",
    ".vbs",
    ".ps1",
    ".msi",
    ".dll",
    ".zip",
    ".7z",
    ".rar",
    ".docm",
    ".xlsm",
    ".pptm",
    ".doc",
    ".xls",
    ".ppt",
    ".html",
    ".htm",
)
MAX_ATTACHMENTS = 3
MAX_ATTACHMENT_BYTES = 1024 * 1024


def mailbox_address() -> str:
    return load_quoteground_settings().mailbox_address


def approved_senders():
    return load_quoteground_settings().approved_senders_static


def internal_domains():
    return load_quoteground_settings().internal_domains


def demo_sales_rep() -> str:
    return load_quoteground_settings().demo_sales_rep
