# 🛠️ Core Infrastructure

The generic building blocks of the Store Client System, in `src/lib/stores/core/`. They hold no business data of their
own: other stores are built on them.

## 🗂️ Stores

| Module | Purpose |
|:-------|:--------|
| **`entityStore`** | `createEntityStore` makes a session cache for a user's list of entities, looked up by ID from many components; `brokerStore` and `assetStore` ([Reference State](reference-state.md)) are built on it. It loads the list once (concurrent callers share the request) and normalizes each entry. |
| **`TimeSeriesStore`** | A cache of data points keyed by ISO date, behind the price and rate registries: gap detection (`getMissingIntervals`, which skips the ranges marked with `markFetched`), partial merges (`merge`), a stale state (`markStale()`, `isStale`) and a `generation`. How the registries use them: [Registries & Caches](registries.md#how-it-works). |
| **`EditBuffer`** | A buffer of pending time-series edits made by chart click, CSV textarea or form. No component uses it yet: see [below](#editbuffer). |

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

## 📐 Architecture & Flow (EditBuffer Pattern) {: #editbuffer }

`EditBuffer<T>` holds the unsaved edits of a time series, for any point type with an ISO `date` (`TimeSeriesPoint`),
whichever way each edit was made: a chart click, a line of a CSV textarea, or a form (`EditSource`: `'click'`,
`'csv'`, `'form'`). It keeps them in memory only, with no network code and no UI.

!!! note "Not used by the app yet"

    In `frontend/src`, only its unit test imports `EditBuffer`: `src/lib/stores/__tests__/EditBuffer.test.ts`, run by
    `./dev.py test front-fx fx-unit`. The FX and asset data editors, `FxDataEditorSection` and
    `AssetDataEditorSection`, are built on `DataEditor` (`src/lib/components/ui/data-editor/`), a table editor that
    tracks each row's status itself (original, edited, deleted, appended) and imports CSV through `DataImportModal`.

Each pending edit is a `PendingEdit<T>`: a unique `id`, the `point` (new or modified), its `csvLineNumber` (1-based,
header excluded), its `source`, and `isNew` (a point absent from the original data).

```mermaid
---
config:
  layout: elk
---
graph TD
    Click["add(point, 'click')"]
    Form["add(point, 'form')"]
    CSV["replaceFromCsv(points)"]
    Change["update(id, point) · remove(id) · clear()"]

    Buffer["🛡️ EditBuffer: pending edits by ID, plus a date index"]

    Listeners["onChange listeners: getAll(), sorted by CSV line"]
    Lookups["getById(id) · getByDate(date) · getCsvLineForDate(date)"]
    Points["getAllPoints(): the points, sorted by date"]

    Click --> Buffer
    Form --> Buffer
    CSV --> Buffer
    Change --> Buffer
    Buffer -->|"after every change"| Listeners
    Buffer --> Lookups
    Buffer --> Points
```

### 🧠 How it Works

1. **Adding**: `add(point, source, isNew = true)` records an edit and returns it. An edit already pending for the same
   date is replaced; the new one gets a new `id` but keeps that edit's CSV line number.
2. **Changing**: `update(id, point)` replaces an edit's point, moving it in the date index if the date changed;
   `remove(id)` drops an edit. Both return `false` for an unknown `id`. `clear()` empties the buffer and restarts the
   line numbering, for a Cancel action.
3. **CSV synchronization**: `replaceFromCsv(points)` takes the points already parsed from the textarea, in order — the
   buffer does not parse CSV. It drops every `'csv'` edit, then numbers the points 1, 2, 3…: a point on the date of a
   pending click or form edit updates that edit, which keeps its source; any other point becomes a new `'csv'` edit.
4. **Reading**: `size` and `hasChanges`; `getById(id)`, `getByDate(date)` and `getCsvLineForDate(date)`; `getAll()`,
   the edits by CSV line number; `getAllPoints()`, their points by date.
5. **Notifying**: `onChange(callback)` registers a listener and returns its remover. Every change — `add`, a successful
   `update` or `remove`, `replaceFromCsv`, `clear` — calls each listener with `getAll()`.
6. **Saving is left to the caller**: a caller would read `getAllPoints()`, send them in one bulk request, then `clear()`
   the buffer.
