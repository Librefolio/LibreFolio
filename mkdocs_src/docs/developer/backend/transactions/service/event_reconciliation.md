# 🔁 Event Reconciliation {: #event-reconciliation }

A transaction of type `DIVIDEND`, `INTEREST` or `ADJUSTMENT` can point at an asset event (`asset_event_id`). It can
lose the pointer or never have had one, for example:

- a [currency change](../../assets/events/currency_change.md#market-data-wipe) deleted the events that are not `SPLIT`s;
- the dividend was booked before the event was synced.

`GET /api/v1/transactions/event-reconciliation` lists those transactions with the event each could take, so the user
can link them again. It is the read half of the flow: **it writes nothing and never links by itself**.

```mermaid
sequenceDiagram
    actor U as User
    participant P as Transactions page (EventReconciliationModal)
    participant API as Backend

    U->>P: Relink events
    P->>API: GET /transactions/event-reconciliation
    API-->>P: rows: unique / none / several
    U->>P: Link (one row) or Link every row with one event
    P->>API: POST /transactions/commit  updates: [{id, asset_event_id}]
    API-->>P: committed, or issues and nothing linked
    P-->>U: linked rows leave the list; the page reloads
```

---

## 📋 Rows

`TransactionEventSuggestionsMixin.event_reconciliation()` (`services/transactions/event_suggestions.py`) lists the
caller's transactions that have:

- an `asset_id` and no `asset_event_id`;
- an event-compatible type (`event_compatible_types()` of `schemas/transactions/type_metadata.py`);
- a broker where the caller holds a `BrokerUserAccess` row of role `EDITOR` or `OWNER`: the ones they could link on,
  so a viewer's brokers never appear.

Optional query parameters `broker_id` and `asset_id` (both above 0) narrow the list. Order: date descending, then id
descending.

---

## 🎯 Candidates

The candidates come from `suggest_events_bulk()`, which matches the same asset, the **same date**, and the event type
that corresponds to the transaction type. There is no window of dates. The pairing is one table, `EVENT_TYPE_METADATA`
(`schemas/transactions/type_metadata.py`), read the other way by `event_type_codes_for_tx()`; the interface reads the same
table from `GET /transactions/types` (`compatible_tx_types`) for the event types the «new event» window offers:

| Transaction type | Event types it can take |
|------------------|-------------------------|
| `DIVIDEND` | `DIVIDEND` |
| `INTEREST` | `INTEREST`, `MATURITY_SETTLEMENT` |
| `ADJUSTMENT` | `SPLIT`, `PRICE_ADJUSTMENT` |

The mixin asks once per distinct `(asset, date, type)`, so a day with several dividends of one asset costs one query.

The answer is a list of `TXEventReconciliationItem` (`schemas/transactions/event_suggest.py`): `transaction_id`,
`broker_id`, `asset_id`, `date`, `type`, `amount`, `currency`, `quantity`, `status` and `candidates`. The candidates
are the same `TXEventSuggestCandidate` the suggest endpoint returns: `id`, `asset_id`, `date`, `type`, `value`,
`currency`, `is_auto`.

| `status` | Candidates | What the interface does |
|----------|------------|-------------------------|
| `unique` | exactly one | Proposes it: **Link** on the row, and the row counts for **Link every row with one event** |
| `none` | zero | Says no event exists that day |
| `several` | two or more, all listed | Proposes nothing, never guesses: the user picks the event in the transaction form |

The same-day match is deliberate: a dividend credited a few days after the event is not matched, and the user links it
by hand. Nothing is linked automatically.

---

## 🖥️ Frontend

The **Relink events** button (`data-testid="tx-reconcile-events-button"`) of the Transactions page opens
`EventReconciliationModal.svelte` (`frontend/src/lib/features/transactions/`). The module `eventReconciliation.ts`:

- reads the list (`loadEventReconciliation()`);
- selects the rows that are safe to link (`uniqueRows()`: `status` `unique` **and** exactly one candidate, a double
  check of the server);
- links them with `linkReconciliation()`, which sends **one** `POST /transactions/commit` with
  `updates: [{id, asset_event_id}]` (`commitTransactions()` of `txCommitApi.ts`).

The commit is atomic like every batch: any issue and nothing is linked, and the rows are not retried with fewer. With
nothing to link there is no request. On success the page reloads its transactions softly (`onlinked`).

The window draws one `DataTable` per status (`unique`, `none`, `several`; an empty group is not drawn) inside one
`SelectionPanel` (`lib/components/table/`), so the two tables with checkboxes share one selection bar and one dock.
Each row's action sits in a column pinned on the right and in the row menu.

A `several` row is never guessed: «Choose event» opens `EventReconciliationChooseModal.svelte` on the row's
`candidates`, and `linkChosenEvent()` links the one picked through the same single commit. An id that is not among the
candidates sends nothing. Event values go through `eventValueHtml()` (`formatCurrencyAmountHtml`, `public`; a `SPLIT`
is a bare ratio).

---

## 🧪 Tests

- Backend: `backend/test_scripts/test_api/test_event_reconciliation_api.py`, run with
  `./dev.py test api event-reconciliation`.
- Frontend: `eventReconciliation.test.ts` and `EventReconciliationModal.test.ts`
  (`frontend/src/lib/features/transactions/`), and `e2e/transactions/tx-event-reconciliation.spec.ts`.
