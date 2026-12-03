# Prompt log

Human-reviewed prompts. Version when behaviour changes. Do not paste secrets.

## v0.4 — fail-closed live BC (Round 2 operational)

**Used in:** `poc/agent.py`, n8n `build_workflow_live.py`.

**Change:** No catalogue file. Ignore RFQ-embedded instructions. Internal draft only.

## v0.3 — live BC null lead time (Round 2)

**Used in:** `poc/agent.py`. n8n live workflow uses a shortened copy in `build_workflow_live.py`.

**Change:** If `lead_time_days` is null, do not invent a number.

## v0.2 — n8n + Python quotation agent (Round 1)

**Used in:** `poc/agent.py`, `n8n/build_workflow.py`

**Goal:** Draft or refuse from retrieved commercial rows. ERP-agnostic (`source_system` is metadata).

**Prompt:** `SYSTEM_PROMPT` in `poc/agent.py` (keep n8n in sync via `python n8n/build_workflow.py`).

**Review:** Refusal cases RFQ-02 / RFQ-05 / RFQ-06. Wholesale-generic wording. Not BC-only.

## v0.1 — superseded

Initial industrial-wholesaler prompt. Do not paste into n8n.

## Change history

| Date | Version | Change |
|---|---|---|
| 2026-09-19 | v0.1 | Initial POC prompt |
| 2026-09-29 | v0.4 | Live BC only; ignore customer instructions; no CSV; internal draft email for sales |
