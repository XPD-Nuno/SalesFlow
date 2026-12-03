# Architecture: reusable quotation agent

## Product vs first deployment

**QuoteGround** is an RFQ-to-draft-quote agent for wholesale. Chleo’s first deployment is **industrial electrical / MRO** on **Dynamics 365 Business Central**. The product is not “a Business Central chatbot”.

| Layer | Role | First build (Chleo) | Later without a rewrite |
|---|---|---|---|
| Intake | Dedicated mailbox; Graph receiver port | Python Graph adapter + n8n harness | IMAP later (`architecture/email_connectors.md`) |
| Quotation agent | Parse RFQ, retrieve, draft, refuse, cite | OpenAI + rules | Same prompts and eval criteria |
| Commercial connector | Items, price, stock | **CRONUS** live BC Item API first | SAP B1, Exact, Sage (same contract; no CSV in live quoting) |

| Document connector | Catalogues, datasheets, compatibility | File/CSV refs | SharePoint, PIM, manufacturer portals |
| Human gate | Edit / send / reject | Sales in n8n notification | Same, any channel |

ERP systems stay behind one interface: **lookup verified commercial facts**. The model never calls Business Central as a special case; it only sees `retrieved_rows[]` with `source_system` and `source_id`.

## Connector contract

Every commercial connector must return rows shaped like:

```json
{
  "source_system": "business_central",
  "source_id": "BC-1001",
  "sku": "NSX100N-3P",
  "description": "Circuit breaker 100A 3P",
  "unit_price": 186.5,
  "currency_code": "EUR",
  "stock_qty": 42,
  "lead_time_days": 5,
  "attributes": {"amps": 100, "ip_rating": "IP40"},
  "compatible_with": ["BC-2001"],
  "document_refs": ["ds/nsx100n.pdf#p2"]
}
```

Swapping BC for another ERP means implementing this contract, not changing the agent prompt. Round 1 uses a **CRONUS-shaped Business Central extract** (public demo item numbers such as 1896-S ATHENS Desk). Live API: `poc/bc_client.py` + `n8n/BC_CONNECTION.md` — change tenant and environment only. The electrical/MRO CSV is the Chleo *industry* story on the same connector contract.

## What stays wholesale-generic

- Multi-line RFQs, manufacturer part numbers, contract vs list price later
- Citation + refuse-to-invent (foodservice, pharma, IT hardware all fail the same way if the model invents pack sizes or expiry)
- HITL send
- Eval criteria C1–C4

## What is vertical in the Chleo lighthouse

- Electrical attributes (amps, IP, coil voltage)
- Compatibility families (breaker ↔ handle)
- Datasheet language

A foodservice wholesaler would swap attributes (case pack, allergen) in the connector, not rebuild n8n from zero.

## Target market vs lighthouse account

- **Lighthouse:** Chleo’s company, ~280 employees, mid-market, **not an SME** under the EU staff threshold of fewer than 250 persons (Recommendation 2003/361/EC).
- **Market:** small and mid-sized wholesale distributors (many *are* SMEs). Same agent, smaller ERP footprint, same connectors.

## Round 1 vs Round 2

| Round 1 | Round 2 |
|---|---|
| n8n + OpenAI + CRONUS CSV extract (historical POC) | Streamlit/API + targeted live Item API; **no CSV fallback**; internal email compose |
| Connector interface in Python (`poc/`) | Live connector uses `search_items`; MRO CSV still proves reuse |
| Six scored RFQs on CSV | Same cases on live BC + LangSmith runner |
