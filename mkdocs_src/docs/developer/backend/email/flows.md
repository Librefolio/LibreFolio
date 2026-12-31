# 🔀 Email Links and Flows

`links.py` builds every link an email carries from `LIBREFOLIO_PUBLIC_URL`; `flows.py` decides what an action of the
application sends, to whom and in which language. This page covers both, with the two flows an administrator or a
signed-out user starts: a link an administrator emails and a forgotten password. The emails of a changed address have
their own page, [Email Change](email-change.md).

---

## ⛓️ Links (`links.py`) {: #links }

Every link an email carries, the ones an administrator sends included, is built from `LIBREFOLIO_PUBLIC_URL` alone:
the variable, then the path of the page that takes the token, the token in the fragment (`token_service.token_path()`,
such as `/reset-password#token=…`).

- **Nothing from a request.** Its host, its `Origin`, a link the browser sends never become part of an emailed link:
  otherwise a stranger could have a real token sent to a user inside a link to a site of theirs.
- **Without the variable**, no email with a link goes out. The links an administrator copies stay as they are
  (`registration_service.public_link()`, the path alone without the variable).

| Member | Contract |
|--------|----------|
| `links_state()` | `LinksState(base, problem)`, read now, never raises. `base` is `LIBREFOLIO_PUBLIC_URL` as `public_url()` (`backend/app/config/accounts.py`) gives it (one trailing slash removed), once `_usable_base()` accepts it. `problem` is `PUBLIC_URL_MISSING` (unset or blank) or `PUBLIC_URL_INVALID` (anything else, an address `urlsplit()` cannot parse, such as `https://[::1`, included) |
| `LinksState` | `ready` is a `base` without a `problem`; `instance` is the host of `base`, port included, the name an email gives the instance |
| `require_links()` | The `LinksState` when ready, else `EmailLinksUnavailableError`, its `code` the problem |
| `email_link(purpose, token)` | `require_links()`, then `public_link(token_path(purpose, token))`; `EmailLinksUnavailableError` without a usable base |
| `email_instance_config()` | The `email` field of `GET /system/instance`: `available` is `email_config_state().usable` and not [`sending_blocked()`](delivery.md#send-email); `links` is `available` and `links_state().ready` ([`email` in `GET /system/instance`](api.md#instance-email)) |
| `EmailLinksUnavailableError` | An `EmailError`: no email with a link can go out |

**`_usable_base()`** accepts a base with:

- `http` or `https`, a host and a valid port;
- no user name or password: they would travel in every link;
- no whitespace, and no `?` or `#` at all: even an empty one would swallow the path that follows.

With email usable, a missing or invalid variable is reported by the
[`email.links` check](configuration.md#configuration-checks): in the start log and as a notice of the Email tab. Nothing
here checks that the address reaches this instance: the server cannot know how its users reach it. The Email tab
checks it from the administrator's browser ([The Email Tab](frontend.md#email-tab)).

---

## 🔀 Flows (`flows.py`) {: #flows }

`services/email/flows.py` has one function per email that an action of the application sends. A flow decides the
content, the recipient and the language; `send_email()` checks the configuration and the budget, sends and logs.

| Function | What it does |
|----------|--------------|
| `async account_language(session, user_id)` | The language of every email of an account (below) |
| `async instance_language(session)` | The instance's `default_language`, else English: the language of an email to someone without an account, an invitation |
| `async send_test_email(session, user, *, instance)` | `build_test_message()` in the account's language, with `user.username` and `instance`, sent to `user.email` with `user_id`; returns the language. Raises what `send_email()` raises |
| `async send_link_email(session, *, admin, purpose, token, to=None, language=None, now=None)` | A link an administrator has just created, by email: [A Link an Administrator Emails](#flow-link). Returns `LinkEmailSent(to, language)` |
| `async admit_forgotten_password(address, identifier)` | Whether a «forgot password» request may go on, before anything about the accounts is read: [A Forgotten Password](#flow-forgot) |
| `async forgotten_password_work(identifier, *, engine=None, now=None, address=None)` | The work of that request, after its answer; never raises |
| `async require_email()` | The configuration (`EmailConfigState`) when email can be used now, read in a worker thread (below) |
| `link_ttl(record, now)` | How long the link of a token row still works at `now`, never negative: the lifetime an email states. `verification.py` reuses it |
| `async email_changed_work(user_id, old_address, new_address, *, engine=None, by_host=False, provider=None)` | The two emails of a completed change of address, after the answer: [An Email Address Changes](email-change.md#flow-email-changed). Never raises |
| `async provider_linked_work(user_id, provider, *, engine=None)` | The notice of a link to the sign-in provider, after the answer: [An Account Is Linked](#flow-provider-linked). Never raises |
| `INSTANCE_FALLBACK` | `"LibreFolio"`: the name of the instance in an email without a link when `LIBREFOLIO_PUBLIC_URL` gives none |

**`require_email()`** raises `EmailUnavailableError` when email cannot be used now: its code is `INSTANCE_BLOCKED`
while the hosting provider blocks the instance ([`sending_blocked()`](delivery.md#send-email)),
`EMAIL_NOT_CONFIGURED` without a host, else the problem of the configuration. The flows with a link —
`send_link_email()`, the «forgot password» flow and `verification.py` — call it before they create or send anything.

**The language of an account** (`account_language()`):

1. its own `user_settings.language`, when the emails speak it (`supported_email_language()` reduces `it-IT`, `it_IT`
   and `IT` to `it`, and gives `None` for a language they do not speak or an empty value);
2. else the instance's `default_language` global setting (a missing setting reads as `en`);
3. else English.

It reads the `language` column alone and `get_setting_value()`: a settings row that no longer validates (a theme
outside light/dark/auto, say) never stops an email, and an account without a `user_settings` row is left without one.
The rule holds for every email of an account: a new flow for an account takes its language from `account_language()`.

---

## ✉️ A Link an Administrator Emails {: #flow-link }

`send_link_email()` emails the token that `POST /users/invites` or `POST /users/{id}/password-reset-link` has just
returned, in this order:

1. Email usable (`EmailUnavailableError`), then links ready (`EmailLinksUnavailableError`).
2. The token inspected for its purpose (`token_service.inspect_token()`): any status but `valid` raises
   `EmailLinkInvalidError`, its `code` the status, `expired`, `consumed`, `revoked` or `unknown`. A token of the other
   purpose is `unknown`.
3. The link, from the token alone: [`email_link()`](#links).
4. The recipient and the language:
    - **an invitation** goes to `to`, else to the address written in it (`EmailRecipientRequiredError` without
      either), in `language`, else the instance's (`instance_language()`). It names the administrator who sends it as
      the inviter (`inviter=admin.username`), and adds its sentence when `grants_admin` is set;
    - **a password-reset link** goes only to the address of its account, in the account's language: any `to`, the
      account's own address included, raises `EmailRecipientNotAllowedError`, and `language` is ignored. A token
      whose account no longer exists is `unknown`; an account that is not active raises `EmailAccountInactiveError`,
      since the password it would set could not be used yet.
5. `send_email()`, then the `Link emailed by an administrator` event ([What Is Logged](delivery.md#logs)).

The lifetime the email states is what is left of the token's (`link_ttl()`): 7 days for an invitation just created,
30 minutes for a reset link.

---

## 🔑 A Forgotten Password {: #flow-forgot }

[`POST /api/v1/email/password-reset`](api.md#api-password-reset) answers before it looks for the account, so that
nothing in the answer — its status, its body, its timing — tells which accounts exist.

!!! info "Why the feature is safe to offer"

    Changing an account's email asks for the current password
    ([Changing the Email](../../architecture/security/sessions.md#email-change)). Without that rule, a moment inside someone's
    session (a stolen cookie, an unlocked machine) would be enough to put one's own address on the account, then reset
    its password from it: a lasting takeover.

```mermaid
flowchart LR
    Req["POST /email/password-reset"] --> Admit["admit_forgotten_password()"]
    Admit -->|refused| R409["409 / 429"]
    Admit -->|admitted| A202["202, same body for everyone"]
    A202 --> Work["forgotten_password_work()<br/>background task"]
    Work --> Mail["reset link by email<br/>or nothing, logged"]
    Work -->|"no usable password,<br/>linked to the provider"| Provider["how to sign in there"]
```

1. **Admission**, `admit_forgotten_password(address, identifier)`, before the answer: email usable, links ready, the
   per-address counter (peeked), the per-identifier limit (hit), then the hourly budget (peeked). Every refusal is the
   same for everyone and depends on no account; its wait is the longest of the counters that refuse.
2. **The answer**: 202, the same body for everyone.
3. **The work**, `forgotten_password_work(identifier)`: a FastAPI background task with a session of its own on the
   request's engine (the request's session ends with it).

The work, in this order:

1. the account, looked up as the login does (`get_user_by_username_or_email()`, the identifier stripped); nothing for
   an unknown or inactive one;
2. an account that cannot use a password (`password_login.password_opens()`) gets no link: see
   [below](#flow-forgot-provider). For any other, the per-account limits (`_reset_emails_allowed()`);
3. nothing while a reset link an administrator created for the account is still live (`_admin_link_live()`): a request
   never cancels it;
4. email, links and the hourly budget checked again, since the answer went out: nothing is created when the email
   cannot go;
5. the per-mailbox limit, hit;
6. `create_password_reset()`: a new link, valid 30 minutes, which revokes the account's earlier live reset links, by
   now only those of earlier requests. Its first write takes SQLite's write lock, and the account is read again: what
   follows uses the address it has now, even if it changed since step 1;
7. the per-account limits counted again inside the write transaction, the new link included: of two requests that
   passed the first count together, the second sees the first one's link and rolls back (SQLite writes one at a time);
8. a unit of the per-address counter (`address_budget_hit()`): a counter filled since the admission rolls back, and
   nothing is kept;
9. the commit, then the email, to the account's address in its language. If it does not go out, whatever the reason,
   the new link is revoked: it reached nobody;
10. for the recorded owner of a managed instance, `mark_link_sent()` writes the link's `sent_at`: once used, the link
    [confirms their address](../../architecture/access_control/admin_api.md#owner-email-confirmed).

### 🔐 An Account That Cannot Use a Password {: #flow-forgot-provider }

It has none, or `password_login` closes it. A reset link would be useless, so `_send_the_way_in()` sends what does help:

| The account | The email |
|---|---|
| Linked to today's provider | `build_provider_sign_in()`: press the provider's button, or ask an administrator for a link to get back in |
| No password, and not linked to today's provider | `build_no_way_in()`: ask an administrator for that link |
| A password that is closed to it, and not linked | None, logged |

- **The same checks as a reset link**: email, links, the hourly budget, the per-mailbox and the per-address limit. The
  per-account limits read the reset links, and here there are none.
- **It makes no token and revokes none.** The button of the first email opens `LIBREFOLIO_PUBLIC_URL`; the second has none.

### 🚦 The Limits {: #flow-forgot-limits }

| Limit | Counted on | Past it |
|-------|------------|---------|
| `delivery.ADDRESS_BUDGET`: `LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS` emails an hour, 20 by default, one count for registrations, «send the link again» and this request | The [client address](limits.md#client-address-key). The admission only peeks it, so the refusal is the same whether an account matches; the work hits it just before its commit | 429 `EMAIL_RATE_LIMITED` at the admission; nothing kept in the work |
| `FORGOT_BY_IDENTIFIER`: 3 requests an hour | The identifier stripped and case-folded, whether an account matches or not | 429 `EMAIL_RATE_LIMITED` |
| The hourly budget of the instance | `budget_status()`, peeked at the admission and again in the work: the email spends its unit | 429 `EMAIL_RATE_LIMITED` at the admission; nothing sent in the work |
| `FORGOT_BY_MAILBOX`: 3 emails an hour | The account's address through [`mailbox_budget_key()`](limits.md#mailbox-key), the aliases of one mailbox together, whatever account gives it | Nothing sent, in silence: the answer was already 202 |
| One email every 5 minutes, 3 an hour (`RESET_EMAIL_MIN_INTERVAL`, `RESET_EMAILS_PER_HOUR`) | The account's reset links created in the last hour, whoever created them, counted again inside the write transaction. [The row that was never a link](../../architecture/security/account-tokens.md#unproved-address) does not count | Nothing sent, in silence |

- **One count for the instance.** The limiters are [`StoredWindowLimiter`s](limits.md#attempt-store), like the budget:
  every process shares them and a restart keeps them. The per-account limits read the database.
- **One decision.** The admission asks its counters and counts the request inside one `one_decision()`, in a worker
  thread: no other request counts in between.
- **No client address.** A request without one (a unix socket), or behind a reverse proxy LibreFolio does not trust on
  a local address, skips the per-address limit: one shared count would let a single client block the feature for
  everyone. The other limits still apply ([The Client's Address](limits.md#client-address-key)).

### 📝 What Is Logged {: #flow-forgot-logs }

Every outcome is a log event without the identifier:

| Event | Level | Fields |
|-------|-------|--------|
| `Forgotten password: reset link emailed` | `info` | `user_id`, `token_id`, `language`: after `Email sent` |
| `Forgotten password: no active account matches, nothing sent` | `info` | None: the identifier is never logged |
| `Forgotten password: the account cannot use a password here, told to use the sign-in provider` | `info` | `user_id`, `language`: after `Email sent` |
| `Forgotten password: the account has no way in, told to ask an administrator` | `info` | `user_id`, `language`: after `Email sent` |
| `Forgotten password: the account cannot use a password here, nothing sent` | `info` | `user_id`: it has a password, and is not linked to today's provider |
| `Forgotten password: the account had a reset link moments ago, nothing sent` | `info` | `user_id`: past a per-account limit |
| `Forgotten password: an administrator's reset link is still live, nothing sent` | `info` | `user_id`: a request never cancels an administrator's link |
| `Forgotten password: the hourly limit of the instance is reached, nothing sent` | `warning` | `user_id`: the budget, peeked again in the work |
| `Forgotten password: the mailbox had reset emails moments ago, nothing sent` | `info` | `user_id`: past the per-mailbox limit |
| `Forgotten password: another request won the race, nothing sent` | `info` | `user_id`: the recount inside the write transaction |
| `Forgotten password: the client address had its emails moments ago, nothing sent` | `info` | `user_id`: the per-address counter filled since the admission |
| `Forgotten password: no email sent` | `warning` | `reason` (the exception's class) and `code`: the configuration changed after the answer, or a refusal; a link created for it is revoked |
| `Forgotten password: the request failed` | `error` | `error`, the exception's class, and no traceback: a database error would print its SQL parameters, the identifier among them |

---

## 🔗 An Account Is Linked {: #flow-provider-linked }

Every link to the sign-in provider, from Profile or from an administrator's link, is told to the account's own address:
`build_provider_linked()` says that one can now sign in with the provider too, and whom to tell if it was somebody else.

`provider_linked_work(user_id, provider)` is a background task of the
[return](../../architecture/security/sign-in-provider.md), queued only after the link is committed. The link stands whatever
happens to the email: with email off, or past the mailbox's limit (`LINK_NOTICES_BY_MAILBOX`), nothing goes and an
`info` line says why; a failure is a `warning` or an `error` line, never with the address.
