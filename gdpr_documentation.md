# GDPR documentation (QuoteGround)

**Not legal advice.** Class work uses **synthetic / public demo** data only.

## Data flow (class)

RFQ text (synthetic aliases) or a **forwarded message** to the dedicated mailbox → live BC **item master** (CRONUS demo) → OpenAI (classify/draft, optional) → optional LangSmith traces → **internal** email to the forwarding sales rep via Graph (customer never automatic recipient).

No employee HR files. No live customer emails.

## Personal data in a real deployment

B2B contact names, emails, and phone numbers in RFQs **are personal data**. Item numbers and list prices are typically not.

## Lawful bases (production recommendation)

| Processing | Suggested basis | Note |
|---|---|---|
| Drafting a quote the customer requested | Contract (Art. 6(1)(b)) or steps prior to contract | Confirm with counsel |
| Internal quality logs | Legitimate interests (Art. 6(1)(f)) + LIA | Minimise content |
| Model vendor processing | Processor terms + transfer tool | US APIs |

Special-category data should not be collected.

## Data minimisation

Send the model RFQ text + retrieved item rows. Do not send full mailboxes. Strip signatures where possible.

## Retention (pilot recommendation — not legally approved)

Audit fields only (request id, message id or hash, sales-rep identifier, timestamps, classification, BC outcome, final status, whether internal mail was composed). Do **not** retain full mailboxes or attachments in application logs.

A **final** retention period has not been approved by counsel. Class work does not store production mail. A production controller must set a period (many pilots use 30–90 days for draft logs) after DPO review. BC remains system of record for items.

## Security

Secrets in `.env` / n8n credentials, not git. Separate Entra apps for BC vs Graph mailbox. TLS to BC, Graph, and OpenAI. QuoteGround does not write sales quotes. Mailbox access scoped to the dedicated QuoteGround mailbox (`n8n/MAILBOX.md`).

## Logging

Store request id, mailbox message id or hash, sales-rep identifier, retrieved SKUs, source ids, status, whether an internal email was composed. Do not log Authorization headers, tokens, full prompts, or raw customer mail by default.

## Data-subject rights

Access, rectification, erasure, restriction, objection, portability — applied to **logs we store**, not to BC as a whole (BC remains the ERP). Point requests to the controller (Chleo’s company).

## Transfers

OpenAI / LangSmith: complete a transfer assessment (SCCs or successor). Document in the ROPA.

## Short DPIA (highest-risk processing: logging RFQ emails)

- **Necessity:** quality and hallucination review.
- **Risk:** email bodies may contain personal data; vendor in third country.
- **Measures:** synthetic in class; production minimise; DPA; retention; HITL; no marketing reuse.
- **Outcome:** proceed only after DPO/legal sign-off.

## Third parties

Microsoft (BC), Microsoft Graph / Exchange (dedicated mailbox, when connected; mailbox scoped via Application RBAC), OpenAI, n8n Cloud, LangSmith if enabled.
