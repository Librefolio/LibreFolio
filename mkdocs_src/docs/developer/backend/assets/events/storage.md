# 🔄 Storing Events

One function writes every event, manual or from a provider, in place. This page covers that write, and what a
provider sync stores, keeps and drops. Part of [Asset Events](index.md).

## 🔄 Dedup Strategy {: #dedup-strategy }

`_write_asset_events()` (`assets/event_store.py`) writes both kinds of events **in place**, one source per call.

- A sync passes the assignment's id through `_upsert_asset_events()`, which returns their count.
- The manual upsert passes `None` and gets back the id of the row each event wrote.
- It groups the incoming events by `(date, type)` and matches each key against the stored rows of the **same** source
  only: same `asset_id` and `provider_assignment_id`, `IS NULL` for manual events.

```python
# Simplified logic of _write_asset_events() and _write_event_group(), for each (date, type) key
stored = rows on the key with this asset_id and provider_assignment_id, ORDER BY id
for row, evt in zip(stored, incoming):  # paired lowest id first: updated, id kept
    row.value, row.currency = evt.value.amount, evt.value.code or default_currency
    row.notes, row.updated_at = evt.notes, now
session.add_all(incoming[len(stored):])  # extra incoming events are inserted
surplus = stored[len(incoming):]  # legacy same-key duplicates of this source
# UPDATE transactions SET asset_event_id = stored[0].id WHERE asset_event_id IN surplus
# DELETE FROM asset_events WHERE id IN surplus
```

**What a key ends with.**

- As many rows as the batch brings, the lowest ids kept. The transactions of a collapsed duplicate move to the row
  that stays.
- Rows of another source on that key are never touched, and a stored key the batch does not mention is kept.

**Why in place.** `transactions.asset_event_id` is `ON DELETE RESTRICT`: deleting a row a transaction realises
fails. A row updated in place keeps its id, so the transactions linked to it stay linked.

**Slices and commits.** Keys are written in slices of `PRICE_UPSERT_CHUNK_SIZE` (1,000), each one flushed.

- A sync commits every slice (`commit=True`, the default of `_upsert_asset_events()`).
- The manual upsert (`commit=False`) leaves the commit to `bulk_upsert_events()`, which commits once for the whole
  request.

## 🤖 Auto-Generated Events (`provider_assignment_id IS NOT NULL`) {: #auto-generated-events-provider_assignment_id-is-not-null }

A sync passes the assignment's id. This ensures:

- An event the provider returns again updates the stored one of the same date and type, which keeps its id: a
  transaction linked to it stays linked.
- Events from **different** providers for the same asset are independent, and manual events are never touched.
- A stored event the provider stops returning is kept: the upsert only touches the date and type pairs of its batch.

**When the provider changes or goes.** New parameters of a parametric provider (Scheduled Investment), leaving it,
or removing any provider (**No Provider**) deletes that assignment's events, after unlinking their transactions;
manual events stay. A `SPLIT` with linked incoming adjustments without a cost blocks it with a 409
([Changing or removing a provider](provider_change.md)).

**In the data editor** these events are read-only: the events of `POST /assets/prices/query` carry `is_auto`
(`provider_assignment_id IS NOT NULL`). An edit would be overwritten by the next sync.

- The editor can still delete one, through `delete_ids` like a manual event ([Manual events](manual.md)).
- The deletion lasts only until the provider returns the event again.

## 🧽 What a sync drops

A provider's event never meets the refusals of the manual upsert. `_upsert_asset_events()`, which a sync calls, drops
the events it cannot store and writes the others (`_storable_events()`):

1. **Events the schema refuses.** It parses each raw event on its own. One the event schema refuses — a value that
   is no number, or whose exponent is past ±100 (`check_decimal_exponent()`) — is dropped. Parsed in one go, one such
   event would make the sync lose every event it fetched.
2. **Values the column cannot hold.** It drops every event whose value `asset_events.value` cannot hold: not finite,
   past 12 digits before the decimal point, or closer to zero than `1E-100` (`storable_value()`). A value past a
   double's range would be stored as a REAL inf and break every response of the asset's events, for every user.
3. **Truncation.** It writes each of the others as the column keeps it: truncated (ROUND_DOWN) to 15 significant
   digits, every decimal place within them, like a provider's price. A value is changed only when that truncation
   changes it, so a value that fits keeps its form.
4. **Invalid split ratios.** Among those, it drops every `SPLIT` whose ratio, as truncated, is not above 0
   (`is_valid_split_ratio()`).

!!! example "Why truncate before writing"

    A provider sends a dividend of `12.3456789012345678`, 18 significant digits. The column keeps 15, so the event
    is written as `12.3456789012345`, and that is what every read returns. Written whole, it would read back rounded
    half-even, as `12.3456789012346`.

**How a drop is reported.** Only in the log, as a warning: the sync result does not report it, and its
`events_fetched` still counts it.

- A call logs at most one warning per reason: *Events skipped: no event value can keep them* for the values, and
  *Splits skipped: a split's ratio must be a number above 0* for the splits.
- Each carries `asset_id`, `count` and the first five dropped (`events`).
- An event the schema refused is listed by its date and type only, as *(refused by the schema)*, never with its
  value, which can be of any length.
