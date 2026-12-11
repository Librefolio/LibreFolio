# 🛡️ Risk Tab

The **Risk** tab of the [Dashboard](../index.md) shows how risky your portfolio is, through plain questions — from what really happened to what could happen. It sits between **Allocation** and **Transactions**, and every broker's page has the same tab for that broker alone.

The tab is a column of blocks, one question each. Each page below follows one pattern: what it answers, a screenshot, its tools and how to read them.

- 📉 **[How Much Can It Hurt?](hurt.md){: #how-much-can-it-hurt }** — the losses your portfolio actually went through
- 📈 **[How Does It Move?](move.md){: #how-does-it-move }** — the positive twin of the first: the best moments of the period, and what the days were like
- 🧩 **[Am I as Diversified as I Think?](diversification.md){: #diversification }** — which holdings carry the risk, and which move together
- ⚖️ **[Am I Being Paid for This Risk?](paid.md){: #being-paid }** — return against risk, holding by holding and against a benchmark
- 🔮 **[What If…?](what-if.md){: #what-if }** — a past crisis, a shock you choose, or a simulation
- 🚩 **[Notices and Missing Data](#notices)** — what the data lacked, and what to do about it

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
