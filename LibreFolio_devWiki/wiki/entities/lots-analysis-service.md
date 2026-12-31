---
title: "Lots Analysis Service"
category: entity
type: service
updated: 2026-12-31
tags: [backend, fifo, lots, orchestration, fx, wac, average-cost, data-quality, financial-math]
related:
  - entities/fifo-lot-engine
  - entities/portfolio-engine
  - decisions/fifo-v4-engine-architecture
  - decisions/fifo-v4-gross-net-status-model
  - decisions/financial-math-single-average-cost
  - decisions/financial-math-one-home
  - problems/fifo-income-silently-dropped-after-full-close
  - problems/zero-purchase-cost-foreign-asset-paid-in-report-currency
  - problems/lots-failed-when-a-transfer-crossed-the-broker-scope
  - concepts/fifo-lot-tracking
  - concepts/self-parity-needs-the-shared-step-pinned
  - problems/equal-closes-read-back-alike-through-realdecimal
  - decisions/lots-fifo-and-lifo-one-request
  - decisions/rewards-apart-or-in-lots
  - decisions/lots-at-the-owners-share
  - decisions/linked-charge-lots-step-zero
---

# Lots Analysis Service

## Role

Orchestration layer between the API and [[entities/fifo-lot-engine]]. Owns FX resolution, builds the engine's
economic input objects, invokes the engine, and maps its output back into the public API response (fee/tax/
income breakdowns, net summary and history series, status). As of v4 it is **no longer the allocator of
record** for income — that logic moved into the engine itself (see [[decisions/fifo-v4-engine-architecture]]).

Since 2026-10-07 it also no longer computes the **WAC lines** (per broker and cumulative) itself: they come from the
single average-cost function of the `financial_math` layer ([[decisions/financial-math-single-average-cost]]). FIFO
stays here only to create the lots.

Since 2026-10-12 its pure math is not here either. Workstream T's T-1 (step B3, `7728a4d66`) turned every pure method of
`LotsAnalysisService` into a function of `backend/app/services/financial_math/lots/` — `prices`, `conversions`,
`economic_events`, `histories`, `average_cost_lines` — with the same bodies; names read across modules became public
(`FxRateResolver`, `WithheldEconomics`, `ALL_BROKERS`, …). The service keeps the orchestration, the database loading,
the DTOs (summaries, Gantt, event rows) and the lots data-quality report ([[decisions/financial-math-one-home]]).

## Location

`backend/app/services/portfolio/lots_analysis_service.py` (moved by T-SG, lane 63, 1.4; 1 864 lines on 2026-12-10; ~1980 lines at the v4 ingest; 2 032 lines on 2026-10-07; 2 274 before
T-1's cut, 1 172 at `248db0e61`, 1 375 on 2026-11-07), plus its math in `backend/app/services/financial_math/lots/`.

*2026-12-24 (release 1.5):* the service has 713 lines; its loading is in `lots_analysis_inputs.py` and its rows in
`lots_analysis_rows.py`.

## Key Interfaces

- Prepares FX rates and target-currency amounts for trades/income before building `EconomicEvent`s.
- Calls `FifoLotEngine.run(...)` and receives quantitative + economic results in one pass.
- Maps engine `EconomicAllocationGroup`/`TargetOperationAllocation`/`EconomicLotAllocation` audit objects into
  the public DTO's inline 3-level audit shape (`backend/app/schemas/portfolio/lots.py`).
- Computes net summary and net history series from the engine's per-lot economic accumulators.
- Maps internal `analysis_status` (`COMPLETE|DEGRADED|FAILED`) to the public `calculation_status` field. **Since
  2026-10-17 (J-12, N81)** a `FAILED` analysis withholds every lot figure — see Design Notes.
- **WAC lines (since 2026-10-07):** `_compute_average_cost_lines()` makes **one** `compute_average_costs()` call — one
  position per broker plus `"__all__"` (every broker in scope pooled), in the analysis target currency,
  `asset_leg=False`. `average_cost_points()` (`financial_math/lots/average_cost_lines.py` since 2026-10-12, before a
  private method of the service) samples each line with `state_at(date)`: O(D log N) instead of the old
  per-date recomputation, O(D×N). A date on which the pool lacks part of its cost has **no point** — never a guessed
  average.
- **Gaps (since 2026-10-07):** `_report_gaps()` (named `_report_average_cost_gaps()` until 2026-10-11) puts the missing
  report-currency conversions in `data_quality.missing_fx_pairs` (pair + dates) with the FX issues classified as on the
  portfolio banner (configured / real-provider pairs from `load_configured_fx_pair_sets()`), and an acquisition with no
  known cost in a `MISSING_COST_BASIS` issue; either one turns a `COMPLETE` analysis into `DEGRADED`. Since 2026-10-11
  it also merges, per pair, the conversions the FX resolver could not make (`missing_pairs()`).
- `get_lots_analysis(..., apply_ownership_share=False)` and `get_lots_analysis_methods`: with `True`, each piece at its
  broker's share (`financial_math/lots/ownership.py`), only `LOT_SUMMARY` and replay-free analyses; default whole (the
  lots page). See [[decisions/lots-at-the-owners-share]].
- Since 1.4 (project 69, 12/11/2026): `get_lots_analysis_methods()` loads once (`read_lots_rows` and `_build_inputs`, in `lots_analysis_inputs.py`; `_load_inputs` until 1.5) and replays the lots
  once per matching method, with one FX load and a `read_only_copy()` of the resolver per method. It answers
  `LotsAnalysisMethodsResponse`. `get_lots_analysis()` is the flat reading of one method, for Python callers (AI
  Export, FIFO). See [[decisions/lots-fifo-and-lifo-one-request]].

## Design Notes

- **`_allocate_asset_income` was removed** — this was the pre-v4 service-level dividend/interest allocator
  (asset-wide, income-date-based, no broker scoping). It could not coexist with the engine's own D-1/
  broker-scoped allocation without risking double counting or split truth, so it was deleted as part of the
  atomic v4 merge, not deprecated gradually. See [[decisions/fifo-v4-engine-architecture]].
- The old allocator had a silent-drop bug on top of being superseded: it simply skipped an income event when
  no lot was open, losing that income with no trace. See
  [[problems/fifo-income-silently-dropped-after-full-close]] for the specific behavior fixed.
- Still the right layer for FX resolution — the engine deliberately stays FX-mechanism-agnostic and pure; this
  service is where the FX resolver (`FxRateResolver`, in `financial_math/lots/conversions.py` since 2026-10-12, before
  the private `_FxRateResolver`) actually gets called.
  Since 2026-10-07 this holds for the FIFO lots only: the WAC lines' conversions are made inside
  `compute_average_costs()`, which calls the FX service itself, at each acquisition's date.
- **Replaced 2026-10-07:** the WAC rows were built by `_build_wac_context` / `_build_wac_row` / `_compute_wac_series`
  over `compute_wac_from_txlist()`; a missing rate made a row fall back to the **unconverted** cost.
  That was one of the four average-cost implementations retired by
  [[decisions/financial-math-single-average-cost]].
- ~~**Known limit (outside workstream P):** the FIFO lot figures still fall back to the unconverted amount when a rate
  is missing — e.g. `fx_resolver.convert(lot.original_cost, lot.currency, lot.opening_date) or lot.original_cost` in
  `_build_value_history()` and `_build_return_history()`, and the same `… or <unconverted>` shape for closure
  proceeds.~~ *Resolved 2026-10-11* by workstream T, B3a (`24ceea075`): a price, a cost or closure proceeds without a
  rate are unavailable (`None`) from that date, the analysis turns `DEGRADED` and the pair is reported; never the
  native amount. The remaining fallbacks (summary fields, the Gantt `unit_price`, economic events, trade weights) were
  closed in B3b the same day (`e9751f3d6`, "withhold pools without a rate").
- **A FAILED replay withholds its figures (2026-10-17, J-12, decision N81 option A).** Until then a `FAILED` analysis
  ("warn but show", 2026-07-22) returned the lots of a replay that no longer matched the account — a sale beyond the
  quantity held left a lot of 4 open where 1 was held. Now, right after the engine, `shown_analyses` keeps only the
  analyses that do not come from the replay (`_REPLAY_FREE_ANALYSES`, named `_AVERAGE_COST_ANALYSES` until Y-30): the
  WAC lines, from the transactions, and — since Y-30 the same evening — the lot-free `market_price_history`, from the
  asset's prices. Every lot section, `price_history` included (one series per lot), and the orphan totals are `None`.
  `data_quality` keeps the issues that fail the replay and the gaps of what is still drawn — the WAC lines'
  (`_report_gaps()`) and the market price line's missing rates — and drops the issues about withheld things (reference
  prices, the `*_NO_ELIGIBLE_LOTS` orphans, `CURRENT_PRICE_ASSUMED_AT_COST`, the rates of the lot figures). One
  exception, found by Y-30's docs pass and not covered by a test: the income, fee and tax conversions run before the
  engine (`needs_income_alloc` reads the requested analyses), so a rate missing there is still reported with FAILED.
  Each failing issue gets
  `transaction_date` and `fails_analysis: true` in `message_params`; its `transaction_id` is the row to fix — for a
  transfer, the giving leg (`raw_transaction_ids[0]` in the engine, no longer the pair's id). The AI Export reads the
  codes back with `analysis_failure_codes()` and declares the asset (`failed_lot_reconstructions`) instead of exporting
  its lots. The panel half (Y) and the decision record: [[decisions/fifo-v4-gross-net-status-model]], revision 17/10.
- **The performance history values the days at cost too (2026-10-17, J-33).** Since CP-7b (J-17 decision (a)) the value
  and return histories valued a day with no observation on or before it at cost, but `build_performance_history()`
  read a NAV only on a day with a mark: its first NAV was the first mark, the TWRR's base, so the move from cost to the
  first price fell outside the TWRR chain while the ROI counted it, and a transfer on such a day emptied ROI and TWRR.
  Now the NAV of those days is the open LONG fragments at cost (opening rate), and a transfer moves the cost of its
  units (an edge leg: its cost basis in, the cost of the pieces it closes out; a re-run transfer: its pair's pieces).
  A costless adjustment still counts 0 there, as in the value history: J-35 is the developer's open question.
- **A transfer crossing the scope no longer fails the asset (2026-10-16/17).** J-10 (N76) reads a leg whose partner
  sits outside the broker scope at the scope's edge ([[problems/lots-failed-when-a-transfer-crossed-the-broker-scope]]);
  J-47 hands the engine the arriving leg dated after `date_to` (`_load_late_transfer_legs()`, `replay_until`), so a
  transfer still in transit stays `IN_TRANSIT` instead of failing on `TRANSFER_PAIR_MISSING`.
- **The daily series are computed on their change days (2026-10-19, L1a).** Every builder used to value every lot on
  every day from the first transaction (floored at 1900) and then trim to the window: a lot of 1900 read over one month
  cost 221 200 calls of the per-day snapshot helpers. Now `lot_change_days()` (`financial_math/lots/change_days.py`)
  lists the days an input can change on: the first and the last day; a day whose converted mark or estimated entry
  changes form (`as_tuple()`, so a new exchange rate counts); `at_cost_until + 1`; every event date (the rows, what both
  engines derive from them, the prefixes, the withheld pools, the average-cost steps); and the day after each. The
  builders run on those days, and `expand_to_days()` re-dates the last change day's row over every day of the window.
  The output is byte-identical: 0 differences on four DB copies (13.3 million daily points on the 1900 copy), the real
  data included, and the 1900 copy runs in half the time. It is the engine's rule, decision 28; it is not
  `native_cash.change_days()`, which compares rates. Still per day: the mark conversion, the per-day FX needs and the
  scan itself, which is L1b, after MF's P3. See [[concepts/self-parity-needs-the-shared-step-pinned]] and
  [[problems/equal-closes-read-back-alike-through-realdecimal]].
- **The series are returned as steps (2026-10-25/26, D-P4).** *2026-11-07 lint:* `expand_to_days()` no longer exists:
  J5-5 (`dae2e9b84`) made the lots histories steps — one point per stretch of unchanged days, `date` to `through` —
  built and read through `backend/app/services/financial_math/series_steps.py` (`StepRow`, `steps_from_rows`), and L2
  (`0facd8c47`) dropped the 1900 floor: `computed_from` is the first transaction's date, `display_from` is `date_from`
  or `computed_from`.
- **Rewards (project 79, 23–24/11/2026).** A REWARD is already among the scope's rows. In OWN_LOT its income event
  comes from there and not from a second query. In MERGED it books no income, and `_rewards_at_no_cost()` gives the
  average-cost lines every REWARD at cost 0. See [[decisions/reward-income-in-kind]] and
  [[decisions/rewards-apart-or-in-lots]].
- **Linked charges (2026-11-20, project 66, M1b/M2b).** `_load_linked_parents` reads date, type and broker of every
  parent the FEE/TAX rows point at, in one query with no date and no amount filter, kept to the asset and the scope.
  The engine needs those facts to tell a parent after `date_to` (the charge waits, orphan,
  `ASSET_COST_LINKED_PARENT_AFTER_RANGE`) from an unknown one (the ladder), and to know an income of amount 0, which
  `_load_income_transactions` leaves out — [[decisions/linked-charge-lots-step-zero]].

- **Release 1.5 (12/2026).**
  - *Contract*: the custody, price and performance analyses are gone from the API (422 when asked): nothing read them
    (`80501ce6a`). The notes above on those histories are history.
  - *Cost of a lot*: known, free reward, or unknown (`lots/cost_basis.py`), so «free» is never read as «missing». The return
    of a selection is the sum of the gains over the sum of the costs, and a cost of zero or less has no return.
  - *From the backend, no longer from the browser*: the state of each lot after each event, and the row of a group of
    rewards (`lots/reward_groups.py`) — [[concepts/backend-only-calculations]].

## Source files

| Role | Path |
|------|------|
| Service | `backend/app/services/portfolio/lots_analysis_service.py` |
| Lots math (since 2026-10-12) | `backend/app/services/financial_math/lots/histories.py`, `backend/app/services/financial_math/lots/economic_events.py`, `backend/app/services/financial_math/lots/conversions.py`, `backend/app/services/financial_math/lots/prices.py`, `backend/app/services/financial_math/lots/average_cost_lines.py` |
| Engine it orchestrates | `backend/app/services/financial_math/fifo/engine.py` |
| WAC lines (since 2026-10-07) | `backend/app/services/financial_math/average_cost.py` |
| Public DTO | `backend/app/schemas/portfolio/lots.py` |
| Service-level tests | `backend/test_scripts/test_services/test_financial/test_lots_analysis_service.py` |
| FAILED withholding (J-12) | `backend/test_scripts/test_services/test_financial/test_lots_failed_analysis_withholding.py`, `backend/test_scripts/test_services/test_ai_export_fifo_failed_reconstruction.py` |
| Lot-free market price series (Y-30) | `backend/test_scripts/test_services/test_financial/test_lots_market_price_history.py` |
| Scope edge (J-10) | `backend/app/services/financial_math/lots/scope_boundary.py` |
| Series as steps (D-P4) | `backend/app/services/financial_math/series_steps.py` |
| Change days (L1a) | `backend/app/services/financial_math/lots/change_days.py`, `backend/test_scripts/test_services/test_financial_math/test_lot_change_days.py`, `backend/test_scripts/test_services/test_financial/test_lots_change_days_parity.py` |
| Pure tests (WAC lines and their gaps) | `backend/test_scripts/test_services/test_lots_analysis_pure.py` |
| Lots WAC lines of the #32 case (L1–L3) | `backend/test_scripts/test_services/test_financial/test_portfolio_cost_currency.py` |
| Developer docs | `mkdocs_src/docs/developer/backend/transactions/lots_analysis_service/index.md` |
| Loading and rows (1.5) | `backend/app/services/portfolio/lots_analysis_inputs.py`, `backend/app/services/portfolio/lots_analysis_rows.py` |
| Cost basis, reward groups (1.5) | `backend/app/services/financial_math/lots/cost_basis.py`, `backend/app/services/financial_math/lots/reward_groups.py` |
