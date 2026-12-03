"""Build n8n workflow JSON. Default demo is CRONUS."""

from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEMO = "cronus" if (len(sys.argv) < 2 or sys.argv[1] != "mro") else "mro"
JS_FILE = HERE / ("lookup_cronus.js" if DEMO == "cronus" else "lookup_catalog.js")
OUT = HERE / "archive" / ("workflow.json" if DEMO == "cronus" else "workflow_mro.json")
DEFAULT_RFQ = (
    "Please quote 2 ATHENS desks (1896-S) and matching ATHENS mobile pedestals."
    if DEMO == "cronus"
    else "Need 10x NSX100N 3P breakers and matching rotary handles, Lisbon warehouse preferred."
)
LOOKUP_NAME = "Lookup CRONUS Items" if DEMO == "cronus" else "Lookup BC Extract"
JS = JS_FILE.read_text(encoding="utf-8")

SYSTEM = (
    "They are a quotation assistant for a wholesale distributor. "
    "They draft quotes for a salesperson and never send quotes to customers. "
    "They may only use facts in retrieved rows. Rows may come from Business Central or another ERP; "
    "source_system is metadata, not a reason to invent data. "
    "Never invent SKUs, prices, stock, lead times, IP ratings, amperage, pole counts, or competitor prices. "
    "If a requested spec is missing or contradicted, list it in exceptions and use status refuse or draft_with_exceptions. "
    "If retrieval is empty, status must be refuse. "
    "Flag incompatible pairs using compatible_with. "
    "Do not promise next-day unless a retrieved row states it. "
    "Every line source must be source_system:source_id. "
    "Return JSON: status, exceptions, lines[{item_id,qty,price_eur,stock_qty,lead_time_days,source}], customer_draft_markdown."
)

workflow = {
    "name": "QuoteGround CRONUS POC" if DEMO == "cronus" else "QuoteGround MRO POC",
    "nodes": [
        {
            "parameters": {},
            "id": "manual-trigger",
            "name": "Manual Trigger",
            "type": "n8n-nodes-base.manualTrigger",
            "typeVersion": 1,
            "position": [0, 300],
        },
        {
            "parameters": {
                "assignments": {
                    "assignments": [
                        {
                            "id": "rfq",
                            "name": "rfq_text",
                            "value": DEFAULT_RFQ,
                            "type": "string",
                        }
                    ]
                },
                "options": {},
            },
            "id": "set-rfq",
            "name": "Set RFQ Text",
            "type": "n8n-nodes-base.set",
            "typeVersion": 3.4,
            "position": [220, 300],
        },
        {
            "parameters": {"jsCode": JS},
            "id": "lookup-catalog",
            "name": LOOKUP_NAME,
            "type": "n8n-nodes-base.code",
            "typeVersion": 2,
            "position": [440, 300],
        },
        {
            "parameters": {
                "method": "POST",
                "url": "https://api.openai.com/v1/chat/completions",
                "authentication": "genericCredentialType",
                "genericAuthType": "httpHeaderAuth",
                "sendBody": True,
                "specifyBody": "json",
                "jsonBody": (
                    "={{ JSON.stringify({ model: 'gpt-4o-mini', temperature: 0, "
                    "response_format: { type: 'json_object' }, messages: ["
                    "{ role: 'system', content: $json.system_prompt || '"
                    + SYSTEM.replace("'", "\\'")
                    + "' },"
                    "{ role: 'user', content: JSON.stringify({ rfq_text: $json.rfq_text, retrieved_rows: $json.retrieved }) }"
                    "] }) }}"
                ),
                "options": {},
            },
            "id": "openai-draft",
            "name": "Draft or Refuse (OpenAI)",
            "type": "n8n-nodes-base.httpRequest",
            "typeVersion": 4.2,
            "position": [700, 300],
            "notes": "Create Header Auth credential: Name Authorization, Value Bearer <OPENAI_API_KEY>",
        },
        {
            "parameters": {
                "jsCode": (
                    "const body = $json.choices ? $json : $json;\n"
                    "const raw = body.choices?.[0]?.message?.content || '{}';\n"
                    "let parsed;\n"
                    "try { parsed = JSON.parse(raw); } catch { parsed = { status: 'refuse', exceptions: ['Unparseable model output'], lines: [], customer_draft_markdown: raw }; }\n"
                    f"const lookup = $('{LOOKUP_NAME}').first().json;\n"
                    "return [{ json: { rfq_text: lookup.rfq_text, retrieved_count: lookup.retrieved_count, retrieved: lookup.retrieved, agent: parsed } }];"
                )
            },
            "id": "parse-agent",
            "name": "Parse Agent JSON",
            "type": "n8n-nodes-base.code",
            "typeVersion": 2,
            "position": [940, 300],
        },
    ],
    "connections": {
        "Manual Trigger": {"main": [[{"node": "Set RFQ Text", "type": "main", "index": 0}]]},
        "Set RFQ Text": {"main": [[{"node": LOOKUP_NAME, "type": "main", "index": 0}]]},
        LOOKUP_NAME: {"main": [[{"node": "Draft or Refuse (OpenAI)", "type": "main", "index": 0}]]},
        "Draft or Refuse (OpenAI)": {"main": [[{"node": "Parse Agent JSON", "type": "main", "index": 0}]]},
    },
    "active": False,
    "settings": {"executionOrder": "v1"},
    "meta": {"templateCredsSetupCompleted": False},
    "tags": [{"name": "capstone-round1"}],
}

OUT.write_text(json.dumps(workflow, indent=2), encoding="utf-8")
print("wrote", OUT)
