# 🚫 Readiness, caching, groups and call limits

How the core decides that a plugin is not configured, keys its caches on the settings, shares one set of values
between plugins and limits their calls. Part of [Plugin Settings](index.md).

Module names such as `resolver.py` or `readiness.py` are in `backend/app/services/plugin_settings/`; paths such as
`assets/core.py` or `api/plugin_errors` are relative to `backend/app/`.

---

## 🚫 NOT_CONFIGURED {: #not-configured }

`missing_field_keys(states)` in `resolver.py` is the one rule of «not configured». A field is missing when:

- it is required and has no usable value: never set, or an unreadable secret;
- it is any field, required or optional, whose variable is set but invalid
  ([Environment Variables and Locking](secrets.md#environment)).

A field with a default is therefore missing only when its variable is set but invalid. A secret resolved without
decrypting it, as the catalogue and the readiness check resolve it, is usable when it is set and readable by the
current key.

```mermaid
flowchart LR
    RULE["missing_field_keys()"] --> CALL["Call boundary<br/>settings.missing"]
    RULE --> CAT["Catalogue<br/>configured · reason"]
    RULE --> READY["Readiness check<br/>plugins_readiness()"]
    READY --> LISTS["Provider lists"]
    READY --> WRITE["Write check<br/>422 · 503"]
```

| Where | How the rule is applied |
|-------|-------------------------|
| A call | `build_bound_settings()` puts the result in `settings.missing`. While the list is not empty, the boundary refuses the call before the plugin runs, so before any network access |
| The catalogue | `configured` is `not missing_field_keys(states)`, judged on every field of the plugin, the ones the managed profile hides included: a yes or a no, which names none of them. The interface shows it as the badge **Configured** or **To configure** ([The Interface](interface.md#interface)) |
| The catalogue's `reason` | `missing_fields`, `invalid_locked_setting`, or null when configured. It comes from `readiness_reason()`, shared with `plugins_readiness()`, so the catalogue and the boundary always agree on why. It names no field |

### 🔍 The readiness check, before a call {: #readiness-check }

`plugins_readiness(family, codes, user_id=…)` in `readiness.py` (`plugin_readiness()` for one plugin) answers, for
each plugin asked, a `PluginReadiness`:

| Field | Meaning |
|-------|---------|
| `configured`, `missing` | The plugin's fields and the fields of the groups it reads, these as `<group>.<field>`, judged for that caller |
| `reason` | `missing_fields` (a value to set) or `invalid_locked_setting` (a variable that locks a field has an invalid value, fixed on the server) |
| `variables` | Outside the managed profile, the variables with an invalid value |
| `settings_unavailable` | The rows could not be read (a database error): the answer comes from the environment and the defaults, as the boundary does |

- It reads the rows in one short session and resolves them in a worker thread, without decrypting and without
  calling the source.
- An unknown code, or a plugin with no field and no group, is configured (`READY`).
- `plugin_may_be_unconfigured()` is true only for a plugin that reads a group, declares a required field or a field
  whose variable is set. Any other plugin is configured without a database read: a provider whose only fields are
  the [call limits](#call-limits) is always configured.
- In the managed profile `missing` never names a field a variable locks, while `configured` still counts it.
- The provider lists use it, one check per request: `GET /api/v1/assets/provider` and `GET /api/v1/fx/providers`
  give each provider `configured`, `missing_settings`, `missing_reason` and `invalid_variables`, so the interface
  knows the case before any write.

### ✋ The write check

`POST /api/v1/assets/provider` and `POST /api/v1/fx/providers/routes` refuse a request that puts a not-configured
provider newly to use: an asset's new or changed provider, or a step provider new for its pair. One readiness check
per request, before any write, for the whole request.

| Answer | When |
|--------|------|
| 422 `NOT_CONFIGURED` | `api/plugin_errors.not_configured_error`: `error_code: "NOT_CONFIGURED"`, `message`, `missing`, `reason`, `variables`. The same body as the enrichers' |
| 503 `PLUGIN_SETTINGS_UNAVAILABLE` | `api/plugin_errors.settings_unavailable_error`: the readiness says `settings_unavailable`. Nothing written, retry. A call is not affected: it answers from the environment and the defaults, as always |

An assignment that re-saves its asset's provider passes, and so does a provider a stored route of the pair already
uses. Nothing that exists is cleaned up: its calls answer `NOT_CONFIGURED` at the boundary.

!!! example "A key removed after the assignment"

    Asset A uses provider X, and the administrator clears X's required key. Saving asset A again with X passes.
    Assigning X to asset B is refused with 422, `missing: ["api_key"]`, and B is not written. A's next price
    refresh answers `NOT_CONFIGURED`.

### 📤 What the refusal looks like

- **Asset providers**: `call_provider()` raises `AssetSourceError` with `error_code="NOT_CONFIGURED"` and the
  missing keys in `details["missing"]`; the message is `Provider <code> is not configured: <keys> missing`.
    - Search: the standard endpoint lists the provider in `providers_with_errors` and in
      `providers_not_configured`; the stream sends `provider_error` with `error_code: "NOT_CONFIGURED"`.
    - Both log it at info level with the missing keys (`Search skipped: provider not configured`,
      `Search stream: provider not configured`), not as a warning. The search box shows the provider a row of its
      own, with **Configure**.
    - Probe: every operation answers `NOT_CONFIGURED`, with the keys in `error_details.missing`. **Test
      Configuration** counts it as a failure (❌, *This provider must be configured before use*,
      `providerErrors.NOT_CONFIGURED`), never as a soft ⚠️.
- **FX providers**: `call_fx_provider()` raises `FXNotConfiguredError`, an `FXServiceError` that carries
  `provider_code` and `missing`, with the same message.
- **Enrichers** (`services/enrichers/usable.py`):
    - the weekly read and «Aggiorna» skip one not configured, its binding and state left as they are;
    - a read through `read_bindings()` (`POST /assets/profile/ask`, a value taken `{"from": …}`) answers it
      `NOT_CONFIGURED` with the missing keys, before the read cache;
    - **Test** and **Search** answer the shared 422 `{"error_code": "NOT_CONFIGURED", "missing": [...]}`; one the
      registry does not serve (switched off, test-only) answers 404;
    - «Recognize» does not ask it.

!!! note "One divergence, by design: a blob the key id vouches for"

    The catalogue and the readiness check never decrypt: they trust a stored secret whose `key_id` is the current
    key's. A blob that still does not decrypt under that key, damaged or copied from another row, counts as set
    (`configured: true`), so a write passes, while a call finds it unreadable and answers `NOT_CONFIGURED`. The API
    never writes such a row; `test_the_catalogue_cannot_see_a_blob_its_key_id_vouches_for_but_a_call_cannot_decrypt`
    pins the behaviour (`./dev.py test services plugin-settings-runtime`).

---

## 🗃️ Caching {: #caching }

`BoundSettings.fingerprint` identifies the values a call received: the first 32 hex characters of a hash.

| Case | Fingerprint |
|------|-------------|
| No secret bound | A SHA-256 of the plain values |
| Secrets bound | An HMAC-SHA256 under a subkey of its own (`plugins.settings.fingerprint.v1`), so that a cache key never lets anyone test a guess of a secret |
| The instance key cannot be used | Only secrets from variables reach a call: a SHA-256 of the plain values and of the names of those secrets, never of their values |
| A plugin that declares no field | Empty |

The core adds it to the key of each cache of provider results, through `settings_cache_part(provider)`
(`assets/core.py`, `fx/runtime.py`):

- the search queries (`search_queries`);
- the current values and histories (`asset_current_fetch`, `asset_history_fetch`) and the metadata
  (`asset_metadata_fetch`);
- the FX fetches (`fx_provider_responses`) and the FX supported currencies (`fx_provider_currencies`, keyed by the
  code alone for a provider without fields).

Different settings never share these entries; two users with the same values do.

- Code that deletes entries by key rebuilds the settings part with `settings_cache_part_for(code)`, as a call would
  compute it now (for the asset history and current values, through `drop_asset_cache_entries()` in
  `assets/core.py`). An entry stored under other settings has another key: no lookup reaches it, and it expires
  with its TTL.
- The FX catalogue's fallback, the last list a provider returned, served for a few minutes when the provider fails,
  is kept by provider code, not by settings.
- The fingerprint covers the core's caches only. A cache the plugin keeps itself must not mix results computed
  under different settings, and must never hold a secret.

---

## 🤝 Shared Groups {: #groups }

Some values belong to a source, not to one plugin: one CoinGecko key serves the price plugin and the profile
enricher. Without a group each plugin would declare its own `api_key`: two values, two variables, the credits of
one account seen twice, and a plugin may not read another plugin's settings. So the core declares a **group** once,
in `app/services/plugin_settings/groups/`, one module per group, and the plugins that need it name it:

```python
# backend/app/services/plugin_settings/groups/coingecko.py (simplified)
register_group(SettingsGroup(
    name="coingecko",
    label="CoinGecko",
    fields=(
        PluginSettingField(key="api_key", type=SettingType.STRING, scope=SettingScope.SYSTEM, secret=True, required=True, label="API key"),
    ),
))

# a plugin
class CoinGeckoProvider(AssetSourceProvider):
    settings_groups = ("coingecko",)

    async def get_current_value(self, identifier, identifier_type, provider_params=None):
        key = self.settings.group("coingecko").secret("api_key")
        ...
```

### 📐 The rules of a group

| Aspect | Rule |
|--------|------|
| Fields | System fields only (`FAMILY_RULES["group"]`): one value for the whole instance, written by an administrator or set by the environment. Secrets are allowed |
| Storage | `plugin_system_settings` with `family="group"` and `plugin_code=<name>`; no migration. A secret is bound to its row as for any plugin (`secret_aad("group", name, …)`) |
| Variables | `LIBREFOLIO_PLUGIN_GROUP_<NAME>_<FIELD>`, owned by the group in the variable registry, so no plugin can read one too |
| Registration | `validate_plugin_groups()`, beside `validate_declaration()`: a tuple of names of registered groups, each once; no group field with the key of one of the plugin's own fields; a group holding a secret only in a family whose plugins may hold secrets |
| Import order | The group modules import nothing but `fields.py`, so they register before the plugins that use them |

### 🔗 How a plugin reads a group

- `configure_instance()` and `bound_settings_for()` bind the group's values beside the plugin's own, even for a
  plugin with no field of its own. `self.settings.group(name)` reads them like the plugin's.
- Their secrets are in `secret_values()`, so the boundaries mask them.
- Their fingerprint enters the plugin's (`grouped_fingerprint()`). A plugin without groups keeps its own, byte for
  byte, so a stored BRIM parse stays current.
- A required group field without a value leaves every plugin that uses the group not configured, named
  `<group>.<field>` in `missing` (`coingecko.api_key`): the boundaries answer [NOT_CONFIGURED](#not-configured).

### 📋 A group in the catalogue and the writes

- A group is an entry of its own: `family="group"`, `plugin_code` its name, `plugin_name` its label (`name_key` its
  i18n key), `configured` judged on its fields, and `used_by`, the plugins that read it.
- Its fields behave as any plugin's system fields: written by an administrator, read-only for the others, a secret
  only as set or unset, locked by its variable, hidden when locked in the managed profile.
- A plugin's entry lists the groups it reads in `groups`. Its `configured` counts their fields with the same rule as
  a call (`contract.qualified_missing()`). A plugin that only reads groups is listed too, with no field of its own.
- A write names a group as it names a plugin (`family: "group"`, `plugin_code: <name>`, `scope: "system"`) and
  follows the same rules, all or nothing with plugin items ([API](interface.md#api)).
- The interface shows the groups in a section of their own ([The Interface](interface.md#interface)).

### 🪙 Shared credits, switch-off, managed profile

- **Shared credits.** A group with `shares_credits=True` stands for one account whose credits its plugins spend
  together. Their calls are counted, and limited, on the group's row of `plugin_call_counters` (`family="group"`),
  not each on its own (`core.call_owner()`).
- A plugin reads at most one credit-sharing group: a second one is refused at registration
  (`validate_plugin_groups()`).
- **Switched off with its readers.** When the instance's allow-lists (`LIBREFOLIO_ASSET_PROVIDERS_ENABLED`,
  `LIBREFOLIO_FX_PROVIDERS_ENABLED`, `LIBREFOLIO_ENRICHERS_ENABLED`) switch off every plugin that reads a group, the
  group is not served either: no entry, even when named, and a write to it is `UNKNOWN_FIELD`
  (`service._switched_off_group()`).
- While one reader is on, the group is listed and `used_by` names only the readers that are on.
- **Managed profile.** A group whose every field the environment locks has no entry, and the plugins that read it
  do not name it in `groups`: no trace of what the hoster set. Their `configured` still counts its fields.

### 🗂️ The shipped groups

| Group | Fields | Read by | Notes |
|-------|--------|---------|-------|
| `coingecko` (`groups/coingecko.py`) | A secret `api_key`, **required**, with its own phrase for the «to configure» window (`missing_key`); a select `plan`, `demo` (default) or `pro`, which picks the API root | The CoinGecko price provider and the [CoinGecko enricher](../enricher_plugin_guide/core.md#coingecko) | `shares_credits`: the readers' calls count, and are limited, on the group, which gets the five [call-limit](#call-limits) fields. Until a key is set, every reader is «to configure» |
| `mock` (`groups/mock.py`, `test_only`) | A secret `account_token` and a select `tier`, nothing required | `mockprov` (below) | Listed only when named, like the [test-only plugins](tests.md#test-only); withheld outside test mode (`groups.is_withheld()`): a production instance neither lists nor writes it, although the group registers in every process |

`mockprov`'s search `lf-group-echo` answers `group: tier=…; account_token=set|unset`, so a test sees the group's values reach the plugin.

The texts of `coingecko` are in the `pluginSettings` subsystem, under `pluginSettings.group.coingecko`: the group's
description under `about`, because `description` holds the fields' descriptions.

---

## 🔢 Call Limits, Fields of the Core {: #call-limits }

The instance's limits on the calls a plugin makes to its external service are five settings the **core** declares,
not the plugin (`services/plugin_settings/call_limits.py`): `call_limit_minute`, `call_limit_hour`,
`call_limit_day`, `call_limit_week`, `call_limit_month`.

- They are optional system integers with no default and a minimum of 0. Empty means no limit; 0 stops the plugin.
- Their label and description have i18n keys (`pluginSettings.calls.limitField.<window>.label` / `.description`,
  «Limite giornaliero»…), which the search of the Plugins tab reads; the boxes show the window's name.

!!! example "Two limits on one provider"

    An administrator sets `call_limit_day` to 2000 and `call_limit_minute` to 10 on a price provider, and leaves the
    other three empty. The provider makes at most 10 calls in any calendar minute and 2000 in a UTC day; the hour,
    week and month have no limit.

### 👤 Who gets them

Whoever owns the count, by the rule of `call_counter.call_owner`:

- `AbstractPluginRegistry.register` adds the missing keys (`with_call_limits`, through `_give_call_limits()`) to a
  plugin that reaches an external service (`calls_external_service`) and reads no credit-sharing group, before its
  declaration is checked and its variables claimed.
- `register_group` adds them to a group with `shares_credits`. A plugin that reads such a group declares none: one
  key in both would be refused.
- In practice: every price, exchange-rate and enricher plugin that calls out, except `scheduled_investment` and
  `MANUAL` (they call nothing) and the CoinGecko plugins, whose limits are the `coingecko` group's.

### ⚙️ How they behave

- **Fields like any other**: written by an administrator, stored in `plugin_system_settings`, part of the
  fingerprint, locked by their variable `LIBREFOLIO_PLUGIN_<FAMILY>_<CODE>_CALL_LIMIT_<WINDOW>`.
- That variable is documented once, in the block «Call limits» of `.env.example`: the pattern, the families, codes
  and windows it takes today, and worked examples. `plugin-settings-guards` keeps that list equal to the registries,
  so a plugin or group that gains the limits is listed there in the same change.
- A changed limit lifts the limit pause in every process. An invalid variable leaves the plugin `NOT_CONFIGURED`,
  as for any field.
- **The readiness check** reads nothing for them: see [The readiness check](#readiness-check).
- **One read per operation.** `configure_instance` reads the rows at each instance. Inside
  `runtime.one_binding_per_plugin()`, opened by the live read (`get_current_prices_bulk`) and the refresh
  (`bulk_refresh_prices`), a plugin's binding is read once and reused: a read of N assets of one provider costs one
  read of its settings, not N.

### 📚 The enrichers count too

- `enrichers/refresh.read_bindings` counts one call per binding it hands to the plugin's `read`, in request order
  and before the read, on the owner `call_owner(plugin, "enricher")` names: `("enricher", code)`, or the
  credit-sharing group's row, shared with the price providers that read it.
- A full window refuses that binding and the following ones as `RATE_LIMITED` with the counter's `retry_after`,
  never cached.
- A binding served from the read cache is not counted, and a counter that fails lets the reads go.
- Only an enricher whose class says `calls_external_service` is counted: `True` by default (`EnricherPlugin`),
  `False` for the test double.
- An enricher of a credit-sharing group counts its recognizes, searches and tests on the group too
  ([Calls on a Shared Account](../enricher_plugin_guide/core.md#shared-calls)).

### 📊 In the catalogue

- The entry that owns the count carries `call_usage`: the five windows, each with `count`, `limit`, `resets_at` and
  `full`, all from one `now`. The counts of the whole catalogue are read with one SELECT
  (`call_counter.read_counts_many`).
- In the managed profile a limit that a variable locks is null, while `full` is still judged on it.
- An entry whose every field the managed profile hides is still listed when it carries `call_usage`, read-only,
  with no field: the hoster's limits stay invisible, the usage block does not (the same for a credit-sharing group).
- If the counts cannot be read, `call_usage` is null with one warning, never an error, and such an entry is not
  listed until they can.
- The interface draws the block in `PluginCallUsage.svelte` ([The call usage block](interface.md#call-usage)).
- The tests use the counted test double `mockcount` ([Test-Only Plugins](tests.md#test-only)).
