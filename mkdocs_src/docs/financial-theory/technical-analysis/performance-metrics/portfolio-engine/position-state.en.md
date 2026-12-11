# 📐 Valuation and Position State

## 📐 Valuation Price {: #2-valuation-price }

*§2 of the [Portfolio Engine](index.md) model.*

$$
\operatorname{mark}(a,t)=
\begin{cases}
\text{MARKET}(a,t) & \text{same-day asset-system quote}\\
\operatorname{avg}(\text{TRADE}(a,t)) & \text{same-day BUY/SELL observations, or transfer cost estimates}\\
\text{last observation before }t & \text{carried forward (LOCF)}\\
\varnothing & \text{no observation on or before }t
\end{cases}
$$

- The unified resolver is the single valuation brain: `MARKET → TRADE_AVG → CARRIED → MISSING`.
- Market quotes and BUY/SELL trades are observations. An ADJUSTMENT never is, incoming or outgoing, with or without a cost basis: its cost basis is a cost, not what the asset was worth that day.
- The cost of an incoming TRANSFER (its per-unit cost basis, in the cost basis's currency) is an estimated TRADE observation. It counts only while the asset has, on or before that day, no market quote and no other operation: no BUY or SELL, no ADJUSTMENT, no outgoing transfer. Other incoming transfers do not stop it.
- That estimate is carried forward until a real quote or trade replaces it, and never overrides one: a quoted security moved between brokers keeps its carried quote ([Transfer cost as an estimate](price-resolution.md#transfer-cost-estimate)).
- `CARRIED` is last-observation-carried-forward. It carries `days_back` staleness metadata.
- `estimated=True` means TRADE-origin. A stale carried MARKET quote is stale, not estimated.
- Marks stay in native currency; each consumer converts to $C^*$ at valuation date $t$.
- Cost-basis FX remains pinned to the transaction date.
- Cash stays in the currency it was recorded in, broker by broker, and is valued at the rate of $t$ ([§5](portfolio-aggregation.md#5-portfolio-aggregation)); each cash movement is still booked, and each external cash flow enters the capital, at the rate of its own date.
- WAC is **never** used as valuation price. A position whose asset has no mark at all ($\varnothing$) is counted at its cost basis instead, as a declared estimate, not a price ([§3](#3-position-state)).

See [Price Resolution](price-resolution.md) for the resolver contract and data-quality semantics.

---

## 📐 Position State {: #3-position-state }

*§3 of the [Portfolio Engine](index.md) model.*

A position $(a, b)$ is **held** on $t$ when its quantity is above the dust threshold $\varepsilon = 10^{-5}$ units: $q(a,b,t) > \varepsilon$. For each position held:

$$
\mathrm{MV}(a,b,t) =
\begin{cases}
\dfrac{q(a,b,t)}{qbq(a)}\cdot \operatorname{mark}(a,t)\cdot \mathrm{fx}\bigl(\mathrm{ccy}_{mark}, C^*, t\bigr) & \operatorname{mark}(a,t) \neq \varnothing\\
\mathrm{CB}(a,b,t) & \operatorname{mark}(a,t) = \varnothing \text{ and the cost of } (a,b) \text{ is complete}
\end{cases}
$$

$$
\mathrm{CB}(a,b,t) = q(a,b,t) \cdot w(a,b,t)
$$

$$
\mathrm{UGL}(a,b,t) = \mathrm{MV}(a,b,t) - \mathrm{CB}(a,b,t)
$$

Where $w(a,b,t)$ is the [Weighted Average Cost](../weighted-average-cost.md) for position $(a,b)$ at date $t$, kept in $C^*$ at historical rates ([§4](#4-wac-iterative-update)): the cost basis takes no exchange rate at $t$, so for a foreign asset the exchange-rate effect is part of $\mathrm{UGL}$.

The second case covers an asset with no observation yet: no quote, no BUY or SELL and no transfer cost estimate on or before $t$. A holding received through adjustments, or through transfers without a cost basis, is the usual case.

- **Valued at cost.** The valuation source is `ESTIMATED_AT_COST`: a declared estimate, not a price. It reports no unit price and does not move with exchange rates, so its $\mathrm{UGL}$ is zero, with neither a price effect nor an exchange-rate effect.
- **Day by day, no look-ahead.** From the first observation on, the mark wins, even an old one carried forward.
- **Incomplete cost.** A position whose cost is incomplete ([§4](#4-wac-iterative-update)) has no market value on such a day (`MISSING`) and is left out of $\mathrm{MV}(t)$.

The valuation sources therefore rank `MARKET_PRICE` > `LAST_TRADE_PRICE` > `ESTIMATED_AT_COST` > `MISSING` ([Price Resolution](price-resolution.md)).

A quantity of $\varepsilon$ units or fewer is **dust**, what a sale of almost every unit can leave behind. It is not held: no position state, so no market value, no cost basis, no allocation slice and no snapshot. Dust without a mark does not make the day incomplete.

The same threshold decides which positions the Performance rows hold ([§7](period-contribution.md#7-period-contribution)), so the portfolio and its rows count the same positions. Where the cost of the dust goes is in [§7](period-contribution.md#7-period-contribution).

---

## 📐 WAC Iterative Update {: #4-wac-iterative-update }

*§4 of the [Portfolio Engine](index.md) model.*

Maintained per-position $(a,b)$ with pool state $(\hat{q}, \hat{c})$, the cost $\hat{c}$ kept in $C^*$:

**Acquisition** (qty $> 0$, amount $P$ paid in currency $c$ on date $d$):

$$
\hat{q}_{\text{new}} = \hat{q} + q_{\text{tx}}, \quad
\hat{c}_{\text{new}} = \hat{c} + P \cdot \mathrm{fx}(c, C^*, d), \quad
w = \frac{\hat{c}_{\text{new}}}{\hat{q}_{\text{new}}}
$$

$P$ is the cash paid for a BUY, or the per-unit cost basis override times $q_{\text{tx}}$ for a TRANSFER or ADJUSTMENT; $\mathrm{fx}(C^*, C^*, d) = 1$.

When no rate exists on or before $d$, or the acquisition has no cost basis, the quantity enters and the cost does not. The position's cost is flagged incomplete instead of counting zero.

**Reduction** (qty $< 0$):

$$
w_{\text{pre}} = \frac{\hat{c}}{\hat{q}}, \quad
\hat{q}_{\text{new}} = \hat{q} - |q_{\text{tx}}|, \quad
\hat{c}_{\text{new}} = \hat{q}_{\text{new}} \cdot w_{\text{pre}}
$$

**Split** (linked to a split event): $\hat{q}$ changes, $\hat{c}$ does not.

!!! info "Ordering"

    Within the same date: additions processed before reductions. Ensures SELL reads the correct WAC including same-day BUYs.
    The cash income of the date (dividends, interest) comes before both, so an income reinvested the same day — a
    broker's automatic reinvestment — reaches the returns pool $R$ before the purchase that spends it.

