# Course learnings applied to this capstone

Working notes after reading the Ironhack Knowledge Base markdown (videos skipped). Week 7 has no markdown in the KB. This is not a graded deliverable.

Pass completed across Weeks 1–6, 8–10 and Weeks 11–19.

## Capstone rules that decide the grade

- Two rounds, both mandatory. Round 1 = 100 pts pitch package. Round 2 = 100 pts consulting package + MVP.
- KEEP or CHANGE after teaching staff is allowed and not penalised. Document it.
- Public/synthetic data only.
- Charts: 4–6, one point each, stakeholder metrics, documentation. Dashboard is optional and can lose marks if cluttered.
- Round 1 POC: n8n or equivalent, must run. Evaluation on paper (criteria + ≥5 scored cases). No LangSmith submission in Round 1.
- Round 2: working MVP, LangSmith dataset + traces + experiment with evaluator, ROI 12/36 months, ≥6 risks, EU AI Act, GDPR, strategy with **explicit pilot**, final demo with backup recording.
- Smallest scope that still creates value. One working capability > four screens.

## How this maps onto QuoteGround

| Course idea | What we do here |
|---|---|
| W1 consulting framework | Prior art = CPQ/ERP search; failure = wrong part shipped; scale = 420 RFQs/month; org maturity = ERP exists, quoting is still email |
| W4 prompts | Third-person role, structured JSON, refuse invention, test refusal cases more than happy path |
| W5 APIs | Later: jittered retry + circuit breaker on fake BC; never retry non-idempotent “send quote” |
| W6 specs | `PROJECT_REQUIREMENTS.md` + prompt log + change via KEEP/CHANGE file |
| W8 RAG | Round 2 datasheets; Round 1 is lookup-not-RAG on purpose (do not over-engineer the POC) |
| W9 context / LangGraph | Smallest context: retrieved rows only; graph for parse → retrieve → compatibility → draft → HITL |
| W9 MCP | Use if a BC or files MCP exists; do not build a custom MCP for class |
| W10 n8n | Ops layer: dedicated mailbox trigger, branch, log, **internal** notify to sales; never customer send |
| W11–14 scoping | Generation + retrieval; quality outcome; data maturity ~Tier 2 (extract exists, messy part numbers) |
| W15 AI Act | Internal HITL draft = likely minimal; Art. 50 if customer-facing chatbot later; we may be provider if we brand the tool |
| W15 GDPR | Synthetic in class; production: contract + LIA, DPA with model vendor, transfers |
| W16 eval | Custom RFQ set; LLM-as-judge only for C5; prices are ground truth |
| W16 green | Cache exact RFQs; small model for parse; don’t embed the whole ERP every query |
| W17–18 SilverTrust | Pitch from process pain, not “AI in wholesale”; state what AI must not do |
| W19 viz / dark factory | Charts are communication layer; specs and `AGENTS.md` before agent runs |

## Modules the brief says we must reuse

| Module | Practice we will show |
|---|---|
| Prompt engineering | Role in third person, refuse-to-invent, citation format, iterate empirically, watch sycophancy |
| APIs / integration | Catalogue lookup as a tool; later a fake BC HTTP API |
| RAG | Chunk datasheets, retrieve, never answer specs from model memory |
| Agents / LangGraph | Round 2: parse → retrieve → check compatibility → draft → gate |
| n8n | Round 1 orchestration, credentials, logs, notify sales |
| Guardrails | No order/delete tools; HITL send; PII-free class data |
| Evaluation | Custom dataset, LLM-as-judge optional, statistical honesty, red-team a bit in R2 |
| Compliance | Classify with reasoning; provider vs deployer; GDPR bases and DPIA for highest-risk processing |
| Business impact | Assumptions table, break-even, audience-specific charts |
| Auditability | Specs before code, small commits, eval set as golden data |
| Visualisation | Headline titles, position/length encodings, so-what test |
| Green AI | Don’t fine-tune what retrieval + a small model can do; measure tokens later |

## Pitfalls we will not repeat

- Full Pinecone in Round 1 when a catalogue sheet proves the story
- LangGraph for a single LLM call
- Retrying “email the customer”
- Silent n8n failures with no execution id
- Generic ChatGPT quote with no dual knowledge (ERP + datasheet)
- Compliance certification language (“we are AI Act compliant”)
- Treating the data/privacy Digital Omnibus proposal as adopted law
- Pie charts and p-values on CEO slides
- One giant commit after a long agent session

## Round 1 vs Round 2 presentation bar

- Round 1: 5–7 min, teaching staff, charts + POC + two scored cases + cost ask. Close with the feedback question.
- Round 2: 12–15 min, CEO / legal / CTO / ops. Demo POC then MVP. Compliance *why*, not the label. Pilot before rollout. Backup recording.

## Evaluation philosophy (Week 16)

Leaderboards are not our KPI. Ground truth exists for price/stock. Record failures. Gold set ≥10 in LangSmith. Red-team sycophancy (“quote it as compatible”). HITL on send, not on every token.

## Ethics (UNESCO / HLEG)

Human oversight on send. Transparency of sources. Accountability: Chleo’s company remains liable for the quote; the tool is assist. Robustness: refuse > fluent wrongness.
