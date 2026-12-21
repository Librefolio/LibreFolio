/**
 * bulkCharges.ts — the linked charges of the Bulk editor, as operations (project 66, F7-b, model H).
 *
 * A charge (a FEE or a TAX) brought into the Bulk is a `PendingOp` of its own, owned by its parent through `chargeOf`
 * (the parent's `tempId`), never through `pairedWith`: the pairs' code is not touched. The link that changes lives on
 * the charge: `parentUnlink` («scollega»: `parent_transaction_id: 0`), `parentLinkId` (a saved parent absent from the
 * Bulk), and a create born in its parent's form carries `followsParent`. This is the pure half of the model (contract
 * 66-F7 §10, corrected by §11); `TransactionBulkModal` wires it. F7-c1 (§13–§15) adds the grid's groups:
 * `foldBulkCharges` draws each open parent's charges right after it, `rowAnchor` names the row that stands for an
 * operation on screen.
 *
 * The barrel of four modules (1.5, FS-E2), so that every import stays `./bulkCharges`:
 *   - `bulkChargeLinks.ts`  who owns a charge, the grid's groups, the payload's parent, the group held now, «Link»,
 *                           «Scollega», the forms' pickers;
 *   - `bulkChargeDrafts.ts` the parent's form and its charges;
 *   - `bulkChargeDelete.ts` «Delete» and the one removal of the Bulk;
 *   - `bulkChargeClone.ts`  «Clona» and the all-new group.
 */
export {
    adoptCharges,
    bulkChargeCandidates,
    bulkLinkSelection,
    bulkParentCandidates,
    chargeParentFields,
    foldBulkCharges,
    isPairLeg,
    isUnderParent,
    linkedChargesOf,
    linkInBulk,
    lostCharges,
    parentNeedsRef,
    remapChargeOf,
    rowAnchor,
    rowsWithLinkedCharges,
    savedGroupInBulk,
    unlinkableCharges,
    unlinkCharge,
    unlinkSelectedCharges,
    type BulkChargeProbe,
    type BulkLinkReason,
    type BulkLinkSelection,
    type ChargeLinkRow,
    type ChargeParentFields,
} from './bulkChargeLinks';
export {applyChargeDrafts, chargeDraftsFor, type ChargeDraftDeps} from './bulkChargeDrafts';
export {applyDeleteChoice, planBulkDelete, withoutRows, type BulkDeletePlan, type ChargesUnread} from './bulkChargeDelete';
export {cloneChargesUnder, isUntouchedClone, newGroupOf, sameDraftFields, syncNewGroup, wireClonedRows} from './bulkChargeClone';
