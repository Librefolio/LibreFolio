# ⚙️ Settings System

LibreFolio reads its configuration from three layers. Each has its own storage, its own reader and its own writer:

| Layer | Where it lives | Who changes it | When it takes effect |
|---|---|---|---|
| **Process configuration** | `.env` and the environment, read in `backend/app/config/` | The operator, before the start | At the next start |
| **Global Settings** | Key-value rows of the `GlobalSetting` table | Administrators, from the **Global Settings** tab | At once, on every worker |
| **User Settings** | Typed columns of the per-user `UserSettings` row | Each user, for themselves | At once |

`SETTINGS_REGISTRY` (`backend/app/schemas/settings.py`) declares every key of the last two layers in one place. The
settings that plugins declare for themselves are a separate system: see
[Plugin Settings](../patterns/plugin_settings/index.md).

```mermaid
flowchart LR
    ENV[".env / environment"] --> CFG["backend/app/config/"]
    CFG -->|"pins or seeds some keys"| GS["GlobalSetting rows"]
    GS -->|"seed a new row"| US["UserSettings row"]
    GS --> SVC["services"]
    US --> SVC
    CFG --> SVC
    CFG --> PUB["GET /system/instance"]
```

A few global settings follow an environment variable: some until an administrator saves them, some always (see
[Storage models](storage_models.md#environment-backed)). The public part of the configuration reaches the app,
before sign-in, through `GET /system/instance`.

---

## 📚 Pages

- 🖥️ **[Process configuration](process_config.md)** — `.env`, the `backend/app/config/` package, its section
  modules, secrets and addresses
- 🏷️ **[Profile defaults](profile_defaults.md)** — what the `managed` profile changes, and the tables that say it
- 🗃️ **[Storage models](storage_models.md)** — User Settings and Global Settings, why they stay apart, how a global
  value is read and written
- 📖 **[SETTINGS_REGISTRY](registry.md)** — the single declaration point, the catalogue of global keys, adding a
  setting
- 💱 **[Base currency](base_currency.md)** — which currency a user's portfolio reports in
- 🌍 **[Public instance configuration](public_instance.md)** — `GET /system/instance`, what the app reads before
  sign-in

## 🔗 Related

- 🧹 **[Cache Registry & Admin](../settings_cache.md)** — the named TTL caches and their endpoints under
  `/api/v1/settings/cache/*`
- 🛠️ **[Configuration](../../../admin/configuration/index.md)** — the admin-facing list of the variables
- ⚙️ **[Global Settings](../../../admin/settings/index.md)** — the admin view of the Global Settings tab
