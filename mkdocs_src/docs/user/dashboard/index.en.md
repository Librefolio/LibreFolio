# 📊 Dashboard

The Dashboard is your **portfolio's command center** — a single screen that tells you what your portfolio is worth, how it's performing, and where your money is allocated.

<div class="lf-screenshot-carousel" data-carousel="carousel-dashboard-main" data-carousel-interval="6000" data-show-titles="true" style="margin: 1rem 0 2rem 0;">
  <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="dashboard" data-name="main" data-title="📈 Main View (Absolute)" alt="Dashboard — Absolute Mode">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="dashboard" data-name="main-pct" data-title="📈 Main View (Percentage)" alt="Dashboard — Percentage Mode">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="dashboard" data-name="allocation-type-now" data-title="📊 Allocation" alt="Dashboard — Allocation">
</div>

## 🗂️ Tabbed Layout

The Dashboard interface is organized into five primary tabs, allowing you to switch between different levels of detail:

1. **Overview** (default): Key metrics, cash balances, and visual charts of your portfolio.
2. **[Positions & Analysis](positions.md)**: Open holdings, weights, and detailed tax lot (FIFO) analysis.
3. **[Allocation](allocation.md)**: Where you are exposed, looking at only a part of your portfolio: filters by class, asset and bucket, a chart or map, a table and a class-by-dimension matrix.
4. **[Risk](#risk-tab)**: The **Portfolio risk** panel, which answers four questions about your portfolio's risk.
5. **Transactions**: The operations in the selected date range and broker scope, as a paginated list that works like a broker's Transactions tab: **Uploaded Reports**, **View in Transactions**, the columns, **Import** and **Add Transaction** above it, the row actions and the selection bar, and the pencil in a transaction's viewer (double-click a row; on a phone, press and hold it and choose **View**). With one broker in the filter, **Import** and **Add Transaction** start on it; with several, you pick the broker in the form. **Uploaded Reports** shows one section per broker of the filter. A transfer paired with a broker you can only view has no checkbox. See [Transactions](../transactions/index.md) for the full guide.

---

## 📈 Overview Tab

The Overview tab is the default landing page. It is structured into the following sections:

| Section | Description |
|---------|-------------|
| **[KPI Cards](kpi-cards.md)** | Summary of Net Worth, Period P&L, and rate-of-return metrics. |
| **Cash Balances** | Liquid balances grouped by currency across the active broker scope. |
| **[Growth Chart](charts.md#portfolio-growth-chart)** | Portfolio value over time in three views: absolute values (Abs), rates of return (%), and the money actually earned (P&L). |
| **[Allocation Panel](charts.md#allocation-panel)** | Donut and historical stacked charts grouped by Type, Sector, and Geography. |

### 🪙 Cash Balances

Directly below the KPI cards, the **Cash Balances** panel displays your total liquid cash aggregated by currency. For example, if you hold USD in broker A and EUR in broker B, both balances will be displayed side-by-side. 

When you apply a broker filter, the cash balances automatically update to reflect only the cash held within the selected brokers.

---

## 🛡️ Risk Tab {: #risk-tab }

The Risk tab holds the **Portfolio risk** panel, which answers four questions about your portfolio's risk: **How much can it hurt?**, **Am I as diversified as I think?**, **Am I being paid for this risk?** and **What if…?** It covers every broker you own with a share above 0%, or only the brokers the broker filter keeps, and follows the dashboard date range and target currency: when a filter is on, a subtitle says the risk is the one of that subset of brokers. See [Risk Tab](risk.md) for the blocks and the tools they show.

---

## 🎛️ Date Range, Filters & AI Export

At the top right of the dashboard, you have several controls to customize your view:

- **Time range** — presets from **1W** to **All**, or a custom range via the date picker.
- **Broker filter** — filters the metrics to one or more specific brokers, on every tab, Risk included.
- **Target currency** — converts all assets and cash balances dynamically into a single selected currency for aggregate viewing. The list offers your default currency and the currencies of your configured FX pairs — both ends of each pair. A currency that a [chain route](../fx/add-pair.md) only passes through is not offered: syncing a chain stores only the rate of its own pair, so LibreFolio has no rates to convert into that currency. To make a currency available, give it a pair of its own: pick **Create forex…** at the bottom of the list, or tick **Also create intermediate pairs** when you add a pair through a chain route.
- **AI Export** (:material-brain:) — opens a clipboard export. Choose **Data
  Snapshot** for factual data only, or an **analysis task** that automatically
  includes its instructions and response contract, then select the **detail
  level** (Compact, Standard, or Full). The backend snapshot follows the active
  broker filter, date range, and target currency; LibreFolio does not contact an
  AI service. See [Portfolio AI Export](../ai-export/portfolio.md) or the
  [AI Export overview](../ai-export/index.md).

The time range, the broker filter and the target currency stay as you set them for the rest of your session in this browser tab — a page reload keeps them too — and reset when you log out. The time range is shared with the other pages that have one (the Assets and FX pages, their detail pages, and each broker's page), so a change made there shows up here as well. Next to **AI Export**, the **Refresh** button (:material-refresh:) recalculates everything on demand: see [Coming back and refreshing](#coming-back-and-refreshing).

!!! tip "Scope matters"

    When you filter to a single broker, cash transfers *to other brokers* become external flows for that scope. This affects [Deposited Capital](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/deposited-capital.md) and [P&L](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/period-pnl.md) calculations.

!!! note "Sharing affects these numbers"

    The dashboard counts only the brokers you **own** with a share above 0%, and every amount from them is **scaled by your ownership share**: an Owner with a 50% share sees half of that broker's value, income, and P&L counted in the totals. Brokers where you are an **Editor** or a **Viewer** — who always carry a 0% share by rule — are left out, like those you own with a 0% share: they are missing from the totals, from the broker filter, from the Positions tab (Period view and lots panel included), from the Risk tab and from the Transactions tab. You see them on their own broker page, which counts the broker **whole** for every role. See [Broker Sharing](../brokers/sharing.md) for details.

A broker's page is this same Dashboard on one broker, with that broker's own **Info** tab: see [The broker page is the Dashboard on one broker](../brokers/index.md#broker-page-is-dashboard).

---

## 🔄 Coming back and refreshing {: #coming-back-and-refreshing }

Come back to the Dashboard — from the sidebar, or with the **←** back button of an asset page — and it shows at once what it showed when you left: the KPI cards, the charts, the Positions tab with its Period view and [FIFO Lots Analysis](positions.md#fifo-lots-analysis) panel, and the Risk tab. There are no loading placeholders, and the KPI figures appear at their value instead of counting up from zero. If you changed the time range on another page in the meantime, the Dashboard opens on that range instead.

- **If nothing changed in the meantime**, that is all: LibreFolio recalculates nothing.
- **If something changed** — for example a transaction; prices, rates or events entered by hand or brought in by a sync; an asset edited or merged; a change to one of your brokers or to your access to it; or the live price that an asset page checks while it is open — the old figures stay on screen while LibreFolio recalculates in the background, then the numbers move to the new values. A price or rate sync that brought nothing new is not a change.

The **Refresh** button recalculates everything, even when nothing changed: the figures, the Period view, the lots panel and the Risk tab. What you see stays on screen meanwhile.

If a recalculation fails, the figures already on screen stay and a message tells you so. On the Risk tab, this holds only for figures of the period and currency you are viewing: if you switch to a period or a currency the tab has no figures for yet and the calculation fails, it shows *Risk data could not be loaded.* in place of its levels, rather than the figures of your previous choice.

---

## 🌡️ Data Quality Banner

If any prices or FX rates are missing on the end date, a banner appears at the top explaining which assets could not be valued.
<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="data-quality-banner" alt="Dashboard data-quality banner with per-asset links">
</div>
 Assets without a price provider (entered manually, such as real-estate crowdfunding projects) are valued at the price of their latest purchase or sale, unless you enter a more recent price yourself — this is intentional and does not generate a warning. An asset that does have a price provider but still has no market price on the end date, more than two weeks after you first bought it, is valued meanwhile at the price of its latest purchase or sale too, and the banner lists it: a bond bought at issue, before its first quote, for example.

An adjustment records what the units cost, never a price. A transfer does too, with one exception: for an asset that has nothing else yet — no market price, no purchase or sale, no adjustment, no earlier departure — the cost you gave an incoming transfer counts as its price, an estimate, until a real price or trade replaces it. Such an asset is valued at that cost converted at each day's exchange rate, so its value moves with the rate, and the banner treats it like an asset valued at its latest purchase or sale: for an asset with a price provider, it is listed more than two weeks after the transfer arrived, if it still has no market price. A quoted asset moved between your brokers keeps its market price. An asset you hold with no price at all — no market price, no purchase or sale and no such transfer, such as one you received through an adjustment — is valued at what it cost you, when that cost is known, with no unrealized gain or loss. For a manual asset this is intentional and generates no warning; for an asset with a price provider, from more than two weeks after you first acquired it, the banner lists it as *valued at cost* until it gets a price.

The banner also warns you when an asset you hold has a price provider but its latest price is **more than a week old** on the end date: click **Sync prices** to fetch the missing prices, and the warning goes away once they are up to date. Manual assets are never flagged this way, since there is nothing to sync.

The same goes for **old exchange rates**. When the portfolio is valued on the end date with an exchange rate whose latest stored rate is **more than a week old**, one warning row lists the affected currency pairs, with one **Sync rates** button for all of them. If the sync succeeds but the provider has no newer rate yet, an alert says so — *The provider has no newer rates for USD → EUR yet: try again later* — instead of a plain success message; try again later, and the row goes away once a newer rate is stored.

It also lists the assets with a **missing purchase cost**: a transfer or an adjustment that brought units in without a cost basis. LibreFolio cannot know what those units cost, so it counts them at zero in your purchase cost and shows that position's average cost and unrealized P&L as unavailable (`—`). To fix it, find that transfer or adjustment among your [transactions](../transactions/index.md) and give it its cost basis.

It also warns you about **currency codes that are not ISO codes**: a number or a name, such as `978` or `EURO`, that an earlier version of LibreFolio saved as you typed it. LibreFolio now saves only codes such as `EUR`, so amounts in such a value cannot be converted, and a row that holds it cannot be saved again after an edit until its code is corrected. The warning names the value and the code it stands for (`978` is `EUR`), and lists no exchange rate to add for it, since none would help. When the value is your own default currency, it tells you to choose it again in **Settings › Preferences**. Your administrator can list every such value with `./dev.py db currencies` ([CLI Admin Tools](../../admin/cli_tools.md), «Currency Codes That Are Not ISO Codes»).

It also notes, without asking you to fix anything, the **transfers between brokers you own at different shares**: each side counts at its own broker's share, so what leaves one broker and what reaches the other differ, and LibreFolio counts that difference as a gain or loss.

Exchange rates are checked for every transaction up to the end date — each purchase, sale and cash movement is converted at the rate of its own date — and, to value what you hold, on each day of the period on screen: your securities, and also the cash you keep in another currency, valued every day at that day's rate. When a configured FX pair with a provider has **no rate** for some of those dates, the banner lists it with the span of the missing dates. LibreFolio converts an amount with the latest rate on or before its date, however old, so these dates come *before* the pair's first stored rate — often well before the period on screen, because every past transaction counts towards totals such as your Total P&L and your purchase cost. Click **Sync rates** to fill them:

- LibreFolio downloads that span of dates with **one extra week on each side** (never beyond today), whatever period the dashboard is showing. The extra week covers weekends and bank holidays, when providers publish nothing: such a day at the edge of the span then takes the rate of the previous working day.
- Once the download is over, the dashboard refreshes and a message reports the result for each pair.
- If the download goes through but the same pairs are still flagged, the provider has no rates for the dates still missing — typically because they come before the start of its history. The message then turns into a warning that says so: enter those rates by hand in the pair's [Data Editor](../fx/detail/data-editor.md).

Pairs with manual rates only (no provider) get a warning of their own: its **View FX** button opens the page of the first pair it lists, where you add the rates yourself.

!!! tip "Fill a pair's whole history at once"

    Open the [FX page](../fx/index.md), choose the **All** range and click [Sync All](../fx/sync.md): LibreFolio downloads everything the providers publish for your pairs, up to today. A pair you add with a provider does this by itself — see [Adding a Currency Pair](../fx/add-pair.md).

---

## 🔗 In this section

- 💰 **[KPI Cards](kpi-cards.md)** — Net Worth, Period P&L, and Returns explained
- 📊 **[Charts](charts.md)** — Growth Chart and Allocation Panel explained
- 🔍 **[Positions & Analysis](positions.md)** — Open positions, table vs. map views, and detailed FIFO tax lot analysis.
- 🥧 **[Allocation](allocation.md)** — Filter your portfolio and see where that part is exposed, by sector, area, type or asset.

## 🔗 Related theory

- **[NAV / Net Worth](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/nav.md)**
- **[Book Value](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/book-value.md)**
- **[Period P&L](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/period-pnl.md)**
- **[Deposited Capital & Total P&L](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/deposited-capital.md)**
- **[Performance Metrics overview](../../financial-theory/technical-analysis/performance-metrics/index.md)**
