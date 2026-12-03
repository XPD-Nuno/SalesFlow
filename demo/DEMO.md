# Round 2 demonstration

## Live path (preferred)

1. With n8n scheduling `POST /poll-once`, or for a manual pass: `python -m poc.mailbox_service --once` (see `n8n/MAILBOX_POLL.md`).
2. From an authorised sales mailbox, forward a PDF RFQ (`demo/attachments/sample_rfq.pdf`) to the QuoteGround mailbox.
3. Confirm one internal review email: Request fields split correctly; items 1896-S / 1906-S; live BC prices; pictures visual-only; Traceability cites live BC; To = sales rep only.
4. Optional CLI harness: `python poc/run_quote.py "Please quote 2 ATHENS desks (1896-S)."`
5. Non-RFQ / unknown item demos via CLI or a second forward.
6. Optional: `python poc/graph_scope_probe.py` (HTTP status only).
7. Eval: `python poc/run_eval_live.py` then `python evaluation/run_langsmith.py` if key set.
8. Automated suite: `python -m pytest -q` (77 passed at last full alignment run).

Narrate: customer → sales forward → QuoteGround mailbox → classify → live BC → **internal** email to the sales rep → human sends to the customer. Show To/CC/BCC. CSV is not used.

## n8n

Import `n8n/archive/workflow_live.json` only as a non-production harness. Operational quoting is Python. Round 1 `n8n/archive/workflow.json` must not send email.

## Backup if live BC or Graph fails

1. Play `demo/quoteground-r2-backup.mp4` once recorded (`demo/BACKUP_RECORDING.md`).
2. HTML previews: `demo/forwarded_request_preview.html`, `demo/live_picture_preview.html`.
3. Pytest / `evaluation/operational_test_results.md`.
4. JSON evidence: `evaluation/poc_results_live.json` if live eval was run.

A 2–5 minute screen recording is **required by the brief**. Guidance is ready; Nuno still records the MP4.
