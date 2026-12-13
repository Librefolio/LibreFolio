# ⚖️ WAC & Cost Basis

**WAC (Weighted Average Cost)**, also called *PMC* (*Prezzo Medio di Carico*), is LibreFolio's blended, per-unit
cost-basis method. It has **one implementation**: `compute_average_costs()` in
`backend/app/services/financial_math/average_cost.py`.

Everything that shows an average cost reads it:

- the Dashboard's purchase cost, realized sales and unrealized P&L;
- the Holdings table's average cost and Yield on Cost;
- the WAC lines of the lots analysis and the WAC series of `POST /portfolio/lots/analysis`;
- the transaction preview and the automatic cost basis;
- the PAC planner.

The cost it returns is **historical**: each acquisition costs what was actually paid, converted into the requested
currency at the rate of its own date. It never moves with today's exchange rate.

```mermaid
flowchart LR
    AC["compute_average_costs()<br/>financial_math/average_cost.py"]
    FX["fx.conversion.convert_bulk()"]
    Engine["PortfolioCalculationEngine<br/>DailyStateBuilder replay"]
    PS["PortfolioService<br/>summary · contribution · holdings"]
    Facade["compute_wac_iterative()<br/>facade"]
    Batch["Batch auto modes"]
    Pac["PAC planner"]
    Lots["LotsAnalysisService<br/>WAC lines"]

    AC -->|"one batched call"| FX
    PS --> Engine --> AC
    Batch --> Facade
    Pac --> Facade
    Facade --> AC
    Lots --> AC
```

---

## 🧱 The Financial Math Layer {: #financial-math-layer }

`compute_average_costs()` and `compute_native_cash()` live in `backend/app/services/financial_math/`, the one home of
LibreFolio's financial calculations. The layer's rules, its package map and its guards are on their own page:
[Financial Math Layer](../../financial_math/index.md).

| Module | Calculation |
|--------|-------------|
| `average_cost.py` | Average cost of positions: historical cost in the report and asset currencies, the pool after every movement, and the conversions that could not be made |
| `native_cash.py` | Native cash of every broker: balances in their own currencies, their value in the report currency on any day, the exchange result on cash, the period flows by type and position, and the conversions that could not be made |

Each module has one entry point: [`compute_average_costs()`](average_cost.md#compute-average-costs) and
[`compute_native_cash()`](native_cash.md#compute-native-cash).

Their tests are pure: no database, no server, and `convert_bulk` replaced on the module with a double. They live in
`backend/test_scripts/test_services/test_financial_math/` (`test_average_cost.py`, `test_native_cash.py`), next to
the layer's guard. Run them from the repository root:

```bash
./dev.py test services financial-math
```

---

## 🗺️ The Pages of This Section

| Page | What it covers |
|------|----------------|
| 🧮 **[The Average-Cost Function](average_cost.md)** | `compute_average_costs()`: its input, conversions, pool rules, output and adapters |
| 💶 **[The Native-Cash Function](native_cash.md)** | `compute_native_cash()`: every broker's cash in its own currencies, its value and the exchange result on cash |
| 🔌 **[Average-Cost Callers](callers.md)** | How the portfolio engine, `PortfolioService`, the lots analysis and the broker page read the average cost, and what each does when part of a cost is missing |
| 🧾 **[The WAC Facade](facade.md)** | `compute_wac_iterative()`: one position's WAC with its qualifying rows, for the batch and the PAC planner |
| 🧾 **[Persisted Cost Basis](persisted_cost_basis.md)** | `cost_basis_override` on the row: which rows take one, which need one, and the cost basis of a promote |
| 🔄 **[Inline Batch Auto Modes](auto_modes.md)** | How a batch computes and writes the Auto cost basis, and when it refuses |

---

## 🔗 Related

- 🏗️ **[Transaction Service](../service/index.md)** — Ordered batch stages and caller-owned transaction boundary
- ✂️ **[Split & Promote](../split_promote.md)** — Promote's resolved cost-basis contract
- 📊 **[Lots Analysis Service](../lots_analysis_service/index.md)** — WAC lines and their gaps
- 🛡️ **[Data Quality Banner](../../../frontend/data-quality-banner/index.md)** — How missing pairs and missing cost bases
  reach the Dashboard
- 📖 **[Weighted Average Cost Theory](../../../../financial-theory/technical-analysis/performance-metrics/weighted-average-cost.md)**
  — Financial methodology
- 💱 **[Three-Pool Cash Model](../../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/cash-pools.md#6-three-pool-cash-model-per-broker-k_b-r_b-w)**
  — Capital and returns pools per broker, and how the engine books the exchange result on cash
- 🧠 **[FIFO Lot Engine](../fifo_lot_engine/index.md)** — Per-lot alternative to a blended average
