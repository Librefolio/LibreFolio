# 💰 Domain selects

Selects that pick one of the app's own things. All but `FxProviderSelect` wrap
[`SearchSelect`](search-select.md#searchselect) with `inlineSearch`.

| Component | Picks | Data |
|:--|:--|:--|
| [`CurrencySearchSelect`](#currencysearchselect) | a currency | `currencyStore` |
| [`CountrySearchSelect`](#countrysearchselect) | a country | `countryStore` |
| [`FxProviderSelect`](#fxproviderselect) | the routes of a currency pair | `currencyGraphStore` |
| [`ImportPluginSelect`](#importpluginselect) | a BRIM import plugin | `importPluginCatalogue` |
| [`BrokerSearchSelect`](#brokersearchselect) | a broker | the caller |
| `SectorSearchSelect` | a sector (the sector `DistributionEditor`), `excludedSectors` hides those used | `sectorStore` |
| `UserSearchSelect` | the user to share a broker with (`BrokerSharingPanel`) | the caller |
| `AssetSelect` | an asset, in the guided import and **Merge assets**; elsewhere [`AssetPickerPanel`](asset-picker-panel.md#assetpickerpanel) | `assetStore` |

## 💰 CurrencySearchSelect {: #currencysearchselect }

A specialized `SearchSelect` for currency selection.

- Shows the **flag emoji** (or the symbol), the ISO code with its symbol, and the currency name.
- Loads the list through the shared `currencyStore` (session cache, reloaded when the language changes).
- Searchable by code, name, symbol (€, $, £), ISO-2 country codes and localized country names.
- **Shortcuts** at the top of the list: *All currencies* (`includeAll`), *Back to default* (`defaultCurrency`),
  *Original value* (`originalCurrency`).
- **Restricting the list.** `allowedCurrencies` keeps only the listed codes, `excludedCurrencies` hides a set.
- **`configuredOnly`** keeps only the currencies at either end of a configured FX pair
  (`fxRoutesStore.getConfiguredCurrencySet()`), plus `value` and `defaultCurrency`. The currency a chain route passes
  through is left out, since syncing a chain stores only the composed rate of its own pair.
- **Create forex.** `createForexLabel` + `onCreateForex` become `SearchSelect`'s create footer (the «Create forex…» of
  the asset detail and of the portfolio toolbar).
- `ariaLabel` names the trigger where no visible label does (a table cell).

**A stored value that is no currency of the list** (`978`, `EURO`, saved as typed) stays in the field instead of the
placeholder, as a disabled option. It shows a warning icon and a line naming the ISO code it stands for, or the codes
it may stand for (`common.nonIsoCurrency.*`; `data-testid="currency-non-iso-hint"`, with the one code in
`data-suggestion`).

- The answer is asked once per value, through `currencyStore.suggestCurrency()`. Until it comes, and for an ISO code
  the list lacks, the value is shown as it is.
- There is no one-click fix: choosing the code is up to the user. In the asset modal a new currency is a currency
  change, which deletes the asset's prices and its events other than splits (`AssetCurrencyChangeModal`).

**Every field that asks for a currency is this component** — never a `SimpleSelect`, a native `<select>` or free
text: 180 currencies cannot be scrolled.

- **In a DataTable**, an amount is the `editable-amount` cell (its currency is this component) and a currency alone is
  a `custom` cell with it.
- **In the forms drawn from a plugin's schema** (price providers, enrichers, plugin settings), a parameter typed
  `currency` is this component. So is a `select` whose options are currencies (CoinGecko's `vs_currency`, 45 codes),
  restricted to them with `allowedCurrencies`.
- **Telling them apart.** `currencyChoice(key, options)` (`ui/select/currencyChoice.ts`) recognises a key that speaks of
  a currency with every option a three-letter code, so justETF's «all / EUR / USD…» stays a plain select.

The gate `src/currencyField.gate.test.ts` fails on a plain select that asks for a currency, on a component that builds
its own list with `getAllCurrencies()`, on an `editable-select` cell of currencies, and on a schema form that draws a
`select` without asking `currencyChoice`. It holds the countries too: see [CountrySearchSelect](#countrysearchselect).

**Used in**: currency fields across the app — FX pair creation (base/quote), broker form, asset modal, dashboard and
asset detail target currency, settings, the asset profile («Edit data»), the plugin parameter and plugin settings
forms.
**Data source**: `GET /api/v1/utilities/currencies` — ISO 4217 reference list;
`GET /api/v1/utilities/currencies/suggest?value=` — what a stored value stands for (`canonical`, `suggestion`,
`candidates`).

## 🌍 CountrySearchSelect {: #countrysearchselect }

A specialized `SearchSelect` for choosing one country.

- Flag emoji as icon, the ISO3 code and the localized name; searchable by ISO3, ISO2 and name.
- Loads the shared `countryStore` list and reloads it when the language changes.
- `excludedCountries` hides the countries already used (the geographic `DistributionEditor`).
- `compact` for a table cell; `testId` and `ariaLabel` are forwarded to `SearchSelect`.

**Every field that asks for a country is this component** — never a `SimpleSelect` or a native `<select>` of ~250
countries. In a DataTable it is a `custom` cell (the asset profile's «Domicile» and «Issuer's country» use
`ProfileSearchCell`). The gate `src/currencyField.gate.test.ts` fails on a plain select that asks for a country, on a
component that builds the options of every country (`getAllCountries().map(…)`; a lookup by name or code is allowed),
and on an `editable-select` cell of countries.

**Used in**: the geographic distribution editor, the asset profile («Edit data»).
**Data source**: `GET /api/v1/utilities/countries`.

## 🔌 FxProviderSelect {: #fxproviderselect }

Despite its name and its folder, not a `SearchSelect`: a self-contained **FX route picker** for currency pairs, which
composes none of the generic selects.

- **Selected routes** in an `OrderableList` — drag & drop sets their priority.
- **Picker**: routes found by DFS over the currency graph — a section of direct (1-step) routes and chain routes in
  collapsible sections by step count — with its own full-text search, where every space-separated token must match.
- **Provider info bar** with icons, tooltips and a link to each provider's `docs_url`.
- The `MANUAL` provider is never offered (backend-only sentinel).

**Used in**: `FxPairAddModal` — creating and editing a currency pair.
**Data source**: `GET /api/v1/fx/providers`, through `currencyGraphStore`.

## 📥 ImportPluginSelect {: #importpluginselect }

A `SearchSelect` for BRIM import plugins.

- Shows each plugin with its broker icon, name and description.
- Searches the plugin code and name — and the description, which only ever earns the lowest tier (see
  [ranking](search-select.md#ranking-the-matches)).
- `compatiblePlugins` restricts and orders the list: the plugins compatible with an uploaded file, by backend
  priority.
- The list comes from `importPluginCatalogue` (`stores/reference/pluginCatalogues.ts`), asked once per session and
  shared by every instance.

**Used in**: the import wizard (one parser per file) and the broker form (default import plugin).
**Data source**: `GET /api/v1/brokers/import/plugins` — registered BRIM provider plugins.

## 🏦 BrokerSearchSelect {: #brokersearchselect }

A `SearchSelect` specialized for broker selection.

- Shows `BrokerIcon` + broker name for each option, with the user's role icon.
- `inlineSearch` mode — type directly in the trigger to filter.
- The caller passes the `brokers` list; `disabledIds` greys out rows, and `createLabel` + `onCreateNew` add a **Create
  new** footer.

**Used in**: the transaction form (broker, and source/destination brokers of transfers), the import wizard (global
broker) and the files page (broker assignment).
**Data source**: none of its own — the list comes from the caller.
