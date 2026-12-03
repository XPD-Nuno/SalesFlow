# Event mode: process one message as soon as it arrives

The owner's rule: when a mail reaches the QuoteGround mailbox, the system handles that quotation request with Business Central. The sales rep gets one **internal** review mail. Nothing goes to the customer.

Python stays the only quoting engine. n8n and Microsoft Graph only say "this message exists". Python fetches it, runs the existing pipeline (authorisation, classification, live Business Central lookup, cited draft, send guard) and sends the internal review.

All values below are placeholders. Real mailbox, tenant, company and item identifiers live only in the local `.env` and in n8n credentials.

## Three ways to trigger the same quoting path

| Mode | Trigger | Where | Workflow or route |
|---|---|---|---|
| Local events | n8n asks Graph for unread messages every minute and calls the API once per message | Windows PC, no Docker, no public URL | `n8n/workflow_local_events.json` calls `POST /process-mailbox-message` |
| VPS events | Graph calls the API when a message is created | VPS behind Caddy | `POST /graph-notifications`, renewed by `n8n/workflow_graph_renew.json` |
| Scheduled sweep (unchanged) | n8n calls the API every 5 minutes on weekdays | either | `n8n/workflow_orchestrator.json` calls `POST /poll-once` |

`/poll-once` is not removed and not deprecated. It is the alternative, and on the VPS it is the safety net for a notification that never arrives. All three share one dedupe store and one in-process lock, so a message reached by two paths still produces one proposal.

Run one trigger as the main path. Do not activate `workflow_local_events.json` and `workflow_orchestrator.json` together on the PC; it is safe (dedupe) but pointless load.

## API contract: `POST /process-mailbox-message`

| Item | Value |
|---|---|
| Header | `X-SalesFlow-Key: <SALESFLOW_API_KEY>` (same key as every other route; missing or wrong key gives 401, unset key on the server also gives 401) |
| Body | `{"mailbox_message_id": "<Graph message id>", "mailbox": "<optional>"}` |
| `mailbox` | Optional. If sent, it must equal `QUOTEGROUND_MAILBOX_ADDRESS` or the call is refused (`wrong_mailbox`) before any Graph call |
| Subject, body, attachments | Never sent by the caller. Python reads them from Graph |

Response (HTTP 200 for every business outcome; 401 and 422 for auth and a missing id):

```json
{
  "status": "internal_email_sent",
  "mailbox_message_id": "<echo of the request>",
  "already_processed": false,
  "internal_email_sent": true,
  "retryable": false,
  "error_category": null,
  "send_to_customer": false,
  "human_must_review_before_send": true
}
```

The response never contains the mail body, the draft, the recipient or any credential.

| `status` | Meaning | `retryable` | What the caller does |
|---|---|---|---|
| `internal_email_sent` | Quoted (or refused for a stated reason) and the internal review was sent | false | Done |
| `duplicate_skipped` | Already handled, or the mail is QuoteGround's own (`error_category` tells which). `already_processed` is true only for a real duplicate. The message is marked read | false | Done |
| `sender_rejected` | Wrong mailbox, auto-reply, or sender not authorised (`error_category`) | false | Stop |
| `message_not_found` | Graph has no such message in the mailbox | false | Stop |
| `invalid_request` | Empty id | false | Stop |
| `internal_email_failed` | The internal mail could not be sent. `graph_send_failed` leaves the message unread and is retried up to `QUOTEGROUND_SEND_RETRY_LIMIT` (default 3); `send_retries_exhausted` and send-guard rejections are final | true only for `graph_send_failed` | Retry, or let the next unread sweep do it |
| `technical_failure` | `graph_fetch_failed` (transient is retryable, 401/403 is not), `processing_failed` (retryable, bounded by the same limit), `processing_retries_exhausted`, `mailbox_not_configured`, or a quote that failed after a notice was sent | see `retryable` | Alert; retry only when `retryable` |
| `processing_in_progress` | A poll or another message holds the pipeline longer than `QUOTEGROUND_EVENT_LOCK_WAIT_SECONDS` | true | Retry after a short delay |

### Why two calls never make two proposals

1. The Graph message is fetched and its `internetMessageId` becomes the dedupe key (`iid:<id>`), exactly as in the poll. The store is `QUOTEGROUND_PROCESSED_STORE` (`data/processed_message_ids.local.json` locally, the `salesflow-dedupe` volume on the VPS).
2. The pipeline records the key before it sends, so a second call is `duplicate_skipped` and never reaches Business Central or the send step.
3. One lock covers every pipeline run in the API process, so two simultaneous calls (or a poll and an event) are serialised and the second sees the first one's key.
4. A failed send forgets the key but counts the attempt, so retries are bounded and a recovered send still gives one proposal.

The lock is per process. Run **one** uvicorn worker (the repository's `Dockerfile`, `docker-compose.yml` and `scripts/local/start.ps1` already do). If you add workers, move the dedupe store and lock to a shared backend first (`DedupeBackend` in `poc/intake.py` is the seam).

A crash between "key recorded" and "internal mail sent" leaves a message that later reads as a duplicate. This is how the poll already behaves; the audit log and the n8n alert are how it is noticed.

## Local mode: PC, no Docker, no public URL

n8n polls Graph itself, so nothing needs to reach the PC from the internet.

### What n8n needs: a Graph credential that can only read the mailbox

`workflow_local_events.json` lists unread message ids with an app-only token. Prefer a **separate** Entra app registration for this, with the Exchange role **Application Mail.Read** scoped to the QuoteGround mailbox (same management scope as in `n8n/EXCHANGE_RBAC_RUNBOOK.md`). Then the secret stored in n8n cannot send mail or read any other mailbox, and the Python app keeps its own credential. Reusing the Python app's credential also works but gives n8n a secret that can send mail; that is an owner decision.

In n8n create a credential of type **OAuth2 API**:

| Field | Value |
|---|---|
| Grant Type | Client Credentials |
| Access Token URL | `https://login.microsoftonline.com/<TENANT-ID>/oauth2/v2.0/token` |
| Client ID / Secret | from the n8n-only app registration |
| Scope | `https://graph.microsoft.com/.default` |
| Authentication | Send as Body |

Attach it to the node **List unread messages (Graph)** (the imported placeholder is `Graph mailbox read-only OAuth2 (attach in n8n)`).

### Steps

1. Start the local stack (`docs/LOCAL.md`). `.env` must have `SALESFLOW_API_KEY`, `QUOTEGROUND_MAILBOX_ADDRESS`, the Graph app values for Python, Business Central and OpenAI values.
2. Import `n8n/workflow_local_events.json` and, if not yet imported, `n8n/workflow_orchestrator_errors.json` (it is the error workflow).
3. Attach the OAuth2 credential above and the alert SMTP credential (node **Email event alert**).
4. Deactivate `QuoteGround orchestrator` (the 5-minute `/poll-once` workflow) so one trigger is main.
5. Smoke test with one controlled forward from an authorised sales rep: execute the workflow once by hand, expect one internal review mail, execute it again and expect none.
6. Activate **QuoteGround local mailbox events**.

The workflow runs every minute at any hour (`* * * * *`). Restrict it by editing the cron, for example `* 8-18 * * 1-5`, with the n8n timezone `Europe/Lisbon`.

If the PC is off or the API is down, nothing is lost: unread messages stay unread and the next minute after the stack is back picks them up. Messages already marked read are never touched.

n8n runs the per-message calls one after another. A message whose call fails after three tries is marked as an error item and the loop continues with the next one; the alert mail carries `status`, `error_category` and `retryable` only.

## VPS mode: Graph change notifications

Graph pushes a notification to a public HTTPS URL the moment a message is created in the Inbox. The API answers `202` immediately and quotes in the background.

| Route | Auth | Purpose |
|---|---|---|
| `POST /graph-notifications` | `clientState` in each notification (no shared key: Graph cannot send one) | Answers the `validationToken` handshake; accepts `created` notifications and lifecycle events |
| `POST /graph-subscription/renew` | `X-SalesFlow-Key` | Creates the Inbox subscription or extends it; body `{"recreate": true}` deletes and recreates it |

How `/graph-notifications` behaves:

- With `?validationToken=...` it returns the token as `text/plain`, status 200, no body parsing. Only when `GRAPH_NOTIFICATION_CLIENT_STATE` is set; otherwise 503.
- Otherwise every notification's `clientState` is compared in constant time with `GRAPH_NOTIFICATION_CLIENT_STATE`. One wrong or missing value rejects the whole delivery with 401 and nothing runs. Malformed JSON is 400, bodies over 256 KB are 413.
- Only `created` notifications start work, once per distinct message id, through the same `process_mailbox_message` as the endpoint above.
- Lifecycle events: `reauthorizationRequired` and `subscriptionRemoved` re-run the renewal; `missed` runs one unread sweep (the `/poll-once` code path).

Set up, renewal, Caddy and the checks are in `n8n/VPS.md`.

## What the owner still has to configure

See the PR description for the current list. In short: the values below are never in git.

| Item | Local | VPS |
|---|---|---|
| `SALESFLOW_API_KEY` | yes | yes |
| Graph credential for n8n (read-only, scoped) | yes | no |
| `GRAPH_NOTIFICATION_URL` and `GRAPH_NOTIFICATION_CLIENT_STATE` | no | yes |
| DNS A record and open ports 80/443 | no | yes |
| Alert SMTP credential in n8n | yes | yes |
| Exchange RBAC covers subscriptions for the Python Graph app (verify on first `renew`) | no | yes |
