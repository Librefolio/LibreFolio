# 📈 Portfolio Growth Chart {: #portfolio-growth-chart }

How has the portfolio grown? The **Abs / % / P&L** toggle answers in money, as a rate of return, or as the money
actually earned ([P&L view](pnl.md)).

<div class="lf-screenshot-carousel" data-carousel="carousel-growth" data-carousel-interval="5000" data-show-titles="true" style="margin: 1.5rem 0 2.5rem 0;">
  <div class="lf-screenshot-carousel-item is-active chart-crop-container" data-title="📈 Absolute Mode" alt="Growth Chart — Absolute Mode">
     <img class="gallery-img" data-category="dashboard" data-name="main" alt="Growth Chart — Absolute Mode: the Purchase Cost, Returns and Capital areas, the Net Asset Value line and the dashed Deposited Capital line">
  </div>
  <div class="lf-screenshot-carousel-item chart-crop-container" data-title="📈 Percentage Mode" alt="Growth Chart — Percentage Mode">
     <img class="gallery-img" data-category="dashboard" data-name="main-pct" alt="Growth Chart — Percentage Mode: the MWRR, TWRR and ROI lines from 0 % at the start of the period">
  </div>
</div>

- **Your view is remembered** — with the P&L sub-view, in this browser and for each user, and the broker pages share
  it. The chart starts on **Abs**.
- **No rate-of-return data** — **%** is greyed out and the chart shows **Abs**, but keeps your choice: **%** comes back
  as soon as there is data to draw (another period or broker, or the next time you open the chart), unless you pick
  another view in the meantime.
- **A long period** is grouped into weeks, then months, and for a history of many decades years; a **Weekly**,
  **Monthly** or **Yearly** badge says which.
- **Hide amounts** (the eye button in the top bar) turns every amount on the axis and in the tooltips into `•••`;
  signs, currencies, lines and colours stay. See [Privacy mode](../../settings/preferences.md#privacy-mode).

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="privacy-masked" alt="The Dashboard with Hide amounts on: the crossed-out eye button in the header, the amounts of the KPI cards and of Cash Balances shown as ••• with their sign and currency, the percentages still readable, and the Portfolio Growth axis masked" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 💶 Abs — absolute values

| Series | Meaning |
|--------|---------|
| **Purchase Cost** (area) | What the positions you hold cost you (average cost × quantity) |
| **Returns** (area) | Returns held as cash (dividends, interest, realized gains not yet reinvested, exchange-rate gains on cash you hold in another currency) |
| **Capital** (area) | Deposits not yet invested, held as cash |
| **[Net Asset Value](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/nav.md)** (line) | Total portfolio value at current market prices |
| **[Deposited Capital](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/deposited-capital/index.md)** (dashed line) | Net external capital contributed over time |

**The gap between the two lines is your Total P&L**: every gain ever made (unrealized, realized, interest, dividends,
and exchange-rate gains or losses on cash held in another currency) minus fees and taxes. The tooltip gives it in
green or red, with the three areas as **Assets at Cost** (assets moving between your brokers included), **Returns**
and **Capital**.

- **Assets valued at their purchase price**, such as P2P loans with no live market price, keep NAV close to Purchase
  Cost, so the gap can be thin: read **Total P&L** in the tooltip.
- **Money from a broker outside the view** (a broker's page, or the broker filter on) is **Capital**, as a deposit
  would be — or **Returns** again, if it brings back returns you withdrew earlier.
- **Money sent to a broker outside the view** leaves **Capital** first, then **Returns**, as a withdrawal does. The
  same goes, in every view, for the half of a transfer whose other half was deleted or unlinked.

🔗 **Theory**: [Deposited Capital & Total P&L](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/deposited-capital/index.md) · [Cash Decomposition](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/cash-pools.md#three-pool-cash-model)

---

## 📉 % — rate of return

Each line is the return accumulated since the start of the selected period:

| Series | What it shows |
|--------|--------------|
| **[MWRR cumulative](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/mwrr.md)** | Your personal money-weighted return including deposit timing |
| **[TWRR](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/twrr.md)** | Pure asset strategy return, ignoring when you deposited |
| **[ROI](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/roi.md)** | Raw return on net invested capital |

The gap between MWRR and TWRR is the [Timing Effect](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/timing-effect.md):
what the timing of your deposits added or took away.

??? info "📉 Days without a line"

    - **MWRR** has a gap on the days that have no MWRR, by the same rule as the MWRR cards ([MWRR](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/mwrr.md)): a value of
      zero or less, net withdrawals that leave no invested capital, or a value that is not known. After you sold everything
      and withdrew the cash, it stays flat instead.
      When the last day of the period has none, the [Data Quality banner](../index.md#data-quality-banner) says
      *MWRR cannot be calculated for this period*.
    - **TWRR** has a gap on the days your debts exceed what you hold, by the same rule as the TWRR card. After you sold
      everything and withdrew the cash it stays flat, and new deposits pick up from there.
      A period with no deposit or withdrawal has no TWRR on any day, so the line is empty
      ([When No TWRR Is Shown](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/twrr.md#when-no-twrr)).
    - **ROI** has no gap.

---

## 🔎 Your transactions on the chart {: #operations }

Small marks on the line show the days you bought, sold or were paid, so you can see how the portfolio was doing at that
moment. They appear in **Abs**, **%**, and in the **Line** and **Candles** of P&L.

<div class="lf-screenshot-carousel" style="margin: 1.5rem 0 2.5rem 0;">
  <div class="lf-screenshot-carousel-item is-active chart-crop-container" alt="The Portfolio Growth chart in P&L mode, Line view: the round marks of purchases, dividends and interest on the line, one legend entry per type, and the open list of the purchases under one mark">
     <img class="gallery-img" data-category="dashboard" data-name="growth-operations" alt="The Portfolio Growth chart in P&L mode, Line view: the round marks of purchases, dividends and interest on the line, one legend entry per type, and the open list of the purchases under one mark">
  </div>
</div>

1. Rest the mouse on a mark, or tap it: the list of those transactions opens, up to five and then *and N more*.
2. Zoom in to separate the marks that joined because their days are too close.
3. Click a type in the legend to hide or show only its marks. The two-arrow button beside **Abs**, *Transactions on the
   chart*, hides or shows them all.

| Mark | Transaction | At first |
|------|-------------|----------|
| Triangle up | Purchase | On |
| Triangle down | Sale | On |
| Coins | Dividend | On |
| Percent sign | Interest | On |
| Gift | Reward in kind | On |
| Arrow going in | Deposit | Off |
| Arrow going out | Withdrawal | Off |

- **One mark per type and day** — two purchases on the same day share one; a purchase and a dividend stack.
- **Each row is the transaction as you recorded it**, in its own currency; the list has no total.
- **Your choices are remembered** in this browser, for each user.
- **No mark** for fees, taxes, currency exchanges, transfers and adjustments.
- **In Income** the button is off: the bars already show the same money.

---

## 〰️ How the lines are drawn {: #line-shape }

Every chart joins its points in one of three shapes:

- **Segments** (the default) — a straight line between two points;
- **Steps** — each value holds until the next one;
- **Smooth curve** — a soft line that never goes above or below the two neighbouring points, so it draws no value that
  never existed.

You pick the shape on the first page of the welcome tour and later in **Settings → Preferences**. It is kept with your
account and applies to every chart, in every browser you sign in from; until you pick one, it follows the
administrator's default. On the asset and FX detail pages, the **Line shape** row of the chart settings gives that one
chart its own shape.

The shape changes only how the points are joined: a day's value in the tooltip is always the one the report holds for
that day. Where a chart shows weeks or months, the points are not steps, so **Steps** draws segments there.

---

## 🔗 Related

- 💰 **[KPI Cards](../kpi-cards.md)** — Net Worth, Period P&L, Returns
- 💼 **[NAV / Net Worth](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/nav.md)**
- 💸 **[Deposited Capital & Total P&L](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/deposited-capital/index.md)**
- 📈 **[TWRR](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/twrr.md)** · **[MWRR](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/mwrr.md)** · **[Timing Effect](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/timing-effect.md)**
- 🛠️ **[Chart internals](../../../developer/frontend/components/charts/index.md)** — for developers: how these charts are built

---

*[⬅️ Back to Dashboard Overview](../index.md)*
