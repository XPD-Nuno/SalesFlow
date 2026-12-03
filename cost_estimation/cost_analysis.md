# Cost analysis (Round 1 — upfront, consulting conversation)

Figures are **order-of-magnitude for Chleo**, not a signed SOW. See assumptions at the bottom.

## What we are costing

A **90-day path**: Round-1-style POC (already in flight for class) → 60-day **pilot** on one product family and one inside-sales pod → decision gate. Not a full BC global rollout.

## Upfront (pilot build)

| Item | Low EUR | High EUR | Notes |
|---|---:|---:|---|
| Discovery, process mapping, success criteria | 4,000 | 8,000 | 1 consultant, 1–2 weeks |
| Catalogue extract, data cleaning, synthetic→real mapping | 3,000 | 7,000 | Data maturity is the hidden cost |
| n8n workflow + prompt + citation rules | 4,000 | 8,000 | Reuses class POC |
| MVP (Streamlit/FastAPI + retrieval on datasheets) | 8,000 | 16,000 | One capability |
| Evaluation set, LangSmith, red-team pass | 2,000 | 5,000 | Non-optional for trust |
| HITL UX, logging, sales training | 2,000 | 5,000 | |
| Compliance pack (AI Act note, ROPA snippet, DPIA draft) | 2,000 | 4,000 | Lawyer review extra |
| Contingency 15% | 3,750 | 7,950 | |
| **Total upfront** | **~28,750** | **~60,950** | Pitch a midpoint **~€45k** |

## Run cost (pilot, per month)

| Item | EUR / month | Notes |
|---|---:|---|
| LLM + embeddings | 80–400 | Standard RFQs, not 100-page RFP packs |
| n8n cloud | 0–50 | Starter/pro |
| Vector DB | 0–70 | Pinecone starter or local Chroma for class |
| LangSmith | 0–50 | Dev tier |
| Inside-sales review time | already paid | Not a new FTE |
| **Pilot opex** | **~150–570** | Round to **€400/month** in the slide |

## Value sketch (not Round 2 full ROI)

From `data/company_scenario.csv`:

- Quote assembly: 6 FTE × 46 weeks × 12 h × €35 ≈ **€115,920 / year** loaded time in quoting.
- If the tool returns **25% of those hours** (human still reviews): ~€29k / year.
- Error cost: 420 × 12 × 4% × €850 ≈ **€171,360 / year** at the assumed error rate (sensitive — treat as upper-bound illustration).
- Win-rate: 420 × 12 × €4,800 × 3 pp ≈ **€725,760 / year** gross quotes won — **not profit**. Apply a **8–12% gross margin** to stay honest: ~€58–87k contribution.

A CEO-safe line: **payback is plausible inside 12 months if we only count time returned and a fraction of error reduction, and if we do not book win-rate lift until the pilot measures it.**

## Assumptions

| Assumption | Value | Risk if wrong |
|---|---|---|
| Loaded inside-sales cost | €35/h | Low cost → weaker time case |
| Hours/week quoting | 12 | Time study may show 6 or 20 |
| Wrong quote rate | 4% | Ops may dispute; measure baseline |
| Cost per wrong order | €850 | Credits + freight + labour |
| Win-rate lift | 0 until measured | Do not sell this as guaranteed |
| No live BC licence work | €0 | Integration SOW would jump |
| EU lawyer not included | €0 | Needed before customer-facing bot |
| Currency | EUR | |
| Class vs client | Class uses synthetic data and student time | Client project replaces student hours with the table above |
