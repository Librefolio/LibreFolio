# 🧠 4. Strategy and calculation

The last steps say how much the plan may spend to get closer to the targets, check the draft and run the calculation.

## 🧠 Strategy

The strategy is **Proportional**: it buys so that the money you invest splits among the Assets as close as possible
to your targets. It only buys; it never sells.

Choose the **Target fidelity**: how much the plan may spend to get closer to the targets.

| Level | What the plan does |
|---|---|
| **Cost-aware** | Moves only for large deviations |
| **Balanced** (default) | A middle way |
| **Faithful to the target** | Moves for small deviations too |
| **Target first** | Pays any cost to get closer |
| **Custom** | You write how much you accept to spend for the reference row of the table below |

### 💰 Maximum acceptable cost

The table turns the fidelity into money. Each row is an amount of money in the wrong place; each cell is the most
the plan may spend to put it back where the targets want it. If putting it back costs more, the plan leaves the gap.

- The **reference** row is a round figure, a power of ten from 10 to 10,000 (1,000 to 1,000,000 in a currency without
  cents, such as the yen): the one nearest to 5 % of the base of the targets. On a very small or very large base it
  stays at the first or the last of them.
- The other rows are a fifth, half and twice the reference.
- With **Custom**, the figure you write is the cell of the reference row. **Target first** has no column: it has no
  maximum.

!!! example "A base of 47,000 €"

    The rows are 200, 500, 1,000 and 2,000 €. With **Balanced**, putting 1,000 € back on target is worth at most
    42.55 €; with **Cost-aware**, 10.64 €; with **Faithful to the target**, 170.21 €.

So the table is not a budget the plan spends: it is the price above which the plan prefers the gap to the cost.

??? info "📐 The score the plan minimises"

    Among all the plans that respect your settings, the calculation picks the one with the lowest score

    $$
    J = \lambda\,\frac{D}{R} + C
    $$

    - $R$ is the **Base of the targets**: the cash you chose that can reach a Broker where it can buy, or a
      [cash with a target](routing-targets.md#cash-as-a-target). With a target on
      [**All the cash**](routing-targets.md#all-the-cash), it is all the money you chose.
    - $D$ is the distance from the targets. With no target on a cash, $D = \sum_i (V_i - w_i\,R)^2 + N^2$, with $V_i$
      the value of Asset $i$ after the plan, $w_i$ its target and $N$ the part of the base that ends in no Asset.
    - With a target on a cash, that cash counts like an Asset, and money spent in costs counts as if it were still
      in cash, where it weighs most. So paying a fee never brings the plan closer.
    - With a target $w$ on **All the cash**, the cash with no target of its own is measured from $w\,R$, not from zero.
    - Values are at the quote price, without fees or margin. $D/R$ is the **Distance in money** of the result.
    - $C$ is **Costs and fees**: fees, exchange spreads, price margins and rounding.
    - $\lambda$ is $1/4$ for **Cost-aware**, $1$ for **Balanced**, $4$ for **Faithful to the target**; for
      **Custom**, the value worked out from your figure.

    Moving $d$ from where there is too much to where it is missing shortens $D$ by about $2\,d^2$, so a cell of the
    table is $2\,\lambda\,d^2 / R$. **Target first** has no $\lambda$: it first makes $D$ as small as it can, then,
    among those plans, $C$.

??? info "Ties: when two plans score the same"

    Among plans with the same score the calculation prefers, in order: the fewest operations (orders, cash movements
    and exchanges), the smallest sum of the **Priority** numbers used, then a fixed order of Assets and Brokers.

    Several plans can reach exactly the same best score: each is optimal, and the calculation proves only that the
    score cannot be beaten. A plan from a search stopped by a time or node limit is not proven, and the same data may
    give a different one.

## ✅ Review {: #review }
A last check before the calculation:

1. Read the summary of each step. A step with something missing is flagged, with a link to it.
2. Fold out **Calculation data** to see the complete copy that will be sent: the calculation receives this, and only
   this.
3. Click **Calculate plan**.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="pac-step-review" alt="The Review step: the summary of each step, with the Targets step flagged; the field still to complete before calculating, with a link to its step; Calculation data folded; and Calculate plan, disabled until that field is completed">
</div>

??? info "A very large scenario is refused"

    A scenario past the size the tool accepts is not calculated, and the steps that show figures say so before you
    click **Calculate plan**. Leave out some Assets or Brokers, or switch off routes you do not need. An Asset with many
    countries and sectors weighs the most.

## ⏳ While it calculates {: #while-it-calculates }
The planner shows **Calculation in progress** and locks the configuration. **Stop the calculation**
ends it; the configuration stays as it is.

The calculation runs three searches. On a server with fewer than three usable processors they take turns, and the
panel says which turn it is on. While they search, its bar counts the seconds against their time limit; before and
after, it only moves.

If you change the draft after a result, a **Result not up to date** banner appears: the old figures stay readable,
but no longer describe the draft.

- **Back to Review** returns to the last step.
- **Discard the previous result** removes the old result and takes you there too.

### 🔁 Keep searching, or keep the plan {: #keep-searching }

When the search stops at its time limit with a plan it could not prove the best, the page shows that plan and asks
what to do. When it is known, it also says how far at most the plan is from the best possible.

- **Keep searching** runs one more round, from where the last one stopped and with the whole time again.
- **This is fine** keeps the plan. During a further round this button takes the place of **Stop the calculation**, and keeps
  the plan already found.

With no answer in 2 minutes, the search is closed and the plan stays. A further round can only improve the plan: you
never lose the one you see.

<!-- [Screenshot Placeholder: pac-search-paused — the strip above a plan not proven the best, with Keep searching and This is fine] -->

!!! example "One more round"

    The first round stops with a plan at most 4.20 € from the best possible. You click **Keep searching**, and the
    second round brings that to 0.90 €. You click **This is fine**: another wait could improve the plan by 0.90 € at
    most.

The page asks only about a plan that more searching can improve: never about a **Proven optimal** one, nor when there
is no plan.

??? info "Why a search closes early"

    The plan stays, and a line says why the search was closed:

    - another calculation needed its place on the server;
    - you asked for a new plan in another tab;
    - the server had no memory for another round;
    - the server is stopping;
    - the connection with the server dropped;
    - the next search stopped on an error;
    - you went back to the configuration, or changed it.

---

<nav class="lf-step-nav" markdown>
[← 3. FX (only when needed)](fx.md){ .lf-step-nav__prev }
[5. Reading the result →](result.md){ .lf-step-nav__next }
</nav>
