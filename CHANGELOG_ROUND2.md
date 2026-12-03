# Round 2 change log

## 2026-10-28 (n8n schedules the poll)

- Removed the always-on `run_forever` loop and the Windows Task Scheduler scripts.
- n8n `workflow_orchestrator.json` calls `POST /poll-once`. Python remains the only quoting engine.
- Docs: `n8n/MAILBOX_POLL.md`, `n8n/VPS.md`.

## 2026-10-03 (Round 2 alignment: auto poll, feedback, deck)

- Continuous mailbox poller: `python -m poc.mailbox_service` (interval, stop file, log). Optional Windows Task Scheduler scripts under `scripts/`. Docs: `n8n/MAILBOX_POLL.md`.
- Controlled proof: `tests/test_mailbox_poller.py` (one internal send, duplicate skip, loop blocked, no customer recipient).
- Peer feedback captured in `feedback/round1_decision.md` with Round 2 evidence mapping (not instructor notes).
- Windows backup-video guidance: `demo/BACKUP_RECORDING.md`, narration + shot list.
- Authoritative deck regenerated from `presentation/build_slides_r2.py`; speaker scripts and status docs updated for LIVE ATTACHMENT TEST 5 and current pytest count.
- Docs no longer claim Graph mailbox receive/send are unexecuted.

## 2026-10-03 (LLM with pictures + BC evidence trail)

- Cause: after item pictures were added, `draft_quote` JSON-encoded full retrieved rows including `jpeg_bytes`, which raised `TypeError` and surfaced as “Language model unavailable”.
- Fix: send commercial facts only to the model (picture status/note, no image bytes). Genuine missing-key / API failures still fail open to the BC facts table.
- Traceability in the internal email now lists item, unit price, availability, and live BC source id, stating facts are not from email/attachment/picture/LLM.
- Local audit rows include `cited_items`, `llm_used`, and `retrieval_source` (still no bodies, tokens, or customer addresses).

## 2026-10-03 (Request section: Graph HTML forwards)

- Cause: Graph HTML bodies were tag-stripped to spaces, so From/Sent/To/Subject and the message collapsed into one field; entities such as `&lt;` were then double-escaped in the review HTML.
- Graph intake now converts HTML to plain text with line breaks and decoded entities. Request parsing expands flattened Outlook headers and keeps From to the sender only.
- Limitation: if Graph text has no recoverable From/Sent/Subject labels, only the authenticated original-customer email (when known) is shown for From; Sent is omitted rather than invented.
- Preview: `python poc/preview_forwarded_request.py` → `demo/forwarded_request_preview.html`.

## 2026-10-03 (BC item pictures via pictureContent)

- Root cause: SaaS BC returns `pictureContent@odata.mediaReadLink` at `/items({id})/picture/pictureContent`. The older `/picture({id})/content` path returned query-syntax 404 even when the Item Card had an image.
- Retrieval now follows the mediaReadLink (same BC host only), then `/picture/pictureContent`, then the legacy content path.
- Missing picture → clean “No image”. Technical picture failure → quote continues; Needs attention notes the failure. Pictures remain visual context only.
- Probe: `python poc/bc_picture_probe.py 1896-S`. Preview: `python poc/preview_live_picture.py` → `demo/live_picture_preview.html`.

## 2026-10-03 (internal Request section)

- Internal review email now summarises a forwarded RFQ instead of dumping subject, headers, sales note, attachment marker, and extracted text as one block.
- Extracted item numbers stay labelled by source (forwarded email vs attachment). Attachment filenames remain in Attachments read.
- If Graph text has no From/Sent/Subject lines, Sent cannot be reconstructed; From may still come from the parsed original sender.
- Local preview: `python poc/preview_forwarded_request.py` writes `demo/forwarded_request_preview.html`.

## 2026-10-03 (RFQ attachments: PDF, Word, Excel)

- Read `.pdf`, `.docx`, and `.xlsx` as untrusted request text (pypdf, python-docx, openpyxl). Macros, encrypted/unreadable files, `.doc`/`.xls` still fail closed for manual review.
- Graph keeps raw attachment bytes so Office/PDF files are not UTF-8-decoded away.
- Local samples: `python poc/preview_attachment_rfqs.py`

## 2026-10-03 (internal review email layout)

- Outlook-oriented HTML for the internal sales-review message (nested tables, clearer hierarchy). Catalogue figures, recipients, and fail-closed behaviour are unchanged.
- Local preview: `python poc/preview_internal_email.py` writes `demo/internal_email_preview.html`.

## 2026-10-01 (single Python path, LLM-optional HTML)

- Operational quoting is Python. n8n live workflow is a non-production harness.
- If BC returns rows, the HTML sales draft is composed even when the LLM is down or invalid.
- Connector field is `unit_price` (currency from BC G/L). Scoring uses the HTML draft.
- Streamlit shows the HTML table and no longer requires an OpenAI key.
- Hyphenated item codes with a digit are extracted (still no description-to-SKU mapping).
- Append-only `data/audit.local.jsonl` (no bodies or tokens).

## 2026-09-30 (pilot readiness: transitive group, pictures, HTML draft)

- Kept `POST /users/{id}/checkMemberGroups` (transitive). Least application permissions: `User.ReadBasic.All` + `GroupMember.Read.All`. `Directory.Read.All` not required; `/directoryObjects/{id}/checkMemberGroups` was rejected because it needs that broader role.
- Guests (`#EXT#`) rejected. Optional `QUOTEGROUND_INTERNAL_DOMAINS` (empty = Entra tenant + group only).
- BC item pictures after verified items; resize; CID embed; fail-open. HTML customer table in the internal draft.
- Docs: `n8n/GRAPH_PERMISSIONS.md`, `n8n/EXCHANGE_RBAC_RUNBOOK.md`, `n8n/CUSTOMER_ONBOARDING.md`. No automatic Entra Mail.* removal.

## 2026-09-30 (Graph mailbox adapter + Entra group auth)

- Microsoft Graph receive/send adapter (`poc/graph_mail.py`), poller (`poc/mailbox_service.py`), send guard, Entra `checkMemberGroups` authorisation.
- Exchange Application RBAC admin template (`n8n/exchange_app_rbac.ps1`). Tenant application of RBAC is **not** claimed.
- Settings centralised in `poc/settings.py`. Static email allowlist is test-only.

## 2026-09-29 (mailbox intake, fail closed, no operational CSV)

- Live path: classify → extract explicit item numbers → live BC only → internal email compose to the forwarding sales rep.
- Removed CSV fallback from `poc/pipeline.py`, Streamlit, API, n8n live mapper.
- 26 operational tests in `tests/test_operational_flow.py` (PASS).
- Mailbox Graph trigger/send documented in `n8n/MAILBOX.md` and **not executed** in this environment.

## 2026-09-26 (currency + script + email test)

- Currency from BC `generalLedgerSetup.localCurrencyCode` (n8n **GET BC Currency**; Python already preferred API over `BC_CURRENCY`).
- Removed hardcoded USD from live workflow Set node and `.env.example`.
- `presentation/round2_script.md` expanded to a full 12–15 min speaking script.
- `n8n/EMAIL_TEST.md`: how to test RFQ-from-email without sending to customers.

## Created

- `planning/round2_audit.md`
- `research/use_case_definition.md`
- `n8n/poc_documentation.md`, `extract_skus.js`, `map_bc.js`, `build_workflow_live.py`, `workflow_live.json` (generated)
- `mvp/app.py`, `mvp/api.py`, `mvp_documentation.md`
- `poc/sku_extract.py`, `poc/pipeline.py`, `poc/scoring.py`, `poc/run_quote.py`, `poc/run_eval_live.py`
- `evaluation/run_langsmith.py`, `evaluation/langsmith.md`
- `roi_risk_assessment.md`, `eu_ai_act_compliance.md`, `gdpr_documentation.md`, `strategic_plan.md`
- `demo/DEMO.md`, `demo/BACKUP_RECORDING.md`
- `presentation/build_slides_r2.py`, `presentation/round2_script.md`

## Changed

- `poc/bc_client.py`, `poc/bc_config.py`, `poc/connectors.py`, `poc/agent.py`, `poc/run_eval.py` (shared scorer)
- `feedback/round1_decision.md` (provisional KEEP; no fake staff quotes)
- `.env.example`, `config/bc_environment.example.json`, `requirements.txt`, `.gitignore`
- Docs: README, PROJECT_REQUIREMENTS, AGENTS, architecture note, prompt log, n8n connection, data README

## Not changed

- `.env` (not opened, not overwritten)
- Round 1 `workflow.json` CSV POC kept
- `data/cronus_items.csv` kept as fallback

## Removed

- None
