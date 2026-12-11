# 📐 Portfolio Aggregation {: #5-portfolio-aggregation }

*§5 of the [Portfolio Engine](index.md) model.*

$$
\mathrm{MV}(t) = \sum_{(a,b) \in S} \mathrm{MV}(a,b,t)
$$

$$
\mathrm{NAV}(t) = \mathrm{MV}(t) + \mathrm{Cash}(t) + \mathrm{InTransit}(t)
$$

$$
\mathrm{Book}(t) = \mathrm{OCB}(t) + \mathrm{Cash}(t) + \mathrm{InTransitBook}(t)
$$

$$
\mathrm{UGL}(t) = \mathrm{NAV}(t) - \mathrm{Book}(t)
$$

$\mathrm{MV}(t)$ and $\mathrm{OCB}(t)$ run over the positions held on $t$ ([§3](position-state.md#3-position-state)): dust, at or below the threshold, is in neither, so neither in NAV nor in Book.

$\mathrm{Cash}(t)$ is each broker's cash, kept in the currencies it was recorded in and valued at the rate of $t$:

$$
\mathrm{Cash}(t) = \sum_{b \in S} \sum_{c} N_{b,c}(t) \cdot \mathrm{fx}(c, C^*, t)
$$

where $N_{b,c}(t)$ is the balance of broker $b$ in currency $c$ after its movements dated on or before $t$, scaled by the broker's [ownership share](../../../../user/brokers/sharing.md). $\mathrm{fx}(c, C^*, t)$ is the latest rate on or before $t$ ($1$ for $c = C^*$).

The same term is in NAV and in Book, so the exchange-rate effect on cash cancels in UGL. It is booked as an exchange result ([§6](cash-pools.md#6-three-pool-cash-model-per-broker-k_b-r_b-w)) and belongs to the Total P&L.

## 🔀 Two Unrealized Figures {: #two-unrealized-figures }

$\mathrm{InTransit}(t)$ and $\mathrm{InTransitBook}(t)$ hold the same cash in transit, and the securities travelling between two brokers of $S$ at market value, $\mathrm{MV}^{\mathrm{tr}}(t)$, in the first and at historical cost, $\mathrm{CB}^{\mathrm{tr}}(t)$, in the second. Cash cancels, so with $\mathrm{OCB}(t)$ the cost basis of the positions held ([§3](position-state.md#3-position-state)):

$$
\mathrm{UGL}(t) = \bigl[\mathrm{MV}(t) - \mathrm{OCB}(t)\bigr] + \bigl[\mathrm{MV}^{\mathrm{tr}}(t) - \mathrm{CB}^{\mathrm{tr}}(t)\bigr]
$$

The engine reports two unrealized figures:

| Figure | Definition | Where it shows |
|--------|-----------|----------------|
| Portfolio unrealized | $\mathrm{UGL}(t) = \mathrm{NAV}(t) - \mathrm{Book}(t)$, securities in transit included | `unrealized_gain_loss` of the portfolio report's summary and history points (`POST /portfolio/report`) and of the AI Export portfolio and broker summaries; [Book Value — Unrealized](book-value.md) |
| Period unrealized | $\mathrm{MV}(t) - \mathrm{OCB}(t)$ at each period boundary, positions held only | `period_unrealized_gain_loss_start`, `_end`, `_delta` and their split by currency; the Dashboard's **Unrealized change**; the $\Delta\mathrm{UGL}$ of [Period P&L](period-pnl/index.md) and the per-position rows of [§7](period-contribution.md#7-period-contribution) |

They differ only by the securities in transit: on a day when none is travelling, they are equal. A security in transit on a period boundary is in NAV, so in the period P&L, but in no position's state: its part of the result is in the residual of [§7](period-contribution.md#7-period-contribution), not in $\Delta\mathrm{UGL}$.

## 🏦 The Whole Broker {: #whole-broker }

Every amount of broker $b$ — its quantities, cash and flows — counts at the broker's [ownership share](../../../../user/brokers/sharing.md) $s_b$: an owner's share, $1$ for an editor or a viewer.

The **whole-broker** view, meant for the broker page, sets $s_b = 1$ for every broker, as an editor sees it, whatever the user's share. The Dashboard keeps the owner's share.

!!! example "A broker owned at 30 %"

    A broker worth 10 000 € owned at 30 % is 3 000 € on the Dashboard and 10 000 € whole. Owned at 0 %, it is 0 € and 10 000 €.

For a single broker the ratios are the same in both views: every flow and every value is multiplied by the same constant $s_b$, which cancels in TWRR, MWRR, simple ROI, the weights and the period percentages. Only the amounts change.

