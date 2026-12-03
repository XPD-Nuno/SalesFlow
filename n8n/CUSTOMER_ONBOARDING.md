# Rapid customer onboarding (pilot)

QuoteGround does not hard-code the customer organisation domain. Each customer supplies configuration; the app authorises the **authenticated Graph sender** against that customer’s Entra tenant and `QuoteGround-Senders`.

## Customer supplies (configuration only)

| Setting | Purpose |
|---|---|
| `GRAPH_TENANT_ID` | Customer Entra tenant (token audience). User lookup runs in this tenant. |
| `QUOTEGROUND_MAILBOX_ADDRESS` | QuoteGround shared mailbox SMTP |
| `QUOTEGROUND_AUTHORISED_GROUP_ID` | Object ID of security group `QuoteGround-Senders` |
| `QUOTEGROUND_INTERNAL_DOMAINS` | **Optional.** Extra SMTP-domain allowlist. Leave empty when Entra membership is sufficient. |
| `BC_TENANT_ID` / `BC_ENVIRONMENT` / company | Business Central environment (separate from Graph) |
| Graph app client id + secret or certificate | Mailbox Graph app in the **customer** tenant |

Policy: QuoteGround processes only authenticated internal users who are members of QuoteGround-Senders, either directly or through an approved nested group. External users and guest accounts must remain unauthorised for the pilot.

## Checklist

1. **Mailbox** — Create a shared mailbox (display name QuoteGround RFQ). Block direct sign-in. Disable external auto-forward and automatic replies.
2. **Group** — Create security group `QuoteGround-Senders` (assigned). Nested sales groups are allowed. Add only internal members. Do not add guests.
3. **Members** — Direct members and/or nested groups. Record the group **object ID**.
4. **Exchange delivery restriction (internal authenticated senders)** — Do not encode the customer domain in the app. In Exchange:
   - `Set-Mailbox -Identity <mailbox> -RequireSenderAuthenticationEnabled $true`
   - Mail flow rule: if the recipient is the QuoteGround mailbox **and** the sender is **outside the organization**, reject. That blocks anonymous and guest/external senders at the edge without listing domains in code.
5. **Application RBAC** — Follow `n8n/EXCHANGE_RBAC_RUNBOOK.md` (scope Mail.ReadWrite + Mail.Send to this mailbox). Inventory and then remove unscoped Entra `Mail.Read` / `Mail.ReadWrite` / `Mail.Send`.
6. **Graph directory (membership)** — Admin-consent **only** `User.ReadBasic.All` and `GroupMember.Read.All` on the mailbox app. See `n8n/GRAPH_PERMISSIONS.md`. Do not add `Directory.Read.All` unless a separate written decision requires it.
7. **App config** — Set tenant, mailbox, group id, Graph credentials, `QUOTEGROUND_AUTH_MODE=entra_group`, `QUOTEGROUND_MAILBOX_POLL=true`. Leave `QUOTEGROUND_INTERNAL_DOMAINS` empty unless the customer insists on an extra domain check.
8. **Tests**
   - Authorised internal member (direct) forwards an RFQ → internal draft to that sender only.
   - Authorised member via nested group → same.
   - Guest or `#EXT#` account → `sender_rejected`.
   - Unrelated mailbox Graph probe → non-success HTTP status only.
   - Customer addresses never appear in To, CC, or BCC.

Business Central item pictures are supporting context only; quotations still succeed if a picture is missing or fails.
