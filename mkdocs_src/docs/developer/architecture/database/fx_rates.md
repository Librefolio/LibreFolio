# 💱 FX Rates & Routes

Currency exchange rates and their routing. The FX subsystem stores daily rates and configures where each pair's rate
comes from, with fallbacks.

## 📐 ER Diagram

```mermaid
erDiagram
    FX_RATES
    FX_CONVERSION_ROUTES

    FX_RATES {
        int id
        date date
        string base
        string quote
        decimal rate
        string source
        datetime fetched_at
    }

    FX_CONVERSION_ROUTES {
        int id
        string base
        string quote
        int priority
        text chain_steps
        datetime created_at
        datetime updated_at
    }
```

## 📋 Tables

### 💱 `fx_rates`

Daily exchange rates (model `FxRate`): one row per currency pair and date, meaning 1 `base` = `rate` × `quote`.

- 🔤 **Alphabetical ordering.** The `CHECK` `ck_fx_rates_base_less_than_quote` enforces `base < quote`, so a pair is
  stored once. EUR/USD is always `base=EUR, quote=USD`, whatever the query direction; the services invert the rate
  when needed.
- 🔒 **Uniqueness.** `uq_fx_rates_date_base_quote` on `(date, base, quote)` keeps one rate per pair and day; the index
  `idx_fx_rates_base_quote_date` serves lookups by pair and date.
- 🔢 **Precision.** `rate` is `RealDecimal(24, 10)`: 15 significant digits, every decimal place within them, and 14
  digits before the point, never 0 ([Exchange rates](column_types.md#exchange-rates)).
- 🏷️ **Provenance.** `source` (default `ECB`) records which provider supplied the rate, and `fetched_at` when.

!!! example "One stored row, both directions"

    The row `base=EUR, quote=USD, rate=1.25` answers a EUR → USD conversion with 1.25, and a USD → EUR conversion
    with 1 / 1.25 = 0.8.

### 🔌 `fx_conversion_routes`

How to obtain the rate of each currency pair (model `FxConversionRoute`), with fallbacks. `id` has `AUTOINCREMENT`,
since it leaves the backend.

- 🔢 **`priority`**: a lower number wins (1 = primary, 2 = fallback, …). It orders whole routes: if the priority-1
  route fails, the system tries priority 2. Unique per `(base, quote, priority)`
  (`uq_route_base_quote_priority`), and `base < quote` is enforced here too (`ck_route_base_less_than_quote`).
- 🔗 **`chain_steps`** (JSON text array): the steps of the route, each `{"from", "to", "provider"}`. A 1-step chain is
  a direct conversion; a multi-step chain goes through intermediate currencies. The provider (ECB, FED, BOE, SNB,
  `MANUAL`, …) is set per step, so there is no route-level provider column.

The provider system uses the [Registry Pattern](../patterns/registry_pattern.md) for extensibility.

## 🔀 Data Supply Chains

For an exotic pair (for example RON/JPY), a route can go through intermediate currencies:

```text
RON → EUR (via ECB) → JPY (via ECB)
```

- **Configuration**: [FX Configuration & Routing](../../backend/fx/configuration/index.md).
- **Discovery**: the frontend finds candidate routes with the [FX Chain Algorithm](../../frontend/fx-chain-algorithm.md).
- **Computation**: the backend computes and inverts the chain rate (`compute_chain_rate` in `services/fx/conversion.py`).

## 🔗 Related Documentation

- ⚙️ [FX Architecture](../../backend/fx/architecture/index.md) — multi-provider FX system design
- 🔀 [FX Configuration & Routing](../../backend/fx/configuration/index.md) — the chain routing algorithm
- 🔌 [FX Providers](../../backend/fx/providers/index.md) — ECB, FED, BOE, SNB technical details
- 📖 [FX Rates (User Guide)](../../../user/fx/index.md) — how to manage currency pairs
