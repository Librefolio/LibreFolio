---
title: "TWRR and MWRR Algorithms"
category: "concept"
tags: ["finance", "twrr", "mwrr", "algorithms", "performance"]
related:
  - entities/portfolio-engine
  - entities/portfolio-service
  - concepts/fifo-lot-tracking
  - decisions/mwrr-solver-newton-cap
  - decisions/mwrr-boundary-fix
  - decisions/twrr-day-with-new-money-split-at-the-purchase
  - features/F-054
---

# TWRR and MWRR Algorithms

## Context
As part of Phase 09 (Dashboard), LibreFolio introduces proper financial performance tracking using industry-standard formulas to measure returns.

## Concept
1. **TWRR (Time-Weighted Rate of Return)**:
   - Measures the compound rate of growth of the portfolio.
   - Eliminates the distorting effects of cash inflows and outflows.
   - Used to evaluate the performance of the investment strategy itself.
   - Implemented by breaking the evaluation period into sub-periods based on cash flow events, calculating the return for each sub-period, and geometrically linking them.
   - Sub-periods are days, with one value a day: where in the day the money came in is a rule, not a datum. Since 1.5 the day
     is cut at the purchase, and a day that starts from zero counts from the price paid —
     [[decisions/twrr-day-with-new-money-split-at-the-purchase]].

2. **MWRR (Money-Weighted Rate of Return) / IRR**:
   - Calculates the discount rate that makes the present value of all cash flows equal to the final portfolio value.
   - Accounts for the size and timing of cash flows.
   - Evaluates the user's specific performance (including their timing decisions).
   - Solved in `returns.py` (`d82c0e920`, 2026-10-15): Newton-Raphson, kept only when the present value really vanishes at
     its answer; otherwise Brent on every sign change of a grid of rates. With no verified root the MWRR is `None`; there
     is no cap on the result. Until then it was Newton alone with a cap: [[decisions/mwrr-solver-newton-cap]].
   - The double-counting boundary bug (synthetic `t=0` flow duplicating deposits) was fixed 2026-06-30 — see
     [[decisions/mwrr-boundary-fix]].
   - A period that starts on a data-less day once gave the MWRR a pole; the flows already embedded in the first
     snapshot are now excluded — [[problems/mwrr-pole-dataless-period-start]].

## Source files
| File |
|------|
| `LibreFolio_developer_journal/librefolio/RoadmapV4_UI/phases/phase-09-subplan/plan_financial_algorithms.md` |
| `backend/app/services/financial_math/returns.py` |
