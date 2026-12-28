# 💰 P&L — the money you made {: #pnl-mode }

The **P&L** view of the [Growth chart](growth.md) plots your **Total P&L** (NAV minus deposited capital): how much
money the portfolio has actually made since inception. Zooming in does not restart the count at zero.

A second toggle, at the top-left of the plot, picks how to draw it (icons only on a narrow chart):

| View | What it draws | The question it answers |
|------|---------------|------------------------|
| **Line** | Accumulated P&L as a single line | How has my result moved over time? |
| **Candles** | One candle per period, from a day to a year | How wide was the swing inside each period? |
| **Income** | Bars of the cash that actually moved | Where did the money come from, and what did it cost me? |

**Line** and **Candles** also carry the [marks of your transactions](growth.md#operations).

## Line — accumulated P&L {: #pnl-line }

The gap to the dashed line is what you gained or lost since the left edge of the chart.

<div class="lf-screenshot-carousel" style="margin: 1.5rem 0 2.5rem 0;">
  <div class="lf-screenshot-carousel-item is-active chart-crop-container" alt="The Portfolio Growth chart in P&L mode, Line view: the Total P&L line in green, the dashed grey line at the P&L of the first day in view, and a dashed line per broker">
     <img class="gallery-img" data-category="dashboard" data-name="growth-pnl-line" alt="The Portfolio Growth chart in P&L mode, Line view: the Total P&L line in green, the dashed grey line at the P&L of the first day in view, and a dashed line per broker">
  </div>
</div>

**Broker lines.** With two or more brokers in scope, each broker's dashed line is its share of the total, and the
shares add up to the total every day. A broker's line is the P&L made while the value was at that broker: moving money
or securities between two of your brokers is neither a gain nor a loss, so no line jumps when a transfer arrives.

- **In transit** — until the transfer arrives, the value and its price or exchange-rate moves stay with the broker it left.
- **Different ownership shares** — when the two brokers have different [ownership shares](../../brokers/sharing.md), the receiving line keeps a step on the arrival day: the same step the total shows.
- **No value on the arrival day** — if an exchange rate is missing, or the security has no price yet and no cost was recorded on its arrival, the jump stays: nothing is guessed. A security with no price at all moves at the cost the receiving broker records for it, the value LibreFolio gives it there; if part of what that broker paid for the asset was already unknown, its own line takes the gap.
- **Brokers outside the view** — on a broker's page, or with the broker filter on, securities sent to or received
  from a broker outside the view count as capital at their market value on that day (at their cost if they have no
  price at all), not as a gain or a loss; money counts as a deposit or a withdrawal.
- **The other broker deleted** — the half left behind is no longer a transfer: securities become an adjustment,
  counted as capital at their cost rather than their market value, and money a deposit or a withdrawal (see
  [Edit or delete a broker](../../brokers/index.md)). Only securities sent whose average cost needs a missing exchange
  rate stay a transfer, counted at market value.

With one broker, or on a broker's page, only the total is drawn.

🔗 **Theory**: [Internal transfers in the broker lines](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/deposited-capital/broker-lines.md#internal-transfers-broker-lines)

## Candles — the swing inside the period {: #pnl-candles }

Each period of the [width you pick](#pnl-width) becomes a **candle** made of P&L values, not prices. Its **close** is exactly the Total P&L that **Line** shows for that day.

<div class="lf-screenshot-carousel" style="margin: 1.5rem 0 2.5rem 0;">
  <div class="lf-screenshot-carousel-item is-active chart-crop-container" alt="The Portfolio Growth chart in P&L mode, Candles view at 3D: the synthetic P&L candles, the width buttons from 3D to 6M in the top-right corner of the plot, the period labels on the axis, and the Synthetic caption under the chart">
     <img class="gallery-img" data-category="dashboard" data-name="growth-pnl-candles" alt="The Portfolio Growth chart in P&L mode, Candles view at 3D: the synthetic P&L candles, the width buttons from 3D to 6M in the top-right corner of the plot, the period labels on the axis, and the Synthetic caption under the chart">
  </div>
</div>

!!! warning "Highs and lows are hypothetical"

    A candle's top and bottom add up each asset's own daily high and low, which were not reached at the same moment: that portfolio state may never have existed, as the caption under the chart says (*Synthetic — cross-asset high/low are hypothetical and non-simultaneous*). Read them as how far the portfolio *could* have swung.

Also expect:

- **No volume** — a portfolio's P&L has no traded volume.
- **Thin bodies, long wicks** — open and close are usually close while the summed range is wide.
- **Gaps** — a day on which a held asset could not be valued has no candle rather than a guessed one.

The tooltip gives the period, **Open**, **Close**, **High**, and **Low**, plus a row per broker when two or more are in scope.

## Income — the cash that actually moved {: #pnl-income }

**Income** leaves valuations aside and plots your real cash flows. Each bar is the **sum** of its period's flows, in up to three columns:

| Column | Bars | What it represents |
|--------|------|--------------------|
| Income and costs | **Dividend** · **Interest** above zero, **Fees & taxes** below it | What the portfolio paid you, and what the activity cost you |
| Deposits | **Deposit** | Fresh money you put in (withdrawals are not drawn) |
| Purchases | **Purchase Cost**, in two zones: **New capital** at the bottom, **Reinvested** on top | What you spent on buys, split by where the money came from |

<div class="lf-screenshot-carousel" style="margin: 1.5rem 0 2.5rem 0;">
  <div class="lf-screenshot-carousel-item is-active chart-crop-container" alt="The Portfolio Growth chart in P&L mode, Income view at 1M: monthly groups of bars for Interest, Fees & taxes below zero, Deposit and Purchase Cost">
     <img class="gallery-img" data-category="dashboard" data-name="growth-pnl-income" alt="The Portfolio Growth chart in P&L mode, Income view at 1M: monthly groups of bars for Interest, Fees & taxes below zero, Deposit and Purchase Cost">
  </div>
</div>

How to read it:

- **New capital or reinvested.** A purchase first spends the returns already held as cash at that broker (**Reinvested**, green as in **Abs**); the rest is **New capital** (bronze). Money moved to or from a broker outside the view changes that cash as a deposit or a withdrawal would, as in **Abs** above. Sales are never drawn.
- **Signs are kept.** A negative correction on a past dividend shrinks the dividend bar; fees and taxes stay below zero.
- **It matches the KPIs.** For the same dates and brokers, **Dividend**, **Interest** and **Reward** add up exactly to the **Income** row of the [Period P&L card](../kpi-cards.md#card-1-period-pl).
- **One legend entry.** Both purchase zones are named **Purchase Cost**: one click hides both, and the **Abs** area of the same name too.
- **Missing exchange rates.** An amount that cannot be converted on its date is left out, not counted as zero; the [Data Quality banner](../index.md#data-quality-banner) reports it.

!!! warning "The purchase bars are not the Purchase Cost KPI"

    The bars are a **flow**: what you spent on buys in each period. The **Purchase Cost** row of the [Net Worth card](../kpi-cards.md#card-3-net-worth) is a **level**: what the positions you still hold cost you on the end date. Sales and earlier purchases count in the KPI but have no bar.

## Candle width — 1D to 1Y {: #pnl-width }

In **Candles** and **Income**, the buttons in the top-right corner of the plot, from **1D** to **1Y**, set how much time one candle, or one group of bars, covers. The chart still shows the whole range, and zooming never changes the width.

- **Calendar periods.** **1W** runs from Monday to Sunday, **1M** is a calendar month, **3M** a quarter, **6M** a half-year, **1Y** a year; **3D** and **2W** are fixed blocks of days.
- **Axis labels.** Each label names the start of its period, even one the range covers only in part; months and years appear only where they change, and crowded labels tilt or thin out.
- **Only widths that fit** the chart and the range are offered; **Income** starts at **1W**.
- **Where it starts.** **Candles** take the finest width available; **Income** opens on **1M**, or the nearest width available, each time you enter it. Reloading the page resets the width.
- **Partial periods are faded.** A period the range starts partway through, or a last one cut short by a range ending in the past, is drawn faded, and its tooltip says *Partial: N of M days*. Otherwise, the period in progress is drawn whole, with *In progress: N of M days*.

---

## 🔗 Related

- 💰 **[KPI Cards](../kpi-cards.md)** — Net Worth, Period P&L, Returns
- 💼 **[NAV / Net Worth](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/nav.md)**
- 💸 **[Deposited Capital & Total P&L](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/deposited-capital/index.md)**
- 📈 **[TWRR](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/twrr.md)** · **[MWRR](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/mwrr.md)** · **[Timing Effect](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/timing-effect.md)**
- 🛠️ **[Chart internals](../../../developer/frontend/components/charts/index.md)** — for developers: how these charts are built

---

*[⬅️ Back to Dashboard Overview](../index.md)*
