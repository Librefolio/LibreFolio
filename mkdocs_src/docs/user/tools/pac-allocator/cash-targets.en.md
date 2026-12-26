# 🪙 Cash in the targets

In the [Targets step](routing-targets.md#targets), a row can also be cash: a Broker's cash in one currency, or all the
cash with no target of its own.

## 💶 Cash as a target {: #cash-as-a-target }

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

??? info "Rounding and a narrow cash band"

    Rounding to the cent can push a cash entry with a very narrow band slightly past its limit. A note on the result
    then says by how much.

## 🧺 All the cash {: #all-the-cash }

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

---

<nav class="lf-step-nav" markdown>
[← 2. Routing and targets](routing-targets.md){ .lf-step-nav__prev }
[3. FX (only when needed) →](fx.md){ .lf-step-nav__next }
</nav>
