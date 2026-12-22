# 📤 Email Transport and Delivery

`delivery.send_email()` is the one door every email goes through: it checks the instance, the configuration and the
hourly budget, composes the message, and hands it to `smtp.deliver()`, which speaks SMTP in a worker thread. This page
covers both modules and what they log.

---

## 📡 Transport (`smtp.py`) {: #transport }

`deliver(server, message)` sends one `EmailMessage` through one `SmtpServer` with the standard library's `smtplib`: no
third-party SMTP client. It **blocks**, so `send_email()` calls it through `asyncio.to_thread()`, as the
[Event Loop Blocking Rule](../../architecture/patterns/async.md) requires; a test checks that the connection opens on
a thread without a running event loop.

`SmtpServer` is a frozen dataclass: `host`, `port`, `tls` (`starttls`, `tls` or `none`), `user`, `password` (kept out
of `repr`) and `timeout`. `email_config_state()` builds it with `SMTP_TIMEOUT_SECONDS`, **20 s**, read at call time:
the socket timeout to connect and for each exchange with the server, not a deadline for the whole conversation.

The conversation:

1. **Connect**: `smtplib.SMTP_SSL` in `tls` mode, `smtplib.SMTP` otherwise; then `EHLO`.
2. **`starttls` mode**: `STARTTLS`, then `EHLO` again. A server that does not offer STARTTLS is refused with
   `TLS_FAILED` before the password or the message is sent: the mode never falls back to plain text.
3. **Authentication**, only with a user: `login()`.
4. **The message**: `send_message()`; the envelope sender is the From address, the recipient the To address.
5. **`QUIT`**. Once the server has accepted the message, a failure here — a `QUIT` answered badly, a dropped
   connection — is not a failure of the delivery: the email counts as sent.

Both TLS modes use `ssl.create_default_context()`, which **verifies** the certificate and the host name. `smtplib`'s
own default for `starttls()` and `SMTP_SSL` is an unverified context (`ssl._create_stdlib_context()`), which is why
`deliver()` always passes its own.

### ❌ Delivery Errors

A failure raises `SmtpDeliveryError` with a code from `SmtpErrorCode`, a `StrEnum` whose values are the names:

| Code | When |
|------|------|
| `CONNECTION_FAILED` | The connection could not be opened or was lost: nothing listening, a name that does not resolve, a refused greeting, a network error outside the TLS step |
| `TLS_FAILED` | STARTTLS not offered or refused, a failed handshake, a certificate that does not verify (`ssl.SSLError` at any step) |
| `AUTH_FAILED` | The credentials were refused, or another SMTP error ended the login step (a server without `AUTH`, for one) |
| `SENDER_REFUSED` | `MAIL FROM` refused |
| `RECIPIENT_REFUSED` | `RCPT TO` refused |
| `TIMEOUT` | A `TimeoutError` anywhere in the exception chain: `smtplib` turns a read that timed out into `SMTPServerDisconnected` |
| `SEND_FAILED` | `DATA` refused, or another protocol error while sending; also an address outside ASCII towards a server that does not advertise `SMTPUTF8` |

- **Addresses outside ASCII.** Without `SMTPUTF8` advertised, `smtplib` refuses such an address on the client side
  (`SMTPNotSupportedError`, before `MAIL`). With it, `smtplib` sends `MAIL FROM:<…> SMTPUTF8 BODY=8BITMIME` and the
  message in UTF-8; for ASCII addresses it adds neither.
- **`str()` of the error** is the code alone, for the interface. `detail` holds what the server said (such as
  `550 5.1.1 <alice@example.com>: Recipient address rejected`), or the exception's text, **raw**: the transport masks
  nothing.
- `detail` leaves the process only through the `Email not sent` log, which masks it ([What Is Logged](#logs)). The
  original exception is dropped (`raise … from None`).

---

## 📤 Delivery (`delivery.py`) {: #delivery }

### ⏳ The Hourly Budget {: #hourly-budget }

`INSTANCE_BUDGET` is a [`SlidingWindowLimiter`](limits.md#rate-window) over 3600 s (`BUDGET_WINDOW_SECONDS`) with a
single key, shared by every send of the process.

- `send_email()` hits it with `limit=` the configured `LIBREFOLIO_SMTP_MAX_PER_HOUR`, read at call time.
- `budget_status(max_per_hour=None)` peeks it with the limit it is given (the status passes the one of the state it has
  just read), or else the configured one. It returns its `RateDecision` (`allowed`, `remaining`, `retry_after`) without
  spending anything, for [`GET /api/v1/email/status`](api.md#api-status).
- **One unit per attempt.** An attempt that passes the configuration and recipient checks spends one unit before any
  connection, whether the server then accepts the message or not.
- **Refusal before any connection.** With the budget spent, `send_email()` raises `EmailRateLimitedError` without
  opening a connection. Its `retry_after` is the number of seconds until the oldest send of the hour leaves the window;
  a refused attempt is not recorded, so it never pushes that moment further.

!!! warning "Per process, not per instance"

    The budget lives in the memory of each process: with N worker processes the instance may send N times
    `LIBREFOLIO_SMTP_MAX_PER_HOUR` emails an hour, and a restart starts from zero. `.env.example` says so: the limit
    is per server process. `GET /api/v1/email/status` shows the budget of the process that answers it.

`delivery.py` also holds the per-address counter of registrations, «send the link again» and «forgot password»
(`ADDRESS_BUDGET`, `address_budget_peek()`, `address_budget_hit()`, `longest_wait()`) and `mailbox_budget_key()`:
see [Rate Limits](limits.md).

### 📨 `send_email()` {: #send-email }

`async def send_email(content, *, to, user_id=None)` sends one `EmailContent` to one address.

- **A blocked instance sends nothing.** `sending_blocked()` is true while the hosting provider sets
  `LIBREFOLIO_BLOCKED`, and also when that variable cannot be read, which the startup checks stop the server on. The
  `/api/v1` guard already refuses the email routes on a blocked instance
  ([Instance Block](../../architecture/security/instance-block.md#instance-block)); the check here holds for any other caller.
- **The configuration off the event loop.** `send_email()` reads it with `asyncio.to_thread(email_config_state)`: with
  `LIBREFOLIO_SMTP_PASSWORD_FILE` that read opens a file, and no file is read on the event loop.

```mermaid
flowchart TD
    Call["send_email(content, to, user_id)"] --> Blocked{"sending_blocked()?"}
    Blocked -->|yes| Held["EmailUnavailableError<br/>INSTANCE_BLOCKED"]
    Blocked -->|no| State{"email_config_state()<br/>in a worker thread: usable?"}
    State -->|"no host"| Off["EmailUnavailableError<br/>EMAIL_NOT_CONFIGURED"]
    State -->|"unusable value"| Bad["EmailUnavailableError<br/>the SMTP_* problem code"]
    State -->|yes| Compose["compose_message()"]
    Compose -->|"not exactly one address"| Value["EmailRecipientError<br/>a ValueError"]
    Compose --> Budget{"INSTANCE_BUDGET.hit()"}
    Budget -->|refused| Limited["EmailRateLimitedError<br/>retry_after"]
    Budget -->|"allowed: one unit spent"| Thread["asyncio.to_thread(smtp.deliver)"]
    Thread -->|"SmtpDeliveryError"| Failed["EmailDeliveryError<br/>the SmtpErrorCode"]
    Thread -->|accepted| Sent["Email sent"]
```

| Raised | `code` | When | Budget |
|--------|--------|------|--------|
| `EmailUnavailableError` | `INSTANCE_BLOCKED`, `EMAIL_NOT_CONFIGURED`, or the problem code of the configuration | A blocked instance, no host, or an unusable value | Not spent |
| `EmailRecipientError` (a `ValueError`) | — | `to` is not exactly one address | Not spent |
| `EmailRateLimitedError` | `EMAIL_RATE_LIMITED`; `retry_after` in seconds | The hourly budget is spent | Not spent; no connection |
| `EmailDeliveryError` | A `SmtpErrorCode` value | The server did not take the message | Spent |

The three `Email*Error` classes derive from `EmailError`, which carries `code`: a caller needs a single
`except EmailError`. `EmailRecipientError`, from `messages.py`, is not part of the family: it subclasses `ValueError`,
and a caller that maps it to an answer catches it by name, never as any `ValueError`.

### 📝 What Is Logged {: #logs }

The events of `send_email()`, of the configuration and of the administrators' routes:

| Event | Level | Fields |
|-------|-------|--------|
| `Email sent` | `info` | `kind`, `language`, `user_id`, `recipient_domain` |
| `Email not sent` | `warning` | `kind`, `code`, `detail` (masked), `user_id`, `recipient_domain` |
| `Email not sent: the hourly limit of the instance is reached` | `warning` | `kind`, `user_id`, `recipient_domain`, `retry_after` (rounded) |
| `Email configuration cannot be used: email stays off` | `error` | `variable`, `problem`, `reason`; once per process for each combination of the three |
| `Test email sent by an administrator` | `info` | `admin_id`, `language`: logged by [`POST /email/test`](api.md#api-test) after `Email sent` |
| `Link emailed by an administrator` | `info` | `admin_id`, `purpose`, `token_id`, `user_id` (a reset link's account, `None` for an invitation), `language`: logged by [`send_link_email()`](flows.md#flow-link) after `Email sent` |

The flows log events of their own: [a forgotten password](flows.md#flow-forgot-logs),
[an email change](email-change.md#email-change-logs) and [email verification](verification-links.md#verification-logs).
Each reset link also leaves the `Password reset link created` event of `create_password_reset()`, with `user_id`,
`token_id` and `created_by_user_id` (`None` for a forgotten password).

An unavailable email or a malformed recipient raises without an event of its own, beyond the one-time configuration
error.

**Never logged** by these events:

- the body (text and HTML), the link it carries and its token, the SMTP password;
- the recipient's full address, the new address of an email change (not even its domain);
- the identifier of a «forgot password» request or of a «send the link again».

The recipient appears as the domain of its address and as the `user_id` the caller passes; a link, as the `token_id`
of its row. Outside this package, `deliver_setup_link()` writes the setup link of the initial administrator to the log
once, on purpose: without email, the log is how it reaches whoever runs the server.

That holds for the server's own words too. Servers quote the address they refuse, so before `detail` reaches the
`Email not sent` event, `_redacted()` replaces the SMTP password with `***` and the recipient's address with
`***@<domain>`, both matched case-insensitively. A content filter may quote the link it refuses: the value of any
`token=`, and any run of 43 URL-safe characters (the length of a token), becomes `***` too.

!!! example "A refusal in the log"

    The server answers `550 5.1.1 <alice@example.com>: Recipient address rejected`. The log reads
    `550 5.1.1 <***@example.com>: Recipient address rejected`.
