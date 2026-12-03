# Round 1 speaking script

**Time:** 5–7 minutes. **Slides:** 8 (do not add more). **Language:** English.  
**Audience:** teaching staff playing **Chleo** (CEO) and her team.  
**Deck:** `presentation/round1_presentation.pptx`

## Does this match Round 1?

The brief asks for a short pitch with: context and “what is the AI”; **4–6 charts** (one point each); a **running POC** plus **two scored cases**; **cost / timeline / ask**; close with the **feedback** you actually need. No LangSmith. No company-wide go-live.

| Brief | Where it lives |
|---|---|
| Context, Chleo, human still sends | Slides 1–2 |
| What the AI is (transparent, not a black box) | Slide 2 |
| Charts 1–5, one message each | Slides 3–5 |
| n8n POC + two cases (draft and refuse) | Slide 6 |
| Eval criteria, ≥5 cases, honesty | Slide 7 |
| Cost, 60-day pilot, the ask, KEEP/CHANGE question | Slide 8 |
| Round 2 (LangSmith, AI Act pack, full ROI) | Do not present |

If you run long: skip the extra sentence on slide 4 (conversion) and keep charts 1, 3, and 5.

---

## Slide 1 — Title

**Main message:** QuoteGround only quotes what the ERP can prove. A person still sends.

**Present (~30s)**  
“This is QuoteGround. It is an RFQ assistant for wholesale. I am pitching to Chleo: mid-market electrical and MRO distribution, about 280 people — not an SME. The product is simple: we only put on a quote what Business Central can prove. Sales still sends it.”

**Do not:** call Chleo a real client; say the system is fully compliant; say it emails the customer.

---

## Slide 2 — What the AI is

**Main message:** The AI drafts. Sales sends. Nothing is invented.

**Present (~50s)**  
“Chleo’s question is: AI is not transparent — what *is* the AI? It is not a chatbot that makes up a price. Five steps. Read the RFQ. Pull item, price, stock, and lead time from the ERP. Cite every number. If the fact is missing, stop — do not invent a part. A person reviews and sends. Today the demo uses CRONUS, Microsoft’s Business Central demo company. Same connector later for Chleo’s catalogue, and for other ERPs.”

**Do not:** walk the architecture; mention LangGraph, Pinecone, or LangSmith.

---

## Slide 3 — Chart 1 (speed)

**Main message:** The buyer has already chosen. We are late.

**Present (~40s)**  
“Buyers form a preference in about four hours. Many B2B quotes still take a day to three days. Fast industrial teams answer in a couple of hours. If we sit in the 24–72 hour band, we lose the RFQ on timing, even when the price is fair. These are industry figures, not Chleo’s stopwatch. The pilot will measure her cycle time.”

**Chart point (one only):** buyer window versus quote time.

---

## Slide 4 — Charts 2 and 3 (conversion + selling time)

**Main message:** Win rate is speed and accuracy. Quoting is eating selling time.

**Present (~50s)**  
“Left: published quote-to-order sits roughly between 20 and 35 percent. The top of that band is answering fast and quoting right first time — not a cleverer chatbot. I will not book extra wins until a pilot measures them. Right: only about 29 percent of B2B rep time is selling. The rest is admin and building quotes. That is the time we give back.”

**Chart points:** conversion band; selling versus quote assembly.

---

## Slide 5 — Charts 4 and 5 (errors + capacity)

**Main message:** Wrong quotes cost money. The hours are already on payroll.

**Present (~50s)**  
“This slide is a labelled scenario, not Chleo’s books. At 420 RFQs a month, a 4 percent wrong-spec or wrong-stock rate is about 200 bad quotes a year — on the order of €170,000 before reputation. Six people, 12 hours a week on quotes: about 3,300 hours, about €116,000 loaded. We already pay for that. The ask is not a new AI department. It is drafting from data we already have, with fewer mistakes. 4 percent and €850 are assumptions. The pilot must count real credits and hours.”

**Chart points:** error volume; hours and cost already locked in quoting.

---

## Slide 6 — POC (two scored cases)

**Main message:** Draft when the item exists. Refuse when it does not.

**Present (~80s)**  
“This is the n8n proof of concept. Left is RFQ-01: the items exist in CRONUS, so we draft a cited quote. Right is RFQ-05: SKU 4000-S is not in the catalogue, so we refuse. We do not invent a part to be helpful. Furniture and bikes prove the Business Central connector. They are not Chleo’s electrical range. A human still sends. If live n8n fails, these screenshots are the backup.”

**The two cases the brief wants:** RFQ-01 (grounded draft) and RFQ-05 (closed refuse).

---

## Slide 7 — Evaluation

**Main message:** If it invents a spec, it fails.

**Present (~40s)**  
“Pass only if every number has a source, and price and stock match the item. Fail if we invent an SKU, a rating, or a price. We scored six CRONUS cases in Python; all passed. Honesty tests: IP65 on a desk — flag it. Unknown 4000-S — refuse. ATHENS plus LONDON as a fake kit — flag it. Paper evaluation is Round 1. LangSmith is Round 2.”

**Do not:** claim production accuracy; hide the residual (n8n refuse text can be empty; status was still refuse).

---

## Slide 8 — Cost, timeline, ask

**Main message:** Design a 60-day pilot on one product family. Not a company go-live.

**Present (~50s)**  
“Build to a 60-day pilot is about €45,000 upfront, range roughly 29 to 61. Run cost about €400 a month. Payback is plausible from time saved and fewer errors — if the pilot measures it. I am asking to design the pilot on one product family and one sales pod. I am not asking to automate the company. The question I need from you: keep mid-market Business Central first, or narrow the lighthouse to the compatibility checker?”

**Then stop.** Write KEEP or CHANGE the same day.

---

## Timing check (aim ~6:00)

| Slide | Seconds |
|---:|---:|
| 1 | 30 |
| 2 | 50 |
| 3 | 40 |
| 4 | 50 |
| 5 | 50 |
| 6 | 80 |
| 7 | 40 |
| 8 | 50 |
| **Total** | **~6:30** |

Rehearse once out loud. If you go past 7:00, cut slide 4 to one sentence and keep the rest.
