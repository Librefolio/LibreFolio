# 🎯 Per-Position Contribution {: #per-asset-contribution }

Each row of the Period view is one position $(a,b)$, an asset at one broker, with its own share of the period's P&L. The formal rules are in [§7 Period Contribution](../period-contribution.md#7-period-contribution).

<div class="screenshot-container" style="max-width: 900px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="positions-performance-table" alt="Period Table View">
</div>

$$
\mathrm{PnL}(a,b) = \Delta\mathrm{UGL}(a,b) + \mathrm{Realized}(a,b) + \mathrm{Income}(a,b) - \mathrm{FeesTaxes}(a,b)
$$

The rows include **every position with activity** in the period — a BUY, SELL, ADJUSTMENT, TRANSFER or REWARD — or with a quantity at either boundary:

$$
\mathcal{P} = \text{positions with BUY/SELL/ADJUSTMENT/TRANSFER/REWARD activity or boundary quantity}
$$

---

## 📏 Start and End Values

A position's start and end values are the portfolio's own valuation of it at the end of $t_0$ and of $t_1$, the two states of $\Delta\mathrm{UGL}$ ([§3](../position-state.md#3-position-state)):

- its mark ([§2](../position-state.md#2-valuation-price)): a market quote, or else a BUY/SELL price — or, for an asset with nothing else yet, the cost of an incoming transfer as an estimate —, a trade price being restated through any later split;
- its cost basis, for a holding whose asset has no mark at all (`ESTIMATED_AT_COST`);
- converted at the exchange rate of the boundary day itself.

When every row is known, $\sum_{(a,b)} \Delta\mathrm{UGL}(a,b) = \Delta\mathrm{UGL}$. The rows plus the other period effects — unallocated income and costs, FX on cash, transfers at market value, the residual — close $\mathrm{PnL}_{\text{period}}$, and Other holds no valuation difference.

- **Dust.** A position left with $10^{-5}$ units or fewer is held neither by a row nor by the portfolio, so it changes nothing in the identity ([§3](../position-state.md#3-position-state)). Its cost is in the [residual](index.md#decomposition).
- **Internal transfer.** A security moved between two of your brokers inside the period splits its result: the sending broker's row answers for the units until they arrive, the receiving broker's from their arrival. The total is unchanged; a transfer already in transit at $t_0$, or still in transit at $t_1$, keeps the plain boundary values ([§7](../period-contribution.md#7-period-contribution)).
- **Unknown values.** A position held at a boundary whose unrealized gain/loss is unknown there — a missing exchange rate, an incomplete cost — has an unknown $\Delta\mathrm{UGL}(a,b)$, never the known side minus zero.

---

## 📈 Annualized Period Return

The annualized period return clamps its window start to the later of the requested start and the oldest open lot date. It uses $|\mathrm{StartValue}|$ as annualization base, falling back to the end cost basis for positions opened mid-period ([Net Annualized Return](../net-annualized-return.md)).

A position closed in the period — nothing left at $t_1$ — annualizes on the historical cost of the units that left it in the period, sold or moved to another broker of the scope. The time is the time it was held inside the period, from the later of $t_0$ and its first opening to the day its last units left.

Its period percentage keeps $|\mathrm{StartValue}|$ as base ([Net Annualized Return — Positions Closed in the Period](../net-annualized-return.md#closed-in-period)).
