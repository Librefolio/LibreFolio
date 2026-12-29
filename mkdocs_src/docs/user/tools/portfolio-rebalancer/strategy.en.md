# 🧠 3. Strategy and calculation

How much the plan may spend to get closer to the targets, the last check before the calculation, and what the engine does with it.

## 💱 FX (only when needed)

The same as in the PAC: one rate per currency pair, **Auto** or **Manual**, a
**Conversion spread**, the consistency check between rates, and the rounding
rule. See [FX](../pac-allocator/fx.md) in the PAC allocator.

## 🧠 Strategy {: #strategy }

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="rebalancer-step-strategy" alt="The Strategy step with Invest and sell chosen: below it, the five choices of Target fidelity, Balanced chosen, and the table Maximum acceptable cost, with sums of money in the wrong place, one marked as the reference, and what the plan may spend on each at three levels of fidelity">
</div>

There are two strategies:

- **Invest only**: it uses the cash to buy what is below target. It sells
  nothing.
- **Invest and sell**: it can also sell, on the routes where **Sell** is on, to
  get closer to the targets.

To estimate the taxes on sales, **Invest and sell** needs the **Average cost** of
the positions it may sell, in the **Assets** step, and your tax rules, in the
**Tax** step: see [Taxes on sales](tax.md). These are cautious estimates, not a
tax calculation.

Below them you choose the **Target fidelity**, with the same five choices as
in the PAC: **Cost-aware**, **Balanced** (the default), **Faithful to the
target**, **Target first**, and **Custom**.

Among all the plans that respect your settings, the calculation picks the one
with the lowest score

$$
J = \lambda\,\frac{D}{F} + C
$$

- $F$ is the total that enters the plan, the base of the targets.
- $D$ is the distance from the targets, over every Asset, every cash entry with
  a target, and the part of the total that ends in neither. This sum is the
  whole rule only when no cash has a target:

    $$
    D = \sum_i \big(V_i - w_i\,F\big)^2 + \sum_c \big(K_c - w_c\,F\big)^2 + N^2,
    \qquad N = F - \sum_i V_i - \sum_c K_c
    $$

    where $V_i$ is the value of Asset $i$ after the plan (the units you hold
    plus those bought, minus those sold, at the quote price, without fees or price margin), $K_c$
    the cash left in cash entry $c$, both in the valuation currency, and $N$
    what ends in no Asset and no cash entry with a target of its own: the other
    cash, contributions not used, and the money the plan spends.

    With a target on a cash, money the plan spends counts as if it were still in
    cash, where it weighs most: paying a fee never brings the plan closer to the
    targets. With a target $w$ on
    [**All the cash**](routing-targets.md#targets), the cash with no target of its
    own is measured from $w\,F$, not from zero.

- $C$ is **Costs and fees**: what the plan costs you, that is fees, currency
  exchange spreads, price margins, the taxes on sales, and rounding.
- $\lambda$ comes from the fidelity: $1/4$ for **Cost-aware**, $1$ for
  **Balanced**, $4$ for **Faithful to the target**, and for **Custom** the
  value worked out from the figure you write. **Target first** has no
  $\lambda$: the plan first makes $D$ as small as it can, then, among those
  plans, $C$.

The table **Maximum acceptable cost** turns the fidelity into money, as in the
PAC, but on $F$: the line above it reads *The figures hold for your total of*
followed by $F$. Each row is an amount of money in the wrong place $d$: the
**reference** row is the round figure nearest to $5\%$ of $F$, chosen as in the
PAC, and the other rows are a fifth, half and twice it. Each cell is the most
the plan may spend to put that money back where the targets want it:

$$
\frac{2\,\lambda\,d^2}{F}
$$

If putting it back costs more, the plan leaves the money where it is. The table
is therefore not a budget the plan spends: it is the price above which the plan
prefers the gap to the cost. **Target first** has no column, because it has no
maximum. With **Custom**, the figure you write is the cell of the reference
row.

Among plans with the same score, the calculation prefers the fewest operations
(orders, deposits, transfers, and currency exchanges).

Next, if a tax you set aside could stay on more than one account, it prefers
the account where you sold. Then come the smallest sum of the **Priority** numbers of the routes the
plan uses, and a fixed order of Assets and Brokers.

## ✅ Review, copies, and the wait

The **Review** step, the way copied values are marked and read again, and the
**Calculation in progress** panel work as in the PAC: see
[Review](../pac-allocator/strategy.md#review),
[Copied or typed values](../pac-allocator/index.md#copied-or-typed-values), and
[While it calculates](../pac-allocator/strategy.md#while-it-calculates) in the PAC allocator.
So does the choice to
[keep searching](../pac-allocator/strategy.md#keep-searching) when a plan is not
proven the best.

Before a calculation, the positions you copied and did not change are read again
from LibreFolio, like prices, rates, and balances; a copied position that
LibreFolio no longer has is read as closed, at zero. A quantity you changed
stays as you typed it.

## 🧮 What the calculation engine does

The engine is the PAC allocator's, with your positions in it. Its three
properties hold here too: it trades in each Broker's increments, its published
numbers come from exact arithmetic, and it never passes off an unproven plan as
optimal.

Every calculation runs **three searches**, each with its own random starting
point. A plan is marked **Proven optimal** only when at least two of them
closed their search on the same best value; otherwise the best plan found is
published as **Local optimum**. In the same way, **Infeasibility proven** needs
two searches that reached that verdict. Each search has a time limit, 30
seconds today, and the whole of it again in every further round. On a server
with fewer than three usable processors the searches run in turns, so the wait
can be longer.

---

<nav class="lf-step-nav" markdown>
[← 2. Routing and targets](routing-targets.md){ .lf-step-nav__prev }
[4. Reading the result →](result.md){ .lf-step-nav__next }
</nav>
