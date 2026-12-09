# 🏦 Brokers & Transactions

The core financial data structure. Brokers are containers for transactions, and transactions are the single source of truth for all portfolio calculations.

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

Represents a brokerage account (e.g., Interactive Brokers, Degiro, a bank account).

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

!!! note "No base_currency"

    Unlike some portfolio trackers, brokers do **not** have a single base currency.
    A broker can hold positions in any number of currencies simultaneously.
    Cash balances are tracked per-currency via summation of transaction amounts.

### 🤝 `broker_user_access`

RBAC model — per-broker, per-user role grants.

| Role | Can view | Can edit | Can manage access |
|------|----------|----------|-------------------|
| `VIEWER` | ✅ | ❌ | ❌ |
| `EDITOR` | ✅ | ✅ | ❌ |
| `OWNER` | ✅ | ✅ | ✅ |

The first user to create a broker is automatically `OWNER`. Owners can grant `EDITOR`/`VIEWER` to other users, enabling shared household portfolios.

### 💰 `transactions`

The single source of truth for all financial operations. Each transaction belongs to exactly one broker.

| Column | Description |
|--------|-------------|
| `broker_id` | FK to broker — required |
| `asset_id` | FK to asset — nullable for cash-only ops (DEPOSIT, WITHDRAWAL) |
| `type` | `TransactionType` value: BUY, SELL, DIVIDEND, INTEREST, DEPOSIT, WITHDRAWAL, FEE, TAX, ADJUSTMENT, TRANSFER, FX_CONVERSION, CASH_TRANSFER. A plain `VARCHAR(32)` with no `CHECK` constraint; databases created before 22/09/2026 still declare `VARCHAR(14)`, which SQLite does not enforce — see [Migrations](index.md#enum-column-length) |
| `date` | Trade date: the day the operation was made, not the day its cash settles (B-52) |
| `quantity` | Signed asset delta (+in, −out). Default 0, NOT NULL. `RealDecimal(22, 10)`: up to 15 digits before the decimal point (decision N63) and 10 decimal places, read back as written (see [Decimal Columns](index.md#decimal-columns)) |
| `amount` | Signed cash delta (+in, −out). Default 0, NOT NULL. `RealDecimal(18, 6)`: up to 15 digits before the decimal point (decision N63) and 6 decimal places, read back as written (see [Decimal Columns](index.md#decimal-columns)) |
| `currency` | ISO 4217 code — required when amount ≠ 0 |
| `related_transaction_id` | Bidirectional self-FK for paired ops (TRANSFER, FX_CONVERSION, CASH_TRANSFER) |
| `parent_transaction_id` | One-way self-FK of a charge (FEE, TAX) to the transaction it belongs to (BUY, SELL, DIVIDEND, INTEREST, DEPOSIT, WITHDRAWAL); the parent does not point back. `DEFERRABLE INITIALLY DEFERRED`, no `ON DELETE` action; partial index `idx_transactions_parent` (only the linked rows). Since 1.4 (migration 006, step `charge_links`) |
| `tags` | Comma-separated user tags |
| `description` | Free-text |
| `cost_basis_override` | Frozen per-unit cost for incoming seeded lots: receiving `TRANSFER`s, positive `ADJUSTMENT`s, imported snapshots, inheritances (see below). A per-unit price, so `RealDecimal(24, 12)` like the prices: up to 12 digits before the decimal point and 12 decimal places, read back as written (see [Decimal Columns](index.md#decimal-columns)) |
| `cost_basis_currency` | ISO currency code for `cost_basis_override`; nullable with the amount |
| `asset_event_id` | FK to AssetEvent — links transaction to a global asset event |

**Design rules:**

- `quantity` and `amount` are **signed** and **NOT NULL** — a balance is the plain sum of the rows, done in Python by `financial_math`, never with an SQL `SUM()` (see [Decimal Columns](index.md#decimal-columns))
- Paired transactions are **bidirectional** (A→B and B→A) using `DEFERRABLE INITIALLY DEFERRED` FK
- A charge points **one way** at its parent (`parent_transaction_id`): many charges, one parent, no chains; `related_transaction_id` stays the link of the three pairs (the rules of the link: [Linked Charges](../../backend/transactions/linked_charges.md))
- `link_uuid` is accepted by create payloads only as transient batch correlation; it is not a `transactions` column
- Tags are stored as CSV for simple `LIKE` queries without a join table

---

## 🧊 `cost_basis_override` — Snapshot Architecture

The `cost_basis_override` field implements a **frozen acquisition cost** pattern for incoming lots that did not originate from a normal BUY in the same broker: asset transfers, positive ADJUSTMENT seeds, inheritances, and broker-import snapshots.

### ❓ Problem

When assets move from Broker A to Broker B, or when a broker-import plugin seeds a historical position from a snapshot/succession report, the receiving broker needs the historical cost basis (PMC — Prezzo Medio di Carico) for FIFO/tax calculations. Without a snapshot, the system would need to query unavailable history every time it calculates P&L.

### ⚙️ Solution

Create and update payloads can request backend WAC with
`cost_basis_mode="auto"` or `"auto-detail"`. After create-link resolution, the
batch service computes a per-unit WAC and writes its amount and currency to the
staged receiver row. A manual payload instead supplies the
`cost_basis_override` currency object directly.

Batch promote is a separate boundary: `TXPromoteBatchItem` has no
`cost_basis_mode`, and the promote stage does not calculate WAC. Its resolved
per-unit value comes from `resolved_fields.cost_basis_override`, which only an API
client sends: the merge dialogs send `description` and `tags` alone.

See **[📊 Weighted Average Cost (WAC)](../../../financial-theory/technical-analysis/performance-metrics/weighted-average-cost.md)** for the full formula, transaction effects, and examples.

### 📏 Rules

| Side | `cost_basis_override` |
|------|----------------------|
| Sender (qty < 0) | Never required. A `TRANSFER` sender takes none: a promote clears it from that side, with or without `resolved_fields`. An `ADJUSTMENT` taking units out has no value (developer decision N78-1, 21/10/2026): the API refuses one (`costBasisNotAllowed`, rule 12b), and every engine ignores one an older row still stores (`FifoInputTransaction.from_transaction()`). A split of a `TRANSFER` pair or a broker deletion clears it on the former sender (decision 47, see [Broker Deletion](../../backend/transactions/service.md#broker-deletion)) |
| Receiver (qty > 0) | Required for `TRANSFER` and `ADJUSTMENT`; supplied manually, resolved by promote, or computed for a create/update auto mode |

### 🧮 How batch auto-WAC is staged

- `compute_wac_and_fx_issues()` runs after create, promote, and create-link resolution.
- `_compute_wac_for_auto_items()` selects only parsed create/update rows whose
  `cost_basis_mode` is `auto` or `auto-detail`.
- `_auto_cost_source()` picks the pool: the receiving side of a `TRANSFER` (a
  `TRANSFER` row with `related_transaction_id`, set by create-link resolution or a
  promote, or loaded with a saved pair) averages its partner's broker as of the
  partner's date, without the partner's outgoing leg or itself; any other row
  averages its own broker as of its own date, without itself.
- `compute_wac_iterative()` reads the session-visible transaction history and
  returns the WAC; `_compute_wac_for_auto_items()` writes its per-unit amount and
  currency to `cost_basis_override` and `cost_basis_currency`.
- The giving leg of each `TRANSFER` pair the batch splits needs no cost: the split
  itself (`apply_splits()`) leaves it an `ADJUSTMENT` without a value (see
  [Split & Promote](../../backend/transactions/split_promote.md#transfer-giving-leg)).
- Missing FX data becomes a `wacFxUnavailable` batch issue instead of silently
  persisting an unresolved cost.
- A split-linked `ADJUSTMENT` skips stored auto-WAC because the portfolio engine
  rescales total cost from the live split relationship.

The service only mutates and flushes the existing session. The
`/transactions/validate` caller always rolls it back; the
`/transactions/commit` caller commits only when `response.committed` is true.

### ✍️ Manual override cases

Exit Tax, inheritances, gifts, corporate actions — these require a user-specified value because the fiscal basis differs from the mathematical average. The frontend shows a warning when no override is set on an ADJUSTMENT with positive qty.

### 📥 BRIM import seeds

BRIM plugins may set `cost_basis_override` directly when the source report already contains the fiscal book value:

- Intesa Sanpaolo `patrimonio` snapshots create a cash `DEPOSIT` when non-zero liquidity is present plus one cashless `ADJUSTMENT` per holding. The plugin divides total *Controvalore di carico fiscale €* by quantity and stores the result as a **per-unit** override.
- Crédit Agricole succession rows (`GIRO ALTRO DOSSIER`, `VERS.TITOLI`) are cashless transfer-ins from an untracked dossier, so they are positive `ADJUSTMENT`s with per-unit override and no `DEPOSIT`.

### 🚪 `opened_at` and BRIM preview gate

`brokers.opened_at` is also used by the frontend BRIM wizard as an import-preview guard. The shipped check is frontend-only and strict: `txDate < info.openedAt`. Rows strictly before the opening date receive local status `before_opening`, are deselected, and cannot be imported; rows dated exactly on `opened_at` remain valid. Users can click **Edit broker date** and then refresh/re-check the preview.

---

## 💱 Currency & FX Integration

The `currency` field in `transactions` is an **ISO 4217 string** (e.g., `EUR`, `USD`, `JPY`). There is **no foreign key** to an FX table — currencies are standard codes, validated with `pycountry` at the application layer:

- **What a request writes** — a transaction's cash or cost basis, an asset's currency, a manual event, a manual FX rate or conversion route, a BRIM import, a user's base currency (E-19a) — must be an ISO 4217 alphabetic code (`iso_currency_code()` in `schemas/common.py`, E-18). Case and surrounding spaces do not matter (` eur ` is stored as `EUR`); a currency name (`Euro`), a numeric code (`978`) or a crypto ticker (`BTC`) is refused with a 422, which names the code the text stands for when there is one (`'840'`: USD; E-19a, `suggested_iso_currency()`).
- **What is read back** is not checked again (`Currency.validate_code`, the lenient rule): a value stored by an earlier version still loads, lists and can be deleted.
- **What is stored and not canonical** is reported, never changed (E-19a): a warning at every start and `./dev.py db currencies` ([admin guide](../../../admin/cli_tools.md), «Currency Codes That Are Not ISO Codes»; `services/platform/stored_currencies.py`, 14 places), and the BRIM gap-fix refuses to compare a broker whose cash holds such a code ([guide](../patterns/brim_plugin_guide.md)). The currency picker shows such a value with the ISO code it stands for, and the check of a backup for a restore warns `non_iso_currencies` when the archive holds one (E-19b1; `GET /utilities/currencies/suggest`, on `iso_currency_candidates()`, the rule behind `suggested_iso_currency()`).

The dotted line in the ER diagram represents a **logical relationship**, not a relational one:

- When the system needs to **convert between currencies** (e.g., aggregating a multi-currency portfolio), it queries the [FX Rates subsystem](fx_rates.md).
- The backend resolves conversion chains automatically — e.g., RON → JPY may route through EUR.

!!! info "Why no currency table?"

    Currencies are an international standard (ISO 4217) with a fixed, well-known list. Storing them as strings avoids unnecessary joins while keeping validation strict at the application layer.

### 💱 Implied FX Rate Derivation

For `FX_CONVERSION` paired transactions, the effective exchange rate applied by the broker can be derived from the two linked rows:

```
implied_rate = |amount_to| / |amount_from|
```

The frontend compares this with the market rate obtained via `POST /fx/currencies/convert` (amount=1, single date). The rate is cached in the `fxStoreRegistry` TimeSeriesStore — subsequent lookups for the same pair+date are instant.

This comparison is displayed in:

- The promote-suggest banner (BulkModal) — when two standalone TX are detected as a potential FX conversion
- The FX conversion form — as an info tooltip between the "From" and "To" panels

---

## 🔗 Related Documentation

- 📖 [Brokers (User Guide)](../../../user/brokers/index.md) — How to create and manage brokers
- 🤝 [Broker Sharing](../../../user/brokers/sharing.md) — RBAC sharing system
- 📚 [Transaction Types (Financial Theory)](../../../financial-theory/instruments/transaction-types/index.md) — Definitions of all transaction types
- 💱 [FX Architecture](../../backend/fx/architecture/index.md) — How FX conversion works
- 💱 [FX Configuration & Routing](../../backend/fx/configuration/index.md) — Provider fallback chain
