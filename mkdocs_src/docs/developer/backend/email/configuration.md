# ⚙️ Email Configuration and Checks

Email reads the environment variables below through the accessors of `backend/app/config/email.py`. This page lists them,
the three states they give email (off, usable, unusable), and the three configuration checks of
`services/email/checks.py` that report a problem at startup and in the Email tab. The administrator's list, with each
variable's default and the values it accepts: [Configuration › Email](../../../admin/configuration/email.md#email-variables).

---

## ⚙️ Configuration {: #configuration }

### 📋 The Variables

| Variable | Unset or blank | Accepted | Code when unusable |
|----------|----------------|----------|--------------------|
| `LIBREFOLIO_SMTP_HOST` | Email off | A host name or an IP address, IPv6 without brackets: letters, digits, `.`, `-`, `_` and `:`; no scheme, user, port, path, bracket or space | `SMTP_HOST_INVALID` |
| `LIBREFOLIO_SMTP_TLS` | `starttls` | `starttls`, `tls` or `none`, in any case | `SMTP_TLS_INVALID` |
| `LIBREFOLIO_SMTP_PORT` | The port of the mode: 587 (`starttls`), 465 (`tls`), 25 (`none`) | ASCII digits, 1–65535 | `SMTP_PORT_INVALID` |
| `LIBREFOLIO_SMTP_USER` | No authentication | Any text, stripped | `SMTP_CREDENTIALS_INCOMPLETE` without a password |
| `LIBREFOLIO_SMTP_PASSWORD`, or `LIBREFOLIO_SMTP_PASSWORD_FILE` | No password | `env_secret("LIBREFOLIO_SMTP_PASSWORD")`: the value as written, otherwise the content of the file | `SMTP_PASSWORD_UNREADABLE` (a `_FILE` that cannot give it); `SMTP_CREDENTIALS_INCOMPLETE` without a user |
| `LIBREFOLIO_SMTP_FROM` | Required with a host | One mailbox: `Name <address>` or `address` | `SMTP_FROM_MISSING`, `SMTP_FROM_INVALID` |
| `LIBREFOLIO_SMTP_REPLY_TO` | Replies go to the sender | One mailbox | `SMTP_REPLY_TO_INVALID` |
| `LIBREFOLIO_SMTP_MAX_PER_HOUR` | 50 | ASCII digits, at least 1 | `SMTP_MAX_PER_HOUR_INVALID` |
| `LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS` | 20 | ASCII digits, at least 1 | `SIGNUP_EMAILS_PER_ADDRESS_INVALID` |

- **One variable is not an SMTP one.** `LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS` (`signup_emails_per_address()`, the
  limit of the registration emails per client address) does not start with `SMTP_ENV_PREFIX`. `email_config_state()`
  validates it with the others, only while a host is set: a bad value makes email unusable.
  `delivery.address_budget_limit()` reads it again at every request.
- **Blank is unset**, and values are stripped — except the password, which `env_secret()` takes as written, spaces
  included ([Secrets from Files](../../architecture/security/secrets.md#secrets-from-files)).
- **The modes**: `starttls` upgrades a plain connection before anything else is sent and refuses to go on without the
  upgrade; `tls` is TLS from the first byte (SMTPS); `none` sends in clear, meant for a relay on the same machine or
  the local network (the [encryption check](#configuration-checks) warns otherwise).
- **ASCII digits** is literal: a sign, a decimal, `2_525` or fullwidth digits, all of which `int()` would take, are
  refused.
- **A mailbox** is exactly one address, with a non-empty local part and domain and no whitespace inside; a comma
  inside a quoted display name belongs to the name. A CR or LF anywhere in the raw value is refused, even where
  stripping would remove it: no header injection reaches a message.
- **The `:` of the host** is there for IPv6 literals written without brackets (`::1`, `fd00::25`); `[::1]` is refused.
  A value with exactly one colon, such as `smtp.example.com:587`, is a name with its port and is refused, with a
  message saying that the port goes in `LIBREFOLIO_SMTP_PORT`: an IPv6 address always has at least two colons.

### 🧾 `EmailConfigError`

`EmailConfigError` is a `ValueError` with two attributes, `variable` and `code`. Its message is
`<VARIABLE>: <rule>`, for example `LIBREFOLIO_SMTP_PORT: expected a whole number from 1 to 65535`: it never holds the
value of a variable, so never a secret.

The accessors raise it for the seven `*_INVALID` codes. The other three codes combine several variables, so
`email_config_state()` decides them: `SMTP_PASSWORD_UNREADABLE`, `SMTP_CREDENTIALS_INCOMPLETE` and `SMTP_FROM_MISSING`.

### 🔌 Email Off, Usable or Unusable {: #config-state }

`email_config_state()` (in `delivery.py`) reads every variable through its accessor and **never raises**. It returns a
frozen `EmailConfigState`:

| State | `configured` | `problem`, `variable` | `server`, `sender`, `reply_to`, `max_per_hour` | `usable` |
|-------|--------------|-----------------------|-----------------------------------------------|----------|
| Off: no host | `False` | `None` | Unset; `max_per_hour` 50 | `False` |
| Unusable | `True` | The code and the variable at fault | Unset; `max_per_hour` 50 | `False` |
| Usable | `True` | `None` | The `SmtpServer`, the two mailboxes as `(display name, address)`, the hourly limit | `True` |

The first fault wins, in this order:

1. the host;
2. the TLS mode, the port, the user, the password, the sender, the Reply-To, the hourly limit and the per-address
   limit (an `EmailConfigError`, or a `SecretFileError` reported as `SMTP_PASSWORD_UNREADABLE` on
   `LIBREFOLIO_SMTP_PASSWORD_FILE`);
3. the credentials, which come in pairs: `SMTP_CREDENTIALS_INCOMPLETE` on whichever of `LIBREFOLIO_SMTP_USER` and
   `LIBREFOLIO_SMTP_PASSWORD` is set without the other;
4. the sender (`SMTP_FROM_MISSING`).

An unusable value **turns email off**: `send_email()` raises `EmailUnavailableError` with the problem code, and the
check `email.smtp` reports an `error`.

The fault is logged **once per process**. `_report_invalid()` is a `functools.cache` keyed by `variable`, `problem` and
`reason`, so the event `Email configuration cannot be used: email stays off` appears the first time a fault is read,
not at every send. A different reason is new information and is logged again, such as a password file that was missing
and is then empty.

The `reason` is the accessor's message or the `SecretFileError` message, which names the variable and the path of the
file, never its content: no secret reaches the log.

The server starts either way. The startup audit reads the configuration at every start of every process, through the
[configuration checks](#configuration-checks): an unusable value is logged there, first by `_report_invalid()`, then as
the `email.smtp` error of the audit. `log_configuration_audit()` never stops a start for email, only for the platform's
own secrets and settings ([Configuration Checks](../../architecture/security/configuration-checks.md#configuration-checks)).

---

## 🩺 Configuration Checks (`checks.py`) {: #configuration-checks }

The email section has three checks in the shape of the platform's `ConfigCheck`
([Configuration Checks](../../architecture/security/configuration-checks.md#configuration-checks)). They read the configuration through
`email_config_state()`, and `links_state()` for the third; they change nothing, never raise and never put a secret in
their result.

| `check_id` | Severity | `i18n_key` | When |
|------------|----------|------------|------|
| `email.smtp` | `ok` | `email.checks.smtp.off` | No host: email is optional |
| `email.smtp` | `ok` | `email.checks.smtp.ok` | The configuration is usable |
| `email.smtp` | `error` | `email.checks.smtp.invalid` | A value cannot be used: `detail` is `{"problem": <code>, "variable": <name>}`; the summary names the variable and says that email stays off |
| `email.smtp_encryption` | `ok` | `email.checks.smtpEncryption.ok` | Email is not usable, or the mode is `starttls` or `tls` |
| `email.smtp_encryption` | `ok` | `email.checks.smtpEncryption.localPlain` | `none` towards a local host |
| `email.smtp_encryption` | `warning` | `email.checks.smtpEncryption.plain` | `none` towards any other host: emails, their links and the SMTP password travel unencrypted. Empty `detail` |
| `email.links` | `ok` | `email.checks.links.ok` | Email is not usable (off included), or `LIBREFOLIO_PUBLIC_URL` is ready |
| `email.links` | `info` | `email.checks.links.missing` | Email is usable and `LIBREFOLIO_PUBLIC_URL` is not set: no email with a link can go out. Empty `detail` |
| `email.links` | `warning` | `email.checks.links.invalid` | Email is usable and [`_usable_base()`](flows.md#links) refuses `LIBREFOLIO_PUBLIC_URL`. Empty `detail` |

**What counts as local** (`_host_is_local()`):

- an IP address that `classify_ip()` (`backend/app/utils/runtime/network.py`) classes as `loopback` (127.0.0.0/8,
  `::1`), `lan` (the private, link-local and unique-local ranges) or `vpn` (100.64.0.0/10 and Tailscale's
  `fd7a:115c:a1e0::/48`);
- a name that is `localhost`, has a single label (a Docker service such as `postfix`, a host of the LAN) or ends with
  `.localhost`, `.local`, `.lan`, `.home.arpa` or `.internal`.

Names are judged as written, nothing is resolved: a tailnet name such as `relay.tailnet.ts.net` gets the warning, while
its `100.x` address would not.

### 🔒 What a Check Shows

- The `detail` travels to the admin interface as the parameters of a translated message, so it never names the host,
  the user or the sender.
- The English `summary` is for the log only; the plain-text warning's summary names the host.
  [`GET /api/v1/email/status`](api.md#api-status) never returns a `summary`.
- The keys are written whole, like the platform's; their messages are in the `email` i18n source of the frontend
  ([The Email Tab](frontend.md#email-tab)).
- The «Security» tab of Settings › Administration lists the three checks with the platform's, from
  `GET /api/v1/security/checks`, and links a finding of theirs to the Email tab
  ([SecurityTab](../../frontend/components/features/settings/security.md#securitytab)).

### ▶️ Where They Run

`EMAIL_CONFIG_CHECKS = (check_smtp_configuration, check_smtp_encryption, check_email_links)` closes the platform's
`CONFIG_CHECKS` (`*EMAIL_CONFIG_CHECKS` at the end of the tuple in
`backend/app/services/platform/config_audit.py`). So the three checks run in two places:

- **At startup**, `log_configuration_audit()` logs every check that is not `ok`, with its `summary` as the message and
  `check` and `detail` as fields. None of them stops the start. An unusable configuration gives two lines:
  `Email configuration cannot be used: email stays off` from `_report_invalid()`, then the audit's summary.
- **On demand**, [`GET /api/v1/email/status`](api.md#api-status) evaluates `EMAIL_CONFIG_CHECKS` at every call and
  returns each result without its `summary`.

The startup summaries of email:

| Check | Level | Message |
|-------|-------|---------|
| `email.smtp` | `error` | `<variable> cannot be used (<problem>): email stays off until it is fixed` |
| `email.smtp_encryption` | `warning` | `LIBREFOLIO_SMTP_TLS=none with <host>: emails, their links and the SMTP password travel unencrypted; use starttls or tls` |
| `email.links` | `info` | `LIBREFOLIO_PUBLIC_URL is not set: emails work, but none with a link (forgotten password, invitation, reset) can go out` |
| `email.links` | `warning` | `LIBREFOLIO_PUBLIC_URL cannot start a link (it needs http:// or https:// and a host, with no user name, password, ? or #): no email with a link (forgotten password, invitation, reset) can go out` |

### 🔁 The Import Order

`config_audit` imports `EMAIL_CONFIG_CHECKS` at module level to build its tuple, before it defines `ConfigCheck`. A
module-level import of `ConfigCheck` in `checks.py` would therefore fail whenever `config_audit` is imported first, on a
half-initialized module.

So `checks.py` imports `ConfigCheck` inside each check, when the check runs, and under `TYPE_CHECKING` for its
annotations (the module has `from __future__ import annotations`): either module can be imported first.
`check_email_links()` imports `links_state()` the same way: `links.py` brings in the accounts services, which
`config_audit` then does not load at import time.
