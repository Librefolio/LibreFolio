---
title: "Unbounded FX backward-fill turns interior gaps into silent stale rates"
category: problem
status: accepted
date: 2026-10-06
tags: [backend, fx, data-quality, silent-failure, dashboard, risk, accepted, backward-fill]
related: [problems/zero-purchase-cost-foreign-asset-paid-in-report-currency, decisions/financial-math-single-average-cost, decisions/manual-fx-sentinel, concepts/daily-point-policy, problems/fx-multi-route-no-fallback, features/F-017, features/F-057, sources/phase00-fx-dashboard-sync-2026-10, problems/stale-price-banner-never-emitted]
---

# Problem: unbounded FX backward-fill turns interior gaps into silent stale rates

> The page promised by decision **D6** of the FX-in-Dashboard plan (§11) and never written; filed on 2026-10-09 as
> backlog item **N-9**. Status `accepted`: the behaviour is a deliberate trade-off, not a fix that is pending — but
> its consequence on the Dashboard is invisible, and that is what this page is for.

> **Update (2026-11-07 lint) — half of it is now visible.** Since `962810da1` (2026-10-25, «D-P4 cure B») the
> engine's rate map (`AskedDayRates`) keeps the date of the stored row it reads; `DailyStateBuilder._stale_fx_pair()`
> records, per day, the pairs that value a security from a row older than `STALE_PRICE_THRESHOLD_DAYS`; the report
> publishes those of the **valuation day** as `data_quality.stale_fx_pairs` (row date and age), and the Dashboard
> turns them into a `STALE_FX` banner issue (`frontend/src/lib/features/dashboard/staleFxIssue.ts`). So a pair whose
> last stored rate is old is now reported. An **interior** hole of a past period is still filled silently — the
> report reads only the valuation day — which is why the status stays `accepted`. The tables below describe the code
> of 2026-10-09.
>
> **Update (1.4):** the lots analysis shows the same out-of-date rate notice as the Dashboard, and the Yield on Cost
> tooltip marks the old rate (`981f4c1f4`, `0e61f5de5`, «one stale-rate rule, one missing-pairs list»). An interior
> hole is still filled silently: status stays `accepted`.
>
> **CP-11 (lane 63, 11/11/2026), what it covers and what it does not:** a *gap* — no stored rate on or before the day —
> excludes the amount and warns, never forward-fills (the behaviour of the report aggregates, now the rule for every
> caller, with structured `fx_issues`); a *stale* rate warns wherever the engine's valuation-day `stale_fx_pairs` is
> read (lots, Yield on Cost: the commits above), with **no limit** on its age — the developer confirmed «warning yes,
> limit no». The interior hole of a past period, this page's case, is not touched by CP-11 —
> [[decisions/fx-gap-exclude-and-warn-fx-issues]].

## Symptom

A pair whose stored history has a hole in the middle converts every day of the hole with the **last rate before
it**, however old. Nothing on the Dashboard says so: no data-quality banner, no badge, no warning in the report.

The case D6 is about is a hole the fix itself creates. A pair synced only for a recent period has no rate before
its first stored day, so an older transaction raises `MISSING_FX_RATES` ("NAV incomplete"). The banner's Sync
fetches that date ±7 days — an island of rates before the stored series. Every day between the island's end and
the first stored rate was *missing* before the sync (reported, although only for periods reaching back there);
after it, the same days are *filled* from the island's last rate and nothing reports them.

## Root cause

`convert_bulk()` (`backend/app/services/fx/conversion.py`) is the one conversion path of the backend. Its docstring says
it plainly (`:1247` then, `:165` today): *"unlimited backward-fill: if rate for exact date is not found, uses the most recent rate
available (no time limit)"*. For each conversion it does `bisect_right(pair_dates, date)` and takes the rate at
`pos - 1` (`:1384-1385` then, `:276` today):

| Requested date | Result |
|---|---|
| on or after a stored rate, any distance | that rate, `backward_fill_applied = rate_date < date` |
| before the first stored rate (`pos == 0`) | `RateNotFoundError`, or `None` plus an error string with `raise_on_error=False` |
| after the last stored rate | the last rate, same as an interior gap |

The function does return what a caller needs to notice: each result is `(Currency, rate_date, backward_fill_applied)`,
and a `logger.debug("backward_fill_applied", days_back=…)` records the distance. There is **no maximum age** and no
warning above debug level. Whether staleness becomes visible therefore depends entirely on the caller:

| Caller | What it does with `rate_date` / the flag | Stale FX visible? |
|---|---|---|
| Portfolio engine, `PortfolioCalculationEngine._preload_fx_rates()` (`financial_math/portfolio/engine.py`, called from `calculate()`) — every NAV, P&L and Dashboard figure | keeps only the converted amount in `fx_rate_map`; date and flag are **discarded** | **no** |
| Series preparation for Risk and Signals (`market_series.py:377`) | counts a point as carried-forward FX when `valuation_date − fx_rate_date > STALE_PRICE_THRESHOLD_DAYS` (7, `data_quality_thresholds.py:14`) → `DataQualityReport.carried_forward_fx_points/pairs` (`schemas/portfolio.py:230-232`), surfaced by `risk/service.py:1379` and `signal_service.py:627` (today `risk/data_quality.py` and `signals/execution.py`) | yes, above 7 days |
| `POST /fx/currencies/convert` (`api/v1/fx.py:524` then; `api/v1/fx/currencies.py` today) | returns `BackwardFillInfo` with `days_back` | yes, to the API caller |
| Engine price marks (`DailyStateBuilder._market_value_for()`, `financial_math/portfolio/daily_state.py`) | `is_stale = days_back > STALE_PRICE_THRESHOLD_DAYS` (7) — for **prices**, not FX | n/a |

So the same rate is "stale" in Risk and Signals and "fine" on the Dashboard. `MISSING_FX_RATES` fires only when no
earlier rate exists at all — and because conversion and data quality share `convert_bulk`, the moment one older
rate exists, an interior gap stops being reported.

## A worked example (generic numbers)

EUR/USD is stored only from 2026-01-10. A transaction on 2025-06-15 has no rate on or before its date, so the
Dashboard raises `MISSING_FX_RATES`. The banner's Sync fetches 2025-06-08 … 2025-06-22 (first date − 7 to last
date + 7, capped at today: `frontend/src/lib/utils/sync/syncRange.ts`, `SYNC_MARGIN_DAYS = 7`). From then on:

- the issue is gone — the transaction now has a rate;
- 2025-06-23 … 2026-01-09 (~200 days), *missing* before the sync, convert at the 2025-06-22 rate;
- the engine values NAV on those days with it, and no banner appears;
- only Risk and Signals list the pair in `carried_forward_fx_pairs`.

Any other interior hole behaves the same way: a pair stored up to some date and again from a later one fills the
whole hole with the rate before it.

## Why it was accepted (D6, 2026-10-06)

Plan `plan-phase00FxDashboardSync.prompt.md` (§ D6, ~lines 306-319, summary at ~61-64):

- **A — chosen**: the banner syncs only ±7 days around the missing dates. New pairs no longer get holes, because
  decision **D1** of the same plan makes a pair created with a real provider sync its whole history (`start = 'min'`
  in `frontend/src/lib/services/fxCreationSync.ts`). Old pairs synced piecemeal before the fix are repaired once,
  by hand: FX → MAX → Sync all. A CHANGELOG note says so.
- **B — rejected**: the banner's Sync runs to today. It closes the hole in one go, but re-downloads and rewrites
  the whole series from `date_from − 7`, because the provider is treated as the authority
  (`mkdocs_src/docs/user/fx/sync.en.md`).
- **C — not chosen**: treat stale FX the way `STALE_PRICE` treats prices ([[problems/stale-price-banner-never-emitted]]). Separate backend work; the developer chose
  A and nothing was deferred (alignment of 2026-10-09) — this page is the only trace it leaves.

The same backward-fill is what makes weekends and bank holidays convert at all (a central bank publishes no rate on
those days), so "no backward-fill" is not an option; the open question is only the **bound** and the **report**.

## What a real fix would need (not decided)

- carry `rate_date` (or `days_back`) into the engine's `fx_rate_map` instead of the bare amount;
- a Dashboard data-quality issue for FX carried forward beyond `STALE_PRICE_THRESHOLD_DAYS`, the rule Risk and
  Signals already apply;
- optionally a maximum age in `convert_bulk` beyond which a conversion is "missing", not "filled" — which would
  change `MISSING_FX_RATES` and the cost-basis paths that rely on it
  ([[problems/zero-purchase-cost-foreign-asset-paid-in-report-currency]],
  [[decisions/financial-math-single-average-cost]]).

## Prevention

- When a figure looks wrong for a foreign-currency position, check the pair's history for holes before suspecting
  the engine: the Dashboard will not tell you.
- Anyone touching `_preload_fx_rates()` should know it throws away the only staleness signal the FX service gives.
- A new FX pair should be created through the creation service, which fetches the full history.

## Impact

Silent: NAV, P&L and allocation of positions in a currency whose history has holes can use rates months or years
old. Affects mainly pairs synced range-by-range before 2026-10-06. No data is lost; a full "sync MAX" of the pair
repairs it.

## Source files

| Role | Path |
|------|------|
| `convert_bulk()` — unlimited backward-fill, flag and debug log | `backend/app/services/fx/conversion.py` |
| Engine FX preload — discarded date and flag until `962810da1` | `backend/app/services/financial_math/portfolio/engine.py` |
| Stale FX pairs per day (`_stale_fx_pair`) since `962810da1` | `backend/app/services/financial_math/portfolio/daily_state.py` |
| `stale_fx_pairs` of the valuation day | `backend/app/services/financial_math/portfolio/data_quality.py` |
| Dashboard `STALE_FX` issue | `frontend/src/lib/features/dashboard/staleFxIssue.ts` |
| Carried-forward FX count for Risk and Signals | `backend/app/services/market_series.py` |
| Staleness threshold (7 days) | `backend/app/services/platform/data_quality_thresholds.py` |
| `DataQualityReport.carried_forward_fx_*`, `MISSING_FX_RATES` | `backend/app/schemas/portfolio/` |
| Risk surfacing of carried-forward pairs | `backend/app/services/risk/data_quality.py` |
| `POST /fx/currencies/convert` with `BackwardFillInfo` | `backend/app/api/v1/fx/currencies.py` |
| Banner sync range (±7 days, capped at today) | `frontend/src/lib/utils/sync/syncRange.ts` |
| Full history on pair creation (D1) | `frontend/src/lib/services/fxCreationSync.ts` |
| User doc: provider as the authority on sync | `mkdocs_src/docs/user/fx/sync.en.md` |
| Plan, decisions D1-D7 and §11 | `LibreFolio_developer_journal/librefolio/Release_2/phases/Phase_1.1-1.2/28_fxDashboardSync/plan-phase00FxDashboardSync.prompt.md` |
| Backlog item N-9 | `LibreFolio_developer_journal/librefolio/Release_2/phases/Phase_1.1-1.2/38_postReleaseBacklog/README.md` |
