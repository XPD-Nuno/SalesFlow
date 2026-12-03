# Strategic plan (including explicit pilot)

## Journey

POC (CSV n8n, Round 1 historical) → live BC read + mailbox intake design (Round 2 MVP) → **60-day pilot** → go / no-go.

## Pilot objective

Prove that inside sales can get a **cited draft or a clean refuse** from live CRONUS (then one real product family) faster than email archaeology, without invented SKUs.

## Scope

- **Dataset / family:** CRONUS furniture/bikes in class; one electrical family after DPA.
- **Users:** one inside-sales pod (scenario: part of the six quoting people).
- **Duration:** 60 days after entry criteria.
- **Not in pilot:** auto-send, BC sales-quote write, public chatbot.

## Entry criteria

- OAuth probe green.
- Gold set (six CRONUS cases + agreed real anonymised RFQs) scored.
- HITL written procedure signed.
- DPA/transfer notes if any real email is used.

## Success measures

- Time-to-first-draft sample vs baseline.
- 100% of sent drafts have sources (human may edit).
- Zero known invented SKUs on the gold set.
- Adoption: pod uses the tool on ≥30% of in-scope RFQs by week 6 (assumption to validate).

## Human review

Sales reads exceptions first, checks BC if unsure, then sends from the usual channel.

## Refusal / escalation

Empty retrieval, `cannot_quote`, or `technical_failure` → sales works the RFQ manually; log reason. Do not fill gaps from CSV. Do not “be helpful” with a made-up part.

## Monitoring

Weekly: fail cases, fallback-to-CSV rate, token spend, override comments.

## Evaluation

Same C1–C4; LangSmith dataset extended with pilot RFQs (anonymised).

## Security / governance

Read-only BC app; secrets in vault/n8n; no PII in git.

## Acceptance / exit

**Continue:** success measures met, residual risks accepted.  
**Change:** switch hero to compatibility-only if drafts stay untrusted.  
**Stop:** repeated invented prices, consent/permission failure, or legal block.

## After a go

6–10 weeks more families; still HITL. Full deployment is a **later programme**, not this capstone.

## GTM (two sentences)

QuoteGround is an **internal tool / implementation service** for small and mid-sized wholesale distributors who already have an ERP. Price in class is the €45k midpoint pilot, not a public SaaS list.

## KPIs to move from pilot to broader use

Citation pass rate, draft time, critical hallucination = 0, user willingness to keep the tool.
