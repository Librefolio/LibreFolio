# 🔀 FX Configuration & Routing

Each currency pair says which providers fetch its rates, in which order, and through which intermediate currencies.
These **routes** live in `fx_conversion_routes`; a sync (`POST /api/v1/fx/currencies/sync`, the scheduler) reads them
to decide where each rate comes from.

## 🔢 Priority and fallback {: #priority-system }

A pair can have several routes, ranked by **priority** (1 = primary).

1. **Primary route.** The sync first tries the route with `priority=1`.
2. **Fallback.** If it fails (API error, timeout, provider down, provider [paused](paused-providers.md) after «too
   many requests»), the sync tries `priority=2`, and so on.
3. **Failure.** If every route fails, the sync reports an error for that pair.

```mermaid
flowchart LR
    P1["priority 1"] -- "fails" --> P2["priority 2"]
    P2 -- "fails" --> PN["…"]
    PN -- "all failed" --> F["pair: failed"]
    P1 -- "ok" --> S[("fx_rates")]
    P2 -- "ok" --> S
```

What counts as a failure, and what does not (an empty answer), is in [Auto-sync](auto-sync.md#empty-is-not-a-failure).

## 🔗 Direct vs. chain routes {: #direct-vs-chain-routes }

Each route is a **chain of steps** (`chain_steps`, a JSON array):

- **Direct (1 step)**: one provider converts the pair directly. `EUR → USD` via ECB:
  `[{"from": "EUR", "to": "USD", "provider": "ECB"}]`.
- **Multi-step (chain)**: several steps compose a derived rate. `RON → USD` via ECB twice:
  `[{"from": "RON", "to": "EUR", "provider": "ECB"}, {"from": "EUR", "to": "USD", "provider": "ECB"}]`.

A chain's steps need not use distinct providers: "multi-step" means more than one step, not more than one provider.
The sync multiplies the leg rates into the derived rate and stores it in `fx_rates` under the pair itself, with
`source = "CHAIN:ECB+ECB"`. Conversions never triangulate: they read that stored rate.

## 📋 Example configuration

| Base    | Quote   | Priority | Chain Steps                    | Description               |
|:--------|:--------|:---------|:-------------------------------|:--------------------------|
| **EUR** | **USD** | 1        | `EUR →[ECB]→ USD`              | Direct via ECB (primary)  |
| **EUR** | **USD** | 2        | `EUR →[FED]→ USD`              | Direct via FED (fallback) |
| **RON** | **USD** | 1        | `RON →[ECB]→ EUR →[ECB]→ USD`  | 2-step chain via ECB      |
| **GBP** | **USD** | 1        | `GBP →[BOE]→ USD`              | Direct via BOE            |

- **EUR/USD** prefers ECB; if ECB is down, it falls back to FED.
- **RON/USD** has no provider that quotes it directly, so it uses a 2-step chain through EUR.
- **GBP/USD** uses BOE directly.

## 📚 Sub-pages

- 🗃️ **[Database schema](schema.md)** — the `FxConversionRoute` model, the `chain_steps` format and its validation.
- 🌐 **[Route endpoints](routes-api.md)** — list, create or replace, and delete routes.
- 🔄 **[Auto-sync](auto-sync.md)** — how a sync walks the routes, chain dates, writes, counters and statuses.
- 🧮 **[What the column keeps](storable-rates.md)** — the limits of a stored rate, and how the manual-rate endpoint
  refuses an item.
- ⏸️ **[Paused providers](paused-providers.md)** — a provider that refused for too many requests, and the instance
  call limit.

## 🔗 Related

- 💱 **[FX Architecture](../architecture/index.md)** — storage, conversion and the sync's callers
