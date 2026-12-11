# 📧 Email

LibreFolio sends email through an SMTP server that you name in a few environment variables.
Email is **optional**: without it nothing changes, nothing is sent, and the invitation and
password-reset links are copied by hand.

What LibreFolio sends:

- **A test email**, which an administrator sends to their own address from
  **Settings › Administration › Email**.
- **The invitation and password-reset links created by an administrator**, with **Send by email** in
  their dialogs: [Links Sent by an Administrator](../email_flows/admin_links.md#admin-links).
- **A reset link for a forgotten password**, to whoever asks for one from the login page:
  [Forgotten Passwords](../email_flows/forgot_password.md#forgot-password).
- **The setup link of the initial administrator**, once, when LibreFolio creates that administrator
  from `LIBREFOLIO_ADMIN_EMAIL` and generates the link itself: [The Initial Administrator](../configuration_accounts/initial_admin.md#initial-admin).
- **A link to confirm the email address of a new account**, when **Require Email Verification** is
  on: [Email Verification](../email_flows/verification.md#verification).
- **A notice to the old address and a confirmation to the new one** when someone changes the email
  address of their account: [Email Address Changes](../email_flows/email_change.md#email-change-notice).

The emails with a link also need `LIBREFOLIO_PUBLIC_URL`: [Emails with a Link](../email_flows/public_url.md#public-url).

To set email up:

1. **In LibreFolio's `.env`**, section `# Email`: write the `LIBREFOLIO_SMTP_*` variables, at least the server and the
   sender, plus the login when the server asks for one. Copy the [example](examples.md#examples) of your case.
2. **In the same `.env`**, for the emails with a link: `LIBREFOLIO_PUBLIC_URL` ([Emails with a Link](../email_flows/public_url.md#public-url)).
3. **From a terminal**: restart LibreFolio. With Docker Compose, run `docker compose up -d`.
4. **In LibreFolio**, **Settings › Administration › Email**: the state reads **Ready**. Send yourself
   a [test email](email_tab.md#test-email).

!!! info "📚 This guide is split into several pages"

    This page sets email up: where the configuration lives and its variables. The rest of the guide:

    - [Examples by Server](examples.md): a Docker secret, a mail provider, Gmail, a local relay.
    - [The Email Tab](email_tab.md): the state, the address in emailed links and the test email.
    - [Email: Links and Messages](../email_flows/index.md): the emails with a link, forgotten passwords, their limits, email verification and the notice of an address change.
    - [Email: When It Does Not Work](../email_troubleshooting/index.md): the errors, what the log says and the security notes of the SMTP setup.

---

## 🔐 Where the Configuration Lives {: #where-it-lives }

**From environment variables only**, written in `.env` like the other [options](../configuration/index.md): `./dev.py` and
Docker Compose (`env_file: .env`) pass them to the server. The password also in a secret file.

- **Never stored.** It is not in the database, and a backup of LibreFolio does not contain it: keep your own copy of
  `.env` and of the password file.
- **Never shown.** No page of the interface shows the server, the port, the user, the sender or the password.
  [Settings › Administration › Email](email_tab.md#email-tab) says whether email works and, if not, which variable
  to fix; of the `LIBREFOLIO_SMTP_*` values, it shows only the hourly limit.
- **Public: only whether email is ready.** `/api/v1/system/instance`, readable by anyone who reaches the server,
  says `"available": true` when the state is **Ready** and `"links": true` when, on top of that, the emails can
  carry a link ([Emails with a Link](../email_flows/public_url.md#public-url)). Nothing else.
- **Restart after a change.** With Docker Compose, run `docker compose up -d`.

To turn email off: **in `.env`** remove `LIBREFOLIO_SMTP_HOST` or leave it empty, then restart. The other
variables can stay: without a server, LibreFolio ignores them.

---

## 📋 The Variables {: #variables }

**In `.env`**, section `# Email`. `.env.example` lists them, commented: copy the lines you need.

**Empty is the same as not set**: an empty value, or one of spaces only, counts as not set.

### `LIBREFOLIO_SMTP_HOST` {: #librefolio-smtp-host }

The SMTP server. Without it, email is off.

**Default**: not set: email off.

A host name, such as `smtp.example.com`, or an IP address, and nothing else: no `smtp://`, no `user@`, no `:587`, no
path. An IPv6 address without square brackets, such as `fd00::25`.

### `LIBREFOLIO_SMTP_TLS` {: #librefolio-smtp-tls }

How the connection to the server is encrypted. See [Encryption Modes](#encryption-modes).

**Default**: `starttls`.

`starttls`, `tls` or `none`, in capitals or not.

### `LIBREFOLIO_SMTP_PORT` {: #librefolio-smtp-port }

Set it only if the server uses a port other than the one of its mode.

**Default**: `587` with `starttls`, `465` with `tls`, `25` with `none`.

A whole number from 1 to 65535.

### `LIBREFOLIO_SMTP_USER` {: #librefolio-smtp-user }

The login of your account on the SMTP server.

**Default**: not set: no login.

**The login comes in pairs**: `LIBREFOLIO_SMTP_USER` together with a password, or neither of them for a server that
takes mail without a login.

### `LIBREFOLIO_SMTP_PASSWORD` {: #librefolio-smtp-password }

The password of that login, used exactly as written, spaces included. Or `LIBREFOLIO_SMTP_PASSWORD_FILE`: the path of
a file that holds it.

**Default**: not set.

**The password in a file**: `LIBREFOLIO_SMTP_PASSWORD_FILE` follows [Secrets in Files](../configuration_secrets/secrets.md#secret-files).
The password is the text of the file as it is, whatever characters it holds, without the line breaks at its
end.

Set only one of the two: if both are set, `LIBREFOLIO_SMTP_PASSWORD` wins, the file is ignored and the startup log
has a warning. Unlike `JWT_SECRET_FILE`, a password file that cannot be read does not stop the server: email stays
off until it is fixed.

### `LIBREFOLIO_SMTP_FROM` {: #librefolio-smtp-from }

The sender: an address, with or without a name, such as `LibreFolio <noreply@example.com>` or `noreply@example.com`.

**Default**: required with a server.

### `LIBREFOLIO_SMTP_REPLY_TO` {: #librefolio-smtp-reply-to }

The address replies go to.

**Default**: not set: replies go to the sender.

### `LIBREFOLIO_SMTP_MAX_PER_HOUR` {: #librefolio-smtp-max-per-hour }

How many emails LibreFolio may send in an hour, per server process.

**Default**: `50`.

A whole number, at least 1.

**The hourly limits count per server process**, over the last 60 minutes, in memory:
`LIBREFOLIO_SMTP_MAX_PER_HOUR` and `LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS` alike. A restart
starts again from zero.

`./dev.py server --workers 4` runs four processes, each with its own count:
the instance can send up to four times the limit ([Start the Server](../cli_tools/server.md#start-the-server)).
The Docker image runs a single process.

### `LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS` {: #librefolio-signup-emails-per-address }

How many registration emails one client address may trigger in an hour, per server process. Past the limit, new
accounts are created and wait, but their emails are held. See
[Limits of the Verification Emails](../email_flows/verification_limits.md#verification-limits).

**Default**: `20`.

A whole number, at least 1. Not an SMTP variable, but checked with them and read only when a server is set. It counts
like [`LIBREFOLIO_SMTP_MAX_PER_HOUR`](#librefolio-smtp-max-per-hour), per server process.

### 🔑 Encryption Modes {: #encryption-modes }

| `LIBREFOLIO_SMTP_TLS` | What it does | Usual port |
| --- | --- | --- |
| `starttls` (default) | Connects, then switches to encryption before sending anything. A server that does not offer it is refused: nothing goes out in clear. | 587 |
| `tls` | Encrypted from the first byte, also called SSL/TLS or SMTPS. | 465 |
| `none` | No encryption: messages, links and password travel in clear. Only for a relay on the same machine or on your local network. | 25 |

```mermaid
flowchart LR
    L[LibreFolio] -->|"starttls or tls"| S[SMTP server]
    L -.->|"none: in clear"| R[Relay on your network]
    S --> M[Mailboxes]
    R --> M
```

The mode protects only the hop from LibreFolio to the SMTP server: from there, delivery is the server's job.

- With `starttls` and `tls`, LibreFolio checks the server's certificate: it must be valid and issued for the
  name in `LIBREFOLIO_SMTP_HOST`. Write the name the certificate is issued for, usually not the IP address.
- The port follows the mode, not the other way around: `LIBREFOLIO_SMTP_PORT=465` alone keeps `starttls`, which a
  server on port 465 does not expect. For port 465, set `LIBREFOLIO_SMTP_TLS=tls`.

---

## 🔗 Related {: #related }

- 📄 **[Email: Links and Messages](../email_flows/index.md)** — Emails with a Link, Links Sent by an Administrator, Forgotten Passwords, …
- 📄 **[Email: When It Does Not Work](../email_troubleshooting/index.md)** — When It Does Not Work, Security Notes
- 📝 **[Configuration](../configuration/index.md)** — The `.env` file and its main options, and
  `LIBREFOLIO_PUBLIC_URL`
- 🔐 **[Configuration: Secrets and Plugin Settings](../configuration_secrets/index.md)** — Secrets in files,
  such as the SMTP password
- 🩺 **[Configuration: Checks and Protections](../configuration_security/index.md)** — The startup checks
- ⚙️ **[Global Settings](../settings/index.md)** — The **Require Email Verification** switch
- 👥 **[Users & Invitations](../users/index.md)** — Waiting accounts and how to let one in
- 🛠️ **[Command-Line Tools](../cli_tools/index.md)** — Invitation and password-reset links from the command
  line
- 🐳 **[Advanced Docker](../docker_advanced/index.md)** — The Compose file and the user that runs LibreFolio
  in the container
- 📂 **[Filesystem Structure](../filesystem.md)** — Where the log is kept
- 👤 **[Profile](../../user/settings/profile/index.md)** — The email address of your account
- 🧑‍💻 For developers: **[Email Service (SMTP)](../../developer/backend/email/index.md)** — How the service
  works inside
