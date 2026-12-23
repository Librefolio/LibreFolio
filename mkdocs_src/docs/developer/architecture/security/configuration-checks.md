# 🩺 Configuration Checks {: #configuration-checks }

`backend/app/services/platform/config_audit.py` checks the settings that leave an instance weaker than it should be.
Each check is a function that returns a `ConfigCheck`:

| Field | Content |
|-------|---------|
| `check_id` | Stable id, such as `platform.jwt_secret` |
| `severity` | `ok`, `info`, `warning` or `error` |
| `i18n_key` | Key of its message, for the app (see below) |
| `detail` | The parameters of that message |
| `summary` | The English sentence written to the log |

**Rules of a check.** A check changes nothing, never raises and never puts a secret value in its result. Each judges
the configuration, except `platform.client_address`, which reports what the running server has met since it started:
it is `ok` at startup, so the startup audit never logs it.

**Messages.** The `i18n_key` is written whole in the module of the check, so the i18n usage scan
(`scripts/i18n_usage.py`) sees it. The «Security» tab of Settings › Administration shows these messages, from
[`GET /security/checks`](#security-checks-endpoint) ([SecurityTab](../../frontend/components/features/settings/security.md#securitytab));
the log has the English `summary` instead.

| Prefix | Checks of | i18n subsystem |
|--------|-----------|----------------|
| `instance.checks.*` | the platform: `config_audit.py`, the [plugin secrets check](#plugin-secrets-check) (`plugin_secrets_check.py`), `instance_key_check.py` | `instance` |
| `auth.checks.*` | the accounts: `services/accounts/checks.py` | `auth` |
| `backup.checks.*` | the backup: `services/platform/instance_backup/checks.py` ([Configuration Checks of the Backup](secure-backups-leftovers.md#backup-config-checks)) | `backup` |
| `email.checks.*` | email ([Email Service](../../backend/email/configuration.md#configuration-checks)) | `email` |

```mermaid
flowchart LR
    S["startup step<br/>configuration-checks"] --> A["log_configuration_audit()"]
    A -->|unusable value| X["start stops"]
    A --> R["run_config_checks()"]
    R --> L["log: not ok only"]
    G["GET /security/checks"] --> R
    G --> P["check_plugin_secrets()"]
    G --> K["check_instance_key()"]
    T["Security tab"] --> G
```

## 🗂️ The Checks, in Order {: #check-ids }

`run_config_checks()` evaluates the functions of `CONFIG_CHECKS`, in this order: the platform's ten, then the backup's
four (`BACKUP_CONFIG_CHECKS`), then the accounts' two (`ACCOUNTS_CONFIG_CHECKS`), then email's three
(`EMAIL_CONFIG_CHECKS`), which close it.

| `check_id` | Not `ok` when | Severity |
|------------|---------------|----------|
| `platform.jwt_secret` | Neither `JWT_SECRET` nor `JWT_SECRET_FILE` is set (blank counts as not set): one key per start, the default | `info` |
| `platform.jwt_secret` | The secret is shorter than 32 characters (`JWT_SECRET_MIN_LENGTH`) | `warning`; `error` with `LIBREFOLIO_PROFILE=managed`, where the start stops first |
| `platform.jwt_secret` | `JWT_SECRET_FILE` cannot give its secret | `error` |
| `platform.secrets_set_twice` | A secret is set both as `NAME` and as `NAME_FILE`, neither blank (`secrets_set_twice()`) | `warning` |
| `platform.instance_key` | `instance_key_status()` reports a `problem`, a generated key file out of reach included (`cannot be reached (Permission denied)`) | `error` |
| `platform.instance_key` | The folder or file of the generated key gives group or others any access: the folder should be `0700`, the file `0600` | `warning` |
| `platform.session_cookie` | `SESSION_COOKIE_SECURE=never` | `warning` |
| `platform.client_address` | Since the start, forwarding headers came from an untrusted local peer ([Behind a Proxy Nobody Trusts](deployment.md#untrusted-proxy)) | `warning` |
| `platform.client_address` | Since the start, they came from untrusted public peers only | `info` |
| `platform.frame_protection` | `LIBREFOLIO_FRAME_PROTECTION` is off with `LIBREFOLIO_PROFILE=managed`, or off while `LIBREFOLIO_FRAME_ANCESTORS` lists origins | `warning` |
| `platform.frame_protection` | `LIBREFOLIO_FRAME_PROTECTION` is off, self-hosted, with no list | `info` |
| `platform.csp_report_only` | `LIBREFOLIO_CSP_REPORT_ONLY` is off with `LIBREFOLIO_PROFILE=managed` | `info` |
| `platform.log_level` | `LOG_LEVEL`, after the `LIBREFOLIO_LOG_LEVEL` override, is `DEBUG` or `TRACE` | `info` |
| `platform.hosting_panel` | `LIBREFOLIO_WAKE_TOKEN` or `LIBREFOLIO_PANEL_STATUS_TOKEN`, or its `_FILE`, is set but cannot be used | `error` |
| `platform.test_mode` | `LIBREFOLIO_TEST_MODE` is on outside a test lane | `error`; with `LIBREFOLIO_PROFILE=managed` the start stops first |
| `backup.panel_token` | `LIBREFOLIO_BACKUP_DOWNLOAD_TOKEN`, or its `_FILE`, is set but cannot be used (`backup.checks.panelToken.*`) | `error` |
| `backup.upload_limit` | `LIBREFOLIO_BACKUP_MAX_UPLOAD_MB`, or the profile's entry for it, cannot be used (`backup.checks.uploadLimit.*`) | `error` |
| `backup.restore_limit` | `LIBREFOLIO_BACKUP_MAX_RESTORE_MB` cannot be used, or, while it is unset outside `selfhosted`, the upload limit it follows (`backup.checks.restoreLimit.*`) | `error` |
| `backup.recipients` | `LIBREFOLIO_BACKUP_RECIPIENTS` cannot be used, or is unset in the `managed` profile (`backup.checks.recipients.*`) | `error` |
| `accounts.login_limit` | `LIBREFOLIO_LOGIN_LIMIT=off`, in any case: the [failed sign-in limit](passwords.md#login-limit) is off | `warning` |
| `accounts.login_limit` | Any value other than `on` or `off` | `error` |
| `accounts.owner_email_change` | A change of the owner's address, started by a hosting provider with `LIBREFOLIO_ADMIN_EMAIL`, waits or is blocked | `info` or `warning` |
| `email.smtp`, `email.smtp_encryption`, `email.links` | see [Email Service](../../backend/email/configuration.md#configuration-checks) | |

The backup's four checks, with each state, key and `detail`, are in
[Configuration Checks of the Backup](secure-backups-leftovers.md#backup-config-checks) (`backup.recipients`:
[Sealed Backups](sealed-backups.md#sealed-backups)).

**Notes on the platform's rows:**

- **`platform.jwt_secret`, short secret**: the summary names its origin (`configured_jwt_secret_origin()`):
  `The session signing key from JWT_SECRET is … characters long: …`, or `from JWT_SECRET_FILE (<path>)`.
- **`platform.client_address`**: `instance.checks.clientAddress.untrustedProxy` (summary `UNTRUSTED_PROXY_SUMMARY`) or
  `instance.checks.clientAddress.publicForwarding` (summary `PUBLIC_FORWARDING_SUMMARY`). `detail` is
  `{"headers": …}`, the names met, such as `"X-Forwarded-For, X-Real-IP"`.
- **`platform.hosting_panel`**: `instance.checks.hostingPanel.unusable`, `detail` `{"variables": …}`, the unusable
  variables in that order, comma-separated, never a value. Their routes answer `503`
  ([The Hosting Panel's Access](endpoints.md#panel-access)).
- The summary adds each variable's code (from `wake_token()`, `panel_status_token()`), `FILE_UNREADABLE` for a
  `SecretFileError`: `A hosting panel token cannot be used, and its route answers 503 to every call: LIBREFOLIO_WAKE_TOKEN (WAKE_TOKEN_TOO_SHORT)`.
- `platform.hosting_panel` is `ok` as `instance.checks.hostingPanel.off` while neither token is set, and
  `instance.checks.hostingPanel.ok` while each one set can be used. The backup token has `backup.panel_token`.

## 🛡️ The Managed Profile's Switches {: #managed-profile-switches }

`check_frame_protection()` and `check_csp_report_only()` read `get_settings()` and give no `detail`. In the managed
profile both switches are on ([The Content-Security-Policy and Frame Protection](response-headers.md#managed-headers)):
frame protection is on in the code too. A check is not `ok` when its switch is off there: a value set in the
environment or in `.env`, or, for the report-only policy, the entry lost from the table.

| Check | Off in `managed` | `ok` states |
|-------|------------------|-------------|
| `platform.frame_protection` | `instance.checks.frameProtection.offManaged`, summary `LIBREFOLIO_FRAME_PROTECTION is off in the managed profile: any site can show LibreFolio in a frame; the managed profile turns it on` | `instance.checks.frameProtection.on` |
| `platform.csp_report_only` | `instance.checks.cspReportOnly.offManaged`, summary `LIBREFOLIO_CSP_REPORT_ONLY is off in the managed profile: browsers list no Content-Security-Policy violation; the managed profile turns it on` | `instance.checks.cspReportOnly.on`; `instance.checks.cspReportOnly.offSelfHosted` |

- `on` means the switch is on, in any profile.
- `platform.frame_protection` off outside `managed` is an `info` (`instance.checks.frameProtection.offSelfHosted`,
  summary `LIBREFOLIO_FRAME_PROTECTION is off: any site can show LibreFolio in a frame`): the owner's choice.
- Off while `LIBREFOLIO_FRAME_ANCESTORS` lists origins is a `warning` in every profile
  (`instance.checks.frameProtection.offWithList`): the list has no effect.
- For `platform.csp_report_only`, `offSelfHosted` is off outside `managed`, the self-hosted default, and `ok`.
- `platform.csp_report_only` is only an `info`: the wider policy it adds only reports and never blocks, and the
  enforced policy is on in every profile.
- The managed expectation is written in the check, never read from `PROFILE_DEFAULTS`. Read there, an entry lost from
  the table would change the expectation along with the value, and nothing would show.
- No value is refused at run time: a provider may turn a switch off on purpose. The checks only show it, in the
  startup log and in [the checks on demand](#security-checks-endpoint). To let a hosting panel frame the app, list its
  origin in `LIBREFOLIO_FRAME_ANCESTORS` instead.

## 🧪 Test Mode Outside a Test Lane {: #test-mode-check }

`check_test_mode()`, the last of the platform's checks, gives the same result in every profile.

| State | `i18n_key` | Severity |
|-------|------------|----------|
| Test mode off | `instance.checks.testMode.off` | `ok` |
| On, in a test lane | `instance.checks.testMode.testLane` | `ok` |
| On, outside a test lane | `instance.checks.testMode.outsideTestLane` | `error` |

**Test mode on** means `is_test_mode()`: `LIBREFOLIO_TEST_MODE` is on by the one switch rule, `switch_on` (`backend/app/utils/switch.py`): `1`, `true`, `on` or `yes`, in any case, spaces around ignored.

**A test lane** is a process that owns a `LIBREFOLIO_TEST_LANE_ID` the readiness probe accepts: 16 to 128 characters
once stripped (`owning_test_lane_id()`, `TEST_LANE_ID_MIN_LENGTH` and `TEST_LANE_ID_MAX_LENGTH` in
`backend/app/config/platform.py`). `GET /system/test-lane-health` declares its token with the same two constants.

- `configure_test_runtime()` in `scripts/cli_base.py` sets the lane id with `ensure_test_lane_id()`, 32 characters,
  for the test runner (`dev.py test`, its shared backend and its in-process pytest), for `dev.py server --test` and for
  the gallery's servers.
- `configure_server_runtime()` (`dev.py server`) sets `LIBREFOLIO_TEST_MODE=0` and removes the lane id.
- The lane id is no barrier against an attacker, since whoever writes the environment is the operator: it tells a
  configuration mistake from a test lane.

**The error's result**: `detail` `{"data_dir": …}`, the test data directory in use (`str(get_data_dir())`), and the
summary `TEST_MODE_OUTSIDE_LANE_SUMMARY`: `LIBREFOLIO_TEST_MODE is on outside a test lane: test-only providers are served, the data are kept in the test data directory <data_dir> and .env is not read; unset it on a production instance`.

**Why it matters.** `dev.py server` always turns test mode off, but a server started without it (`uvicorn` directly,
a service unit) takes `LIBREFOLIO_TEST_MODE` from its environment as it is. In test mode:

- the test-only providers, `mockprov` and the two of `mockfx` (`MOCKFX`, `MOCKFX_FAIL`), are served, since
  `provider_registry` withholds a `test_only` plugin only while test mode is off;
- `get_data_dir()` moves to the test data directory, `LIBREFOLIO_TEST_DATA_DIR` or `backend/data/test/`, where what is
  entered meanwhile is saved;
- `Settings` reads no `.env` (`settings_customise_sources`), so the profile that counts is the one in the process
  environment, where a container's `environment:` or `env_file:` puts it.

In the managed profile the start stops on the error (`ManagedTestModeError`, [below](#startup-stops)); in the
self-hosted profile it goes on, with the error in the log and in [the checks on demand](#security-checks-endpoint).

??? info "Where test mode cannot start at all"

    - **On the production data**: `get_test_data_dir()` runs `validate_test_data_dir()`, which rejects a test
      directory that overlaps or holds the production data.
    - **In the image as shipped**: it starts `uvicorn` directly (the `CMD` of the `Dockerfile`), but `backend/data/` is
      not in the image and `entrypoint.sh` hands only `LIBREFOLIO_DATA_DIR` to the server's user, which therefore
      cannot create the default test data directory.
    - `configure_logging()` creates `<data directory>/logs` while `backend.app.main` is imported, so the import stops
      on a `PermissionError` before any check.
    - This is read from the `Dockerfile`, `entrypoint.sh` and `logging_config.py`, and reproduced outside a container
      with a folder the server cannot write; it is not tried in a container.

Tests: sections (h) and (i) of `./dev.py test services config-audit`
(`backend/test_scripts/test_services/test_config_audit.py`): the three states, with the true and false spellings of the
variable, a blank lane id and lane ids around the probe's two bounds; the same result in every profile; the startup
log record; the managed stop with its exact message, the JWT stop staying first.

## 👤 The Accounts' Checks {: #accounts-checks }

`ACCOUNTS_CONFIG_CHECKS` in `backend/app/services/accounts/checks.py` holds `check_login_limit()` and
`check_owner_email_change()`; `config_audit.py` unpacks it into `CONFIG_CHECKS` right before `EMAIL_CONFIG_CHECKS`.

**`accounts.login_limit`** is `ok` as `auth.checks.loginLimit.ok` while the limit is on.

- `off`, however written: `auth.checks.loginLimit.off`, one fixed summary `LIBREFOLIO_LOGIN_LIMIT=off: failed sign-ins are not limited; turn it back on unless this is a test instance`.
- Any other value: `auth.checks.loginLimit.invalid`, `detail` `{"value": <the value, stripped>}`, as
  `login_limit_value()` reads it. The start stops on such a value ([below](#startup-stops)), so this error shows only
  for a value read after the start.
- It reads the variable only through `backend/app/config/accounts.py`, `login_limit_enabled()` and
  `login_limit_value()`, never from `os.environ`: the rule of the configuration package ([Settings System](../settings/index.md)).

**`accounts.owner_email_change`** reads, in memory, `instance_owner.startup_change_state()`, never an address:

| State | `i18n_key` | Severity |
|-------|------------|----------|
| `pending` | `auth.checks.ownerEmailChange.pending` | `info` |
| `blocked` (another account holds the new address) | `auth.checks.ownerEmailChange.blocked` | `warning` |
| none waiting | | `ok` |

**Imports.** Like email's module, `checks.py` imports `ConfigCheck` inside the check, when it runs, and under
`TYPE_CHECKING` for its annotation. `config_audit` imports it to build its tuple, so either module can be imported
first.

## 🛑 What Stops the Start {: #startup-stops }

The `configuration-checks` step of the lifespan (`STARTUP_STEPS` in `backend/app/services/platform/app_lifespan.py`)
runs `log_configuration_audit()` in a thread (`asyncio.to_thread`), right after the `Starting LibreFolio` line. It stops
the start on a value the server must not run with, each error naming its variable, in this order:

1. **The JWT secret**: `configured_jwt_secret()`. An unreadable `JWT_SECRET_FILE` raises `SecretFileError` (in
   practice the import of `auth_service.py` has already failed on it). With `LIBREFOLIO_PROFILE=managed`, a configured
   secret shorter than `JWT_SECRET_MIN_LENGTH` raises `WeakSecretError`; in the self-hosted profile it stays a
   `warning`.
2. **Test mode outside a test lane**, with `LIBREFOLIO_PROFILE=managed`: `ManagedTestModeError` (a `RuntimeError`),
   whose message names the test data directory in use. In the self-hosted profile it stays an `error` and the start
   goes on.
3. **The instance's state**: `instance_blocked()`, `instance_deletion_date()` and `awaiting_restore()`
   (`backend/app/config/platform.py`) raise `ValueError` on a `LIBREFOLIO_BLOCKED`, `LIBREFOLIO_DELETION_DATE` or
   `LIBREFOLIO_AWAIT_RESTORE` they cannot read.
4. **The key check's override**: `instance_key_accept()` raises `ValueError` on a `LIBREFOLIO_INSTANCE_KEY_ACCEPT` it
   cannot read ([The Key Check](secrets.md#instance-key-check)).
5. **The initial administrator**: `admin_bootstrap_config()` (`backend/app/config/accounts.py`) raises
   `AdminBootstrapConfigError` on an unusable `LIBREFOLIO_ADMIN_*` value (never naming the token), and `SecretFileError`
   on an unreadable `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN_FILE`, on an instance with accounts too
   ([The Initial Administrator](../access_control/initial_admin.md#initial-admin)).
6. **Account settings** (same module), each a `ValueError` naming the variable and the value:
   `login_limit_enabled()` (a `LIBREFOLIO_LOGIN_LIMIT` other than `on` or `off`,
   [Failed Sign-in Limit](passwords.md#login-limit)), `max_users()` (`LIBREFOLIO_MAX_USERS` not a whole number of at
   least 1), `default_language()` (`LIBREFOLIO_DEFAULT_LANGUAGE` not `en`, `it`, `fr` or `es`), `default_currency()`
   and `default_timezone()` (`LIBREFOLIO_DEFAULT_CURRENCY`, `LIBREFOLIO_DEFAULT_TIMEZONE`).
7. **A configured instance key**: `instance_key_status()` with `source == "configured"` and a problem raises
   `InstanceKeyError`. The administrator chose that source, so the server does not start without it.
8. **The log**: every check that is not `ok` is logged at its severity, with the `summary` as the event and `check` and
   `detail` as fields. A generated key file gone bad or out of reach is logged as an error, and the start goes on.

The message of `ManagedTestModeError`:

```text
In the managed profile LIBREFOLIO_TEST_MODE must not be on outside a test lane (no LIBREFOLIO_TEST_LANE_ID of 16 to 128 characters): test-only providers would be served and the data kept in the test data directory <path>; unset LIBREFOLIO_TEST_MODE
```

On a blocked instance, a warning `Instance blocked by its hosting provider (LIBREFOLIO_BLOCKED): …`, with
`deletion_date`, goes to the log: see [Instance Block](instance-block.md#instance-block).

Tests: `./dev.py test services config-audit` (the order of `CONFIG_CHECKS`; the two managed switches in every state, a
`PROFILE_DEFAULTS` entry removed included, section (g)); `./dev.py test services admin-bootstrap` (the stop on a
`LIBREFOLIO_ADMIN_*` value); `./dev.py test services accounts-checks` (`accounts.login_limit` and the stop on a
`LIBREFOLIO_LOGIN_LIMIT` value). What the administrator sees and does is in
[Configuration](../../../admin/configuration_security/startup_checks.md#startup-checks), section «Startup Checks», and in the app in
«Security» of [Global Settings](../../../admin/settings/index.md).

## 🧩 Plugin Secrets Check {: #plugin-secrets-check }

`backend/app/services/platform/plugin_secrets_check.py` finds the secrets of the
[plugin settings](../patterns/plugin_settings/secrets.md#secrets) that the instance key cannot read: a lost
`secrets/instance.key` generated again, data restored without its `secrets/`, another `LIBREFOLIO_INSTANCE_KEY`.

It needs the database, and `CONFIG_CHECKS` run before the `database` step, so it cannot be one of them.
`check_plugin_secrets(session) -> ConfigCheck` returns a `ConfigCheck` all the same, so the «Security» tab shows it with
the others and links its finding to the Plugins tab
([SecurityTab](../../frontend/components/features/settings/security.md#securitytab)). Unlike the functions of `CONFIG_CHECKS`,
it can raise, on a database error for one.

**How it counts.** It asks `plugin_secrets_key_status(session)` (`backend/app/services/plugin_settings/crypto.py`),
which counts by `key_id`, without decrypting, the stored secrets of each scope that the current key did not encrypt, or
all of them when the key cannot be used.

- While no secret is stored it reads no key at all, so a fresh install never generates the key file at this step.
- With secrets stored, it derives the subkey with `derive_key()`, which generates a missing key file as any first use
  does: after a lost key file, every stored secret counts against the new key.

| `check_id` | Not `ok` when | Severity |
|------------|---------------|----------|
| `platform.plugin_secrets` | At least one stored `system` secret cannot be read | `error` |

The error has `i18n_key` `instance.checks.pluginSecrets.unreadable` (an ICU plural on `count`), `detail`
`{"count": <system count>}` and the summary `Stored plugin secrets that the instance key cannot read: <N>. Enter them again in the plugin settings, or restore the instance key they were saved with`. Otherwise the check is `ok`
(`instance.checks.pluginSecrets.ok`, no `detail`).

Only the `system` count reaches the result and the log, by the rule of the plugin settings: a user's secrets are that
user's, who sees them `unreadable` in their own settings and enters them again. So when only user secrets are
unreadable, the check is `ok`.

**At the start**, the step `plugin-secrets-check` (`STARTUP_STEPS`, after `global-settings`, `admin-bootstrap` and
`restore-commit`) runs `log_plugin_secrets_check()`:

- it opens an `AsyncSession` on `get_async_engine()` and logs a result that is not `ok` at its severity, as
  `log_configuration_audit()` does (the `summary` as the event, `check` and `detail` as fields); `ok` logs nothing;
- it never raises: when the check fails, it logs the warning `Plugin secrets check could not run`, whose `error` field
  holds the class name of the exception, never its message, and the start goes on;
- a row keeps its `key_id` until its secret is saved again (a clear deletes the row), so the error comes back at every
  start until the secrets are entered again or the old key is restored.

Tests: `./dev.py test services plugin-secrets-check`
(`backend/test_scripts/test_services/test_plugin_secrets_check.py`), and the step's place in
`./dev.py test services app-lifecycle`. What the administrator sees and does is in
[Configuration](../../../admin/configuration_security/startup_checks.md#startup-checks), section «Startup Checks».

## 📋 The Checks on Demand {: #security-checks-endpoint }

`GET /api/v1/security/checks` (`backend/app/api/v1/security.py`, a router with `prefix="/security"` and the tag
`Security`, included by one line of `api/v1/router.py`) evaluates the checks now, for administrators only
(`require_admin`: `401` without a session, `403` *Admin access required* for a member).

It runs `run_config_checks()` in a worker thread (`asyncio.to_thread`: some checks read files, such as the instance
key), then `check_plugin_secrets(session)` and `check_instance_key(session)`
([The Key Check](secrets.md#instance-key-check)) on the request's session. It answers every result in that order, the
`ok` ones included, so a page can show what is not.

| Model (`backend/app/schemas/security.py`) | Fields |
|-------------------------------------------|--------|
| `SecurityChecksResponse` | `items`: a list of `SecurityCheckRead`; `notices`: a list of `AdminNoticeRead` |
| `SecurityCheckRead` | `check_id`; `severity`, `ok`, `info`, `warning` or `error`; `i18n_key`; `detail`, the parameters of the message |
| `AdminNoticeRead` | `notice_id`; `tab`, `admin` or `backup`; `section`, `sync`, `memory` or none; `severity`, `warning` |

An item never carries the English `summary`, which may name a host or a path (nor does
[`GET /email/status`](../../backend/email/api.md#api-status)), and never a secret value.

### 🔔 The Notices Beside the Checks {: #admin-notices }

The same answer carries the other things an administrator should look at. The app shows them as dots and numbers only,
so a notice says which one it is and where it lives, and carries no text
(`services/platform/admin_notices.py`, run in a worker thread):

| `notice_id` | When | Where |
|---|---|---|
| `scheduler.current_price`, `scheduler.history_sync`, `scheduler.profile_read` | That job raised at least 3 runs in a row (`consecutive_failures`); none while the scheduler is switched off | `admin`, `sync` |
| `storage.near_limit` | A space limit is set and the data folder holds more than 90 % of it | `admin`, `memory` |
| `backup.restore_rolled_back` | The last restore was rolled back | `backup` |
| `backup.stale` | More than 30 days without a sound backup ([the reminder](#backup-reminder)) | `backup` |

A source that cannot be read gives no notice and a `warning` in the log: the checks are answered all the same.

#### 👁️ Seen notices {: #admin-notices-seen }

A notice goes off for an administrator once they opened the place that shows it. The security checks have no such
thing: they stay until solved.

Each notice names its occurrence, `event`:

| Notice | `event` | A new one is |
|---|---|---|
| A scheduler job | The last run that ended (`last_run_at`), `never` when none | A streak after a run that ended: a run that raises leaves `last_run_at` alone |
| `storage.near_limit` | `over` | The space above the share again, after a reading found it at or below |
| `backup.restore_rolled_back` | The end of the restore | Another restore that ends rolled back |
| `backup.stale` | The date the count starts from, and how many 30 days went by | Each further 30 days without a backup, or a count started by a new one |

- **Stored** on the account, in [`users.seen_admin_notices`](../database/users_access.md#seen-admin-notices), so it
  holds on every device. A value that cannot be read leaves every notice on.
- **Told** by `POST /security/notices/seen` (administrators only, `204`): `{notices: [{notice_id, event}]}`, the pairs
  the page received. An occurrence born in the meantime stays on.
- **Answered.** `GET /security/checks` lists only what the asking administrator has not seen.
- **The space has no date.** A reading that finds it at or below the share, or without a limit, forgets it for every
  account. A dip that no reading sees does not count: the notice stays off.
- **No data change.** The column is one the [data-changed mark](endpoints.md#data-changed-mark) ignores.

**Who asks.** The web app reads it through one store, once per page load, for the «Security» tab of
Settings › Administration ([SecurityTab](../../frontend/components/features/settings/security.md#securitytab)).

- The sidebar's connection line asks first, on the first page an administrator opens, to show the tab's count as a dot
  on every page ([The sidebar's dot](../../frontend/components/features/settings/security-dot.md#security-attention-dot)).
- The Settings page asks before the tab is opened, so its badge counts, and shares that read; the tab reads again on
  «check again».
- A member's app never asks. On a [blocked instance](instance-block.md#instance-block) the route is not on the
  allow-list: an administrator gets `423`.

#### 🗓️ The backup reminder {: #backup-reminder }

`services/platform/backup_reminder.py` alone says when a backup is overdue, from the
[date of the last backup](../database/data_directory.md#last-backup):

- **Overdue** is more than 30 days since `sound_at`, or since `counting_since` while there is no backup.
- **A date that cannot be read** gives no reminder: it is not «never backed up».
- **Two readers.** The `backup.stale` notice, and `backup_reminder` of `GET /backup/instance/jobs`
  (`last_backup_at`, `days_ago`, `overdue`), the line of the Backup tab. The dot goes off once seen; the line stays.

### 🧭 Help for Each Check {: #check-help-map }

Each check has help, and who can solve it decides which. The map is
`frontend/src/lib/features/instance/checkGuides.json`:

- `server`: every check of `GET /security/checks`, in the order of its answer;
- `browser`: the findings the browser adds to the tab, `accounts.openRegistration` (`OPEN_REGISTRATION_NOTICE_ID`,
  [The Open-Registration Warning](endpoints.md#open-registration-warning)) and `platform.blockedScript`.

| Value | Who solves it | What the tab shows |
|-------|---------------|--------------------|
| `{"kind": "guide", "path": "admin/<page>/#<anchor>"}` | The administrator, alone | The «Guide» button |
| `{"kind": "support"}` | Only whoever hosts the instance: `platform.hosting_panel`, `backup.panel_token`, `accounts.owner_email_change` | «Contact support» |

- **A guide's path** is below `/mkdocs/` without the language, which `DocsLink` adds, such as
  `admin/configuration_security/#frame-protection` for `platform.frame_protection`.
- A limit that applies to a self-hosted instance too (`backup.upload_limit`, `backup.restore_limit`) is a `guide`.
- `checkGuides.ts` reads the map: `checkHelp(id)` gives the object, `checkGuidePath(id)` the path of a `guide` and
  `undefined` for a `support`.

**Drawing the choice.** `CheckHelp.svelte` (`frontend/src/lib/features/instance/components/`) is rendered by
`SecurityTab.svelte` on every row, `passed` for the folded ones.

- A guide: `security-guide`.
- A support check that has not passed: `check-support`, a link built by `supportChannel(supportUrl, {githubFallback: false})` and `reportHref()` (`frontend/src/lib/features/support/supportChannel.ts`) from the instance's
  `LIBREFOLIO_SUPPORT_URL` (`support_url` of `GET /system/instance`).
- That link is a `mailto:` with subject and body, or the http(s) page, opened in a new tab, with `title` and `body` in
  its address.
- Without a usable address there is no link and no GitHub issue (it would be public): `check-support-missing`, a line
  that tells the user to contact whoever provides the service.

**The report** is `buildCheckReport()` (`checkSupportReport.ts`). It has no field for anything but the check's code,
its severity, the instance's address (`location.origin`), the app version and the date: no user, no email address, no
secret, no parameter of the check.

**A new check needs its entry**, and the anchor of a `guide` must be an explicit `{: #… }` of the English page.

- `./dev.py test services config-audit` fails when a check of the server has no entry, or an entry no check.
- `./dev.py test front-utility core-unit` (`checkGuides.test.ts`) fails when an anchor is missing, or when a
  translation gains or loses one: a ratchet, whose baseline in the test goes to zero after the release's translation.

Tests: `./dev.py test api login-throttle` (in-process: `401` and `403`, every check once, as `run_config_checks()`,
`check_plugin_secrets()` and `check_instance_key()` evaluate them, `accounts.login_limit` `ok` with the limit on and a `warning` with `off`, no
secret value in the body, nor the SMTP server and user that a summary names) and `./dev.py test api security-checks`
(on the lane's server: `accounts.login_limit` a `warning`, since the lane runs with the limit off;
`platform.jwt_secret` and `platform.plugin_secrets` listed; a member `403`, no session `401`).
