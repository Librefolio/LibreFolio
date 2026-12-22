# 🛠️ Core Infrastructure

The generic building blocks of the Store Client System, in `src/lib/stores/core/`. They hold no business data of their
own: other stores are built on them.

## 🗂️ Stores

| Module | Purpose |
|:-------|:--------|
| **`entityStore`** | `createEntityStore` makes a session cache for a user's list of entities, looked up by ID from many components; `brokerStore` and `assetStore` ([Reference State](reference-state.md)) are built on it. It loads the list once (concurrent callers share the request) and normalizes each entry. |
| **`TimeSeriesStore`** | A cache of data points keyed by ISO date, behind the price and rate registries: gap detection (`getMissingIntervals`, which skips the ranges marked with `markFetched`), partial merges (`merge`), a stale state (`markStale()`, `isStale`) and a `generation`. How the registries use them: [Registries & Caches](registries.md#how-it-works). |

**`entityStore` after a write**: `merge` upserts a partial payload, keeping the fields it does not carry — after a
create or edit, the fields the frontend just sent, since the backend answers with little more than the ID. `invalidate`
evicts entries and makes the next load fetch again; `markStale()` keeps the entries readable and makes only the next
load ask again.

**`TimeSeriesStore.generation`** is a number unique in the whole app (a module-level counter: never given twice, not
even to a store made anew). `invalidateAll()`, `invalidateRange()` and `markStale()` renew it; `merge()`,
`markFetched()` and the reads do not. Whatever is computed from a store's data keeps the generation it was computed over
and is dropped once it changes ([Signal result cache](registries.md#signal-result-cache)).

**A stale `TimeSeriesStore`** keeps its points readable and drops its fetched marks: until `invalidateAll()`,
`getMissingIntervals` returns every part of a range that no `markFetched` since the mark covers, and `isStale` stays
set ([Going stale, then reloading](registries.md#stale-reload)).
