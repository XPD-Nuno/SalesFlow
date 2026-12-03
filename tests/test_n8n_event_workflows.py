"""Event-mode n8n workflows: they trigger and alert. Python quotes. Placeholders only."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

LOCAL = ROOT / "n8n" / "workflow_local_events.json"
RENEW = ROOT / "n8n" / "workflow_graph_renew.json"


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _nodes(wf: dict, type_name: str) -> list[dict]:
    return [node for node in wf["nodes"] if node["type"] == type_name]


def _node(wf: dict, name: str) -> dict:
    return next(node for node in wf["nodes"] if node["name"] == name)


def _assert_links(wf: dict) -> None:
    names = {node["name"] for node in wf["nodes"]}
    for source, payload in wf["connections"].items():
        assert source in names
        for outputs in payload.get("main") or []:
            for link in outputs:
                assert link["node"] in names


def _walk(wf: dict, start: str) -> list[str]:
    order, current = [], start
    while current:
        order.append(current)
        outputs = (wf["connections"].get(current) or {}).get("main") or [[]]
        current = outputs[0][0]["node"] if outputs[0] else ""
    return order


def test_local_workflow_checks_graph_every_minute_and_calls_the_api_once_per_message():
    wf = _load(LOCAL)
    assert wf["active"] is False
    assert wf["settings"]["errorWorkflow"] == "quoteground-orchestrator-errors"
    schedule = json.dumps(_nodes(wf, "n8n-nodes-base.scheduleTrigger"))
    assert '"* * * * *"' in schedule
    assert _walk(wf, "Every minute")[:4] == [
        "Every minute",
        "List unread messages (Graph)",
        "One item per message",
        "POST /process-mailbox-message",
    ]
    assert _nodes(wf, "n8n-nodes-base.splitOut")[0]["parameters"]["fieldToSplitOut"] == "value"

    listing = _node(wf, "List unread messages (Graph)")["parameters"]
    assert listing["method"] == "GET"
    assert listing["url"].startswith("={{ 'https://graph.microsoft.com/v1.0/users/'")
    assert "$env.QUOTEGROUND_MAILBOX_ADDRESS" in listing["url"]
    assert listing["url"].endswith("'/mailFolders/Inbox/messages' }}")
    query = {item["name"]: item["value"] for item in listing["queryParameters"]["parameters"]}
    assert query["$filter"] == "isRead eq false"
    assert query["$select"] == "id", "n8n needs the id only, never subject or body"

    post = _node(wf, "POST /process-mailbox-message")
    assert post["parameters"]["method"] == "POST"
    assert post["parameters"]["url"].endswith("/process-mailbox-message")
    assert "SALESFLOW_API_KEY" in json.dumps(post["parameters"])
    assert "X-SalesFlow-Key" in json.dumps(post["parameters"])
    assert post["parameters"]["jsonBody"] == "={{ JSON.stringify({ mailbox_message_id: $json.id }) }}"
    assert post["parameters"]["options"]["timeout"] == 180000
    assert post["retryOnFail"] is True
    assert post["onError"] == "continueRegularOutput", "one failing message must not stop the rest"
    _assert_links(wf)


def test_local_workflow_uses_placeholder_credentials_and_example_domains_only():
    wf = _load(LOCAL)
    text = LOCAL.read_text(encoding="utf-8")
    credentials = json.dumps([node.get("credentials") for node in wf["nodes"] if node.get("credentials")])
    assert "placeholder-graph-oauth2-attach-in-n8n" in credentials
    assert "placeholder-smtp-attach-in-n8n" in credentials
    assert "example.test" in text
    assert "sk-" not in text
    assert "1896-S" not in text
    assert "openai" not in " ".join(node["type"] for node in wf["nodes"]).lower()
    assert "n8n-nodes-base.code" not in {node["type"] for node in wf["nodes"]}
    assert not re.search(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", text), "no GUIDs"
    assert not re.search(r"[\w.+-]+@(?!example\.test)[\w-]+\.[\w.-]+", text), "only example.test addresses"


def test_local_workflow_alerts_on_failure_without_leaking_mail_content():
    wf = _load(LOCAL)
    gate = json.dumps(_node(wf, "Alert on failed or technical status"))
    for needle in ("internal_email_failed", "technical_failure", "http_error"):
        assert needle in gate
    assert "processing_in_progress" not in gate
    mail = json.dumps(_node(wf, "Email event alert"))
    assert "$json.status" in mail and "$json.error_category" in mail
    assert "$json.body" not in mail
    assert "mailbox_message_id" not in mail
    assert "internal_email" not in mail.replace("internal_email_failed", "")


def test_renew_workflow_is_a_daily_authenticated_call_with_error_alerting():
    wf = _load(RENEW)
    assert wf["active"] is False
    assert wf["settings"]["errorWorkflow"] == "quoteground-orchestrator-errors"
    assert '"0 7 * * *"' in json.dumps(_nodes(wf, "n8n-nodes-base.scheduleTrigger"))
    post = _node(wf, "POST /graph-subscription/renew")
    assert post["parameters"]["url"].endswith("/graph-subscription/renew")
    assert "X-SalesFlow-Key" in json.dumps(post["parameters"])
    assert post["retryOnFail"] is True
    assert "clientState" not in RENEW.read_text(encoding="utf-8")
    assert "GRAPH_NOTIFICATION_CLIENT_STATE" not in json.dumps(wf["nodes"][1:])
    _assert_links(wf)


def test_committed_event_workflows_match_the_builder(tmp_path):
    from n8n.build_orchestrator import write_workflows

    write_workflows(tmp_path)
    for name in ("workflow_local_events.json", "workflow_graph_renew.json"):
        assert _load(ROOT / "n8n" / name) == _load(tmp_path / name)


def test_orchestrator_poll_once_workflow_is_unchanged_as_the_alternative():
    wf = _load(ROOT / "n8n" / "workflow_orchestrator.json")
    http = _nodes(wf, "n8n-nodes-base.httpRequest")[0]
    assert http["parameters"]["url"].endswith("/poll-once")
    assert "*/5 8-18 * * 1-5" in json.dumps(_nodes(wf, "n8n-nodes-base.scheduleTrigger"))
