/**
 * bulkRowActions — the Bulk editor's row actions read and write the editor's state through the context (1.5, FS-E10a).
 *
 * The case: «Split pair» on a saved pair, a new charge linked under one half while the split waits for the save, then
 * «Undo split». The split queues itself and shows the hidden half next to the row; the undo takes the split back, hides the
 * half again, and the charge — which would now hang under a leg of a pair (rule 8) — loses its link, with the `paired`
 * event. Every change reaches the editor through the context's setters: the test's context is a plain object, so a
 * write that missed it would leave these values unchanged.
 */
import {beforeEach, describe, expect, it, vi} from 'vitest';
import {readable} from 'svelte/store';
import type {DraftFields, PendingOp} from './txBulkTypes';
import {createBulkRowActions, type BulkRowActionsContext, type PendingSplit} from './bulkRowActions.svelte';

const {notifySpy} = vi.hoisted(() => ({notifySpy: vi.fn()}));
vi.mock('$lib/stores/app/notify.svelte', () => ({notify: notifySpy}));
// The messages are the keys: the case asserts the event, never a translated text.
vi.mock('$lib/i18n', () => ({_: readable((key: string) => key)}));

function fields(type: string, extra: Partial<DraftFields> = {}): DraftFields {
    return {broker_id: 7, asset_id: null, type: type as DraftFields['type'], date: '2026-12-01', quantity: '0', cash: {code: 'EUR', amount: '10'}, tags: [], description: '', asset_event_id: null, cost_basis_override: null, cost_basis_mode: null, ...extra};
}

/** A saved CASH_TRANSFER pair as the Bulk holds it: one visible half, its partner hidden behind it, and a third row. */
function savedPair(): {from: PendingOp; to: PendingOp; other: PendingOp} {
    const from: PendingOp = {op: 'edit', txId: 801, tempId: 't-801', createdSeq: 1, markedDelete: false, fields: fields('CASH_TRANSFER')};
    const other: PendingOp = {op: 'edit', txId: 803, tempId: 't-803', createdSeq: 2, markedDelete: false, fields: fields('DEPOSIT')};
    const to: PendingOp = {op: 'edit', txId: 802, tempId: 't-802', createdSeq: 3, markedDelete: false, fields: fields('CASH_TRANSFER', {broker_id: 8}), pairedWith: 't-801'};
    return {from, to, other};
}

function makeContext(ops: PendingOp[]): BulkRowActionsContext & {pendingSplits: PendingSplit[]} {
    const unused = (): never => {
        throw new Error('not used by this case');
    };
    // The context's functions are taken out of it (the editor hands plain functions): this one reads `ctx` by name.
    const ctx: BulkRowActionsContext & {pendingSplits: PendingSplit[]} = {
        ops,
        expandedParents: new Set(),
        pendingSplits: [],
        pendingPromotes: [],
        chargesReadFailed: new Set(),
        deletePanel: null,
        open: true,
        chargesInFlight: new Set(),
        chargesLoadGeneration: 0,
        chargesReadOf: () => undefined,
        editOpFromTx: unused,
        nextCreatedSeq: unused,
        collapsePairedOps: unused,
        syncFollowers: unused,
        getPartnerOp: (mainTempId) => ctx.ops.find((op) => op.pairedWith === mainTempId),
        deriveStatus: unused,
        followedFields: unused,
        parentChargesMissing: () => false,
        ensureParentCharges: unused,
        restartChargesLoad: unused,
        loadMissingCharges: unused,
        notifyCloneChargesUnread: unused,
        bulkRowRef: (op) => `#${op.op === 'edit' ? op.txId : op.tempId}`,
        panelItem: unused,
        clearSelection: unused,
        invalidateSuggest: vi.fn(),
    };
    return ctx;
}

describe('bulkRowActions — split a saved pair, link a charge under a half, undo the split', () => {
    beforeEach(() => notifySpy.mockClear());

    it('the split queues itself and shows the partner next to the row, through the context', () => {
        const {from, to, other} = savedPair();
        const ctx = makeContext([from, other, to]);
        const actions = createBulkRowActions(ctx);

        actions.handleSplitRow(from);

        expect(ctx.pendingSplits).toEqual([{id_a: 801, id_b: 802, originalType: 'CASH_TRANSFER'}]);
        expect(ctx.ops.map((op) => op.tempId)).toEqual(['t-801', 't-802', 't-803']);
        expect(ctx.ops.find((op) => op.tempId === 't-802')?.pairedWith).toBeUndefined();
        expect(ctx.invalidateSuggest).toHaveBeenCalled();
    });

    it('«Undo split» hides the partner again and unlinks the charge linked meanwhile under a half', () => {
        const {from, to, other} = savedPair();
        const ctx = makeContext([from, other, to]);
        const actions = createBulkRowActions(ctx);
        actions.handleSplitRow(from);
        // While the split waits for the save, a new FEE is linked under the visible half (a parent again for now).
        const fee: PendingOp = {op: 'create', tempId: 'n-fee', createdSeq: 4, fields: fields('FEE', {cash: {code: 'EUR', amount: '1'}}), link_uuid: null, chargeOf: 't-801'};
        ctx.ops = [...ctx.ops, fee];

        actions.undoSplit(from);

        expect(ctx.pendingSplits).toEqual([]);
        expect(ctx.ops.find((op) => op.tempId === 't-802')?.pairedWith).toBe('t-801');
        const charge = ctx.ops.find((op) => op.tempId === 'n-fee');
        expect(charge?.chargeOf).toBeUndefined();
        expect(charge?.parentUnlink).toBeUndefined();
        expect(notifySpy).toHaveBeenCalledTimes(1);
        expect(notifySpy.mock.calls[0][0]).toMatchObject({name: 'tx.bulk.undo-split.charge.kept-unlinked', detail: {parentTempId: 't-801'}});
    });

    it('the open groups change through the context: «toggle» opens and closes, «open» never closes', () => {
        const ctx = makeContext([]);
        const actions = createBulkRowActions(ctx);
        actions.toggleGroup('p-1');
        expect([...ctx.expandedParents]).toEqual(['p-1']);
        actions.openGroup('p-1');
        expect([...ctx.expandedParents]).toEqual(['p-1']);
        actions.toggleGroup('p-1');
        expect([...ctx.expandedParents]).toEqual([]);
    });
});
