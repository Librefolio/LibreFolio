# 📊 Assets & Pricing

Global financial instruments, their prices, their events, their pricing source and their descriptive profile. Assets
are shared across all users; only the transactions referencing them belong to a user.

## 📐 ER Diagram

```mermaid
erDiagram
    ASSET ||--o{ TRANSACTION : "referenced in"
    ASSET ||--o{ PRICE_HISTORY : "has history"
    ASSET ||--o| ASSET_PROVIDER_ASSIGNMENT : "priced by"
    ASSET ||--o{ ASSET_EVENT : "has events"
    ASSET_PROVIDER_ASSIGNMENT ||--o{ ASSET_EVENT : "generates"
    ASSET ||--o{ ASSET_PROFILE_UPDATE : "profile history"
    ASSET ||--o| ASSET_ENRICHERS : "read by"

    ASSET {
        int id PK
        string display_name UK
        string identifier_isin
        string identifier_ticker
        string asset_type "VARCHAR(32), AssetType value"
        string currency
        bool is_benchmark "shared, default false"
    }

    PRICE_HISTORY {
        int asset_id FK
        date date "UNIQUE with asset_id"
        decimal open "nullable"
        decimal high "nullable"
        decimal low "nullable"
        decimal close "nullable"
        decimal volume "nullable"
        decimal adjusted_close "nullable"
        string currency
        string source_plugin_key
    }

    ASSET_PROVIDER_ASSIGNMENT {
        int id PK
        int asset_id FK
        string provider_code
        string identifier
        enum identifier_type "TICKER, ISIN, URL, AUTO_GENERATED, COINGECKO_ID..."
        json provider_params
    }

    ASSET_EVENT {
        int id PK
        int asset_id FK
        date date
        enum type "DIVIDEND, INTEREST, PRICE_ADJUSTMENT, SPLIT, MATURITY_SETTLEMENT"
        decimal value
        string currency
        int provider_assignment_id FK "nullable — NULL = manual"
        text notes "nullable"
    }

    ASSET_PROFILE_UPDATE {
        int id PK
        int asset_id FK "ON DELETE CASCADE"
        string key "a voice of the catalogue"
        text value "JSON, nullable"
        string source "enricher code, user, legacy"
        int user_id FK "nullable, ON DELETE SET NULL"
        date read_on
        date source_date "nullable"
    }

    ASSET_ENRICHERS {
        int asset_id PK "ON DELETE CASCADE"
        text config "JSON"
        text state "JSON"
    }
```

## 📦 `ASSET`

Table `assets`: the global definition of a financial instrument. `display_name` is unique; the identifier columns
(`identifier_isin`, `identifier_ticker`, …) are indexed but not unique. `id` has `AUTOINCREMENT`, since it leaves the
backend. Each asset belongs to an [Asset Type](../../../financial-theory/instruments/asset-types/index.md).

- 💰 **`currency`**: the asset's native currency (USD for Apple, EUR for ASML).
- 🏷️ **`asset_type`**: one `AssetType` value; see [Asset types and subtypes](#asset-types) below.
- 🔖 **Identifiers**: one column per `IdentifierType` (`identifier_isin`, `identifier_ticker`, `identifier_cusip`,
  `identifier_sedol`, `identifier_figi`, `identifier_uuid`), for a search without a join, plus `identifier_other`, a
  JSON list of soft identifiers (codes without a column of their own, broker labels).
- ⚙️ **Other columns**: `icon_url`, `quote_base_quantity` (how many units the market quote refers to, such as 100 for
  a bond quoted on base 100), `active`, `user_url`.
- 📋 **Description, countries and sectors** are not columns of `assets`: they are voices of the
  [asset profile](#asset-profile).

### ⭐ `is_benchmark`

`BOOLEAN NOT NULL DEFAULT 0`: the asset is offered as a comparison benchmark.

- **Where it shows.** The risk benchmark selector (`BenchmarkSelect.svelte`) and the chart's comparison-asset picker
  (`SignalAssetParamControl.svelte`) list flagged assets in a section of their own.
  `GET /api/v1/assets/query?is_benchmark=true|false` filters on the flag (omitted = both).
- **Shared, not per user**: `assets` has no owner column, so the flag is the same for every user.
- **Independent of `asset_type`**: any asset can be a benchmark, and an `INDEX` asset does not have to be one.
- **Seeded once**: migration `004_release_1_2_0_schema` set the flag on the existing `INDEX` assets, only when it
  created the column. A flag the user cleared later is never restored.

### 🏷️ Asset types and subtypes {: #asset-types }

`assets.asset_type` stores exactly one `AssetType` value (`backend/app/db/models/enums.py`):

| Level | Values |
|-------|--------|
| Base types | `STOCK`, `ETF`, `BOND`, `CRYPTO`, `FUND`, `CROWDFUND`, `HOLD`, `COMMODITY`, `REAL_ESTATE`, `INDEX`, `OTHER` |
| ETF subtypes (family `ETF`) | `ETF_STOCK`, `ETF_BOND`, `ETF_COMMODITY`, `ETF_REAL_ESTATE`, `ETF_CRYPTO`, `ETF_MONETARY` |
| Crowdfunding subtype (family `CROWDFUND`) | `CROWDFUND_REAL_ESTATE` |

A subtype says which base type the instrument contains: `ETF_BOND` is an ETF that holds bonds,
`CROWDFUND_REAL_ESTATE` a crowdfunding loan backed by property. `ETF_MONETARY` (money-market funds) is the one subtype
with no base-type counterpart. The plain `ETF` and `CROWDFUND` values stay valid, for mixed or unstated content.

- 🗄️ **Stored as is.** The column keeps the exact value, and nothing rolls up in the database. The daily state's
  `by_type` bucket also keeps the stored value (`DailyStateBuilder._distribute_allocation()` in
  `financial_math/portfolio/daily_state.py`). A grouping, where there is one, is made at read time, in two ways:
    - **Family** (`ETF_*` under `ETF`, `CROWDFUND_*` under `CROWDFUND`, any other value its own):
      `asset_type_family()` in `backend/app/services/assets/type_rules.py`, used by the bulk asset edit to warn when a
      type change crosses families. The frontend keeps its own copy for display, `ASSET_TYPE_FAMILY` /
      `assetTypeFamily()` in `frontend/src/lib/utils/assetTypes.ts`, for the asset-type select and both allocation
      charts ([Allocation Panel](../../../user/dashboard/charts/allocation-panel.md)).
    - **Content** (`ETF_STOCK` under `STOCK`, `ETF_MONETARY` stays itself): `asset_type_content()` in the same file,
      used by the allocation view (`financial_math/portfolio/allocation_view.py`) to give each asset its class, so a
      subtype rolls up to the base type it holds, not to its family.
- 🚫 **`INDEX`** is the one value with backend behaviour: transactions on an `INDEX` asset are refused
  (`batch_creates.py`). It does not imply `is_benchmark`.
- ➕ **Adding a value** needs no migration: the column is a plain `VARCHAR(32)` with no `CHECK` constraint
  ([Enum column lengths](column_types.md#enum-column-length)). The frontend tables keyed on the enum must follow:
  `frontend/src/lib/utils/__tests__/assetTypeTables.test.ts` reads the enum from `backend/app/db/models/enums.py` and fails
  when one of them misses the new value.

## 📈 `PRICE_HISTORY`

Table `price_history`: daily OHLCV (open, high, low, close, volume) data, one row per `(asset_id, date)`. Populated by
the asset pricing providers.

- **Nullable range.** `open`, `high`, `low` and `close` are all nullable. The
  [price resolver](../../backend/transactions/price_resolver.md) values a day from `close`, and uses the day's range
  only when `open`, `high` and `low` are all present.
- **Precision.** The prices are `RealDecimal(24, 12)` (12 digits before the point) and `volume` is `RealDecimal(24, 0)`
  (24 digits before the point). A price keeps 15 significant digits, every decimal place within them, and reads back
  as written; a volume reads back at 15 significant digits.
- **Limits.** A provider's prices are truncated to 15 significant digits, rounded down; a date with a value no column
  can keep is skipped. A manual price over any limit, or a manual volume past 24 digits, is refused. See
  [Decimal Columns](column_types.md#decimal-columns).
- **`fetched_at`** is the time of the row's last change ([Timestamps](column_types.md#timestamps)).

## 🔌 `ASSET_PROVIDER_ASSIGNMENT` {: #asset-provider-assignment }

Table `asset_provider_assignments`: which provider fetches an asset's prices and metadata, at most one per asset
(`UNIQUE (asset_id)`). It decouples the asset from its data source.

- 📋 Example: «Use Yahoo Finance (`yfinance`) for Apple (`AAPL`)».
- 🔑 **`identifier`** / **`identifier_type`**: how the provider names the asset, and what kind of value that is
  (`ProviderInputType`: `TICKER`, `ISIN`, `URL`, `AUTO_GENERATED`, `COINGECKO_ID`). `identifier` is NULL for
  `AUTO_GENERATED` providers.
- ⚙️ **`provider_params`** (JSON text): provider-specific configuration, validated by the plugin.
- 🕒 **`last_fetch_at`**: the last fetch attempt; NULL = never fetched.

The provider system uses the [Registry Pattern](../patterns/registry_pattern.md) for extensibility.

## 📅 `ASSET_EVENT`

Table `asset_events`: asset-level events that change the price or pay a distribution. `id` has `AUTOINCREMENT`, since
it leaves the backend. Events are distinct from transactions:

- **Events** describe what happens to the **asset globally** (a dividend, a stock split).
- **Transactions** describe what happens in a **user's portfolio** (a buy, a sell).

| Event Type | Effect on Price | Description |
|-----------|----------------|-------------|
| `DIVIDEND` | Price drops by the event value (ex-date) | Cash distribution from equity/ETF |
| `INTEREST` | Price drops by the event value | Interest payment from debt/loan |
| `PRICE_ADJUSTMENT` | Algebraic change (+/−) | Non-cash value change (write-down, haircut, re-rating) |
| `SPLIT` | Changes quantity, not total value | Stock/unit split |
| `MATURITY_SETTLEMENT` | Final capital return | The asset reaches maturity; no further calculations |

- **`provider_assignment_id`** references the assignment that generated the event, `ON DELETE CASCADE`; NULL is a
  manual event.
- **Deduplication.** Events are upserted **in place**, per source, on `(asset_id, date, type)`: a sync matches only
  the events of its own assignment, and a matched row keeps its id, so the transactions linked to it stay linked.
  There is no unique constraint: a manual and a generated event can share a date and type.
- **Manual events** are edited by id or matched on date and type. A `create` item (the transaction form's **+ New
  event**) is refused on a date and type the asset already has, instead of overwriting it. A sync never deletes them.
  See [Asset Events](../../backend/assets/events/storage.md#dedup-strategy).

**Indexes**: `(asset_id, date)`, `(asset_id, type, date)`, `(provider_assignment_id)`.

## 🪪 Asset profile {: #asset-profile }

The descriptive facts of an asset (its description, countries, sectors, costs, a bond's maturity…) live in two tables,
written by the enrichers and by the user. What a voice is and how an enricher reads it:
[Enricher Plugin Guide](../patterns/enricher_plugin_guide/reading.md#voices).

**`asset_profile_updates`**: one row per change of one voice of an asset's profile.

- **`key`**: the voice, one of the profile catalogue (`services/assets/profile/catalogue.py`). Plain text with no
  `CHECK`: a new voice is a catalogue entry, with no migration.
- **`value`**: the voice's stored form as JSON text; NULL is a value left empty on purpose.
- **`source`**: the enricher's code, `user` for a value written by hand, or `legacy` for a value copied from the
  former `classification_params` column by [`006_release_1_4_0_schema`](migrations.md#migration-006).
- **`user_id`**: who wrote a `user` row (`ON DELETE SET NULL`); NULL for a source.
- **`read_on`**: the day the value was read or written, the day it holds from. **`source_date`**: the day the source
  says its data are of, when it says one.
- **Writes** (`services/assets/profile/store.py`): a new value is a new row, written only when it differs from the
  voice's value now. A source's reading of the same day as the voice's last row, by that same source, overwrites that
  row. A row can be deleted to forget a change, and every row goes with its asset (`CASCADE`).
- **Index**: `ix_asset_profile_updates_asset_key_read_on (asset_id, key, read_on)`, which every read of the store
  searches.

**`asset_enrichers`**: one row per asset (`asset_id` its primary key, `CASCADE`).

- **`config`**: a JSON object, plugin code → the binding that plugin reads. The order of its keys is the priority, so
  it is stored as written. Only the user writes it.
- **`state`**: a JSON object, plugin code → when it last read this asset and with what outcome. Only the reads that
  save write it: two columns, so neither overwrites the other.

The distributions `geography` and `sector` store their weights as **fractions** that sum to exactly 1, with 4
decimals:

- **In the UI**, weights are percent: the distribution editor and the distribution CSV import accept a total within
  0.005 points of 100, and divide each weight by 100 before saving.
- **In the backend**, the catalogue validates a map with `FAGeographicArea` and `FASectorArea`
  (`backend/app/schemas/assets/metadata.py`). `BaseDistribution._validate_and_normalize_weights` rejects a sum farther
  than 0.01 from 1. Otherwise it renormalizes the weights, quantizes them to 4 decimals with `ROUND_HALF_EVEN`, and
  puts the rounding residue on the smallest weight.

!!! example "A distribution off by a rounding"

    A user enters countries at 60.0, 30.0 and 10.004 percent: the total, 100.004, is within 0.005 of 100. Saved as
    fractions, the weights are renormalized to sum to exactly 1 with 4 decimals.

## 🔗 Related Documentation

- 📚 [Asset Types (Financial Theory)](../../../financial-theory/instruments/asset-types/index.md) — Stock, ETF, Bond,
  Crypto, etc.
- ⚙️ [Asset Architecture](../../backend/assets/architecture/index.md) — how asset prices are fetched and managed
- 📋 [Asset Providers List](../../backend/assets/system_providers.md) — available pricing providers
