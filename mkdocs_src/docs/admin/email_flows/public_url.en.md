# 🌐 Emails with a Link {: #public-url }

An invitation or password-reset link sent by email is built **only** from `LIBREFOLIO_PUBLIC_URL`.
Never from the address the browser used, nor from anything else in a request.

```mermaid
flowchart TD
    REQ["Email with a link to send"] --> CHK{"LIBREFOLIO_PUBLIC_URL<br>set and valid?"}
    CHK -->|"no"| REF["Refused:<br>EMAIL_LINKS_UNAVAILABLE"]
    CHK -->|"yes"| BUILD["Link = LIBREFOLIO_PUBLIC_URL<br>+ page + secret part"]
    BROWSER["Browser address,<br>request data"] -. "never used" .-> BUILD
    BUILD --> MAIL["Email sent,<br>link works once"]
    classDef no fill:#b71c1c,stroke:#7f0000,color:#ffffff
    classDef ok fill:#2e7d32,stroke:#1b5e20,color:#ffffff
    class REF no
    class MAIL ok
```

The email names the instance, by the host of `LIBREFOLIO_PUBLIC_URL`, and says how long the link is valid.

```text
https://librefolio.example.com/reset-password#token=…
```

!!! info "🛡️ Why"

    Anyone can send LibreFolio a request that names another address.
    If the link were built from the request, a stranger could have LibreFolio email one of your users a real link
    to a site of theirs, and catch its secret part when the user opens it.

**Where to set it: LibreFolio's `.env` file.** The address your users open LibreFolio at:

```bash
LIBREFOLIO_PUBLIC_URL=https://librefolio.example.com
```

| Rule | Value |
| --- | --- |
| Scheme | `http://` or `https://`, then a host name |
| Forbidden | user name or password, `?` or `#`, spaces |

It is the same variable the command line puts in front of the links it prints: [Accounts and Sign-ups](../configuration_accounts/sign_ups.md#accounts).

**The «no» branch** of the diagram (variable missing, or an address that breaks these rules), besides the `EMAIL_LINKS_UNAVAILABLE` refusal:

- the test email still works;
- **Require Email Verification** cannot be turned on ([Email Verification](verification.md#verification));
- the links you copy, from the [command line](../cli_tools/index.md) for one, stay as they are.

**How long the links are valid**, written in the email:

| Link | Valid for |
| --- | --- |
| New invitation | 7 days |
| Password reset | 30 minutes |
| Verification | 24 hours |
| Setup of the initial administrator | 72 hours |

**The secret part** of the link comes after `#`: browsers never send it to the server, so it stays out of server and proxy logs.

**To check it:**

- With email **Ready**, Settings › Administration › Email shows a notice when `LIBREFOLIO_PUBLIC_URL` is not set or cannot be used, and the start log has a line ([What the Log Says](../email_troubleshooting/logs.md#logs)).
- Once it can be used, the tab shows the address and checks, from your browser, that this instance answers there: [The Address in Emailed Links](../email/email_tab.md#links-check).
- From anywhere, `/api/v1/system/instance` shows `"links": true` when both email and the address are fine.
