# 📈 Net Annualized Return

## 💡 Purpose

LibreFolio reports annualized return only when the observed window is long enough to make compounding meaningful. The shared conversion is:

$$
\boxed{r_{\mathrm{ann}} = (1+r_{\mathrm{cum}})^{365/d}-1}
$$

where $d$ is calendar days. It is the inverse of:

$$
r_{\mathrm{cum}}=(1+r_{\mathrm{ann}})^{d/365}-1
$$

The implementation returns `None` when:

- $r_{\mathrm{cum}} \leq -1$
- $d < 30$
- the computation overflows

!!! warning "Thirty-day guard"

    A one-week return annualized to 365 days can explode into meaningless percentages. LibreFolio therefore suppresses annualization below 30 days and displays an empty value instead of a mathematically correct but misleading CAGR.

```mermaid
xychart-beta
    title "The same 1 % gain, annualized"
    x-axis "Days in the window" [7, 14, 30, 90, 180, 365]
    y-axis "Annualized return (%)" 0 --> 70
    bar [68.0, 29.6, 12.9, 4.1, 2.0, 1.0]
```

The shorter the window, the more one lucky week is multiplied: 1 % in 7 days reads as 68 % a year, $(1.01)^{365/7}-1$. The two bars left of 30 days are the values LibreFolio never shows.

## 🧾 Holdings View

For an open holding in “Your positions” / portfolio summary:

$$
r_{\mathrm{net}} =
\frac{
\mathrm{MarketComponent}
+ \mathrm{Income}
- \mathrm{FeesTaxes}
}{
\mathrm{CostBasis}
}
$$

where:

$$
\mathrm{MarketComponent} =
\begin{cases}
\mathrm{CurrentValue}-\mathrm{CostBasis}, & \text{market value exists}\\
0, & \text{price-less / valued at cost}
\end{cases}
$$

Annualization window:

$$
d = t_{\mathrm{report}} - t_{\mathrm{first\ lot\ affecting}}
$$

Lot-affecting transaction types are:

$$
\{\text{BUY},\ \text{SELL},\ \text{ADJUSTMENT},\ \text{TRANSFER},\ \text{REWARD}\}
$$

This includes in-kind successions, broker transfers, rewards received in kind, and adjustment-seeded positions. Old BUY/SELL-only discovery would miss those holdings.

## 🪟 Period View {: #period-view }

For per-asset period contribution:

$$
\mathrm{PnL}_{period} =
\Delta \mathrm{UGL}
+ \mathrm{Realized}
+ \mathrm{Income}
- \mathrm{FeesTaxes}
$$

The period percentage, each of its parts and the annualized return stand on **one base**: what the position was worth at
the start, plus everything that entered it during the period.

$$
\mathrm{Base} = |\mathrm{StartValue}| + \sum_{e\,\in\,(t_{\mathrm{from}},\ t_{\mathrm{end}}]} E_e
\qquad
r_{\mathrm{period}} = \frac{\mathrm{PnL}_{period}}{\mathrm{Base}}
$$

| What enters | Counted at ($E_e$) |
|---|---|
| A purchase | its cost, in $C^*$, the cost the result is measured from |
| A sale that opens or extends a short | what it brings in, as a size |
| Units from another broker of the scope | their value on arrival; their historical cost when they had left before the period |
| Units received as a reward | their value on receipt, which is also income |
| Units received any other way | the cost they carry; nothing for free units |

A sale takes nothing off the base, and buying a short back adds nothing. What was bought up to the end of
$t_{\mathrm{from}}$ is in $\mathrm{StartValue}$ already.

!!! example "A purchase ten days in"

    The position is worth 100 at the start. Ten days later you buy 900 more, and by the end it has lost 200:

    $$
    r_{\mathrm{period}} = \frac{-200}{100 + 900} = -20\%
    $$

    On the start value alone it would read −200 %, a loss larger than the money put in.

When the cost of something that entered is unknown, the base is unknown and there is no percentage.

??? info "What this base does not tell apart"

    - **When the money came in.** 900 bought on the second day and 900 bought on the last day weigh the same.
    - **The same money used twice.** Buy for 1,000, sell for 1,100, buy again for 1,100: the base is 2,100.
    - **A short can lose more than 100 %**, since its loss has no ceiling.

The same asset over several brokers ([Global](../../../../user/dashboard/positions/index.md#global-or-broker)) has the
sum of their bases, but a transfer between two of them is not new money and counts nothing.

### 📅 Annualization window

$$
r_{\mathrm{ann}} =
\operatorname{annualize}\left(r_{\mathrm{period}},\ t_{\mathrm{last}}-t_{\mathrm{first}}\right)
$$

For a position held at the end, $t_{\mathrm{last}} = t_{\mathrm{end}}$ and the window starts at the oldest FIFO lot still
open:

$$
t_{\mathrm{first}}=\max(t_{\mathrm{from}},\ t_{\mathrm{oldest\ open\ lot}})
$$

- **At each broker.** A transfer opens a lot dated at its arrival at the receiving broker. A stock split rescales the
  open lots and keeps their dates.
- **Dust.** The oldest lots that together hold $10^{-5}$ units or fewer, the residual a sale leaves, are set aside. The
  quantities are at the owner's share of the broker.

### 🔚 Positions Closed in the Period {: #closed-in-period }

A position is closed when its quantity at $t_{\mathrm{end}}$, at the owner's share of the broker, is at or below the dust
threshold of $10^{-5}$ units. The base is the same; the window is the time it was held inside the period:

$$
t_{\mathrm{first}} = \max(t_{\mathrm{from}},\ t_{\mathrm{first\ opening}}), \qquad t_{\mathrm{last}} = \text{last day its quantity fell to the dust threshold or below}
$$

$t_{\mathrm{first\ opening}}$ is the position's first acquisition at that broker, not the last lot's: days at zero between
two closes inside the period stay in the window. Held fewer than 30 days, it has no annualized return (`—`).

When units left in a way the result does not count, the window is the whole period: units moved to a broker outside the
scope, still in transit at $t_{\mathrm{end}}$, or gone for a value nobody knows; or a short bought back with units
received from outside the scope. Their gain is missing from the result, and
a shorter window would magnify what is missing. A position opened inside the period has no annualized return then: the
whole period would count days before it existed.

??? example "Example: a position sold 90 days into a one-year period"

    At $t_{\mathrm{from}}$ the position is worth 1,100 for a cost of 1,000. All of it is sold 90 days later for 1,250:

    $$
    \mathrm{PnL}_{period} = (0 - 100) + (1{,}250 - 1{,}000) = +150
    \qquad
    r_{\mathrm{period}} = \frac{150}{1{,}100} = 13.64\%
    $$

    $$
    r_{\mathrm{ann}} = 1.1364^{365/90} - 1 \approx +68.0\%
    $$

    The unrealized +100 it started with comes back out of $\Delta\mathrm{UGL}$, Realized adds +250.

??? example "Example: half sold, half moved to another broker"

    At $t_{\mathrm{from}}$ the position holds 10 units, worth 1,100 for a cost of 1,000. Five are sold for 625; five move to
    another broker of the scope and are worth 600 when they arrive:

    $$
    \mathrm{PnL}_{period} = \underbrace{(0 - 100)}_{\Delta\mathrm{UGL}} + \underbrace{(625 - 500)}_{\text{Realized}} + \underbrace{(600 - 500)}_{\text{tract}} = +125
    \qquad
    r_{\mathrm{period}} = \frac{125}{1{,}100} = 11.36\%
    $$

    The broker that received the five units and later sold them for 660 counts them from their value on arrival, in the
    result and in the base alike: $(660 - 500) - (600 - 500) = +60$ on $600$, so 10 %.

## 🧬 FIFO Lots

FIFO lot annualized return is net of allocated income, fees, and taxes:

$$
\mathrm{NetTotalPnL}_i =
\mathrm{MarketPnL}_i
+ \mathrm{RealizedPnL}_i
+ \mathrm{Income}_i
- \mathrm{Fees}_i
- \mathrm{Taxes}_i
$$

$$
\mathrm{NetTotalReturn}_i =
\frac{\mathrm{NetTotalPnL}_i}{\mathrm{OpeningValue}_i}
$$

The annualized value uses `net_total_return`, not gross `total_return`:

$$
r_{\mathrm{ann},i} =
\operatorname{annualize}
\left(
\mathrm{NetTotalReturn}_i,\ 
t_{\mathrm{lot\ end}}-t_{\mathrm{opening}}
\right)
$$

where $t_{\mathrm{lot\ end}}$ is the closing date for fully closed lots, otherwise the analysis end date.

## 🔗 Related

- 🧭 [Price Resolution](price-resolution.md) — source of market and trade-origin valuations
- 📉 [Simple ROI](roi.md) — headline and position-level return context
- 📊 [Period PnL](period-pnl/index.md) — period decomposition
- 🔬 [FIFO Lot Analysis](../fifo-engine/fifo-lot-analysis/index.md) — per-lot net metrics
- ⚙️ [Portfolio Engine](index.md) — full mathematical model
