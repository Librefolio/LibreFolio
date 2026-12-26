# 📊 Dashboard

The Dashboard is your **portfolio's command center**: one screen that tells you what your portfolio is worth, how it
is performing, and where your money is allocated.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="kpi-top" alt="The top of the Dashboard: the time range presets and dates, the currency and broker filters, AI Export and Refresh, the tabs, then the Period P&L, Returns and Net Worth cards and Cash Balances" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🗂️ Tabbed Layout

1. **Overview** (default) — the figures and the charts of the whole portfolio, below.
2. **[Positions](positions/index.md)** — open holdings, weights, and the lots (FIFO) behind each one.
3. **[Allocation](allocation.md)** — where a part of your portfolio is exposed: filters by class, asset and bucket, a
   chart or a map, a table and a class-by-dimension matrix.
4. **[Risk](#risk-tab)** — the **Portfolio risk** panel.
5. **[Transactions](#transactions-tab)** — the operations of the selected range and brokers.

---

## 📈 Overview Tab

| Section | Description |
|---------|-------------|
| **[KPI Cards](kpi-cards.md)** | Net Worth, Period P&L, and rate-of-return metrics. |
| **Cash Balances** | Liquid balances by currency across the brokers in scope. |
| **[Growth Chart](charts/growth.md)** | Portfolio value over time in three views: absolute values (Abs), rates of return (%), and the money actually earned (P&L). |
| **[Allocation Panel](charts/allocation-panel.md)** | What the portfolio is made of, by Type, Sector, Area or Asset, today and over time. |
| **[Coupon Calendar](coupon-calendar.md)** | When your bonds pay, how much, and what was collected. Only when you hold bonds. |

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="main" alt="The Dashboard Overview: the KPI cards and Cash Balances at the top, then the Portfolio Growth chart in Abs view beside the Asset Allocation donut by type" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 🪙 Cash Balances

The **Cash Balances** panel adds up your cash by currency: USD at one broker and EUR at another show side by side.
With the broker filter on, it counts only the cash of the selected brokers.

---

## 🛡️ Risk Tab {: #risk-tab }

The **Portfolio risk** panel answers five questions: **How much can it hurt?**, **How does it move?**, **Am I as
diversified as I think?**, **Am I being paid for this risk?** and **What if…?** See [Risk Tab](risk/index.md).

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-hurt" alt="The How much can it hurt? block: the A bad day, Thirty bad days and The worst fall cards, each with its amount, and their detail lines (the worst day and when, the worst 30 days and when, the worst fall's dates and how long it lasted, recovery needed, Drawdown at risk, Average beyond the threshold, Ulcer index); then Time spent below the peak, and the Distribution of daily returns with the VaR threshold" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

It follows the dashboard's date range and target currency, and covers every broker you own with a share above 0%, or
only those the broker filter keeps: a subtitle then says the risk is the one of that subset.

---

## 💸 Transactions Tab {: #transactions-tab }

The operations of the selected range and brokers, in a list that works like a broker's Transactions tab, with the same
buttons, columns, row actions and selection bar. See [Transactions](../transactions/index.md).

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="transactions-tab" alt="The Transactions tab of the Dashboard: the operations of the selected range and brokers, in the same list as a broker's Transactions tab" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

- With one broker in the filter, **Import** and **Add Transaction** start on it; with several, you pick the broker in
  the form.
- **Uploaded Reports** shows one section per broker of the filter.
- A transfer paired with a broker you can only view has no checkbox.

---

## 🎛️ Date Range, Filters & AI Export

- **Time range** — presets from **1W** to **All**, or a custom range via the date picker.
- **Broker filter** — the brokers counted, on every tab, Risk included.
- **Target currency** — the one currency every amount is converted into. The list offers your default currency and
  both ends of each of your FX pairs.
- **AI Export** (:material-brain:) — a clipboard export of the facts in scope (**Export Data**), or of the facts with
  a focused question (**Request Analysis**), at the detail level **Compact**, **Standard** or **Full**. LibreFolio does
  not contact an AI service. See [Portfolio AI Export](../ai-export/portfolio.md) or the
  [AI Export overview](../ai-export/index.md).
- **Refresh** (:material-refresh:) — recalculates everything: see [Coming back and refreshing](#coming-back-and-refreshing).

Your choices last for the session in this browser tab, a reload included, and reset when you log out. The time range is
shared with the other pages that have one (Assets, FX, their detail pages and each broker's page).

??? info "💱 A currency missing from the list"

    A currency that a [chain route](../fx/add-pair.md) only passes through is not offered: syncing a chain stores only
    the rate of its own pair, so LibreFolio has no rates to convert into that currency. Give it a pair of its own: pick
    **Create forex…** at the bottom of the list, or tick **Also create intermediate pairs** when you add a pair through
    a chain route.

!!! tip "Scope matters"

    When you filter to a single broker, cash transfers *to other brokers* become external flows for that scope. This affects [Deposited Capital](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/deposited-capital/index.md) and [P&L](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/period-pnl/index.md) calculations.

!!! note "Sharing affects these numbers"

    The dashboard counts only the brokers you **own** with a share above 0%, each **scaled by your ownership share**:
    with a 50% share you see half of that broker's value, income and P&L in the totals.

    Brokers where you are an **Editor** or a **Viewer** (always a 0% share) are left out, like those you own at 0%: from
    the totals, the broker filter and every tab. Their own broker page counts them **whole**, for every role. See
    [Broker Sharing](../brokers/sharing.md).

A broker's page is this same Dashboard on one broker, with that broker's own **Info** tab: see [The broker page is the Dashboard on one broker](../brokers/index.md#broker-page-is-dashboard).

---

## 🔄 Coming back and refreshing {: #coming-back-and-refreshing }

Come back to the Dashboard, from the sidebar or with the **←** of an asset page, and it shows at once what it showed
when you left, every tab included: no loading placeholders, and the KPI figures do not count up from zero. If you
changed the time range on another page meanwhile, it opens on that range.

- **If nothing changed in the meantime**, LibreFolio recalculates nothing.
- **If something changed** (a transaction; prices, rates or events entered by hand or synced; an asset edited or
  merged; one of your brokers or your access to it; the live price an open asset page checks), the old figures stay on
  screen while LibreFolio recalculates, then the numbers move to the new values. A sync that brought nothing new is not
  a change.

**Refresh** recalculates everything, even when nothing changed: the figures, the Period view, the lots panel and the
Risk tab. What you see stays on screen meanwhile.

If a recalculation fails, the figures already on screen stay and a message tells you so. On the Risk tab this holds
only for the period and currency you are viewing: a new choice whose calculation fails shows *Risk data could not be
loaded.* rather than the figures of your previous choice.

---

## 🌡️ Data Quality Banner {: #data-quality-banner }

When a price or an exchange rate is missing or old on the end date, a banner above the KPI cards says which assets or
pairs it affects, and how to fix them: [Data Quality Banner](data-quality.md).

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="data-quality-banner" alt="Dashboard data-quality banner with per-asset links: two assets with outdated prices, and a pair with missing exchange rates" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🔗 In this section

- 💰 **[KPI Cards](kpi-cards.md)** — Net Worth, Period P&L, and Returns explained
- 📊 **[Charts](charts/index.md)** — Growth Chart and Allocation Panel explained
- 🗓️ **[Coupon Calendar](coupon-calendar.md)**: your bonds' coupons, collected and expected
- 🌡️ **[Data Quality Banner](data-quality.md)** — missing or old prices and rates, and what to do
- 🔍 **[Positions & Analysis](positions/index.md)** — Open positions, table vs. map views, and detailed FIFO tax lot analysis.
- 🥧 **[Allocation](allocation.md)** — Filter your portfolio and see where that part is exposed, by sector, area, type or asset.

## 🔗 Related theory

- **[NAV / Net Worth](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/nav.md)**
- **[Book Value](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/book-value.md)**
- **[Period P&L](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/period-pnl/index.md)**
- **[Deposited Capital & Total P&L](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/deposited-capital/index.md)**
- **[Performance Metrics overview](../../financial-theory/technical-analysis/performance-metrics/index.md)**
