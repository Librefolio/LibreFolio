# 🖥️ Process Configuration

Startup values — ports, data folder, log level, instance profile, secrets, risk-engine workers — come from `.env` and
the environment. They sit outside the two settings tiers and change only at the next start. The admin-facing list of
every variable is [Configuration](../../../admin/configuration/index.md).

Every one of them is read inside the package `backend/app/config/` (import path `backend.app.config`).

---

## 📥 How the values load

```mermaid
flowchart LR
    DOTENV[".env"] --> SET["Settings (pydantic-settings)"]
    ENVV["process environment"] --> SET
    ENVV --> SEC["section modules: os.environ"]
    LAUNCH["./dev.py server / Compose env_file"] -->|"copies .env"| ENVV
    SET --> GS["get_settings()"]
```

- **`Settings(BaseSettings)`** in `backend/app/config/__init__.py` reads the project-root `.env`. Environment
  variables override it, names are case-sensitive, unknown keys are ignored.
- **In test mode `.env` is not read** (`settings_customise_sources`): a test lane sees only what its runner exported.
- **`get_settings()`** builds a fresh, validated instance on every call. It computes `DATABASE_URL` and applies the
  `LIBREFOLIO_LOG_LEVEL` override.
- **`main.py` calls `get_settings()` at import**, so a mistyped or out-of-range value stops the startup.
- **Profile defaults**: the `managed` profile gives some fields and variables a different default. See
  [Profile defaults](profile_defaults.md).

### 📁 The data directory

`get_data_dir()` picks the data root, in this order:

1. in test mode, `LIBREFOLIO_TEST_DATA_DIR`, or `backend/data/test` (refused if it overlaps production);
2. otherwise `LIBREFOLIO_DATA_DIR`;
3. otherwise `backend/data/prod`.

### 🌐 Variables read outside `Settings`

Most variables are not `Settings` fields: a section module reads them from `os.environ` only. pydantic-settings does
not export `.env` into the environment, so they arrive through the launcher: `./dev.py server` copies `.env` into the
environment (shell values win), Compose uses `env_file:`.

They include the data and test switches (`LIBREFOLIO_DATA_DIR`, `LIBREFOLIO_TEST_DATA_DIR`, `LIBREFOLIO_TEST_MODE`,
`LIBREFOLIO_LOG_LEVEL`, `LIBREFOLIO_TEST_LANE_ID`), the secrets (`JWT_SECRET`, `LIBREFOLIO_INSTANCE_KEY`, both also as `_FILE`), and the
variables of each section module below.

`LIBREFOLIO_DISABLE_DONATION_POPUP` and `LIBREFOLIO_DISABLE_WHATS_NEW` are hidden switches: `./dev.py server --test`
sets both on every test lane. The second turns off the «What's new» window.

---

## 🧩 The package and its section modules

`__init__.py` is the base: constants, data directories, test mode, the secret reader `env_secret()`, the address
reader `env_url()`, `Settings` and `get_settings()`. A new variable goes into the section module of its topic, owned by
the team of that area. Nine section modules exist:

| Module | Topic | Accessors |
|---|---|---|
| `platform.py` | The runtime itself | `scheduler_disabled()` (`LIBREFOLIO_NO_SCHEDULER`), `configured_jwt_secret()`, `configured_jwt_secret_origin()`, `configured_instance_key()`, `configured_instance_key_origin()`, `owning_test_lane_id()`, `ai_export_processes()` (`LIBREFOLIO_AI_EXPORT_PROCESSES`, the most processes an [AI Export](../patterns/ai_export_snapshot.md#processes) uses), `frozen_app_version()` (`LF_APP_VERSION`, the version a release job or `./dev.py docker build` freezes), `instance_blocked()` (`LIBREFOLIO_BLOCKED`), `awaiting_restore()`, `instance_key_accept()`, `instance_deletion_date()` (`LIBREFOLIO_DELETION_DATE`), `support_url()`, and `tos_url()` and `privacy_url()`, the legal pages |
| `accounts.py` | Accounts and registration | `donation_popup_disabled()`, `whats_new_disabled()`, `registration_mode_override()` and `registration_mode_pinned()` (`LIBREFOLIO_REGISTRATION`), `max_users()`, `default_language()`, `default_currency()`, `default_timezone()`, `public_url()`, `billing_url()`, `login_limit_value()` and `login_limit_enabled()`, the switch of the [limit on failed sign-ins](../security/passwords.md#login-limit), and `admin_bootstrap_config()`, the [initial administrator](../access_control/initial_admin.md#initial-admin), its token also as `_FILE` |
| `plugins.py` | Plugins and providers | `web_link_finder_enabled()`, `web_link_finder_engine()`, `web_link_finder_api_key()` (also as `_FILE`), `web_link_finder_ddgs_region()`, `web_link_finder_ddgs_backend()`, `web_link_finder_timeout()`, `web_link_finder_max_results()` (`LIBREFOLIO_WEB_LINK_FINDER_*`); `plugin_setting_env()` and `plugin_setting_env_origin()` for the [plugin settings](../patterns/plugin_settings/secrets.md#environment) (`LIBREFOLIO_PLUGIN_*` and the aliases of secret fields, all also as `_FILE`); `asset_providers_premium()` and `asset_providers_order()` (`LIBREFOLIO_ASSET_PROVIDERS_PREMIUM`, `LIBREFOLIO_ASSET_PROVIDERS_ORDER`) for the [search order](../patterns/asset_plugin_guide/search.md#search-order); `asset_providers_enabled()`, `fx_providers_enabled()` and `enrichers_enabled()` (`LIBREFOLIO_ASSET_PROVIDERS_ENABLED`, `LIBREFOLIO_FX_PROVIDERS_ENABLED`, `LIBREFOLIO_ENRICHERS_ENABLED`), the providers and enrichers active on the instance; `probe_rate_limit()` |
| `email.py` | Outgoing email | `smtp_host()`, `smtp_tls_mode()`, `smtp_port()`, `smtp_user()`, `smtp_password()`, `smtp_sender()`, `smtp_reply_to()`, `smtp_max_per_hour()`, `signup_emails_per_address()`; see [Email Service](../../backend/email/configuration.md#configuration) |
| `sleep_wake.py` | Pauses, shutdown, suspension | The pauses a provider gets after answering HTTP 429 (`provider_cooldown_base_seconds()`, `provider_cooldown_max_seconds()`, `provider_cooldown_settings()`); the shutdown budget (`shutdown_timeout_seconds()`) and uvicorn's share of it (`shutdown_drain_seconds()`, `uvicorn_drain_env()`), see *Stopping the Server* in [Configuration](../../../admin/configuration/index.md); the token of the scheduled wake-up, `wake_token()`, also as `_FILE`, with the rules of the panel's backup token; the idle suspension, `idle_suspend_mode()` and `idle_suspend_minutes()` |
| `backup.py` | Backups and space | `backup_download_token()`, the token a hosting panel presents to download the instance's backups, also as `_FILE`; `backup_max_upload_mb()` and `backup_max_restore_mb()` ([Profile defaults](profile_defaults.md#section-module-variables)); `storage_limit_override_mb()` and `storage_limit_pinned()`; `backup_recipients()` |
| `brim.py` | Broker import | `brim_prewarm_enabled()`, the opt-in [warm-up of the BRIM parse pool](../../backend/brim/architecture/concurrency.md#parse-pool-warm-up); raises `BrimConfigError` on a value it cannot use |
| `hosting_panel.py` | The hosting panel | `panel_status_token()`, the token of the panel's status route, also as `_FILE`, with the rules of the backup token, raising `HostingPanelConfigError`; `panel_public_keys()`, `panel_clock_skew_seconds()` |
| `planner.py` | The PAC's and the Rebalancer's engine | `planner_fixed_seeds()` (`LIBREFOLIO_PLANNER_SEEDS`), read in test mode only |

---

## 🔑 Secrets: `env_secret()` {: #secrets }

A secret goes through `env_secret(name)` in `__init__.py`:

1. `NAME`, when it is not blank;
2. otherwise the content of the file named by `NAME_FILE`, when that is not blank (Docker and Kubernetes secrets);
3. otherwise `None`.

Blank means empty or whitespace only, so a stray space never becomes a key. A `NAME_FILE` that cannot give its secret,
an empty or blank file included, raises `SecretFileError`. The full rules are in
[Security → Secrets from Files](../security/secrets.md#secrets-from-files).

A new secret is named `LIBREFOLIO_*` and read with `env_secret()`: its `_FILE` form then works, and the startup check
of secrets set twice (`secrets_set_twice()`) covers it without a list to update.

`INSTANCE_TRUST_SECRETS` lists, in both forms, the secrets a test runtime never inherits (`configure_test_runtime()` in
`scripts/cli_base.py`), like the rest of the instance's configuration: see
[Security → Test lanes and the instance's configuration](../security/secrets.md#test-lanes-and-the-instances-configuration).

## 🔗 Addresses: `env_url()` {: #addresses }

Every `LIBREFOLIO_*_URL` goes through `env_url(name)` in `__init__.py`:

- an empty or blank value is `None`;
- otherwise the stripped value must be an `http://` or `https://` address with a host name (a name, an IPv4 or an IPv6
  address, with a port or not), and no space, tab or line break inside;
- it must carry no user info: no `@` in its authority, as in `https://user:pass@host`. An `@` in the path, the query or
  the fragment is not user info;
- one trailing slash is removed.

Anything else, `https://` alone included, raises `ValueError`, which names the variable and quotes the value. A value
that holds an `@` anywhere is never quoted: it may carry a user name or a password. The accessor's caller decides what
an invalid address costs, and logs the error.

`support_url()` (`platform.py`) also accepts `mailto:` and one email address, the scheme in any case:

- `?`, `#`, `%`, `,`, `;`, `<`, `>`, `"`, `/` and any whitespace are refused before pydantic's `EmailStr` reads the
  address, without DNS;
- it returns `mailto:` and the address as `EmailStr` normalizes it.

`env_url()` itself stays http(s) only, and so do `tos_url()` and `privacy_url()`, which return `env_url()` of their
variable.

---

## 🚦 What an invalid value costs {: #what-an-invalid-value-costs }

A `Settings` field with an invalid value stops the startup. A section-module variable depends on its reader:

| Variable | Invalid value |
|---|---|
| `LIBREFOLIO_REGISTRATION` | Logged by `registration_service.py`; registration closed ([Registration Modes](../access_control/registration.md#registration-modes)) |
| `LIBREFOLIO_PUBLIC_URL` | Logged; links use the bare path |
| `LIBREFOLIO_BILLING_URL` | Logged; no billing link |
| `LIBREFOLIO_SUPPORT_URL` | `support_link()` (`services/platform/instance_links.py`) logs it once; `GET /system/instance` answers `support_url: null` |
| `LIBREFOLIO_TOS_URL`, `LIBREFOLIO_PRIVACY_URL` | `terms_link()` and `privacy_link()` (same module) log it once per process, `Invalid instance link` with its own `consequence`; `legal` answers `null` for that link and the legal notice shows without it |
| `LIBREFOLIO_AI_EXPORT_PROCESSES` (not a whole number ≥ 1) | Logged at startup; the server chooses, as without it |
| `LIBREFOLIO_MAX_USERS` (not a whole number ≥ 1) | Stops the startup |
| `LIBREFOLIO_DEFAULT_LANGUAGE` (not `en`, `it`, `fr`, `es`) | Stops the startup |
| `LIBREFOLIO_DEFAULT_CURRENCY` (not an ISO 4217 code) | Stops the startup |
| `LIBREFOLIO_DEFAULT_TIMEZONE` (not an IANA name the server knows) | Stops the startup |
| `LIBREFOLIO_ADMIN_*` (unusable) | Stops the startup |
| `LIBREFOLIO_LOGIN_LIMIT` (not `on` or `off`) | Stops the startup |

The startup stops because `log_configuration_audit()` (`services/platform/config_audit.py`) calls
`admin_bootstrap_config()`, `login_limit_enabled()`, `max_users()`, `default_language()`, `default_currency()` and
`default_timezone()`. The last two check the value as the global setting is checked when an administrator saves it
(`validate_global_setting_value`), and name the variable in the error.

Until an administrator saves `default_language`, `default_currency` or `scheduler_timezone`, the global setting answers
with the variable: see [Storage models](storage_models.md#environment-backed).

---

## 📏 Rules for a new variable

- **Read it inside `backend/app/config/`.** A module elsewhere calls a function there instead of reading `os.environ`.
  No exception; the guard test is `./dev.py test services config-package`
  (`backend/test_scripts/test_services/test_config_package.py`).
- **Document it in `.env.example`** (repository root, grouped by function), as a commented line that shows the default.
  The uncommented lines must not change: the file becomes `/app/.env` in the Docker image.
- The guard `./dev.py test services config-env-example` (`backend/test_scripts/test_services/test_env_example.py`)
  checks that the variables the code reads, the `Settings` fields and the variables of the compose files are documented
  there, and that the uncommented lines stay the same.
- **A secret** is named `LIBREFOLIO_*` and read with `env_secret()`; **an address** is read with `env_url()`.
- **A value the `managed` profile changes** follows [Profile defaults](profile_defaults.md).
