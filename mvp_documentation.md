# MVP documentation

## What it is

One capability: a sales rep forwards an RFQ to QuoteGround. The system classifies the message, reads **live Business Central only**, and composes an **internal** review email to that sales rep. It does not send mail to the customer, write BC sales quotes, or use CSV.

Streamlit and `POST /draft` are a **developer harness** (paste RFQ text). They use the same classifier and live-BC pipeline.

## Start

```bash
pip install -r requirements.txt
streamlit run mvp/app.py
python -m pytest tests/test_operational_flow.py
```

API:

```bash
uvicorn mvp.api:app --host 0.0.0.0 --port 8000
# Header on every route except GET /health and POST /graph-notifications: X-SalesFlow-Key: $SALESFLOW_API_KEY
# POST /draft {"rfq_text":"..."}
# POST /process-forward { authenticated_sender, subject, body, mailbox_message_id, ... }
# POST /poll-once  -> [{"status","error_category"}]  (no mailbox bodies)
# POST /process-mailbox-message {"mailbox_message_id":"<Graph id>"}  -> one status row, idempotent per message
# POST /graph-subscription/renew  -> create or extend the Inbox change-notification subscription
# POST /graph-notifications  -> Graph webhook (VPS only; authenticated by clientState, not by the key)
```

CLI:

```bash
python poc/run_quote.py "Please quote 2 ATHENS desks (1896-S)."
```

## Error handling

- Missing OpenAI key: the HTML catalogue table is still composed from live BC; the review email notes that the model was skipped.
- BC API error: `technical_failure`. **No CSV.**
- Item not in BC: `cannot_quote`. **No CSV.**
- Empty or missing item numbers: `cannot_quote` without description-to-SKU guessing.

## Environment (non-secret names)

`QUOTEGROUND_MAILBOX_ADDRESS`, `QUOTEGROUND_APPROVED_SENDERS`, `QUOTEGROUND_INTERNAL_DOMAINS`, `QUOTEGROUND_DEMO_SALES_REP`, `SALESFLOW_API_KEY`.  
BC and Graph secrets stay in `.env` / n8n credentials, never git. If `SALESFLOW_API_KEY` is unset, protected routes return 401.

## Limits

Lead time is not selected from BC Item v2.0. Attachments: `.txt` `.csv` `.md` `.pdf` `.docx` `.xlsx`, max 3, 1MB. Legacy `.doc`/`.xls` and macro files (`.docm`/`.xlsm`) are refused. Extracted attachment text is untrusted request input, never catalogue evidence. Production malware scanning is Exchange Online Protection (not implemented in Python).
