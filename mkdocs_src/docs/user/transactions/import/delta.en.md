# <img src="https://www.google.com/s2/favicons?domain=delta.app&amp;sz=64" alt=""> Delta

!!! warning "Beta — community feedback welcome"

    This plugin was built from **sample export files** and is currently in **beta**. We're happy to receive any report to improve it or to update the documentation on how to obtain the export.

## 📥 How to Export

Export your transaction history as **CSV** from Delta and upload it in LibreFolio. For the step-by-step import flow, see the **[Import Guide](how-to/index.md)**.

## 📝 Notes

- Built from sample exports — some edge cases may not be covered yet.
- A fee paid in money (EUR, USD…) is a **Fee** [linked](../form.md#linked-charges) to the buy, sell, deposit,
  withdrawal or dividend of its row. On a trade of one coin for another, or a coin transfer, it stays a **Fee** of its
  own, not linked. A fee paid in a coin is imported as an **Adjustment** that takes that coin away.
- A trade of one coin for another is imported as a single **Adjustment** on the coin bought or sold; the other leg of
  the trade is **not imported**, and a warning tells you so. Check these rows after the import.
- Rows with a **TRANSFER** way are skipped. Rows with an invalid date, amount or asset, or with an unknown way, are
  skipped too. Each skip is reported in the import warnings.
- Found an issue or want to document the export steps? [Open a report](../../../community/contribute.md) — contributions welcome!
