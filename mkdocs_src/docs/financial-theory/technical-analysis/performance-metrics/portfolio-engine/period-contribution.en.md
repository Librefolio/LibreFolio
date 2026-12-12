# 📐 Period Contribution and Realized Gain/Loss

## 📐 Period Contribution {: #7-period-contribution }

*§7 of the [Portfolio Engine](index.md) model.*

For period $[t_0, t_1]$, per-position $(a,b)$:

$$
\Delta\mathrm{UGL}(a,b) = \mathrm{UGL}(a,b,t_1) - \mathrm{UGL}(a,b,t_0) + T(a,b)
$$

$$
\mathrm{PnL}(a,b) = \Delta\mathrm{UGL}(a,b) + \mathrm{Realized}(a,b) + \mathrm{Income}(a,b) - \mathrm{FeesTaxes}(a,b)
$$

Contribution position set:

$$
\mathcal{P} = \text{positions with BUY/SELL/ADJUSTMENT/TRANSFER/REWARD activity or boundary quantity}
$$

$\mathrm{UGL}(a,b,t)$ is the position state of [§3](position-state.md#3-position-state) at the end of day $t$, the one the portfolio aggregates ([§5](portfolio-aggregation.md#5-portfolio-aggregation)). It uses the mark of [§2](position-state.md#2-valuation-price) (a trade-derived mark restated through any later split), the cost basis when the asset has no mark at all, and the exchange rate of $t$ itself.

- A position not held on $t$ counts 0.
- A position held on $t$ whose $\mathrm{UGL}(a,b,t)$ is unknown — no rate, an incomplete cost — makes $\Delta\mathrm{UGL}(a,b)$ unknown, never the known side minus zero.

When every row is known, the rows add up to the change of the positions held: the period unrealized of [§5](portfolio-aggregation.md#two-unrealized-figures), securities in transit left out:

$$
\sum_{(a,b) \in \mathcal{P}} \Delta\mathrm{UGL}(a,b) = \Delta\mathrm{UGL} = \bigl[\mathrm{MV}(t_1) - \mathrm{OCB}(t_1)\bigr] - \bigl[\mathrm{MV}(t_0) - \mathrm{OCB}(t_0)\bigr]
$$

The identity holds with dust too. A row and the portfolio state of [§3](position-state.md#3-position-state) use the same threshold, so a position left with $10^{-5}$ units or fewer is held on neither side: no value, no unrealized, in no row and not in $\Delta\mathrm{UGL}$.

Its cost leaves the open cost basis without being sold, so it ends in the period's residual (below).

**Internal transfers.** $T(a,b)$ splits the result of a security moved between two brokers of $S$: each broker answers for its own stretch.

It counts each linked TRANSFER of $a$ from broker $s$ to broker $d$ that departs after $t_0$ and arrives on or before $t_1$. $V$ is the value of the moved units on the arrival day ([§3](position-state.md#3-position-state)), $C$ the historical cost the sender's pool gave up for them ([§4](position-state.md#4-wac-iterative-update)):

$$
T(a,s) \mathrel{+}= V - C, \qquad T(a,d) \mathrel{-}= V - C
$$

The sender answers for the units until they arrive, transit included, the receiver from their arrival; the terms cancel, so the total is unchanged. A transfer already in transit at $t_0$, still in transit at $t_1$, or with $V$ or $C$ unknown adds nothing: the boundary values stand.

??? example "Example: 10 units moved from broker A to broker B"

    A holds 10 units bought at 80 ($C = 800$). The price is 100 at $t_0$, 120 on the day they move to B ($V = 1{,}200$), 150 at $t_1$:

    $$
    \Delta\mathrm{UGL}(a,A) = 0 - (1{,}000 - 800) + (1{,}200 - 800) = +200
    $$

    $$
    \Delta\mathrm{UGL}(a,B) = (1{,}500 - 800) - 0 - (1{,}200 - 800) = +300
    $$

    A answers for 100 → 120, B for 120 → 150: +500 in all, the portfolio's $\Delta\mathrm{UGL}$ ($700 - 200$). Without $T$, A would show −200 and B +700.

Portfolio-level period P&L also exposes a residual:

$$
\mathrm{Other} =
\mathrm{PnL}_{period} - \Delta\mathrm{UGL} - \mathrm{Realized} - \mathrm{Income} + \mathrm{FeesTaxes}
$$

UGL cannot contain the exchange result on cash ([§5](portfolio-aggregation.md#5-portfolio-aggregation)), nor the gain of securities that crossed the view's boundary at market value. Other therefore splits into each broker's exchange result on cash, each broker's transfers at market value, and what remains:

$$
\mathrm{Other} = \sum_{b \in S} \mathrm{FXonCash}_b + \sum_{b \in S} \mathrm{TMV}_b + \mathrm{Residual}
$$

Both are shown per broker among the [other period effects](period-pnl/other-effects.md), with the fees and income that have no `asset_id`; a broker's row appears when its result is not zero.

When every row is known, the rows and the other period effects together close $\mathrm{PnL}_{period}$.

The rows are valued as the portfolio is, so the residual holds no valuation difference between them. It holds only what no position holds: what travels between two brokers, the cost of a currency exchange, a disposal left out of Realized, the cost of dust.

??? example "Example: a sale that leaves 0.00001 units"

    10 units are bought at 100,000 before the period, and the price is 100,000 at $t_0$: NAV is 1,000,000 and the unrealized 0.

    Inside the period, 9.99999 units are sold at 120,000 for 1,199,998.80: Realized is $9.99999 \times 20{,}000 = 199{,}999.80$. The 0.00001 units left are worth 1.20 at $t_1$, at a cost of 1.00.

    They are dust: in no row and not in NAV, so the row's and the portfolio's $\Delta\mathrm{UGL}$ are both 0, and NAV at $t_1$ is the cash of the sale. $\mathrm{PnL}_{period} = 1{,}199{,}998.80 - 1{,}000{,}000 = 199{,}998.80$, and

    $$
    \mathrm{Other} = 199{,}998.80 - 0 - 199{,}999.80 = -1.00
    $$

    the cost of the dust. Valued in NAV, the dust would have put $1.20 - 1.00 = 0.20$ into the portfolio's $\Delta\mathrm{UGL}$ that no row had.

---

## 📐 Realized Gain/Loss {: #8-realized-gain-loss }

*§8 of the [Portfolio Engine](index.md) model.*

On a disposal of $|q_s|$ units from position $(a,b)$ on date $t$ — a SELL, or an outgoing ADJUSTMENT not linked to a split:

$$
C = |q_s| \cdot w_{\text{pre}}(a,b)
$$

$$
\mathrm{Realized} = P \cdot \mathrm{fx}(c_P, C^*, t) - C
$$

- $P$ is what the units leave for, in its currency $c_P$: a SELL's proceeds, in the currency of its cash. An outgoing ADJUSTMENT has no value whatever cost basis the row holds, so $P = 0$ and it realizes $-C$ ([Outgoing Adjustments](../../../instruments/transaction-types/adjustment.md#outgoing-adjustments)).
- $w_{\text{pre}}$ is the WAC in $C^*$ **before** the pool reduction, the same value the [SELL rule of the cash pools](cash-pools.md#6-three-pool-cash-model-per-broker-k_b-r_b-w) uses. The units leave at their historical cost, with no conversion at $t$, while $P$ converts at $t$.
- A disposal whose $P$ cannot be converted, or drawn from a position whose cost is incomplete, is left out of Realized.

An outgoing ADJUSTMENT moves no cash, so no pool of [§6](cash-pools.md#6-three-pool-cash-model-per-broker-k_b-r_b-w) changes, and no capital either: the capital baseline does not move ([Deposited Capital — Outgoing Adjustments](deposited-capital/outgoing-adjustments.md#outgoing-adjustments)).

