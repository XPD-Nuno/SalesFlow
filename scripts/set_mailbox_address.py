"""Set QUOTEGROUND_MAILBOX_ADDRESS in local .env without printing other values.

Pass the address as the first argument, or export QUOTEGROUND_MAILBOX_ADDRESS.
This script does not embed a real mailbox.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENV = ROOT / ".env"
KEY = "QUOTEGROUND_MAILBOX_ADDRESS"
VALUE = (sys.argv[1] if len(sys.argv) > 1 else os.getenv(KEY) or "").strip()


def main() -> None:
    if not VALUE or "@" not in VALUE:
        print("usage: python scripts/set_mailbox_address.py user@example.test")
        raise SystemExit(2)
    if not ENV.exists():
        print("local_env: missing")
        return
    lines = ENV.read_text(encoding="utf-8").splitlines()
    found = False
    out = []
    for line in lines:
        if line.startswith(KEY + "="):
            out.append(f"{KEY}={VALUE}")
            found = True
        else:
            out.append(line)
    if not found:
        out.append(f"{KEY}={VALUE}")
    ENV.write_text("\n".join(out) + "\n", encoding="utf-8")
    print("local_env: mailbox address line written")


if __name__ == "__main__":
    main()
