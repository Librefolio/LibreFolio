# 📋 Asset Plugin Contract

What an asset source provider declares and implements: the methods of `AssetSourceProvider`, a complete example, the
plugin's folder and translations, and its settings and secrets.

---

## 📋 ABC Methods

### ✅ Required (Abstract)

| Method | Signature | Description |
|--------|-----------|-------------|
| `provider_code` | `@property → str` | Unique identifier (e.g., `"yfinance"`) |
| `provider_name` | `@property → str` | Display name (e.g., `"Yahoo Finance"`) |
| `test_cases` | `@property → list[dict]` | Test cases for automated testing (`identifier`, `identifier_type`, `provider_params`) |
| `test_search_query` | `@property → str \| None` | Search query for automated tests. `None` if search not supported. |
| `get_current_value(identifier, type, params)` | `async → FACurrentValue` | Fetch latest price. Returns `value`, `currency`, `as_of_date`, `source`. When the quote carries a timestamp, `as_of_date` is its date in the exchange's timezone, not in UTC. |
| `get_history_value(identifier, type, params, start, end)` | `async → FAHistoricalData` | Fetch historical OHLCV data for date range. Return raw data only — no gap filling. How to date and build each point: [History Points](#history-points). |
| `validate_params(params)` | `→ None` | Validate provider-specific `provider_params`. Raise `AssetSourceError` if invalid. Use `pass` if no params needed. |

### 💪 Strongly Recommended (Override)

!!! tip "Implementing `search()` is strongly recommended"

    Without search, users must know the exact asset identifier (ticker, ISIN, URL) upfront. With search, they can type a name like "Apple" and pick from results.

| Method | Default | Description |
|--------|---------|-------------|
| `search(query)` | Raises `NOT_SUPPORTED` | Search for assets by name, ticker, or ISIN. Returns `[{identifier, identifier_type, display_name, currency, type}]`; a result may add `quote_base_suggestion` ([Quote Base Suggestion](search.md#quote-base-suggestion)) and `icon_url`, the asset's icon when the source gives it at search time. |

### 🔧 Optional (Override) {: #optional-override }

| Method | Default | Description |
|--------|---------|-------------|
| `get_icon` | `None` | Provider icon URL for the UI |
| `supports_history` | `True` | Set `False` for providers that only support current prices (e.g., web scrapers) |
| `supports_bulk_current` | `False` | A class attribute: `True` when `get_current_values_bulk` prices many assets in one request. Checked when the class is defined: `True` without an override stops the import. See [Current Values in Bulk](calls.md#bulk-current) |
| `calls_external_service` | `True` | A class attribute: whether the provider reaches an external service, so its calls are counted against the instance's call limits ([Call Counting](#call-counting)). `False` for a provider that computes its answers with no network, such as `scheduled_investment` |
| `bulk_current_max_items` | `100` | A class attribute: the most items one `get_current_values_bulk` call receives, a whole number of at least 1; the core splits a larger group |
| `get_current_values_bulk(items)` | Raises `NOT_SUPPORTED` | The current value of many assets in one call, each answer under its item's `key`. See [Current Values in Bulk](calls.md#bulk-current) |
| `current_min_refresh_seconds` | `None` | A property: how long a current value stays fresh, in seconds; `None` keeps two minutes, less than two minutes is ignored. For a source with a budget of calls, read it from a setting (`self.settings`): the core reads it on the configured instance only, before the call and outside the provider's thread, so no I/O here. See [Asset Architecture → Current Values Read in Bulk](../../../backend/assets/architecture/current-quotes.md#bulk-current-reads) |
| `params_schema` | `[]` | List of field definitions for `provider_params`, used by the frontend to generate dynamic forms. Never a secret there. See [Provider Parameters](#params-schema) |
| `get_asset_url(identifier, type, params)` | `None` | Generate URL to the provider's page for this asset (e.g., Yahoo Finance quote page). Shown to the user: never a secret in it, see [Secrets](#secrets) |
| `resolvable_url_domains` | `[]` | Domains this provider can turn a page URL back into a search-item for (opt-in). See [Asset Search & Link-Finder](../../../backend/assets/search_link_finder.md). |
| `resolve_url(url)` | `None` | Inverse of `get_asset_url`: open a provider page URL → return one search-item dict, a list of dicts, or `None`. Enables the [last-resort external search stack](search.md#last-resort-fallback). |
| `accepted_identifier_types` | `[TICKER, ISIN]` | Input types accepted by this provider (shown in frontend dropdown), the preferred first: `TICKER`, `ISIN`, `URL`, `AUTO_GENERATED`, or `COINGECKO_ID` ([below](#coingecko-id)) |
| `fetch_asset_metadata(identifier, type, params)` | `None` | Fetch asset metadata (type, currency, name, identifiers) from the provider; never the description, sectors or countries, which are the enrichers' |
| `suggest_quote_base(identifier, type, params)` | `None` | How many units one price refers to (the asset's `quote_base_quantity`), as an `FAQuoteBaseSuggestion`, when the source's own data says it: Yahoo Finance suggests 100 for a line it quotes in pence. Asked by the probe's `metadata` operation only: see [Quote Base Suggestion](search.md#quote-base-suggestion) |
| `cooldown_scope(identifier, type, params)` | `None` | The part of the provider a pause after «too many requests» covers, such as a site's host; `None` pauses the whole provider. Called before every call, so no I/O, and never a secret in the result: see [Too Many Requests](calls.md#too-many-requests) |
| `provider_help_url` | `None` | URL to the provider's documentation page (served by the running instance) |
| `attribution` | `None` | The line the source's terms ask to show with its prices, as an `FAProviderAttribution` (`text`, an `https://` `url`): a constant, never a setting. See [Attribution](#attribution) |
| `settings_fields` | `()` | The values the provider needs from the instance or from each user: an API key, a region, a preference. Read with `self.settings` in the operations, never in `__init__`: see [Settings](#settings) |
| `test_only` | `False` | `True` for a provider that exists for the tests: hidden from the provider list and from the settings catalogue and, outside test mode, not served at all ([Test-Only Plugins](../plugin_settings/tests.md#test-only)) |
| `tier` | `FAProviderTier.COMMUNITY` | Where the provider stands in the asset search: `PREMIUM` for a source the instance vouches for, such as licensed data; when at least one premium provider is available, its results come first. A class attribute; a valid string (`"premium"`) is accepted. See [Search Order](search.md#search-order) |
| `search_priority` | `100` | The provider's place in the search inside its tier, lower first: a whole number of at least 0. A class attribute; a wrong value stops the import |
| `shutdown()` | no-op | Called at app teardown to clean up resources (close sessions, stop threads). Override if your provider holds persistent connections. |
| `generate_static_url(path)` | — | Helper to build `/api/v1/uploads/plugin/asset/{path}` |

---

## 🔍 Method Details

The rules behind the shorter cells of the tables above.

### 📅 History Points {: #history-points }

- **The exchange's day.** Date each point and event on its session's day in the exchange's timezone, not on the UTC
  date of a midnight timestamp: the refresh stores the dates as given
  ([Dates on the Exchange's Own Day](../../../backend/assets/architecture/sync.md#exchange-timezone)).
- **As the source gives it.** `FAPricePoint` checks no sign. The refresh discards a day with a close of 0 or less, or
  a negative open, high, low or volume, and names it in its result
  ([Discarded Days](../../../backend/assets/architecture/sync.md#discarded-provider-days)).
- **The source's first day.** A source that has no prices before some day (a plan's window) sets `history_starts` to
  that day, and the sync tells the user ([The Source's First Day](../../../backend/assets/architecture/sync.md#history-starts)).

### 🧩 Provider Parameters (`params_schema`) {: #params-schema }

Each field of `params_schema` has:

- a `key`;
- a `type`: `string`, `number`, `currency`, `select` with `options` / `option_labels`, or `ui_component` for a custom
  editor;
- `required` (shown with a red `*`);
- optionally `default`, `placeholder`, a short `label` (the caption) and a `description` (the tooltip).

| Text | Taken from, first found |
|---|---|
| Caption | the translation `assets.providerParams.<code>.label.<key>`, else `label`, else the raw `key` |
| Tooltip | the translation `assets.providerParams.<code>.description.<key>`, else `description` |

Declare a `label` so users do not see internal names. Both translations live in the provider's own fragment: see
[Plugin Folder and Translations](#plugin-folder).

The parameters belong to one asset and are stored in clear with it: never a secret there, see [Settings](#settings).

### 🪙 `COINGECKO_ID` {: #coingecko-id }

`COINGECKO_ID` is CoinGecko's own code (`bitcoin`); it reaches the plugin as `IdentifierType.OTHER`. The type is named
after its source on purpose: a generic name stays free for the future, and another source with its own code gets a
type of its own.

A provider that accepts `COINGECKO_ID` gets it as the assignment type of a search row typed `OTHER`, and
`<provider>:<id>` among the asset's other identifiers.

### 🔢 Call Counting {: #call-counting }

With `calls_external_service = True`, each call through `call_provider()` is counted before it leaves, on the
provider's row or on the shared group whose credits it spends (`services/platform/call_counter.py`). When an instance
limit is full, the call is refused with `AssetCallLimitError`, a `RATE_LIMITED` refusal, and never leaves.

### 🏷️ Attribution {: #attribution }

`GET /assets/provider` exposes the `attribution`, and the interface draws it with `ProviderAttributionNote` on the
plugin's card in Settings › Plugins; the screens that show the source's prices carry none. Its user-guide page
carries it too. CoinGecko's is «Powered by CoinGecko».

---

## 💻 Implementation Example

```python
# backend/app/services/asset_source_providers/my_provider/plugin.py

from datetime import date
from decimal import Decimal
from backend.app.db import IdentifierType
from backend.app.db.models import ProviderInputType
from backend.app.services.assets.base import AssetSourceError, AssetSourceProvider
from backend.app.services.assets.registry import AssetProviderRegistry
from backend.app.services.platform.provider_registry import register_provider
from backend.app.schemas.prices import FACurrentValue, FAHistoricalData, FAPricePoint

@register_provider(AssetProviderRegistry)
class MyProvider(AssetSourceProvider):

    @property
    def provider_code(self) -> str:
        return "my_provider"

    @property
    def provider_name(self) -> str:
        return "My Data Provider"

    @property
    def test_cases(self) -> list[dict]:
        return [
            {"identifier": "AAPL", "identifier_type": IdentifierType.TICKER, "provider_params": None}
        ]

    @property
    def test_search_query(self) -> str | None:
        return "Apple"  # Return None if search not supported

    @property
    def params_schema(self) -> list[dict]:
        """Optional: define fields for frontend dynamic form."""
        # Per-asset parameters, stored in clear with the asset: never a secret here.
        # An API key is a plugin setting (settings_fields): see Settings below.
        return [
            {"key": "exchange", "type": "string", "required": False, "label": "Exchange", "description": "Exchange to price the asset on"},
        ]

    def get_asset_url(self, identifier, identifier_type, provider_params=None) -> str | None:
        """Optional: URL to the provider's page for this asset."""
        return f"https://myprovider.com/asset/{identifier}"

    async def get_current_value(
        self, identifier: str, identifier_type: IdentifierType, provider_params: dict
    ) -> FACurrentValue:
        # A synchronous client call stays direct; the service runs this coroutine
        # in the dedicated provider thread.
        price = self._sync_client.fetch_price(identifier)
        return FACurrentValue(
            value=Decimal(str(price)),
            currency="USD",
            as_of_date=date.today(),
            source=self.provider_name,
        )

    async def get_history_value(
        self, identifier: str, identifier_type: IdentifierType,
        provider_params: dict | None, start_date: date, end_date: date
    ) -> FAHistoricalData:
        # Return ONLY actual trading days; do not add an internal to_thread call.
        raw_data = self._sync_client.fetch_history(identifier, start_date, end_date)
        prices = [
            FAPricePoint(date=d, close=Decimal(str(p)), open=None, high=None, low=None, volume=None, currency="USD")
            for d, p in raw_data
        ]
        return FAHistoricalData(prices=prices, currency="USD", source=self.provider_name)

    def validate_params(self, params: dict | None) -> None:
        # No params required — accept anything
        pass
```

---

## 🗂️ Plugin Folder and Translations {: #plugin-folder }

A provider is a folder of `asset_source_providers/`:

```text
backend/app/services/asset_source_providers/
├── static/            ← the family's icons, served under /api/v1/uploads/plugin/asset/… (generate_static_url)
└── my_provider/
    ├── __init__.py    ← its docstring and nothing else
    ├── plugin.py      ← the code above
    └── i18n/          ← optional: en.json, it.json, fr.json, es.json
```

Restart the app: `AssetProviderRegistry` loads `plugin.py` as
`backend.app.services.asset_source_providers.my_provider.plugin`. Import and patch the provider's names from that
module: the package re-exports nothing.

A helper only this provider uses sits beside `plugin.py` as `_*.py`. Discovery, the layout and the gate that keeps it
(`./dev.py test utils gate-plugin-layout`) are in [Plugin Folder Layout](../registry_pattern.md#plugin-layout).

### 🌍 Translations

A provider has two translation spaces, both keyed by the code `provider_code` returns, which need not be the folder's
name — the `yahoo_finance/` folder registers `yfinance`:

| Space | Holds |
|---|---|
| `assets.providerParams.<provider_code>` | The captions and tooltips of its `params_schema` fields, `label.<key>` and `description.<key>` |
| `pluginSettings.asset.<provider_code>` | The texts of its [settings](#settings), `label.<field>`, `description.<field>` and `option.<field>.<value>`, the keys its `settings_fields` declare ([Labels and Translations](../plugin_settings/declaring.md#translations)) |

Borsa Italiana's fragment (`borsa_italiana/i18n/`) holds both; justETF's (`justetf/i18n/`) holds both too (its
`currency` param and its setting). Add the keys in the four languages, naming the folder with `--into`:

```bash
./dev.py i18n add "assets.providerParams.my_provider.label.exchange" --en "Exchange" --it "Borsa" --fr "Place de cotation" --es "Bolsa" --into asset_source_providers/my_provider
./dev.py i18n add "assets.providerParams.my_provider.description.exchange" --en "Exchange to price the asset on" --it "…" --fr "…" --es "…" --into asset_source_providers/my_provider
./dev.py i18n where "assets.providerParams.my_provider.label.exchange"   # the file that holds the key
```

Without `--into`, `add` refuses:

- a new provider's first key, because the keys under `assets.providerParams` and `pluginSettings.asset` belong to
  plugins only;
- every new key of a provider whose keys lie under both branches, as Borsa Italiana's do.

`./dev.py test utils gate-plugin-i18n-ownership` then keeps every key under the provider's spaces in its fragment
([A Plugin's Translations](../registry_pattern.md#plugin-translations)).

---

## 🎛️ Settings {: #settings }

A provider that needs an API key, a region or a user's preference declares it in `settings_fields`. The core resolves
the values (environment variable, saved value, default), decrypts the secret ones and binds them to a new instance
before each use. The provider reads them in its operations with `self.settings.get("key")` and
`self.settings.secret("key")`:

```python
from backend.app.services.plugin_settings.fields import PluginSettingField, SettingScope, SettingType


class MyProvider(AssetSourceProvider):
    settings_fields = (
        PluginSettingField(key="api_key", type=SettingType.STRING, scope=SettingScope.SYSTEM, secret=True, required=True, label="API key"),
    )

    async def get_current_value(self, identifier, identifier_type, provider_params=None) -> FACurrentValue:
        api_key = self.settings.secret("api_key")  # never in __init__
        ...
```

- **Never read settings in `__init__`.** The core binds them after the instance is created, so `__init__` sees only
  the declared defaults and no secret. The same holds for the members the core may call on an instance it did not
  configure: properties, `params_schema`, `get_asset_url()`, `validate_params()`.
- **A secret is a setting, never a provider parameter**: `provider_params` are stored in clear with the asset, shared
  by its users and returned by the asset API.
- **A required field without a value** makes `call_provider()` answer `NOT_CONFIGURED` before any I/O.
- **Never return a secret, log it, or put it in a URL you log or in an exception message**: masking is only a safety
  net.
- **Texts.** Declare `label_key` and `description_key` on each field, and `label_key` on the options that need a
  translation, under `pluginSettings.asset.<provider_code>`; the texts go in your fragment
  ([Translations](#plugin-folder)). The English `label` stays the fallback.

**Scopes.** Either kind can be secret.

| Scope | Holds | Reaches |
|---|---|---|
| `system` | One value for the instance, saved by an administrator or set by `LIBREFOLIO_PLUGIN_ASSET_<CODE>_<FIELD>`; a secret one may also name an explicit variable of its own in `env` | Every operation |
| `user` | Each user's own value | Only `search()`, `resolve_url()` and the probe: prices, history and metadata get the instance's values only |

**Where users set them.** **Settings › Plugins** lists every provider that declares a field the user may see, and the
asset dialog shows **Configure** next to the provider. While the provider is not configured, the asset dialog shows
**To configure** and a search offers **Configure** on a row of its own ([The Interface](../plugin_settings/interface.md#interface)).

### 🔐 Secrets Stay Out of the Caller's Reach {: #secrets }

Any signed-in user can probe a provider with an identifier and parameters of their choosing
(`POST /api/v1/assets/provider/probe`, **Test Configuration**), on an instance that carries the instance's secrets.
So:

- **Never put a secret in `get_asset_url()`**: the URL is shown to the user, as the **Provider URL** of the asset
  dialog.
- As a last line of defence, the probe withholds a URL that shows one of the provider's secrets
  (`core.public_asset_url()`): it answers `provider_url: null`, and the log has a warning naming the provider,
  `Provider asset URL withheld: it shows a secret`.
- **Never put a secret in `cooldown_scope()`**: the core asks it before the call, outside the masking, and the scope
  keys the pause registry and appears in its log lines.
- **Never send a secret in a request whose host comes from the `identifier` or the `provider_params`**: the caller
  would choose the host, and receive the secret. No masking reaches a request that has left. Send it only to the
  hosts your provider knows.

**A caller's own secret hides the call's errors whole.** When a call carries a `user` secret, a value its caller chose
(`self.settings.carries_user_secrets`), `call_provider()` turns every text of the error that shows a secret, the
caller's or the instance's, into `***` entirely, instead of masking each occurrence in place.

- **Why.** Masked in place, the text would tell whether a chosen value occurs next to an instance secret, and so read
  it a guess at a time.
- **What stays.** The error's type and `error_code`, and every `details` item that shows no secret: put what explains
  a failure there.
- **Precise masking** stays in the log lines, and in a call that carries only instance secrets. In both cases every
  occurrence of a secret is found at once, and occurrences that overlap or touch become a single `***`
  ([Secrets](../plugin_settings/secrets.md#secrets)).

The full contract (types, environment variables, secrets, caching, the API and the security model) is in
[Plugin Settings](../plugin_settings/index.md).
