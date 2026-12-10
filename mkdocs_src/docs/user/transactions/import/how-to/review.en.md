# 📦 Step 4: Review {: #review }

The last check before anything is saved: match each security, then read the status badges. With
several files, the grid also shows which file each row comes from.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="import-bulk-staging" alt="Review and Import grid" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

## 🗂️ Match each security

The **Resolve Assets** panel above the grid lists the securities of your files. Match each one:

- Search **In this import** and **In the archive** (your library) from one field. Likely matches
  come first, with a confidence badge (**Exact** to **Low**); a single match is already selected.
- **Create “…”** opens the new-asset form, filled in with the name and codes from the report.
- ✏️ **Inspect / edit** opens the chosen asset; **Merge** appears when two of your assets match.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="import-wizard-step4-resolution" alt="Asset resolution panel" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

If the report's code differs from the asset's or the price provider's, LibreFolio asks which one is
the main one. The provider's code, the one with prices, is preselected; the others stay as
alternatives. An amber note on a new asset, such as a possible maturity, is only advice.

## 🚦 Read the status badges

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="import-wizard-duplicate" alt="Duplicate detection badges" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

| Badge | Meaning | Ticked at first? |
| :--- | :--- | :--- |
| **✓ Unique** | Nothing similar is saved | ✅ |
| **ℹ Possible dup** | A saved transaction has the same type, date, quantity and amount, but another description | ✅ — check it |
| **⚠ Likely dup** | A saved transaction matches, description included | ⬜ |
| **⧉ Duplicate in batch** | Exact copy of another row of this import, or of the bulk workspace | ⬜ |
| **≈ Possible batch dup** | The same, with another description | ✅ — check it |
| **✗ Unresolved** | Its security is not matched yet | ✅ — match it or untick it |
| **⛔ Before opening** | Dated before the broker's opening date | Cannot be imported |
| **⏮ Already in LibreFolio** | Report sets: older than the history LibreFolio holds; hidden behind a counter | Cannot be imported |

Click a duplicate badge to compare the row with its twin; a banner says why rows are unticked. A
currency conversion is one row, imported whole.

A fee or a tax the report ties to a trade, a dividend or an interest is a
[linked charge](../../form.md#linked-charges), shown as in the Transactions table: **↳** before its type,
and the **N charges** chip after the type of the row it belongs to. Point at a charge's type, or tap it,
to see which row it belongs to. Each charge sits right under its row until you sort a column. The
marks show what the import will keep: untick a row and its charges lose their **↳**, because they will
arrive as rows of their own.

## ⛔ Rows before the broker's opening date {: #opening-date }

Rows dated before the broker's opening date cannot be imported (the opening day itself is fine). If
the date is wrong, the banner offers **Set opening to ‹date›** — the earliest row date — and
**Edit broker date**; the rows are then checked again.

## 📥 Import the rows

**Import N transactions** is enabled once at least one row is ticked and every ticked row has its
security. A last duplicate check runs first: changed duplicates between files send you back to
**Duplicates**, and a changed selection keeps you here with a message — check the ticks and click
again.

??? info "⚖️ Align with the bank — after Review, only for a report set such as Danske Bank"

    For a report set such as [Danske Bank](../danske-bank/align-with-the-bank.md), LibreFolio
    compares what it will hold with the bank's balances and positions. Cards show each point —
    **Starting point**, **After the gap**, **End-of-period check** — above the proposed corrections,
    all ticked. Untick those you do not want and click **Continue**; if the comparison failed, continue
    without them.

    <div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
        <img class="gallery-img" data-category="brokers" data-name="import-wizard-gapfix-step" alt="Align with the bank: the Starting point, After the gap and End-of-period check cards above the proposed corrections tagged gap_fix" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
    </div>

## 💾 Save in the bulk workspace {: #save }

The rows arrive in the bulk workspace unsaved. Check or edit them, then click **Save All**: it waits
for the rows listed in red, and asks before saving the values listed in amber that you have not
verified (**Save anyway**). A row whose quantity has more than 10 decimal places, whose cash amount
has more than 6, or whose per-unit cost basis has more than 12, is refused at **Save All**, with the
maximum in the message (*Quantity: At most 10 decimal places*): LibreFolio never rounds it.
Transaction dates can go back as far as the year 1 and up to tomorrow. A row dated before 1900 is marked amber in the review (a note above the table counts them) and the bulk workspace asks once to confirm them, since such a date is usually a typo; once confirmed it is saved like any other. A row dated after tomorrow is refused at **Save All**, with the last allowed day in the message (*Date: Not after 2026-10-18* when today is 17 October 2026).

A row that brings units in — an **Adjustment** that adds units, or the receiving side of an
**Asset Transfer** — keeps the cost written in the report, even 0, in **Manual**. If the report
gives none, it starts in **Auto** (💡 in the **Cost basis override** column): **Save All** saves it
at the [average cost](../../form.md#cost-basis) of the units already held, unless you switch it to
**Manual**. If there is nothing to average, the row is refused: choose **Manual** and type its
cost, 0 for a gift.

Rows whose missing cost the importer flags are the exception: a position added by
**Align with the bank**, a new line of a Danske Bank [demerger](../danske-bank/index.md#demergers), an
`ADJUSTMENT` row of a [Generic CSV](../generic-csv.md) file that adds units without a cost. They are listed in red,
and their form opens in **Manual** with the cost empty: type it by hand, even if it is 0 — choosing
**Auto** does not take them off the list.

A **Reward** the file gives no value for (Bitvavo or CoinTracking staking, a Generic CSV `reward` row) is listed in red
the same way: it waits for the value of one unit on the day it was received. **Fill from price history**, in the blue
banner above the grid, fills all of them at once with the asset's close of that very day, in the price's currency, and
says how many it filled, how many had no price that day and how many belong to an asset without stored prices. Those
stay in red for you to fill; a value already written is never replaced, and every filled value can still be changed.
See [Reward](../../../../financial-theory/instruments/transaction-types/reward.md#the-value-on-receipt).

When the rows arrive, and after **⚡ Validate now** or a refused **Save All**, the grid turns to the
page of the first row whose [**Auto** cost was refused](../../form.md#cost-basis), and highlights it:
the oldest by date, as correcting it can let the later rows of the same asset at that broker pass.
The automatic check that runs while you edit does not do this.

---

Back to [How to Import Transactions](index.md)
