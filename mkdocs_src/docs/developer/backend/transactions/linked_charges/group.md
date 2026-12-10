# 🌳 The Group in a Window

Every linked-charges window draws the whole group a choice touches: the parent, its charges, and badges on each row.
This page says where the form learns the group and how one tree is drawn. Part of [Linked Charges](index.md).

## 👥 Where the group comes from {: #group-data }

The form edits one row, the group spans several, so the form must learn the rest of it. Each case has one source:

| The other end | Source |
|---|---|
| A new parent of the workspace (this row is a charge under it) | The workspace hands it with the row: `_newParent` (`newParentOf` → `handedNewParent`): the parent's key, name and values, and every other charge still linked to it (`charges`). Its `otherCharges` (does «Delete» apply) and `savedSiblings` (C7) follow from that one list |
| A saved parent (the row came linked to it, or it was picked in this opening) | The form reads its other charges (`GET /transactions?parent_ids=…`), joined with the workspace's say (below) |
| The charges of this row (it is a parent) | The section's drafts (`_charges`, `chargeDraftsFor`), each named by the workspace (`namedDrafts`, `ChargeDraft.ref`) |

**The saved parent's read** has two slots, each with its own request counter.

- `saved` is read at opening, for the parent the row arrives with.
- `picked` is read at the pick, and is valid only while that parent is still the one picked.
- The parent itself is read separately (`ids`), so either read can fail alone.
- The reads run only in the workspace's form of a new row (`groupReads`), the only form whose windows draw the group.
  Elsewhere the form reads nothing it would not show.

**The workspace's say on a saved group** (`bulkSavedGroup` → `formSavedGroup` → `savedGroupInBulk`, joined by
`mergeSavedGroup`). The workspace is a place of changes not saved yet, and the window shows what will be saved.

- A row the workspace holds is the workspace's: drawn with its values where it is still linked.
- It is left out where it is «del», unlinked or linked elsewhere.
- Charges linked to that parent only in the workspace are added after the server's.

**Naming the rows.**

- A saved row is `#id`.
- A new row of the workspace is its grid label, «row 2» (`txRowRef` with `transactions.bulk.rowRef`). `bulkRowRef`
  reads `visualRowLabels`, which do not depend on the grid's filters.
- The row being edited receives its name (`_rowRef`) only when it has a real one, a saved id or a grid label.
- A row of «+ Add row» has none: «The change» shows no badge, the sentences say «this row», and its row in the tree
  reads «new».
- The word «new» is never passed as a name, because the windows would print it as one. A charge typed in the form
  itself (`new-<n>`) is no row of the workspace, so it reads «new» too.

**The amounts.** Every tree uses one format: `formatCurrencyAmountPlain(amount, code, {showSign: true, sensitivity:
'personal'})`, signed, and masked as a personal figure under privacy (the sign and the currency stay).

- The form's drafts hold magnitudes, as every amount field of the form does. Before they are drawn they are signed by
  their type's rule (`draftTx` → `buildSignedCash` with the type's `cashSign`).
- The workspace's rows arrive already signed as the ledger holds them (`panelItem`).
- A fee therefore reads negative in every window, whatever the row's origin. A row without an amount shows «—».

!!! example "A fee of 2.00 EUR"

    Typed in the form as *2.00*, the fee is held as a magnitude and drawn as **−2.00 EUR**. The same fee read from
    the workspace arrives as −2.00 and is drawn the same way.

## 🌳 The group tree {: #group-tree }

`links/` holds the pieces every linked-charges window shares, the form's two and the selection bar's three panels.

- **`txGroupRows.ts`**, pure, decides the rows: their order, role and badges. Rows are grouped by object, never by id,
  because two new rows both have id 0. One function per window: `roleBreakTree` (window 1), `savedLinksTree`
  (window 2), `linkTrees`, `unlinkTrees`, and `groupTrees` with `deleteBadges` for the panels.
- **`TxGroupTree.svelte`** draws one tree as a list, the same shape at every width, never panning sideways.
    - Each row has the data (an «↳» for an indented charge, the type's logo and name, the amount at the right).
    - Then its badges: the reference (`#1042`, «row 2»), then «this row», «selected» and «already saved» when they
      hold.
    - A row whose type is not known yet, a saved parent still being read, draws no logo and no name.
    - `flat` draws every row at one level; `boxed` drops the frame for a tree inside a coloured box.
- **`TxChangeBlock.svelte`** draws «The change» ([What a window shows](windows.md#window-anatomy)).

**Test ids.**

- `tx-group-tree`, with `data-part` `before` \| `after`.
- `tx-group-row`, with `data-tx-id` for a saved row or `data-row-ref` (its name) for a new one.
- `data-row-key` when the caller gives a key. The form's windows pass the row's key in the form: `op-<tempId>`,
  `saved-<id>`, `new-<n>`.
- `data-role` (`parent` \| `charge`), `data-indent`, and `data-current`, `data-saved`, `data-selected`,
  `data-affected` only when they hold.
- `tx-group-badge`, with `data-badge` (`ref`, `current`, `selected`, `saved`).
