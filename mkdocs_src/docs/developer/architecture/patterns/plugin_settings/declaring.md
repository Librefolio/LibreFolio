# 🧾 Declaring Plugin Settings

How a plugin lists its fields, translates their texts, chooses who writes each one, which values a
field accepts, and how the plugin reads them. Part of [Plugin Settings](index.md).

---

## 🧾 Declaring Fields {: #declaring-fields }

A plugin lists its fields in `settings_fields`, a class attribute holding a tuple:

```python
# backend/app/services/asset_source_providers/my_provider/plugin.py
from backend.app.services.assets.base import AssetSourceProvider
from backend.app.services.assets.registry import AssetProviderRegistry
from backend.app.services.plugin_settings.fields import PluginSettingField, SettingOption, SettingScope, SettingType
from backend.app.services.platform.provider_registry import register_provider


@register_provider(AssetProviderRegistry)
class MyProvider(AssetSourceProvider):
    settings_fields = (
        PluginSettingField(
            key="api_key",
            type=SettingType.STRING,
            scope=SettingScope.SYSTEM,
            secret=True,
            required=True,
            label="API key",
            description="The key of the instance's My Data Provider subscription.",
        ),
        PluginSettingField(
            key="region",
            type=SettingType.SELECT,
            scope=SettingScope.SYSTEM,
            label="Region",
            default="eu",
            options=(SettingOption("eu", "Europe"), SettingOption("us", "United States")),
        ),
        PluginSettingField(
            key="results_limit",
            type=SettingType.INTEGER,
            scope=SettingScope.USER,
            label="Search results",
            default=10,
            minimum=1,
            maximum=50,
        ),
    )

    async def search(self, query: str) -> list[dict]:
        api_key = self.settings.secret("api_key")  # required: always set when the core calls this
        region = self.settings.get("region")  # "eu" unless the instance chose "us"
        limit = self.settings.get("results_limit")  # the caller's own value, or 10
        rows = self._search_api(query, region=region, api_key=api_key)
        return rows[:limit]

    # provider_code, provider_name, get_current_value(), …: see the Asset Plugin Guide
```

| Attribute | Default | Meaning |
|-----------|---------|---------|
| `key` | — | Lowercase letters, digits and `_`, a letter first, at most 64 characters, not ending in `_file`; unique in the plugin |
| `type` | — | `SettingType`: `STRING`, `NUMBER`, `INTEGER`, `BOOLEAN` or `SELECT`: see [Types and Validation](#types) |
| `scope` | — | `SettingScope.SYSTEM` (one value for the instance) or `SettingScope.USER` (each user's own): see [Scopes and Families](#scopes) |
| `label` | — | English label, required: the fallback when the interface has no translation |
| `description` | `""` | English help text |
| `label_key`, `description_key` | `None` | The i18n keys of the label and of the description, `pluginSettings.<family>.<code>.label.<key>` and `.description.<key>`, returned by the API so that a client never builds a key: see [Labels and Translations](#translations) |
| `missing_key` | `None` | The i18n key of the field's phrase in the «to configure» window: see [Labels and Translations](#translations) |
| `secret` | `False` | Write-only, encrypted at rest, never returned: see [Secrets](secrets.md#secrets) |
| `required` | `False` | The plugin cannot work without a value: the core refuses the call with [`NOT_CONFIGURED`](runtime.md#not-configured) |
| `default` | `None` | The value when nothing else sets the field; a secret has none |
| `options` | `()` | The choices of a `select`: `SettingOption(value, label, label_key=None)`, the key being `pluginSettings.<family>.<code>.option.<key>.<value>` |
| `min_length`, `max_length` | `None` | The bounds of a `string` |
| `minimum`, `maximum` | `None` | The bounds of a `number` or an `integer` |
| `env` | `None` | For a secret `system` field only: a variable name of the provider's own, accepted after the derived one. See [Environment Variables and Locking](secrets.md#environment) |

**When the declaration is checked.** The declaration is static and checked once, when the plugin
registers (`validate_declaration()`). Right before storing the plugin, the registry reserves its
environment variables (`claim_env_variables()`, see
[One owner per variable](secrets.md#one-owner-per-variable)).

**What a refusal does.** An invalid declaration, or a variable another plugin already reads, raises
`SettingsDeclarationError`: the plugin's module fails to import and the plugin is not registered, like
any import failure. The error is logged and listed by `GET /api/v1/system/plugin-diagnostics`
([Registry Pattern](../registry_pattern.md#registry-specializations)).

---

## 🌐 Labels and Translations {: #translations }

`label`, `description` and an option's `label` are English: the text the interface shows when it has
no translation, for example for a plugin mounted at runtime, whose fragment is not merged
([A Plugin's Translations](../registry_pattern.md#plugin-translations)). To translate them, the plugin
declares their keys, never built by the interface, and holds the texts in its own `i18n/` fragment,
under the branch of its settings:

| Key | Declared as |
|-----|-------------|
| `pluginSettings.<family>.<code>.label.<key>` | the field's `label_key` |
| `pluginSettings.<family>.<code>.description.<key>` | the field's `description_key` |
| `pluginSettings.<family>.<code>.option.<key>.<value>` | an option's `label_key` |
| `pluginSettings.<family>.<code>.missing.<key>` | the field's `missing_key`, optional: the field named in a sentence, with its article («la chiave API»), for the «to configure» window |

- `<family>` is `asset`, `fx`, `brim`, `enricher` or `group`, the families that have such a branch.
  The `tool` family has none ([A Field in a Tool Plugin](index.md#tool-field)).
- `<code>` is the code as the registry has it: the `provider_code` of an asset provider (`justetf`,
  `borsa_italiana`), the FX code with its case (`pluginSettings.fx.ECB`).

justETF's field, for example:

```python
# backend/app/services/asset_source_providers/justetf/plugin.py (excerpt)
settings_fields = (
    PluginSettingField(
        key="preferred_currency",
        type=SettingType.SELECT,
        scope=SettingScope.USER,
        label="Preferred currency",
        description="Search shows each fund only in this currency. …",
        default="all",
        options=(
            SettingOption("all", "All currencies", label_key="pluginSettings.asset.justetf.option.preferred_currency.all"),
            *(SettingOption(currency, f"{_CURRENCY_FLAGS[currency]} {currency}") for currency in _SUPPORTED_CURRENCIES),
        ),
        label_key="pluginSettings.asset.justetf.label.preferred_currency",
        description_key="pluginSettings.asset.justetf.description.preferred_currency",
    ),
)
```

Its currency options declare no key: `🇪🇺 EUR` reads the same in every language. Add the texts in the
four languages, naming the plugin's folder, from the repository root:

```bash
./dev.py i18n add "pluginSettings.asset.my_provider.label.region" --en "Region" --it "Regione" --fr "Région" --es "Región" --into asset_source_providers/my_provider
```

**Always pass `--into`.** Without it, `add` refuses:

- the first key of a new asset plugin, because the keys under `pluginSettings.asset` belong to plugins;
- any key of a plugin whose keys lie under two branches, as Borsa Italiana's do
  (`assets.providerParams.borsa_italiana` and `pluginSettings.asset.borsa_italiana`).

An FX plugin's first key, without `--into`, would land in the `pluginSettings` subsystem instead of
the fragment.

**The gate.** `./dev.py test utils gate-plugin-i18n-ownership` reads the declared keys (each field's
`label_key` and `description_key`, each option's `label_key`). It fails when one is not in the
plugin's fragment, or when a fragment key lies outside the plugin's branches
([The Ownership Gate](../registry_pattern.md#plugin-i18n-gate)).

---

## 👥 Scopes and Families {: #scopes }

| Scope | Value | Written by | Seen by |
|-------|-------|------------|---------|
| `system` | One for the whole instance | An administrator, or an [environment variable](secrets.md#environment) | Every signed-in user, read-only: a plain value in full, a secret only as set or unset |
| `user` | One per user | That user only | That user only: no endpoint shows it to anyone else, an administrator included |

Every signed-in user can read a plain `system` value: anything confidential is `secret=True`.

What a family may declare (`FAMILY_RULES` in `fields.py`):

| Family | `user` fields | Secrets | Why |
|--------|:-------------:|:-------:|-----|
| `asset` | ✅ | ✅ | Search and the probe of a configuration are made for a user |
| `fx` | ❌ | ✅ | A sync serves every user: an FX provider receives the instance's values only |
| `brim` | ✅ | ✅ | A parse runs for the user who imports: a personal value reaches it, and so does the instance's. The generic CSV declares the personal select `date_order` |
| `tool` | ✅ | ❌ | A Tool is computed on behalf of the user who asks, so a personal value reaches it; it calls no external source, so there is nothing to keep secret. Prepared: no shipped Tool declares a field ([A Field in a Tool Plugin](index.md#tool-field)) |
| `enricher` | ❌ | ✅ | An enricher reads the profile every user of the instance shares, in the weekly job too: only the instance's values reach it, as for FX |
| `group` | ❌ | ✅ | A [shared group](runtime.md#groups), not a family of plugins: one value for the whole instance that several plugins read, such as one source's key |

No other family supports settings: the signal and risk registries refuse a plugin that declares them.

**What a call receives.** The instance's values always; the user's values only when the call is made
for a user. Prices, history and metadata are shared by every user of an asset, and scheduled jobs run
for nobody in particular, so they never depend on one user's values:

| Call | `system` fields | `user` fields |
|------|-----------------|---------------|
| Asset `search()` and `resolve_url()` (`GET /api/v1/assets/provider/search`, `/search/stream`) | The instance's values | The caller's values |
| Asset probe (`POST /api/v1/assets/provider/probe`): current value, history, metadata | The instance's values | The caller's values |
| Asset current value, history, metadata and their refreshes, scheduled jobs included | The instance's values | Their defaults |
| FX `fetch_rates()` and `get_supported_currencies()` | The instance's values | — (none declared) |
| BRIM `parse()` (`POST /api/v1/brokers/import/files/{file_id}/parse`), only for a plugin that declares a field | The instance's values | The values of the user who imports |
| Tool `compute()` (`POST /api/v1/tools/compute`), only for a Tool that declares a field | The instance's values | The values of the user who asks |

**So a `user` field is never `required`.** `validate_declaration()` refuses it (`a personal field cannot
be required`, `plugin_settings/fields.py`): every call made for nobody, prices and scheduled jobs
included, would find the field empty and answer [`NOT_CONFIGURED`](runtime.md#not-configured) for
ever, while the catalogue of a user who saved a value says `configured: true`, because the catalogue
judges the caller's own values. A personal value is optional, with a default that works for nobody.

!!! example "Why a personal field cannot be required"

    An asset provider wants a personal `account_id`. Declared required, Anna's search would work and
    her catalogue would show **Configured**, but the nightly price refresh of the provider's assets
    runs for nobody and would always find it empty. The registry refuses the declaration, so the field
    is declared optional, and the provider prices without it.

---

## 🔢 Types and Validation {: #types }

| `type` | Value written (JSON) | Value from a variable | Bounds |
|--------|----------------------|-----------------------|--------|
| `string` | Text without control characters, from `min_length` to `max_length` characters: 1 to 4096 by default, 8 to 4096 for a secret | Taken as written for a secret; stripped otherwise | `min_length`, `max_length` |
| `number` | A finite number, not a boolean; an integer value only within ±9 007 199 254 740 991 (`MAX_SAFE_INTEGER`, 2^53 − 1) | `float()` of the stripped text | `minimum`, `maximum` |
| `integer` | A whole number (`5`, not `5.0`), only within ±9 007 199 254 740 991 (`MAX_SAFE_INTEGER`, 2^53 − 1) | `int()` of the stripped text | `minimum`, `maximum` |
| `boolean` | `true` or `false` | `1`, `true`, `yes`, `on` or `0`, `false`, `no`, `off`, in any case | — |
| `select` | Text, one of the option values | The stripped text, one of the option values | `options` |

**Checking a value.** `validate_value()` checks a value when it is written, `parse_env_value()` when
it comes from a variable. The message says why it is refused (`too short: at least 8 characters`,
`not one of the options`) and never contains the value, so a secret never travels back in a 422 or
reaches a log.

**The integer limit.** An integer is accepted only within ±`MAX_SAFE_INTEGER`: up to it a double, and
so the JavaScript number the settings page edits, holds every integer exactly. Past it the message is
`too large: at most 9007199254740991 in absolute value`, checked before the bounds.

**A saved value the field refuses later**, because the plugin narrowed a bound or dropped an option,
counts as unset: the field takes its default and reports the problem `invalid_stored`.

At registration, `validate_declaration()` checks that:

- `settings_fields` is a tuple of `PluginSettingField`, with unique keys;
- each `key` has the form above and does not end in `_file`, the suffix of the variables that name a
  file;
- `type` and `scope` are `SettingType` and `SettingScope` values, and `label` is not blank;
- a `user` field and a secret appear only where the family allows them;
- a secret is a `string`, has no `default`, and accepts at least 8 characters: `min_length` may raise
  that minimum, never lower it;
- `env` is set only on a secret `system` field: `LIBREFOLIO_` followed by uppercase letters, digits
  and `_`, neither starting with `LIBREFOLIO_PLUGIN_` (the prefix of the derived names) nor ending in
  `_FILE`; no two fields declare the same one;
- lengths are set only on a `string`, with `1 <= min_length <= max_length <= 4096`;
- bounds are set only on a `number` or an `integer`, finite, an integer bound within
  `MAX_SAFE_INTEGER`, `minimum <= maximum`;
- a `select` has options with distinct, non-empty values and non-blank English labels, and no other
  type has options;
- a `default` passes the same checks as a written value.

---

## 📖 Reading Values in the Plugin {: #reading-values }

`self.settings` is a `BoundSettings`:

| Member | Returns |
|--------|---------|
| `get(key, default=None)` | The value of the plain field `key`, or `default` when it has none |
| `secret(key)` | The value of the secret field `key`, or `None` when it has none |
| `missing` | The fields that leave the plugin not configured: required ones without a usable value, and any field whose variable is set but invalid |
| `fingerprint` | The identity of these values in the cache keys: see [Caching](runtime.md#caching) |
| `carries_user_secrets` | Whether a `user` secret with a value is bound: a value the caller chose. The core then hides the call's error texts whole ([A Secret the Caller Chose](secrets.md#user-secret-errors)) |

`get()` on a secret, `secret()` on a plain field, and either on a key the plugin does not declare
raise `KeyError`: a typo fails loudly. The `repr` of a `BoundSettings` names the secret fields set,
never their values.

- **Never read settings in `__init__`.** The registry creates the instance first and the core binds
  the values afterwards, never through the constructor. In `__init__`, and on any instance the core
  did not configure, `self.settings` holds only the declared defaults and no secret: a value read
  there is silently wrong.
- The registry also creates instances for its own needs (registration, the provider lists), which get
  no settings at all.
- **Read them in the operations the core calls through the boundary**: asset `search()`,
  `resolve_url()`, `get_current_value()`, `get_history_value()` and `fetch_asset_metadata()`; FX
  `fetch_rates()` and `get_supported_currencies()`; BRIM `parse()`; Tool `compute()`.
- Other members (properties, `params_schema`, `get_asset_url()`, `validate_params()`) may run on an
  instance the core did not configure, with the defaults and no secret.
- **Expect `None` for an optional field**: from `get()` when the field has no value and no default,
  from `secret()` when an optional secret is unset or unreadable. In an operation called through the
  boundary, a required field always has a value, and no field has an invalid variable: the boundary
  refuses those calls.
- **Keep the values on the instance, for one use.** Never copy one into a module-level or
  class-level object that outlives the instance, such as a shared HTTP client or a cache: the next
  use may be another user's.
- **A setting is not a provider parameter.** `provider_params` (described by `params_schema`) belong
  to one asset: they are stored in clear with it, shared by its users and returned by the asset API.
  An API key, or anything secret, goes in `settings_fields`, never in `provider_params`.

The test-only `mockprov` shows what a call receives: a search for `lf-settings-echo` returns one item
whose display name lists the plain values and, for each secret, only `set` or `unset`.

---

## 🔗 Related

- 🎛️ [Plugin Settings](index.md) — The overview and how a call gets its settings
- 🔐 [Environment Variables and Secrets](secrets.md) — Variables, locking and how secrets are kept
- 🚫 [Runtime](runtime.md) — `NOT_CONFIGURED`, caching, shared groups, call limits
