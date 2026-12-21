# <img src="https://cdn.prod.website-files.com/66289cd2c30bc8d40bd60733/66f526a076ad61485c78771c_favicon.png" alt=""> Freetrade

!!! info "Beta"

    This plugin is in **Beta** — tested with sample files but edge cases may exist.

## 📥 How to Export

To export your transaction statement from Freetrade:

1. Open the **Freetrade app** on your mobile device (or access the web portal if available).
2. Tap on your **Account** icon in the top corner.
3. Scroll down and select **Activity**.
4. Tap the **Export** button (usually represented by a download or share icon in the top corner).
5. Select **CSV** as the format, pick your date range, and export the file. Send it to your computer.

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <!-- [Screenshot Placeholder: Freetrade App - Account Activity Export CSV view] -->
</div>

## ⚠️ Common Pitfalls

!!! warning "Export Format"

    Make sure you request the raw **CSV** export. PDFs or screen-scrapes of transactions will not pass validation.

## 📝 Notes

- UK-based broker.
- Supports equity and ETF trades, dividends, interest on cash (`INTEREST_FROM_CASH`, imported as an Interest transaction), cash deposits, and withdrawals.
- On a buy or a sell, the `Stamp Duty` becomes a **Tax** and the `FX Fee Amount` a **Fee**, each [linked to the trade](../form.md#linked-charges) and named in its description. The cash of the trade is the file's `Total Amount` without them. This applies from this version on: transactions imported before are not changed.
- A dividend in the currency of your account, with tax withheld, is imported gross, with a **Tax** row
  [linked to it](../form.md#linked-charges), also when the tax takes all of it. Both figures are the file's.
- A dividend paid in another currency is the `Total Amount` you received, net of the tax, with no Tax row.
- A **free share** (`FREESHARE_ORDER`) is imported as a **Reward** transaction: the share you received, with no cash, at
  the `Price per Share in Account Currency` of the file. That value is both its purchase cost and your income. If that
  price is empty, the value is left to you: the row gets a blocking todo asking for the value of a single unit on the day
  it was received, and it is not imported until you enter it.
- A row with an amount and no currency is left out, with a warning: the currency is never guessed.
- Full multi-currency support for GBP, EUR, and USD assets.

??? info "Data from an earlier version"

    A dividend in the currency of the account may be the net amount, with no **Tax** row. The cash is right. To get the separate rows, delete those transactions and import the file again:
    importing the same period without deleting them adds those operations a second time.
