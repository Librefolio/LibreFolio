# <img src="https://crypto.com/favicon.ico" alt=""> Crypto.com

!!! warning "Beta — community feedback welcome"

    This plugin was built from **sample export files** and is currently in **beta**. We're happy to receive any report to improve it or to update the documentation on how to obtain the export.

## 📥 How to Export

Export your transaction history as **CSV** from Crypto.com and upload it in LibreFolio. For the step-by-step import flow, see the **[Import Guide](how-to/index.md)**.

## 📝 Notes

- Built from sample exports — some edge cases may not be covered yet.
- **Rewards paid in a crypto asset** (staking rewards, Crypto Earn interest, card cashback) are imported as **Reward**
  transactions: the units you received, with no cash, at the value in the `Native Amount` column, in the `Native Currency`.
  That value is both their purchase cost and your income. A reward paid in a fiat currency is imported as interest.
- Only buys, sells and rewards are imported. A transfer between your App wallet and the Exchange, and a lockup, move
  your own coins inside Crypto.com: they are left out without a warning. Every other row (swaps, exchanges, deposits,
  card top-ups…) is not imported and is listed in a warning with a link to open an issue on GitHub.
- A reward that lists a value but no crypto amount to credit is **not imported**: a warning names its row, date and value,
  so you can add it by hand if you received it.
- Found an issue or want to document the export steps? [Open a report](../../../community/contribute.md) — contributions welcome!

??? info "Data from an earlier version"

    Crypto rewards imported by an earlier version are **Adjustment** transactions. Importing their file again marks
    each reward as a likely duplicate of that row, and leaves it unselected: nothing is counted twice.
