---
title: "Risk measures the portfolio on its own daily series, never on one rebuilt from today's holdings"
category: decision
status: resolved
date: 2026-12-15
tags: [risk, portfolio, twrr, perimeter, historical, composition, trajectory, financial-math, ai-export, release-1.5]
related:
  - decisions/l3-reads-current-composition
  - decisions/twrr-day-with-new-money-split-at-the-purchase
  - decisions/yearly-returns-over-the-portfolio-life
  - concepts/risk-observation-days
  - entities/risk-trajectory
  - entities/portfolio-engine
  - features/F-110
  - features/F-111
  - sources/release15-trajectory-2026-12
---

# Decision: the portfolio is a series of its own

## Context

Until 1.4 two roads led to «the portfolio's returns»:

| | Road 1: the portfolio's own series | Road 2: rebuilt from the assets |
|---|---|---|
| How | each day's value, less that day's deposits and withdrawals, over the day before | today's weights placed at the start of the period and run on the assets' prices |
| Answers | «how did the portfolio I had do?» | «how would today's portfolio have done?» |
| Read by (1.4) | the Dashboard's TWRR; L1 (volatility, VaR, drawdowns) | all of L3 ([[decisions/l3-reads-current-composition]]), risk contribution, the what-ifs, and the whole page of a slice of assets |

Two figures on one page could then speak of two different portfolios.

## Options considered

1. **Keep road 2 for L3** (the choice of 18/09/2026, made because on the test data road 1 gave a correlation near zero).
   Rejected: that near-zero was mostly the invented movements of the test set, and part of it two defects of the series,
   now fixed ([[decisions/twrr-day-with-new-money-split-at-the-purchase]], [[concepts/risk-observation-days]]).
2. **Road 1 only in the moving chart.** Rejected: the table under the chart would show other numbers than the chart.
3. **Road 1 for every measure of what the portfolio did** (chosen, the developer, 15–16/12/2026), in shared functions,
   even where it meant touching more than the chart.

## Decision

- **Historical measures read `perimeter_returns`**: one function gives the unrounded daily returns of a perimeter — the
  whole portfolio, a broker, or a slice of assets — from one engine run, in steps, over any range of dates.
- **«What if» stays on today's weights** (the developer, 16/12): price and rate shocks, the replay of a crisis, the
  simulation and the risk contribution are questions about what is held now. A past crisis can be older than the portfolio.
- **AI Export reads the real history too**, beside today's holdings, each under its own name.

### A slice of assets

- Every purchase, sale, income and cost of the slice's assets is money in or out (`position_money.py`); a coupon or a
  dividend leaves the slice as collected money, so it is the slice's gain.
- A cost belongs to the slice when it names one of its assets, directly or through the movement it is linked to. A cost
  that names no asset stays out, and so does cash: **a slice of «all the assets» is not the portfolio.**
- Assets sold during the period are in the series; weights, contribution and what-ifs keep only what is held today.
- **«Not known» is a state** (`PerimeterState.UNKNOWN`), not a zero: an asset held without a value, a missing rate, an open
  short position. That day has no return and the measures that hold it are undefined.
- Only the API can ask for a slice today: no page does.

## Consequences

- L3's figures, betas, correlations and the comparison with a benchmark moved for portfolios that traded in the period.
- The lots' own performance series (`build_performance_history`) was removed: no answer read it, it left coupons,
  dividends and costs out, and it read a reward as money paid in. A slice made from it would not have added up to the
  portfolio.
- An annualization factor belongs to the series it annualizes. The optimizer used the portfolio's factor on the assets'
  returns and was wrong whenever the two calendars differed (`29faaf8b4`).
- **Known limit**: the comparison with a benchmark pairs the two series on the days they share. A few days can still be
  lost, for instance when an asset quoted at the weekend was sold inside the period.
- *Decided, not built yet*: the day a portfolio is emptied has a return, and so have its ROI and MWRR; the debt of an open
  short position counts in the value. Today `period_twrr_series` gives None at a value of zero or below.

Source: [[sources/release15-trajectory-2026-12]]. See also [[concepts/risk-observation-days]].

## Source files

| Role | Path |
|------|------|
| The series of a perimeter | `backend/app/services/financial_math/portfolio/perimeter_returns.py` |
| The money each position moved | `backend/app/services/financial_math/portfolio/position_money.py` |
| Weights on a list of dates | `backend/app/services/financial_math/portfolio/weights_on_dates.py` |
| Risk returns of the portfolio | `backend/app/services/risk/results.py` (`portfolio_twrr_returns`) |
| Scope and held history | `backend/app/services/risk/scope.py` |
| Developer page | `mkdocs_src/docs/developer/backend/financial_math/portfolio_outputs.md` |
