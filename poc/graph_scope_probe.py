"""Negative and positive Graph/RBAC probes. Prints status codes only — never mailbox bodies."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from poc.graph_mail import GraphMailAdapter
from poc.settings import SettingsError, load_quoteground_settings


def main() -> None:
    settings = load_quoteground_settings()
    settings.require_mailbox_for_poll()
    adapter = GraphMailAdapter(settings=settings)
    print("target_mailbox_configured: yes")
    print("negative_mailbox_configured:", bool(settings.graph_scope_probe_mailbox))
    try:
        inbox = adapter.list_new_messages()
        print("quoteground_inbox_list_ok: yes")
        print("unread_count:", len(inbox))
    except Exception as exc:
        print("quoteground_inbox_list_ok: no")
        print("error_category:", type(exc).__name__)
    other = settings.graph_scope_probe_mailbox
    if not other:
        print("negative_read_status: skipped")
        print("negative_send_status: skipped")
        return
    print("negative_read_status:", adapter.probe_unrelated_mailbox(other))
    print("negative_send_status:", adapter.probe_send_as_unrelated(other))
    print("note: 403/404 on negative tests is the expected scoped result")


if __name__ == "__main__":
    try:
        main()
    except SettingsError as exc:
        print("blocked:", str(exc))
        raise SystemExit(2) from exc
