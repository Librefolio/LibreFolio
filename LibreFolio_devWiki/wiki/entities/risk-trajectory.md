---
title: "Risk trajectory — risk and return on every date of the period"
category: entity
type: service
updated: 2026-12-24
tags: [risk, trajectory, rolling, chart, benchmark, layers, frontend, backend, release-1.5]
related:
  - decisions/portfolio-risk-reads-its-own-daily-series
  - concepts/risk-observation-days
  - features/F-115
  - features/F-110
  - features/F-111
  - features/F-112
  - problems/zero-price-failed-the-whole-risk-page
  - sources/release15-trajectory-2026-12
---

# Risk trajectory

## Role

The risk/return chart of L3 (Dashboard, broker page) and of the lab in Asset Global can be read on any date of the period:
a time bar moves the points, each measured on the window of days that ends on that date. The backend sends the whole
tracks in one answer, so moving the bar asks nothing.

## Key interfaces

Four analytics, one per layer, joined by subject and date:

| Layer | Holds | Asked again when |
|---|---|---|
| `trajectory_positions` | volatility, expected return, their two standard errors, the window's return, of assets and benchmark | the window changes |
| `trajectory_ratios` | Sharpe, Sortino, the slope of the line | the rate changes |
| `trajectory_benchmark` | beta, correlation, difference, tracking error, information ratio | the benchmark changes |
| `trajectory_portfolio` | the portfolio's own track, each asset's weight and the cash on every date | a write; also a new rate or benchmark, since the portfolio's measures read them |

A new benchmark asks for every layer: it can change the shared calendar.

- `instants`: the first day, the Fridays of a fixed grid, the last day; at most 160, so a long period takes one Friday every
  few weeks. The grid does not start from the period, so a point computed once does not move the next day.
- `window_days`: 91 to 1 095 calendar days, not sessions; left out, the period's own length between the two limits.
- `absent`: the stretches without a point and why (no full window, too few quotes, a price of zero…). The page never
  guesses a reason. Numbers travel with six decimals.

## Design notes

- **A full window or no point.** An asset appears only once its prices fill the window; prices from before the period are read.
- **The last instant is the page's own figure**: with the window «Period» it equals the period's measure, number for number.
  A test pins it, and it is the check that caught most mistakes.
- **One calendar for the request**, and every window has its own annualization factor. The error bar of an asset's
  volatility counts the asset's **own** sessions, or a crypto in the same request would shorten everybody's bar.
- **One pass, no backend cache.** Preparing the prices is nearly all the cost, so the layers of one request share it.
  Windows are summed afresh, not incrementally: an incremental sum leaves residues where the scalar path finds a zero.
- **The portfolio is not a row of the matrix**: `portfolio_track.py` reads it on its own days. A lost or unknown day costs
  only the windows that hold it.
- **The frontend draws, it does not compute.** Between two instants the point's position, size and line are mixed for the
  animation: a declared exception ([[concepts/backend-only-calculations]]). Every written figure is a published instant's.
- **Fixed axes**: one scale per window over all subjects and dates; only a zoom changes it.
- **On screen, one question at a time**: while a new answer travels the old one stays, faded, with the benchmark **it** was
  measured on. If the new question fails, the tracks of the old one do not stay under the new choices.

*Decided, not built yet*: a mark for stock splits on the time bar.

## Source files

| Role | Path |
|------|------|
| Tracks, instants, windows | `backend/app/services/risk/trajectory.py` |
| The portfolio's track | `backend/app/services/risk/portfolio_track.py` |
| Rolling statistics | `backend/app/services/risk/rolling.py` |
| Layers | `backend/app/services/risk_plugins/trajectory_positions/plugin.py`, `backend/app/services/risk_plugins/trajectory_ratios/plugin.py`, `backend/app/services/risk_plugins/trajectory_benchmark/plugin.py`, `backend/app/services/risk_plugins/trajectory_portfolio/plugin.py` |
| Memory of the tracks | `frontend/src/lib/features/risk/trajectoryStore.svelte.ts`, `frontend/src/lib/features/risk/trajectoryLayers.ts` |
| Chart | `frontend/src/lib/components/charts/scatterTrajectory.ts`, `frontend/src/lib/components/charts/scatterTrajectoryOption.ts` |
| Time bar and section | `frontend/src/lib/components/ui/date/TimeBar.svelte`, `frontend/src/lib/features/risk/levels/L3Trajectory.svelte` |
| User guide | `mkdocs_src/docs/user/dashboard/risk/paid.en.md` |
