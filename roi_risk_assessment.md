# ROI and risk assessment (Round 2)

Consulting estimates for **Chleo’s labelled scenario**, not audited accounts. Industry charts (speed, conversion, selling time) stay directional. **Time returned is not cash until payroll actually changes.** Win-rate lift is **€0** until a pilot measures it.

Sources: `cost_estimation/cost_analysis.md`, `data/company_scenario.csv`.

## One-time implementation

Midpoint **€45,000** (range ~€29k–€61k) to a 60-day pilot-ready build. Includes discovery, n8n/MVP, eval, HITL, compliance pack, 15% contingency.

## Recurring operating cost

**€400 / month** (~€4,800 / year): LLM, n8n, tracing. Inside-sales review time is already paid.

## Benefits (assumptions)

| Benefit | Annual illustration | Treatment |
|---|---:|---|
| 25% of 3,312 quoting hours × €35 | €28,980 | Time capacity, not guaranteed cash |
| 25% of €171,360 error scenario | €42,840 | Only if 4% error and €850/wrong order are true |
| Win-rate +3 pp | €0 in the case | Explicitly excluded |

## 12-month ROI

**Case A — time only (CEO-safe):**  
Value €28,980 − cost €45,000 − opex €4,800 = **−€20,820**. ROI on spend **negative**.

**Case B — time + 25% of error scenario (must be validated):**  
Value €71,820 − €49,800 = **+€22,020**. ROI ≈ **44%**. Sensitive to the 4% / €850 assumptions.

## 36-month ROI

**Case A:** value €86,940 − €45,000 − €14,400 = **+€27,540**. ROI ≈ **46%** on €59,400 total spend.

**Case B:** value €215,460 − €59,400 = **+€156,060**. Do not present Case B as a promise.

## Break-even (Case A)

Net monthly time value ≈ (€28,980 / 12) − €400 ≈ **€2,015**. Payback of €45,000 ≈ **22 months** if the 25% hour-return is real.

## Sensitivity

| If this is wrong | Effect |
|---|---|
| Hours/week quoting = 6 not 12 | Time case halves |
| Error rate 1% not 4% | Case B almost vanishes |
| Adoption 10% of RFQs | Stretch payback well past 36 months |
| Live BC project labour higher | Upfront moves toward the €61k high |

## Risk register (≥6)

| ID | Risk | Cause | Consequence | L | I | Mitigation | Owner | Remaining | Evidence / control |
|---|---|---|---|---|---|---|---|---|---|
| R1 | Hallucinated spec or SKU | Model helpfulness | Wrong shipment, liability | H | H | Retrieve-only; refuse empty; C2 tests | Product / sales | Residual on unseen RFQs | RFQ-02/05; LangSmith scorer |
| R2 | Stale or wrong stock | API lag, wrong company | Over-commit inventory | M | H | Live Item `inventory`; timestamp in logs | Ops / IT | Cache/eventual consistency | Targeted GET; no invented stock |
| R3 | Quote sent without review | Over-automation | Binding bad quote | M | H | No send API; UI warning | Sales manager | User can still paste/send | `auto_send: false` |
| R4 | Personal data in prompts | RFQ emails | GDPR incident | M | H | Class: synthetic aliases; production minimise | DPO / consultant | Residual if users paste PII | gdpr_documentation.md |
| R5 | OAuth / permission failure | Secret expiry, app disabled | No quote; sales works in BC | M | M | Probe; credential rotation; technical_failure mail to sales rep | IT | Residual downtime | `bc_probe.py`; **no CSV** |
| R6 | AI Act mis-classification | Scope creep to credit/eligibility | Wrong obligations | L | H | Draft-only; no customer scoring | Legal review | If chatbot added, reclassify | eu_ai_act_compliance.md |
| R7 | Low adoption | Trust, extra clicks | No time benefit | M | M | One family, one pod, champion | Sales | Pilot may FAIL | Pilot exit criteria |
| R8 | Prompt injection via RFQ | Attacker text | Tool misuse | M | M | No write tools; retrieve allowlist | Engineering | Residual | No POST to BC from agent |
| R9 | Tenant-wide Graph Mail.* | Entra consent left unscoped | App can read other mailboxes | M | H | Exchange Application RBAC; remove Entra Mail.* | Tenant admin | Until RBAC applied | n8n/MAILBOX.md |

Likelihood/impact: H high, M medium, L low. This is not a quantitative VaR model.
