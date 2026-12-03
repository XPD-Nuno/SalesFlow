# Agent constraints for this repository

Capstone QuoteGround. Humans own scope and compliance claims. Agents implement inside this file.

## Intent

Build Round 1 pitch artefacts and a Round 2 bounded MVP: live BC-backed drafts only (no operational CSV), dedicated mailbox intake, internal review email to the forwarding sales rep, LangSmith eval on C1–C4. Not autonomous send-to-customer.

## Must

- Presentation and client materials in **English**
- BC is the first commercial connector; do not hard-code Business Central into the agent prompt
- Refuse missing specs; cite every price/stock/lead-time/spec
- n8n is the scheduler and alert layer. Python remains the only quoting engine. LangSmith only in Round 2
- Update `PROJECT_REQUIREMENTS.md` when scope changes
- Small commits with why, not one dump at the end of a session
- Never commit `.env` or API keys

## Must not

- Invent SKUs, IP ratings, or competitor-matching prices
- Call the system high-risk or “fully compliant” without written reasoning
- Add dashboards, Pinecone, or multi-agent graphs before the required Round 1 files are solid
- Use real customer emails or employee data

## Definition of done for a coding task

- Files in the official folder layout
- README still accurate
- Charts remain one-message-each
- Eval cases RFQ-02, RFQ-05, RFQ-06 still designed to fail closed
