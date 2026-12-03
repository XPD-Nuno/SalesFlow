# Exchange Online Application RBAC for QuoteGround (awaiting tenant admin)
#
# Current Microsoft-supported model:
# https://learn.microsoft.com/en-us/exchange/permissions-exo/application-rbac
#
# Full runbook (roles, sequence, inventory, rollback): n8n/EXCHANGE_RBAC_RUNBOOK.md
#
# Do not store secrets in this file. Fill placeholders, review, then uncomment.
#
# Sequence: register SP -> mailbox scope -> role assignments -> Test-ServicePrincipalAuthorization
# (positive and negative) -> Graph probes -> SHOW Entra Mail.* grants -> admin removes unscoped
# Mail.Read / Mail.ReadWrite / Mail.Send only after RBAC is proven.
# Entra tenant-wide Mail.Read / Mail.ReadWrite / Mail.Send UNION with RBAC and bypass mailbox scope.
#
# Required: Exchange Administrator; Entra Cloud Application Administrator for consent/removal.
# Module: ExchangeOnlineManagement; Microsoft.Graph.Applications for inventory.

# $AppId = "<GRAPH-APP-ID>"
# $SpObjectId = "<GRAPH-SP-OBJECT-ID>"  # Enterprise application object id
# $Mailbox = "<QUOTEGROUND-MAILBOX-SMTP>"
# $OtherMailbox = "<UNRELATED-MAILBOX-UPN>"

# Connect-ExchangeOnline
# New-ServicePrincipal -AppId $AppId -ObjectId $SpObjectId -DisplayName "QuoteGround Mail"
# New-ManagementScope -Name "QuoteGroundMailbox" -RecipientRestrictionFilter "PrimarySmtpAddress -eq '$Mailbox'"
# New-ManagementRoleAssignment -Name "QuoteGround-MailReadWrite" -Role "Application Mail.ReadWrite" -App $SpObjectId -CustomResourceScope "QuoteGroundMailbox"
# New-ManagementRoleAssignment -Name "QuoteGround-MailSend" -Role "Application Mail.Send" -App $SpObjectId -CustomResourceScope "QuoteGroundMailbox"
# Test-ServicePrincipalAuthorization -Identity $SpObjectId -Resource $Mailbox
# Test-ServicePrincipalAuthorization -Identity $SpObjectId -Resource $OtherMailbox

# Inventory Graph mail app roles (does not remove anything):
# Connect-MgGraph -Scopes "Application.Read.All"
# $sp = Get-MgServicePrincipal -Filter "appId eq '$AppId'"
# Get-MgServicePrincipalAppRoleAssignment -ServicePrincipalId $sp.Id

Write-Host "Commented template only. See n8n/EXCHANGE_RBAC_RUNBOOK.md. No permissions were changed."
