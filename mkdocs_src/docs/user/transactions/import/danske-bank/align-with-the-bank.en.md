# 🏦 Danske Bank: Starting Point, Gaps and Limits {: #align-with-the-bank }

What the [Align with the bank](../how-to/align-with-the-bank.md) step finds in a Danske Bank set: where its starting
point falls, what a late cash statement or a gap between exports changes, and what the files cannot prove.

---

## 🏁 The starting point {: #starting-point }

Your securities export covers at most one year, so the set cannot rebuild what happened before it. The
[starting point](../how-to/align-with-the-bank.md#points) falls at the end of the day before the export's first day;
from then on, every movement is imported one by one. The set's card tells you the date.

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
- **Earlier corrections**: a `gap_fix` correction imported before and covered by a new set must be deleted
  ([Corrections imported before](../how-to/align-with-the-bank.md#earlier-corrections)).

---

## 🔗 Related

- 📥 **[Danske Bank](index.md)** — what to export, how to upload the set, what is imported
- ⚖️ **[Align with the bank](../how-to/align-with-the-bank.md)** — the step, for every bank that states its balances
- 🛠️ **[Danske Bank Importer](../../../../developer/backend/brim/danske_bank/index.md)** — for developers: how the set is
  read and the starting point is built
