/**
 * bulkChargeClone.ts — «Clona» carries the linked-charges structure (66 TL-3) and, in an all-new group, broker and asset
 * move together (66 TL-3b). Pure; re-exported by the barrel `bulkCharges.ts`.
 */
import type {TXReadItem} from '../types';
import type {DraftFields, PendingOp} from './txBulkTypes';
import {exactDecimalEqual} from '../txPayloadHelpers';
import {remainingTodos} from './bulkTodos';
import {eventAfterAssetChange} from '../assetEventLink';
import {isPairLeg, isUnderParent, linkedChargesOf, ownerOf} from './bulkChargeLinks';

// ---------------------------------------------------------------------------
// TL-3 — «Clona» carries the linked-charges structure (FEE consultant, lot TL-3)
// ---------------------------------------------------------------------------

/** Two sets of fields equal by value: decimals exactly (`'10' == '10.00'`), tags by value. */
export function sameDraftFields(a: DraftFields, b: DraftFields): boolean {
    const sameMoney = (x: {code: string; amount: string} | null, y: {code: string; amount: string} | null): boolean => (x === null || y === null ? x === y : x.code === y.code && exactDecimalEqual(x.amount, y.amount));
    return (
        a.broker_id === b.broker_id &&
        (a.asset_id ?? null) === (b.asset_id ?? null) &&
        a.type === b.type &&
        a.date === b.date &&
        exactDecimalEqual(a.quantity, b.quantity) &&
        sameMoney(a.cash ?? null, b.cash ?? null) &&
        sameMoney(a.cost_basis_override ?? null, b.cost_basis_override ?? null) &&
        (a.description ?? '') === (b.description ?? '') &&
        (a.asset_event_id ?? null) === (b.asset_event_id ?? null) &&
        (a.cost_basis_mode ?? null) === (b.cost_basis_mode ?? null) &&
        a.tags.length === b.tags.length &&
        a.tags.every((tag, i) => tag === b.tags[i])
    );
}

/** A charge copy brought by «Clona» that nobody changed: a create whose fields still equal the ones it was born with. */
export function isUntouchedClone(op: PendingOp): boolean {
    if (op.op !== 'create' || op.clonedFields === undefined) return false;
    // 66 TL-3b: broker and asset are out of the comparison — a copy that only followed its all-new group (`syncNewGroup`)
    // is still untouched.
    return sameDraftFields({...op.fields, broker_id: op.clonedFields.broker_id, asset_id: op.clonedFields.asset_id}, op.clonedFields);
}

// ---------------------------------------------------------------------------
// TL-3b — in an all-new group, broker and asset move together (the developer, P-30)
// ---------------------------------------------------------------------------

/**
 * The rows of the group of `tempId` — its parent first, then the charges still linked under it — when every one is new;
 * otherwise `null` (66 TL-3b). The parent is the owner of `tempId` when that row sits under it (`isUnderParent`), else
 * the row itself. A charge unlinked (`parentUnlink`) or a saved one marked for deletion does not count. `null` when fewer
 * than two rows remain, when one of them is saved, or when the parent is a leg of a pair (rule 8: no parent).
 */
export function newGroupOf(ops: readonly PendingOp[], tempId: string): PendingOp[] | null {
    const row = ops.find((op) => op.tempId === tempId);
    if (!row) return null;
    const owner = row.chargeOf !== undefined && !row.parentUnlink && isUnderParent(row, ops) ? ownerOf(row, ops) : undefined;
    const parent = owner ?? row;
    if (isPairLeg(parent, ops)) return null;
    const charges = ops.filter((op) => op.chargeOf === parent.tempId && op !== parent && !op.parentUnlink && !(op.op === 'edit' && op.markedDelete) && isUnderParent(op, ops));
    const group = [parent, ...charges];
    if (group.length < 2 || group.some((op) => op.op !== 'create')) return null;
    return group;
}

/**
 * After the row `tempId` changed in its form, the broker and the asset that changed — against `before`, its effective
 * values before the change — are written on every row of its all-new group (`newGroupOf`), both ways (66 TL-3b). Only
 * a changed field moves: a group already divergent is not straightened. The asset moves only when it is not empty and
 * the parent's type takes one, and only onto the rows whose type takes one. One exception (66 TL-16): when the row is the
 * group's parent and its new type has no asset (a deposit, a withdrawal) while it had one before, its new charges lose
 * the asset with it. An asset cleared by hand on a type that takes one does not move. A row that leaves its asset leaves the
 * event linked to it (`assetEventLink.ts`). The date never moves. Rows that do not
 * change keep their reference; outside an all-new group nothing changes. A row it writes loses the import todos on the fields it
 * wrote that its new values answer (`remainingTodos`); every other todo stays. `effective` reads a row as it is shown (a charge that follows its parent shows the
 * parent's values).
 */
export function syncNewGroup(ops: readonly PendingOp[], tempId: string, before: {broker_id: number; asset_id: number | null}, opts: {effective: (op: PendingOp) => DraftFields; assetAllowed: (type: string) => boolean}): PendingOp[] {
    const group = newGroupOf(ops, tempId);
    const row = ops.find((op) => op.tempId === tempId);
    if (!group || !row) return [...ops];
    const after = opts.effective(row);
    const broker = after.broker_id !== before.broker_id ? after.broker_id : undefined;
    const assetChanged = (after.asset_id ?? null) !== (before.asset_id ?? null) && after.asset_id != null && opts.assetAllowed(group[0].fields.type);
    // 66 TL-16: a parent whose new type has no asset drops it with its charges.
    const assetDropped = row === group[0] && before.asset_id != null && (after.asset_id ?? null) === null && !opts.assetAllowed(row.fields.type);
    const asset = assetChanged ? after.asset_id : assetDropped ? null : undefined;
    if (broker === undefined && asset === undefined) return [...ops];
    const members = new Set(group.map((op) => op.tempId));
    return ops.map((op) => {
        if (!members.has(op.tempId)) return op;
        const nextBroker = broker ?? op.fields.broker_id;
        const nextAsset = asset === null ? null : asset !== undefined && opts.assetAllowed(op.fields.type) ? asset : op.fields.asset_id;
        if (nextBroker === op.fields.broker_id && nextAsset === op.fields.asset_id) return op;
        const asset_event_id = eventAfterAssetChange(op.fields.asset_event_id, op.fields.asset_id, nextAsset);
        const next: PendingOp = {...op, fields: {...op.fields, broker_id: nextBroker, asset_id: nextAsset, asset_event_id}};
        // An imported row's todo on a field the sync wrote is answered, as `patchRowFromForm` does for the row of the form;
        // a todo on any other field stays — the user never opened this row.
        const written = new Set<string>();
        if (nextBroker !== op.fields.broker_id) written.add('broker_id');
        if (nextAsset !== op.fields.asset_id) written.add('asset_id');
        if (next.todos?.length) {
            const todos = next.todos.filter((todo) => !written.has(todo.field) || remainingTodos([todo], next.fields).length > 0);
            if (todos.length) next.todos = todos;
            else delete next.todos;
        }
        return next;
    });
}

/** The copies of the charges still linked under `parent` (`linkedChargesOf`: neither «del» nor «scollega», new ones
 *  included), in the order of the operations: each made by `makeCopy`, owned by the parent's copy and holding the values
 *  it was born with (`clonedFields`). */
export function cloneChargesUnder(parent: PendingOp, parentCopyTempId: string, ops: readonly PendingOp[], makeCopy: (charge: PendingOp) => PendingOp): PendingOp[] {
    return linkedChargesOf(parent, ops).map((charge) => {
        const copy = makeCopy(charge);
        return {...copy, chargeOf: parentCopyTempId, clonedFields: structuredClone(copy.fields)};
    });
}

/**
 * The page's clone intent (66 TL-3): `sources[i]` is the saved original of `clones[i]`.
 *   - a cloned charge whose saved parent is cloned too: under that parent's clone, part of the structure (`clonedFields`);
 *   - a cloned charge alone: free, a row of its own (66 TL-10, the developer: «non lasciamola collegata alla madre e non
 *     ricreiamo la madre»);
 *   - the charges read (`readCharges`, by `parent_transaction_id`) of each cloned source, not cloned themselves: copies
 *     made by `makeCreate`, under the source's clone (`clonedFields`). `null` (the read failed): none.
 * `expanded`: the clones that got charges (their group starts open: the user brought them). The clones keep their
 * order; each parent's read copies follow the clones.
 */
export function wireClonedRows(sources: readonly TXReadItem[], clones: readonly PendingOp[], readCharges: readonly TXReadItem[] | null, makeCreate: (tx: TXReadItem) => PendingOp): {ops: PendingOp[]; expanded: string[]} {
    const cloneOf = new Map<number, string>();
    sources.forEach((source, at) => {
        if (clones[at] && !cloneOf.has(source.id)) cloneOf.set(source.id, clones[at].tempId);
    });
    const expanded: string[] = [];
    const open = (tempId: string) => {
        if (!expanded.includes(tempId)) expanded.push(tempId);
    };
    const out: PendingOp[] = clones.map((clone, at) => {
        const parentId = sources[at]?.parent_transaction_id ?? null;
        if (parentId === null || parentId <= 0) return clone;
        const parentClone = cloneOf.get(parentId);
        if (parentClone === undefined || parentClone === clone.tempId) return clone;
        open(parentClone);
        return {...clone, chargeOf: parentClone, clonedFields: structuredClone(clone.fields)};
    });
    if (readCharges !== null) {
        const seen = new Set<number>(sources.map((source) => source.id));
        for (const charge of readCharges) {
            const parentId = charge.parent_transaction_id ?? null;
            const parentClone = parentId === null ? undefined : cloneOf.get(parentId);
            if (parentClone === undefined || seen.has(charge.id)) continue;
            seen.add(charge.id);
            const copy = makeCreate(charge);
            out.push({...copy, chargeOf: parentClone, clonedFields: structuredClone(copy.fields)});
            open(parentClone);
        }
    }
    return {ops: out, expanded};
}
