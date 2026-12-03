# Email intake and internal output

Operational design: the **sales rep forwards** a customer RFQ to the **dedicated QuoteGround mailbox**. QuoteGround classifies, reads **live BC only**, and sends a **new internal email to that sales rep**. It never emails the customer.

Graph receive/send is implemented in `poc/graph_mail.py` and has been executed in controlled live mailbox tests (including LIVE ATTACHMENT TEST 5 - PDF RFQ). Scheduled automatic internal processing: `n8n/MAILBOX_POLL.md`. Pytest also covers synthetic payloads.

**Do not** use real customer or employee mailboxes in class beyond the approved pilot synthetic/demo pattern.

## Process

1. Customer emails the sales rep (outside QuoteGround).
2. Sales rep forwards to `QUOTEGROUND_MAILBOX_ADDRESS`.
3. Authenticated Graph `from` of the received message = responsible sales rep (not a From: line in the body).
4. Duplicate / loop / auto-reply / unapproved sender → stop. No BC. No mail to the customer.
5. Classify `rfq` | `not_rfq` | `unclear`.
6. Extract explicit item numbers only (email + PDF/Word/Excel attachments).
7. Live BC targeted GET. BC down → technical failure. Item missing → cannot quote. **No CSV.**
8. Build the HTML quotation table from BC rows. If the language model is down, still send that table internally with a warning.
9. New internal message: To = sales rep, CC/BCC empty, header `X-QuoteGround-Internal: true`.
10. Sales rep reviews and replies to the customer manually.

## Fastest test (no mailbox)

```bash
python -m pytest tests/test_operational_flow.py tests/test_mailbox_auth.py tests/test_mailbox_poller.py -q
python poc/run_quote.py "Please quote 2 ATHENS desks (1896-S)."
```

Streamlit: `streamlit run mvp/app.py` (developer harness; still live-BC-only).

Operational mailbox: n8n calls `POST /poll-once`, or `python -m poc.mailbox_service --once` for a manual pass. See `n8n/MAILBOX_POLL.md`.

## Live mailbox proof

Controlled PDF forward proved shared-mailbox receive, attachment extraction, live BC facts, pictures, LLM drafting, Traceability, and internal-only Graph send. Customer was not emailed.
