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
      currency, how much there was at the start and how much is left.
    - **Orders**: how many orders the plan asks you to place, with how many
      Brokers, transfers, and currency exchanges it involves.
2. **Allocation per entry**: for every Asset and every cash entry, its
   **Share today** and **Value today**, its **Target share** and
   **Ideal value**, its **Final share** and **Final value**, the
   **Gap from ideal**, and the **Value bought**. Every share is a share of the
   whole portfolio today, cash included. Two last rows split what has no
   target: **Cash with no target** and **Costs and fees**. When a row has a
   limit, **Minimum** and **Maximum** columns appear.
    - With a target, the
      [**All the cash**](routing-targets.md#targets) row takes the place of
      **Cash with no target**.
    - With limits only, it is an extra row that repeats **Cash with no
      target**, to compare with your limits. It does not add to the 100 %.
3. **Operational plan**: the steps to follow, numbered. First the deposits,
   transfers, and currency exchanges, in the order shown, then the purchases,
   one table per Broker (**Purchases on** followed by the Broker's name). An
   order's detail works as in the PAC.
4. **Exposures – today, after the plan, target**: how the whole portfolio,
   cash included, spreads by Asset type, sector, and country, today, after the
   plan, and at your target. Cash is the last row of each chart. The charts do
   not change the plan.
5. **Balances per Broker and currency**: how each cash balance moves, with
   **Transfers in** and **Transfers out** among the columns, and what is left.
6. **Proof and solver**: as in the PAC.

Privacy mode hides the same figures as in the PAC, and the quantities of your
positions too.

---

## 🔗 Related

- ⚖️ **[Portfolio rebalancer](index.md)** — the steps of the planner and its limits
- 📊 **[Reading the result in the PAC allocator](../pac-allocator/result.md)** — the outcomes and the header in detail

<nav class="lf-step-nav" markdown>
[← 3. Strategy and calculation](strategy.md){ .lf-step-nav__prev }
</nav>
