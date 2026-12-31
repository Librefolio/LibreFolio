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

The period percentage, its parts and the annualized return stand on one base: the position's start value, as a size, plus
everything that entered it in the period. A sale takes nothing off. A purchase of 900 on a position worth 100 makes a base
of 1,000. What counts as an entry, and at which value: [Net Annualized Return — Period View](../net-annualized-return.md#period-view).

The annualized return compounds that percentage over the time the position was held inside the period:

- **held at $t_1$**: from the later of $t_0$ and its oldest open lot, to $t_1$;
- **closed in the period**: from the later of $t_0$ and its first opening, to the day its last units left; the
  whole period when some left in a way the result does not count and it was held at $t_0$
  ([Positions Closed in the Period](../net-annualized-return.md#closed-in-period)).
