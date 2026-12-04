---
title: PAC allocator
description: Plan the purchases that bring a new investment as close as possible to its target allocation, in whole units or by amount, without placing orders.
---

# 🧮 PAC allocator

The **PAC allocator** answers one question:

> With the money available for this contribution cycle, which purchases bring
> my allocation as close as possible to its target?

Open **Tools** from the sidebar and click the PAC allocator card: it opens a
guided planner. You describe a scenario step by step, press **Calculate plan**,
and get a purchase plan to evaluate. It is a simulation: nothing is bought and
no order is sent to a Broker.

## 🗺️ Using the planner

The planner guides you through these steps, in order. The **FX** step appears
only when the scenario needs exchange rates.

### 🎬 Scenario

You plan a new investment, a "pure PAC": the calculation starts from an empty
portfolio, so what you already hold is not counted, and it splits the cash you
choose among the Assets, as close as possible to the target weights. If you
already hold a portfolio and want the plan to start from it, use
**Invest only** in the [Portfolio rebalancer](../portfolio-rebalancer/index.md),
the same planner with your positions in it.

Here you set the **Valuation currency**, in which amounts are compared and
summarized. At first it is the **Default Currency** of your preferences. Money
stays in its own currency: every exchange needed appears in the plan.

The reference date is always today: the planner sets it again before every
copy from LibreFolio and before every calculation.

### 💰 Cash

Where does the money come from? You can combine several sources:

- **From your Brokers**: cash already on your Brokers in LibreFolio. You choose
  how much of it to use.
- **New contribution**: new money you add, such as the PAC instalment.
- **External account**: a balance on an account not registered in LibreFolio,
  for example at your bank. You declare how much is there and how much to use.
  Nothing is bought from an external account: its money is sent to a Broker.

The Broker that receives a contribution or an external account's money is
chosen in the **Brokers** step. Each amount stays in its own currency.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="pac-step-liquidity" alt="The Cash step, beside the list of steps: cash from a Broker, with the amount to use out of what is available; a new contribution, with its amount and currency; and an external account, with its declared cash and the amount to use">
</div>

### 🏦 Brokers

Add the Brokers where the plan may buy: **Choose existing Broker** copies one
of yours, and **Manual Broker** adds one by hand. Either way they are scenario
data: editing them here leaves the Broker unchanged. A copied Broker brings the
order modes, fees, and currency conversion recorded for it in LibreFolio, when
it has them; otherwise you set them here. **Restore the copied values** brings
back what was copied.

For each currency you buy in, set:

- The order mode: **By number of units** or **By amount**.
- The **Increment** $\Delta$: every proposed order is a whole multiple of it.
  With $q$ the size of an order, in units or as an amount:

    $$
    q = k\,\Delta, \qquad k = 0, 1, 2, \dots
    $$

    By number of units, $\Delta$ is a whole number: $\Delta = 1$ means whole
    units only. By amount, $\Delta$ is the smallest amount you can enter, such
    as $\Delta = 0.01$, and the units you get can be fractions of a unit.

- The **Purchase fee**: a **Fixed part** $f$ plus a **Percentage** $r$ of the
  order amount $A$, price margin included. The **Minimum** $f_{\min}$ and the
  **Maximum** $f_{\max}$ limit the percentage part only, and an empty
  **Maximum** sets no upper limit:

    $$
    \text{fee} = f + \min\big(\max(r\,A,\ f_{\min}),\ f_{\max}\big)
    $$

    The fee is charged on every order, and no order means no fee. It is paid
    from your cash and is not invested. For example, with $r = 0.19\%$,
    $f_{\min} = 1.50$, $f_{\max} = 18$ and no fixed part, an order of $500$
    pays $1.50$, one of $2{,}000$ pays $3.80$, and one of $20{,}000$ pays $18$.

Each Broker also has two settings of its own:

- **Usable cash**: the money the plan may use to buy there, that is the
  Broker's own cash plus the contributions and other accounts you allow. All
  of them are allowed at first: you can exclude a source, cap how much of it
  is used there, and give it a **Priority** ($0$ = preferred).
- **Currency conversion**: **You convert before buying** or
  **The Broker converts when you buy**. Both convert at the rate of the **FX**
  step minus the spread, so the calculation is the same either way: only the
  way the plan shows the conversion changes.

On a copied Broker, **Save to the broker** writes back to the Broker in
LibreFolio the order mode, the **Increment**, and the **Purchase fee** of each
currency of the scenario, and the **Currency conversion**: the planner reads
the Broker again, lists what would change currency by currency, and writes
only after you **Confirm**. The Broker's other currencies and its tax regime
stay as they are; a sale fee set to be the same as the purchase fee follows
the new purchase fee.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="pac-step-brokers" alt="The Broker editor, as scenario data that leaves the Broker unchanged: under How you buy, currency by currency, the Order type By amount, the Increment and the Purchase fee with its minimum, percentage, maximum and fixed part; Currency conversion with The Broker converts when you buy selected; Save to the broker and Apply to the draft">
</div>

Not supported yet: a tax regime, losses, and sell fees for a Broker. They
concern sales, and the PAC only buys.

### 💼 Assets

Add the Assets the plan may buy, in any mix:

- search the Assets registered in LibreFolio;
- add **Your Assets**: those with an open position today in your Brokers,
  added as rows only, without quantities;
- add a **Manual Asset**.

Each price is either:

- **Auto**: the latest price stored in LibreFolio, read again just before the
  calculation. No data provider is called.
- **Manual**: your own price, used as typed and never read again.

A missing price stays in the draft: the calculation asks for it.

The composition by country, sector, and type, copied from the Asset or typed,
feeds only the exposure maps and bars of the result, not the calculation.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="pac-step-assets" alt="The Assets step: Search Asset, Your Assets and Manual Asset, then an Asset from LibreFolio priced Auto, another priced Manual, and a Manual Asset with its Manual badge, each with its price and composition">
</div>

### 🔀 Routing

For each Broker, choose which Assets it may buy: **Allow all**,
**Exclude all**, or click each one.

Then, only where you need them, set limits on each route. They are measured
like that Broker's orders, in units or as an amount. With $q$ the purchase of
the Asset on that Broker:

- **Minimum purchase** $q_{\min}$: if the plan buys there, it buys at least
  this much, so $q = 0$ or $q \ge q_{\min}$.
- **Maximum purchase** $q_{\max}$: the most the plan may buy there,
  $q \le q_{\max}$.

A route never forces a purchase: **Minimum purchase** only applies if the plan
buys there. To make the plan buy at least a given value of an Asset, give the
Asset itself a minimum, in the **Limits** column of the **Targets** step.

Two more settings shape how the plan buys there:

- **Priority** ($0$ = preferred): a tie-break only. It chooses among plans
  equally good on the objective of the **Strategy** step and with the same
  number of operations.
- **Price margin** $m$: each purchase is counted at $p\,(1 + m)$ instead of
  the price $p$ of one unit, to cover a price that rises before the order. A
  margin of $0.5\%$ on a price of $100$ counts $100.50$. The difference is a
  reserve, not invested, and the plan counts it as a cost: the
  **Margin cost** part of **Costs and fees**. By amount, an order of $A$ buys
  $A / \big(p\,(1 + m)\big)$ units.

Empty fields restrict nothing.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="pac-step-routing" alt="The Routing step: for each Broker, its order settings, Allow all, Exclude all and how many Assets it may buy; on the first Broker, excluded Assets and an allowed one with its Minimum purchase, Maximum purchase, Price margin and Priority">
</div>

### ⚖️ Targets

Here you split among the Assets the cash the plan can invest, the
**Base of the targets** of the result: one target $w_i$ per Asset, in the
**Target %** column, decimals allowed. To calculate, the targets must add up to
exactly $100\%$:

$$
\sum_i w_i = 100\%
$$

Two actions help you get there:

- **Balance all** rescales every target, keeping their ratios:

    $$
    w_i' = \frac{w_i}{\sum_j w_j} \cdot 100\%
    $$

    If they are all $0$, every Asset gets an equal part. Rounding keeps the
    total at exactly $100\%$. To change only some rows, **Balance to 100%** on
    a row gives that Asset what is missing, or takes away the excess, and
    **Balance the selected rows to 100%** rescales only the rows you tick.
    It is not offered when the total is already $100\%$, and it is off, with
    its reason, when a target is not a number or when the rows you did not
    tick already add up to $100\%$ or more.

- **Copy current distribution** reads how much each of these Assets weighs
  today in the Brokers you tick, counting only these Assets and not cash.
  With $H_i$ the market value of Asset $i$ held there today — what it cost
  you, for an Asset with no price at all, whose **Valuation** reads *valued
  at cost · no price*:

    $$
    w_i = \frac{H_i}{\sum_j H_j} \cdot 100\%
    $$

    The weights are rounded to $0.01$ percentage points and still add up to
    exactly $100\%$, and an Asset you entered by hand gets $0$. These are
    weights only, a base to edit and not advice: you see them before using
    them, and a target you changed is not overwritten without your
    confirmation.

The **Limits** column holds a minimum and a maximum (**min** and **max**) of
each Asset's value at the end of the plan. Write an amount in the valuation
currency (`500`) or a percentage of the cash the plan can invest (`35%`); an
empty field sets no limit. Unlike a target, a limit is a hard constraint: the
plan does not end below a minimum or above a maximum. Only rounding to the
cent can push a cash entry with a very narrow band slightly past its limit,
and a note on the result then says by how much. **Add a cash entry** turns
a Broker's cash in one currency into a row with limits only, how much must stay
there at least or at most: it has no target and does not count in the
$100\%$.

The **Total** row at the bottom of the table adds up the targets, the minimums,
and the maximums, a percentage counted on the cash the plan can invest. Below
the table, **Check the limits** lists the problems as you type. A limit that is
not an amount or a percentage from $0$, a percentage above $100\%$, a minimum
above its maximum, or minimums in percent that add up to more than $100\%$
stop the calculation until you fix them. Once the planner has counted the cash
the plan can invest, it also warns when a minimum alone, or the minimums
together, are above it; these warnings stop nothing, and **Calculate plan**
checks them again.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="pac-step-targets" alt="The Targets step of the PAC allocator: the note on what to write in the Limits column; for each Asset its distribution bar, its target percentage and its min and max fields; the Total row at 100%; Balance all, disabled because the targets are already balanced, Copy current distribution and Add a cash entry">
</div>

### 💱 FX (only when needed)

This step appears only when the scenario needs exchange rates. It holds one
rate $x$ per currency pair in play, each **Auto** or **Manual**:

- **Auto**: the latest valid rate stored in LibreFolio, read when the step opens and
  again just before the calculation. No data provider is called. A stored rate
  the planner cannot use (0 or infinite, which an older version could save) is
  skipped for the previous valid one, with a warning that names the pair, the day
  skipped and the day used: correct that day in the pair's **Edit Rates**; until
  then the results may be slightly approximate.
- **Manual**: your own rate.

It also holds one **Conversion spread** $s$: a percentage of every converted
amount, kept as a margin for a change in the official rate or for Broker
fees. Converting an amount $D$ at the rate $x$ (units received for each unit
converted) gives

$$
D \cdot x\,(1 - s)
$$

instead of $D \cdot x$. Valuation, which compares and sums amounts in the
valuation currency, uses the official rate $x$ without spread; conversions use
the rate with the spread, $x\,(1 - s)$.

The rates must also agree with each other, so that no conversion creates
value: with cash in CHF, an Asset in USD and valuation in EUR, for example,
one CHF converted into USD after the spread may not be worth more in EUR than
one CHF,

$$
x_{\text{CHF} \to \text{USD}}\,(1 - s)\,x_{\text{USD} \to \text{EUR}}
\le x_{\text{CHF} \to \text{EUR}}
$$

and the same holds for every conversion the plan may need between two
currencies other than the valuation currency. Otherwise the calculation does
not start and the outcome is **Input not valid** (see
[Reading the result](#reading-the-result)): the cause can be a **Manual** rate
or **Auto** rates from different days or sources, so align the rates or set a
**Conversion spread** that covers the difference. Only a gap small enough to
come from storing rates with ten decimals is tolerated: the conversion then
uses the rate through the valuation currency when that is lower,

$$
\min\left(x_{\text{CHF} \to \text{USD}}\,(1 - s),\;
\frac{x_{\text{CHF} \to \text{EUR}}}{x_{\text{USD} \to \text{EUR}}}\right)
$$

so it still creates no value. When the rates agree, this rate is the usual
$x\,(1 - s)$. Your rates are not changed: each conversion of the plan shows
the rate it starts from as *spot* and the rate it uses as *effective*.

Every amount the plan books is rounded once, on its exact final value, to the
smallest unit of its currency (the cent for EUR or USD), and always against
the plan: amounts it receives (what a conversion delivers) are rounded down,
amounts it pays (the cost of an order and its fee) are rounded up. So rounding
never improves a plan, and splitting a conversion into smaller ones gains
nothing. The **Rounding**
column of **Balances per Broker and currency** shows how much of each row
comes from rounding: ≈ marks a figure shown rounded, as when the exact
difference has no finite decimal form (for example after converting USD → EUR
at $1/1.085$), and a difference below the smallest unit keeps the digits it
needs, such as ≈ −0.0022 rather than ≈ −0.00.

When LibreFolio has no rate for a pair, the step offers **Add the pair** or
**Download the rates**: each opens the matching window of the FX page, and
nothing is added or downloaded until you confirm there.

Not supported yet: a different exchange rate or spread per Broker, a safety
margin on the rate, a conversion fee on top of the spread, and conversions in
more than one step (for example EUR → USD → CHF).

### 🧠 Strategy

The strategy is **Proportional**: it buys so that the money you invest splits
among the Assets as close as possible to your targets. Purchases only: it sells
nothing.

Below it you choose the **Target fidelity**: how much putting back what is off
target is worth to you, that is how much the plan may spend to get closer to
the targets.

- **Cost-aware**: it moves only for large deviations.
- **Balanced**, the default: a middle way.
- **Faithful to the target**: it moves for small deviations too.
- **Target first**: it pays any cost to get closer.
- **Custom**: you write how much you accept to spend for the reference row of
  the table below.

Among all the purchase plans that respect your settings, the calculation picks
the one with the lowest score

$$
J = \lambda\,\frac{D}{R} + C
$$

- $R$ is the **Base of the targets**: the cash you chose that can reach a
  Broker where it can buy (in a PAC nothing is already invested).
- $D$ is the distance from the targets:

    $$
    D = \sum_i \big(V_i - w_i\,R\big)^2 + N^2,
    \qquad N = R - \sum_i V_i
    $$

    where $V_i$ is the value of Asset $i$ after the plan, $w_i$ its target, so
    that $w_i\,R$ is its ideal value, and $N$ the part of the base that ends in
    no Asset. Values are in the valuation currency, at the quote price, without
    fees or price margin. Squaring makes big gaps weigh more; $D/R$ is the
    **Distance in money** of the result.

- $C$ is **Costs and fees**: what the plan costs you, that is fees, currency
  exchange spreads, price margins, and rounding.
- $\lambda$ comes from the fidelity: $1/4$ for **Cost-aware**, $1$ for
  **Balanced**, $4$ for **Faithful to the target**, and for **Custom** the
  value worked out from the figure you write.

**Target first** has no $\lambda$: the plan first makes $D$ as small as it
can, then, among those plans, $C$.

The table **Maximum acceptable cost** turns the fidelity into money. Each row
is an amount of money in the wrong place $d$. The **reference** row is a round
figure, a power of ten: the one nearest to $5\%$ of the base of the targets,
from $10$ to $10\,000$ in euros or dollars (in a currency without cents, such as
the yen, from $1\,000$ to $1\,000\,000$). The other rows are a fifth, half and
twice the reference: with a base of $47\,000$ €, they are $200$, $500$,
$1\,000$ and $2\,000$ €. Each column is a fidelity level, and its cell is the
most the plan may spend to put that money back where the targets want it:

$$
\frac{2\,\lambda\,d^2}{R}
$$

because moving $d$ from where there is too much to where it is missing
shortens $D$ by about $2\,d^2$. If putting it back costs more, the plan leaves
it where it is. So the table is not a budget the plan spends: it is the price
above which the plan prefers the gap to the cost. The line above the table
names the base of the targets the figures hold for, and when that base is zero
a line says there is no money to invest yet. **Target first** has no column,
because it has no maximum: it first gets as close as it can, then picks the
way that costs least. With **Custom**, the figure you write is the cell of the
reference row; its column appears beside the others, and stays there for
comparison when you choose another level.

Among plans with the same score, the calculation prefers the fewest operations
(orders, cash movements, and currency exchanges), then the smallest sum of the
**Priority** numbers of the orders and cash sources the plan uses, then a fixed
order of Assets and Brokers. With the same data, no plan beats the score of a
plan marked **Proven optimal**, within the solver's small calculation margin.
When several plans reach that score, these preferences do not always settle on
one: the calculation then shows one of them, and another calculation may show
another, since each one starts its searches from new random starting points.
A search stopped by a time or node limit may also give a different plan.

??? info "Why the best plan is not always unique"

    In optimization theory, a plan is *optimal* when no other plan has a better
    score. Nothing makes it the only one: several plans can reach exactly the
    same best score, and each of them is optimal. What the calculation proves
    is that the score cannot be beaten, within the solver's small calculation
    margin; it does not prove that only one plan reaches it. Wikipedia's
    [Mathematical optimization](https://en.wikipedia.org/wiki/Mathematical_optimization#Multi-modal_or_global_optimization)
    page says the same in its section on multi-modal optimization: many good
    solutions can share the same value.

### ✅ Review

A last check before the calculation. It lists the complete copy that will be
sent (the backend receives this copy, and only this), flags the fields still
to complete, and offers **Calculate plan**.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="pac-step-review" alt="The Review step: the summary of each step, with the Targets step flagged; the field still to complete before calculating, with a link to its step; Calculation data folded; and Calculate plan, disabled until that field is completed">
</div>

### 📋 Copied or typed values

The planner works without any registered Broker or Asset: everything can be
typed. When you would rather start from your LibreFolio data, you copy it with
an explicit action: **Choose existing Broker**, **From your Brokers**, the
Asset search or **Your Assets**, and **Copy current distribution**. In the
**FX** step, an **Auto** rate is read from LibreFolio as soon as the step opens.

Each value shows where it came from (**Copied**, **Manual**, or **Modified**),
and a copy also shows its date. A copy does not follow its source while you
edit, and a copy you modified can be restored.

When you press **Calculate plan**, the planner first reads again from
LibreFolio the prices, rates, and balances you copied and have not changed.
Values you typed or changed stay as they are. If that read fails, nothing is
calculated: you can **Try again**, or **Calculate with the copied data** to use
the earlier copies.

### ⏳ While it calculates

While the request is active, the planner shows **Calculation in progress** and
the configuration is locked. **Stop waiting** stops only the wait: the server
may finish anyway, and that answer is discarded.

If you change the draft after a result, a **Result not up to date** banner
appears: the previous values can still be consulted, but they no longer
describe the current draft. From the banner, **Back to Review** returns to the
last step, and **Discard the previous result** removes the old result and takes
you there too.

## 📊 Reading the result {: #reading-the-result }

A calculated plan opens with a header: the scenario date, the valuation
currency, the draft revision, and the backend version, then a row of badges.
Each badge explains itself when you point at it, tap it, or focus it. A plan
also shows its **Score**, the $J$ of the **Strategy** step, whose explanation
gives its $\lambda$, its **Distance in money** $D/R$, and its
**Costs and fees** $C$; with **Target first**, the **Distance in money** and
the **Costs and fees** are shown apart. Beside them, a badge counts the notes
the calculation left; the notes are listed just below, under
**Notes on the calculation**. **Edit configuration**
takes you back to the **Review** step, and **Calculate new plan** runs the
calculation again.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="pac-result" alt="A calculated plan: the header with its outcome badges, the Score and the notes, Edit configuration and Calculate new plan; the Key figures, with the parts of most of them and, under Left in cash, the cash at the start and at the end currency by currency, beside the Calculation box; and the Allocation per entry table, with each Asset's target share beside its final share, its ideal value and its final value, then the Free cash and Costs of the base rows, each explained below the table">
</div>

A calculation ends with one of these outcomes:

| Outcome | What it means |
|---|---|
| **Plan available** | A plan that respects every constraint. A second badge says what it is worth. **Proven optimal**: the solver proved, within its small calculation margin (which grows with the amounts), that no plan has a better score (with **Target first**: a smaller distance from the targets, then lower costs and fees), and the exact check of the plan matches its numbers; the tie-breaks may have stopped earlier, since they only choose among plans just as good. **Local optimum**: the solver reached its time or node limit, its own numbers do not match the exact check of the plan, or no second search confirmed the plan; it is then the best plan found, but it is not proven to be the best. When the solver's bounds allow it, the badge also says at most how much better the best plan should be, as **Local optimum (within …)**, with that amount in the parentheses: an estimate from the solver's bounds, not a proof. |
| **No operation** | With the cash you chose, no purchase meets the constraints: the plan is to do nothing. No order, no currency exchange, and no funding. |
| **Infeasible with these constraints** | Marked **Infeasibility proven**: no combination meets every hard constraint together. When the targets carry limits, the notice reads **No solution with these limits** and lists every entry with a limit, its minimum and maximum, each with a link to the **Targets** step. Otherwise it lists the cash that can reach the Brokers, with a link to the **Cash** step. The planner does not choose what to relax, and no partial plan is shown as valid. |
| **No plan within the limits** | The solver found no plan before reaching its limit, or its search ended without a plan that can be carried out; its badge reads **Optimality not proven**. This is not a proof that none exists. A lighter search helps: fewer Assets or routes, a lower **Maximum purchase**, or a larger **Increment**. |
| **More data needed** | Something is missing. Your draft is intact, and no Asset is removed silently: add the missing fact or remove the Asset yourself. |
| **Input not valid** | Some of the data are not valid. |
| **Scenario not supported** | Not an error in your data: the tool does not handle this case yet. |

Every plan shown has been checked again in exact decimal arithmetic,
independently of the solver: that is the **Verified in Decimal** badge. A last
badge tells how the search ended: **Completed** (the solver ended its search by
itself), **Time limit**, or **Node limit**. When a plan was found but the search
stopped at a limit, or on a numerical error inside the solver, a notice adds
that a better plan may exist; when the plan is proven and the limit stopped
only a tie-break, it says instead that an equally good plan may exist. The
result stays complete and can be consulted. A proven plan whose fixed order of
Assets and Brokers could not be applied carries a note that an equally good
plan may exist too. If rounding to the smallest unit of a
currency leaves a Broker slightly short, a notice says how much more cash that
Broker needs to execute the plan.

The last three outcomes mean that the calculation could not start on your
data: nothing is calculated, and the problems found are listed, with a link to
the step concerned when there is one. **Details** adds the backend code of each
problem.

Platform errors, such as a timeout, a full queue, or a crashed worker, are not
financial conclusions about your scenario: your draft stays intact, so try
again later. If the tool is unavailable, see
[Settings → About → Plugin diagnostics](../../settings/about.md).

### 🗂️ How a plan is laid out

Below the outcome, a plan is laid out in this order:

1. **Key figures**: the plan in a few numbers, **Base of the targets**,
   **Invested after**, **Left in cash**, **Cash chosen**, **Costs and fees**,
   and **Orders**, each with a **?** that explains it and, below most values,
   the parts it is made of. **Left in cash** is all the cash at the end of the
   plan; below it, currency by currency and each in its own, the cash at the
   start and at the end, and the contributions not used. **Costs and fees** is
   what the whole plan costs you, the $C$ of the **Strategy** step, with its
   parts: fees, spread loss, margin cost, and rounding. Beside the figures, the
   **Calculation** box shows how long the optimizer worked, the time it was
   allowed for each objective, how many objectives it closed, its node limit
   when it has one, and the engine.
2. **Allocation per entry**: for each Asset, its **Target share** next to its
   **Final share**, both shares of the base of the targets, with its
   **Ideal value** $w_i\,R$, its **Final value** $V_i$, and its
   **Gap from ideal** $V_i - w_i\,R$. **Value bought**, which in a PAC repeats
   the final value, is hidden at first and comes back from **Columns**. A cash
   entry with limits shows its final value and its limits only: it is not part
   of the $100\%$. Two last rows split what is not invested: **Free cash**, the
   cash of the base that the plan does not invest, contributions not used
   included, and **Costs of the base**, the fees, spreads, margins, and
   rounding paid with the cash the plan invests. The Assets and these two rows
   make $100\%$ of the base, and a note under the table explains each row. When
   an entry has a limit, **Minimum** and **Maximum** columns appear.
3. **Operational plan**: the steps to follow, in order. First the cash
   (**Available cash**, **Transfer**, **Deposit**), then the currency exchanges
   you make yourself, then one table of orders per Broker, with the
   **Instruction** to enter at the Broker, the **Price**, the **Order amount**,
   and the **Fee**. A conversion that the Broker makes by itself when you buy
   has no number: it appears above that Broker's orders as an
   **Automatic conversion**. This section is shown only when the plan has
   something to do.
4. **Exposures – ideal vs actual**: maps and bars by country, type, and sector,
   built from the compositions of the Assets. The charts do not change the
   plan.
5. **Balances per Broker and currency**: how each cash balance moves, and what
   is left.
6. **Proof and solver**: how the outcome was established. The outcome, proof,
   and stop badges, the exact value of the objective (the **Score** with its
   $\lambda$, **Distance in money**, and **Costs and fees**, or, with
   **Target first**, the distance and the costs), the tie-breaks in their
   order, the solver stages, and the backend timings.

**Allocation per entry** and **Operational plan** start open; the other
sections open on request, and **Expand all** / **Collapse all** opens or closes
them together. Without a plan (**Infeasible with these constraints** or
**No plan within the limits**), **Proof and solver** is the only section, and
the key figures show only the **Calculation** box.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="pac-result-plan" alt="The Operational plan: numbered steps, first the transfers and the deposit that bring the cash to a Broker, then a currency exchange with its rate, each with its amount; then that Broker's orders, with Instruction, Price, Order amount and Fee; and the next Broker's orders">
</div>

Click an order, or its **Detail** button, to open its detail: the instruction,
the economic quantity, the prices used (source price, mid price, and charge
price with the price margin), the cash debit and the fee, the conversions that
pay for it, and the priority, limit, and minimums of its route.
**Show provenance** lists where each value came from, **Copied** or **Manual**,
with the date and time of the copy or of your entry.

**Proof and timings**, at the top of the result, opens **Proof and solver** and
scrolls to it.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="pac-result-proof" alt="The Proof and solver section: the Outcome, Proof and Stop badges; the exact value of the Score, with its λ, Distance in money and Costs and fees; the tie-breaks in order, Fewer operations, Broker and source priority and a fixed order of Assets and Brokers; the Solver stages table; the Backend timings; and Where the time went, a bar of the calculation's phases">
</div>

Every figure comes from the backend accounting; the interface adds nothing up.
With privacy mode on (see [User preferences](../../settings/preferences.md)),
the result hides what would tell how much you own: every amount (key figures,
values, balances, order amounts, fees and costs, and the objective and solver
values measured in money, the **Score** and the **Distance in money**
included), every quantity, and the purchase limits of a route
(**Minimum purchase** and **Maximum purchase**). The amounts in the problems
listed when a calculation could not start are hidden too, and so are, in the
steps, the sums of the limits and the amounts named by **Check the limits**,
the figures of **Maximum acceptable cost**, and the **Custom** figure. Market
prices, exchange rates, percentages (targets, shares, limits in percent,
exposure weights, spreads, and margins), the $\lambda$ of the score,
increments, priorities, counts, and dates stay visible, because they say
nothing about how much you own.

## 🧮 What the calculation engine does

The engine behind this tool plans **purchases**. Given a set of Assets with
their prices, the Brokers and buy routes that can be used to reach them, the
cash and contributions available, and one target weight per Asset, it searches
for the combination of purchases that best weighs closeness to those targets
against what the purchases cost, as the target fidelity of the **Strategy**
step says.

Three properties are worth knowing, because they shape what the planner can
promise:

- **It buys in each Broker's increments.** Whole units or amounts, always in
  multiples of the increment you set: increments, fees, and the currencies
  involved are part of the problem it solves, not a rounding step applied
  afterwards.
- **Its published numbers come from exact arithmetic.** Every candidate plan is
  re-checked exactly before anything is shown. A plan that fails that check is
  never published.
- **It never passes off an unproven plan as optimal.** A plan stopped by a time
  or node limit is shown as the best one found and marked
  **Local optimum**. So is a plan whose exact check does not match the
  solver's own numbers, even when the search ended by itself. The search runs
  more than once, and a plan is proven only when a second search confirms it.
  When no plan is found, it says so instead of guessing. With amounts of around ten billion
  units of a currency or more, the solver's calculations can lose precision: the
  tool may then stop with an error, or mark the plan **Local optimum**.

A completed calculation therefore reports one of the small set of honest
outcomes listed in [Reading the result](#reading-the-result).

The engine plans purchases only, starting from an empty portfolio. A portfolio
you already hold is the starting point of the
[Portfolio rebalancer](../portfolio-rebalancer/index.md), which runs the same
engine.

## 🎯 How its target is meant to be read

The PAC allocator distributes the cash available **now** — existing cash plus
new contributions. Its targets describe how that money should be
allocated; they do not describe the final mix of a portfolio you already hold.

The calculation does not take the positions you already hold as an input at
all, so changing them cannot change what this tool plans. **Copy current
distribution** only turns them into target weights for you to edit, and those
weights do not follow later changes.

## 🚫 What this tool never does

The planner and the calculation behind it stay within the Tools platform
contract:

- it does not place orders, execute trades, or contact a Broker;
- it does not write to your Assets or transactions, and it changes a Broker
  only through **Save to the broker**, after you confirm the list of changes;
- it does not read your portfolio by itself: the calculation receives only the
  scenario sent from **Review**, and the planner reads your LibreFolio data
  only when you copy something, open the **FX** step (for its **Auto** rates),
  or save to a Broker, then again just before a calculation for the copied
  values you have not changed;
- its result is a plan to evaluate, not advice and not an instruction.

## 🔒 Your financial data

The calculation runs on the scenario submitted with the request. It is not
handed a live portfolio, a database connection, or your signed-in session, and
it produces nothing that is stored.

Your draft lives only in the open page: it is saved neither on the server nor
in the browser. Leaving the planner, or reloading or closing the tab, with a
draft in progress asks you to confirm first. Signing out or switching account
discards the draft without asking.

As always, avoid pasting real portfolio values, Broker exports, or account
identifiers into examples or support messages.

## 🔗 Related

- [Tools overview](../index.md)
- [User preferences](../../settings/preferences.md), including privacy mode
