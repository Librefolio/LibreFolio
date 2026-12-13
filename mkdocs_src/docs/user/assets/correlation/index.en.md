# 🧪 Correlation Tab

The **Correlation** tab of the [Assets page](../index.md) asks the Risk tab's questions of a **selection of assets** you put together — assets you own, assets you only watch, or a broker's holdings.

Open it from **Assets** in the sidebar, then the **Correlation** tab in the toolbar. A selection has no weights, so the tab shows percentages and ratios, never money: for your own money, see the Dashboard's [Risk tab](../../dashboard/risk/index.md).

Each question below has its own page, with its tools and how to read them.

---

## 🧺 Building the Selection {: #building-the-selection }

The card at the top answers *which assets are compared?* Each chip is one selected asset, and the tab remembers your selection in this browser.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-asset-picker" alt="The + panel open over the selection card: search, Type and Currency filters, two assets ticked with Add 2, and, read-only, the assets that cannot be analysed in the period, each with its reason" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Tools shown**

- **Eligibility check** — whether an asset has enough prices in the period to be analysed → [Data Quality](../../../financial-theory/technical-analysis/risk-metrics/data-quality/index.md)

**How to read it**

- **Add assets with the +**, remove one with its **×**, or change many at once with **Select all**, **Deselect all**, **Invert** and **My assets** — up to **100 assets**.
- **My assets** opens a menu: **All my holdings**, or one broker under **By broker**. Your choice replaces the selection with the assets held on the last day of the period.
- **The counter** — *3 in the analysis, of 42 that can be analysed* — counts the selected assets being analysed, out of all those that could be over the period set in the toolbar.
- **A dashed chip** cannot be analysed in this period: it stays selected, but out of the results. **An amber chip** is analysed, with a warning. Hover or tap a chip to read why.
- **If the period leaves some assets without prices**, an amber strip offers **Use the period in which all have prices**, which moves the page's dates to fit them all.

---

## 🕸️ Correlation {: #correlation }

Which of the selected assets move together.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-correlation" alt="The Correlation section with five assets: the triangular matrix with its legend, the five order buttons and the type, sector and region badges; The most alike pairs RE Loan Roma with RE Loan Milano at 0.94, near-identical, and The ones that offset is empty" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

The matrix, its order buttons and the two lists of pairs: [Correlation](matrix.md)

---

## 📉 How Much Did Each of These Hurt? {: #how-much-did-each-hurt }

The losses of each asset, side by side.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-hurt-table" alt="The How much did each of these hurt? table: one row per asset with Bad day, Bad month, Worst fall and how long it lasted, Below peak now and Rise to peak" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

The columns and how to read them: [How Much Did Each of These Hurt?](hurt.md)

---

## 📈 How Did Each One Move? {: #how-did-each-move }

The best moments of each asset, and what its days were like.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-move-table" alt="The How did each one move? table: one row per asset with Best day, Best 30 days and Largest rally with their dates, Gains / losses, Positive days and Semi-dev." style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

The columns and how to read them: [How Did Each One Move?](move.md)

---

## ⚖️ What Did Each of These Pay for Its Risk? {: #what-did-each-pay }

Risk against return, asset by asset, and against a benchmark.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-risk-return" alt="What did each of these pay for its risk? with S&P 500 as the benchmark: its tinted row opening the table, the period line, and the chart with the asset circles, the benchmark's diamond and the dashed line" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

The table, the chart and [choosing the benchmark](paid.md#choosing-the-benchmark){: #choosing-the-benchmark }: [What Did Each of These Pay for Its Risk?](paid.md)

---

## ⏮️ What If…? {: #what-if }

A past episode, replayed on each asset.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-replay" alt="What if…? after Run replay: the box of assets left out, grouped by reason, with the button that replays the shorter period, above the table with Return and Effect" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Choosing the episode and reading the result: [What If…?](what-if.md)

---

## 🚩 Notices and Missing Data {: #each-section-speaks-for-itself }

When something is wrong with the data, the tab says so once, right below the selection card, and names the results it affects.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-notice" alt="Top of the Correlation tab: the folded data-quality banner, the notice Some results are partial with its Measurements affected badges, and the Correlation section's amber banner Unavailable for the selected data" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Tools shown**

- **Data quality** — missing or outdated prices and exchange rates, and the results they make partial → [Data Quality](../../../financial-theory/technical-analysis/risk-metrics/data-quality/index.md)

**How to read it**

- **The data-quality banner** lists what to fix, each problem with its action, such as **Sync prices** or **Sync rates**. Click it to open the list.
- **A currency pair with no exchange-rate route** gets its own **Add FX pair** button in that banner, as on the [Risk tab](../../dashboard/risk/index.md#notices); the analysis recalculates by itself once the pair's rates are downloaded.
- **The notice** below it names the **partial** results and their cause. A partial result still shows its figures: read them with that cause in mind.
- **A section's own amber banner** means a result did not come back at all, often because the period is too short: choose a longer one, or sync the prices.
- **What if…?** reports its own problems inside its section.

---

## 🔎 Good to Know {: #reading-the-numbers }

- **One period for all the assets.** Every figure covers the same days for every selected asset, so the rows can be compared. An asset with a shorter history shortens that period for all of them, and their figures change: this is expected → [Data Quality](../../../financial-theory/technical-analysis/risk-metrics/data-quality/alignment.md#alignment-what-missing-data-actually-costs)
- **One currency.** Returns are measured in your **Default Currency**, set in [Preferences](../../settings/preferences.md) (the instance's default if you never chose one), exchange-rate moves included.
- **A dash is not a zero.** The figure could not be measured for that asset over this period; hover or tap it to read why.
- **The risk-free rate**, beside **Compared with**, is the same one as on every risk page: what it is and what it changes → [The Risk-Free Rate](../../dashboard/risk/index.md#risk-free-rate)
- **Another page, another figure.** Another page or another selection measures over different days: compare figures only when they cover the same period.

---

## 🔗 Related {: #related }

- 📋 **[Asset List](../index.md)** — the Assets tab, its toolbar and its date range
- 🛡️ **[Dashboard Risk Tab](../../dashboard/risk/index.md)** — the same questions, for your own portfolio
- 📊 **[Risk Metrics](../../../financial-theory/technical-analysis/risk-metrics/index.md)** — the theory behind every section of this tab
- 🛠️ **[Technical details](../../../developer/frontend/components/features/risk-lab/index.md)** — for developers: how this tab works inside
