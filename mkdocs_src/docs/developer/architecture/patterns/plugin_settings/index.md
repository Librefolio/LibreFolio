# 🎛️ Plugin Settings

How a plugin declares the values it needs (an API key, a region, a user's preference) and how the
core resolves them, stores them, protects the secret ones and hands them to the plugin.

- **Declaration**: `PluginSettingField` in `backend/app/services/plugin_settings/fields.py`
- **Plugin side**: `PluginSettingsMixin` (`settings_fields`, `test_only`, `self.settings`) and
  `BoundSettings`, in `backend/app/services/plugin_settings/contract.py`
- **Families**: asset providers (`AssetSourceProvider`), FX providers (`FXRateProvider`), the
  broker-import plugins (`BRIMProvider`, `brim`: [The BRIM Parse](#brim-parse)) and the Tool plugins
  (`ToolPlugin`, `tool`: prepared, no shipped Tool declares a field: [A Field in a Tool Plugin](#tool-field))
- **API**: `GET /api/v1/settings/plugins` and `PATCH /api/v1/settings/plugins/bulk`
- **Interface**: the **Plugins** tab of Settings, and **Configure** in the asset dialog and in the
  asset search, in `frontend/src/lib/features/plugin-settings/` ([The Interface](interface.md#interface))
- **Shipped plugins with settings**: justETF, Borsa Italiana, CoinGecko, the generic CSV import and
  the Banxico and Bank of Korea rate sources ([Shipped Plugins](#shipped-plugins))
- **Reference plugin**: `backend/app/services/asset_source_providers/mockprov/plugin.py`, test-only,
  with one field of every kind

!!! info "Where the values are written"

    Users and administrators write the values in **Settings › Plugins**, or for one price provider
    with **Configure** ([The Interface](interface.md#interface)); scripts and tests use the
    [API](interface.md#api). An [environment variable](secrets.md#environment) sets a `system` field
    instead, and locks it. What the user sees is described in the user manual:
    [Plugin Settings](../../../../user/settings/plugins/index.md).

## 📚 In this guide

- 🧾 **[Declaring Fields](declaring.md)** — the field attributes, translations, scopes and families, types and
  validation, reading the values in the plugin
- 🔐 **[Environment Variables and Secrets](secrets.md)** — variables and locking, how secrets are stored and
  masked, the security model
- 🚫 **[Runtime](runtime.md)** — `NOT_CONFIGURED`, caching, shared groups, call limits
- 🖥️ **[API and Interface](interface.md)** — the two endpoints and the settings interface
- 🧪 **[Tests](tests.md)** — test-only plugins and the test suites

---

## 🗺️ Source Map

Paths are relative to `backend/`.

| Source | Responsibility |
|--------|----------------|
| `app/services/plugin_settings/fields.py` | `PluginSettingField` and `SettingOption`, the rules of each family (`FAMILY_RULES`), the checks of a declaration and of a value, the variables of a field (`env_name()`, `env_variables()`) and their single owner (`claim_env_variables()`) |
| `app/services/plugin_settings/contract.py` | `PluginSettingsMixin`, inherited by the family bases, and `BoundSettings`, the values bound to one instance; `settings_cache_part()`, the part of a cache key that depends on a provider's settings |
| `app/services/plugin_settings/resolver.py` | The value each field takes (variable, saved row, default), its problems, the fields that leave a plugin not configured (`missing_field_keys()`, one rule for a call and for the catalogue), and the fingerprint of the cache keys |
| `app/services/plugin_settings/groups/__init__.py` | The shared settings groups ([Shared Groups](runtime.md#groups)): `SettingsGroup`, `register_group()`, `validate_plugin_groups()` (checked at registration), `plugin_groups()` |
| `app/services/plugin_settings/runtime.py` | `configure_instance()` reads the plugin's rows, and its groups' (`read_group_rows()`), and binds the values to a new instance. `bound_settings_for()` gives the values of a plugin that cannot be bound where it is created, as a `BoundSettings` to hand over (`None` when it declares no field) |
| `app/services/plugin_settings/readiness.py` | `plugins_readiness()` and `plugin_readiness()`: whether a plugin is configured for a caller, and what is missing, before any call ([NOT_CONFIGURED](runtime.md#not-configured)) |
| `app/services/plugin_settings/crypto.py` | The encryption of the secret values, and `plugin_secrets_key_status()` |
| `app/services/plugin_settings/service.py` | The catalogue (`configured` and the plugin's icon included) and the all-or-nothing writes behind the API |
| `app/api/v1/plugin_settings.py`, `app/schemas/plugin_settings.py` | The two endpoints and their schemas |
| `app/services/assets/core.py` | `configured_provider()`, `call_provider()` (the boundary of every asset provider call), `public_asset_url()` (an asset URL withheld when it shows a secret), `settings_cache_part_for()` |
| `app/services/assets/search.py` | Search for a user: `providers_not_configured`, and the stream's `provider_error` with its `error_code` ([NOT_CONFIGURED](runtime.md#not-configured)) |
| `app/services/fx/runtime.py` | `configured_fx_provider()`, `call_fx_provider()` (the boundary of every FX provider call) |
| `app/services/brim/brim_parse_pool.py`, `app/services/brim/parsing.py` | The BRIM parse: `parse_file_offloaded()` resolves the values in the parent, `parse_file()` binds them in the worker and holds the secrets in flight ([BRIM](#brim-parse)) |
| `app/services/tools/settings.py`, `app/services/tools/worker.py` | The Tool compute: `bound_settings_for_batch()` resolves the values in the parent, one set per tool code; `ToolWorkerJob.settings` carries them and the worker binds them ([Tools](#tool-field)) |
| `app/utils/runtime/secret_masking.py` | The masking of the secrets in flight, in log lines and in exceptions, each text either masked in place or, with `whole`, hidden entirely; and the check that an error still shows one |
| `app/config/plugins.py` | `plugin_setting_env()` and `plugin_setting_env_origin()`: the environment variables of the fields |
| `app/db/models/settings.py`, `alembic/versions/005_release_1_3_0_schema.py` (step 4) | The tables `plugin_system_settings` and `plugin_user_settings` |

The interface is in `frontend/src/lib/features/plugin-settings/` ([The Interface](interface.md#interface)),
its texts in the `pluginSettings` subsystem of the catalogue and, for each plugin's fields, in the
plugin's own `i18n/` fragment ([Labels and Translations](declaring.md#translations)).

---

## 🔄 How a Call Gets Its Settings

```mermaid
flowchart TD
    SVC["Service code<br/>search · probe · refresh · FX sync"] --> CFG["configured_provider(code, user_id=…)<br/>configured_fx_provider(code)"]
    CFG --> ROWS["Read the plugin's rows<br/>(a short DB session of its own)"]
    ROWS --> RES["Resolve in a worker thread<br/>variable → saved row → default<br/>decrypt the secrets"]
    RES --> BIND["bind_settings() on the new instance<br/>read as self.settings"]
    BIND --> CALL["call_provider() / call_fx_provider()"]
    CALL -->|"a required field has no value"| NC["NOT_CONFIGURED<br/>before any I/O"]
    CALL -->|"secrets in flight"| OP["Plugin operation"]
    OP -->|"raises"| MASK["Exception masked in place<br/>(hidden whole with a personal secret;<br/>replaced if it still shows a secret)"]
```

1. Service code asks for a configured instance: `configured_provider(code, user_id=…)` for an asset
   provider, `configured_fx_provider(code)` for an FX provider. The registry creates a new instance.
   A plugin that declares no field is returned as it is: no database read, no key.
2. `configure_instance()` reads the plugin's rows in a short session of its own, never the caller's
   (a search calls every provider at once). It resolves the values in a worker thread, because that
   reads the environment, secret files and the instance key.
3. A database error does not stop the call: the plugin gets the variables and the defaults, and a
   warning is logged.
4. The values are bound to the instance (`bind_settings()`); the plugin reads them as
   `self.settings`.
5. The call goes through the family's boundary, `call_provider(provider, fn, timeout=…)` or
   `call_fx_provider(provider, fn)`, where `fn` returns the plugin's coroutine, for example
   `lambda: provider.search(query)`.
6. The boundary refuses the call when a required field has no value
   ([`NOT_CONFIGURED`](runtime.md#not-configured)), and during a pause after «too many requests»
   (`RATE_LIMITED`, [Provider Pauses](../../../backend/assets/architecture/provider-calls.md#provider-pauses)).
7. Otherwise the operation runs with the plugin's secrets in flight, masked in the log lines and in
   the exception it raises. The exception's texts are hidden whole when the call carries a personal
   secret ([Secrets](secrets.md#secrets)).

Every use gets a new instance and values resolved again: nothing is kept between uses, so one user's
values never reach another user's call. A use is one search, one probe, the refresh of one asset,
one FX sync; the operations of a use share its instance (a search and its `resolve_url()` calls,
the operations of a probe).

A new call site follows the same path: an instance from `configured_provider()` or
`configured_fx_provider()`, called through `call_provider()` or `call_fx_provider()`. An instance
taken straight from the registry has no settings bound. `call_provider()` also accepts a `scope`
argument, the part of the provider a pause after «too many requests» covers
(`core.cooldown_scope_for()`).

---

## 📥 The BRIM Parse {: #brim-parse }

The broker-import family (`brim`) cannot follow this path as it is: a parse runs in a worker process
that re-creates the plugin from its code, so no instance bound by the caller reaches it. The parent
resolves the values instead, and only for a plugin that declares fields:

1. `parse_file_offloaded(file_id, plugin_code, broker_id, *, user_id=None)`
   (`app/services/brim/brim_parse_pool.py`) asks `bound_settings_for(BRIMProviderRegistry,
   plugin_code, user_id=…)` (`runtime.py`) for the instance's values and the personal ones of
   `user_id`. The family comes from `registry.settings_family()`; the route passes the user who
   imports.
2. A plugin without fields gets `None`: no database read, and the worker is called with its usual
   three arguments.
3. The picklable `BoundSettings` travels as the fourth argument of `parse_file()`
   (`app/services/brim/parsing.py`). The worker binds it on the plugin before the parse and holds the
   secrets in flight for its length, masked in every log line and in the exception.
4. The parent masks the exception too, hiding its texts whole when a personal secret is bound
   ([Secrets](secrets.md#secrets)).
5. The plugin reads `self.settings` inside `parse()`, never in `__init__`.

**Only the parse delivers settings.** The generic CSV plugin declares one field (`date_order`). The
other places that create a plugin see the defaults and no secret: the detection of the plugin,
`api/v1/brokers/` for the preview and the report sets, `brim_report_sets.get_set_plugin`,
`brim_gap_fix`. A value a plugin needs there must not depend on a setting.

The details are in [BRIM settings](../../../backend/brim/architecture/settings.md#brim-settings). How a BRIM
plugin declares a field, and when a parse is stale because a setting changed:
[A field in a BRIM plugin](../../../backend/brim/architecture/settings.md#brim-field-contract).

---

## 🧰 A Field in a Tool Plugin {: #tool-field }

The Tool family (`tool`) is prepared like the BRIM one: `ToolPlugin` inherits `PluginSettingsMixin`,
so a Tool plugin can declare `settings_fields` exactly like an asset, FX or BRIM plugin. **No shipped
Tool declares a field**, so nothing changes for users. The tests use private registries
(`backend/test_scripts/test_services/_tool_settings_fixtures.py`), never a folder under
`tool_plugins/`.

What a Tool is, and what it must not do, is in [Tool plugins](../tool_plugins/index.md); this section
is what the settings add to it.

### 📏 The Rules of the Family

`FAMILY_RULES["tool"] = FamilyRules(user_scope=True, secrets=False)` (`fields.py`):

| | Allowed | Why |
|---|:---:|-----|
| Personal (`user`) field | ✅ | A Tool is computed on behalf of the user who asks, so the values of that user reach it |
| Instance (`system`) field | ✅ | An administrator, or an [environment variable](secrets.md#environment), sets it for everybody |
| Secret field | ❌ | A Tool calls no external source, so it has nothing to keep secret: a declaration with a secret field is refused (`SettingsDeclarationError`) |

The other rules of a declaration are those of every family ([Declaring Fields](declaring.md#declaring-fields)).

### ✏️ Declaring a Field

The worked example is a Tool that rounds with a personal `select` field: the rounding Tool of the
test fixtures (`_tool_settings_fixtures.py`), whose test `test_tool_settings_contract.py` runs this
very shape.

```python
# backend/app/services/tool_plugins/my_tool/plugin.py
from backend.app.services.plugin_settings.fields import PluginSettingField, SettingOption, SettingScope, SettingType
from backend.app.services.tools.base import ToolExecutionContext, ToolPlugin

class MyRoundingTool(ToolPlugin):
    contract_version = "1.0.0"
    implementation_version = "1.0.0"
    settings_fields = (
        PluginSettingField(
            key="rounding",
            type=SettingType.SELECT,
            scope=SettingScope.USER,  # each user rounds the way they like
            label="Rounding of a tie",
            description="How 2.5 is rounded: to the even neighbour (2) or away from zero (3).",
            default="half_even",      # what the Tool computes without the field
            options=(SettingOption("half_even", "Half even"), SettingOption("half_up", "Half up")),
        ),
    )
    services = (...)  # the ToolService values, as for any Tool

    def compute(self, tool_code: str, parameters: BaseModel, context: ToolExecutionContext) -> BaseModel:
        mode = ROUND_HALF_UP if self.settings.get("rounding") == "half_up" else ROUND_HALF_EVEN
        ...
```

1. **The default keeps the Tool's result.** A field added to a Tool that already computes must not
   change what it gives: an instance nobody configured, and a user who chose nothing, get what the
   Tool computes without the field. Give a required `user` field a default as well
   ([Scopes and Families](declaring.md#scopes)).
2. **Read it inside `compute()`**, as `self.settings.get("rounding")`, never in `__init__`: the worker
   creates the plugin first and binds the values right after
   ([Never read settings in `__init__`](declaring.md#reading-values)).
3. `compute()` still touches no database, request or provider; its settings arrive with the job.
4. **Texts.** The field's `label`, `description` and options are the English the interface shows.
   The i18n ownership gate does not read the keys of a Tool field, and a Tool's fragment holds exactly
   its `name_i18n_key` and `description_i18n_key` keys
   ([The Ownership Gate](../registry_pattern.md#plugin-i18n-gate)).
5. So a Tool field has no translated texts: where they live is settled with the first shipped Tool
   field.

### 🔑 Keyed by Tool Code

The settings of a Tool are keyed by its **tool code** (`ToolService.tool_code`), not by the plugin: a
plugin that bundles several services gets one independent set of values, and one set of
[environment variables](secrets.md#environment), per service.

- The stored rows and the catalogue use the tool code as `plugin_code`:
  `LIBREFOLIO_PLUGIN_TOOL_<TOOL_CODE>_<FIELD>` for a `system` field.
- `GET /api/v1/settings/plugins` lists a Tool by its tool code, with the `ToolService.name` as its
  name, and no icon: the family is in `FAMILIES_WITHOUT_ICON` (`plugin_settings/service.py`), so the
  neutral puzzle piece shows.
- The Plugins tab groups the Tools under **Tools** (wrench icon, after **Broker imports**), only when
  a Tool declares fields.
- `configure_instance(instance, family, *, user_id=None, plugin_code=None)` takes the tool code as
  `plugin_code`, because a Tool has no `provider_code` attribute to read it from.

### ⚙️ How a Compute Gets Its Values

```mermaid
sequenceDiagram
    participant B as Browser
    participant R as POST /tools/compute<br/>(compute_tools)
    participant S as bound_settings_for_batch
    participant E as ToolExecutor
    participant W as Spawn worker
    participant P as Plugin
    B->>R: batch of items (tool_code, parameters)
    R->>S: batch, user_id of the caller
    Note over S: per distinct tool code with fields:<br/>the instance's values + the caller's own<br/>(no database read for a Tool without fields)
    S-->>R: BoundSettings by tool code
    R->>E: compute(batch, settings=…)
    alt a required field has no value
        E-->>R: that item: service_unavailable, no worker
    else configured
        E->>W: ToolWorkerJob(settings=BoundSettings), pickled to the child
        W->>P: plugin_class() then bind_settings()
        W->>P: compute(tool_code, parameters, context)
        P-->>W: result (reads self.settings)
        W-->>E: result frame
    end
    E-->>B: batch of results
```

1. `compute_tools` (`app/api/v1/tools.py`) calls `bound_settings_for_batch(batch, user_id=current_user.id)`
   (`app/services/tools/settings.py`) in the parent.
2. For each **distinct** tool code of the batch whose plugin declares fields, it asks
   `bound_settings_for(ToolPluginRegistry, tool_code, user_id=…)` for the instance's values and the
   personal ones of the user who asks. A Tool without fields, or a code the registry does not know,
   is left out: no database read and no key.
3. The values are resolved again for every batch and kept nowhere, so one user's values never reach
   another's compute.
4. The route hands the mapping to `ToolExecutor.compute(…, settings=…)`, which gives each item the
   values of its own tool code. The job carries them as `ToolWorkerJob.settings` (picklable, like the
   BRIM parse's).
5. In the spawn child, `_execute` (`app/services/tools/worker.py`) creates the plugin with its
   zero-argument constructor and binds the settings **right after**, before `compute`. A job without
   settings (`None`, a Tool without fields) binds nothing and the plugin reads its defaults.

**A required field without a value.** `BoundSettings.missing` lists the required fields that have no
usable value, and any field whose variable is set but invalid. When it is not empty,
`ToolExecutor._run_item` ends that item with the error `service_unavailable`, **not retryable**,
before any worker starts; the other items of the batch run. It is the Tool's counterpart of
[`NOT_CONFIGURED`](runtime.md#not-configured), and the catalogue shows the Tool as not configured the
same way.

**An invalid declaration.** The Tool registry builds its own definitions, so the checks of the shared
`register()` do not run for it:

- `build_tool_definition()` (`app/services/tools/registry.py`) validates the declaration with family
  `tool` and claims the environment variables for each tool code
  ([One owner per variable](secrets.md#one-owner-per-variable)).
- A refusal quarantines that service with the discovery reason `invalid_settings` (`ToolDiscoveryReason`
  in `app/schemas/tools.py`), as `invalid_schema` or `invalid_operation_policy` do. Its siblings stay
  available; the catalogue and the diagnostics report it as unavailable.
- A `test_only` Tool is left out of the snapshot outside test mode ([Test-Only Plugins](tests.md#test-only)).

The tests to copy are in [Tests](tests.md#tests): `tool-settings-contract` (the declaration, the
registry, the worker, the executor and the route), `tool-settings-runtime` (the values on a private
database, the catalogue and the writes) and `tool-settings-lifecycle` (real spawn workers).

---

## 🔎 Shipped Plugins with Settings {: #shipped-plugins }

Every provider that calls out also gets the core's five call limits ([Call Limits](runtime.md#call-limits)).
Besides those, these plugins shipped with LibreFolio declare settings:

| Plugin | Family | Field | Scope | Required |
|--------|--------|-------|-------|:--------:|
| justETF (`justetf`) | `asset` | `preferred_currency`, a `select` | `user` | ❌, default `all` |
| Borsa Italiana (`borsa_italiana`) | `asset` | `preferred_language`, a `select` | `user` | ❌, default `all` |
| CoinGecko (`coingecko`) | `asset` | the group `coingecko` ([Shared Groups](runtime.md#groups)), plus `current_refresh_minutes` (`system`) and `preferred_currency` (`user`), two `select` | mixed | the group's `api_key` |
| Generic CSV (`broker_generic_csv`) | `brim` | `date_order`, a `select` ([BRIM settings](../../../backend/brim/architecture/settings.md#brim-settings)) | `user` | ❌ |
| Banco de México (`BANXICO`) | `fx` | `token`, a secret | `system` | ✅ |
| Bank of Korea (`BOK`) | `fx` | `api_key`, a secret | `system` | ✅ |

CoinGecko is described in [CoinGecko](../../../backend/assets/provider_coingecko.md).

### 🔍 The Two Search Preferences

justETF and Borsa Italiana read their field in `search()` only. Neither is required, so both plugins
are always configured; prices, history and metadata never see the field ([Scopes and Families](declaring.md#scopes)).

| Plugin | Options | What `search()` does with it |
|--------|---------|------------------------------|
| justETF | `all`, then `EUR`, `USD`, `CHF`, `GBP`, built from `_SUPPORTED_CURRENCIES` and `_CURRENCY_FLAGS` | Emits each fund's row in that currency only, instead of one per currency. 👑 still marks the fund's own currency, so it shows only when the two are the same |
| Borsa Italiana | `all`, `it`, `en` | Emits each instrument's row in that language only (`_emitted_languages()`), in `search()` and in the rows `resolve_url()` returns. The site is searched in Italian whatever the preference, the first language of `_languages_in_order()`, never once per language |

- Every instrument has a row in every currency or language, so a preference never drops an
  instrument.
- justETF filters after its cached ETF list, and the core's search cache keys carry the settings'
  fingerprint ([Caching](runtime.md#caching)): two users with different preferences never share a
  cached answer.
- The texts are in the plugins' fragments, under `pluginSettings.asset.justetf` (a fragment of its
  own) and `pluginSettings.asset.borsa_italiana`.
- What the user sees: [Search Preferences](../../../../user/settings/plugins/search-preferences.md#search-preferences).

---

## 🔗 Related

- 🧩 [Registry Pattern Overview](../registry_pattern.md) — Discovery and registration, where the
  declaration is checked
- 📈 [Asset Plugin Guide](../asset_plugin_guide/contract.md#settings) — Settings in an asset provider
- 🧰 [Tool plugins](../tool_plugins/contract.md#settings) — A Tool's settings and the rule of `compute()`
- 💱 [FX Plugin Guide](../fx_plugin_guide.md#settings) — Settings in an FX provider
- 🔐 [Security → Instance Key](../../security/secrets.md#instance-key) — Where the key comes from and how keys
  are derived
- ⚙️ [Settings System](../../settings/index.md) — User and global settings, a separate system
- 🛠️ [Configuration](../../../../admin/configuration/index.md), section «Plugin Settings» — What the
  administrator sees and does
- 👤 [Plugin Settings](../../../../user/settings/plugins/index.md), in the user manual — The **Plugins** tab
  and **Configure**, as the user sees them
- ⚙️ [Settings Components](../../../frontend/components/features/settings/tab-registry.md#tab-registry) — The tab
  registry the **Plugins** tab is an entry of
