# <img src="https://assets.revolut.com/assets/favicons/favicon-32x32.png" alt=""> Revolut

## 📥 How to Export

To export your stock/crypto transaction history from the Revolut app (for Revolut X, see [Revolut X](#revolut-x) below):

1. Open your **Revolut mobile app** or log in via the web client.
2. Navigate to the **Invest** (or Stocks/Crypto) tab.
3. Tap **... (More)** next to your portfolio balance, then select **Statements**.
4. Select the desired account (e.g. Stocks account) and tap **Transaction Statement**.
5. Set the timeframe, choose **CSV** as the format, and export. Transfer the file to your computer.

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <!-- [Screenshot Placeholder: Revolut App - Invest Statements selection and CSV export] -->
</div>

## ⚠️ Common Pitfalls

!!! warning "Trading Account vs Main Account"

    Ensure you export the statement from the **Invest/Trading** sub-account. The main Revolut debit card statement uses a completely different file format and cannot be parsed by this plugin. The **Account statement** of Revolut X is a different file, and it is supported: see [Revolut X](#revolut-x).

## 📝 Notes

- Supports stock trades, crypto buys and sells, crypto staking rewards (see [Revolut X](#revolut-x)), dividends paid, custody fees, and cash transfers.
- Handles multi-currency amounts in the same file automatically.
- **Fees.** In a crypto file (the Revolut app's or Revolut X's), a fee that is not zero is a **Fee**
  [linked](../form.md#linked-charges) to its buy or sell. A custody fee in an Invest statement is a row of its own, a
  **Fee** not linked to any trade.
- Transfers between your own accounts are left out quietly, since they change nothing.

## 🔀 Stock Splits

In an **Invest** file, a **STOCK SPLIT** row with a positive **Quantity** is imported as an incoming **Adjustment** of the shares added (the **Quantity** of the row is the number of new shares, not the total after the split), at no cost.

The importer cannot tell a split from a gift or a spin-off, so it flags the row. The end of the import wizard (the **Review** step) tells you how many rows look like splits, and the Bulk editor shows a banner, *N rows may be stock splits*. For each row it lists the ticker, the shares added and the date. When the rows above it in the file show how many shares you held before the split, it also shows the **ratio** that results (for example 3 for a 3-for-1 split) and the shares held.

Two buttons let you settle it:

- **Create the SPLIT event and link** opens the small event form with the type already set to **Split** and the ratio filled in with the suggested one. You can change it: type `3` for a 3-for-1 split, `0.25` for a 1-for-4 reverse split.
- **Link to an existing event** lets you pick one of the asset's events, if you already created the split.

Once the row is linked, the banner entry goes away. It comes back if the row loses that event, for example when you change its asset. If the row's asset is not chosen yet, the banner asks you to choose it first. For more on events, see [Asset Events](../../assets/detail/events.md).

!!! note "🔢 When the broker rounds the quantity"

    Brokers sometimes round the shares they write (for example 0.1643 instead of 0.16431924). If the quantity of the row differs from your holding times the ratio minus one, the banner says so and gives the difference in shares. The **Lots** view follows the ratio of the event, while the **Dashboard** and the average cost follow the quantity of the row. The gap is small, but after selling the whole position a tiny lot that cannot be sold may be left over.

!!! warning "Link the split to a Split event"

    Until the row is linked to a **Split** event, the new shares enter without cost and dilute the average cost of the asset. The **Lots** view shows a lot with a cost of 0. If you sell part of the position, LibreFolio first sells the old, expensive lots at the price after the split, so you see a loss, and later a gain when the zero-cost lot is used up. An asset without quotations also stays overvalued: the new shares count at full value, even though the price has not been divided. Linking the event makes the cost follow the old shares, which is right for a split. The file does not say whether the shares come from a split, a gift or a spin-off, so the choice stays with you.

## 🪙 Revolut X {: #revolut-x }

Revolut X, Revolut's crypto exchange, gives an **Account statement** as a CSV file. LibreFolio reads it with the same plugin: you upload it like any other Revolut file.

### 📥 How to export from Revolut X {: #revolut-x-export }

1. Open **Revolut X**.
2. Open **Account** at the top right, then **Documents and statements**.
3. Choose **Account statement**.
4. Choose the period and the **CSV** format.
5. Back on that tab, open the file from the link it shows, and save it.

The labels may differ slightly with the language of your Revolut X. The file name looks like `revx-account-statement_<from>_<to>_<lang>_….csv`. Whatever the language, its columns (`Symbol`, `Type`, `Quantity`, `Price`, `Value`, `Fees`, `Date`) and its types stay in English.

### 📝 What is imported {: #revolut-x-imported }

| Type in the file | In LibreFolio |
|---|---|
| `Buy`, `Sell` | A **Buy** or a **Sell** of the coin, for the cash in the `Value` column. A fee that is not zero becomes a **Fee** linked to its trade. |
| `Staking reward` | A **Reward**: the coins you received, with no cash. |
| `Stake`, `Unstake` | Not imported, listed in an info note. |
| Any other type (`Send`, `Receive`…) | Not imported yet, listed in a warning with a link to open an issue on GitHub. |

**Staking rewards.** The file gives no value for them, and LibreFolio never invents one: each reward asks for its value on receipt, the value of a single unit on the day it was received (not the total), before it can be imported. In the bulk workspace, **Fill from price history** writes the close of the asset on that very day, per unit, in the price's currency. A day with no stored price is left for you to fill in; the values can always be changed.

**Stake and Unstake.** These rows move coins into or out of staking: no coin is bought, sold or received, and the coins stay yours, so your holdings do not change. The info note counts them and shows the rows from the file. The rewards that staking earns are imported on their own rows.

### 🕛 Dates and time zones {: #revolut-x-dates }

Revolut X writes the date day first, with a 24-hour time (for example `22 Nov 2026, 01:12:50`), in your local time zone, without naming it. LibreFolio uses the day written in the file, without converting it.

A row dated within two hours of midnight could fall on the day before or after in another time zone. These rows are listed in an info note: if your Revolut account is set to another time zone, check their dates. The crypto export of the Revolut app writes local times too, so the same note can appear for it.

## 🚧 Known limitations

- **Reverse splits are not imported.** A **STOCK SPLIT** row with a negative, zero or missing **Quantity** (or without a ticker) is listed in an amber warning, with a link to open an issue on GitHub: add it by hand.
- **Invest files only.** Stock splits are read in Invest statements, not in Crypto ones.
- **Crypto transfers are not imported yet.** In a crypto file (the Revolut app's or Revolut X's), `Send`, `Receive` and any other type not listed in [What is imported](#revolut-x-imported) are listed in a warning with a link to open an issue on GitHub: add them by hand.
- **Something is off?** Please [open an issue](https://github.com/Librefolio/LibreFolio/issues) with an anonymised example file.

## 🔗 Developer Reference

→ [Revolut Provider — Implementation Details](../../../developer/backend/brim/providers_list.md)
