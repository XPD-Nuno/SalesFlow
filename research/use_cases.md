# Use case proposals

All three fit a **~280-person wholesaler**. The hero use case is #1. #2 and #3 are the “typical alternatives” the brief asks for, and they share data with #1 so Round 2 can stay coherent if staff prefer a narrower slice.

## Use case 1 — RFQ and quotation agent (hero)

**Problem.** Multi-line RFQs sit in inboxes. Sales reconstructs price, stock, lead time, and compatibility from Business Central, PDF catalogues, and supplier datasheets. Average industry response is measured in **days**; buyers compare suppliers in **hours**. Errors ship the wrong part.

**AI capability.** Retrieval-augmented generation with tool lookup. Parse RFQ lines, fetch facts, draft a quote, cite sources, refuse gaps.

**Why this size.** Mid-market: too many SKUs for tribal memory, ERP already in place, quoting still email-based. The same design is what we would sell to smaller distributors; we are not building a 10,000-person enterprise suite.

**Reuse.** Connector-shaped retrieval (BC first). Another wholesale vertical or ERP is a new adapter, not a new agent.

**Stakeholders.** Inside sales (user), sales manager (cycle time), operations (error rate), finance (credits), Chleo (growth vs trust).

**Success criteria (business).** Median time-to-first-draft under 15 minutes for in-catalogue lines; citation coverage 100% on sent drafts; zero known hallucinated specs in the scored set; human still clicks send.

**Out of scope.** Auto-email to customer; one-off engineered-to-order design; changing contract price logic.

**POC mapping.** This is the n8n workflow.

## Use case 2 — Compatibility and order-error guardrail

**Problem.** A quote or order mixes incompatible accessories (wrong breaking capacity, IP rating, or mounting). The mistake is found at pick/pack or at the customer site.

**AI capability.** Constrained check: given SKUs, retrieve compatibility rules; pass/fail with citation. Closer to **classification/ranking** than open generation.

**Why it fits.** High operational pain, easier evaluation (binary), good HITL overlay on existing orders.

**Why it is not the hero.** It does not answer Chleo’s growth story (win the RFQ). It is an excellent **Round 2 evaluator / second node**.

## Use case 3 — Supplier lead-time exception briefing

**Problem.** Purchasing and sales learn late that a manufacturer pushed lead time from 5 to 35 days. Quotes already in flight are wrong.

**AI capability.** Watch a lead-time table or email, summarise affected open quotes, draft customer-safe language. n8n schedule trigger.

**Why it fits.** Classic automation glue; lower model risk if it only summarises structured fields.

**Why it is not the hero.** Value is real but narrower; weaker demo of RAG over technical documents.

## Recommendation

Pitch **#1 as the product**, show **#2 as the safety net**, mention **#3 as phase-two orchestration**. If teaching staff say the hero is too broad, **CHANGE** the Round 2 MVP to #2 only (still wholesale, still citations).
