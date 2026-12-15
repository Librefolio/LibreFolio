# <img src="https://bitvavo.com/favicon-32x32.png?v=7ba51b544a17c10de8defa086df79917" alt=""> Bitvavo

!!! warning "Beta — community feedback welcome"

    This plugin was built from **sample export files** and is currently in **beta**. We're happy to receive any report to improve it or to update the documentation on how to obtain the export.

## 📥 How to Export

Export your transaction history as **CSV** from Bitvavo and upload it in LibreFolio. For the step-by-step import flow, see the **[Import Guide](how-to/index.md)**.

## 📝 Notes

- Built from sample exports — some edge cases may not be covered yet.
- A fee in euro is a **Fee** row [linked to its operation](../form.md#linked-charges). The amount of a buy or a sell
  is the operation alone: with the fee it gives the `Received / Paid Amount` of the file.
- **Staking rewards** (status `Distributed`) are imported as **Reward** transactions: the units you received, with no cash.
  The file gives no value for them: in the bulk workspace, **Fill from price history** writes the close of the asset on
  that very day, per unit, in the price's currency. A day with no stored price is left for you to fill in; the values
  can always be changed.
- A row whose amount has the wrong sign for its type (a sale or a dividend that takes money out, a buy that brings money in) is left out, with a warning: the sign is never turned round. Enter it by hand.
- Found an issue or want to document the export steps? [Open a report](../../../community/contribute.md) — contributions welcome!

??? info "Data from an earlier version"

    A buy or a sell may include its fee in the amount and also have a **Fee** row for it, so the fee counts twice.
    Delete those transactions and import the file again.
