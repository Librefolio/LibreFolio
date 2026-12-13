# 📦 Store Client System Overview

The frontend keeps shared state in Svelte stores and Svelte 5 runes modules (`.svelte.ts`). The generic and app-wide
stores live in `frontend/src/lib/stores/`; a store that serves one domain lives in its feature folder
(`txStore` in `lib/features/transactions/`, `riskStore` in `lib/features/risk/`).

## 🗂️ The Categories

| Category | What it holds |
|---|---|
| **[App & UI State](app-state.md)** | Authentication, settings, theme, navigation, toasts, instance configuration and notices, privacy masking, page busy |
| **[Reference State](reference-state.md)** | Dictionaries and CRUD entities synced with the backend: brokers, assets, currencies, countries, sectors |
| **[Domain & Feature State](domain-state.md)** | The portfolio report cache and its signal bus, the transaction ledger, risk, allocation, the FX graph |
| **[Transaction Staging](transaction-draft.md)** | The bulk workspace's staged operations before one validate-and-commit |
| **[Registries & Caches](registries.md)** | Stores that spawn one sub-store per entity: price series, FX rates, image previews, signal results |
| **[Core Infrastructure](core-infrastructure.md)** | Base classes the other stores build on: `EntityStore`, `EditBuffer`, `TimeSeriesStore` |

```mermaid
flowchart LR
    Core["Core Infrastructure"] -.->|extends| Ref["Reference State"]
    Ref -->|entities| Dom["Domain State"]
    Reg["Registries & Caches"] -->|series| Dom
    App["App & UI State"] -->|shell, settings| UI["Pages"]
    Dom -->|figures| UI
    Ref -->|dropdowns| UI
    Draft["Transaction Staging"] -->|commit| Dom
```

## 🔄 Rules

- **Local state** — inside a component, runes (`$state`, `$derived`).
- **Shared state** — exported stores: classic stores with `.subscribe`, or `.svelte.ts` runes modules.
- **Backend sync** — reference and domain stores wrap the API calls: they fetch on first use and send writes back.
- **No portfolio maths in the browser** — the backend computes the portfolio report; the Domain State keeps it as a
  session cache refreshed in background ([Domain & Feature State](domain-state.md)).
