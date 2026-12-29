---
title: Taxes on sales
description: How the Portfolio rebalancer estimates the tax on the sales of a plan, who pays it, how gains and losses offset, and how far to trust the figures.
---

# 🧾 Taxes on sales

With **Invest and sell**, the plan may sell part of a position, and a sale at a gain can cost tax. In the **Tax** step of the [Portfolio rebalancer](index.md) you write the rules the estimate follows.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="rebalancer-step-tax" alt="The Tax step with the Custom choice: who pays the tax, Broker by Broker, here one Declarative Broker; one basket, Other income, at 26%; and the Rates per Asset table, where the gains and losses of both Assets go to that basket">
</div>

## 🧭 When the step appears

The **Tax** step appears only with the [**Invest and sell**](strategy.md#strategy) strategy, after **Strategy**. It uses:

- the **Average cost** of each position the plan may sell, from the [**Assets**](scenario.md#assets-and-positions) step;
- the tax regime of each Broker that may sell;
- a tax rate for each Asset.

It lists the Brokers and Assets with a route where **Sell** is on, in [Routing](routing-targets.md). With none, the step says so and the plan sells nothing.

## 🏦 Who pays the tax

The regime is set Broker by Broker. A Broker without one is **Declarative**; **Edit** opens its card in the plan.

| Regime | Who pays | What the plan does |
|---|---|---|
| **Administered** | The Broker | The tax is taken from that account. |
| **Declarative** (default) | You, later | The tax is set aside on that account: it stays there and the plan does not spend it. |

## ⚖️ Do gains and losses offset?

- **No offsetting** (default): every gain is taxed in full and losses do not count. It is the most cautious estimate.
- **Custom**: you choose where each Asset's gains and losses go.

With **Custom**:

1. You start with one basket, **Other income**, at 26 %. **Add basket** makes more; each has a **Name** and a **Rate**.
2. For each Asset, choose **Gains go to** and **Losses go to**. Both start on **none**: the gains are taxed in full and the losses offset nothing.
3. A loss offsets a gain only in the same basket, and only where the tax is worked out together: inside one Broker that withholds it, or across all the Brokers whose tax you pay yourself.
4. Losses from earlier years go in **Losses you already have**: one amount per basket for each Broker that withholds, and one for those you declare. The plan uses them first.

A basket may hold different rates, such as 26 % for an ETF and 12.5 % for a government bond. Each gain and loss then counts in proportion to its own rate. The basket's **Rate** is the yardstick of that proportion, and the rate at which earlier losses save tax.

Each Asset's own **Rate** starts at 26 % and you change it. **Apply to all…** writes a rate, a foreign withholding, or both, on every Asset.

## 🌍 Foreign withholding

A foreign country may keep part of a gain before it reaches you. Write that share in **Foreign withholding** (0 by default): it is taken off the gain first, and your rate applies to what is left. It never applies to a loss.

## 🧮 An example

!!! example "Two sales on one Broker"

    The plan sells 10 units of ETF A at 100.00 €, bought on average at 80.00 €: a gain of 200.00 €. It also sells 10 units of ETF B at 100.00 €, bought at 112.00 €: a loss of 120.00 €. No fees, rate 26 %.

    | Your choice | Taxable | Estimated tax |
    |---|---|---|
    | **No offsetting** | 200.00 € | 52.00 € |
    | **Custom**, A's gains and B's losses in one basket | 200.00 − 120.00 = 80.00 € | 20.80 € |
    | The same, with 50.00 € of earlier losses | 200.00 − 50.00 − 120.00 = 30.00 € | 7.80 € |

The [result](result.md#reading-the-result) shows the tax of each sale and adds the section **Taxes of the plan**.

## 🔎 How far to trust the figures {: #how-far-to-trust }

- They are **cautious estimates**, rounded up, not a tax calculation.
- The plan uses your **average cost**, not the single lots you bought.
- LibreFolio does not know your country's rules: you write them.
- A Broker that withholds follows its own order. Where a loss offsets gains in more than one currency, it may withhold the same total from other sales than the ones shown.

---

<nav class="lf-step-nav" markdown>
[← 3. Strategy and calculation](strategy.md){ .lf-step-nav__prev }
[4. Reading the result →](result.md){ .lf-step-nav__next }
</nav>
