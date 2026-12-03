"""Build the n8n scheduler and trigger workflows. Python remains the quoting engine.

Regenerate with: python n8n/build_orchestrator.py
"""

from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
POLL_CRON = "*/5 8-18 * * 1-5"
EVENTS_CRON = "* * * * *"
RENEW_CRON = "0 7 * * *"
ERROR_WORKFLOW_ID = "quoteground-orchestrator-errors"
PLACEHOLDER_GRAPH_OAUTH = {
    "oAuth2Api": {
        "id": "placeholder-graph-oauth2-attach-in-n8n",
        "name": "Graph mailbox read-only OAuth2 (attach in n8n)",
    }
}
PLACEHOLDER_SMTP = {
    "smtp": {
        "id": "placeholder-smtp-attach-in-n8n",
        "name": "SalesFlow alert SMTP (attach in n8n)",
    }
}


def _email(name: str, subject: str, text: str, position: list[int]) -> dict:
    return {
        "parameters": {
            "fromEmail": "={{ $env.SALESFLOW_ALERT_FROM || 'quoteground@example.test' }}",
            "toEmail": "={{ $env.SALESFLOW_ALERT_TO || 'ops@example.test' }}",
            "subject": subject,
            "emailFormat": "text",
            "text": text,
        },
        "id": name.lower().replace(" ", "-"),
        "name": name,
        "type": "n8n-nodes-base.emailSend",
        "typeVersion": 2.1,
        "position": position,
        "credentials": PLACEHOLDER_SMTP,
    }


def orchestrator() -> dict:
    return {
        "name": "QuoteGround orchestrator",
        "id": "quoteground-orchestrator",
        "active": False,
        "settings": {
            "executionOrder": "v1",
            "errorWorkflow": "quoteground-orchestrator-errors",
        },
        "nodes": [
            {
                "parameters": {
                    "content": (
                        "Scheduler only. Python quotes. Business hours are the cron "
                        f"{POLL_CRON} (08:00-18:00, Monday-Friday; set the n8n timezone "
                        "to Europe/Lisbon). Edit that expression to change hours. "
                        "Leave this workflow inactive until SALESFLOW_API_KEY and the "
                        "alert SMTP credential are attached in n8n, then activate it."
                    ),
                    "height": 220,
                    "width": 420,
                },
                "id": "note-business-hours",
                "name": "Business hours",
                "type": "n8n-nodes-base.stickyNote",
                "typeVersion": 1,
                "position": [-40, 80],
            },
            {
                "parameters": {
                    "rule": {
                        "interval": [
                            {"field": "cronExpression", "expression": POLL_CRON}
                        ]
                    }
                },
                "id": "schedule-poll",
                "name": "Every 5 minutes during business hours",
                "type": "n8n-nodes-base.scheduleTrigger",
                "typeVersion": 1.2,
                "position": [0, 360],
            },
            {
                "parameters": {
                    "method": "POST",
                    "url": "={{ $env.SALESFLOW_BASE_URL || 'http://salesflow:8000' }}/poll-once",
                    "sendHeaders": True,
                    "headerParameters": {
                        "parameters": [
                            {
                                "name": "X-SalesFlow-Key",
                                "value": "={{ $env.SALESFLOW_API_KEY }}",
                            }
                        ]
                    },
                    "options": {"timeout": 120000},
                },
                "id": "post-poll-once",
                "name": "POST /poll-once",
                "type": "n8n-nodes-base.httpRequest",
                "typeVersion": 4.2,
                "position": [280, 360],
                "retryOnFail": True,
                "maxTries": 3,
                "waitBetweenTries": 5000,
            },
            {
                "parameters": {
                    "conditions": {
                        "options": {
                            "caseSensitive": True,
                            "leftValue": "",
                            "typeValidation": "strict",
                        },
                        "conditions": [
                            {
                                "id": "status-failed",
                                "leftValue": "={{ $json.status }}",
                                "rightValue": "internal_email_failed",
                                "operator": {"type": "string", "operation": "equals"},
                            },
                            {
                                "id": "status-technical",
                                "leftValue": "={{ $json.status }}",
                                "rightValue": "technical_failure",
                                "operator": {"type": "string", "operation": "equals"},
                            },
                        ],
                        "combinator": "or",
                    }
                },
                "id": "if-needs-alert",
                "name": "Alert on failed or technical status",
                "type": "n8n-nodes-base.if",
                "typeVersion": 2.2,
                "position": [560, 360],
            },
            _email(
                "Email poll alert",
                "QuoteGround poll alert",
                "={{ 'status=' + ($json.status || '') + ' error_category=' + ($json.error_category || '') }}",
                [840, 280],
            ),
        ],
        "connections": {
            "Every 5 minutes during business hours": {
                "main": [[{"node": "POST /poll-once", "type": "main", "index": 0}]]
            },
            "POST /poll-once": {
                "main": [[{"node": "Alert on failed or technical status", "type": "main", "index": 0}]]
            },
            "Alert on failed or technical status": {
                "main": [
                    [{"node": "Email poll alert", "type": "main", "index": 0}],
                    [],
                ]
            },
        },
    }


def error_workflow() -> dict:
    return {
        "name": "QuoteGround orchestrator errors",
        "id": "quoteground-orchestrator-errors",
        "active": False,
        "settings": {"executionOrder": "v1"},
        "nodes": [
            {
                "parameters": {},
                "id": "error-trigger",
                "name": "Workflow error",
                "type": "n8n-nodes-base.errorTrigger",
                "typeVersion": 1,
                "position": [0, 300],
            },
            _email(
                "Email service alert",
                "QuoteGround workflow error",
                "={{ 'workflow error message=' + ($json.execution && $json.execution.error && $json.execution.error.message || 'workflow error') }}",
                [280, 300],
            ),
        ],
        "connections": {
            "Workflow error": {
                "main": [[{"node": "Email service alert", "type": "main", "index": 0}]]
            }
        },
    }


def _salesflow_post(name: str, node_id: str, path: str, position: list[int], *, body: str | None, timeout: int) -> dict:
    parameters: dict = {
        "method": "POST",
        "url": "={{ $env.SALESFLOW_BASE_URL || 'http://salesflow:8000' }}" + path,
        "sendHeaders": True,
        "headerParameters": {
            "parameters": [{"name": "X-SalesFlow-Key", "value": "={{ $env.SALESFLOW_API_KEY }}"}]
        },
        "options": {"timeout": timeout},
    }
    if body is not None:
        parameters.update({"sendBody": True, "specifyBody": "json", "jsonBody": body})
    return {
        "parameters": parameters,
        "id": node_id,
        "name": name,
        "type": "n8n-nodes-base.httpRequest",
        "typeVersion": 4.2,
        "position": position,
        "retryOnFail": True,
        "maxTries": 3,
        "waitBetweenTries": 5000,
    }


def local_events_workflow() -> dict:
    """Local PC mode: check the mailbox every minute, call the API once per unread message."""
    process = _salesflow_post(
        "POST /process-mailbox-message",
        "post-process-mailbox-message",
        "/process-mailbox-message",
        [720, 360],
        body="={{ JSON.stringify({ mailbox_message_id: $json.id }) }}",
        timeout=180000,
    )
    process["onError"] = "continueRegularOutput"
    return {
        "name": "QuoteGround local mailbox events",
        "id": "quoteground-local-mailbox-events",
        "active": False,
        "settings": {"executionOrder": "v1", "errorWorkflow": ERROR_WORKFLOW_ID},
        "nodes": [
            {
                "parameters": {
                    "content": (
                        "Local PC mode (no Docker, no public URL). Every minute n8n lists unread "
                        "messages of the QuoteGround mailbox through Microsoft Graph and calls "
                        "POST /process-mailbox-message once per message. Python fetches the message, "
                        "quotes with Business Central and sends the internal review mail. "
                        "A message that is called twice still gets one proposal (dedupe). "
                        "To limit the hours, change the cron, for example * 8-18 * * 1-5 "
                        "(set the n8n timezone to Europe/Lisbon). Do not run this together with "
                        "the 5-minute /poll-once orchestrator. Leave inactive until the Graph "
                        "OAuth2 credential, SALESFLOW_API_KEY and the alert SMTP credential are attached."
                    ),
                    "height": 260,
                    "width": 460,
                },
                "id": "note-local-events",
                "name": "Local events mode",
                "type": "n8n-nodes-base.stickyNote",
                "typeVersion": 1,
                "position": [-40, 40],
            },
            {
                "parameters": {
                    "rule": {"interval": [{"field": "cronExpression", "expression": EVENTS_CRON}]}
                },
                "id": "schedule-events",
                "name": "Every minute",
                "type": "n8n-nodes-base.scheduleTrigger",
                "typeVersion": 1.2,
                "position": [0, 360],
            },
            {
                "parameters": {
                    "method": "GET",
                    "url": (
                        "={{ 'https://graph.microsoft.com/v1.0/users/' + "
                        "encodeURIComponent($env.QUOTEGROUND_MAILBOX_ADDRESS) + "
                        "'/mailFolders/Inbox/messages' }}"
                    ),
                    "authentication": "genericCredentialType",
                    "genericAuthType": "oAuth2Api",
                    "sendQuery": True,
                    "queryParameters": {
                        "parameters": [
                            {"name": "$filter", "value": "isRead eq false"},
                            {"name": "$select", "value": "id"},
                            {"name": "$top", "value": "25"},
                        ]
                    },
                    "options": {"timeout": 30000},
                },
                "id": "graph-list-unread",
                "name": "List unread messages (Graph)",
                "type": "n8n-nodes-base.httpRequest",
                "typeVersion": 4.2,
                "position": [240, 360],
                "retryOnFail": True,
                "maxTries": 3,
                "waitBetweenTries": 5000,
                "credentials": PLACEHOLDER_GRAPH_OAUTH,
            },
            {
                "parameters": {"fieldToSplitOut": "value", "options": {}},
                "id": "split-messages",
                "name": "One item per message",
                "type": "n8n-nodes-base.splitOut",
                "typeVersion": 1,
                "position": [480, 360],
            },
            process,
            {
                "parameters": {
                    "conditions": {
                        "options": {
                            "caseSensitive": True,
                            "leftValue": "",
                            "typeValidation": "strict",
                        },
                        "conditions": [
                            {
                                "id": "status-failed",
                                "leftValue": "={{ $json.status }}",
                                "rightValue": "internal_email_failed",
                                "operator": {"type": "string", "operation": "equals"},
                            },
                            {
                                "id": "status-technical",
                                "leftValue": "={{ $json.status }}",
                                "rightValue": "technical_failure",
                                "operator": {"type": "string", "operation": "equals"},
                            },
                            {
                                "id": "call-failed",
                                "leftValue": "={{ $json.error ? 'http_error' : '' }}",
                                "rightValue": "http_error",
                                "operator": {"type": "string", "operation": "equals"},
                            },
                        ],
                        "combinator": "or",
                    }
                },
                "id": "if-event-needs-alert",
                "name": "Alert on failed or technical status",
                "type": "n8n-nodes-base.if",
                "typeVersion": 2.2,
                "position": [960, 360],
            },
            _email(
                "Email event alert",
                "QuoteGround mailbox event alert",
                "={{ 'status=' + ($json.status || ($json.error ? 'http_error' : '')) + ' error_category=' + ($json.error_category || '') + ' retryable=' + ($json.retryable === true) }}",
                [1240, 280],
            ),
        ],
        "connections": {
            "Every minute": {"main": [[{"node": "List unread messages (Graph)", "type": "main", "index": 0}]]},
            "List unread messages (Graph)": {
                "main": [[{"node": "One item per message", "type": "main", "index": 0}]]
            },
            "One item per message": {
                "main": [[{"node": "POST /process-mailbox-message", "type": "main", "index": 0}]]
            },
            "POST /process-mailbox-message": {
                "main": [[{"node": "Alert on failed or technical status", "type": "main", "index": 0}]]
            },
            "Alert on failed or technical status": {
                "main": [[{"node": "Email event alert", "type": "main", "index": 0}], []]
            },
        },
    }


def graph_renew_workflow() -> dict:
    """VPS mode: keep the Graph change-notification subscription alive. Failures reach the error workflow."""
    return {
        "name": "QuoteGround Graph subscription renewal",
        "id": "quoteground-graph-subscription-renew",
        "active": False,
        "settings": {"executionOrder": "v1", "errorWorkflow": ERROR_WORKFLOW_ID},
        "nodes": [
            {
                "parameters": {
                    "content": (
                        "VPS mode only. Graph calls POST /graph-notifications on the public HTTPS "
                        "host when a message arrives; n8n is not in that path. This workflow keeps "
                        "the subscription alive: every day at 07:00 it calls POST /graph-subscription/renew, "
                        "which creates the Inbox subscription or extends it (about 70 hours each time). "
                        "A failed call raises the error workflow alert. Needs GRAPH_NOTIFICATION_URL and "
                        "GRAPH_NOTIFICATION_CLIENT_STATE on the API host. Leave inactive until the "
                        "public endpoint answers the Graph validation request."
                    ),
                    "height": 240,
                    "width": 440,
                },
                "id": "note-graph-renew",
                "name": "Subscription renewal",
                "type": "n8n-nodes-base.stickyNote",
                "typeVersion": 1,
                "position": [-40, 80],
            },
            {
                "parameters": {
                    "rule": {"interval": [{"field": "cronExpression", "expression": RENEW_CRON}]}
                },
                "id": "schedule-renew",
                "name": "Daily at 07:00",
                "type": "n8n-nodes-base.scheduleTrigger",
                "typeVersion": 1.2,
                "position": [0, 360],
            },
            _salesflow_post(
                "POST /graph-subscription/renew",
                "post-graph-subscription-renew",
                "/graph-subscription/renew",
                [280, 360],
                body=None,
                timeout=60000,
            ),
        ],
        "connections": {
            "Daily at 07:00": {"main": [[{"node": "POST /graph-subscription/renew", "type": "main", "index": 0}]]}
        },
    }


def write_workflows(directory: Path) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    for name, payload in (
        ("workflow_orchestrator.json", orchestrator()),
        ("workflow_orchestrator_errors.json", error_workflow()),
        ("workflow_local_events.json", local_events_workflow()),
        ("workflow_graph_renew.json", graph_renew_workflow()),
    ):
        (directory / name).write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    write_workflows(HERE)


if __name__ == "__main__":
    main()
