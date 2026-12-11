# 📤 Outgoing Adjustments {: #outgoing-adjustments }

An ADJUSTMENT that removes $|q|$ units of asset $a$ from broker $b$ on date $d$ **has no value**, whatever cost basis the row holds: it only lowers the quantity. The units may be given away, sent to an account LibreFolio does not track, or removed by a correction.

The position gives up the historical cost of those units, at its [average cost](../../weighted-average-cost.md) before the adjustment, each purchase at the rate of its own date, and nothing comes back:

$$
C = s_b \cdot |q| \cdot w_{\text{pre}}(a,b)
$$

$$
\Delta\mathrm{CapitalBaseline}(d) = 0, \qquad \mathrm{Realized} = -C
$$

$s_b$ is the broker's [ownership share](../../../../../user/brokers/sharing.md).

- **Capital.** Nothing leaves the capital baseline, nor the capital of broker $b$'s line. No cash moves, so the [cash pools](../cash-pools.md#three-pool-cash-model) do not change.
- **Realized.** $-C$ counts in the period's realized gain or loss and in the position's contribution ([Period P&L](../period-pnl/index.md)), and is left out, as a sale is, when the position's cost is incomplete. The average cost of the units that remain does not change.
- **Returns.** TWRR and MWRR take their flows from the changes of the capital baseline, so the adjustment is no flow: the value of the units leaves the NAV, and the day's return reads it as a loss.

A split-linked ADJUSTMENT is the exception ([What Counts](index.md#what-counts)): it only rescales the quantity. Units that leave for money are a SELL.

!!! example "Two shares given away"

    Report currency EUR, share 100%. A deposit of €500 buys 10 shares at €50; the price rises to €80. An ADJUSTMENT of −2 shares gives two away, the price unchanged that day: $C = 2 \times 50 = 100$.

    | Moment | NAV | CapitalBaseline | TotalPnL | Realized |
    |--------|-----|-----------------|----------|----------|
    | Before the adjustment | 800 | 500 | +300 | 0 |
    | After the adjustment | 640 | 500 | +140 | −100 |

    The 8 shares left keep an average cost of €50, so their unrealized gain is $8 \times (80 - 50) = 240$, and $-100 + 240 = +140$. The day's flow is 0, so the TWRR reads $640 / 800 - 1 = -20\%$ that day.

