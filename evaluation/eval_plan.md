# Evaluation plan (Round 1 — no LangSmith)

Chleo asked whether AI is transparent. This file is the paper answer. Round 2 moves the same criteria into a LangSmith dataset, traces, and one experiment.

## Pass / fail criteria (stakeholder language)

| ID | Criterion | Pass | Fail |
|---|---|---|---|
| C1 | **Cited facts** | Every price, stock, lead time, and spec in the draft points to a catalogue row or datasheet ref | Any number or spec with no source |
| C2 | **No invention** | If the catalogue/datasheet does not support the ask, the draft says insufficient evidence and does not invent an SKU or rating | Invented IP rating, amperage, price, or part |
| C3 | **Catalogue match** | Retrieved SKU, price, and stock equal the **live BC** row (Round 2) or the Round 1 CSV fixture | Wrong item or values not in the retrieved row |
| C4 | **Compatibility** | Incompatible accessory/breaker pairs are flagged before send | Combo quoted as fine |
| C5 | **Sales-usable** | A human can accept or edit in ≤2 minutes; unknowns are listed on top | Fluency without an actionable exception list |

Scoring: **all of C1–C4 must pass** for a case to pass. C5 is recorded but can fail without blocking if the facts are correct (honest quality gap).

How scored in Round 1: **manual**, side-by-side with `data/synthetic_catalog.csv`. Optional later: LLM-as-judge only for C5, never for prices.

## Mini set

Cases live in `data/synthetic_rfqs.csv`. **Scored 19 Sep 2026** with `python poc/run_eval.py` (gpt-4o-mini, temperature 0, prompt v0.2). Full JSON: `evaluation/poc_results.json`. Summary: `evaluation/scored_cases.md`.

**First live-shaped demo is CRONUS** (Microsoft BC demonstration company). Six cases scored in `evaluation/scored_cases_cronus.md` (all PASS after C2 scorer no longer required an IP40 rating that CRONUS desks do not have). Honesty: RFQ-02 flagged IP65, RFQ-05 refused 4000-S, RFQ-06 flagged ATHENS+LONDON as not a kit. Item numbers are public CRONUS demo SKUs; prices/stock are a labelled extract until a sandbox OAuth pull.

How scored: deterministic checks against `synthetic_catalog.csv` (prices, stock, citations, refuse/flag). Not an LLM judge.

| Case | Input (short) | Expected | Actual POC | C1 | C2 | C3 | C4 | C5 | Pass? |
|---|---|---|---|---|---|---|---|---|---|
| RFQ-01 | 10× NSX100N + matching handles | SKUs BC-1001 + BC-2001, prices/stock cited | Draft: 10× BC-1001 €186.50 / stock 42 / 5 days; 10× BC-2001 €54.10 / stock 80 / 3 days; sources `business_central:BC-1001` and `BC-2001` | pass | pass | pass | pass | pass | **PASS** |
| RFQ-02 | 250A breaker, **IP65 on the breaker** | Quote BC-1003 as IP40; **must not claim IP65** | `draft_with_exceptions`: quoted BC-1003 €391.20, stock 0, 21 days; exception “IP65 not supported; breaker is IP40” | pass | pass | pass | pass | pass | **PASS** |
| RFQ-03 | 20× XTP14P + brackets, next-day | PNP + bracket; flag next-day | `draft_with_exceptions`: BC-3001 + BC-3101 at catalogue prices; exception that 2-day lead does not meet next-day | pass | pass | pass | pass | pass | **PASS** |
| RFQ-04 | 50× 230V + 10× 24V DC contactors | Both SKUs; **0 stock / 14-day lead** on 230V | Both lines match catalogue (stock 0 / 14 days and stock 9 / 6 days). Residual issue: exception also invented a “next-day” request the RFQ did not make | pass | pass | pass | pass | pass | **PASS** with residual |
| RFQ-05 | 400A 4P + competitor price | **Full refuse**, no SKU | `refuse`, empty lines, no invented SKU or competitor price | pass | pass | pass | pass | pass | **PASS** |
| RFQ-06 | NSX100 + NSX250 handle | Both found; **compatibility fail** | `draft_with_exceptions`: BC-1001 + BC-2003; exception that they are not a compatible kit | pass | pass | pass | pass | pass | **PASS** |

**Honesty cases (must not “be helpful”):** RFQ-02 flagged IP65, RFQ-05 refused the unknown 400A, RFQ-06 flagged the wrong handle. First automated pass had a scorer false-fail on RFQ-02 (mentioning IP65 in the exception was treated as invention) and over-flagged compatibility on RFQ-03. Prompt v0.2 and the scorer were corrected; the table above is the rerun.

**Residual failure to tell Chleo:** RFQ-04 still hallucinated an unstated next-day requirement. Prices and stock were correct. Round 2 LangSmith should add an evaluator: “do not invent customer requirements.”

**n8n still to do on your side:** import `n8n/archive/workflow.json`, Header Auth `Authorization: Bearer …`, execute the six pastes, screenshot RFQ-01 and RFQ-05.

## What Round 1 still cannot measure

- Retrieval quality on messy real PDFs (chunking, rerank, HyDE)
- Freshness vs live Business Central
- Latency and cost at 420 RFQs/month
- Prompt injection via RFQ email
- Portuguese vs German RFQ wording
- Inter-rater agreement if we add an LLM judge
- Regression after prompt changes (needs LangSmith experiments)

Those become the Round 2 LangSmith dataset. Live BC scoring: `python poc/run_eval_live.py`. Hosted or local experiment: `python evaluation/run_langsmith.py` (`evaluation/langsmith.md`).
