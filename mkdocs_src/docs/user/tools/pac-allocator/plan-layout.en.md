# 🗂️ How a plan is laid out

**Allocation per entry** and **Operational plan** start open; the other sections open on request. **Expand all** and
**Collapse all** act on them together.

1. **Key figures**: **Base of the targets**, **Invested after**, **Left in cash**, **Cash chosen**, **Costs and fees**
   and **Orders**, each with a **?** that explains it. Below most of them, the parts they are made of. Beside them,
   the **Calculation** box: how long the optimiser worked, with its limits and, from the second round, the
   number of **Rounds**.
2. **Allocation per entry**: for each Asset, and for each cash with a target, its **Target share** next to its **Final share**, its **Ideal value**,
   its **Final value** and its **Gap from ideal**. Two last rows, **Free cash** and **Costs of the base**, close the
   100 % of the base. When an entry has a limit, **Minimum** and **Maximum** columns appear.
    - With a target, the [**All the cash**](cash-targets.md#all-the-cash) row takes the place of **Free cash**.
    - With limits only, **All the cash** is one more row, outside the 100 %, with its final value and limits.
    - Cash rows with no target can show the same money more than once: a line under the table says so.
3. **Operational plan**: the steps to follow, in order: the cash (**Available cash**, **Transfer**, **Deposit**),
   the exchanges you make yourself, then one table of orders per Broker. A conversion the Broker makes when you buy
   shows above its orders as an **Automatic conversion**.
4. **Exposures – ideal vs actual**: maps and bars by country, type and sector, from the compositions of the Assets.
   They do not change the plan.
5. **Balances per Broker and currency**: how each cash balance moves, and what is left.
6. **Proof and solver**: the outcome, proof and stop badges, the exact value of the score, the tie-breaks in their
   order, the solver stages and the timings. **Proof and timings**, at the top of the result, opens it.

!!! example "Reading one row of Allocation per entry"

    The base of the targets is 1,000.00 EUR and an ETF has a target of 60 %. Its **Ideal value** is 600.00; the plan
    buys 11 units at 52.00, so its **Final value** is 572.00 and its **Gap from ideal** −28.00.

Without a plan (**Infeasible with these constraints** or **No plan within the limits**), **Proof and solver** is the
only section, and the key figures show only the **Calculation** box.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="pac-result-plan" alt="The Operational plan: numbered steps, first the transfers and the deposit that bring the cash to a Broker, then a currency exchange with its rate, each with its amount; then that Broker's orders, with Instruction, Price, Order amount and Fee; and the next Broker's orders">
</div>

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="pac-result-proof" alt="The Proof and solver section: the Outcome, Proof and Stop badges; the exact value of the Score, with its λ, Distance in money and Costs and fees; the tie-breaks in order, Fewer operations, Broker and source priority and a fixed order of Assets and Brokers; the Solver stages table; the Backend timings; and Where the time went, a bar of the calculation's phases">
</div>

## 🔎 An order in detail

Click an order, or its **Detail** button. The detail shows the instruction, the quantity, the prices used (source,
mid, and with the price margin), the cash debit and the fee, the conversions that pay for it, and its route's
priority, limit and minimums. **Show provenance** lists where each value came from, **Copied** or **Manual**, with its
date and time.

---

<nav class="lf-step-nav" markdown>
[← 5. Reading the result](result.md){ .lf-step-nav__prev }
</nav>
