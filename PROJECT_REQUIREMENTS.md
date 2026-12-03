# Project Requirements

Living scope file. Update after teaching-staff feedback.

## 1. Project summary

- **Name:** QuoteGround — RFQ and Quotation Agent for wholesale distribution
- **Client persona:** Chleo, CEO of a **mid-market** EU industrial electrical / MRO wholesaler (~280 people; **not** an EU SME)
- **Market:** small and mid-sized wholesale distributors (agent + connectors reused; BC is the first ERP adapter)
- **Problem:** Sales takes 24–72 hours to answer RFQs by stitching ERP, PDFs, and tribal knowledge. Slow or wrong quotes lose the deal or ship the wrong part.
- **Target user:** Inside sales / account managers (human in the loop). Not an unsupervised customer chatbot in Round 1–2.
- **Pitch language:** English
- **Success (Round 1):** Chleo understands what the AI does, sees evidence, and can decide on a pilot.

## 2. Scope

### Must have (Round 1)

- [x] Sector, size, and starting use case documented
- [x] Four to six stakeholder charts with `charts_documentation.md`
- [x] n8n Cloud + Python POC that drafts a cited quote or refuses (six cases scored in `evaluation/eval_plan.md`; n8n live replay still needed for the demo)
- [x] Evaluation plan: 3–5 criteria, ≥5 scored cases (actuals pending live POC)
- [x] Cost and timeline with assumptions
- [ ] Teaching-staff presentation (deliver live; not a repo artefact)
- [x] `feedback/round1_decision.md` (KEEP; **peer** feedback captured; instructor notes still not claimed)

### Should have (Round 2)

- [x] Stronger POC (live BC Python path; mailbox Graph receive/send proven in controlled live tests)
- [ ] 2–5 minute backup recording file (`demo/BACKUP_RECORDING.md` — guidance ready; MP4 still for Nuno to record)
- [x] Working MVP (`mvp/app.py`, `mvp/api.py`, mailbox pipeline)
- [x] LangSmith runner + local experiment JSON; hosted project only if `LANGSMITH_API_KEY` is set
- [x] ROI (12 and 36 months), ≥6-risk matrix
- [x] EU AI Act classification pack
- [x] GDPR pack
- [x] Strategic plan with an explicit pilot
- [x] Final 12–15 minute pitch files (`presentation/build_slides_r2.py` → `round2_presentation.pptx`)
- [x] n8n schedules `POST /poll-once` for automatic **internal** processing (`n8n/MAILBOX_POLL.md`). Python remains the only quoting engine.
- [x] Event mode: a message is processed when it arrives, idempotently per Graph message id (`POST /process-mailbox-message`). Local PC: n8n polls Graph every minute (`n8n/workflow_local_events.json`). VPS: Graph change notifications (`POST /graph-notifications`, renewed by `n8n/workflow_graph_renew.json`). `/poll-once` stays as the alternative and safety net. Still internal review only, never send-to-customer (`n8n/EVENT_MODE.md`). Not yet run against a live mailbox: needs the owner's Graph credential and, on the VPS, the public HTTPS URL.

### Could have (only after required work)

- [ ] Interactive dashboard
- [ ] Light insight-writing agent on the charts
- [x] Real Microsoft Business Central live Item read (targeted query; OAuth in `.env`)

### Out of scope

- Autonomous order placement or shipment without human approval
- Live customer, supplier, or employee personal data
- CSV as an operational or customer-facing data source
- Automatic email to the original customer
- Dynamic pricing optimisation as the primary product
- Full CPQ / CAD configurator
- Multi-agent “dark factory” quoting with no audit trail

## 3. Smallest valuable MVP (Round 2 target)

Given a forwarded RFQ in the dedicated QuoteGround mailbox, return an internal draft or a clear refusal that:

1. Classifies the message (rfq / not_rfq / unclear) before BC lookup
2. Maps lines to SKUs only when item numbers are explicit and live BC returns them
3. Shows price, stock, and currency **only if retrieved from live BC** (Item API has no lead time)
4. Cites source (ERP row id)
5. Refuses or flags unknowns instead of inventing specs
6. Emails **only** the forwarding sales rep; the salesperson sends to the customer
7. Authorisation: QuoteGround processes only authenticated internal users who are members of QuoteGround-Senders, either directly or through an approved nested group. External users and guest accounts must remain unauthorised for the pilot.
8. If live catalogue rows exist, the internal HTML draft is still produced when the language model is unavailable. The model must not invent prices.

**Verified controlled live proof (PDF):** LIVE ATTACHMENT TEST 5 — sample_rfq.pdf → 1896-S / 1906-S qty 2 → live BC prices/availability → pictures → LLM draft without false unavailable warning → internal email only.

## 4. Transparency answer for Chleo

“The AI” is not a black box deciding prices. It is a retrieval-and-drafting assistant. Every numeric or technical claim must be traceable. Evaluation is pass/fail on citation, refusal, and factual match — first on paper (Round 1), then in LangSmith (Round 2).

## 5. AI-assisted build rules (auditability)

- Specs and decisions live in this file, `research/`, and `AGENTS.md`.
- Prompt versions live in `prompts/prompt_log.md` and need a human review line.
- Prefer small commits with intent in the message.
- Do not send real secrets to models.
- Do not retry a “send quote” side effect; retries only on read/lookup.
- Humans review generated quotes, code, and compliance claims before they are treated as client-ready.

## 6. Where it runs

- Operator PC (no administrator rights): native Python 3.14 venv and n8n on loopback (`docs/LOCAL.md`). No Docker Desktop and no WSL2.
- First client: the existing VPS compose, Caddy, and public hostname (`n8n/VPS.md`). Python remains the only quoting engine.
