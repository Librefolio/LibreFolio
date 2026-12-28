# <img src="https://www.rabobank.com/static/msp/global-sites/rds/favicons/favicon-svg.svg" alt=""> Rabobank

!!! warning "Beta — community feedback welcome"

    This plugin was built from **sample export files** and is currently in **beta**. We're happy to receive any report to improve it or to update the documentation on how to obtain the export.

## 📥 How to Export

Export your transaction history as **CSV** from Rabobank and upload it in LibreFolio. For the step-by-step import flow, see the **[Import Guide](how-to/index.md)**.

## 📝 Notes

- Built from sample exports — some edge cases may not be covered yet.
- **Rente** is **Interest**; interest charged to you (a negative amount) becomes a **Fee**.
- **Dividendbelasting** (the tax withheld on a dividend) is a **Tax** [linked](../form.md#linked-charges) to the dividend of the same day and ISIN. When there is no such dividend, or more than one, it stays a **Tax** of its own.
- A row whose amount has the wrong sign for its type (a sale or a dividend that takes money out, a buy or a fee that brings money in) is left out, with a warning: the sign is never turned round. Enter it by hand.
- Found an issue or want to document the export steps? [Open a report](../../../community/contribute.md) — contributions welcome!
