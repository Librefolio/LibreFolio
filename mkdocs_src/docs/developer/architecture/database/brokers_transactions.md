# 🏦 Brokers & Transactions

The core financial data. Brokers are containers for transactions, and transactions are the single source of truth for
every portfolio calculation.

## 📐 ER Diagram

```mermaid
erDiagram
    BROKER ||--o{ BROKER_USER_ACCESS : "has access"
    USER ||--o{ BROKER_USER_ACCESS : "granted to"
    BROKER ||--o{ TRANSACTION : "contains"
    TRANSACTION |o--o| TRANSACTION : "related to (bidirectional)"
    TRANSACTION }o--o| ASSET : "references"
    TRANSACTION }o..o| ASSET_EVENT : "realizes"

    BROKER {
        int id PK
        string name UK
        string description
        string portal_url
        string icon_url
        string default_import_plugin
        bool allow_cash_overdraft
        bool allow_asset_shorting
        bool is_active
        date opened_at
        text operating_profile "nullable, JSON"
    }

    BROKER_USER_ACCESS {
        int id PK
        int broker_id FK
        int user_id FK
        enum role "OWNER | EDITOR | VIEWER"
    }

    TRANSACTION {
        int id PK
        int broker_id FK
        int asset_id FK "Nullable"
        int related_transaction_id FK "Nullable, DEFERRED"
        int parent_transaction_id FK "Nullable, DEFERRED, one-way"
        int asset_event_id FK "Nullable, RESTRICT"
        string type "VARCHAR(32), TransactionType value"
        date date
        decimal quantity "signed"
        decimal amount "signed"
        string currency "ISO 4217, nullable"
        string tags "CSV"
        string description
        decimal cost_basis_override "Nullable"
        string cost_basis_currency "ISO 4217, nullable"
    }
```

## 📋 Tables

### 🏦 `brokers`

A brokerage account (for example Interactive Brokers, Degiro, a bank account). `id` has `AUTOINCREMENT`, since it
leaves the backend ([Post-migration Fixes](post_migration.md#autoincrement)).

| Column | Description |
|--------|-------------|
| `name` | Unique identifier in the UI |
| `description` | Free-text notes |
| `portal_url` | Link to the broker's web portal |
| `icon_url` | Custom icon for the UI |
| `default_import_plugin` | Default BRIM plugin code for imports |
| `allow_cash_overdraft` | When `true`, permits negative cash balances (margin trading) |
| `allow_asset_shorting` | When `true`, permits negative asset quantities (short selling) |
| `is_active` | `false` = account closed (historical data preserved) |
| `opened_at` | Real-world account opening date |
| `operating_profile` | Nullable `TEXT`: the broker's operating profile as JSON (order modes and fees per currency, conversion mode, tax regime; `schemas/broker_profile.BrokerOperatingProfile`). `NULL` = no profile. Read and written only through `stored_operating_profile` / `operating_profile_text`, which tolerate a text they cannot read |

!!! note "No base currency"

    A broker has no single base currency: it can hold positions in any number of currencies at once. Cash balances
    are tracked per currency, as the sum of the transaction amounts.

### 🤝 `broker_user_access`

Per-broker, per-user role grants. The columns, `share_percentage` included, are in
[Users & Access](users_access.md#broker-user-access).

| Role | Can view | Can edit | Can manage access |
|------|----------|----------|-------------------|
| `VIEWER` | ✅ | ❌ | ❌ |
| `EDITOR` | ✅ | ✅ | ❌ |
| `OWNER` | ✅ | ✅ | ✅ |

The user who creates a broker is its `OWNER`. Owners can grant `EDITOR` or `VIEWER` to other users, for shared
household portfolios.

### 💰 `transactions` {: #transactions }

The single source of truth for every financial operation. Each transaction belongs to exactly one broker. `id` has
`AUTOINCREMENT`, since it leaves the backend.

| Column | Description |
|--------|-------------|
| `broker_id` | FK to broker, required |
| `asset_id` | FK to asset; nullable for cash-only operations (DEPOSIT, WITHDRAWAL) |
| `type` | `TransactionType` value: BUY, SELL, DIVIDEND, INTEREST, REWARD, DEPOSIT, WITHDRAWAL, FEE, TAX, ADJUSTMENT, TRANSFER, FX_CONVERSION, CASH_TRANSFER. A plain `VARCHAR(32)` with no `CHECK` constraint ([Enum column lengths](column_types.md#enum-column-length)) |
| `date` | Trade date: the day the operation was made, not the day its cash settles |
| `quantity` | Signed asset delta (+in, −out). Default 0, `NOT NULL`. `RealDecimal(22, 10)`: up to 15 digits before the point and 15 significant digits, every decimal place within them ([Decimal Columns](column_types.md#decimal-columns)) |
| `amount` | Signed cash delta (+in, −out). Default 0, `NOT NULL`. `RealDecimal(18, 6)`: up to 15 digits before the point and 15 significant digits, every decimal place within them |
| `currency` | ISO 4217 code, required when amount ≠ 0 |
| `related_transaction_id` | Bidirectional self-FK of the paired operations (TRANSFER, FX_CONVERSION, CASH_TRANSFER) |
| `parent_transaction_id` | One-way self-FK of a charge (FEE, TAX) to the transaction it belongs to (BUY, SELL, DIVIDEND, INTEREST, DEPOSIT, WITHDRAWAL, REWARD); the parent does not point back. `DEFERRABLE INITIALLY DEFERRED`, no `ON DELETE` action; partial index `idx_transactions_parent` (only the linked rows) |
| `tags` | Comma-separated user tags |
| `description` | Free text |
| `cost_basis_override` | Frozen per-unit cost of an incoming lot ([below](#cost-basis-override)). A per-unit price, so `RealDecimal(24, 12)` like the prices: up to 12 digits before the point and 15 significant digits, every decimal place within them |
| `cost_basis_currency` | ISO 4217 code of `cost_basis_override`; set and cleared with it |
| `asset_event_id` | FK to `asset_events`, `ON DELETE RESTRICT`: the global asset event this transaction realizes |

Indexes: `idx_transactions_broker_date (broker_id, date, id)`, `idx_transactions_asset_date (asset_id, date)`,
`idx_transactions_related`, `idx_transactions_parent` (partial) and `idx_transactions_asset_event`.

**Design rules:**

- `quantity` and `amount` are **signed** and **NOT NULL**: a balance is the plain sum of the rows, done in Python by
  `financial_math`, never with an SQL `SUM()` ([Decimal Columns](column_types.md#decimal-columns)).
- Paired transactions are **bidirectional** (A→B and B→A), through a `DEFERRABLE INITIALLY DEFERRED` FK checked at
  commit.
- A charge points **one way** at its parent (`parent_transaction_id`): many charges, one parent, no chains.
  `related_transaction_id` stays the link of the three pairs. The rules of the link:
  [Linked Charges](../../backend/transactions/linked_charges/index.md).
- `link_uuid` is accepted by create payloads only as transient batch correlation; it is not a `transactions` column.
- Tags are stored as CSV for simple `LIKE` queries without a join table.

---

## 🧊 `cost_basis_override`: Snapshot Architecture {: #cost-basis-override }

`cost_basis_override` holds a **frozen acquisition cost** for incoming lots that do not come from a BUY in the same
broker: asset transfers, positive ADJUSTMENT seeds, inheritances, broker-import snapshots, and REWARDs (units received
as income in kind, at their value on receipt).

### ❓ Problem

When assets move from broker A to broker B, or a broker-import plugin seeds a position from a snapshot or a succession
report, the receiving broker needs the historical cost basis (average purchase cost) for FIFO and tax calculations.
Without a snapshot, every P&L calculation would need a history that may not be available.

### ⚙️ Solution

- **Auto.** Create and update payloads can ask the backend for the weighted average cost with
  `cost_basis_mode="auto"` or `"auto-detail"`. After create-link resolution, the batch service computes a per-unit WAC
  and writes its amount and currency to the staged receiving row.
- **Manual.** A payload supplies the `cost_basis_override` currency object directly.
- **Promote.** `TXPromoteBatchItem` has no `cost_basis_mode`, and the promote stage computes no WAC. Its per-unit value
  comes from `resolved_fields.cost_basis_override`, which only an API client sends: the merge dialogs send
  `description` and `tags` alone.

See **[📊 Weighted Average Cost (WAC)](../../../financial-theory/technical-analysis/performance-metrics/weighted-average-cost.md)**
for the formula, the effects of each transaction type, and examples.

!!! example "A transfer between brokers"

    Broker A holds 10 shares bought at 100 EUR and 10 at 120 EUR. You transfer 5 to broker B with Auto cost: the
    receiving row stores `cost_basis_override` = 110 and `cost_basis_currency` = EUR, per unit. Broker B's FIFO reads
    a lot of 5 shares at 550 EUR without reading broker A's history.

### 📏 Rules

| Side | `cost_basis_override` |
|------|----------------------|
| Sender (qty < 0) | Never required. A `TRANSFER` sender takes none: a promote clears it from that side, with or without `resolved_fields` |
| Receiver (qty > 0) | Required for `TRANSFER`, `ADJUSTMENT` and `REWARD`: supplied by hand, resolved by a promote, or computed for an Auto mode. A `REWARD`'s is its value on receipt, always stated: Auto is refused (`costBasisAutoNotAllowed`, rule 12c) |

- **An `ADJUSTMENT` taking units out has no value.** The API refuses a cost on it (`costBasisNotAllowed`, rule 12b),
  and every engine ignores one a row still stores (`FifoInputTransaction.from_transaction()`).
- **A split of a `TRANSFER` pair or a broker deletion** clears it on the former sender
  ([Broker Deletion](../../backend/transactions/service/broker_deletion.md#broker-deletion)).

### 🧮 How batch Auto-WAC is staged

1. `compute_wac_and_fx_issues()` runs after create, promote, and create-link resolution.
2. `_compute_wac_for_auto_items()` selects only parsed create/update rows whose `cost_basis_mode` is `auto` or
   `auto-detail`.
3. `_auto_cost_source()` picks the pool:
    - the receiving side of a `TRANSFER` (a `TRANSFER` row with `related_transaction_id`, set by create-link
      resolution or a promote, or loaded with a saved pair) averages its partner's broker as of the partner's date,
      without the partner's outgoing leg or itself;
    - any other row averages its own broker as of its own date, without itself.
4. `compute_wac_iterative()` reads the session-visible transaction history and returns the WAC;
   `_compute_wac_for_auto_items()` writes its per-unit amount and currency to `cost_basis_override` and
   `cost_basis_currency`.

Around these steps:

- The giving leg of each `TRANSFER` pair the batch splits needs no cost: the split itself (`apply_splits()`) leaves it
  an `ADJUSTMENT` without a value ([Split & Promote](../../backend/transactions/split_promote.md#transfer-giving-leg)).
- Missing FX data becomes a `wacFxUnavailable` batch issue instead of a stored unresolved cost.
- A split-linked `ADJUSTMENT` skips the stored Auto-WAC: the portfolio engine rescales the total cost from the live
  split relationship.

The service only changes and flushes the existing session. The `/transactions/validate` caller always rolls it back;
the `/transactions/commit` caller commits only when `response.committed` is true.

### ✍️ Manual override cases

Exit tax, inheritances, gifts, corporate actions: these need a user-specified value, because the fiscal basis differs
from the mathematical average. The frontend shows a warning when an ADJUSTMENT with a positive quantity has no override.

### 📥 BRIM import seeds

A BRIM plugin may set `cost_basis_override` directly when the report already holds the fiscal book value:

- **Intesa Sanpaolo** `patrimonio` snapshots create a cash `DEPOSIT` when non-zero liquidity is present, plus one
  cashless `ADJUSTMENT` per holding. The plugin divides the total *Controvalore di carico fiscale €* by the quantity
  and stores the result as a **per-unit** override.
- **Crédit Agricole** succession rows (`GIRO ALTRO DOSSIER`, `VERS.TITOLI`) are cashless transfer-ins from an
  untracked dossier: positive `ADJUSTMENT`s with a per-unit override and no `DEPOSIT`.

### 🚪 `opened_at` and the BRIM preview

The frontend BRIM wizard also uses `brokers.opened_at` as an import-preview guard. The check is frontend-only and
strict: `txDate < info.openedAt`.

- Rows strictly before the opening date get the local status `before_opening`, are deselected, and cannot be imported.
- Rows dated exactly on `opened_at` remain valid.
- The user can click **Edit broker date**, then re-check the preview.

---

## 💱 Currency & FX Integration

The `currency` field of `transactions` is an **ISO 4217 string** (`EUR`, `USD`, `JPY`). There is **no foreign key** to
an FX table: currencies are standard codes, validated with `pycountry` in the application.

- **What a request writes** must be an ISO 4217 alphabetic code (`iso_currency_code()` in `schemas/common.py`): a
  transaction's cash or cost basis, an asset's currency, a manual event, a manual FX rate or conversion route, a BRIM
  import, a user's base currency. Case and surrounding spaces do not matter (` eur ` is stored as `EUR`).
- **A name, a number or a ticker is refused** with a 422: a currency name (`Euro`), a numeric code (`978`) or a crypto
  ticker (`BTC`). The error names the code the text stands for when there is one (`'840'`: USD;
  `suggested_iso_currency()`).
- **What is read back** is not checked again (`Currency.validate_code`, the lenient rule): a value stored by an
  earlier version still loads, lists and can be deleted.

### ⚠️ Stored codes that are not ISO codes

A stored code that is not canonical is reported, never changed:

- a warning at every start, and `./dev.py db currencies` (`services/platform/stored_currencies.py`, 14 places; see
  [Command-Line Tools](../../../admin/cli_tools/index.md), «Currency Codes That Are Not ISO Codes»);
- the BRIM gap-fix refuses to compare a broker whose cash holds such a code
  ([BRIM Plugin Guide](../patterns/brim_plugin_guide/index.md));
- the currency picker shows such a value with the ISO code it stands for (`GET /utilities/currencies/suggest`, on
  `iso_currency_candidates()`, the rule behind `suggested_iso_currency()`);
- the check of a backup for a restore warns `non_iso_currencies` when the archive holds one.

### 🔀 Converting between currencies

Transactions have no relation to the FX tables; the link is logical:

- when the system converts between currencies (for example to aggregate a multi-currency portfolio), it queries the
  [FX Rates subsystem](fx_rates.md);
- the backend resolves conversion chains automatically: RON → JPY may route through EUR.

!!! info "Why no currency table?"

    Currencies are an international standard (ISO 4217) with a fixed, well-known list. Storing them as strings avoids
    joins, while validation stays strict in the application.

### 💱 Implied FX rate

For an `FX_CONVERSION` pair, the rate the broker applied comes from the two linked rows:

```text
implied_rate = |amount_to| / |amount_from|
```

The frontend compares it with the market rate from `POST /fx/currencies/convert` (amount 1, one date). The rate is
cached in the `fxStoreRegistry` TimeSeriesStore, so a later lookup of the same pair and date is instant. The
comparison shows in:

- the promote-suggest banner of the bulk workspace (`TxBulkBanners.svelte`), when two standalone transactions look
  like an FX conversion;
- the FX conversion form, as an info tooltip between the «From» and «To» panels.

---

## 🔗 Related Documentation

- 📖 [Brokers (User Guide)](../../../user/brokers/index.md) — how to create and manage brokers
- 🤝 [Broker Sharing](../../../user/brokers/sharing.md) — the RBAC sharing system
- 📚 [Transaction Types (Financial Theory)](../../../financial-theory/instruments/transaction-types/index.md) — the
  definitions of all transaction types
- 💱 [FX Architecture](../../backend/fx/architecture/index.md) — how FX conversion works
- 💱 [FX Configuration & Routing](../../backend/fx/configuration/index.md) — the provider fallback chain
