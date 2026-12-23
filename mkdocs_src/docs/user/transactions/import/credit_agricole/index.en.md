# 📥 <img src="https://www.credit-agricole.it/favicon.ico" alt=""> Crédit Agricole

Crédit Agricole is both your **bank and your broker**, and it shows the same operations in two lists: a coupon, a purchase, a fund redemption or a matured bond appears in the list of your **securities** and in the list of your **account**.

To import them without counting anything twice, download **both lists and upload them together**: LibreFolio recognises that two rows are the same operation and imports it once, with the cash that really moved on your account.

!!! warning "The account file cannot go alone"

    The securities file is the one that is needed: with it alone, every row with money is imported with its own cash ([how](before-your-account-export.md)). An account file uploaded alone is not imported: the wizard asks for the securities export.

## 📤 Export from the bank

You download two lists from online banking: the account movements, as far back as the bank allows, and the securities movements, from the day your dossier opened.

![Crédit Agricole — account activity export with period warning](../../../../static/broker-guides/CreditAgricole/MovimentiContiTotali/03C_CA_ExportMovimentiContiConWarning.png){ style="max-height: 460px; width: auto; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.15);" }

Step by step: **[Export from the bank](export-from-the-bank.md)**. Your securities list can start earlier than your account list: see **[Before your account export](before-your-account-export.md)**.

## 🧺 Upload the set {: #upload-the-set }

Upload the account file(s) and the securities file(s) in the same upload. The import wizard shows them as one **set** with the two exports, how many rows each has and the period it covers. If one is missing it says so (**A file is missing**) and offers **Upload the missing file**.

After **Parse**, the set's detail shows the **Matching securities ↔ cash** panel: what LibreFolio did with every row.

- **pairs** — an operation found in both lists, imported once;
- **standalone rows** — rows imported on their own: everything of the account that has no counterpart in the securities list (salary, bills, fees…), the securities moved in from another dossier, and the securities rows with money on days [no account file covers](before-your-account-export.md), with their own cash;
- **excluded** — rows that are *not* imported, each with its reason (below).

### 🔄 How a pair is imported

LibreFolio looks for the same kind of operation, the same amount (to the cent) and the same **value date** in the two lists. For example, with invented numbers:

| Securities list | Account list | Imported |
|:----------------|:-------------|:---------|
| `CEDOLA`, BTP Demo 2033, 87.50, value date 22/03 | Coupon of BTP Demo 2033, 87.50 credited, withholding (`RITENUTA`) 12.50, value date 22/03 | **Interest** 100.00, plus a **Tax** of −12.50 |
| `ACQ.CONT.SU MERC.`, BTP Demo 2033, 5,010.00, value date 10/03 | Debit of 5,010.00, value date 10/03 | **Buy**, with a cash amount of −5,010.00 |

The date of the transaction is always the **operation date** (the day the order was given or the coupon was booked), never the value date; the two can differ by days. The cash is the one of your account, so no automatic Deposit or Withdrawal is added.

LibreFolio never guesses: when two rows could be the same operation and there is no way to tell, it leaves the securities row out and says so; the account row is real cash, so it is still imported on its own.

## 🚫 Rows that are left out

Left-out rows are listed in the importer's notices with the rows in detail, so you can add them by hand if they are real movements. *Not settled yet* and *Replaced by another file that covers the same days* are only informative; the others are warnings.

| Reason | What it means | What to do |
|:-------|:--------------|:-----------|
| No counterpart | The account export covers that day, but has no row with the same kind, amount to the cent and value date | Compare the two rows, or enter the operation by hand |
| Ambiguous | Several rows could be the same operation (only the securities row is left out; the account row is imported as cash) | Enter the real movements by hand |
| Not settled yet | The cash arrives after the last day of the account export | Nothing: the row comes with your next import |
| Settled before the cash statement starts | One day of the operation is covered by an account file and the other is not (at the edge of a file, or beside a hole) | Download the account list for that period, or enter it by hand |
| Replaced by another file that covers the same days | Another file for the same days has more rows | Nothing |
| Unknown type | A securities operation that LibreFolio does not know | Open an issue with the link under the warning |

An account row is never left out for lack of a partner: it is real cash that moved, so it is always imported. Only a row whose amount cannot be read is skipped, with a warning, and a row of zero is left out.

## 🕳️ A month with no account file {: #month-without-account-file }

Imagine the account file ends on 30 June with a balance of 1,000.00 and the next one starts on 1 August with a starting balance of 900.00. Nothing says what happened in July: July is a **hole**.

LibreFolio sees that the balances differ by −100.00 over a period that no file covers, tells you (**No account export covers 01/07 – 31/07**) and, in the **[Align with the bank](../how-to/align-with-the-bank.md)** step, proposes a cash correction of −100.00 on 31/07 (**After the gap**).

What to do:

- If the bank still has July, **download the account list for it and upload it with the others**: the balances then add up, and the correction disappears by itself.
- If you cannot, keep the correction: your cash will then match the bank.

The same step shows a **Starting point** — the cash at the beginning of the account export, and the positions your files prove — and an **End-of-period check** with the bank's balance at the end of each file.

A check that **does not match** is never corrected automatically: if the rows are all there, it usually means a movement is missing or was left out above.

!!! note "Balances that do not add up"

    When the balances of two files differ although movements are present in between, LibreFolio does not correct anything: it warns you that the balances do not add up, and compares them only. A hole after that point is compared only, too. Check that no export is missing a day, or was cut halfway.

!!! info "Account file without balances"

    With only the **CSV** of the account (or an Excel without balances) LibreFolio cannot check your cash against the bank, and a CSV that starts before the first balance of an Excel is started from a [balance it works out](before-your-account-export.md#a-starting-balance-worked-out-for-you). With no balance at all, add the starting balance yourself: read **Saldo Iniziale** and **Data dal** in the bank's Excel export and add a **Deposit** of that amount on that date with the [transaction form](../../form.md).

## 🔄 What gets imported

| In the exports | Imported as |
|:---------------|:------------|
| Coupon found in both lists | **Interest**, with a stated withholding (`RITENUTA`) as a separate **Tax** linked to it |
| Purchase found in both lists (`ACQ.CONT.SU MERC.`, `SICAV: SOTTOSCR`) | **Buy** |
| Fund redemption found in both lists (`FONDI: RIMBORSO`) | **Sell** |
| Matured bond found in both lists (`TITOLI SCADUTI`) | **Sell** at par (100), plus **Interest** for any amount paid above par |
| `GIRO ALTRO DOSSIER`, `VERS.TITOLI` | **Adjustment**: securities moved in from another dossier, such as an inheritance, at their book price and without cash |
| Salary or pension, card payments, bills, cash withdrawals, transfers | **Deposit** or **Withdrawal**, by the sign of the amount |
| Coupons and dividends with no securities row | **Interest** or **Dividend**, linked to the security when the line gives its ISIN |
| Account interest and the monthly fee (`INTERESSI/COMPETENZE`) | **Interest** when credited, **Fee** when charged |
| Commissions and charges | **Fee**, or **Tax** for capital gains tax, stamp duty and withholdings |
| Buys and sells of securities that have no securities row | **Buy** or **Sell** when the coupons of the same bond give the quantity; otherwise a cash row for you to complete |
| A fund redemption paid by bank transfer with no securities row | A **Deposit** for you to complete: the bank states the money, not the units sold |
| Any other operation | **Deposit** or **Withdrawal** by sign, listed in a notice so you can check it |

**Charges linked to their operation.** Three charges name the row they were paid for, and are [linked](../../form.md#linked-charges) to it:

- the withholding (`RITENUTA`) of a coupon, to that coupon;
- the coupon detach fee (`SPESE STACCO CEDOLA DEL <date>`), to the one coupon of that security on that date;
- the capital gains tax (`ADDEBITO CAPITAL GAIN … DATA:<date>`), to the one sale of that date: linked, it takes the sale's security and no longer asks you to assign one.

When no row matches, or more than one could (an incoming payment of that day that is not resolved yet counts as one), the charge stays a **Fee** or a **Tax** of its own, as do the other commissions and charges. Charges already saved without a link: [Charges from an import](../../linked-charges/index.md#import).

## ⚠️ Good to know

- **Some rows ask for your help** in the **Corrections** step of the wizard ([how it works](../how-to/extra-steps.md)):
    - trades without a quantity, and fund redemptions: pick the type, the security and the quantity;
    - trades whose amount may include accrued interest and commissions: add them under **Separate the price from the charges?**, from your contract note (*nota informativa*). Each one becomes a **Fee** or a **Tax** (accrued interest is a **Fee**) [linked to the trade](../../form.md#linked-charges), waiting under it in the editor behind the **N charges** chip;
    - charges that name no security: assign them, or keep them on the account.
- **Securities are matched by name.** The securities export gives no ISIN. A pair takes the ISIN of its coupon row in the account list, when there is one; match the other securities in the **Resolve Assets** panel of [Review](../how-to/review.md).
- **Amounts as written**, in the currency of each row, with no conversion. Dates are the operation dates.
- **Messages in Italian.** Most of the importer's notices about these files are in Italian, like the report.

## 🚧 Known limitations

- **The capital gains tax and its sale.** Linking the capital gains tax to the sale of its date has not been checked on real statements yet: look at it in the import preview, and if it lands on the wrong sale, please [open an issue](https://github.com/Librefolio/LibreFolio/issues).

## 🔗 Developer Reference

→ [Crédit Agricole Importer — Implementation details](../../../../developer/backend/brim/credit_agricole/index.md)
