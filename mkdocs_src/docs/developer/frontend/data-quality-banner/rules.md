# ⚖️ Portfolio Issue Rules

How the backend decides each portfolio issue of the [IssueCodes table](issue-codes.md). `PortfolioService.get_summary`
and `get_report()` (`backend/app/services/portfolio/summary.py`, `report.py`) collect the lists and pass them to
`build_data_quality_report()`.

---

## 🧾 `TRANSACTION_IMPLIED` {: #transaction-implied-rule }

**How a holding is valued.** `DailyStateBuilder._value_held_position()`
(`backend/app/services/financial_math/portfolio/daily_state.py`) asks `_market_value_for()`, which reads a per-asset
`AssetPriceSeries` (`backend/app/services/financial_math/price_marks.py`). The series holds:

- market quotes (`PriceHistory`);
- trade prices: the unit price of each `BUY` or `SELL` at the brokers in scope that carries an amount and is not linked
  to a split;
- the cost of an incoming `TRANSFER`, while the asset has, on or before its day, no quote and no other operation (see
  [Transfer cost as an estimate](../../backend/transactions/price_resolver.md#transfer-cost-estimate)).

An `ADJUSTMENT` is never a price, with or without a cost basis (see
[Price Resolver](../../backend/transactions/price_resolver.md#the-daily-model)). Trades of the same day are averaged,
and a quote of that day wins over them.

For each day the resolver takes the latest observation on or before it:

| Latest observation | Valuation |
|--------------------|-----------|
| A quote | `MARKET_PRICE` |
| A trade or a transfer estimate | `LAST_TRADE_PRICE` |
| None, cost known | `ESTIMATED_AT_COST` ([`VALUED_AT_COST`](#valued-at-cost-rule)) |
| None, cost unknown | `MISSING` (`MISSING_PRICE`) |

**What is listed.** Each daily state collects its `LAST_TRADE_PRICE` assets in `transaction_implied_asset_ids`, and the
date of each one's last market quote on or before that day in `transaction_implied_last_quote_dates`
(`AssetPriceSeries.last_market_date()`, `None` before the first quote).

`get_summary()` reads both on the end-date state only: an asset quoted since its latest trade is not listed, whatever
its past. `transaction_implied_assets_to_report()` then drops:

- the assets within `TRANSACTION_IMPLIED_GRACE_DAYS` (14, `backend/app/services/platform/data_quality_thresholds.py`)
  of their grace start (below);
- the assets without a provider (no `AssetProviderAssignment`): valuing them at their last trade price is their
  intended behaviour.

| The asset | Grace counts from |
|-----------|-------------------|
| Has a market quote on or before the end date | Its last quote: an asset quoted yesterday and bought again today is no gap, a feed that stopped long ago is reported at once |
| Never quoted | Its first `BUY` or `SELL` (`first_position_dates`, the earliest over its brokers): a normal placement lag, e.g. a bond bought at issue |
| Priced only by a transfer cost estimate | Its first lot movement, the transfer's arrival (`first_lot_txn_dates`), as for `VALUED_AT_COST` |
| No date at all | No grace: listed |

- **One entry per open position**: an asset held at two brokers counts twice in `count`. `as_of_date` is the date of
  the last daily state.
- **The message**, `dataQuality.transactionImplied`: "{count} asset(s) valued at their last transaction price — no
  market price available for over 2 weeks (as of {as_of_date})". For an asset valued at a transfer cost estimate, the
  "last transaction price" is that transfer's cost.

---

## 🏷️ `VALUED_AT_COST` {: #valued-at-cost-rule }

With no observation on or before the day, `_value_held_position()` counts a position whose average-cost pool is
complete in the report currency (`CostStep.report_complete`) at its book cost, each acquisition converted at its own
date: `ValuationSource.ESTIMATED_AT_COST`, a declared estimate, not a price (see
[No observation: valued at cost](../../backend/transactions/price_resolver.md#valued-at-cost)).

- The position has no `current_price` (`valuation_effective_unit_price` and the reference fields are `null`), its
  `gain_loss` is 0, it is never stale and it does not make the NAV incomplete.
- With its cost unknown or incomplete it stays `MISSING`.

`get_summary()` lists the end-date positions valued at cost through the same `transaction_implied_assets_to_report()`,
with no quote dates, and keeps only assets with a provider: for a manual asset the cost is its intended value.

The grace counts from the asset's first acquisition: its earliest `BUY`, `SELL`, `ADJUSTMENT` or `TRANSFER` across the
brokers (`first_lot_txn_dates`). Such an asset has no `BUY` or `SELL` — an `ADJUSTMENT`, or a `TRANSFER` that gave no
estimate, brought it in — so `first_position_dates`, which records only those two types (`_HOLDING_TYPES`), would list
it at once.

One entry per open position of a listed asset (`MissingPriceAsset`); `as_of_date` is the last daily state's date.
`dataQuality.valuedAtCost` reads "{count} asset(s) valued at cost — no price available for over 2 weeks (as of
{as_of_date})". The issue does not change the report's `data_quality_status`.

---

## ⏳ `STALE_PRICE` {: #stale-price-rule }

`get_summary()` builds the list and passes it as `stale_prices_dto`. An asset is listed when, at the end date:

- its position is open (quantity above the dust threshold);
- it is valued at a **market** price (`ValuationSource.MARKET_PRICE`), not a trade price;
- that price is carried forward **more than** `STALE_PRICE_THRESHOLD_DAYS` (7) days: a quote exactly 7 days old is
  current;
- the asset has a provider assignment.

Each asset appears once, whatever the number of brokers, as
`StalePriceAsset{asset_id, name, last_price_date, stale_days}`, `stale_days` counted from `last_price_date` to the end date.

| Left out | Why |
|----------|-----|
| Manual assets | Nothing to sync; those valued at their last trade price (crowdfunding, `HOLD` assets) are stale by design |
| Provider assets at a trade price | `TRANSACTION_IMPLIED`'s case |
| Provider assets with no price | `VALUED_AT_COST` when the cost is known, `MISSING_PRICE` otherwise |
| Closed positions | Nothing is valued |

With stale prices and nothing that makes it `partial`, the report's `data_quality_status` is `carried_forward`
([source-data status](../../../financial-theory/technical-analysis/risk-metrics/data-quality/index.md#source-data-status)), so
portfolio risk results that read it can turn `PARTIAL`.

---

## 💸 `MISSING_COST_BASIS` {: #missing-cost-basis-rule }

`PortfolioService._missing_cost_basis_assets()` lists the assets whose average cost, in the engine run behind the report,
has an acquisition of unknown cost (`AverageCost.unknown_cost_movement_ids`): a `TRANSFER` or `ADJUSTMENT` adding
quantity, not split-linked, without `cost_basis_override` (see
[WAC & Cost Basis](../../backend/transactions/wac/callers.md#diagnostics)).

- The engine replays the whole history up to the end date, so the position need not be open any more.
- Each asset appears once, as `(asset_id, name)`, whatever the number of brokers.
- The units count at zero in the purchase cost (`open_cost_basis`); the position's `wac_per_unit`, `gain_loss` and
  `annualized_return` are `null` until the pool empties.
- In grouped mode the issue renders one link per asset, labelled with its name.

| Producer | Assets listed | Where it shows |
|----------|---------------|----------------|
| `PortfolioService._missing_cost_basis_assets()` | Every asset with an acquisition of unknown cost | Dashboard banner (`summary.data_quality`, or the report's own `data_quality` without a summary) |
| `LotsAnalysisService._report_gaps()` | The analysed asset, when a WAC line has an acquisition of unknown cost; the analysis turns `DEGRADED` | Lots analysis `data_quality`, in `LotDataQualityBanner` |

Both call `build_data_quality_report(missing_cost_basis_assets=...)`.

**Where such a row comes from.** The app refuses to save one: `TransactionService._requires_cost_basis` answers
`costBasisRequired`.

- `validate_cost_basis` (`backend/app/services/transactions/batch_costs.py`) checks every create and promote of a batch.
- `_check_update_cost_basis` checks every update that changes the row's type, quantity, cost basis or asset event link,
  or names a `cost_basis_mode`; an edit of only the notes, tags or date keeps an unknown cost.
- Auto rows skip the check: the Auto step writes their cost, or blocks the batch when a rate is missing.

An `ADJUSTMENT` linked to a `SPLIT` and saved in Auto is stored without cost basis, since the split rescales the pool
(`TransactionService._compute_wac_for_auto_items`). A retype of that `SPLIT` is refused with 409
`EVENT_SPLIT_ADJUSTMENTS_WITHOUT_COST`, and a deletion of the event with `EVENT_IN_USE`, until the `ADJUSTMENT` has a
cost (0 included).

??? info "Data from an earlier version"

    The condition comes from rows an earlier version stored: a `TRANSFER` pair, or an `ADJUSTMENT` adding quantity,
    without cost basis — including an `ADJUSTMENT` whose `SPLIT` was retyped.

---

## ✂️ `INVALID_SPLIT_RATIO` {: #invalid-split-ratio-rule }

The portfolio engine checks each split link with `is_valid_split_ratio()` (`financial_math/splits.py`). An unusable
ratio counts as missing, and only the ratio is dropped:

- the linked `ADJUSTMENT` rows stay in `split_linked_tx_ids`: they remain the split's rescale, their cost is kept, and
  they are never in-kind capital nor `MISSING_COST_BASIS`;
- the event adds no `SplitRecord` to `split_history`, so a trade price observed before it is not restated;
- it goes once into `PortfolioCalculationResult.invalid_split_events` (`InvalidSplitEvent(event_id, asset_id, date)`,
  sorted by event id).

`PortfolioService._invalid_split_assets()` turns them into one `(asset_id, name)` per asset, ids ascending, in
`get_summary()` and in `get_report()` without a summary.

- **The CTA** opens the first asset: the user fixes the ratio in its events, where the API refuses a ratio not above 0
  (see [Asset Events](../../backend/assets/events/index.md)).
- **The FIFO lots analysis** skips the split and reports nothing for it (see
  [Lots Analysis Service](../../backend/transactions/lots_analysis_service/index.md)).

---

## 🔤 `NON_ISO_CURRENCY` {: #non-iso-currency-rule }

A write takes only an ISO 4217 alphabetic code. A value stored otherwise still reads, but no FX rate is stored under it:
its conversions fail, and an edit of its rows is refused until the code is corrected. `build_data_quality_report()`
collects the values that are not canonical (`is_canonical_iso_currency()`, `backend/app/schemas/common.py`) from:

- **the sides of the missing pairs**, split as their producers write them, `FROM/TO`: the `TO` side is the report
  currency when the pair ends with it, so a value holding a `/` is never cut in two; otherwise the last `/` splits. A
  pair without `/` (dash form) keeps both sides as ISO codes;
- **`non_iso_currency_assets`**: the held assets whose currency is not canonical, `(asset_id, name, currency)`, from
  `PortfolioService._non_iso_currency_assets()` over `HeldAssetQuoteFacts` (`position_states_end`, quantity above the
  dust threshold);
- **`report_currency`**, the currency the report converts to.

One warning per value, sorted, right after `INVALID_SPLIT_RATIO`:

- `affected_asset_ids` and `affected_asset_names` list the held assets in that value, `count` their number (null
  without one); `affected_fx_pairs` stays empty;
- `group_key` is `non_iso_currency:<value>`, with the whole value, because the banner keys its rows by code and group.

| The value stands for | Message |
|----------------------|---------|
| One ISO code (`suggested_iso_currency()`) | `dataQuality.nonIsoCurrencySuggestion` |
| Several (`iso_currency_candidates()`, joined by `, `: `Bolívar Soberano` → `VED`, `VES`) | `dataQuality.nonIsoCurrencyCandidates` |
| None | `dataQuality.nonIsoCurrencyUnknown` |
| The report currency | `dataQuality.nonIsoReportCurrency` (or `…Unknown`), pointing to **Default Currency** in Settings › Preferences |

A minor unit (`GBp`, `minor_unit_factor()`) gets no code: pence relabelled as pounds would count 100 times.

- **No `MISSING_FX_*` issue** for a missing pair with a non-canonical side, since no FX pair can fix it;
  `missing_fx_pairs` keeps the raw list.
- **No CTA**: in the asset modal, choosing the right code is a currency change, which deletes the asset's prices and
  events.
- **A caller without the two parameters** (the FIFO lots analysis) still gets the warnings of the pairs' sides and the
  filtering.

??? info "Data from an earlier version"

    An earlier version saved currency values as written (`978`, `EURO`, `eur`). `./dev.py db currencies` lists them.

---

## 📉 `MWRR_NOT_CALCULABLE` {: #mwrr-not-calculable-rule }

The summary has no MWRR when `returns.period_mwrr()` returns none:

- no net invested capital in the period: the first day's value plus the flows after it, so a portfolio younger than the
  range still has its deposit. For a portfolio emptied to exactly 0, no money that came in;
- a NAV below zero on the end date, a NAV of zero after a total loss, or a period of zero days;
- no rate solves the flows' equation (`_solve_xirr` returns only a verified root).

The history's MWRR points come from `returns.period_mwrr_series()`, the same rule on each day. After the first point,
pinned to 0, a day without a rate has `null` `mwrr_annualized`/`mwrr_cumulative`: the chart
line has a gap. From the day a portfolio is emptied both stay at that day's rates
([rule](../../backend/financial_math/returns.md#mwrr-rule)).

The summary's MWRR is the line's last point. A `get_report()` without a summary always reports the issue.

---

## 🔀 `TRANSFER_SHARE_MISMATCH` {: #transfer-share-mismatch-rule }

A linked internal `TRANSFER`, `CASH_TRANSFER` or `FX_CONVERSION` pair between two brokers of the scope owned at different
shares (`effective_share`: an `EDITOR` or `VIEWER` broker counts at 1), on any dates, complete (its later leg) by the end
date.

Each leg counts at its own broker's share, so what leaves one broker and what reaches the other differ. The gap is
booked as a gain or loss, never as capital: the note explains it.

- One issue counts the pairs; `share_mismatch_warnings`, on the report object and left out of the answer, names each pair,
  its two brokers and shares.
- The classifier records them (`ScopeAwareTransactionClassifier`, `ShareMismatch`), the engine result carries them
  (`PortfolioCalculationResult.share_mismatches`), and both `get_summary()` and `get_report()` pass them on.

---

## 💱 Where missing FX pairs come from {: #where-missing-fx-pairs-come-from }

`get_summary()` merges every conversion it could not make into `summary.missing_fx_pairs` (pair `FROM/TO` with its
dates, `_merge_missing_pairs()`), and `build_data_quality_report()` turns them into `MISSING_FX_MARKET` /
`MISSING_FX_RATES` issues. The raw lists stay on the objects, for the backend and the AI Export: the answer carries
only the issues, which is what the banner reads.

| Source | Conversions | Dates kept |
|--------|-------------|------------|
| The summary's own conversions | Transaction cash amounts at their dates, from the engine's native cash (`NativeCash.missing_conversions()`); holding prices at the end date; the previous day's price for Δ1; Yield on Cost income | As requested |
| The engine, through `_engine_missing_fx_pairs()` | **Movements** — `PortfolioCalculationResult.missing_fx`: the average cost of each acquisition (report and asset leg), cash amounts, external cash flows, the cost of assets in transit (at the arrival date) | Every date, whenever the movement happened |
| | **Valuations** — `DailyPortfolioState.missing_fx_pairs`: market prices and in-transit cash, day by day | Only the days of the period shown, `[date_from, end date]`; the first one is the period's opening state |

So a purchase made years ago whose rate is missing is reported, because its cost weighs on today's figures, while a
valuation gap before the period changes nothing on screen and is left out. A pair with a non-ISO side is reported as
`NON_ISO_CURRENCY` instead.

When `get_report()` builds no summary, its own `data_quality` takes its missing pairs from the engine only, and still
reports `MISSING_COST_BASIS`, `INVALID_SPLIT_RATIO` and `NON_ISO_CURRENCY`.

The FIFO lots analysis reports in its own `data_quality` every conversion it could not make (in its WAC lines, its
daily valuation and every other figure it returns, merged per pair) and the WAC lines' acquisitions of unknown cost.

Any such gap turns a `COMPLETE` analysis `DEGRADED`; see
[Lots Analysis Service — FX Conversion](../../backend/transactions/lots_analysis_service/fx-conversion.md#fx-conversion) and
[WAC Lines](../../backend/transactions/lots_analysis_service/histories.md#wac-lines).
