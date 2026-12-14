/** The saved rows the Bulk editor opens with, from the intent it was opened with. */
import {getTypeRule} from '$lib/features/transactions/transactionTypeStore';
import {txStoreGet} from '$lib/features/transactions/txStore.svelte';
import {generateUUID} from '$lib/utils/core/uuid';
import type {TXReadItem} from '../types';
import type {WorkspaceIntent} from './TransactionBulkModal.svelte';

/** Resolve initialRows from intent (if provided) or use legacy initialRows prop. */
export function resolveInitialRows(intent: WorkspaceIntent | undefined): {rows: TXReadItem[]; status?: 'delete'; autoForm: string | null; cloneSources?: TXReadItem[]} {
    if (intent) {
        if (intent.action === 'create') {
            return {rows: [], autoForm: 'create'};
        }
        if (intent.action === 'import') {
            return {rows: [], autoForm: null};
        }
        const txIds = intent.txIds;
        const resolved: TXReadItem[] = [];
        const seen = new Set<number>();
        for (const id of txIds) {
            const tx = txStoreGet(id);
            if (!tx || seen.has(id)) continue;
            seen.add(id);
            resolved.push(tx);
            // Auto-include partner for edit/delete
            if (intent.action !== 'clone' && tx.related_transaction_id != null && !seen.has(tx.related_transaction_id)) {
                const partner = txStoreGet(tx.related_transaction_id);
                if (partner) {
                    resolved.push(partner);
                    seen.add(partner.id);
                }
            }
        }
        if (intent.action === 'delete') {
            return {rows: resolved, status: 'delete', autoForm: null};
        }
        if (intent.action === 'clone') {
            // B2-fix: auto-include partner for paired clone
            for (const id of txIds) {
                const tx = txStoreGet(id);
                if (tx?.related_transaction_id != null && !seen.has(tx.related_transaction_id)) {
                    const partner = txStoreGet(tx.related_transaction_id);
                    if (partner) {
                        resolved.push(partner);
                        seen.add(partner.id);
                    }
                }
            }
            // T3 (02/09): the original date is PRESERVED on clone — duplication is
            // how users fix a misclassified historical row, and resetting to
            // today destroyed exactly the field they needed to keep.
            // A pair of the ledger is cloned as a pair: one fresh link_uuid for each pair whose two halves are
            // both selected. A single row gets none, whatever the type of the rows beside it.
            const selectedIds = new Set(resolved.map((r) => r.id));
            const cloneLinks = new Map<number, string>();
            for (const r of resolved) {
                const partnerId = r.related_transaction_id;
                if (partnerId == null || !selectedIds.has(partnerId) || cloneLinks.has(r.id)) continue;
                const link = generateUUID();
                cloneLinks.set(r.id, link);
                cloneLinks.set(partnerId, link);
            }
            const cloned = resolved.map((r) => {
                const c = {...r, id: 0, related_transaction_id: null} as TXReadItem;
                // Bug6-fix: reset quantity when the type requires qty=0 (e.g. INTEREST)
                const rule = getTypeRule(r.type);
                if (rule.quantityRule === 'zero') c.quantity = '0';
                const link = cloneLinks.get(r.id);
                if (link) (c as any).link_uuid = link;
                return c;
            });
            // 66 TL-3: the originals, aligned with their clones, so the charges' structure is carried over.
            return {rows: cloned, autoForm: cloned.length === 1 ? 'create' : null, cloneSources: resolved};
        }
        // edit — auto-open FormModal only for single-row intent (user selected 1 row)
        return {rows: resolved, autoForm: txIds.length === 1 ? 'edit' : null};
    }
    throw new Error('BulkModal: intent prop is required');
}
