# <img src="https://bitvavo.com/favicon-32x32.png?v=7ba51b544a17c10de8defa086df79917" alt=""> Bitvavo

!!! warning "Beta — community feedback welcome"

    This plugin was built from **sample export files** and is currently in **beta**. We're happy to receive any report to improve it or to update the documentation on how to obtain the export.

## 📥 How to Export

Export your transaction history as **CSV** from Bitvavo and upload it in LibreFolio. For the step-by-step import flow, see the **[Import Guide](how-to/index.md)**.

## 📝 Notes

- Built from sample exports — some edge cases may not be covered yet.
- **Staking rewards** (status `Distributed`) are imported as **Reward** transactions: the units you received, with no cash.
  The file gives no value for them: in the bulk workspace, **Fill from price history** writes the close of the asset on
  that very day, per unit, in the price's currency. A day with no stored price is left for you to fill in; the values
  can always be changed.
- Found an issue or want to document the export steps? [Open a report](../../../community/contribute.md) — contributions welcome!

## ⚠️ Limits {: #limits }

- **A fee in euro counts twice.** The amount of a buy or a sell (`Received / Paid Amount`) already includes the fee, and the fee (`Fee amount`) is also imported as a separate **Fee** row. Until LibreFolio links the two, your cash ends up lower than Bitvavo's by the sum of those fees. After the import, either delete the **Fee** rows, or take the fee out of each trade's amount and keep it, [linked to the trade](../form.md#linked-charges).
