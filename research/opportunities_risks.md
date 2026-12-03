# Opportunities and risks

Context: Chleo’s **mid-market** EU industrial electrical / MRO wholesaler (~280 staff, not an SME). The same agent is aimed at **small and mid-sized wholesale distributors**. Business Central is the first commercial connector.

## Opportunity map

| Opportunity | Who feels it | Why it fits this company size | What we will not claim yet |
|---|---|---|---|
| Faster standard RFQ drafts | Inside sales, Chleo | 280 people cannot staff a 24/7 quoting desk; first response still has to beat the 4-hour buyer window | Instant win-rate +15 pp in production |
| Fewer wrong-part / wrong-stock quotes | Operations, finance, customers | Thin 5.8% distributive-trade operating rate: credits and reships destroy the year | Zero warehouse errors |
| Cited answers from BC + PDFs | Sales engineers | Knowledge is split across ERP, catalogues, and people; RAG is the course-correct pattern | Perfect retrieval on first build |
| Sales time back to selling | Sales manager | McKinsey-cited pattern: most rep time is not selling; quoting is a large chunk in distribution | Headcount reduction |
| Audit trail for “what did the AI say?” | Legal-curious stakeholders, Chleo | Directly answers transparency | Full Article 11 technical file on day one |
| Pilot-sized scope | CTO | One workflow, one catalogue extract, human send | Enterprise CPQ replacement |

## Risk map

| Risk | Type | Likelihood | Impact | Mitigation in this project |
|---|---|---|---|---|
| Hallucinated amperage, IP rating, or cross-reference | Technical / ethical | High without RAG | High (wrong shipment, liability, lost trust) | Refuse unless retrieved; cite row/chunk; eval cases that *must* fail closed |
| Stale stock or price after ERP extract | Operational | High | High | POC uses a snapshot sheet; MVP shows timestamp; production needs live API |
| Binding quote sent without review | Legal / operational | Medium if over-automated | High | HITL send is non-negotiable in Round 1–2 |
| Customer names/emails in prompts and traces | GDPR | Medium | High | Class work uses synthetic contacts; production DPA with model vendor; minimise fields |
| Treated as high-risk “creditworthiness / eligibility” AI | Regulatory | Low if scoped as draft-only | High | Do not score customers or auto-refuse credit |
| Prompt injection via RFQ email | Technical | Medium | Medium | Strip instructions; tools only read catalogue; no delete/order tools |
| Over-scope: full BC + Pinecone + CPQ | Delivery | High | High | Smallest valuable scope: cited draft |
| Green / cost opacity | Sustainability | Medium | Low–medium | Track tokens in Round 2; smaller model for classification |
| Dark-factory quoting (no spec, one giant commit, no eval set) | Delivery / trust | Medium | Medium | Specs in repo, eval table, traces later |

## Transparency design (Chleo’s actual concern)

Transparency is not a slide titled “we use GPT”. It is:

1. **Input:** RFQ text the salesperson can see.
2. **Retrieved evidence:** item id, price, stock, chunk text.
3. **Output:** draft quote with citations.
4. **Failure mode:** “insufficient evidence — do not send”.
5. **Human:** send/edit/reject logged.
6. **Evaluation:** pass/fail cases Chleo can read without a data-science degree.

## First-pass EU AI Act note (deepen in Round 2)

- Not prohibited (no social scoring, no emotion recognition, no exploitative manipulation).
- Not Annex III high-risk if it does not determine access to essential private services, credit, employment, etc.
- Likely **minimal risk** for internal sales assist, with **Article 50 transparency** if a customer-facing chatbot is added later.
- GPAI obligations sit with the model provider; Chleo’s company is primarily **deployer**; we (consultant/builder) may be a **provider** of a custom system if we place it on the market under our name — document roles honestly.

This is a consulting classification, not legal advice.

## First-pass GDPR note

Class datasets: synthetic. Production: B2B contact names and emails are still personal data. Likely bases: **contract** (preparing a quote the customer requested) and **legitimate interests** for internal analytics, with a LIA. Special-category data should not appear. DPIA if logging full mailboxes or profiling buyers. Transfers: US model APIs need SCC / appropriate transfer tool.
