/**
 * bulkPayloads — what the Bulk editor sends for the linked charges of a parent (project 66): the amounts, their signs and
 * the link, read on the payload the editor really builds (`createBulkPayloads`), from operations like its own.
 *
 * A charge is a row of the batch: a new one is a create that names its parent, a saved one is an update of what changed
 * plus the link when the link changes, a deleted one is a delete. The editor holds cash as a magnitude; the type's rule
 * gives it its sign on the way out.
 *
 * Every expectation is a literal: the test never calculates its own answer. No runes, no DOM: the two stores the payload
 * reads (the saved rows and the types' rules) are stubbed.
 */
import {describe, expect, it, vi} from 'vitest';

vi.mock('$lib/features/transactions/txStore.svelte', async () => {
    const {get} = await import('./bulkCharges.fixture');
    return {txStoreGet: get};
});

vi.mock('$lib/features/transactions/transactionTypeStore', () => {
    // FEE and TAX as the backend declares them (cash out, no quantity, an asset optional), and a BUY.
    const charge = {assetField: 'optional', cashField: 'required', quantityRule: 'zero', cashSign: 'negative', eventLinkable: false, requiresPair: false, costBasisMode: 'forbidden'};
    const buy = {...charge, assetField: 'required', quantityRule: 'positive'};
    return {getTypeRule: (type: string) => (type === 'BUY' ? buy : charge), getCostBasisRule: () => 'forbidden'};
});

import {createBulkPayloads} from './bulkPayloads';
import {BUY_A, createOp, editOp, FEE_A, FEE_FREE, newBuyFields} from './bulkCharges.fixture';
import type {DraftFields, PendingOp} from './txBulkTypes';

/** The payload of the operations, as the editor builds it. */
function payloadFor(ops: PendingOp[]) {
    return createBulkPayloads({ops, pendingSplits: [], pendingPromotes: [], hasChargeLinks: true, getPartnerOp: () => undefined}).getBulkContextExcluding(null);
}

/** The fields of a new charge as the editor holds them: the amount as a magnitude, no quantity. */
function newCharge(over: Partial<DraftFields> = {}): DraftFields {
    return {...newBuyFields(), type: 'FEE', quantity: '0', cash: {code: 'EUR', amount: '5'}, description: '', ...over};
}

/** The saved FEE of `BUY_A` (EUR 1.5, note «fee A»), under its own parent, with these values in the editor. */
function savedFee(over: Partial<DraftFields> = {}, extra: {parentUnlink?: boolean; markedDelete?: boolean} = {}): PendingOp {
    const op = editOp(FEE_A, {chargeOf: `t-${BUY_A.id}`, ...extra});
    return {...op, fields: {...op.fields, ...over}};
}

describe('createBulkPayloads — the creates of linked charges', () => {
    it('signs a new charge by its rule, under a saved parent: the link by id, a blank note left out', () => {
        const fee = createOp('new-fee', newCharge({description: '   '}), {chargeOf: `t-${BUY_A.id}`});

        expect(payloadFor([editOp(BUY_A), fee]).creates).toEqual([{broker_id: 77, asset_id: 101, type: 'FEE', date: '2026-10-20', quantity: '0', cash: {code: 'EUR', amount: '-5'}, parent_transaction_id: BUY_A.id}]);
    });

    it('names a new parent by its ref, keeps a written note, and leaves the asset out when there is none', () => {
        const parent = createOp('new-buy', {...newBuyFields(), asset_id: null});
        const tax = createOp('new-tax', newCharge({type: 'TAX', asset_id: null, cash: {code: 'USD', amount: '2.5'}, description: ' broker tax '}), {chargeOf: 'new-buy'});

        const [, sent] = payloadFor([parent, tax]).creates;

        expect(sent).toEqual({broker_id: 77, type: 'TAX', date: '2026-10-20', quantity: '0', cash: {code: 'USD', amount: '-2.5'}, description: 'broker tax', parent_ref: 'new-buy'});
    });
});

describe('createBulkPayloads — the updates of saved charges', () => {
    it('sends nothing for a charge left as it is, the same amount written another way included', () => {
        const same = savedFee({cash: {code: 'EUR', amount: '1.50'}});

        expect(payloadFor([editOp(BUY_A), same])).toEqual({creates: [], updates: [], deletes: []});
    });

    it.each([
        ['the amount', {cash: {code: 'EUR', amount: '7'}}, {cash: {code: 'EUR', amount: '-7'}}],
        ['the currency alone', {cash: {code: 'USD', amount: '1.5'}}, {cash: {code: 'USD', amount: '-1.5'}}],
        ['the type', {type: 'TAX'}, {type: 'TAX'}],
        ['the note', {description: 'fee A, corrected'}, {description: 'fee A, corrected'}],
    ] as const)('sends only %s when only that changed, never the link already saved', (_label, typed, sent) => {
        expect(payloadFor([editOp(BUY_A), savedFee(typed)]).updates).toEqual([{id: FEE_A.id, ...sent}]);
    });

    it('keeps what was typed on an unlinked charge in the same update as the unlink', () => {
        const unlinked = savedFee({type: 'TAX', cash: {code: 'EUR', amount: '9'}, description: 'x'}, {parentUnlink: true});

        expect(payloadFor([editOp(BUY_A), unlinked]).updates).toEqual([{id: FEE_A.id, type: 'TAX', cash: {code: 'EUR', amount: '-9'}, description: 'x', parent_transaction_id: 0}]);
    });

    it('sends the changed amount together with a new link', () => {
        const picked = editOp(FEE_FREE, {chargeOf: `t-${BUY_A.id}`});
        const changed = {...picked, fields: {...picked.fields, cash: {code: 'EUR', amount: '9'}}};

        expect(payloadFor([editOp(BUY_A), changed]).updates).toEqual([{id: FEE_FREE.id, cash: {code: 'EUR', amount: '-9'}, parent_transaction_id: BUY_A.id}]);
    });

    it('deletes a saved charge by id and sends none of its edits', () => {
        const gone = savedFee({cash: {code: 'EUR', amount: '99'}, description: 'x'}, {markedDelete: true});

        expect(payloadFor([editOp(BUY_A), gone])).toEqual({creates: [], updates: [], deletes: [FEE_A.id]});
    });
});
