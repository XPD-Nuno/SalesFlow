# Backup demonstration recording

The official Round 2 guide requires a backup recording if the live demo fails.

## Recommended Windows approach

Use the same general workflow as the Mac colleague, adapted for Windows:

1. Write a short script (problem → demonstration → result).
2. Record screen + microphone with **Windows Xbox Game Bar** (`Win + Alt + R`) or the built-in **Snipping Tool / Clipchamp recorder**.
3. Import into **Microsoft Clipchamp** (free with Windows / Microsoft account).
4. Add captions (Clipchamp auto captions) — avoid inventing metrics on screen.
5. Export **1080p MP4** and save as `demo/quoteground-r2-backup.mp4`.

### Why this fits QuoteGround

- No extra paid tools.
- Clipchamp is already on many Windows installs.
- Easy blur/crop if a credential UI appears by mistake.
- Matches the Round 2 need: a short, clear backup of the mailbox → BC → internal email story.

Alternatives if Game Bar is blocked: OBS Studio (more control) or PowerPoint record (weaker for Outlook). Prefer Game Bar + Clipchamp for simplicity.

## What to record (2–5 minutes) — detailed plan

Aim for **about 3 minutes**. Prepare the screens **before** you press record so you are only scrolling and talking.

### Prepare first (do not record this)

1. Have one successful internal QuoteGround review email open in Outlook from the PDF test (`sample_rfq.pdf`, items 1896-S / 1906-S).
2. Optionally have a second internal email or CLI output for **cannot quote** / **not an RFQ** ready in another window.
3. Optional: run `python -m pytest -q` in a terminal and leave the final `xx passed` line visible.
4. Close `.env`, Azure portal secret blades, Graph explorer tokens, and any password prompts.

**Easiest safe approach:** record the **already received** internal review email (and a refusal result), and narrate the forward process. You do not need to re-run a live forward on camera.

### Shot A — Process story (20–30 seconds)

**Show:** Outlook with the QuoteGround internal email subject visible (for example `QuoteGround review: …`), or the sales inbox with the forward context if safe.

**Say:**  
“A customer emails the sales rep. The sales rep forwards that RFQ to the dedicated QuoteGround mailbox. QuoteGround returns an internal review email only.”

**Point to:** that this is an **internal** result, not a customer send.

### Shot B — Valid PDF RFQ result (90–120 seconds)

Open the successful internal review email and scroll slowly through these sections:

| Scroll to | What the viewer must see | What to say |
|---|---|---|
| **Request** | From = original sender only; Sent / Subject / Message separated; sales note if present | “QuoteGround understood the forwarded request without dumping the whole thread into one field.” |
| **Attachments read** | `sample_rfq.pdf` (or your live PDF name) | “It read the PDF as an untrusted customer request.” |
| **Extracted RFQ** | `1896-S` qty 2 and `1906-S` qty 2, source `Attachment: …` | “It extracted the item numbers and quantities from the PDF.” |
| **Suggested customer reply table** | ATHENS Desk / Pedestal, **USD 1,000.80** and **USD 433.60**, availability **510** / **508** | “Commercial facts come from live Business Central.” |
| **Picture column** | Desk picture and/or “No image” fallback | “Pictures are visual context only. They are not evidence of price or stock.” |
| **Traceability** | Live BC source ids + “not from email, attachment, picture, or language model” | “Traceability proves the figures came from the live BC Item API.” |
| **To / warning banner** | To = sales rep; banner “not sent to the customer” | “QuoteGround emails only the sales rep. A person still sends to the customer.” |

If To/CC/BCC are hard to show in the reading pane, open message details / properties briefly, or say it while the warning banner is on screen.

### Shot C — Refuse / unsupported (30–45 seconds)

**Show one of these (already prepared):**

- Internal email status **Cannot quote** for unknown item `4000-S`, or  
- **Not an RFQ** / manual review note, or  
- CLI: `python poc/run_quote.py "Please quote item 4000-S."` showing cannot quote / no substitute.

**Say:**  
“If the item is unknown, QuoteGround cannot quote. It does not invent a SKU and it does not use CSV on the live path.”

Do **not** open Streamlit/n8n CSV fixtures or `data/*.csv` during this shot.

### Shot D — Spoken lines that must be heard

Say these clearly at least once (they can sit inside Shots B–C):

- “Commercial facts come from live Business Central.”
- “Pictures are visual context only.”
- “QuoteGround emails only the sales rep.”
- “A person still sends to the customer.”

### Shot E — Optional proof flash (5–10 seconds)

**Show:** terminal with `python -m pytest -q` ending in many passed tests, **or** `evaluation/operational_test_results.md`.

**Say:** “The automated suite covers the fail-closed path.”

Do not show API keys, `.env`, or long file paths with secrets.

### Do not record

- A CSV-generated quote presented as live BC
- Azure app secrets, client secret values, bearer tokens
- Real customer personal data
- You typing passwords or opening `.env`

### Timing guide

| Block | Time |
|---|---|
| Process (Shot A) | 0:00–0:25 |
| Valid PDF result (Shot B) | 0:25–2:30 |
| Refusal (Shot C) | 2:30–3:15 |
| Optional pytest flash (Shot E) | 3:15–3:25 |
| Close / pilot line | 3:25–3:45 |

## Safe recording checklist

- Close browsers/tabs showing Azure portal secrets.
- Do not open `.env`, client secrets, token responses, or Graph explorer with bearer tokens.
- Prefer already-received internal review email + Streamlit/CLI outputs prepared earlier.
- If Outlook account UI appears, crop or blur in Clipchamp.
- Use synthetic customer addresses only (`buyer@customer.test` style).

## Narration outline (about 3 minutes)

**Problem (20s)**  
Wholesale RFQs are slow. Wrong prices or specs damage trust. Sales still needs control.

**Demo (2 min)**  
“Sales forwards a PDF RFQ to the QuoteGround mailbox. QuoteGround reads the request and the PDF, finds 1896-S and 1906-S, and retrieves live Business Central price and availability. Pictures are visual context only. The language model drafts the suggested reply language, but it cannot invent catalogue facts. The result is an internal review email to the sales rep — not to the customer.”

**Refuse (30s)**  
“If the item is unknown, QuoteGround cannot quote. It does not substitute and does not use CSV.”

**Result (20s)**  
“For the pilot: one mailbox, authorised senders, human review before any customer reply.”

Full spoken draft: `demo/BACKUP_NARRATION.md`. Shot checklist: `demo/BACKUP_SHOT_LIST.md`.

## File and quality checks

| Check | Target |
|---|---|
| File | `demo/quoteground-r2-backup.mp4` |
| Length | 2–5 minutes |
| Resolution | 1080p |
| Audio | Clear mic; no background music required |
| Secrets | None visible |
| Story | Forward → BC facts → internal email → human sends |

Until that file exists, pytest + eval JSON are supporting evidence — **not** a substitute for the video on presentation day.

## Repo preparation already available

- Synthetic PDF/Word/Excel samples: `demo/attachments/`
- HTML previews: `demo/forwarded_request_preview.html`, `demo/live_picture_preview.html`
- Demo steps: `demo/DEMO.md`
- Narration + shot list: `demo/BACKUP_NARRATION.md`, `demo/BACKUP_SHOT_LIST.md`
