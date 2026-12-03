# Dedicated QuoteGround mailbox (Microsoft 365)

Pilot mailbox address (configure in **local** `.env` only; never hard-code in application logic):

`QUOTEGROUND_MAILBOX_ADDRESS` in `.env`

Placeholder in `.env.example`: `QUOTEGROUND_MAILBOX_ADDRESS=quoteground@example.test`

Loaded from `poc/settings.py` (`load_quoteground_settings().mailbox_address`).

## Assessment

| Area | Status |
|---|---|
| Classify / extract / live BC / compose internal mail | Implemented; synthetic tests executed |
| Authenticated-sender field (not body From) | Implemented; synthetic + live |
| Duplicate + loop | Implemented; synthetic + live |
| Microsoft Graph receive/send | **Implemented and executed** in controlled live mailbox tests (including LIVE ATTACHMENT TEST 5 - PDF RFQ) |
| Scheduled automatic internal processing | **Implemented** (n8n `POST /poll-once`); see `n8n/MAILBOX_POLL.md` |
| Entra group authorisation | **Implemented**; live group checks in pilot; mocked in CI |
| Exchange Application RBAC | **Documented** + used for scoped Graph mail; keep admin evidence |
| n8n Graph trigger | Documented non-production harness; operational mail is Python |

## Authorised senders (selected model)

QuoteGround processes only authenticated internal users who are members of QuoteGround-Senders, either directly or through an approved nested group.

External users and guest accounts must remain unauthorised for the pilot.

Object id in `QUOTEGROUND_AUTHORISED_GROUP_ID`. Graph `checkMemberGroups` is transitive. Guests (`#EXT#` in UPN) are rejected. See `n8n/GRAPH_PERMISSIONS.md`.

| Alternative | Why not for this pilot |
|---|---|
| Env email allowlist | Requires redeploy to add/remove people |
| Mail-enabled security group | Needed for Exchange addressing, not for Graph `checkMemberGroups` |
| App roles | Also no-code membership, poorer UX for a sales team |
| Direct membership only | Nested “sales managers” groups would fail; Graph `checkMemberGroups` is **transitive** |

Membership cache: `QUOTEGROUND_MEMBERSHIP_CACHE_SECONDS` (default 60, max 120). Unavailable Graph → **fail closed** (`sender_rejected`, no BC, no LLM, no customer mail).

Entra Graph permissions for membership (directory, not mail): application `User.ReadBasic.All` and `GroupMember.Read.All`.

## Mail authentication

**App-only** client credentials (unattended shared mailbox). Delegated user login is the wrong model for a service.

Production credentials: prefer **certificate** or **federated credential**; client secret is acceptable only for class/pilot.

## Exchange Application RBAC (required)

Do **not** leave tenant-wide Entra `Mail.Read` / `Mail.ReadWrite` / `Mail.Send`. Microsoft documents that Entra grants **union** with RBAC and **defeat the mailbox scope**.

Assign Exchange roles only (template: `n8n/exchange_app_rbac.ps1`):

- `Application Mail.ReadWrite` (read + mark processed)
- `Application Mail.Send`

Scope: management scope on the configured QuoteGround mailbox (`QUOTEGROUND_MAILBOX_ADDRESS`). Do not hard-code a tenant domain in application code. Admin runbook: `n8n/EXCHANGE_RBAC_RUNBOOK.md`.

Positive test: `Test-ServicePrincipalAuthorization` on that mailbox (`InScope` true).  
Negative test: same cmdlet on another mailbox (`InScope` false), plus `python poc/graph_scope_probe.py` (prints **HTTP status only**).

## Graph operations (code)

`poc/graph_mail.py`, poller `poc/mailbox_service.py`.

- Schedule: import `n8n/workflow_orchestrator.json` (n8n calls `POST /poll-once`)
- One-shot: `python -m poc.mailbox_service --once`
- Details: `n8n/MAILBOX_POLL.md`

Recipient of the result = Graph `from.emailAddress` of the **received** message, re-checked by `poc/send_guard.py` immediately before send.

## Live proof (controlled)

LIVE ATTACHMENT TEST 5 - PDF RFQ: authorised forward with `sample_rfq.pdf` → extracted 1896-S / 1906-S qty 2 → live BC prices/availability → pictures → LLM draft → single internal review email → customer not emailed.

## n8n

Operational Python poller is the Microsoft connector. n8n Cloud may later HTTP-call the same pipeline. Manual Trigger remains a **non-production** harness.

## Suggested mailbox hygiene

Display name QuoteGround RFQ; direct sign-in blocked; external forwarding off; automatic replies off; access limited to admins + group `QuoteGround-Senders`.
