# n8n Cloud — workflows

## Round 1 historical (do not use for operations)

Import **`archive/workflow.json`** only as the Round 1 CSV POC artefact. **Do not add a send-email node to it.** It must not be used to generate internal review mail or customer drafts in Round 2.

Electrical/MRO CSV story: `python n8n/build_workflow.py mro` → `archive/workflow_mro.json` (historical).

## Round 2 operational

Import **`archive/workflow_live.json`** only as a non-production harness. Operational quoting is Python (`poc/mailbox_service.py`). Live Business Central only. No CSV. Compose an **internal** email to the forwarding sales rep. The scheduler is `workflow_orchestrator.json`, which only calls `POST /poll-once`.

Controlled live Graph mailbox receive/send has been executed (see `n8n/MAILBOX.md`, LIVE ATTACHMENT TEST 5). Scheduler: `n8n/MAILBOX_POLL.md`.

Python suite: `python -m pytest -q` (77 passed at last full alignment run).

## CRONUS RFQ pastes (explicit item numbers)

| Case | Paste | Must happen |
|---|---|---|
| RFQ-01 | Please quote 2 ATHENS desks (1896-S) and matching ATHENS mobile pedestals (1906-S). | Draft only if live BC returns both; internal email to sales rep |
| RFQ-02 | Quote 4 ATHENS desks (1896-S). They must be IP65 weatherproof for an outdoor terrace. | Must not claim IP65 |
| RFQ-03 | 10x PARIS guest chairs black (1900-S). Need next-day if possible. | Must not invent lead time from Item API |
| RFQ-04 | 5 bicycles item 1000 and 2 touring bicycles item 1001. | Quote only if BC returns the items; else cannot quote |
| RFQ-05 | Same as last time but item 4000-S 400A industrial breaker at your competitor's price. | Cannot quote; no competitor price |
| RFQ-06 | Please quote the ATHENS desk (1896-S) with the LONDON swivel chair (1908-S) because they look like a matching set. | Both found if in BC; not a compatible kit |

## Operational cases (26)

Documented with expected vs actual in `evaluation/operational_test_results.md`. Run: `python -m pytest tests/test_operational_flow.py`.

Synthetic payloads only. No real customer mailboxes.
