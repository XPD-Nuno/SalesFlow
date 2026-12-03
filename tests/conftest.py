"""Suite-wide isolation: poll logs go to a temp file, never data/mailbox_poll.log."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


@pytest.fixture(autouse=True)
def _mailbox_log_in_tmp(monkeypatch, tmp_path):
    monkeypatch.setenv("QUOTEGROUND_MAILBOX_LOG", str(tmp_path / "mailbox_poll.log"))
    monkeypatch.setenv("QUOTEGROUND_PROCESSED_STORE", str(tmp_path / "processed_message_ids.json"))
    from poc.mailbox_service import reset_mailbox_logging

    reset_mailbox_logging()
    yield
    reset_mailbox_logging()
