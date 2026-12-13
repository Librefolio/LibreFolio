# <img src="https://www.directa.it/favicon.ico" alt=""> Directa SIM

## 📥 How to Export

LibreFolio supports both the **CSV** and **XLSX** (Excel) formats exported from Directa SIM. The screenshots below are from desktop, but the steps are similar on mobile.

### Step 1 — Open the transaction list

Log in to [Directa](https://www.directatrading.com) and click the **CONTO** tab (❶). Then click the transactions filter icon on the left (❷) and select the time period you want — e.g. **6M** (❸).

![Directa SIM — CONTO tab, transaction list, time period selector](../../../static/broker-guides/directa/Directa_1.png){ style="border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.15);" }

### Step 2 — Export as CSV or Excel

Click the export icon (the spreadsheet icon with the green **X**) at the top of the table. In the dialog that opens, select **File separato da virgole (csv)** (or the Excel option) and click **ESTRAI**.

![Directa SIM — Export dialog, CSV option selected](../../../static/broker-guides/directa/Directa_2.png){ style="border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.15);" }

Save the file and import it into LibreFolio. If you choose CSV, don't open or re-save it in Excel first, as that can alter the number formatting.

## 📝 Notes

- Supports stock, bond, and ETF trades, dividends, taxes (*ritenute fiscali*), and transaction fees.
- Also imports bond coupons (*Cedola*) as **Interest**, *Coupon* rows as **Dividend**, deposits (*Conferimento*, *Bonifico*) as **Deposit** and withdrawals (*Prelievo*) as **Withdrawal**.
- **Charges linked to their operation.** Each charge is [linked](../form.md#linked-charges) to the one row it was paid for:
    - a commission (*Commissioni*) or a Tobin tax, to the buy or sell of the same order reference (*Riferimento ordine*);
    - a withholding labelled «Rit.…» with an order reference, such as «Rit. etf», to the sale of that order;
    - a withholding labelled «Rit.…» without an order reference, such as «Rit.cedola obb.» or «Rit.provento etf», to the dividend or coupon of the same date and security.

    With no such row, or more than one, the charge stays a **Fee** or a **Tax** of its own, as do stamp duty (*Bollo*) and the other taxes. Charges already saved without a link: [Charges from an import](../linked-charges/index.md#import).
- **«Rit.provento etf» is a Tax**, linked to its dividend as above.
- Both **CSV** and **XLSX** (Excel) formats are supported — not ods.
- Account operations are denominated in EUR.
- Rows LibreFolio cannot read (too few columns, a date it cannot understand, a missing or unknown operation type) are not imported: they are listed in an amber warning during the import, with a link to open an issue on GitHub.
- The export covers up to 3,000 rows per file. For longer histories, export multiple periods and import them in sequence.

??? info "Data from an earlier version"

    A «Rit.provento etf» row imported by an earlier version is a dividend with a positive amount. Delete those dividends once and import the file again: the **Tax** arrives as a row of its own, since its dividend is already saved, and you can link it from the selection bar.

## 🚧 Known limitations

- **Other withholdings without an order reference.** Linking a withholding to its dividend or coupon by date and security has been checked on real statements only for «Rit.cedola obb.» and «Rit.provento etf». Another «Rit.…» label without an order reference follows the same rule, but has not been seen on a real export yet: look at it in the import preview.
- **Something is off?** Please [open an issue](https://github.com/Librefolio/LibreFolio/issues) with an anonymised example file.
