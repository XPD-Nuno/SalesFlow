# Live Business Central connection

This is a **template**. Change tenant and environment for any other BC sandbox or production. The quotation agent does not change.

## Current demo tenant (swap tenant + environment for other BC customers)

| Setting | Where it lives | Used for API? |
|---|---|---|
| Entra tenant ID | `BC_TENANT_ID` in local `.env` only | Yes |
| Environment | `BC_ENVIRONMENT` (often `Production` on a trial) | Yes |
| Company id | `BC_COMPANY_ID` in local `.env` only | Yes |
| Entra app name | Your app registration (client id/secret in `.env` only) | Yes |
| Session IDs and user telemetry from the BC About page | Do not store them in git | **No** |

Read-only check: `python poc/bc_probe.py`

API URL pattern:

`https://api.businesscentral.dynamics.com/v2.0/{tenant_id}/{environment}/api/v2.0/`

Then: `companies` → pick the company (often CRONUS on a demo) → `companies({id})/items`.

## Setup (already done on the demo tenant)

Entra app **BC Demo API**, application permission `API.ReadWrite.All` with admin consent, and the matching enabled app in BC. Keep `BC_CLIENT_ID` and `BC_CLIENT_SECRET` in `.env` only.

If the probe prints companies and items, the live connector works. n8n can later use the same URL instead of the CSV lookup. **Do not change the agent prompt.**

## n8n (optional next step)

HTTP Request, OAuth2 client credentials:

- Token URL: `https://login.microsoftonline.com/{BC_TENANT_ID}/oauth2/v2.0/token`
- Scope: `https://api.businesscentral.dynamics.com/.default`
- GET items: `{base}/companies({companyId})/items`
- GET company LCY: `{base}/companies({companyId})/generalLedgerSetup` (`$select=localCurrencyCode,localCurrencySymbol`)

Item `unitPrice` is a number only. Currency comes from G/L setup, not from a hardcoded USD/EUR in the workflow.

For another customer, change tenant, environment, and company id only.

## Fallback

n8n still uses `data/cronus_items.csv` until the HTTP lookup is switched over.
