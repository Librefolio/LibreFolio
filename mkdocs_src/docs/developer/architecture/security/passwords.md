# 🔏 Passwords and the Sign-in Limit

## 🔏 Password Rules {: #password-rules }

The rules a new password must meet are written once, in `backend/app/services/accounts/password_policy.py`, and every
way of choosing a password applies them. The command line, the API and the app read the same list, so they cannot
disagree on what a strong password is.

- **The rules.** `PASSWORD_RULES`, in this order: `min_length` (value `MIN_LENGTH`, 8), `uppercase`, `lowercase`,
  `digit`, `special`.
- **The check.** `failed_rules(password)` returns the codes of the rules a password misses, in that order; an empty
  list means it meets them all.
- **Unicode classes.** Each class is a Unicode general category (`unicodedata.category()`): an uppercase letter is
  `Lu`, a lowercase one `Ll`, a digit `Nd`. A symbol, for `special`, is any character that is neither a letter (`L*`),
  nor a number (`N*`), nor whitespace. The length counts characters, that is code points.
- **Stored passwords stay valid.** The login never checks the rules: they apply only when a new password is chosen,
  so a stored password that misses them keeps signing in.

!!! example "How characters are classed"

    `É` is an uppercase letter and `é` a lowercase one; `٣` (Arabic-Indic three) is a digit; `€` and `_` are symbols.
    A space is not a symbol. `²` is a number (`No`) but not a digit, so it meets neither `digit` nor `special`.

### 🚪 Where a new password is checked {: #password-rules-entry-points }

Each entry point checks the new password first, as soon as the request body is valid (and, for `change-password`,
the session and the [failed sign-in limit](#login-limit)):

| Entry point | Checked before |
|-------------|----------------|
| `POST /api/v1/auth/register` | The registration mode, the invitation, the user limit, a username holding `@` ([Which Account an Identifier Names](sign-in.md#sign-in-identifier)), and whether the username or the email is taken; for the first account of an empty instance too. A refused registration spends no invitation |
| `POST /api/v1/auth/change-password` | The current password, and the rule that the new one must differ from it |
| `POST /api/v1/auth/password-reset` ([reset links](../access_control/reset_links.md#reset-links)) | The link's token: with a weak password the link is not even read, so a valid link stays valid |
| `POST /api/v1/auth/setup` ([setup link](../access_control/initial_admin.md#initial-admin) of the initial administrator) | The link's token, likewise |
| `./dev.py user create`, `./dev.py user reset` | Anything in the database, the username included: `validate_password()` in `scripts/user_cli.py` is a thin wrapper over `failed_rules()` |

- **The refusal.** The four routes call `_refuse_weak_password()` (`backend/app/api/v1/auth.py`), which answers `400`
  with `{"error_code": "PASSWORD_TOO_WEAK", "message": "The password does not meet the password rules", "rules": […]}`
  in `detail`, `rules` being the codes missed, in the rules' order.
- **Nothing is written**: a refused change or reset leaves the password, the session version and the sessions as they
  were.
- **The command line** prints `❌ Password does not meet security requirements:`, then one line per rule missed that
  starts with its code (`_RULE_MESSAGES`), such as `min_length: the password must be at least 8 characters long`, and
  exits with `1`.
- **The schemas.** `AuthRegisterRequest.password`, `ChangePasswordRequest.new_password`,
  `PasswordResetRequest.new_password` and `AdminSetupRequest.new_password` (`backend/app/schemas/auth.py`) only require
  a non-empty string (`min_length=1`). An empty password is a `422` of the request validation, not
  `PASSWORD_TOO_WEAK`; the length is the policy's rule.

### 📡 The rules in the app {: #password-rules-app }

`password_rules_public()` is the list `GET /api/v1/system/instance` publishes as `accounts.password_rules`:
`[{code, value}]` (`PasswordRuleRead`), `value` being `null` for every rule but `min_length`
([Public instance configuration](../settings/public_instance.md#public-instance-configuration)).

- The app draws and checks that list under every new-password field, in
  `frontend/src/lib/features/auth/passwordRules.ts`
  ([PasswordStrength](../../frontend/components/features/auth/passwords.md#passwordstrength)).
- It uses the same classes: `\p{Lu}`, `\p{Ll}`, `\p{Nd}`, a symbol `[^\p{L}\p{N}\s]`, the length in code points. So a
  rule changed here reaches the interface without a change of its own.
- A code the app does not know is not checked there: the server decides.

### 🔁 Other passwords, the same rules {: #password-rules-other }

- `failed_rules(password, rules=…)` and `password_rules_public(rules=…)` take a list made from these rules instead of
  `PASSWORD_RULES`. With `rules` left `None`, the default, they read `PASSWORD_RULES` at each call, so a change there
  reaches every list made from it.
- `rules_with_minimum_length(n, rules=None)` gives those rules with a minimum length of at least `n` characters:
  raised, never lowered, the other rules and their order kept (`ValueError` for `n` below 1).
- The password of a [secure backup](secure-backups.md#secure-backups) takes the accounts' rules with at least 12
  characters: `archive_password_rules()` and `ARCHIVE_PASSWORD_MIN_LENGTH`, in
  `backend/app/services/platform/instance_backup/secure.py`.
- `GET /backup/instance/options` publishes them in the same `[{code, value}]` shape (`InstanceBackupOptions`). The
  Backup tab draws them with `PasswordStrength` through its `rules` prop, which replaces the instance configuration's
  list.

### 🧪 Tests of the password rules {: #password-rules-tests }

- `./dev.py test services password-policy` (`backend/test_scripts/test_services/test_password_policy.py`):
  POLICY-000 to POLICY-006, the published list, the order of `failed_rules()`, the Unicode classes, the length in code
  points; B4-RULES-01 to B4-RULES-09, `rules=` and `rules_with_minimum_length()`.
- `./dev.py test api auth` (`test_api/test_auth_api.py`, REG-004, CHPWD-005 and PWD-001 to PWD-008): registration and
  password change, the new password checked before the current one, a login that never checks.
- `./dev.py test api registration` (`test_api/test_registration_api.py`, RESET-004, RESET-006, RESET-007 and
  RULES-001 to RULES-003): the reset link and the invitation left unspent, the order of the checks, the first account,
  the `accounts` block.
- `./dev.py test api admin-setup` (`test_api/test_admin_setup_api.py`, SETUP-006, SETUP-007 and SETUP-011): the setup
  link left unspent, the password read before the token.
- `./dev.py test utils dev-cli-image` (`test_utilities/test_dev_cli_image.py`, IMG-031 to IMG-031d):
  `validate_password()`, then `user create` and `user reset` on a copy of the image's files.
- The app: `./dev.py test front-utility core-unit` (`passwordRules.test.ts`) and
  `./dev.py test front-utility component-unit` (`PasswordStrength.test.ts`).

## 🚦 Failed Sign-in Limit {: #login-limit }

The sign-in counts its failures and stops checking passwords once there are too many, so a password cannot be guessed
at the pace bcrypt allows. The module is `backend/app/services/accounts/login_throttle.py`.

- It counts with the [stored sliding-window limiter](../../backend/email/limits.md#attempt-store)
  (`backend/app/services/platform/attempt_store.py`).
- Its functions block (a small file): the routes call them with `asyncio.to_thread()`. Each is one decision, whatever
  it asks and counts.
- It keys the address its callers pass with `client_rate_key()` ([The Client's Address](deployment.md#client-address)).
- At the routes of `auth.py` that address is `rate_limit_address(request)`: `None` behind a local
  [proxy nobody trusts](deployment.md#untrusted-proxy), where only the identifier's limit applies.

```mermaid
flowchart LR
    A["Sign-in"] --> B{"refusal():<br/>a limit full?"}
    B -- yes --> R["429 TOO_MANY_ATTEMPTS<br/>Retry-After, not counted"]
    B -- no --> K["check_password():<br/>+1 pair, +1 address"]
    K -- "full meanwhile" --> R
    K --> C{"Password<br/>right?"}
    C -- no --> F["The attempt<br/>stays counted"]
    C -- yes --> S["The attempt given back;<br/>record_success():<br/>its pair forgotten"]
```

| Limiter | Key | Limit |
|---------|-----|-------|
| `LOGIN_BY_IDENTIFIER` | `failure_key(identifier, address)`: the pair `(identifier_key(identifier), client_rate_key(address))`; without an address, `identifier_key(identifier)` alone | 10 failures in 15 minutes (`WINDOW_SECONDS`) |
| `LOGIN_BY_ADDRESS` | `client_rate_key(address)`: an IPv4 address whole, an IPv6 one by its /64 | 50 failures in 15 minutes |
| `RESTORE_BY_ACCOUNT` | The id of the signed-in account that tries [a password of a backup](restore-check.md#restore-verify-password), with `client_rate_key(address)`; without an address, the id alone | 10 failures in 15 minutes |

**Counted before the check.** An attempt takes its place before bcrypt runs, and the right password gives it back. So
of any number of attempts sent together, no more than the limit are checked: were the failure counted after the check,
all of them would pass the first look.

!!! example "Twenty-five wrong passwords together"

    Twenty-five requests for `alice` leave `203.0.113.5` at the same moment. Ten passwords are checked, fifteen get the
    `429`.

The identifier's key is the typed text, stripped, with A–Z folded and nothing else (`user_service.email_fold()`),
whether an account matches it or not.

**Why a pair.** Whoever knows an owner's email cannot lock the owner out: their failures refuse that identifier from
their own address only. The price is that each address gets its own ten tries per account; the address's fifty still
bound each address, and every guess still runs bcrypt.

!!! example "Ten failures from one address"

    Ten wrong passwords for `alice` from `203.0.113.5` refuse `alice` from there for 15 minutes. From `198.51.100.7`
    her right password signs in, and that sign-in leaves the ten failures of `203.0.113.5` where they are.

!!! example "Which identifiers share a key"

    `" Alice "`, `"ALICE"` and `"alice"` share one key. `"Émile"` and `"émile"` do not: only A–Z is folded.

### 🧰 The functions {: #login-limit-functions }

| Function | Contract |
|----------|----------|
| `refusal(identifier, address) -> RateDecision \| None` | `None` while both limits allow one more failure; otherwise the refusing decision (`allowed` false, `remaining` 0), the longer `retry_after` when both refuse. It only looks (`peek()`): no call counts |
| `check_password(identifier, address, verify) -> bool` | In one decision, looks at both limits and counts the attempt in each (`hit()`), the address's only with an address; then runs `verify()`. Wrong: it stays counted. Right, or an error of `verify()`: that attempt alone is given back (`take_back()`). A full limit raises `TooManyAttemptsError`, with nothing checked or counted |
| `record_success(identifier, address)` | Forgets the pair's failures (`reset()`). The same identifier from other addresses keeps its own, and so does the address: resetting them all would give whoever fails elsewhere ten fresh tries at each sign-in of the owner |
| `check_restored_password(account_id, address, verify) -> bool` | As `check_password()`, for a password of a backup: counted in `RESTORE_BY_ACCOUNT` and `LOGIN_BY_ADDRESS`, never in `LOGIN_BY_IDENTIFIER`, so it closes nobody's sign-in. Nothing empties its count early |
| `failure_key(identifier, address)` | The key of the identifier's limit, as above |
| `identifier_key(identifier)` | The identifier's own key, as above |

- **Without an address** only the identifier's limit applies, under `identifier_key()` alone: one count for every
  request without an address, apart from the pairs. Ten failures through a proxy nobody trusts refuse that identifier
  to everyone behind it, and to nobody who has an address of their own.
- The address is `None` when `rate_limit_address()` gives it behind a
  [proxy nobody trusts](deployment.md#untrusted-proxy), or when `client_address()` finds a connection without one.
- The functions read the limiters from the module when they run, so a test puts limiters of its own in their place
  (`monkeypatch.setattr`).
- **Four checks of a password** call the first three: three routes of `backend/app/api/v1/auth.py`, and «send the link
  again» (`resend_verification()` in `backend/app/services/email/verification.py`, for `POST /email/verification/resend`).
- The three routes pass the address `rate_limit_address(http_request)` gives; the resend gets the same
  `rate_limit_address(request)`, which its route in `backend/app/api/v1/email.py` reads.

### 🛣️ The four routes {: #login-limit-routes }

Each route looks at the limits first, then checks the password with `check_password()` under the same identifier and
address.

| Route | The first look | A wrong password | The right password |
|-------|--------------------------------|------------------|--------------------|
| `POST /auth/login` | `_refuse_too_many_failures(request.username, address)`, before the account is looked up | Stays counted; `401` *Invalid credentials*, an unknown identifier included | `record_success(request.username, address)`, once the cookie is set (note 1) |
| `POST /auth/change-password` | `_refuse_too_many_failures(current_user.username, address)`, before `_refuse_weak_password()` | Stays counted; `400` *Current password is incorrect* | `record_success(current_user.username, address)` |
| `PUT /auth/profile`, when the email changes | `_refuse_too_many_failures(current_user.username, address)`, after the `400` `CURRENT_PASSWORD_REQUIRED` | Stays counted; `400` `CURRENT_PASSWORD_INVALID` | `record_success(current_user.username, address)` |
| `POST /email/verification/resend` | `refusal(identifier, address)` (note 2): `EmailRateLimitedError` with its wait | Stays counted; `401` *Invalid credentials*, an unknown identifier included | `record_success(identifier, address)` (note 3) |

1. **The sign-in's `403`s** of an inactive account, `ACCOUNT_DISABLED` and `EMAIL_NOT_VERIFIED`, which only the right
   password gets, neither count nor reset.
2. **The resend's identifier** is the body's `username` as typed. It is looked at after the email service's
   per-address counter (`delivery.ADDRESS_BUDGET`, shared with the registrations and «forgot password») and before
   the account is looked up.
3. **The resend resets** as soon as the password is checked, before the account's state is read: whatever follows
   resets, the `409` `EMAIL_VERIFICATION_NOT_NEEDED` of an active account and the `403` `ACCOUNT_DISABLED` included.

### 🛑 The refusal {: #login-limit-refusal }

- `_refuse_too_many_failures()` answers `429` with
  `{"error_code": "TOO_MANY_ATTEMPTS", "message": "Too many failed attempts: try again later"}` in `detail` and
  `Retry-After`: the wait of `refusal()` in whole seconds, rounded up, at least 1.
- No bcrypt runs and, at the sign-in, no account is looked up: the same answer, at the same cost, whether an account
  matches or not. It writes no log line of its own.
- An attempt that finds the limit full only at `check_password()` gets the same answer, after the account was looked up,
  whether one matches or not.
- The resend answers with its other limits' `429` instead: `EMAIL_RATE_LIMITED` with `retry_after` in `detail` and the
  same `Retry-After` header, so its page words it as it words them.
- **A refused attempt is not counted**: it takes no place in either limit, so knocking does not push the unlock away,
  and `Retry-After` seconds later the right password signs in.
- **A right password holds a place while it is checked**, a fraction of a second. More than ten sign-ins of one
  identifier, or fifty from one address, at the same instant can meet a `429`, whose `Retry-After` is the full wait:
  a new try succeeds at once.

### 🔑 What shares a count {: #login-limit-shared-counts }

- **One account, two keys.** The identifier counts as typed: an account's username and its email are two keys, so
  alternating them gives one address about 20 guesses per account every 15 minutes, still under the address's 50.
- **The other checks of the current password** count under the account's **username** from the address
  `rate_limit_address()` gives: the pair of a sign-in typed with it from there. So 10 wrong current passwords also lock
  the sign-in by username from that address, and failed sign-ins by username from an address lock the password change
  and the email change from it.
- Deleting one's own account (`DELETE /auth/users/me`) asks for no password: nothing to limit.
- **«Send the link again» shares the sign-in's counts.** It checks the sign-in's credentials without a session, so
  with only the email service's per-address limit it would be a way to try passwords past the identifier's limit.
- It counts under the sign-in's two keys, both ways: wrong passwords at the resend lock the sign-in from their
  address, and failed sign-ins refuse the resend from theirs before its password is checked. Unlike the sign-in, the
  right password resets the pair at once, as the password change and the email change do.
- The email service's own limits stay ([Sending the Link Again](../../backend/email/verification-links.md#verification-resend)).
  `delivery.ADDRESS_BUDGET` is only looked at first, and counts the email that goes, never a try.
- Behind a local [proxy nobody trusts](deployment.md#untrusted-proxy) neither `delivery.ADDRESS_BUDGET` nor the
  sign-in's address count the request, and the resend and the sign-in share the identifier's count alone.

### 🙅 Not limited, on purpose {: #login-limit-not-limited }

- **A wrong token** of an invitation, reset or setup link (`tokens/inspect`, `password-reset`, `setup`, an
  `invite_token` at the registration). The tokens LibreFolio draws are 256 random bits
  ([Single-use Account Tokens](account-tokens.md#account-tokens)), out of reach of guessing, and a limit per address
  would refuse every user behind one NAT.
- **«Forgot password»** checks no password and keeps the email service's own limits
  ([A Forgotten Password](../../backend/email/flows.md#flow-forgot)).

### 🎚️ The switch {: #login-limit-switch }

`login_limit_enabled()` (`backend/app/config/accounts.py`) reads `LIBREFOLIO_LOGIN_LIMIT` at each call, through
`login_limit_value()`: the value as set, stripped, or `None` when it is unset or blank.

| Value | Effect |
|-------|--------|
| Unset, blank, or `on` in any case | The limit is on |
| `off` in any case | Off: `refusal()` answers `None` and `check_password()` only runs the check |
| Anything else, `1`, `true` and `yes` included | `ValueError` naming the variable and the stripped value: `LIBREFOLIO_LOGIN_LIMIT='maybe': expected on or off` |

- `log_configuration_audit()` calls it right after `admin_bootstrap_config()`, so an invalid value stops the start.
- While the limit is off, every start logs the warning of the check `accounts.login_limit`
  ([Configuration Checks](configuration-checks.md#configuration-checks)).

### 🧪 The test lanes run with it off {: #login-limit-test-lanes }

Their suites sign in wrongly on purpose, from one address, against shared accounts.

- **The lane's server.** `dev.py server --test` sets `LIBREFOLIO_LOGIN_LIMIT=off` in its environment, after
  `configure_test_runtime()` has dropped every `LIBREFOLIO_*` of `.env` and of the shell: the lane's server always runs
  with the limit off ([Test lanes and the instance's configuration](secrets.md#test-lanes-and-the-instances-configuration)).
- **pytest.** `backend/test_scripts/conftest.py` sets it in every pytest process too, since the in-process apps of many
  test files share one process and its two limiters. Another fixture there, `attempts_in_memory`, keeps every limit's counts
  in memory, one store per test.
- It sets it at import with `os.environ.setdefault()` (a value already in that process's environment wins). An autouse
  fixture puts that value back before each test that lacks it, because `configure_test_runtime()`, which
  `setup_test_database()` reaches when a test module is imported, removes it at collection.
- The limit's own tests turn it on, or remove it, with `monkeypatch` after that fixture, on limiters of their own.

### 🧮 One count, on file {: #login-limit-memory }

- The failures are in `attempt_limits.sqlite3`, counted by the date: the time the server is off or asleep counts, a
  restart ends no wait, and N worker processes share one count. There is no command to clear them.
- **At most 10,000 keys** per limiter (the limiter's `max_keys`). A new key beyond them evicts the key with the fewest
  failures still in the window, the one whose last failure is the oldest among them
  ([The Sliding-Window Limiter](../../backend/email/limits.md#rate-window)).
- So a spray of fresh identifiers, one failure each, never pushes out an identifier with more failures, locked or one
  short of the lock. Behind a [proxy nobody trusts](deployment.md#untrusted-proxy) no limit per address slows such a
  spray.
- To push out an identifier with n failures, every other key must hold n failures too.

!!! example "The cost of pushing out an identifier"

    An identifier holds 9 failures, one short of the lock. To evict it, the other 9,999 keys must each hold 9
    failures too: about 90,000 failures within 15 minutes, and they buy 9 more guesses.

### 🔀 Behind a reverse proxy {: #login-limit-proxy }

The address must be the visitor's ([The Client's Address](deployment.md#client-address)). Behind a proxy that
LibreFolio does not trust, every visitor has the proxy's address: counted together, 50 failures from anyone, at about
one a second, would refuse every sign-in through it, the right password included.

- So the three routes of `auth.py` pass `rate_limit_address()`. It gives `None`, decided per request, for a request
  from a local peer that carries a forwarding header neither uvicorn nor `LIBREFOLIO_CLIENT_IP_HEADER` applied
  ([Behind a Proxy Nobody Trusts](deployment.md#untrusted-proxy)). Such a request is counted and refused by its
  identifier alone.
- `None` is no key here: the limiter would count it like any other, so `refusal()` and `check_password()` leave the
  address out rather than count every «no address» together.
- The warning logged once per process, `UNTRUSTED_PROXY_SUMMARY`, and the notes behind the check
  `platform.client_address` both come from `forwarded_by_untrusted_proxy()`, which `rate_limit_address()` calls.
- **A public peer's forwarding headers change nothing**: a client on the internet cannot switch its own limit per
  address off by adding one.
- Behind a proxy on a public address that LibreFolio does not trust (a CDN left unconfigured), every visitor still
  shares its address and its 50 failures, until `FORWARDED_ALLOW_IPS` or `LIBREFOLIO_CLIENT_IP_HEADER` gives
  LibreFolio the visitor's.

### 🖥️ In the app {: #login-limit-app }

- **The login page** turns any `429` of the sign-in into `auth.tooManyAttempts` (`loginErrorKey()` in
  `frontend/src/lib/stores/app/auth.ts`, see [LoginCard](../../frontend/components/features/auth/index.md)).
- **The verification notice** words the resend's `EMAIL_RATE_LIMITED` with the minutes to wait
  (`resendFailureMessage()`, [In the Frontend](../../backend/email/verification-frontend.md#verification-frontend)).
- **The password-change modal** words a `429` whose `detail.error_code` is `TOO_MANY_ATTEMPTS` as
  `settings.tooManyPasswordAttempts` (*Too many wrong passwords: wait a few minutes and try again.*), keeping its three
  fields.
- **The Profile tab** words that code the same way, published as `data-error-code`, keeping the new address and the
  typed password ([ProfileTab](../../frontend/components/features/settings/profile.md#profiletab)).
- While the limit is off, the «Security» tab of Settings › Administration lists the warning of `accounts.login_limit`
  and counts it in its badge. The administrator's side is
  [Configuration](../../../admin/configuration_accounts/login_limit.md#login-limit), section «Failed Sign-ins».

### 🧪 Tests of the sign-in limit {: #login-limit-tests }

- `./dev.py test services login-throttle` (`backend/test_scripts/test_services/test_login_throttle.py`): the two limits
  on an injected clock, the A–Z key, the pair per address (ten failures from one address refuse nowhere else), the
  IPv6 /64, no address and no shared count of «no address», a refusal not counted, a success that forgets its own pair
  only, the longer wait, the switch off; the attempt counted while its password is checked, and given back unless wrong.
- `./dev.py test services accounts-checks` (`test_services/test_accounts_checks.py`): `login_limit_enabled()` on, off
  and invalid, the check `accounts.login_limit` in `CONFIG_CHECKS`, the startup audit stopping on an invalid value
  before it logs any check, the import orders in fresh interpreters.
- `./dev.py test api login-throttle` (`test_api/test_login_throttle_api.py`): pure, in-process apps on private SQLite
  files, the limit turned on with limiters of its own on a fake clock. The `429` with an exact `Retry-After` before
  any bcrypt, the same for an unknown identifier, the lock from one address only (the right password from another
  signs in), per address, the password change and the email change under the account's username, the switch.
- Same file, «send the link again»: wrong resends lock the sign-in, failed sign-ins refuse the resend before its
  password, the right password at the resend resets the identifier from that address, a wrong resend counts on the address;
  [`GET /security/checks`](configuration-checks.md#security-checks-endpoint).
- Same file, attempts sent together (section 9, `TestAttemptsTogether`, LT-API-27…30): bcrypt held until every request
  is inside it or answered, at the four routes; the address's limit; the right password and an error leave nothing.
- Same file, behind a local proxy nobody trusts (section 8, `TestUntrustedLocalProxy`, LT-API-20…26): from `lan`,
  `loopback` and CGNAT (`vpn`) peers forwarding `X-Forwarded-For`, `Forwarded` or `X-Real-IP`, fifty failures lock
  nobody else out while the identifier's lock holds; the count without an address and the pairs refuse each other's
  requests in neither direction.
- Same class: a public peer with the same headers, and a local peer without them, keep the lock per address; at each
  of the three routes, a wrong password through the proxy counts on the identifier alone; an address its own failures
  locked refuses its direct requests but not those the proxy forwards.
- `./dev.py test utils rate-window` (RWL-024: a locked identifier stays locked through 1,000 fresh ones, see
  [The Sliding-Window Limiter](../../backend/email/testing.md#testing)).
- `./dev.py test api security-checks` (`test_api/test_security_checks_api.py`, on the lane's server, where
  `accounts.login_limit` is a `warning` since the lane runs with the limit off).
- The frontend's words for the limit: `./dev.py test front-utility component-unit` (`PasswordChangeModal.test.ts` and
  `tabs/ProfileTab.test.ts`, both under `frontend/src/lib/features/settings/`).
