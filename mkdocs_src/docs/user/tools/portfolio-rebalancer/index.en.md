---
title: Portfolio rebalancer
description: Bring a portfolio you already hold closer to its targets with the cash you add, counting fees and costs, without placing orders.
---

# ⚖️ Portfolio rebalancer

The **Portfolio rebalancer** answers one question:

> Given what I already hold and the cash I bring in, which purchases bring my
> whole portfolio as close as possible to its targets, and what do they cost?

Open **Tools** from the sidebar and click the Portfolio rebalancer card: it
opens a guided planner. You describe a scenario step by step, press
**Calculate plan**, and get a plan to evaluate. It is a simulation: nothing is
bought and no order is sent to a Broker.

The rebalancer is the same planner as the
[PAC allocator](../pac-allocator/index.md), with one difference that changes
everything else: it starts from the **positions you hold**. The PAC splits new
money as if the portfolio were empty; the rebalancer counts your positions,
your cash and your contributions together, and moves that whole as close as
possible to the targets. Today it does this by **buying only**: it sells
nothing (see [Strategy](#strategy)).

## 🗺️ Using the planner

The planner has the same steps as the PAC allocator, in the same order. The
**FX** step appears only when the scenario needs exchange rates. This page
describes what is different here; where a step works exactly as in the PAC,
it points to the [PAC allocator page](../pac-allocator/index.md) instead of
repeating it.

### 🎬 Scenario

You rebalance a portfolio you already hold: the calculation starts from the
positions and the cash you bring into the plan, counts them, and moves the
whole as close as possible to the target weights.

The **Valuation currency** and the reference date work as in the PAC: amounts
are compared and summarized in the valuation currency, money stays in its own
currency, and the date is always today.

### 💰 Cash

The three sources are the same as in the PAC: **From your Brokers** (cash
already on your Brokers, with how much of it to use), **New contribution**, and
**External account**. Only what you choose here counts: the cash a Broker holds
beyond the amount to use stays out of the plan.

What is different is where the money may go. There are no funding routes to
set: every cash and every contribution can reach every Broker of the plan, and
the calculation decides how much moves where.

- A **contribution** may be deposited, in its own currency, on any Broker where
  the plan can buy.
- Cash already on a Broker, or on an external account, may be **transferred**
  to another Broker of the plan, in the currency it already has.

Transfers between Brokers are treated as **free and immediate**: the plan
charges no fee and no delay for them. Among plans that are equally good, it
prefers the one with fewer operations, so it does not move money without a
reason. Two rules keep the plan executable step by step: money travels between
Brokers only in the currency it already has, and a cash that receives a
currency conversion sends nothing on to another Broker. An inactive Broker
keeps what it holds but moves nothing.

### 🏦 Brokers

Adding and configuring a Broker works as in the PAC: **Choose existing Broker**
or **Manual Broker**, the order mode, the **Increment**, the **Purchase fee**,
the **Currency conversion**, and **Save to the broker**. See
[Brokers](../pac-allocator/scenario.md#brokers) in the PAC allocator for the formulas of the
increment and of the fee.

There is no **Usable cash** setting here, because every cash can reach every
Broker. Two more kinds of card can appear below the Brokers of the plan:

- **cash only**: an account whose cash counts in the portfolio but where no
  order is placed, such as an external account. The plan can move its cash to
  the Brokers where it buys. You edit it in the **Cash** step.
- **positions only**: a Broker where you hold some of the positions of the
  scenario but that is not among the Brokers of the plan. Its positions count
  in the portfolio, but the plan buys nothing there and does not use its cash.
  **Add to the plan** reads that Broker from LibreFolio and adds it like any
  copied Broker, so the plan can trade there too.

### 💼 Assets and positions {: #assets-and-positions }

You add Assets as in the PAC: search the Assets registered in LibreFolio, add
**Your Assets**, or add a **Manual Asset**. Prices (**Auto** or **Manual**) and
compositions work the same way.

What changes is that an Asset of LibreFolio comes with **your positions**:

- **Your Assets** copies, for each Asset you pick, what you hold of it Broker by
  Broker. An Asset already in the scenario stays selectable: adding it again
  updates its positions with the latest facts and keeps any quantity you
  changed.
- An Asset found with the search brings your positions too, when you hold it.

Under each Asset, a **Positions** table lists them:

- **Broker**: where you hold the position. On a shared account, a badge beside
  the name shows your share of it.
- **Quantity**: the units the plan starts from, that is your part of what the
  Broker holds. You can change it to simulate a different portfolio: the
  position is then marked as modified, and LibreFolio is not changed. A
  quantity must be a number from $0$.
- **In custody**: the units the Broker holds on the account, together with your
  share of the account when it is shared.

Positions come only from LibreFolio: you cannot add one by hand. A Manual Asset,
or an Asset you do not hold, starts from zero. Each position is valued at the
price of its Asset, so a position whose Asset has no price leaves the
calculation asking for it.

### 🔀 Routing

The same as in the PAC: for each Broker, choose which Assets it may buy, then,
only where you need them, a **Minimum purchase**, a **Maximum purchase**, a
**Priority**, and a **Price margin**. See
[Routing](../pac-allocator/routing-targets.md#routing) in the PAC allocator.

A route never forces a purchase: **Minimum purchase** applies only if the plan
buys there. To make the plan reach a given value of an Asset, give the Asset
itself a minimum in the **Limits** column of the **Targets** step (see
[Targets](#targets)).

### ⚖️ Targets {: #targets }

Here the targets split the **total that enters the plan**, which the step names
in its first line: the positions at today's price, plus the cash and the
contributions you chose. Call it $F$. One target $w_i$ per row, in percent,
and the targets must add up to exactly $100\%$:

$$
\sum_i w_i = 100\%
$$

A row's ideal value at the end of the plan is $w_i\,F$.

The rows are the Assets and, if you add them, **cash entries**.
**Add a cash entry** turns a Broker's cash in one currency into a row of the
targets, with a target and limits, like an Asset. Its target counts in the
$100\%$. This is how you keep part of the portfolio in cash on purpose: money
that ends neither in an Asset nor in a cash entry with a target counts as off
target.

A **Now** column shows each row's weight today on the same total, for
information only: it is not a target. Cash without an entry has no row, so
**Now** can add up to less than $100\%$: the **Total** row then says how much
of the total that cash weighs today.

**Balance all**, **Balance to 100%**, the selected-rows balance, and
**Copy current distribution** work as in the PAC. **Copy current distribution**
weighs only the Assets, not the cash, and leaves the targets of the cash
entries as they are.

The **Limits** column holds a minimum and a maximum of each row's value at the
end of the plan, as in the PAC, but a percentage is counted on $F$: `35%` means
$35\%$ of the total that enters the plan. An empty field sets no limit. A limit
is a hard constraint: the plan does not end outside it, except that rounding to
the cent can push a cash entry with a very narrow band slightly past its limit,
and a note on the result then says by how much. **Check the limits** and the
**Total** row work as in the PAC, on the same total.

The value at the end of the plan includes what you already hold, and with
**Invest only** nothing is sold. So a minimum on an Asset makes the plan buy
only when it is above the Asset's value today, and a maximum below the Asset's
value today leaves no possible plan.

### 💱 FX (only when needed)

The same as in the PAC: one rate per currency pair, **Auto** or **Manual**, a
**Conversion spread**, the consistency check between rates, and the rounding
rule. See [FX](../pac-allocator/fx.md) in the PAC allocator.

### 🧠 Strategy {: #strategy }

Two strategies are shown:

- **Invest only**: it uses the cash to buy what is below target. It sells
  nothing. This is the only strategy available today.
- **Invest and sell**: shown, marked *coming soon*, and not selectable yet.

Below them you choose the **Target fidelity**, with the same five choices as
in the PAC: **Cost-aware**, **Balanced** (the default), **Faithful to the
target**, **Target first**, and **Custom**.

Among all the plans that respect your settings, the calculation picks the one
with the lowest score

$$
J = \lambda\,\frac{D}{F} + C
$$

- $F$ is the total that enters the plan, the base of the targets.
- $D$ is the distance from the targets, over every Asset, every cash entry, and
  the part of the total that ends in neither:

    $$
    D = \sum_i \big(V_i - w_i\,F\big)^2 + \sum_c \big(K_c - w_c\,F\big)^2 + N^2,
    \qquad N = F - \sum_i V_i - \sum_c K_c
    $$

    where $V_i$ is the value of Asset $i$ after the plan (the units you hold
    plus those bought, at the quote price, without fees or price margin), $K_c$
    the cash left in cash entry $c$, both in the valuation currency, and $N$
    what ends in no row with a target: cash without an entry, contributions not
    used, and the money the plan spends. So spending money never brings the
    plan closer to the targets.

- $C$ is **Costs and fees**: what the plan costs you, that is fees, currency
  exchange spreads, price margins, and rounding.
- $\lambda$ comes from the fidelity: $1/4$ for **Cost-aware**, $1$ for
  **Balanced**, $4$ for **Faithful to the target**, and for **Custom** the
  value worked out from the figure you write. **Target first** has no
  $\lambda$: the plan first makes $D$ as small as it can, then, among those
  plans, $C$.

The table **Maximum acceptable cost** turns the fidelity into money, as in the
PAC, but on $F$: the line above it reads *The figures hold for your total of*
followed by $F$. Each row is an amount of money in the wrong place $d$: the
**reference** row is the round figure nearest to $5\%$ of $F$, chosen as in the
PAC, and the other rows are a fifth, half and twice it. Each cell is the most
the plan may spend to put that money back where the targets want it:

$$
\frac{2\,\lambda\,d^2}{F}
$$

If putting it back costs more, the plan leaves the money where it is. The table
is therefore not a budget the plan spends: it is the price above which the plan
prefers the gap to the cost. **Target first** has no column, because it has no
maximum. With **Custom**, the figure you write is the cell of the reference
row.

Among plans with the same score, the calculation prefers the fewest operations
(orders, deposits, transfers, and currency exchanges), then the smallest sum of
the **Priority** numbers of the routes the plan uses, then a fixed order of
Assets and Brokers.

### ✅ Review, copies, and the wait

The **Review** step, the way copied values are marked and read again, and the
**Calculation in progress** panel work as in the PAC: see
[Review](../pac-allocator/strategy.md#review),
[Copied or typed values](../pac-allocator/index.md#copied-or-typed-values), and
[While it calculates](../pac-allocator/strategy.md#while-it-calculates) in the PAC allocator. Before a calculation, the
positions you copied and did not change are read again from LibreFolio, like
prices, rates, and balances; a copied position that LibreFolio no longer has
is read as closed, at zero. A quantity you changed stays as you typed it.

## 📊 Reading the result {: #reading-the-result }

A calculated plan opens with the same header as in the PAC: the outcome badges,
the **Score** with its $\lambda$, **Distance in money** $D/F$, and
**Costs and fees** $C$ (with **Target first**, the distance and the costs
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

### 🗂️ How a plan is laid out

1. **Key figures**:
    - **Worth today**: the whole portfolio today, $F$: the Assets you hold at
      their quote price, plus every cash and contribution chosen for the plan.
      Below it, the two parts, **Assets** and **Cash**.
    - **Worth after**: the whole portfolio after the plan, the Assets and the
      cash left. It is today's value less the costs and fees.
    - **Costs and fees**: what the plan costs you, $C$, with its parts below.
    - **Largest gap from target**: how far the row furthest from its target is
      after the plan, in percentage points, with the same figure before the
      plan. Assets and cash entries count; the part with no target does not.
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

## 🧮 What the calculation engine does

The engine is the PAC allocator's, with your positions in it. Its three
properties hold here too: it buys in each Broker's increments, its published
numbers come from exact arithmetic, and it never passes off an unproven plan as
optimal.

Every calculation runs **three searches**, each with its own random starting
point. A plan is marked **Proven optimal** only when at least two of them
closed their search on the same best value; otherwise the best plan found is
published as **Local optimum**. In the same way, **Infeasibility proven** needs
two searches that reached that verdict. Each search has a time limit, 30
seconds today. On a server with fewer than three usable processors the
searches run in turns, so the wait can be longer.

## ⚠️ Limits to know {: #limits }

- **It needs a portfolio to start from.** Without positions, or with positions
  worth nothing, the calculation does not start: it says that the positions are
  missing or that the current portfolio has no value. To plan a new investment
  from an empty portfolio, use the [PAC allocator](../pac-allocator/index.md).
- **It only buys, for now.** **Invest only** is the only strategy available;
  sales are not available yet. A position above its target stays above it, even
  with a target of $0\%$: the plan only buys, to bring the other rows closer, so
  a low target is not an order to sell.
- **Cash below the threshold stays where it is.** If investing some money costs
  more than it brings the portfolio closer to the targets, as the table
  **Maximum acceptable cost** shows, the plan does not move it. To make the plan
  invest smaller gaps, choose a higher fidelity, up to **Target first**.
- **The fidelity is a maximum acceptable cost, not a spending cap.** It says how
  much the plan may spend in costs to put a given sum in the wrong place back;
  above that, it leaves the money where it is. **Custom** lets you write that
  figure yourself.
- **Target first has no maximum.** It pays any cost to get closer, which is why
  it has no column in the table.
- **No required purchase.** **Minimum purchase** on a route applies only if the
  plan buys there. To force a purchase, set a minimum on the Asset in the
  **Limits** column, above the Asset's value today.
- **Transfers between Brokers are assumed free and immediate.** If your Brokers
  charge for a transfer, or it takes days, the plan does not know it.
- **Positions cannot be typed.** They come only from LibreFolio; you can change
  a copied quantity, not add a position by hand.

## 🚫 What this tool never does

- it does not place orders, execute trades, or contact a Broker;
- it records no transactions, does not write to your Assets or positions, and
  changes a Broker only through **Save to the broker**, after you confirm the
  list of changes;
- it does not read your portfolio by itself: the calculation receives only the
  scenario sent from **Review**, and the planner reads your LibreFolio data only
  when you copy something, open the **FX** step (for its **Auto** rates), add a
  **positions only** Broker to the plan, or save to a Broker, then again just
  before a calculation for the copied values and positions you have not
  changed;
- its result is a plan to evaluate, not advice and not an instruction.

## 🔒 Your financial data

As in the PAC, the calculation runs on the scenario submitted with the request
and stores nothing. Your draft lives only in the open page: leaving the
planner, or reloading or closing the tab, with a draft in progress asks you to
confirm first, and signing out or switching account discards it without
asking.

## 🔗 Related

- [Tools overview](../index.md)
- [PAC allocator](../pac-allocator/index.md)
- [User preferences](../../settings/preferences.md), including privacy mode
