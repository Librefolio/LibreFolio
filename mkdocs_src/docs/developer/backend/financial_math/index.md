# 🧮 Financial Math Layer

Every financial calculation in LibreFolio — purchase cost, P&L, capital, NAV, returns, FX value, yields — has exactly
**one implementation**, and its home is `backend/app/services/financial_math/`. Services, AI Export, risk and the PAC
planner call it; the frontend shows the fields it computes.

!!! info "Where the rule is written"

    The rule is decision 10 of `.github/copilot-instructions.md`. Two instruction files carry it for coding agents:
    `.github/instructions/backend.instructions.md`, section «Financial Math — One Home», maps where each calculation
    lives; `.github/instructions/financial-math.instructions.md`, loaded for every file of the layer, holds its rules
    and its guards.

```mermaid
flowchart LR
    Callers["Services · AI Export<br/>risk · PAC planner"] --> Layer["financial_math/"]
    Layer --> Infra["FX service · settings<br/>thresholds · cache"]
    Layer --> DB[("Database<br/>named read points")]
    Frontend["Frontend"] -. "reads the fields" .-> Callers
```

---

## 🎯 The Rule {: #rule }

1. **Search before writing.** Before computing anything financial, look in `financial_math/`. If the calculation
   exists, call it — with parameters when your case differs — instead of deriving it again.
2. **Add there.** A new calculation goes into `financial_math/`, next to the ones it relates to, with its unit tests.
3. **No local or partial copies.** A loop over transactions that recomputes cost, capital, NAV or P&L outside these
   engines is a defect, even when it serves a single card or export: read the engine's output instead.
4. **Report copies.** Report any copy you meet, old or new. Before closing work that touched financial math, search
   the project for copies of what you changed.

The technical indicators (`services/signal_plugins/`, `services/signals/runtime.py`), the
[risk engine](../risk/architecture/index.md) (`services/risk/`) and the PAC allocator (`services/pac_allocator/`) stay where
they are, but take the common math — returns, annualization, conversions, average cost, valuation — from the layer.

FX conversion stays in the FX service: `convert_bulk()` in `services/fx/conversion.py` is the primitive the
calculations call, and `unit_rate_steps()`, in the same module, gives the rates of long ranges as steps.

### 🪞 Declared Float Twins {: #float-twins }

Four float functions of `backend/app/services/risk/metrics.py` have a counterpart in `returns.py`. They are declared
twins, not copies, and stay in `risk/metrics.py` on purpose: series statistics live there
(`.github/instructions/backend-risk.instructions.md`).

The layer's versions take and return `Decimal`: NAV snapshots and cash flows for the TWRR, a rate over a span of days
for the conversions. The twins run on the float return series of the risk analytics.

| Float twin | Formula | Its `Decimal` counterpart |
|---|---|---|
| `compounded_return(returns)` | Π(1 + r) − 1 | the geometric chaining `calculate_twrr()` applies to its sub-period returns |
| `wealth_index(returns)` | 1, then Π(1 + r) after each return | the `wealth_index` of `calculate_twrr_period_series()` |
| `period_returns_from_cumulative(cumulative_returns)` | (1 + cₜ) / (1 + cₜ₋₁) − 1 | the inverse of chaining the TWRR |
| `daily_risk_free_rate(annual_rate, periods_per_year)` | `expm1(log1p(R) / f)`, an annual rate per observation | the compounding of `annualized_to_cumulative()` and `cumulative_to_annualized()` |

---

## 📚 In this guide

- 🗺️ **[Package Map](package_map.md)** — every module and what it holds
- 📈 **[Returns and Price Changes](returns.md)** — the Dashboard's return rules, return series, period changes
- ⚙️ **[The Portfolio Engine](portfolio_engine.md)** — one call, its cache, its worker thread, the whole broker
- 📅 **[The Days the Engine Recomputes](recomputed_days.md)** — dirty days, segments, the day a rate changes
- 📊 **[What the Engine Result Carries](portfolio_outputs.md)** — marks, frames, held positions, series, allocation
- 🧾 **[Cash and Ledger Checks](ledger_totals.md)** — the first negative cash day, the ledger control totals
- 🧱 **[Layer Rules](layer_rules.md)** — the boundaries, the frontend's exceptions, adding a calculation
- 🛡️ **[Guards and Tests](guards_and_tests.md)** — the layer guard, the frontend gate, the test selectors

---

## 📚 Deep Pages {: #deep-pages }

| Modules | Developer page | Theory |
|---------|----------------|--------|
| `average_cost.py`, `native_cash.py` | [WAC & Cost Basis](../transactions/wac/index.md) | [Weighted Average Cost](../../../financial-theory/technical-analysis/performance-metrics/weighted-average-cost.md) |
| `fifo/` | [FIFO Lot Engine](../transactions/fifo_lot_engine/index.md) | [FIFO Engine](../../../financial-theory/technical-analysis/performance-metrics/fifo-engine/index.md) |
| `lots/` | [Lots Analysis Service](../transactions/lots_analysis_service/index.md) | [FIFO Lot Analysis](../../../financial-theory/technical-analysis/performance-metrics/fifo-engine/fifo-lot-analysis/index.md) |
| `price_marks.py` | [Price Resolver](../transactions/price_resolver.md) | [Price Resolution](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/price-resolution.md) |
| `portfolio/` | [The Portfolio Engine](portfolio_engine.md); its data-quality report in [Data Quality Banner](../../frontend/data-quality-banner/index.md); its cache in [FX Architecture](../fx/architecture/storage.md#portfolio-cache-invalidation) | [Portfolio Engine — Mathematical Model](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/index.md) |
| `returns.py` | [Returns and Price Changes](returns.md) | [ROI](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/roi.md), [TWRR](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/twrr.md), [MWRR](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/mwrr.md); the gain that recovers a drawdown in [Max Drawdown](../../../financial-theory/technical-analysis/risk-metrics/max-drawdown.md#recovery-time) and [Current Drawdown](../../../financial-theory/technical-analysis/risk-metrics/current-drawdown.md#what-it-takes-to-get-back); the factor of a return series in [Observed Annualization](../../../financial-theory/technical-analysis/risk-metrics/observed-annualization.md) |
| `yield_on_cost.py` | — | [Yield on Cost](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/yield-on-cost.md) |
| `splits.py` | — | [Split](../../../financial-theory/instruments/asset-events/split.md) |
| `ledger_totals.py` | [Ledger control totals](ledger_totals.md#ledger-totals) | — |
| `interest.py` | [Scheduled Investment Provider](../assets/provider_scheduled_investment.md#accrual-walk), which builds its accrual on it, and the Borsa Italiana enricher (`annual_coupon_rate()`); `compound_growth()` in its [late interest](../assets/provider_scheduled_investment.md#late-interest) | [Day Count Conventions](../../../financial-theory/fundamentals/day-count.md); simple interest in [Interest](../../../financial-theory/instruments/asset-events/interest.md) |

---

## 🔗 Related

- ⚖️ **[WAC & Cost Basis](../transactions/wac/index.md)** — The average-cost and native-cash functions, and every caller
- 🧬 **[FIFO Lot Engine](../transactions/fifo_lot_engine/index.md)** — The event-sourced lot replay
- 📊 **[Lots Analysis Service](../transactions/lots_analysis_service/index.md)** — The orchestration over `fifo/` and `lots/`
- 📈 **[Price Resolver](../transactions/price_resolver.md)** — The single daily valuation mark
- 📉 **[Risk Engine](../risk/architecture/index.md)** — Risk analytics, a caller of the layer
