# 🗃️ Storage Models

User Settings and Global Settings are stored in two different ways, on purpose.

| | User Settings | Global Settings |
|---|---|---|
| Storage | **Typed columns** on the per-user `UserSettings` row | **Key-value rows** in the `GlobalSetting` table |
| Who reads | The user themselves (`GET /api/v1/settings/user`) | Any signed-in user (`GET /api/v1/settings/global`); `401` without a session |
| Who writes | The user themselves (`PUT /api/v1/settings/user`) | Administrators only (**Global Settings** tab of Settings › Administration, or `PATCH /api/v1/settings/global/bulk`) |
| Examples | `language`, `base_currency`, `avatar_url`, `ui_preferences` (with `theme` and `chart_line_shape` inside) | `session_ttl_hours`, `registration_mode`, `scheduler_*`, `default_currency` … |

The app reads the global settings for every user: the `globalSettings` store loaded at bootstrap (the default currency,
the upload limit of the Files page) and the instance defaults of the Preferences tab. Only administrators see the
**Global Settings** tab. The login page reads none of them: what it needs before sign-in is in
[`GET /system/instance`](public_instance.md#public-instance-configuration).

---

## ⚖️ Why two models

Per-user preferences are few and fixed: they benefit from typed columns with defaults on row creation. Global settings
are an open key space that administrators extend without a migration.

For the same reason two services stay separate:

- `settings_service.py` — user and global CRUD;
- `global_settings_service.py` — typed read helpers for global keys.

Both are in `backend/app/services/accounts/`.

---

## 🎨 Interface preferences

`theme` and `chart_line_shape` are not columns. They live in one JSON column, `UserSettings.ui_preferences`
(`UIPreferences`, `backend/app/schemas/settings.py`), created by migration `005_release_1_3_0_schema` (step 8).

- **Every key is optional.** A key the user has not chosen follows the global default (`default_theme`,
  `default_chart_line_shape`); `FALLBACK_UI_PREFERENCES` in `settings_service.py` covers a global value that cannot be
  read.
- **A new preference** is one more field of `UIPreferences`, then `./dev.py api sync`, with no migration.
- **A write is partial.** In a `PUT /api/v1/settings/user` the `ui_preferences` object changes only the keys it names;
  a key sent as `null` is removed and follows the global default again.
- **A size guard** refuses a write that would leave the column longer than `UI_PREFERENCES_MAX_BYTES` (2048 bytes of
  JSON).

`_settings_read()` in `settings_service.py` builds every answer that carries the user's settings (`UserSettingsRead`):
`language`, `base_currency`, `avatar_url`, `ui_preferences` through `_readable_ui_preferences()`, which tolerates a
stored value it cannot read, and `ui_preference_defaults`.

---

## 🌐 Global settings at runtime

### 🌱 Seeding

Missing rows are seeded at every startup by the `global-settings` step of the lifespan (`_initialize_global_settings()`
in `backend/app/services/platform/app_lifespan.py`). The same idempotent seeding runs from the CLI, in a host terminal:

```bash
./dev.py user init-settings        # creates only missing keys (INSERT ... ON CONFLICT DO NOTHING)
```

There is no API route for it: global settings are initialised at application start and from the CLI only.

### 📖 Reading

- **Typed on read.** Values are stored as strings next to their `value_type`; `get_setting_value()` in
  `global_settings_service.py` converts them: `int`; `bool`, true for `true`/`1`/`yes`/`on`; `json`. An unparsable
  `int` reads as `0`.
- **A missing row** of a known key falls back to `GLOBAL_SETTINGS_DEFAULTS`. The `default` argument of
  `get_setting_value()` answers only for a key that table does not know.
- **No cache.** Every read goes to the database, so a saved value reaches all workers at once: this is why an
  administrator's change needs no restart.

### 🔗 Values that follow an environment variable {: #environment-backed }

`effective_stored_value()` in `global_settings_service.py` decides when a variable or the profile stands behind a
global setting. `get_setting_value()` and `GET /api/v1/settings/global` both answer that value.

| Setting | Follows | Until |
|---|---|---|
| `default_language` | `LIBREFOLIO_DEFAULT_LANGUAGE` | An administrator saves the setting |
| `default_currency` | `LIBREFOLIO_DEFAULT_CURRENCY` | An administrator saves the setting |
| `scheduler_timezone` | `LIBREFOLIO_DEFAULT_TIMEZONE` | An administrator saves the setting |
| `backup_cleanup_max_mb` | `250` on a `managed` instance | An administrator saves the setting |
| `backup_cleanup_max_days` | `30` on a `managed` instance | An administrator saves the setting |
| `storage_limit_mb` | `LIBREFOLIO_STORAGE_LIMIT_MB`, when usable | Always |
| `update_check_enabled` | Off on a `managed` instance | Always |

«Saved» means the row's `updated_by_user_id` is set: the row the startup seeds has none. From the administrator's
first save on, the row wins, even when it says the default again. An unusable variable stands for nothing here: the
startup audit is what stops on it ([Process configuration](process_config.md#what-an-invalid-value-costs)).

### ✏️ Writing: `PATCH /api/v1/settings/global/bulk`

`update_global_settings()` in `settings_service.py` is all or nothing. It checks, in this order:

1. every key exists — otherwise `404`;
2. no key is pinned by an environment variable — otherwise `409` `SETTING_LOCKED_BY_ENV`, with `key` and `variable`
   in `detail`;
3. every value passes its type and its entry in `GLOBAL_SETTINGS_CONSTRAINTS` (ranges, choices, formats), and the
   active profile accepts it — otherwise `422`, naming every refused key;
4. a setting turned on can be honoured now — otherwise `409` with the reason's code.

Only then are all the values written, in one commit, with `updated_by_user_id` set to the administrator.

- **Profile refusal:** a `managed` instance refuses `backup_cleanup_max_mb` = `0`, since its volume is fixed. The age
  may be switched off.
- **Turning on email verification:** `require_email_verification` goes from off to on only while an email with a link
  can go out; otherwise `409` `EMAIL_VERIFICATION_UNAVAILABLE` (`GlobalSettingUnavailableError`). Turning it off always
  works.
- **The scheduler dialog** also checks its own ranges before saving: 1–1440 minutes, 1–365 days, at least one time and
  one day.

### 🔒 Pinned settings {: #pinned-settings }

Three settings cannot be written while a variable pins them (`_PINNED_BY_ENV` in `settings_service.py`):

| Setting | Pinned while |
|---|---|
| `registration_mode` | `LIBREFOLIO_REGISTRATION` is set, valid or not |
| `storage_limit_mb` | `LIBREFOLIO_STORAGE_LIMIT_MB` is set to a usable value |
| `update_check_enabled` | `LIBREFOLIO_PROFILE` is `managed` |

While `LIBREFOLIO_REGISTRATION` is set, the `registration_mode` row decides nothing. `GET /api/v1/settings/global`
still returns the stored value; the mode in force is in
[`GET /system/instance`](public_instance.md#public-instance-configuration). The Global Settings tab shows that one,
read-only, and its **Reset All to Defaults** leaves every pinned field alone
([Settings components](../../frontend/components/features/settings/index.md)).

---

## 🖥️ The admin tab

Administrators manage global settings from the **Global Settings** tab of Settings › Administration
(`GlobalSettingsTab.svelte`): lock-gated, with the scheduler dialogs and `CachePanel`, writing through the bulk-update
endpoint. See [GlobalSettingsTab](../../frontend/components/features/settings/global-settings.md#globalsettingstab-admin-only) and the
catalogue of keys in [SETTINGS_REGISTRY](registry.md#global-keys).
