/**
 * bulkChargeDrafts.ts — the parent's form and its charges in the Bulk (project 66, F7-b): the form gets the parent's
 * charges as `ChargeDraft[]` (`chargeDraftsFor`) and its answer comes back onto the operations (`applyChargeDrafts`).
 *
 * The values of a charge are held as the editor holds every amount (`fieldsFromTx`, W-B65): a magnitude, the type
 * carries the sign. `ChargeDraft` (`../form/txCharges.ts`) holds magnitudes too, so they pass through unchanged. Pure;
 * re-exported by the barrel `bulkCharges.ts`.
 */
import type {PendingOp} from './txBulkTypes';
import {chargesFromRows, isChargeType, type ChargeDraft} from '../form/txCharges';
import {exactDecimalEqual} from '../txPayloadHelpers';
import {savedParentId, unlinkCharge, without, type StoreGet} from './bulkChargeLinks';

/** What `applyChargeDrafts` takes from the editor. Both may hand back operations without `chargeOf`/`followsParent`:
 *  setting them is this module's job. */
export interface ChargeDraftDeps {
    /** The edit operation of a saved row, read from the store; `null` when the store does not hold it. */
    editOpFromTx: (id: number) => PendingOp | null;
    /** A create for a new charge typed in the parent's form. */
    newChargeOp: (draft: ChargeDraft, parent: PendingOp) => PendingOp;
    /** 66 C22c: the store, for `unlinkCharge` (a link made here undone back to what it was before it). */
    get: StoreGet;
    /**
     * 66 TL-15: the parent's broker, asset and date as they were before this «Apply». A new charge unlinked here keeps
     * those (what it showed while it followed), not the ones the same «Apply» gives the parent. Absent: the parent's own.
     */
    parentBefore?: {broker_id: number; asset_id: number | null; date: string};
}

/**
 * The parent's charges as the form's drafts: its `chargeOf` operations of a charge type. A saved one is keyed
 * `saved-<id>`, has the store's values as `original` (as `chargesFromRows` reads them), its state from the operation
 * (`delete` / `unlink` / `linked`), and `linkNew` when its saved parent is not this one (a link made in this Bulk).
 * A new one is keyed `op-<tempId>`. The current values are the operation's.
 */
export function chargeDraftsFor(parent: PendingOp, ops: readonly PendingOp[], get: StoreGet): ChargeDraft[] {
    const parentTxId = parent.op === 'edit' ? parent.txId : null;
    const drafts: ChargeDraft[] = [];
    for (const op of ops) {
        if (op === parent || op.chargeOf !== parent.tempId || !isChargeType(op.fields.type)) continue;
        const type = op.fields.type;
        const cash = op.fields.cash ? {amount: op.fields.cash.amount, code: op.fields.cash.code} : null;
        const description = op.fields.description ?? '';
        if (op.op === 'create') {
            drafts.push({key: `op-${op.tempId}`, id: null, type, cash, description, original: null, state: 'linked'});
            continue;
        }
        const saved = get(op.txId);
        const original = saved ? (chargesFromRows([saved])[0]?.original ?? null) : null;
        const state = op.markedDelete ? 'delete' : op.parentUnlink ? 'unlink' : 'linked';
        const draft: ChargeDraft = {key: `saved-${op.txId}`, id: op.txId, type, cash, description, original, state};
        if (parentTxId === null || savedParentId(op, get) !== parentTxId) draft.linkNew = true;
        drafts.push(draft);
    }
    return drafts;
}

/** `op` with the draft's type, cash and note, written only where they differ: an unchanged draft changes nothing. */
function withDraftValues(op: PendingOp, draft: ChargeDraft): PendingOp {
    const fields = op.fields;
    const cash = draft.cash ? {code: draft.cash.code, amount: draft.cash.amount} : null;
    const sameCash = fields.cash == null || cash === null ? (fields.cash ?? null) === cash : fields.cash.code === cash.code && exactDecimalEqual(fields.cash.amount, cash.amount);
    if (fields.type === draft.type && sameCash && (fields.description ?? '') === draft.description) return {...op};
    return {...op, fields: {...fields, type: draft.type, cash: sameCash ? fields.cash : cash, description: draft.description}};
}

/**
 * The form's answer (`_charges`) back onto the operations, one way: nothing typed is lost.
 *   - type, cash and note go to the charge's operation;
 *   - a saved one: `delete` → `markedDelete`, `unlink` → `parentUnlink` (`chargeOf` kept), `linked` clears them and the
 *     choices of another link (`byParentChoice`, `clonedFields`): the same operation as the bar's «Link» (66 TL-2);
 *   - a create of the Bulk picked in the form (66 TL-2, `op-<tempId>` not under this parent) joins as «Link» joins it;
 *     a `delete` never takes it out of the Bulk;
 *   - a `linkNew` (a link made here, never saved) unlinked, or left out by the form, only undoes that link;
 *   - a new draft → a create from `newChargeOp`, owned by the parent and following it (`followsParent`); a new draft
 *     `unlink` (66 TL-15) → a create of its own, with the parent's values of before (`parentBefore`);
 *   - a create of the parent (`op-<tempId>`) deleted, or left out by the form (trashed there), leaves the Bulk;
 *   - a `linkNew` absent from the Bulk is added from the store (`editOpFromTx`).
 * Every other operation comes out as it went in; the input is not mutated.
 */
export function applyChargeDrafts(parent: PendingOp, ops: readonly PendingOp[], drafts: readonly ChargeDraft[], deps: ChargeDraftDeps): PendingOp[] {
    const out: PendingOp[] = [...ops];
    const handled = new Set<string>();
    for (const draft of drafts) {
        if (draft.id === null) {
            const tempId = draft.key.startsWith('op-') ? draft.key.slice(3) : null;
            const at = tempId === null ? -1 : out.findIndex((op) => op.op === 'create' && op.tempId === tempId);
            if (at < 0) {
                if (draft.state === 'delete') continue;
                const made = deps.newChargeOp(draft, parent);
                if (draft.state === 'unlink') {
                    // 66 TL-15: a row typed in the form and unlinked before it was ever saved: a create of its own, with
                    // the values the parent had when the form opened.
                    const {broker_id, asset_id, date} = deps.parentBefore ?? parent.fields;
                    handled.add(made.tempId);
                    out.push({...made, fields: {...made.fields, broker_id, asset_id, date}});
                    continue;
                }
                handled.add(made.tempId);
                out.push({...made, chargeOf: parent.tempId, followsParent: true});
                continue;
            }
            handled.add(out[at].tempId);
            if (draft.state === 'delete') {
                // 66 TL-2: only a create of this parent leaves; a row picked from the Bulk was never its, and stays.
                if (out[at].chargeOf === parent.tempId) out.splice(at, 1);
                continue;
            }
            const valued = withDraftValues(out[at], draft);
            if (draft.state === 'unlink') {
                // A new charge taken out of its parent: a create of its own, with the values it followed (66 TL-15: the
                // parent's of before this «Apply», which may have changed them in the same go).
                const {broker_id, asset_id, date} = deps.parentBefore ?? parent.fields;
                const standalone = without(valued, 'chargeOf', 'followsParent', 'clonedFields');
                out[at] = valued.followsParent ? {...standalone, fields: {...standalone.fields, broker_id, asset_id, date}} : standalone;
                continue;
            }
            // 66 TL-2: a create picked from elsewhere in the Bulk joins as «Link» joins it (`linkInBulk`): its earlier link
            // choices go. One already under this parent keeps what it has (a «Clona» copy stays a copy).
            out[at] = out[at].chargeOf === parent.tempId ? {...valued, chargeOf: parent.tempId} : {...without(valued, 'parentUnlink', 'parentLinkId', 'byParentChoice', 'clonedFields'), chargeOf: parent.tempId};
            continue;
        }

        let at = out.findIndex((op) => op.op === 'edit' && op.txId === draft.id);
        if (draft.linkNew && draft.state === 'unlink') {
            // Never linked to this parent: unlinking it undoes the link made here, nothing more.
            if (at >= 0) {
                handled.add(out[at].tempId);
                if (out[at].chargeOf === parent.tempId) out[at] = unlinkCharge(out[at], out, deps.get);
            }
            continue;
        }
        if (at < 0) {
            const fresh = deps.editOpFromTx(draft.id);
            if (!fresh) continue;
            out.push(fresh);
            at = out.length - 1;
        }
        handled.add(out[at].tempId);
        const valued = withDraftValues(out[at], draft);
        if (valued.op !== 'edit') continue;
        if (draft.state === 'delete') {
            out[at] = {...without(valued, 'parentUnlink', 'parentLinkId'), chargeOf: parent.tempId, markedDelete: true} as PendingOp;
        } else if (draft.state === 'unlink') {
            // Not a `linkNew`: this parent is the charge's saved one, so «unlink» cuts a saved link (`unlinkCharge`'s first case).
            out[at] = {...without(valued, 'parentLinkId'), chargeOf: parent.tempId, markedDelete: false, parentUnlink: true} as PendingOp;
        } else {
            // 66 TL-2: the same operation the bar's «Link» gives (`linkInBulk`): a choice set by another parent's delete goes too.
            out[at] = {...without(valued, 'parentUnlink', 'parentLinkId', 'byParentChoice', 'clonedFields'), chargeOf: parent.tempId, markedDelete: false} as PendingOp;
        }
    }
    // What the form left out: a create it trashed leaves; a saved charge it dropped was a link made here (the form
    // drops only those, `TxFormChargesSection`), so that link is undone.
    return out.flatMap((op) => {
        if (op.chargeOf !== parent.tempId || handled.has(op.tempId) || op === parent) return [op];
        if (op.op === 'create') return [];
        if (!isChargeType(op.fields.type)) return [op];
        return [unlinkCharge(op, out, deps.get)];
    });
}
