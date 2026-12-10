# ✂️ Split, Promote and Promote Suggestions

**Split** breaks a linked pair into two rows; **promote** (the UI's *Merge*) joins two rows into a pair. Both work on
the `PendingOp` rows of the workspace ([Pending Operations](pending-ops.md)); the backend's rules are in
[Backend Split & Promote](../../../backend/transactions/split_promote.md).

```mermaid
flowchart LR
    P[Paired row] -- Split pair --> S{Pair is}
    S -- merged here, unsaved --> U[undoPendingPromote]
    S -- saved --> Q[pendingSplits]
    S -- new --> L[SPLIT_TYPE_MAP, locally]
    R[Two rows] -- Merge --> M{Rows are}
    M -- two saved --> PP[pendingPromotes id_a, id_b]
    M -- two new --> LU[shared link_uuid]
    M -- mixed --> PM[pendingPromotes id_a, link_uuid_b]
```

---

## ✂️ Split

`handleSplitRow` breaks a linked pair (`TRANSFER`, `CASH_TRANSFER`, `FX_CONVERSION`) into two independent rows; nothing
is deleted.

- **A pair merged in the workspace, not saved yet** — an entry of `pendingPromotes`, two saved rows or a saved and a
  new one — is not split: its merge is undone, whichever row the pair shows (`undoPendingPromote`).
    - Each row takes its source type back: a saved row's from the store (`txStoreGet(txId).type`), a new row's from
      `promoteFromType`.
    - Quantity and cash go back to the sign convention (`magnitudeForRule()`, as `fieldsFromTx` reads them); the new
      row's `link_uuid` is cleared and both rows are visible.
    - The entry leaves `pendingPromotes`: the save sends neither the promote nor a split. The description and tags
      chosen for the merge stay. Two new rows merged are no such entry: they split as a **new** pair.
- **A saved pair** is queued in `pendingSplits` as `{id_a, id_b}`; the backend splits it at commit. Meanwhile the
  partner op loses `pairedWith` and becomes a visible row next to its former main row.
- **A new pair** is split locally: both ops lose their link and take the standalone types of `SPLIT_TYPE_MAP` (the
  client mirror of the backend's split rules, e.g. `WITHDRAWAL` and `DEPOSIT` for `FX_CONVERSION`).

### 🏷️ The type of a split half

`splitTypes.ts` holds the one computation, called by the Type cell, the Form, **Link**, the issue rows and the local
split of a new pair:

- `SPLIT_TYPE_MAP`, and `splitHalfType(originalType, fields)`: the sender — quantity for a `TRANSFER`, cash for the
  others, at or below zero — takes the first type.
- `postSplitType(op, pendingSplits)`: the type a half of a saved pair will have — the split's type for its side, or the
  type the user chose in its Form.

Each half keeps the pair's `fields.type` until its Form gives it its own. The Type cell («CASH_TRANSFER → DEPOSIT»),
the half's Form and **Link** (`bulkLinkSelection`'s `typeOf`) read `postSplitType`. So an untouched `DEPOSIT` or
`WITHDRAWAL` half accepts charges at once, linked in the same batch (the backend splits before it links), and its Type
cell shows the charges chip. A split `TRANSFER` gives two `ADJUSTMENT`, which are no parents.

The update of a split half names a type only when the user swapped it (`splitTypeToSend(op, pendingSplits, saved)`).
The backend splits first and gives the half the type of its **saved** side (`pair_sides`), then applies the update, so
`resolveOps` sends `postSplitType` only when it differs from that type. The side is read on the saved row, because
after a swap the draft holds the amount as its magnitude.

---

## 🔗 Promote

`executePromote` links two independent rows (e.g. a `WITHDRAWAL` and a `DEPOSIT`) into a pair of the matching type:
both ops take the target type and collapse into one paired row, the receiving op becoming the hidden partner
(`collapseIntoPaired`).

| Rows | Queued as | Note |
|---|---|---|
| Two **saved** | `pendingPromotes` `{id_a, id_b}` | The backend promotes at commit |
| Two **new** | a fresh shared `link_uuid` | No backend promote |
| **Mixed** (one saved, one new) | `pendingPromotes` `{id_a, link_uuid_b}` | The new row keeps its pre-promote type in `promoteFromType`: the backend derives the target from the two source types |

**Which row shows.** Before the type changes, every branch moves the sign into the values (`applySignRules()`, under
each row's own type rule), so a `WITHDRAWAL`'s cash turns negative: the target (`CASH_TRANSFER`, `FX_CONVERSION`) is
free-sign. `collapseIntoPaired` then shows the paying row, its cash negative, on the *From:* line of the pair's cells,
and the receiving one on *To:*.

For a merge with a saved row the save does not depend on that order. A saved row is not sent as an update
(`resolveOps()` skips the ids in `pendingPromotes`), and a new row is created under its source type
(`promoteFromType`), whose rule signs it again: `applySign()` is idempotent.

`e2e/transactions/tx-bulk-promote-split.spec.ts` pins both: a saved `WITHDRAWAL` merged with a new `DEPOSIT` shows the
withdrawal on *From:* (F1), its cash negative (F2); **Split pair** on a new `WITHDRAWAL` merged with a saved `DEPOSIT`
gives each row its type back, and the save creates the withdrawal alone, with no update and no promote (F3); G guards
two new rows, merged, split and saved as two creates.

---

## 🧩 Pairs and Linked Charges

- **Rows with linked charges** are never a side of a promote: the backend's `chargesBlockParentType` rule would refuse
  the save.
    - `rowsWithLinkedCharges` (`bulkCharges.ts`) gives the holders in one pass: a charge linked under the row, or a saved
      charge of it the workspace does not hold yet (`charges_count` minus that row's saved charges present anywhere in
      `ops`). A charge moved away with **Link** frees the row it left; a charge «del» or «unlink» frees it too.
    - `isSuggestable` and the standalone lists behind the banner leave them out, and `promote-suggest` never returns a
      saved candidate that is the parent of a charge.
    - `selectedForPromote` is `hidden`, `disabled` or `ok` (`PromoteSelection`). A pair that only a leg's charges
      forbid draws the button off with the reason (`aria-disabled`, `data-reason="hasCharges"`, the Tooltip
      `transactions.promote.chargesBlock`), as the Transactions page draws its `promote` action off
      (`data-disabled-reason="hasCharges"`) when a row has `charges_count > 0`.
    - `executePromote` refuses them as a defence (`tx.bulk.promote.refused.charges`), for a charge read that lands
      while `PromoteMergeModal` is open.
- **Leg of a pair.** `isPairLeg(op, ops)` (`bulkCharges.ts`) is the one predicate: the hidden half names the visible
  one (`pairedWith`), for a saved pair, a merge queued in `pendingPromotes` and two new rows merged alike. A saved pair
  split here is none.
    - `isUnderParent` reads it, so a charge never sits under a leg: after a merge the charge is a row of its own.
    - `keepUnlinkedFromUnfitParents` reads it: `resetRow` and a restore from «del» (`applyDelete`) keep a charge
      «unlink» when its parent is «del» or a leg, saved or pending.
    - The charge Form's **Link to a transaction…** reads it. Its picker reads the workspace too (66 PARENT-PICK,
      `bulkParentCandidates`), so it offers no leg, saved or new, and drops from the database's rows a saved leg
      paired only here. A payload that names one all the same (`_parent_link`, or `_parent_link_key` for a new row)
      is refused (`tx.bulk.charge.link.refused.paired`, the toast of the `paired` reason) and the charge's other
      values apply.
    - `bulkLinkSelection`'s `pairIdOf` and the parent Form's `related_transaction_id` keep their own lookup: they need
      the partner's id.
- **A half that a merge hides** leaves the grid's selection, so **Reset selected** never resets it alone.
- **Resets and queued merges.** A reset brings rows back as saved, and a queued merge is not saved.
    - `resetRows(tempIds)` (**Reset row** is `resetRows([tempId])`, **Reset selected** one call for the selection)
      first undoes every queued merge touching one of the rows (`undoPendingPromote`, the partner taken before the
      undo), then resets them. The order of the selection never changes the outcome.
    - A split queued in `pendingSplits` that touches one of the rows is undone the same way: the entry leaves the queue
      and both halves are reset, so the save never splits a pair the grid shows joined.
    - A charge linked to a half while the split was queued would now hang under a leg: `keepUnlinkedFromUnfitParents`
      also looks at the reset rows' charges and undoes the link with `unlinkCharge`, with the `paired` toast.
      **Undo split** does the same for its two halves' charges (`tx.bulk.undo-split.charge.kept-unlinked`).
    - **Reset all** undoes every queued merge before it renames the rows, and empties `pendingPromotes` beside
      `pendingSplits`.

---

## 💡 Promote suggestions {: #promote-suggestions }

The workspace looks for the two halves of a transfer or an exchange and offers to promote them
(`TransactionBulkModal.svelte`, with the pure helpers of `lib/features/transactions/bulk/promoteSuggest.ts`).

### 🟩 The green banner

`promote-suggest-banner` lists `bannerSuggestions`: pairs of standalone rows both in the workspace — two new, two
saved, or a new and a saved one (`mixedPromotePairs`). It shows the first five. A pair qualifies when:

- the two dates are at most *Max Δ days* apart (`maxDeltaDays`, 0–14);
- `findPromoteMatch` finds a rule on the context `buildPromoteCtx` reads from the two rows: broker, currency, asset and
  quantity constraints hold, and the target type accepts the rows' event links (`eventA`/`eventB`, each row's
  `asset_event_id`). No promote target accepts one, so a row linked to an asset event (an `ADJUSTMENT` linked to a
  split) is never offered;
- the two sides cancel exactly: a cash transfer's amounts (`cashAmountsCancel`), an asset transfer's quantities of one
  asset (`assetQuantitiesCancel`, in `promoteSuggest.ts`).

Both cancel helpers give each value the sign its type implies, then compare the decimal strings exactly, as the backend
compares `Decimal`s. A relative tolerance of 1e-9 would let a one-cent difference through above about 10 million: a
pair the backend refuses.

**Who pays.** `promotePairOrder` (`promoteHelpers.ts`) picks the paying row: the one whose cash, signed by its type
(`buildSignedCash`, its sign read exactly by `exactDecimalSign`), is negative. A `WITHDRAWAL` pays whether the
workspace holds its cash as a magnitude or signed; a row without cash, or whose amount is no plain decimal, never pays.
Five readers share that answer:

| Reader | Uses the paying row for |
|---|---|
| The banner | its order: the paying row first when the other receives (`swapped`) |
| The implied rate of an exchange | `from` → `to`, `to` ÷ `from` in `computeFxConversionInfo` |
| The market rate it is compared with | fetched in the same direction on the paying row's date (the `fxMarketCache` effect) |
| **Merge all** | the `left` of *All left* (`mergeAllSuggestions`) |
| The **Merge** dialog | that row first, its text first in the combined description (`triggerPromoteFromSuggestion`; `executePromote` still gets the rows in the suggestion's order) |

`executePromote` asks `findPromoteMatch` again before it promotes, so its refusals hold for every promote: **Merge**,
**Merge all**, and the selection toolbar's promote button (`selectedForPromote`, `promote-toolbar-confirm`), which also
asks `cashAmountsCancel` of a cash transfer and `assetQuantitiesCancel` of an asset transfer.

### 💡 The 💡 button: saved candidates

The 💡 button (`tx-bulk-suggest-import`, and the row action `suggest`) lists `importableSuggestions`: saved
transactions that `POST /transactions/promote-suggest` proposes as the other half of a row and that are not in the
workspace yet. It opens `TransactionPickerModal` on them; once one is added, the banner offers the pair.

- **Inputs.** The search runs debounced on the standalone saved rows and on the new rows that have a type, a broker, a
  date and an amount or a quantity, asked about under a negative id (`newRowSuggestId`).
- **Window.** The slider's value (`maxDeltaDays`) goes as `tolerance_days`; the backend searches each row's date ±
  that many days, so 0 means the same day only. The window is part of the search key: moving the slider starts a new
  debounced search. A row dated at the calendar's edge (0001-01-01, 9999-12-31) gets its window cut there
  (`shift_date()`) and finds nothing.
- **Event links.** Each input carries the row's `asset_event_id` (`TXPromoteSuggestInput`, `null` or `0` = not
  linked). For a linked row the backend skips every rule whose target refuses the link — today all of them, so the
  list is empty — and never returns a saved row linked to an event as a candidate for such a rule.

### 🔀 Merge and Merge all

**Merge** (`promote-suggest-link-<idx>`) promotes one pair: `executePromote` at once, or `PromoteMergeModal` first
when the rows differ in description or tags, showing them in the banner's order (`promotePairOrder`).

- Where the descriptions differ, the dialog counts the merged one under its textarea (`promote-merge-desc-counter`,
  `data-state` `ok` or `over`), in code points as Python's `len()` counts them (`textLength()` and
  `TX_DESCRIPTION_MAX_LENGTH`, 500, in `promoteHelpers.ts`).
- Past 500 (500 itself fits) the textarea is `aria-invalid`, a message names the limit (`promote-merge-desc-too-long`)
  and **Confirm promotion** (`promote-merge-confirm`) is disabled: the backend would refuse the merged notes with
  `string_too_long`.

**Merge all (N)** (`promote-suggest-merge-all`, when `mergeAllPairs` holds more than one pair) opens
`PromoteAllModal.svelte` (`promote-all-modal`). It asks one `PromoteAllStrategy` for every pair, `merge` preselected at
each opening:

| Strategy | Button | Description and tags |
|---|---|---|
| `left` | *All left* | the row the banner lists first |
| `right` | *All right* | the other row |
| `merge` | *Combine* | `mergeStrings` of the descriptions, `mergeTagSets` of the tags (`PromoteMergeModal`'s default) |

- `mergeAllPairs` is the banner's pairs in order (all of them, not only the five shown), without any pair sharing a row
  with an earlier one: a row is merged once. *N*, and the count the dialog shows, is `mergeAllPairs.length`.
- `mergeAllSuggestions` walks `mergeAllPairs`. It skips a pair whose rows match no rule, or with a row already
  merged (`isPaired`), and passes `executePromote` what `resolvePromoteAllFields(strategy, left, right)`
  (`promoteHelpers.ts`) returns: `{}` when the rows agree on description and tags, else the chosen side's values or
  both combined.
- With `merge`, a pair whose combined description would pass 500 characters gets `null`: it stays unpromoted, for
  **Merge** and its dialog, never saved with one side's notes only. After the walk, `notify()` counts those pairs in a
  warning toast (`transactions.promote.mergeAllLeftTooLong`) and the app event
  `tx.bulk.promote-all.left-for-manual-merge`, detail `{pairs}`.

### 🚦 The save gate

`requestCommit` first counts the suggestions nobody looked at (`unseenSuggestionCount`): the 💡 candidates until the
picker has been opened once (`suggestPickerSeen`), and the banner's pairs until a click lands anywhere in the banner
(`promoteBannerSeen`, an `onclickcapture`).

- With any left, **Save All** opens *Suggestions you have not looked at* (`tx-bulk-unseen-suggestions`) instead of
  saving.
- **Save anyway** marks both as seen and goes on to the
  [warnings gate](validation-commit.md#validation-resolution-lifecycle) (`requestCommitPastSuggestions`).
- **Show the suggestions** — and closing the dialog — opens the picker when it was never opened and has candidates;
  otherwise it marks the banner as seen and scrolls it into view.
- Both flags reset only when the workspace opens again.

### 🧪 Tests

| Test | Pins |
|---|---|
| `PromoteAllModal.test.ts` (Vitest, jsdom) | the three answers, *Combine* by default at every opening, cancelling |
| `e2e/transactions/tx-import-scalable-transfers.spec.ts` | two Scalable exports: the banner's **Merge** (S1), the 💡 and a new + saved pair (S2), the save gate (S3), **Merge all** (S4) |
| `promoteHelpers.test.ts` | the 500-character limit: `textLength()`, `resolvePromoteAllFields()` |
| `PromoteMergeModal.test.ts` | the counter and the disabled confirmation |
| `e2e/transactions/tx-bulk-promote-cost-basis.spec.ts` | PC7: **Merge all** merges the pair that fits and leaves the one past it, with the toast and the app event |
