# 🔐 Secrets and the Instance Key {: #secrets-and-the-instance-key }

LibreFolio reads every secret the same way, from a variable or from a file it names. One of those secrets, the
instance key, is the root of every encryption key the instance uses.

## 📄 Secrets from Files {: #secrets-from-files }

Every secret is read by `env_secret(name)` in `backend/app/config/__init__.py`:

- `JWT_SECRET`, `LIBREFOLIO_INSTANCE_KEY`, `LIBREFOLIO_WEB_LINK_FINDER_API_KEY`, `LIBREFOLIO_SMTP_PASSWORD`;
- the hosting panel's `LIBREFOLIO_BACKUP_DOWNLOAD_TOKEN`, `LIBREFOLIO_WAKE_TOKEN`, `LIBREFOLIO_PANEL_STATUS_TOKEN`;
- `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN`;
- every variable of the plugin settings, secret or not: the derived `LIBREFOLIO_PLUGIN_*` names and the aliases of
  secret fields (`plugin_setting_env()` in `backend/app/config/plugins.py`, see
  [Plugin Settings](../patterns/plugin_settings/secrets.md#environment)).

It takes the first source that is set:

1. `NAME`, when not blank: the secret as written, spaces included.
2. Otherwise `NAME_FILE`, when not blank: the path of a file that holds it, as Docker and Kubernetes mount their
   secrets (`/run/secrets/…`). `~` is expanded; a relative path starts from the project root.
3. Otherwise `None`: no secret.

Blank means empty or whitespace only (`str.strip()` empties it), so a stray space is never used as a key.

The secret in a file is its text without a leading UTF-8 byte order mark, which some Windows editors add, and without
its trailing line breaks (`decode("utf-8-sig").rstrip("\r\n")`). Any other space counts.

`read_secret_file()` raises `SecretFileError` when the file is missing, cannot be read, is larger than 64 KiB
(`SECRET_FILE_MAX_BYTES`), is not UTF-8 text, or is empty or blank (`… is empty or blank`). The message names the
variable and the path, never the content.

Both forms come from the process environment only, never from `.env` directly, like every variable outside the
`Settings` class: `./dev.py` and the `env_file:` of Compose put `.env` there.

`env_secret_origin(name)` names the source for messages without reading the file: `NAME`, `NAME_FILE (<path>)` or
`None` (used by `configured_jwt_secret_origin()` and `configured_instance_key_origin()` in `platform.py`).

When `NAME` and `NAME_FILE` are both set, neither blank, `NAME` wins. `secrets_set_twice()` lists those names for the
[configuration checks](configuration-checks.md#configuration-checks). It covers `JWT_SECRET` and every `LIBREFOLIO_*`
variable, so a new secret named `LIBREFOLIO_*` and read with `env_secret()` needs no list to update.

### 💥 What an Unusable Secret Stops {: #secret-file-failures }

The caller decides what a `SecretFileError` (or an unusable value) means.

| Secret | Read by | When it cannot be used |
|--------|---------|------------------------|
| `JWT_SECRET_FILE` | `configured_jwt_secret()` | The start stops ([JWT Secret](sign-in.md#jwt-secret), [Configuration Checks](configuration-checks.md#configuration-checks)) |
| `LIBREFOLIO_INSTANCE_KEY_FILE` | `configured_instance_key()` | The start stops ([Configuration Checks](configuration-checks.md#configuration-checks)) |
| `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN_FILE` | `admin_bootstrap_config()`, in the startup audit | The start stops, whatever the other variables of the [initial administrator](../access_control/initial_admin.md#initial-admin) |
| `LIBREFOLIO_WEB_LINK_FINDER_API_KEY_FILE` | `web_link_finder_api_key()` in `backend/app/config/plugins.py`, only when a search builds the `apikey` engine | `_build_engine()` in `backend/app/services/assets/web_link_finder.py` logs `web_link_finder: <error>; disabling` and returns no engine: that search finds no links |
| `LIBREFOLIO_SMTP_PASSWORD_FILE` | `email_config_state()` | Email is optional, so it turns off with the problem `SMTP_PASSWORD_UNREADABLE`, logged at startup and shown in Settings › Administration › Email ([Email Service](../../backend/email/configuration.md#config-state)) |
| `LIBREFOLIO_BACKUP_DOWNLOAD_TOKEN` | `backup_download_token()` in `backend/app/config/backup.py`, at startup and at each call of the panel's routes | The server starts; see the panel tokens below |
| `LIBREFOLIO_WAKE_TOKEN`, `LIBREFOLIO_PANEL_STATUS_TOKEN` | `wake_token()` in `backend/app/config/sleep_wake.py`, `panel_status_token()` in `backend/app/config/hosting_panel.py` | The server starts; see the panel tokens below |
| A plugin setting's `_FILE` | the plugin settings | The field gets the problem `invalid_env`; the plugin is not configured until the variable is fixed ([Plugin Settings](../patterns/plugin_settings/secrets.md#environment)) |

**The hosting panel's three tokens** follow one rule. Besides the `SecretFileError` of a broken `_FILE`, a token with
anything but visible ASCII characters (spaces included) or shorter than 32 characters is refused:

| Token | Error | Codes | Startup check | Route answer |
|-------|-------|-------|---------------|--------------|
| Backup download | `BackupConfigError` | `BACKUP_DOWNLOAD_TOKEN_NOT_VISIBLE_ASCII`, `BACKUP_DOWNLOAD_TOKEN_TOO_SHORT` | `backup.panel_token` (`check_panel_token()`) | every panel route: `503` `backup_panel_unavailable` |
| Wake | `SleepWakeConfigError` | `WAKE_TOKEN_NOT_VISIBLE_ASCII`, `WAKE_TOKEN_TOO_SHORT` | `platform.hosting_panel` | `POST /system/wake-sync`: `503` `wake_unavailable` |
| Panel status | `HostingPanelConfigError` | `PANEL_STATUS_TOKEN_NOT_VISIBLE_ASCII`, `PANEL_STATUS_TOKEN_TOO_SHORT` | `platform.hosting_panel` | `GET /panel/status`: `503` `panel_status_unavailable` |

A startup check logs one error line and never stops the start
([Configuration Checks of the Backup](secure-backups-leftovers.md#backup-config-checks),
[Configuration Checks](configuration-checks.md#configuration-checks)). `panel_access()` reads the token again at every
call of its routes ([The Hosting Panel's Access](endpoints.md#panel-access)).

For the backup token, `panel_access(PanelScope.BACKUP)` also logs one error line per refused call,
`The hosting panel's backup token cannot be used: its routes refuse every request`. Its `error` field names the
variable and the path of a file, never the token.

## 🧪 Test Lanes and the Instance's Configuration {: #test-lanes-and-the-instances-configuration }

A test lane runs on the defaults: no secret and no setting of the developer's install (a mail server, the managed
profile, an instance block, account limits) can reach the tests or change their outcome.

**The trust secrets.** A lane never inherits the secrets that make the instance trust a session or decrypt its data.
`configure_test_runtime()` in `scripts/cli_base.py` removes `JWT_SECRET`, `JWT_SECRET_FILE`, `LIBREFOLIO_INSTANCE_KEY`
and `LIBREFOLIO_INSTANCE_KEY_FILE` (`INSTANCE_TRUST_SECRETS` in `backend/app/config/__init__.py`), whether from the
shell or from `.env`. The lane signs sessions with a key made for its run and generates an instance key in its own
data directory.

Every test entry point goes through `configure_test_runtime()`: `dev.py test`, and `dev.py server --test`, which the
`webServer` of Playwright also runs.

- **What it removes**, whatever the origin (`.env`, loaded by `pipenv run` before `dev.py` starts, or the shell):
  every variable `.env.example` documents (`documented_instance_variables()`), every `LIBREFOLIO_*` name and the
  secrets above. Keys of `.env` that are not LibreFolio's (a proxy, `PYTHONPATH`) stay.
- **What it keeps**: what `kept_in_a_test_lane()` keeps. That is `TEST_LANE_KEEPS` (the two ports, the production data
  directory it must stay away from, `HOST`, the log level, `LF_APP_VERSION` frozen by a release job for its gallery,
  Playwright's `LIBREFOLIO_SERVER_WORKERS`) and every `LIBREFOLIO_TEST_*` name (data directory, mode, the lane's
  readiness token, startup timeout).
- **No `.env` behind its back**: in test mode `Settings` does not read `.env` at all (`settings_customise_sources`), so a
  removed setting does not come back from the file.
- **No list to update**: a new variable is named `LIBREFOLIO_*` or documented in `.env.example` (a test requires it).
  A test that needs a setting sets it in its own process, after any helper that configures the lane:
  `setup_test_database()` and its siblings call `configure_test_runtime()`, which would remove it again.

**Settings the lanes set themselves:**

- The [failed sign-in limit](passwords.md#login-limit) is off, since the suites sign in wrongly on purpose.
  `dev.py server --test` sets `LIBREFOLIO_LOGIN_LIMIT=off` for the lane's server after the cleanup.
- `backend/test_scripts/conftest.py` sets the same value in every pytest process that lacks it, and puts it back
  before each test that lost it. The modules that configure the lane at collection remove it, so a value set only
  once at import would leave the limit on in a combined run.
- `dev.py server --test` also sets `LIBREFOLIO_PROBE_RATE_LIMIT=0`: the per-user limit of the
  [provider probe](../../backend/assets/architecture/provider-calls.md#provider-probe) is off, since the E2E suites probe many times
  as one user. Its own tests build their limiters in-process.
- `--lane-setting NAME=VALUE` lets a lane set `LIBREFOLIO_PROFILE`, `LIBREFOLIO_FRAME_PROTECTION`,
  `LIBREFOLIO_FRAME_ANCESTORS` and `LIBREFOLIO_CSP_REPORT_ONLY` (`TEST_LANE_SETTABLE`), none of them a secret, so a
  suite can run on the managed profile.
- `configure_test_runtime()` applies them after the cleanup and hands them down in `LIBREFOLIO_TEST_LANE_SETTINGS`,
  under the kept `LIBREFOLIO_TEST_*` prefix. That variable is the runner's alone: found in `.env`, it stops the lane with
  an error, under `pipenv run` too. See [Lane Settings](../../test-walkthrough/lanes.md#lane-settings).

## 🧬 Instance Key {: #instance-key }

One secret per installation, from which LibreFolio derives its encryption keys
(`backend/app/services/platform/instance_key.py`). Consumers never read the key itself: each asks for a key derived for
its own purpose.

```mermaid
flowchart LR
    A["LIBREFOLIO_INSTANCE_KEY<br/>or its _FILE"] --> K["instance key"]
    B["secrets/instance.key<br/>(generated on first use)"] --> K
    K --> D["derive_key(purpose)"]
    D --> P1["plugins.settings.v1<br/>plugin secrets"]
    D --> P2["plugins.settings.fingerprint.v1<br/>cache fingerprints"]
    D --> P3["accounts.address-probe.v1<br/>address probe"]
    D --> P4["instance.key-check.v1<br/>key check"]
```

The key comes from the first source that is set:

1. `LIBREFOLIO_INSTANCE_KEY`, then `LIBREFOLIO_INSTANCE_KEY_FILE`: `configured_instance_key()` in
   `backend/app/config/platform.py`, which returns `env_secret("LIBREFOLIO_INSTANCE_KEY")`.
2. `<data directory>/secrets/instance.key` (`instance_key_path()`), generated on first use.

A key is a text of at least 32 characters (`INSTANCE_KEY_MIN_LENGTH`); its UTF-8 bytes are the input of the
derivation. The length is the only check, so a key set by the administrator must be random, such as
`secrets.token_urlsafe(32)`, not a passphrase: the derived keys are only as strong as it is.

### 🔑 The Derivation Functions {: #instance-key-derivation }

| Function | What it gives |
|----------|---------------|
| `derive_key(purpose: str, length: int = 32) -> bytes` | This instance's key for `purpose`. Without a configured key, the first call generates the key file. Raises `InstanceKeyError` when the key cannot be used |
| `derive_key_from(key: str, purpose: str, length: int = 32) -> bytes` | The key `derive_key(purpose, length)` gives on an instance whose instance key is `key`. Reads neither the environment nor the data directory, never creates the key file |
| `instance_key_status() -> InstanceKeyStatus` | The state, without creating the key file and without raising |
| `instance_key_path() -> Path` | `get_data_dir() / "secrets" / "instance.key"`: the test data directory in test mode |

**The derivation** is HKDF-SHA256 (RFC 5869, `hkdf_sha256()` on the standard-library `hmac` and `hashlib`) over the
key's UTF-8 bytes, with a fixed salt (`_DERIVATION_SALT`) and
`info = purpose.encode("ascii") + b"\x00" + length.to_bytes(2, "big")`.

- The length is part of the derivation: the same purpose at two lengths gives two unrelated keys, never a key and its
  prefix.
- The same purpose and length give the same bytes while the instance key stays the same; two purposes never get the
  same key.
- `length` goes from 1 to 8160 bytes. `purpose` names the use and its version, such as `plugins.settings.v1`:
  lowercase letters, digits and `. _ : -`, starting with a letter or a digit, at most 128 characters.

**Order of the checks.** Both functions validate `purpose` and `length` first: an invalid one raises `ValueError` before
any key is read or generated. `derive_key_from()` then checks the type of `key` (`TypeError` for anything but a
`str`), then its length (`InstanceKeyError` under `INSTANCE_KEY_MIN_LENGTH`). No message holds the key.

Both validate and derive through the same private helpers (`_check_purpose_and_length()`, then `_derive()`), so the
two cannot drift.

**`InstanceKeyStatus`** holds:

- `source`: `configured`; `generated` when something is at the key file's path (a link that leads nowhere included) or
  its folder cannot be searched; `not_created`;
- `problem`: why the key cannot be used, `None` when it can;
- `path`;
- `loose_modes`: the octal modes of the folder and the file when group or others have any access to the generated key
  (always empty on Windows).

### 🗝️ A Key from Another Installation {: #instance-key-of-another-installation }

`derive_key_from()` serves a key that is not this instance's. Its caller is the check of a restore
(`_plugin_secrets()` in `backend/app/services/platform/instance_backup/staging.py`), which re-encrypts the plugin
secrets that a backup's instance encrypted with its own key.

1. A clear archive leaves that key out. A password-protected one carries it when LibreFolio generated it, as the entry
   `secrets/instance.key`, read into memory and never unpacked ([Secure Backups](secure-backups.md#secure-backups)).
2. The check derives the archive's subkey with `derive_key_from(archive_key, SUBKEY_PURPOSE, SUBKEY_LENGTH)`
   (`plugins.settings.v1`, 32 bytes).
3. It gives it, with this instance's subkey (`settings_subkey()`), to `rekey_plugin_secrets(conn, old_subkey, new_subkey)` in `backend/app/services/plugin_settings/crypto.py`, on a connection to the copy's database.

It derives this instance's subkey only when the copy holds secrets, so checking an archive without any never generates
the key file. Without a key (the archive's or one given for the restore), or with an archive key `derive_key_from()`
refuses, it only counts the secrets this instance cannot read (`count_unreadable_secrets()`).

**A key the administrator kept**, such as a copy of the old `secrets/instance.key`, reaches the restore from the command
line only: `dev.py backup restore --instance-key-file FILE`.

- An upload from the app never brings one: `RestoreStageRequest` holds only `upload_id` and `password`, and the check
  it starts calls `stage_archive()` without `instance_key` (`restore_jobs._run_check()`). `instance_key_invalid` is
  in `RestoreErrorCode` only because that list holds every code `stage_archive()` can raise.
- The command reads the file before it switches to the data directory's owner, so that, started as root
  (`docker compose exec`), it reads a Docker secret only root can read. Read as root, the file must be a regular
  file, reached through no link inside the data directory (the bullet «Secret files read as root» of
  [Secure Backups](secure-backups.md#secure-backups)).
- `stage_archive(..., instance_key=…)` checks the key first, before the lock, any folder or the archive
  (`_refuse_unusable_instance_key()`). A key shorter than `INSTANCE_KEY_MIN_LENGTH` is `StagingError`
  `instance_key_invalid`, «The instance key given is too short: an instance key has at least 32 characters», a
  message without the key or its length.
- A key long enough but not the old instance's is no error: the secrets it should open stay counted as unreadable,
  and the command warns that it reads none of them.
- When the archive carries its own key, that key wins over the one given (`_stage()`), and the command says it does
  not use the file.

Tests: section (i) of `./dev.py test services backup-secure` and the instance-key cases of
`./dev.py test utils backup-cli-restore`. The administrator's side is «The Instance Key of Another Installation» in
[Command-Line Tools](../../../admin/cli_tools/index.md).

### 📁 The Generated Key File {: #instance-key-file }

`_create_key_file()` writes it:

- **Content**: `secrets.token_urlsafe(32)` and a newline: 32 random bytes in base64url, 43 characters, 44 bytes on
  disk.
- **Permissions**: the `secrets/` folder is created with mode `0700`; the file is `0600`, as `mkstemp()` creates it
  (or the `O_EXCL` fallback below).
- **One key wins**: the key goes to a temporary file (`mkstemp()`) in the same folder, flushed and `fsync`ed, then is
  published with `os.link()`, which fails when `instance.key` already exists. Of several workers starting together,
  the first key published stays, and readers never see half a key.
- **Without hard links**: an exclusive create (`O_CREAT | O_EXCL`) still lets only one key in. The file appears before
  its content, so a reader that finds it unusable retries for up to half a second (`_read_generated_key()`: 10 reads,
  50 ms apart).
- **Clean-up**: the temporary file is always removed, and the folder is `fsync`ed where the platform allows it.
- **Never replaced**: `_key_file_present()` looks at the path with `lstat()`, so anything there, a link that leads
  nowhere included, counts as the key file.
- **Unusable is an error, never a new key**: a key file that is empty, blank, too short or unreadable raises
  `InstanceKeyError`, which asks to restore it from a backup, because a new key could not read what the old one
  encrypted. So does a key file that cannot be created.
- **Out of reach is an error too**: a `secrets/` folder that cannot be searched (another owner, mode `0000`) raises
  `InstanceKeyError` (`<path>: the instance key cannot be reached (Permission denied)`). The key may be there, so it is
  neither generated again nor reported as missing.
- **Created on use only**: `ensure_data_dirs()` does not create `secrets/`, and `instance_key_status()` only reads, so
  the file appears with the first `derive_key()` call.
- **Test isolation**: `validate_test_data_dir()` treats `secrets/` and `secrets/instance.key` as managed paths: a test
  lane may not alias the production ones.

### 🚑 A Lost Key File {: #lost-instance-key }

A lost key file looks like a first use: a new key is generated, and nothing the old one encrypted can be read with it.

The plugin settings, whose secrets are the only data stored encrypted under the instance key, make the change visible.
Each row records the `key_id` of the key that encrypted it. From the first start after the change, the startup step
`plugin-secrets-check` logs an error that counts the stored system secrets the current key cannot read, if there are
any ([Plugin Secrets Check](configuration-checks.md#plugin-secrets-check)).

The administrator either puts back `secrets/instance.key` from a copy of the data directory, or enters the secrets
again. A clear archive of the instance backup leaves the key out; a password-protected one carries the generated key,
and its restore re-encrypts the secrets with this instance's ([Secure Backups](secure-backups.md#secure-backups)).

!!! warning "Put the old key back before anyone enters a secret again"

    Saving a secret rewrites its row's `secret_ciphertext` and `key_id` under the current key (`_apply()` in
    `backend/app/services/plugin_settings/service.py`). An old key brought back afterwards reads the rows never entered
    again, but not the ones entered under the new key. So the old key goes back first (LibreFolio stopped, the copy in
    place of the generated file), and secrets are entered again only when no copy exists.

Tests: `./dev.py test services config-secrets` (`env_secret()`) and `./dev.py test services config-instance-key`, whose
section (g) pins `derive_key_from()` to three known answers of `derive_key()`. What the administrator sees and does is
in [Configuration](../../../admin/configuration_secrets/instance_key.md#instance-key), section «The Instance Key».

## 🔏 The Key Check {: #instance-key-check }

A key that is valid but not the one the data was written with starts the instance all the same: the plugin secrets
stop reading, and the log says so only when some are stored. A hosting panel must know it before its nightly backup
pushes a good copy out of the ones it keeps. `backend/app/services/platform/instance_key_check.py` tells it.

**The reference** is `secrets/instance.key.check` in the data directory (`KEY_CHECK_FILE`, folder `0700`, file
`0600`). It holds the 64 hex characters of `key_check_value()`, an HMAC-SHA256 of a fixed label with
`derive_key("instance.key-check.v1")`: not the key, and not a derived key that anything else uses. The folder is not in
the backup (`ARCHIVED_FOLDERS`), and a restore re-encrypts the secrets with this instance's key, so a restore never
moves it.

**`instance_key_state(session) -> "ok" | "mismatch"`** is evaluated at every call and never raises. Nothing is kept in
the process, because a value read once at the start would go stale.

| Situation | State |
|-----------|-------|
| Key not created yet, or unusable | `ok`: nothing to compare (this never generates the key) |
| Check file equal to the current value | `ok` |
| Check file different | `mismatch` |
| Check file unreadable, or not 64 hex characters | `ok`, with one warning per process: a broken file must not stop the backups |
| No check file, at least one stored secret (either plugin table), and none with the current `key_id` | `mismatch` |
| No check file, one readable secret or none stored | `ok` |

**At the start**, the step `instance-key-check` runs right before `plugin-secrets-check` (which stays right before
`stored-currencies`), with no `skip_when`. It calls `run_instance_key_check_at_start()`, which runs
`check_instance_key_at_start()` and never raises:

| Check file | State | What the start does |
|------------|-------|---------------------|
| absent | `ok` | Writes it (exclusive create: of several workers, the first wins) |
| absent | `mismatch` | Writes nothing and logs an error: writing would bless the wrong key |
| present | `mismatch` | Logs an error and rewrites nothing |

**`LIBREFOLIO_INSTANCE_KEY_ACCEPT`** (`instance_key_accept()` in `config/platform.py`, the values of
`awaiting_restore()`) replaces the file with the current key's value, atomically, and logs a warning at every start
while it is set. It is the only way to make a changed key `ok` without the old one. A value that cannot be read stops
the start, in `log_configuration_audit()`.

**Where a mismatch shows:**

- `PanelStatusResponse.instance_key`, a required key of the [panel's status](../access_control/setup_link.md#setup-status).
- `start_panel_backup` answers `409 backup_instance_key_mismatch`, through a dependency declared after the panel's
  credential, so a caller without one learns nothing. `backup_awaiting_restore` keeps its own answer first.
- `_wake_run()` answers the status `instance_key_mismatch` and runs no job.
- `GET /security/checks` adds `platform.instance_key_check` (`error`, `instance.checks.instanceKey.mismatch`), not to be
  confused with the `platform.instance_key` check of an unusable key or loose permissions.

The instance keeps serving: no 423, no page, nothing in `GET /system/instance`. The panel's other backup routes and its
restore are not stopped.

Tests: `./dev.py test services instance-key-check` and `./dev.py test api instance-key-check`. The administrator's side
is «The Key Check» in [Configuration](../../../admin/configuration_secrets/instance_key.md#instance-key-check).
