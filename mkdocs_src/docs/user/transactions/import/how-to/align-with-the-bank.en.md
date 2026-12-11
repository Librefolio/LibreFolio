# ⚖️ Align with the bank {: #align-with-the-bank }

Does LibreFolio hold the same cash and shares as the bank? Some banks state their balances in the files you import,
such as a report set of [Danske Bank](../danske-bank/index.md) or [Crédit Agricole](../credit_agricole/index.md). After
**Review**, **Import N transactions** may then open **Align with the bank**. It compares what LibreFolio will hold with
what the bank states, and proposes what closes the difference.

---

## 🎯 The points compared {: #points }

Each point is a day on which the bank states your cash, and sometimes proves the shares of some positions.

| Card | The day | Corrected? |
|---|---|---|
| **Starting point** | The day before the history your files can rebuild; what happened before is summed up there | Yes |
| **After the gap** | The end of a period your files do not fully cover, when they show that something moved in it | Yes |
| **End-of-period check** | Any other balance the files state | Never: it reads **Matches** or **Does not match** |

If LibreFolio already holds the history of a point, from an earlier import or entered by hand, the comparison finds no
difference and proposes nothing.

!!! example "A starting point"

    Your files start on 1 March. The bank states 2,000 € on the evening of 28 February, and your files prove you held
    40 shares of one fund. If LibreFolio holds nothing for the broker yet, it proposes a **Deposit** of 2,000 € and an
    **Adjustment** of 40 shares, both on 28 February.

A check that does not match is not corrected: add by hand the movement the import left out (the set's detail in
**Parse** says what it read).

## 🃏 Review the corrections {: #review-the-corrections }

The proposed corrections are of two kinds:

- a **Deposit** or a **Withdrawal** that brings the cash to the bank's balance;
- an **Adjustment** for each position your files prove.

1. Cards at the top show each point. Click one to see its comparison and its corrections; click again to see them
   all.
2. The corrections, tagged `gap_fix`, are **selected by default**: untick those you don't want, then click
   **Continue**.
3. In the editor, enter the **cost per share** of each position marked *cost to enter*: the bank's website shows each
   holding's average purchase price. **Save All** waits for it.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="import-wizard-gapfix-step" alt="Align with the bank, with the point cards above the gap_fix corrections" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

A security that did not move in your files and paid no dividends cannot be seen: check your positions on the bank's
website and add the missing ones by hand.

The step opens **only when there is something to show**, so usually not after a yearly import that overlaps the
previous one. If the comparison fails, you can **Continue** without corrections.

??? info "Trades made but not yet paid"

    LibreFolio records a trade on the day you made it, while the bank's balance changes only when the trade is paid.
    So each comparison counts the imported trades already made but not yet paid on that day.

## 🔁 Corrections imported before {: #earlier-corrections }

If a new set covers the date of a `gap_fix` correction imported before, delete that correction after the import, as
the set's card asks, or the cash counts twice.

## 🏦 What each bank states {: #per-bank }

Which balances a bank's files hold, and what they cannot prove, depends on the bank:

- **[Danske Bank](../danske-bank/align-with-the-bank.md)**: the starting point of a one-year securities export, a cash
  statement that starts later, gaps between exports, and the importer's limits.
- **[Crédit Agricole](../credit_agricole/index.md#month-without-account-file)**: the opening balance of the account
  file, and a month with no account file.

<nav class="lf-step-nav" markdown>
[← Step 4: Review](review.md){ .lf-step-nav__prev }
[The bulk workspace →](../../bulk-workspace.md){ .lf-step-nav__next }
</nav>
