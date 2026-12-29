# 🔀 2. Routing and targets

Where each Asset can be bought or sold, and the share of the whole portfolio it should reach.

## 🔀 Routing

The same as in the PAC: for each Broker, choose which Assets it may buy, then,
only where you need them, a **Minimum purchase**, a **Maximum purchase**, a
**Priority**, and a **Price margin**. See
[Routing](../pac-allocator/routing-targets.md#routing) in the PAC allocator.

The Rebalancer adds a second switch beside **Buy**: **Sell**, on every route
where you hold something. It is on by default, has its own **Minimum sale** and
**Maximum sale**, and counts only with [**Invest and sell**](strategy.md#strategy).

The **Price margin** of a route works against you on both sides: at 0.5%, a
share quoted at 100 counts as 100.50 when you buy it and 99.50 when you sell it.

A route never forces a trade: **Minimum purchase** applies only if the plan buys
there, **Minimum sale** only if it sells there. To make the plan reach a given
value of an Asset, give the Asset
itself a minimum in the **Limits** column of the **Targets** step (see
[Targets](#targets)).

## ⚖️ Targets {: #targets }

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="rebalancer-step-targets" alt="The Targets step of the Rebalancer: the note on what to write in the Limits column; for each Asset its weight today, its target percentage and its min and max fields, with a maximum of 9000 on Apple; and the Total row at 100%, with the maximum of the limits">
</div>

Here the targets split the **total that enters the plan**, which the step names
in its first line: the positions at today's price, plus the cash and the
contributions you chose. Call it $F$. One target $w_i$ per row, in percent,
and the targets must add up to exactly $100\%$:

$$
\sum_i w_i = 100\%
$$

A row's ideal value at the end of the plan is $w_i\,F$.

The rows are the Assets and, if you add them, **cash entries**.
**Add a cash entry** turns a Broker's cash in one currency into a row of the
targets, with a target and limits, like an Asset. Its target counts in the
$100\%$. This is how you keep part of the portfolio in cash on purpose: money
that ends neither in an Asset nor in a row with a target counts as off target.

**All the cash**, a choice of **Add a cash entry**, is one row for every cash
with no target of its own: its target says *keep this share of the portfolio
in cash, wherever it is*. It works
[as in the PAC](../pac-allocator/cash-targets.md#all-the-cash), except that
the base is already everything, so nothing is added to it.

!!! example "10 % in cash"

    The total that enters the plan is 10,000.00 EUR, with targets of 60 % on
    ETF A, 30 % on ETF B and 10 % on **All the cash**. The plan aims to keep
    1,000.00 EUR in cash, on whichever Broker.

A **Now** column shows each row's weight today on the same total, for
information only: it is not a target. On **All the cash** it is today's weight
of that cash. Without that row, cash that has no entry has no row, so **Now**
can add up to less than $100\%$: the **Total** row then says how much of the
total that cash weighs today.

**Balance all**, **Balance to 100%**, the selected-rows balance, and
**Copy current distribution** work as in the PAC. **Copy current distribution**
weighs only the Assets, not the cash, and leaves the targets of the cash
entries as they are.

The **Limits** column holds a minimum and a maximum of each row's value at the
end of the plan, as in the PAC, but a percentage is counted on $F$: `35%` means
$35\%$ of the total that enters the plan. An empty field sets no limit. A limit
is a hard constraint: the plan does not end outside it, except that rounding to
the cent can push a cash entry with a very narrow band slightly past its limit,
and a note on the result then says by how much. **Check the limits** and the
**Total** row work as in the PAC, on the same total.

The value at the end of the plan includes what you already hold. With
**Invest only** nothing is sold: a minimum on an Asset makes the plan buy only
when it is above the Asset's value today, and a maximum below that value leaves
no possible plan.

With **Invest and sell**, the same maximum makes the plan sell, on the routes
where **Sell** is on; a maximum of `0` sells all you hold there. While the
strategy does not sell, the **Targets** step warns you about such a maximum.

### 🚫 Never buy an Asset {: #never-buy }

As in the PAC, a 0 % target or an empty box does not stop the plan from
[buying an Asset with money left over](../pac-allocator/routing-targets.md#never-buy).

- **You hold none of it**: give it a max of `0`.
- **You hold some**: turn **Buy** off for it on every Broker in **Routing**, so
  no more of it is bought. A max of `0` would ask to sell it all: with **Invest
  only** there is then no plan, and with **Invest and sell** the plan sells it.

---

<nav class="lf-step-nav" markdown>
[← 1. Scenario, cash, brokers and positions](scenario.md){ .lf-step-nav__prev }
[3. Strategy and calculation →](strategy.md){ .lf-step-nav__next }
</nav>
