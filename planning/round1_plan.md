# Round 1 build plan

Aligned with the official planning template. Company size and use case can change after the teaching-staff presentation.

## Starting frame

- **Sector:** Wholesale distribution, industrial electrical / MRO
- **Size:** Mid-market lighthouse (~280 employees, not an EU SME); market = small and mid-sized wholesale distributors
- **Hero use case:** BC-connected RFQ / quotation agent (connectors reusable)
- **Pitch:** English
- **Two supporting use cases:** (A) order-error / compatibility checker, (B) supplier lead-time exception briefing

## Block A — Research and framing

1. Lock a company-size story Chleo would recognise (not a generic “enterprise”).
2. Finish `research/sector_research.md` with cited public sources.
3. Map opportunities and risks, including hallucination of specs (the trust killer).
4. Select public + synthetic data: catalogue/inventory tables generated for class; industry charts sourced from Eurostat and published B2B quoting benchmarks.

## Block B — Charts (25 points)

Build **five** charts, one message each:

1. Quote response time vs buyer decision window
2. Quote-to-order conversion: average vs top quartile
3. Sales time split: selling vs quote assembly
4. Cost of wrong-spec / wrong-availability quotes (order errors)
5. Opportunity sizing for this company (hours and revenue at risk)

Tool: Python (pandas, matplotlib, seaborn) so the repo is reproducible without Tableau Desktop.

## Block C — POC, evaluation, cost

n8n workflow:

`RFQ in → parse lines → lookup catalogue sheet → LLM draft with citation rules → if missing evidence, refuse → log result → notify sales`

Evaluation criteria (stakeholder language):

1. Every product claim has a source
2. Unknown specs are refused, not invented
3. Price and stock match the catalogue row
4. Compatibility conflict is flagged
5. Draft is usable by sales in under two minutes of review

Score at least five cases honestly. Record what Round 1 cannot measure (latency at volume, ERP freshness, prompt-injection, bias across languages).

## Block D — Present and decide

5–7 minute pitch:

1. Context and “what is the AI”
2. Charts
3. POC + two scored cases
4. Cost, timeline, ask (60-day pilot design)
5. One sentence asking for the feedback you actually need

Then write KEEP or CHANGE within 24 hours.

## Personal risk register (from the template)

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Live demo fails | Medium | High | Screenshot/recording of n8n execution |
| Scope too wide (BC + RAG + CPQ) | High | High | One capability: cited draft quote |
| Compliance slides too shallow later | Medium | High | Classify now: internal HITL quoting |
| Industry change decided late | Low | Medium | Decision file the same day as feedback |
| Charts look like a dashboard dump | Medium | Medium | One claim per chart, headline titles |
