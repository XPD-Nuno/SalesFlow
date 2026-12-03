# Use case definition (Round 2)

## Evolution from Round 1

**KEEP (provisional):** same lighthouse (Chleo, mid-market electrical / MRO wholesale, ~280 people) and hero use case (cited RFQ draft). Round 2 deepens live Business Central retrieval. It does not switch industry.

Teaching-staff feedback is not yet in the repo. If staff later require a narrower product, the documented CHANGE option remains use case 2 (compatibility guardrail only). See `feedback/round1_decision.md`.

## Problem

Inside sales rebuilds price, stock, and item identity from ERP and email. Typical quote time is a day or more; buyers often decide in about four hours. Invented specs create credits and lost trust.

## Company profile

Fictional CEO **Chleo**. Mid-market EU wholesaler, not an EU SME by headcount. First ERP adapter: Dynamics 365 Business Central (CRONUS USA demo company for class).

## Solution

QuoteGround retrieves **item number, description, unit price, inventory, currency** from BC API v2.0 using **targeted filters**. An LLM drafts JSON only after a message is classified as an RFQ and live BC returns rows. Empty or failed retrieve → cannot quote or technical failure. **Internal email to the forwarding sales rep only. No CSV. No automatic customer send.**

## Stakeholders

Inside sales (user), sales manager (cycle time), operations (wrong parts), finance (credits), Chleo (trust vs speed), legal-curious (transparency).

## Success criteria

- Every quoted price/stock has a BC source id.
- Unknown SKUs (e.g. 4000-S) refuse; no invented product or competitor price.
- Human review before customer send.
- Pilot KPIs: time-to-first-draft, citation rate, critical hallucination count = 0 on the gold set.

## Out of scope

Auto-email to the customer; writing Sales Quotes in BC; credit scoring; live customer PII in class; full CPQ; datasheet RAG (deferred); CSV as live fallback.

## Supporting use cases (not this MVP)

Compatibility checker; supplier lead-time briefing (`research/use_cases.md`).
