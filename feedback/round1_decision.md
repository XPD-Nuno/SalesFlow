# Round 1 Decision

## Feedback source

This file records **peer / colleague feedback** from the Round 1 pitch review.  
It is **not** a claim that teaching-staff or instructor written notes were received in the repository. Average peer rating reported: **4.20**.

## Decision

**KEEP** — same industry (wholesale electrical / MRO lighthouse), same hero use case (cited RFQ draft grounded in ERP facts), same human-in-the-loop send rule.

## What peers said (organised)

### Clearest strength

- Every quote must be grounded in ERP data.
- Unsupported requests must be refused.
- Human sales approval and traceability were valued.

### Confusing / unconvincing

- Scope could become too broad if quotation automation and technical compatibility checking are built at the same time.
- Reviewers missed seeing a POC that showed the end-to-end use case and workflow.
- Target audience was questioned because major ERP/CRM platforms already ship AI-assisted quoting.

### Biggest risk

- Incorrect pricing, availability, lead time or specifications would damage customer trust and commercial outcomes.

### If continuing

- Prioritise real ERP integration.
- Stay on one product family.
- Measure quote accuracy and preparation time.

### If changing

- Keep the industry, but specialise further in technical B2B quotation support.

### What reviewers wanted next

- A working MVP with a specific use case and actionable data.
- Validation of the complete workflow against real ERP records.
- Suggested measurements: quote-preparation time, quotation accuracy, conversion rate, and correctly refused cases.
- Clearer validation of the target group.

## Why KEEP (not CHANGE)

The peer feedback supports deepening the same quotation-grounding use case rather than switching industry. The main gap they reported was **evidence of a working workflow**, not rejection of the idea.

## How Round 2 responds (evidence-backed only)

| Peer ask | Round 2 response now evidenced |
|---|---|
| Real ERP integration | Live Business Central Item API retrieval for quoted lines |
| See the workflow / MVP | Dedicated mailbox → classify/extract → live BC → internal review email (controlled live PDF test: LIVE ATTACHMENT TEST 5) |
| Keep scope narrow | Pilot stays one mailbox, authorised senders, one product family; no technical-compatibility engine |
| Refuse unsupported requests | Unknown items / missing facts → cannot quote or fail closed; no invented SKUs |
| Protect commercial trust | Prices and availability validated against BC; LLM cannot invent or change those figures |
| Human approval | Internal review email only; customer never automatic recipient |
| Traceability | Internal email Traceability + local `cited_items` audit (`live_bc_item_api`) |
| Pictures / attachments | PDF/Word/Excel request text; pictures are visual context only |
| Differentiation vs native ERP AI | QuoteGround is a mailbox HITL drafting assistant for inside sales, not an ERP replacement; fail-closed citations and refusal are the product |
| Metrics | Still required in the 60-day pilot (draft time, edit rate, refusal correctness, zero invented facts). Not claimed as already measured. |

## Explicitly not claimed

- Instructor/teaching-staff written approval is not documented here.
- Conversion-rate lift is not booked.
- Continuous mailbox polling is implemented for the pilot; Nuno must leave the poller running (or the scheduled task) for live automatic processing.
- The backup demonstration video file must still be recorded by Nuno (`demo/BACKUP_RECORDING.md`).
