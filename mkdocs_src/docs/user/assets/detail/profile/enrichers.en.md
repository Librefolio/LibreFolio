# 🔌 Enrichers: where the data comes from {: #enrichers }

An **enricher** is a source that reads an asset's profile from a website or a public register. LibreFolio ships five:

| Enricher | Typically reads |
|---|---|
| [justETF](../../providers/justetf.md) | ETFs and ETCs: description, annual cost, fund size, countries, sectors, the fund's structure (index, management company, replication, income treatment, domicile, currency) |
| [Yahoo Finance](../../providers/yahoo-finance.md) | Shares: description, sector, industry, country, market capitalisation. Funds: description, annual cost, management company, inception date, sectors |
| [Borsa Italiana](../../providers/borsa-italiana.md) | Bonds: coupons, interest start date, maturity, yields, modified duration, issuer, description, countries, sectors. For a step-up BTP (BTP Valore, BTP Più) also the schedule of its rates, and the loyalty bonus of a BTP that has one, both read from the payout text: when that text is not clear, they stay empty for you to write. Shares: sector, market capitalisation, and from the company's profile page its description, country, website, and the revenue and net income of the last fiscal year. Funds: currency, inception date, management fee |
| ESMA (FIRDS) | Any instrument traded on a European market, from the official register of the European Securities and Markets Authority: the issuer's LEI and the legal form; for a bond its maturity, the type of coupon, a fixed coupon and whether a State guarantees it; for a fund whether it accumulates or distributes. It comes after the other sources, filling what they leave empty |
| [CoinGecko](../../providers/coingecko.md#profile) | Cryptocurrencies only: description, website, inception date (the day of the first block), market capitalisation, categories. It needs the instance's CoinGecko API key |

The data belongs to its sources and stays under their terms of use: LibreFolio reads it for the personal use of the people on your instance.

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
    unless it is the same as yours, and the [latest changes](changes.md#latest-changes) say so. If a source keeps giving a value you do not want,
    remove that enricher from the asset, or move another one before it.

## 🧩 Choose the enrichers {: #choose-enrichers }

In the asset form ([Create & Edit](../../create-edit/index.md)), the **Enrichers** button sits beside **Ask Provider**, with the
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

### 🔎 Recognized on opening {: #enrichers-recognize }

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

### 🌐 Search online {: #enrichers-search-online }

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
    (**The Active Providers** in [Configuration: Accounts and Asset Search](../../../../admin/configuration_accounts/index.md)), and some enrichers need their
    settings before they can read. Such an enricher stays in the asset's list, drawn off and marked *not active on this
    instance* or *to configure*: the asset keeps its binding and its profile, but it is not read from that source.
    **Configure**, when you can change its settings, opens them over the window.

## 🕐 When the profile is read {: #when-read }

- **Once a week**, on its own: by default on **Saturday at 03:00**, for every active asset with at least one enricher.
  The administrator sets the day and the time
  ([Market Data Scheduler](../../../../admin/settings/scheduler.md#market-data-scheduler)).
- **Right after a save** that creates an asset with enrichers, or changes an asset's enrichers, from the asset's page or
  from the Assets page. **Realign** on the **Profile** tab is busy meanwhile, and a notice says *Profile read from the
  enrichers* when the read ends (or which sources did not answer).
- **When you ask**, with [Realign](realign.md) in the toolbar of the **Profile** tab.
- **With the prices, on the Assets page**: **Sync All**, the **Sync** of the selected rows, and the **Sync** of a card
  or a row read the enrichers of the assets that have some, [together with their prices](realign.md#refresh-all).

On the asset's page, the **Sync** of the **Overview** reads the prices only.

---

## 🔗 Related

- 🗂️ **[Classification](../classification.md)** — The sector and geographic distribution in detail
- ➕ **[Create & Edit](../../create-edit/index.md)** — The asset form, where the enrichers are chosen
- 🔌 **[Providers](../../providers/index.md)** — justETF, Yahoo Finance, Borsa Italiana, CoinGecko and the other sources
- 🕐 **[Market Data Scheduler](../../../../admin/settings/scheduler.md#market-data-scheduler)** — For administrators: the day and time of the weekly read
