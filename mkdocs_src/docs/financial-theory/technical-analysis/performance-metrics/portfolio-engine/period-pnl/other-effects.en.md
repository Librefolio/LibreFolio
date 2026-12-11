# 🧩 Other Period Effects

Two parts of the period's Other ([Period P&L](index.md#decomposition)) belong to a broker, not to a position. The Period view of the Positions table shows them in rows of their own, among the other period effects, one per broker.

<div class="screenshot-container" style="max-width: 900px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="positions-fx-on-cash" alt="Positions — FX on cash">
</div>

## 💵 FX on Cash {: #fx-on-cash }

For each broker $b$ holding cash in a currency other than $C^*$, over the period $(t_0, t_1]$, $t_0$ being the opening state:

$$
\mathrm{FXonCash}_b = \sum_{c \neq C^*} \Bigl[N_{b,c}(t_1)\,\mathrm{fx}(c, C^*, t_1) - N_{b,c}(t_0)\,\mathrm{fx}(c, C^*, t_0)\Bigr] - \sum_{\substack{m \in (t_0, t_1] \\ \mathrm{ccy}(m) \neq C^*}} s_m \cdot \mathrm{amount}_m \cdot \mathrm{fx}(\mathrm{ccy}(m), C^*, d_m)
$$

$N_{b,c}(t)$ is the balance $b$ holds in currency $c$ on $t$, scaled by the broker's share, and $\mathrm{fx}$ the latest rate on or before the day. The second sum runs over $b$'s movements in a foreign currency dated in the period: each amount, scaled by the share $s_m$, at the rate of its own date $d_m$.

The first term is the change in value of the foreign cash, the second what the movements brought in or took out. The difference is what the exchange rates did to the cash the broker held: it equals the exchange results the engine books on the period's rate-change days ([§6](../cash-pools.md#exchange-result-on-foreign-cash)). Cash in $C^*$ has none.

??? example "Example: dollars at a broker on a euro dashboard"

    A broker holds 1,000 USD for the whole period while the rate goes from 0.90 to 0.92 EUR per USD:

    $$
    \mathrm{FXonCash} = 1{,}000 \times 0.92 - 1{,}000 \times 0.90 = +20 \text{ EUR}
    $$

    With a deposit of 500 USD in the middle of the period at 0.91, and 0.92 at the end:

    $$
    \mathrm{FXonCash} = 1{,}500 \times 0.92 - 1{,}000 \times 0.90 - 500 \times 0.91 = 1{,}380 - 900 - 455 = +25 \text{ EUR}
    $$

    The deposit entered the capital at €455; the +€25 is what the dollars gained against the euro while the broker held them.

## 🔀 Transfers at Market Value {: #transfers-at-market-value }

In a view that selects only some brokers, a TRANSFER leg whose other side is outside the view is in-kind capital at its market value on its date, while the position's cost moves with it ([Deposited Capital](../deposited-capital/index.md)). That covers securities sent to a broker that is not selected, received from one, or a transfer with no counterpart.

The gain the units accrued at the other broker is therefore in neither $\Delta\mathrm{UGL}$ nor Realized: it is the second part of Other. For each broker $b$ of the view, over the legs $\ell$ dated in $(t_0, t_1]$:

$$
\mathrm{TMV}_b = \sum_{\ell \in (t_0, t_1]} \bigl(\mathrm{Cost}_\ell - \mathrm{Capital}_\ell\bigr)
$$

$\mathrm{Capital}_\ell$ is the market value the leg adds to the capital (positive when received, negative when sent) and $\mathrm{Cost}_\ell$ the cost it moves in the position (same sign), both in $C^*$ at the broker's share. For units with market value $\mathrm{MV}$ and cost $C$:

| Leg | $\mathrm{Capital}$ | $\mathrm{Cost}$ | Contribution |
|-----|---------|------|--------------|
| Sent out of the view | $-\mathrm{MV}$ | $-C$ | $+(\mathrm{MV} - C)$ |
| Received from outside the view | $+\mathrm{MV}$ | $+C$ | $-(\mathrm{MV} - C)$ |

The sender's view takes the gain the units made while it held them as a result of its own. The receiver's view starts from the value they arrive with, so what they gained before is not its result and is taken out.

A figure below the rounding threshold is not shown, and the residual drops by the amount shown. With both brokers selected nothing changes: the pair is internal, and the units only split the result between the two rows ([Per-Position Contribution](per-position.md)).

??? example "Example: units bought at one broker and sent to another"

    10 units bought at 50 each (cost €500) on broker A are sent to broker B when worth €800.

    - **View on A only:** the units leave at €800 of capital and take €500 of cost with them: $\mathrm{TMV}_A = -500 + 800 = +300$ EUR.
    - **View on B only:** the units arrive at €800 of capital with €500 of cost: $\mathrm{TMV}_B = 500 - 800 = -300$ EUR.
    - **View on A and B:** no such row.

