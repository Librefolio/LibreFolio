# 📊 4. Reading the result {: #reading-the-result }

A calculated plan opens with the same header as in the PAC: the
[**How good it is** and **Score** boxes](../pac-allocator/result.md), the outcome badges, the **Score** with its
$\lambda$, **Distance in money** $D/F$, and **Costs and fees** $C$ (with **Target first**, the distance and the costs
apart), and the notes. The outcomes (**Plan available** with
**Proven optimal** or **Local optimum**, **No operation**,
**Infeasible with these constraints**, **No plan within the limits**,
**More data needed**, **Input not valid**, **Scenario not supported**) mean
what they mean in the PAC: see
[Reading the result](../pac-allocator/result.md) in the PAC allocator.

When no plan exists and the **Targets** step carries limits, the notice reads
**No solution with these limits** and lists every row with a limit, its
minimum and maximum, each with a link to the **Targets** step. The planner
does not choose which limit to relax.

## 🗂️ How a plan is laid out

1. **Key figures**:
    - **Worth today**: the whole portfolio today, $F$: the Assets you hold at
      their quote price, plus every cash and contribution chosen for the plan.
      Below it, the two parts, **Assets** and **Cash**.
    - **Worth after**: the whole portfolio after the plan, the Assets and the
      cash left. It is today's value less the costs and fees.
    - **Costs and fees**: what the plan costs you, $C$, with its parts below.
    - **Largest gap from target**: how far the row furthest from its target is
      after the plan, in percentage points, with the same figure before the
      plan. Assets and cash entries count, **All the cash** with a target
      included; the part with no target does not.
    - **Left in cash**: all the cash at the end of the plan, with, currency by
      currency, how much there was at the start and how much is left. The tax you
      set aside stays on the Broker but is not counted here: you cannot spend it.
    - **Orders**: how many orders the plan asks you to place, with how many
      Brokers, transfers, and currency exchanges it involves.
2. **Allocation per entry**: for every Asset and every cash entry, its
   **Share today** and **Value today**, its **Target share** and
   **Ideal value**, its **Final share** and **Final value**, the
   **Gap from ideal**, the **Value bought** and, when the plan sells, the
   **Value sold**. Every share is a share of the
   whole portfolio today, cash included. Two last rows split what has no
   target: **Cash with no target** and **Costs and fees**. When a row has a
   limit, **Minimum** and **Maximum** columns appear.
    - With a target, the
      [**All the cash**](routing-targets.md#targets) row takes the place of
      **Cash with no target**.
    - With limits only, it is an extra row that repeats **Cash with no
      target**, to compare with your limits. It does not add to the 100 %.
3. **Operational plan**: the steps to follow, numbered: deposits, transfers,
   currency exchanges, and the tables of orders, one per Broker (**Purchases
   on** or **Sales on** followed by its name). An order's detail works as in the
   PAC.

    <div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
        <img class="gallery-img" data-category="tools" data-name="rebalancer-result-plan" alt="The Operational plan in numbered steps: a deposit to the Broker, then the table Sales on Interactive Brokers, selling 6 units of Apple, with its price, gain and tax, then Purchases on Interactive Brokers, buying 5 units of Microsoft">
    </div>

    - Without sales, the purchases come after the other steps. With sales,
      follow the numbers: each sale comes before what it pays for.
    - On each Broker, the sales at a loss come first.
    - A sale's detail adds the gain or loss, the fee, the foreign withholding,
      the tax (**withheld by the Broker** or **to set aside**), and **Net you
      can spend**.
    - A sale at a loss made to offset a gain, of an Asset that was not above its
      target, is marked **offsetting**.

4. **Taxes of the plan** (only when the plan sells): what the Broker withholds,
   what you set aside, and the foreign withholding. Then one row per place (a
   Broker that withholds, or those you declare together) and basket, gains
   without one included: gains, losses, earlier losses used, taxable amount,
   tax, and losses left.

    Below, the gains and losses by Asset type, and **To set aside**, per Broker
    and currency. See [Taxes on sales](tax.md).

    <div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
        <img class="gallery-img" data-category="tools" data-name="rebalancer-result-taxes" alt="The Taxes of the plan section: the tax withheld by the Broker, the tax reserved by you and the foreign withholding tax; the table by place and basket, with gains, losses, taxable amount and tax; the gains and losses by Asset type; and To set aside, per Broker and currency">
    </div>

5. **Exposures – today, after the plan, target**: how the whole portfolio,
   cash included, spreads by Asset type, sector, and country, today, after the
   plan, and at your target. Cash is the last row of each chart. The charts do
   not change the plan.
6. **Balances per Broker and currency**: how each cash balance moves, with
   **Transfers in** and **Transfers out** among the columns, and what is left.
7. **Proof and solver**: as in the PAC.

Privacy mode hides the same figures as in the PAC, and the quantities of your
positions too.

---

## 🔗 Related

- ⚖️ **[Portfolio rebalancer](index.md)** — the steps of the planner and its limits
- 📊 **[Reading the result in the PAC allocator](../pac-allocator/result.md)** — the outcomes and the header in detail

<nav class="lf-step-nav" markdown>
[← 3. Strategy and calculation](strategy.md){ .lf-step-nav__prev }
</nav>
