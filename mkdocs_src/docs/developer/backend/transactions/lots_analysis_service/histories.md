# 🕰️ History Builders

Each analysis has one builder. The daily ones run on the [change days](change-days.md) only, and `history_steps()`
turns their rows into steps.

**In the service:**

- `_build_lot_summaries()` — the scalar lot rows for the table and the modal;
- `_build_gantt_segments()` — the custody fragments;
- `_build_lot_event_rows()` — the full lot chronology.

**In `financial_math/lots/`:**

| Builder | What it emits |
|---|---|
| `build_value_history()` | Continues a closed lot to `date_to` (`lot_history_end_date(..., extend_closed=True)`), unless a rate is missing (see [FX Conversion](fx-conversion.md)); values a still-open LONG lot at cost up to `at_cost_until` (see [Estimated-at-Cost Fallback](estimated-at-cost.md)) |
| `build_return_history()` | The same continuity and at-cost rules, plus `relative_return` against `opening_reference_price()` (see [Reference Price](prices.md#reference-price)) |
| `build_market_price_history()` | The asset's market price, one point per history day with an entry in `estimated_market_prices` (see below) |
| `build_broker_wac_history()` / `build_cumulative_wac_history()` | WAC points read from the average-cost lines through `average_cost_points()` (see [WAC Lines](#wac-lines)) |

**The market price series** gives, each day, the resolver's mark converted at that day's rate, `estimated` when it comes
from a trade (see [Unified Price Resolver](prices.md)), whatever lots are open. It does not stop at a closure: after
every lot is closed it runs on to `actual_to`, and `selected_lot_ids` does not change it.

A day of the market price series with no observation on or before it, or without a rate, has no point; the missing rate
is reported. It is kept with `FAILED` (see
[A Failed Reconstruction](pipeline.md#failed-reconstruction)).

**`date_from` only selects the emitted rows**, through `history_steps()`, which clips the steps to
`[range_start, actual_to]`. The engine still starts from the earliest in-scope transaction so the lots are right, and
the change days still start from `computed_from`.

---

## 📈 WAC Lines {: #wac-lines }

`BROKER_WAC_HISTORY` and `CUMULATIVE_WAC_HISTORY` come from LibreFolio's single average-cost implementation,
`compute_average_costs()` (see [WAC & Cost Basis](../wac/index.md)). The lines are computed, in the load step, only when one of
the two analyses is requested.

`_compute_average_cost_lines()` maps the loaded transactions (by date, then id) with `cost_movement_from_transaction()`
— split-linked adjustments become splits — and makes **one** call for all the lines:

| Line key | Movements | Feeds |
|----------|-----------|-------|
| Broker id | That broker's movements | `broker_wac_history` (`BrokerWACHistoryPoint`) |
| `"__all__"` (`ALL_BROKERS`) | Every broker in scope, pooled: a transfer between two brokers in scope leaves at the pool's average and comes back in at its cost basis | `cumulative_wac_history` (`CumulativeWACHistoryPoint`) |

The report currency is the analysis's `target_currency`, with `asset_leg=False`. Each acquisition converts at its own
date; quantities are the brokers' own, with no owner share.

**Points.** `average_cost_points(line, history_dates)` (`financial_math/lots/average_cost_lines.py`) emits
`(date, wac, pool_qty)` for each change day from the line's first movement on, reading `line.state_at(date)`. `wac` is
`unit_cost_report` (per single unit, in the target currency); `pool_qty` is the pool's quantity.

- **A date on which the pool lacks part of its cost has no point** — a missing conversion or an acquisition without
  cost basis — so the chart shows a gap rather than a wrong average.
- `history_steps()` merges the points into steps: a point holds from its change day to the day before the next, and a
  change day without a point is a gap.
- A line moves only on the date of one of its steps, and every such date is a change day.

**Percentage view.** After `history_steps()` has trimmed them to the range, the steps of the market price line and of
each WAC line get their `change_ratio` (`with_change_ratios()`, `financial_math/lots/histories.py`): the value against
the line's first non-zero value in the answer, `end / start − 1`, unrounded (`returns.returns_from_first_value`). Each
broker's WAC line has its own base. A WAC point with `wac` or `pool_qty` at 0 is not drawn (`drawn_average_cost()`): it
has no ratio and is never the base.

!!! example "A WAC line in percent"

    A broker's line reads 0 (an empty pool), then 10, 12 and 15. The empty point has no ratio; the others read 0,
    +20 % and +50 % against 10.

### 🚩 Gaps and the banner {: #gaps-and-the-banner }

`_report_gaps(data_quality, lines, conversion_gaps, target_currency, asset)` puts in the response what the lines could
not compute, merged with every other conversion the analysis missed (`conversion_gaps = fx_resolver.missing_pairs()`).
It runs once, after every builder, through the same `build_data_quality_report()`
(`financial_math/portfolio/data_quality.py`) as the Dashboard banner:

- **Missing conversions**: `data_quality.missing_fx_pairs` gets one `WACMissingPairInfo` per pair, its dates merged
  across sources. `data_quality.issues` gets the `MISSING_FX_MARKET` / `MISSING_FX_RATES` issues derived from them,
  given the pair sets of `load_configured_fx_pair_sets()`.
- **Acquisitions of unknown cost** (`unknown_cost_movement_ids` on any line): one `MISSING_COST_BASIS` issue for the
  asset, built with `missing_cost_basis_assets=[(asset.id, asset.display_name)]`, as in the portfolio banner.
- `calculation_status` turns from `COMPLETE` to `DEGRADED` when a line misses a rate or a cost basis, or any other
  conversion is missing: the gap is isolable.

In the panel the issues appear in `LotDataQualityBanner`, one block per code, without call-to-action buttons:

- the issues of a code that name a lot (a finite `message_params.lot_id`) share one line, the first one's message, with
  the visible lots as chips;
- each issue without a lot gets a line of its own, with its own params. That is each orphan income or cost pool (the
  engine reports one issue per pool, with its amount, currency and day), and each notice of `_report_gaps()`;
- so both `MISSING_FX_RATES` messages show: `dataQuality.missingFxRates` (pairs with a provider, with their date range)
  and `dataQuality.missingFxRatesManual` (manual pairs).

The banner adds no total: an amount-degraded orphan pool is stated in its own currency (see
[Economic events and degraded pools](economics.md#degraded-economic-pools)), and each pool has its own day. The banner
itself is described in [Lots Analysis](../../../frontend/components/features/lots-analysis/index.md).
