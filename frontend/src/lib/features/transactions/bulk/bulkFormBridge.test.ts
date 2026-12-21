/**
 * bulkFormBridge.test.ts — the bridge between the Bulk editor and its nested Form (1.5, FS-E10b): what the Form hands
 * back on «Apply» reaches the row it was opened on, or becomes a new row after «Add row». The editor's state is a plain
 * context here, as the editor hands it (`utils/core/stateContext.ts`).
 */
import {describe, expect, it, vi} from 'vitest';
import {readable} from 'svelte/store';
import type {PendingOp} from './txBulkTypes';
import {createBulkFormBridge, type BulkFormBridgeContext} from './bulkFormBridge.svelte';
import {createOp, editOp, fieldsOf, row} from './bulkCharges.fixture';

vi.mock('$lib/stores/app/notify.svelte', () => ({notify: vi.fn()}));
vi.mock('$lib/i18n', () => ({_: readable((key: string) => key)}));

const SAVED = row(941, 'DEPOSIT', {cash: {code: 'EUR', amount: '10.000000'}, description: 'as saved'});

function unused(name: string) {
    return () => {
        throw new Error(`${name} is not expected here`);
    };
}

function makeContext(ops: PendingOp[]) {
    const trigger = vi.fn();
    const invalidateSuggest = vi.fn();
    let seq = 0;
    const ctx = {
        ops,
        expandedParents: new Set<string>(),
        formOpen: false,
        formMode: 'create' as 'create' | 'edit',
        formItems: null,
        formEditingTempId: null as string | null,
        formKey: 0,
        formChargeEdits: true,
        formHighlightTxId: null,
        formHighlightKey: null,
        formDeletePreview: new Set<string>() as ReadonlySet<string>,
        chargesReadRequest: 0,
        confirmEditDeleteOpen: false,
        confirmEditDeleteRow: null,
        linkPanel: null,
        open: true,
        bulkLinkState: {kind: 'hidden'},
        visualRowLabels: new Map<string, string>(),
        chargesUnder: new Map<string, PendingOp[]>(),
        scheduler: {trigger},
        createOpEmpty: (): PendingOp => createOp(`new-${++seq}`, {...fieldsOf(SAVED), description: ''}),
        syncFollowers: (rows: PendingOp[]) => rows,
        deriveStatus: () => 'edited' as const,
        getPartnerOp: (mainTempId: string) => ctx.ops.find((op) => op.pairedWith === mainTempId),
        followedFields: (op: PendingOp) => op.fields,
        bulkRowRef: (op: PendingOp) => op.tempId,
        panelItem: unused('panelItem'),
        removeRow: unused('removeRow'),
        openGroup: unused('openGroup'),
        setRowDeleted: unused('setRowDeleted'),
        findSavedRow: unused('findSavedRow'),
        joinBaseline: unused('joinBaseline'),
        addSavedRows: unused('addSavedRows'),
        editOpFromTx: unused('editOpFromTx'),
        nextCreatedSeq: () => ++seq,
        opToTxLikeForForm: unused('opToTxLikeForForm'),
        ensureParentCharges: unused('ensureParentCharges'),
        handedGroupOf: unused('handedGroupOf'),
        parentChargesMissing: () => false,
        clearSelection: unused('clearSelection'),
        invalidateSuggest,
    } as unknown as BulkFormBridgeContext;
    return {ctx, trigger, invalidateSuggest};
}

/** What the Form hands back on «Apply» for a DEPOSIT: its fields as typed. */
const APPLIED = {broker_id: 77, type: 'DEPOSIT', date: '2026-11-02', quantity: '0', asset_id: 101, cash: {code: 'EUR', amount: '25.000000'}, tags: ['typed'], description: 'changed in the Form'};

describe('bulkFormBridge', () => {
    it('writes what the Form applies onto the row it was opened on, closes the Form and validates again', () => {
        const {ctx, trigger, invalidateSuggest} = makeContext([editOp(SAVED)]);
        ctx.formOpen = true;
        ctx.formEditingTempId = 't-941';
        createBulkFormBridge(ctx).handleFormPushed({...APPLIED});
        expect(ctx.ops).toHaveLength(1);
        expect(ctx.ops[0]).toMatchObject({op: 'edit', txId: 941, tempId: 't-941'});
        expect(ctx.ops[0].fields).toMatchObject({date: '2026-11-02', cash: {code: 'EUR', amount: '25.000000'}, tags: ['typed'], description: 'changed in the Form'});
        expect(ctx.formOpen).toBe(false);
        expect(ctx.formEditingTempId).toBeNull();
        expect(trigger).toHaveBeenCalledWith('change');
        expect(invalidateSuggest).toHaveBeenCalledOnce();
    });

    it('adds a new row after «Add row», leaving the others as they are', () => {
        const before = editOp(SAVED);
        const {ctx} = makeContext([before]);
        const bridge = createBulkFormBridge(ctx);
        bridge.openAddRowForm();
        expect(ctx).toMatchObject({formOpen: true, formMode: 'create', formEditingTempId: null, formKey: 1, chargesReadRequest: 1});
        bridge.handleFormPushed({...APPLIED});
        expect(ctx.ops).toHaveLength(2);
        expect(ctx.ops[0]).toBe(before);
        expect(ctx.ops[1]).toMatchObject({op: 'create', fields: {description: 'changed in the Form', date: '2026-11-02'}});
    });
});
