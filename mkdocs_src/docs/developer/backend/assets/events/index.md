# 📅 Asset Events

Asset events represent significant occurrences that affect an asset's price or generate distributions. They live in
the **asset domain**, not the portfolio/transaction domain.

## 📋 Event Types {: #event-types }

| &nbsp; | Event Type                    | Effect on Price                    | Who Generates                                        | Description                                    |
|:------:|:------------------------------|:-----------------------------------|:-----------------------------------------------------|:-----------------------------------------------|
| 💰     | **DIVIDEND**                  | Price drops by event value (ex-date) | Provider (yfinance, justetf) or manual              | Cash distribution from equity/ETF              |
| 📈     | **INTEREST**                  | Price drops by event value         | Scheduled Investment (`generate_interest`) or manual | Interest payment from debt/loan. Resets accrued interest |
| 📊     | **PRICE_ADJUSTMENT**          | Algebraic change (+/−)             | Manual, or listed in a Scheduled Investment schedule | Non-cash value change (write-down, haircut)    |
| ✂️     | **SPLIT**                     | Changes quantity, not total value  | Provider (yfinance) or manual                        | Stock/unit split                               |
| 🏁     | **MATURITY_SETTLEMENT**       | Final capital return               | Scheduled Investment (`generate_interest`) or manual | Asset reaches maturity — no further calculations |

The type is always one of these five values (`AssetEventType`).

- `FAAssetEventPoint` (`schemas/assets/events.py`) is the event point of the API, of the provider output and of the
  Scheduled Investment `asset_events`.
- It trims and upper-cases the type (`normalize_type()`: `dividend` becomes `DIVIDEND`) and refuses anything else:
  `POST /api/v1/assets/events` answers 422.

??? info "Data from an earlier version"

    A database from an earlier version can hold a type stored as it came, such as `dividend` from a hand-written
    CSV. A type the enum does not know breaks every read of the asset's events (`LookupError`, a 500). The
    post-migration fix `event_types` repairs those rows once, at the first start after the upgrade (see
    [Post-migration fixes](../../../architecture/database/post_migration.md#post-migration-fixes)).

    It corrects in place a type that becomes valid once trimmed and upper-cased. It deletes an event whose type
    stays unknown, after unlinking its transactions (`asset_event_id` NULL).

## 🗃️ Database Model {: #database-model }

```mermaid
erDiagram
    ASSET ||--o{ ASSET_EVENT : "has events"
    ASSET_PROVIDER_ASSIGNMENT ||--o{ ASSET_EVENT : "generates"

    ASSET_EVENT {
        int id PK
        int asset_id FK "→ assets.id"
        date date "Event date"
        enum type "DIVIDEND, INTEREST, PRICE_ADJUSTMENT, SPLIT, MATURITY_SETTLEMENT"
        decimal value "Monetary value"
        string currency "ISO 4217"
        int provider_assignment_id FK "nullable — NULL = manual"
        text notes "nullable"
    }
```

- **No UniqueConstraint** on `(asset_id, date, type)`: auto-generated and manual events can coexist on the same date
  and type.
- Nothing forbids two rows of the **same** source on one key either. The [upsert](storage.md#dedup-strategy)
  collapses such legacy duplicates when a batch brings fewer events for that key.
- **Indexes**: `(asset_id, date)`, `(asset_id, type, date)`, `(provider_assignment_id)`.

## 🗺️ The pages

- 🔄 **[Storing events](storage.md)** — the in-place upsert, and the events a provider sync writes
- ✋ **[Manual events](manual.md)** — `POST /api/v1/assets/events`: modes, deletions, refusals
- 🧹 **[Currency change](currency_change.md)** — what a change of currency deletes, and what stays
- 🔁 **[Provider change and removal](provider_change.md)** — what changing or removing a provider deletes, its refusal and its dry run
- 🔧 **[Generated events](generated.md)** — what each provider generates, and how events move a Scheduled Investment's price

## 🔗 Related Documentation {: #related-documentation }

- 📊 [Assets & Pricing ER Diagram](../../../architecture/database/assets_pricing.md) — Database schema
- 💰 [Asset Architecture](../architecture/index.md) — Sync pipeline and price queries
- 📅 [Scheduled Investment Provider](../provider_scheduled_investment.md) — Interest schedule and auto-events
- 📐 [Day Count Conventions](../../../../financial-theory/fundamentals/day-count.md) — ACT/365, ACT/360, 30/360
