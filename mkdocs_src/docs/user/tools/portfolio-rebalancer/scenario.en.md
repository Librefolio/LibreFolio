# 🎬 1. Scenario, cash, brokers and positions

The first four steps of the [Portfolio rebalancer](index.md): what you plan, with which cash, on which Brokers, starting from which positions.

## 🎬 Scenario

You rebalance a portfolio you already hold: the calculation starts from the
positions and the cash you bring into the plan, counts them, and moves the
whole as close as possible to the target weights.

The **Valuation currency** and the reference date work as in the PAC: amounts
are compared and summarized in the valuation currency, money stays in its own
currency, and the date is always today.

## 💰 Cash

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

## 🏦 Brokers

Adding and configuring a Broker works as in the PAC: **Choose existing Broker**
or **Manual Broker**, the order mode, the **Increment**, the **Purchase fee**,
the **Currency conversion**, and **Save to the broker**. See
[Brokers](../pac-allocator/scenario.md#brokers) in the PAC allocator for the formulas of the
increment and of the fee.

There is also the **Sale fee**, which can be the same as the purchase fee and
counts only with **Invest and sell**.

There is no **Usable cash** setting here, because every cash can reach every
Broker. Two more kinds of card can appear below the Brokers of the plan:

- **cash only**: an account whose cash counts in the portfolio but where no
  order is placed, such as an external account. The plan can move its cash to
  the Brokers where it buys. You edit it in the **Cash** step.
- **positions only**: a Broker where you hold some of the positions of the
  scenario but that is not among the Brokers of the plan. Its positions count
  in the portfolio, but the plan neither buys nor sells there, and does not use
  its cash.
  **Add to the plan** reads that Broker from LibreFolio and adds it like any
  copied Broker, so the plan can trade there too.

## 💼 Assets and positions {: #assets-and-positions }

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="rebalancer-step-assets" alt="The Assets step of the Rebalancer: an Asset with its price and composition and, under it, its Positions table, with the quantity and the average cost of each position and, on a wide screen, its value and unrealized gain; an amber arrow marks the quantity changed by hand, a copy icon the copied one">
</div>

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
  Broker holds; an icon in the field says it was copied from LibreFolio. Change
  it to simulate a different portfolio: the icon turns into an amber arrow that
  brings the copied value back, and LibreFolio is not changed. A quantity must be
  a number from $0$.
- **Average cost**: what each unit cost you on average, in the valuation currency,
  named in the column's title. «Auto» is LibreFolio's figure; type your own and it
  becomes «Manual». A cost kept in another currency leaves the field empty.
  With **Invest and sell**, the tax on a sale is estimated from it (see
  [Taxes on sales](tax.md)).
- **Value**: quantity × price, in the currency of the price.
- **Unrealized gain**: what selling today would gain, before fees and taxes: value
  less average cost, in the valuation currency. When it cannot be computed, point
  at «—» for the reason.
- **In custody**: the units the Broker holds on the account, together with your
  share of the account when it is shared.

On a narrow screen the table keeps **Broker**, **Quantity** and **Average cost**.
With **Invest and sell**, a line under the table asks for the average cost that
is missing on a position the plan may sell.

!!! example "Value and unrealized gain"

    You hold 10 units that cost you 80.00 € each, and the price is 100.00 €.
    **Value** reads 1,000.00 € and **Unrealized gain** +200.00 €.

Positions come only from LibreFolio: you cannot add one by hand. A Manual Asset,
or an Asset you do not hold, starts from zero. Each position is valued at the
price of its Asset, so a position whose Asset has no price leaves the
calculation asking for it.

---

<nav class="lf-step-nav" markdown>
[← Portfolio rebalancer](index.md){ .lf-step-nav__prev }
[2. Routing and targets →](routing-targets.md){ .lf-step-nav__next }
</nav>
