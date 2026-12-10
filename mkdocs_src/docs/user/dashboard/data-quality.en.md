# 🌡️ Data Quality Banner {: #data-quality-banner }

Your figures are only as good as the prices and exchange rates behind them. When one is missing or old on the end
date, a banner above the KPI cards names the assets or the currency pairs it affects, and its buttons fix what can be
fixed from here.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="data-quality-banner" alt="Dashboard data-quality banner with per-asset links: two assets with outdated prices, and a pair with missing exchange rates" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 💲 Prices {: #prices }

### 🕰️ Valued at the latest purchase or sale {: #latest-trade }

An asset without a price provider (entered by hand, such as a real-estate crowdfunding project) is valued at the price
of its latest purchase or sale, unless you enter a more recent price yourself. This is intentional: no warning.

An asset that does have a price provider but still has no market price on the end date, more than two weeks after you
first bought it, is valued the same way meanwhile, and the banner lists it: a bond bought at issue, before its first
quote, for example.

### 🧾 Valued at cost {: #valued-at-cost }

An adjustment records what the units cost, never a price, and so does a transfer, with one exception:

- **A transfer into an asset with nothing else yet** — no market price, no purchase or sale, no adjustment, no earlier
  departure. The cost you gave it counts as its price, an estimate, until a real price or trade replaces it. Its value
  moves with each day's exchange rate, and the banner treats it like an asset valued at its latest purchase or sale:
  with a price provider, it is listed from two weeks after the transfer arrived.
- **A quoted asset moved between your brokers** keeps its market price.
- **An asset with no price at all** (no market price, no purchase or sale and no such transfer, such as one received
  through an adjustment) is valued at what it cost you, when that cost is known, with no unrealized gain or loss. For a
  manual asset this is intentional; with a price provider, the banner lists it as *valued at cost* from two weeks after
  you first acquired it, until it gets a price.

### 🔄 Old prices {: #old-prices }

An asset with a price provider whose latest price is **more than a week old** on the end date is listed. Click **Sync
prices**: the warning goes away once the prices are up to date. Manual assets are never flagged this way, since there
is nothing to sync.

---

## 💱 Exchange rates {: #rates }

### 🔄 Old rates {: #old-rates }

When the portfolio is valued on the end date with a rate whose latest stored value is **more than a week old**, one
row lists the pairs, with one **Sync rates** button for all of them. If the provider has no newer rate yet, an alert
says so instead of a plain success, such as *The provider has no newer rates for USD → EUR yet: try again later*; the
row goes away once a newer rate is stored.

### 🕳️ Missing rates {: #missing-rates }

Every transaction up to the end date is converted at the rate of its own date, and what you hold, cash in another
currency included, at each day's rate of the period on screen. When a pair with a provider has **no rate** for some of
those dates, the banner lists it with the span of the missing dates.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="data-quality-sync-rates" alt="The data-quality banner with the Sync rates button over a row naming two pairs and the span of their missing dates" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

An amount is converted with the latest rate on or before its date, however old. So the missing dates come *before*
the pair's first stored rate, often well before the period on screen: every past transaction counts towards totals
such as your Total P&L and your purchase cost.

Click **Sync rates** to fill them:

- LibreFolio downloads that span with **one extra week on each side** (never beyond today), whatever period the
  dashboard shows. The extra week covers weekends and bank holidays: a day at the edge of the span takes the rate of
  the previous working day.
- Once the download is over, the dashboard refreshes and a message reports the result for each pair.
- If the same pairs are still flagged, the provider has no rates for those dates, typically because they come before
  the start of its history. The message says so: enter those rates by hand in the pair's
  [Data Editor](../fx/detail/data-editor.md).

Pairs with manual rates only (no provider) get a warning of their own: its **View FX** button opens the page of the
first pair it lists, where you add the rates yourself.

!!! tip "Fill a pair's whole history at once"

    Open the [FX page](../fx/index.md), choose the **All** range and click [Sync All](../fx/sync.md): LibreFolio downloads everything the providers publish for your pairs, up to today. A pair you add with a provider does this by itself — see [Adding a Currency Pair](../fx/add-pair.md).

---

## 🧾 Data to fix in your transactions {: #fix-transactions }

### ❓ Missing purchase cost {: #missing-cost }

A transfer or an adjustment brought units in without a cost basis. LibreFolio cannot know what those units cost, so it
counts them at zero in your purchase cost and shows that position's average cost and unrealized P&L as unavailable
(`—`). To fix it, find that transfer or adjustment among your [transactions](../transactions/index.md) and give it its
cost basis.

### 🔤 Currency codes that are not ISO codes {: #non-iso-codes }

LibreFolio saves only codes such as `EUR`. An amount in a number or a name such as `978` or `EURO` cannot be
converted, and a row that holds it cannot be saved again after an edit until its code is corrected. The warning names
the value and the code it stands for (`978` is `EUR`), and offers no exchange rate to add, since none would help.

- When the value is your own default currency, the warning tells you to choose it again in **Settings › Preferences**.
- Your administrator can list every such value with `./dev.py db currencies`
  ([Currency Codes That Are Not ISO Codes](../../admin/cli_tools/currency_codes.md#currency-codes)).

??? info "Data from an earlier version"

    Such codes were saved as typed by an earlier version of LibreFolio.

---

## ℹ️ Transfers between brokers at different shares {: #different-shares }

The banner notes them without asking you to fix anything. Each side of the transfer counts at its own broker's
[ownership share](../brokers/sharing.md), so what leaves one broker and what reaches the other differ, and LibreFolio
counts that difference as a gain or loss.

!!! example "A transfer from a shared broker"

    You move 1,000 € from a broker you own at 50 % to one you own at 100 %. In your totals 500 € leave and 1,000 €
    arrive: the 500 € difference counts as a gain.

---

## 🔗 Related

- 📊 **[Dashboard](index.md)** — the page the banner sits on
- 💱 **[FX synchronization](../fx/sync.md)** — downloading exchange rates
- 🤝 **[Broker Sharing](../brokers/sharing.md)** — ownership shares
