# Graph permissions for QuoteGround membership

Verified against Microsoft Graph v1.0 `directoryObject: checkMemberGroups` (2026-09-30):
https://learn.microsoft.com/en-us/graph/api/directoryobject-checkmembergroups?view=graph-rest-1.0

QuoteGround uses **app-only** client credentials (`https://graph.microsoft.com/.default`) and does **not** call `/me/checkMemberGroups` (application permissions are not supported on `/me`).

## Exact calls in code (`poc/authz.py` via `poc/graph_mail.py`)

1. Resolve the authenticated sender in the **connected customer tenant** (`GRAPH_TENANT_ID`):

```http
GET https://graph.microsoft.com/v1.0/users/{userPrincipalName}?$select=id,mail,userPrincipalName
Authorization: Bearer {app-only token}
```

`$select` is limited to properties available with `User.ReadBasic.All`. The code does **not** request `accountEnabled` or `userType` (those need `User.Read.All` / `Directory.Read.All`). Guests are rejected when `#EXT#` appears in the UPN or sender address.

2. Transitive membership in `QuoteGround-Senders` (`QUOTEGROUND_AUTHORISED_GROUP_ID`):

```http
POST https://graph.microsoft.com/v1.0/users/{id}/checkMemberGroups
Authorization: Bearer {app-only token}
Content-Type: application/json

{"groupIds":["<QuoteGround-Senders object id>"]}
```

The function is **transitive** (direct member or nested group). Response `200` with `value` containing group IDs the user belongs to (from the requested list, max 20).

## App-only support

| Endpoint | App-only |
|---|---|
| `POST /users/{id}/checkMemberGroups` | Yes |
| `POST /me/checkMemberGroups` | No |
| `POST /directoryObjects/{id}/checkMemberGroups` | Yes, but **least privileged application permission is `Directory.Read.All`** |

**Decision:** keep `POST /users/{id}/checkMemberGroups`. Do **not** switch to `/directoryObjects/{id}/checkMemberGroups` (broader directory permission). Do **not** use `GET /users/{id}/memberOf` (direct membership only) or `GET /users/{id}/transitiveMemberOf` (returns the whole graph of groups; typically `Directory.Read.All` / `GroupMember.Read.All` with a much larger result set).

## Least-privileged application permissions (membership)

Microsoft documents **application least privileged** for “group memberships for other users” as:

**`User.ReadBasic.All` and `GroupMember.Read.All`**

Higher-privileged alternatives include `User.Read.All` and `Group.Read.All` combinations, and **`Directory.Read.All`**.

**`Directory.Read.All` is not required** for this design and must not be granted automatically.

Administrator consent: both application permissions require **admin consent** on the Graph mailbox app in the **customer** tenant.

## Mail Graph permissions (separate app roles)

Mailbox read/send must **not** rely on tenant-wide Entra `Mail.Read` / `Mail.ReadWrite` / `Mail.Send`. Those union with Exchange Application RBAC and bypass mailbox scope. See `n8n/EXCHANGE_RBAC_RUNBOOK.md`.
