/**
 * bulkPairs.ts — the pairs of the Bulk editor collapsed into one visible row (1.5, FS-E10b, moved out of
 * `TransactionBulkModal` unchanged): two saved halves found by `related_transaction_id`, a saved half whose partner is
 * only in the store (or on a broker the user cannot read, W4b), and two new rows of a clone sharing a `link_uuid`.
 *
 * The editor's counter of new rows (`nextCreatedSeq`) is the one thing it hands in.
 */
import {txStoreGet} from '$lib/features/transactions/txStore.svelte';
import {getCostBasisRule} from '$lib/features/transactions/transactionTypeStore';
import {generateUUID} from '$lib/utils/core/uuid';
import type {PendingOp} from './txBulkTypes';
import {fieldsFromTx, opTxId} from './bulkRowModel';

/** Collapse paired drafts in an array: detect partners via
 *  related_transaction_id, keep the "from" half as visible, make the "to"
 *  half a hidden partner (pairedWith). For solo drafts with a partner in
 *  txStore, create a hidden partner op from the store data. */
export function collapsePairedOps(opArr: PendingOp[], nextCreatedSeq: () => number): PendingOp[] {
    const idToIdx = new Map<number, number>();
    opArr.forEach((d, i) => {
        const _id = opTxId(d);
        if (_id != null) idToIdx.set(_id, i);
    });
    const toHide = new Set<number>(); // indices that become hidden partners
    for (let i = 0; i < opArr.length; i++) {
        if (toHide.has(i)) continue;
        const d = opArr[i];
        const partnerId = (d.op === 'edit' ? txStoreGet(d.txId) : undefined)?.related_transaction_id;
        if (partnerId == null) continue;
        const pIdx = idToIdx.get(partnerId);
        if (pIdx == null || pIdx === i || toHide.has(pIdx)) continue;
        // K-3b: a W4b placeholder (the half on a broker the user cannot read) has no row in the store, so the direction
        // test below would read its cash as 0 and hide a readable receiver behind it: after a reset the pair left the
        // grid. As in the first build (pass 2), the placeholder is always the hidden partner of the readable half.
        if (opArr[pIdx].inaccessible) {
            const sharedUuid = generateUUID();
            d.link_uuid = sharedUuid;
            opArr[pIdx].link_uuid = sharedUuid;
            opArr[pIdx].pairedWith = d.tempId;
            toHide.add(pIdx);
            continue;
        }
        // Determine from/to: "from" = negative cash or negative qty (the sender)
        const cashAmt = Number((d.op === 'edit' ? txStoreGet(d.txId) : undefined)?.cash?.amount ?? 0);
        const partnerCashAmt = Number((opArr[pIdx].op === 'edit' ? txStoreGet(opArr[pIdx].txId) : undefined)?.cash?.amount ?? 0);
        let fromIdx = i,
            toIdx = pIdx;
        if (cashAmt > 0 && partnerCashAmt <= 0) {
            fromIdx = pIdx;
            toIdx = i;
        } else if (cashAmt === 0 && partnerCashAmt === 0) {
            if (Number((d.op === 'edit' ? txStoreGet(d.txId) : undefined)?.quantity ?? 0) > 0) {
                fromIdx = pIdx;
                toIdx = i;
            }
        }
        // Mark "to" as hidden partner of "from"
        opArr[toIdx].pairedWith = opArr[fromIdx].tempId;
        // Generate shared link_uuid for WAC payload
        const sharedUuid = generateUUID();
        opArr[fromIdx].link_uuid = sharedUuid;
        opArr[toIdx].link_uuid = sharedUuid;
        toHide.add(toIdx);
    }
    // For remaining edit drafts with DB partner not in batch, create hidden partner op from txStore
    for (const d of opArr) {
        if (d.pairedWith) continue; // already a partner
        if (d.op !== 'edit') continue;
        const relId = txStoreGet(d.txId)?.related_transaction_id;
        if (relId == null) continue;
        if (idToIdx.has(relId)) continue; // partner already in batch
        const partnerTx = txStoreGet(relId);
        if (!partnerTx) {
            // W4b: partner not in txStore — likely on inaccessible broker
            const mainTx = txStoreGet(d.txId);
            const pBrokerId = mainTx?.partner_broker_id;
            if (pBrokerId) {
                const sharedUuid = generateUUID();
                d.link_uuid = sharedUuid;
                const placeholderOp: PendingOp = {
                    op: 'edit',
                    txId: relId,
                    markedDelete: false,
                    tempId: generateUUID(),
                    createdSeq: nextCreatedSeq(),
                    fields: {type: mainTx.type, broker_id: pBrokerId, date: mainTx.date} as any,
                    pairedWith: d.tempId,
                    link_uuid: sharedUuid,
                    inaccessible: true,
                };
                opArr.push(placeholderOp);
            }
            continue;
        }
        // Create a hidden edit op for the partner
        const sharedUuid = generateUUID();
        d.link_uuid = sharedUuid;
        const partnerOp: PendingOp = {
            op: 'edit',
            txId: relId,
            markedDelete: false,
            tempId: generateUUID(),
            createdSeq: nextCreatedSeq(),
            fields: fieldsFromTx(partnerTx),
            pairedWith: d.tempId,
            link_uuid: sharedUuid,
        };
        opArr.push(partnerOp);
    }
    // Pass 3: collapse create ops with shared link_uuid (clone path)
    const linkUuidMap = new Map<string, number>();
    for (let i = 0; i < opArr.length; i++) {
        const op = opArr[i];
        if (op.op !== 'create' || op.pairedWith) continue;
        const uuid = op.link_uuid as string | undefined;
        if (!uuid) continue;
        const prev = linkUuidMap.get(uuid);
        if (prev !== undefined) {
            // Determine from/to: negative cash or qty = sender (from)
            const cashI = Number(op.fields.cash?.amount ?? 0);
            const cashP = Number(opArr[prev].fields.cash?.amount ?? 0);
            const qtyI = Number(op.fields.quantity ?? 0);
            let fromIdx = prev,
                toIdx = i;
            if (cashI < 0 || (cashI === 0 && cashP === 0 && qtyI < 0)) {
                fromIdx = i;
                toIdx = prev;
            }
            opArr[toIdx].pairedWith = opArr[fromIdx].tempId;
            // Derive cost_basis_mode for receiver (to) side using backend rules
            const toQty = Number(opArr[toIdx].fields.quantity ?? 0);
            if (toQty > 0) {
                const toCbRule = getCostBasisRule(opArr[toIdx].fields.type, 'to');
                if (toCbRule !== 'forbidden') {
                    opArr[toIdx].fields.cost_basis_mode = 'auto';
                    opArr[toIdx].fields.cost_basis_override = null;
                }
            }
        } else {
            linkUuidMap.set(uuid, i);
        }
    }
    return opArr;
}
