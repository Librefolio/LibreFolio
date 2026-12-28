# 🛡️ Risk Tab

The **Risk** tab of the [Dashboard](../index.md) shows how risky your portfolio is, through plain questions — from what really happened to what could happen. It sits between **Allocation** and **Transactions**, and every broker's page has the same tab for that broker alone.

The tab is a column of blocks, one question each. Each block below has its own page, with its tools and how to read them.

On a narrow screen the tab shows one question at a time: the arrows move to the next one, and the menu lists them all, each with its main figures. On a wide screen every question is on the page, and a bar with their names follows you as you scroll.

---

## 📉 How Much Can It Hurt? {: #how-much-can-it-hurt }

The losses your portfolio actually went through: a bad day, a bad month, the worst fall.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-hurt" alt="The How much can it hurt? block: the A bad day, Thirty bad days and The worst fall cards, each with its amount, and their detail lines (the worst day and when, the worst 30 days and when, the worst fall's dates and how long it lasted, recovery needed, Drawdown at risk, Average beyond the threshold, Ulcer index); then Time spent below the peak, and the Distribution of daily returns with the VaR threshold" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Its cards, the time spent below the peak and the distribution of daily returns: [How Much Can It Hurt?](hurt.md)

---

## 📈 How Does It Move? {: #how-does-it-move }

The positive twin of the first: the best moments of the period, and what the days were like.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-move" alt="The How does it move? block: the cards The best day with its date and the average up and down day, Thirty good days with its dates, The largest rally with its dates, duration and positive streak, and What the days were like with gains against losses, positive days, semi-deviation, below the peak on average and extreme days" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Its cards and how to read them: [How Does It Move?](move.md)

---

## 🧩 Am I as Diversified as I Think? {: #diversification }

Which holdings carry the risk, and which move together.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-diversification" alt="The Am I as diversified as I think? block: the sentence under the title; the cards How many independent bets do I really hold?, Did spreading the money achieve anything? and How much of me is not measured here?; the holdings with weight, risk contribution and the two-sided bar; and Which of these are the same bet?, with its matrix, The most alike and The ones that offset" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

The independent bets, the risk contribution and the matrix: [Am I as Diversified as I Think?](diversification.md)

---

## ⚖️ Am I Being Paid for This Risk? {: #being-paid }

Return against risk, holding by holding and against a benchmark.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-paid" alt="The Am I being paid for this risk? block, compared with MSCI World Index: the table opened by the Portfolio and benchmark rows, with Weight, Volatility, Ann. return, Sortino, Sharpe, Beta and Correlation; the risk/return chart with the dots of the holdings and of the portfolio sized by weight, the benchmark's diamond and the dashed line from the risk-free rate; and the notes under the chart" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

The table, the risk/return chart and the benchmark: [Am I Being Paid for This Risk?](paid.md)

---

## 🔮 What If…? {: #what-if }

A past crisis, a shock you choose, or a simulation.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-whatif" alt="The What if…? block open: the Historical replay: Partial notice, Add: Hypothetical shock and Simulation, and the Historical replay box after Run replay, with the Global Financial Crisis preset and its period, the box of the asset left out, the total sentence, and the table with Weight, Return, Contribution, Impact and Effect" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

The three tools and how to read their results: [What If…?](what-if.md)

---

## 🚩 Notices and Missing Data {: #notices }

A risk figure is only as good as the prices behind it. When data is missing or old, the tab says so, and what that changed.

**Tools shown**

- **Data quality** — missing or old prices and rates, and the holdings they leave out → [Data Quality](../../../financial-theory/technical-analysis/risk-metrics/data-quality/index.md)

**How to read it**

- **The banner at the top** lists missing or old prices and exchange rates: fix them with its buttons, or with **Sync** at the top right.
- **A currency pair with no exchange-rate route** gets its own **Add FX pair** button in the banner. It opens the **Add New Currency Pair** window already filled in with that pair; once the pair is saved and its rates downloaded, the tab recalculates by itself → [Adding a Currency Pair](../../fx/add-pair.md)
- **The notice above the blocks** says which results are partial, and why.
- **A banner inside a block** names a figure that could not be computed, with the reason.
- **A dash (—)** means a figure could not be measured: it never means zero.
- **To try again**, press **Refresh**, or run the What If…? tool again.

---

## 🔎 Good to Know {: #good-to-know }

- **The Dashboard's tab covers your portfolio** — every broker you own with a share above 0%, at your share — over the Dashboard's date range and currency. A broker filter narrows it as it narrows the other tabs: the risk is then the one of the brokers the filter keeps, and a subtitle says so.
- **On a broker's page**, the tab shows the same blocks for that broker alone.
- **Past and today.** The losses, the moves and the Portfolio row of **Am I Being Paid?** follow the portfolio you really held. The risk contribution and **What If…?** work on the holdings you have today.
- **Changing the period or the currency** recalculates every block and clears the What If…? results: run them again.
- **Calculation details**, folded at the bottom of each block, shows how much data the figures rest on.

---

## 📐 The Risk-Free Rate {: #risk-free-rate }

The **risk-free rate** is what you could earn without taking risk: 0% until you set it, one value for every risk page. Set it beside **Compared with** in [Am I Being Paid for This Risk?](paid.md) (on a single asset's tab, under the line with the period and the currency); it applies when you press Enter or leave the field.

Sharpe and Sortino count the return above it; **Gains / losses** and the semi-deviation count from it, and their sentences name the rate they used. The ⓘ beside it suggests where to read one: the latest yield of a short government bill → [Sharpe Ratio](../../../financial-theory/technical-analysis/risk-metrics/sharpe-ratio.md)

---

## 🔗 Related {: #related }

- 🧪 **[Correlation Tab](../../assets/correlation/index.md)** — the same questions, asked of a selection of assets you choose
- 📚 **[Risk Metrics](../../../financial-theory/technical-analysis/risk-metrics/index.md)** — the theory behind every figure; each block's book icon opens it
- 📊 **[Dashboard](../index.md)** — the other tabs, the date range, the currency and the broker filter
- 🏦 **[Brokers](../../brokers/index.md)** — each broker's page, with its own Risk tab
- 🛠️ **[Technical details](../../../developer/frontend/components/features/risk-lab/dashboard-risk-tab.md#dashboard-risk-tab)** — for developers: how this tab works inside
