# <img src="https://bux.com/it/wp-content/themes/vo-theme/assets/images/favicon/favicon-32x32.png" alt=""> BUX

!!! warning "Beta — community feedback welcome"

    This plugin was built from **sample export files** and is currently in **beta**. We're happy to receive any report to improve it or to update the documentation on how to obtain the export.

## 📥 How to Export

Export your transaction history as **CSV** from BUX and upload it in LibreFolio. For the step-by-step import flow, see the **[Import Guide](how-to/index.md)**.

## 📝 Notes

- A dividend whose row gives the gross amount and the tax, and they add up to the net amount, is imported gross, with
  a **Tax** row [linked to it](../form.md#linked-charges), also when the tax takes all of it.
- Any other dividend is the net amount, with no Tax row.
- A row with an amount and no currency is left out, with a warning: the currency is never guessed.
- Built from sample exports — some edge cases may not be covered yet.
- A row whose amount has the wrong sign for its type (a sale or a dividend that takes money out, a buy that brings money in) is left out, with a warning: the sign is never turned round. Enter it by hand.
- Found an issue or want to document the export steps? [Open a report](../../../community/contribute.md) — contributions welcome!

??? info "Data from an earlier version"

    A dividend may be the net amount, with no **Tax** row. The cash is right. To get the separate rows, delete those transactions and import the file again:
    importing the same period without deleting them adds those operations a second time.
