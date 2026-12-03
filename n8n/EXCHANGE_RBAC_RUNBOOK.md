# Exchange Application RBAC runbook (administrator)

Source of truth: [RBAC for Applications in Exchange Online](https://learn.microsoft.com/en-us/exchange/permissions-exo/application-rbac).

This runbook **does not revoke Entra permissions automatically**. After RBAC works, an administrator must review and remove unscoped Graph mail application permissions.

Target:

- Exchange role **Application Mail.ReadWrite** scoped to the QuoteGround shared mailbox only
- Exchange role **Application Mail.Send** scoped to the QuoteGround shared mailbox only
- No read or send as an unrelated mailbox

`n8n/exchange_app_rbac.ps1` is a commented template of the same commands.

## Required administrator roles

- **Exchange Administrator** (or Organization Management) to create Exchange service principal pointers, management scopes, and application role assignments
- **Cloud Application Administrator** or **Application Administrator** to grant/revoke Microsoft Graph **application** permissions and admin consent (Entra)
- Optional: **Global Reader** to inventory permissions without changing them

## Required PowerShell modules

```powershell
Install-Module ExchangeOnlineManagement -Scope CurrentUser
Install-Module Microsoft.Graph.Applications -Scope CurrentUser
```

## Values the administrator must supply

| Value | Example placeholder |
|---|---|
| Graph app **Application (client) ID** | `<GRAPH-APP-ID>` |
| Enterprise application **Object ID** (Entra **Enterprise applications**, not App registrations object id) | `<GRAPH-SP-OBJECT-ID>` |
| QuoteGround mailbox primary SMTP | from customer config, not from application source |
| Unrelated mailbox UPN for the negative test | a real mailbox the app must not access |

## Sequence (required)

1. Register the Exchange service principal pointer (`New-ServicePrincipal`).
2. Create the mailbox resource scope (`New-ManagementScope`).
3. Create the two scoped role assignments (`New-ManagementRoleAssignment`).
4. **Validate** Exchange `Test-ServicePrincipalAuthorization` (positive + negative).
5. **Validate** Graph: list one Inbox message on the QuoteGround mailbox (expect success); list/send on the unrelated mailbox (expect 403/404). Use `python poc/graph_scope_probe.py` (HTTP status only).
6. **Then** inventory tenant-wide Entra mail application permissions (commands below). Show the administrator the exact current grants.
7. **Only after** RBAC tests pass, the administrator **manually** removes unscoped Graph `Mail.Read` / `Mail.ReadWrite` / `Mail.Send` (and shared variants) so they cannot union-bypass the scope.

Do not skip step 6–7: Microsoft states Entra consents are **additive** with RBAC.

## Commands

```powershell
$AppId = "<GRAPH-APP-ID>"
$SpObjectId = "<GRAPH-SP-OBJECT-ID>"
$Mailbox = "<QUOTEGROUND-MAILBOX-SMTP>"
$OtherMailbox = "<UNRELATED-MAILBOX-UPN>"

Connect-ExchangeOnline
Connect-MgGraph -Scopes "Application.Read.All"  # inventory only; add Application.ReadWrite.All only if you will edit grants

New-ServicePrincipal -AppId $AppId -ObjectId $SpObjectId -DisplayName "QuoteGround Mail"

New-ManagementScope -Name "QuoteGroundMailbox" -RecipientRestrictionFilter "PrimarySmtpAddress -eq '$Mailbox'"

New-ManagementRoleAssignment -Name "QuoteGround-MailReadWrite" -Role "Application Mail.ReadWrite" -App $SpObjectId -CustomResourceScope "QuoteGroundMailbox"
New-ManagementRoleAssignment -Name "QuoteGround-MailSend" -Role "Application Mail.Send" -App $SpObjectId -CustomResourceScope "QuoteGroundMailbox"
```

Microsoft documents `-App` as Object ID, App ID, or display name of the Exchange service principal pointer.

## Positive access test

```powershell
Test-ServicePrincipalAuthorization -Identity $SpObjectId -Resource $Mailbox
```

Expect the Application Mail.ReadWrite and Application Mail.Send rows with **InScope = True** for the QuoteGround mailbox.

Graph: `GET /users/{QuoteGroundMailbox}/mailFolders/Inbox/messages?$top=1` using the app token should succeed **after** RBAC (and while Entra mail roles still exist, success does not prove scope).

## Negative access test

```powershell
Test-ServicePrincipalAuthorization -Identity $SpObjectId -Resource $OtherMailbox
```

Expect **InScope = False** (or no in-scope mail roles) for the unrelated mailbox.

Graph: `GET /users/{OtherMailbox}/messages?$top=1` and `POST /users/{OtherMailbox}/sendMail` must fail. `poc/graph_scope_probe.py` prints **status codes only**.

`Test-ServicePrincipalAuthorization` **excludes** permissions granted separately in Microsoft Entra ID. A Graph success on another mailbox while Exchange InScope is false means **unscoped Entra Mail.* is still present**.

## Tenant-wide Entra permissions that bypass mailbox RBAC

These **application** Graph permissions (tenant-wide) union with RBAC and allow mailbox access **outside** the management scope:

- `Mail.Read`
- `Mail.ReadWrite`
- `Mail.Send`
- Also treat as unscoped bypass if present: `Mail.ReadBasic`, `Mail.Read.Shared`, `Mail.ReadWrite.Shared`, `Mail.Send.Shared`

Do **not** grant `Directory.Read.All` for mail.

### Inventory (show before any removal)

```powershell
$sp = Get-MgServicePrincipal -Filter "appId eq '$AppId'"
Get-MgServicePrincipalAppRoleAssignment -ServicePrincipalId $sp.Id |
  Where-Object { $_.ResourceDisplayName -match 'Microsoft Graph' } |
  Select-Object AppRoleId, PrincipalDisplayName, ResourceDisplayName, Id
```

Map `AppRoleId` to names in Entra > App registration > API permissions, or:

```powershell
$graph = Get-MgServicePrincipal -Filter "appId eq '00000003-0000-0000-c000-000000000000'"
$graph.AppRoles | Where-Object { $_.Value -match '^Mail\.(Read|ReadWrite|Send)' } |
  Select-Object Value, Id, DisplayName
```

The administrator must confirm which assignment IDs will be removed **before** running `Remove-MgServicePrincipalAppRoleAssignment`.

## Rollback

```powershell
Remove-ManagementRoleAssignment -Identity "QuoteGround-MailReadWrite"
Remove-ManagementRoleAssignment -Identity "QuoteGround-MailSend"
Remove-ManagementScope -Identity "QuoteGroundMailbox"
Remove-ServicePrincipal -Identity $SpObjectId
```

Rollback does **not** restore Entra mail permissions that were removed manually.
