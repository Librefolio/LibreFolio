# 🏦 Align with the bank {: #align-with-the-bank }

Does LibreFolio hold the same cash and shares as the bank? After the **Review** of a Danske Bank set, **Import N
transactions** may open **Align with the bank**. It compares what LibreFolio will hold with what the bank states, and
proposes what closes the difference.

---

## 🏁 The starting point

Your securities export covers at most one year, so the set cannot rebuild what happened before it. LibreFolio sums
it up in a **starting point** at the end of the day before the export's first day; from then on, every movement is
imported one by one. The set's card tells you the date.

If LibreFolio already holds that history, from an earlier import or entered by hand, the comparison finds no
difference and proposes nothing.

!!! example "A starting point"

    Your securities export starts on 1 March. The cash statement says 2,000 € on the evening of 28 February, and your
    files prove you held 40 shares of one fund. If LibreFolio holds nothing for the broker yet, it proposes a
    **Deposit** of 2,000 € and an **Adjustment** of 40 shares, both on 28 February.

## 🃏 Review the corrections

The proposed corrections are of two kinds:

- a **Deposit** or a **Withdrawal** that brings the cash to the balance of the cash statement;
- an **Adjustment** for each position your files prove.

1. Cards at the top show each point: the **Starting point**, an **After the gap** point per [gap](#gaps), the
   [End-of-period check](#end-of-period-check). Click one to see its comparison and its corrections; click again to
   see them all.
2. The corrections, tagged `gap_fix`, are **selected by default**: untick those you don't want, then click
   **Continue**.
3. In the editor, enter the **cost per share** of each position marked *cost to enter*: the bank's website shows each
   holding's average purchase price. **Save All** waits for it.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="import-wizard-gapfix-step" alt="Align with the bank, with the point cards above the gap_fix corrections" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

The step opens **only when there is something to show**, so usually not after a yearly import that overlaps the
previous one. If the comparison fails, you can **Continue** without corrections.

??? info "Trades made but not yet paid"

    LibreFolio records a trade on the day you made it, while the bank's balance changes only when the trade is paid.
    So each comparison counts the imported trades already made but not yet paid on that day.

## 📅 If your cash statement starts later {: #cash-statement-starts-later }

When the cash statement starts after the securities export, the starting point still falls on the day before the
securities export. It takes the balance your cash statement starts from.

- A trade made before the cash statement starts, and paid inside it, is imported as usual, on the day you made it.
- A trade already paid before the cash statement starts cannot be imported one by one: a notice lists it, and its
  money is already in the starting balance. Its shares too, when your files prove the holding; otherwise check that
  security on the bank's website ([Limits](#limits)).

To have every trade imported on its own day, export the cash statement from the day before the securities export.

## ✅ End-of-period check {: #end-of-period-check }

The last card compares your cash with the statement's balance at the end of the **earlier** of two days: the end of
the last securities period, and the last day the cash statement covers. It reads **Matches** or **Does not match**.

It is **never corrected**: your next import brings the trades of the last days. If it does not match, add by hand the
movement the import left out (see the set's detail in **Parse**).

---

## 🕳️ Gaps between securities exports {: #gaps }

A **gap** is a period that no securities export covers while the cash statement shows trades in it: you skipped more
than a year, or left a hole between two exports. Without quantities, those trades cannot be rebuilt:

- the gap's deposits, withdrawals, taxes, fees and interest are imported with their own date;
- its trades are summarised in the **After the gap** corrections;
- securities bought or sold in the gap must be checked on the bank's website and fixed by hand.

The set's card warns you about such a hole: if the bank still has that period, export it and upload it with the
others.

---

## ⚠️ Limits {: #limits }

- **Securities that never show up**: a position is proven only by a dividend, a demerger's old line, or a sale of more
  shares than you bought. A security that did not move and paid nothing cannot be seen: check your positions on the
  bank's website and add the missing ones by hand.
- **Invested capital**: a negative position correction, or a demerger's old line, removes shares without lowering
  your invested capital.
- **No going back in time**: a securities export older than the history LibreFolio holds for the broker is not
  imported; the set's card says so.
- **A foreign price close to the euro**: when the two currencies are close, quantity × price can look like a euro
  amount, and the trade is split with a wrong fee. Check the fee of such trades.
- **A withdrawal with its tax does not merge into a transfer**: unlink the tax first, then merge
  ([Linked charges in the workspace](../../bulk-workspace.md#bulk-linked-charges)).
- **Earlier corrections**: if a new set covers the date of a `gap_fix` correction imported before, delete that
  correction after the import, as the card asks, or the cash counts twice.

---

## 🔗 Related

- 📥 **[Danske Bank](index.md)** — what to export, how to upload the set, what is imported
- 🛠️ **[Danske Bank Importer](../../../../developer/backend/brim/danske_bank/index.md)** — for developers: how the set is
  read and the starting point is built
