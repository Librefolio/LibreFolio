# 💱 FX Rates & Routes

Currency exchange rates and routing configuration. The FX subsystem stores daily rates and manages multi-provider data supply chains.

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

Stores daily exchange rates (model `FxRate`). Each row represents the rate for a currency pair on a specific date.

- 🔤 **Alphabetical ordering**: A CHECK constraint (`ck_fx_rates_base_less_than_quote`) enforces `base < quote` (alphabetical) to prevent duplicate storage. For example, EUR/USD is always stored as `base=EUR, quote=USD` regardless of the query direction. The system automatically inverts the rate when needed.
- 🔒 **Uniqueness**: The constraint `uq_fx_rates_date_base_quote` on `(date, base, quote)` ensures no duplicate rates; the index `idx_fx_rates_base_quote_date` serves lookups by pair and date.
- 🏷️ **Provenance**: `source` (default `ECB`) records which provider supplied the rate, and `fetched_at` when it was fetched.

### 🔌 `fx_conversion_routes`

Configures how to obtain the rate for each currency pair (model `FxConversionRoute`). Supports fallback via priority ordering.

- 🔢 **`priority`**: Lower number = higher priority (1 = primary, 2 = fallback, ...). Priority orders whole routes: if the priority-1 route fails, the system tries priority-2. It is unique per `(base, quote, priority)`, and `base < quote` is enforced here too.
- 🔗 **`chain_steps`** (JSON text array): the steps of the route, each `{"from", "to", "provider"}`. A 1-step chain is a direct conversion; a multi-step chain goes through intermediate currencies. The provider (ECB, FED, BOE, SNB, `MANUAL`, ...) is set per step, so there is no route-level provider column.

The provider system uses the [Registry Pattern](../patterns/registry_pattern.md) for extensibility.

## 🔀 Data Supply Chains

For exotic currency pairs (e.g., RON/JPY), the system can construct multi-step conversion chains through intermediate currencies. For example:

```
RON → EUR (via ECB) → JPY (via ECB)
```

This is configured via [FX Configuration & Routing](../../backend/fx/configuration/index.md); the frontend discovers candidate routes with the [FX Chain Algorithm](../../frontend/fx-chain-algorithm.md), while the backend computes and inverts the chain rate (`compute_chain_rate` in `services/fx/conversion.py`).

## 🔗 Related Documentation

- ⚙️ [FX Architecture](../../backend/fx/architecture/index.md) — Multi-provider FX system design
- 🔀 [FX Configuration & Routing](../../backend/fx/configuration/index.md) — Chain routing algorithm
- 🔌 [FX Providers](../../backend/fx/providers/index.md) — ECB, FED, BOE, SNB technical details
- 📖 [FX Rates (User Guide)](../../../user/fx/index.md) — How to manage currency pairs
