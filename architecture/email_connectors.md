# Email connectors and future portability

QuoteGround **core** (classify, extract, live BC, compose) must not import Microsoft Graph.

| Port | Microsoft pilot | Future non-M365 |
|---|---|---|
| `EmailReceiver` | Graph `/users/{mailbox}/messages` | IMAP (searches UNSEEN; weaker authenticated-sender guarantees) |
| `EmailSender` | Graph `sendMail` from the shared mailbox | SMTP (SPF/DKIM/DMARC, reputation, hosting) |
| `AuthorisationProvider` | Entra security group + `checkMemberGroups` | Keycloak / LDAP group; still fail closed |

## Why Microsoft for this pilot

Security, deliverability, audit, and identity already sit in the customer’s Microsoft 365 tenant. IMAP+SMTP+Keycloak can match **function** but not the same operational package without extra hosting, spam reputation, and a weaker binding between “From” and the authenticated account.

Do not choose IMAP/SMTP only to avoid licence cost.

## Current Microsoft model (implemented in code; tenant admin still required)

- **Auth:** app-only client credentials (`GRAPH_*`), scope `https://graph.microsoft.com/.default`.
- **Mailbox restriction:** Exchange **RBAC for Applications** (not legacy Application Access Policies). See `n8n/exchange_app_rbac.ps1`.
- **Who may submit RFQs:** Entra security group `QuoteGround-Senders`, identified by `QUOTEGROUND_AUTHORISED_GROUP_ID`. Membership may be **direct or nested**. Graph `checkMemberGroups` is transitive. Guests (`#EXT#`) are rejected. Mail-enabled security groups are unnecessary for this authorisation check.

Static `QUOTEGROUND_APPROVED_SENDERS` is **test/harness only** (`QUOTEGROUND_AUTH_MODE=static`).

## IMAP/SMTP limitations (documented, not built)

- IMAP typically authenticates the **mailbox**, not the original forwarder, unless you parse authenticated headers (`Authentication-Results`) carefully.
- SMTP send-as the shared mailbox needs SPF alignment.
- Duplicate ids may be IMAP UIDs (folder-local) rather than internet message ids.
- GDPR: another processor if hosted by a third party.

Implement a second connector only when a non-Microsoft customer is in scope.
