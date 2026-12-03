# First demo: Business Central CRONUS

The Microsoft demonstration company is **CRONUS** (not “Cronos”). In BC it appears as **CRONUS International Ltd.**, **CRONUS US**, or a localised **CRONUS AG** — same idea: a fictitious firm with Item Cards, inventory, and sales quotes so you can demo without Chleo’s live tenant.

## How this fits the capstone story

| Layer | What we tell Chleo |
|---|---|
| Industry pitch | Mid-market **electrical / MRO wholesale** (~280 people) |
| First technical demo | **CRONUS** sandbox — the standard BC database every consultant already knows |
| Why CRONUS first | Same objects we will use in production: Item, Inventory, Unit Price, later Sales Quote. No customer PII. |
| What is not claimed | CRONUS furniture/bikes are not Chleo’s catalogue. They prove the **connector**, not the vertical assortment. |

API shape (Business Central API v2.0):

`GET …/api/v2.0/companies({id})/items`

Example item from Microsoft Learn: number `1896-S`, displayName `ATHENS Desk`, `unitPrice`, `inventory`.

Docs: https://learn.microsoft.com/en-us/dynamics365/business-central/dev-itpro/api-reference/v2.0/api/dynamics_item_get

## Round 1 (now)

`data/cronus_items.csv` is a **CRONUS-shaped extract** (public demo item numbers such as 1896-S ATHENS Desk, 1900-S PARIS Guest Chair, 1000 Bicycle). Figures are typical demo values until you pull a live sandbox.

```bash
# default
python poc/run_eval.py

# electrical / MRO set (sector eval, already scored)
set EVAL_SET=mro
python poc/run_eval.py
```

n8n: import `n8n/archive/workflow.json` (CRONUS lookup). MRO workflow: `n8n/archive/workflow_mro.json`.

## Live sandbox (this project)

See `n8n/BC_CONNECTION.md`. Put the tenant id and environment name in local `.env` (`BC_TENANT_ID`, `BC_ENVIRONMENT`). Probe: `python poc/bc_probe.py`.

## Next: live CRONUS tenant

1. Start a [Business Central trial](https://www.microsoft.com/en-gb/dynamics-365/products/business-central) (sandbox includes CRONUS).
2. Confirm company name contains **CRONUS** (Companies page).
3. Enable APIs for the environment.
4. App registration in Entra ID with Business Central API permission; client credentials or delegated auth.
5. n8n **HTTP Request** (or Python `poc/bc_cronus_client.py` when wired):
   - `GET https://api.businesscentral.dynamics.com/v2.0/{tenant}/{environment}/api/v2.0/companies`
   - Pick the CRONUS `id`
   - `GET …/companies({id})/items` → map `number`, `displayName`, `unitPrice`, `inventory` into the connector contract
6. Replace the CSV lookup node with that HTTP call. **Do not change the agent prompt.**

Until OAuth is in `.env`, the CSV is the honest demo: CRONUS item numbers, BC field names, no fake live tenant.
