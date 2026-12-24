# 💱 3. FX (only when needed)

This step appears only when the scenario needs exchange rates: when some cash or some price is in a currency other
than the valuation currency.

## 💱 Rates and spread

The step holds one rate $x$ per currency pair in play, each **Auto** or **Manual**:

- **Auto**: the latest valid rate stored in LibreFolio, read as soon as the plan needs it and again just before
  the calculation. No data provider is called.
- **Manual**: your own rate.

It also holds one **Conversion spread** $s$: a percentage of every converted amount, kept as a margin for a change in
the rate or for Broker fees. Converting an amount $D$ at the rate $x$ gives $D \cdot x\,(1 - s)$.

Valuation, which compares and sums amounts in the valuation currency, uses the rate $x$ without the spread.

!!! example "A conversion with a 0.5 % spread"

    You convert 1,000.00 EUR to USD at a rate of 1.10. Without spread you would get 1,100.00 USD; with
    $s = 0.5\%$ the plan counts 1,094.50 USD.

When LibreFolio has no rate for a pair, the step offers **Add the pair** or **Download the rates**. Each opens the
matching window of the FX page; nothing is added or downloaded until you confirm there.

??? info "A stored rate the planner cannot use"

    A stored rate of 0, or an infinite one, is skipped for the previous valid one. A warning names the pair, the day
    skipped and the day used. Correct that day in the pair's **Edit Rates**: until then the results may be slightly
    approximate.

## ⚖️ Rates that agree with each other

No conversion may create value. With cash in CHF, an Asset in USD and valuation in EUR, one CHF converted into USD,
after the spread, may not be worth more in EUR than one CHF:

$$
x_{\text{CHF} \to \text{USD}}\,(1 - s)\,x_{\text{USD} \to \text{EUR}}
\le x_{\text{CHF} \to \text{EUR}}
$$

The same holds for every conversion between two currencies other than the valuation currency. Otherwise the outcome
is **Input not valid** ([Reading the result](result.md)).

- The cause can be a **Manual** rate, or **Auto** rates from different days or sources.
- To fix it, align the rates or set a **Conversion spread** that covers the difference.

??? info "A tiny gap is tolerated"

    A gap small enough to come from storing rates with ten decimals is tolerated. The conversion then uses the rate
    through the valuation currency when that is lower:

    $$
    \min\left(x_{\text{CHF} \to \text{USD}}\,(1 - s),\;
    \frac{x_{\text{CHF} \to \text{EUR}}}{x_{\text{USD} \to \text{EUR}}}\right)
    $$

    Your rates are not changed: each conversion of the plan shows the rate it starts from as *spot* and the rate it
    uses as *effective*.

## 🪙 Rounding is always against the plan

Every amount the plan books is rounded once, to the smallest unit of its currency (the cent for EUR or USD):

- amounts it receives, such as what a conversion delivers, are rounded **down**;
- amounts it pays, such as an order and its fee, are rounded **up**.

So rounding never improves a plan, and splitting a conversion into smaller ones gains nothing. The **Rounding**
column of **Balances per Broker and currency** shows how much of each row comes from rounding; ≈ marks a figure shown
rounded.

??? info "Not supported"

    A different rate or spread per Broker, a safety margin on the rate, a conversion fee on top of the spread, and
    conversions in more than one step (for example EUR → USD → CHF).

---

<nav class="lf-step-nav" markdown>
[← 2. Routing and targets](routing-targets.md){ .lf-step-nav__prev }
[4. Strategy and calculation →](strategy.md){ .lf-step-nav__next }
</nav>
