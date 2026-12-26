# 📧 Email Service (SMTP)

The email service sends LibreFolio's transactional emails through an SMTP server that the administrator names in
environment variables: a password-reset link, an invitation, an address to confirm, the activation link of the first
administrator, a test message, the two emails of a changed address and the two emails of a change asked from Profile.
The administrator's guide is [Email](../../../admin/email/index.md).

The service lives in `backend/app/services/email/`, its configuration in `backend/app/config/email.py`, its routes in
`backend/app/api/v1/email.py`, and its frontend in `frontend/src/lib/features/email/`.

---

## 🎯 Purpose and Rules {: #purpose-and-rules }

Four rules shape the whole package:

1. **Optional.** With `LIBREFOLIO_SMTP_HOST` unset or blank, email is off: nothing is sent, the other
   `LIBREFOLIO_SMTP_*` variables are not validated, and the configuration check reports `ok`. Email off is the default,
   so a caller handles `EmailUnavailableError` as a normal outcome, not as a fault.
2. **Environment only.** The configuration comes only from the `LIBREFOLIO_SMTP_*` variables, the password also from a
   secret file (`LIBREFOLIO_SMTP_PASSWORD_FILE`). It is never in the database, in a backup or in the interface: the
   status route and the checks never return the host, the port, the user, the sender, the Reply-To or the password.
3. **Read at every call.** The accessors read the process environment each time and cache nothing. They are the only
   readers of these variables, as the [config package rule](../../architecture/settings/index.md) requires; `.env.example`
   documents them in its «Email» section.
4. **Links from `LIBREFOLIO_PUBLIC_URL` alone.** Every link an email carries is that variable followed by the path of
   the page that takes the token, never anything taken from a request ([Links](flows.md#links)). Without the variable,
   no email with a link goes out.

Every email has a caller: the test email and the links an administrator emails ([The API](api.md)), a forgotten
password and an address that changes ([Flows](flows.md)), the verification of a new account
([Email Verification](verification.md)), and the setup link of the initial administrator, which
`deliver_setup_link()` (`backend/app/services/accounts/bootstrap_admin_service.py`) sends for a link the instance
generated itself.

```mermaid
flowchart LR
    API["api/v1/email.py"] --> Flows["flows.py"]
    API --> Verif["verification.py"]
    Accounts["accounts services<br/>(bootstrap, email_change,<br/>instance_owner)"] --> Send
    Flows --> Links["links.py"]
    Verif --> Links
    Flows --> Send["delivery.send_email()"]
    Verif --> Send
    Send --> Msg["messages.py<br/>compose_message()"]
    Send --> Smtp["smtp.deliver()"]
    Smtp --> Server[("SMTP server")]
```

---

## 🗂️ The Modules

| Module | Role |
|--------|------|
| `backend/app/config/email.py` | The `LIBREFOLIO_SMTP_*` accessors and `EmailConfigError` |
| `services/email/smtp.py` | The transport: `deliver()`, `SmtpServer`, `SmtpErrorCode`, `SmtpDeliveryError` |
| `services/email/delivery.py` | `email_config_state()`, the hourly budget, `send_email()`, the `EmailError` family, and `mailbox_budget_key()` |
| `services/email/messages.py` and `templates/` | `EmailKind`, the builders and `compose_message()`; the texts in four languages, the HTML layout and the logo. Nothing here sends, reads the configuration or logs |
| `services/email/checks.py` | The three configuration checks, `EMAIL_CONFIG_CHECKS` |
| `services/email/links.py` | Every emailed link from `LIBREFOLIO_PUBLIC_URL`: `links_state()`, `email_link()`, `email_instance_config()` |
| `services/email/flows.py` | What an action sends, to whom and in which language; `require_email()` and `link_ttl()` |
| `services/email/verification.py` | Email verification at sign-up |
| `backend/app/api/v1/email.py`, `backend/app/schemas/email.py` | The `/api/v1/email/*` routes and their models; `EmailInstanceConfig` |
| `backend/app/utils/runtime/rate_window.py` | `SlidingWindowLimiter` and `RateDecision` |
| `backend/app/services/platform/attempt_store.py` | `StoredWindowLimiter`, whose counts outlive the process, and `one_decision()` |
| `frontend/src/lib/features/email/` | The Email tab, «Send by email», the «forgot password» form, the verification page and notice |
| `frontend/src/routes/verify-email/+page.svelte` | The page of a verification link |

`services/email/__init__.py` holds only the package docstring.

---

## 📚 The Pages

- ⚙️ **[Configuration and Checks](configuration.md)** — the variables, the three states of email, the startup checks
- 📤 **[Transport and Delivery](delivery.md)** — the SMTP conversation, `send_email()`, the hourly budget, the logs
- ✉️ **[Messages](messages.md)** — the kinds, the builders, the catalogue, the headers
- 🔀 **[Links and Flows](flows.md)** — `links.py`, a link an administrator emails, a forgotten password
- 🔔 **[Email Change](email-change.md)** — the emails of a changed address, a change asked from Profile
- ✅ **[Email Verification](verification.md)** — the wait, the hooks in the accounts services, the functions
- 📨 **[Verification Links](verification-links.md)** — emailing, confirming and sending the link again
- 🌐 **[The API](api.md)** — every `/api/v1/email/*` route and `email` in `GET /system/instance`
- 🖥️ **[Frontend](frontend.md)** — the Email tab, «Send by email», the «forgot password» form
- 🖥️ **[Verification Frontend](verification-frontend.md)** — the `/verify-email` page and the sign-in's notice
- 🪟 **[Rate Limits](limits.md)** — the key of a mailbox, the client's address, the sliding-window limiter
- 🧪 **[Testing](testing.md)** — the suites and the rules of an email test

---

## 🔗 Related

* 📧 **[Email](../../../admin/email/index.md)** — The administrator's guide: the variables, the Email tab, what to check
  when email does not work
* 📝 **[Configuration](../../../admin/configuration_accounts/sign_ups.md#accounts)** — `LIBREFOLIO_PUBLIC_URL`, in its
  «Accounts and Sign-ups» section
* 🔐 **[Secrets from Files](../../architecture/security/secrets.md#secrets-from-files)** — `env_secret()` and the `_FILE`
  form of a secret
* 🩺 **[Configuration Checks](../../architecture/security/configuration-checks.md#configuration-checks)** — `ConfigCheck`,
  `CONFIG_CHECKS` and the startup audit
* 🎟️ **[Single-use Account Tokens](../../architecture/security/account-tokens.md#account-tokens)** — the tokens behind the links
  these emails carry
* ⚡ **[Asynchronous Architecture](../../architecture/patterns/async.md)** — the Event Loop Blocking Rule
* ⚙️ **[Settings System](../../architecture/settings/index.md)** — the `backend/app/config/` package and `.env.example`
* 🌍 **[Internationalization](../../frontend/i18n/catalogue.md#sources)** — the i18n sources, the `email` subsystem among them
* 🗂️ **[Tab registry](../../frontend/components/features/settings/tab-registry.md#tab-registry)** — `SETTINGS_TABS`, the tabs of
  the Settings page
