# 📖 SETTINGS_REGISTRY — the Single Declaration Point

Every known setting key is declared **once**, in `backend/app/schemas/settings.py`:

```python
@dataclass(frozen=True, slots=True)
class SettingSpec:
    key: str                              # storage key (GlobalSetting row key or UserSettings column)
    location: Literal["user", "global"]   # which storage model holds it
    value_type: str                       # "str" | "int" | "bool" | "json"
    description: str
```

The registry has two namespaces, one per [storage model](storage_models.md):

- `SETTINGS_REGISTRY.user` — one `SettingSpec` per `UserSettings` column: `BASE_CURRENCY`, `LANGUAGE`,
  `UI_PREFERENCES`, `AVATAR_URL`;
- `SETTINGS_REGISTRY.global_` — one `SettingSpec` per `GlobalSetting` key, built by `_global_spec()`.

`_global_spec()` derives `value_type` and `description` **from `GLOBAL_SETTINGS_DEFAULTS`**, so the defaults table stays
the single source for both seeding and metadata. Each namespace has an `all()` class method that lists its specs.

---

## 🗂️ The global keys {: #global-keys }

Nineteen global keys are declared. The table shows where the **Global Settings** tab shows each one
([admin view](../../../admin/settings/index.md)). The values a save accepts come from `GLOBAL_SETTINGS_CONSTRAINTS`, in the
same file.

| Key | Type | Default | In the Global Settings tab |
|-----|------|---------|------------------|
| `session_ttl_hours` | int | `24` | Session → **Session Duration** |
| `registration_mode` | str | `invite` | Security → **Registration**: `open`, `invite` or `disabled` (see below) |
| `require_email_verification` | bool | `false` | Security → **Require Email Verification** (see below) |
| `max_file_upload_mb` | int | `10` | Memory → **Max File Upload Size** |
| `scheduler_enabled` | bool | `true` | Update Job → **Scheduler Enabled** (label from `settings.globalSettingNames.scheduler_enabled`) |
| `update_check_enabled` | bool | `true` | Update Job → **Check for a New Version** (off and locked on a `managed` instance) |
| `scheduler_current_price_frequency_minutes` | int | `10` | Schedule Configuration dialog → **Refresh every** |
| `scheduler_history_sync_times` | str | `06:00,23:00` | Schedule Configuration dialog → **Sync times** |
| `scheduler_history_sync_days` | str | `mon,tue,wed,thu,fri,sat` | Schedule Configuration dialog → **Sync days** |
| `scheduler_history_sync_horizon_days` | int | `14` | Schedule Configuration dialog → **Lookback horizon** |
| `backup_cleanup_max_mb` | int | `0` | Backup section, clean-up of the kept backups (`0` = no limit) |
| `backup_cleanup_max_days` | int | `0` | Backup section, clean-up of the kept backups (`0` = keep for ever) |
| `storage_limit_mb` | int | `0` | Memory → space limit (`0` = no limit; `LIBREFOLIO_STORAGE_LIMIT_MB` wins), also in Files › Advanced |
| `scheduler_profile_read_days` | str | `sat` | Schedule Configuration dialog, weekly read of the asset profiles: days |
| `scheduler_profile_read_times` | str | `03:00` | Schedule Configuration dialog, weekly read of the asset profiles: times |
| `scheduler_timezone` | str | `UTC` | Schedule Configuration dialog → **Timezone** |
| `default_currency` | str | `EUR` | Defaults → **Default Currency** |
| `default_language` | str | `en` | Defaults → **Default Language** |
| `default_theme` | str | `auto` | Defaults → **Default Theme** |
| `default_chart_line_shape` | str | `segments` | Defaults → **Default Chart Line Shape** (`segments`, `steps` or `spline`) |

**Keys that never appear as fields.** The seven `scheduler_*` keys after `scheduler_enabled`, with the two
`backup_cleanup_*` keys, are hidden by `GlobalSettingsTab.svelte` (`SCHEDULER_HIDDEN_KEYS`).
`SchedulerConfigModal.svelte` writes the scheduler ones in one bulk call; the Backup section edits the clean-up ones.

### 👥 `registration_mode`

- A new install seeds `invite`; an existing row is kept.
- An install with accounts but no row gets `open` from migration `005_release_1_3_0_schema` (its step 5).
- The startup that creates the [initial administrator](../access_control/initial_admin.md#initial-admin) writes `invite` too
  (`bootstrap_admin_service.py`).
- Read-only while `LIBREFOLIO_REGISTRATION` is set: see [Registration Modes](../access_control/registration.md#registration-modes)
  and [Pinned settings](storage_models.md#pinned-settings).

### ✉️ `require_email_verification`

Every account created by `POST /auth/register` but the first waits for an emailed link
([Email Verification](../../backend/email/verification.md#verification)). The setting turns on only while an email with a link can
go out:

- the switch is disabled while its saved value is off and `email.links` of `GET /system/instance` is false;
- `PATCH /settings/global/bulk` refuses an off-to-on change with `409` `EMAIL_VERIFICATION_UNAVAILABLE`.

Turning it off always works.

---

## 📌 Call-site convention

Call sites reference registry constants instead of re-declaring raw string literals:

```python
await get_setting_value(session, SETTINGS_REGISTRY.global_.DEFAULT_CURRENCY.key, "EUR")
```

The constants are referenced across the backend services that read a setting: the settings, registration, email,
asset-profile, backup-retention, storage and scheduler services, among others. The legitimate exceptions are Alembic
migrations and tests that deliberately exercise raw keys.

## ➕ Add a global setting

1. Add the key to `GLOBAL_SETTINGS_DEFAULTS` with value, type and description: this is what seeds fresh installs.
2. If the value has more than a type (a range, a list of choices, a format), add its entry to
   `GLOBAL_SETTINGS_CONSTRAINTS`. A boolean needs none.
3. Add the matching constant under `SETTINGS_REGISTRY.global_` with `_global_spec(key)`.
4. Reference the constant at the call site.
5. A user-facing label or hint also needs i18n keys and, if it appears in the Global tab, a category in
   `GlobalSettingsTab.svelte`.
