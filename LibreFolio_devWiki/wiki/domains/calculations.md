---
title: "Domain: CALCULATIONS"
category: domain
features: [F-056, F-057, F-058, F-107, F-108, F-110, F-115, F-116]
status: stable
mkdocs: null
---
# Domain: CALCULATIONS

> The financial arithmetic engine — FIFO cost matching, cross-currency triangulation, and return-on-investment computation, all running in the backend so the frontend is always just displaying results.

## What it does

Every number that matters in a portfolio tracker — cost basis, unrealized gain, realized gain, return percentage — is computed here, in the backend, on demand, without being persisted. This is a deliberate architectural choice: financial calculations that depend on mutable inputs (transaction history, exchange rates, current prices) must be recomputed when those inputs change, not read from a stale cache.

FIFO at Runtime (F-056) is the core algorithm. Given a chronologically ordered list of transactions for an asset, FIFO maintains a queue of open lots (each lot has a quantity and a cost basis from a BUY or equivalent transaction). When a SELL occurs, it consumes lots from the front of the queue, computing realized gain as the difference between sale proceeds and the consumed lots' cost basis. The remaining open lots form the unrealized position. This runs in O(N) per asset per query — fast enough for real-time response at the scale of individual portfolios.

Currency Conversion (F-057) uses the triangulation graph built by the FX domain. When converting GBP→CHF and no direct pair exists, the system traverses the configured-pairs graph to find a path (e.g., GBP→EUR→CHF) and chains the rate multiplications. The `BackwardFillInfo` mechanism handles missing rates on non-trading days: the system returns the most recent prior rate and annotates the response so the frontend can display a "rate from {date}" notice.

ROI Calculations (F-058) implement **TWRR** (Time-Weighted Rate of Return) and **MWRR** (Money-Weighted Rate of Return / XIRR via Newton-Raphson) — see [[concepts/twrr-mwrr-algorithms]]. The FIFO/WAC engine provides the realized/unrealized breakdown and cash-flow timing; the ROI layer (`financial_math/returns.py`, `roi_utils.py` until 2026-10-12) aggregates these into the two headline percentage figures shown on the Dashboard KPI cards.

Since 2026-10-12 every one of these calculations has one home, `backend/app/services/financial_math/` — average cost,
native cash, returns, valuation, price marks, Yield on Cost, the FIFO engine, the portfolio engine and the lots math
([[decisions/financial-math-one-home]]). Cash held in a foreign currency is revalued every day from one native-cash
ledger ([[decisions/native-cash-daily-revaluation]]).

## Feature cluster

| Code | Feature | Layer | Role in domain | Status |
|------|---------|-------|----------------|--------|
| [[F-056]] | FIFO at Runtime (on-demand cost basis) | backend | core — lot matching, realized/unrealized P&L computation | documented |
| [[F-057]] | Currency Conversion (triangulation via FX graph) | backend | core — multi-hop cross-currency conversion | implemented |
| [[F-058]] | ROI Calculations (TWRR + MWRR) | backend | core — portfolio return percentage computation | documented |
| [[F-107]] | PAC allocator (a Tool: SCIP search, exact Decimal replay) | fullstack | plans purchases toward target weights; the frontend only builds the scenario and shows the result | documented |
| [[F-108]] | Portfolio Rebalancer (a Tool on the same planner engine, with held positions) | fullstack | plans the buys, and since 1.5 the sales with their taxes, that bring a held portfolio back towards its targets | documented |
| [[F-110]] | Risk engine (analytic plugins over prepared series; QuantLib and riskfolio-lib in spawned processes) | backend | computes every risk figure the Risk tabs and the Lab show | documented |

## Architecture at a glance

```mermaid
graph TD
    TxDB[(Transaction table<br/>F-046, ordered by date)] --> FIFO[F-056 FIFO Engine<br/>financial_math/fifo/]
    FIFO -->|open lots| UnrealizedPos[Unrealized position<br/>qty × current_price − cost_basis]
    FIFO -->|closed lots| RealizedGain[Realized gain<br/>per sell transaction]

    PriceDB[(PriceHistory table<br/>F-030)] --> CurrentPrice[Current price<br/>asset_current_fetch cache]
    CurrentPrice --> UnrealizedPos

    FXRateDB[(FxRate table<br/>F-017, one/day)] --> ConvGraph[F-057 Conversion Graph<br/>directed graph traversal]
    FXPairs[(FxConversionRoute)] --> ConvGraph
    ConvGraph -->|chain: GBP→EUR→CHF| ConvertedValue[Converted amount<br/>+ BackwardFillInfo if missing]

    UnrealizedPos --> ConvertedValue
    RealizedGain --> ROI[F-058 ROI Calculations<br/>TWRR + MWRR, implemented]
    ConvertedValue --> DashAPI[Portfolio Report API<br/>F-054]
    ROI --> DashAPI
```

## Key decisions that shaped this domain

- [[decisions/fifo-runtime-decision]] — FIFO lots are **never persisted**. The decision record covers the analysis of the alternative (caching lots in the DB): rejected because retroactive transaction edits (fixing a BRIM import error) would require cascading invalidation across cached lot states. Runtime recalculation is simpler and correct by construction.
- **Backend-only calculations** (see [[concepts/backend-only-calculations]]) — all F-056, F-057, F-058 logic lives exclusively in the backend. The frontend receives pre-computed values (NAV in user currency, P&L numbers, ROI percentages) and renders them. This prevents divergence between the display and the truth, and allows any future client (mobile app, API consumer) to get consistent results.
- **FIFO first, LIFO beside it since 1.4** — Phase 7 shipped FIFO only and deferred LIFO, PMC (average cost) and SelectID to
  [[F-081]]. FIFO and LIFO now come in one request; only a saved preference and SelectID stay deferred. The two notes below say
  when each part arrived.
  *2026-11-07 lint: the average purchase cost (WAC, the PMC/PRU of the UI) is now computed and shown everywhere by one
  function, `backend/app/services/financial_math/average_cost.py` ([[decisions/financial-math-single-average-cost]]);
  what stays deferred is the user's choice of a fiscal sale method, [[F-081]] (`planned`).*
  *2026-12-10 (1.4 ingest): the lots analysis matches in FIFO and in LIFO in one request and the panel switches
  between them ([[decisions/lots-fifo-and-lifo-one-request]]); F-081 is `documented`, a saved preference and SelectID
  stay backlog.*
- [[decisions/financial-math-one-home]] — one home for every financial calculation, moved by renames first and a cut second, guarded by an AST test (2026-10-12).
- [[decisions/native-cash-daily-revaluation]] — foreign cash revalued every day; its exchange result is a return, never capital (2026-10-12).
- [[decisions/pac-scip-searches-exact-replay-certifies]] and [[decisions/pac-lexicographic-fixed-l2-objective]] — the
  PAC allocator ([[F-107]]) searches with SCIP, certifies every number by an exact replay, and optimises a
  fixed-reference L2 before anything else; it keeps its own exact engine in `services/pac_allocator/`. *Since 1.4
  (project 67) the objective is [[decisions/planner-one-score-objective]], shared with the Portfolio Rebalancer
  ([[F-108]]); the lexicographic decision is superseded. 2026-12-04.*
- [[decisions/rebalancer-invest-and-sell-taxes-in-the-plan]] — the tax on sales belongs to the plan: foreign withholding,
  offset by scope and basket, domestic rate, in `financial_math/taxes.py` (release 1.5).

**Release 1.5, in preparation**

- Returns: [[decisions/twrr-day-with-new-money-split-at-the-purchase]] (a day with a deposit is cut at the purchase).
- Risk: [[decisions/portfolio-risk-reads-its-own-daily-series]], [[concepts/risk-observation-days]],
  [[entities/risk-trajectory]], [[decisions/yearly-returns-over-the-portfolio-life]].
- Bonds: [[entities/coupon-calendar]].
- The planner behind [[F-107]] and [[F-108]]: [[decisions/pac-cash-as-a-target]],
  [[decisions/planner-compact-exposures-and-size-limits]], [[decisions/planner-pause-between-search-rounds]],
  [[problems/scip-false-proof-three-causes]], [[problems/planner-limit-cut-plan-kept-useless-moves]].
- What may stay in the browser: the list in [[concepts/backend-only-calculations]].

## Known problems / limitations

No open problems in F-056, F-057 or F-058: they are implemented and correct. The FX conversion handles missing rates via `BackwardFillInfo` (returns the most recent prior rate with annotation). F-058 (TWRR/MWRR) is fully wired into the Dashboard via the unified `/portfolio/report` endpoint (see [[concepts/portfolio-report-unified]]). Open in the portfolio engine: a day on which only a security's exchange rate moves is not re-valued ([[problems/dirty-days-ignore-fx-only-moves]]).
*2026-11-07 lint: no longer open — that problem is `resolved`: cash by lot 41 (`23cbffea9`, 2026-10-11), securities by
workstream J lot CP-6 (2026-10-16).*

> *Corrected 2026-10-12:* the diagram and the «Source files» table placed the FIFO engine in
> `transaction_service.py`. It was `services/fifo_lot_engine.py` from 2026-07-16 (`a711d39f7`) and is
> `financial_math/fifo/` since 2026-10-12 ([[entities/fifo-lot-engine]]).

## What comes next

- [[F-081]] Fiscal Sale Method — allow users to choose FIFO / LIFO / PMC / SelectID per fiscal jurisdiction. This will be an additive change to F-056, not a rewrite. *1.4: FIFO and LIFO shipped (project 69); a saved preference and SelectID remain.*
- [[F-091]] Multi-Worker Cache Server — if the deployment model moves to multiple hosts, the in-process cache (currently `theine` per-process) would need a Redis backend. The abstraction in `utils/runtime/cache.py` (`cache_utils.py` until 2026-10-12) makes this a provider-swap change.

## Where this comes from

- Release 1.4: [[sources/release14-rewards-lifo-global-view-2026-11]] (rewards at their value, lots in LIFO).
- Release 1.5: [[sources/release-1.5-planner-2026-12]], [[sources/release15-trajectory-2026-12]], [[sources/release15-duplicates-2026-12]].

## Source files

| Role | Path |
|------|------|
| FIFO engine | `backend/app/services/financial_math/fifo/engine.py` |
| Financial math layer (rule and module map) | `backend/app/services/financial_math/__init__.py` |
| Average cost (WAC) | `backend/app/services/financial_math/average_cost.py` |
| Native cash (since 2026-10-11) | `backend/app/services/financial_math/native_cash.py` |
| Currency conversion | `backend/app/services/fx/conversion.py` |
| FX conversion API | `backend/app/api/v1/fx/currencies.py` |
| ROI utilities (TWRR/MWRR) | `backend/app/services/financial_math/returns.py` |
| PAC allocator engine | `backend/app/services/pac_allocator/planner.py` |
| DB models (Transaction, FxRate, FxConversionRoute) | `backend/app/db/models/` |
| Currency graph store (frontend) | `frontend/src/lib/stores/currencyGraphStore.ts` |
| FIFO decision | `LibreFolio_devWiki/wiki/decisions/fifo-runtime-decision.md` |
