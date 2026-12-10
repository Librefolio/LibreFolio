---
title: PAC allocator
description: Plan the purchases that bring a new investment as close as possible to its target allocation, in whole units or by amount, without placing orders.
---

# 🧮 PAC allocator

The **PAC allocator** answers one question:

> With the money available for this contribution cycle, which purchases bring
> my allocation as close as possible to its target?

It is a simulation: nothing is bought and no order is sent to a Broker. It starts from an empty portfolio, so what
you already hold does not count. To plan from the portfolio you hold, use **Invest only** in the
[Portfolio rebalancer](../portfolio-rebalancer/index.md).

!!! example "A monthly instalment"

    You invest 1,000.00 EUR a month in two ETFs, with targets of 60 % and 40 %. The planner proposes how many units
    of each to buy at your Broker, counting its fees and its order increments, so that the money ends as close as
    possible to 600.00 and 400.00 EUR.

## 🗺️ Using the planner

1. Open **Tools** from the sidebar and click the PAC allocator card.
2. Go through the steps, in order:
    - 🎬 **[Scenario, cash, brokers and assets](scenario.md)** — the valuation currency, where the money comes
      from, where and what the plan may buy.
    - 🔀 **[Routing and targets](routing-targets.md)** — which Broker may buy which Asset, and each Asset's target
      and limits.
    - 💱 **[FX](fx.md)** — exchange rates and the conversion spread; the step appears only when the scenario needs
      them.
    - 🧠 **[Strategy and calculation](strategy.md)** — how much the plan may spend to get closer to the targets,
      the last check, the calculation.
3. Click **Calculate plan** and read the plan: 📊 **[Reading the result](result.md)**.

## 📋 Copied or typed values {: #copied-or-typed-values }
Everything can be typed: the planner works without any registered Broker or Asset. To start from your LibreFolio
data, copy it with one of these actions: **Choose existing Broker**, **From your Brokers**, the Asset search or
**Your Assets**, and **Copy current distribution**.

- Each value shows where it came from: **Copied**, **Manual** or **Modified**. A copy also shows its date.
- A copy does not follow its source while you edit. A copy you modified can be restored.
- In the **FX** step, an **Auto** rate is read from LibreFolio as soon as the step opens.

Before each calculation the planner reads again the prices, rates and balances you copied and did not change. If that
read fails, nothing is calculated: **Try again**, or **Calculate with the copied data** to use the earlier copies.

## 🎯 What the targets describe

The targets split the cash available **now**, existing cash plus new contributions. They do not describe the final
mix of a portfolio you already hold. **Copy current distribution** only turns today's holdings into target weights
for you to edit.

## 🚫 What this tool never does

- It does not place orders, execute trades or contact a Broker.
- It does not write to your Assets or transactions. It changes a Broker only through **Save to the broker**, after
  you confirm the list of changes.
- It reads your LibreFolio data only when you copy something, open the **FX** step, save to a Broker, or calculate.
- Its result is a plan to evaluate, not advice and not an instruction.

## 🔒 Your draft

Your draft lives only in the open page: it is saved neither on the server nor in the browser, and the calculation
stores nothing.

- Leaving the planner, or reloading or closing the tab, asks you to confirm first.
- Signing out or switching account discards the draft without asking.

## 📊 Reading the result {: #reading-the-result }

The outcomes of a calculation and how a plan is laid out: [Reading the result](result.md).

## 🔗 Related

- 🧰 **[Tools overview](../index.md)**
- ⚖️ **[Portfolio rebalancer](../portfolio-rebalancer/index.md)** — the same planner, starting from your positions
- 🙈 **[User preferences](../../settings/preferences.md)** — privacy mode
- 🛠️ **[Planner engine](../../../developer/backend/pac_allocator/index.md)** — for developers: how the calculation works
  and proves its plan
