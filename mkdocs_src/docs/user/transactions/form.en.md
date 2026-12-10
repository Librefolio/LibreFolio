# 📝 Transaction Form

The transaction form adds or edits one transaction — or one linked pair — in the [bulk workspace](index.md#bulk-workspace). It also shows a transaction read-only when you double-click it in a list. Only the fields that the chosen type needs appear.

<div class="lf-screenshot-carousel" data-carousel="transactions" data-carousel-interval="3000" data-show-titles="true" style="margin: 1rem 0 2rem 0;">
    <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="transactions" data-name="form-modal" data-title='<img src="/LibreFolio/static/icons/transactions/buy.png" style="width:24px; vertical-align:-5px; margin-right:6px;"> BUY' alt="Buy">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="transactions" data-name="form-modal-sell" data-title='<img src="/LibreFolio/static/icons/transactions/sell.png" style="width:24px; vertical-align:-5px; margin-right:6px;"> SELL' alt="Sell">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="transactions" data-name="form-modal-dividend" data-title='<img src="/LibreFolio/static/icons/transactions/dividend.png" style="width:24px; vertical-align:-5px; margin-right:6px;"> DIVIDEND' alt="Dividend">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="transactions" data-name="form-modal-interest" data-title='<img src="/LibreFolio/static/icons/transactions/interest.png" style="width:24px; vertical-align:-5px; margin-right:6px;"> INTEREST' alt="Interest">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="transactions" data-name="form-modal-deposit" data-title='<img src="/LibreFolio/static/icons/transactions/deposit.png" style="width:24px; vertical-align:-5px; margin-right:6px;"> DEPOSIT' alt="Deposit">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="transactions" data-name="form-modal-withdrawal" data-title='<img src="/LibreFolio/static/icons/transactions/withdrawal.png" style="width:24px; vertical-align:-5px; margin-right:6px;"> WITHDRAWAL' alt="Withdrawal">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="transactions" data-name="form-modal-fee" data-title='<img src="/LibreFolio/static/icons/transactions/fee.png" style="width:24px; vertical-align:-5px; margin-right:6px;"> FEE' alt="Fee">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="transactions" data-name="form-modal-tax" data-title='<img src="/LibreFolio/static/icons/transactions/tax.png" style="width:24px; vertical-align:-5px; margin-right:6px;"> TAX' alt="Tax">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="transactions" data-name="form-modal-adjustment" data-title='<img src="/LibreFolio/static/icons/transactions/adjustment.png" style="width:24px; vertical-align:-5px; margin-right:6px;"> ADJUSTMENT' alt="Adjustment">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="transactions" data-name="form-modal-transfer" data-title='<img src="/LibreFolio/static/icons/transactions/transfer.png" style="width:24px; vertical-align:-5px; margin-right:6px;"> TRANSFER' alt="Asset Transfer">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="transactions" data-name="form-modal-fxconversion" data-title='<img src="/LibreFolio/static/icons/transactions/fx-conversion.png" style="width:24px; vertical-align:-5px; margin-right:6px;"> FX CONVERSION' alt="FX Conversion">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="transactions" data-name="form-modal-cash-transfer" data-title='<img src="/LibreFolio/static/icons/transactions/cash-transfer.png" style="width:24px; vertical-align:-5px; margin-right:6px;"> CASH TRANSFER' alt="Cash Transfer">
</div>

---

## ✍️ Fill in the form

1. Pick the **Type**, then the **Broker** if it is not set already.
2. Fill in the **Required** section: the **Date**, the **Asset** and its quantity when the type has one, and the cash amount.
3. Open **Optional** for **Tags**, a **Description** or, on dividends, interest and adjustments, a **Linked Event**.
4. Click **Apply** to place the row in the workspace; **Save All** in the workspace writes it.

A few rules keep entries quick:

- **Amounts are totals** — the amount you save is the total paid or received, never the price per share (*Total amount (not per share)*). On a purchase or a sale you may type the unit price instead: see [Total or unit price](#unit-price).
- **Type positive numbers** — the form adds the minus sign where money or units go out: a purchase's payment, a sale's units, a withdrawal, a fee, a tax. Only an **Adjustment** quantity takes a sign: positive adds units, negative removes them.
- **Checks as you go** — once the required fields are filled, the form checks the entry against your ledger and the other workspace rows, and lists any problem at the top. A value it cannot read, or with the wrong sign, turns red and **Apply** waits: see [Validate now](#validate-now).
- **Missing broker or asset?** — **Create new** in the broker list, or **New asset** in the asset list, creates it without leaving the form.
- **Missing event?** — **+ New event** in the **Linked Event** field creates the asset's event and links it. If the asset already has an event of that type on that date, nothing is saved: the window shows that event, to use it, or to edit it if you entered it by hand, and never overwrites it ([New event from a transaction](../assets/detail/events.md#new-event)).

??? info "📅 Dates the form refuses or questions"

    - A date it cannot read, or one in the future, stays on screen in red; the previous date is not used in its place.
    - Transaction dates go back as far as the year 1 and up to tomorrow, but the form itself stops at today. A date
      after tomorrow is refused with a message such as *Date: Not after 2026-10-18*, when today is 17 October 2026.
    - A date before 1900 is almost always a typo: an amber banner asks, and **Apply** waits until you press **Yes, the
      date is right**. Change the date and it asks again; once confirmed, the date is saved like any other.

<div id="cost-basis"></div>

??? info "💰 Cost basis of incoming units — for Adjustments and Asset Transfers"

    When an **Adjustment** adds units, or on the receiving side of an **Asset Transfer**, the form asks what those units cost:

    - **Auto** — LibreFolio computes it as a [Weighted Average Cost](../../financial-theory/technical-analysis/performance-metrics/weighted-average-cost.md); press **⚡ Validate now** to see it.
    - **Manual** — you type it.

    An **Adjustment** that removes units asks for no cost: it has no value. The units only leave the quantity, and what they cost counts as a realized loss. To record a sale, use a **Sell**.

    In **Auto**, the average is taken at the sending broker of a transfer, or at the adjustment's own broker. If that broker holds none of the asset on the day the units leave it or come in, or only units whose cost is unknown, there is nothing to average: **Auto** is refused and nothing is saved — choose **Manual** and type what those units cost you (0 for a gift). In **Manual**, the field cannot stay empty: LibreFolio flags the row and saves nothing until you fill it in or switch to **Auto**; a negative cost is refused the same way — type 0 or more. Editing a saved transaction is no exception: if you empty its cost in **Manual**, the save is refused, because the transaction needs a cost basis — choose **Auto** or type a value. Type 0 for the new shares of a stock split. For a gift, instead of 0, you can type what the donor paid for those units: that keeps the weighted average cost, and the gain you may be taxed on, closer to the real ones. Units entered at a cost of 0 count as free, not as unknown: a later **Auto** average at their broker counts them at 0. If an exchange rate is missing, the **Sync FX rates** link fetches it.

---

## 🧮 Total or unit price {: #unit-price }

On a **Buy** or a **Sell**, and on any other single type with both a quantity and a cash amount, **Total** and **Unit
price** by the cash field say how to read the number you typed. The form works out the other one under the field;
what is saved is always the **total**.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="transactions" data-name="form-unit-price" alt="The form of a Buy with a quantity of 12 and Unit price on: the cash field holds 83.4, and the line under it reads = 1,000.80 in total" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

!!! example "When the broker's total differs"

    You bought 12 shares at 83.40: **Unit price** reads *= 1,000.80 in total*. Your broker actually charged 1,000.90:
    press **Total** and type *1,000.90*; under it you read *= 83.408333333333 per unit*. The amount saved is
    *1,000.90*.

- Switching the buttons keeps the number you wrote and reads it the other way.
- The asset and the quantity must be filled in; without them nothing is worked out.
- A bond quoted per 100 works the way its quote is read (*= 98.55 per 100 units*): the quantity is divided by the
  asset's *price per N units*.
- A saved transaction opens on **Total**, with the unit price worked out under it; the buttons appear only while you
  can edit.
- Types without a quantity or an amount, transfers and exchanges have no buttons, and neither has the
  [bulk workspace](bulk-workspace.md) grid.

??? info "🔢 How the form computes and rounds"

    The form computes at once, on the exact digits you typed, with no floating-point rounding errors. Amounts keep 6
    decimals and unit prices 12; ties round to the even digit (*half-even*). A value that is too long is flagged in
    red. The unit price is in the currency of the amount.

---

## ⚡ Validate now {: #validate-now }

**⚡ Validate now** is always clickable, even on a form you have only just opened, and works the same for a single
transaction, a transfer pair and a currency exchange. It checks the form in two steps, before anything leaves your
computer:

1. **Required fields** — the date, the broker, the asset and its quantity when the type has one, and the cash amount. For a pair it also checks the other side: the receiving broker and the second date, and for a currency exchange both amounts and both currencies.
2. **What you typed** — a date that cannot be read, a quantity or amount that is not a valid number or has too many digits, a wrong sign (such as a negative quantity on a purchase), or the same currency or the same broker on both sides.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="transactions" data-name="form-validate-now" alt="A new transaction form after Validate now: the unreadable date abc and the quantity 0 in red, and the counter 2 fields need fixing next to the button" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

A **missing** value gets a red outline, a **badly written** one is red on the field, and the focus lands on the first
one from the top. Until the counter clears, nothing is sent to the server, *valid* does not appear and **Apply** stays
disabled; each mark goes as soon as you fix its field. Then the next press asks the server, which shows *valid* or the
issues it finds in your ledger and in the other workspace rows.

---

## 📎 Linked charges {: #linked-charges }

A **Fee** or a **Tax** can be linked to the transaction it was paid for. The form of a Buy, a Sell, a Dividend, an
Interest, a Deposit or a Withdrawal lists its charges in **Linked charges**, with **+ Fee**, **+ Tax** and the
**Total charged** or **Net received** line; the form of a Fee or a Tax shows **Linked to**. How to use both:
[Linked charges in the form](linked-charges/form.md).

---

## 🏷️ Transaction types

The [Financial Theory guide](../../financial-theory/instruments/transaction-types/index.md) explains each type in depth.

### 🧾 Single transactions

| Type | What it records | Theory |
|------|-----------------|--------|
| ![](../../static/icons/transactions/buy.png){: width="24" style="vertical-align: middle;" } **Buy** | Units of an asset bought, and the total paid | [📖 Read](../../financial-theory/instruments/transaction-types/buy-sell.md) |
| ![](../../static/icons/transactions/sell.png){: width="24" style="vertical-align: middle;" } **Sell** | Units of an asset sold, and the total received | [📖 Read](../../financial-theory/instruments/transaction-types/buy-sell.md) |
| ![](../../static/icons/transactions/dividend.png){: width="24" style="vertical-align: middle;" } **Dividend** | Cash paid by an asset you hold | [📖 Read](../../financial-theory/instruments/transaction-types/dividend-interest.md) |
| ![](../../static/icons/transactions/interest.png){: width="24" style="vertical-align: middle;" } **Interest** | Interest received, with or without an asset | [📖 Read](../../financial-theory/instruments/transaction-types/dividend-interest.md) |
| ![](../../static/icons/transactions/deposit.png){: width="24" style="vertical-align: middle;" } **Deposit** | Cash you put into the broker | [📖 Read](../../financial-theory/instruments/transaction-types/deposit-withdrawal.md) |
| ![](../../static/icons/transactions/withdrawal.png){: width="24" style="vertical-align: middle;" } **Withdrawal** | Cash you take out of the broker | [📖 Read](../../financial-theory/instruments/transaction-types/deposit-withdrawal.md) |
| ![](../../static/icons/transactions/fee.png){: width="24" style="vertical-align: middle;" } **Fee** | A commission or another cost, optionally tied to an asset | [📖 Read](../../financial-theory/instruments/transaction-types/fee.md) |
| ![](../../static/icons/transactions/tax.png){: width="24" style="vertical-align: middle;" } **Tax** | A tax paid, optionally tied to an asset | [📖 Read](../../financial-theory/instruments/transaction-types/fee.md) |
| ![](../../static/icons/transactions/adjustment.png){: width="24" style="vertical-align: middle;" } **Adjustment** | Units added or removed without cash: a split, a gift, a position opened elsewhere | [📖 Read](../../financial-theory/instruments/transaction-types/adjustment.md) |
| ![](../../static/icons/transactions/reward.png){: width="24" style="vertical-align: middle;" } **Reward** | Units received in kind — staking, an airdrop, a free share — with their value on the day they arrived, which counts as income. The form suggests that value from the asset's price history (the close of that day, per unit); change it if the platform shows another | [📖 Read](../../financial-theory/instruments/transaction-types/reward.md) |

### 🔗 Paired transactions {: #composite-transactions }

A paired operation is recorded as two linked transactions, which the form shows as one, with a **From** and a **To** side. Each side has its own date, and the **Swap sides** arrow turns the direction around. In a currency exchange the two dates usually match: they differ when the broker credits the new currency on another day.

| Type | What it records | Theory |
|------|-----------------|--------|
| ![](../../static/icons/transactions/transfer.png){: width="24" style="vertical-align: middle;" } **Asset Transfer** | Units of one asset moved between two of your brokers | [📖 Read](../../financial-theory/instruments/transaction-types/transfer.md) |
| ![](../../static/icons/transactions/cash-transfer.png){: width="24" style="vertical-align: middle;" } **Cash Transfer** | Cash moved between two of your brokers, in one currency | [📖 Read](../../financial-theory/instruments/transaction-types/cash-transfer.md) |
| ![](../../static/icons/transactions/fx-conversion.png){: width="24" style="vertical-align: middle;" } **Currency Exchange** | One currency converted into another, inside one broker | [📖 Read](../../financial-theory/instruments/transaction-types/fx-conversion.md) |

A transfer needs two different brokers, an exchange two different currencies. Two single rows can also be linked into a pair later, and a pair split back — see [Link or unlink a pair](index.md#link-pairs).

---

## 🔗 Related

- 📋 **[Transactions](index.md)** — the list, the filters and the bulk workspace
- 📎 **[Linked charges](linked-charges/index.md)** — what they are, in the form, in the list and the workspace
- 📥 **[Import from Broker](import/index.md)** — skip manual entry with a BRIM import
