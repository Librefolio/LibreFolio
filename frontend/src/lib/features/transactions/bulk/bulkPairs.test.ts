/**
 * bulkPairs.test.ts — the pairs of the Bulk editor collapsed into one visible row (`collapsePairedOps`, 1.5 FS-E10b).
 * Written on the editor's code before the move, unchanged after it.
 */
import {describe, expect, it, vi} from 'vitest';
import type {TXReadItem} from '../types';
import type {PendingOp} from './txBulkTypes';
import {txStoreAddExtras} from '$lib/features/transactions/txStore.svelte';
import {collapsePairedOps} from './bulkPairs';
import {createOp, editOp, fieldsOf, row} from './bulkCharges.fixture';

// A receiver of a TRANSFER takes a cost; nothing else does here.
vi.mock('$lib/features/transactions/transactionTypeStore', async (importOriginal) => ({
    ...(await importOriginal<typeof import('$lib/features/transactions/transactionTypeStore')>()),
    getCostBasisRule: (type: string, side: 'from' | 'to' | 'self') => (type === 'TRANSFER' && side === 'to' ? 'optional' : 'forbidden'),
}));

/** Saved rows of this file only (ids 9xx), so the shared store holds no neighbour of theirs. */
const SENDER = row(901, 'CASH_TRANSFER', {related_transaction_id: 902, cash: {code: 'EUR', amount: '-100.000000'}});
const RECEIVER = row(902, 'CASH_TRANSFER', {related_transaction_id: 901, cash: {code: 'EUR', amount: '100.000000'}, broker_id: 88});
const ALONE = row(911, 'CASH_TRANSFER', {related_transaction_id: 912, cash: {code: 'EUR', amount: '-50.000000'}});
const ALONE_PARTNER = row(912, 'CASH_TRANSFER', {related_transaction_id: 911, cash: {code: 'EUR', amount: '50.000000'}, broker_id: 88});
/** Its partner is on a broker the user cannot read: not in the store. */
const BLIND = row(921, 'CASH_TRANSFER', {related_transaction_id: 922, partner_broker_id: 99, cash: {code: 'EUR', amount: '-70.000000'}});
txStoreAddExtras([SENDER, RECEIVER, ALONE, ALONE_PARTNER, BLIND] as TXReadItem[]);

function counter(start: number): () => number {
    let seq = start;
    return () => ++seq;
}

describe('collapsePairedOps', () => {
    it('hides the receiving half of a saved pair behind the sending one, whatever their order', () => {
        const ops = collapsePairedOps([editOp(RECEIVER), editOp(SENDER)], counter(0));
        const sender = ops.find((op) => op.tempId === 't-901')!;
        const receiver = ops.find((op) => op.tempId === 't-902')!;
        expect(ops).toHaveLength(2);
        expect(sender.pairedWith).toBeUndefined();
        expect(receiver.pairedWith).toBe('t-901');
        expect(sender.link_uuid).toBeTruthy();
        expect(receiver.link_uuid).toBe(sender.link_uuid);
    });

    it('adds the hidden partner of a saved half from the store, numbered by the editor', () => {
        const ops = collapsePairedOps([editOp(ALONE)], counter(40));
        expect(ops).toHaveLength(2);
        const partner = ops[1];
        expect(partner).toMatchObject({op: 'edit', txId: 912, markedDelete: false, pairedWith: 't-911', createdSeq: 41});
        expect(partner.link_uuid).toBe(ops[0].link_uuid);
        expect(partner.inaccessible).toBeUndefined();
    });

    it('adds a placeholder for a partner on a broker the user cannot read (W4b)', () => {
        const ops = collapsePairedOps([editOp(BLIND)], counter(0));
        expect(ops).toHaveLength(2);
        expect(ops[1]).toMatchObject({op: 'edit', txId: 922, pairedWith: 't-921', inaccessible: true, createdSeq: 1});
        expect(ops[1].fields).toMatchObject({type: 'CASH_TRANSFER', broker_id: 99, date: BLIND.date});
    });

    it('keeps a placeholder in the batch hidden behind the readable half (K-3b)', () => {
        const placeholder: PendingOp = {op: 'edit', txId: 901, markedDelete: false, tempId: 'blind', createdSeq: 0, fields: fieldsOf(SENDER), inaccessible: true};
        // the readable half is the receiver: by cash alone it would hide behind the placeholder
        const ops = collapsePairedOps([{...editOp(RECEIVER), tempId: 'seen'}, placeholder], counter(0));
        expect(ops.find((op) => op.tempId === 'blind')!.pairedWith).toBe('seen');
        expect(ops.find((op) => op.tempId === 'seen')!.pairedWith).toBeUndefined();
    });

    it('pairs two new rows of a clone by their shared link_uuid; the receiver of a TRANSFER takes an automatic cost', () => {
        const base = fieldsOf(row(0, 'TRANSFER', {cash: null}));
        const to = createOp('to', {...base, quantity: '3', cost_basis_mode: 'manual', cost_basis_override: {code: 'EUR', amount: '9'}}, {link_uuid: 'L1'});
        const from = createOp('from', {...base, quantity: '-3'}, {link_uuid: 'L1'});
        const ops = collapsePairedOps([to, from], counter(0));
        expect(ops.find((op) => op.tempId === 'to')!.pairedWith).toBe('from');
        expect(ops.find((op) => op.tempId === 'from')!.pairedWith).toBeUndefined();
        expect(ops.find((op) => op.tempId === 'to')!.fields).toMatchObject({cost_basis_mode: 'auto', cost_basis_override: null});
    });

    it('leaves a row without a partner as it is', () => {
        const lone = editOp(row(931, 'DEPOSIT', {cash: {code: 'EUR', amount: '10.000000'}}));
        expect(collapsePairedOps([lone], counter(0))).toEqual([lone]);
    });
});
