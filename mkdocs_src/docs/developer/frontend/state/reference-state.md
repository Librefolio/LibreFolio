# 🗃️ Reference State

The **Reference State** holds the "dictionaries" of the app: master data the user creates, edits or deletes (brokers,
assets), and lists the server keeps for everybody (currencies, countries, sectors, FX routes, transaction types,
installed plugins, users).

## 🗂️ Stores

All these stores are in `src/lib/stores/reference/`, except `transactionTypeStore` (`src/lib/features/transactions/`).

| Store | API Endpoint | Purpose |
|:------|:-------------|:--------|
| **`brokerStore`** | `/brokers?include_inaccessible=true` | Brokers the user can see: the accessible ones with their `user_role`, the inaccessible ones with `user_role: null`. Lookups by id from any component and role helpers (`canEditBroker`, `getEditableBrokers`). |
| **`assetStore`** | `/assets/query` | All accessible financial instruments (Stocks, ETFs, Crypto, …), looked up by id. |
| **`currencyStore`** | `/utilities/currencies` | ISO 4217 currencies with symbols and flags; reloaded when the language changes. `suggestCurrency(value)` asks `/utilities/currencies/suggest`, once per value, what a stored value that is no ISO code stands for; a failure answers «no suggestion» and is asked again next time. |
| **`countryStore`** | `/utilities/countries` | ISO 3166-1 countries (alpha-3 and alpha-2 codes, name, flag), looked up by alpha-3; reloaded when the language changes. |
| **`sectorStore`** | `/utilities/sectors` | The standard financial sectors (GICS-based: Technology, Health Care, Financials, …) and their emoji. |
| **`fxRoutesStore`** | `/fx/providers/routes` | The configured FX pairs and the currencies they reach (the two ends of each pair). Currency selectors with `configuredOnly`, the FX pair dialog and the risk panels offer only what the user can convert. `invalidateFxRoutes()` forces a reload; a write of the routes on the portfolio bus does too. |
| **`transactionTypeStore`** | `/transactions/types` | The transaction types (BUY, SELL, DIVIDEND, …) and their behavioral rules. |
| **`pluginCatalogues`** | `/assets/enrichers`, `/assets/provider`, `/brokers/import/plugins`, `/fx/providers` | The installed plugins of each family. A save of the plugin settings calls `invalidatePluginCatalogues()`. |
| **`userDirectory`** | `/users/search` | Who the users are, to name the uploaders of files. `loadUserDirectory(requiredIds)` asks once more for an id it does not know. |

## 📐 Architecture & Flow

`brokerStore` and `assetStore` are built on `createEntityStore` ([Core Infrastructure](core-infrastructure.md)), the
cache for user-scoped lists that modals create, edit and delete. `fxRoutesStore`, `pluginCatalogues` and
`userDirectory` are built on `createReferenceCatalogue` (`referenceCatalogue.ts`). The others are read-only module
caches with an idempotent `ensure…Loaded()` that shares the request in flight.

```mermaid
---
config:
  layout: elk
---
graph TD
    EntityStore["🛠️ createEntityStore (generic factory)"]
    API["🐍 Backend API (FastAPI)"]
    Modals["Create / edit / delete modals"]

    subgraph Reference_Stores ["Reference Stores"]
        B_Store["🏦 brokerStore"]
        A_Store["💼 assetStore"]
        C_Store["💶 currencyStore"]
        R_Store["💱 fxRoutesStore"]
        T_Store["📝 transactionTypeStore"]
    end

    subgraph UI_Components ["UI Components"]
        Dropdown["Forms & Dropdowns (AssetPickerPanel, CurrencySearchSelect, TransactionTypeSearchSelect)"]
        Tables["DataTables (TransactionsTable, …)"]
    end

    EntityStore -. "builds" .-> B_Store
    EntityStore -. "builds" .-> A_Store

    API -->|"GET (load)"| B_Store
    API -->|"GET (load)"| A_Store
    API -->|"GET (read-only)"| C_Store
    API -->|"GET (read-only)"| R_Store
    API -->|"GET (read-only)"| T_Store

    Modals -->|"merge / invalidate"| B_Store
    Modals -->|"merge / invalidate"| A_Store

    B_Store -->|"Subscribe"| Dropdown
    A_Store -->|"Subscribe"| Dropdown
    C_Store -->|"Subscribe"| Dropdown
    R_Store -->|"Subscribe"| Dropdown
    T_Store -->|"Subscribe"| Dropdown

    B_Store -->|"Subscribe"| Tables
    A_Store -->|"Subscribe"| Tables
```

### 🗂️ Reference catalogues

`createReferenceCatalogue` holds a list the server keeps for everybody on screen: asked once per session, shared by
every reader, asked again only when it changes, with no time limit.

- Concurrent readers share one request; a failed read is not kept, and the next reader asks again.
- `invalidate()` marks the answer old but keeps it for the readers on screen (`peek()`); **Refresh** invalidates.
- An account change forgets everything, and a request still out rejects, so one account never receives another's answer.

### 🔄 Reactivity & Caching

The stores are session caches; they never write to the backend themselves.

1. **Load once**: `ensureBrokersLoaded()`, `ensureAssetsLoaded()`, `ensureCurrenciesLoaded(language)` and the other
   `ensure…Loaded()` functions fetch on the first call; later calls resolve at once or share the request in flight.
   `refreshAllBrokers()` / `refreshAllAssets()` empty the cache and fetch again.
2. **Reactivity**: components subscribe to a version counter (`brokerStoreVersion`, `assetStoreVersion`,
   `currencyStoreVersion`, `fxRoutesVersion`, `typesVersion`; `sectorEmojiVersion()` for the sectors) and read the data
   through plain getters (`getBrokerInfo(id)`, `getAssetInfo(id)`, …), which re-run when the counter moves.
3. **After a mutation**: the modal that saved calls `mergeBrokers` / `mergeAssets` (a partial upsert that keeps the
   fields the patch does not carry) or evicts the entry with `invalidateBroker` / `invalidateAfterMutation`, which also
   marks the cache as not loaded so the next `ensure…Loaded()` fetches again.
4. **No optimistic update**: the cache changes only after the server has answered, so there is nothing to roll back.

### 🖼️ Broker icon hydration {: #broker-icon-hydration }

A component that only has a partial broker (`{id, name}`) asks for its icon fields with
`ensureBrokerIconFieldsLoaded(brokerId)`; `BrokerIcon` does so when given a `brokerId` and no icon field.

- **No request by id**: the store waits for the broker list (the request in flight, or one it starts) and settles the
  id. The list answers for every broker: an accessible one carries `icon_url`, `portal_icon_url` and
  `default_import_plugin`, an inaccessible one its `icon_url`; an id it lacks is deleted or not visible to the user.
- **Why not `GET /brokers/{id}`**: it adds nothing for a listed broker, and answers 404, with a console line, for
  another user's broker or a deleted one.
- **At most once per cache generation** (`settledIconFieldIds`): a broker with no icon, portal icon or import plugin is
  a valid state, not missing data, so an icon effect re-run on every cache change must not ask again in a loop.
- Calls for the same broker share one wait; many brokers share one list request. `invalidateBroker`,
  `refreshAllBrokers` and the session reset release the settled ids, and a list answer from an old session settles
  nothing.
- The store writes nothing to the console: the API client logs a failed list request.
