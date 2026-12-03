# n8n POC — RFQ citation workflow

Historical Round 1 layer: trigger → BC-shaped lookup → OpenAI draft/refuse → JSON for sales. Import `archive/workflow.json` into **n8n Cloud**. Step-by-step cases: `TEST_CASES.md`. Rebuild JSON with `python n8n/build_workflow.py`. The pilot scheduler is `workflow_orchestrator.json` and does not quote.

## Why it fits

Smallest valuable path for Chleo: a cited draft from verified commercial rows. The lookup node is the **Business Central adapter**. Another ERP is a different lookup with the same `retrieved` shape (`architecture/reusable_connectors.md`).

## Nodes

1. Manual Trigger  
2. Set RFQ Text  
3. Lookup BC Extract (`lookup_catalog.js`)  
4. HTTP Request to OpenAI (Header Auth: `Authorization: Bearer …`)  
5. Parse Agent JSON  

Empty retrieval still calls the model so RFQ-05 is an explicit refuse, not a silent branch.

## Prompt

Versioned in `prompts/prompt_log.md` (v0.2) and `poc/agent.py`. Keep n8n and Python in sync.

## What this proves / does not prove

**Proves:** RFQ → verified rows → cited draft or refuse; connector-shaped lookup.

**Does not prove:** production DPA; n8n Cloud OAuth until credentials are attached. Live BC Python path is documented in `n8n/poc_documentation.md`.

## Demo backup

Screenshots of RFQ-01 and RFQ-05 plus this folder. Recording required if live n8n is risky.
