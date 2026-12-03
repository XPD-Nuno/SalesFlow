# n8n POC documentation (Round 2 operational)

## What it does

Dedicated-mailbox-shaped payload in n8n is a **non-production harness**. Operational quoting is Python: `POST /poll-once` (`python -m poc.mailbox_service --once`) or `POST /process-forward` on `mvp.api`. n8n schedules that call. It is not a second quoting engine.

CSV is **not** in this workflow. The Round 1 file `archive/workflow.json` is historical only and must not send mail.

## Files

| File | Purpose |
|---|---|
| `archive/workflow.json` | Round 1 CSV lookup (historical; no email send) |
| `archive/workflow_live.json` | Historical n8n live-BC graph; **not** the operational quoting path |
| `workflow_orchestrator.json` | Scheduler: `POST /poll-once` on the Python service |
| `build_workflow_live.py` | Regenerates `archive/workflow_live.json` |
| `validate_intake.js` / `classify_rfq.js` / `extract_skus.js` / `map_bc.js` / `compose_internal_email.js` | Live path |
| `MAILBOX.md` / `MAILBOX_POLL.md` | Microsoft 365 + Graph; live controlled tests; n8n schedule |
| `EMAIL_TEST.md` | Synthetic and live mailbox test notes |
| `TEST_CASES.md` | CRONUS pastes + pointer to pytest suite |

## Credentials (n8n Cloud — you attach them)

- OAuth2 client credentials for **BC** (not the Graph secret).
- Header Auth Bearer for OpenAI.
- Separate Graph credentials for mailbox read/send when using the n8n harness.

## Executed vs not executed

| Step | This repo |
|---|---|
| Python intake, classify, extract, live-BC-only, compose internal email | Tested (`pytest`) |
| Graph mailbox receive + internal send | Controlled live tests executed (e.g. LIVE ATTACHMENT TEST 5) |
| n8n schedule + one-shot poll | Implemented; synthetic proof in `tests/test_mailbox_poller.py` and `tests/test_n8n_orchestrator.py` |
| n8n JSON graph | Generated; Cloud run is optional/non-production |
| Backup MP4 | Guidance ready; recording is student-side |

## Currency

Item `unitPrice` has no currency. Use `generalLedgerSetup.localCurrencyCode`.
