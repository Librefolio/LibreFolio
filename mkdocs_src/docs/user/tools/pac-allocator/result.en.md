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
  let the Broker that holds it buy an Asset with a target above 0 % (**Routing** step).
- **No plan within the limits**: try a lighter search, with fewer Assets or routes, a lower **Maximum purchase**, or a
  larger **Increment**.
- A timeout, a full queue or a crashed worker is a platform error, not a conclusion about your scenario. Your draft
  stays intact: try again later, and if the tool is unavailable see
  [Settings → About → Plugin diagnostics](../../settings/about/index.md).

---

## 🗂️ How a plan is laid out

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="pac-result-plan" alt="The Operational plan: numbered steps, first the transfers and the deposit that bring the cash to a Broker, then a currency exchange with its rate, each with its amount; then that Broker's orders, with Instruction, Price, Order amount and Fee; and the next Broker's orders">
</div>

The sections of a plan, from the key figures to the proof, and the detail of one order:
[How a plan is laid out](plan-layout.md).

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
