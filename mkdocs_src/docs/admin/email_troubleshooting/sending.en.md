# 📤 Sending Errors {: #sending-errors }

The test email, in **Settings › Administration › Email**, says why it did not go out.
The server's exact reply is in the log ([What the Log Says](logs.md#logs)).

An email goes through these steps, and the first one that goes wrong gives the code:

```mermaid
flowchart LR
    C["Connect<br>CONNECTION_FAILED"] --> T["Encryption<br>TLS_FAILED"]
    T --> A["Login<br>AUTH_FAILED"]
    A --> S["Sender<br>SENDER_REFUSED"]
    S --> R["Recipient<br>RECIPIENT_REFUSED"]
    R --> M["Message<br>SEND_FAILED"]
```

So the code also says how far LibreFolio got: with `TLS_FAILED` the server was reached. `TIMEOUT` can come at any
step.

| What you see (test email) | Code | Why | What to do — where |
| --- | --- | --- | --- |
| LibreFolio cannot reach the SMTP server… | `CONNECTION_FAILED` | Server name, port or firewall. The name counts from where LibreFolio runs: in a container, `localhost` is the container itself | **`.env`**: `LIBREFOLIO_SMTP_HOST`, `LIBREFOLIO_SMTP_PORT`. **Network**: a firewall that refuses the connection. |
| The secure connection failed… | `TLS_FAILED` | Mode and port do not go together; with `starttls` the server does not offer encryption; certificate not valid or not issued for the name in `LIBREFOLIO_SMTP_HOST` (self-signed, or an IP instead of the name, fails) | **`.env`**: `starttls` with 587, `tls` with 465; in `LIBREFOLIO_SMTP_HOST` the name of the certificate. **SMTP server**: a valid certificate. |
| The SMTP server refused the login… | `AUTH_FAILED` | Wrong user or password. A server without login refuses the login | **`.env`**: user and password; with a provider, an app password. Server without login: remove both. |
| The SMTP server refused the sender address… | `SENDER_REFUSED` | The server accepts only the addresses your account may send with. Without a user, it may still require a login | **`.env`**: in `LIBREFOLIO_SMTP_FROM` one of those addresses, or add the login. |
| The SMTP server refused your address. | `RECIPIENT_REFUSED` | The email of your account. Without a login, a server may refuse to relay to other domains: the reply in the log says so | **Interface**: your address in [Profile](../../user/settings/profile/index.md). **SMTP server**: the relay. |
| The SMTP server did not answer in time. | `TIMEOUT` | Beyond the 20 seconds LibreFolio waits for each step: a firewall that drops the connection without refusing it, or `starttls` on port 465 | **`.env`**: the mode/port pair. **Network**: the firewall. |
| The SMTP server did not take the message. | `SEND_FAILED` | The server refused the message itself. Non-ASCII letters before the `@`, such as `zoë@example.com`, need SMTPUTF8: without it, the email never leaves LibreFolio and the log reports `SMTPNotSupportedError` | **Log**: the server's reply says why. **SMTP server**: SMTPUTF8, or an ASCII address. |
| The hourly limit of … emails is reached… (state), or The hourly email limit is reached: try again in … min. (test) | `EMAIL_RATE_LIMITED` | Maximum of the hour reached | Wait the minutes shown. For more, **`.env`**: raise `LIBREFOLIO_SMTP_MAX_PER_HOUR` and restart. |
| Email is off or not working on this instance. | `EMAIL_UNAVAILABLE` | Configuration changed since you loaded the tab, for example after a restart | **Interface**: reload the tab: it shows the state and its problem. |
| The address of your account is not a valid email address. | `EMAIL_RECIPIENT_INVALID` | The email of your account | **Interface**: correct it in [Profile](../../user/settings/profile/index.md). |
| The test email could not be sent. | — | No known answer, for example a network error | Reload the page and look at the **log**. |
| Test email sent to your address…, but nothing arrives | — | The server accepted: from there, delivery is its job. A sender on a domain that does not authorize that server may be rejected or end up in spam along the way | Spam folder, then the **logs of the server or of the provider**. |

**The state of email could not be read.**: the tab did not reach the server. Reload; if it persists, look at the log.

**Send by email**, in the invitation and reset dialogs, says why a link did not go out:

| What you see (dialog) | Code | Why | What to do — where |
| --- | --- | --- | --- |
| Email is off or not working on this instance. | `EMAIL_UNAVAILABLE` | Configuration changed since you opened the dialog, for example after a restart | **Interface**: [Settings › Administration › Email](../email/email_tab.md#email-tab). |
| Emails cannot carry links: LIBREFOLIO_PUBLIC_URL is not set, or cannot start a link. | `EMAIL_LINKS_UNAVAILABLE` | The start of the links is missing | **`.env`**: set `LIBREFOLIO_PUBLIC_URL`, then restart ([Emails with a Link](../email_flows/public_url.md#public-url)). |
| This link no longer works: create a new one. | `EMAIL_LINK_INVALID` | Link expired, used or revoked | **Interface**: create a new link and send that one. |
| The account is not active: activate it before sending it a reset link. | `EMAIL_ACCOUNT_INACTIVE` | Deactivated account | **Interface**: **Reactivate** in [Users & Invitations](../users/accounts.md#actions); or **command line**: `user activate` ([CLI](../cli_tools/index.md)). Then send the link again. |
| Enter the address to send the invitation to. | `EMAIL_RECIPIENT_REQUIRED` | The invitation holds no address | **Interface**: type one in **Send to**. |
| This is not one valid email address. | `EMAIL_RECIPIENT_INVALID` | Invalid address. For a reset, it is the account's own | **Interface**: correct **Send to**. For the reset, copy the link instead. |
| The hourly email limit is reached: try again in … min. | `EMAIL_RATE_LIMITED` | Maximum of the hour reached | Wait the minutes shown. For more, **`.env`**: raise `LIBREFOLIO_SMTP_MAX_PER_HOUR` and restart. |
| The SMTP server refused the recipient's address. | `RECIPIENT_REFUSED` | The address of the link: **Send to** for an invitation, the account's email for a reset. Without a login, a server may refuse to relay to other domains | **Interface**: the address. **Log**: the server's reply. **SMTP server**: the relay. |
| The other messages of the test email | `CONNECTION_FAILED`, `TLS_FAILED`, `AUTH_FAILED`, … | As in the table above | As in the table above. |
| The email could not be sent. | — | No known answer, for example a network error | Reload the page and look at the **log**. |

`EMAIL_RECIPIENT_NOT_ALLOWED` (another address for a reset link) comes only from the API: the dialog never returns it.
