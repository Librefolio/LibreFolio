# 🚪 Registration, Invitations and the User Limit

Who may create an account, and how many accounts an instance may hold. The rules are in
`backend/app/services/accounts/registration_service.py`, the account changes in `user_service.py`, and the variables
in `backend/app/config/accounts.py` (administrator side: [Configuration](../../../admin/configuration/index.md), section
«Accounts and Sign-ups»). The administrator an operator names in the environment has its own page:
[The Initial Administrator](initial_admin.md#initial-admin).

---

## 🎚️ Registration Modes {: #registration-modes }

`effective_registration_mode(session)` returns a `RegistrationModeState(mode, locked)`:

- `LIBREFOLIO_REGISTRATION` when it is set, with `locked=True`. Blank counts as unset; case and surrounding spaces are
  ignored.
- Otherwise the global setting `registration_mode` ([Settings System](../settings/index.md)), with `locked=False`.

| Mode | `POST /api/v1/auth/register` accepts |
|------|--------------------------------------|
| `open` | Anyone. An `invite_token` is optional, but must be a valid invitation when given, and then sets the role |
| `invite` | Only a valid invitation |
| `disabled` | Nobody, invitations included |

### 🌱 The Default Mode

- The default is `invite`, with one source: `GLOBAL_SETTINGS_DEFAULTS` in `backend/app/schemas/settings.py`.
- The startup seeding writes it on a new install, and `get_setting_value()` answers it while the row is missing: the
  service passes no fallback of its own.
- The seeding creates only missing rows, so an existing install keeps its row, whatever its value.
- An install that holds accounts but no row keeps registration `open`: step 5 of migration `005_release_1_3_0_schema`
  writes that row before the seeding runs ([`GLOBAL_SETTING`](../database/users_access.md#global-setting)). An upgrade
  never closes registration in silence.

### 🧯 Invalid Values Fail Closed

- A `LIBREFOLIO_REGISTRATION` that is not a mode makes the mode `disabled`, and still locks the setting:
  `registration_mode_pinned()` only asks whether the variable is set.
- A stored value that is not a mode also reads as `disabled`.
- Either is logged by `_report_invalid()` as the error event *Invalid account configuration*, with `problem` (the
  variable or the row, and its value) and `consequence` (*registration stays closed until it is fixed*).
- `_report_invalid()` is a `functools.cache`, so each problem is logged once per process. The startup
  [configuration checks](../security/configuration-checks.md#configuration-checks) do not cover these variables.

---

## 📝 What a Registration Answers

`register_user()` holds the rule of `POST /api/v1/auth/register` (`AuthRegisterRequest`, with an optional
`invite_token`) and owns its transaction. The route checks the password before calling it, so `PASSWORD_TOO_WEAK`
comes first.

| Situation | Outcome |
|-----------|---------|
| A `password` that misses a [password rule](../security/passwords.md#password-rules) | `400` `PASSWORD_TOO_WEAK` with `rules`, the codes missed. Before anything else, the first account included |
| No account at all (`first_account_open()`) | Created as an administrator, whatever the mode, the limit and the invitation's role |
| Mode `disabled` | `403` `REGISTRATION_DISABLED` |
| Mode `invite`, no `invite_token` | `403` `INVITE_REQUIRED` |
| A token that is not a valid invitation (unknown, of another purpose, expired, used, revoked) | `400` `INVITE_INVALID` |
| A valid invitation | Created in the invitation's role (`grants_admin`), the limit not checked |
| Mode `open`, no `invite_token` | Created as a regular account, within the [user limit](#user-limit) |
| A `username` holding `@` | `400` `USERNAME_INVALID`, the first account included |
| Username or email taken, or an email that is another account's username, in any A–Z case | `400`, plain-string `detail`: *Username already taken*, *Email already registered* |

Details of the rows:

- **Nothing written on a refusal**: a weak password, an invalid invitation or a refused username writes nothing, and an
  invitation given with it stays unspent.
- **The first account with an invitation**: the invitation must be valid, otherwise `400` `INVITE_INVALID` and the
  instance stays empty. The registration spends it as any other does, and its link then reads `consumed`.
- **A valid invitation**: the account and the consumption (`consumed_by_user_id`) are committed together. The limit is
  not checked: the invitation already holds its place.
- **`USERNAME_INVALID`** is the first check of `create_user()`, after the mode and the invitation: the sign-in reads an
  `@` as an email address ([Which Account an Identifier Names](../security/sign-in.md#sign-in-identifier)).
  `register_user()` raises it from the code of the service's refusal, never from its wording. A username outside 3 to
  50 characters gets `422` from `AuthRegisterRequest` first.
- **Taken username or email**: any refusal of `create_user()` other than `USERNAME_INVALID` (`USERNAME_TAKEN`,
  `EMAIL_TAKEN`) becomes the `RegistrationError` `ACCOUNT_EXISTS`, which `_REGISTRATION_REFUSALS` does not list.

The refusals with a code answer `{"error_code": …, "message": …}` in `detail`, plus `rules` for `PASSWORD_TOO_WEAK`.
Two requests racing for one invitation cannot both spend it: `consume_token()` is one conditional `UPDATE`, and the
loser rolls back with `INVITE_INVALID`.

### ✉️ With Email Verification

With `require_email_verification` on, every account but the first is created inactive, with a verification token that
holds its place ([Email Verification](../../backend/email/verification.md#verification)):

- The answer says `verification_required: true` and `verification_email: "sending"`; the email goes after it.
  `"sending"` means queued, not delivered. Without verification, `verification_email` is `null`.
- When the client address already had the emails of `LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS` registrations in the hour
  (20 by default), the answer says `"held"`: the account waits without its email, and the sign-in tells its owner to
  ask for the link again.
- With no email able to carry a link, `409` `EMAIL_VERIFICATION_UNAVAILABLE`, and nothing is created: an invitation
  stays unspent.

### 🧭 What the Login Page Knows

`GET /api/v1/system/instance` publishes the effective state as
`accounts: {registration_mode, registration_locked, first_account_open, password_rules}` (`AccountsInstanceConfig`):

- `first_account_open`, from `first_account_open(session)`, is true while the `users` table is empty; the login page
  then offers **Register here** whatever the mode. No count, no limit
  ([Public instance configuration](../settings/public_instance.md#public-instance-configuration); why the flag may be public:
  [The First-Account Flag](../security/endpoints.md#first-account-open)).
- With `LIBREFOLIO_ADMIN_EMAIL` the instance is never empty while it serves: the startup creates the waiting
  administrator first, so the mode decides ([The Initial Administrator](initial_admin.md#initial-admin)).
- `password_rules` is the list of [password rules](../security/passwords.md#password-rules), `[{code, value}]`
  (`PasswordRuleRead`), the same on every instance: the app checks a new password while the user types.

---

## ✉️ Invitations {: #invitations }

An invitation is an `invite` [account token](../security/account-tokens.md#account-tokens): 7 days, single use, link
`/invite#token=…`, and no `user_id`, as its account does not exist yet.

- **Created** by `create_invite()`, from `POST /api/v1/users/invites` or `./dev.py user invite`, with `grants_admin`,
  `email` and `created_by_user_id` (`NULL` from the command line). It flushes and does not commit.
- **Refused** in mode `disabled` (`REGISTRATION_DISABLED`), and on a full instance (`USER_LIMIT_REACHED`) unless
  called with `enforce_limit=False`, as only the command line does.
- **The email is a suggestion, not a constraint.** It records whom the invitation is for, and
  `POST /api/v1/auth/tokens/inspect` returns it to whoever holds the token. Registration never compares it with the
  new account's address.
- **Listed** by `list_pending_invites()`: the live ones (not consumed, revoked or expired), oldest first.
- **Revoked** by `account_links.revoke_link(session, link_id)`, which answers `not_found` or `not_revocable` for
  anything that is not a live, revocable link. It flushes and does not commit.
- **Spent** only by the account it opens, in `open_account()`: a registration, as above, or the first
  [sign-in from the external provider](../security/sign-in-provider.md#provider-who).

### 🔎 Inspecting a Link {: #inspecting-a-link }

`POST /api/v1/auth/tokens/inspect` `{token, purpose}` is public and writes nothing. `purpose` is `invite`,
`password_reset` or `admin_setup` ([The Setup Route](initial_admin.md#the-setup-route)).

- It answers `{status, purpose}`, the status being `valid`, `expired`, `consumed`, `revoked` or `unknown` (also for a
  token of another purpose).
- Only a valid token adds `expires_at`, with `grants_admin` and `email` for an invitation, or `username` for a reset or
  setup link.

---

## 📏 The User Limit {: #user-limit }

`LIBREFOLIO_MAX_USERS` (unset or blank: no limit) bounds the places counted by `user_usage()`, each account counted
once:

- the active accounts (`users.is_active`);
- the live invitations;
- the inactive accounts that wait: those holding a live email-verification token
  ([Email Verification](../../backend/email/verification.md#verification)), and the administrator waiting for its setup
  ([Places and the Users tab](setup_link.md#places-and-the-users-tab)).

A deactivated or deleted account frees its place. An invitation holds one from its creation until it is revoked or
expires, and hands it to the account it opens. An account waiting for its email verification holds one while its link
is live.

!!! example "Places on a small instance"

    `LIBREFOLIO_MAX_USERS=5`. The instance has 3 active accounts, 1 live invitation and 1 account waiting for its email
    verification with a live link: 5 places taken. A new invitation is refused until one of them frees its place.

### 🧯 An Invalid Limit

- A value that is not a whole number of at least 1 makes `max_users()` raise `ValueError`. `log_configuration_audit()`
  calls it, so the start stops with an error that names the variable.
- The registration check `_max_users()` reads such a value as a limit of 0, logged like an invalid mode, for a process
  the audit does not guard. `GET /panel/status` answers `users_limit: null` for it, never a 500.

### 🚦 Where the Limit Is Checked

| Request | When `used >= max_users` |
|---------|--------------------------|
| `POST /auth/register` without an invitation | `409` `USER_LIMIT_REACHED`, with no numbers and no link (the caller is anonymous) |
| `POST /auth/register` with a valid invitation, or for the first account | Not checked |
| `POST /users/invites` | `409` `USER_LIMIT_REACHED` with `limit`, `used` and `billing_url`, counted under the write lock |
| `PATCH /users/{user_id}` reactivating an account | The same `409`, counted under the write lock, unless the account `holds_place()` |
| `./dev.py user create`, `user invite`, `user activate` | A warning, then the command goes ahead |

- **Registration**: the account is inserted, then counted in the same transaction; over the limit, it rolls back. The
  first writer holds SQLite's write lock until it commits, so two registrations racing for the last place cannot both
  take it.
- **Under the write lock**: of two requests that saw the last free place, the second sees the first and answers `409`;
  the `PATCH`'s `409` carries the counts read under the lock ([Decided under the write lock](admin_api.md#decided-under-the-lock)).
- **Reactivation**: an account waiting for its email verification with a live link already holds its place
  (`holds_place()`). Once the link has expired, it needs a free place like any other. Promotions, demotions and
  deactivations are not checked.
- **The command line** warns `The instance is at its limit (LIBREFOLIO_MAX_USERS: <used> of <max> places taken): the
  command line <action> anyway`, `<action>` being `creates the account`, `creates the invitation` or `reactivates the
  account`.
- `user activate` prints no warning for an account that already holds its place: one waiting for its email
  verification with a live link (`holds_place()`), or the initial administrator waiting for its setup
  (`registration_service.is_pending_admin()`). Checked by `./dev.py test utils dev-cli-image`.

### 💳 The Billing Link

`billing_link()` returns `LIBREFOLIO_BILLING_URL` to administrators only: in `usage.billing_url` of `GET /users`, in the
`409` `USER_LIMIT_REACHED` of the administrator routes, and in `billing_url` of `GET /system/block`, the page of a
blocked instance ([Security → Instance Block](../security/instance-block.md#instance-block)).

An invalid `LIBREFOLIO_BILLING_URL` or `LIBREFOLIO_PUBLIC_URL` is treated as unset and logged like an invalid mode, with
its own `consequence`: *the billing link stays hidden until it is fixed*, or *links show the bare path until it is
fixed*.

---

## 🚧 Over the Limit {: #over-the-limit }

The state «over the limit» is **never stored**: `user_limit_service.over_limit_state()` reads it from the accounts every
time (`active > max_users`, one `COUNT`). No limit, or a limit `max_users()` cannot read, is never over. A restore needs
no code of its own: the restored accounts are counted like any other.

```mermaid
flowchart TD
    A[Request of a signed-in user] --> B{allowed for everyone?}
    B -- yes --> OK[answers as usual]
    B -- no --> C{active > limit?}
    C -- no --> OK
    C -- yes --> D{administrator and on the admin list?}
    D -- yes --> OK
    D -- no --> E[423 user_limit_exceeded]
```

- **The dependency** `refuse_when_over_limit` (`backend/app/api/v1/user_limit.py`) is the fourth of the `/api/v1`
  router (`router.py`), after the block, the awaiting-restore mode and the interrupted restore; the first that stands
  answers.
- **The lists**: `ALLOWED_WHEN_OVER_LIMIT` is `ALLOWED_WHEN_BLOCKED` less the six routes of the administrator's backup.
  `ALLOWED_WHEN_OVER_LIMIT_ADMIN` holds those six and the two routes of the choice. The app's own restore is in
  neither list.
- **Signing in through the provider** is on the list, so an administrator without a password reaches the choice. Only a
  [linked and active account](../security/sign-in-provider.md#provider-closed) comes in.
- **`GET /users/over-limit`** lists the active accounts: who is `protected`, how many brokers each owns alone.
- **`POST /users/over-limit/resolve {keep_user_ids}`** deactivates the others in **one transaction** under SQLite's
  write lock, as `update_user_status(is_active=False)` does (sessions end, links retired), never `delete_user`.
- **Its refusals**: `409` `NOT_OVER_LIMIT`; `422` `UNKNOWN_USER`, `TOO_MANY_KEPT`, `PROTECTED_MISSING`, `NO_ADMIN_KEPT`.
- **Who stays**: the managed owner ([Protected Accounts](admin_api.md#account-protection)); with none, the
  administrator who chooses. At least one administrator stays.
- **Places**: live invitations are revoked newest first, only as far as the kept accounts need their places. Accounts
  waiting for a verification keep theirs.
- **The web app** shows `UserLimitPage` instead of the app on the first `423 user_limit_exceeded`
  (`frontend/src/lib/features/instance/userLimit*.ts`, the same shape as the instance block).

---

## 🧪 Tests

| Command | File | Covers |
|---------|------|--------|
| `./dev.py test services registration` | `backend/test_scripts/test_services/test_registration_service.py` | The variables, the effective mode, the usage, invitations, every branch of `register_user()`, the limit under a race |
| `./dev.py test api registration` | `backend/test_scripts/test_api/test_registration_api.py` | Registration by mode, inspection, the password reset, the password rules on both, the `accounts` block, the locked setting |
| `./dev.py test services user-limit` | `backend/test_scripts/test_services/test_user_limit.py` | The state «over the limit» and the choice of who stays |
| `./dev.py test services user-limit-api` | `backend/test_scripts/test_services/test_user_limit_api.py` | The dependency, its two lists, and the two `over-limit` routes |
