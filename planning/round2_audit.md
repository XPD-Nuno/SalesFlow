# Round 2 documentation audit

**Update 2026-10-28:** n8n schedules `POST /poll-once`. The always-on Python loop is retired. Python remains the only quoting engine. See `n8n/MAILBOX_POLL.md`.

**Update 2026-10-03:** Operational design is fail-closed live BC, dedicated mailbox intake, internal email to the forwarding sales rep. CSV is not an operational fallback. Controlled live Graph mailbox receive/send and PDF attachment proof completed (LIVE ATTACHMENT TEST 5). Backup MP4 still for Nuno to record.

**Date:** 2026-09-26  
**Rule:** `.env` was not opened. Secrets and tokens are not copied here.

## 1. Inventory (Capstone2 files reviewed)

| Path | Role |
|---|---|
| `README.md` | Repo map, setup |
| `AGENTS.md` | Agent constraints |
| `PROJECT_REQUIREMENTS.md` | Living scope |
| `COURSE_LEARNINGS.md` | Course rules applied |
| `requirements.txt`, `.gitignore`, `.env.example` | Runtime, secrets policy |
| `config/bc_environment.example.json` | Non-secret BC template |
| `feedback/round1_decision.md` | KEEP/CHANGE (was empty template) |
| `planning/round1_plan.md` | R1 structure |
| `research/sector_research.md`, `opportunities_risks.md`, `use_cases.md` | R1 research |
| `architecture/reusable_connectors.md` | Connector contract |
| `charts/CHART_INTENT.md`, `charts_documentation.md`, `generate_charts.py` | Five stakeholder charts |
| `cost_estimation/cost_analysis.md`, `timeline_estimate.md` | R1 cost / timeline |
| `data/*.csv`, `data/README.md` | Public/synthetic data |
| `evaluation/eval_plan.md`, `scored_cases.md`, `scored_cases_cronus.md`, JSON results | R1 eval |
| `n8n/*` | POC workflow, lookups, BC connection notes, test cases |
| `poc/*` | Agent, retrieve, connectors, BC client/probe, eval runners |
| `prompts/prompt_log.md` | Prompt versions |
| `presentation/round1_outline.md`, `round1_script.md`, `build_slides.py` | R1 pitch |
| Ironhack KB Week20 briefs 01–06 (outside repo, official grading) | Authoritative R2 list |

Binary/generated assets (pptx/png) may exist locally and were not all indexed by search; they remain Round 1 artefacts and were not deleted.

**Not reviewed:** `.env` (forbidden).

## 2. Concise project picture

- **What it does:** Drafts a salesperson quote from verified catalogue/ERP rows and refuses when facts are missing.
- **Problem:** RFQs take 1–3 days while buyers decide in about 4 hours; wrong specs cost money.
- **Stakeholder:** Chleo, mid-market electrical/MRO wholesaler ~280 people; users = inside sales; human still sends.
- **Scope:** One capability — cited draft/refuse. No auto-send, no live customer PII, BC first connector.
- **Value:** Faster first draft, fewer invented specs, time already on payroll; win-rate not booked until measured.
- **Architecture:** Intake → retrieve connector rows → LLM JSON draft → human gate. Model never sees BC as a special case.
- **POC:** n8n + CSV CRONUS lookup + OpenAI; Python twin `run_eval.py`.
- **Round 1 results:** Six CRONUS cases passed on CSV Python; n8n RFQ-01/05 documented; live BC probe later **PASS**.
- **Decisions:** ERP-agnostic prompt; CRONUS first; CSV until live auth; LangSmith only R2.
- **Assumptions:** See `company_scenario.csv` and cost file (4% errors, 12h/week quoting, €45k midpoint, €400/mo).
- **Limits:** Item API has no lead-time field; n8n Cloud live OAuth must be attached in n8n (secret not in git); staff feedback missing.
- **Outstanding (before this R2 pass):** MVP app, live targeted lookup in the quote path, LangSmith, ROI 12/36, 6+ risks pack, AI Act, GDPR, strategy, R2 deck, backup recording file.

## 3. Round 1 status

| Item | Status |
|---|---|
| Research, charts, cost, eval table, n8n CSV POC, English pitch files | Complete |
| Teaching-staff presentation | Not evidenced in repo |
| `round1_decision.md` with real feedback | Incomplete (now provisional KEEP) |
| Live BC OAuth/companies/items | Complete (probe) |
| Live lookup inside quote workflow | Was missing (now implemented in Python MVP) |
| Carry into R2 | Connector contract, C1–C4, six RFQs, HITL, CRONUS company, cost assumptions |
| KEEP/CHANGE | **Conflict:** brief requires post-pitch decision; file was empty. **KEEP provisional.** Do not treat as staff sign-off. |

## 4. Round 2 requirements matrix

| Requirement | Source | Status before R2 build | Evidence | Work | Output | Acceptance |
|---|---|---|---|---|---|---|
| use_case_definition.md | Brief / planning template | Missing as named file | `research/use_cases.md` | Write R2 definition + KEEP | `research/use_case_definition.md` | Problem, stakeholders, success, out of scope, R1→R2 |
| Stronger POC + 2–5 min recording | Brief | CSV n8n exists; recording missing | workflow.json, screenshots if local | Live n8n JSON + demo script | `n8n/archive/workflow_live.json`, `demo/` | Reproducible; backup method documented |
| Working MVP | Brief / rubric | Python agent only | `poc/agent.py` | Streamlit + API | `mvp/` | Runs; error handling; no send |
| mvp_documentation.md | Rubric | Missing | — | Write | `mvp_documentation.md` | Someone else can start it |
| poc_documentation.md | Template | Partial `workflow_documentation.md` | n8n docs | Update for live | `n8n/poc_documentation.md` | Limits vs production |
| LangSmith dataset, traces, experiment, evaluator | Brief | None | C1–C4 scorer | `evaluation/run_langsmith.py` | `evaluation/langsmith.md` + JSON | Hosted if key present; else local experiment + honest gap |
| ROI 12 and 36 months | Brief / rubric | Sketch only | cost_analysis, company_scenario | Full model | `roi_risk_assessment.md` | Assumptions labelled; time ≠ cash |
| ≥6 risks | Rubric | Table in opportunities_risks | that file | Expand | same ROI/risk file | L/I/mitigation |
| EU AI Act | Brief | First-pass paragraph | opportunities_risks | Pack | `eu_ai_act_compliance.md` | Classification + reasoning; not legal advice |
| GDPR | Brief | First-pass paragraph | same | Pack | `gdpr_documentation.md` | Flows, bases, short DPIA, rights, transfers |
| Strategic plan + explicit pilot | Brief | Timeline sketch | timeline_estimate | Write | `strategic_plan.md` | Entry/exit, HITL, stop conditions |
| Final presentation 12–15 min | R2 presentation guide | R1 8-slide deck | round1_* | New deck/script | `presentation/round2_*` | CEO/legal/CTO/ops; backup demo |
| Public/synthetic data | Brief constraints | Observed | data/README | Keep | — | No real customer PII |
| HITL send | AGENTS / use cases | Observed | agent prompt | Keep | — | No send endpoint |

## 5. Gap analysis (pre-implementation)

| Area | Existing | R2 need | Gap |
|---|---|---|---|
| Implementation | CSV lookup; full-catalogue live connector unused in eval | Targeted live items per RFQ | Wire `search_items` into pipeline |
| n8n | CSV Code node | Live HTTP + fallback | workflow_live; Cloud OAuth not testable from this laptop without n8n login |
| Evidence | CSV scores | Live scores + LangSmith | run_eval_live; hosted LangSmith depends on key |
| Docs | R1 pack | Named R2 files | Create listed outputs |
| Demo | Script for 8 slides | 10–12 R2 slides + recording | Recording file cannot be fabricated |

## 6. Conflicts (not silently resolved)

1. **`feedback/round1_decision.md` empty vs R2 start.** Authoritative for grading: Week20 brief (decision after staff pitch). Action: provisional KEEP, flag missing staff notes.
2. **`n8n/workflow_documentation.md` “does not prove live BC” vs probe PASS.** Authoritative for API: probe log 2026-09-26. Action: Python live path is proven; n8n live path is designed, Cloud execution still student-side.
3. **Architecture table “Round 2 = API stub + RAG” vs smallest MVP.** Authoritative: brief “one capability that works”. Action: live Item API, not datasheet RAG (R2 later / out of smallest MVP).
4. **CSV prices vs live unitPrice** (e.g. ATHENS desk 1000.8 CSV vs live 1000.8 historically; stock 4 vs 510). Authoritative for live eval: BC row. CSV remains fallback snapshot.
5. **Cost file “no live BC licence work €0” vs now live demo tenant.** Integration labour is in the €45k midpoint, not a new licence line. Flag as assumption.

Official R2 file names come from `02. capstone-planning-template.md` and `01. capstone_brief_clean.md` (Ironhack Knowledge Base Week20). Those override informal repo comments where they conflict.
