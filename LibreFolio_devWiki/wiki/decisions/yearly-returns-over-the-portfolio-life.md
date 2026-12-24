---
title: "Return by calendar year: the portfolio's whole life leads the axis, a benchmark is measured inside it"
category: decision
status: resolved
date: 2026-12-23
tags: [risk, yearly-returns, benchmark, dashboard, brokers, release-1.5]
related:
  - features/F-115
  - decisions/portfolio-risk-reads-its-own-daily-series
  - concepts/risk-observation-days
  - features/F-111
  - features/F-114
  - sources/release15-trajectory-2026-12
---

# Decision: the yearly bars do not follow the period

## Context

The first version of the bars took the portfolio's years from the pairs of the comparison with the **chosen** benchmark,
inside the page's period. A benchmark born in 2023 erased the portfolio's 2021 and 2022; changing benchmark changed the
portfolio's bars; without a benchmark there was no chart. The developer asked for the whole life of the portfolio, with a
benchmark's bar missing in the years it did not exist.

## Decision

An analytic of its own, `yearly_returns` (portfolio scope, historical), for a list of benchmarks:

- **The portfolio's life leads the axis**, from the first day it was worth something, whatever the period. The request's
  dates only help find the engine run already in memory. The portfolio is there without any benchmark.
- **Each benchmark is read alone**, on its own prices in the page's currency: no bar in the years without prices, and it ends
  at its last price. A price that stopped is not carried on as 0 %.
- **In a year the portfolio's bar is not whole, the benchmark is cut to the same stretch.** The developer chose this over
  «each on its own calendar» for the first year («it is more honest»): a portfolio born in October beside a benchmark's
  whole year shows a defeat that never happened. A hole in the middle of a year cuts nothing. The opposite does not hold:
  a benchmark born mid-year leaves the portfolio's bar whole, and is starred itself.
- **A loss of everything is a bar of −100 %**, and the next years restart: the chart never becomes unavailable for it.
- **No minimum of observations**: a compounded return is a fact, not a statistic (`min_observations = 1`).
- A year holding a day of unknown value has no bar.

## Consequences

- `comparison` no longer carries `calendar_years`. That field was never in a released version, so no breaking change.
- A bar equals the page's figure for a period that starts on 31 December of the year before. From 1 January it differs by
  that day's return, because a period opens on the close of its first day.
- The bars have a memory of their own, by perimeter and currency: neither period, nor rate, nor chosen benchmark asks for
  them again. `include_portfolio: false` lets a badge add one benchmark without recomputing the portfolio, the costly part.
- *Decided, not built yet*: a return of its own for the day a broker is emptied. Today the daily series gives that day none, so
  the last bar can miss what it made, and shows it only if money comes back later.

Source: [[sources/release15-trajectory-2026-12]]. See also [[concepts/risk-observation-days]].

## Source files

| Role | Path |
|------|------|
| The analytic | `backend/app/services/risk_plugins/yearly_returns/plugin.py` |
| The readings (life, spans, benchmark windows) | `backend/app/services/risk/yearly.py` |
| The rule of a year | `backend/app/services/risk/metrics.py` (`calendar_year_returns`) |
| The bars | `frontend/src/lib/features/risk/levels/L3BenchmarkBars.svelte` |
| Their state | `frontend/src/lib/features/risk/levels/l3YearlyBarsState.svelte.ts` |
| Tests | `backend/test_scripts/test_services/test_risk_yearly_returns.py` |
