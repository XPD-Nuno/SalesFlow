"""Mailbox poll logs must be configurable and must not land in the repo by default during tests."""

from __future__ import annotations

import logging
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from poc.mailbox_service import _LOG, mailbox_log_path, reset_mailbox_logging


@pytest.fixture(autouse=True)
def _isolate_log_handlers():
    reset_mailbox_logging()
    yield
    reset_mailbox_logging()


def test_mailbox_log_path_follows_env(monkeypatch, tmp_path):
    target = tmp_path / "nested" / "poll.log"
    monkeypatch.setenv("QUOTEGROUND_MAILBOX_LOG", str(target))
    assert mailbox_log_path() == target


def test_relative_mailbox_log_path_stays_inside_repo(monkeypatch):
    monkeypatch.setenv("QUOTEGROUND_MAILBOX_LOG", "data/custom-poll.log")
    assert mailbox_log_path() == ROOT / "data" / "custom-poll.log"


def test_configure_logging_writes_only_to_configured_file(monkeypatch, tmp_path):
    target = tmp_path / "poll.log"
    monkeypatch.setenv("QUOTEGROUND_MAILBOX_LOG", str(target))
    token = "poll-log-token-not-for-repo"
    from poc.mailbox_service import _configure_logging

    _configure_logging()
    _LOG.info("statuses=%s", token)
    for handler in _LOG.handlers:
        handler.flush()
    assert target.is_file()
    assert token in target.read_text(encoding="utf-8")
    repo_log = ROOT / "data" / "mailbox_poll.log"
    if repo_log.exists():
        assert token not in repo_log.read_text(encoding="utf-8")


def test_default_log_path_when_env_empty(monkeypatch):
    monkeypatch.delenv("QUOTEGROUND_MAILBOX_LOG", raising=False)
    assert mailbox_log_path() == ROOT / "data" / "mailbox_poll.log"
