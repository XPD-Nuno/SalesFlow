"""n8n schedules Python. It does not re-implement quoting."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

ORCH = ROOT / "n8n" / "workflow_orchestrator.json"
ERRORS = ROOT / "n8n" / "workflow_orchestrator_errors.json"
ARCHIVE = ROOT / "n8n" / "archive"


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _nodes(wf: dict, type_name: str) -> list[dict]:
    return [node for node in wf["nodes"] if node["type"] == type_name]


def _assert_links(wf: dict) -> None:
    names = {node["name"] for node in wf["nodes"]}
    for source, payload in wf["connections"].items():
        assert source in names
        for outputs in payload.get("main") or []:
            for link in outputs:
                assert link["node"] in names


def test_orchestrator_posts_poll_once_on_a_business_hours_schedule():
    wf = _load(ORCH)
    assert wf["active"] is False
    assert wf["settings"]["errorWorkflow"] == "quoteground-orchestrator-errors"
    types = {node["type"] for node in wf["nodes"]}
    assert "n8n-nodes-base.code" not in types
    assert all("openai" not in item.lower() for item in types)
    schedule = json.dumps(_nodes(wf, "n8n-nodes-base.scheduleTrigger"))
    assert "*/5 8-18 * * 1-5" in schedule
    note = json.dumps(_nodes(wf, "n8n-nodes-base.stickyNote")).lower()
    assert "business hours" in note
    http = _nodes(wf, "n8n-nodes-base.httpRequest")[0]
    assert http["parameters"]["method"] == "POST"
    assert http["parameters"]["url"].endswith("/poll-once")
    assert "SALESFLOW_API_KEY" in json.dumps(http)
    assert "X-SalesFlow-Key" in json.dumps(http["parameters"])
    assert http["retryOnFail"] is True
    assert http["parameters"]["options"]["timeout"] == 120000
    gate = json.dumps(_nodes(wf, "n8n-nodes-base.if"))
    assert "internal_email_failed" in gate
    assert "technical_failure" in gate
    mail = json.dumps(_nodes(wf, "n8n-nodes-base.emailSend"))
    assert "placeholder-smtp-attach-in-n8n" in mail
    assert "example.test" in mail
    assert "internal_email" not in mail
    assert "$json.body" not in mail
    text = ORCH.read_text(encoding="utf-8")
    assert "1896-S" not in text
    assert "sk-" not in text
    _assert_links(wf)


def test_error_workflow_is_a_separate_importable_alert():
    wf = _load(ERRORS)
    assert wf["id"] == "quoteground-orchestrator-errors"
    assert wf["active"] is False
    assert _nodes(wf, "n8n-nodes-base.errorTrigger")
    mail = json.dumps(_nodes(wf, "n8n-nodes-base.emailSend"))
    assert "placeholder-smtp-attach-in-n8n" in mail
    assert "example.test" in mail
    assert "1896-S" not in ERRORS.read_text(encoding="utf-8")
    _assert_links(wf)


def test_committed_workflows_match_the_builder(tmp_path):
    from n8n.build_orchestrator import write_workflows

    write_workflows(tmp_path)
    for name in ("workflow_orchestrator.json", "workflow_orchestrator_errors.json"):
        assert _load(ROOT / "n8n" / name) == _load(tmp_path / name)


def test_historical_workflows_live_in_the_archive():
    assert not (ROOT / "n8n" / "workflow.json").exists()
    assert not (ROOT / "n8n" / "workflow_live.json").exists()
    assert not (ROOT / "n8n" / "workflow_mro.json").exists()
    for name in ("workflow.json", "workflow_live.json", "workflow_mro.json"):
        data = _load(ARCHIVE / name)
        assert data["nodes"]
        assert data["connections"]
    assert 'archive' in (ROOT / "n8n" / "build_workflow.py").read_text(encoding="utf-8")
    assert "archive" in (ROOT / "n8n" / "build_workflow_live.py").read_text(encoding="utf-8")


def test_env_example_has_placeholder_alert_recipients():
    text = (ROOT / ".env.example").read_text(encoding="utf-8")
    assert "SALESFLOW_ALERT_FROM=quoteground@example.test" in text
    assert "SALESFLOW_ALERT_TO=ops@example.test" in text
