# ✋ Manual Events

A manual event is one the user entered: `provider_assignment_id` is NULL, and no sync ever changes it. One request
writes, edits and deletes them. Part of [Asset Events](index.md).

## ✋ Manual Events (`provider_assignment_id IS NULL`) {: #manual-events-provider_assignment_id-is-null }

`POST /api/v1/assets/events` (`bulk_upsert_events()`) takes a list of `FAEventUpsert` items,
`{asset_id, mode, events, delete_ids}`. Their points are `FAEventUpsertPoint`: an `FAAssetEventPoint` with an
optional `id` (`schemas/assets/events.py`).

The request is **all or nothing**.

- Its items run in order in one transaction. `_write_manual_item()` checks an item, then writes and flushes it, so a
  later item sees what the earlier ones wrote. A single commit closes the request.
- Any refusal rolls the whole request back, the items before it included: nothing of it is stored.

Inside one item, `_write_manual_item()` runs its steps in this order:

```mermaid
flowchart TD
    A[Asset lookup] --> B[Delete delete_ids, flush]
    B --> C[Currency, digits, split ratio]
    C --> D[Split edits by id from new events]
    D --> E{mode create?}
    E -- yes --> F[Refuse keys already stored]
    E -- no --> G
    F --> G[Apply edits: editable, key conflicts, split retype]
    G --> H[Write new events in place]
```

### 🔀 The two modes

An item's `mode` is `"upsert"` by default; the data editor and its CSV import send none.

- **`upsert`, an event with `id`**, edits that manual row in place, every field included (`date`, `type`, value and
  currency, `notes`). The row keeps its id. The data editor sends the id of every saved row, so changing the Type of a
  saved event edits it instead of adding a second one.
- **`upsert`, events without `id`**, go through `_write_asset_events(provider_assignment_id=None)`. They are matched
  on `(date, type)` among the manual rows and updated in place: a manual event replaces the manual event of the same
  date and type, keeping its id.
- **`create`** only adds events, and none of them may carry an `id`. An event on a `(date, type)` the asset already
  has, manual **or** from a provider, is refused with `EVENT_EXISTS` (`_reject_existing_events()`). A new event never
  overwrites another one.

**The transaction form's + New event** (`EventCreateMiniModal`) sends `create`.

- On `EVENT_EXISTS` it shows `params.existing` (`EventExistsPanel`).
- **Use this** links the stored event and writes nothing.
- **Edit this**, for a manual event only, loads it into the form, which then saves it by `id` in an `upsert` item.

### 🗑️ `delete_ids`

`delete_ids` (`upsert` items only) lists events of the item's asset to delete, manual or from a provider. A
provider's event comes back at the provider's next sync.

- `_delete_item_events()` runs first in `_write_manual_item()`, right after the asset lookup and before every other
  check, and flushes. An edit of the item may then take the `(date, type)` of an event the item deletes.
- Every id must be an event of the item's asset (`EVENT_NOT_DELETABLE`), and none may be linked to a transaction
  (`EVENT_IN_USE`).
- An item may only delete, with no `events`.

The data editor saves its Events tab this way, in one request: the rows marked deleted in `delete_ids`, the edited and
new rows in `events`.

### 🔢 Values the upsert refuses

In both modes:

- An event in a currency other than the asset's is refused (`EVENT_CURRENCY_MISMATCH`).
- So is a value with more than 12 digits before the decimal point, 6 decimal places or 15 significant digits, or one
  that is not finite. It is never rounded (`EVENT_TOO_MANY_DIGITS`).
- So is a `SPLIT` whose ratio, its value, is not a number above 0 (`EVENT_INVALID_SPLIT_RATIO`), however it is
  written: added, matched on its date and type, or edited by `id`. That includes an edit that turns another type into
  a `SPLIT`.

A provider's event never meets these refusals: a sync drops what it cannot store
([What a sync drops](storage.md#what-a-sync-drops)).

??? info "A split with an invalid ratio already stored"

    A database from an earlier version can hold a `SPLIT` whose ratio is not above 0. Such a split counts as missing:
    only its ratio is dropped, and the linked `ADJUSTMENT` rows stay the split's rescale, with their cost kept.

    No trade price before the split is restated by that ratio, and the FIFO lots skip it. The Dashboard names the
    asset in an `INVALID_SPLIT_RATIO` warning (see
    [DataQualityBanner](../../../frontend/data-quality-banner/index.md)). The user fixes the ratio here.

### 📤 The answer

- **`event_ids`**: the id of the event each point of the item wrote, in request order. An edit keeps its id, an event
  matched on its date and type gets the id of the row it updated, and an added event the id of its new row.
- **`deleted_ids`**: the ids of `delete_ids`, all deleted, in request order.
- **`success_count`** also counts an item that only deletes.

## 🚫 Refusals

Every refusal below stops the whole request:

| Refused | Answer |
|---|---|
| A `type` that, trimmed and upper-cased, is not one of the five [event types](index.md#event-types) | HTTP 422, from `FAAssetEventPoint.normalize_type()` |
| The same `id` twice in one item | HTTP 422 *Duplicate event id in one upsert item*, from the `FAEventUpsert` validator |
| An `id` in a `create` item | HTTP 422 *A create item cannot name an event id*, from the `FAEventUpsert` validator |
| `delete_ids` in a `create` item | HTTP 422 *A create item cannot delete events*, from the `FAEventUpsert` validator |
| The same id twice in `delete_ids` | HTTP 422 *Duplicate id in delete_ids*, from the `FAEventUpsert` validator |
| An id both in `delete_ids` and on an event of the same item | HTTP 422 *An event cannot be deleted and edited in one item*, from the `FAEventUpsert` validator |
| An item with neither `events` nor `delete_ids` | HTTP 422 *An upsert item needs at least one event or one id to delete*, from the `FAEventUpsert` validator |
| An item whose asset does not exist | HTTP 400 `EVENT_ASSET_NOT_FOUND` |
| An id of `delete_ids` that is not an event of the item's asset: unknown, already gone, or another asset's | HTTP 400 `EVENT_NOT_DELETABLE`; `params.ids`: those ids |
| An id of `delete_ids` whose event a transaction is linked to | HTTP 409 `EVENT_IN_USE`; `params.events`: one `{id, date, type, linked_transactions}` per such event, ordered by date, type and id. Counts only, no transaction id: the transactions may belong to other users |
| An event in a currency other than the asset's | HTTP 400 `EVENT_CURRENCY_MISMATCH`; `params`: `expected` (the asset's currency) and `events`, one `{event_index, date, type, currency}` per such event of the item |
| An event whose value has more than 12 digits before the decimal point, more than 6 decimal places or more than 15 significant digits, trailing zeros not counted, or is not finite (`_reject_too_many_digits()`, the limits of `asset_events.value`) | HTTP 400 `EVENT_TOO_MANY_DIGITS`; `params`: `max_integer_digits` (12), `max_decimal_places` (6), `max_significant_digits` (15) and `events`, one `{event_index, date, type}` per such event of the item |
| A `SPLIT` whose ratio is not a number above 0 (`_reject_invalid_split_ratios()`; the rule is `is_valid_split_ratio()` of `financial_math/splits.py`, the portfolio engine's own) | HTTP 400 `EVENT_INVALID_SPLIT_RATIO`; `params.events`: one `{event_index, date, type, ratio}` per such split of the item, in request order, `type` always `SPLIT` and `ratio` the value sent, as a string. A value that is not finite or has too many digits is refused first, with `EVENT_TOO_MANY_DIGITS` |
| An `id` that is unknown, belongs to another asset, or names a provider event | HTTP 400 `EVENT_NOT_EDITABLE`; `params.ids`: those ids |
| An edit that changes its date or type (a *mover*) landing on a key another edit of the item ends on, or on a key held by a manual row the item does not edit | HTTP 400 `EVENT_KEY_CONFLICT`; `params`: the `date` and `type` of the key |
| An event without `id` on a key an edit of the item ends on | HTTP 400 `EVENT_KEY_CONFLICT`; `params`: `date` and `type` |
| An edit that changes the type of a `SPLIT` while a linked incoming `ADJUSTMENT` (quantity above 0) has no `cost_basis_override` (`_reject_split_retype_without_costs()`; `costless_incoming_split_adjustments()` of `financial_math/splits.py` finds those rows; [below](#changing-an-events-type)) | HTTP 409 `EVENT_SPLIT_ADJUSTMENTS_WITHOUT_COST`; `params`: the first such edit in request order, `event_id`, `date` (the stored event's), `transaction_ids` (sorted, only the transactions the caller can see: a `BrokerUserAccess` row for their broker) and `hidden_transactions_count` (the others). The message names no transaction, only their count |
| In a `create` item, an event on a `(date, type)` the asset already has, manual or from a provider | HTTP 409 `EVENT_EXISTS`; `params.existing`: the stored events on every such key of the item, ordered by date, type and id, each `{id, date, type, value: {code, amount}, notes, is_auto, linked_transactions}`, the last one the number of transactions linked to the event |

## 📨 The shape of a refusal

A 400 or a 409 answers `detail = {error_code, message, params}` (`_REFUSAL_STATUS` in
`api/v1/assets/events.py`).

- `message` is the English text, which starts with the code.
- `params` always holds `item_index` (the item's position in the request, from 0) and `asset_id`, plus the fields
  above.
- Any other `AssetSourceError` stays a 500 with a string `detail`.
- A 422 is FastAPI's validation error: nothing has run, and its `loc` points at the item, or at the event for a type.
- `_split_manual_events()` also raises `EVENT_KEY_CONFLICT`, with `params.ids`, for an id repeated in one item. Over
  HTTP the 422 comes first, so only a caller that skips the schema meets it.

**What is allowed.**

- Two edits swapping their keys, and edits that keep a shared key (legacy duplicates stay editable).
- An event without `id` on a key a mover vacates.
- An edit landing on the key of an event the item deletes: that deletion is flushed before the checks run.
- These checks only cover keys an edit ends on. In an `upsert` item, an event without `id` on the key of a manual row
  the item does not edit updates that row, and two events without `id` on one key are both stored.

## 🔀 Changing an event's type {: #changing-an-events-type }

A type change is allowed even when a transaction is linked to the event: the link stays, and the transaction is then
read according to the new type.

- `compute_wac_iterative()` (`portfolio/wac.py`) counts an `ADJUSTMENT` as split-linked only while its event is a
  `SPLIT`. The type is joined live, and the split-linked set is part of the WAC cache fingerprint.
- Once the event is retyped to `PRICE_ADJUSTMENT`, a +qty adjustment becomes an acquisition at its cost basis. A −qty
  one becomes a plain reduction that takes its share of the cost away.
- A +qty adjustment without a cost basis (the Auto mode stores none on a split-linked row) would become an
  acquisition of unknown cost (`MISSING_COST_BASIS`). That retype is refused, with
  `EVENT_SPLIT_ADJUSTMENTS_WITHOUT_COST`.
- An edit that keeps the type, or an outgoing row, is never refused.

!!! example "A reverse split relabelled"

    A 2:1 reverse split leaves a −qty `ADJUSTMENT` linked to it, on a holding that cost 1,500 in total. Retype the
    event to `PRICE_ADJUSTMENT`: the adjustment is now a plain reduction, and the total cost halves to 750.

Two tests in `test_scripts/test_api/test_lots_wac_history.py` pin both directions:

- `test_forward_split_whose_adjustment_has_no_cost_is_retyped_only_once_the_adjustment_has_one`: the forward case is
  refused, then accepted once the adjustment has a cost (40 a share: WAC 70);
- `test_reverse_split_relabelled_as_price_adjustment_becomes_a_reduction`: the reverse case.

## 🗑️ Deleting manual events

Manual events are **never deleted** by the sync process. They survive provider re-syncs, provider changes, and bulk
refreshes.

Only two things remove them:

- **An explicit user deletion**, through `delete_ids` of `POST /api/v1/assets/events`, the data editor's save. It is
  all or nothing, so an event a transaction uses stops the whole request (`EVENT_IN_USE`).
- **The market-data wipe of a currency change**, which deletes every event of the asset except the `SPLIT`s, manual
  ones included ([Market-Data Wipe](currency_change.md#market-data-wipe)).

The request is scoped to one asset: an id of another asset in `delete_ids` is `EVENT_NOT_DELETABLE`. There is no
`DELETE /api/v1/assets/events` route.
