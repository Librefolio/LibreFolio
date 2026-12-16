# <img src="https://avanza.se/favicon.ico" alt=""> Avanza

!!! warning "Beta — community feedback welcome"

    This plugin was built from **sample export files** and is currently in **beta**. We're happy to receive any report to improve it or to update the documentation on how to obtain the export.

## 📥 How to Export

Export your transaction history as **CSV** from Avanza and upload it in LibreFolio. For the step-by-step import flow, see the **[Import Guide](how-to/index.md)**.

## 📝 Notes

- A **Courtage (SEK)** on a row in SEK is a **Fee** row [linked to its operation](../form.md#linked-charges). The amount
  of the operation does not include it: with the fee it gives the `Belopp` of the file.
- A row in another currency keeps the amount of the file, with no Fee row.
- **Ränta** is **Interest**; interest charged to you (a negative amount) becomes a **Fee**.
- A fee Avanza gives back (an **Övrigt** row «Återbetalning … avgift» with a positive amount) is **Interest**, described *Fee refund*, and a note lists them. Any other **Övrigt** row is left out, with a warning.
- A row with an amount and no currency is left out, with a warning: the currency is never guessed.
- Built from sample exports — some edge cases may not be covered yet.
- A row whose amount has the wrong sign for its type (a sale or a dividend that takes money out, a buy that brings money in) is left out, with a warning: the sign is never turned round. Enter it by hand.
- Found an issue or want to document the export steps? [Open a report](../../../community/contribute.md) — contributions welcome!

??? info "Data from an earlier version"

    A buy or a sell may hold its courtage inside its amount, with no **Fee** row. The cash is right. To get the separate rows, delete those transactions and import the file again:
    importing the same period without deleting them adds those operations a second time.

    Interest charged to you may be saved as **Interest** received: delete those transactions too before you import the
    file again. The same holds for a sale that cost more than it brought in, which may have a wrong amount.
