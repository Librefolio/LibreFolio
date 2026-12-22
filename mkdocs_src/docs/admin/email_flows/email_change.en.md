# ✉️ Changing an Email Address

## 📬 Verified Email Changes {: #email-change-verified }

With email working **and** a usable `LIBREFOLIO_PUBLIC_URL` ([Emails with a Link](public_url.md#public-url)) — the very condition that **Email** shows as «links ready» — a new address typed in [Profile](../../user/settings/profile/email-change.md#email-change-verified) does not change the account. The change waits for a link sent to the new address, and the account keeps its address and its sessions until it is clicked.

```mermaid
flowchart TD
    A["New address saved in Profile,<br>with the current password"] --> B{"Email and LIBREFOLIO_PUBLIC_URL<br>both usable?"}
    B -->|"no"| C["The address changes at once<br>(Email Address Changes, below)"]
    B -->|"yes"| D["Link of 24 hours to the NEW address,<br>notice to the old one"]
    D --> E{"The link opens: the page checks it,<br>before any click and without spending it"}
    E -->|"no longer valid"| X["Says why at once,<br>no Confirm button"]
    E -->|"not signed in"| F["Asks to sign in<br>with the account that asked"]
    E -->|"another account signed in"| H["Says the link is not that account's;<br>its button signs it out, then the sign-in"]
    F -->|"signed in, back on the page"| E
    H -->|"signed in, back on the page"| E
    E -->|"signed in to that account"| R["The Confirm button"]
    R -->|"click"| G["The address changes, verified;<br>this browser stays signed in,<br>the other sessions end"]
    classDef ok fill:#2e7d32,stroke:#1b5e20,color:#ffffff
    class G ok
```

The administrator sees the account marked **Email change pending** in the [Users](../users/index.md) tab, and can revoke the link. The emails of a **completed** change follow when the click confirms: see below.

### 📧 The Two Emails {: #change-emails }

A **confirmation** with the link to the new address, and a **notice** «a change was requested» to the address the account has now, sent after the answer. Both open with a plain «Hello,» and say nothing of the other address; the notice has no link.

The confirmation also writes the link out in full under its button, for mail programs that remove links from buttons.

### 🔗 The Link {: #change-link }

24 hours, once. It is replaced, never accumulated: a new request, a «Send again» or a cancellation leaves only the newest valid; a password change or reset, a deactivation or an administrator's revocation ([Account Links](../users/account_links.md#account-links)) ends it.

### 👤 Who Can Confirm {: #change-who-confirms }

Only the account that asked, signed in. As soon as the link opens, the page checks it without spending it:

- without that session, it asks to sign in;
- with another account's, it says the link is not that account's, never whose;
- a link that is no longer valid says why to anyone.

Only the click on **Confirm** changes anything, so a mail program that opens links by itself confirms nothing.

### 🚫 A Taken Address {: #change-taken-address }

Not reserved while it waits. If another account takes it first, the link stops working, and a «Send again» is refused. The page tells this one at the click on **Confirm**: the check on opening does not look at the address.

### 🚦 Limits {: #change-limits }

- **Per account**: 5 confirmation emails an hour, and «Send again» not within 60 seconds of the last one.
- **Per new mailbox**: 3 an hour, however the address is written ([Forgotten Passwords](forgot_password.md#forgot-password)).
- **Per old mailbox**: 3 notices «a change was requested» an hour, apart from the notices of a completed change.
- The [hourly limit](../email/index.md) of the instance.

Past a limit the request is refused (`429`, with the wait) and nothing is written.

### ⚠️ When the Email Does Not Go {: #change-email-fails }

The server's refusal or silence ends the request: the link is revoked and nothing waits (`502`); a spent limit is a `429`. **Never** a fallback to the immediate change: that would skip the check. Emails that did not go count for no limit.

### 🏢 The Owner of a Managed Instance {: #change-managed-owner }

Unchanged: it cannot change its address from Profile, and the host's change is confirmed with a link it receives at the new address, with no session needed ([Email Address Changes](#email-change-notice)).

If the email with that link did not go, or the link expired, whoever runs the server sends a new one with [`user owner-link`](../users/command_line/owner_link.md#owner-link). The link is never in the log.

---

## 🔔 Email Address Changes {: #email-change-notice }

When the email address of an account has changed, in [Profile](../../user/settings/profile/index.md), LibreFolio writes two short emails, in the account's language: a **notice** to the address the account had **before**, and a **confirmation** to the **new** address, which is now the account's. When the change waited for a [confirmation](#email-change-verified), these two go once it is clicked.

```mermaid
---
config:
  layout: elk
---
flowchart TD
    CH["Email address change<br>in Profile"] --> OK["The change goes through:<br>the answer never waits for the email"]
    OK --> CASE{"Only the capitals of the<br>letters A to Z changed?"}
    CASE -->|"yes: not a change"| SKIP["No notice"]
    CASE -->|"no"| LIM{"3 changes an hour<br>for the account past?"}
    LIM -->|"yes"| SKIP
    LIM -->|"no"| EN{"Email on?"}
    EN -->|"no"| LOG["Nothing: an information line<br>in the log, not a warning"]
    EN -->|"yes"| SEND["Notice to the old address,<br>in the account's language"]
    SEND --> NEW["Confirmation to the new address,<br>in the account's language"]
    classDef ok fill:#2e7d32,stroke:#1b5e20,color:#ffffff
    class SEND,NEW ok
```

| | The notice and the confirmation |
| --- | --- |
| **Recipients** | The notice to the old address, then the confirmation to the new one. Each goes on its own: if one cannot leave, the other still does, and neither undoes the change. |
| **What they do not say** | The notice shows nothing of the new address, not even the domain; the confirmation nothing of the old one. Neither has the username: both open with a plain «Hello,» ([Security Notes](../email_troubleshooting/security.md#security)). |
| **What the notice says** | That the address changed. If the owner did not make the change, someone may be using their account: they must change the password at once if they still can, and tell you. No link. |
| **What the confirmation says** | That this address is now the account's: it signs in with it and gets its emails there. Whoever has no account on the instance is told that someone typed the address by mistake, and to tell you. No link. |
| **Instance name** | The host of `LIBREFOLIO_PUBLIC_URL`, with its port if it has one, or «LibreFolio» when the variable is not set or cannot be used: with no link, the notice does not need it. |
| **Hourly limit** | Counts like any email. |
| **3 an hour per account and per mailbox** | 3 changes with emails an hour per account, and 3 emails an hour per mailbox, however its address is written ([Forgotten Passwords](forgot_password.md#forgot-password)). A mailbox past its limit gets nothing, the other address still gets its email. Without these limits, an account could point its email at any address and change it again, to make your instance write there. |
| **Capitals** | `Anna@example.com` for `anna@example.com` is no change of address: no email goes. Accented letters count as different: `Émile@example.com` for `émile@example.com` is a change, with its notice. |
