"""Commercial data connectors. Business Central is the first adapter, not the product."""

from __future__ import annotations

import csv
import os
from pathlib import Path
from typing import Protocol


class CommercialConnector(Protocol):
    source_system: str

    def all_items(self) -> list[dict]:
        ...

    def lookup(self, query: str) -> list[dict]:
        ...


def _row_to_record(row: dict, source_system: str) -> dict:
    amps = row.get("amps", "").strip()
    ip = row.get("ip_rating", "").strip()
    compatible = [c for c in row.get("compatible_with", "").split(";") if c]
    return {
        "source_system": source_system,
        "source_id": row["item_id"],
        "item_id": row["item_id"],
        "sku": row["sku"],
        "manufacturer": row["manufacturer"],
        "description": row["description"],
        "family": row["family"],
        "unit_price": float(row["list_price_eur"]),
        "list_price": float(row["list_price_eur"]),
        "currency_code": (row.get("currency_code") or "").strip().upper() or None,
        "stock_qty": int(row["stock_qty"]),
        "warehouse": row["warehouse"],
        "lead_time_days": int(row["lead_time_days"]),
        "attributes": {
            "amps": int(amps) if amps else None,
            "ip_rating": ip or None,
        },
        "compatible_with": compatible,
        "document_refs": [row["datasheet_ref"]] if row.get("datasheet_ref") else [],
        "datasheet_ref": row.get("datasheet_ref", ""),
    }


class CsvCatalogConnector:
    """Generic wholesale catalogue (PIM export, Excel, any ERP dump).

Round 1 historical eval only (`poc/run_eval.py`). Not imported by the live pipeline.
"""

    source_system = "generic_csv"

    def __init__(self, path: Path, source_system: str | None = None):
        self.path = path
        if source_system:
            self.source_system = source_system

    def all_items(self) -> list[dict]:
        with self.path.open(encoding="utf-8", newline="") as handle:
            return [_row_to_record(row, self.source_system) for row in csv.DictReader(handle)]

    def lookup(self, query: str) -> list[dict]:
        from .retrieve import retrieve_items

        return retrieve_items(query, self.all_items())


class BusinessCentralConnector(CsvCatalogConnector):
    """BC Item + inventory extract (electrical/MRO synthetic catalogue)."""

    source_system = "business_central"


class CronusBusinessCentralConnector(CsvCatalogConnector):
    """Microsoft CRONUS demonstration company (CSV until live API auth is set)."""

    source_system = "business_central:cronus"

    def all_items(self) -> list[dict]:
        rows = super().all_items()
        configured = (os.getenv("BC_CURRENCY") or "").strip().upper() or None
        for row in rows:
            if not row.get("currency_code"):
                row["currency_code"] = configured
        return rows


class LiveBusinessCentralConnector:
    """Live BC items via targeted API v2.0 queries. No CSV path."""

    source_system = "business_central:cronus"

    def lookup(self, query: str) -> list[dict]:
        from poc.pipeline import lookup_live
        from poc.sku_extract import candidate_item_numbers

        rows, _label = lookup_live(candidate_item_numbers(query))
        return rows

    def all_items(self) -> list[dict]:
        raise NotImplementedError("Use targeted lookup(); do not pull the full catalogue per RFQ.")


class DocumentConnector:
    """Technical documents. Round 1 only exposes refs already on the item row."""

    source_system = "datasheets"

    def refs_for(self, items: list[dict]) -> list[str]:
        refs: list[str] = []
        for item in items:
            refs.extend(item.get("document_refs") or [])
        return refs
