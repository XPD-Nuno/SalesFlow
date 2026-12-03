"""Event-mode files carry placeholders only: no tenant, company, item, mailbox or credential values."""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

FILES = (
    "n8n/EVENT_MODE.md",
    "n8n/VPS.md",
    "n8n/MAILBOX_POLL.md",
    "n8n/workflow_local_events.json",
    "n8n/workflow_graph_renew.json",
    "docs/LOCAL.md",
    "docs/ARCHITECTURE.md",
    "deploy/Caddyfile",
    "docker-compose.yml",
    ".env.example",
    ".env.local.example",
    "poc/mailbox_process.py",
    "poc/graph_notifications.py",
    "tests/test_mailbox_events.py",
    "tests/test_mailbox_events_api.py",
    "tests/test_graph_notifications.py",
)

GUID = re.compile(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b", re.I)
EMAIL = re.compile(r"[\w.+-]+@([\w-]+\.)+[\w-]+")
GRAPH_ID = re.compile(r"\bAAMk[A-Za-z0-9_\-=]{8,}")
SECRETS = re.compile(r"(sk-[A-Za-z0-9]{10,}|eyJ[A-Za-z0-9_-]{10,}|BEGIN (RSA )?PRIVATE)")
ALLOWED_EMAIL_DOMAINS = ("example.test", "customer.test", "users.noreply.github.com")


def _text(name: str) -> str:
    return (ROOT / name).read_text(encoding="utf-8")


def test_no_guids_graph_ids_or_credentials():
    for name in FILES:
        text = _text(name)
        assert not GUID.search(text), f"GUID in {name}"
        assert not GRAPH_ID.search(text), f"Graph message id in {name}"
        assert not SECRETS.search(text), f"credential-like value in {name}"


def test_only_example_mail_domains():
    for name in FILES:
        for match in EMAIL.finditer(_text(name)):
            address = match.group(0)
            assert address.lower().endswith(ALLOWED_EMAIL_DOMAINS), f"{address} in {name}"


def test_no_video_or_binary_artefacts_were_pulled_in():
    import subprocess

    tracked = subprocess.check_output(["git", "ls-files"], cwd=ROOT, text=True).splitlines()
    assert not [path for path in tracked if path.lower().endswith((".mp4", ".mov", ".webm", ".mkv"))]
    assert not (ROOT / "poc" / "idempotency.py").exists()
    assert not (ROOT / "poc" / "api_auth.py").exists()
    assert not (ROOT / "n8n" / "N8N_API_HANDOFF.md").exists()


def test_event_mode_doc_states_the_internal_only_boundary():
    text = _text("n8n/EVENT_MODE.md")
    assert "Nothing goes to the customer" in text
    assert "send_to_customer" in text
    assert "/poll-once" in text
