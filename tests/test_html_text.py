"""HTML mail body → plain text. Synthetic samples only."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from poc.graph_mail import _text_body
from poc.html_text import html_to_plain_text, normalize_mail_body


def test_html_to_plain_decodes_entities_and_breaks():
    html = (
        "<div>From: Alex &lt;buyer@customer.test&gt;</div>"
        "<div>Hello&nbsp;there<br>Line two</div>"
    )
    text = html_to_plain_text(html)
    assert "Alex <buyer@customer.test>" in text
    assert "&lt;" not in text
    assert "&nbsp;" not in text
    assert "Hello there" in text
    assert "Line two" in text
    assert "\n" in text


def test_graph_text_body_html_path():
    text = _text_body(
        {
            "contentType": "html",
            "content": "<p>Please quote</p><p>From: a@b.test<br>Sent: today</p>",
        }
    )
    assert "Please quote" in text
    assert text.index("Please quote") < text.index("From:")
    assert "From: a@b.test\nSent: today" in text.replace("\r", "")


def test_normalize_plain_with_entities():
    text = normalize_mail_body("From: Alex &lt;buyer@customer.test&gt; price&nbsp;ok")
    assert "Alex <buyer@customer.test>" in text
    assert "price ok" in text
