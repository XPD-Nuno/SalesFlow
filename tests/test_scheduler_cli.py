"""The mailbox CLI runs one poll. n8n owns the schedule."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from poc.mailbox_service import main


def test_service_has_no_forever_loop():
    text = (ROOT / "poc" / "mailbox_service.py").read_text(encoding="utf-8")
    assert "def run_forever" not in text
    assert "while True" not in text


def test_windows_poll_task_scripts_are_gone():
    assert not (ROOT / "scripts" / "start_mailbox_poll_task.ps1").exists()
    assert not (ROOT / "scripts" / "stop_mailbox_poll_task.ps1").exists()


@pytest.mark.parametrize("argv", [[], ["--once"]])
def test_main_runs_a_single_poll(monkeypatch, capsys, argv):
    calls = {"n": 0}

    def fake_run_once(**_kwargs):
        calls["n"] += 1
        return [{"status": "internal_email_sent"}]

    monkeypatch.setattr("poc.mailbox_service.run_once", fake_run_once)
    main(argv)
    assert calls["n"] == 1
    assert "internal_email_sent" in capsys.readouterr().out


def test_stop_flag_is_not_a_mode():
    with pytest.raises(SystemExit):
        main(["--stop"])


def test_docs_name_n8n_as_scheduler_and_python_as_quoting_engine():
    agents = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
    assert "Python remains the only quoting engine" in agents
    assert "scheduler" in agents.lower()
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    poll = (ROOT / "n8n" / "MAILBOX_POLL.md").read_text(encoding="utf-8")
    demo = (ROOT / "demo" / "DEMO.md").read_text(encoding="utf-8")
    requirements = (ROOT / "PROJECT_REQUIREMENTS.md").read_text(encoding="utf-8")
    for text in (readme, poll, demo, requirements):
        assert "run_forever" not in text
        assert "start_mailbox_poll_task.ps1" not in text
    assert "workflow_orchestrator.json" in readme
    assert "/poll-once" in poll
    assert "python -m poc.mailbox_service --once" in demo
    assert "POST /poll-once" in requirements
