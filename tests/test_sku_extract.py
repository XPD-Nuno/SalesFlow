"""Item-number extraction: explicit codes only."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from poc.sku_extract import candidate_item_numbers


def test_cronus_and_manufacturer_codes():
    text = "Please quote 2 ATHENS desks (1896-S) and NSX100N-3P plus item 1000."
    assert candidate_item_numbers(text) == ["1896-S", "NSX100N-3P", "1000"]


def test_does_not_map_descriptions():
    assert candidate_item_numbers("Please quote the ATHENS desks we discussed.") == []
