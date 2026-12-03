# Graph Report - workspace  (2026-10-29)

## Corpus Check
- 131 files · ~59,550 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 15 file(s) not represented in the graph (top: .csv 6, .pptx 6, .example 1)

## Summary
- 1071 nodes · 2019 edges · 85 communities (68 shown, 17 thin omitted)
- Extraction: 94% EXTRACTED · 6% INFERRED · 0% AMBIGUOUS · INFERRED: 123 edges (avg confidence: 0.88)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `b6d563d5`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- BusinessCentralApiError
- re
- pipeline.py
- test_attachments.py
- test_operational_flow.py
- compose_internal_email
- Chart 1 — Quote speed gap
- graph_mail.py
- build_slides.py
- os
- test_mailbox_poller.py
- EntraGroupAuthorisation
- load_quoteground_settings
- test_mailbox_auth.py
- connectors.py
- pathlib
- test_agent_llm.py
- json
- Round 2 change log
- What to record (2–5 minutes) — detailed plan
- Strategic plan (including explicit pilot)
- Round 1 Decision
- authz.py
- Round 2 speaking script
- GDPR documentation (QuoteGround)
- generate_charts.py
- Exchange Application RBAC runbook (administrator)
- Round 1 speaking script
- validate_intake.js
- api.py
- Project Requirements
- Dedicated QuoteGround mailbox (Microsoft 365)
- Use case definition (Round 2)
- ROI and risk assessment (Round 2)
- Course learnings applied to this capstone
- EU AI Act assessment (QuoteGround)
- lookup_cronus.js
- run_eval.py
- Sector research: wholesale distribution
- Architecture: reusable quotation agent
- Charts documentation
- compose_internal_email.js
- Continuous mailbox poller (Windows pilot)
- Round 1 build plan
- Round 2 documentation audit
- Cost analysis (Round 1 — upfront, consulting conversation)
- MVP documentation
- classify_rfq.js
- lookup_catalog.js
- n8n POC documentation (Round 2 operational)
- n8n POC — RFQ citation workflow
- QuoteGround Round 2 — short speaker notes
- Prompt log
- Opportunities and risks
- Agent constraints for this repository
- LangSmith evaluation (Round 2)
- Live Business Central connection
- First demo: Business Central CRONUS
- Graph permissions for QuoteGround membership
- n8n Cloud — workflows
- Use case proposals
- Timeline estimate
- Round 2 demonstration
- Evaluation plan (Round 1 — no LangSmith)
- Email intake and internal output
- extract_skus.js
- Capstone: QuoteGround — RFQ and quotation agent
- Rapid customer onboarding (pilot)
- Round 2 presentation files
- Backup narration (Windows recording)
- data/README.md
- BACKUP_SHOT_LIST.md
- operational_test_results.md
- scored_cases.md
- scored_cases_cronus.md
- scored_cases_live.md
- map_bc.js
- round1_outline.md
- intake.py
- build_workflow_live.py
- TechnicalFailure

## God Nodes (most connected - your core abstractions)
1. `run()` - 34 edges
2. `BusinessCentralApiError` - 32 edges
3. `BusinessCentralClient` - 32 edges
4. `process_message()` - 32 edges
5. `msg()` - 31 edges
6. `compose_internal_email()` - 27 edges
7. `IncomingMessage` - 24 edges
8. `load_quoteground_settings()` - 24 edges
9. `validate_intake()` - 20 edges
10. `GraphMailAdapter` - 18 edges

## Surprising Connections (you probably didn't know these)
- `2026-10-03 (LLM with pictures + BC evidence trail)` --references--> `draft_quote()`  [INFERRED]
  CHANGELOG_ROUND2.md → poc/agent.py
- `Email connectors and future portability` --references--> `AuthorisationProvider`  [INFERRED]
  architecture/email_connectors.md → poc/email_ports.py
- `Email connectors and future portability` --references--> `EmailReceiver`  [INFERRED]
  architecture/email_connectors.md → poc/email_ports.py
- `Email connectors and future portability` --references--> `EmailSender`  [INFERRED]
  architecture/email_connectors.md → poc/email_ports.py
- `test_draft_quote_missing_key_is_unavailable()` --uses--> `DraftModelError`  [INFERRED]
  tests/test_agent_llm.py → poc/agent.py

## Import Cycles
- None detected.

## Communities (85 total, 17 thin omitted)

### Community 0 - "BusinessCentralApiError"
Cohesion: 0.05
Nodes (37): BusinessCentralApiError, BusinessCentralClient, item_to_connector_row(), sanitize_http_body(), BcEnvironment, main(), _probe_bytes(), _safe_meta() (+29 more)

### Community 1 - "re"
Cohesion: 0.07
Nodes (28): LiveBusinessCentralConnector, extract_rfq(), _qty_for_sku(), strip_unrelated(), build_request_view(), _clean(), _display_email_message(), _display_from() (+20 more)

### Community 2 - "pipeline.py"
Cohesion: 0.20
Nodes (13): process_forward(), append_audit(), build_authorisation_provider(), validate_draft(), extract_original_customer(), IncomingMessage, run_once(), _audit() (+5 more)

### Community 3 - "test_attachments.py"
Cohesion: 0.11
Nodes (26): AttachmentExtractError, extract_attachment_text(), extract_docx(), extract_pdf(), extract_plain(), extract_xlsx(), _reject_macros(), _zip_names() (+18 more)

### Community 4 - "test_operational_flow.py"
Cohesion: 0.11
Nodes (37): DraftModelError, fake_bc(), good_draft(), msg(), run(), _static_auth_mode(), test_01_valid_single_item(), test_02_valid_multiple_items() (+29 more)

### Community 5 - "compose_internal_email"
Cohesion: 0.14
Nodes (24): assert_no_customer_recipients(), compose_internal_email(), internal_recipients(), subject_for(), content_id_for(), _jpeg(), main(), _br_text() (+16 more)

### Community 6 - "Chart 1 — Quote speed gap"
Cohesion: 0.06
Nodes (35): Chart 1 — Quote speed gap, Chart 2 — Quote-to-order conversion, Chart 3 — How sales spend their time, Chart 4 — Volume of wrong quotes (Chleo scenario), Chart 5 — Hours and money already locked in quoting (Chleo scenario), Detailed intent of each Round 1 chart, How the five charts work as one story, Sources (if asked) (+27 more)

### Community 7 - "graph_mail.py"
Cohesion: 0.07
Nodes (19): Current Microsoft model (implemented in code; tenant admin still required), Email connectors and future portability, IMAP/SMTP limitations (documented, not built), Why Microsoft for this pilot, EmailReceiver, EmailSender, GraphApiError, GraphMailAdapter (+11 more)

### Community 8 - "build_slides.py"
Cohesion: 0.13
Nodes (15): _bar(), _blank(), build(), _footer(), _lines(), _notes(), _picture(), _bar() (+7 more)

### Community 9 - "os"
Cohesion: 0.13
Nodes (5): classify_rfq(), classify_with_optional_llm(), _text(), _csv_set(), SettingsError

### Community 10 - "test_mailbox_poller.py"
Cohesion: 0.11
Nodes (15): ProcessedStore, clear_stop(), _configure_logging(), main(), poll_interval_seconds(), request_stop(), run_forever(), stop_requested() (+7 more)

### Community 11 - "EntraGroupAuthorisation"
Cohesion: 0.11
Nodes (11): EntraGroupAuthorisation, GraphClient, QuoteGroundSettings, _Client, _settings(), test_entra_guest_rejected(), test_entra_member_ok(), test_entra_missing_group_unavailable() (+3 more)

### Community 12 - "load_quoteground_settings"
Cohesion: 0.38
Nodes (6): approved_senders(), demo_sales_rep(), internal_domains(), mailbox_address(), validate_outgoing(), load_quoteground_settings()

### Community 13 - "test_mailbox_auth.py"
Cohesion: 0.15
Nodes (8): StaticListAuthorisation, _synthetic_mailbox_env(), test_intake_skips_domain_allowlist_when_empty(), test_loop_when_sender_is_mailbox(), test_poll_requires_mailbox(), test_run_once_authorised_synthetic(), test_send_guard_rejects_customer_and_cc(), test_static_unauthorised()

### Community 14 - "connectors.py"
Cohesion: 0.12
Nodes (6): BusinessCentralConnector, CommercialConnector, CronusBusinessCentralConnector, CsvCatalogConnector, DocumentConnector, _row_to_record()

### Community 16 - "test_agent_llm.py"
Cohesion: 0.15
Nodes (6): rows_for_model(), cited_items_from_retrieved(), test_cited_items_from_retrieved_are_bc_evidence_only(), test_draft_quote_missing_key_is_unavailable(), test_draft_quote_succeeds_when_rows_include_picture_bytes(), test_rows_for_model_strips_picture_bytes()

### Community 17 - "json"
Cohesion: 0.19
Nodes (12): _cases(), _configure_langsmith_env(), main(), c1_c4(), target(), _sanitize(), _write_hosted_status(), run_quote() (+4 more)

### Community 18 - "Round 2 change log"
Cohesion: 0.11
Nodes (17): 2026-09-26 (currency + script + email test), 2026-09-29 (mailbox intake, fail closed, no operational CSV), 2026-09-30 (Graph mailbox adapter + Entra group auth), 2026-09-30 (pilot readiness: transitive group, pictures, HTML draft), 2026-10-01 (single Python path, LLM-optional HTML), 2026-10-03 (BC item pictures via pictureContent), 2026-10-03 (internal Request section), 2026-10-03 (internal review email layout) (+9 more)

### Community 19 - "What to record (2–5 minutes) — detailed plan"
Cohesion: 0.12
Nodes (16): Backup demonstration recording, Do not record, File and quality checks, Narration outline (about 3 minutes), Prepare first (do not record this), Recommended Windows approach, Repo preparation already available, Safe recording checklist (+8 more)

### Community 20 - "Strategic plan (including explicit pilot)"
Cohesion: 0.12
Nodes (15): Acceptance / exit, After a go, Entry criteria, Evaluation, GTM (two sentences), Human review, Journey, KPIs to move from pilot to broader use (+7 more)

### Community 21 - "Round 1 Decision"
Cohesion: 0.14
Nodes (13): Biggest risk, Clearest strength, Confusing / unconvincing, Decision, Explicitly not claimed, Feedback source, How Round 2 responds (evidence-backed only), If changing (+5 more)

### Community 22 - "authz.py"
Cohesion: 0.19
Nodes (5): CachedAuthorisation, AuthorisationProvider, AuthzDecision, test_cache_expires(), decide()

### Community 23 - "Round 2 speaking script"
Cohesion: 0.14
Nodes (13): Evidence checklist (do not over-claim), How this round differs from Round 1, Round 2 speaking script, Slide 10 — Ask, Slide 1 — Title, Slide 2 — Problem, Slide 3 — Solution, Slide 4 — Live proof (+5 more)

### Community 24 - "GDPR documentation (QuoteGround)"
Cohesion: 0.15
Nodes (12): Data flow (class), Data minimisation, Data-subject rights, GDPR documentation (QuoteGround), Lawful bases (production recommendation), Logging, Personal data in a real deployment, Retention (pilot recommendation — not legally approved) (+4 more)

### Community 25 - "generate_charts.py"
Cohesion: 0.38
Nodes (6): chart_conversion(), chart_error_cost(), chart_hours_back(), chart_response_time(), chart_sales_time(), _save()

### Community 26 - "Exchange Application RBAC runbook (administrator)"
Cohesion: 0.17
Nodes (11): Commands, Exchange Application RBAC runbook (administrator), Inventory (show before any removal), Negative access test, Positive access test, Required administrator roles, Required PowerShell modules, Rollback (+3 more)

### Community 27 - "Round 1 speaking script"
Cohesion: 0.17
Nodes (11): Does this match Round 1?, Round 1 speaking script, Slide 1 — Title, Slide 2 — What the AI is, Slide 3 — Chart 1 (speed), Slide 4 — Charts 2 and 3 (conversion + selling time), Slide 5 — Charts 4 and 5 (errors + capacity), Slide 6 — POC (two scored cases) (+3 more)

### Community 28 - "validate_intake.js"
Cohesion: 0.18
Nodes (9): approved, auto, domains, j, mailbox, mailboxExpected, prefixes, sender (+1 more)

### Community 29 - "api.py"
Cohesion: 0.20
Nodes (4): draft(), ForwardIn, health(), RfqIn

### Community 30 - "Project Requirements"
Cohesion: 0.18
Nodes (10): 1. Project summary, 2. Scope, 3. Smallest valuable MVP (Round 2 target), 4. Transparency answer for Chleo, 5. AI-assisted build rules (auditability), Could have (only after required work), Must have (Round 1), Out of scope (+2 more)

### Community 31 - "Dedicated QuoteGround mailbox (Microsoft 365)"
Cohesion: 0.20
Nodes (9): Assessment, Authorised senders (selected model), Dedicated QuoteGround mailbox (Microsoft 365), Exchange Application RBAC (required), Graph operations (code), Live proof (controlled), Mail authentication, n8n (+1 more)

### Community 32 - "Use case definition (Round 2)"
Cohesion: 0.20
Nodes (9): Company profile, Evolution from Round 1, Out of scope, Problem, Solution, Stakeholders, Success criteria, Supporting use cases (not this MVP) (+1 more)

### Community 33 - "ROI and risk assessment (Round 2)"
Cohesion: 0.20
Nodes (9): 12-month ROI, 36-month ROI, Benefits (assumptions), Break-even (Case A), One-time implementation, Recurring operating cost, Risk register (≥6), ROI and risk assessment (Round 2) (+1 more)

### Community 34 - "Course learnings applied to this capstone"
Cohesion: 0.22
Nodes (8): Capstone rules that decide the grade, Course learnings applied to this capstone, Ethics (UNESCO / HLEG), Evaluation philosophy (Week 16), How this maps onto QuoteGround, Modules the brief says we must reuse, Pitfalls we will not repeat, Round 1 vs Round 2 presentation bar

### Community 35 - "EU AI Act assessment (QuoteGround)"
Cohesion: 0.22
Nodes (8): Conformity summary (honest), EU AI Act assessment (QuoteGround), Gaps before a real pilot, Intended purpose, Obligations we treat as good practice even if “minimal”, Proposed classification (reasoned), Provider vs deployer, System boundary

### Community 36 - "lookup_cronus.js"
Cohesion: 0.22
Nodes (6): catalog, compact, hits, retrieved, rfq, rfqText

### Community 37 - "run_eval.py"
Cohesion: 0.38
Nodes (5): draft_quote(), main(), _catalog_index(), _load_cases(), main()

### Community 38 - "Sector research: wholesale distribution"
Cohesion: 0.22
Nodes (8): Company we are pitching (starting point), Data we will use in class, How quoting actually works in this company size, Industry evidence on speed, conversion, and errors, Open questions resolved, Sector research: wholesale distribution, What “good AI” means here, Why this sector

### Community 39 - "Architecture: reusable quotation agent"
Cohesion: 0.25
Nodes (7): Architecture: reusable quotation agent, Connector contract, Product vs first deployment, Round 1 vs Round 2, Target market vs lighthouse account, What is vertical in the Chleo lighthouse, What stays wholesale-generic

### Community 40 - "Charts documentation"
Cohesion: 0.25
Nodes (7): Chart 1 — `01_quote_speed_gap.png`, Chart 2 — `02_quote_conversion_band.png`, Chart 3 — `03_sales_time_split.png`, Chart 4 — `04_quote_error_volume.png`, Chart 5 — `05_quoting_capacity_cost.png`, Charts documentation, What we are not charting yet

### Community 41 - "compose_internal_email.js"
Cohesion: 0.25
Nodes (7): bcc, body, cc, customer, original, prefixes, sales

### Community 42 - "Continuous mailbox poller (Windows pilot)"
Cohesion: 0.25
Nodes (7): Approach, Configure, Continuous mailbox poller (Windows pilot), Controlled proof, Monitor, Safety preserved, Start / stop (PowerShell)

### Community 43 - "Round 1 build plan"
Cohesion: 0.25
Nodes (7): Block A — Research and framing, Block B — Charts (25 points), Block C — POC, evaluation, cost, Block D — Present and decide, Personal risk register (from the template), Round 1 build plan, Starting frame

### Community 44 - "Round 2 documentation audit"
Cohesion: 0.25
Nodes (7): 1. Inventory (Capstone2 files reviewed), 2. Concise project picture, 3. Round 1 status, 4. Round 2 requirements matrix, 5. Gap analysis (pre-implementation), 6. Conflicts (not silently resolved), Round 2 documentation audit

### Community 45 - "Cost analysis (Round 1 — upfront, consulting conversation)"
Cohesion: 0.29
Nodes (6): Assumptions, Cost analysis (Round 1 — upfront, consulting conversation), Run cost (pilot, per month), Upfront (pilot build), Value sketch (not Round 2 full ROI), What we are costing

### Community 46 - "MVP documentation"
Cohesion: 0.29
Nodes (6): Environment (non-secret names), Error handling, Limits, MVP documentation, Start, What it is

### Community 47 - "classify_rfq.js"
Cohesion: 0.29
Nodes (6): attach, body, commercial, product, social, subject

### Community 48 - "lookup_catalog.js"
Cohesion: 0.29
Nodes (5): catalog, compact, hits, retrieved, rfq

### Community 49 - "n8n POC documentation (Round 2 operational)"
Cohesion: 0.29
Nodes (6): Credentials (n8n Cloud — you attach them), Currency, Executed vs not executed, Files, n8n POC documentation (Round 2 operational), What it does

### Community 50 - "n8n POC — RFQ citation workflow"
Cohesion: 0.29
Nodes (6): Demo backup, n8n POC — RFQ citation workflow, Nodes, Prompt, What this proves / does not prove, Why it fits

### Community 51 - "QuoteGround Round 2 — short speaker notes"
Cohesion: 0.29
Nodes (6): Live evidence to mention, Opening, Peer feedback → Round 2, Pilot close, Process, QuoteGround Round 2 — short speaker notes

### Community 52 - "Prompt log"
Cohesion: 0.29
Nodes (6): Change history, Prompt log, v0.1 — superseded, v0.2 — n8n + Python quotation agent (Round 1), v0.3 — live BC null lead time (Round 2), v0.4 — fail-closed live BC (Round 2 operational)

### Community 53 - "Opportunities and risks"
Cohesion: 0.29
Nodes (6): First-pass EU AI Act note (deepen in Round 2), First-pass GDPR note, Opportunities and risks, Opportunity map, Risk map, Transparency design (Chleo’s actual concern)

### Community 54 - "Agent constraints for this repository"
Cohesion: 0.33
Nodes (5): Agent constraints for this repository, Definition of done for a coding task, Intent, Must, Must not

### Community 55 - "LangSmith evaluation (Round 2)"
Cohesion: 0.33
Nodes (5): Evaluator, How to run, LangSmith evaluation (Round 2), Traces, What a pilot should monitor

### Community 56 - "Live Business Central connection"
Cohesion: 0.33
Nodes (5): Current demo tenant (swap tenant + environment for other BC customers), Fallback, Live Business Central connection, n8n (optional next step), Setup (already done on the demo tenant)

### Community 57 - "First demo: Business Central CRONUS"
Cohesion: 0.33
Nodes (5): First demo: Business Central CRONUS, How this fits the capstone story, Live sandbox (this project), Next: live CRONUS tenant, Round 1 (now)

### Community 58 - "Graph permissions for QuoteGround membership"
Cohesion: 0.33
Nodes (5): App-only support, Exact calls in code (`poc/authz.py` via `poc/graph_mail.py`), Graph permissions for QuoteGround membership, Least-privileged application permissions (membership), Mail Graph permissions (separate app roles)

### Community 59 - "n8n Cloud — workflows"
Cohesion: 0.33
Nodes (5): CRONUS RFQ pastes (explicit item numbers), n8n Cloud — workflows, Operational cases (26), Round 1 historical (do not use for operations), Round 2 operational

### Community 60 - "Use case proposals"
Cohesion: 0.33
Nodes (5): Recommendation, Use case 1 — RFQ and quotation agent (hero), Use case 2 — Compatibility and order-error guardrail, Use case 3 — Supplier lead-time exception briefing, Use case proposals

### Community 61 - "Timeline estimate"
Cohesion: 0.40
Nodes (4): Class calendar (Weeks 20–24), Client-shaped timeline we would pitch Chleo, Dependencies, Timeline estimate

### Community 62 - "Round 2 demonstration"
Cohesion: 0.40
Nodes (4): Backup if live BC or Graph fails, Live path (preferred), n8n, Round 2 demonstration

### Community 63 - "Evaluation plan (Round 1 — no LangSmith)"
Cohesion: 0.40
Nodes (4): Evaluation plan (Round 1 — no LangSmith), Mini set, Pass / fail criteria (stakeholder language), What Round 1 still cannot measure

### Community 64 - "Email intake and internal output"
Cohesion: 0.40
Nodes (4): Email intake and internal output, Fastest test (no mailbox), Live mailbox proof, Process

### Community 66 - "Capstone: QuoteGround — RFQ and quotation agent"
Cohesion: 0.40
Nodes (4): Capstone: QuoteGround — RFQ and quotation agent, Repository map, Scenario, Setup

### Community 67 - "Rapid customer onboarding (pilot)"
Cohesion: 0.50
Nodes (3): Checklist, Customer supplies (configuration only), Rapid customer onboarding (pilot)

### Community 68 - "Round 2 presentation files"
Cohesion: 0.50
Nodes (3): Authoritative deliverables, Other copies, Round 2 presentation files

### Community 82 - "intake.py"
Cohesion: 0.24
Nodes (5): _header(), looks_like_auto_reply(), looks_like_quoteground_mail(), sender_domain(), validate_intake()

## Knowledge Gaps
- **17 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `draft_quote()` connect `run_eval.py` to `pipeline.py`, `test_operational_flow.py`, `os`, `test_agent_llm.py`, `Round 2 change log`?**
  _High betweenness centrality (0.028) - this node is a cross-community bridge._
- **Are the 3 inferred relationships involving `run()` (e.g. with `IncomingMessage` and `fake_bc()`) actually correct?**
  _`run()` has 3 INFERRED edges - model-reasoned connections that need verification._
- **Should `BusinessCentralApiError` be split into smaller, more focused modules?**
  _Cohesion score 0.05480277024992472 - nodes in this community are weakly interconnected._
- **Why does `BusinessCentralApiError` connect `BusinessCentralApiError` to `pipeline.py`, `test_mailbox_poller.py`, `test_operational_flow.py`, `pathlib`?**
  _High betweenness centrality (0.025) - this node is a cross-community bridge._
- **Are the 4 inferred relationships involving `BusinessCentralApiError` (e.g. with `main()` and `_classify()`) actually correct?**
  _`BusinessCentralApiError` has 4 INFERRED edges - model-reasoned connections that need verification._
- **Should `re` be split into smaller, more focused modules?**
  _Cohesion score 0.07183673469387755 - nodes in this community are weakly interconnected._
- **Why does `2026-10-03 (LLM with pictures + BC evidence trail)` connect `Round 2 change log` to `run_eval.py`?**
  _High betweenness centrality (0.021) - this node is a cross-community bridge._