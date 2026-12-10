# 💸 Linked Charges

A **charge** is a FEE or a TAX. It can say which transaction it was paid for, its **parent**, and it stays a
transaction of its own. This page is the map of the whole subsystem. It covers the link, the rules the service
enforces, what happens when a linked row changes before it is saved, the windows that ask the user and the group they
draw, and the selection bar's flows. For each choice it also gives the reason and what follows from it.

The mechanics live on other pages, and this one links to them instead of repeating them:

| Topic | Page |
|---|---|
| The ordered rule table, the batch fields, the reads (`charges_count`, `parent_ids`, `without_parent`) | [Transaction Service, «Linked Charges»](service.md#linked-charges) |
| The column and its foreign key | [Brokers & Transactions schema](../../architecture/database/brokers_transactions.md) |
| Where a linked charge's cost lands in the lots | [FIFO Lot Engine](fifo_lot_engine.md) (section «FEE / TAX») |
| The form's section, its pickers and what it hands the workspace (`_charges`, `_parent_unlink`, `_parent_delete`, `_sibling_unlink`) | [Transaction Form, «Linked charges»](../../frontend/components/features/transaction-form.md#linked-charges) |
| The charges as operations of the bulk workspace (`chargeOf`, `parentUnlink`, `followsParent`) | [Transaction Staging State](../../frontend/state/transaction-draft.md#workspace-intent) |
| The import's review table | [Import Wizard, «linked charges»](../../frontend/components/features/import-wizard.md#review-linked-charges) |
| What the user sees | [User manual, Transactions](../../../user/transactions/index.md) (section «Linked charges») |

## 📂 Source files

| File | Role |
|---|---|
| `backend/app/services/transactions/charges.py` | The one module that reads and writes the link: the rules, the batch stage `link_charges`, the reads |
| `backend/app/schemas/transactions/type_metadata.py` | `charge_role` per type, `charge_types()`, `charge_parent_types()`, `SWAP_GROUPS` |
| `backend/app/schemas/transactions/batch.py` | The refusal codes (`TXValidationCode`) |
| `backend/app/schemas/transactions/transactions.py` | `ref`, `parent_ref`, `parent_transaction_id` on creates and updates; the parse-level refusals |
| `backend/app/services/transactions/promotion.py` | Promote suggestions skip rows that have charges |
| `frontend/src/lib/features/transactions/chargeLinkRules.ts` | The selection bar's rules: `linkSelection`, `isUnlinkable`, `deletePlan`, `deleteIntent` |
| `frontend/src/lib/features/transactions/chargesLinkFlow.svelte.ts`, `chargesUnlinkFlow.svelte.ts`, `chargesDeleteFlow.svelte.ts` | The three selection bar flows |
| `frontend/src/lib/features/transactions/TxChargesActionModal.svelte` | The panel of those flows (`link`, `unlink`, `deleteParent`) |
| `frontend/src/lib/features/transactions/links/txGroupRows.ts` | The rows of «The group», pure: `groupTrees`, `linkTrees`, `deleteBadges`, `roleBreakTree`, `savedLinksTree`, `unlinkTrees` |
| `frontend/src/lib/features/transactions/links/TxGroupTree.svelte` | One group drawn as a tree: the parent, its charges indented, the badges |
| `frontend/src/lib/features/transactions/links/TxChangeBlock.svelte` | «The change» of the form's windows: a type, or a broker or asset, before → after |
| `frontend/src/lib/components/ui/modals/ConfirmModal.svelte` | The frame of the form's two windows: `lead`, `details`, `extraAction`, `confirmIcon` |
| `frontend/src/lib/actions/buttonsFit.ts` | Three buttons on one row when they fit, in a column when they do not (`fitsInRow`, `columnOrder`) |
| `frontend/src/lib/features/transactions/form/txCharges.ts` | The form's model: `ChargeDraft`, `buildChargesBatch`, `brokenSavedLinks`, `roleBreak`; the group the workspace hands over (`HandedNewParent`, `handedNewParent`, `mergeSavedGroup`) |
| `frontend/src/lib/features/transactions/form/TransactionFormModal.svelte` | The windows that ask before a link breaks (`changeContext`, `setType`) and what they draw (`buildRoleBreakView`, `buildSavedLinksView`, `roleBreakParentGroup`) |
| `frontend/src/lib/features/transactions/bulk/bulkCharges.ts` | The workspace's model: `unlinkCharge`, `newGroupOf`, `syncNewGroup`, `planBulkDelete`, `bulkLinkSelection`, `wireClonedRows`, `chargeDraftsFor`, `savedGroupInBulk` |
| `frontend/src/lib/features/transactions/bulk/TransactionBulkModal.svelte` | What the workspace hands the form about a group: `bulkRowRef`, `newParentOf`, `namedDrafts`, `formSavedGroup` |
| `frontend/src/lib/features/transactions/import/importChargeNames.ts` | The import's names (`ref`, `parent_ref`) renewed at each hand-over |
| `frontend/src/lib/features/portfolio-view/transactionsWriter.svelte.ts` | The selection bar shared by the broker's Transactions tab and the Dashboard |

---

## 🔗 The link {: #the-link }

`transactions.parent_transaction_id` points from a charge to its parent. It is a separate column from
`related_transaction_id`, which stays the link of the three pair types (TRANSFER, FX_CONVERSION, CASH_TRANSFER).

- **One way.** The parent holds nothing. To know a parent's charges you read them (`charge_ids_by_parent`,
  `charge_counts`, through the partial index `idx_transactions_parent`). `TXReadItem.charges_count` carries the count
  for the list.
- **Many charges, one parent.** A parent can have any number of charges, of both types.
- **Deferred foreign key** (`DEFERRABLE INITIALLY DEFERRED`), like the pairs. A batch that deletes a parent and its
  charges does not depend on their order.
- **Who is what** is a column of the type table, `charge_role`:

```mermaid
flowchart LR
    subgraph C["charge_role = charge"]
        FEE
        TAX
    end
    subgraph P["charge_role = parent"]
        BUY
        SELL
        DIVIDEND
        INTEREST
        DEPOSIT
        WITHDRAWAL
    end
    subgraph N["charge_role = None"]
        ADJUSTMENT
        REWARD
        PAIRS["TRANSFER · FX_CONVERSION · CASH_TRANSFER"]
    end
    C -- parent_transaction_id --> P
```

Because the role is one field per type, a type cannot be both a charge and a parent. So a chain (a charge of a charge)
cannot be expressed at all, and no code has to forbid it.

**What the link buys.** The lots engine allocates a charge linked to a BUY or SELL to the lots that trade opened and
closed, and a charge linked to a DIVIDEND or INTEREST to the lots that earned that income. It does this whatever the
charge's date. Without a link the engine pools the day's charges and spreads them over the day's operations. The
details, including the orphan cases, are on the [FIFO Lot Engine](fifo_lot_engine.md) page. The charge never enters the
lot's purchase cost: the cost basis is what was bought, and a linked charge goes into the lot's allocated fees or
taxes (`allocated_fees`, `allocated_taxes`), seen in the net figures. Every amount is only itself: the form shows the
total of a parent with its charges («Total charged» / «Net received») as a read-only sum per currency
(`form/txTradeAmount.ts`).

### 📦 How a batch writes it

`POST /transactions/validate` and `/commit` are the only entry points. A create can carry `ref`, a name of its row
inside the batch. A charge names its parent with `parent_ref` (a create of the same batch) or with
`parent_transaction_id` (a saved row), never both. The backend resolves the names after it inserts the rows, as it
does for `link_uuid`.

Example: a buy of 10 units for 1 000 EUR with a 5 EUR fee, saved at the same time, then changed in later batches.

| Gesture | What the client sends | What the service does |
|---|---|---|
| Add the buy and its fee | `creates: [BUY ref=r1, FEE parent_ref=r1]` | inserts both, resolves `r1`, checks the rules, writes the link |
| Add a tax to a saved buy #10 | `creates: [TAX parent_transaction_id=10]` | checks the rules, writes the link |
| Change the fee's amount | `updates: [{id: 11, cash: …}]` | an ordinary update; the link does not change |
| Unlink the fee | `updates: [{id: 11, parent_transaction_id: 0}]` | the fee stays, as a row of its own |
| Link a saved fee | `updates: [{id: 11, parent_transaction_id: 10}]` | checks the rules, writes the link |
| Delete the buy | `deletes: [10, 11]`, or `deletes: [10]` + `updates: [{id: 11, parent_transaction_id: 0}]` | accepts. `deletes: [10]` alone is refused (`chargesDeleteIncomplete`) |
| Delete only the fee | `deletes: [11]` | accepts: a charge can always be deleted alone |

An update can also carry `parent_ref`: a saved charge linked to a parent created in the same batch. This is the
form of a new parent that takes an existing charge.

---

## 📏 The eight rules of the service {: #the-eight-rules }

The service enforces these rules in `charges.py` and in nowhere else. The first four are about a single link. The
other four are about how a link behaves over time and inside a batch.

| # | Rule | Why | Enforced by |
|---|---|---|---|
| 1 | A charge is a FEE or a TAX; a parent is one of the six parent types | On BUY, SELL, DIVIDEND and INTEREST the link changes numbers: the lots engine allocates the charge to that trade's or income's lots. On DEPOSIT and WITHDRAWAL it only keeps things in order (the list, the form, deleting together): the lots read only charges with an asset (`financial_math/lots/economic_events.py`), so the fee of a bank transfer stays a cost of the broker. Pair legs and ADJUSTMENT are left out; adding a parent type is one line of the type table. The two lists share no type, so there are no chains | `charge_link_issue`: `chargeNotACharge`, `chargeParentTypeNotAllowed` |
| 2 | Same broker as the parent | The lots engine looks for a charge's parent among its own broker's rows. The rule lives in the service, not in the database (SQLite cannot compare two rows in a `CHECK`), so it can be relaxed later without a migration | `chargeBrokerMismatch` |
| 3 | Same asset as the parent; no asset when the parent has none | A linked charge lands on the parent's lots, which are lots of the parent's asset. A saved row's asset never changes, so a charge saved without an asset is not linked to a parent with one: the user clones it with the right asset, and nothing is corrected retroactively | `chargeAssetMissing`, `chargeAssetMismatch` |
| 4 | Date and currency are free | A commission can be booked the day after the trade, or in another currency. The service never judges them | nothing to check |
| 5 | **No magic**: changing a parent never changes its charges | The service never deletes, unlinks or rewrites a row it was not sent: the user's choice travels in the batch. A client that wants the charges to follow sends them in the same batch, each with its own values | nothing to check: `link_charges` never writes a charge it was not sent |
| 6 | A row that has charges and would stop being a parent is refused, with the list of its charges | The link would point at a row that can no longer have it. The user unlinks first; the service never unlinks on its own | `charges_parent_type_issue`: `chargesBlockParentType` |
| 7 | The rules are checked on the batch's **final** state, for every link it touches | A batch can split a pair and link to one of its legs, or unlink charges and delete their parent, in one go | `link_charges` runs after deletes, splits, updates, creates, promotes and pair links |
| 8 | A leg of a pair is neither a charge nor a parent | It is rule 6 read the other way: a row with charges is not promoted into a pair, and a leg of a pair takes no charge. `related_transaction_id` set decides, whatever the type, so pairs stored before the three pair types existed (two FEEs paired through the API, a DEPOSIT and a WITHDRAWAL) are covered too. The user splits the pair, then links | `row_is_paired`: `chargeRowIsPaired` |

Rule 6 in practice. Every type change an update allows stays inside a **swap group** (BUY↔SELL, DEPOSIT↔WITHDRAWAL,
DIVIDEND↔INTEREST, FEE↔TAX). Each group sits wholly on one side, so a type swap never takes a row out of its role.
The one gesture that can is a **promote**: a DEPOSIT or a WITHDRAWAL with charges turned into a leg of a cash transfer.
A backend test keeps the swap groups this way (`TX-S-112` in `test_transaction_schemas.py`): it fails the day a group
mixes two roles.

Splitting a pair and linking to one of its former legs in the same batch is allowed (rules 7 and 8).

---

## 🛡️ The refusals are the guard {: #refusals }

The frontend tries to make every refusal unreachable. It hides the gesture, turns it off with a reason, or asks in a
window first. But the **service is the authority**. An API client, a stale tab or a bug in a window still meets the
refusal, which comes back as a validation issue with its code and params. The issue sits on the operation that asked
for the link.

| Stage | Code | Params | What keeps the UI away from it |
|---|---|---|---|
| Parse (item schema) | `chargeParentTwice` | — | The clients send one way of naming the parent (`chargeParentFields` in the workspace) |
| Parse (item schema) | `chargeParentIdInvalid` | `parent_transaction_id` | The clients send a saved id, or `0` on an update to unlink |
| Batch names | `chargeRefDuplicate` | `ref` | The workspace uses each parent's `tempId` as its `ref`, which is unique |
| Batch names | `chargeParentRefNotFound` | `parentRef` | The workspace names only parents it creates in the same batch |
| Link | `chargeNotACharge` | `type` | The form's role-break window, when a new charge changes type ([below](#windows)) |
| Link | `chargeRowIsPaired` | `role` | «Link» off with the reason `paired`; `without_parent` leaves paired charges out of the picker; the parent picker offers no leg of a pair |
| Link | `chargeParentNotFound` | `parentId` | The pickers offer only rows the user can see. A row of a broker the user cannot view answers like a missing one, with the same params |
| Link | `chargeParentTypeNotAllowed` | `type` | The role-break window, when a new parent changes type |
| Link | `chargeBrokerMismatch` | `brokerId`, `parentBrokerId` | «Link» off (`otherBroker`); the all-new group follows; the window before a saved link breaks |
| Link | `chargeAssetMissing` | `parentAssetId` | «Link» off (`noAsset`); the pickers filter on the asset |
| Link | `chargeAssetMismatch` | `assetId`, `parentAssetId` | «Link» off (`otherAsset`); the group follows; the windows |
| Delete | `chargesDeleteIncomplete` | `id`, `chargeIds` | The delete panel asks «Keep the charges» or «Delete all» and puts the choice in the batch |
| Promote | `chargesBlockParentType` | `type`, `chargeIds` | Promote is off with the reason `hasCharges`, and the promote suggestions skip such rows (`promotion.py`) |

The order of the link checks is fixed (`charge_link_issue`, first violation wins). One consequence: a charge linked to
a leg of a CASH_TRANSFER is refused as `chargeParentTypeNotAllowed`, because the type check comes before the pair
check. So `chargeRowIsPaired` with `role: "parent"` needs a paired row whose type is a parent type, as in a DEPOSIT and
a WITHDRAWAL paired before CASH_TRANSFER existed; with `role: "charge"` it needs a paired FEE or TAX. A promote of a
row with charges is refused as `chargesBlockParentType`, never as `chargeRowIsPaired`.

!!! note "Where the UI is stricter than the service"

    The service accepts moving a linked charge to another parent in one update (`parent_transaction_id: n` on a
    charge that already has one). The selection bar's «Link» refuses it (`linked`: «unlink it first») and refuses two
    parents in one selection (`twoParents`). Moving a charge from the selection bar therefore takes two steps, Unlink
    then Link.

---

## 🧭 Changing a linked row: the six principles {: #principles }

A row in the bulk workspace is either **saved** (an `edit` operation) or **new** (a `create`). The service's rules
say what cannot exist. These principles say what the interface does when a change would make a link invalid, *before*
the service sees it.

| # | Principle | What follows |
|---|---|---|
| P1 | **A saved row never breaks a link by changing a field** | Its broker and asset cannot change: `TXUpdateItem` has neither field, and the form disables them (`rowSaved`, `brokerImmutable`). Its type changes only inside its swap group, and every group is on one side of the roles (`TX-S-112`). Date, currency and amount are free (rule 4) |
| P2 | **A new row is free** | It can take any type, broker and asset |
| P3 | **The link follows only when it can** | It follows when the broker or the asset changes and the other end is new too (the all-new group). It cannot follow when the other end is saved, or when the type changes and the row leaves its role |
| P4 | **When the link cannot follow, the program asks at once, in one window** | At the moment of the change, not at save time. The window shows the change, draws the whole group with the rows at the other end marked, says why, says what each choice does, and says the way out ([below](#window-anatomy)). «Cancel» restores the value of before |
| P5 | **The window's choices depend on the other end** | Other end saved: Cancel · Unlink. Other end new: Cancel · Unlink · Delete. A saved row never leaves the batch from a side window |
| P6 | **A gesture that is not a field stays off, with its reason** | «Promote pair» on a row with charges is off before the user presses it. A field, by contrast, has already changed when the program notices, so it can only ask |

```mermaid
flowchart TD
    A[A field of a linked row changes] --> B{Row saved?}
    B -- yes --> C[The form allows only changes that keep the link]
    B -- no, new --> D{What changes?}
    D -- date, currency, amount --> E[The link stays]
    D -- type, same role --> E
    D -- broker or asset --> F{Whole group new?}
    F -- yes --> G[The group follows, both ways]
    F -- no --> H[Window: the group, saved rows marked]
    D -- type, out of role --> I[Window: the link cannot stay]
    H --> J{Choice}
    I --> J
    J -- Cancel --> K[The value of before]
    J -- Unlink --> L[Rows of their own]
    J -- Delete, new rows only --> M[The new rows leave the batch]
```

### 🗺️ The matrix of starting states {: #matrix }

Every case below is what the code does. The ids in the first column are the names the cases had in the design.

**A saved row** (parent or charge, whatever the other end):

| # | Change | Outcome |
|---|---|---|
| S1 | Type inside its swap group | Allowed, the link stays (rule 6, P1) |
| S2 | Broker or asset | Not possible: the fields are disabled, and the update cannot carry them. Correct it with [Clone](#clone) |
| S3 | Date, currency, amount | Allowed, the link stays (rule 4) |
| S4 | «Promote pair» with charges | Off, with the reason `hasCharges` (P6) |
| S5 | «Delete» on a parent with charges | The delete panel ([below](#selection-bar)) |

**A new charge** (`roleBreak` and `changeContext` in the form, only in `create` mode):

| # | Change | Other end | Outcome |
|---|---|---|---|
| C1 | FEE ↔ TAX | any | The link stays |
| C2 | Date, currency, amount | any | The link stays |
| C3 | A type that is not a charge, pair types included | new parent, this is its only linked charge | «This link cannot stay»: Cancel · Unlink · Delete the parent |
| C3b | as C3 | new parent with other linked charges | Cancel · Unlink |
| C4 | as C3 | saved parent, or one picked in this opening | Cancel · Unlink |
| C5 | Broker or asset | all-new group | The group follows ([below](#all-new-group)) |
| C6 | Broker or asset | saved parent | «Unlink a saved transaction?», the saved parent marked in the group: Cancel · Unlink |
| C7 | Broker or asset | new parent with a saved charge beside this one | The same window, the saved sibling marked. Unlink: it leaves the group, the parent and the new charges follow |
| C8 | An asset | new parent whose type has none (DEPOSIT, WITHDRAWAL) | «This link cannot stay», reason «no asset»: Cancel · Unlink · Delete the parent when this is its only charge |

**A new parent:**

| # | Change | Its charges | Outcome |
|---|---|---|---|
| M1 | Another parent type | any | The link stays |
| M2 | Date, currency, amount | any | The link stays (charges written in its form take the new date) |
| M3 | Broker or asset | all new | The group follows |
| M4 | Broker or asset, or a parent type without an asset | at least one saved | «Unlink a saved transaction?», the saved ones marked (for a type, «The change» shows the two types). Unlink: they leave, the new ones follow |
| M5 | A parent type without an asset (BUY → DEPOSIT) | all new | No window: the new charges lose the asset with the parent (`syncNewGroup`, rule 3) |
| M6 | A type that cannot have charges (FEE, TAX, ADJUSTMENT, REWARD, a pair type) | all new | «This link cannot stay»: Cancel · Unlink · «Delete the fee» or «Delete the charges (N)» |
| M7 | as M6 | at least one saved, or one picked in this opening | Cancel · Unlink |
| M8 | «Promote pair» with charges | any | Off, with the reason (P6) |

**The import**, before the workspace. The wizard's corrections step can change a row's type. The workspace then
links an imported charge only when its own «Link» rule accepts the pair (`linkImportedCharges` →
`bulkLinkSelection`). Otherwise the charge arrives as a row of its own, without a warning. There the rows do not exist
yet and the link was never made, so the principles start at the workspace.

---

## 🧩 The all-new group {: #all-new-group }

A **group** is a parent with the charges linked under it in the workspace. When every row of the group is new
(`newGroupOf`), broker and asset are **synchronised both ways** before saving (`syncNewGroup`). Change them on the
parent or on any charge, and the whole group takes the new value. The form shows a line under the broker that says so.

- **Who counts.** The rows that will still be linked at save time, including those in a folded group or hidden by a
  filter. A charge marked «unlink», or a saved one marked «del», does not count. A group with fewer than two rows, or
  whose parent is a leg of a pair, is no group.
- **It propagates changes, it does not straighten.** Only a field that changed moves. A group that already disagrees
  stays flagged until the user rewrites broker or asset on one of its rows.
- **The asset** moves only when it is not empty and the parent's type takes one, and only onto rows whose type takes
  one. One exception: a parent whose new type has no asset drops it with its charges (M5).
- **The date never moves** (rule 4). The one exception is a charge written in its parent's form (`followsParent`),
  which takes the parent's broker, asset and date in one direction.
- **The group changes kind when its members change.** Link a saved charge to a new parent: no sync. Unlink it: the
  group is all new again.
- **Unlink** frees a charge with the broker, asset and date it shows at that moment. It does not go back to the values
  it had before it was linked.

**Why a saved row never moves them.** A saved row's broker and asset are fixed (`TXUpdateItem` has neither field), and
the service never cascades a change from a parent to its charges (rule 5, «no magic»). The sync is therefore a
convenience of the workspace before saving. Each row still leaves with its own explicit values, and the service sees
an ordinary batch. As soon as one row of the group is saved, a change that the saved row cannot follow becomes a
question (P4) instead of a silent move.

---

## 🪟 The windows {: #windows }

All the windows live in the transaction form opened from the bulk workspace. Outside the workspace the form is
read-only, so these questions never arise there. Nothing they decide is applied before the form's «Apply», and nothing
is saved before «Save All». One thing shows earlier: while the form is open, the workspace already shows the new rows
that «Delete…» will remove on «Apply» with the status of a deleted row (`deletePreview` → `onDeletePreview`, a preview
only: closing the form clears it). So the user sees what goes before confirming the form.

| Window | Opens when | Choices |
|---|---|---|
| **1.** «This link cannot stay» (`tx-form-role-break`, `data-case` `charge` \| `parent` and `data-reason` `type` \| `no-asset` on its header) | A new row's type takes it out of its role (C3, C4, M6, M7), or a new charge gets an asset under a parent that has none (C8) | Cancel · Unlink · Delete…, the last only when everything at the other end is new |
| **2.** «Unlink a saved transaction?» (`tx-form-unlink-saved`, `data-shape` `parent` \| `charge` \| `sibling` on its header) | A new row's broker or asset changes, by hand or through a type that drops the asset, and the other end of a link not saved yet is a saved row: the saved charges under a new parent (M4, shape `parent`), the saved parent of a new charge (C6, `charge`), saved siblings beside a new charge (C7, `sibling`) | Cancel · Unlink. It also says the way out: clone the saved rows with the new values and delete the originals |

If one change both leaves the role and drops the asset, only «This link cannot stay» opens, with the role's reason.

```mermaid
flowchart LR
    W["This link cannot stay"] --> X[Cancel]
    W --> Y[Unlink]
    W --> Z["Delete… (other end all new)"]
    X --> X1[Type or asset back as before]
    Y --> Y1["The change applies, the link goes, freed rows keep the values they showed"]
    Z --> Z1["The change applies, the new rows at the other end leave the batch"]
```

**Why «Delete» only for new rows.** A new row was never saved: dropping it removes nothing from the ledger. A saved
row is deleted only through «Delete», with its own panel that asks about its charges, never as a side effect of
changing a field of another row (P5). So when the other end is saved, the choices are Cancel and Unlink.

**The finer points of «Delete».**

- **From a charge's form**, «Delete the parent» appears only when this is the parent's **only** linked charge
  (`_newParent.otherCharges === 0`). With other charges, deleting the parent would decide their fate too, so the window
  offers Cancel and Unlink, and the user deletes the parent from its own row, where the panel asks about the charges.
- **It unlinks first, then deletes** (`_parent_unlink` + `_parent_delete`). Otherwise the charge being changed would
  leave with its parent: deleting a new parent takes along the new charges that follow it (`followsParent`) and the
  untouched copies «Clone» brought. Unlinking first keeps the row the user is editing.
- **Rows picked in this opening** (a parent chosen with the picker, or a workspace row picked into the parent's
  section) are never deleted from the window: they were not this form's to create, so the window only unlinks them.
- **The button names what it deletes**, with the other row's type: «Delete the buy», «Delete the fee», «Delete the
  charges (2)». When the row being changed takes the same type as the other row, the row reference is added («Delete
  the buy (row 1)»), otherwise the button would not say which of the two. One ICU `select` per language on the type.

### 🧱 What a window shows {: #window-anatomy }

Both windows are a `ConfirmModal`, 28rem wide (`max-w-md`), with the standard ✕ (`CloseButton`). They read top to
bottom in the same order: what the user did, the group it touches, what each button does. The reason: a choice about
a link is a choice about a group, and the user can only judge what «Unlink» leaves behind when the whole group is in
front of them.

1. **«The change»** (`TxChangeBlock`, passed as the modal's `lead`, `tx-link-change`). The row's name sits beside the
   label as a badge when the row has one. A type change shows the two types, logo and name, with an arrow
   (`data-kind="type"`). A broker or asset change shows the row's type, then the field with the value before and, under
   it, the new one (`data-kind="field"`, `data-field`, `data-from`, `data-to`); an absent value reads «none». A type
   change that drops the asset (M4) shows the two types, because that is what the user did.
2. **The sentence.** Window 1 says why the link cannot stay (`roleBreak.chargeMessage`, `parentMessage`,
   `noAssetMessage`). Window 2 says that a saved transaction keeps its broker and asset (`savedLinks.keep`).
3. **«The group»** (`tx-link-group`, a `TxGroupTree`, [below](#group-tree)): the parent first, its charges indented
   under it. The row being changed carries «this row»; the rows at the other end of the link carry `data-affected`;
   saved rows carry «already saved», because in the workspace new and saved rows mix. When the other charges of a saved
   parent could not be read, a line says so (`tx-link-load-failed`) and the tree shows the rows it has.
4. **«After»** (`tx-link-after`): one line per button, saying what it does.
    - Window 1: `tx-link-after-unlink` and, when «Delete…» is offered, `tx-link-after-delete` (`roleBreak.after.*`).
    - Window 2: one line for «Unlink». Either who leaves the group and stays as it is, then who follows the change
      (`tx-link-after-leave`, `tx-link-after-follow`), or, when a new charge leaves its saved parent, this row leaving
      alone while the group stays (`tx-link-after-selfLeaves`).
5. **The last line.** Window 1 says why «Delete…» is missing, when it is (`tx-link-why`: the parent is saved, it has
   other charges, a charge is saved, or a charge was picked in this opening). Window 2 gives the way out
   (`tx-form-unlink-saved-way-out`).

**A missing value is never named.** The sentences of window 2 (`savedLinks.after.leave`, `follow`, `selfLeaves`)
take two ICU selects, `hasOld` and `hasNew`. With no new value a row «is left without an asset» instead of «moving to
none»; with no old value the «, on …» part drops. «Moves to none» would read as an asset called «none».

**The view follows the data, the buttons do not.** What the window draws (`roleBreakView`, `savedLinksView`) is
derived from the form's data as it is now, so a saved parent's group that arrives while the window is open fills the
tree in. What the buttons send is fixed when the window opens (`pendingRoleBreak.found`, `deleteLabel`,
`pendingChange`). A late read can therefore change the picture, never the choice.

### 👥 Where the group comes from {: #group-data }

The form edits one row, the group spans several, so the form must learn the rest of it. Each case has one source:

| The other end | Source |
|---|---|
| A new parent of the workspace (this row is a charge under it) | The workspace hands it with the row: `_newParent` (`newParentOf` → `handedNewParent`): the parent's key, name and values, and every other charge still linked to it (`charges`). Its `otherCharges` (does «Delete» apply, TL-15) and `savedSiblings` (C7) follow from that one list |
| A saved parent (the row came linked to it, or it was picked in this opening) | The form reads its other charges (`GET /transactions?parent_ids=…`), joined with the workspace's say (below) |
| The charges of this row (it is a parent) | The section's drafts (`_charges`, `chargeDraftsFor`), each named by the workspace (`namedDrafts`, `ChargeDraft.ref`) |

**The saved parent's read** has two slots, each with its own request counter: `saved`, read at opening for the parent
the row arrives with, and `picked`, read at the pick and valid only while that parent is still the one picked. The
parent itself is read separately (`ids`), so either read can fail alone. The reads run only in the workspace's form of
a new row (`groupReads`), the only form whose windows draw the group. Elsewhere the form reads nothing it would not
show.

**The workspace's say on a saved group** (`bulkSavedGroup` → `formSavedGroup` → `savedGroupInBulk`, joined by
`mergeSavedGroup`). The workspace is a place of changes not saved yet, and the window shows what will be saved. So a
row the workspace holds is the workspace's: drawn with its values where it is still linked, left out where it is «del»,
unlinked or linked elsewhere. Charges linked to that parent only in the workspace are added after the server's.

**Naming the rows.** A saved row is `#id`. A new row of the workspace is its grid label, «row 2» (`txRowRef` with
`transactions.bulk.rowRef`; `bulkRowRef` reads `visualRowLabels`, which do not depend on the grid's filters). The row
being edited receives its name (`_rowRef`) only when it has a real one, a saved id or a grid label. A row of «+ Add
row» has none: «The change» shows no badge, the sentences say «this row», and its row in the tree reads «new». The
word «new» is never passed as a name, because the windows would print it as one. A charge typed in the form itself
(`new-<n>`) is no row of the workspace, so it reads «new» too.

**The amounts.** Every tree uses one format: `formatCurrencyAmountPlain(amount, code, {showSign: true, sensitivity:
'personal'})`, signed, and masked as a personal figure under privacy (the sign and the currency stay). The form's
drafts hold magnitudes, as every amount field of the form does, so before they are drawn they are signed by their
type's rule (`draftTx` → `buildSignedCash` with the type's `cashSign`). The workspace's rows arrive already signed as
the ledger holds them (`panelItem`). A fee therefore reads negative in every window, whatever the row's origin. A row
without an amount shows «—».

### 🌳 The group tree {: #group-tree }

`links/` holds the pieces every linked-charges window shares, the form's two and the selection bar's three panels.

- **`txGroupRows.ts`**, pure, decides the rows: their order, role and badges. Rows are grouped by object, never by id,
  because two new rows both have id 0. One function per window: `roleBreakTree` (window 1), `savedLinksTree`
  (window 2), `linkTrees`, `unlinkTrees`, and `groupTrees` with `deleteBadges` for the panels.
- **`TxGroupTree.svelte`** draws one tree as a list, the same shape at every width, never panning sideways. Each row has
  the data (an «↳» for an indented charge, the type's logo and name, the amount at the right), then its badges: the
  reference (`#1042`, «row 2»), then «this row», «selected» and «already saved» when they hold. A row whose type is not
  known yet, a saved parent still being read, draws no logo and no name. `flat` draws every row at one level; `boxed`
  drops the frame for a tree inside a coloured box.
- **`TxChangeBlock.svelte`** draws «The change» (above).

Test ids: `tx-group-tree` (`data-part` `before` \| `after`), `tx-group-row` with `data-tx-id` for a saved row or
`data-row-ref` (its name) for a new one, `data-row-key` when the caller gives a key (the form's windows pass the
row's key in the form: `op-<tempId>`, `saved-<id>`, `new-<n>`),
`data-role` (`parent` \| `charge`), `data-indent`, and `data-current`, `data-saved`, `data-selected`, `data-affected` only
when they hold; `tx-group-badge` with `data-badge` (`ref`, `current`, `selected`, `saved`).

### 🔘 The buttons {: #window-buttons }

A `ConfirmModal` with a third button (`extraAction`) lays its footer out with `buttonsFit` (`lib/actions/buttonsFit.ts`).

- **The rule is «fit or not», never a screen width.** The footer's buttons at their natural width, plus the gaps,
  against the room they have (one pixel of tolerance). The same three buttons can fit in English and not in French.
  It is measured at mount, when the footer is resized, and when a label changes.
- **On one row** (`data-layout="row"`): «Delete…» apart on the left, then «Cancel» and «Unlink».
- **In a column** (`data-layout="column"`): every button as wide as the window; «Cancel» first, then from the least to
  the most destructive (`columnOrder`): Cancel, Unlink, Delete…. The order changes in the DOM, never with CSS `order`,
  so Tab follows what is seen, and a focused button keeps the focus.
- **Two buttons** (window 2, or window 1 without «Delete…»): the plain footer, no layout.
- The confirm button carries an icon (`confirmIcon`, `Unlink`) and its tone in `data-tone` (`warning`).

The selection bar's delete panel follows the same rule on its three buttons (`tx-charges-modal-footer`), whose order
is already the column's: Cancel, Keep the charges, Delete all.

---

## ☑️ The selection bar {: #selection-bar }

Outside the form, the user links, unlinks and deletes from a table's selection bar. The rules are pure functions in
`chargeLinkRules.ts`. The panel is `TxChargesActionModal`. The Transactions page creates the three flows itself. The
broker's Transactions tab and the Dashboard's Transactions tab share them through `createTransactionsWriter`.

| Flow | Rule | Panel | Saves |
|---|---|---|---|
| **Link** | `linkSelection`: one parent and charges the user can edit. Off with a reason: `twoParents`, `paired`, `linked`, `otherBroker`, `otherAsset`, `noAsset` | `mode="link"`: «Before», the rows apart; «After», in a green box, the group they make, the parent's charges already linked first (`linked`). Cancel · Link | At once, one commit (`linkCommit`) |
| **Unlink** | `isUnlinkable`: a row with a saved parent on a broker the user edits. A ticked parent brings none of its charges. Never off: hidden when nothing qualifies | `mode="unlink"`: «Before», one tree per parent with all its charges, the ones being unlinked «selected»; then how many charges stay as rows of their own. Cancel · Unlink | At once, one commit (`unlinkCommit`, `parent_transaction_id: 0`) |
| **Delete with charges** | `deletePlan`: the parents whose charges are not all selected. Their charges are read first (`parent_ids`) | `mode="deleteParent"`: «The group», one tree per parent («this row» on a single parent, «selected» on each of several); «After», one line per choice. Cancel · Keep the charges · Delete all (N) | Nothing: the bulk workspace opens with the rows marked (`deleteIntent`), and the user saves with «Save All» |

The three panels share the frame of the form's windows: 28rem wide (`maxWidth="md"`), the ✕ (`CloseButton`,
`tx-charges-modal-close`), and «The group» drawn with `TxGroupTree` ([above](#group-tree)). A row is named by
`txRowRef`: `#id` when saved, otherwise the name the caller passes (`parentRefs`, `chargeRefs`, `linkedRefs`; the
workspace passes its row labels), «new» without one.

Link and Unlink save as soon as the panel is confirmed; a refusal keeps the panel open and shows the reasons in a
toast. Delete never saves from the page: the user sees the marked rows in the workspace and can restore them before
saving. «Restore» on the parent also brings back the charges marked by its choice (`chargeIds`, `byParentChoice`).

**What each click reads before its panel opens.** The selection only holds the rows the user ticked, and a group is
more than that, so each flow reads the rest at the click:

| Flow | Reads | If the read fails |
|---|---|---|
| Link | The parent's charges already saved (`parent_ids`), only when it has some (`charges_count > 0`) | The panel opens with the chosen rows only |
| Unlink | In parallel, the parents of the chosen charges (`ids`) and all their charges (`parent_ids`); the flow exposes them as `parents` and `siblings` | The panel opens with the chosen charges alone, in one flat list, each «selected» |
| Delete | The parents' charges (`parent_ids`), added to the store so the workspace resolves them | Nothing opens: `onReadFailed` tells the user |

Delete stops on a failed read because there the read decides the plan: which charges are not selected, and so whether
the panel must ask at all. For Link and Unlink it only completes the picture, and the commit never depends on it: Unlink
still sends only the chosen charges.

- **The latest gesture wins.** All three flows bump a counter (`clickSeq`) on every click (Delete: every `start`) and
  every cancel, and a read answers only the click that asked for it. A dropped read of Delete does not call
  `onReadFailed` either. Link also drops an answer when the selection has moved to another parent meanwhile.
- **One commit at a time.** While Link or Unlink saves, a second «confirm» sends nothing and «Cancel» does not close
  the panel: the outcome of the commit in flight decides whether it closes.
- **The trees of Unlink** (`unlinkTrees`). A chosen charge the read did not return still sits under its parent. A
  sibling whose parent the read did not return is not drawn: only the chosen charges may stand without a parent.
- **Known limit: no waiting state.** Between the click and the panel nothing shows that a read is running: the
  selection bar does not wait on the action's promise. On a slow connection the panel appears late, without a spinner
  before it.

Inside the workspace the same gestures exist on its own selection bar, and they save nothing until «Save All»:
`bulkLinkSelection` (the page's reasons plus `deleted`) and `linkInBulk`, `unlinkSelectedCharges`, and
`planBulkDelete` with `applyDeleteChoice`, which opens the same `deleteParent` panel and can include new charges.
There the panels read nothing: the workspace read the charges of its saved parents when they entered it
([Transaction Staging State](../../frontend/state/transaction-draft.md)), so «Link» takes `linked` from its own rows
(`linkedOf`), and the delete panel marks the saved rows «already saved» (`markSaved`), since new and saved rows mix.
The workspace's «Unlink» has no panel: nothing is saved before «Save All».

The two pickers of a row's form read the workspace by the same «Link» rule: «Link an existing charge…» of a parent
(`bulkChargeCandidates`) and «Link to a transaction…» of a charge (`bulkParentCandidates`). Both offer the workspace's
new rows besides the saved ones, and drop the saved rows the workspace changed (marked «del», paired, retyped, linked
elsewhere). A new parent picked in a charge's form comes back as `_parent_link_key` (`op-<tempId>`) and is linked as
«Link» does (`linkInBulk`); from then on the charge and that parent are one all-new group, which moves together.

---

## 🧬 Clone: correcting type, asset and broker {: #clone }

A saved row cannot change its broker or its asset, and changes its type only inside its swap group. That is P1, and
it is what keeps saved links valid. The way to correct any of the three is **Clone**: copy the row as a new one, fix
the copy, then delete the original.

```mermaid
flowchart LR
    A["Saved buy 10 with its fee 11"] -->|Clone| B["New buy, new fee under it"]
    B -->|"New asset on the copy"| C["The fee copy follows"]
    C -->|"Save All"| E["The copies are saved"]
    A -->|"Delete"| D["Panel: keep or delete fee 11"]
```

- **Cloning a parent** brings its linked charges along, linked under the copy (`wireClonedRows`, `cloneChargesUnder`).
  The copy and its charges form an all-new group, so a new asset or broker on any of them moves the whole group, and
  the save passes. The copied structure is the one the workspace shows now: charges already «del» or «unlink» are not
  copied. Every copy keeps the date of its original. In the workspace, throwing the parent's copy away also drops the
  charge copies nobody touched (`isUntouchedClone`).
- **Cloning a charge alone** gives a free charge, linked to nothing. Whether it belongs to the original parent or
  elsewhere is the user's call, with «Link».
- **Deleting the original** goes through the usual delete panel, which asks what to do with its charges.

The same path fixes an old charge saved without an asset that should sit under a trade (rule 3): clone it with the
trade's asset, link the copy, delete the original. Nothing is changed automatically.

---

## 🎁 Why the Reward has no type pair {: #reward }

A REWARD (staking, airdrop: units received with no cash) is in no swap group, and its `charge_role` is `None`. A
saved REWARD stays a REWARD.

- **Not a DIVIDEND.** A dividend is cash income with no quantity. A reward is units with no cash
  (`cash_mode: forbidden`, `quantity_mode: required`). The two rows do not share their fields, which is what a swap
  group requires.
- **Not an ADJUSTMENT.** The fields look alike (asset and units, no cash), but the meaning differs. A reward is income
  at its value on receipt (`financial_math/income.py`), and its cost basis must be stated (`cost_basis_auto: False`).
  An adjustment is not income, and it can link to an asset event (`event_compatible`), which a reward cannot. A swap
  would silently change the income, the cost rule and the event link.

To correct a reward recorded under the wrong type: Clone, set the other type on the copy, delete the original.

---

## 🔗 Related

- 🔁 **[Transaction Service](service.md)** — the batch pipeline and the ordered rule table
- 🧮 **[FIFO Lot Engine](fifo_lot_engine.md)** — where a linked charge's cost lands
- ✂️ **[Split & Promote](split_promote.md)** — pairs, and why a row with charges is not promoted
- 📝 **[Transaction Form](../../frontend/components/features/transaction-form.md#linked-charges)** — the section, the pickers and what the form hands the workspace
- 📦 **[Transaction Staging State](../../frontend/state/transaction-draft.md)** — the charges as workspace operations
