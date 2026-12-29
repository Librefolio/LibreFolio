---
title: Portfolio rebalancer
description: Bring a portfolio you already hold closer to its targets with new cash and, if you choose, sales, counting fees, taxes and costs, without placing orders.
---

# ⚖️ Portfolio rebalancer

The **Portfolio rebalancer** answers one question:

> Given what I already hold and the cash I bring in, which purchases and, if I
> allow them, which sales bring my whole portfolio as close as possible to its
> targets, and what do they cost?

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="rebalancer-result" alt="A calculated Rebalancer plan: the header with the How good it is box (Proven optimal) and the Score box, the outcome badges, Edit configuration and Calculate new plan; the Key figures Worth today, Worth after, Costs and fees, Largest gap from target, Left in cash and Orders, beside the Calculation box; and the Allocation per entry table, with each Asset's share today, target share and final share">
</div>

Open **Tools** from the sidebar and click the Portfolio rebalancer card: it
opens a guided planner. You describe a scenario step by step, press
**Calculate plan**, and get a plan to evaluate. It is a simulation: nothing is
bought and no order is sent to a Broker.

The rebalancer is the same planner as the
[PAC allocator](../pac-allocator/index.md), with one difference that changes
everything else: it starts from the **positions you hold**. The PAC splits new
money as if the portfolio were empty; the rebalancer counts your positions,
your cash and your contributions together, and moves that whole as close as
possible to the targets. It does this by buying and, if you choose **Invest and
sell**, also by selling (see [Strategy](strategy.md#strategy){: #strategy }).

## 🗺️ Using the planner

The planner has the same steps as the PAC allocator, in the same order. The
**FX** step appears only when the scenario needs exchange rates, and one more
step, **Tax**, only when the plan may sell.

The pages below describe what is different here; where a step works exactly as
in the
PAC, they point to the [PAC allocator](../pac-allocator/index.md) instead of
repeating it.

- 🎬 **[1. Scenario, cash, brokers and positions](scenario.md)** — including [Assets and positions](scenario.md#assets-and-positions){: #assets-and-positions }
- 🔀 **[2. Routing and targets](routing-targets.md)** — where each Asset is bought, and its [targets](routing-targets.md#targets){: #targets }
- 🧠 **[3. Strategy and calculation](strategy.md)** — FX, [Strategy](strategy.md#strategy), Review, what the engine does, and [Taxes on sales](tax.md)
- 📊 **[4. Reading the result](result.md){: #reading-the-result }** — the plan, entry by entry and Broker by Broker

## ⚠️ Limits to know {: #limits }

- **It needs a portfolio to start from.** Without positions, or with positions
  worth nothing, the calculation does not start: it says that the positions are
  missing or that the current portfolio has no value. To plan a new investment
  from an empty portfolio, use the [PAC allocator](../pac-allocator/index.md).
- **With Invest only, it never sells.** A position above its target stays above
  it, even with a target of $0\%$: the plan only buys, to bring the other rows
  closer, so a low target is not an order to sell. To let the plan sell, choose
  **Invest and sell**.
- **Taxes are estimates.** The plan estimates them with the rules you write,
  from the average cost of each position, not from its single lots. See
  [How far to trust the figures](tax.md#how-far-to-trust).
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
