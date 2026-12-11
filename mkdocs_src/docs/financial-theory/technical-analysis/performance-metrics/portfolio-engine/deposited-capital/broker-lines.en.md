# 🔀 Internal Transfers in the Broker Lines {: #internal-transfers-broker-lines }

With two or more brokers in scope, the [P&L chart](../../../../../user/dashboard/charts/pnl.md#pnl-line) draws one line per broker. Each broker $b \in S$ has its own NAV, capital and PnL.

<div class="screenshot-container chart-crop-container" style="max-width: 900px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="growth-pnl-line" alt="The Portfolio Growth chart in P&L mode, Line view: the Total P&L line in green, the dashed grey line at the P&L of the first day in view, and a dashed line per broker">
</div>

The dashed broker lines add up to the Total P&L line, also on the days money or securities move between two brokers: a transfer moves capital from one line to the other, not profit.

$$
\mathrm{PnL}_b(t) = \mathrm{NAV}_b(t) - C_b(t)
$$

$$
\mathrm{NAV}_b(t) = \mathrm{MV}_b(t) + \mathrm{Cash}_b(t) + \mathrm{InTransit}_b(t)
$$

$$
C_b(t) = \sum_{\tau \leq t}\mathrm{ExternalCashFlow}_b(\tau) + \sum_{\tau \leq t}\mathrm{InKindCapital}_b(\tau) + \sum_{\tau \leq t}\mathrm{Internal}_b(\tau)
$$

$\mathrm{InTransit}_b$ is the value in transit that left $b$, and $\mathrm{Internal}_b$ is $b$'s side of the internal transfers described below. Since $\sum_b \mathrm{NAV}_b = \mathrm{NAV}$ and the internal flows cancel out every day, the lines add up to the scope figures:

$$
\sum_{b \in S}\mathrm{Internal}_b(t) = 0
\quad\Rightarrow\quad
\sum_{b \in S} C_b(t) = \mathrm{CapitalBaseline}(t),
\qquad
\sum_{b \in S}\mathrm{PnL}_b(t) = \mathrm{TotalPnL}(t)
$$

A broker's line is therefore the PnL earned while the value was at that broker, or travelling from it. It is not the unrealized gain of the positions the broker holds.

## 📐 The Internal Flow

An **internal pair** is a linked CASH\_TRANSFER, FX\_CONVERSION or TRANSFER whose two legs are both in $S$, on two different brokers: the sender $A$ (the leg going out) and the receiver $B$ (the leg coming in). It produces one flow, on the **arrival day** $t_{arr}$, the date of the later leg:

$$
\mathrm{Internal}_A(t_{arr}) = -X,
\qquad
\mathrm{Internal}_B(t_{arr}) = +X,
\qquad
X = s_A \cdot V(t_{arr})
$$

$s_A$ is the sender's [ownership share](../../../../../user/brokers/sharing.md) and $V(t_{arr})$ the full value the arrival brings to $B$ that day, valued exactly as the NAV values it:

| Pair | $V(t_{arr})$ |
|------|--------------|
| CASH\_TRANSFER | The amount received, converted at $\mathrm{fx}(c, C^*, t_{arr})$ |
| FX\_CONVERSION across brokers | The received leg, converted the same way: $-1{,}000$ USD at $A$ → $+900$ EUR at $B$ gives $V = 900$ EUR, and the conversion cost stays in $A$'s line |
| TRANSFER of securities | $\mathrm{MV}$ of the quantity received at the [valuation price](../position-state.md#2-valuation-price) of $t_{arr}$, the last known price carried forward if there is none that day. With no price at all on or before $t_{arr}$, the cost basis the units add to $B$'s position — the cost recorded on $B$'s leg, converted at that leg's date —, since the NAV values a holding with no price at its cost ([§3](../position-state.md#3-position-state)) |

With equal shares, $X$ is exactly what the arrival adds to $\mathrm{NAV}_B$, so neither line jumps.

The scope's $\mathrm{CapitalBaseline}$ is untouched, because an internal move is not external capital. NAV, CapitalBaseline, TotalPnL and its candles, ROI, TWRR, MWRR and cash are the same as without the flow: only the split of the baseline among the brokers changes.

## ✈️ Value in Transit

When the legs fall on different days, the value travels from the departure day $t_{dep}$ to the day before $t_{arr}$. Meanwhile it is part of $\mathrm{InTransit}_A$, at the sender's share $s_A$.

It is valued every day: cash at that day's exchange rate, securities at that day's valuation price (at the cost recorded on the transfer if the security has no price at all).

No flow happens while the value travels, so its price and exchange-rate moves stay in $A$'s line, the arrival day's own move included. $B$'s line starts from the value received.

!!! example "Dollars travelling for three days"

    $A$ receives a deposit of 1,000 USD on day 0 at 0.90 EUR per USD ($C_A = 900$) and sends the dollars on day 1; $B$ receives them on day 4. With the rate at 0.90, 0.91, 0.92, 0.93 on days 1–4, $A$'s line reads 0, +10, +20, +30 and $B$'s stays at 0.

    On day 4, $X = 930$ and $C_A = 900 - 930 = -30$. Once arrived, the dollars are $B$'s cash, revalued every day, so from day 5 $B$'s line moves with the rate: at 0.94, it reads +10.

## 🧩 Special Cases

- **Different ownership shares.** $X$ uses $s_A$, like the value in transit, while the arrival adds $s_B \cdot V(t_{arr})$ to $\mathrm{NAV}_B$. $B$'s line keeps a residual step of $(s_B - s_A)\,V(t_{arr})$ on the arrival day, and TotalPnL shows the same step, with or without the flow.
- **Value unknown on the arrival day.** $V(t_{arr})$ cannot be computed when an exchange rate is missing, or when the security has no observation on or before $t_{arr}$ ($\operatorname{mark} = \varnothing$) and the cost on $B$'s leg is unknown (no cost basis, or one with no exchange rate). Then $X = 0$.

    Nothing is guessed: the jump stays, and the security's value appears in the line of the broker holding it from its first price.
- **No price at all.** A security with no observation on or before $t_{arr}$ moves at the cost its arrival adds to $B$'s position, whether or not $B$'s cost is complete. That cost is the one recorded on $B$'s leg, or the sender's average cost when the transfer is saved with an automatic cost basis.
    - With $B$'s cost complete, that is the value $\mathrm{NAV}_B$ takes the units at, so with equal shares $B$'s line does not jump.
    - The cost need not equal the value the units had at $A$ before leaving ($A$'s own cost basis, or nothing when that cost was incomplete). The difference ends up in $A$'s line, and TotalPnL shows it too.
    - With $B$'s cost incomplete, because $B$ already held units of unknown cost, $B$'s holding has no value in the NAV, which is incomplete. $B$'s line takes the gap, its own unknown cost, and $A$'s line is the same as with a complete cost at $B$.
- **Fees.** They are not part of $X$. A FEE row of 5 recorded at the sender, or the same 5 as a gap between the legs ($-1{,}000$ sent, $+995$ received, so $X = 995$), stays in $A$'s line as a loss of 5.
- **Same-broker pairs.** Two legs on the same broker, such as a currency conversion inside one account, need no flow: the value never leaves the line.
- **ADJUSTMENT pairs.** They are not internal pairs: each leg follows its own rule ([What Counts](index.md#what-counts)). The receiver's capital rises by the cost its leg adds; the sender's leg has no value, so its capital does not move and it realizes its average cost as a loss ([Outgoing Adjustments](outgoing-adjustments.md#outgoing-adjustments)).
    - With the setup of the [example below](#example-securities-in-transit) and both legs on day 2, the receiving leg at a cost of 10: $A$'s line drops to $-100$ and $B$'s reads $+20$, so TotalPnL falls from $+20$ to $-80$.
    - To move units between two brokers without that loss, link the two adjustments as a TRANSFER pair.

## 🔍 Filtered Views

In a view with only some brokers, a TRANSFER leg whose other leg is outside $S$ — or missing, or never linked — cannot form an internal pair.

- **Securities.** The leg is in-kind capital at market value on its own date, at that broker's share: $+\mathrm{MV}$ for securities received, $-\mathrm{MV}$ for securities sent. A security with no price at all counts at cost, as above; one that cannot be valued that day counts nothing.
- **Capital, not result.** Unlike an internal flow, the leg moves the view's CapitalBaseline, so the view's TotalPnL, ROI, TWRR and MWRR treat it as capital, like an in-kind ADJUSTMENT.
- **Cash.** A CASH\_TRANSFER or FX\_CONVERSION leg in the same position is external cash at its amount, like a deposit or a withdrawal. It moves the [cash pools](../cash-pools.md#three-pool-cash-model) as that deposit or withdrawal would, so the split of the view's cash, and the funding of its later purchases, follow it.

When the broker holding the other leg is deleted, the remaining leg becomes what a split of the pair leaves. Securities become an ADJUSTMENT.

- A received leg in-kind capital at cost when it carries a cost basis ([What Counts](index.md#what-counts)).
- A sent leg an outgoing ADJUSTMENT without a value, which realizes the cost of its units as a loss ([Outgoing Adjustments](outgoing-adjustments.md#outgoing-adjustments)).
- Cash becomes a DEPOSIT or a WITHDRAWAL.

The converted rows follow the same rules in every view, the full one included.

??? info "Data from an earlier version"

    A broker deleted by an earlier version could leave the other leg of a pair without its partner. LibreFolio converts such a leg at startup, the same way as a deletion does today.

Comparing a broker's own view with the combined view:

- **The receiver alone matches its combined line.** In $B$'s own view the received securities are capital at their market value on $t_{arr}$, which is the $X$ of the combined view. This holds with equal shares and a price that both views can see: a price that comes only from trades at $A$ is not visible in $B$'s own view.
- **The sender alone loses the moves in transit.** In $A$'s own view its capital drops on the departure day by $s_A \cdot V(t_{dep})$, while in the combined view the value stays with $A$ until it arrives.

Writing $\mathrm{PnL}_A^{(S)}$ for $A$'s line in the view of scope $S$, from the departure day on:

$$
\mathrm{PnL}_A^{(A)}(t) = \mathrm{PnL}_A^{(A,B)}(t) - s_A\bigl[V(\min(t, t_{arr})) - V(t_{dep})\bigr]
$$

## 📦 Example — Securities in Transit

All amounts in EUR, shares 100%. $A$ receives a deposit of 100 and buys 10 units at 10 on day 0. The price is 10, 11, 12, 13, 14, 15 on days 0–5. $A$ sends the 10 units on day 1, and $B$ receives them on day 3.

**Combined view** (both brokers in $S$):

| Day | Price | $\mathrm{NAV}_A$ | $C_A$ | $\mathrm{PnL}_A$ | $\mathrm{NAV}_B$ | $C_B$ | $\mathrm{PnL}_B$ | TotalPnL |
|-----|-------|------------------|-------|------------------|------------------|-------|------------------|----------|
| 0 | 10 | 100 | 100 | 0 | 0 | 0 | 0 | 0 |
| 1 | 11 | 110 (in transit) | 100 | +10 | 0 | 0 | 0 | +10 |
| 2 | 12 | 120 (in transit) | 100 | +20 | 0 | 0 | 0 | +20 |
| 3 | 13 | 0 | −30 | +30 | 130 | 130 | 0 | +30 |
| 4 | 14 | 0 | −30 | +30 | 140 | 130 | +10 | +40 |
| 5 | 15 | 0 | −30 | +30 | 150 | 130 | +20 | +50 |

On day 3 the flow $X = 10 \times 13 = 130$ moves capital from $A$ to $B$. $A$ keeps the +30 earned while the units were at $A$ or travelling (10 → 13), and $B$ earns from 13 on.

$C_A$ turns negative because $A$ passed on more value (130) than the capital it took in (100): the difference is its gain.

TotalPnL is the same with or without the flow; without it, on day 3 $A$'s line would drop to $0 - 100 = -100$ and $B$'s would jump to $130 - 0 = +130$.

**Single-broker views**:

| Day | $B$ alone: $C_B$ | $B$ alone: $\mathrm{PnL}_B$ | $A$ alone: $C_A$ | $A$ alone: $\mathrm{PnL}_A$ |
|-----|------------------|-----------------------------|------------------|-----------------------------|
| 0 | — | — | 100 | 0 |
| 1 | — | — | −10 | +10 |
| 2 | — | — | −10 | +10 |
| 3 | 130 | 0 | −10 | +10 |
| 4 | 130 | +10 | −10 | +10 |
| 5 | 130 | +20 | −10 | +10 |

$B$'s own view starts at its first transaction and matches $B$ in the combined view.

In $A$'s own view the units leave on day 1 at $10 \times 11 = 110$, so $C_A = 100 - 110 = -10$ and the line stays at +10: the move from 11 to 13 while travelling is not in it, and $+30 - (130 - 110) = +10$.

Counted as a gain or a loss instead of capital, the same transfer would put $A$ alone at −100 from day 1 and $B$ alone at +130 on day 3.

## 💶 Example — Cash Between Two Brokers

$A$ receives a deposit of 5,000. Later, $A$ sends 1,000 to $B$, both legs on the same day.

| Case | $\mathrm{NAV}_A$ | $C_A$ | $\mathrm{PnL}_A$ | $\mathrm{NAV}_B$ | $C_B$ | $\mathrm{PnL}_B$ | TotalPnL |
|------|------------------|-------|------------------|------------------|-------|------------------|----------|
| After the deposit | 5,000 | 5,000 | 0 | 0 | 0 | 0 | 0 |
| After the transfer | 4,000 | 4,000 | 0 | 1,000 | 1,000 | 0 | 0 |
| $B$ receives 995 (fee 5) | 4,000 | 4,005 | −5 | 995 | 995 | 0 | −5 |
| $B$ owned at 50% | 4,000 | 4,000 | 0 | 500 | 1,000 | −500 | −500 |
| Without the flow | 4,000 | 5,000 | −1,000 | 1,000 | 0 | +1,000 | 0 |

The last row is the same transfer read without the internal flow: the move looks like a loss for $A$ and a gain for $B$. With $B$ owned at 50%, the step of −500 is the residual $(s_B - s_A)\,V = (0.5 - 1) \times 1{,}000$, and TotalPnL shows it too.

