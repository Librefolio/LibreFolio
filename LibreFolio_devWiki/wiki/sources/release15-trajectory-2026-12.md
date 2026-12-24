---
title: "Release 1.5 — the portfolio over time: its own daily series, the risk trajectory, the yearly bars"
category: source
source_type: plan
date_ingested: 2026-12-24
original_path: LibreFolio_developer_journal/librefolio/Release_2/Phase_1.5/03_trajectory/
tags: [risk, trajectory, twrr, benchmark, yearly-returns, average-cost, release-1.5]
related:
  - decisions/portfolio-risk-reads-its-own-daily-series
  - decisions/twrr-day-with-new-money-split-at-the-purchase
  - decisions/yearly-returns-over-the-portfolio-life
  - concepts/risk-observation-days
  - entities/risk-trajectory
  - problems/zero-price-failed-the-whole-risk-page
  - decisions/financial-math-single-average-cost
---

# Source: the portfolio over time (release 1.5, folder 03)

## Summary

A request for an animated risk/return chart became a question about the numbers under it. To move the portfolio's point
through time the portfolio needed a series of its own, and building it showed that L3 was measuring another portfolio.

- **Form and decisions** (15–16/12): the time bar, the window, four layers, one calendar. The portfolio is never rebuilt from
  today's assets, except in the what-ifs.
- **The defects under it** (17–23/12): a day with a deposit, a day from zero, the observation days, the value that moves after
  the last quote, a price of zero, the optimizer's annual factor.
- **The bars by year** (22–23/12): their own analytic, over the portfolio's whole life.
- **Average cost of a short position**: the average cost carries units sold beyond those held.

## Decided, not built yet

- The return, ROI and MWRR of the day a portfolio or a broker is emptied.
- The debt of an open short position in values, rows, pies and risk.
- A comparison with a benchmark that keeps every day around an asset sold inside the period; a mark for splits on the time bar.

## What the code says differently from the plan

The plan still lists the yearly bars as work to do; they are built. It planned to remove `asset_set_risk_return`; it stays, as
the lab's fallback. The rule on the exposure base of a short position is approved and has no code: such a day is «not known».

## Source files

| Role | Path |
|------|------|
| The plan | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.5/03_trajectory/plan-phase1.5Trajectory.prompt.md` |
| Form, decisions, mockup | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.5/03_trajectory/TJ-01-forma-decisioni-mockup.md` |
| Short positions | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.5/03_trajectory/plan-phase1.5ShortDebt.prompt.md` |
| Result, backend | `backend/app/services/risk/trajectory.py`, `backend/app/services/financial_math/portfolio/perimeter_returns.py` |
