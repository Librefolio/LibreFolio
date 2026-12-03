# 🔍 Positions & Analysis

The **Positions** tab shows what you hold, what each position earned in the period and, one click away, the lots behind any position, in FIFO or LIFO. Each broker's page has the same tab for that broker alone, with the same table settings.

- 📋 **[Holdings](#holdings)** — what you own on the end date
- 📈 **[Period](#performance)** — what each position earned in the period
- 🔬 **[Lots Analysis](#fifo-lots-analysis)** — the lots behind one position, in FIFO or LIFO

<div class="lf-screenshot-carousel" data-carousel="carousel-positions-views" data-carousel-interval="6000" data-show-titles="true" style="margin: 1.5rem 0 2.5rem 0;">
  <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="dashboard" data-name="positions-holdings-table" data-title="📋 Portfolio (Table)" alt="Portfolio Table View">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="dashboard" data-name="positions-holdings-map" data-title="🗺️ Portfolio (Map / Treemap)" alt="Portfolio Map View">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="dashboard" data-name="positions-performance-table" data-title="📈 Period (Table)" alt="Period Table View">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="dashboard" data-name="positions-performance-map" data-title="📊 Period (Map / Chart)" alt="Period Map View">
</div>

---

## 🎛️ Choosing a view

- **[Portfolio](#holdings) / [Period](#performance)** switches between what you own and what each position earned; **[Global / Broker](#global-or-broker)** (the globe and the briefcase) between one row per asset and one row per asset and broker; **Table / Map** (the two icons) between a table and a chart. On a phone the three sit on a line of their own, under the title.
- **The eye icon** (in Table) shows, hides or reorders the columns; **Reset layout** restores them. The **See all** badge opens the Assets page.
- **To dig into a position**, open its **⋮** menu in a table, or right-click it in any view (on a phone, press and hold its row in a table): **Analyze Lots** opens the [Lots Analysis](#fifo-lots-analysis) below the positions (on the Dashboard as on a broker's page), **View Asset** the asset's page.

LibreFolio remembers your choices.

### 🌐 Global or Broker {: #global-or-broker }

When the same asset sits at two brokers or more, **Broker** (the default) shows a row for each broker, and **Global** one row for the asset. The switch appears only when the Dashboard shows two brokers or more; a broker's page never has it, since there the two views are the same.

A **Global** row is the **sum of its brokers**, never a recalculation as if everything sat at one broker: each broker keeps its own purchase cost, lots and sales.

- **Quantity, Value, P&L, Δ1, income and costs** are added up.
- **Percentages are worked out from the sums**, never averaged. A position +10 % on 1 000 € at one broker and −10 % on 9 000 € at another is **−8 %** in Global (−800 € on 10 000 €), not 0 %.
- **PMC** is the total cost over the total quantity; **Yield on Cost** the brokers' income over the total cost (`—` when a broker has none to give); the **Annualized** return is worked out on the sums too.
- **The Broker column** shows the icons of the brokers that hold the asset; hover them for their names.
- **In Period**, a sale keeps the cost of the broker that sold: buying 10 at 100 € at one broker and 10 at 200 € at another, then selling 5 at 250 € at the second, realizes +250 €, not the +750 € a single queue would invent. A transfer between two brokers you see moves nothing out of the asset. The **Other Period Effects** of the same kind are added up too, with the icons of their brokers.
- **The Return of the positions chart** draws one line per asset, the sum of its brokers, instead of a solid and a dashed line on top of each other. Your ticks follow the switch.

LibreFolio remembers the choice on this device, as the columns.

---

## 📋 Holdings — what you own {: #holdings }

What do you own on the end date, and how is each position doing? **Portfolio** lists one row per asset and broker, the largest value first. At the bottom, in italics, come the positions you **sold out inside the period**: they have no value, weight or yield, but you can tick them to draw their line in the [chart](#return-of-the-positions), and they have the usual row actions.

**Columns shown**

| Column | What it shows |
|:---|:---|
| **Asset** | The asset, with its type icon |
| **Δ1** / **Δ1%** | Today's move of the unrealized P&L at today's quantity, in money and in % of yesterday's value |
| **Unrealized P&L** / **P&L %** | Current value minus what the open position cost, in money and in % of that cost → [Book Value](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/book-value.md) |
| **Annualized** | Yearly compound return since the first transaction, income and fees included → [Net Annualized Return](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/net-annualized-return.md) |
| **YOC** | The last year's dividends and interest per unit, against its average price → [Yield on Cost](#yield-on-cost-yoc) |
| **Value** / **Weight** | What the position is worth, and its share of your Net Worth, cash included |
| **Qty** | Shares, units or coins held |
| **Price** *(hidden)* | The unit price used: the market price, or the price of your last purchase or sale when there is no quote; `—` for an asset valued at what it cost you, which has no price at all → [Price Resolution](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/price-resolution.md) |
| **Avg. Cost** *(hidden)* | Average purchase price per unit, each purchase at its own date's exchange rate → [Weighted Average Cost](../../financial-theory/technical-analysis/performance-metrics/weighted-average-cost.md) |
| **Oldest open lot** *(hidden)* | Opening date of the oldest lot still open at this broker; a stock split keeps the dates |
| **Brokers** | The broker holding the position |

**How to read it**

- **Weight counts cash**, so the rows add up to less than 100% when you hold cash.
- **Weight shows `—` when your Net Worth is zero or below**, for example when you have borrowed more cash than your holdings are worth: a share of it would mean nothing.
- **Avg. Cost keeps each purchase's exchange rate**, while Value uses the end date's: the Unrealized P&L includes what the rate did since.
- **Δ1 compares two prices at two exchange rates**: today's price, the one the position is valued at, at today's rate, against the last market price up to yesterday at yesterday's rate. For an asset quoted in another currency whose price did not move, Δ1 is only what the exchange rate did in one day, and `0` when the rate did not move either.
- **In the Map**, tiles are grouped by broker and asset type; size is the value, colour the P&L %. Scroll to zoom, drag to move, and **Reset zoom** (↺) shows everything again.

??? info "➖ Empty cells — when a value is missing"

    - **`—` in Unrealized P&L, P&L % or Avg. Cost**: part of what you paid is unknown — an exchange rate missing on a purchase date, or a transfer or adjustment without a cost basis —, or, for Unrealized P&L and P&L % only, the price cannot be converted because the end date's exchange rate is missing. The [Data Quality banner](index.md#data-quality-banner) names what to fix.
    - **`—` in Price, with an Unrealized P&L of `0`**: the asset has no price at all — no market price and no purchase or sale, as when you received it through an adjustment or a transfer — so its Value is what it cost you.
    - **Δ1** and **Δ1%** need a market price today and one on or before yesterday; on your portfolio's first day there is no day before, so they stay empty. **Annualized** needs a position old enough for a yearly rate to mean anything.

### 📉 Return of the positions {: #return-of-the-positions }

Which of your positions did better than the portfolio, and which worse? On the Dashboard, the **Table** view of both **Portfolio** and **Period** puts a tick box on every row and, under the table, a **Return of the positions** chart. It sits beside the allocation by asset — the pie of today and the history area, with two buttons, whose **Analyze** badge opens the [Allocation](allocation.md) tab on the **Asset** dimension — at about 3/5 and 2/5 of the row, like the Growth chart and the Allocation of the Overview. The **Map** view has no chart.

- **Nothing ticked**: the chart shows the portfolio line only. **Tick a row**, in either table, to add a line for that position, and tick more to compare them.
- **The legend** under the title has one button per line, named by the asset's name (a name too long for its button scrolls by itself): click it to turn the line off and on. A **flag** marks a position that closed, and a **warning mark** one with a missing price or exchange rate, whose line leaves those days out.
- **Abs / % / Rolling** switch the view; the buttons are on the chart, top right, drawn as the Assets list draws them: the **line chart** icon for **Abs**, **%** for the percent, the **calendar with arrows** icon for **Rolling** (hover a button to read its name). **Abs** is the position's profit or loss in money, from the start of the period. **%** is its return in *base 100*: every line starts at 100 on the first day of the period, so 112 means +12%. **Rolling** is described below. LibreFolio remembers the view.
- **Colours** are the asset's: a line wears the colour its asset has in the allocation pie and history beside it, whatever you tick and in whatever order. When two brokers hold the same asset, their lines share the colour and differ by pattern: the first is solid, the other dashed (then dotted, then dash-dotted); in [Global](#global-or-broker) the asset has one line.
- **The box that follows the cursor** lists every drawn line on that day; a name too long for the box scrolls by itself.
- **A closed position's line ends on the day it closed**; hover the legend button for the date.
- **Up to 50 positions** can be drawn at once.

**Rolling — comparing assets with each other.** For every ticked position, the line shows the percent the asset's **price** moved over a window that rolls along the period, so assets bought on different days can be compared on the same footing. The window is the largest of 1 week, 1 month, 3 months and 1 year that fits the period, until you choose another one: the **Window** row above the chart offers those four and **Custom**, a duration of your own in weeks, months or years. Your choice stays while you change the period, and goes back to the automatic window when you leave the page. It is **per asset**: two brokers holding the same asset share one line. There is **no portfolio line** in this view, since the portfolio has no price.

??? info "📐 Why the portfolio line can differ from the positions"

    The portfolio line is the return the Dashboard measures, the [time-weighted return](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/twrr.md), not the profit of your positions on the capital they employed. The two can therefore differ, even when every position is ticked; a sentence under the chart says so. On the days your portfolio is worth zero or less there is no time-weighted return, so the portfolio line has a gap in **%** ([When No TWRR Is Shown](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/twrr.md#when-no-twrr)).

### 💸 Yield on Cost (YOC) {: #yield-on-cost-yoc }

How much income does each unit pay you, compared with what it cost? **YOC** compares the dividends and interest each unit received over the **last 365 days** with its average purchase price.

**How to read it**

- **One value per asset and broker**, over the year that ends on the end date: moving the start date does not change it.
- **Gross, not after tax**: separate tax and fee transactions are not subtracted.
- **Hover a value** for the income per unit, the period and the exchange rates used — each payment at its own date's rate.
- **Hover the YOC title** (on a phone, press and hold it) for what it measures; **Guide ↗** at the end of the bubble opens the theory page. A click on the title sorts the column.
- **`0.00%`** means income recorded at zero, or corrections that exactly cancel it; a plain **`-`** means no income in the last year.

🔗 **Theory**: [Yield on Cost](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/yield-on-cost.md) — the exact rules, and how YOC differs from dividend yield or CAGR

??? info "🚦 A dash with an ⓘ icon — when YOC is unavailable"

    LibreFolio shows no partial YOC. When an input fails, hover the amber ⓘ for the reason: less than a year of history at this broker and no income yet, a payment with no units held the day before, a purchase, sale, transfer or split history that does not add up, a missing exchange rate, or an unknown average price. Once that is fixed, YOC is computed again. A dash also appears when corrections recorded in the last year — older negative dividend or interest rows — add up to more than the income itself: the ⓘ then reads *Corrections exceed the income of the last year.*

---

## 📈 Period — what each position earned {: #performance }

Which positions made or lost money in the period, and how? **Period** lists every position of the period, open or closed since, the biggest movers first. LibreFolio computes it the first time you open it, so it can take a moment.

**Metrics shown**

- **Period P&L**, split as on the [Period P&L card](kpi-cards.md#card-1-period-pl) into **Unrealized change**, **Sales**, **Income** and **Costs** → [Period P&L](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/period-pnl.md)
- **Annualized** — the period result as a yearly rate, over the time the position was held in the period; `—` for a position closed in the period after fewer than 30 days held in it, too short for a yearly rate to mean anything → [Net Annualized Return](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/net-annualized-return.md)
- **Δ1** / **Δ1%** for open positions and, hidden by default, **Start Value**, **End Value**, **Oldest open lot** and **Status**
- **Other Period Effects** — what belongs to no position: **Unallocated income** and **Unallocated costs**, recorded without an asset; **FX on cash**, what the exchange rates did in the period to cash you hold in another currency, with a row only for a broker whose cash they moved; **Transfers at market value**, when you look at only some of your brokers, the gain that securities moved to or from a broker outside your selection made before crossing the boundary, one row per broker ([Transfers at market value](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/period-pnl.md#transfers-at-market-value)); and the **Other / reconciliation residual**, what is left — a currency exchanged at a cost, the exchange-rate move of cash on its way between two of your brokers, securities on their way between them on the first or last day of the period, a sale left out of **Sales** because a rate or a purchase cost is missing, or the purchase cost of a tiny leftover — 0.00001 units or fewer, which a sale of almost every unit can leave and which does not count as a holding → [FX on cash](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/period-pnl.md#fx-on-cash)

**How to read it**

- **Closed positions** are in italics, or carry a **Closed** badge in the chart; to list one kind only, show **Status** and filter it.
- **In the Map**, gains stack right of zero and losses left, the net result closing the row; each percentage compares with the position's start value.
- **A position's Period P&L** can differ from its lifetime gain: only the period counts.
- **Start Value** and **End Value** are worked out as the **Value** in **Portfolio** — same prices, an asset with no price at what it cost you, each day's exchange rate — so the rows plus the **Other Period Effects** add up to the [Period P&L card](kpi-cards.md#card-1-period-pl). A **`—`** in **Unrealized change** means a value could not be computed, such as a missing exchange rate or purchase cost: it is not a zero.
- **Securities moved between two of your brokers** during the period split their result: the sending broker's row keeps what they did until they arrived, the receiving broker's what they did after; the total does not change.

??? tip "🙈 Hide amounts — what the chart still shows"

    With **Hide amounts** on (the eye button in the top bar), the chart's amounts and axis turn into `•••`, as in `+€•••`. Signs, currencies, percentages, bar lengths and colours stay, so you still see who gained or lost, and how much compared with the others. See [Privacy mode](../settings/preferences.md#privacy-mode).

---

## 🔬 Lots Analysis (FIFO / LIFO) {: #fifo-lots-analysis }

Which purchases make up a position, where are they held, and how has each one done? The **Lots Analysis** answers lot by lot: each purchase opens a *lot*, and each sale closes open lots in the order of the method you choose in the panel's header:

- **FIFO** (First-In, First-Out): the **oldest** open lot first. The panel opens in FIFO.
- **LIFO** (Last-In, First-Out): the **most recent** open lot first — the method Italian law names for the self-declared tax regime (see [Taxation](../../financial-theory/fundamentals/taxation.md#italy)).

Switching is instant and is not saved: the panel opens in FIFO the next time. The lots are the same in both methods, so the lots you picked stay picked; what changes is which lot each sale closed, and the figures that follow — open quantity, realized P&L, value and return. Within one day, purchases count before sales, in both methods.

When the position has [**Rewards**](../../financial-theory/instruments/transaction-types/reward.md) (staking, airdrops), each one opens a lot of its own at its value on receipt, and the panel's header shows a selector, **Rewards apart** / **Rewards in lots**: it appears only when the panel's scope holds at least one Reward. **Rewards in lots** reads the same transactions another way: the units of each reward join, in proportion, the lots held the day before, at no cost and with no income booked, so each lot shows what its units really cost you counting the rewards they produced. A reward with no lot to join keeps its own, at a cost of zero, with an information note. The selector works with FIFO and LIFO alike, is not saved, and goes back to **Rewards apart** when you open another asset or change the brokers.

Choose **Analyze Lots** on a position and the panel opens, for the brokers of the page: your broker filter on the Dashboard, the broker itself on its own page. On the Dashboard, as on a broker's page, it opens **below the positions**: the positions table and the return chart stay on screen. **View Asset** (↗) opens the asset; **✕** closes the panel, and so does the browser's back button.

<div class="lf-screenshot-carousel" data-carousel="carousel-fifo-lots-analysis" data-carousel-interval="6000" data-show-titles="true" style="margin: 1.5rem 0 2.5rem 0;">
  <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="dashboard" data-name="fifo-lots-panel" data-title="🔍 Overview" alt="FIFO Lots Analysis Overview">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="dashboard" data-name="fifo-lots-wac-chart" data-title="📈 WAC / Market Price" alt="WAC and Market Price Chart">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="dashboard" data-name="fifo-lots-gantt-chart" data-title="🕒 Lot Life & Custody" alt="Lot Life and Custody Gantt Chart">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="dashboard" data-name="fifo-lots-table" data-title="📋 Unified Lots Table" alt="Unified Lots Table">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="dashboard" data-name="fifo-lots-comparison-chart" data-title="💰 Value Comparison" alt="Value Comparison Chart">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="dashboard" data-name="fifo-lots-comparison-chart-return" data-title="📊 Return Comparison" alt="Return Comparison Chart">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="dashboard" data-name="fifo-lots-custody-modal" data-title="🧾 Lot Detail Modal" alt="Lot Detail Modal">
</div>

**How the blocks work together**

- **One selection**: click bubbles, bars or table rows to pick lots; with none picked, every visible lot counts. **Open / Closed**, on the timeline, filters every block. The selection survives a switch between **FIFO** and **LIFO**, even for a lot the filter hides in one method.
- **Double-click to jump**: from a chart marker to the lots of that transaction, from a timeline bar to its table row, and back.
- **Full broker amounts**: on a broker you co-own, your share is not applied here, unlike the KPI cards and Holdings.

🔗 **Theory**: [FIFO Engine](../../financial-theory/technical-analysis/performance-metrics/fifo-engine/index.md) · [FIFO Lot Analysis](../../financial-theory/technical-analysis/performance-metrics/fifo-engine/fifo-lot-analysis.md) · [FIFO matching](../../financial-theory/instruments/transaction-types/buy-sell.md#fifo-matching) · [Taxation](../../financial-theory/fundamentals/taxation.md)

### 💹 1. Avg. Cost / Market Price

How does the price compare with what you paid, and where does each lot stand?

**Metrics shown**

- **Market Price** — dashed where LibreFolio estimates it from your last trade → [Valuation Price Chain](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/nav.md#valuation-price-chain)
- **Avg. Cost** — one line per broker, and a dashed **Combined** line when the asset sits at several → [Weighted Average Cost](../../financial-theory/technical-analysis/performance-metrics/weighted-average-cost.md)
- **Bubbles** — one per long lot, at its total return, among the markers of your transactions and payments → [FIFO Lot Analysis](../../financial-theory/technical-analysis/performance-metrics/fifo-engine/fifo-lot-analysis.md)

**How to read it**

- **Abs / %** shows prices or their change from the first point; **Auto / From 0** sets where the axis starts.
- **Bubble colour** is the opening broker, its **size** the lot's quantity (**Abs**) or its opening value (**%**); a **dashed border** means valued at cost.
- **A gap in an Avg. Cost line** is a day whose average cost is unknown: no wrong average is drawn.
- **The Market Price line** covers the whole period, days without an open lot included: after you sell everything, it runs on to the end date.

### 🕒 2. Lot Life & Custody

When was each lot open, and which broker held it?

**Metrics shown**

- **Bars** — one per lot, coloured by the broker holding it and as thick as the quantity held; dashed violet while in transit, with a lane per broker after a transfer → [FIFO Engine](../../financial-theory/technical-analysis/performance-metrics/fifo-engine/index.md)

**How to read it**

- **Open / Closed** keeps only open lots, only closed ones, or both.
- **A thinner bar** lost part of its quantity, for example to a partial sale.
- **Click** a bar to select its lot, **double-click** it to find its row in the table.
- **The markers on a bar** are the lot's events: ▲ purchase, ▼ sale, ◆ transfer, **+** adjustment in, **×** adjustment out and │ split. Hover a marker, tap it or reach it with the keyboard to see what happened, the date, the quantity (hidden as ••• in privacy mode) and the broker: a transfer between your brokers reads **From** and **To**, one with a broker outside the panel names only the broker you are looking at, and a point where several events fall on the same day lists them all. Click or double-click a marker as you would its bar.

### 📋 3. Lots Table

Every lot with its figures, following the panel's filter and selection.

**Metrics shown**

- **Opening Date**, **Total P&L**, **Total return**, **Annualized**, **Current Value**, **Open Quantity** and **Custody**, with a **Totals** row → [FIFO Lot Analysis](../../financial-theory/technical-analysis/performance-metrics/fifo-engine/fifo-lot-analysis.md)
- **Income** when a lot received some, and **Fees**, **Taxes**, **Net P&L** and **Net return** when a lot bears costs → [Costs & Net Metrics](../../financial-theory/technical-analysis/performance-metrics/fifo-engine/fifo-lot-analysis.md#costs-and-net-metrics)

**How to read it**

- **Click** a row to select it, **double-click** to find it in the timeline; the row colour is the opening broker.
- **The ⋮ menu** offers **View lot detail**, **Go to lot in Gantt**, **Go to opening transaction** and **Copy lot identifier** — a stable reference, handy for support.
- **More columns**, such as **Opening Value**, wait behind the eye icon.
- **Rewards** gathered in one row: when two or more lots at a broker were opened by [Rewards](../../financial-theory/instruments/transaction-types/reward.md), they show as one row, **N rewards**, with the first and last date and the sums of their figures; its return is the sum of their P&L over the sum of their cost. Click it to open or close it: open, its lots follow one by one, right under it, whatever the sort. Its checkbox selects all its lots for the charts, and shows a mixed state when only some are selected. With **Rewards in lots** only the rewards that kept a lot of their own are gathered. Every lot a Reward opened, gathered or alone, shows a **Reward** tag beside its date. With **Rewards in lots**, a lot that took in rewards says how many under its date: click it to list them, each with its day, its tag and the units the lot took.

### 💰 4. Value / Return Comparison

What are the selected lots worth, and what have they earned since opening? With none selected, the chart covers every visible lot.

**Metrics shown**

- **Value** — **Residual value**, **Sale proceeds** and **Cumulative income** stacked up to the **Comprehensive value**, against the **Opening value** → [FIFO Lot Analysis](../../financial-theory/technical-analysis/performance-metrics/fifo-engine/fifo-lot-analysis.md)
- **Return** — the result since opening, in money (**Abs**) or percent (**%**): an **Aggregate return**, plus a line per lot when you compare several

**How to read it**

- **Comprehensive value above Opening value**: the lots gained, sales and income included.
- **A dashed line** in **Value** means a lot's current value is estimated at cost: its asset has no price at all — no market price, no purchase or sale, and no transfer whose cost counts as its price up to the end date.
- **A flat start**: until the asset's first price — market price, purchase or sale, or the cost of a transfer that brought it in before anything else — a lot, for example one you received through an adjustment, is valued at what it cost you, with no gain or loss. A day whose price has no exchange rate is left out instead.

### 🧾 5. Lot Detail

The whole story of one lot. Open it with **View lot detail** (⋮) or by clicking its **Custody** cell.

**Metrics shown**

- **Summary** — opening and current value, proceeds, **FIFO P&L**, **Total P&L**, **Total return**, and **Cash yield** when the lot received income → [FIFO Lot Analysis](../../financial-theory/technical-analysis/performance-metrics/fifo-engine/fifo-lot-analysis.md)
- **Net breakdown** — the total P&L minus the fees and taxes allocated to the lot → [Costs & Net Metrics](../../financial-theory/technical-analysis/performance-metrics/fifo-engine/fifo-lot-analysis.md#costs-and-net-metrics)
- **Current Custody** and **History** — where the lot is now, and every event since its opening. A transfer between two of your brokers reads as two rows, *A → In transit* and *In transit → B*, even when the units leave and arrive on the same day

**How to read it**

- **Quantities are the broker's full holdings**, as the ⓘ beside them says.
- **A transfer with a broker outside the panel** counts as units coming in or going out. Units received open a new lot on the day they arrive, at the cost the transfer carries. Units sent close their lots on the day they leave, at that day's market price, so the gain they made at this broker counts as realized here. The lot's History labels these moves **TRANSFER+** and **TRANSFER-**, and the charts mark them as transfers — ◆ on Lot Life & Custody, **Transfer In** and **Transfer Out** on the markers of Avg. Cost / Market Price — without naming the other broker. To follow the original lots through the move, open the panel with both brokers (no broker filter on the Dashboard). A transfer still on its way on the panel's last day shows its units as in transit.
- **Go to transaction** opens the transaction of the History row you picked — by default, the opening one.

??? warning "⚠️ When the panel warns you"

    - **A folded banner** lists what is missing — a rate, a price, a purchase cost — with a chip per affected lot that finds its bubble. Fix it as for the [Data Quality banner](index.md#data-quality-banner): for an exchange rate the panel's banner has the same buttons as the Dashboard's — **Add pair** when the pair is not configured, **Sync rates** when its rates are missing or old — and the panel, and the Dashboard, update once the rates are in. Each method has its own banner: with lots in two currencies, a rate may be missing in one method and not in the other. The folded banner also lists income and costs that no lot could take — a dividend paid after every lot was sold, for example — each with its own amount and date.
    - **A red message** means the quantities or transfers of some of the asset's transactions do not add up, so its lots cannot be rebuilt. It lists each transaction to fix with its day, its broker, what is wrong and a **Go to transaction** button. Meanwhile the panel hides the lots, their timeline and the comparison, and the first chart keeps only its **Avg. Cost** lines and the **Market Price**. Fix those transactions and the lots come back.
    - **Valued at cost**: on the days before the asset's first price — no market price, no purchase or sale, no transfer whose cost counts as its price — its lots are valued at what they cost, with no market gain or loss, and the banner names those days. With no price at all up to the end date, the lot's bubble has a dashed border.

---

## 🔗 Related

- 💰 **[KPI Cards](kpi-cards.md)** — the same results for the whole portfolio
- 💸 **[Transactions](../transactions/index.md)** — the Dashboard's **Transactions** tab lists the operations of the selected range and brokers
- 🛠️ **[Technical details](../../developer/frontend/pages/index.md#dashboard)** — for developers: how the Positions tab and the lots panel work inside

---

*[⬅️ Back to Dashboard Overview](index.md)*
