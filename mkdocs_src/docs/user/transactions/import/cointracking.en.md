# <img src="https://cointracking.info/favicon.ico" alt=""> CoinTracking

!!! warning "Beta — community feedback welcome"

    This plugin was built from **sample export files** and is currently in **beta**. We're happy to receive any report to improve it or to update the documentation on how to obtain the export.

## 📥 How to Export

Export your transaction history as **CSV** from CoinTracking and upload it in LibreFolio. For the step-by-step import flow, see the **[Import Guide](how-to/index.md)**.

## 📝 Notes

- Built from sample exports — some edge cases may not be covered yet.
- **Staking rewards in crypto** are imported as **Reward** transactions: the units you received, with no cash.
  The file gives no value for them: in the bulk workspace, **Fill from price history** writes the close of the asset on
  that very day, per unit, in the price's currency. A day with no stored price is left for you to fill in; the values
  can always be changed.
- A fee paid in money (EUR, USD…) is a **Fee** [linked](../form.md#linked-charges) to the buy, sell, deposit,
  withdrawal or interest of its row. On a coin deposit or withdrawal, and on a staking reward in crypto, it stays a
  **Fee** of its own, not linked. A fee paid in a coin is imported as an **Adjustment** that takes that coin away.
- **Trades of one coin for another** (or of one currency for another) are not imported: a warning lists them. Add
  them by hand.
- Found an issue or want to document the export steps? [Open a report](../../../community/contribute.md) — contributions welcome!
