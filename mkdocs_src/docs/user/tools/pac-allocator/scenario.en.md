# 🎬 1. Scenario, cash, brokers and assets

The first four steps of the planner say what money you have, where you can buy and what.

## 🎬 Scenario

Set the **Valuation currency**: the currency in which amounts are compared and summed. It starts as the
**Default Currency** of your preferences.

- Money stays in its own currency: every exchange the plan needs appears in the plan.
- The reference date is always today. The planner sets it again before every copy from LibreFolio and before every
  calculation.

## 💰 Cash

Choose where the money comes from. You can combine several sources:

- **From your Brokers**: cash already on your Brokers in LibreFolio. You choose how much of it to use.
- **New contribution**: new money you add, such as the PAC instalment.
- **External account**: a balance on an account not registered in LibreFolio, for example at your bank. You declare
  how much is there and how much to use.

Nothing is bought from an external account or a contribution: their money goes to a Broker, which you choose in the
**Brokers** step. Each amount stays in its own currency.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="pac-step-liquidity" alt="The Cash step, beside the list of steps: cash from a Broker, with the amount to use out of what is available; a new contribution, with its amount and currency; and an external account, with its declared cash and the amount to use">
</div>

## 🏦 Brokers {: #brokers }
Add the Brokers where the plan may buy:

- **Choose existing Broker** copies one of yours, with the order modes, fees and currency conversion recorded for it.
  **Restore the copied values** brings back what was copied.
- **Manual Broker** adds one by hand.

Either way the Broker is scenario data: editing it here leaves your Broker unchanged.

### 🛒 How you buy, currency by currency

- **Order type**: **By number of units** or **By amount**.
- **Increment** $\Delta$: every order is a whole multiple of it, $q = k\,\Delta$ with $k = 0, 1, 2, \dots$ By
  number of units, $\Delta = 1$ means whole units only. By amount, $\Delta$ is the smallest amount you can enter,
  such as $0.01$, and the units you get can be fractions.
- **Purchase fee**: a **Fixed part** $f$ plus a **Percentage** $r$ of the order amount $A$, price margin included.
  The **Minimum** $f_{\min}$ and the **Maximum** $f_{\max}$ limit the percentage part only; an empty **Maximum**
  sets no limit.

$$
\text{fee} = f + \min\big(\max(r\,A,\ f_{\min}),\ f_{\max}\big)
$$

The fee is paid from your cash, on every order; no order, no fee.

!!! example "A fee with a minimum and a maximum"

    With $r = 0.19\%$, $f_{\min} = 1.50$, $f_{\max} = 18$ and no fixed part: an order of 500 pays 1.50, one of
    2,000 pays 3.80, one of 20,000 pays 18.

### 💶 Cash and conversion

- **Usable cash**: the money the plan may use to buy there. At first it is the Broker's own cash plus every
  contribution and external account. You can exclude a source, cap it, and give it a **Priority** ($0$ =
  preferred).
- **Currency conversion**: **You convert before buying** or **The Broker converts when you buy**. Both use the rate
  of the **FX** step minus the spread, so the plan's numbers are the same: only the way the plan shows the conversion
  changes.

### 💾 Save to your Broker

On a copied Broker, **Save to the broker** writes back to your Broker in LibreFolio the order mode, the
**Increment**, the **Purchase fee** and the **Currency conversion** of the scenario's currencies.

1. Click **Save to the broker**: the planner lists what would change, currency by currency.
2. Click **Confirm** to write it.

The Broker's other currencies and its tax regime stay as they are. A sale fee set to be the same as the purchase fee
follows the new purchase fee.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="pac-step-brokers" alt="The Broker editor, as scenario data that leaves the Broker unchanged: under How you buy, currency by currency, the Order type By amount, the Increment and the Purchase fee with its minimum, percentage, maximum and fixed part; Currency conversion with The Broker converts when you buy selected; Save to the broker and Apply to the draft">
</div>

??? info "Not supported: tax regime, losses and sell fees"

    A Broker's tax regime, losses and sell fees concern sales, and the PAC only buys.

## 💼 Assets

Add the Assets the plan may buy, in any mix:

- search the Assets registered in LibreFolio;
- **Your Assets**: those with an open position today on your Brokers, added as rows only, without quantities;
- **Manual Asset**: one you describe by hand.

Each price is either:

- **Auto**: the latest price stored in LibreFolio, read again just before the calculation. No data provider is
  called.
- **Manual**: your own price, used as typed.

A missing price stays in the draft: the calculation asks for it. The composition by country, sector and type, copied
or typed, feeds only the exposure charts of the result, never the calculation.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="pac-step-assets" alt="The Assets step: Search Asset, Your Assets and Manual Asset, then an Asset from LibreFolio priced Auto, another priced Manual, and a Manual Asset with its Manual badge, each with its price and composition">
</div>

---

<nav class="lf-step-nav" markdown>
[← PAC allocator](index.md){ .lf-step-nav__prev }
[2. Routing and targets →](routing-targets.md){ .lf-step-nav__next }
</nav>
