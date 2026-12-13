# ⚙️ Portfolio Engine — Mathematical Model

## 💡 Overview

These pages formally define the mathematical model of LibreFolio's portfolio engine. The metric pages ([NAV](nav.md), [Book Value](book-value.md), [Period P&L](period-pnl/index.md), [Yield on Cost](yield-on-cost.md), [WAC](../weighted-average-cost.md), [Deposited Capital](deposited-capital/index.md)) take their computation rules from here.

```mermaid
flowchart LR
    TX["Transactions,<br>quotes, FX rates"] --> RP["§9 One daily replay"]
    RP --> MK["§2 Valuation price"]
    RP --> WAC["§4 WAC pool"]
    MK --> PS["§3 Position state"]
    WAC --> PS
    RP --> CP["§6 Cash pools K, R, W"]
    PS --> AG["§5 NAV and Book"]
    CP --> AG
    PS --> PC["§7–8 Period contribution,<br>realized"]
    AG --> L2["§10 Performance metrics"]
```

The replay is the only pass over time: every state it returns is read off the same day-by-day rules. The metrics of §10 come after it and never feed back into it.

| Section | Page |
|---|---|
| §1 | [Notation and Sets](#1-notation-and-sets), below |
| §2–§4 | [Valuation and Position State](position-state.md) |
| §5 | [Portfolio Aggregation](portfolio-aggregation.md) |
| §6 | [Three-Pool Cash Model](cash-pools.md) |
| §7–§8 | [Period Contribution and Realized Gain/Loss](period-contribution.md) |
| §9 | [One Daily Replay](daily-replay.md) |
| §10 | [Performance Metrics (Layer 2)](#10-performance-metrics-layer-2), below |

---

## 📐 Notation and Sets {: #1-notation-and-sets }

*§1 of the model.*

| Symbol | Meaning |
|--------|---------|
| $V(u)$ | All brokers visible to user $u$ |
| $S \subseteq V(u)$ | Selected (filtered) broker scope |
| $A$ | Set of assets with positions |
| $C^*$ | Target currency |
| $[t_0, t_1]$ | Requested evaluation frame |
| $q(a,b,t)$ | Quantity of asset $a$ at broker $b$ on date $t$ |
| $p(a,t)$ | Valuation price of asset $a$ on date $t$ |
| $\mathrm{fx}(c_1, c_2, t)$ | Exchange rate from currency $c_1$ to $c_2$ on date $t$ |

---

## 📐 Performance Metrics (Layer 2) {: #10-performance-metrics-layer-2 }

*§10 of the model.*

Computed **after** daily states, as a separate pass:

| Metric | Formula | Reference |
|--------|---------|-----------|
| Total PnL | $\mathrm{NAV}(t) - \text{CapitalBaseline}(t)$ | [Deposited Capital](deposited-capital/index.md) |
| Period PnL | $\mathrm{NAV}(t_1) - \mathrm{NAV}(t_0) - \text{ECF}_{[t_0,t_1]}$ | [Period P&L](period-pnl/index.md) |
| TWRR | $\prod_i (1 + r_i) - 1$ (sub-period chain) | [TWRR](twrr.md) |
| MWRR | XIRR solving $\sum \frac{CF_i}{(1+r)^{d_i/365}} = 0$ | [MWRR](mwrr.md) |
| Simple ROI | $(\mathrm{NAV} - \text{NetInvested}) / \text{NetInvested}$ | [ROI](roi.md) |
| Net annualized return | $(1+r_{\mathrm{net}})^{365/d}-1$, suppressed below 30 days | [Net Annualized Return](net-annualized-return.md) |
| Yield on Cost | Trailing-365-day gross transaction income per eligible historical unit, divided by residual unit WAC at $t_1$ | [Yield on Cost](yield-on-cost.md) |
| Timing Effect | $\text{MWRR}_{\text{cum}} - \text{TWRR}_{\text{cum}}$ | [Timing Effect](timing-effect.md) |

---

## 🔗 Related

- 💼 [NAV](nav.md) — snapshot valuation
- 🧭 [Price Resolution](price-resolution.md) — unified valuation resolver
- 📈 [Net Annualized Return](net-annualized-return.md) — holdings, period, and FIFO CAGR definitions
- 💸 [Yield on Cost](yield-on-cost.md) — trailing gross recorded income relative to residual unit WAC
- 📖 [Book Value](book-value.md) — cost basis aggregate
- 📊 [Period P&L](period-pnl/index.md) — windowed gain/loss with contribution
- 💸 [Deposited Capital](deposited-capital/index.md) — 3-pool details and worked examples
- 📈 [WAC](../weighted-average-cost.md) — iterative cost method
- 📈 [Performance Metrics Overview](../index.md) — all performance metrics at a glance
