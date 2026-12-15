# 📏 Rules and Refusals

The service enforces eight rules on every link, and answers each violation with a refusal code. The interface tries to
make every refusal unreachable, but the service is the authority. Part of [Linked Charges](index.md).

## 📏 The eight rules of the service {: #the-eight-rules }

The service enforces these rules in `charges.py` and in nowhere else. The first four are about a single link. The
other four are about how a link behaves over time and inside a batch.

| # | Rule | Why | Enforced by |
|---|---|---|---|
| 1 | A charge is a FEE or a TAX; a parent is one of the seven parent types | On a trade or an income the link changes numbers; on a cash movement it keeps things in order (below). The two lists share no type, so there are no chains | `charge_link_issue`: `chargeNotACharge`, `chargeParentTypeNotAllowed` |
| 2 | Same broker as the parent | The lots engine looks for a charge's parent among its own broker's rows. The rule lives in the service, not in the database (SQLite cannot compare two rows in a `CHECK`), so it can be relaxed without a migration | `chargeBrokerMismatch` |
| 3 | Same asset as the parent; no asset when the parent has none | A linked charge lands on the parent's lots, which are lots of the parent's asset. A saved row's asset never changes, so a charge saved without an asset is not linked to a parent with one: the user [clones](clone.md#clone) it with the right asset | `chargeAssetMissing`, `chargeAssetMismatch` |
| 4 | Date and currency are free | A commission can be booked the day after the trade, or in another currency. The service never judges them | nothing to check |
| 5 | **No magic**: changing a parent never changes its charges | The service never deletes, unlinks or rewrites a row it was not sent: the user's choice travels in the batch. A client that wants the charges to follow sends them in the same batch, each with its own values | nothing to check: `link_charges` never writes a charge it was not sent |
| 6 | A row that has charges and would stop being a parent is refused, with the list of its charges | The link would point at a row that cannot have it. The user unlinks first; the service never unlinks on its own | `charges_parent_type_issue`: `chargesBlockParentType` |
| 7 | The rules are checked on the batch's **final** state, for every link it touches | A batch can split a pair and link to one of its legs, or unlink charges and delete their parent, in one go | `link_charges` runs after deletes, splits, updates, creates, promotes and pair links |
| 8 | A leg of a pair is neither a charge nor a parent | Rule 6 read the other way: a row with charges is not promoted into a pair, and a leg of a pair takes no charge. The user splits the pair, then links | `row_is_paired`: `chargeRowIsPaired` |

**Rule 1, the parent types.**

- On BUY, SELL, DIVIDEND and INTEREST the link changes numbers: the lots engine allocates the charge to that trade's
  or income's lots.
- On DEPOSIT and WITHDRAWAL it only keeps things in order (the list, the form, deleting together). The lots read only
  charges with an asset (`financial_math/lots/economic_events.py`), so the fee of a bank transfer stays a cost of the
  broker.
- Pair legs and ADJUSTMENT are left out. Adding a parent type is one line of the type table.

**Rule 8, what counts as paired.** `related_transaction_id` set decides, whatever the type. So pairs stored before
the three pair types existed (two FEEs paired through the API, a DEPOSIT and a WITHDRAWAL) are covered too.

**Rule 6 in practice.**

- Every type change an update allows stays inside a **swap group** (BUY↔SELL, DEPOSIT↔WITHDRAWAL, DIVIDEND↔INTEREST,
  FEE↔TAX). Each group sits wholly on one side, so a type swap never takes a row out of its role.
- The one gesture that can is a **promote**: a DEPOSIT or a WITHDRAWAL with charges turned into a leg of a cash
  transfer.
- A backend test keeps the swap groups this way (`TX-S-112` in `test_transaction_schemas.py`): it fails the day a
  group mixes two roles.

Splitting a pair and linking to one of its former legs in the same batch is allowed (rules 7 and 8).

## 🛡️ The refusals are the guard {: #refusals }

The frontend tries to make every refusal unreachable. It hides the gesture, turns it off with a reason, or asks in a
window first. But the **service is the authority**.

An API client, a stale tab or a bug in a window still meets the refusal. It comes back as a validation issue with its
code and params, on the operation that asked for the link.

| Stage | Code | Params | What keeps the UI away from it |
|---|---|---|---|
| Parse (item schema) | `chargeParentTwice` | — | The clients send one way of naming the parent (`chargeParentFields` in the workspace) |
| Parse (item schema) | `chargeParentIdInvalid` | `parent_transaction_id` | The clients send a saved id, or `0` on an update to unlink |
| Batch names | `chargeRefDuplicate` | `ref` | The workspace uses each parent's `tempId` as its `ref`, which is unique |
| Batch names | `chargeParentRefNotFound` | `parentRef` | The workspace names only parents it creates in the same batch |
| Link | `chargeNotACharge` | `type` | The form's role-break window, when a new charge changes type ([The form's windows](windows.md#windows)) |
| Link | `chargeRowIsPaired` | `role` | «Link» off with the reason `paired`; `without_parent` leaves paired charges out of the picker; the parent picker offers no leg of a pair |
| Link | `chargeParentNotFound` | `parentId` | The pickers offer only rows the user can see. A row of a broker the user cannot view answers like a missing one, with the same params |
| Link | `chargeParentTypeNotAllowed` | `type` | The role-break window, when a new parent changes type |
| Link | `chargeBrokerMismatch` | `brokerId`, `parentBrokerId` | «Link» off (`otherBroker`); the all-new group follows; the window before a saved link breaks |
| Link | `chargeAssetMissing` | `parentAssetId` | «Link» off (`noAsset`); the pickers filter on the asset |
| Link | `chargeAssetMismatch` | `assetId`, `parentAssetId` | «Link» off (`otherAsset`); the group follows; the windows |
| Delete | `chargesDeleteIncomplete` | `id`, `chargeIds` | The delete panel asks «Keep the charges» or «Delete all» and puts the choice in the batch |
| Promote | `chargesBlockParentType` | `type`, `chargeIds` | Promote is off with the reason `hasCharges`, and the promote suggestions skip such rows (`promotion.py`) |

**The order of the link checks is fixed** (`charge_link_issue`, first violation wins). What follows from it:

- A charge linked to a leg of a CASH_TRANSFER is refused as `chargeParentTypeNotAllowed`, because the type check
  comes before the pair check.
- So `chargeRowIsPaired` with `role: "parent"` needs a paired row whose type is a parent type, as in a DEPOSIT and a
  WITHDRAWAL paired before CASH_TRANSFER existed. With `role: "charge"` it needs a paired FEE or TAX.
- A promote of a row with charges is refused as `chargesBlockParentType`, never as `chargeRowIsPaired`.

!!! note "Where the UI is stricter than the service"

    The service accepts moving a linked charge to another parent in one update (`parent_transaction_id: n` on a
    charge that already has one). The selection bar's «Link» refuses it (`linked`: «unlink it first») and refuses two
    parents in one selection (`twoParents`). Moving a charge from the selection bar therefore takes two steps, Unlink
    then Link.
