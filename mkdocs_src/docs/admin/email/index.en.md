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

    This page sets email up: where the configuration lives. The rest of the guide:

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

Each variable, its default and the values it accepts: [Configuration › Email](../configuration/email.md#email-variables).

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
