# 📧 Email {: #email-variables }

- **`LIBREFOLIO_SMTP_*` variables**: all explained in [Email](../email.md#variables).

## `LIBREFOLIO_SMTP_HOST` {: #librefolio-smtp-host }

Optional. The SMTP server that sends LibreFolio's emails, such as `smtp.example.com`.

**Default**: _not set_: email off.

## `LIBREFOLIO_SMTP_TLS` {: #librefolio-smtp-tls }

How the connection to the SMTP server is encrypted: `starttls`, `tls` or `none`. See [Encryption Modes](../email.md#encryption-modes).

**Default**: `starttls`.

## `LIBREFOLIO_SMTP_PORT` {: #librefolio-smtp-port }

The port of the SMTP server, only when it is not the usual one of its encryption mode.

**Default**: `587` with `starttls`, `465` with `tls`, `25` with `none`.

## `LIBREFOLIO_SMTP_USER` {: #librefolio-smtp-user }

The user for the login on the SMTP server, set together with `LIBREFOLIO_SMTP_PASSWORD` ([Secrets](../configuration_secrets/secrets.md#secrets)).

**Default**: _not set_: no login.

## `LIBREFOLIO_SMTP_FROM` {: #librefolio-smtp-from }

The sender of the emails, required as soon as a server is set.

**Default**: _not set_.

## `LIBREFOLIO_SMTP_REPLY_TO` {: #librefolio-smtp-reply-to }

Where the replies to LibreFolio's emails go.

**Default**: _not set_: replies go to the sender.

## `LIBREFOLIO_SMTP_MAX_PER_HOUR` {: #librefolio-smtp-max-per-hour }

How many emails the instance may send in an hour, per server process.

**Default**: `50`.

## `LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS` {: #librefolio-signup-emails-per-address }

How many registration emails one client address may trigger in an hour, per server process: a whole number, at least 1. See [Limits on Activation and Password-Reset Emails](../email_flows/activation_limits.md#activation-limits).

**Default**: `20`.

One single count for the registrations, **Send the link again** and **Forgot Password?**. Past the limit, a new account is created and waits, and its email is held.
