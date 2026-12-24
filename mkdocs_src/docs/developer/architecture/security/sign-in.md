# 🔑 Sign-in and the Session Cookie {: #authentication-jwt-cookies }

LibreFolio uses **stateless JWT (JSON Web Token)** authentication stored in **HTTP-only session cookies**.

## 🔄 How Login Works {: #how-login-works }

1. User sends credentials to `POST /api/v1/auth/login`
2. Server validates credentials and sets an **HTTP-only cookie** containing the JWT, whose payload is `sub` (the user
   id), `sv` (the account's session version, see [Session Revocation](sessions.md#session-revocation)), `iat` and `exp`
3. The browser **automatically includes** this cookie on all subsequent requests
4. `<img>` tags, `fetch()` calls, and page navigations all send the cookie seamlessly

Before the account is even looked up, the sign-in asks the [failed sign-in limit](passwords.md#login-limit): past it,
the answer is `429` `TOO_MANY_ATTEMPTS`, and no password is checked.

A refused sign-in is logged without what was typed: the field takes an email address too, and no address goes in a
log.

| Log line | Carries |
|----------|---------|
| *Login failed: user not found* | Nothing about the identifier |
| *Login failed: wrong password* | The account's `user_id` |
| *Login failed: user inactive* | The account's `user_id` |

Tests: `./dev.py test api auth`, `TestSignInLogsNoTypedIdentifier` (LOGIN-027 to LOGIN-033, in-process).

!!! success "Why cookies over Bearer headers?"

    HTTP-only cookies are **automatically sent** by the browser for all same-origin requests — including `<img src>`,
    `<link href>`, and AJAX calls. This means uploaded files and plugin assets are served securely without any special
    frontend handling.

## 🪪 Which Account an Identifier Names {: #sign-in-identifier }

The sign-in field takes a username or an email address, and so do «forgot password» and «send the link again»
([Email](../../backend/email/index.md)). All three find the account with
`user_service.get_user_by_username_or_email()`.

**The threat.** If a username could look like an address, account A could take account B's email address as its
username, at registration or with a rename in the Profile (which asks for no password). The lookup could then return A
for B's address: B's sign-ins would be checked against A's password, counted as failures up to the
[failed sign-in limit](passwords.md#login-limit), and B's «forgot password» could find A. Three rules close it.

### 🚫 Rule 1: no `@` in a new username {: #username-no-at }

The reserved character is `USERNAME_RESERVED_CHARACTER` in `backend/app/config/accounts.py`. Spaces, accents, `.`,
`_`, `-` and `+` are taken. Every place that writes a new username refuses the `@`:

| Where | Check | Answer |
|-------|-------|--------|
| `user_service.create_user()` — registration (open, by invitation, the first account) and `./dev.py user create` | `_new_username_refusal()` | `POST /api/v1/auth/register`: `400`; command line: the message after `❌`, exit `1` |
| `user_service.update_profile()`, only for a username that changes | `_new_username_refusal()` | `PUT /api/v1/auth/profile`: `400` |
| `LIBREFOLIO_ADMIN_USERNAME` | `admin_bootstrap_config()` | `AdminBootstrapConfigError` `ADMIN_USERNAME_INVALID`: the start stops |

- **The `400`.** `detail` is
  `{"error_code": "USERNAME_INVALID", "message": "A username cannot contain @: the sign-in reads it as an email address"}`.
  The message is `USERNAME_RESERVED_MESSAGE`; the code is the service's refusal code
  ([Refusals with a code](#username-refusal-codes)).
- **Registration.** `register_user()` raises it as the `RegistrationError` `USERNAME_INVALID`, listed in
  `_REGISTRATION_REFUSALS`.
- **The administrator variable.** The error's message names the variable and the `@`
  ([The Initial Administrator](../access_control/initial_admin.md#initial-admin)). The administrator signs in with
  `LIBREFOLIO_ADMIN_EMAIL` anyway.
- **The app.** The registration card refuses the `@` before sending. The card and the Profile tab word the server's
  refusal with `auth.validation.usernameNoAt`
  ([Registration errors](../../frontend/components/features/auth/sign-in-cards.md#registration-errors),
  [ProfileTab](../../frontend/components/features/settings/profile.md#profiletab)).

### 📮 Rule 2: no address that is another account's username {: #address-not-a-username }

`user_service.address_is_a_username()` compares A–Z case aside (the fold of SQLite's `lower()`). It runs in
`create_user()` and, for an address that changes, in `update_profile()`: registration, the Profile's change of
address, `./dev.py user create` and `./dev.py user set-email`.

- The answer is that of an address already registered: `400` *Email already registered*, a plain string; on the
  command line the same message after `❌`.
- An account may take its own username as its address (`other_than`).

### 🔍 Rule 3: the lookup reads an address first {: #lookup-address-first }

| Identifier | Account found |
|------------|---------------|
| Holds `@` | The account whose email it is, in any A–Z case (`get_user_by_email()`); only when no account has that address, the account whose username is exactly that string |
| No `@` | The account whose username is exactly that string (`get_user_by_username()`); never an address |

Whichever row was written first, no username stands in front of another account's address. Usernames are compared
exactly as written, capitals included.

### 📏 The length of a new username {: #username-length }

`_new_username_refusal()` checks the `@` first, then the length: 3 to 50 characters (`USERNAME_MIN_LENGTH` and
`USERNAME_MAX_LENGTH` in `backend/app/config/accounts.py`). `LIBREFOLIO_ADMIN_USERNAME` follows the same limits.

- **Over HTTP**, registration and the Profile refuse another length before the service, with the `422` of their
  request schemas (`AuthRegisterRequest`, `UpdateProfileRequest`). The `422` must stay first: the app words
  `USERNAME_INVALID` as the rule of the `@` (`auth.validation.usernameNoAt`).
- **On the command line**, `./dev.py user create` stops with `❌ A username must be 3 to 50 characters long`
  (`USERNAME_LENGTH_MESSAGE`), exit `1`, writing nothing.
- **A name an account keeps** is never checked again, for its length or its `@`.

### 🏷️ Refusals with a code {: #username-refusal-codes }

`create_user()` and `update_profile()` answer `(None, error)` on a refusal. `error` is a `user_service.AccountError`:
a `str` subclass holding the message, so a caller that prints or compares it works unchanged, plus a `code`.

| `code` | When |
|--------|------|
| `USERNAME_INVALID` | A new username against its rules: the `@` or the length |
| `USERNAME_TAKEN` | The username belongs to another account |
| `EMAIL_TAKEN` | The address is registered, or is another account's username |
| `USER_NOT_FOUND` | From `update_profile()` |

- `register_user()` and `PUT /api/v1/auth/profile` branch on the code, never on the wording. `USERNAME_INVALID`
  becomes the `RegistrationError` `USERNAME_INVALID`, or the profile's `400` with that `error_code`.
- Any other refusal keeps its plain-string `400`; for registration through the `RegistrationError` `ACCOUNT_EXISTS`
  (not in `_REGISTRATION_REFUSALS`).
- An `AccountError` survives `copy.copy`, `copy.deepcopy` and `pickle` with its code: its `__getnewargs__()` hands
  back the code with the message. `str`'s own would give the message alone, and `AccountError.__new__()` would raise
  `TypeError` (UNAME-032).

??? info "Data from an earlier version"

    A username written before these rules may hold an `@`, or be 2 or 51 characters long. Nothing renames it. Its
    account signs in with its email address, and with that exact name while no account has it as its address;
    `./dev.py user set-email` still finds the account by it. A rename follows the rules above. The administrator's
    side: «Usernames with an @» in [Users & Invitations](../../../admin/users/index.md).

### 🧪 Tests of the identifier rules {: #username-tests }

- `./dev.py test services username-rules` (`backend/test_scripts/test_services/test_username_rules.py`): the `@`
  refused by `user create` and in `LIBREFOLIO_ADMIN_USERNAME`, the rest of the character set taken; an address that is
  a username, in any A–Z case, refused by `register_user()`, `user set-email` and `user create`; a legacy name left as
  it is.
- Same file: UNAME-020 to UNAME-023, a length of 2 or 51 refused by `user create`, `create_user()` and
  `update_profile()`, 3 and 50 taken, a legacy name of either length kept; UNAME-030 and UNAME-031, the code of every
  refusal and `register_user()` deciding on the code; UNAME-032, an `AccountError` copied, deep-copied and pickled.
- `./dev.py test services username-lookup` (`test_username_lookup.py`): an address finds its owner before a legacy
  name written like it, in both orders of the rows; the exact legacy fallback; without `@`, a username only.
- `./dev.py test api username-rules` (`backend/test_scripts/test_api/test_username_rules_api.py`, in-process): the
  registration, profile and login routes, with the takeover scenes above; UNAME-API-12 to UNAME-API-14, both routes
  deciding on the code and a length still refused with `422` first.
- The app: `./dev.py test front-utility core-unit` (`registrationErrors.test.ts`) and
  `./dev.py test front-utility component-unit` (`RegisterCard.test.ts`, `tabs/ProfileTab.test.ts`).

## 🗝️ JWT Secret {: #jwt-secret }

Tokens are signed with HS256 and one key per process, `_JWT_SECRET` in
`backend/app/services/accounts/auth_service.py`, resolved once when that module is imported:

- `configured_jwt_secret()` (`backend/app/config/platform.py`) returns `env_secret("JWT_SECRET")`: the `JWT_SECRET`
  variable when it is not blank, otherwise the content of the file named by `JWT_SECRET_FILE`
  ([Secrets from Files](secrets.md#secrets-from-files)), otherwise `None`.
- An empty or blank `JWT_SECRET` counts as not set: a stray space is never used as a key. Neither variable is a field
  of the Pydantic `Settings`: both are read from the process environment only.
- With `None`, the process falls back to its own `secrets.token_urlsafe(64)`, so every start makes a new key and signs
  every user out. This default is deliberate: keeping sessions across restarts is opt-in.
- A `JWT_SECRET_FILE` that cannot give its secret raises `SecretFileError` during that import. `main.py` imports the
  API router, which imports `auth_service.py`, so the server does not start.

!!! warning "⚙️ Multi-worker support"

    Uvicorn starts its workers with `spawn` on every platform (`uvicorn/_subprocess.py`): each worker re-imports all
    modules and resolves the key on its own. With nothing shared, a token signed by one worker would fail on the
    others. Before launching Uvicorn, `_ensure_shared_jwt_secret()` in `dev.py` makes every worker find the same key:

    1. a non-blank `JWT_SECRET` is kept as it is, and wins over `JWT_SECRET_FILE`;
    2. otherwise, with a non-blank `JWT_SECRET_FILE`, nothing is generated and nothing is removed: every worker reads
       the same file, and a blank `JWT_SECRET` beside it is harmless, since the server ignores it;
    3. otherwise a fresh `secrets.token_urlsafe(64)` goes into `JWT_SECRET`, shared by every worker of that run.

- `dev.py` loads `.env` into the environment first; values already set in the shell win.
- The Docker image starts a single uvicorn worker (`CMD` in the `Dockerfile`) and receives `.env` through the
  `env_file:` of Compose: without `JWT_SECRET` or `JWT_SECRET_FILE`, every container start invalidates all sessions.
- The administrator's side is [Keep Users Signed In After a Restart](../../../admin/index.md#session-persistence).

## ⏰ Token Expiration {: #token-expiration }

- Configurable via [Global Settings](../../../admin/settings/index.md): `session_ttl_hours` (default: 24 hours).
- It is read each time a session cookie is issued: at login, at the setup of the initial administrator, and when a
  password or email change re-issues it. It sets both the token's `exp` and the cookie's `max_age` (24 hours when the
  setting cannot be read), so a new value applies to the cookies issued after it. Not every change
  starts the time again: [Short Sessions](#short-sessions).
- A session from the sign-in provider lasts 24 hours at most, whatever the setting: [Short Sessions](#short-sessions).
- After expiration, the user must log in again: there is no token refresh mechanism.
- The only cookies issued without a login are the one a password or email change sends back to the device that made
  it ([Session Revocation](sessions.md#session-revocation)), and the one that signs in the initial administrator once
  its setup link is spent ([The Initial Administrator](../access_control/initial_admin.md#initial-admin)).

### ⏳ Short Sessions {: #short-sessions }

| Session | Limit | Where it is applied |
|---|---|---|
| From the [sign-in provider](sign-in-provider.md) | 24 hours from the sign-in | `exp` of the token, in `session_length()` |

- **Why.** The provider does not tell LibreFolio that somebody was removed there: they are refused only when they pass
  through it again.
- **Closing the password signs nobody out.** When `password_login` closes it for an account, its open sessions last until
  their token expires; the next sign-in goes through the provider. «Sign out everywhere» in the Users tab ends them
  sooner.
- **What the token says.** `origin: "provider"` is there only for a session from the provider. A token without it counts
  as one from a password.
- **A change is not a sign-in.** After a password or email change, `renew_session_cookie()` keeps `origin`. The new cookie
  lasts the whole `session_ttl_hours` only if a password opened the session and the account may still use one. Otherwise
  it keeps the `exp` of the old one: a change must not put off the return through the provider.
- **`GET /auth/me`** gives `session_origin`, so the login page can say why a session ended.

## 🚪 Logout {: #logout }

- Frontend calls `POST /auth/logout` which clears the session cookie.
- **No server-side blacklist** — logout leaves the session version alone: a copy of the token remains technically
  valid until it expires, or until the account's sessions are ended
  ([Session Revocation](sessions.md#session-revocation)).
- This is acceptable for a self-hosted application with short TTL: a user who fears a copied cookie changes the
  password, which ends every other session of the account.

## 💻 Using curl {: #using-curl }

```bash
# Login and save cookie
curl -s -c cookies.txt -X POST http://localhost:6040/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username": "admin", "password": "yourpassword"}'

# Use cookie for authenticated requests
curl -b cookies.txt http://localhost:6040/api/v1/auth/me

# List brokers
curl -b cookies.txt http://localhost:6040/api/v1/brokers

# Sync FX rates
curl -b cookies.txt -X POST \
  -H "Content-Type: application/json" \
  http://localhost:6040/api/v1/fx/currencies/sync
```
