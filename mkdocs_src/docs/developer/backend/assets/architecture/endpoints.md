# 🌐 API Endpoints Summary

The asset, provider, price and event endpoints, under `/api/v1/assets`; the profile and enricher routes are not listed
here. The sections below the tables give the rules of the busier ones.

## 🗂️ Assets

| Endpoint | Description |
|---|---|
| `POST /api/v1/assets` | Bulk create assets |
| `PATCH /api/v1/assets` | Bulk update, **all or nothing**, answered 200 with `committed`, `issues`, `warnings` ([Asset Patch](asset-patch.md)). A currency change deletes, in the same transaction, the asset's prices and non-`SPLIT` events and unlinks their transactions; it is never refused |
| `POST /api/v1/assets/validate` | Dry run of the `PATCH`: same body and service, always rolled back, `committed` always `false`; saves nothing, drops no cache |
| `GET /api/v1/assets` | Bulk read by ids, with metadata |
| `GET /api/v1/assets/query` | Filtered list (search, type, currency, active); `active=true` lists every active asset |
| `DELETE /api/v1/assets` | Bulk delete, cascading to provider and prices |
| `POST /api/v1/assets/merge` | Merge assets into one (`merge_assets()` in `crud_merge.py`) |
| `GET /api/v1/assets/{asset_id}/market-data/summary` | Dry run of what a currency change deletes ([below](#market-data-summary)) |

## 🔌 Providers

| Endpoint | Description |
|---|---|
| `GET /api/v1/assets/provider` | List providers, with `params_schema` |
| `GET /api/v1/assets/provider/search` | Multi-provider parallel search ([Interactive Search Stack](provider-calls.md#interactive-search)) |
| `GET /api/v1/assets/provider/search/stream` | The same search as SSE |
| `POST /api/v1/assets/provider/probe` | Dry-run provider test; also the metadata request of the asset modal's «Ask Provider», reviewed before saving ([Provider Probe](provider-calls.md#provider-probe)) |
| `POST /api/v1/assets/provider` | Bulk assign providers ([below](#provider-assignment-and-removal)) |
| `DELETE /api/v1/assets/provider` | Bulk remove providers, `asset_ids` in the query ([below](#provider-assignment-and-removal)) |
| `POST /api/v1/assets/provider/impact` | Dry run of the two rows above ([below](#provider-change-dry-run)) |
| `GET /api/v1/assets/provider/assignments` | Read provider assignments |

## 💰 Prices and events

| Endpoint | Description |
|---|---|
| `POST /api/v1/assets/prices` | Bulk upsert prices ([below](#price-upsert)) |
| `DELETE /api/v1/assets/prices` | Bulk delete price ranges ([Writes](price-query.md#writes)) |
| `POST /api/v1/assets/prices/query` | Bulk price query, DB-only, backward-filled ([Price Query](price-query.md)) |
| `POST /api/v1/assets/prices/period-changes` | Fixed-period changes 1D … 5Y, optional `target_currency`, and the whole-range change with `range_start` ([Fixed-Period Changes](period-changes.md)) |
| `POST /api/v1/assets/prices/current` | Current quotes with DB fallback and today's OHLC write-back; optional `range_start` query parameter ([Current Quotes](current-quotes.md)) |
| `POST /api/v1/assets/prices/sync` | Bulk refresh from providers ([Sync Pipeline](sync.md)) |
| `POST /api/v1/assets/prices/stored-count` | The stored and manual rows of a range (`count_stored_prices()`) |
| `POST /api/v1/assets/prices/reward-values` | The value on receipt of a reward in kind: the asset's close of that day, per unit (`reward_values.py`) |
| `GET /api/v1/assets/prices/signals` | Signal catalogue: the visible plugins compatible with asset prices |
| `POST /api/v1/assets/events` | Bulk upsert manual events, all or nothing ([below](#event-upsert)) |
| `POST /api/v1/assets/events/query` | Bulk event query, each event with its `id` and `is_auto` flag |
| `GET /api/v1/assets/events` | Events by id |

!!! tip "Interactive search internals"

    The two `provider/search` endpoints are the entry of a three-layer stack (on-site search → `ddgs` web link-finder →
    `resolve_url`). See **[Asset Search & Link-Finder](../search_link_finder.md)** for the orchestration, the `hints`
    two-stage query and the identifier post-filter.

## 📋 Rules of the busier endpoints

### 🧾 Market-data summary {: #market-data-summary }

`GET /api/v1/assets/{asset_id}/market-data/summary` answers, without writing,
`{prices, events_manual, events_provider, splits_kept, linked_tx, oldest, newest, dry_run}`. The `events_*` count the
non-`SPLIT` events a currency change deletes; `splits_kept` the `SPLIT`s that stay.

### 🔁 Provider assignment and removal {: #provider-assignment-and-removal }

- **Assign** (`POST /provider`): new `provider_params` for a parametric provider (Scheduled Investment), or leaving one,
  deletes every price of the asset and the events that assignment generated, their transactions unlinked
  ([Parametric Provider Change](../events/provider_change.md#parametric-provider-change)).
- **Remove** (`DELETE /provider`): sets `asset_event_id` to `NULL` on the transactions linked to the events the
  assignment generated (the transactions stay), then deletes the assignment and those events. Prices and manual events
  stay ([Provider Removal](../events/provider_change.md#provider-removal)).
- **Refused, nothing written**: a 409 `PROVIDER_WIPE_SPLIT_ADJUSTMENTS_WITHOUT_COST` while a `SPLIT` among those events
  has linked incoming adjustments without a cost. `params` names the refused item (`asset_id`, `item_index`) and, in
  `splits`, only the transactions the caller can see.
- **Removal race**: a 409 `PROVIDER_REMOVAL_CONFLICT`, nothing removed and no SQL in the answer, when a link appears
  between the check and the delete.

### 🧪 Provider change dry run {: #provider-change-dry-run }

`POST /provider/impact` writes nothing. Its body is `{assignments: [item of POST /provider], removals: [asset_id]}`; it
answers one result per assignment, then per removal ([Provider Change Impact](../events/provider_change.md#provider-change-impact)):

- `reason`: `none`, `params_changed`, `provider_changed` or `provider_removed`;
- `prices_deleted`, `events_deleted`, and `transactions_unlinked` (the total, hidden ones included, never named);
- `blocking_splits`: not empty means the real call is refused.

Its numbers are what the operation then does.

### ✍️ Price upsert {: #price-upsert }

`POST /prices` reads each point as an `FAPriceWritePoint` ([Price Writes](price-writes.md)):

- `open`, `high`, `low`, `volume`: a number of 0 or more, `"clear"` to empty the stored value, `null` or no field to keep
  it; `close` a number above 0. Anything else is a 422 on its field ([merge](price-writes.md#price-write-merge)).
- The whole call is refused, before any write, for a manual price over 12 digits before the point, 12 decimal places or
  15 significant digits, or a volume over 24 digits (400); a date after tomorrow (422 `date_out_of_range`); a price in
  another currency than its asset's (422 `price_currency_mismatch`).
- A date left out of a written call is named, with its reason, in its asset's `results[].rejected`
  ([Dates left out](price-writes.md#rejected-price-dates)).

### 📅 Event upsert {: #event-upsert }

`POST /events` writes manual events all or nothing, once for the whole request:

- in the asset's currency only; a value over 12 digits before the decimal point, 6 decimal places or 15 significant
  digits is a 400 `EVENT_TOO_MANY_DIGITS`;
- `mode: "create"` refuses a date and type the asset already has (409 `EVENT_EXISTS`);
- `delete_ids` first deletes events of the asset, manual or from a provider, in the same transaction: 400
  `EVENT_NOT_DELETABLE` for an id that is not one of them, 409 `EVENT_IN_USE` for an event a transaction uses. Each
  result lists them in `deleted_ids`.
