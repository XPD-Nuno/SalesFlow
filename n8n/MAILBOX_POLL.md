# Mailbox schedule (n8n) and one-shot poll (Python)

QuoteGround processes authorised forwards on a schedule. The sales rep forwards an RFQ and later receives an **internal** review email. Nobody has to launch that individual run by hand, and nobody has to leave a terminal process running.

It does **not** email the customer. Sales still reviews and sends any customer reply.

## Who does what

| Piece | Role |
|---|---|
| `n8n/workflow_orchestrator.json` | Every 5 minutes, weekdays 08:00–18:00 (`*/5 8-18 * * 1-5`). `POST /poll-once` with `X-SalesFlow-Key`. Alerts on `internal_email_failed` or `technical_failure`. |
| `n8n/workflow_orchestrator_errors.json` | Separate error workflow when the poll call itself fails. |
| `poc/mailbox_service.py` | One poll: read the mailbox, quote in Python, send the internal review, exit. |
| `mvp/api.py` | `POST /poll-once` wraps that poll. `POST /process-mailbox-message` handles one message by Graph id. n8n is not a second quoting engine. |

Business hours are the cron expression in the Schedule node. Change the expression to change the hours. The n8n timezone should be `Europe/Lisbon` (set in `docker-compose.yml`). The status log `data/mailbox_poll.log` is gitignored.

Windows PC without administrator rights: `docs/LOCAL.md` (Python venv + n8n on localhost; the start script sets `Europe/Lisbon`). VPS with Docker, TLS, and credentials: `n8n/VPS.md`.

## Event mode (alternative trigger)

Instead of sweeping every 5 minutes, one message can be processed as soon as it arrives: `POST /process-mailbox-message` with the Graph message id (n8n polls Graph every minute on the local PC: `n8n/workflow_local_events.json`; on the VPS Graph pushes to `POST /graph-notifications`). It reuses this poll's pipeline, send rules, dedupe store and retry limit, so a message reached by both paths still gets one proposal. `/poll-once` stays as the alternative and as the safety net. See `n8n/EVENT_MODE.md`.

## Manual one-shot

```bash
python -m poc.mailbox_service --once
```

The command always processes unread messages once and exits. `--once` is accepted so older notes still work. There is no stop file and no Windows scheduled task.

## Configure

In local `.env` (never commit):

```env
QUOTEGROUND_MAILBOX_POLL=true
QUOTEGROUND_AUTH_MODE=entra_group
QUOTEGROUND_MAILBOX_ADDRESS=...
QUOTEGROUND_AUTHORISED_GROUP_ID=...
GRAPH_TENANT_ID=...
GRAPH_CLIENT_ID=...
GRAPH_CLIENT_SECRET=...
SALESFLOW_API_KEY=...
SALESFLOW_ALERT_FROM=quoteground@example.test
SALESFLOW_ALERT_TO=ops@example.test
```

Replace the alert addresses with the pilot mailbox inside n8n. Do not commit real addresses.

## Monitor

- n8n execution list for the orchestrator.
- `GET /health` readiness booleans (`bc`, `graph`, `openai`). No secrets in that body.
- Poll log: `QUOTEGROUND_MAILBOX_LOG` (statuses only; no tokens or bodies). `data/*.log` is gitignored.
- Local audit: `data/audit.local.jsonl` (`cited_items`, `llm_used`, no secrets).

## Safety preserved

- Authorised senders only (Entra group in pilot)
- Exchange RBAC mailbox scope unchanged
- Internal To = forwarding sales rep; CC/BCC empty
- Customer never automatic recipient
- Persistent dedupe store; mark-as-read only after a successful send (bounded retries if send fails)
- Loop prevention on QuoteGround mailbox / marker headers
- Fail-closed quotation; live BC evidence; pictures visual-only
- API key required on `/poll-once`. One poll at a time.

## Controlled proof

Synthetic proof (no live Graph):

`python -m pytest tests/test_mailbox_poller.py tests/test_poll_api.py tests/test_n8n_orchestrator.py -q`

Live smoke (after n8n is activated): forward one authorised PDF RFQ once; confirm a single internal review email; confirm no second email on the same message; confirm the customer inbox is empty.
