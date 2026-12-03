"""CLI: forwarded RFQ text through live BC. Does not send to the customer."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from poc.pipeline import run_quote


def main() -> None:
    load_dotenv(ROOT / ".env")
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "rfq",
        nargs="?",
        default="Please quote 2 ATHENS desks (1896-S).",
    )
    args = parser.parse_args()
    result = run_quote(args.rfq)
    safe = {
        "status": result["status"],
        "query_bc": result["query_bc"],
        "csv_used": result["csv_used"],
        "retrieved_count": result["retrieved_count"],
        "internal_email": {
            "to": (result.get("internal_email") or {}).get("to"),
            "cc": (result.get("internal_email") or {}).get("cc"),
            "bcc": (result.get("internal_email") or {}).get("bcc"),
            "subject": (result.get("internal_email") or {}).get("subject"),
            "send_to_customer": False,
        },
        "human_must_review_before_send": True,
    }
    print(json.dumps(safe, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
