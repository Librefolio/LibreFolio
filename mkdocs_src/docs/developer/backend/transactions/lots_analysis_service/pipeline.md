# ⚙️ Processing Pipeline

The service entry:

```python
async def get_lots_analysis_methods(
    self,
    *,
    user_id: int,
    asset_id: int,
    broker_ids: list[int] | None,
    date_from: date_type | None,
    date_to: date_type | None,
    target_currency: str | None,
    selected_lot_ids: list[int] | None,
    requested_analyses: list[str | LotAnalysisType],
    matching_methods: Sequence[LotMatchingMethod] = (LotMatchingMethod.FIFO,),
    reward_allocation: RewardAllocation = RewardAllocation.OWN_LOT,
    apply_ownership_share: bool = False,
) -> LotsAnalysisMethodsResponse:
```

It is the case of one asset of `get_assets_lots_analysis_methods()`, which takes `asset_ids` and answers a dictionary by
asset, in the order asked. The AI Export's lot tables ask every asset at once. The panel's endpoint calls
`get_lots_analysis_json()`, the same answer already written (see [Where it runs](#where-it-runs)). It works in three steps:

- `read_lots_rows()` reads the rows of every asset: `LotsRows`;
- `_build_inputs()` makes of them, for one asset, what no matching method changes: `LotsAnalysisInputs`;
- `_answer()` has `LotsCalculation` replay the asset's lots once per method and build the answer.

---

## 🗃️ Read: `read_lots_rows()` {: #read-rows }

One read per kind of row, whatever the number of assets: the assets, the brokers in scope, the movements, the split
links, the short-selling flags, the prices (`_load_prices()`), the transfer partners, the late legs, the income, the
costs, the linked parents, the shares with `apply_ownership_share` (see [At the owner's share](#owner-share)). The report
currency (the user's base by default) and `actual_to` (see [Estimated-at-Cost Fallback](estimated-at-cost.md)) are set
here too. A long list of ids or price windows is split into a few statements. Only the rates stay a read of each asset
that converts something.

- **An asset sees its own rows only.** `_build_inputs()` takes from the common rows those of its asset, so asked together
  or alone an asset answers the same.
- **Nothing outlives the call.** The next request reads the user's brokers again, so a right taken away counts at once.
- **Three empty cases stay apart.** A missing asset raises `ValueError` when its turn comes; no visible broker and no
  movement each answer with the empty response.

---

## 📥 Build: `_build_inputs()` {: #load-inputs }

1. **Rows.** The asset's own among those read: its transactions in the scope up to `actual_to`, its split ratios, its
   prices from the first transaction's date and the last close before it. No broker or no transaction answers at once
   with the empty response, one empty block per method.
2. **Price series.** One series, `build_asset_price_series()`, from the price rows and the loaded transactions (see
   [Unified Price Resolver](prices.md)). It comes before the engine, which reads it for reference prices.
3. **Edges.** The transfer legs that cross the scope's edge (`read_transfers_at_scope_boundary()`); every later step
   reads the list it returns. Then the partners of legs still in transit after `actual_to` (see
   [Transfers](transfers.md)).
4. **Income and costs.** The asset's income and FEE / TAX rows. In `OWN_LOT`, the scope's `REWARD` rows join the income as
   income in kind. `reference_price_lookup()` is built over the series (see [Reference Price](prices.md#reference-price)).
5. **Economic inputs**, when an analysis reads income, fees or taxes (`LOT_SUMMARY`, `VALUE_HISTORY`,
   `RETURN_HISTORY`, `INCOME_EVENTS`). The rates of the income, the costs and the `BUY` / `SELL` amounts that weight
   the FEE / TAX split are loaded once. Then `build_income_economic_events()`, `build_cost_economic_events()` (with
   the linked parents) and `build_engine_transactions()`.
6. **Average-cost lines**, when a WAC analysis is requested: one `compute_average_costs()` call (see
   [WAC Lines](histories.md#wac-lines)).

**Broker scope.** Every broker the user can access, in any role, intersected with `broker_ids` when that list is not
empty. By default no owner share applies: quantities, values and P&L are each broker's full figures, unlike the
portfolio summary. The lot modal says so next to its quantities (`brokers.lots.modal.absoluteQuantityTooltip`).

**Unusable split ratio.** A split whose ratio fails `is_valid_split_ratio()` stays in the ratio map: its row is still
split-linked, and the WAC lines still treat it as a split. The engine skips it: no lot is rescaled, `lot_events` has no
`SPLIT` row for it, and the analysis reports no issue.

---

## 🔁 Derive: `LotsCalculation` {: #derive }

Two pure steps: `replays()` (1–3) and `derive()` (from 4). `LotsAnalysisService` inherits both and never runs them on
itself: `_answer()` makes a `LotsCalculation`, which has no session. The one read between them, and the one after, are the
service's.

1. **Days valued at cost.** `at_cost_until = last_day_without_observation(price_series, calendar)`, before any replay
   (see [Estimated-at-Cost Fallback](estimated-at-cost.md)).
2. **Replays.** `_replay()` per method: `run_fifo_lot_engine(...)`, the owner's share, the selected lots, the withheld
   economics and the economic outputs (`extract_income_outputs()`, `extract_cost_outputs()`).
   The allocation itself happens inside the engine.
3. **One rate load.** Each replay registers its needs (`_collect_fx_needs()`: `collect_fx_needs()`), then the service
   reads them all with **one** `FxRateResolver.load()`.
4. **Candidate days.** The event dates of every replay, unioned, and `price_candidate_days()` (see
   [Change Days](change-days.md)).
5. **Valuation maps.** The marks of the candidate days converted into `market_prices` and `estimated_market_prices`,
   once, on the base resolver. A `LOT_SUMMARY` without a daily history reads the last day only.
6. **Change days.** `lot_change_days()`: the days a daily series can change on.
7. **Common parts.** The market price and WAC histories through `history_steps()`, and `stale_fx_pairs`.
8. **Blocks.** `_method_analysis()` builds each method's sections through its read-only copy of the resolver, the value
   and return histories lot by lot. Then the service's `_report_gaps()` adds the WAC lines' gaps and every conversion the copy could not make to its `data_quality`. The
   configured FX pairs it classifies them with are read at most once per request (`_ConfiguredFxPairs`).

---

## 🧵 Where it runs {: #where-it-runs }

A monthly plan of eight years is 99 lots, two hundred thousand history rows and seconds of calculation. Python answers
every request on one thread, the event loop, so the long parts leave it:

```mermaid
flowchart LR
  subgraph loop[Event loop: the session]
    A[read_lots_rows<br/>_build_inputs] ~~~ C[FxRateResolver.load] ~~~ E[_report_gaps]
  end
  subgraph thread[Worker thread: no session]
    B[replays] ~~~ D[derive] ~~~ F[JSON]
  end
  A --> B --> C --> D --> E --> F
```

- **Nothing in the thread may read the database.** The rows arrive loaded; a new read belongs to `_build_inputs()` or
  between the two steps.
- **One answer at a time.** From `derive()` to the JSON a request holds `_calculation_turn()`: two calculations together
  end no earlier, and the other pages would wait for both.
- **Short turns.** During the calculation Python's threads change every half millisecond instead of five
  (`_SHORT_TURNS_S`): a page takes tens of turns, and at five it waited a quarter of a second.
- **The JSON is written lot by lot.** `_WrittenHistories` writes a lot's rows and drops them before the next lot's are
  made. All of them alive together take half a gigabyte, and Python's garbage collection stops every thread while it goes
  through them. The bytes are those FastAPI writes for the same response model.
- **A closed Lots page cancels nothing**: the calculation goes to its end and keeps its turn. A request is cancelled when
  the server stops, or when it belongs to an [AI Export](../../../architecture/patterns/ai_export_snapshot.md) whose page
  closed or whose 90 s are over. It then leaves at once and gives up its turn. Its thread ends the asset it is on, so for
  that long two calculations may run together.
- `get_lots_analysis_methods()`, the AI Export's call, runs the same way and returns the model.

Tests: `test_financial/test_lots_off_the_loop.py`. A step under test waits for something only the event loop can do, so no
clock decides.

---

## 🔀 Two Methods, One Load {: #two-methods }

One request, and the backend never runs the same query twice for the second method.

```mermaid
flowchart LR
  L[_build_inputs<br/>once] --> R1[_replay FIFO]
  L --> R2[_replay LIFO]
  R1 & R2 --> N[needs of both<br/>on one resolver]
  N --> O[one load]
  O --> C[common parts<br/>market price maps,<br/>change days, WAC]
  C --> M1[FIFO block<br/>its read-only copy]
  C --> M2[LIFO block<br/>its read-only copy]
```

- **What is common.** The `_REPLAY_FREE_ANALYSES` (market price line, average-cost lines) come once; everything that
  reads `engine_result` goes in the method's block.
- **One grid of days.** It is drawn once, on the event dates of every replay together (`_event_dates()`). The two sets
  are the same: every date a replay derives is the date of a row the analysis reads anyway (pinned by
  `test_the_event_dates_are_the_same_in_both_methods`).
- **Price maps follow what the replays show.** A `FAILED` replay shows only the replay-free analyses, so it asks and
  reports nothing for the others.
- **One load of rates** on the union of what the methods ask. `need_days()` skips a window already asked whole: the
  market series asks the same window in every method.
- **FAILED is the same in both methods.** The four codes that fail a replay read a broker's quantity, which no
  matching method changes; the status still stays per method.

**Gaps per method.** After the load each method converts through `fx_resolver.read_only_copy()`:

- the copy reads the rates loaded and the windows asked, shared and read-only;
- it starts with a copy of the gaps recorded so far (the load step's and the price maps') and keeps its own;
- `need`, `need_days` and `load` raise on a copy, and a copy is refused while a rate asked is not loaded yet.

So a rate only one method asks degrades that method alone. With stored rates this shows only before a pair's first row
(a stored rate is carried forward), and then both methods are `DEGRADED`.

**`stale_fx_pairs`** is read on the base resolver, on every currency either method asked. The union may list in one
block a pair the other method read on the last day; only a hand-made call meets this (lots in two currencies, a
movement on the last day, no market-series analysis).

---

## 🧮 At the owner's share {: #owner-share }

`get_lots_analysis(..., apply_ownership_share=True)` (default `False`) reads the lots at the share each broker counts for
the user, as the positions do: an OWNER its `share_percentage`, any other role the whole broker
(`native_cash.broker_shares`). The AI Export asks for it outside the broker page, so its lots and its positions say the
same quantities. The broker page and the lots page read every broker whole.

The engine replays the whole quantities — scaling the rows first would break a transfer between brokers owned at
different shares. `financial_math/lots/ownership.py` then reads the result piece by piece (`shared_engine_result()`,
`shared_economic_events()`):

| Piece | Share |
|---|---|
| An open fragment | The broker that holds it; in transit, the broker it left (as the positions value it) |
| A closure | The broker of the fragment it closed |
| The lot's base (original quantity and cost; a short's opening proceeds) | The lot's effective share: its scaled pieces over its whole ones |
| An income, fee or tax event | The broker that paid or charged it, before the allocation (its pools are per broker) |

- Across two shares the base follows the pieces, so the lot's market and realized P&L are the positions'. The gap a
  transfer between two shares opens stays where the positions report it (`ShareMismatch`).
- A lot owned at 0 % leaves the answer.
- Only the lot summary (and the replay-free analyses) read the share. Asked with another analysis that reads the
  replay — histories, Gantt, custody, events — the call is refused with `ValueError`.

!!! example "A lot at a co-owned broker"

    The user owns 50 % of broker A. A lot of 10 units at A, cost 1,000.00, reads 5 units and 500.00 at the owner's
    share. A sale of 4 at A reads as 2 units sold.

---

## 🛑 A Failed Reconstruction {: #failed-reconstruction }

A replay that hits a quantitative failure is `FAILED`. The codes of `_QUANTITATIVE_FAILURE_CODES` are:

- `FIFO_SOURCE_QUANTITY_MISSING`: a sale or a transfer beyond the quantity held;
- `SHORT_TRANSFER_NOT_SUPPORTED`, `SHORT_ADJUSTMENT_NOT_SUPPORTED`: a transfer or an adjustment out of SHORT inventory;
- `TRANSFER_PAIR_MISSING`: a transfer leg without its partner.

The lots it leaves do not match what the account holds, and every later event consumes the wrong ones. Missing data is
declared, never shown wrong: right after the engine, the service keeps only the analyses that do not read the lots,
`_REPLAY_FREE_ANALYSES` — the two average-cost lines and the market price series.

- **Withheld.** Every section that reads the lots is `None`, requested or not: `lots`, `gantt_segments`,
  `lot_events`, `value_history`, `return_history`, `income_events`, `economic_allocation_groups`, and the three orphan
  totals. No rate is registered for them and no lot
  is valued.
- **Kept.** The WAC lines come from the transactions, the market price series from the asset's price series (its quotes
  and its `BUY` / `SELL` marks): both are built as usual, with their gaps. So are `quote_base_quantity`,
  `calculation_metadata` (its `requested_analyses` are those asked) and `data_quality`.

**The issues.** `data_quality` holds the issues that fail the replay and the gaps of what is kept (`_report_gaps()`):

- the missing rates of the WAC lines and of the market price series, each pair in `missing_fx_pairs` with its
  `MISSING_FX_MARKET` / `MISSING_FX_RATES` issue;
- the WAC lines' `MISSING_COST_BASIS`.

The issues about what is withheld are left out: `REFERENCE_PRICE_FALLBACK` / `REFERENCE_PRICE_UNAVAILABLE`,
`ASSET_INCOME_NO_ELIGIBLE_LOTS` / `ASSET_COST_NO_ELIGIBLE_LOTS`, the linked charges'
`ASSET_COST_LINKED_PARENT_AFTER_RANGE` / `ASSET_COST_LINKED_INCOME_NO_ELIGIBLE_LOTS`, `CURRENT_PRICE_ASSUMED_AT_COST`
(the market price series values nothing at cost), and the rates of the lot figures. One exception: the economic inputs
are converted before the replay (load step 6), and a rate missing there is still reported.

**The row to fix.** `_build_data_quality_report()` gives each issue that fails the replay (`fails_the_replay()`,
`financial_math/fifo/models.py`) two more `message_params`:

- `transaction_date`, the ISO date of its `transaction_id`;
- `fails_analysis: true`, so a reader needs no list of codes.

`transaction_id` is always a row of the scope: for a transfer, the giving leg (see
[Depart](../fifo_lot_engine/splits-and-transfers.md#depart)); a copy read at the scope's edge or still in transit keeps
the id of its row. `related_transaction_id` is the partner, never the row to fix.

`analysis_failure_codes(response)` reads them back: the sorted unique codes of the issues that carry `fails_analysis`.
The AI Export declares a `FAILED` asset with them instead of exporting its lots (see
[Snapshot Data Tables](../../../architecture/patterns/ai_export_composition/snapshot_tables.md#snapshot-data-tables)).
A `DEGRADED` analysis keeps its figures: its gaps are isolable.

---

## 🧪 Tests of the two methods {: #tests-of-the-two-methods }

- `test_lots_analysis_pure.py` (`./dev.py test services lots-analysis-pure`): `TestFxRateResolverReadOnlyCopy` (an
  identical window read once, a copy's own gaps, a copy that asks and loads nothing, no copy before the load) and
  `TestBothMatchingMethods` (a rate only one method asks degrades that method only, with a rate reader that has a hole;
  the empty scope answers every method; the flat reading is the common parts and one block).
- `test_financial/test_lots_analysis_service.py` (`services roi-fifo-utils`): a method alone answers as the same method
  beside the other, in both orders; the event dates are the same in both methods; two methods read what one method
  reads, with and without conversion gaps, the FX actions kept on each block's issues.
- `test_financial/test_lifo_lot_engine.py`: a failed replay fails in both methods with the same codes.
- `test_api/test_portfolio_api.py` (`api portfolio`): the default, the order of `methods`, the 422s.
