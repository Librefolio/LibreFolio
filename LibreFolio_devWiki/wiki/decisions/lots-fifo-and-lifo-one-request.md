---
title: "Lots in FIFO and LIFO: both methods from one load, one replay engine, the panel chooses"
category: decision
status: resolved
date: 2026-11-11
tags: [lots, fifo, lifo, lots-analysis, tax, italy, api, breaking-change, project-69, release-1.4]
related:
  - features/F-081
  - entities/fifo-lot-engine
  - entities/lots-analysis-service
  - decisions/fifo-runtime-decision
  - decisions/fifo-v4-engine-architecture
  - problems/lots-failed-when-a-transfer-crossed-the-broker-scope
  - decisions/transfer-auto-cost-from-sending-broker
  - decisions/rewards-apart-or-in-lots
  - decisions/ai-export-lots-fifo-and-lifo-side-by-side
  - concepts/fifo-lot-tracking
  - sources/release14-rewards-lifo-global-view-2026-11
---

# Decision: the lots analysis computes FIFO and LIFO together

## Context

LIFO is the method the Italian law names for the self-declared regime (art. 67 c. 1-bis TUIR; from 2027 art. 76 c. 2
of the new TUIR, d.lgs. 117/2026): «the most recently acquired» titles are sold first. The managed regime uses the
weighted average cost instead (art. 6 c. 4 d.lgs. 461/1997; from 2027 art. 306 c. 5). Until 1.4 the lot engine knew
only FIFO. Project 69 (approved 11/11/2026, delivered 12/11/2026 in lots L1–L5) added LIFO.

## Decisions (developer, 10–11/11/2026)

| # | Decision |
|---|---|
| D1 | **Both methods are always computed**; the interface chooses what to show. «The starting data are the same.» No saved preference, no per-broker setting, no migration in 1.4: a default or a preference is for later |
| D1b | **One POST**: the backend loads the data once and derives the two methods |
| D2 | Every outflow follows the method: sale, outgoing adjustment, transfer departure, the buy that covers a short |
| D3 | The queue stays **per broker** |
| D4, D4b | Within a day, **inflows first** (BUY, REWARD, ADJUSTMENT-in), **then outflows** (SELL, ADJUSTMENT-out), **for both methods**: «if in doubt, opening a long lot is preferable» |
| D9, D12 | A selector only, no side-by-side comparison; **one lot selection**, kept when the method changes (the lots are the same) |
| D10 | A lot is dated at its opening **with the data the calculator has** (option a) |
| D11 | Symmetric response: common parts on top, `methods` for what changes. A breaking change of the endpoint |
| D5–D8 | Names `fifo/` and `Fifo*` stay; the Dashboard's holding window stays FIFO; AI Export stays FIFO in 1.4 (both methods since 1.5: [[decisions/ai-export-lots-fifo-and-lifo-side-by-side]]); the theory page cites the Italian rule |

### One replay engine, one queue

There is no second engine. `LotMatchingMethod` (`FIFO`, `LIFO`) is passed to `FifoLotEngine`, and the **only** place
that orders lots is `_broker_fragments()` (`7020ca121`): the broker's open fragments, sorted by the lot's opening date
then lot id — ascending in FIFO, descending in LIFO. Inside one lot, fragments keep their birth order in both methods
(only which fragment closes changes, never its price). Everything else — splits, transfers, the D-1 income, the FEE/TAX
ladders, the FAILED rules — is shared. **The lots are the same in both methods**; only which lot an outflow closes
changes, and the realized gain of a fully closed position is the same.

### Why inflows before outflows (D4)

A transaction carries a day, not a time. Before 1.4 the engine replayed a day by id, so in LIFO the result depended on
the order of insertion: a sale imported before the purchase of its day closed January's lot instead of that purchase.
The save-time balance check also reads the quantity **at the end of the day**, so «sell 10, buy back 10» with the sale
saved first passed the check on a broker without shorting, and then the lot engine failed the asset
(`FIFO_SOURCE_QUANTITY_MISSING`). Inflows first aligns the engine with the balance check. On a broker with shorting a
short opened and covered in one day becomes a long lot, with the same realized gain. Applied to FIFO too (D4b), so the
two methods never disagree on FAILED or on the existence of a short. `_EVENT_PHASES` today: transfer departures 0,
arrivals 1, splits 2, merged rewards 3, inflows 4, outflows 5; by id within a phase.

This is the **lot engine's** day order. The portfolio engine has a different one, for cash income:
[[problems/same-day-income-counted-as-new-capital]].

### D10: the age of a transferred lot

Example. January: buy 10 at 100 on A. February: buy 10 at 120 on B. April: move the 10 from A to B. June: sell 10 on B
at 130.

| | Every broker in scope | Broker B alone |
|---|---|---|
| FIFO closes | January: +300 | February: +100 |
| LIFO closes | February: +100 | the April arrival: +300 |

- **(a), chosen.** With every broker the transferred lot keeps id, purchase date and cost, and sits in B's queue as
  January (the engine's rule since July 2026, never covered by a test until L1). Seen from B alone, the arriving leg is
  an ADJUSTMENT-in dated on arrival at the sending broker's cost
  ([[problems/lots-failed-when-a-transfer-crossed-the-broker-scope]]): a lot born in April. The difference between the
  two views is accepted.
- **(b), rejected**: order a broker's queue by the day a piece **entered that broker**. The legal study (Italy,
  Germany, the US, France, Spain, the UK; 11/11) found that where lots have an order, the age is the **purchase date**
  and a transfer between one's own accounts carries it along (Germany's and the US's transfer reporting). No rule found
  restarts the age on arrival.
- **(c), rejected by principle**: a broker page that reads the other broker of a transfer. A broker's view shows what
  is known at that broker.

### D11: the response shape

`POST /api/v1/portfolio/lots/analysis` takes `matching_methods` (default `["FIFO"]`; empty or repeated = 422) and
answers `LotsAnalysisMethodsResponse`: `LotsAnalysisCommon` once (`asset_id`, `target_currency`, `quote_base_quantity`,
`range`, `calculation_metadata`, and the three replay-free analyses `market_price_history`, `broker_wac_history`,
`cumulative_wac_history`), then `methods: {FIFO: …, LIFO: …}`, each a `LotsMethodAnalysis` with its own
`calculation_status`, a **complete** `data_quality`, the lots and every section read from them. Python callers keep a
flat reading: `LotsAnalysisResponse` is derived with `.reading(method)`, never built by hand, so the AI Export and ~490
tests did not change (`636a19c24`, `0366e0236`).

### One load, two replays

```mermaid
flowchart LR
  UI[lots panel] -- "one POST<br/>matching_methods: FIFO, LIFO" --> L[_load_inputs<br/>once]
  L --> R1[replay FIFO]
  L --> R2[replay LIFO]
  R1 & R2 --> X[one FX load<br/>on the union of needs]
  X --> C[common parts once]
  X --> M1[FIFO block<br/>read-only resolver copy]
  X --> M2[LIFO block<br/>read-only resolver copy]
  C & M1 & M2 --> A[LotsAnalysisMethodsResponse]
  A --> S[selector FIFO / LIFO<br/>one lot selection]
```

L2 (`8df40d42d`) cut `get_lots_analysis` into `_load_inputs()` (transactions, splits, prices, scope edge, income and
costs, average-cost rows) and `_derive()` (one replay per method), with no change of output — proven by a pytest plugin
that re-ran HEAD's copy on every call (1 556 calls, byte-identical). L3 (`e1dfe5958`) made the FX load **one**, on the
union of what the methods ask; each method then converts through `fx_resolver.read_only_copy()`, so a rate only one
method needs degrades that method alone. `stale_fx_pairs` is the union. The grid of days is the union of the replays'
event dates, which are the same set.

## Consequences

- The panel asks both methods in one request and switches with `lots-method-*` without asking again; FIFO at every
  opening, not saved.
- The lots banner reuses the Dashboard's data-quality actions (add pair, sync, sync a stale rate:
  `DataQualityIssueActions.svelte`, `dataQualityCta.ts`), with no copy.
- The theory page states the three limits of the calculation: a lot is dated with the data the app has (D10); the
  queue is per broker while the LIFO rule does not name the account (D3; sources disagree, the literal reading is one
  queue per taxpayer); in the managed regime the figure closest to the law is the average-cost realized gain of the
  Dashboard, not any lot method.
- Closed in 1.5: LIFO in AI Export (D7), [[decisions/ai-export-lots-fifo-and-lifo-side-by-side]].
- Backlog: a default or a preference (D1), choosing the lot (SelectID), the rename (D5), an
  arriving leg that carries the purchase dates, one LIFO queue across brokers (D3), «buy and transfer away the same
  day», which still fails (LIFO-1).

## Source files

| Role | Path |
|------|------|
| Method enum | `backend/app/services/financial_math/fifo/models.py` |
| The queue and the day order | `backend/app/services/financial_math/fifo/engine.py` |
| Load once, derive per method | `backend/app/services/portfolio/lots_analysis_service.py` |
| Read-only resolver copy | `backend/app/services/financial_math/lots/conversions.py` |
| Response shape | `backend/app/schemas/portfolio/lots.py` |
| Route | `backend/app/api/v1/portfolio_api.py` |
| Panel and banner actions | `frontend/src/lib/features/brokers/lots/LotsAnalysisPanel.svelte`, `frontend/src/lib/components/ui/feedback/DataQualityIssueActions.svelte` |
| Engine tests (D10 included) | `backend/test_scripts/test_services/test_financial/test_lifo_lot_engine.py` |
| Developer docs | `mkdocs_src/docs/developer/backend/transactions/fifo_lot_engine/matching.md`, `mkdocs_src/docs/developer/backend/transactions/lots_analysis_service/pipeline.md`, `mkdocs_src/docs/developer/backend/transactions/lots_analysis_service/api.md` |
| Theory (the Italian rule) | `mkdocs_src/docs/financial-theory/fundamentals/taxation.en.md`, `mkdocs_src/docs/financial-theory/technical-analysis/performance-metrics/fifo-engine/fifo-lot-analysis/index.en.md` |
| Plan, questions, analysis | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/69_lotsLifo/plan-phase02LotsLifo.prompt.md`, `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/69_lotsLifo/domande-LIFO.md`, `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/69_lotsLifo/analisi-LIFO.md` |
