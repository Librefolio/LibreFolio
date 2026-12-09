# 👤 Profile

The **Profile** tab of the asset page, between **Overview** and **Risk & Scenarios**, tells you *what the asset is*:
where it invests, what it costs, what it pays, who issues it. This page explains where that data comes from — the
asset's **enrichers** — when it is read, and how to correct it or look back at its history.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="detail-classification" alt="The Profile tab of an asset: its sector and geographic distribution" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🧾 What the profile holds {: #what-the-profile-holds }

The profile is the asset's descriptive data, as opposed to its prices:

- **Classification** — the **Sector distribution** and the **Geographic distribution** (see
  [Classification](classification.md)).
- **Description** — a short text about the asset.
- **Key figures** — the **Annual cost (TER)**, the **Foreign withholding tax**, the **Fund size**, the **Market
  capitalisation**, the **Gross yield**, the **Modified duration**, the **Annual coupon** and the **Maturity**.
- **Details**, by group:
    - **The fund** — management company, tracked index, replication, income treatment (accumulating or
      distributing), domicile, fund currency, inception date, management fee;
    - **The company** — sector, industry, issuer's country, website, and the revenue and net income of the last fiscal
      year, with that year beside them (for example *78,057,000,000 € (fiscal year 2025)*);
    - **The coin** — inception date (the day of the first block), website, categories; on a cryptocurrency only
      (the note below);
    - **Identity** — legal form and issuer type, beside the asset's ISIN, ticker and other identifiers (the free ones, with no kind, are one row of chips);
    - **The bond** — coupon per period, coupon frequency and type, day count, net yield, accrued interest, issuer,
      minimum lot, interest start date, loyalty bonus, coupon schedule, payout terms.

!!! info "🪙 The coin"

    A cryptocurrency shows **The coin** and **Identity**; **The fund**, **The company** and **The bond** are not for it, and
    appear there only if they hold a saved value. On any other asset it is the other way round: **The coin** is not shown,
    unless a value of it is already saved on that asset, and that value stays visible.

Each item has its own **icon**, the same wherever the item is named: the cards, the details, the **Profile data**
window, the latest changes and the history.

Each item has a **history**. A value holds from a given day until another one replaces it, and LibreFolio remembers who
gave it: a source, or a person who wrote it by hand. A new value is saved only when it differs from the current one,
so the history shows real changes, not every read.

The profile also feeds other parts of LibreFolio: the Dashboard's allocation charts, the
**Risk & Scenarios** tab ([Asset Detail Page](index.md)) (a bond's modified duration, for example) and the AI Export.

---

## 🔌 Enrichers: where the data comes from {: #enrichers }

An **enricher** is a source that reads an asset's profile from a website or a public register. LibreFolio ships five:

| Enricher | Typically reads |
|---|---|
| [justETF](../providers/justetf.md) | ETFs and ETCs: description, annual cost, fund size, countries, sectors, the fund's structure (index, management company, replication, income treatment, domicile, currency) |
| [Yahoo Finance](../providers/yahoo-finance.md) | Shares: description, sector, industry, country, market capitalisation. Funds: description, annual cost, management company, inception date, sectors |
| [Borsa Italiana](../providers/borsa-italiana.md) | Bonds: coupons, maturity, yields, modified duration, issuer, description, countries, sectors. Shares: sector, market capitalisation, and from the company's profile page its description, country, website, and the revenue and net income of the last fiscal year. Funds: currency, inception date, management fee |
| ESMA (FIRDS) | Any instrument traded on a European market, from the official register of the European Securities and Markets Authority: the issuer's LEI and the legal form; for a bond its maturity, the type of coupon, a fixed coupon and whether a State guarantees it; for a fund whether it accumulates or distributes. It comes after the other sources, filling what they leave empty |
| [CoinGecko](../providers/coingecko.md#profile) | Cryptocurrencies only: description, website, inception date (the day of the first block), market capitalisation, categories. It needs the instance's CoinGecko API key |

An asset can have several enrichers, **in order**: the order is their priority. For each item, the first enricher in
the list that gives a value wins it; if that source does not answer, the item goes to the next one.

```mermaid
flowchart LR
    E["Enrichers<br/>(in order)"] --> R["Weekly read<br/>or Realign"]
    R --> P["Profile<br/>(with its history)"]
    H["Edit data<br/>(by hand)"] --> P
    P --> T["Profile tab"]
```

!!! tip "✍️ A value you correct by hand"

    What you write by hand stays until a source reads that item again: at that read the source's value comes back,
    unless it is the same as yours, and the [latest changes](#latest-changes) say so. If a source keeps giving a value you do not want,
    remove that enricher from the asset, or move another one before it.

### 🧩 Choose the enrichers {: #choose-enrichers }

In the asset form ([Create & Edit](../create-edit/index.md)), the **Enrichers** button sits beside **Ask Provider**, with the
number of enrichers chosen. It opens the **Asset enrichers** window:

- **Enrichers chosen** — the list, in its order. Drag a row to move it (arrows on a phone); **#1** is the first to be
  asked. Each row shows the identifier the enricher reads, what it fills (costs, countries, sectors, coupons…) and, for
  an asset that already exists, its last read and how it went (*read on …*, *…: not found*, *…: no answer*).
- Open a row (✏️, **Change the binding**) to **Search on** that source, set the **Identifier type** and the
  **Identifier** by hand, and **Test the binding**: the test says what it found and what it would fill. An enricher
  that reads one identifier type only shows it as fixed (*ISIN · the only one ESMA (FIRDS) reads*): no choice to make.
- **Show the other enrichers** lists the ones not in the list, with the reason (*removed by you*, *does not cover this
  asset type*…); **+** adds one back.
- **Use these enrichers** hands the list back to the asset form. Nothing is saved until you save the asset.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" loading="lazy" data-category="assets" data-name="enrichers-window" alt="The Asset enrichers window of an asset with no enrichers: justETF and ESMA recognized and chosen, Yahoo Finance found only by its ticker and left out, and Search online open with three Yahoo Finance listings, each ready to add with +" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

#### 🔎 Recognized on opening {: #enrichers-recognize }

For an asset that exists, opening the window starts the recognition by itself. A full ISIN is not needed: any
identifier an enricher reads is enough, and so is the asset's price source (the box on top shows it, for example
*Prices · Yahoo Finance · SWDA.MI*). A line on top says where it stands (*Looking for the enrichers that know this
asset… 2 of 4 answered*, then *2 enrichers know the asset: …*). Opening the window again does not ask again.

- **An asset with no enrichers**: the ones found enter **Enrichers chosen** already bound, in the default order, until
  you change the list. Nothing is saved until **Use these enrichers** and then the asset's **Save**.
- **An asset that already has enrichers** keeps its list: the others found wait in **Not in the list**, with their name
  and **+**.
- **A ticker alone** never enters by itself, as it may be another listing: the enricher waits in **Not in the list**
  (*found only with the ticker …: check it is this one*). The symbol of the asset's price source does enter.
- **+** fills the binding from what the asset already has (ESMA takes the asset's ISIN). The row opens only if the
  identifier is still missing, or if nothing was found with it (*Nothing found with …: correct it or search*).

#### 🌐 Search online {: #enrichers-search-online }

**Search online**, at the top of the window, looks for the asset on the sources themselves.

- **Suggestions** — the asset's name, ISIN and ticker: one touch searches. Or type a name, an ISIN or a ticker in the
  field: it searches after a short pause, from 2 characters.
- **Enrichers** pills — the enrichers not in your list that cover the asset's type, each with an on/off switch. One
  without a search of its own (ESMA) says *ISIN only* and answers only when you type or pick an ISIN.
- A line names the enrichers already in your list, which are not searched (*A wrong one? Remove it with 🗑 and it can
  be searched again*).
- Each result is ready to add with **+**: it goes at the end of **Enrichers chosen** and the search stays open. That
  source's rows and pill go away: one enricher per source.
- A result with an ISIN different from the asset's, or from one already chosen, says so and asks you to confirm
  (**Add anyway**).
- Adding a result that carries an ISIN also asks ESMA once, with that ISIN (*with the ISIN of …*). That ISIN is
  proposed for the asset's empty ISIN column as a suggested row: it never overwrites one, and a ticker is never
  proposed.

**At creation**, as soon as the form holds a complete **ISIN**, LibreFolio **recognizes** by itself which enrichers
know the asset: a line under the form's header says what it found (for example *2 enrichers found: justETF, Borsa Italiana.
They will be saved with the asset.*) with **Check or change**. It then asks them for their data and fills the empty profile items of the form
(*Their data are being read now.*). Without a complete ISIN (a symbol picked from a price search, for example), opening
the **Enrichers** window asks once, as for an asset that exists.

!!! info "🔒 Turned off or not configured"

    The administrator can turn an enricher off for the whole instance
    (**The Active Providers** in [Configuration: Accounts and Asset Search](../../../admin/configuration_accounts.md)), and some enrichers need their
    settings before they can read. Such an enricher stays in the asset's list, drawn off and marked *not active on this
    instance* or *to configure*: the asset keeps its binding and its profile, but it is not read from that source.
    **Configure**, when you can change its settings, opens them over the window.

### 🕐 When the profile is read {: #when-read }

- **Once a week**, on its own: by default on **Saturday at 03:00**, for every active asset with at least one enricher.
  The administrator sets the day and the time
  ([Market Data Scheduler](../../../admin/settings.md#market-data-scheduler)).
- **Right after a save** that creates an asset with enrichers, or changes an asset's enrichers, from the asset's page or
  from the Assets page. **Realign** on the **Profile** tab is busy meanwhile, and a notice says *Profile read from the
  enrichers* when the read ends (or which sources did not answer).
- **When you ask**, with [Realign](#refresh) in the toolbar of the **Profile** tab.
- **With the prices, on the Assets page**: **Sync All**, the **Sync** of the selected rows, and the **Sync** of a card
  or a row read the enrichers of the assets that have some, [together with their prices](#refresh-all).

On the asset's page, the **Sync** of the **Overview** reads the prices only.

---

## 🗂️ The Profile tab {: #profile-tab }

From top to bottom:

1. **[Classification](classification.md)** — the sector and geographic distribution.
2. **Description**.
3. **Data** — one card per key figure. Annual cost, fund size, market capitalisation, gross yield, modified duration
   and annual coupon also draw a small chart of their values over the period.
4. **Details** — the groups listed [above](#what-the-profile-holds).
5. **Latest changes** — a panel, closed at first ([below](#latest-changes)).
6. **Asset enrichers** — the asset's enrichers in their order, each with a link to its page on the source, to check a value
   against the source by eye. Not shown when the asset has no enricher.

Good to know:

- The values **follow the period** chosen at the top of the page: the tab shows the value each item had at the end of
  it, and the cards' charts cover it. An item with no value in the period says *not available*.
- Fund size, market capitalisation, yields, duration and accrued interest change at every read. When a source has not
  confirmed one of them for more than 30 days, it shows *Confirmed on …, not up to date* under the value.
- A **dot** on the **Profile** tab means the asset has no enricher: nothing keeps its profile up to date.

### 🔄 Realign {: #refresh }

On the **Profile** tab, the toolbar shows **Realign** where the other tabs show **Sync**: it runs the asset's enrichers
when you ask and saves what changed. Its tooltip says when they last read (*last read: …*, or *never read yet*). On a phone
it shows as an icon only, a circular arrow with a dot, so you do not mistake it for **Sync**. **Reload**, beside it,
reads again what LibreFolio has stored, the profile included.

**Realign** opens a small window with the **Enrichers** section, the same as in the
[**Sync All** window](#refresh-all), for this asset alone. It lists the asset's enrichers, marking one that is *not
active on this instance* or still *to configure*, and has the **Timeout** field of the sync windows: how long your
browser waits for the answer. Nothing is read until you press **Start**; **Cancel** closes the window and reads nothing.
While it reads, the section says so, and **Realign** in the toolbar spins. You can close the window: the read goes on,
and the tab shows the new values when it ends. If the answer takes longer than the wait, the window says that the server
goes on reading by itself.

At the end the asset has its line, and a notice tells you how it went:

| Line | What it means |
|---|---|
| *3 data items updated* | The sources gave new values; the tab shows them. |
| *nothing changed* | Every source answered, with the values you already had. |
| *read* | A source was read moments ago by another read (a save, or another **Realign**), and LibreFolio used that read: the profile is up to date, but no count, because that read may have saved the new values first. |
| *no answer from …* | Some sources failed; the others were saved. The weekly read will try again. |
| *no active enricher* | Every enricher of the asset is turned off or not configured on this instance. |
| *not read* | Nothing could be read: try again later. |

Without enrichers, **Realign** is greyed out and crossed out: its tooltip says to choose one with **Configure**.

#### 🔁 All the profiles together {: #refresh-all }

On the [Assets page](../index.md), a sync reads the prices and the enrichers together:

- the **Sync All** window, and the window of the **Sync** of the selected rows, have an **Enrichers** section under the
  prices. The window's one **Start** syncs the prices and reads the enrichers of every asset that has some, also of an
  asset without a price provider (then **Start** is on for the enrichers alone). With no asset that has enrichers, the
  section is not shown;
- the **Sync** of a card or a row syncs that asset's prices and, when it has enrichers, reads them too, with a notice
  of its own. The card spins until both have ended.

The enrichers are still chosen asset by asset. In the **Enrichers** section:

- Each source is read slowly, so it can take a few minutes. There is no percentage to show: while it reads, the section
  says so. You can close the window: the read goes on, and a notice tells you when it ends.
- At the end each asset has its line: how many data items were updated, *nothing changed*, or which source gave no
  answer. An asset whose sources were read moments ago by another read (a save, or another **Realign**) says *read*:
  that read may have saved the new values first, so there is no count. Then the final notice counts no data either.

### 🧭 No enricher configured {: #no-enricher }

An asset without enrichers shows, at the top of the tab, the box **No enricher configured**: the data on the tab was
written by hand or arrived when the asset was created, and nothing keeps it up to date. Its **Configure** button opens
the asset form with the **Asset enrichers** window already on top ([Choose the enrichers](#choose-enrichers)).

### 🔗 Check a value on its source {: #enricher-sources }

At the bottom of the tab, the **Asset enrichers** box lists the asset's enrichers in their order, **#1**, **#2**…, each
with its icon and name. The order is their [priority](#enrichers): for each item, the first enricher that has it wins.

Beside each enricher:

- **Open** opens that source's own page for this asset, in a new tab, so you can check a value of the profile against
  the source by eye. For example, Borsa Italiana for IT0005634800 opens
  `https://www.borsaitaliana.it/borsa/search/scheda.html?code=IT0005634800&lang=it`.
- **No page for this asset** means there is no page to open. ESMA (FIRDS), a public register, has none for a single
  instrument. An enricher no longer installed, or turned off by the administrator (**The Active Providers** in
  [Configuration: Accounts and Asset Search](../../../admin/configuration_accounts.md)), keeps its place in the list
  but has no link, and shows its code instead of its name.

An asset with no enrichers has no such box: see [No enricher configured](#no-enricher).

### ✏️ Edit data {: #edit-data }

**Edit data** opens the **Profile data** window, to write the profile by hand:

- **Find a data item and add it**, then write its value, or choose **Leave empty** to empty it on purpose. **Add row**
  adds a row to choose its item in, with a search: its box is outlined in red until you choose one.
- **Tick several rows** to act on them together: **Ask**, **Leave empty** or **Remove from the list**. The line under
  the title counts the rows, and how many are new, from the source, from the file or left empty; each kind has its own
  row colour.
- The sectors and the countries each have their own editor, in a panel that stays closed until one of them changes:
  click its title to open it. See **Set the description, sectors and countries** in [Create & Edit](../create-edit/index.md).
- The coin's items (such as its categories) are offered only on a crypto asset; one that already has a value stays.
- **Ask** (on a row) and **Ask all** ask the asset's enrichers without saving: an empty item is filled *from the
  source*, a different one goes to **Compare with the sources**, where you choose which value to take. A value taken
  from a source is saved in that source's name, not yours.
- **Save all** saves everything at once.

The same window opens from the **Profile data** row of the asset form, right under the description; there **Keep the changes** hands them to the
form, which saves them with the asset.

### 📜 Latest changes {: #latest-changes }

The **Latest changes** panel, at the bottom of the tab, is closed at first: click its title to open it. It lists the
asset's latest changes, newest first, twenty per page (the pages are in the bar at the bottom of the table):

- **When** — the day of the change;
- **Data** — the item;
- **Before** and **After** — the two values, side by side; a dash when there is none. For the countries and the sectors,
  only the ones whose weight moved, the three largest moves, then how many more, and **Show the chart** opens under the
  row the same chart as in the [history](#data-history). A short note under **After** says
  what the two values do not: *First value read*, *Written by hand*, *Corrected by hand*, *Left empty on purpose*, *Back to
  the value of …*, *Data of … (before, of …)*;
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

### 🕘 History of the data {: #data-history }

The 🕘 clock opens the **History of** window for one item. You find it on a key-figure card, beside the titles of the
sector distribution, the geographic distribution and the description; a click on a detail row with a value opens it
too.

- For a **number** (a percentage, an amount, a duration…), a chart from the item's first day: a dot marks each new
  value, coloured by who gave it — a source, or a value written by hand.
- For the **countries** and the **sectors**, a chart of one change, the newest at first; click another row of the table to
  see that one. **Bars** shows only the entries whose weight moved, the largest move first: the weight before in grey,
  the weight after in the entry's colour, and the difference in percentage points. Ten at first, then **Show N more**.
  **Area** shows the whole history, stacked, as on the Dashboard. An entry has the same colour in both charts. The
  window remembers your choice in this browser.
  A share with a single country or sector has no chart.
- Below, the same table as **Latest changes**, with every change of this one item, and the same **Forget**.
- A text has the table only.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" loading="lazy" data-category="assets" data-name="detail-profile-history" alt="The history of the annual cost: a stepped chart with a dot for each new value, the one written by hand in its own colour, and every change below" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" loading="lazy" data-category="assets" data-name="detail-profile-history-map" alt="The history of the countries: the bars of the newest change, each country's weight before in grey and after in its colour, with the difference in points, and every change below" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

To write a new value, close the window and use **Edit data**.

---

## 🔗 Related

- 🗂️ **[Classification](classification.md)** — The sector and geographic distribution in detail
- ➕ **[Create & Edit](../create-edit/index.md)** — The asset form, where the enrichers are chosen
- 🔌 **[Providers](../providers/index.md)** — justETF, Yahoo Finance, Borsa Italiana, CoinGecko and the other sources
- 🕐 **[Market Data Scheduler](../../../admin/settings.md#market-data-scheduler)** — For administrators: the day and time of the weekly read
