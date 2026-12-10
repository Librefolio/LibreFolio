# 👑 The Initial Administrator {: #initial-admin }

An operator, such as a hosting provider or a scripted install, names the administrator of a new instance in the
environment. The startup creates it, inactive, with a single-use setup link; whoever spends the link chooses the
password, activates the account and is signed in.

The variables are read in `backend/app/config/accounts.py`, the rest is in
`backend/app/services/accounts/bootstrap_admin_service.py`. Administrator side: «The Initial Administrator» in
[Configuration](../../../admin/configuration/index.md). What happens to the link after creation (status, cancellation, other
ways in) is in [The Setup Link after Creation](setup_link.md).

```mermaid
stateDiagram-v2
    [*] --> Waiting: startup, action created
    Waiting --> Waiting: link expired or cancelled
    Waiting --> SetUp: POST /auth/setup
    Waiting --> SetUp: user activate / user reset
    Waiting --> [*]: account deleted
    SetUp --> [*]
```

---

## 🔧 The Variables

`admin_bootstrap_config()` returns an `AdminBootstrapConfig(email, username, token)`, read at every call from the
process environment only, or `None` while `LIBREFOLIO_ADMIN_EMAIL` is unset or blank: without the variables, an install
is unchanged.

| Variable | Rule | Refused with (`AdminBootstrapConfigError.code`) |
|----------|------|-------------------------------------------------|
| `LIBREFOLIO_ADMIN_EMAIL` | An email address (pydantic `EmailStr`), surrounding spaces ignored. Turns the feature on | `ADMIN_EMAIL_INVALID` |
| `LIBREFOLIO_ADMIN_USERNAME` | `admin` when unset (`DEFAULT_ADMIN_USERNAME`); 3 to 50 characters and no `@`; surrounding spaces ignored | `ADMIN_USERNAME_INVALID`; `ADMIN_USERNAME_WITHOUT_EMAIL` without the email |
| `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN`, or its `_FILE` ([`env_secret()`](../security/secrets.md#secrets-from-files)) | Optional: the setup link's token, given by a hosting panel; `None` for a generated one. 32 to 200 characters, URL-unreserved only | `ADMIN_BOOTSTRAP_TOKEN_INVALID_CHARACTERS`, `…_TOO_SHORT`, `…_TOO_LONG`; `ADMIN_BOOTSTRAP_TOKEN_WITHOUT_EMAIL` without the email |

- **The username** follows the rules of every new username: `USERNAME_MIN_LENGTH`, `USERNAME_MAX_LENGTH` (which
  `user_service` applies too) and `USERNAME_RESERVED_CHARACTER` ([Which Account an Identifier Names](../security/sign-in.md#sign-in-identifier)).
  The message for an `@` names it and says that the administrator signs in with `LIBREFOLIO_ADMIN_EMAIL` anyway.
- **The token** is bounded by `ADMIN_BOOTSTRAP_TOKEN_MIN_LENGTH` and `ADMIN_BOOTSTRAP_TOKEN_MAX_LENGTH` (the longest
  token the link's requests accept). Each character is in `ADMIN_BOOTSTRAP_TOKEN_CHARACTERS` (`A–Z a–z 0–9 - . _ ~`):
  it travels in `/setup#token=…` as written. A space counts as an invalid character.
- **Not trimmed**: like every secret `env_secret()` reads, the token is used as written. A `_FILE` that cannot give it
  raises `SecretFileError`.

`AdminBootstrapConfigError(variable, code, message)`, a `ValueError`, names the variable in `variable` and in its
message, never the token. `log_configuration_audit()` calls `admin_bootstrap_config()`
([Configuration Checks](../security/configuration-checks.md#configuration-checks)), so an unusable value stops the startup, on an instance
with accounts too, as an unreadable `LIBREFOLIO_BLOCKED` does.

---

## 🚀 At Startup {: #at-startup }

The `admin-bootstrap` step, right after `global-settings` ([Server Startup](../overview/startup.md#server-startup)), runs
`startup_admin_bootstrap()`, which returns at once without the variables. Otherwise `run_admin_bootstrap(session,
config)` applies them, commits what it writes, and returns a `BootstrapResult` whose `action` (`BootstrapAction`) says
what it did:

| `action` | When | What it does |
|----------|------|--------------|
| `off` | No variables | Nothing |
| `ignored` | Accounts exist and none is waiting, the setup done included; or a re-arm that finds the setup completed meanwhile | Logs `LIBREFOLIO_ADMIN_* ignored: this instance already has accounts` (INFO); after a re-arm cut short, the INFO line of `rearmed` |
| `created` | No account at all | Creates the waiting administrator and its link ([below](#creation)) |
| `rearmed` | An administrator waits, and the variable's token was never stored | Stores the new token ([below](#re-arming)) |
| `pending` | An administrator waits, with a live setup link | Nothing new: no link issued, none logged |
| `expired` | An administrator waits, with no live setup link, and no never-stored token of the variable re-arms it | Logs one WARNING ([below](#an-expired-link)) |

### 🆕 Creation {: #creation }

In one transaction:

1. The `registration_mode` row is set to `invite`, inserted when missing, `updated_by_user_id` `NULL`.
2. The administrator is created superuser and inactive (`create_user(..., is_superuser=True, is_active=False,
   commit=False)`). Its password is the bcrypt hash of `secrets.token_urlsafe(32)`, a secret nobody ever sees: no
   password signs in, and a login attempt costs what it costs for any account.
3. An `admin_setup` token is stored for it, the variable's or a generated one, valid 72 hours.

A variable's token already stored once (an instance emptied after an earlier setup) is not stored again: a token is
generated instead, with a warning naming the variable. `link_token` holds the plaintext of a generated token, and only
of that.

### 🔁 Re-arming {: #re-arming }

`rearmed` applies when the variable's token was never stored (`_token_known()`: no row has its hash, whatever its
account or purpose).

1. It revokes the administrator's setup links.
2. It reads «waiting» again under the write lock that revocation took
   ([The Setup Link's Lifecycle](../security/account-token-links.md#setup-link-lifecycle)). An account set up meanwhile rolls everything
   back, and the start is `ignored`, with the INFO line `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN not re-armed: the initial
   administrator was set up meanwhile`.
3. Otherwise it stores the new token, 72 hours. The token is neither logged nor emailed.

### ⌛ An Expired Link {: #an-expired-link }

`expired` means the link expired, or was revoked (by a [cancellation](setup_link.md#setup-cancel), for one), and no
token of the variable re-arms it, since one already stored never does. The WARNING ends with the remedy
`run ./dev.py user setup-link`, followed by `, or set a new LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN` when the variable is set.
Which WARNING:

- at the start that writes a new address, the WARNING of the address change ([A new address](#a-new-address));
- otherwise, when the account's latest setup link (by `created_at`, then `id`) was revoked and never consumed
  (`_latest_setup_withdrawn()`): `The initial administrator's setup link was withdrawn (cancelled, or its address
  changed): …`;
- otherwise: `The initial administrator's setup link has expired: …`.

---

## ⏳ The Waiting Administrator

`pending_admin(session)`, built on `registration_service.pending_admin_filter()`, is an inactive account with at least
one `admin_setup` token, none of them consumed.

- An expired or revoked link keeps it waiting, a [cancelled](setup_link.md#setup-cancel) one included.
- A spent link ends the wait, and so does a retired one: the account [set up another way](setup_link.md#set-up-another-way).
- Before `rearmed`, `pending` or `expired`, the account follows the variables (`_follow_variables()`): a different
  `username` or `email` is written, unless another account holds it, which logs an ERROR and keeps the account's own.

### 📧 A New Address {: #a-new-address }

A new address revokes the account's setup links in the transaction that writes it: they went to the earlier address.
Revoked, not retired, so the account still waits. The same address in another A–Z case is no new address: the account
simply takes its spelling.

- A token of the variable never stored re-arms the account at that start (`rearmed`).
- Otherwise no live link is left, and the start is `expired`, with the WARNING `The initial administrator's address
  changed: the setup link handed over before no longer works; run ./dev.py user setup-link` (plus `, or set a new
  LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN` when the variable is set), once.
- The next starts log the WARNING of a withdrawn link, since the latest setup link is revoked, until a new link is
  given.
- A new username alone, or an address another account holds, revokes nothing.

`user_service.update_profile()` revokes the setup links the same way on a real change of the address
(`./dev.py user set-email`). The account then waits for a link of `./dev.py user setup-link`, and a next start whose
`LIBREFOLIO_ADMIN_EMAIL` names another address, the earlier one for instance, writes it, which revokes them again.

### 🚪 Registration While It Waits

The waiting administrator is a `users` row, so `first_account_open()` is false from the first start, and nobody
registers as the first account. `register_user()` applies the mode, `invite` unless `LIBREFOLIO_REGISTRATION` pins
another ([Registration Modes](registration.md#registration-modes)). The step writes `registration_mode` only when it
creates the administrator.

---

## 📤 Delivering the Link

Only after `created` with a generated token. `deliver_setup_link(result, engine=…)`:

1. Writes the link once in the log, at WARNING: `Setup link of the initial administrator, single use: open it to
   choose the password`, with `link` and `expires_at`. `link` is `public_link()`: the full address with
   `LIBREFOLIO_PUBLIC_URL`, otherwise the path, with a `note` asking to put the server's address in front of it.
2. When `require_email()` and `require_links()` allow it, emails the link to the account's address with
   `build_admin_setup()` ([Email Service](../../backend/email/messages.md#kinds)), in the instance's language
   (`instance_language()`).

- The startup runs it in a background task (`asyncio.create_task()`), with a session of its own, so a slow SMTP server
  never delays the start.
- It never raises. An email that cannot go logs `Setup link of the initial administrator not emailed` (INFO), with the
  exception's class in `reason`; the link in the log still works.
- A token from the variable is neither logged nor emailed: the panel that chose it delivers it.

---

## 👥 Several Workers

Each worker runs the step, and only one creates the administrator.

- SQLite runs in WAL with a 30 s `busy_timeout`. A transaction whose first statement writes waits for the write lock;
  one that reads first and writes later can fail at once with *database is locked* if another connection wrote in
  between.
- So `_create_pending_admin()` commits, which ends its reads, and starts with a write, the `registration_mode` row: it
  holds the write lock before it counts the accounts.
- The worker that comes second finds the account, goes on as `pending`, and delivers nothing.
- On a restart, a worker that finds the lock taken while another re-arms or renames answers `pending`, and lets that
  one apply the change.

---

## 🔑 The Setup Route {: #the-setup-route }

`POST /api/v1/auth/setup` `{token, new_password}` (`AdminSetupRequest`, `token` of at most 200 characters) is public.

1. **The [password rules](../security/passwords.md#password-rules) come first**: `400` `PASSWORD_TOO_WEAK` with `rules`, as for
   registration, a reset and a password change. Nothing is read or written, and a valid link stays valid.
2. **`complete_admin_setup(session, token, new_password)` spends the token** with `consume_token()`, as a reset link
   does: of two requests racing for one link, only one gets it. A link that is not a live setup link (used, expired,
   revoked, unknown, of another purpose) changes nothing: `400` `TOKEN_INVALID`.
3. **Otherwise, in one commit**: the bcrypt hash of the new password, computed in a worker thread; the account active;
   its sessions ended (`end_sessions()`: `session_version` + 1); the link's `consumed_by_user_id` set to the account;
   its other setup links revoked.
4. **The answer is the login's**: `200` `AuthLoginResponse`, `show_donation_popup` and `user.whats_new`
   ([What's new](../../frontend/onboarding/deferred-popups.md#whats-new)) included, and the session cookie of
   `_issue_session_cookie()`. The administrator is signed in.

### 🚫 Links Refused at Their Spending {: #links-refused-at-their-spending }

Two links are refused with `400` `TOKEN_INVALID`, before bcrypt ([The Setup Link's Lifecycle](../security/account-token-links.md#setup-link-lifecycle)):

- **The link of an account already active**: the spending is rolled back, and every setup link of the account is
  retired (`token_service.retire_tokens()`), with the WARNING *Setup link refused and retired: the account is already
  active*.
- **The link of an account another of whose setup links was already consumed** (`_setup_spent_before()`): the setup
  done through it, or the links retired. Such a link was left live by a race with a new link. Its WARNING reads
  *Setup link refused and retired: the account was set up before*.

Once the account is set up, by any way, none of its links may set its password, nor make it wait for its setup again
once deactivated.

??? info "Data from an earlier version"

    A database written by an earlier version may hold a live setup link of an account whose setup is done. It is
    refused at its spending like the stray link of a race, with the same WARNING.

### 🔒 Blocked Instance and Inspection

- The route is not in `ALLOWED_WHEN_BLOCKED`: a blocked instance stays blocked until the subscription is paid. On a
  [blocked instance](../security/instance-block.md#instance-block) it answers `401`, like registration, and the link keeps running out
  its 72 hours. The pinned list of `test_instance_block.py` refuses any addition.
- `POST /api/v1/auth/tokens/inspect` takes `purpose: "admin_setup"`: a valid setup link answers `username` and
  `expires_at`, as a reset link does ([Inspecting a Link](registration.md#inspecting-a-link)).

### 🌐 The Web Page

The link opens `/setup`, an anonymous page that reads the token from the fragment, inspects it with the purpose
`admin_setup`, then spends it with `POST /auth/setup` from
[`SetupCard`](../../frontend/components/features/auth/link-cards.md#setupcard), and enters the app signed in:
[Account Link Pages](../../frontend/components/features/auth/link-pages.md#link-pages).

How the setup link is protected (stored by its hash, single use, logged once by design) is in
[Links in Use](../security/account-token-links.md#account-token-links).

---

## 🧪 Tests

| Command | File | Covers |
|---------|------|--------|
| `./dev.py test services admin-bootstrap` | `backend/test_scripts/test_services/test_admin_bootstrap.py` | PURE, every database a private file: the variables and their codes, `issue_token(token=)`, every action, two engines racing for the creation, the expiry to the microsecond, the delivery and the logs, `complete_admin_setup()`, the usage, `user setup-link`, the startup step, set up another way, a new address in the variables, the issue and the re-arm under the write lock, the WARNING of a withdrawn link |
| `./dev.py test api admin-setup` | `backend/test_scripts/test_api/test_admin_setup_api.py` | `POST /auth/setup` and `tokens/inspect` with `admin_setup`: in process on private databases for every case that needs a waiting administrator, on the shared test server only refusals that write nothing |
| `./dev.py test services user-profile` | `backend/test_scripts/test_services/test_user_profile.py` | A new address through `update_profile()` (UPROF-003 to 005) |
| `./dev.py test services account-tokens` | `backend/test_scripts/test_services/test_account_tokens.py` | `retire_tokens()` |
