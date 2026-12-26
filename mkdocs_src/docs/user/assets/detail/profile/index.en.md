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
  [Classification](../classification.md)).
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
**Risk & Scenarios** tab ([Asset Detail Page](../index.md)) (a bond's modified duration, for example) and the AI Export.

---

## 🗂️ The Profile tab {: #profile-tab }

From top to bottom:

1. **[Classification](../classification.md)** — the sector and geographic distribution.
2. **Description**.
3. **Data** — one card per key figure. Annual cost, fund size, market capitalisation, gross yield, modified duration
   and annual coupon also draw a small chart of their values over the period.
4. **Details** — the groups listed [above](#what-the-profile-holds).
5. **[Coupons](#coupons)**, on a bond only: when it pays, and how much.
6. **Latest changes** — a panel, closed at first ([below](changes.md#latest-changes)).
7. **Asset enrichers** — the asset's enrichers in their order, each with a link to its page on the source, to check a value
   against the source by eye. Not shown when the asset has no enricher.

Good to know:

- The values **follow the period** chosen at the top of the page: the tab shows the value each item had at the end of
  it, and the cards' charts cover it. An item with no value in the period says *not available*.
- Fund size, market capitalisation, yields, duration and accrued interest change at every read. When a source has not
  confirmed one of them for more than 30 days, it shows *Confirmed on …, not up to date* under the value.
- A **dot** on the **Profile** tab means the asset has no enricher: nothing keeps its profile up to date.

## 🎟️ The coupons of a bond {: #coupons }

On an asset of type **Bond**, the **Coupons** card says when the bond pays and how much per 100 of nominal, from the
start of the page's period to maturity.

<div class="lf-screenshot-carousel" data-carousel="carousel-profile-coupons" data-carousel-interval="6000" data-show-titles="true" style="margin: 1.5rem 0 2.5rem 0;">
    <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="assets" data-name="detail-profile-coupons" data-title="Fixed coupon" alt="The Coupons card of a fixed-rate bond: the next coupon with its day and its amount per 100, the interest start, maturity, frequency, type and day count, the chart with the Rate and Coupons lanes, and the table of the payment days, each at 2.00 per 100">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="assets" data-name="detail-profile-coupons-floating" data-title="Floating coupon" alt="The Coupons card of a floating-rate bond: the next coupon at 1.90 per 100, the later ones to be fixed, and the loyalty bonus of 0.80 on the last payment day">
</div>

Click a coupon in the chart to find its row in the table, or a row to find its coupon in the chart.

!!! example "What 2.00 per 100 means"

    Whoever holds 1,000 of nominal receives 20.00 at each payment, before taxes.

Good to know:

- A coupon marked *paid* is one whose payment day has passed. Whether the money reached **you** is on the Dashboard, in
  the [Coupon calendar](../../../dashboard/coupon-calendar.md) of the bonds you hold.
- *To be fixed* means the date is known and the amount is not yet, as for the later coupons of a floating bond.
- The card reads **today's** profile, whatever the period. The period only decides from which day the table starts, and
  from which day *next* and the days are counted.

### 🧩 The data the calendar needs {: #coupons-missing }

When something is missing, the card names it, with an **Edit data** button beside it to [write it by
hand](changes.md#edit-data). For a listed bond, an [enricher](enrichers.md) may fill it for you.

| Data | What it gives |
|------|---------------|
| **Maturity** and **Coupon frequency** | The payment days. Without them there is no calendar. A **Zero coupon** bond needs the maturity alone. |
| **Interest start date** | The coupons already paid. Without it, they are listed from the first stored price; with no older price, from today, or from the end of the period if that comes first. A line under the calendar says so. |
| **Coupon type** | How the amounts are read. Without it, the days are there, and an amount only for a period with its own **Coupon per period**. |
| **Annual coupon** or **Coupon per period** | The amount of a **Fixed** coupon. |
| **Coupon schedule** | The amounts of a **Step-up** coupon, one rate per stretch. |
| **Coupon per period**, updated at each period | The amount of a **Floating**, **Inflation-linked** or **Structured** coupon. A period with no value stays *to be fixed*. |
| **Loyalty bonus** | A second amount on the last payment day, only for those who hold the bond from its issue to its maturity. |

A **Zero coupon** bond, or one that pays **At maturity**, has no coupons to list: the chart shows its maturity only.

---

## 🔌 Where the data comes from {: #where-from }

Each asset reads its profile from its own **enrichers**, sources such as justETF, Yahoo Finance or Borsa Italiana, in
an order you choose. They read once a week, and whenever you ask.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="enrichers-window" alt="The Asset enrichers window of an asset with no enrichers: justETF and ESMA recognized and chosen, Yahoo Finance found only by its ticker and left out, and Search online open with three Yahoo Finance listings, each ready to add with +" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

- 🔌 **[Enrichers](enrichers.md){: #enrichers }** — which sources exist, how to [choose them](enrichers.md#choose-enrichers){: #choose-enrichers } and
  [when the profile is read](enrichers.md#when-read){: #when-read }
- 🔄 **[Realign](realign.md){: #refresh }** — read again one asset, or [all of them](realign.md#refresh-all){: #refresh-all }; what to do when an
  asset has [no enricher](realign.md#no-enricher){: #no-enricher }
- ✏️ **[Correct the data and look back](changes.md)** — [write a value by hand](changes.md#edit-data){: #edit-data }, the
  [latest changes](changes.md#latest-changes){: #latest-changes } and the [history](changes.md#data-history){: #data-history } of each item

---

## 🔗 Related

- 🗂️ **[Classification](../classification.md)** — The sector and geographic distribution in detail
- ➕ **[Create & Edit](../../create-edit/index.md)** — The asset form, where the enrichers are chosen
- 🔌 **[Providers](../../providers/index.md)** — justETF, Yahoo Finance, Borsa Italiana, CoinGecko and the other sources
- 🕐 **[Market Data Scheduler](../../../../admin/settings/scheduler.md#market-data-scheduler)** — For administrators: the day and time of the weekly read
