# 🧬 FIFO Lot Engine

The package `backend/app/services/financial_math/fifo/` is LibreFolio's **pure, event-sourced lot engine** for one asset
across many brokers. It keeps **individual lots** alive through buys, sells, splits, transfers and adjustments, so the
lots analysis can explain **which lot moved where, when, and why**.

Each replay matches outflows to lots in one method: FIFO (the default) or LIFO (`LotMatchingMethod`). The package and its
classes keep their `fifo` / `Fifo*` names whatever the method.

!!! info "Use this vs WAC"

    `FifoLotEngine` answers **lot-level** questions: matching, realized P&L per lot, custody fragments, transfer
    transit, split-adjusted quantities, lot history for charts and modals.

    `compute_wac_iterative()` (`services/portfolio/wac.py`) and `services/financial_math/average_cost.py` answer
    **position-level** cost basis: one running average per `(broker, asset)`, for transaction validation and broker
    summaries (see [WAC & Cost Basis](../wac/index.md)).

The package belongs to the [financial math layer](../../financial_math/index.md) and re-exports nothing. Import each
name from the module that defines it:

| Module | Names |
|--------|-------|
| `models.py` | The data types: input transactions, events, lots, fragments, closures, economic allocations, `FifoEngineResult` |
| `eligibility.py` | `eligible_income_quantity()` |
| `engine.py` | `FifoLotEngine`, `run_fifo_lot_engine()` |
| `events.py` | `FifoEventsMixin` (`classify_events()`, the order of a day's events, `_EVENT_PHASES`), a base of `FifoLotEngine` |
| `economics.py` | `FifoEconomicsMixin` (`_allocate_economics()` and the income and cost pools), a base of `FifoLotEngine` |

---

## 📚 Sub-pages

- 🏗️ **[Architecture](architecture.md)** — no I/O, the signature, inputs and output
- 🧱 **[Core Data Structures](data-structures.md)** — `FifoLot`, `FragmentInterval`, `LotClosure`, `FifoEngineResult`, `FifoLotEngine`
- 🔁 **[Event Handling](events.md)** — event kinds, classification, inventory effects, same-day order
- ⛏️ **[Matching: FIFO or LIFO](matching.md)** — the broker queue, realized P&L, closure currency, adjustments out
- ✂️ **[Splits and Transfers](splits-and-transfers.md)** — split scope and ratio, transfer pairing, depart and arrive
- 💸 **[Economic Allocation](economic-allocation.md)** — income, FEE / TAX, linked charges, audit

---

## ⚠️ Known Constraints and Gotchas

!!! warning "SHORT support is partial"

    A `SELL` may open a `SHORT` lot when broker shorting is on, and a `BUY` or a positive adjustment may close it. A
    `TRANSFER_DEPART` or an `ADJUSTMENT_OUT` on SHORT inventory is refused with `SHORT_TRANSFER_NOT_SUPPORTED` /
    `SHORT_ADJUSTMENT_NOT_SUPPORTED`.

!!! warning "Only an `ADJUSTMENT_IN` gets a reference price"

    `_resolve_reference_price()` runs only in `_apply_adjustment_in()`, before it opens a LONG remainder. `BUY`,
    `REWARD` and short-opening `SELL` openings pass `reference_resolution=None`, so most lots have
    `reference_unit_price is None`.

!!! note "Estimated valuation lives outside the engine"

    The engine has no `ESTIMATED_AT_COST` branch and never emits `CURRENT_PRICE_ASSUMED_AT_COST`. The lots analysis
    values a LONG lot at cost on a day with no observation on or before it (see
    [Estimated-at-Cost Fallback](../lots_analysis_service/estimated-at-cost.md#estimated-at-cost-fallback)). A trade
    mark is a price, flagged `estimated=True` on the price series.

!!! info "Issues degrade the result instead of aborting the run"

    Missing quantity, broken transfer pairs and reference-price gaps go to `issues`; the replay loop never raises.
    `analysis_status` is `DEGRADED` for isolable (economic) issues and `FAILED` for quantity breakages (oversell,
    broken transfer, short not supported): those change which lots every later event consumes.

---

## 🔗 Related

- 📊 **[Lots Analysis Service](../lots_analysis_service/index.md)** — adds FX, `quote_base_quantity`, valuation and the response on top of the engine
- ⚖️ **[WAC & Cost Basis](../wac/index.md)** — the per-position cost-basis engine
- 🧮 **[Financial Math Layer](../../financial_math/index.md)** — the layer this package belongs to
- 🧪 `backend/test_scripts/test_services/test_financial/test_fifo_lot_engine.py` and `test_lifo_lot_engine.py` (`./dev.py test services roi-fifo-utils`, `services lifo-lot-engine`)
- 🧬 **[FIFO Engine Theory](../../../../financial-theory/technical-analysis/performance-metrics/fifo-engine/index.md)** — lot lifecycle, matching, splits, transfers in financial terms
- 📖 **[FIFO Lot Analysis Theory](../../../../financial-theory/technical-analysis/performance-metrics/fifo-engine/fifo-lot-analysis/index.md)** — the meaning of lot-level analysis
