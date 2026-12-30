# 🗓️ Coupon Calendar

When do your bonds pay, how much, and did the money arrive? The **Coupon calendar** card, at the bottom of the
Dashboard's **Overview** tab, puts the coupons of all your bonds in one place.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="coupons-months" alt="The Coupon calendar card in the By month view: Collected in the period, Expected in the next 12 months and Next coupon at the top, then a bar per month, full for the coupons collected, tinted for those expected, hatched for one still to be fixed, amber for one not recorded, and the table of the payment days" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

The card appears when you held at least one asset of type **Bond** between the start of the time range and today. A
broker's page shows the same card for that broker alone, with [whole amounts](../brokers/index.md#broker-page-is-dashboard)
instead of your share.

---

## ▶️ Read your coupons {: #read-your-coupons }

1. On the **Overview** tab, scroll down to **Coupon calendar**.
2. Choose **By month** or **By bond**. The card remembers your choice.
3. Click a month, or a coupon on a bond's line: its rows are highlighted in the table below. A second click clears the
   choice.
4. Click a row of the table to open the bond's [profile](../assets/detail/profile/index.md#coupons).

---

## 🔢 The figures at the top {: #figures }

| Figure | What it tells you |
|--------|-------------------|
| **Collected in the period** | The coupons you collected, before taxes, among those due in the time range. Under it, how many of the period are *not recorded*. |
| **Expected in the next 12 months, gross** | What your bonds should pay in the 12 months after the end of the time range, before taxes. Coupons still to be fixed are counted beside it, not in the amount. |
| **Next coupon** | The first payment day from the end of the time range on, the days to it, and its bond. |

A coupon belongs to its **payment day**, not to the day the broker credits it: one due on 30 June and credited on
2 July counts in June.

??? info "A time range that ends in the past"

    The next coupon, the days and the 12 months are counted from the end of the range, and a line on the card says so.
    The states are always those of today. The 12 months may then hold coupons you already have: they stay in the
    expected amount, and *already collected* shows how much of it arrived.

---

## 📊 By month {: #by-month }

One bar per month, up to the last maturity: how much comes in, and when. Its parts show where
the money stands: full is collected, tinted is expected, hatched with **?** is still to be fixed, amber with **!** was
due and has no income recorded.

## 📏 By bond {: #by-bond }

One line per bond, from its first interest day to its maturity: which bond pays, and since when it is yours.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="coupons-bonds" alt="The Coupon calendar card in the By bond view: a line per bond with a track while you hold it, a capsule per coupon (collected, expected, not recorded, to be fixed), a dot for a coupon not yours, a flag at maturity and the today mark, then the table of the payment days" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

A track marks the time you hold the bond. A coupon paid outside it was not yours: it shows as a dot you can read, and
it has no row in the table.

On a line whose coupons are too close together, the capsules narrow and lose their sign. Zoom in to see it again.

---

## 📋 The payment days {: #payment-days }

The table lists every coupon of your bonds from the start of the time range to maturity, and opens on the next one.
**Your nominal** is what you held at the start of the payment day; for a future coupon, what you hold today. The
expected amount follows from it.

The rows of the time range have a tinted background, the same the range has in the **By bond** chart.

!!! example "From 100 to your nominal"

    You hold 5,000 of nominal of a bond that pays 2.00 per 100, twice a year. Each row reads **Expected, gross 100.00
    EUR**. When the coupon arrives with 26.00 EUR of tax linked to it, **Collected** reads 100.00 EUR, and *net 74.00
    EUR* under it.

A tax in another currency is turned into the coupon's at the exchange rate of the day the coupon arrived: 100.00 USD with
12.50 EUR of tax, at 1.10, is *net 86.25 USD*. Without that rate the row shows the gross and no net.

The amounts of a row are in the bond's currency. The figures at the top and the bars are in the Dashboard's currency.
The redemption of the capital is not a coupon: it is in no row and in no total.

### 🎁 The loyalty bonus {: #loyalty-bonus }

The **loyalty bonus** of a bond, paid at maturity, is in the row of the last coupon. It goes only to those who hold the
bond from its issue to its maturity.

Your expected amount counts it on the nominal you have held without a break since the interest start date: the lowest
you held at the end of any day. When that is not your nominal of the day, the row says which one it is.

!!! example "The bonus on what you held from the start"

    You buy 10,000 of nominal on the bond's interest start date, and 5,000 more a year later. With a loyalty bonus of
    0.80 per 100, the calendar counts it on 10,000: 80.00 EUR.

    The coupons paid after the second purchase count on 15,000.

??? info "A bond you inherited, or moved between brokers"

    The calendar may show less bonus than you are due, because it sees a break: an inheritance, or a move between
    brokers with the two movements on different days.

    On the new broker's page, and when you filter the Dashboard on it, even a move made on one day is a break.

### 🚦 When a coupon is collected or expected {: #states }

| State | When you see it |
|-------|-----------------|
| **collected** | An **Interest** transaction of that bond matches the payment day. |
| **expected** | The payment day is today or later, you hold the bond, and the amount is known. |
| **date only** | The same, but the amount is still to be fixed, as for the next coupons of a floating bond. |
| **not recorded** | The payment day has passed, the bond was yours, and no interest matches it. |

An interest matches the nearest payment day, from 3 days before it to 15 days after it. If it has a **Linked Event**,
it matches the payment day nearest to the event, however late the money came.

**A coupon stays *not recorded*?** Add the **Interest** transaction with the bond as its asset, or import the
broker's report that holds it. If the interest is already there but far from the payment day, open it and set its
[**Linked Event**](../transactions/form.md).

---

## 🧩 When something is missing {: #missing }

The lines under the table name each bond the calendar cannot fully count:

| The card says | What to do |
|---------------|------------|
| *no calendar; missing: …* | The bond's profile lacks its **Maturity** or its **Coupon frequency**. Click **Open the profile** and [add them](../assets/detail/profile/index.md#coupons-missing). |
| *your amounts can't be counted; missing: …* | The dates are there, the amounts are not. Click **Open the profile** and [add the data it names](../assets/detail/profile/index.md#coupons-missing). |
| *loyalty bonus not counted in the expected amounts: the interest start date is missing* | The coupons are counted, the bonus is not. Click **Open the profile** and add the [**Interest start date**](../assets/detail/profile/index.md#coupons-missing). |
| *missing: the quantity as a nominal* | The bond is not priced per 100 (**Units per single price** in the [asset form](../assets/create-edit/index.md)), so its quantity cannot be read as a nominal. If its price is per 100, correct that field. |
| *… found no coupon* | An interest of the period is too far from every payment day. Set its **Linked Event**, as above. |
| *Exchange rates missing for …* | The coupons that need those rates are left out of the totals. [Sync the pair](../fx/sync.md). |

---

## 🔗 Related

- 👤 **[Coupons in a bond's profile](../assets/detail/profile/index.md#coupons)**: the calendar per 100 of nominal, and the data it needs
- 📊 **[Dashboard](index.md)**: the time range, the currency and the broker filter the card follows
- 💸 **[Dividend & Interest](../../financial-theory/instruments/transaction-types/dividend-interest.md)**: the transaction that records a coupon
