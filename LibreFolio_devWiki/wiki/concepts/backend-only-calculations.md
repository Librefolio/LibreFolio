---
title: "Backend-Only Calculations Rule"
category: concept
tags: [architecture, backend, frontend, calculations]
related_features: [F-056, F-057, F-058]
related: [decisions/financial-math-one-home, entities/risk-trajectory, entities/coupon-calendar, sources/release15-duplicates-2026-12, decisions/signal-backend-plugin-architecture]
---

# Concept: Backend-Only Calculations

## Definition
All financial calculations in LibreFolio are performed exclusively in the backend. The frontend is pure presentation — it receives pre-computed results via API.

## Scope
- FIFO cost basis ([[F-056]])
- Currency conversion ([[F-057]])
- ROI, DW-ROI ([[F-058]])
- Portfolio valuation, totals, gain/loss
- Any aggregate across multiple assets or time periods
- Allocation plans of the PAC allocator Tool ([[features/F-107]]): the backend searches (SCIP) and an exact Decimal replay referees every
  number; booked amounts round against the plan ([[decisions/pac-rounding-against-the-plan]]). Every Tool computes
  on the backend, in a process of its own, from an explicit scenario ([[features/F-106]],
  [[decisions/tool-calculation-without-authority]])

**Exception**: the Signal Library ([[F-037]]) computes technical indicators (EMA, RSI, MACD) in the frontend on raw price series received from the API. This is intentional — signals are display-layer transformations, not financial calculations affecting stored data.

> *2026-11-07 lint:* this exception is superseded. Since the signal platform ([[decisions/signal-backend-plugin-architecture]],
> 2026-07-23) indicators are computed by backend `SignalPlugin`s (`backend/app/services/signal_plugins/`); the frontend
> keeps only comparison signals, synthetic benchmarks and Measure. The rule itself was then amended twice: every
> financial calculation has one home, `backend/app/services/financial_math/` ([[decisions/financial-math-one-home]],
> rule 6: «interactive measures are the declared exception»), and small sums or multiplications (a form convenience, a
> chart adapter) may live in the frontend in one shared helper (developer decision 25/10/2026, `CLAUDE.md` «Key
> Architectural Decisions» 1).

## The pole star (the developer, 16/12/2026)

> A calculation stays in the frontend only if the user sees it change in real time while typing or choosing. If it waits
> for the backend's data anyway, it belongs to the backend.

The question is no longer «is it small?» but «who is waiting for it?». Two cases side by side: the footer of the Lots table
sums the rows the user selects or filters, so it stays in the browser; the row of a group of rewards has fixed variants, so it
comes from the backend.

- **An exception is declared twice**: with a `@financial-math-exception` note where it lives, and in the list of rule 6 of
  `.claude/rules/financial-math.md`. It is a small sum or product in a shared helper, never copied.
- Declared in 1.5:
  - the value proposed for an event created from an income ([[entities/coupon-calendar]]);
  - the value of a position on the Assets step of the Rebalancer ([[features/F-108]]), quantity × price ÷ quote base while the
    reader types either: `positionValue.ts`, which calls the transaction form's own product instead of writing a second one. No
    conversion: a value in another currency is the backend's;
  - the tooltip of a currency conversion pair: the implied rate from the two amounts typed, and its spread from the market;
  - the flows of a chart grouped by week, month or year, at the resolution the zoom chooses;
  - the drawing between two dates of the risk chart ([[entities/risk-trajectory]]), where every written figure stays the backend's.
- What the rule is for: the hunt for duplicates found the lots' average cost recomputed in the browser with other rules than
  the backend ([[sources/release15-duplicates-2026-12]]).

## Why
- Single source of truth — no risk of frontend and backend computing different numbers
- Auditable and testable in isolation
- Simplifies frontend — no financial logic to maintain or sync
- Backend can optimize queries (e.g. batch FIFO over multiple assets)

## Source
`LibreFolio_developer_journal/librefolio/knowledge_base/00_project_overview.md` — "Calcoli solo nel Backend"

## Source files

| Role | Path |
|------|------|
| Financial math — the one home (FIFO, average cost, returns, portfolio engine) | `backend/app/services/financial_math/` |
| Transaction service | `backend/app/services/transactions/transaction_service.py` |
| Backend signal plugins | `backend/app/services/signal_plugins/` |
| Asset service (sync, caching) | `backend/app/services/assets/` |
| FX service (conversion graph) | `backend/app/services/fx/conversion.py` |
| API schemas | `backend/app/schemas/` |
| The rule and the list of exceptions | `.claude/rules/financial-math.md` |
| Declared exceptions of 1.5 | `frontend/src/lib/features/transactions/events/eventValue.ts`, `frontend/src/lib/features/tools/pac-allocator/planner/positionValue.ts`, `frontend/src/lib/features/fx/fxConversionHelper.ts`, `frontend/src/lib/components/charts/timeSeriesAggregation.ts`, `frontend/src/lib/components/charts/scatterTrajectory.ts` |
| The gate: a financial formula outside the list fails | `frontend/src/financialMathExceptions.gate.test.ts` |
