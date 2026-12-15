/**
 * The bridge from the import wizard to the Bulk's rows: one TXCreateItem as one 'create' row, then the pairs and the
 * parent/charge links of one hand-over. The creation counter and the queued splits belong to the editor: passed in.
 */
import {type TransactionTypeCode, getTypeRule} from '$lib/features/transactions/transactionTypeStore';
import {applySign, exactDecimalSign, magnitudeForRule} from '$lib/features/transactions/txPayloadHelpers';
import {txStoreGet} from '$lib/features/transactions/txStore.svelte';
import {canEditBroker} from '$lib/stores/reference/brokerStore';
import type {TransactionCreateItem} from '$lib/types';
import {generateUUID} from '$lib/utils/core/uuid';
import {bulkLinkSelection, linkInBulk} from './bulkCharges';
import {quantityText} from './bulkRowModel';
import {postSplitType, type QueuedSplit} from './splitTypes';
import type {PendingOp} from './txBulkTypes';

/** Convert a TXCreateItem (from BRIM parse) to a PendingOp 'create' row.
 *  Signs are converted to display values (BulkModal convention: positive display,
 *  sign applied on commit/validate via getTypeRule().quantityRule + cashSign). */
export function txCreateItemToPendingOp(tx: TransactionCreateItem, nextCreatedSeq: () => number): PendingOp {
    const rule = getTypeRule(tx.type);

    // Quantity: convert storage sign → display sign
    let qty = String(tx.quantity ?? '0');
    if (rule.quantityRule === 'negative' && exactDecimalSign(qty) === -1) qty = quantityText(applySign(String(qty), 'positive'));

    // Cash: convert storage sign → display sign
    let cash: {code: string; amount: string} | null = null;
    const rawCash = tx.cash && !Array.isArray(tx.cash) ? tx.cash : null;
    if (rawCash) {
        // B-47: the editor's convention (W-B65), as in `fieldsFromTx`: exact, never through Number.
        cash = {code: String(rawCash.code), amount: magnitudeForRule(String(rawCash.amount), rule.cashSign)};
    }

    // cost_basis_override
    const rawCbo = tx.cost_basis_override && !Array.isArray(tx.cost_basis_override) ? tx.cost_basis_override : null;
    const cbo = rawCbo ? {code: String((rawCbo as any).code ?? ''), amount: String((rawCbo as any).amount ?? '')} : null;

    // cost_basis_mode
    const rawCbm = tx.cost_basis_mode && !Array.isArray(tx.cost_basis_mode) ? tx.cost_basis_mode : null;
    const cbMode = (rawCbm as 'auto' | 'auto-detail' | 'manual' | null | undefined) ?? null;
    // BulkModal only uses 'auto' | 'manual' | null
    const cbDisplay: 'auto' | 'manual' | null = cbMode === 'auto-detail' ? 'auto' : (cbMode ?? null);

    // asset_id: only accept plain number (no arrays, no null for typed ops)
    const assetId = typeof tx.asset_id === 'number' ? tx.asset_id : null;

    // link_uuid
    const linkUuid = tx.link_uuid && !Array.isArray(tx.link_uuid) ? String(tx.link_uuid) : null;

    return {
        op: 'create',
        tempId: generateUUID(),
        createdSeq: nextCreatedSeq(),
        link_uuid: linkUuid,
        fields: {
            broker_id: tx.broker_id,
            asset_id: assetId,
            type: tx.type as TransactionTypeCode,
            date: tx.date,
            quantity: qty,
            cash,
            tags: Array.isArray(tx.tags) ? (tx.tags as string[]).filter((t): t is string => typeof t === 'string') : [],
            description: String(tx.description ?? ''),
            asset_event_id: typeof tx.asset_event_id === 'number' ? tx.asset_event_id : null,
            cost_basis_override: cbo,
            cost_basis_mode: cbDisplay,
        },
    };
}

/** Link paired ops by shared link_uuid: second op becomes hidden partner. */
export function linkPairedImportOps(newOps: PendingOp[]): PendingOp[] {
    const byUuid = new Map<string, PendingOp[]>();
    for (const op of newOps) {
        if (op.link_uuid) {
            const list = byUuid.get(op.link_uuid) ?? [];
            list.push(op);
            byUuid.set(op.link_uuid, list);
        }
    }
    for (const pair of byUuid.values()) {
        if (pair.length === 2) {
            pair[1].pairedWith = pair[0].tempId;
        }
    }
    return newOps;
}

/**
 * 66 P1b: the names of ONE hand-over become the Bulk's links. A row carrying `ref` is a parent, a row naming it in
 * `parent_ref` its charge (`chargeOf`), when the Bulk's own rule accepts the group (`bulkLinkSelection` → `ok`, the
 * same answer «Link» gets); otherwise the charges stay free. A name carried by two rows links nothing. No
 * `followsParent`: an imported charge keeps its values. The groups start closed (an import brings its charges
 * closed); the names are not kept, so two hand-overs never cross. `newOps[i]` is the op of `creates[i]`.
 */
export function linkImportedCharges(all: PendingOp[], creates: ReadonlyArray<{tx: TransactionCreateItem}>, newOps: readonly PendingOp[], pendingSplits: readonly QueuedSplit[]): PendingOp[] {
    const named = (value: unknown): string | null => (typeof value === 'string' && value !== '' ? value : null);
    const parentByName = new Map<string, PendingOp | null>();
    const chargesByName = new Map<string, PendingOp[]>();
    creates.forEach((item, i) => {
        const names = item.tx as {ref?: string | null; parent_ref?: string | null};
        const ref = named(names.ref);
        if (ref) parentByName.set(ref, parentByName.has(ref) ? null : newOps[i]);
        const parentRef = named(names.parent_ref);
        if (parentRef) chargesByName.set(parentRef, [...(chargesByName.get(parentRef) ?? []), newOps[i]]);
    });
    let result = all;
    for (const [name, charges] of chargesByName) {
        const parent = parentByName.get(name);
        const own = charges.filter((c) => c !== parent);
        if (!parent || own.length === 0) continue;
        const current = (op: PendingOp) => result.find((d) => d.tempId === op.tempId) ?? op;
        // Charge by charge, as the backend judges a link (66 P1b §6.1): one charge that breaks a rule (another
        // asset) stays free and never takes the link away from its siblings.
        const valid = own.filter((charge) => {
            const state = bulkLinkSelection([current(parent), current(charge)], result, txStoreGet, {roleOf: (type) => getTypeRule(type).chargeRole, canEdit: (brokerId) => canEditBroker(brokerId)}, (op) => postSplitType(op, pendingSplits));
            // The parent must be the row that carried the name: the rule picks the parent by type.
            return state.kind === 'ok' && state.parent.tempId === parent.tempId;
        });
        if (valid.length === 0) continue;
        result = linkInBulk(result, current(parent), valid.map(current));
    }
    return result;
}
