---
title: "Changing a linked row: saved rows cannot break a link, new rows ask at once in one window"
category: decision
status: resolved
date: 2026-12-04
tags: [transactions, bulk-editor, linked-charges, ux, dialogs, confirm-modal, issue-25]
related: [decisions/linked-charges-child-to-parent, concepts/bulk-queue-matches-the-grid, decisions/batch-only-split-promote, decisions/server-driven-type-rules, sources/project66-linked-charges-2026-11]
---

# Decision: a linked row never breaks its link silently

## Context

The service refuses any batch that would leave a link invalid (other broker, other asset, a type out of its role:
[[decisions/linked-charges-child-to-parent]] §4). Until 01/12/2026 the bulk editor let some of those changes through
and showed only the service's red signal at «Save All». The case that started it (testlist, TL-12): a **new** FEE
linked to a saved trade, retyped as a DEPOSIT. With an asset it opened the broker/asset window with the wrong reason;
without one it opened nothing and the save failed.

The developer manual holds the principles table, the matrix of starting states (S1…M8) and the window anatomy
(`mkdocs_src/docs/developer/backend/transactions/linked_charges/`). This page keeps why each choice was made, and
what it replaced.

## Decisions, in the order they were taken

### Saved rows: broker and asset stay fixed; correct with Clone (D6b, developer, 16/11/2026)

A saved row's broker and asset were already fixed before 1.4 (#58): `TXUpdateItem` carries neither field (true on
`v1.3.0` too), and the form disables both. D6b asked what to do with an old charge saved **without** an asset that
the user wants under a trade: (a) refuse the link, (b) give it the parent's asset when linked, (c) link it without an
asset. The consultant proposed (b). The developer chose (a), on the ground that broker and asset of a saved row do not
change: the user corrects with Clone, no retroactive clean-up, and a suggester maybe later without counting on it.
Consequences:

- Rule 3 holds with no exception: a charge has its parent's asset. The fix for an old assetless charge is Clone with
  the trade's asset, link the copy, delete the original; the pickers offer only charges with the parent's asset, and
  «Link» is off with its reason for one without.
- A saved row changes type only inside its swap group (BUY↔SELL, DEPOSIT↔WITHDRAWAL, DIVIDEND↔INTEREST, FEE↔TAX),
  and each group sits wholly on one side of the roles. A backend test (`TX-S-112`, `TestSwapGroupsKeepTheChargeRole`)
  fails the day a new swap group mixes a parent type and a charge type.
- So **no field change of a saved row can break a link** (principle P1). The only gesture that can is a promote into
  a pair, which is off with its reason (P6).

### An all-new group moves together (P-30, developer, 24/11/2026)

The consultant had proposed a narrow rule: only untouched copies from «Clone» follow their copied parent's new asset.
The developer replaced it the same day with a wider one: while parent and charges are all still unsaved, broker and
asset are synchronised (`newGroupOf`, `syncNewGroup` in `bulkCharges.ts`). It solves the clone case and the case of rows
created clean whose asset turns out wrong with one rule. Asked one way (change it on the parent only, read-only on
the charges — the consultant's recommendation) or both ways, the developer chose **both ways**, at least while they
are all new, and a warning when one row is already saved. The date never moves (rule 4: a commission can be booked
another day). The sync is a workspace convenience: every row still leaves with explicit values, and the service sees
an ordinary batch — rule 5, «no magic», holds for saved rows and the service.

A group with a saved row does not sync. At first it kept only the red signal at save time; D-26 (option A, recommended
by lane and coordinator, taken by the developer on 25/11, lot TL-12) turned that into a window that names the saved
rows before the change applies.

### The six principles (developer, 01/12/2026: «mi tornano tutti, li approvo»)

P1 saved rows never break a link; P2 new rows are free; P3 the link follows only when it can; **P4 when it cannot, ask
at once, in one window**, at the moment of the change, never at save time; P5 the choices depend on the other end
(saved: Cancel · Unlink; new: also Delete); P6 a gesture that is not a field stays off with its reason. P4 and P6
coexist because they are two moments: a button can be turned off before it is pressed; a field has already changed
when the program notices, so it can only ask.

Three questions closed the same day; the developer agreed with the consultant's recommendation on each:

1. «Delete the parent» from a charge's window only when this is the parent's **only** charge — otherwise it would
   decide the other charges' fate; the user deletes the parent from its own row, whose panel asks.
2. A new parent turning into a type without charges, with new and saved charges mixed: Cancel · Unlink only.
3. A new charge whose new parent also has saved charges (C7): a window instead of the signal (lot TL-16).

**A saved row never leaves the batch from a side window.** A new row was never saved, so dropping it removes nothing
from the ledger; a saved row is deleted only through «Delete» and its own panel.

### The look of the windows (developer, 04/12/2026, lots DLG-1…6)

Of six questions on the mock, the developer took every recommendation, plus three changes of their own:

- «After» is one sentence per button, not the group redrawn (about 130 px less on a phone).
- The three selection-bar panels use the same compact list as the form's windows, not a table: one visual language,
  no sideways scroll on a phone (design-system rule 14: «The group» is a list).
- When «Delete…» is missing a small line says why (before, the button vanished unexplained).
- Window 2 has one sentence for its three shapes; «Unlink» carries its icon everywhere; button order kept.
- Developer's own: **the group tree always**, in every window (change a parent → see its charges; change a charge →
  see the whole tree, this row marked); three buttons **stack in a column** when they do not fit; on every row the
  data together and the badges together, two font sizes at every width.

The column rule is «fit or not», never a screen width (`buttonsFit.ts`): the same three labels fit in English and not
in French. The column order (Cancel, Unlink, Delete…) is applied in the DOM, never with CSS `order`, so Tab follows
what is seen.

**The view follows the data, the buttons do not.** What a window draws is derived live (a saved parent's other
charges may arrive after it opens); what its buttons send is fixed when it opens. A late read can change the picture,
never the choice.

## Smaller choices on the way

- **A disabled action explains itself on touch** (consultant, 19/11): not native `disabled` (its `title` never shows on
  a tap) but `aria-disabled` with the shared `Tooltip`, as an existing heatmap did. Toast or inline line rejected as
  new UI.
- **Unlink keeps the values shown at that moment** (the consultant's reading of P-30, 24/11): a freed charge does not go back to its
  pre-link values. When the freed charge's new parent row has no «before» (a row added with «+ Add row»), the form
  sends `_parent_before` so it still keeps them (coordinator, TL-15b).
- **«Delete…» unlinks first, then deletes** (`_parent_unlink` + `_parent_delete`): deleting a new parent takes its
  followers along, including the charge being changed.
- **A → B, Unlink, then B → A** still unlinks the saved sibling (developer, 09/12: leave it): the user confirmed it in
  the window, and the bulk editor's Cancel undoes everything not saved.

## Consequences

- The service's refusals stay the guard for API clients, stale tabs and bugs; the UI tries to make each one
  unreachable (rules page of the developer manual).
- Correcting type, broker or asset of a saved linked row is always Clone + delete; the bulk editor's clone keeps the
  structure ([[concepts/bulk-queue-matches-the-grid]]).

## Links

- [[decisions/linked-charges-child-to-parent]] — §5 summarises this page in one paragraph
- [[concepts/bulk-queue-matches-the-grid]] — how the workspace keeps pending links honest
- [[sources/project66-linked-charges-2026-11]]
- Commits: `3445399b3` (TL-3b group sync), `08ab61d43` (TL-15 role-break window), `728613583` + `6a2112c36` (TL-16),
  `32fbf0595` … `a767ae758` (DLG-1…6), `4c90d918a` (`buttonsFit`)

## Source files

| Role | Path |
|------|------|
| Group sync, unlink, clone wiring | `frontend/src/lib/features/transactions/bulk/bulkCharges.ts` |
| The windows (`roleBreak`, `changeContext`) | `frontend/src/lib/features/transactions/form/TransactionFormModal.svelte` |
| Form model (`roleBreak`, `brokenSavedLinks`) | `frontend/src/lib/features/transactions/form/txCharges.ts` |
| Group tree rows | `frontend/src/lib/features/transactions/links/txGroupRows.ts` |
| Fit-or-column rule | `frontend/src/lib/actions/buttonsFit.ts` |
| Dialog frame | `frontend/src/lib/components/ui/modals/ConfirmModal.svelte` |
| Update schema (no broker, no asset) | `backend/app/schemas/transactions/transactions.py` |
| Developer manual, changes and windows | `mkdocs_src/docs/developer/backend/transactions/linked_charges/changes.md` |
