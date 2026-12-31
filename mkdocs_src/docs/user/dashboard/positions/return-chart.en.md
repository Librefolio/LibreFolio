# 📉 Return of the positions {: #return-of-the-positions }

Which of your positions did better than the portfolio, and which worse? On the Dashboard, the **Table** view of
**Portfolio** and of **Period** puts a tick box on every row and, under the table, a **Return of the positions**
chart. The **Map** view has no chart.

Beside the chart sits the allocation by asset, today's pie and its history; its **Analyze** badge opens the
[Allocation](../allocation.md) tab on the **Asset** dimension.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="positions-return-chart" alt="The Return of the positions chart with two ticked positions against the portfolio line"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## ☑️ Compare positions

1. With nothing ticked, the chart shows the portfolio line only.
2. **Tick a row**, in either table, to add a line for that position; tick more to compare them. Up to 50 positions
   can be drawn at once.
3. Choose the view with the buttons on the chart, top right: **Abs**, **%** or **Rolling**. Hover a button to read
   its name. LibreFolio remembers the view.

| View | What a line shows |
|---|---|
| **Abs** | The position's profit or loss in money, from the start of the period |
| **%** | Its return in *base 100*: every line starts at 100 on the first day, so 112 means +12 % on the same base as [Period](period.md#how-to-read-it) |
| **Rolling** | The move of the asset's price over a rolling window (below) |

## 👁️ Read the lines

- **The legend** under the title has one button per line, named after the asset: click it to turn the line off and
  on.
- **A flag** marks a position that closed; its line ends on the day it closed (hover the button for the date).
- **A warning mark** flags a missing price or exchange rate; the line leaves those days out.
- **Colours** are the asset's, as in the allocation pie beside the chart. Two brokers holding the same asset share
  the colour: the first line is solid, the other dashed. In [Global](index.md#global-or-broker) the asset has one
  line.
- **The box that follows the cursor** lists every drawn line on that day.
- **Point at a row** of the table, in either view, with the mouse or with the Tab key: its slice lights up
  in the pie and, if its line is drawn, the line stands out while the others fade.

??? info "📐 Why the portfolio line can differ from the positions"

    The portfolio line is the return the Dashboard measures, the
    [time-weighted return](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/twrr.md),
    not the profit of your positions on the capital they employed. So the two can differ, even with every position
    ticked; a sentence under the chart says so.

    On the days your debts exceed what you hold there is no time-weighted return, so the line has a gap in **%**
    ([When No TWRR Is Shown](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/twrr.md#when-no-twrr)).

---

## 🔄 Rolling — compare assets with each other

**Rolling** shows, for every ticked position, the percent the asset's **price** moved over a window that rolls along
the period. So assets bought on different days compare on the same footing.

- The window is the largest of 1 week, 1 month, 3 months and 1 year that fits the period; 1 week when the period is shorter.
- The **Window** row above the chart offers those four and **Custom**: a duration of your own in weeks, months or
  years. Your choice stays while you change the period, and goes back to automatic when you leave the page.
- It is **per asset**: two brokers holding the same asset share one line. There is no portfolio line, since the
  portfolio has no price.

!!! example "A 1-month window"

    The 1-month window is 30 days. On 31 March, a line at +4 % means the asset's price was 4 % higher than on
    1 March.

---

## 🔗 Related

- 📋 **[Holdings](holdings.md)** — the table above the chart
- 📈 **[Period](period.md)** — what each position earned in the period
