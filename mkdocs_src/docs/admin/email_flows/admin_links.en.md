# 📨 Links Sent by an Administrator {: #admin-links }

An invitation or password-reset link created by an administrator can be sent by email, instead of being copied by hand.

Condition: email **Ready** and a usable `LIBREFOLIO_PUBLIC_URL` ([Emails with a Link](public_url.md#public-url)).
Then the invitation and password-reset dialogs of [Users & Invitations](../users/share_link.md#send-by-email) show **Send by email** under the link.

```mermaid
---
config:
  sequence:
    actorMargin: 20
    width: 120
    messageMargin: 20
---
sequenceDiagram
    participant A as Administrator
    participant F as Dialog
    participant L as LibreFolio
    A->>F: Invite, or<br>Password-reset link
    F-->>A: Link + Send by email
    A->>F: Send by email
    F->>L: Only the secret part
    Note over L: Email: link from<br>LIBREFOLIO_PUBLIC_URL
    L-->>F: Outcome
    F-->>A: Outcome
```

**The outcome**, shown in the dialog:

```mermaid
flowchart TD
    S["Send by email"] --> V{"Link valid?"}
    V -->|"expired, used<br>or revoked"| NO["Refused:<br>create a new one"]
    V -->|"yes"| P{"Email left?"}
    P -->|"no"| ERR["The reason<br>(Sending Errors)"]
    P -->|"yes"| OK["Sent to …<br>address and language"]
    classDef no fill:#b71c1c,stroke:#7f0000,color:#ffffff
    classDef ok fill:#2e7d32,stroke:#1b5e20,color:#ffffff
    class NO,ERR no
    class OK ok
```

| | Invitation | Password-reset link |
| --- | --- | --- |
| **Send to** | Starts with the address written in the invitation; you can change it. | No field: it goes to the address of its account. |
| **Language of the email** | Chosen in the dialog (table below); without a choice, the instance's **Default Language**. | The language of its account. |
| Content | Names you as the person who invites and says, when it is the case, that the new account will be an administrator. | — |
| Condition | — | Only while the account is active. |

| Language choice | Effect |
| --- | --- |
| **The instance's language** | The email is in the instance's **Default Language** ([Global Settings](../settings/index.md)). |
| English, Italiano, Français, Español | For someone who reads another one. |

The language of the email is the email's only: it does not become the language of the account the invitation creates.

To set the **Default Language** before an administrator has saved it, **in the `.env` file** (`en`, `it`, `fr` or `es`):

```bash
LIBREFOLIO_DEFAULT_LANGUAGE=it
```

See [Environment Variables](../configuration_accounts/sign_ups.md#accounts).

- **The link in the email starts with `LIBREFOLIO_PUBLIC_URL`**, whatever **Server address** the dialog shows: only the secret part of the link travels from the dialog. The dialog says so above the button.
- With a sign-in provider, the page of the password-reset link can also link the person's user there ([A Link to Get Back In](../users/reset_links.md#way-back)).
- Why an email did not go out: [Sending Errors](../email_troubleshooting/sending.md#sending-errors).
- Each email counts against the hourly limit.
