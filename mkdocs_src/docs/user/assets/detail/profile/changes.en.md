# ✏️ Correct the data and look back

Write a value of the profile by hand, see what changed lately, and look back at the history of each item.

## ✏️ Edit data {: #edit-data }

**Edit data** opens the **Profile data** window, to write the profile by hand:

- **Find a data item and add it**, then write its value, or choose **Leave empty** to empty it on purpose. **Add row**
  adds a row to choose its item in, with a search: its box is outlined in red until you choose one.
- **Tick several rows** to act on them together: **Ask**, **Leave empty** or **Remove from the list**. The line under
  the title counts the rows, and how many are new, from the source, from the file or left empty; each kind has its own
  row colour.
- The sectors and the countries each have their own editor, in a panel that stays closed until one of them changes:
  click its title to open it. See **Set the description, sectors and countries** in [Create & Edit](../../create-edit/index.md).
- The coin's items (such as its categories) are offered only on a crypto asset; one that already has a value stays.
- **Ask** (on a row) and **Ask all** ask the asset's enrichers without saving: an empty item is filled *from the
  source*, a different one goes to **Compare with the sources**, where you choose which value to take. A value taken
  from a source is saved in that source's name, not yours.
- **True from** is the day a value you write holds from. Left empty it means today, and it cannot be after today. A
  value taken from a source has none: it holds from the day it is read.
- **Save all** saves everything at once.

The same window opens from the **Profile data** row of the asset form, right under the description; there **Keep the changes** hands them to the
form, which saves them with the asset.

## 📜 Latest changes {: #latest-changes }

The **Latest changes** panel, at the bottom of the tab, is closed at first: click its title to open it. It lists the
asset's latest changes, the last one written first, twenty per page (the pages are in the bar at the bottom of the
table):

- **True from** — the day the value holds from;
- **Data** — the item;
- **Before** and **After** — the two values, side by side; a dash when there is none. For the countries and the sectors,
  only the ones whose weight moved, the three largest moves, then how many more, and **Show the chart** opens under the
  row the same chart as in the [history](#data-history). A short note under **After** says
  what the two values do not: *First value read*, *Written by hand*, *Corrected by hand*, *Left empty on purpose*, *Back to
  the value of …*, *Confirmed by …* (a source reads the value you had written by hand), *Data of … (before, of …)*.
  A value written by hand on another day than its **True from** also says *Written by hand on …*;
- **Who** — the person who wrote it by hand, or the source that gave it, with its icon; a value that was already there
  before the profile existed reads **System**.

The values that change at every read (fund size, market capitalisation, gross and net yield, modified duration,
accrued interest) appear here only when written by hand, and with the read that replaced them: their other steps are in
their [history](#data-history).

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" loading="lazy" data-category="assets" data-name="detail-profile-changes" alt="The Latest changes panel: the annual cost read by justETF, corrected by hand, then read again" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Forget** removes a change as if it had never been made: the item goes back to the value it had before. Use it on one
row (its menu) or on the rows you select: the bar above the table shows **Forget** with the number of rows. LibreFolio
asks first, as it cannot be undone.

## 🕘 History of the data {: #data-history }

The 🕘 clock opens the **History of** window for one item. You find it on a key-figure card, beside the titles of the
sector distribution, the geographic distribution and the description; a click on a detail row with a value opens it
too.

- At the top, a line shows each value from the day it is true to the next, in the colour of who wrote it; countries,
  sectors and coupon schedules get a rail with a mark per version. The page's period is shaded. Click a value to find its
  row in the table, or a row to find its value.
- For a **number** (a percentage, an amount, a duration…), a chart from the item's first day: a mark starts each new
  value: a circle for a source, a diamond for one written by hand, a hollow diamond for one from before the profile.
- For the **countries** and the **sectors**, a chart of one change, the newest at first; click another row of the table to
  see that one. **Bars** shows only the entries whose weight moved, the largest move first: the weight before in grey,
  the weight after in the entry's colour, and the difference in percentage points. Ten at first, then **Show N more**.
  **Area** shows the whole history, stacked, as on the Dashboard. An entry has the same colour in both charts. The
  window remembers your choice in this browser.
  A share with a single country or sector has no chart.
- Below, the same table as **Latest changes**, with every change of this one item, in the order of **True
  from**: a correction of the past stands on its day. Each row has the same **Forget**, and [**Correct**](#data-history).
- A text has no chart.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" loading="lazy" data-category="assets" data-name="detail-profile-history" alt="The history of the annual cost: a line with a band per value in the colour of who wrote it, a stepped chart with a circle for each value from a source and a diamond for the one written by hand, their legend, and every change below" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" loading="lazy" data-category="assets" data-name="detail-profile-history-map" alt="The history of the countries: the line of its versions with their legend, the bars of the newest change, each country's weight before in grey and after in its colour, with the difference in points, and every change below" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### ✏️ Correct a row

The menu of a row, in the history window, has **Correct**: change the value, the day it is **True from**, or both, or
turn on **Leave empty**. Then **Save**.

- A row you or another person wrote is changed in place, in your name.
- A row from a source stays as it is: your correction is a new row by hand, and it wins on that day.
- A **Coupon schedule** row only moves its day. To write another schedule, use **Edit data**.

For example, the annual cost of 0.20 % is saved as true from 10 March, but the new fee applied from 1 February:
choose **Correct** on that row, set **True from** to 1 February and click **Save**.

To write a new value, close the window and use **Edit data**.

---

## 🔗 Related

- 🗂️ **[Classification](../classification.md)** — The sector and geographic distribution in detail
- ➕ **[Create & Edit](../../create-edit/index.md)** — The asset form, where the enrichers are chosen
- 🔌 **[Providers](../../providers/index.md)** — justETF, Yahoo Finance, Borsa Italiana, CoinGecko and the other sources
- 🕐 **[Market Data Scheduler](../../../../admin/settings/scheduler.md#market-data-scheduler)** — For administrators: the day and time of the weekly read
