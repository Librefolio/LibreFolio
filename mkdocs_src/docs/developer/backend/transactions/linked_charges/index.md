# 💸 Linked Charges

A **charge** is a FEE or a TAX. It can say which transaction it was paid for, its **parent**, and it stays a
transaction of its own.

These pages map the whole subsystem: the link, the rules the service enforces, what happens when a linked row changes
before it is saved, the windows that ask the user, and the selection bar. Each choice comes with its reason.

The mechanics live on other pages, and these link to them instead of repeating them:

| Topic | Page |
|---|---|
| The ordered rule table, the batch fields, the reads (`charges_count`, `parent_ids`, `without_parent`) | [Transaction Service, «Linked Charges»](../service/charges.md#linked-charges) |
| The column and its foreign key | [Brokers & Transactions schema](../../../architecture/database/brokers_transactions.md) |
| Where a linked charge's cost lands in the lots | [FIFO Lot Engine, «FEE / TAX»](../fifo_lot_engine/economic-allocation.md#fee-tax) |
| The form's section, its pickers and what it hands the workspace (`_charges`, `_parent_unlink`, `_parent_delete`, `_sibling_unlink`) | [Transaction Form, «Linked charges»](../../../frontend/components/features/transaction-form/linked-charges.md#linked-charges) |
| The charges as operations of the bulk workspace (`chargeOf`, `parentUnlink`, `followsParent`) | [Transaction Staging State](../../../frontend/state/transaction-draft.md#workspace-intent) |
| The import's review table | [Import Wizard, «linked charges»](../../../frontend/components/features/import-wizard.md#review-linked-charges) |
| What the user sees | [User manual, Linked Charges](../../../../user/transactions/linked-charges/index.md) |

## 🗺️ The pages

- 🔗 **[The link](link.md)** — the column, who can be a charge or a parent, and how a batch writes it
- 📏 **[Rules and refusals](rules.md)** — the eight rules of the service and the refusal codes
- 🧭 **[Changing a linked row](changes.md)** — the six principles, the matrix of cases, the all-new group
- 🪟 **[The form's windows](windows.md)** — the two windows that ask before a link breaks, and their buttons
- 🌳 **[The group](group.md)** — where a window's group comes from, and how the tree draws it
- ☑️ **[The selection bar](selection_bar.md)** — Link, Unlink and Delete from a table
- 🧬 **[Clone and the Reward](clone.md)** — correcting type, asset and broker of a saved row

## 📂 Source files {: #source-files }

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
| `frontend/src/lib/features/transactions/bulk/bulkImportRows.ts` | The import's rows as the workspace takes them: `txCreateItemToPendingOp`, `linkPairedImportOps`, `linkImportedCharges` (the names `ref`, `parent_ref` become links) |
| `frontend/src/lib/features/transactions/import/importChargeNames.ts` | The import's names (`ref`, `parent_ref`) renewed at each hand-over |
| `frontend/src/lib/features/portfolio-view/transactionsWriter.svelte.ts` | The selection bar shared by the broker's Transactions tab and the Dashboard |

## 🔗 Related {: #related }

- 🔁 **[Transaction Service](../service/index.md)** — the batch pipeline and the ordered rule table
- 🧮 **[FIFO Lot Engine](../fifo_lot_engine/index.md)** — where a linked charge's cost lands
- ✂️ **[Split & Promote](../split_promote.md)** — pairs, and why a row with charges is not promoted
- 📝 **[Transaction Form](../../../frontend/components/features/transaction-form/linked-charges.md#linked-charges)** — the section, the pickers and what the form hands the workspace
- 📦 **[Transaction Staging State](../../../frontend/state/transaction-draft.md)** — the charges as workspace operations
