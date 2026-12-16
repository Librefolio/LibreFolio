# 📋 Rows the review does not offer

The review step lists every parsed row, but some are **shown and never selected**: they are already in LibreFolio, or
they would break the books if imported alone. Three predicates in `importRowState.ts` decide.

---

## 🚫 Never selected

| Predicate | A row is… | What the user sees |
|---|---|---|
| `isBeforeOpening` | dated before its broker's opening date | ⛔ count, a button to fix the opening date |
| `isBeforeHistory` | dated before the history LibreFolio already holds (`history_start`), **or** [represented without an account export](#represented-without-account) | ⏮ count, hidden behind **show**, the status *Already in LibreFolio* |

A row dated on `history_start` is inside the history: the duplicate check judges it.

Both kinds start deselected in `importMerge.ts`, are skipped by *select all* and *select visible*, and are left out of
the hand-over (`handOverRows`).

## 🧾 Represented without an account export {: #represented-without-account }

A Crédit Agricole securities file imported **without** the account export gives rows that fall on days LibreFolio
already holds with the account. The parse lists their indexes in `represented_indexes` (per file); a row's index in its
file is `MergedTx.sourceIndex`.

- They join the before-history rows, with their own tooltip.
- An info note counts the **operations** (`representedOperationCount`): the neutral legs that follow them are not
  counted, so the note and the ⏮ count can differ.

## 🔗 A row and its neutral leg

A securities row made without the account comes with a neutral cash leg: a deposit behind a purchase, a withdrawal
behind a sale. The parse names the pairs in `neutral_leg_of` (leg index → row index; JSON keys are strings, indexes are
per file).

- Both stay visible as two rows; `importNeutralLegs.ts` keeps their **selection** together: the checkbox, *select
  visible*, the count and the hand-over all treat the pair whole.
- A pair starts selected only when both rows would be: a leg the duplicate check keeps out takes its row with it.
- Changing a row's amount does not touch its leg.
- This is not `importPairs.ts`: that module shows the two legs of a currency conversion as **one** row.

## ⏸️ Why Import is off

When the **Import** button is off, the footer says why (`import-wizard-import-hint`, with a `data-reason` of
`unresolved`, `before-opening`, `empty` or `duplicates`). The reason `before-opening` holds when rows before the
opening exist and no other row can be ticked; rows before the history do not count in that test, so it holds even when
the rest is before the history.

## 🔢 Numbers in the review

Quantities and amounts in the review and duplicate tables use the compact helpers of `utils/currency`
(`formatCompactCurrencyAmountHtml`, `compactDecimalParts`): a long figure is shortened, and its exact value is in the
tooltip.

## 🔗 Related

- 🧱 **[Where the wizard's state lives](modules.md)**
- 🧬 **[Duplicates](duplicates.md)** — the check that judges a row on `history_start`.
