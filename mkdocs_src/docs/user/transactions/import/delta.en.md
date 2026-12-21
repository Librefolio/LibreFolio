# <img src="https://www.google.com/s2/favicons?domain=delta.app&amp;sz=64" alt=""> Delta

!!! warning "Beta — community feedback welcome"

    This plugin was built from **sample export files** and is currently in **beta**. We're happy to receive any report to improve it or to update the documentation on how to obtain the export.

## 📥 How to Export

Export your transaction history as **CSV** from Delta and upload it in LibreFolio. For the step-by-step import flow, see the **[Import Guide](how-to/index.md)**.

## 📝 Notes

- Built from sample exports — some edge cases may not be covered yet.
- A fee paid in money (EUR, USD…) is a **Fee** [linked](../form.md#linked-charges) to the buy, sell, deposit,
  withdrawal or dividend of its row. On a coin deposit or withdrawal, it stays a **Fee** of its own, not linked. A fee paid in a coin is imported as an **Adjustment** that takes that coin away.
- A trade of one coin for another is **not imported**, together with its fee: LibreFolio cannot hold its two coin legs
  in one trade. It is listed in a warning with a link to open an issue on GitHub; add it by hand if you need it.
- Rows with a **TRANSFER** way, rows with an invalid date, amount or asset, and rows with an unknown way are not
  imported either: they are listed in the same kind of warning.
- Found an issue or want to document the export steps? [Open a report](../../../community/contribute.md) — contributions welcome!
