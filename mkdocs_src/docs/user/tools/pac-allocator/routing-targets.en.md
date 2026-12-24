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

## ⚖️ Targets

Split the money the plan can invest, the **Base of the targets**, among the Assets, any
[cash with a target](#cash-as-a-target) and [**All the cash**](#all-the-cash): one target $w_i$ per row in the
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

### 💶 Cash as a target {: #cash-as-a-target }

**Add a cash entry** turns a Broker's cash in one currency into a row, like an Asset. Give it a target to keep a share
of the money there, a min or a max, or both. With no target, the row holds its limits only and does not count in the
100 %.

The target is a share of the money of the plan, not of your wealth. To keep 10 % of your **wealth** in cash, use the
[Portfolio Rebalancer](../portfolio-rebalancer/index.md).

!!! example "Keeping a share in cash"

    You invest 1,000.00 EUR with targets of 60 % on ETF A, 30 % on ETF B and 10 % on the EUR cash of one Broker. With
    prices that divide exactly and no costs, the plan buys 600.00 of A and 300.00 of B, and leaves 100.00 in that cash.

An **External account** only pays the Brokers: it receives no contribution. To keep part of a contribution in that
account's cash, add it as a **Manual Broker**.

A target on a cash entry stops the calculation in two cases, and the message names the cash:

- money already in that cash has no route to a purchase: untick it in the Cash step, add a route, or remove the target;
- no money you chose can get into that cash: choose cash there, add a route to it, or remove the target.

### 🧺 All the cash {: #all-the-cash }

**All the cash** is one row for the cash that has no target of its own, on any Broker and in any currency.
Contributions the plan does not deposit count in it too. There is only one.

Click **Add a cash entry**, choose **All the cash** (*any Broker, any currency*), then give it a target, a min or a
max. Its target counts in the 100 %, like any row.

- A cash entry at 0 %, or with an empty target, is inside it, limits included: its row says
  *included in «All the cash»*.
- A cash entry with a target above 0 % stays outside. **All the cash** is then named **Cash · everything else**.
- It moves nothing: its target asks for no exchange and no transfer, it takes the money where it is.

**With a target above 0 %, the Base of the targets is all the money you chose**, also what sits where you cannot buy
and what stays in the account you deposit from. With limits only, the base does not change.

Its limits apply to the cash left at the end of the plan, not to what is spent in costs. Its minimum does not add to
the minimums of the entries inside: the larger of the two counts. Those inner minimums cannot add up to more than
its maximum.

With a target above 0 %, the calculation is refused (*No cash can take this target…*) only when every cash that could
hold money has its own entry with a target and you add no contribution. Remove one of those entries, or
**All the cash**.

!!! example "10 % in cash, wherever it is"

    You choose 1,500.00 EUR: 1,000.00 where the plan can buy, and 500.00 on a Broker where nothing can be bought.
    Targets are 60 % on ETF A, 30 % on ETF B and 10 % on **All the cash**, so the base is 1,500.00.

    The 500.00 left there is already more than the 150.00 asked for cash. With prices that divide exactly and no
    costs, the plan invests all 1,000.00: 725.00 in A and 275.00 in B, each 175.00 short of its ideal value.

### 🔍 Check the limits

The **Total** row adds up the targets, the minimums and the maximums. Below the table, **Check the limits** lists
the problems as you type.

- These stop the calculation: a limit that is not an amount or a percentage, a percentage above 100 %, a minimum
  above its maximum, minimums in percent that add up to more than 100 %.
- These only warn: a minimum, or all the minimums together, above the money the plan can invest.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="pac-step-targets" alt="The Targets step of the PAC allocator: the note on what to write in the Limits column; for each Asset its distribution bar, its target percentage and its min and max fields; the Total row at 100%; Balance all, disabled because the targets are already balanced, Copy current distribution and Add a cash entry">
</div>

??? info "Rounding and a narrow cash band"

    Rounding to the cent can push a cash entry with a very narrow band slightly past its limit. A note on the result
    then says by how much.

??? info "When Balance is not offered"

    **Balance to 100%** is not offered when the total is already 100 %. It is off, with its reason, when a target is
    not a number or when the rows you did not tick already add up to 100 % or more.

---

<nav class="lf-step-nav" markdown>
[← 1. Scenario, cash, brokers and assets](scenario.md){ .lf-step-nav__prev }
[3. FX (only when needed) →](fx.md){ .lf-step-nav__next }
</nav>
