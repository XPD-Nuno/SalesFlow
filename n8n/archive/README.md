# Archived n8n workflows

These JSON files are historical harnesses. They are not the pilot scheduler.

| File | What it was |
|---|---|
| `workflow.json` | Round 1 CRONUS CSV proof. Must not send email. |
| `workflow_mro.json` | Electrical/MRO CSV story. Historical. |
| `workflow_live.json` | Non-production live-BC graph. Python quotes instead. |

The scheduler is `../workflow_orchestrator.json`. It only calls `POST /poll-once`.
