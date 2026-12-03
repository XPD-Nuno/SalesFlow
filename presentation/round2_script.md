# Round 2 speaking script

**Time:** 12–15 minutes. **Slides:** 10 (do not add more). **Language:** English.  
**Audience:** teaching staff (and Chleo’s team in role-play).  
**Authoritative deck:** `presentation/round2_presentation.pptx` (from `build_slides_r2.py`). See `presentation/PRESENTATION.md`.  
**KEEP:** same use case as Round 1. Live Business Central + mailbox HITL. A human still sends.

---

## How this round differs from Round 1

| Round 1 | Round 2 |
|---|---|
| Pitch + CSV n8n POC | Same pitch, plus live BC, mailbox workflow, ROI, risks, AI Act/GDPR, 60-day pilot, MVP |
| Peer feedback: wanted a working POC/MVP | Controlled live PDF mailbox proof + 77 automated tests |
| No LangSmith | LangSmith/local eval available if key set |

**Do not:** invent SKUs, call the system high-risk or “fully compliant,” show secrets, or promise auto-send to the customer.

---

## Slide 1 — Title

**On screen:** QuoteGround · Cited RFQ drafts from live Business Central · Nuno Almeida

**Main message:** We quote only what the ERP can prove. Sales still sends.

**Present (~45s)**  
“This is QuoteGround, Round 2. Same product as last time: an RFQ assistant for wholesale inside sales. I am still pitching to Chleo — mid-market electrical and MRO. Round 1 peers liked the grounding and refusal idea but wanted a working MVP with real data. Round 2 delivers that: a dedicated mailbox, live Business Central facts, and an internal review email. We are not replacing the ERP. A person still reviews and sends to the customer.”

---

## Slide 2 — Problem

**On screen:** Buyers decide before the quote exists

**Present (~60s)**  
“RFQs still take a day to three days while buyers decide in about four hours. Sales copies ERP into email. Wrong price, stock or specifications damage trust — that was the biggest peer risk in Round 1. The cost is already on the payroll.”

---

## Slide 3 — Solution

**On screen:** The AI drafts. BC proves. Sales sends.

**Present (~90s)**  
“The AI is a controlled pipeline. Sales receives the customer RFQ and forwards it to the QuoteGround mailbox. We authenticate the internal forwarder, classify the message, extract the request and attachments, and read live Business Central. Currency comes from G/L setup. If BC is down, that is a technical failure — we do not open a CSV. We send a new internal email to that sales rep only. The customer is never on To, CC, or BCC. The language model may draft reply language, but it cannot invent or change catalogue facts.”

---

## Slide 4 — Live proof

**On screen:** Proven live mailbox path

**Present (~2–3 min demo)**  
“I will show the agreed process. Controlled live PDF test: sample_rfq.pdf extracted 1896-S and 1906-S at quantity 2. Live BC returned ATHENS Desk at USD 1,000.80 with availability 510, and the pedestal at USD 433.60 with 508. Pictures are visual context only. Traceability shows the live BC item identifiers and states that commercial facts are not from the email, attachment, picture, or language model. Request formatting separates From, Sent, Subject, sales note and message. QuoteGround sent only the internal review email.”

**Backup:** `demo/quoteground-r2-backup.mp4` once recorded; until then use HTML previews + this script. Automated suite: pytest (77 passed at last full run).

---

## Slide 5 — ROI

Keep the honest time-only model. Say peer feedback asked for prep-time and accuracy metrics in the pilot — those are planned measurements, not claimed results.

---

## Slide 6 — Risks

Invented specs, accidental customer send, BC down. Mitigations: validate against BC, internal-only Graph send, technical failure without CSV.

---

## Slide 7 — Compliance

Internal HITL tool; not claiming Annex III high-risk on this scope; not legal advice. Production RFQ mail needs a DPA.

---

## Slide 8 — Pilot

One pod, one product family, dedicated mailbox, n8n schedule for automatic **internal** processing, measure prep time / accuracy / correct refusals, stop if it invents prices.

---

## Slide 9 — MVP

Python pipeline, Graph mailbox, Streamlit/API harness, PDF attachments, pictures, LLM optional, cited_items audit.

---

## Slide 10 — Ask

Approve the 60-day pilot design. Human still sends. Next step: keep the poller running and measure.

---

## Evidence checklist (do not over-claim)

- Live PDF mailbox test completed successfully (LIVE ATTACHMENT TEST 5).
- Graph receive + internal send executed in controlled live tests.
- n8n schedule implemented (`n8n/MAILBOX_POLL.md`); Nuno activates the workflow after credentials are in n8n. No always-on terminal.
- Backup MP4 still personal recording work.
- Peer feedback documented in `feedback/round1_decision.md` (not instructor notes).
