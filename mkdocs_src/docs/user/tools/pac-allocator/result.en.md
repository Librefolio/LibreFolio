# 📊 5. Reading the result {: #reading-the-result }

A calculated plan opens with a header: the scenario date, the valuation currency, the draft revision and the backend
version. Under them, two boxes sum the plan up, followed by a row of badges. Point at a badge, tap it or focus it to
read what it means.

- **How good it is** says whether the plan is [proven the best, or how far it may be from the best](#proven-or-not).
- **Score** is the plan's $J$ ([Strategy](strategy.md)): lower is better. Its title and its badge explain it, with the
  $\lambda$, the **Distance in money** and the **Costs and fees**. With **Target first**, the box shows the distance and
  the costs apart.
- A badge counts the notes the calculation left; they are listed under **Notes on the calculation**.
- **Edit configuration** takes you back to **Review**; **Calculate new plan** runs the calculation again.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="pac-result" alt="A calculated plan: the header with the How good it is and Score boxes, its outcome badges and notes, Edit configuration and Calculate new plan; the Key figures, with the parts of most of them and, under Left in cash, the cash at the start and at the end currency by currency, beside the Calculation box; and the Allocation per entry table, with each Asset's target share beside its final share, its ideal value and its final value, then the Free cash and Costs of the base rows, each explained below the table">
</div>

---

## 🏁 The outcome

| Outcome | What it means |
|---|---|
| **Plan available** | A plan that respects every constraint. A second badge says how good it is: see below |
| **No operation** | With the cash you chose, no purchase meets the constraints: the plan is to do nothing |
| **Infeasible with these constraints** | No combination meets every hard constraint together (**Infeasibility proven**). No partial plan is shown |
| **No plan within the limits** | The search found no plan before its limit (**Optimality not proven**). It is not a proof that none exists |
| **More data needed** | Something is missing. Your draft is intact: add the missing fact or remove the Asset |
| **Input not valid** | Some data are not valid |
| **Scenario not supported** | Not an error in your data: the tool does not handle this case |

For the last three outcomes nothing is calculated. The problems are listed with a link to their step; **Details**
adds the code of each problem.

### 🏅 Proven or not {: #proven-or-not }

A **Plan available** carries one of two badges:

- **Proven optimal**: no plan has a better score, within the solver's small margin — usually a few cents, up to some tens
  of cents on large amounts — and the exact check of the plan matches its numbers.
- **Local optimum**: the best plan found, but not proven the best. The search stopped at a time or node limit, its
  numbers did not match the exact check, or a second search did not confirm it. **Local optimum (within …)** says at most how much better the best plan should be:
  an estimate, not a proof. When more searching can improve the plan, the page asks whether to
  [keep searching](strategy.md#keep-searching).

In **How good it is**, a tick marks a proven plan. Otherwise the box, like the badge, goes from green to yellow the
further the plan may be from the best, and a bar shows where it stands. When that distance is not known, the box is
yellow.

!!! example "Local optimum within 2.00 €"

    The best possible plan should score at most 2.00 € less than this one. The larger the plan, the more euros it takes
    to turn the colour yellow.

<!-- [Screenshot Placeholder: pac-result-margin — the header of a plan «Local optimum within …», with the two boxes and the colour bar] -->

Every plan shown has been checked again in exact decimal arithmetic, apart from the solver: **Verified in Decimal**.
The last badge tells how the search ended: **Completed**, **Time limit** or **Node limit**.

??? info "Notices on a plan"

    - When the search stopped at the node limit, or on a numerical error inside the solver, a notice says a better plan may
      exist. When only a tie-break was stopped, it says an equally good plan may exist.
    - If rounding leaves a Broker slightly short, a notice says how much more cash that Broker needs.
    - With amounts of around ten billion units of a currency or more, the solver can lose precision: the tool may stop
      with an error, or mark the plan **Local optimum**.

### 🚧 When nothing fits

- **Infeasible with these constraints** with limits on the targets reads **No solution with these limits**. It lists
  every entry with a limit, each with a link to the **Targets** step. Otherwise it lists the cash that can reach the
  Brokers, with a link to the **Cash** step. The planner does not choose what to relax.
- In the PAC, when the plan cannot reach part of the cash you chose, **Infeasible with these constraints**, with or
  without limits, says how much. To use it, let a Broker that can buy take it (**Brokers** step, **Usable cash**), or
  let the Broker that holds it buy an Asset (**Routing** step).
- **No plan within the limits**: try a lighter search, with fewer Assets or routes, a lower **Maximum purchase**, or a
  larger **Increment**.
- A timeout, a full queue or a crashed worker is a platform error, not a conclusion about your scenario. Your draft
  stays intact: try again later, and if the tool is unavailable see
  [Settings → About → Plugin diagnostics](../../settings/about/index.md).

---

## 🗂️ How a plan is laid out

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

### 🔎 An order in detail

Click an order, or its **Detail** button. The detail shows the instruction, the quantity, the prices used (source,
mid, and with the price margin), the cash debit and the fee, the conversions that pay for it, and its route's
priority, limit and minimums. **Show provenance** lists where each value came from, **Copied** or **Manual**, with its
date and time.

---

## 🙈 Privacy mode

Every figure comes from the backend; the page adds nothing up. With privacy mode on
([User preferences](../../settings/preferences.md)), the result hides what would tell how much you own:

- **hidden**: every amount, the **Score** and the **Distance in money** included, every quantity, and a route's
  **Minimum purchase** and **Maximum purchase**;
- **visible**: market prices, exchange rates, percentages, the $\lambda$, increments, priorities, counts and dates.

The same applies in the steps: the sums of the limits, **Check the limits**, **Maximum acceptable cost** and the
**Custom** figure are hidden.

---

## 🔗 Related

- 🧮 **[PAC allocator](index.md)** — overview of the planner
- 🧠 **[Strategy and calculation](strategy.md)** — the score and the target fidelity

<nav class="lf-step-nav" markdown>
[← 4. Strategy and calculation](strategy.md){ .lf-step-nav__prev }
</nav>
