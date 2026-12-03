# Detailed intent of each Round 1 chart

Audience: **Chleo** (fictional CEO) and operations.  
Rule from the course: **one message per chart**. We are not showing a dashboard. We are not showing p-values.

There are two kinds of numbers:

- **Charts 1–3:** public industry figures. Directional. Not Chleo’s stopwatch.
- **Charts 4–5:** a **labelled scenario** for a ~280-person wholesaler (`data/company_scenario.csv`). Say that once so we stay honest.

What we want overall: she should leave the 2-minute walkthrough thinking “speed, accuracy, and time already on the payroll,” not “they built a chatbot.”

---

## Chart 1 — Quote speed gap

**File:** `01_quote_speed_gap.png`

### What we want to communicate

**The customer has already chosen before a typical distributor has answered.**

The useful comparison is not “our AI is fast.” It is: **buyer decision window versus how long quoting actually takes.**

### What the picture shows

Horizontal bars, hours from enquiry to first useful reply:

| Bar | Hours | Role in the story |
|---|---:|---|
| Buyer forms a preference | 4 | The deadline that matters |
| DACH industrial top quartile | 2.4 | What good looks like in a nearby industrial market |
| DACH industrial average | 17.2 | Still slower than the buyer |
| B2B quote average (low) | 24 | Common “one working day” |
| B2B quote average (high) | 72 | Common “three days” |

A dashed line at 4 hours marks the buyer window.

**Title on the chart:** “Chleo’s team is answering after the buyer has already chosen.”

### Why this chart exists

Chleo may think lost RFQs are a **price** problem. We want her to consider **timing**. If the quote arrives after the buyer has a favourite supplier, the AI discussion is already too late.

### What to say (about 20 seconds)

“Buyers form a view in about four hours. Many B2B quotes still take a day to three days. Fast teams in industrial DACH answer in a couple of hours. If we are in the 24–72 hour band, we are late, even when our price is fair.”

### What we are not claiming

Not Chleo’s measured cycle time. Not “AI will always answer in 4 hours.” Production still needs a human to send.

### Sources (if asked)

GoAutonomous 2026 quote-time band; Brixon Group 2026 DACH industrial response times. Directional.

---

## Chart 2 — Quote-to-order conversion

**File:** `02_quote_conversion_band.png`

### What we want to communicate

**The gap between a weak and a strong quoting operation is conversion, and the usual drivers are speed and getting the quote right first time — not a more eloquent model.**

### What the picture shows

Three bars, conversion %:

| Bar | Value | Role in the story |
|---|---:|---|
| Lower end of B2B quote-to-order | 20% | Slow / messy quoting |
| Upper / faster and accurate quartile | 35% | What “good” looks like in the published band |
| Illustrative lift if win rate +3 pp | 25% | A **modest** move we might discuss — not a promise |

**Title:** “Speed and first-pass accuracy, not a cleverer chatbot, sit in the conversion gap.”

### Why this chart exists

So the CEO does not hear “AI” and think marketing copy. We want her to hear **win rate**. We also want to **cap our own claim**: the third bar is only an illustration. We will not book extra wins until a pilot measures them.

### What to say (about 20 seconds)

“Published quote-to-order rates sit roughly between 20 and 35 percent. The top of that range is tied to answering fast and quoting correctly, not to nicer wording. If we moved even three points, it would matter at this company’s volume. I will not put that in the business case until we measure it.”

### What we are not claiming

Not that QuoteGround has already lifted conversion. Not that 35% is Chleo’s target. The +3 pp bar is a teaching device, not a forecast.

### Sources (if asked)

GoAutonomous 2026 conversion band. +3 pp is our scenario, not a vendor guarantee.

---

## Chart 3 — How sales spend their time

**File:** `03_sales_time_split.png`

### What we want to communicate

**Quoting is competing with selling.** The company already pays for selling time and then spends most of it on admin and quote assembly.

### What the picture shows

Two bars, share of rep time:

| Activity | Share |
|---|---:|
| Time selling | 29% |
| Admin, data entry, quote assembly | 71% |

**Title:** “Quoting is competing with selling time.”

### Why this chart exists

Chleo might think she needs more sales headcount. We want her to see **misused capacity**. Inside sales toggling Business Central, PDFs, and Outlook is the job the agent should shrink — with a human still sending the quote.

### What to say (about 15 seconds)

“McKinsey-style B2B figures say only about 29 percent of rep time is actually selling. The rest is admin and building quotes. That is the time we are trying to give back.”

### What we are not claiming

Not a time-and-motion study of Chleo’s six people. A pilot KPI is: hours per week actually spent assembling quotes **after** the tool exists.

### Sources (if asked)

McKinsey B2B sales time allocation, as commonly cited in distributor quoting articles.

---

## Chart 4 — Volume of wrong quotes (Chleo scenario)

**File:** `04_quote_error_volume.png`

### What we want to communicate

**Wrong specs and wrong stock are not rare events.** Even a cautious error rate, at this company’s RFQ volume, is a pile of bad quotes — and the euro cost in the title is **before** brand damage.

### What the picture shows

Counts (not euros on the bars):

| Item | How it is calculated | Result |
|---|---|---:|
| RFQs / year | 420 per month × 12 | 5,040 |
| Wrong-spec or wrong-stock quotes | 5,040 × 4% | about 202 |

The **title** states the money: at €850 per wrong order, that is about **€171,000 / year** before reputation.

Assumptions from `company_scenario.csv`: 420 RFQs/month, 4% error rate, €850 per wrong order.

**Title pattern:** “A 4% error rate is ~€171,360 / year before reputational damage.”

### Why this chart exists

Wholesale distributive trade has a **thin** operating rate (Eurostat about 5.8% for the sector). Credits, reships, and “we sent the wrong breaker” eat the year. We want Chleo to care about **accuracy**, which is why the agent must **cite and refuse**, not sound helpful.

### What to say (about 20 seconds)

“This is a scenario, not your ERP extract. At 420 RFQs a month, a 4 percent error rate is about 200 bad quotes a year. At €850 each that is roughly €170,000 before anyone talks about trust. 4 percent and €850 are assumptions. The pilot must count real credits and reships.”

### What we are not claiming

Not that Chleo currently has 4% errors. Not that the AI will drive errors to zero. Not that every wrong quote costs exactly €850.

---

## Chart 5 — Hours and money already locked in quoting (Chleo scenario)

**File:** `05_quoting_capacity_cost.png`

### What we want to communicate

**The budget for quoting already exists.** Six people spending 12 hours a week building quotes is thousands of hours and a six-figure loaded cost. The project is not “hire an AI team.” It is “use time you already pay for, with fewer mistakes.”

### What the picture shows

Two panels:

| Panel | Calculation | Result |
|---|---|---|
| Hours / year | 6 people × 46 weeks × 12 hours | **3,312 hours** |
| Loaded cost / year | 3,312 × €35/hour | **€115,920** |

**Overall title:** “Capacity locked in assembling quotes this company already has the data for.”

### Why this chart exists

So the €45k pilot ask is compared with **cost already in the business**, not with a fantasy of new revenue only. If the tool returns even part of those hours (sales still review), the time case can stand even if we refuse to count win-rate lift yet.

### What to say (about 20 seconds)

“Six inside-sales people, 12 hours a week on quotes, 46 weeks: about 3,300 hours, about €116,000 loaded. That data already lives in Business Central. We are paying people to re-type it. I am asking for a pilot to draft from the system, not for a new department.”

### What we are not claiming

Not that all 3,312 hours disappear. Humans still send. A cautious story is “return a fraction of the hours,” which is what the cost note uses (about 25% in the written analysis).

---

## How the five charts work as one story

1. We are **late** (chart 1).  
2. Lateness and mistakes show up as **conversion** (chart 2).  
3. The work is **eating selling time** (chart 3).  
4. Mistakes have a **volume and a euro tag** (chart 4).  
5. The **hours are already on payroll** (chart 5).  

Then the POC: CRONUS draft when the item exists; **refuse** when it does not. That is how we attack time and error without a black box.

If the 2 minutes run short: show **1, 3, and 5**. If they ask “is this our data?”: “Charts 1–3 industry; 4–5 a labelled model. The pilot puts your numbers on the same axes.”
