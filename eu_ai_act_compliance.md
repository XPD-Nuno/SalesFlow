# EU AI Act assessment (QuoteGround)

**Not legal advice.** Classification for a **class / consulting draft**. A lawyer must review before a real customer-facing or production rollout.

## Intended purpose

Internal assistant that drafts quotations for a human salesperson from ERP item facts.

## System boundary

In: forwarded RFQ (subject/body/safe attachments), BC item fields (number, displayName, unitPrice, inventory, id), G/L currency.  
Out: JSON draft + **internal** email to the forwarding sales rep.  
Not in: email to the original customer, creating BC sales quotes, credit decisions, hiring, biometric ID.

## Proposed classification (reasoned)

**Not prohibited** (Art. 5): no social scoring, no untargeted scraping of faces, no exploitative manipulation as the purpose.

**Not Annex III high-risk** on the current scope: the system does not determine access to essential private services, creditworthiness, employment, or law enforcement. It does not autonomously conclude a contract.

**Likely minimal-risk** internal tool, with **transparency duties if** the output is presented to a customer as AI without a human (Art. 50 style transparency). Today a human is required before send, so customer-facing AI disclosure is a **pilot control**, not an automatic production claim.

If QuoteGround later auto-sends, scores customers, or becomes a chatbot on the public website, **reclassify**.

## Provider vs deployer

- Model provider (OpenAI): GPAI / model obligations sit primarily there.
- Chleo’s company: **deployer** of the quoting assistant.
- Student/consultant packaging QuoteGround: may be **provider** of a custom system if placed on the market under a brand — roles must be contracted.

## Obligations we treat as good practice even if “minimal”

Human oversight; logging of RFQ, retrieved ids, draft, reviewer action (pilot); data minimisation; accuracy eval (C1–C4); instructions for use (this repo).

## Conformity summary (honest)

No EU declaration of conformity is claimed. No notified body. Technical documentation outline:

1. Intended purpose (this file)
2. Architecture (`architecture/reusable_connectors.md`, `mvp_documentation.md`)
3. Training: none on client data; hosted LLM
4. Eval set and results
5. Human oversight procedure (`strategic_plan.md`)
6. Risk register

## Gaps before a real pilot

Legal review; record of processing; DPA with model vendor; logging retention schedule; user instructions signed by sales manager.
