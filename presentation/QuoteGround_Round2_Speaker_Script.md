# QuoteGround Round 2 — short speaker notes

**Deck:** `presentation/round2_presentation.pptx`  
**Full script:** `presentation/round2_script.md`

## Opening

QuoteGround drafts cited RFQs for wholesale inside sales. Round 1 peers liked grounding and refusal but wanted a working MVP with real data. Round 2 delivers live Business Central and a mailbox workflow. We are not an ERP replacement. Sales still sends.

## Process

A customer sends an RFQ to a sales rep. The sales rep forwards it to the dedicated QuoteGround mailbox. QuoteGround validates the authenticated sender, classifies the message, extracts items and quantities from the email or attachments, and checks live BC. The result is returned internally to the sales rep. Nothing is sent automatically to the customer.

## Live evidence to mention

- Controlled PDF test extracted 1896-S and 1906-S (qty 2).
- Live BC prices/availability shown in the internal HTML table.
- Pictures = visual context only.
- Traceability cites live BC item API; facts are not from email, attachment, picture, or LLM.
- Internal Graph email only; human review before any customer reply.
- Automated tests: 77 passed at last full run.

## Peer feedback → Round 2

| Peer ask | Answer |
|---|---|
| Working POC/MVP | Mailbox → BC → internal review email proven |
| Real ERP | Live BC Item API |
| Narrow scope | One family, one mailbox, no compatibility engine |
| Trust risk | Fail closed; validate prices/stock against BC |
| Target audience | Inside sales HITL assistant, not ERP AI replacement |
| Metrics | Pilot measures prep time, accuracy, correct refusals |

## Pilot close

The pilot should stay small: one shared mailbox, approved sales users, read-only BC and one product family. Measure draft time, manual edits, refusals, unsupported requests and technical failures. Stop if the system invents a commercial fact, sends to a customer automatically, or receives access beyond the intended mailbox.

Automatic **internal** processing uses the n8n schedule (`POST /poll-once`). Customer send remains manual.
