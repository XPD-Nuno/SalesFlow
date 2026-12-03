"""LLM draft payload hygiene and fail-open behaviour. No secrets printed."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from unittest.mock import MagicMock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from poc.agent import DraftModelError, draft_quote, rows_for_model
from poc.audit import cited_items_from_retrieved


def test_rows_for_model_strips_picture_bytes():
    rows = [
        {
            "item_id": "1896-S",
            "sku": "1896-S",
            "unit_price": 1000.8,
            "currency_code": "USD",
            "stock_qty": 510,
            "source_system": "business_central:cronus",
            "source_id": "guid-1896",
            "picture": {"status": "available", "jpeg_bytes": b"\xff\xd8\xff\xe0raw"},
        }
    ]
    clean = rows_for_model(rows)
    payload = json.dumps({"retrieved_rows": clean}, ensure_ascii=False)
    assert "jpeg_bytes" not in payload
    assert "\\xff" not in payload
    assert clean[0]["picture"]["status"] == "available"
    assert "visual_context_only" in clean[0]["picture"]["note"]
    assert rows[0]["picture"]["jpeg_bytes"]  # original untouched


def test_draft_quote_succeeds_when_rows_include_picture_bytes(monkeypatch):
    class Choice:
        message = MagicMock(content=json.dumps({
            "status": "draft",
            "exceptions": [],
            "lines": [
                {
                    "item_id": "1896-S",
                    "qty": 2,
                    "unit_price": 1000.8,
                    "currency_code": "USD",
                    "stock_qty": 510,
                    "lead_time_days": None,
                    "source": "business_central:cronus:guid-1896",
                }
            ],
        }))

    class FakeCompletions:
        def create(self, **kwargs):
            content = kwargs["messages"][1]["content"]
            json.loads(content)  # must be serializable
            assert "jpeg_bytes" not in content
            return MagicMock(choices=[Choice()])

    class FakeClient:
        def __init__(self, *a, **k):
            self.chat = MagicMock(completions=FakeCompletions())

    monkeypatch.setenv("OPENAI_API_KEY", "sk-test-not-real")
    monkeypatch.setattr("poc.agent.OpenAI", FakeClient)
    out = draft_quote(
        "Please quote 1896-S",
        [
            {
                "item_id": "1896-S",
                "unit_price": 1000.8,
                "currency_code": "USD",
                "stock_qty": 510,
                "source_system": "business_central:cronus",
                "source_id": "guid-1896",
                "picture": {"status": "available", "jpeg_bytes": b"\xff\xd8rawbytes"},
            }
        ],
    )
    assert out["status"] == "draft"
    assert out["lines"][0]["item_id"] == "1896-S"


def test_draft_quote_missing_key_is_unavailable(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    try:
        draft_quote("Please quote 1896-S", [{"item_id": "1896-S", "unit_price": 1}])
        assert False, "expected DraftModelError"
    except DraftModelError as exc:
        assert exc.reason == "missing_api_key"


def test_cited_items_from_retrieved_are_bc_evidence_only():
    items = cited_items_from_retrieved(
        [
            {
                "sku": "1896-S",
                "unit_price": 1000.8,
                "currency_code": "USD",
                "stock_qty": 510,
                "source_system": "business_central:cronus",
                "source_id": "guid-1896",
                "picture": {"jpeg_bytes": b"x"},
            }
        ]
    )
    assert items == [
        {
            "item_id": "1896-S",
            "unit_price": 1000.8,
            "currency_code": "USD",
            "inventory": 510,
            "source": "business_central:cronus:guid-1896",
            "evidence": "live_bc_item_api",
        }
    ]
    assert "jpeg" not in json.dumps(items)
