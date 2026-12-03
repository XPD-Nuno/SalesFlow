# Capstone: QuoteGround — RFQ and quotation agent

Individual Ironhack AI Consulting capstone (Weeks 20–24). Round 1 pitch to Chleo. Round 2 consulting package plus MVP. **Presentation language: English.**

## Scenario

| Field | Choice |
|---|---|
| Sector | Wholesale distribution, industrial electrical / MRO (lighthouse) |
| Lighthouse company | Chleo’s firm, mid-market, ~280 people, ~€120M, EU — **not an SME** (EU SME staff threshold is <250) |
| Market | Small and mid-sized wholesale distributors |
| Product | ERP-connected quotation agent. First demo: **CRONUS** BC company. First connector: Business Central (reusable) |
| Client concern | “AI is not transparent. What *is* the AI?” |

The agent reads a forwarded RFQ, retrieves verified product and commercial facts from **live Business Central**, drafts an internal quotation for the forwarding sales rep, and refuses to invent specifications. The salesperson sends the quote to the customer.

## Repository map

| Path | What it is |
|---|---|
| `docs/ARCHITECTURE.md` | Architecture diagrams (Portuguese): components, RFQ sequence, n8n target, event mode |
| `architecture/reusable_connectors.md` | How BC, other ERPs, and other wholesale verticals plug in |
| `research/` | Sector, opportunities/risks, use cases |
| `charts/` | Five stakeholder charts |
| `n8n/` | Operational live workflow (no CSV), Round 1 historical CSV workflow, mailbox docs, 26-case tests |
| `poc/` | Python twin of the agent (same prompt, BC connector) |
| `evaluation/` | Criteria and scored mini-set |
| `presentation/round1_outline.md` | 8-slide English pitch (5–7 min) |
| `research/use_case_definition.md` | Round 2 scoped use case (KEEP) |
| `mvp/` | Streamlit + FastAPI live BC draft |
| `planning/round2_audit.md` | Documentation inventory and R2 matrix |
| `roi_risk_assessment.md` | 12/36 month ROI and ≥6 risks |
| `eu_ai_act_compliance.md` / `gdpr_documentation.md` | Compliance packs (not legal advice) |
| `strategic_plan.md` | Explicit 60-day pilot |
| `presentation/round2_script.md` | 12–15 min pitch (authoritative deck: `round2_presentation.pptx`) |
| `n8n/MAILBOX_POLL.md` | n8n schedule plus one-shot Python poll (`workflow_orchestrator.json`) |
| `n8n/EVENT_MODE.md` | Event mode: process one message when it arrives (`POST /process-mailbox-message`; local per-minute n8n workflow; VPS Graph change notifications) |
| `feedback/round1_decision.md` | KEEP decision + peer feedback → Round 2 responses |
| `demo/DEMO.md` | How to demo; backup method |
| `docs/LOCAL.md` | Windows PC without admin: Python venv + n8n on localhost |

Production cutover for the first customer (local Windows PC, no Docker, to a VPS): [docs/PRODUCTION.md](docs/PRODUCTION.md).

## Setup

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

Add `OPENAI_API_KEY` (and BC OAuth fields) to `.env`. Never commit `.env`.

Windows 11 without administrator rights does not use Docker. Follow `docs/LOCAL.md` (`scripts/local/start.ps1`). The client host stays `n8n/VPS.md`.

```bash
python poc/bc_probe.py
python poc/bc_picture_probe.py 1896-S
python poc/preview_live_picture.py
python poc/run_quote.py
python -m poc.mailbox_service --once
python poc/run_eval_live.py
python evaluation/run_langsmith.py
streamlit run mvp/app.py
python -m pytest -q
python n8n/build_workflow_live.py
python presentation/build_slides_r2.py
```

CSV files under `data/` are Round 1 historical fixtures and `poc/run_eval.py` only. They are not an operational fallback. **Operational quoting is Python** (`poc/mailbox_service.py`, `mvp/app.py`, `mvp/api.py`). n8n schedules `POST /poll-once` (`n8n/workflow_orchestrator.json`, `n8n/MAILBOX_POLL.md`, `n8n/VPS.md`), or triggers one message at a time with `POST /process-mailbox-message` (`n8n/workflow_local_events.json` on the local PC; Graph change notifications on the VPS; `n8n/EVENT_MODE.md`). Either way a message yields one proposal. Historical graphs: `n8n/archive/workflow.json` and `n8n/archive/workflow_live.json`. Mailbox setup: `n8n/MAILBOX.md`. Customer onboarding: `n8n/CUSTOMER_ONBOARDING.md`. Graph permissions: `n8n/GRAPH_PERMISSIONS.md`. Exchange RBAC: `n8n/EXCHANGE_RBAC_RUNBOOK.md`. Email ports: `architecture/email_connectors.md`. Email tests: `n8n/EMAIL_TEST.md`. Backup video: `demo/BACKUP_RECORDING.md`.
