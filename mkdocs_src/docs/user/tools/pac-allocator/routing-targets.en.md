# 🔀 2. Routing and targets

These two steps say which Broker may buy which Asset, and how the money should split among the Assets.

## 🔀 Routing {: #routing }
1. For each Broker, choose which Assets it may buy: **Allow all**, **Exclude all**, or click each one.
2. Only where you need them, set limits on a route. They are measured like that Broker's orders, in units or as an
   amount. Empty fields restrict nothing.

| Setting | What it does |
|---|---|
| **Minimum purchase** $q_{\min}$ | If the plan buys there, it buys at least this much: $q = 0$ or $q \ge q_{\min}$ |
| **Maximum purchase** $q_{\max}$ | The most the plan may buy there: $q \le q_{\max}$ |
| **Priority** | A tie-break only ($0$ = preferred), among plans equally good and with the same number of operations |
| **Price margin** $m$ | Each purchase is counted at $p\,(1 + m)$ instead of the unit price $p$, to cover a price that rises before the order |

A route never forces a purchase. To make the plan buy at least a given value of an Asset, give the Asset a minimum
in the **Targets** step.

The price margin is a reserve, not invested, and the plan counts it as a cost: the **Margin cost** part of **Costs
and fees**.

!!! example "A price margin of 0.5 %"

    An Asset priced at 100.00 is counted at 100.50. By amount, an order of 1,005.00 buys 10 units, and 5.00 stays
    aside as margin.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="pac-step-routing" alt="The Routing step: for each Broker, its order settings, Allow all, Exclude all and how many Assets it may buy; on the first Broker, excluded Assets and an allowed one with its Minimum purchase, Maximum purchase, Price margin and Priority">
</div>

## ⚖️ Targets {: #targets }

Split the money the plan can invest, the **Base of the targets**, among the Assets, any
[cash with a target](cash-targets.md#cash-as-a-target) and [**All the cash**](cash-targets.md#all-the-cash): one target $w_i$ per row in the
**Target %** column, decimals allowed. To calculate, the targets must add up to exactly 100 %.

Three actions help you get there:

- **Balance all** rescales every target and keeps their ratios. If they are all 0, every row gets an equal part.
  Rounding keeps the total at exactly 100 %.
- **Balance to 100%**, on one row, gives that row what is missing or takes away the excess. **Balance the
  selected rows to 100%** rescales only the rows you tick.
- **Copy current distribution** gives each Asset its weight today on the Brokers you tick, counting only these
  Assets and not cash. An Asset you entered by hand gets 0.

!!! example "Balance all"

    Targets of 30 %, 30 % and 20 % add up to 80 %. **Balance all** makes them 37.5 %, 37.5 % and 25 %.

**Copy current distribution** gives weights only, a base to edit and not advice. A target you changed is not
overwritten without your confirmation. An Asset with no price at all weighs what it cost you.
A cash entry keeps its own target: if the total passes 100 %, balance again.

### 📏 Limits

The **Limits** column holds a **min** and a **max** of each Asset's value at the end of the plan:

- an amount in the valuation currency, such as `500`;
- or a percentage of the money the plan can invest, such as `35%`;
- an empty field sets no limit.

Unlike a target, a limit is a hard constraint: the plan never ends below a minimum or above a maximum.

### 🚫 Never buy an Asset {: #never-buy }

A target of 0 %, or an empty box, does not keep an Asset out of the plan: money left over counts as off target, so
the plan may spend part of it there. **To never buy it, give it a max of `0`.**

!!! example "Money left over"

    You pay in 500.00 EUR. ETF A has a target of 100 % and costs 300.00 a share; ETF B has a target of 0 % and costs
    1.00. With whole shares and no costs, the plan buys 300.00 of A and also 100.00 of B, and leaves 100.00 in cash.

    With a max of `0` on B, it buys A alone and leaves 200.00.

### 💶 Cash in the targets {: #cash-as-a-target }

A row of the targets can also be cash, on one Broker or wherever it is:
see [Cash in the targets](cash-targets.md).

### 🔍 Check the limits

The **Total** row adds up the targets, the minimums and the maximums. Below the table, **Check the limits** lists
the problems as you type.

- These stop the calculation: a limit that is not an amount or a percentage, a percentage above 100 %, a minimum
  above its maximum, minimums in percent that add up to more than 100 %.
- These only warn: a minimum, or all the minimums together, above the money the plan can invest.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="pac-step-targets" alt="The Targets step of the PAC allocator: the note on what to write in the Limits column; for each Asset its distribution bar, its target percentage and its min and max fields; the Total row at 100%; Balance all, disabled because the targets are already balanced, Copy current distribution and Add a cash entry">
</div>

??? info "When Balance is not offered"

    **Balance to 100%** is not offered when the total is already 100 %. It is off, with its reason, when a target is
    not a number or when the rows you did not tick already add up to 100 % or more.

---

<nav class="lf-step-nav" markdown>
[← 1. Scenario, cash, brokers and assets](scenario.md){ .lf-step-nav__prev }
[3. FX (only when needed) →](fx.md){ .lf-step-nav__next }
</nav>
