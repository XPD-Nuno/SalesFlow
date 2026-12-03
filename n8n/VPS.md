# QuoteGround on a small VPS

n8n schedules and alerts. Python (`mvp.api` → `poc.mailbox_service` / `poc.mailbox_process`) is the only quoting engine. Nothing in this folder sends mail to a customer.

Two ways to start a quote on the VPS: Microsoft Graph pushes a change notification to the API the moment a message arrives (event mode, below), or n8n polls with `POST /poll-once`. Both can run; they share one dedupe store. Contract and behaviour: `n8n/EVENT_MODE.md`.

This is a single-host layout for a pilot, for example a Hetzner CX22 or CAX11 around €4–5 per month. Check the current Hetzner price before ordering. Do not open this repository's ports on a laptop and call that production. The operator PC without administrator rights runs natively; see `docs/LOCAL.md`.

## What runs

| Service | Role | Network |
|---|---|---|
| `salesflow` | FastAPI quoting service | private `salesflow_private` only |
| `n8n` | Schedule trigger, HTTP call, alert | private, reached through Caddy |
| `caddy` | TLS, UI login, and one open API path for Graph | public 80 and 443 |

Port 8000 is not published. n8n calls `http://salesflow:8000` on the Docker network. Caddy proxies exactly one request to `salesflow:8000` from the internet: `POST /graph-notifications`, without the UI login (Graph cannot log in) and capped at 256 KB. Every other path and method on the public host goes to n8n behind basic auth, including `/poll-once`, `/process-mailbox-message` and `/health`.

The dedupe file lives on the `salesflow-dedupe` volume (`QUOTEGROUND_PROCESSED_STORE=/var/lib/salesflow/processed_message_ids.json`). The container filesystem is otherwise ephemeral.

## One-time host setup

1. Create the VPS with Ubuntu LTS and install Docker Engine plus the Compose plugin.
2. Point DNS for the n8n hostname at the VPS (A record).
3. Clone the repo. Copy `.env.example` to `.env` on the server. Never commit `.env`.
4. Fill `.env` on the server only:
   - `SALESFLOW_API_KEY` — long random string. The same value must be visible to n8n (the compose `env_file` does that).
   - `SALESFLOW_DOMAIN` — the public hostname.
   - `ACME_EMAIL` — mailbox for certificate notices.
   - `N8N_BASIC_AUTH_USER` — UI login name.
   - `N8N_BASIC_AUTH_HASH` — bcrypt hash, not the raw password. Generate it with `docker run --rm caddy:2.10.2 caddy hash-password` and paste the hash into `.env`.
   - `N8N_ENCRYPTION_KEY` — random string n8n uses to encrypt stored credentials.
   - Business Central, Graph, and OpenAI values already listed in `.env.example`.
   - Event mode only: `GRAPH_NOTIFICATION_URL` (`https://SALESFLOW_DOMAIN/graph-notifications`) and `GRAPH_NOTIFICATION_CLIENT_STATE` (random string, at most 128 characters, for example `openssl rand -hex 32`). Never reuse `SALESFLOW_API_KEY` for it.
5. `docker compose up -d --build`
6. Open `https://SALESFLOW_DOMAIN`, sign in at the Caddy prompt, then create the n8n owner account.
7. Import `n8n/workflow_orchestrator.json` and `n8n/workflow_orchestrator_errors.json`. Attach the alert mailbox credential inside n8n. Activate both workflows only after a manual `POST /poll-once` from the VPS looks right.
8. Confirm `GET /health` from inside the salesflow container. `ready.bc`, `ready.graph`, and `ready.openai` are booleans. The body must not contain tokens.

## Event mode: Graph change notifications behind Caddy

Do this after the steps above work with `/poll-once`. Keep the orchestrator active as a safety net until event mode has run for a few days.

### How the path is exposed

```
Microsoft Graph --HTTPS 443--> Caddy --(POST /graph-notifications only)--> salesflow:8000
```

`deploy/Caddyfile` has two `handle` blocks. The first matches `method POST` and `path /graph-notifications`, sets `request_body max_size 256KB` and proxies to `salesflow:8000`. The second is the existing n8n site with `basic_auth`. Nothing else reaches the API from outside, and port 8000 stays unpublished. TLS is a Let's Encrypt certificate that Caddy obtains for `SALESFLOW_DOMAIN` (ports 80 and 443 must be reachable; Graph only calls HTTPS with a valid public certificate).

The route has no shared key. Authentication is the `clientState` that Graph echoes in every notification; the API rejects anything else with 401 and starts no work.

### Steps

1. Set `GRAPH_NOTIFICATION_URL` and `GRAPH_NOTIFICATION_CLIENT_STATE` in the server `.env`, then `docker compose up -d --build` so the API and Caddy load them.
2. Check the path from outside the server (placeholder host):

   ```bash
   curl -sS -X POST "https://SALESFLOW_DOMAIN/graph-notifications?validationToken=ping"
   ```

   The body must be `ping`. A request with a wrong `clientState` must return 401 and anything but `POST /graph-notifications` must ask for the login.
3. Create the subscription from inside the stack so the key never leaves the host:

   ```bash
   docker compose exec salesflow python -c "import os, requests; r = requests.post('http://127.0.0.1:8000/graph-subscription/renew', headers={'X-SalesFlow-Key': os.environ['SALESFLOW_API_KEY']}, timeout=60); print(r.status_code, r.text)"
   ```

   Expected: `200` and `{"status":"created","expires_at":"..."}`. Graph calls the validation URL while this request runs, so step 2 must already pass. A `502` with `subscription_create_failed` means Graph refused the subscription (check the validation answer, the HTTPS certificate and the Graph app's mail permission); `503` names the missing setting.
4. Import `n8n/workflow_graph_renew.json`. Attach nothing new: it uses `SALESFLOW_API_KEY` and `SALESFLOW_BASE_URL` from the environment, and the existing error workflow alerts when a renewal fails. Activate it. It calls `POST /graph-subscription/renew` every day at 07:00 and each call extends the subscription to about 70 hours (Graph allows at most 4230 minutes for mail), so one missed day does not expire it.
5. Forward one controlled test RFQ from an authorised sales rep. Expect one internal review mail within seconds. The same message delivered twice by Graph (it can) still yields one mail.

### Operation

- Graph answers lifecycle events on the same URL. `reauthorizationRequired` and `subscriptionRemoved` re-run the renewal, `missed` runs one unread sweep.
- Rotating `GRAPH_NOTIFICATION_CLIENT_STATE`: change it in `.env`, restart the API, then call renew with body `{"recreate": true}`. A subscription keeps the secret it was created with.
- If notifications stop (certificate, DNS, subscription expired), `/poll-once` still finds unread mail. That is why the orchestrator stays active.
- Never put the `clientState`, the API key or any message id in a ticket, a chat or the repository. The renew response and the logs carry statuses and expiry only.
- Run one `salesflow` container with one uvicorn worker.

## Checks

```bash
docker compose exec salesflow python -c "import urllib.request; print(urllib.request.urlopen('http://127.0.0.1:8000/health').read().decode())"
```

A public request to port 8000 should fail. The customer is never a recipient. Sales still sends any customer reply.
