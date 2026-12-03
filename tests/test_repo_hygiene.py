"""Tracked leftovers that must not ship with the poller."""

from __future__ import annotations

import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_gitignore_ignores_data_logs():
    text = (ROOT / ".gitignore").read_text(encoding="utf-8")
    assert "data/*.log" in text.splitlines()


def test_mailbox_poll_log_is_not_tracked():
    tracked = subprocess.check_output(
        ["git", "ls-files", "data/mailbox_poll.log"],
        cwd=ROOT,
        text=True,
    ).strip()
    assert tracked == ""


def test_env_example_has_no_localhost_bc_stub():
    text = (ROOT / ".env.example").read_text(encoding="utf-8")
    assert "localhost:8000" not in text
    assert "BC_API_BASE_URL" not in text
    assert "QUOTEGROUND_MAILBOX_LOG" in text


def test_changelog_does_not_cite_missing_mapper():
    text = (ROOT / "CHANGELOG_ROUND2.md").read_text(encoding="utf-8")
    assert "map_bc_or_csv.js" not in text
    assert "map_bc.js" in text
