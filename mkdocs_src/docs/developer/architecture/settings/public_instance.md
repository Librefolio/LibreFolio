# 🌍 Public Instance Configuration {: #public-instance-configuration }

`GET /api/v1/system/instance` answers, without a session, what the web app needs to know about the instance before
anyone signs in. Everything in it is public and the same for whoever asks.

The app reads it at startup: the `(app)` layout calls `instanceConfig.load()` when it mounts, before the auth check, and
the sign-in, setup, invitation and password-reset pages load it too. The app works with a self-hosted default until
the server answers (see [Instance configuration](../../frontend/state/app-state/instance-config.md#instance-config)).

```mermaid
flowchart LR
    APP["instanceConfig.load()"] --> EP["get_instance_config()<br/>api/v1/system/instance.py"]
    EP --> S["Settings: profile, LOG_LEVEL"]
    EP --> RS["registration_service.py"]
    EP --> EM["services/email/links.py"]
    EP --> IL["services/platform/instance_links.py"]
    EP --> RG["restore state"]
    EP --> GS["global_settings_service.py"]
```

---

## 📋 The fields

The response is `InstanceConfigResponse` (`backend/app/schemas/system.py`), with ten fields. Every field but `profile`
and `accounts` is optional in the schema, with the default shown.

| Field | Values | Default |
|-------|--------|---------|
| `profile` | `selfhosted` or `managed` | — |
| `mode` | `normal` or `awaiting_restore` | `normal` |
| `restore_interrupted` | `true` while the restore state cannot be read | `false` |
| `restore_interrupted_reason` | `restore_state`, `owner_assignment` or `null` | `null` |
| `accounts` | `AccountsInstanceConfig` | — |
| `email` | `{available, links}` | both `false` |
| `support_url` | an `http(s)` page, `mailto:` and one address, or `null` | `null` |
| `legal` | `{terms_url, privacy_url}` | both `null` |
| `update_check_enabled` | Whether the check for a new release runs on its own | `true` |
| `client_log_level` | `error` or `debug` | `error` |

### 🏷️ `profile`

`selfhosted`, an install run by its owner, or `managed`, an instance a hosting provider runs for its customers.

- **Source:** `LIBREFOLIO_PROFILE`, a field of `Settings`, so it comes from `.env` or the environment like `PORT`.
  Default `selfhosted`; case and spaces around the value are ignored, and any other value stops the startup. Admin
  side: [Configuration](../../../admin/configuration/index.md).
- **Reader:** the web app shows these only once the answer says `selfhosted`: the **Buy Me a Coffee** links (header,
  Help menu, sign-in pages, Settings › About), the update check (at an administrator's sign-in, and **Check for
  updates** in the changelog) and the server commands of **Forgot Password?**. See
  [Instance configuration](../../frontend/state/app-state/instance-config.md#instance-config).

### 🔄 Restore state: `mode`, `restore_interrupted`, `restore_interrupted_reason`

| Field | Meaning |
|---|---|
| `mode` | `awaiting_restore` while the hosting panel restores the instance: every API route but a few answers `423 instance_awaiting_restore`, and the app shows a waiting page |
| `restore_interrupted` | `true` while the state of the instance's restore cannot be read: the instance serves no data, every API route but a few answers `423 instance_restore_interrupted`, and the app shows a page that asks for the administrator |
| `restore_interrupted_reason` | Why `restore_interrupted` is true: `restore_state` (recovered with `backup pending --recover previous`) or `owner_assignment` (recovered with `backup pending --recover owner`); `null` otherwise |

The sources are `awaiting_restore()` (`config/platform.py`), and `restore_interrupted()` and
`restore_interrupted_reason()` (`services/platform/restore_guard.py`).

### 👥 `accounts`

`{registration_mode, registration_locked, first_account_open, password_rules}` (`AccountsInstanceConfig`,
`backend/app/schemas/auth.py`):

| Key | Meaning | Source |
|---|---|---|
| `registration_mode` | The mode in force: `open`, `invite` or `disabled` | `effective_registration_mode()` (`registration_service.py`): the variable, otherwise the `registration_mode` row; so the endpoint is `async`, with a database session |
| `registration_locked` | Whether `LIBREFOLIO_REGISTRATION` pins the mode | The same function |
| `first_account_open` | True while the `users` table is empty, an inactive account counted: the next registration creates the first account, an administrator, whatever the mode. Default `false` | `first_account_open()`, same module |
| `password_rules` | The rules every new password must meet, in order, `[{code, value}]` (`PasswordRuleRead`; `value` only for `min_length`). Default empty: the app then applies its built-in rules (`DEFAULT_PASSWORD_RULES`) | `password_rules_public()` (`password_policy.py`): the same list on every instance |

No count and no limit. Details: [Registration Modes](../access_control/registration.md#registration-modes); why the flag may be
public: [The First-Account Flag](../security/endpoints.md#first-account-open); the rules:
[Password Rules](../security/passwords.md#password-rules).

### ✉️ `email`

`{available, links}` (`EmailInstanceConfig`, `backend/app/schemas/email.py`), never the configuration itself:

- `available` — the instance can send emails now: an SMTP server set, every `LIBREFOLIO_SMTP_*` variable usable, and
  the instance not blocked by its hosting provider;
- `links` — emails with a link can go out too: `available`, and `LIBREFOLIO_PUBLIC_URL` set to an http(s) address.

The source is `email_instance_config()` (`services/email/links.py`), run in a worker thread since it may read the
password file. Details: [Email Service](../../backend/email/api.md#instance-email).

### 🆘 `support_url`

Where the users ask for help: an `http(s)` page, or `mailto:` and one email address.

- **Source:** `support_link()` (`services/platform/instance_links.py`), from `LIBREFOLIO_SUPPORT_URL` through
  `support_url()` (`config/platform.py`; see [Addresses](process_config.md#addresses)).
- **`null`** when unset or invalid; an invalid value is logged once.
- **Reader:** the asset search's «Let us know» row. With `null` it offers a new issue on the project's GitHub on a
  self-hosted instance, and no report link on a managed one. See
  [Asset Search & Link-Finder](../../backend/assets/search_link_finder.md).

### ⚖️ `legal`

`{terms_url, privacy_url}` (`LegalInstanceConfig`, `backend/app/schemas/system.py`): the instance's own terms of
service and privacy policy, each an `http(s)` page or `null`.

- **Source:** `terms_link()` and `privacy_link()` (`services/platform/instance_links.py`), from `LIBREFOLIO_TOS_URL`
  and `LIBREFOLIO_PRIVACY_URL` through `tos_url()` and `privacy_url()` (`config/platform.py`: the rule of `env_url()`,
  no `mailto:`).
- **Never raise:** a value they cannot use is logged once per process, `Invalid instance link` with its
  `consequence`, and published as `null`, as an unset one is.
- **Readers:** the two components of the legal notice, `LegalNotice` and `LegalLinks`
  ([Settings Components](../../frontend/components/features/settings/about.md#legal-notice)).

### 🔔 `update_check_enabled`

The global setting of the same name, always `false` on a managed instance (`get_update_check_enabled()`,
`services/accounts/global_settings_service.py`).

- **Readers:** `checkForNewerRelease()`, which asks nothing while it is `false`, and the changelog, which then
  offers **Check for updates** to administrators only. See
  [When the Update Check Runs](../security/deployment.md#update-check-gate).

### 🖥️ `client_log_level`

How much the web app writes to the browser console about failed API calls. Two states, never the level itself:

- `error` — the server errors, the network failures and the answers that break their schema;
- `debug` — every `4xx` too.

The source is `client_log_level()` (`backend/app/logging_config.py`), from the backend's `LOG_LEVEL`, which
`LIBREFOLIO_LOG_LEVEL` replaces: `debug` when it is `DEBUG` or `TRACE`, in any case, `error` otherwise. Its reader is
`instanceConfig.load()`, which hands it to `setApiConsoleLevel()`: see
[The Browser Console](../security/logs-and-output.md#browser-console).

---

## ➕ Add a field

The team that owns part of the public configuration:

1. adds **one** field to `InstanceConfigResponse`, typed with a model of its own schemas;
2. fills that field in `get_instance_config()` (`backend/app/api/v1/system/instance.py`) with one call to its service;
3. runs `./dev.py api sync`: the field appears in the frontend type `InstanceConfig`, inferred from the generated
   client.

!!! warning "Only what is public and the same for everyone"

    The field holds nothing private and nothing that depends on the user or the session: the endpoint answers without
    a session, to anyone.

## 🧪 Tests

The `legal` part has two runner entries of its own:

- `./dev.py test services legal-links` (`backend/test_scripts/test_services/test_legal_links.py`) — the two variables
  by the rule of `env_url()`, published without ever raising, an invalid one logged once without its secret;
- `./dev.py test api instance-legal` (`backend/test_scripts/test_api/test_instance_config_legal_api.py`) — the field
  set, unset and invalid, `null` and still `200`, the schema and the OpenAPI document, and one anonymous read on the
  lane's server, which sets neither variable.
