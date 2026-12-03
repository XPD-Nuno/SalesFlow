# Sector research: wholesale distribution

## Company we are pitching (starting point)

Chleo is CEO of a **mid-market EU wholesaler** of industrial electrical and MRO components (breakers, contactors, sensors, cabling accessories, HVAC controls).

| Attribute | Starting assumption | Why it matters |
|---|---|---|
| Legal / ops footprint | Portugal HQ, selling across Iberia and into DACH accounts | EU AI Act and GDPR apply |
| Headcount | ~280 | Large enough for ERP + inside sales; small enough that one broken quote process is CEO-visible |
| Turnover | ~€120M | High turnover, thin distributive-trade margins |
| Systems | Microsoft Dynamics 365 Business Central, PDF catalogues, supplier datasheets on a file share | Classic “the answer exists, but not in one place” problem |
| Commercial motion | RFQ by email / portal, multi-line baskets, contract and list price | Speed and accuracy beat chat novelty |

These numbers are a consulting scenario, not a live client.

**Size label (do not call Chleo an SME).** Under Commission Recommendation 2003/361/EC, an SME has **fewer than 250** staff (and turnover/balance-sheet caps). At ~280 employees this company is **mid-market**. The **addressable market** for QuoteGround is still **small and mid-sized wholesale distributors**, including SMEs that will use the same agent and connectors on a smaller ERP footprint.

## Why this sector

Eurostat treats **distributive trade (NACE Section G)** as wholesale, retail, and motor trades. In **2023** it accounted for about **17.6% of EU business-economy enterprises** (~5.8 million firms), **29.8 million people employed** (18.4%), **€1,576 billion of value added**, and **€11.4 trillion net turnover**. Wholesale trade alone generated **€778 billion of value added** (largest among NACE divisions) and **6.0% of business-economy employment**, with a **low gross operating rate for distributive trades (5.8%)** — high volume, thin margin. That is why quoting errors and slow replies hurt: there is little buffer.

Sources:

- Eurostat, *Businesses in the distributive trade sector* (2023 SBS): https://ec.europa.eu/eurostat/statistics-explained/SEPDF/cache/10090.pdf
- Eurostat, *Key figures on European business — 2026 edition*: https://ec.europa.eu/eurostat/documents/15216629/23732306/KS-01-26-010-EN-N.pdf
- Eurostat, *Structural business statistics overview*: https://ec.europa.eu/eurostat/statistics-explained/index.php?title=Structural_business_statistics_overview

## How quoting actually works in this company size

A typical mid-market distributor RFQ is not one SKU. It is 8–40 lines, mixed manufacturer part numbers, customer internal codes, and “same as last year but 16A”. The inside-sales person:

1. Reads the email.
2. Searches Business Central (or guesses the item number).
3. Opens a PDF catalogue for dimensions / compatibility.
4. Checks stock in two warehouses and a supplier portal.
5. Applies list vs contract price.
6. Types a quote and hopes lead time is still true.

That process is slow **and** opaque. Chleo’s transparency concern is valid: if we add a generative model on top of this mess without retrieval and citations, we automate hallucination.

## Industry evidence on speed, conversion, and errors

Treat vendor blogs as **directional benchmarks**, not audited accounting. Use them in the pitch with that caveat, then validate in a pilot.

| Claim | Figure | Source | How we will use it |
|---|---|---|---|
| Average B2B quote cycle (manufacturers/distributors) | 24–72 hours | [GoAutonomous, 2026 quote-time benchmark](https://goautonomous.io/blogs/b2b-quote-response-time-benchmark-2026-how-long-manufacturers-take-to-quote/) | Problem framing |
| Buyer preference window | ~4 hours | Same + [Proposify / proposal close-rate reporting summarised in secondary write-ups](https://www.cobl.ai/blog/sales-proposal-statistics-what-actually-closes-deals) | Why “AI drafts today, human sends” still has to be fast |
| Sub-4-hour vs >24-hour close rate | ~35% higher close (proposal dataset ~2M) | Proposify *State of Proposals* via secondary summaries | Chart 1–2; flag as not wholesale-only |
| Quote-to-order conversion band | 20–35%, top quartile faster/more accurate | [GoAutonomous conversion note](https://goautonomous.io/blogs/b2b-quote-to-order-conversion-rate-2026-data-and-what-drives-the-gap/) | Value hypothesis |
| DACH industrial lead response | 17.2h average vs 2.4h top quartile; conversion probability −35% after 4h, −78% after 24h | [Brixon Group 2026 DACH industrial benchmark](https://brixongroup.com/en/benchmark-study-how-top-performers-in-the-dach-industrial-sector-achieve-three-times-higher-conversion-rates) | EU-adjacent industrial buyers |
| Sales time actually selling | ~29% | McKinsey B2B sales research, commonly cited in distributor quoting articles e.g. [ChannelFlex](https://channelflex.com/blog/why-your-quoting-process-is-costing-you-deals/) | Time-liberation story |
| Distributor AI on RFP/RFQ | Water-tech example: gen-AI RFP assistant in ~6 weeks, material quote volume in 4 weeks | [McKinsey, *Revolutionizing sales in distribution*](https://www.mckinsey.com/industries/industrials-and-electronics/our-insights/distribution-blog/revolutionizing-sales-in-distribution-harnessing-the-power-of-ai) | Feasibility analogue (not our ROI) |
| Inventory / fill-rate AI | Fill rates +5–8% with AI control tower (building products distributor) | [McKinsey, *Harnessing the power of AI in distribution operations*](https://www.mckinsey.com/industries/industrials-and-electronics/our-insights/distribution-blog/harnessing-the-power-of-ai-in-distribution-operations) | Adjacent use case, not the hero |
| Pricing as value lever | End-to-end pricing transformations can expand earnings substantially; analytics reduce quote error/variability | [McKinsey, *Pricing: distributors’ most powerful value-creation lever*](https://www.mckinsey.com/~/media/McKinsey/Business%20Functions/Marketing%20and%20Sales/Our%20Insights/Pricing%20Distributors%20most%20powerful%20value-creation-lever/Pricing-Distributors-most-powerful-value-creation-lever.pdf) | Do **not** make dynamic pricing the MVP |

## Data we will use in class

The brief requires **public or synthetic data**, not a live Business Central tenant.

| Dataset | Type | Role |
|---|---|---|
| `data/synthetic_catalog.csv` | Synthetic | Items, list price, stock, lead days, compatibility family |
| `data/synthetic_rfqs.csv` | Synthetic | Mini evaluation cases |
| `data/industry_benchmarks.csv` | Compiled from cited public sources | Charts 1–3 |
| `data/company_scenario.csv` | Scenario model for Chleo’s firm | Charts 4–5 |

Public tabular alternatives if we need a second source later: UCI *Wholesale customers* (spend mix, not quoting), Kaggle superstore-style retail (wrong process, useful only for chart practice). Prefer purpose-built synthetic ERP rows so evaluation has ground truth.

## What “good AI” means here

This is a **generation + retrieval** problem (course scoping language from autonomous systems): not classification of emails alone, and not an unconstrained chatbot. RAG is justified because catalogues and datasheets will not fit in a prompt and must not be guessed. n8n is the glue (email/webhook → lookup → notify). LangGraph-style agents belong in the Round 2 MVP if the POC proves the quote draft, not before.

## Open questions resolved

- Vertical: industrial electrical / MRO (reusable to other wholesale later).
- Lighthouse size: mid-market ~280, not SME.
- Market: small and mid-sized wholesale distributors.
- Stack: n8n Cloud + OpenAI.
- Pitch language: English.
