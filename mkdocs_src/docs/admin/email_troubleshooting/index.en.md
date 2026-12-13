# 🛠️ Email: When It Does Not Work

Diagnosis page: emails do not go out.
For every error you find **what you see**, **why** and **what to do**, with the place where you act.

How to set email up and its test email: [Email](../email/index.md).
The messages LibreFolio sends: [Email: Links and Messages](../email_flows/index.md).

---

## 🛠️ When It Does Not Work {: #troubleshooting }

Two kinds of problem:

| What you see | Why | Where to look |
| --- | --- | --- |
| State **Not working** as soon as you open the **Email** tab | A variable LibreFolio cannot use | [Configuration Problems](configuration.md#configuration-problems) |
| The error shows only when you send an email | The SMTP server refuses the email or does not answer | [Sending Errors](sending.md#sending-errors) |

A configuration that cannot be used turns only email off: the server starts as usual and everything else works.

Where you act, in the tables of this page:

| Where | What | Afterwards |
| --- | --- | --- |
| **`.env`** — LibreFolio's `.env` file ([where it lives](../email/index.md#where-it-lives)) | The `LIBREFOLIO_SMTP_…` variables and `LIBREFOLIO_PUBLIC_URL` | Restart LibreFolio. With Docker Compose, run `docker compose up -d`. |
| **SMTP server** — the server or the provider | Login, allowed senders, certificate, relay | Try the test email again. |
| **Interface** — **Settings › Administration › Email**, [Profile](../../user/settings/profile/index.md), [Users & Invitations](../users/accounts.md#actions) | State, test email, your address, the accounts | No restart. |
| **Log** | The server's exact reply and the code | [What the Log Says](logs.md#logs): where to read it. |

---

## 🔗 Related {: #related }

- 📄 **[Email](../email/index.md)** — Where the Configuration Lives, The Variables, Examples, …
- 📄 **[Email: Links and Messages](../email_flows/index.md)** — Emails with a Link, Links Sent by an Administrator, Forgotten Passwords, …
