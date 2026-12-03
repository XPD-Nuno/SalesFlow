"""Convert Graph/Outlook HTML bodies to plain text for parsing and display."""

from __future__ import annotations

import html
import re

TAG_BREAK = re.compile(
    r"(?is)<br\s*/?>|</(?:p|div|tr|li|h[1-6]|table|blockquote|section|article)>|"
    r"<(?:p|div|tr|li|h[1-6]|hr)(?:\s[^>]*)?>"
)
SCRIPT_STYLE = re.compile(r"(?is)<(script|style)[^>]*>.*?</\1>")
TAGS = re.compile(r"(?is)<[^>]+>")
LOOKS_HTML = re.compile(r"(?i)<\s*(html|body|div|p|br|span|table|head)\b|&nbsp;|&lt;|&gt;|&#\d+;")


def html_to_plain_text(content: str) -> str:
    """Strip markup, restore line breaks, decode entities. Safe for untrusted mail HTML."""
    if not content:
        return ""
    text = SCRIPT_STYLE.sub("", content)
    text = TAG_BREAK.sub("\n", text)
    text = TAGS.sub("", text)
    text = html.unescape(text)
    text = text.replace("\xa0", " ").replace("\u200b", "")
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = [re.sub(r"[ \t\f\v]+", " ", line).strip() for line in text.split("\n")]
    out: list[str] = []
    blank = False
    for line in lines:
        if not line:
            if not blank and out:
                out.append("")
            blank = True
            continue
        out.append(line)
        blank = False
    return "\n".join(out).strip()


def normalize_mail_body(content: str) -> str:
    """Best-effort plain text from Graph HTML or already-plain bodies with residual entities."""
    if not content:
        return ""
    if LOOKS_HTML.search(content):
        return html_to_plain_text(content)
    text = html.unescape(content).replace("\xa0", " ")
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    return text.strip()
