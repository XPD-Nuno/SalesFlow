# Charts documentation

**Tool:** Python 3, pandas, matplotlib, seaborn (`charts/generate_charts.py`).  
**Audience:** Chleo (CEO) and operations. Not a statistics seminar.

Regenerate:

```bash
pip install -r requirements.txt
python charts/generate_charts.py
```

Full speaking notes (what each chart must communicate): `charts/CHART_INTENT.md`.

## Chart 1 — `01_quote_speed_gap.png`

**Message:** The buyer’s decision window is about 4 hours; typical quoting still takes a day or more.

**Why Chleo cares:** Lost RFQs look like “price” problems and are often **timing** problems.

**Data:** `data/industry_benchmarks.csv` (GoAutonomous 2026, Brixon DACH 2026).

## Chart 2 — `02_quote_conversion_band.png`

**Message:** Published B2B quote-to-order conversion sits roughly in a 20–35% band; the top of the band is associated with speed and first-pass accuracy, not a smarter chatbot.

**Why Chleo cares:** A 3 percentage-point win-rate move on hundreds of RFQs is material at €120M scale — and must be **pilot-validated**.

**Data:** GoAutonomous conversion band; illustrative +3 pp is our scenario, not a guarantee.

## Chart 3 — `03_sales_time_split.png`

**Message:** Only about 29% of B2B rep time is selling; quoting assembly is a major slice of the rest in distribution.

**Why Chleo cares:** She is paying senior people to copy fields between BC and Outlook.

**Data:** McKinsey B2B sales time allocation as commonly cited. Company-specific time study is a pilot KPI.

## Chart 4 — `04_quote_error_volume.png`

**Message:** At 420 RFQs/month and a conservative 4% wrong-spec or wrong-stock rate, error volume is large even before brand damage.

**Why Chleo cares:** Thin distributive-trade margins (Eurostat 5.8% gross operating rate for the sector) do not absorb credits and reships.

**Data:** `company_scenario.csv` (labelled assumptions).

## Chart 5 — `05_quoting_capacity_cost.png`

**Message:** Six inside-sales people at 12 hours/week on quotes is thousands of hours and a six-figure loaded cost **already spent**.

**Why Chleo cares:** The POC does not need to “create” a new department; it needs to give those hours back with fewer errors.

**Data:** `company_scenario.csv`.

## What we are not charting yet

No vanity accuracy %. No cluttered dashboard. Interactive Tableau is a nice-to-have after these five are presentation-ready.
