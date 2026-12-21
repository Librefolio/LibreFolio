# 🧪 Test Coverage

| Suite | Level | Run |
|-------|-------|-----|
| `test_data_quality_report.py` | Builder unit tests | `./dev.py test services roi-fifo-utils` |
| `test_portfolio_service.py`, `test_portfolio_cost_currency.py` | Service, DB-backed | `./dev.py test services roi-fifo-utils` |
| `DataQualityBanner.nonIso.test.ts` | Component (Vitest): the `NON_ISO_CURRENCY` rows | from `frontend/`: `node_modules/.bin/vitest run src/lib/components/ui/feedback/DataQualityBanner.nonIso.test.ts` |
| `e2e/portfolio/data-quality-banners.spec.ts` | E2E, injected issues | `./dev.py test front-portfolio banners` |
| `e2e/portfolio/stale-price-banner.spec.ts` | E2E, disposable account | `./dev.py test front-portfolio stale-price-banner` |
| `e2e/portfolio/data-quality-real.spec.ts` | E2E, real engine, no mocks | `./dev.py test front-portfolio data-quality-real` |
| `e2e/portfolio/data-quality-legacy.spec.ts` | E2E, legacy rows | `./dev.py test front-portfolio data-quality-legacy` |

---

## 🐍 Backend

`roi-fifo-utils` runs the whole of `backend/test_scripts/test_services/test_financial/`, `test_portfolio_engine/`
included. Test class names after it narrow the run:

```bash
pipenv run ./dev.py test services roi-fifo-utils
pipenv run ./dev.py test services roi-fifo-utils TestStalePriceIssue TestStalePriceDataQuality   # STALE_PRICE only
pipenv run ./dev.py test services roi-fifo-utils TestValuedAtCostIssueCode TestValuedAtCostHoldings TestValuedAtCostDataQuality   # valuation at cost and VALUED_AT_COST only
pipenv run ./dev.py test services roi-fifo-utils TestCostDiagnostics TestLotsAverageCostLines   # missing cost and FX only
```

### 🧱 `test_data_quality_report.py` (80 tests, 16 classes)

Covers `MISSING_PRICE`, `TRANSACTION_IMPLIED`, `VALUED_AT_COST`, `STALE_PRICE`, `MISSING_FX_MARKET`, `MISSING_FX_RATES`
(both groups), `NAV_INCOMPLETE`, `MWRR_NOT_CALCULABLE`, `TRANSFER_SHARE_MISMATCH` and `NON_ISO_CURRENCY`: severity,
affected fields, CTA, count, date range. Empty inputs produce no issues.

| Class or test | Pins |
|---------------|------|
| `test_all_five_codes_can_appear_together`, `test_all_six_codes_can_appear_together` | `MISSING_PRICE`, `STALE_PRICE`, `MISSING_FX_MARKET`, `NAV_INCOMPLETE`, `MWRR_NOT_CALCULABLE` in one report, then the same plus `TRANSACTION_IMPLIED` |
| `TestStalePriceIssue` | The `sync_asset_prices` CTA, the `dataQuality.stalePrice` message contract (count, aligned ids and names), the `carried_forward` status of a stale-only report |
| `TestValuedAtCostIssueCode`, `TestValuedAtCostIssue` | `VALUED_AT_COST` is an `IssueCode`; its shape (`dataQuality.valuedAtCost`, `count`, `as_of_date`, group `valued_at_cost`, `navigate_asset`) |
| `TestTransferShareMismatchIssue` | The info issue and `share_mismatch_warnings` |
| `TestNoTransactionsBeforeFloorIssue` | The builder takes no rows-before-floor input and no `IssueCode` names a floor |
| `TestNonIsoCurrencyIssue`, `TestNonIsoCurrencyAssets` | The values from pairs, held assets and report currency; the key by what the value stands for; the minor unit; values holding a `/`; the filtering of the three `MISSING_FX_*` groups; the raw `missing_fx_pairs`; the place in the order |
| `TestNonIsoCurrencySentences`, `TestReportSentences` | Every literal `message_i18n_key` the builder writes has a sentence in the four UI catalogues |

`MISSING_COST_BASIS`, and the `VALUED_AT_COST` rule as `get_summary` applies it, are tested at service level (below).

### 🗄️ `test_portfolio_service.py`

| Class | Checks, through `get_summary` on a DB-backed portfolio |
|-------|----------------------------------------------------------|
| `TestStalePriceDataQuality` | A provider asset last quoted 10 days ago is flagged once (`last_price_date`, `stale_days`, `sync_asset_prices`), status `carried_forward`. Not flagged: a quote exactly 7 days old, a fresh quote, a manual asset, a position sold before the end date, a trade-priced provider asset. Two brokers → one `StalePriceAsset` |
| `TestValuedAtCostHoldings` | 10 units of an LKR asset received at 3,000 LKR when 1 EUR was 150 LKR stay worth 200 EUR when 1 EUR is 120 LKR: `ESTIMATED_AT_COST`, no `current_price`, `gain_loss` 0, no missing pair |
| `TestValuedAtCostDataQuality` | A provider asset at cost for 20 days raises one `VALUED_AT_COST` with its whole shape, and neither `TRANSACTION_IMPLIED` nor `MISSING_PRICE`. At cost for 5 or 14 days: not listed; 15 days: listed. A manual asset: under none of the three |
| `TestTransferShareMismatchDataQuality` | A same-day transfer between different shares is reported by the summary and by either report builder, carried by the engine result as a share mismatch; equal shares report nothing |

### 💸 `test_portfolio_cost_currency.py`

Rows are inserted directly through the session. The case ids (S4…S7, L2…L4) are the test file's own.

| Case | Checks |
|------|--------|
| `TestCostDiagnostics` S4, S4b | A purchase, or an opening cost, in a currency without rates leaves the cost incomplete and reaches the banner with its pair |
| S5 | An `ADJUSTMENT` adding quantity without cost basis raises `MISSING_COST_BASIS`; the row has no WAC nor P&L |
| S6 | The engine's failures reach `missing_fx_pairs` with the purchase date and only the period's valuation days |
| S7 | 4 units reach a second broker by a `TRANSFER` without cost basis (linked to a −4, or an orphan in-leg): `MISSING_COST_BASIS`; the receiving row has no WAC nor P&L, the sending broker keeps what it paid |
| `TestLotsAverageCostLines` L2 | A purchase that cannot be converted: pair, issue, `DEGRADED`, WAC lines blank until the pool empties |
| L3 | An `ADJUSTMENT` without cost basis: `DEGRADED`, lines blank, one `MISSING_COST_BASIS` for both lines; its control with a cost basis stays `COMPLETE` |
| L4 | S7's linked arrival is the only issue, `MISSING_COST_BASIS`; `DEGRADED`. The orphan in-leg fails the FIFO lots (`TRANSFER_PAIR_MISSING`) and is left to S7 |

The split path's refusal is pinned by
`backend/test_scripts/test_api/test_lots_wac_history.py::TestPortfolioWACSplit::test_forward_split_whose_adjustment_has_no_cost_is_retyped_only_once_the_adjustment_has_one`,
and `NON_ISO_CURRENCY` through the API by `test_portfolio_api.py::TestNonIsoCurrencyDataQuality`.

---

## 🎭 `data-quality-banners.spec.ts` — injected issues

The shared E2E user (`TEST_USER`), seeded data, run in parallel with other specs. Portfolio-wide states would move the
NAV other specs read, so the file serves them by route:

| Helper | Does |
|--------|------|
| `serveDashboardIssues` | Replaces the report's whole issue list (header tests own the count end to end) |
| `injectDashboardIssues` | Appends issues, dropping real ones with the same code, so the row under test is unique |
| `serveMissingFxRates`, `serveStaleFxPairs` | Serve a `MISSING_FX_RATES` issue or `stale_fx_pairs`, kept or dropped after the sync |
| `holdFxSync` | Fakes the FX sync: no provider reached, no rate written, the answer released on demand |
| `stubFxRoutes`, `injectForeignEvent` | No configured routes (`GET /api/v1/fx/providers/routes`); an unconverted `DIVIDEND` (no `original_value`) appended to `POST /api/v1/assets/prices/query` |

It tests the rendering, the request a CTA builds and what the page does with the answer, not whether the engine emits
the issue.

| Block | Test | Checks |
|-------|------|--------|
| Dashboard (grouped) | three load tests | No JS errors, page and `kpi-row` present, no `dashboard-missing-prices-banner` / `dashboard-missing-fx-banner` |
| | grouped rows | One `data-quality-banner`, one row per served issue once expanded |
| | header counts | Info only → no count; ten errors → «10»; errors then warnings, info uncounted |
| | `NAV_INCOMPLETE` | The row shows `2019-03-04` and `2019-03-06` from `message_params` |
| | `MISSING_PRICE` | Two `navigate_asset` links, counted inside the row; a `TRANSACTION_IMPLIED` sibling's link stays in its own row |
| | Sync rates | `EUR-USD`, dates `2022-11-03`…`2023-06-27`: one request `{pairs: ['EUR-USD'], start: '2022-10-27', end: '2023-07-04'}`, CTA disabled and `data-busy` true while held, report reloaded, `fx.rates.synced` with `outcome: 'ok'`, `stillMissing: false` |
| | Sync rates, recent dates | Dates from 30 to 2 days ago: the request ends today |
| | Sync rates, still missing | `stillMissing: true` and a warning toast |
| | `STALE_FX` | One warning row with its pair and enabled button; no stale pair → no row |
| | `STALE_FX` sync | The request starts 47 days ago (a 40-day-old rate, a week of margin) and ends today; `stillStale: true` with a warning toast, or `stillStale: false` and the row goes |
| Asset Detail (flat) | three load tests | No JS errors, no `asset-archived-banner`, no grouped container |
| | `FX_PAIR_MISSING` | No routes + a foreign event: the row and its `add_fx_pair` button |
| | `FX_PAIR_NO_DATA` | A foreign event in a currency with a real route: the row and its `navigate_fx` button. Both FX tests pick a seeded asset (Apple, Microsoft, NVIDIA) |
| FX Detail (flat), `EUR-USD` | two load tests | No JS errors, no grouped container |
| | `RANGE_BEFORE_FIRST_DATA` | `/fx/EUR-USD?start=2000-01-01&end=<today>` shows the issue, its message naming a year |

---

## 💹 `stale-price-banner.spec.ts`

Each test registers a disposable account. The holding uses `mockprov` with `INVALID_TICKER_12345`, the one identifier
the mock refuses a current price for, so it stays stale; the sync the CTA sends is intercepted with a canned answer.

| Test | Checks |
|------|--------|
| Flag and sync | A holding last quoted 10 days ago is `STALE_PRICE` with `sync_asset_prices`; one CTA button, not per-asset links; one item per asset (`start: 'resume'`, `end`: the dashboard end date); the button disabled while the sync runs; then the report reloads and the CTA is enabled again |
| Open lots panel | Opened at `?tab=posizioni&asset={id}`: after **Sync prices** the panel asks `POST /api/v1/portfolio/lots/analysis` again by itself, in the same document (`performance.timeOrigin` unchanged) |

---

## 🔬 `data-quality-real.spec.ts` — no mocks

Each test registers a disposable account that owns the whole dashboard, writes its data through the API and follows the
engine's own issues to the screen. Positions cells are read by column: DataTable's data cells (`td.td-data` in
`frontend/src/lib/components/table/DataTableRow.svelte`) carry `data-column-id`, so the specs read `pnl`, `pnl-percent` and
`pmc` of the row `data-row-id="{asset_id}-{broker_id}"`.

| Test | Checks |
|------|--------|
| E1 — a missing rate is reported, never counted at zero | Cash in a currency with a `MOCKFX` route and no rate: one `MISSING_FX_RATES` (`dates_count: 2`), `wac_per_unit`, `gain_loss`, `gain_loss_percent` `null`, «—» in the cells, the lots panel reports it. **Sync rates** syncs, `stillMissing: false`; figures come back, the row goes, and the open lots panel asks again without a reload |
| E2 — no unknown cost through the split path | A `BUY`, a `SPLIT` and a linked `ADJUSTMENT` saved in Auto. Retyping the event to `PRICE_ADJUSTMENT` is refused (409 `EVENT_SPLIT_ADJUSTMENTS_WITHOUT_COST`, `params` naming split, date and row) and nothing changes; dashboard and broker page (`/brokers/{id}?tab=posizioni`) show figures, no banner nor lots panel reports a missing cost. With a cost of 0 the retype goes through, the event keeps its id |
| E3 — the «Unrealized change» breakdown | `period_unrealized_breakdown` splits the change per asset currency into `asset` and `fx`, adding up to `period_unrealized_gain_loss_delta`; the `kpi-unrealized-delta` tooltip shows those rows (`kpi-unrealized-breakdown-{kind}-{currency}`) in that order, to the cent |
| E4 — the lots panel's own banner syncs its rate | The E1 book on another currency: the lots answer carries `MISSING_FX_RATES`; the lots banner's button syncs through `MOCKFX`, `origin: 'lots-banner'`, `stillMissing: false`; the row goes and the dashboard asks its report again |

FX rates and routes are global, so each FX test reserves one currency per Playwright project, used by no other test,
seed or spec, and deletes the pair's rates and routes before and after.

---

## 🗃️ `data-quality-legacy.spec.ts`

`MISSING_COST_BASIS` from rows an earlier version left behind. A disposable account creates brokers A and B, two manual
EUR assets, a `DEPOSIT` and a `BUY` of 10 units at A for 200 EUR.

The fixture `e2e/fixtures/legacy-cost-rows.ts` then runs `python -m backend.test_scripts.test_db.legacy_cost_rows` (inheriting `TEST_PORT` and
`LIBREFOLIO_TEST_DATA_DIR`): in one transaction it writes a `TRANSFER` pair of 4 units A → B and an `ADJUSTMENT` of 5
units of the second asset at B, no cost basis, and prints their ids as one JSON line. It writes only into the lane's
test database, for brokers `--user-id` owns as `OWNER`.

1. One `MISSING_COST_BASIS` naming both assets, ids ascending, `navigate_asset`, `count: 2`; A keeps 6 units at 20, +60.
2. The banner row has one link per asset, labelled with its name.
3. «—» in `pnl`, `pnl-percent`, `pmc` on both rows at B, figures on A.
4. The lots panel of the transferred asset, opened by the URL, has the same warning; the analysis is `DEGRADED`.
5. The adjusted asset's link opens its page.
6. Broker B's page shows the same «—».
7. A cost of 0 on the `ADJUSTMENT` takes its asset off the warning: average cost 0, P&L 5 × 40, still no P&L %.

The teardown deletes the brokers with `force` (the helper's rows go with them), then the assets and the account.
