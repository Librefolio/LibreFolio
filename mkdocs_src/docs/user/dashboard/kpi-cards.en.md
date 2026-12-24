# 💰 KPI Cards

The three cards at the top of the Dashboard answer three questions at a glance: **what did I earn in this period**, **how well did my money work**, and **what is my portfolio worth**.

They follow the time range and the broker filter at the top of the page, and a broker's page shows the same cards for that broker alone. The **?** icon in a card's corner opens its section below.

<div class="screenshot-container" style="max-width: 700px; margin: 1.5rem auto 2rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="kpi-top" alt="The top of the Dashboard: the period, currency and broker controls, then the three KPI cards — Period P&L with its four rows, Returns with the timing effect and four returns, Net Worth with its rows and bars">
</div>

- 📉 **[Card 1 — Period P&L](#card-1-period-pl)** — the money your investments made in the period
- 📈 **[Card 2 — Returns](#card-2-returns)** — your returns in percent, and what your timing did to them
- 💰 **[Card 3 — Net Worth](#card-3-net-worth)** — what you own, and your gain since the start

!!! note "Shared brokers count for your share"

    The Dashboard adds up the brokers you **own** with a share above 0%, each in proportion to that share: a 50% owner sees half of the broker's value and P&L. Brokers where you are an Editor or a Viewer are not counted here; their own page shows them, with their full amounts. See [Broker Sharing](../brokers/sharing.md).

---

## 📉 Card 1 — Period P&L {: #card-1-period-pl }

How much money did your investments make in the selected period? The **Period P&L** card answers, leaving out the money you moved in or out yourself.

<div class="kpi-card-crop-container card-period-pnl">
    <img class="gallery-img" data-category="dashboard" data-name="kpi-top" alt="Period P&L Card">
</div>

**Metrics shown**

- **Period P&L** — the big number: $\text{NAV}_{\text{end}} - \text{NAV}_{\text{start}} - \text{Net flows}$, the net flows being the capital you moved in or out → [Period P&L](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/period-pnl/index.md)
- **The line under it** — for example `-1,141 € (-1.95%)`: how much your Total P&L moved since yesterday, and that change as a percentage of yesterday's portfolio value (panel below)
- **Unrealized change** — how the unrealized gain or loss of your holdings moved over the period, exchange-rate effect included → [Period PnL](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/period-pnl/index.md)
- **Sales** — the realized gain or loss of the period's sales, against the average cost of the units sold → [Weighted Average Cost](../../financial-theory/technical-analysis/performance-metrics/weighted-average-cost.md). An adjustment that removes units counts as a sale for nothing: a loss of what those units cost ([Outgoing Adjustments](../../financial-theory/instruments/transaction-types/adjustment.md#outgoing-adjustments))
- **Income** — what your assets and your cash paid you: dividends, interest (coupons and P2P interest included) and [Rewards](../../financial-theory/instruments/transaction-types/reward.md) at their value on receipt; its tooltip gives the three figures → [Dividend & Interest](../../financial-theory/instruments/transaction-types/dividend-interest.md)
- **Fees & taxes** — commissions and taxes recorded as transactions; hover the row for the split → [Fee & Tax](../../financial-theory/instruments/transaction-types/fee.md)

**How to read it**

- **Green is a gain, red a loss** — and a deposit or a withdrawal is neither.
- **The four rows explain the big number.** What they cannot see is in the [Period view](positions/period.md):
    - **FX on cash** — what the exchange rates did to cash you hold in another currency, a row for each broker whose cash the rates moved;
    - **Transfers at market value** — when you look at only some of your brokers, securities moved to or from a broker outside your selection count at their market value on the day, a row for each broker involved ([how it works](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/period-pnl/other-effects.md#transfers-at-market-value));
    - **Other / reconciliation residual** — the rest, such as assets moving between two of your brokers on the first or last day.
- **The longest bar** is the row that moved your result the most.

??? info "📏 The line under the big number — how it is computed"

    It is the change of your Total P&L — your gain or loss since the start — from yesterday to today, *today* being the end date of the period. The percentage compares it with yesterday's net worth — the value of the whole portfolio — taken without its sign:

    $$
    \Delta = \text{Total P}\&\text{L}_{\text{today}} - \text{Total P}\&\text{L}_{\text{yesterday}} \qquad \text{percentage} = \frac{\Delta}{\left|\text{Net Worth}_{\text{yesterday}}\right|} \times 100
    $$

    - **Sign and colour follow the change**, even while the Total P&L is a loss: from `-558.10 €` to `-466.79 €` on a net worth of 10,000 €, the line reads `+91.31 € (+0.91%)`.
    - **The base is the portfolio, not the Total P&L**: close to zero, a Total P&L would turn the same change into a huge percentage that says nothing.
    - **It is missing only when the period ends on your portfolio's first day**: there is no day before to compare with. The percentage is left out when yesterday's net worth is exactly zero; a day without change shows `0.00%`.
    - **On a Monday** the line covers the whole weekend, since a day without a market keeps the last trading day's prices.

### 💱 Unrealized change by currency {: #unrealized-change-by-currency }

Hover **Unrealized change** to split it by the currency your assets are priced in — here with euro as display currency:

| Row | What it shows |
|-----|---------------|
| 📈 **Assets in USD** | What your dollar assets did *in dollars* — their own price change — counted at the day's exchange rate |
| 💱 **USD → EUR rate** | What the exchange rate did to what you paid for them |
| ❔ **USD, not split** | Only when, on the first or last day, some of those assets had no rate or an incomplete purchase cost: their change, in one piece |

There is a 📈 row for every currency, euro included, and a 💱 row for every currency other than your display currency; together the rows add up **exactly** to the Unrealized change.

An asset with no price at all is valued at what it cost you: on that day it has no unrealized gain or loss and adds nothing to any row.

??? example "A US ETF on a euro dashboard"

    During the period you bought 10 units for €400, when they were worth 500 USD. At the end of the period they are worth 550 USD, and 1 USD = €0.75. The tooltip shows:

    - 📈 **Assets in USD**: (550 − 500) × 0.75 = **+€37.50** — your ETF gained 10% in dollars;
    - 💱 **USD → EUR rate**: 500 × 0.75 − 400 = **−€25.00** — the dollar lost value against the euro;
    - together, the **Unrealized change**: 550 × 0.75 − 400 = **+€12.50**.

🔗 **Theory**: [Unrealized change by currency](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/period-pnl/by-currency.md#unrealized-change-by-currency) — the formulas behind each row

---

## 📈 Card 2 — Returns {: #card-2-returns }

How well did your money work, whatever the size of your portfolio? The **Returns** card answers in percentages, and its big number tells you whether your timing helped.

<div class="kpi-card-crop-container card-returns">
    <img class="gallery-img" data-category="dashboard" data-name="kpi-top" alt="Returns Card">
</div>

**Metrics shown**

- **Timing effect** — the big number, in percentage points (pp): $\text{MWRR}_{\text{cumulative}} - \text{TWRR}$ → [Timing Effect](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/timing-effect.md)
- **ROI** — the period's gain against the capital invested: the portfolio's value when the period began, plus deposits and minus withdrawals since. A range that starts before your first transaction counts your first deposit as capital too, so the ROI is the one of your whole history → [Simple ROI](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/roi.md#dashboard-period-roi)
- **TWRR** — how your asset choices performed, whatever the timing of your deposits → [TWRR](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/twrr.md)
- **MWRR cumulative** and **MWRR annualized** — your personal return, deposit timing included, over the period and as a yearly rate → [MWRR](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/mwrr.md)

**How to read it**

- **Favorable timing** (green): you tended to deposit before prices rose. **Unfavorable timing** (red): you tended to deposit at the peaks. Close to zero it reads **Neutral timing**, neither green nor red.
- **TWRR judges the strategy, MWRR your personal result** — as for a fund manager and an investor.
- **The four rows cover the whole period**.
- **`—` means no value**: a return LibreFolio cannot compute for the period.
    - **The MWRR and the TWRR** stay at the return you had reached after you sold everything and withdrew the cash ([MWRR](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/mwrr.md#emptied), [TWRR](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/twrr.md#emptied)). They show `—` when you lost everything, or when the portfolio is worth less than zero.
    - **The TWRR** shows `—` when your debts exceed what you hold, or when the period holds no deposit or withdrawal at all ([When No TWRR Is Shown](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/twrr.md#when-no-twrr)).
    - **The timing effect** needs both: when one is missing it shows a grey `—`, with no timing label.
    - **The ROI is never `—`**: without capital invested in the period it reads `0.00%`.
- **After you sell everything and withdraw the cash**, or lose everything, the ROI is your gain or loss on all the money you put in, here and on the Net Worth card ([A Portfolio You Emptied](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/roi.md#emptied)).

---

## 💰 Card 3 — Net Worth {: #card-3-net-worth }

What is your portfolio worth at the end of the period, and what has it gained since you started? The **Net Worth** card answers, cash included.

<div class="kpi-card-crop-container card-net-worth">
    <img class="gallery-img" data-category="dashboard" data-name="kpi-top" alt="Net Worth Card">
</div>

**Metrics shown**

- **Net Worth** — the big number: securities at market value, plus cash, plus anything in transit between your brokers → [NAV / Net Worth](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/nav.md)
- **The line under it** — for example `-1,141 € (-1.95%)`: your Total P&L since the start, and in brackets the ROI, that is the Total P&L as a percentage of the capital you put in (panel below)
- **Market Value** — what the assets you hold are worth at market prices → [NAV / Net Worth](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/nav.md)
- **Purchase Cost** — what the positions you still hold cost you, each purchase at its own date's exchange rate → [Book Value](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/book-value.md)
- **Cash** — the cash at your brokers; hover it to split the capital you deposited from the returns you made → [Cash pools](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/cash-pools.md#three-pool-cash-model)
- **Deposited Capital (Period)** — deposits minus withdrawals in the period, green to the right and red to the left; hover it for the totals → [Deposited Capital](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/deposited-capital/index.md)

$$
\text{Total P}\&\text{L} = \text{Net Worth} - \text{Capital put in since the start}
$$

That capital is every deposit minus every withdrawal, plus the purchase cost of securities you brought in without cash, such as an opening position; the ROI in brackets divides the Total P&L by it.

**How to read it**

- **End date or period?** The big number and the first three rows are values on the end date; Deposited Capital (Period) counts only the movements between start and end.
- **The small caret** on a bar marks its value at the start of the period (hover it); Market Value turns red when it ends below it.
- **Net Worth includes cash**, unlike the "securities value" of a bank statement.
- **The Total P&L is not a daily change**: for today's pulse, see the small line on Card 1.

---

## 🔗 Related

- 🔍 **[Positions & Analysis](positions/index.md)** — the same results, position by position
- 📊 **[Charts](charts/index.md)** — the Growth chart's **P&L** view follows your Total P&L over time
- 📐 **[Performance Metrics overview](../../financial-theory/technical-analysis/performance-metrics/index.md)** — every metric on these cards, with its formula
- 🛠️ **[Technical details](../../developer/frontend/pages/index.md#dashboard)** — for developers: where the cards' figures come from

---

*[⬅️ Back to Dashboard Overview](index.md)*
