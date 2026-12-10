/**
 * bulkCharges — the linked charges of the Bulk editor, as operations (project 66, F7-b, model H).
 *
 * A charge (a FEE or a TAX) brought into the Bulk is a `PendingOp` of its own, owned by its parent through `chargeOf` (the
 * parent's `tempId`), never through `pairedWith`. The link that changes lives on the charge: `parentUnlink` («scollega»:
 * the payload sends `parent_transaction_id: 0`), `parentLinkId` (a saved parent absent from the Bulk), and a create born
 * in its parent's form carries `followsParent`. This module is the pure half of that model (contract 66-F7 §10, corrected
 * by §11):
 *
 *   - `adoptCharges`      a present parent adopts its saved charges, recognised by their saved `parent_transaction_id`;
 *                         a `parentLinkId` turns into `chargeOf` once its parent arrives. Pairs untouched. Idempotent.
 *   - `remapChargeOf`     a reset regenerates the parent's `tempId`: its charges follow it (§11.2).
 *   - `isUnderParent`     the one predicate of «sits under its parent» (§11.7).
 *   - `chargeDraftsFor`   the parent's form gets its charges as `ChargeDraft[]` (`txCharges.ts`).
 *   - `applyChargeDrafts` the form's answer back onto the operations: one way, nothing typed is lost.
 *   - `chargeParentFields`/`parentNeedsRef` what the payload of a charge carries to name its parent, and which creates
 *                         need a `ref`.
 *   - `foldBulkCharges`   (F7-c1) the grid's rows: the top-level rows in order, each open parent followed by its
 *                         charges (`isUnderParent`), in the order of the operations.
 *   - `rowAnchor`         (F7-c1) the row on screen that stands for an operation: a charge under a closed parent → the
 *                         parent; open → itself; otherwise `pairedWith ?? tempId`.
 *   (`chargeUnlinkList`, the F6 banner's list, is gone in F7-c1: the indented «scollega» rows replace the banner.)
 *
 * And the five invariants of the payload (§3 + §11.2), checked on a payload built by applying `chargeParentFields` to
 * operations that the module itself produced: every id once across updates and deletes; a deleted parent leaves each of
 * its saved charges deleted or unlinked; every `parent_ref` names a `ref` of the same batch; no charge kept twice; every
 * `chargeOf` names an operation present. The checker is proved to bite, on one bad payload per invariant.
 *
 * RED until `bulkCharges.ts` exists and `PendingOp` gains `chargeOf`, `parentUnlink`, `parentLinkId`, `followsParent`.
 */
import {describe, expect, it, vi} from 'vitest';
import type {TXReadItem} from '../types';
import type {DraftFields, PendingOp} from './txBulkTypes';
import {chargeFromPicked, chargesFromRows, type ChargeDraft} from '../form/txCharges';
import {magnitudeForRule, type ImportTodo} from '../txPayloadHelpers';
import {adoptCharges, applyChargeDrafts, chargeDraftsFor, chargeParentFields, isUnderParent, parentNeedsRef, remapChargeOf} from './bulkCharges';
// F7-c1: the two functions it adds, read through the namespace so that while they do not exist only their own cases fail.
import * as bulkChargesModule from './bulkCharges';

// ---------------------------------------------------------------------------
// Fixtures: a store of saved rows, and operations built from them
// ---------------------------------------------------------------------------

function row(id: number, type: string, extra: Partial<TXReadItem> = {}): TXReadItem {
    return {
        id,
        broker_id: 77,
        asset_id: 101,
        type,
        date: '2026-10-01',
        quantity: type === 'BUY' ? '2.000000' : '0',
        cash: {code: 'EUR', amount: '-10.000000'},
        related_transaction_id: null,
        partner_broker_id: null,
        parent_transaction_id: null,
        charges_count: 0,
        tags: [],
        description: `saved ${type} ${id}`,
        cost_basis_override: null,
        asset_event_id: null,
        ...extra,
    };
}

/** A saved BUY with two charges, a FEE and a TAX. */
const BUY_A = row(501, 'BUY', {charges_count: 2});
const FEE_A = row(502, 'FEE', {parent_transaction_id: 501, cash: {code: 'EUR', amount: '-1.500000'}, description: 'fee A'});
const TAX_A = row(503, 'TAX', {parent_transaction_id: 501, cash: {code: 'EUR', amount: '-0.250000'}, description: 'tax A'});
/** Another saved BUY with one FEE. */
const BUY_B = row(511, 'BUY', {date: '2026-10-05', charges_count: 1});
const FEE_B = row(512, 'FEE', {parent_transaction_id: 511, date: '2026-10-05', cash: {code: 'EUR', amount: '-2.000000'}, description: 'fee B'});
/** A saved FEE that belongs to no parent. */
const FEE_FREE = row(520, 'FEE', {cash: {code: 'EUR', amount: '-3.000000'}, description: 'fee free'});
/** A saved TRANSFER pair: never touched by the charges. */
const PAIR_FROM = row(530, 'TRANSFER', {related_transaction_id: 531, cash: null, quantity: '-1.000000'});
const PAIR_TO = row(531, 'TRANSFER', {related_transaction_id: 530, cash: null, quantity: '1.000000', broker_id: 88});

const STORE = new Map<number, TXReadItem>([BUY_A, FEE_A, TAX_A, BUY_B, FEE_B, FEE_FREE, PAIR_FROM, PAIR_TO].map((r) => [r.id, r]));
const get = (id: number): TXReadItem | undefined => STORE.get(id);

/** The fields of a saved row as the editor holds them: amounts as magnitudes (`fieldsFromTx`). */
function fieldsOf(r: TXReadItem): DraftFields {
    return {
        broker_id: r.broker_id,
        asset_id: r.asset_id ?? null,
        type: r.type as DraftFields['type'],
        date: r.date,
        quantity: magnitudeForRule(r.quantity, 'free'),
        cash: r.cash ? {code: r.cash.code, amount: magnitudeForRule(r.cash.amount, 'negative')} : null,
        tags: [...(r.tags ?? [])],
        description: r.description ?? '',
        asset_event_id: null,
        cost_basis_override: null,
        cost_basis_mode: null,
    };
}

type OpExtra = {tempId?: string; markedDelete?: boolean; chargeOf?: string; parentUnlink?: boolean; parentLinkId?: number; followsParent?: boolean; pairedWith?: string; link_uuid?: string | null};

/** The edit operation of a saved row; its `tempId` is `t-<id>` unless given. */
function editOp(r: TXReadItem, extra: OpExtra = {}): PendingOp {
    return {op: 'edit', txId: r.id, markedDelete: false, tempId: `t-${r.id}`, createdSeq: r.id, fields: fieldsOf(r), ...extra};
}

/** A create operation. */
function createOp(tempId: string, fields: DraftFields, extra: Omit<OpExtra, 'markedDelete' | 'tempId'> = {}): PendingOp {
    return {op: 'create', tempId, createdSeq: 0, fields, ...extra};
}

/** A new BUY typed in the Bulk. */
function newBuyFields(): DraftFields {
    return {...fieldsOf(BUY_A), date: '2026-10-20', description: 'new buy'};
}

/** A new FEE draft as the form adds it (`newCharge`), with an amount and a note typed. */
function newDraft(key: string, type: 'FEE' | 'TAX', amount: string, description: string): ChargeDraft {
    return {key, id: null, type, cash: {amount, code: 'EUR'}, description, original: null, state: 'linked'};
}

function byTxId(ops: readonly PendingOp[], txId: number): PendingOp {
    const found = ops.filter((op) => op.op === 'edit' && op.txId === txId);
    if (found.length !== 1) throw new Error(`expected one operation for #${txId}, found ${found.length}`);
    return found[0];
}

function byTempId(ops: readonly PendingOp[], tempId: string): PendingOp {
    const found = ops.filter((op) => op.tempId === tempId);
    if (found.length !== 1) throw new Error(`expected one operation ${tempId}, found ${found.length}`);
    return found[0];
}

function draftByKey(drafts: readonly ChargeDraft[], key: string): ChargeDraft {
    const found = drafts.filter((draft) => draft.key === key);
    if (found.length !== 1) throw new Error(`expected one draft ${key}, found ${found.length}: ${drafts.map((d) => d.key).join(', ')}`);
    return found[0];
}

/** The dependencies `applyChargeDrafts` takes from the editor: two spies, which return operations WITHOUT `chargeOf` and
 *  `followsParent` (setting them is the module's job, whatever the editor hands back), and the store (`get`, required
 *  since 66 C22c: `unlinkCharge` reads the saved parent). */
function makeDeps() {
    const editOpFromTx = vi.fn((id: number): PendingOp | null => {
        const r = get(id);
        return r ? editOp(r, {tempId: `fresh-${id}`}) : null;
    });
    const newChargeOp = vi.fn((draft: ChargeDraft, parent: PendingOp): PendingOp => createOp(`made-${draft.key}`, {...parent.fields, type: draft.type, cash: draft.cash ? {...draft.cash} : null, description: draft.description, quantity: '0', tags: []}));
    return {editOpFromTx, newChargeOp, get};
}

/** A deep copy, to prove an input was not mutated. */
const snapshot = <T>(value: T): T => structuredClone(value);

// ---------------------------------------------------------------------------
// adoptCharges
// ---------------------------------------------------------------------------

describe('adoptCharges — a present parent adopts its saved charges', () => {
    it('a FEE and a TAX whose saved parent is an edit operation of the Bulk take that operation’s tempId as chargeOf', () => {
        const out = adoptCharges([editOp(BUY_A), editOp(FEE_A), editOp(TAX_A)], get);

        expect(byTxId(out, FEE_A.id).chargeOf).toBe('t-501');
        expect(byTxId(out, TAX_A.id).chargeOf).toBe('t-501');
        expect(byTxId(out, BUY_A.id).chargeOf, 'the parent itself belongs to nobody').toBeUndefined();
    });

    it('recognises the parent by its saved id, not by its position nor its tempId', () => {
        const out = adoptCharges([editOp(TAX_A), editOp(FEE_B), editOp(BUY_B, {tempId: 'other'}), editOp(BUY_A, {tempId: 'zzz'})], get);

        expect(byTxId(out, TAX_A.id).chargeOf).toBe('zzz');
        expect(byTxId(out, FEE_B.id).chargeOf).toBe('other');
    });

    it('a parent marked for deletion still adopts its charges', () => {
        const out = adoptCharges([editOp(BUY_A, {markedDelete: true}), editOp(FEE_A)], get);
        expect(byTxId(out, FEE_A.id).chargeOf).toBe('t-501');
    });

    it('a charge whose parent is not in the Bulk, and a charge with no parent, stay without chargeOf', () => {
        const out = adoptCharges([editOp(FEE_A), editOp(FEE_FREE), editOp(BUY_B)], get);

        expect(byTxId(out, FEE_A.id).chargeOf).toBeUndefined();
        expect(byTxId(out, FEE_FREE.id).chargeOf).toBeUndefined();
    });

    it('a chargeOf already set is kept, even when the saved parent is present too', () => {
        // Linked in this Bulk to the new BUY: the saved link to BUY_A must not take it back.
        const ops = [editOp(BUY_A), createOp('new-buy', newBuyFields()), editOp(FEE_A, {chargeOf: 'new-buy'})];
        const out = adoptCharges(ops, get);
        expect(byTxId(out, FEE_A.id).chargeOf).toBe('new-buy');
    });

    it('a parentLinkId becomes chargeOf when its parent arrives, and the parentLinkId goes', () => {
        const ops = [editOp(FEE_FREE, {parentLinkId: BUY_B.id}), editOp(BUY_B)];
        const out = adoptCharges(ops, get);

        const fee = byTxId(out, FEE_FREE.id);
        expect(fee.chargeOf).toBe('t-511');
        expect(fee.parentLinkId).toBeUndefined();
    });

    it('a parentLinkId whose parent is absent stays as it is', () => {
        const out = adoptCharges([editOp(FEE_FREE, {parentLinkId: BUY_B.id})], get);

        const fee = byTxId(out, FEE_FREE.id);
        expect(fee.parentLinkId).toBe(BUY_B.id);
        expect(fee.chargeOf).toBeUndefined();
    });

    it('never touches a pair: its two halves come out exactly as they went in', () => {
        const from = editOp(PAIR_FROM, {link_uuid: 'L-1'});
        const to = editOp(PAIR_TO, {pairedWith: from.tempId, link_uuid: 'L-1'});
        const out = adoptCharges([from, to, editOp(BUY_A), editOp(FEE_A)], get);

        expect(byTxId(out, PAIR_FROM.id)).toEqual(from);
        expect(byTxId(out, PAIR_TO.id)).toEqual(to);
    });

    it('returns a new array and leaves its input as it was', () => {
        const ops = [editOp(BUY_A), editOp(FEE_A), editOp(TAX_A), editOp(FEE_FREE, {parentLinkId: BUY_A.id})];
        const before = snapshot(ops);

        const out = adoptCharges(ops, get);

        expect(out).not.toBe(ops);
        expect(ops, 'the input operations are not mutated').toEqual(before);
    });

    it('is idempotent', () => {
        const ops = [editOp(BUY_A), editOp(FEE_A), editOp(TAX_A), editOp(BUY_B), editOp(FEE_B), editOp(FEE_FREE, {parentLinkId: BUY_B.id})];
        const once = adoptCharges(ops, get);
        expect(adoptCharges(once, get)).toEqual(once);
    });
});

// ---------------------------------------------------------------------------
// remapChargeOf
// ---------------------------------------------------------------------------

describe('remapChargeOf — the charges follow their parent’s new tempId', () => {
    it('every chargeOf naming the old tempId names the new one; the others are untouched', () => {
        const ops = [editOp(BUY_A), editOp(FEE_A, {chargeOf: 't-501'}), editOp(TAX_A, {chargeOf: 't-501', parentUnlink: true}), createOp('new-fee', fieldsOf(FEE_A), {chargeOf: 't-501', followsParent: true}), editOp(BUY_B), editOp(FEE_B, {chargeOf: 't-511'})];
        const before = snapshot(ops);

        const out = remapChargeOf(ops, 't-501', 'reset-501');

        expect(byTxId(out, FEE_A.id).chargeOf).toBe('reset-501');
        expect(byTxId(out, TAX_A.id)).toMatchObject({chargeOf: 'reset-501', parentUnlink: true});
        expect(byTempId(out, 'new-fee')).toMatchObject({chargeOf: 'reset-501', followsParent: true});
        expect(byTxId(out, FEE_B.id).chargeOf, 'another parent’s charge').toBe('t-511');
        expect(ops, 'the input is not mutated').toEqual(before);
    });

    it('with nothing to remap, the operations come out equal', () => {
        const ops = [editOp(BUY_A), editOp(FEE_B, {chargeOf: 't-511'})];
        expect(remapChargeOf(ops, 'nobody', 'x')).toEqual(ops);
    });
});

// ---------------------------------------------------------------------------
// isUnderParent — the one predicate (§11.7)
// ---------------------------------------------------------------------------

describe('isUnderParent — the one predicate of «sits under its parent»', () => {
    const parent = editOp(BUY_A);
    const deletedParent = editOp(BUY_A, {markedDelete: true});

    it.each([
        ['no chargeOf', [parent, editOp(FEE_A)], false],
        ['chargeOf naming an operation that is not there', [editOp(FEE_A, {chargeOf: 't-501'})], false],
        ['chargeOf, linked', [parent, editOp(FEE_A, {chargeOf: 't-501'})], true],
        ['chargeOf, itself marked for deletion', [parent, editOp(FEE_A, {chargeOf: 't-501', markedDelete: true})], true],
        ['chargeOf + parentUnlink, the parent stays', [parent, editOp(FEE_A, {chargeOf: 't-501', parentUnlink: true})], false],
        ['chargeOf + parentUnlink, the parent marked for deletion', [deletedParent, editOp(FEE_A, {chargeOf: 't-501', parentUnlink: true})], true],
        ['a new charge of a new parent', [createOp('new-buy', newBuyFields()), createOp('new-fee', fieldsOf(FEE_A), {chargeOf: 'new-buy'})], true],
    ] as const)('%s → %s', (_label, ops, expected) => {
        const charge = ops[ops.length - 1];
        expect(isUnderParent(charge, [...ops])).toBe(expected);
    });
});

// ---------------------------------------------------------------------------
// chargeDraftsFor
// ---------------------------------------------------------------------------

describe('chargeDraftsFor — the parent’s form gets its charges as drafts', () => {
    it('a saved charge: key saved-<id>, its id, the values of its operation, original from the store as chargesFromRows reads it, state linked', () => {
        const ops = adoptCharges([editOp(BUY_A), editOp(FEE_A), editOp(TAX_A)], get);

        const drafts = chargeDraftsFor(byTxId(ops, BUY_A.id), ops, get);

        expect(drafts).toHaveLength(2);
        const fee = draftByKey(drafts, `saved-${FEE_A.id}`);
        expect(fee).toMatchObject({id: FEE_A.id, type: 'FEE', cash: {amount: '1.5', code: 'EUR'}, description: 'fee A', state: 'linked'});
        expect(fee.original, 'original: the saved values, magnitudes, exactly as the form reads them').toEqual(chargesFromRows([FEE_A])[0].original);
        expect(fee.linkNew ?? false, 'a charge already linked to this parent is not a new link').toBe(false);
        expect(draftByKey(drafts, `saved-${TAX_A.id}`).original).toEqual(chargesFromRows([TAX_A])[0].original);
    });

    it('the current values come from the operation, the original from the store', () => {
        const ops = adoptCharges([editOp(BUY_A), editOp(FEE_A, {})], get).map((op) => (op.op === 'edit' && op.txId === FEE_A.id ? {...op, fields: {...op.fields, description: 'typed in the grid', cash: {code: 'EUR', amount: '9'}}} : op));

        const fee = draftByKey(chargeDraftsFor(byTxId(ops, BUY_A.id), ops, get), `saved-${FEE_A.id}`);

        expect(fee.description).toBe('typed in the grid');
        expect(fee.cash).toEqual({amount: '9', code: 'EUR'});
        expect(fee.original?.description).toBe('fee A');
    });

    it('state: delete for a charge marked for deletion, unlink for parentUnlink', () => {
        const ops = [editOp(BUY_A, {markedDelete: true}), editOp(FEE_A, {chargeOf: 't-501', parentUnlink: true}), editOp(TAX_A, {chargeOf: 't-501', markedDelete: true})];

        const drafts = chargeDraftsFor(ops[0], ops, get);

        expect(draftByKey(drafts, `saved-${FEE_A.id}`).state).toBe('unlink');
        expect(draftByKey(drafts, `saved-${TAX_A.id}`).state).toBe('delete');
    });

    it('a new charge (a create): key op-<tempId>, no id, no original, its values', () => {
        const ops = [createOp('new-buy', newBuyFields()), createOp('n-fee', {...fieldsOf(FEE_A), description: 'brand new', cash: {code: 'EUR', amount: '4'}}, {chargeOf: 'new-buy', followsParent: true})];

        const drafts = chargeDraftsFor(ops[0], ops, get);

        expect(drafts).toEqual([{key: 'op-n-fee', id: null, type: 'FEE', cash: {amount: '4', code: 'EUR'}, description: 'brand new', original: null, state: 'linked'}]);
    });

    it('only this parent’s charges: not another parent’s, not a free FEE, not a FEE whose saved parent is this one but that was not adopted', () => {
        const ops = [editOp(BUY_A), editOp(FEE_A, {chargeOf: 't-501'}), editOp(TAX_A), editOp(BUY_B), editOp(FEE_B, {chargeOf: 't-511'}), editOp(FEE_FREE)];

        const drafts = chargeDraftsFor(ops[0], ops, get);

        expect(drafts.map((d) => d.key)).toEqual([`saved-${FEE_A.id}`]);
    });

    it('a parent with no charges gets an empty list', () => {
        expect(chargeDraftsFor(editOp(BUY_B), [editOp(BUY_B)], get)).toEqual([]);
    });
});

// ---------------------------------------------------------------------------
// applyChargeDrafts
// ---------------------------------------------------------------------------

describe('applyChargeDrafts — the form’s answer back onto the operations', () => {
    /** BUY_A with its two charges adopted, plus BUY_B with its FEE and the free FEE, untouched bystanders. */
    function start(): {ops: PendingOp[]; parent: PendingOp; drafts: ChargeDraft[]} {
        const ops = adoptCharges([editOp(BUY_A), editOp(FEE_A), editOp(TAX_A), editOp(BUY_B), editOp(FEE_B), editOp(FEE_FREE)], get);
        const parent = byTxId(ops, BUY_A.id);
        return {ops, parent, drafts: chargeDraftsFor(parent, ops, get)};
    }

    function edit(drafts: ChargeDraft[], key: string, patch: Partial<ChargeDraft>): ChargeDraft[] {
        return drafts.map((draft) => (draft.key === key ? {...draft, ...patch} : draft));
    }

    it('round trip: the drafts the form was given, handed back unchanged, change nothing', () => {
        const {ops, parent, drafts} = start();
        const deps = makeDeps();

        expect(applyChargeDrafts(parent, ops, drafts, deps)).toEqual(ops);
        expect(deps.newChargeOp).not.toHaveBeenCalled();
    });

    it('type, cash and note are applied to the charge’s operation', () => {
        const {ops, parent, drafts} = start();
        const next = edit(drafts, `saved-${TAX_A.id}`, {type: 'FEE', cash: {amount: '0.75', code: 'EUR'}, description: 'tax note changed'});

        const out = applyChargeDrafts(parent, ops, next, makeDeps());

        const tax = byTxId(out, TAX_A.id);
        expect(tax.fields).toMatchObject({type: 'FEE', cash: {amount: '0.75', code: 'EUR'}, description: 'tax note changed'});
        expect(tax).toMatchObject({chargeOf: parent.tempId, markedDelete: false});
        expect(tax.parentUnlink ?? false).toBe(false);
    });

    it('delete → the saved charge is marked for deletion', () => {
        const {ops, parent, drafts} = start();
        const out = applyChargeDrafts(parent, ops, edit(drafts, `saved-${FEE_A.id}`, {state: 'delete'}), makeDeps());
        expect(byTxId(out, FEE_A.id)).toMatchObject({markedDelete: true, chargeOf: parent.tempId});
    });

    it('unlink → parentUnlink, chargeOf kept, and what was typed with it is kept too', () => {
        const {ops, parent, drafts} = start();
        const out = applyChargeDrafts(parent, ops, edit(drafts, `saved-${FEE_A.id}`, {state: 'unlink', description: 'typed, then unlinked'}), makeDeps());

        const fee = byTxId(out, FEE_A.id);
        expect(fee).toMatchObject({parentUnlink: true, chargeOf: parent.tempId, markedDelete: false});
        expect(fee.fields.description, 'nothing typed is lost').toBe('typed, then unlinked');
    });

    it('linked → clears both a previous delete and a previous unlink', () => {
        const {ops: started, parent} = start();
        const ops = started.map((op) => {
            if (op.op === 'edit' && op.txId === FEE_A.id) return {...op, markedDelete: true};
            if (op.op === 'edit' && op.txId === TAX_A.id) return {...op, parentUnlink: true};
            return op;
        });
        const drafts = chargeDraftsFor(parent, ops, get).map((draft) => ({...draft, state: 'linked' as const}));

        const out = applyChargeDrafts(parent, ops, drafts, makeDeps());

        expect(byTxId(out, FEE_A.id)).toMatchObject({op: 'edit', markedDelete: false});
        expect(byTxId(out, TAX_A.id).parentUnlink ?? false).toBe(false);
        expect(byTxId(out, TAX_A.id).chargeOf).toBe(parent.tempId);
    });

    it('a new draft → newChargeOp, and the create it returns is owned by the parent and follows it', () => {
        const {ops, parent, drafts} = start();
        const deps = makeDeps();
        const added = newDraft('new-1', 'FEE', '2', 'fee typed in the form');

        const out = applyChargeDrafts(parent, ops, [...drafts, added], deps);

        expect(deps.newChargeOp).toHaveBeenCalledTimes(1);
        expect(deps.newChargeOp.mock.calls[0][0]).toMatchObject({key: 'new-1', type: 'FEE', description: 'fee typed in the form'});
        expect(deps.newChargeOp.mock.calls[0][1].tempId).toBe(parent.tempId);
        expect(out).toHaveLength(ops.length + 1);
        const created = out.filter((op) => op.op === 'create');
        expect(created).toHaveLength(1);
        expect(created[0]).toMatchObject({chargeOf: parent.tempId, followsParent: true});
        expect(created[0].fields).toMatchObject({type: 'FEE', cash: {amount: '2', code: 'EUR'}, description: 'fee typed in the form'});
    });

    it('a new charge already in the Bulk (key op-<tempId>): its values applied, no second create; delete → it leaves', () => {
        const {ops: started, parent} = start();
        const ops = [...started, createOp('n-fee', {...fieldsOf(FEE_A), description: 'first'}, {chargeOf: parent.tempId, followsParent: true})];
        const drafts = chargeDraftsFor(parent, ops, get);
        const deps = makeDeps();

        const changed = applyChargeDrafts(parent, ops, edit(drafts, 'op-n-fee', {description: 'second', cash: {amount: '7', code: 'EUR'}}), deps);
        expect(byTempId(changed, 'n-fee').fields).toMatchObject({description: 'second', cash: {amount: '7', code: 'EUR'}});
        expect(byTempId(changed, 'n-fee')).toMatchObject({chargeOf: parent.tempId, followsParent: true});
        expect(changed).toHaveLength(ops.length);

        const removed = applyChargeDrafts(parent, ops, edit(drafts, 'op-n-fee', {state: 'delete'}), deps);
        expect(
            removed.some((op) => op.tempId === 'n-fee'),
            'a create the user deleted leaves the Bulk',
        ).toBe(false);
        expect(removed).toHaveLength(ops.length - 1);
        expect(deps.newChargeOp).not.toHaveBeenCalled();
    });

    it('linkNew of a saved charge not in the Bulk: its operation is added from the store, owned by the parent', () => {
        const {ops, parent, drafts} = start();
        const ops2 = ops.filter((op) => !(op.op === 'edit' && op.txId === FEE_FREE.id));
        const deps = makeDeps();
        const picked = chargeFromPicked(FEE_FREE);
        if (!picked) throw new Error('premise: FEE_FREE is a charge');

        const out = applyChargeDrafts(parent, ops2, [...drafts, picked], deps);

        expect(deps.editOpFromTx).toHaveBeenCalledWith(FEE_FREE.id);
        expect(byTxId(out, FEE_FREE.id)).toMatchObject({chargeOf: parent.tempId, markedDelete: false});
        expect(out).toHaveLength(ops2.length + 1);
    });

    it('linkNew of a saved charge already in the Bulk: the same operation, re-owned, no second one', () => {
        const {ops, parent, drafts} = start();
        const deps = makeDeps();
        const picked = chargeFromPicked(FEE_B);
        if (!picked) throw new Error('premise: FEE_B is a charge');

        const out = applyChargeDrafts(parent, ops, [...drafts, {...picked, description: 'moved here'}], deps);

        expect(deps.editOpFromTx).not.toHaveBeenCalled();
        expect(byTxId(out, FEE_B.id)).toMatchObject({chargeOf: parent.tempId, tempId: `t-${FEE_B.id}`});
        expect(byTxId(out, FEE_B.id).fields.description).toBe('moved here');
        expect(out).toHaveLength(ops.length);
    });

    it('the other operations come out exactly as they went in, and the input is not mutated', () => {
        const {ops, parent, drafts} = start();
        const before = snapshot(ops);

        const out = applyChargeDrafts(parent, ops, edit(edit(drafts, `saved-${FEE_A.id}`, {state: 'unlink'}), `saved-${TAX_A.id}`, {state: 'delete'}), makeDeps());

        for (const id of [BUY_A.id, BUY_B.id, FEE_B.id, FEE_FREE.id]) expect(byTxId(out, id), `#${id}`).toEqual(byTxId(before, id));
        expect(ops).toEqual(before);
    });

    it('applied twice (the form opened again on the same parent), a new charge is still one create', () => {
        const {ops, parent, drafts} = start();
        const deps = makeDeps();
        const once = applyChargeDrafts(parent, ops, [...drafts, newDraft('new-1', 'TAX', '1', 'once')], deps);
        const parentAgain = byTempId(once, parent.tempId);

        const twice = applyChargeDrafts(parentAgain, once, chargeDraftsFor(parentAgain, once, get), deps);

        expect(twice.filter((op) => op.op === 'create')).toHaveLength(1);
        expect(twice).toEqual(once);
    });
});

// ---------------------------------------------------------------------------
// chargeParentFields / parentNeedsRef
// ---------------------------------------------------------------------------

describe('chargeParentFields — how a charge’s payload names its parent', () => {
    const newBuy = createOp('new-buy', newBuyFields());

    it('nothing for an operation that is no charge of the Bulk', () => {
        const ops = [editOp(BUY_A), editOp(FEE_FREE)];
        expect(chargeParentFields(ops[0], ops, get)).toBeNull();
        expect(chargeParentFields(ops[1], ops, get)).toBeNull();
    });

    it('parentUnlink → parent_transaction_id 0, whatever chargeOf says', () => {
        const ops = [editOp(BUY_A, {markedDelete: true}), editOp(FEE_A, {chargeOf: 't-501', parentUnlink: true})];
        expect(chargeParentFields(ops[1], ops, get)).toEqual({parent_transaction_id: 0});
    });

    it('a create under a new parent → parent_ref = the parent’s tempId', () => {
        const ops = [newBuy, createOp('n-fee', fieldsOf(FEE_A), {chargeOf: 'new-buy', followsParent: true})];
        expect(chargeParentFields(ops[1], ops, get)).toEqual({parent_ref: 'new-buy'});
    });

    it('a saved charge linked to a new parent (linkNew) → parent_ref too (§11.5)', () => {
        const ops = [newBuy, editOp(FEE_FREE, {chargeOf: 'new-buy'})];
        expect(chargeParentFields(ops[1], ops, get)).toEqual({parent_ref: 'new-buy'});
    });

    it('a create under a saved parent → parent_transaction_id = the parent’s id', () => {
        const ops = [editOp(BUY_A), createOp('n-fee', fieldsOf(FEE_A), {chargeOf: 't-501', followsParent: true})];
        expect(chargeParentFields(ops[1], ops, get)).toEqual({parent_transaction_id: BUY_A.id});
    });

    it('a saved charge under its own saved parent → nothing: the link is already saved', () => {
        const ops = adoptCharges([editOp(BUY_A), editOp(FEE_A)], get);
        expect(chargeParentFields(byTxId(ops, FEE_A.id), ops, get)).toBeNull();
    });

    it('a saved charge moved under another saved parent, or a free one linked → parent_transaction_id = the new parent', () => {
        const ops = [editOp(BUY_A), editOp(FEE_B, {chargeOf: 't-501'}), editOp(FEE_FREE, {chargeOf: 't-501'})];
        expect(chargeParentFields(ops[1], ops, get)).toEqual({parent_transaction_id: BUY_A.id});
        expect(chargeParentFields(ops[2], ops, get)).toEqual({parent_transaction_id: BUY_A.id});
    });

    it('parentLinkId (a saved parent absent from the Bulk) → parent_transaction_id = that id', () => {
        const ops = [editOp(FEE_FREE, {parentLinkId: BUY_B.id})];
        expect(chargeParentFields(ops[0], ops, get)).toEqual({parent_transaction_id: BUY_B.id});
    });
});

describe('parentNeedsRef — which creates carry a ref', () => {
    it('a create named by a charge’s chargeOf needs one; a create nobody names, and a saved parent, do not', () => {
        const ops = [createOp('new-buy', newBuyFields()), createOp('n-fee', fieldsOf(FEE_A), {chargeOf: 'new-buy'}), createOp('lonely', newBuyFields()), editOp(BUY_A), editOp(FEE_A, {chargeOf: 't-501'})];

        expect(parentNeedsRef(ops[0], ops)).toBe(true);
        expect(parentNeedsRef(ops[2], ops)).toBe(false);
        expect(parentNeedsRef(ops[3], ops)).toBe(false);
        expect(parentNeedsRef(ops[1], ops), 'the charge itself is no parent').toBe(false);
    });

    it('a new parent named only by a saved charge linked to it (linkNew) needs one too', () => {
        const ops = [createOp('new-buy', newBuyFields()), editOp(FEE_FREE, {chargeOf: 'new-buy'})];
        expect(parentNeedsRef(ops[0], ops)).toBe(true);
    });
});

// ---------------------------------------------------------------------------
// The invariants of the payload
// ---------------------------------------------------------------------------

type Item = Record<string, unknown>;
type Payload = {creates: Item[]; updates: Item[]; deletes: number[]};

/**
 * A payload of the operations, reduced to what the charges decide: a create per create op (`ref` when
 * `parentNeedsRef`, plus `chargeParentFields`), a delete per marked saved row, an update per saved row whose note
 * changed or whose parent fields are not null. `_op` names the operation an item came from, for the invariants.
 */
function payloadOf(ops: readonly PendingOp[]): Payload {
    const payload: Payload = {creates: [], updates: [], deletes: []};
    for (const op of ops) {
        const link = chargeParentFields(op, [...ops], get) ?? {};
        if (op.op === 'create') {
            payload.creates.push({_op: op.tempId, type: op.fields.type, ...(parentNeedsRef(op, [...ops]) ? {ref: op.tempId} : {}), ...link});
            continue;
        }
        if (op.markedDelete) {
            payload.deletes.push(op.txId);
            continue;
        }
        const saved = get(op.txId);
        const note = saved && (saved.description ?? '') !== op.fields.description ? {description: op.fields.description} : {};
        const update = {id: op.txId, ...note, ...link};
        if (Object.keys(update).length > 1) payload.updates.push(update);
    }
    return payload;
}

/** Every broken invariant of a payload, by name; `[]` when it holds them all. */
function invariantViolations(payload: Payload, ops: readonly PendingOp[]): string[] {
    const out: string[] = [];
    // 1. every id once across updates and deletes
    const ids = [...payload.updates.map((u) => u.id as number), ...payload.deletes];
    const dup = ids.filter((id, i) => ids.indexOf(id) !== i);
    if (dup.length > 0) out.push(`1 ids twice: ${[...new Set(dup)].join(', ')}`);
    // 2. a deleted parent: each of its saved charges in the Bulk is deleted or unlinked
    for (const deletedId of payload.deletes) {
        const parentOp = ops.find((op) => op.op === 'edit' && op.txId === deletedId);
        const charges = ops.filter((op) => op.op === 'edit' && (get(op.txId)?.parent_transaction_id === deletedId || (parentOp && op.chargeOf === parentOp.tempId)));
        for (const charge of charges) {
            if (charge.op !== 'edit') continue;
            const unlinked = payload.updates.some((u) => u.id === charge.txId && u.parent_transaction_id === 0);
            if (!payload.deletes.includes(charge.txId) && !unlinked) out.push(`2 charge #${charge.txId} of deleted #${deletedId} kept linked`);
        }
    }
    // 3. every parent_ref names a ref of the same batch
    const refs = new Set(payload.creates.map((c) => c.ref).filter((r): r is string => typeof r === 'string'));
    for (const item of [...payload.creates, ...payload.updates]) {
        if (item.parent_ref !== undefined && !refs.has(item.parent_ref as string)) out.push(`3 parent_ref ${String(item.parent_ref)} names no ref`);
        if (item.parent_ref !== undefined && item.parent_transaction_id !== undefined) out.push(`3 both parent_ref and parent_transaction_id on one item`);
    }
    // 4. no charge kept twice: one item per operation, one operation per saved row
    const sources = payload.creates.map((c) => c._op);
    if (new Set(sources).size !== sources.length) out.push('4 one create twice');
    const txIds = ops.filter((op) => op.op === 'edit').map((op) => (op.op === 'edit' ? op.txId : 0));
    if (new Set(txIds).size !== txIds.length) out.push('4 one saved row held by two operations');
    // 5. every chargeOf names an operation present
    for (const op of ops) if (op.chargeOf !== undefined && !ops.some((o) => o.tempId === op.chargeOf)) out.push(`5 dangling chargeOf ${op.chargeOf}`);
    return out;
}

describe('the five invariants of the payload, on operations the module produced', () => {
    const deps = () => makeDeps();
    function edit(drafts: ChargeDraft[], key: string, patch: Partial<ChargeDraft>): ChargeDraft[] {
        return drafts.map((draft) => (draft.key === key ? {...draft, ...patch} : draft));
    }

    /** S1 — delete a saved parent: its FEE kept (unlink), its TAX deleted. */
    function deleteParentKeepFee(): PendingOp[] {
        const ops = adoptCharges([editOp(BUY_A, {markedDelete: true}), editOp(FEE_A), editOp(TAX_A)], get);
        const parent = byTxId(ops, BUY_A.id);
        const drafts = edit(edit(chargeDraftsFor(parent, ops, get), `saved-${FEE_A.id}`, {state: 'unlink'}), `saved-${TAX_A.id}`, {state: 'delete'});
        return applyChargeDrafts(parent, ops, drafts, deps());
    }

    /** S2 — a new parent with a new FEE, and a free saved FEE linked to it. */
    function newParentNewFeeAndLinked(): PendingOp[] {
        const ops = [createOp('new-buy', newBuyFields())];
        const picked = chargeFromPicked(FEE_FREE);
        if (!picked) throw new Error('premise: FEE_FREE is a charge');
        return applyChargeDrafts(ops[0], ops, [newDraft('new-1', 'FEE', '2', 'new fee'), picked], deps());
    }

    /** S3 — a saved parent: a new FEE, the TAX’s note changed, the FEE unlinked, another parent’s FEE moved here. */
    function savedParentMixed(): PendingOp[] {
        const ops = adoptCharges([editOp(BUY_A), editOp(FEE_A), editOp(TAX_A), editOp(BUY_B), editOp(FEE_B), editOp(PAIR_FROM, {link_uuid: 'L'}), editOp(PAIR_TO, {pairedWith: 't-530', link_uuid: 'L'})], get);
        const parent = byTxId(ops, BUY_A.id);
        const picked = chargeFromPicked(FEE_B);
        if (!picked) throw new Error('premise: FEE_B is a charge');
        const drafts = [...edit(edit(chargeDraftsFor(parent, ops, get), `saved-${FEE_A.id}`, {state: 'unlink'}), `saved-${TAX_A.id}`, {description: 'tax note changed'}), newDraft('new-1', 'FEE', '1', 'new fee'), picked];
        return applyChargeDrafts(parent, ops, drafts, deps());
    }

    /** S4 — S3, then its parent form opened and applied again, then the parent reset (its tempId regenerated). */
    function savedParentAppliedTwiceThenReset(): PendingOp[] {
        const once = savedParentMixed();
        const parent = byTxId(once, BUY_A.id);
        const twice = applyChargeDrafts(parent, once, chargeDraftsFor(parent, once, get), deps());
        const reset = twice.map((op) => (op.tempId === parent.tempId ? {...editOp(BUY_A), tempId: 'reset-501'} : op));
        return remapChargeOf(reset, parent.tempId, 'reset-501');
    }

    it.each([
        ['S1 delete a parent, keep its FEE, delete its TAX', deleteParentKeepFee],
        ['S2 a new parent, a new FEE, a saved FEE linked to it', newParentNewFeeAndLinked],
        ['S3 a saved parent: new FEE, TAX note, FEE unlinked, a FEE moved in', savedParentMixed],
        ['S4 S3 applied twice and reset', savedParentAppliedTwiceThenReset],
    ] as const)('%s: the payload holds all five', (_label, build) => {
        const ops = build();
        expect(invariantViolations(payloadOf(ops), ops)).toEqual([]);
    });

    it('S1 payload: the parent and the TAX deleted, the FEE unlinked with parent_transaction_id 0, nothing else', () => {
        const payload = payloadOf(deleteParentKeepFee());
        expect(payload.creates).toEqual([]);
        expect([...payload.deletes].sort()).toEqual([BUY_A.id, TAX_A.id]);
        expect(payload.updates).toEqual([{id: FEE_A.id, parent_transaction_id: 0}]);
    });

    it('S2 payload: the new parent carries a ref, the new FEE and the linked saved FEE name it by parent_ref', () => {
        const payload = payloadOf(newParentNewFeeAndLinked());
        const parent = payload.creates.find((c) => c.type === 'BUY');
        const fee = payload.creates.find((c) => c.type === 'FEE');
        expect(typeof parent?.ref).toBe('string');
        expect(fee).toMatchObject({parent_ref: parent?.ref});
        expect(fee?.parent_transaction_id).toBeUndefined();
        expect(payload.updates).toEqual([{id: FEE_FREE.id, parent_ref: parent?.ref}]);
    });

    it('S3 payload: one create under the saved parent, the TAX note, the FEE unlinked, the moved FEE relinked', () => {
        const payload = payloadOf(savedParentMixed());
        expect(payload.creates).toEqual([expect.objectContaining({type: 'FEE', parent_transaction_id: BUY_A.id})]);
        expect(payload.updates).toEqual(
            expect.arrayContaining([
                {id: FEE_A.id, parent_transaction_id: 0},
                {id: TAX_A.id, description: 'tax note changed'},
                {id: FEE_B.id, parent_transaction_id: BUY_A.id},
            ]),
        );
        expect(payload.updates).toHaveLength(3);
        expect(payload.deletes).toEqual([]);
    });

    describe('the checker bites: one bad payload per invariant', () => {
        // Hand-built, so the checker's own proof does not depend on the module under test.
        const ops = [editOp(BUY_A, {markedDelete: true}), editOp(FEE_A, {chargeOf: 't-501'}), editOp(TAX_A, {chargeOf: 't-501'})];

        it.each([
            ['1 an id twice', {creates: [], updates: [{id: FEE_A.id, parent_transaction_id: 0}], deletes: [BUY_A.id, TAX_A.id, FEE_A.id]}, ops, '1 '],
            ['2 a charge of a deleted parent kept linked', {creates: [], updates: [], deletes: [BUY_A.id, TAX_A.id]}, ops, '2 '],
            ['3 a parent_ref naming no ref', {creates: [{_op: 'x', type: 'FEE', parent_ref: 'ghost'}], updates: [], deletes: []}, [], '3 '],
            [
                '3 parent_ref and parent_transaction_id together',
                {
                    creates: [
                        {_op: 'p', type: 'BUY', ref: 'p'},
                        {_op: 'x', type: 'FEE', parent_ref: 'p', parent_transaction_id: 501},
                    ],
                    updates: [],
                    deletes: [],
                },
                [],
                '3 ',
            ],
            [
                '4 one create twice',
                {
                    creates: [
                        {_op: 'x', type: 'FEE'},
                        {_op: 'x', type: 'FEE'},
                    ],
                    updates: [],
                    deletes: [],
                },
                [],
                '4 ',
            ],
            ['4 one saved row held twice', {creates: [], updates: [], deletes: []}, [editOp(FEE_A), editOp(FEE_A, {tempId: 'again'})], '4 '],
            ['5 a dangling chargeOf', {creates: [], updates: [], deletes: []}, [editOp(FEE_A, {chargeOf: 'gone'})], '5 '],
        ] as const)('%s', (_label, payload, opsOf, prefix) => {
            const violations = invariantViolations(payload as unknown as Payload, opsOf as readonly PendingOp[]);
            expect(
                violations.some((v) => v.startsWith(prefix)),
                violations.join(' | ') || 'no violation found',
            ).toBe(true);
        });
    });
});

// ---------------------------------------------------------------------------
// F7-c1 — foldBulkCharges and rowAnchor (contract 66-F7 §13 F7-c1, corrected by §14)
// ---------------------------------------------------------------------------

type FoldBulkCharges = (top: readonly PendingOp[], ops: readonly PendingOp[], expanded: ReadonlySet<string>) => PendingOp[];
type RowAnchor = (op: PendingOp, ops: readonly PendingOp[], expanded: ReadonlySet<string>) => string;

/** `foldBulkCharges`, or a failure naming it while `bulkCharges.ts` does not export it yet. */
function foldBulkCharges(top: readonly PendingOp[], ops: readonly PendingOp[], expanded: ReadonlySet<string>): PendingOp[] {
    const fn = (bulkChargesModule as unknown as {foldBulkCharges?: FoldBulkCharges}).foldBulkCharges;
    expect(fn, 'bulkCharges exports foldBulkCharges').toBeTypeOf('function');
    return fn!(top, ops, expanded);
}

/** `rowAnchor`, or a failure naming it while `bulkCharges.ts` does not export it yet. */
function rowAnchor(op: PendingOp, ops: readonly PendingOp[], expanded: ReadonlySet<string>): string {
    const fn = (bulkChargesModule as unknown as {rowAnchor?: RowAnchor}).rowAnchor;
    expect(fn, 'bulkCharges exports rowAnchor').toBeTypeOf('function');
    return fn!(op, ops, expanded);
}

const tempIds = (ops: readonly PendingOp[]): string[] => ops.map((op) => op.tempId);

describe('foldBulkCharges — the grid’s rows: top-level rows, each open parent followed by its charges', () => {
    // The ops in the order the Bulk holds them: the TAX before the FEE, so «in ops order» is not «in id order».
    const buyA = editOp(BUY_A);
    const taxA = editOp(TAX_A, {chargeOf: 't-501'});
    const feeA = editOp(FEE_A, {chargeOf: 't-501'});
    const buyB = editOp(BUY_B);
    const feeB = editOp(FEE_B, {chargeOf: 't-511'});
    const free = editOp(FEE_FREE);
    const ops = [taxA, buyA, free, feeB, buyB, feeA];
    /** The top-level rows as the Bulk sorts them (here BUY_B first, as a descending date sort would). */
    const top = [buyB, free, buyA];

    it('nothing open: the top-level rows, unchanged and in their order; no charge', () => {
        expect(tempIds(foldBulkCharges(top, ops, new Set()))).toEqual(['t-511', 't-520', 't-501']);
    });

    it('an open parent is followed by its charges, in the order of the operations, wherever the parent sits', () => {
        expect(tempIds(foldBulkCharges(top, ops, new Set(['t-501'])))).toEqual(['t-511', 't-520', 't-501', 't-503', 't-502']);
    });

    it('only the open parents unfold: BUY_B open, BUY_A closed', () => {
        expect(tempIds(foldBulkCharges(top, ops, new Set(['t-511'])))).toEqual(['t-511', 't-512', 't-520', 't-501']);
    });

    it('both open: each group right after its own parent', () => {
        expect(tempIds(foldBulkCharges(top, ops, new Set(['t-501', 't-511'])))).toEqual(['t-511', 't-512', 't-520', 't-501', 't-503', 't-502']);
    });

    it('a charge unlinked from a parent that stays is not under it: it is not inserted, even with the parent open (it is a top-level row of its own)', () => {
        const unlinked = editOp(FEE_A, {chargeOf: 't-501', parentUnlink: true});
        const opsU = [buyA, taxA, unlinked];
        const topU = [buyA, unlinked];
        expect(tempIds(foldBulkCharges(topU, opsU, new Set(['t-501'])))).toEqual(['t-501', 't-503', 't-502']);
        expect(
            foldBulkCharges(topU, opsU, new Set(['t-501'])).filter((op) => op.tempId === 't-502'),
            'the unlinked FEE appears once, where the top-level rows put it',
        ).toHaveLength(1);
    });

    it('under a parent marked for deletion a «scollega» charge is still under it: inserted, as a «del» one is', () => {
        const deleted = editOp(BUY_A, {markedDelete: true});
        const opsD = [deleted, editOp(FEE_A, {chargeOf: 't-501', parentUnlink: true}), editOp(TAX_A, {chargeOf: 't-501', markedDelete: true})];
        expect(tempIds(foldBulkCharges([deleted], opsD, new Set(['t-501'])))).toEqual(['t-501', 't-502', 't-503']);
    });

    it('a new charge of a new parent unfolds the same way', () => {
        const newBuy = createOp('new-buy', newBuyFields());
        const newFee = createOp('new-fee', fieldsOf(FEE_A), {chargeOf: 'new-buy', followsParent: true});
        expect(tempIds(foldBulkCharges([newBuy], [newBuy, newFee], new Set(['new-buy'])))).toEqual(['new-buy', 'new-fee']);
    });

    it('an open tempId that names no top-level row inserts nothing; a pair’s hidden half is never inserted', () => {
        const from = editOp(PAIR_FROM);
        const to = editOp(PAIR_TO, {pairedWith: 't-530', tempId: 't-531'});
        expect(tempIds(foldBulkCharges([from], [from, to], new Set(['t-530', 'nobody'])))).toEqual(['t-530']);
    });

    it('returns a new array and mutates neither input', () => {
        const topCopy = snapshot(top);
        const opsCopy = snapshot(ops);
        const out = foldBulkCharges(top, ops, new Set(['t-501']));
        expect(out).not.toBe(top);
        expect(top).toEqual(topCopy);
        expect(ops).toEqual(opsCopy);
    });
});

describe('rowAnchor — the row on screen that stands for an operation', () => {
    const buyA = editOp(BUY_A);
    const feeA = editOp(FEE_A, {chargeOf: 't-501'});
    const ops = [buyA, feeA];

    it('a charge under a closed parent → the parent’s row', () => {
        expect(rowAnchor(feeA, ops, new Set())).toBe('t-501');
    });

    it('a charge under an open parent → its own row', () => {
        expect(rowAnchor(feeA, ops, new Set(['t-501']))).toBe('t-502');
    });

    it('the parent itself → its own row, open or closed', () => {
        expect(rowAnchor(buyA, ops, new Set())).toBe('t-501');
        expect(rowAnchor(buyA, ops, new Set(['t-501']))).toBe('t-501');
    });

    it('a charge unlinked from a parent that stays is a top-level row: its own, whether the parent is open or not', () => {
        const unlinked = editOp(FEE_A, {chargeOf: 't-501', parentUnlink: true});
        expect(rowAnchor(unlinked, [buyA, unlinked], new Set())).toBe('t-502');
        expect(rowAnchor(unlinked, [buyA, unlinked], new Set(['t-501']))).toBe('t-502');
    });

    it('a «scollega» charge under a parent marked for deletion is under it: the parent while closed, itself while open', () => {
        const deleted = editOp(BUY_A, {markedDelete: true});
        const kept = editOp(FEE_A, {chargeOf: 't-501', parentUnlink: true});
        expect(rowAnchor(kept, [deleted, kept], new Set())).toBe('t-501');
        expect(rowAnchor(kept, [deleted, kept], new Set(['t-501']))).toBe('t-502');
    });

    it('a pair’s hidden half → its visible half (pairedWith), as before', () => {
        const from = editOp(PAIR_FROM);
        const to = editOp(PAIR_TO, {pairedWith: 't-530', tempId: 't-531'});
        expect(rowAnchor(to, [from, to], new Set())).toBe('t-530');
    });

    it('a row of its own → itself; a chargeOf naming nobody present → itself', () => {
        const free = editOp(FEE_FREE);
        const dangling = editOp(FEE_B, {chargeOf: 'gone'});
        expect(rowAnchor(free, [free], new Set())).toBe('t-520');
        expect(rowAnchor(dangling, [dangling], new Set())).toBe('t-512');
    });
});

// ---------------------------------------------------------------------------
// F7-c2 — linkedChargesOf, planBulkDelete, applyDeleteChoice (contract 66-F7 §17, corrected by §18)
// ---------------------------------------------------------------------------

/**
 * The shapes pinned here (the implementer follows them):
 *
 *   linkedChargesOf(parent, ops): PendingOp[]
 *       the operations with `chargeOf` = parent.tempId for which `isUnderParent` holds, not `markedDelete`, without
 *       `parentUnlink`; new ones included; in the order of `ops`.
 *
 *   planBulkDelete(ops, selectedTempIds, unread): BulkDeletePlan
 *       unread(op) → 'loading' | 'failed' | null, asked only of a saved row about to go «del»;
 *       BulkDeletePlan = {
 *           toggles: {tempId: string; deleted: boolean}[];  // saved selected rows that flip («del» ↔ restored)
 *           removals: string[];                              // new selected rows, which leave the Bulk
 *           needsChoice: string[];                           // parents going «del» that have linked charges
 *           waiting: string[];                               // parents going «del» whose read is in flight
 *           skipped: string[];                               // parents going «del» whose read failed
 *           counts: {keep: number; all: number};
 *       }
 *       Every decision is taken on the state before any of them. A waiting or skipped parent is in no toggle.
 *       counts, as the page's panel counts its intent (66 F6): `keep` = the linked charges of the parents in
 *       needsChoice (they survive «Keep»); `all` = every row «Delete all» deletes or removes: those parents, their
 *       linked charges, and the other selected rows going «del» or leaving. A restore counts in neither.
 *
 *   applyDeleteChoice(ops, plan, choice, get): PendingOp[]
 *       `get` is the store's read (`txStoreGet`): a saved charge linked here to a parent that is not its saved one
 *       (`linkNew`) is told apart by its saved `parent_transaction_id`. `choice` is ignored when needsChoice is empty.
 *       - toggles and removals applied;
 *       - «keep»: each parent «del»; its saved linked charges `parentUnlink` + `byParentChoice`; its new ones on their
 *         own (no `chargeOf`, no `followsParent`) with the broker, asset and date they followed; a `linkNew` one only
 *         loses `chargeOf` (it never had this parent saved: nothing to send);
 *       - «all»: each parent «del»; its saved linked charges `markedDelete` + `byParentChoice` (a `linkNew` too); its
 *         new ones leave the Bulk;
 *       - a parent restored: its charges marked `byParentChoice` get back as they were (no `markedDelete`, no
 *         `parentUnlink`, no `byParentChoice`); a charge unlinked by hand stays unlinked.
 *
 * RED until `bulkCharges.ts` exports them and `PendingOp` gains `byParentChoice?: true`.
 */
type Unread = 'loading' | 'failed' | null;
type BulkDeletePlan = {
    toggles: {tempId: string; deleted: boolean}[];
    removals: string[];
    needsChoice: string[];
    waiting: string[];
    skipped: string[];
    counts: {keep: number; all: number};
};
type LinkedChargesOf = (parent: PendingOp, ops: readonly PendingOp[]) => PendingOp[];
type PlanBulkDelete = (ops: readonly PendingOp[], selectedTempIds: readonly string[], unread: (op: PendingOp) => Unread) => BulkDeletePlan;
type ApplyDeleteChoice = (ops: readonly PendingOp[], plan: BulkDeletePlan, choice: 'keep' | 'all', get: (id: number) => TXReadItem | undefined) => PendingOp[];

function c2<T>(name: string): T {
    const fn = (bulkChargesModule as unknown as Record<string, unknown>)[name];
    expect(fn, `bulkCharges exports ${name}`).toBeTypeOf('function');
    return fn as T;
}
const linkedChargesOf: LinkedChargesOf = (parent, ops) => c2<LinkedChargesOf>('linkedChargesOf')(parent, ops);
const planBulkDelete: PlanBulkDelete = (ops, selected, unread) => c2<PlanBulkDelete>('planBulkDelete')(ops, selected, unread);
const applyDeleteChoice: ApplyDeleteChoice = (ops, plan, choice, g) => c2<ApplyDeleteChoice>('applyDeleteChoice')(ops, plan, choice, g);
const allRead = (): Unread => null;
type WithChoice = PendingOp & {byParentChoice?: true};

describe('linkedChargesOf — the charges still linked to a parent', () => {
    it('saved and new charges under the parent, in ops order; not «del», not unlinked, not another parent’s', () => {
        const ops = [
            editOp(BUY_A),
            editOp(TAX_A, {chargeOf: 't-501'}),
            editOp(FEE_A, {chargeOf: 't-501', markedDelete: true}),
            createOp('n-fee', fieldsOf(FEE_A), {chargeOf: 't-501', followsParent: true}),
            editOp(FEE_FREE, {chargeOf: 't-501', parentUnlink: true}),
            editOp(BUY_B),
            editOp(FEE_B, {chargeOf: 't-511'}),
        ];
        expect(tempIds(linkedChargesOf(ops[0], ops))).toEqual(['t-503', 'n-fee']);
        expect(tempIds(linkedChargesOf(ops[5], ops))).toEqual(['t-512']);
    });

    it('under a parent already «del» a «scollega» charge is under it but not linked: excluded', () => {
        const ops = [editOp(BUY_A, {markedDelete: true}), editOp(FEE_A, {chargeOf: 't-501', parentUnlink: true}), editOp(TAX_A, {chargeOf: 't-501'})];
        expect(tempIds(linkedChargesOf(ops[0], ops))).toEqual(['t-503']);
    });

    it('a row with no charge: none', () => {
        const ops = [editOp(BUY_A), editOp(FEE_FREE)];
        expect(linkedChargesOf(ops[0], ops)).toEqual([]);
    });
});

describe('planBulkDelete — one plan for «Delete» and «Delete selected»', () => {
    const buyA = editOp(BUY_A);
    const feeA = editOp(FEE_A, {chargeOf: 't-501'});
    const taxA = editOp(TAX_A, {chargeOf: 't-501'});
    const free = editOp(FEE_FREE);

    it('a single parent with linked charges asks for a choice: keep = 2 charges, all = parent + 2', () => {
        const ops = [buyA, feeA, taxA, free];
        const plan = planBulkDelete(ops, ['t-501'], allRead);
        expect(plan.needsChoice).toEqual(['t-501']);
        expect(plan.waiting).toEqual([]);
        expect(plan.skipped).toEqual([]);
        expect(plan.counts).toEqual({keep: 2, all: 3});
    });

    it('a row with no linked charge needs no choice: it toggles', () => {
        const plan = planBulkDelete([buyA, free], ['t-520'], allRead);
        expect(plan.needsChoice).toEqual([]);
        expect(plan.toggles).toEqual([{tempId: 't-520', deleted: true}]);
    });

    it('a selected row already «del» toggles back without asking, and counts in nothing', () => {
        const ops = [editOp(BUY_A, {markedDelete: true}), editOp(FEE_A, {chargeOf: 't-501', parentUnlink: true, byParentChoice: true} as never), free];
        const plan = planBulkDelete(ops, ['t-501'], allRead);
        expect(plan.needsChoice).toEqual([]);
        expect(plan.toggles).toEqual([{tempId: 't-501', deleted: false}]);
        expect(plan.counts).toEqual({keep: 0, all: 0});
    });

    it('a selection mixing a parent, an unrelated row and a new row: one choice; all counts every row that goes', () => {
        const fresh = createOp('n-dep', {...fieldsOf(FEE_FREE), type: 'DEPOSIT' as DraftFields['type']});
        const ops = [buyA, feeA, taxA, free, fresh];
        const plan = planBulkDelete(ops, ['t-501', 't-520', 'n-dep'], allRead);
        expect(plan.needsChoice).toEqual(['t-501']);
        expect(plan.toggles).toContainEqual({tempId: 't-520', deleted: true});
        expect(plan.removals).toEqual(['n-dep']);
        expect(plan.counts, 'keep: the 2 charges; all: BUY + 2 charges + the free FEE + the new row').toEqual({keep: 2, all: 5});
    });

    it('a parent whose read is in flight waits; one whose read failed is skipped; neither toggles', () => {
        const ops = [buyA, feeA, editOp(BUY_B), free];
        const unread = (op: PendingOp): Unread => (op.tempId === 't-501' ? 'loading' : op.tempId === 't-511' ? 'failed' : null);
        const plan = planBulkDelete(ops, ['t-501', 't-511', 't-520'], unread);
        expect(plan.waiting).toEqual(['t-501']);
        expect(plan.skipped).toEqual(['t-511']);
        expect(plan.needsChoice).toEqual([]);
        expect(plan.toggles).toEqual([{tempId: 't-520', deleted: true}]);
    });

    it('unread is asked only of rows going «del»: a parent being restored never waits', () => {
        const ops = [editOp(BUY_A, {markedDelete: true}), free];
        const plan = planBulkDelete(ops, ['t-501'], () => 'loading');
        expect(plan.waiting).toEqual([]);
        expect(plan.toggles).toEqual([{tempId: 't-501', deleted: false}]);
    });

    it('a top-level charge of the parent (unlinked by hand), selected with it: its own toggle, outside the parent’s choice', () => {
        const unlinked = editOp(TAX_A, {chargeOf: 't-501', parentUnlink: true});
        const ops = [buyA, feeA, unlinked];
        const plan = planBulkDelete(ops, ['t-501', 't-503'], allRead);
        expect(plan.needsChoice).toEqual(['t-501']);
        expect(plan.toggles).toContainEqual({tempId: 't-503', deleted: true});
        expect(plan.counts, 'keep: the FEE alone; all: BUY + FEE + the TAX deleted anyway').toEqual({keep: 1, all: 3});
    });
});

describe('applyDeleteChoice — the choice onto the operations', () => {
    const buyA = editOp(BUY_A);
    const feeA = editOp(FEE_A, {chargeOf: 't-501'});
    const taxA = editOp(TAX_A, {chargeOf: 't-501'});

    it('«keep»: parent «del»; saved charges unlinked, marked byParentChoice, still under the parent', () => {
        const ops = [buyA, feeA, taxA];
        const out = applyDeleteChoice(ops, planBulkDelete(ops, ['t-501'], allRead), 'keep', get) as WithChoice[];
        expect(byTempId(out, 't-501')).toMatchObject({markedDelete: true});
        for (const id of ['t-502', 't-503']) {
            expect(byTempId(out, id), id).toMatchObject({chargeOf: 't-501', parentUnlink: true, byParentChoice: true, markedDelete: false});
            expect(isUnderParent(byTempId(out, id), out), `${id} sits under the parent «del»`).toBe(true);
        }
    });

    it('«all»: parent «del»; saved charges «del», marked byParentChoice', () => {
        const ops = [buyA, feeA, taxA];
        const out = applyDeleteChoice(ops, planBulkDelete(ops, ['t-501'], allRead), 'all', get) as WithChoice[];
        expect(byTempId(out, 't-501')).toMatchObject({markedDelete: true});
        for (const id of ['t-502', 't-503']) expect(byTempId(out, id), id).toMatchObject({markedDelete: true, byParentChoice: true});
        expect(
            out.some((op) => op.tempId === 't-502' && op.parentUnlink),
            '«del» wins over «scollega»',
        ).toBe(false);
    });

    it('«keep» on a new charge: a row of its own, no chargeOf nor followsParent, with the broker, asset and date it followed', () => {
        const parent = editOp(BUY_A);
        const stale = createOp('n-fee', {...fieldsOf(FEE_A), date: '2025-01-01', broker_id: 1, asset_id: null}, {chargeOf: 't-501', followsParent: true});
        const ops = [parent, stale];
        const out = applyDeleteChoice(ops, planBulkDelete(ops, ['t-501'], allRead), 'keep', get);
        const kept = byTempId(out, 'n-fee');
        expect(kept.chargeOf, 'on its own').toBeUndefined();
        expect(kept.followsParent, 'no longer follows').toBeUndefined();
        expect({broker_id: kept.fields.broker_id, asset_id: kept.fields.asset_id, date: kept.fields.date}, 'the values it followed, frozen').toEqual({broker_id: parent.fields.broker_id, asset_id: parent.fields.asset_id, date: parent.fields.date});
    });

    it('«all» on a new charge: it leaves the Bulk', () => {
        const ops = [buyA, createOp('n-fee', fieldsOf(FEE_A), {chargeOf: 't-501', followsParent: true})];
        const out = applyDeleteChoice(ops, planBulkDelete(ops, ['t-501'], allRead), 'all', get);
        expect(out.some((op) => op.tempId === 'n-fee')).toBe(false);
    });

    it('a linkNew charge (linked here, saved under no parent): «keep» only drops the local link; «all» marks it «del»', () => {
        const linked = editOp(FEE_FREE, {chargeOf: 't-501'});
        const ops = [buyA, linked];
        const kept = byTempId(applyDeleteChoice(ops, planBulkDelete(ops, ['t-501'], allRead), 'keep', get), 't-520') as WithChoice;
        expect(kept.chargeOf, 'the local link is gone').toBeUndefined();
        expect(kept.parentUnlink, 'nothing to send: it never had this parent saved').toBeUndefined();
        expect(chargeParentFields(kept, [buyA, kept], get), 'the payload names no parent').toBeNull();
        const gone = byTempId(applyDeleteChoice(ops, planBulkDelete(ops, ['t-501'], allRead), 'all', get), 't-520') as WithChoice;
        expect(gone).toMatchObject({markedDelete: true, byParentChoice: true});
    });

    it('the toggles and removals of the plan are applied with the choice', () => {
        const free = editOp(FEE_FREE);
        const fresh = createOp('n-dep', fieldsOf(FEE_FREE));
        const ops = [buyA, feeA, free, fresh];
        const out = applyDeleteChoice(ops, planBulkDelete(ops, ['t-501', 't-520', 'n-dep'], allRead), 'keep', get);
        expect(byTempId(out, 't-520')).toMatchObject({markedDelete: true});
        expect(out.some((op) => op.tempId === 'n-dep')).toBe(false);
    });

    it('restoring the parent undoes only what the choice set: a charge unlinked by hand before stays unlinked', () => {
        const byHand = editOp(TAX_A, {chargeOf: 't-501', parentUnlink: true});
        const before = [buyA, feeA, byHand];
        const deleted = applyDeleteChoice(before, planBulkDelete(before, ['t-501'], allRead), 'keep', get);
        const restored = applyDeleteChoice(deleted, planBulkDelete(deleted, ['t-501'], allRead), 'keep', get) as WithChoice[];
        expect(byTempId(restored, 't-501')).toMatchObject({markedDelete: false});
        const fee = byTempId(restored, 't-502') as WithChoice;
        expect(fee.parentUnlink, 'the FEE the choice unlinked is linked again').toBeUndefined();
        expect(fee.byParentChoice, 'and no longer marked').toBeUndefined();
        expect(byTempId(restored, 't-503'), 'the TAX unlinked by hand stays unlinked').toMatchObject({parentUnlink: true});
    });

    it('restoring after «all»: the saved charges come back linked; a new one removed does not come back', () => {
        const before = [buyA, feeA, createOp('n-fee', fieldsOf(FEE_A), {chargeOf: 't-501', followsParent: true})];
        const deleted = applyDeleteChoice(before, planBulkDelete(before, ['t-501'], allRead), 'all', get);
        const restored = applyDeleteChoice(deleted, planBulkDelete(deleted, ['t-501'], allRead), 'all', get) as WithChoice[];
        expect(byTempId(restored, 't-502')).toMatchObject({markedDelete: false});
        expect((byTempId(restored, 't-502') as WithChoice).byParentChoice).toBeUndefined();
        expect(restored.some((op) => op.tempId === 'n-fee')).toBe(false);
    });

    it('does not mutate its input', () => {
        const ops = [buyA, feeA, taxA];
        const copy = snapshot(ops);
        applyDeleteChoice(ops, planBulkDelete(ops, ['t-501'], allRead), 'keep', get);
        expect(ops).toEqual(copy);
    });
});

// ---------------------------------------------------------------------------
// F7-d — U3 «Link» inside the Bulk, and the rows that leave (contract 66-F7 §20.5, corrected by §21.2, §21.3, §22.2, §22.3)
// ---------------------------------------------------------------------------

/**
 * The shape pinned here (the implementer follows it):
 *
 *   bulkLinkSelection(rows, ops, get, opts): BulkLinkSelection
 *       rows: the selected operations (top-level rows, in selection order); ops: every operation of the Bulk; get: the
 *       store's read; opts: `LinkOptions` of `chargeLinkRules.ts` ({roleOf, canEdit}).
 *       BulkLinkSelection =
 *           | {kind: 'hidden'}
 *           | {kind: 'disabled'; reason: LinkReason | 'deleted'; params: …}   // params: the implementer's (§20.6, §22.1)
 *           | {kind: 'ok'; parent: PendingOp; charges: PendingOp[]};
 *       It reuses `linkSelection` on mirror rows: a negative synthetic id for a create; a mirror's
 *       `parent_transaction_id` is its parent in the Bulk (`chargeOf`, unless `parentUnlink`), or `parentLinkId`, or its
 *       saved one unless `parentUnlink`. Order of the outcomes: every `hidden` of `linkSelection` first (§22.2); then
 *       `deleted` (a «del» row in the selection); then the reasons of `linkSelection`.
 *
 * RED until `bulkCharges.ts` exports `bulkLinkSelection`: read through the namespace, so only these cases fail.
 */
type BulkLinkSelection = {kind: 'hidden'} | {kind: 'disabled'; reason: string; params?: unknown} | {kind: 'ok'; parent: PendingOp; charges: PendingOp[]};
type LinkOpts = {roleOf: (type: string) => 'charge' | 'parent' | null; canEdit: (brokerId: number) => boolean};
type BulkLinkSelectionFn = (rows: readonly PendingOp[], ops: readonly PendingOp[], g: (id: number) => TXReadItem | undefined, opts: LinkOpts) => BulkLinkSelection;

const ROLES: Record<string, 'charge' | 'parent' | null> = {BUY: 'parent', SELL: 'parent', DEPOSIT: 'parent', WITHDRAWAL: 'parent', FEE: 'charge', TAX: 'charge', TRANSFER: null, ADJUSTMENT: null};
const LINK_OPTS: LinkOpts = {roleOf: (type) => ROLES[type] ?? null, canEdit: () => true};

const bulkLinkSelection: BulkLinkSelectionFn = (rows, ops, g, opts) => c2<BulkLinkSelectionFn>('bulkLinkSelection')(rows, ops, g, opts);

/** A new charge typed on its own in the Bulk (not born in a parent's form: no `followsParent`). */
function newFeeFields(extra: Partial<DraftFields> = {}): DraftFields {
    return {...fieldsOf(FEE_FREE), description: 'new fee', ...extra};
}

/** `ok`, with the parent and the charges named by tempId. */
function expectOk(result: BulkLinkSelection, parent: string, charges: string[]): void {
    expect(result.kind, JSON.stringify(result)).toBe('ok');
    if (result.kind !== 'ok') return;
    expect(result.parent.tempId).toBe(parent);
    expect(tempIds(result.charges)).toEqual(charges);
}

/** `disabled`, with this reason. */
function expectOff(result: BulkLinkSelection, reason: string): void {
    expect({kind: result.kind, reason: result.kind === 'disabled' ? result.reason : undefined}, JSON.stringify(result)).toEqual({kind: 'disabled', reason});
}

describe('bulkLinkSelection — «Link» on the Bulk’s selection (U3)', () => {
    it('saved parent + saved free charge: ok', () => {
        const buy = editOp(BUY_B, {});
        const fee = editOp(FEE_FREE);
        const ops = [buy, fee];
        expectOk(bulkLinkSelection([buy, fee], ops, get, LINK_OPTS), 't-511', ['t-520']);
    });

    it('new parent + new charge: ok, the operations themselves come back', () => {
        const buy = createOp('n-buy', newBuyFields());
        const fee = createOp('n-fee', newFeeFields({date: '2026-10-20'}));
        const ops = [buy, fee];
        expectOk(bulkLinkSelection([buy, fee], ops, get, LINK_OPTS), 'n-buy', ['n-fee']);
    });

    it('saved parent + new charge: ok', () => {
        const buy = editOp(BUY_B);
        const fee = createOp('n-fee', newFeeFields());
        expectOk(bulkLinkSelection([buy, fee], [buy, fee], get, LINK_OPTS), 't-511', ['n-fee']);
    });

    it('new parent + saved free charge: ok', () => {
        const buy = createOp('n-buy', newBuyFields());
        const fee = editOp(FEE_FREE);
        expectOk(bulkLinkSelection([buy, fee], [buy, fee], get, LINK_OPTS), 'n-buy', ['t-520']);
    });

    it('two new charges with a new parent: ok, both, in selection order', () => {
        const buy = createOp('n-buy', newBuyFields());
        const fee = createOp('n-fee', newFeeFields());
        const tax = createOp('n-tax', {...newFeeFields(), type: 'TAX' as DraftFields['type'], description: 'new tax'});
        expectOk(bulkLinkSelection([tax, buy, fee], [buy, fee, tax], get, LINK_OPTS), 'n-buy', ['n-tax', 'n-fee']);
    });

    // §22.2: the hidden outcomes of linkSelection still win.
    it('two charges and no parent stay hidden, even when one of them is «del»', () => {
        const fee = editOp(FEE_FREE, {markedDelete: true});
        const other = createOp('n-fee', newFeeFields());
        expect(bulkLinkSelection([fee, other], [fee, other], get, LINK_OPTS)).toEqual({kind: 'hidden'});
    });

    it('a single row is hidden', () => {
        const buy = editOp(BUY_B);
        expect(bulkLinkSelection([buy], [buy], get, LINK_OPTS)).toEqual({kind: 'hidden'});
    });

    it('a parent «del» in the selection: off, reason deleted', () => {
        const buy = editOp(BUY_B, {markedDelete: true});
        const fee = editOp(FEE_FREE);
        expectOff(bulkLinkSelection([buy, fee], [buy, fee], get, LINK_OPTS), 'deleted');
    });

    it('a charge «del» in the selection: off, reason deleted', () => {
        const buy = editOp(BUY_B);
        const fee = editOp(FEE_FREE, {markedDelete: true});
        expectOff(bulkLinkSelection([buy, fee], [buy, fee], get, LINK_OPTS), 'deleted');
    });

    it('deleted is checked before the other reasons: a «del» charge on another broker says deleted, not otherBroker', () => {
        const buy = editOp(BUY_B);
        const fee: PendingOp = {...editOp(FEE_FREE, {markedDelete: true}), fields: {...fieldsOf(FEE_FREE), broker_id: 99}};
        expectOff(bulkLinkSelection([buy, fee], [buy, fee], get, LINK_OPTS), 'deleted');
    });

    it('two parents: off, twoParents', () => {
        const a = editOp(BUY_B);
        const b = createOp('n-buy', newBuyFields());
        const fee = editOp(FEE_FREE);
        expectOff(bulkLinkSelection([a, b, fee], [a, b, fee], get, LINK_OPTS), 'twoParents');
    });

    it('a charge on another broker: off, otherBroker', () => {
        const buy = editOp(BUY_B);
        const fee = createOp('n-fee', newFeeFields({broker_id: 99}));
        expectOff(bulkLinkSelection([buy, fee], [buy, fee], get, LINK_OPTS), 'otherBroker');
    });

    it('a charge on another asset: off, otherAsset', () => {
        const buy = editOp(BUY_B);
        const fee = createOp('n-fee', newFeeFields({asset_id: 202}));
        expectOff(bulkLinkSelection([buy, fee], [buy, fee], get, LINK_OPTS), 'otherAsset');
    });

    it('a charge still linked to a saved parent absent from the Bulk (its saved parent): off, linked', () => {
        const buy = editOp(BUY_B);
        // FEE_A's saved parent is BUY_A (501), which is not in the Bulk.
        const fee = editOp(FEE_A);
        expectOff(bulkLinkSelection([buy, fee], [buy, fee], get, LINK_OPTS), 'linked');
    });

    it('a charge linked in this Bulk to a saved parent absent from it (parentLinkId): off, linked', () => {
        const buy = editOp(BUY_B);
        const fee = createOp('n-fee', newFeeFields(), {parentLinkId: 501});
        expectOff(bulkLinkSelection([buy, fee], [buy, fee], get, LINK_OPTS), 'linked');
    });

    // §21.2: unlinked here from A, then linked to B — «unlink first» is already done.
    it('a top-level charge unlinked here from its parent A (parentUnlink), selected with parent B: ok', () => {
        const a = editOp(BUY_A);
        const feeA = editOp(FEE_A, {chargeOf: 't-501', parentUnlink: true});
        const b = editOp(BUY_B);
        const ops = [a, feeA, b];
        expectOk(bulkLinkSelection([b, feeA], ops, get, LINK_OPTS), 't-511', ['t-502']);
    });

    it('a saved charge whose saved parent is absent but unlinked here (parentUnlink, no chargeOf): ok', () => {
        const b = editOp(BUY_B);
        const feeA = editOp(FEE_A, {parentUnlink: true});
        expectOk(bulkLinkSelection([b, feeA], [b, feeA], get, LINK_OPTS), 't-511', ['t-502']);
    });

    it('a row the user cannot edit hides the button, as on the page', () => {
        const buy = editOp(BUY_B);
        const fee = editOp(FEE_FREE);
        expect(bulkLinkSelection([buy, fee], [buy, fee], get, {...LINK_OPTS, canEdit: (id) => id !== 77})).toEqual({kind: 'hidden'});
    });
});

/**
 * «paired» read from the Bulk's own state (66 F7-d, pair rule 8 of `charges.py`, `row_is_paired`): the backend refuses
 * a leg of a pair as parent or charge, and in one batch the pair links are applied before the charge links. So a
 * row is a leg of a pair when the Bulk holds it as one, as the payload does (`opToTxLike`): a visible row is paired
 * when another operation has `pairedWith === its tempId`; its hidden half carries `pairedWith`. The saved row's
 * `related_transaction_id` alone is not the answer: a new pair has none, and a saved pair split in this Bulk
 * (`handleSplitRow` Case A: the partner loses `pairedWith` and becomes visible) still has it.
 *
 * The pairs below use DEPOSIT / WITHDRAWAL, parent types of `ROLES`, so the other rules would say ok: a CASH_TRANSFER
 * or FX_CONVERSION leg has no charge role and would hide «Link» before «paired» is ever read.
 *
 * RED until `bulkLinkSelection` reads pairing from the operations: the new pair (no saved partner) and the split pair
 * (saved `related_transaction_id` still set) fail; the pair loaded as usual is a green guard.
 */
describe('bulkLinkSelection — «paired» from the Bulk’s own pairs (rule 8)', () => {
    /** A saved DEPOSIT / WITHDRAWAL pair on broker 77, asset 101 (the asset of FEE_FREE). */
    const DEP_P = row(540, 'DEPOSIT', {related_transaction_id: 541, cash: {code: 'EUR', amount: '100.000000'}, description: 'paired deposit'});
    const WD_P = row(541, 'WITHDRAWAL', {related_transaction_id: 540, cash: {code: 'EUR', amount: '-100.000000'}, description: 'paired withdrawal'});
    const PAIR_STORE = new Map<number, TXReadItem>([DEP_P, WD_P].map((r) => [r.id, r]));
    const pairGet = (id: number): TXReadItem | undefined => PAIR_STORE.get(id) ?? get(id);

    /** `disabled` for `paired`, naming this operation. */
    function expectPaired(result: BulkLinkSelection, tempId: string): void {
        expectOff(result, 'paired');
        const params = (result as {params?: {op?: PendingOp}}).params;
        expect(params?.op?.tempId, 'the row named is the leg of the pair').toBe(tempId);
    }

    it('a new pair in the Bulk (visible DEPOSIT + hidden WITHDRAWAL with pairedWith) with a new free FEE: off, paired, naming the DEPOSIT', () => {
        const dep = createOp('n-dep', {...fieldsOf(DEP_P), date: '2026-10-20', description: 'new paired deposit'}, {link_uuid: 'pair-uuid'});
        const wd = createOp('n-wd', {...fieldsOf(WD_P), date: '2026-10-20', description: 'new paired withdrawal'}, {pairedWith: 'n-dep', link_uuid: 'pair-uuid'});
        const fee = createOp('n-fee', newFeeFields({date: '2026-10-20'}));
        expectPaired(bulkLinkSelection([dep, fee], [dep, wd, fee], pairGet, LINK_OPTS), 'n-dep');
    });

    it('a saved pair split in this Bulk (both halves visible, no pairedWith either way) with a saved free FEE: ok', () => {
        // handleSplitRow Case A: the partner op stays in the Bulk, visible, and loses `pairedWith`; the store still
        // has `related_transaction_id` until the save, whose split runs before the charge links.
        const dep = editOp(DEP_P);
        const wd = editOp(WD_P);
        const fee = editOp(FEE_FREE);
        expectOk(bulkLinkSelection([dep, fee], [dep, wd, fee], pairGet, LINK_OPTS), 't-540', ['t-520']);
    });

    it('a saved pair loaded as usual (visible edit + hidden edit partner with pairedWith) with a saved free FEE: off, paired', () => {
        const dep = editOp(DEP_P, {link_uuid: 'saved-pair'});
        const wd = editOp(WD_P, {tempId: 'h-541', pairedWith: 't-540', link_uuid: 'saved-pair'});
        const fee = editOp(FEE_FREE);
        expectPaired(bulkLinkSelection([dep, fee], [dep, wd, fee], pairGet, LINK_OPTS), 't-540');
    });
});

/**
 * 66 C22d: `bulkLinkSelection` reads each row's type through `typeOf` (the Bulk passes `postSplitType`: a half of a
 * queued split reads the type the split gives it), for the mirror rows AND for the type the reason names
 * (`params.type`, which the toolbar's hint shows). Without `typeOf` it reads `fields.type`, as before.
 */
describe('bulkLinkSelection — the type of a row read through typeOf (66 C22d)', () => {
    type BulkLinkSelectionWithType = (rows: readonly PendingOp[], ops: readonly PendingOp[], g: (id: number) => TXReadItem | undefined, opts: LinkOpts, typeOf?: (op: PendingOp) => string) => BulkLinkSelection;
    const withType: BulkLinkSelectionWithType = (rows, ops, g, opts, typeOf) => c2<BulkLinkSelectionWithType>('bulkLinkSelection')(rows, ops, g, opts, typeOf);

    /** A saved CASH_TRANSFER pair split in this Bulk: the sender on 77 (−50), the receiver on 77 (+50); no `pairedWith`. */
    const CT_W = row(560, 'CASH_TRANSFER', {related_transaction_id: 561, cash: {code: 'EUR', amount: '-50.000000'}, description: 'split sender'});
    const CT_D = row(561, 'CASH_TRANSFER', {related_transaction_id: 560, cash: {code: 'EUR', amount: '50.000000'}, description: 'split receiver'});
    const CT_STORE = new Map<number, TXReadItem>([CT_W, CT_D].map((r) => [r.id, r]));
    const ctGet = (id: number): TXReadItem | undefined => CT_STORE.get(id) ?? get(id);
    /** The post-split types, as `postSplitType` gives them; any other row keeps its own. */
    const POST: Record<number, string> = {560: 'WITHDRAWAL', 561: 'DEPOSIT'};
    const typeOf = (op: PendingOp): string => (op.op === 'edit' && POST[op.txId]) || op.fields.type;

    it('without typeOf both halves read CASH_TRANSFER, no charge role: hidden', () => {
        const w = editOp(CT_W);
        const d = editOp(CT_D);
        const fee = editOp(FEE_FREE);
        expect(withType([w, d, fee], [w, d, fee], ctGet, LINK_OPTS)).toEqual({kind: 'hidden'});
    });

    it('with typeOf both halves are parents: off, twoParents, and params.type is the typeOf value of the second (DEPOSIT), not CASH_TRANSFER', () => {
        const w = editOp(CT_W);
        const d = editOp(CT_D);
        const fee = editOp(FEE_FREE);
        const result = withType([w, d, fee], [w, d, fee], ctGet, LINK_OPTS, typeOf);
        expectOff(result, 'twoParents');
        const params = (result as {params?: {op?: PendingOp; type?: string}}).params;
        expect({op: params?.op?.tempId, type: params?.type}, 'the second parent, named by its post-split type').toEqual({op: 't-561', type: 'DEPOSIT'});
    });

    it('the order of the selection picks the second parent: receiver first → params names the sender, WITHDRAWAL', () => {
        const w = editOp(CT_W);
        const d = editOp(CT_D);
        const fee = editOp(FEE_FREE);
        const result = withType([d, w, fee], [w, d, fee], ctGet, LINK_OPTS, typeOf);
        expectOff(result, 'twoParents');
        const params = (result as {params?: {op?: PendingOp; type?: string}}).params;
        expect({op: params?.op?.tempId, type: params?.type}).toEqual({op: 't-560', type: 'WITHDRAWAL'});
    });

    it('a half marked for deletion: off, deleted, and params.type is its typeOf value', () => {
        const d = editOp(CT_D, {markedDelete: true});
        const fee = editOp(FEE_FREE);
        const result = withType([d, fee], [editOp(CT_W), d, fee], ctGet, LINK_OPTS, typeOf);
        expectOff(result, 'deleted');
        expect((result as {params?: {type?: string}}).params?.type).toBe('DEPOSIT');
    });
});

describe('withoutRows — rows leaving the Bulk, and the new charges linked with «Link» (§21.3, §22.3)', () => {
    const withoutRows = (ops: readonly PendingOp[], ids: Iterable<string>): PendingOp[] => c2<(o: readonly PendingOp[], i: Iterable<string>) => PendingOp[]>('withoutRows')(ops, ids);

    it('a new charge born in its new parent’s form (followsParent) leaves with it', () => {
        const buy = createOp('n-buy', newBuyFields());
        const born = createOp('n-born', newFeeFields(), {chargeOf: 'n-buy', followsParent: true});
        const out = withoutRows([buy, born], ['n-buy']);
        expect(tempIds(out)).toEqual([]);
    });

    it('a new charge linked with «Link» (no followsParent) stays: a new top-level row, no chargeOf, its own values', () => {
        const buy = createOp('n-buy', newBuyFields());
        const linked = createOp('n-linked', newFeeFields({date: '2026-10-07', broker_id: 77, asset_id: 101}), {chargeOf: 'n-buy'});
        const out = withoutRows([buy, linked], ['n-buy']);
        expect(tempIds(out), 'only the parent leaves').toEqual(['n-linked']);
        const kept = byTempId(out, 'n-linked');
        expect(kept.chargeOf, 'no chargeOf left dangling').toBeUndefined();
        expect({broker_id: kept.fields.broker_id, asset_id: kept.fields.asset_id, date: kept.fields.date}).toEqual({broker_id: 77, asset_id: 101, date: '2026-10-07'});
    });

    it('both kinds under one new parent: the born one leaves, the linked one stays', () => {
        const buy = createOp('n-buy', newBuyFields());
        const born = createOp('n-born', newFeeFields(), {chargeOf: 'n-buy', followsParent: true});
        const linked = createOp('n-linked', newFeeFields(), {chargeOf: 'n-buy'});
        const saved = editOp(FEE_FREE, {chargeOf: 'n-buy'});
        const out = withoutRows([buy, born, linked, saved], ['n-buy']);
        expect(tempIds(out)).toEqual(['n-linked', 't-520']);
        for (const op of out) expect(op.chargeOf, op.tempId).toBeUndefined();
    });

    // §22.3: §12.5 unchanged — under a SAVED parent «Delete all» removes every new charge listed in the panel.
    it('«Delete all» on a saved parent still removes every new charge under it, followsParent or not', () => {
        const buy = editOp(BUY_B);
        const born = createOp('n-born', newFeeFields(), {chargeOf: 't-511', followsParent: true});
        const linked = createOp('n-linked', newFeeFields(), {chargeOf: 't-511'});
        const ops = [buy, born, linked];
        const out = applyDeleteChoice(ops, planBulkDelete(ops, ['t-511'], allRead), 'all', get);
        expect(tempIds(out)).toEqual(['t-511']);
        expect(byTempId(out, 't-511')).toMatchObject({markedDelete: true});
    });

    // §21.3: «Keep» on a create linked with «Link» keeps its own broker, asset and date (it never followed the parent).
    it('«Keep» on a saved parent with a new charge linked with «Link»: it stays with its own broker, asset and date', () => {
        const buy = editOp(BUY_B);
        const linked = createOp('n-linked', newFeeFields({date: '2026-10-07', broker_id: 77, asset_id: 101}), {chargeOf: 't-511'});
        const ops = [buy, linked];
        const out = applyDeleteChoice(ops, planBulkDelete(ops, ['t-511'], allRead), 'keep', get);
        const kept = byTempId(out, 'n-linked');
        expect(kept.chargeOf).toBeUndefined();
        expect({broker_id: kept.fields.broker_id, asset_id: kept.fields.asset_id, date: kept.fields.date}, 'its own, not BUY_B’s 2026-10-05').toEqual({broker_id: 77, asset_id: 101, date: '2026-10-07'});
    });
});

/**
 * 66 C22 (contract 66-C22 §1.1, §2.1, §5.4): one predicate of «leg of a pair», `isPairLeg(op, ops)`, exported by
 * `bulkCharges.ts`: `op.pairedWith !== undefined || ops.some((o) => o.pairedWith === op.tempId)`. A pair is the Bulk's,
 * as the payload sends it: a saved pair loaded as such, a merge queued in this Bulk (two saved rows, or a saved and a new
 * one: `collapseIntoPaired` hides one half with `pairedWith`), two new rows merged (`link_uuid`), the W4b placeholder of a
 * half the user cannot read, a hidden half whose partner is not there. A saved pair split in this Bulk is no pair (both
 * halves visible, no `pairedWith`), whatever the store's `related_transaction_id` still says.
 *
 * The same question is asked today in three places, which must agree with it on the same rows:
 *   - `pairIdOf` inside `bulkLinkSelection` (its `!= null` is the mirror row's `related_transaction_id`, read by the
 *     `paired` reason of `linkSelection`). The roles here make every non-charge type a parent, so no `hidden` outcome
 *     comes before the `paired` check (a CASH_TRANSFER leg would otherwise hide «Link» first);
 *   - `isUnderParent` (rule 8: a charge is never under a leg);
 *   - TBM:712 (`opToTxLike`, the form's `related_transaction_id` of the visible row): component level, in
 *     `TransactionBulkModal.test.ts`, describe «66 C22».
 *
 * RED until `bulkCharges.ts` exports `isPairLeg` (read through the namespace, `c2`): only the cases that call it fail.
 * The `pairIdOf` and `isUnderParent` cases are guards, green before and after.
 */
describe('isPairLeg — the one predicate of «leg of a pair» (66 C22)', () => {
    type IsPairLeg = (op: PendingOp, ops: readonly PendingOp[]) => boolean;
    const isPairLeg: IsPairLeg = (op, ops) => c2<IsPairLeg>('isPairLeg')(op, ops);

    /** Two saved rows, unpaired in the store: what a merge queued in this Bulk joins. */
    const DEP_Q = row(550, 'DEPOSIT', {asset_id: null, cash: {code: 'EUR', amount: '100.000000'}, description: 'queued deposit'});
    const WD_Q = row(551, 'WITHDRAWAL', {asset_id: null, broker_id: 88, cash: {code: 'EUR', amount: '-100.000000'}, description: 'queued withdrawal'});
    /** A saved charge of DEP_Q: what an adoption on load reads (path 7). */
    const FEE_Q = row(552, 'FEE', {asset_id: null, parent_transaction_id: 550, cash: {code: 'EUR', amount: '-1.000000'}, description: 'fee of the queued deposit'});
    /** A saved pair, linked in the store. */
    const DEP_S = row(560, 'DEPOSIT', {asset_id: null, related_transaction_id: 561, cash: {code: 'EUR', amount: '100.000000'}, description: 'saved paired deposit'});
    const WD_S = row(561, 'WITHDRAWAL', {asset_id: null, broker_id: 88, related_transaction_id: 560, cash: {code: 'EUR', amount: '-100.000000'}, description: 'saved paired withdrawal'});
    /** A free saved FEE on the legs' broker, no asset: the charge `bulkLinkSelection` is asked about. */
    const FEE_C = row(570, 'FEE', {asset_id: null, cash: {code: 'EUR', amount: '-2.000000'}, description: 'free fee'});
    const LEG_STORE = new Map<number, TXReadItem>([DEP_Q, WD_Q, FEE_Q, DEP_S, WD_S, FEE_C].map((r) => [r.id, r]));
    const legGet = (id: number): TXReadItem | undefined => LEG_STORE.get(id) ?? get(id);

    /** Every non-charge type a parent: no `hidden` of `linkSelection` comes before its `paired` reason. */
    const EQ_OPTS = {roleOf: (type: string): 'charge' | 'parent' | null => (type === 'FEE' || type === 'TAX' ? 'charge' : 'parent'), canEdit: () => true};

    const merged = (r: TXReadItem): DraftFields => ({...fieldsOf(r), type: 'CASH_TRANSFER' as DraftFields['type']});

    /** A case: the operations of the Bulk, the legs (true) and the rows that are no leg (false), by tempId. */
    type LegCase = {ops: PendingOp[]; legs: string[]; free: string[]};

    const CASES: Array<[string, () => LegCase]> = [
        ['a saved pair loaded as such (visible edit + hidden edit with pairedWith)', () => ({ops: [editOp(WD_S, {link_uuid: 's'}), editOp(DEP_S, {tempId: 'h-560', pairedWith: 't-561', link_uuid: 's'})], legs: ['t-561', 'h-560'], free: []})],
        [
            'a merge of two saved rows queued in this Bulk (the store still unpaired)',
            () => ({
                ops: [
                    {...editOp(WD_Q), fields: merged(WD_Q)},
                    {...editOp(DEP_Q, {pairedWith: 't-551'}), fields: merged(DEP_Q)},
                ],
                legs: ['t-551', 't-550'],
                free: [],
            }),
        ],
        ['a merge of a saved row and a new one queued in this Bulk', () => ({ops: [{...editOp(WD_Q), fields: merged(WD_Q)}, createOp('n-dep', merged(DEP_Q), {pairedWith: 't-551', link_uuid: 'mixed'})], legs: ['t-551', 'n-dep'], free: []})],
        ['two new rows merged (shared link_uuid, not queued)', () => ({ops: [createOp('n-wd', merged(WD_Q), {link_uuid: 'nn'}), createOp('n-dep', merged(DEP_Q), {pairedWith: 'n-wd', link_uuid: 'nn'})], legs: ['n-wd', 'n-dep'], free: []})],
        ['a saved pair split in this Bulk (both halves visible, no pairedWith; the store still linked)', () => ({ops: [editOp(WD_S), editOp(DEP_S)], legs: [], free: ['t-561', 't-560']})],
        [
            'W4b: a readable half and the placeholder of the half the user cannot read',
            () => ({
                ops: [editOp(WD_S, {link_uuid: 'w4b'}), {op: 'edit', txId: 9_560, markedDelete: false, tempId: 'ph-9560', createdSeq: 9_560, fields: {type: 'WITHDRAWAL', broker_id: 99, date: WD_S.date} as DraftFields, pairedWith: 't-561', link_uuid: 'w4b', inaccessible: true}],
                legs: ['t-561', 'ph-9560'],
                free: [],
            }),
        ],
        ['a hidden half whose partner is not in the Bulk (pairedWith naming no operation)', () => ({ops: [editOp(DEP_Q, {pairedWith: 'gone'})], legs: ['t-550'], free: []})],
        ['two lone rows, no pair', () => ({ops: [editOp(DEP_Q), editOp(WD_Q)], legs: [], free: ['t-550', 't-551']})],
    ];

    /** The case's operations with the free FEE beside them, and the FEE itself. */
    function withFee(c: LegCase): {ops: PendingOp[]; fee: PendingOp} {
        const fee = editOp(FEE_C);
        return {ops: [...c.ops, fee], fee};
    }

    /** Whether `bulkLinkSelection` reads `op` as a leg (`pairIdOf(op) != null` → its mirror's `related_transaction_id`). */
    function linkReadsPaired(op: PendingOp, ops: readonly PendingOp[], fee: PendingOp): boolean {
        const result = bulkLinkSelection([op, fee], ops, legGet, EQ_OPTS);
        return result.kind === 'disabled' && result.reason === 'paired';
    }

    it.each(CASES)('guard — pairIdOf != null (bulkLinkSelection «paired») on %s: exactly the legs', (_label, build) => {
        const c = build();
        const {ops, fee} = withFee(c);
        for (const id of c.legs) expect(linkReadsPaired(byTempId(ops, id), ops, fee), `${id} is a leg`).toBe(true);
        for (const id of c.free) expect(linkReadsPaired(byTempId(ops, id), ops, fee), `${id} is no leg`).toBe(false);
    });

    it.each(CASES)('isPairLeg on %s: true for the legs, false otherwise — and equal to pairIdOf != null on every row', (_label, build) => {
        const c = build();
        const {ops, fee} = withFee(c);
        for (const id of c.legs) expect(isPairLeg(byTempId(ops, id), ops), `${id} is a leg`).toBe(true);
        for (const id of c.free) expect(isPairLeg(byTempId(ops, id), ops), `${id} is no leg`).toBe(false);
        expect(isPairLeg(fee, ops), 'the free FEE is no leg').toBe(false);
        for (const op of ops) {
            if (op === fee) continue;
            expect(isPairLeg(op, ops), `${op.tempId}: isPairLeg and pairIdOf != null agree`).toBe(linkReadsPaired(op, ops, fee));
        }
    });

    it('isPairLeg reads the operations as given: no input mutated', () => {
        const c = CASES[1][1]();
        const before = snapshot(c.ops);
        for (const op of c.ops) isPairLeg(op, c.ops);
        expect(c.ops).toEqual(before);
    });

    // Rule 8, unchanged by C22 (C21 put it in `isUnderParent`): a charge owned by a leg is never under it; owned by a row
    // that is no leg, it is. The same rows as above.
    it.each(CASES)('guard — isUnderParent (rule 8) on %s: a FEE with chargeOf a leg is not under it; with chargeOf a row that is no leg it is', (_label, build) => {
        const c = build();
        for (const id of c.legs) {
            const fee = editOp(FEE_C, {chargeOf: id});
            expect(isUnderParent(fee, [...c.ops, fee]), `chargeOf the leg ${id}`).toBe(false);
        }
        for (const id of c.free) {
            const fee = editOp(FEE_C, {chargeOf: id});
            expect(isUnderParent(fee, [...c.ops, fee]), `chargeOf ${id}, no leg`).toBe(true);
        }
    });

    // Path 7 (§1.6): the adoption on load does not look at pairs, so a saved charge of a leg takes the leg as `chargeOf`;
    // it is never drawn under it (rule 8). In the Bulk the adoption cannot even reach a leg: a row with charges not read
    // is not offered for a merge (C21, `TransactionBulkModal.test.ts` «C21 §2.1: saved + saved, the DEPOSIT counts a
    // charge still being read / whose read failed»).
    it('guard, path 7 — a saved charge of a queued leg, adopted on load: chargeOf the leg, never under it', () => {
        const legs = [
            {...editOp(WD_Q), fields: merged(WD_Q)},
            {...editOp(DEP_Q, {pairedWith: 't-551'}), fields: merged(DEP_Q)},
        ];
        const out = adoptCharges([...legs, editOp(FEE_Q)], legGet);
        const fee = byTxId(out, FEE_Q.id);
        expect(fee.chargeOf, 'the adoption names the saved parent, a leg').toBe('t-550');
        expect(isUnderParent(fee, out), 'rule 8: never under a leg').toBe(false);
    });
});

// ---------------------------------------------------------------------------
// 66 C22c — unlinkCharge: «unlink» only from a SAVED parent; a pending link is dropped
// ---------------------------------------------------------------------------

/**
 * Consultant's decision (20/11, F7 contract §12.6 and F7-d): `parentUnlink` («scollega», `parent_transaction_id: 0`) is
 * only for a charge cut from its SAVED parent. A link that is only pending — `chargeOf` a Bulk row that is not its saved
 * parent, `parentLinkId`, or any link of a new charge (the `linkNew` test of `chargeDraftsFor`) — is undone by dropping it.
 * `unlinkCharge(op, ops, get)` returns the charge's operation unlinked (assumed: the one operation, not the array); a flag
 * that is off is absent (`without`), never `false`.
 *
 *   - saved parent == the current owner (`chargeOf` its edit row, or `parentLinkId` = it) → `parentUnlink: true`,
 *     `chargeOf` kept;
 *   - saved parent P present but another owner now → back to what it was BEFORE that link: unlinked from P
 *     (`parentUnlink: true`), sitting under P when the Bulk holds P's edit row (`chargeOf` = P's tempId: the «unlink»
 *     badge needs a `chargeOf`), with no `chargeOf` when P is not in the Bulk; `parentLinkId` and `followsParent`
 *     dropped either way, and the payload sends 0 (lane correction, 21/11);
 *   - no saved parent (a saved charge of nobody, or a create) → `chargeOf`, `parentLinkId`, `parentUnlink`,
 *     `followsParent` and `byParentChoice` dropped; a create that followed its owner (`followsParent`) keeps the owner's
 *     broker, asset and date it was following, as «Keep» does (`applyDeleteChoice`), every other field its own.
 * The cells a model cannot hold are left out: a create has no saved parent, and a create row is never a saved parent.
 *
 * RED until `bulkCharges.ts` exports `unlinkCharge` (read through the namespace, `c2`): only these cases fail.
 */
describe('unlinkCharge — «unlink» only from a saved parent; a pending link is dropped (66 C22c)', () => {
    type UnlinkCharge = (op: PendingOp, ops: readonly PendingOp[], get: (id: number) => TXReadItem | undefined) => PendingOp;
    const unlinkCharge: UnlinkCharge = (op, ops, g) => c2<UnlinkCharge>('unlinkCharge')(op, ops, g);

    type Expected = 'unlink-keep-owner' | 'unlink-under-saved' | 'unlink-saved-absent' | 'drop-all';
    /** `fields`: the fields expected out, when they are not the charge's own. */
    type Cell = {charge: PendingOp; ops: PendingOp[]; expected: Expected; fields?: DraftFields};

    const newBuy = (): PendingOp => createOp('n-buy', newBuyFields());
    /** A new FEE whose own broker, asset and date differ from every owner's, so that taking the owner's shows. */
    const NEW_FEE_FIELDS: DraftFields = {...newBuyFields(), broker_id: 99, asset_id: 202, date: '2026-11-11', type: 'FEE' as DraftFields['type'], quantity: '0', cash: {code: 'EUR', amount: '1.000000'}, description: 'new fee'};
    const newFee = (chargeOf: string, followsParent = true): PendingOp => createOp('n-fee', {...NEW_FEE_FIELDS}, followsParent ? {chargeOf, followsParent: true} : {chargeOf});
    /** The new FEE's fields with the broker, asset and date of the owner it followed. */
    const followed = (owner: DraftFields): DraftFields => ({...NEW_FEE_FIELDS, broker_id: owner.broker_id, asset_id: owner.asset_id, date: owner.date});

    /** The charge among the operations of its case: its owner (when any), another parent, a new BUY. */
    function cell(charge: PendingOp, others: PendingOp[], expected: Expected, fields?: DraftFields): Cell {
        return {charge, ops: [...others, charge], expected, fields};
    }

    const CELLS: Array<[string, () => Cell]> = [
        // Saved parent == the current owner.
        ['saved parent == owner, chargeOf its edit row', () => cell(editOp(FEE_A, {chargeOf: 't-501'}), [editOp(BUY_A), editOp(BUY_B)], 'unlink-keep-owner')],
        ['saved parent == owner, parentLinkId = it (the parent out of the Bulk)', () => cell(editOp(FEE_A, {parentLinkId: BUY_A.id}), [editOp(BUY_B)], 'unlink-keep-owner')],
        // Saved parent present, another owner now; the saved parent's edit row in the Bulk.
        ['saved parent present but another, chargeOf another edit row; the saved parent in the Bulk', () => cell(editOp(FEE_A, {chargeOf: 't-511'}), [editOp(BUY_A), editOp(BUY_B)], 'unlink-under-saved')],
        ['saved parent present but another, chargeOf a create row; the saved parent in the Bulk', () => cell(editOp(FEE_A, {chargeOf: 'n-buy'}), [editOp(BUY_A), newBuy()], 'unlink-under-saved')],
        ['saved parent present but another, parentLinkId another saved row; the saved parent in the Bulk', () => cell(editOp(FEE_A, {parentLinkId: BUY_B.id}), [editOp(BUY_A)], 'unlink-under-saved')],
        // The same, the saved parent not in the Bulk.
        ['saved parent present but another, chargeOf another edit row; the saved parent not in the Bulk', () => cell(editOp(FEE_A, {chargeOf: 't-511'}), [editOp(BUY_B)], 'unlink-saved-absent')],
        ['saved parent present but another, chargeOf a create row; the saved parent not in the Bulk', () => cell(editOp(FEE_A, {chargeOf: 'n-buy'}), [newBuy()], 'unlink-saved-absent')],
        ['saved parent present but another, parentLinkId another saved row; the saved parent not in the Bulk', () => cell(editOp(FEE_A, {parentLinkId: BUY_B.id}), [], 'unlink-saved-absent')],
        // No saved parent.
        ['no saved parent, chargeOf an edit row', () => cell(editOp(FEE_FREE, {chargeOf: 't-501'}), [editOp(BUY_A)], 'drop-all')],
        ['no saved parent, chargeOf a create row', () => cell(editOp(FEE_FREE, {chargeOf: 'n-buy'}), [newBuy()], 'drop-all')],
        ['no saved parent, parentLinkId a saved row', () => cell(editOp(FEE_FREE, {parentLinkId: BUY_B.id}), [editOp(BUY_A)], 'drop-all')],
        ['no saved parent, chargeOf an edit row, set by a delete choice (byParentChoice)', () => cell({...editOp(FEE_FREE, {chargeOf: 't-501'}), byParentChoice: true} as PendingOp, [editOp(BUY_A)], 'drop-all')],
        ['the charge is a create, chargeOf an edit row (followsParent): the owner’s broker, asset and date taken', () => cell(newFee('t-501'), [editOp(BUY_A)], 'drop-all', followed(fieldsOf(BUY_A)))],
        ['the charge is a create, chargeOf a create row (followsParent): the owner’s broker, asset and date taken', () => cell(newFee('n-buy'), [newBuy()], 'drop-all', followed(newBuyFields()))],
        ['the charge is a create, chargeOf an edit row, opened on its own (no followsParent): its own fields', () => cell(newFee('t-501', false), [editOp(BUY_A)], 'drop-all')],
    ];

    it.each(CELLS)('%s', (_label, build) => {
        const {charge, ops, expected, fields} = build();
        const out = unlinkCharge(charge, ops, get);
        const flags = {chargeOf: out.chargeOf, parentLinkId: out.parentLinkId, parentUnlink: out.parentUnlink, followsParent: out.followsParent};
        if (expected === 'unlink-keep-owner') {
            expect(out.parentUnlink, 'unlinked from its saved parent').toBe(true);
            expect(out.chargeOf, 'the owner kept').toBe(charge.chargeOf);
            expect(chargeParentFields(out, ops, get), 'the payload unlinks it').toEqual({parent_transaction_id: 0});
        } else if (expected === 'unlink-under-saved') {
            expect(flags, 'back under its saved parent, unlinked from it; the pending link dropped').toEqual({chargeOf: `t-${BUY_A.id}`, parentLinkId: undefined, parentUnlink: true, followsParent: undefined});
            expect(chargeParentFields(out, ops, get), 'the payload unlinks it from its saved parent').toEqual({parent_transaction_id: 0});
        } else if (expected === 'unlink-saved-absent') {
            expect(flags, 'unlinked from its saved parent, which the Bulk does not hold; the pending link dropped').toEqual({chargeOf: undefined, parentLinkId: undefined, parentUnlink: true, followsParent: undefined});
            expect(chargeParentFields(out, ops, get), 'the payload unlinks it from its saved parent').toEqual({parent_transaction_id: 0});
        } else {
            expect({...flags, byParentChoice: (out as WithChoice).byParentChoice}, 'the pending link dropped, nothing else set').toEqual({chargeOf: undefined, parentLinkId: undefined, parentUnlink: undefined, followsParent: undefined, byParentChoice: undefined});
            expect(chargeParentFields(out, ops, get), 'the payload says nothing about a parent').toBeNull();
        }
        expect({op: out.op, tempId: out.tempId, fields: out.fields}, 'the rest of the operation unchanged').toEqual({op: charge.op, tempId: charge.tempId, fields: fields ?? charge.fields});
    });

    // `applyChargeDrafts` with `deps.get`: FEE_A, saved under BUY_A, unlinked from it here and then linked to BUY_B (the
    // link «Link» makes: `chargeOf` BUY_B, no `parentUnlink`). In BUY_B's Form its chip is `linkNew`; set to «unlink»,
    // or left out by the Form (the «dropped» branch at the end), the link made here is undone back to what it was
    // before it: unlinked from BUY_A, under BUY_A when the Bulk holds it; the payload sends 0.
    it.each([
        ['its linkNew chip set to «unlink»', 'unlink', true],
        ['its linkNew chip left out by the Form', 'dropped', true],
        ['its linkNew chip set to «unlink», BUY_A not in the Bulk', 'unlink', false],
        ['its linkNew chip left out by the Form, BUY_A not in the Bulk', 'dropped', false],
    ] as const)('applyChargeDrafts — FEE_A unlinked from its saved BUY_A, linked to BUY_B, then in BUY_B’s Form %s: unlinked from BUY_A again, payload 0', (_label, how, withA) => {
        const ops = [...(withA ? [editOp(BUY_A)] : []), editOp(BUY_B), editOp(FEE_B, {chargeOf: 't-511'}), editOp(FEE_A, {chargeOf: 't-511'})];
        const parent = byTxId(ops, BUY_B.id);
        const drafts = chargeDraftsFor(parent, ops, get);
        expect(draftByKey(drafts, `saved-${FEE_A.id}`).linkNew, 'premise: FEE_A is a link made here').toBe(true);
        const answer = how === 'unlink' ? drafts.map((draft) => (draft.key === `saved-${FEE_A.id}` ? {...draft, state: 'unlink' as const} : draft)) : drafts.filter((draft) => draft.key !== `saved-${FEE_A.id}`);

        const out = applyChargeDrafts(parent, ops, answer, makeDeps());

        const fee = byTxId(out, FEE_A.id);
        expect({chargeOf: fee.chargeOf, parentLinkId: fee.parentLinkId, parentUnlink: fee.parentUnlink}, 'unlinked from BUY_A, as before the link').toEqual({chargeOf: withA ? `t-${BUY_A.id}` : undefined, parentLinkId: undefined, parentUnlink: true});
        expect(chargeParentFields(fee, out, get), 'the payload unlinks it from BUY_A').toEqual({parent_transaction_id: 0});
        expect(byTxId(out, FEE_B.id), 'FEE_B, saved under BUY_B, untouched').toEqual(byTxId(ops, FEE_B.id));
    });

    it('reads its inputs as given: neither the charge nor the operations mutated', () => {
        const {charge, ops} = CELLS[2][1]();
        const before = snapshot({charge, ops});
        unlinkCharge(charge, ops, get);
        expect({charge, ops}).toEqual(before);
    });
});

// ---------------------------------------------------------------------------
// TL-3 — «Clona» carries the linked-charges structure (project 66, lot TL-3)
// ---------------------------------------------------------------------------

/**
 * TL-3 (FEE consultant): cloning a parent that still has linked charges copies them too, linked to the parent's copy.
 * TL-10 (the developer, 25/11: «non lasciamola collegata alla madre e non ricreiamo la madre») reverses TL-3's other
 * half: the copy of a charge cloned without its parent is born FREE — no `parentLinkId`, no `chargeOf` — and the parent
 * is not cloned. The pure half lives in `bulkCharges.ts`:
 *
 *   - `PendingOp.clonedFields`  a charge copy brought by «Clona» with or under its parent holds the values it was born
 *                               with; `isUntouchedClone` = a create whose fields still equal them (`sameDraftFields`:
 *                               decimals exactly, `'10' == '10.00'`; tags by value).
 *   - `cloneChargeLink`         (TL-3) gone with TL-10, and `CloneLink` with it: a charge's copy has no link to decide.
 *                               Pinned by its absence from the module (read through the namespace, so this file
 *                               compiles before and after the function leaves).
 *   - `cloneChargesUnder`       the copies of the charges still linked under a parent, owned by the parent's copy.
 *   - `wireClonedRows`          the page's clone intent: a cloned charge whose parent is cloned too goes under the
 *                               parent's clone; one cloned without it comes out as it went in (TL-10: free); the charges
 *                               read added as copies under their parent's clone.
 *   - `withoutRows`             a parent's copy trashed takes its untouched charge copies with it; a touched one stays,
 *                               free.
 *   - `unlinkCharge`, `linkInBulk`, the «unlink» branch of `applyChargeDrafts`: `clonedFields` goes with the link.
 *
 * RED until `bulkCharges.ts` exports the new functions (read through the namespace, `c2`, so only their cases fail) and
 * the existing ones drop or honour `clonedFields`. `clonedFields` is read through a local cast (`WithClone`) until
 * `PendingOp` declares it.
 */
type WithClone = PendingOp & {clonedFields?: DraftFields};
type SameDraftFields = (a: DraftFields, b: DraftFields) => boolean;
type IsUntouchedClone = (op: PendingOp) => boolean;
type CloneChargesUnder = (parent: PendingOp, parentCopyTempId: string, ops: readonly PendingOp[], makeCopy: (charge: PendingOp) => PendingOp) => PendingOp[];
type WireClonedRows = (sources: readonly TXReadItem[], clones: readonly PendingOp[], readCharges: readonly TXReadItem[] | null, makeCreate: (tx: TXReadItem) => PendingOp) => {ops: PendingOp[]; expanded: string[]};
type WithoutRowsFn = (ops: readonly PendingOp[], ids: Iterable<string>) => PendingOp[];
type UnlinkChargeFn = (op: PendingOp, ops: readonly PendingOp[], g: (id: number) => TXReadItem | undefined) => PendingOp;
type LinkInBulkFn = (ops: readonly PendingOp[], parent: PendingOp, charges: readonly PendingOp[]) => PendingOp[];

const sameDraftFields: SameDraftFields = (a, b) => c2<SameDraftFields>('sameDraftFields')(a, b);
const isUntouchedClone: IsUntouchedClone = (op) => c2<IsUntouchedClone>('isUntouchedClone')(op);
const cloneChargesUnder: CloneChargesUnder = (parent, copyId, ops, makeCopy) => c2<CloneChargesUnder>('cloneChargesUnder')(parent, copyId, ops, makeCopy);
const wireClonedRows: WireClonedRows = (sources, clones, read, makeCreate) => c2<WireClonedRows>('wireClonedRows')(sources, clones, read, makeCreate);
const tl3WithoutRows: WithoutRowsFn = (ops, ids) => c2<WithoutRowsFn>('withoutRows')(ops, ids);
const tl3UnlinkCharge: UnlinkChargeFn = (op, ops, g) => c2<UnlinkChargeFn>('unlinkCharge')(op, ops, g);
const tl3LinkInBulk: LinkInBulkFn = (ops, parent, charges) => c2<LinkInBulkFn>('linkInBulk')(ops, parent, charges);

/** A saved BUY whose FEE and TAX sit on days of their own (rule 4: a charge's date is free), so «keeps its own date»
 *  cannot be told apart from «took the parent's». */
const BUY_D = row(601, 'BUY', {date: '2026-10-01', charges_count: 2, description: 'buy D'});
const FEE_D = row(602, 'FEE', {parent_transaction_id: 601, date: '2026-10-03', cash: {code: 'EUR', amount: '-1.500000'}, description: 'fee D'});
const TAX_D = row(603, 'TAX', {parent_transaction_id: 601, date: '2026-10-04', cash: {code: 'EUR', amount: '-0.250000'}, description: 'tax D'});

/** The copy of a saved row as the editor makes it: a create with the row's fields. */
function copyOf(tempId: string, r: TXReadItem, extra: Omit<OpExtra, 'markedDelete' | 'tempId'> & {clonedFields?: DraftFields} = {}): WithClone {
    return {...createOp(tempId, fieldsOf(r)), ...extra} as WithClone;
}

/** A charge copy brought by «Clona» under the parent copy `chargeOf`, born untouched. */
function broughtCopy(tempId: string, r: TXReadItem, chargeOf: string): WithClone {
    const fields = fieldsOf(r);
    return {...createOp(tempId, fields, {chargeOf}), clonedFields: structuredClone(fields)} as WithClone;
}

describe('TL-3 applyChargeDrafts — an unchanged draft of a cloned charge keeps the copy as it is', () => {
    it('the parent copy’s Form handed back unchanged: same tempId, the copy’s own date (not the parent’s), no followsParent, still untouched', () => {
        const parent = copyOf('c-buy', BUY_D);
        const fee = broughtCopy('c-fee', FEE_D, 'c-buy');
        expect(fee.fields.date, 'premise: the FEE copy has a date of its own').not.toBe(parent.fields.date);
        const ops = [parent, fee];
        const drafts = chargeDraftsFor(parent, ops, get);
        expect(
            drafts.map((d) => d.key),
            'premise: the Form sees the copy as a new charge of the parent',
        ).toEqual(['op-c-fee']);

        const out = applyChargeDrafts(parent, ops, drafts, makeDeps());

        const kept = byTempId(out, 'c-fee') as WithClone;
        expect(kept.fields.date, 'its own date, not the parent’s').toBe(FEE_D.date);
        expect(kept.chargeOf).toBe('c-buy');
        expect(kept.followsParent, 'a copy never follows its parent').toBeUndefined();
        expect(kept.clonedFields, 'the values it was born with are kept').toEqual(fieldsOf(FEE_D));
        expect(out).toHaveLength(2);
        expect(isUntouchedClone(kept), 'nothing was changed: still an untouched copy').toBe(true);
    });

    it('a changed draft: the copy stays under the parent copy, but it is no longer untouched', () => {
        const parent = copyOf('c-buy', BUY_D);
        const ops = [parent, broughtCopy('c-fee', FEE_D, 'c-buy')];
        const drafts = chargeDraftsFor(parent, ops, get).map((d) => ({...d, description: 'fee D, changed'}));

        const out = applyChargeDrafts(parent, ops, drafts, makeDeps());

        const changed = byTempId(out, 'c-fee');
        expect(changed.chargeOf).toBe('c-buy');
        expect(changed.fields.description).toBe('fee D, changed');
        expect(isUntouchedClone(changed)).toBe(false);
    });

    it('«unlink» on a copy in the parent copy’s Form: a row of its own, its own date, chargeOf and clonedFields gone', () => {
        const parent = copyOf('c-buy', BUY_D);
        const ops = [parent, broughtCopy('c-fee', FEE_D, 'c-buy')];
        const drafts = chargeDraftsFor(parent, ops, get).map((d) => ({...d, state: 'unlink' as const}));

        const out = applyChargeDrafts(parent, ops, drafts, makeDeps());

        const free = byTempId(out, 'c-fee') as WithClone;
        expect({chargeOf: free.chargeOf, followsParent: free.followsParent, clonedFields: free.clonedFields}).toEqual({chargeOf: undefined, followsParent: undefined, clonedFields: undefined});
        expect(free.fields.date, 'never followed the parent: its own date').toBe(FEE_D.date);
    });
});

describe('TL-3 sameDraftFields — two sets of fields equal by value', () => {
    const base = (): DraftFields => ({...fieldsOf(FEE_D), tags: ['a', 'b']});

    it('the same values in new objects: equal', () => {
        expect(sameDraftFields(base(), base())).toBe(true);
    });

    it('decimals compared exactly: 10 == 10.00 in cash and quantity', () => {
        const a = {...base(), quantity: '2', cash: {code: 'EUR', amount: '10'}};
        const b = {...base(), quantity: '2.000000', cash: {code: 'EUR', amount: '10.00'}};
        expect(sameDraftFields(a, b)).toBe(true);
    });

    it('a different amount, currency, date, note, type or tag: not equal', () => {
        const a = {...base(), cash: {code: 'EUR', amount: '10'}};
        expect(sameDraftFields(a, {...a, cash: {code: 'EUR', amount: '10.5'}}), 'amount').toBe(false);
        expect(sameDraftFields(a, {...a, cash: {code: 'USD', amount: '10'}}), 'currency').toBe(false);
        expect(sameDraftFields(a, {...a, cash: null}), 'cash removed').toBe(false);
        expect(sameDraftFields(a, {...a, date: '2026-10-09'}), 'date').toBe(false);
        expect(sameDraftFields(a, {...a, description: 'other'}), 'note').toBe(false);
        expect(sameDraftFields(a, {...a, type: 'TAX' as DraftFields['type']}), 'type').toBe(false);
        expect(sameDraftFields(a, {...a, tags: ['a']}), 'tags').toBe(false);
    });

    it('tags by value: equal arrays in different objects are equal', () => {
        expect(sameDraftFields({...base(), tags: ['x', 'y']}, {...base(), tags: ['x', 'y']})).toBe(true);
    });
});

describe('TL-3 isUntouchedClone — a copy brought by «Clona», as it was born', () => {
    it('a create with clonedFields equal to its fields: untouched', () => {
        expect(isUntouchedClone(broughtCopy('c-fee', FEE_D, 'c-buy'))).toBe(true);
    });

    it('equal by exact decimals (5 == 5.000000): untouched', () => {
        const op = broughtCopy('c-fee', FEE_D, 'c-buy');
        const reformatted = {...op, fields: {...op.fields, cash: {code: 'EUR', amount: `${op.fields.cash!.amount}000`}}} as WithClone;
        expect(isUntouchedClone(reformatted)).toBe(true);
    });

    it('a field changed since: touched', () => {
        const op = broughtCopy('c-fee', FEE_D, 'c-buy');
        expect(isUntouchedClone({...op, fields: {...op.fields, cash: {code: 'EUR', amount: '7'}}} as WithClone)).toBe(false);
    });

    it('a create without clonedFields (typed, or cloned alone), or a saved row: never an untouched clone', () => {
        expect(isUntouchedClone(createOp('n-fee', fieldsOf(FEE_D), {chargeOf: 'c-buy'}))).toBe(false);
        expect(isUntouchedClone({...editOp(FEE_A, {chargeOf: 't-501'}), clonedFields: fieldsOf(FEE_A)} as WithClone)).toBe(false);
    });
});

/**
 * TL-10 (contract of the lane, 26/11): «Clona riga» in the Bulk on a charge — under its parent or not — gives a free
 * copy, and so does «Clona» from the page on a charge whose parent is not cloned with it. There is no link left to
 * decide, so `cloneChargeLink` (TL-3: owner / saved parent / free with a reason) and its `CloneLink` leave
 * `bulkCharges.ts`; the Bulk's own behaviour is pinned in TransactionBulkModal.test.ts («66 TL-10»). What stays here is
 * the module's surface, read through the namespace so this file compiles before and after: RED until the function goes.
 */
describe('TL-10 the copy of a charge cloned alone is free — `cloneChargeLink` leaves bulkCharges.ts', () => {
    it('bulkCharges no longer exports cloneChargeLink: nothing decides a link for a charge’s copy', () => {
        expect(Object.keys(bulkChargesModule), 'TL-10: cloneChargeLink is gone (its copy is born free)').not.toContain('cloneChargeLink');
    });

    it('guard: what «Clona» on a parent still needs is exported (cloneChargesUnder, wireClonedRows, isUntouchedClone)', () => {
        for (const name of ['cloneChargesUnder', 'wireClonedRows', 'isUntouchedClone']) {
            expect((bulkChargesModule as unknown as Record<string, unknown>)[name], `bulkCharges exports ${name}`).toBeTypeOf('function');
        }
    });
});

describe('TL-3 cloneChargesUnder — the copies of the charges still linked under a parent', () => {
    const makeCopy = (charge: PendingOp): PendingOp => createOp(`copy-${charge.tempId}`, {...charge.fields});

    it('each linked charge copied once, owned by the parent copy, clonedFields = the copy’s fields, in ops order', () => {
        const ops = adoptCharges([editOp(BUY_A), editOp(FEE_A), editOp(TAX_A), editOp(BUY_B), editOp(FEE_B)], get);
        const spy = vi.fn(makeCopy);

        const copies = cloneChargesUnder(byTxId(ops, BUY_A.id), 'c-buy', ops, spy) as WithClone[];

        expect(tempIds(copies)).toEqual([`copy-t-${FEE_A.id}`, `copy-t-${TAX_A.id}`]);
        expect(spy).toHaveBeenCalledTimes(2);
        for (const copy of copies) {
            expect(copy.chargeOf).toBe('c-buy');
            expect(copy.clonedFields).toEqual(copy.fields);
            expect(isUntouchedClone(copy), copy.tempId).toBe(true);
        }
    });

    it('a charge «del» or «scollega» is not copied; a new charge under the parent is', () => {
        const ops = adoptCharges([editOp(BUY_A), editOp(FEE_A, {markedDelete: true}), editOp(TAX_A, {parentUnlink: true}), editOp(FEE_FREE, {chargeOf: 't-501'}), createOp('n-fee', fieldsOf(FEE_D), {chargeOf: 't-501'})], get);

        const copies = cloneChargesUnder(byTxId(ops, BUY_A.id), 'c-buy', ops, makeCopy);

        expect(tempIds(copies)).toEqual([`copy-t-${FEE_FREE.id}`, 'copy-n-fee']);
    });

    it('a parent with no linked charge: none; the operations are not mutated', () => {
        const ops = [editOp(BUY_B), editOp(FEE_FREE)];
        const before = snapshot(ops);
        expect(cloneChargesUnder(ops[0], 'c-buy', ops, makeCopy)).toEqual([]);
        expect(ops).toEqual(before);
    });
});

describe('TL-3 wireClonedRows — the page’s clone intent', () => {
    const makeCreate = (tx: TXReadItem): PendingOp => createOp(`r-${tx.id}`, fieldsOf(tx));

    it('a parent cloned alone: its charges read become copies under its clone, each on its own date; the group opens', () => {
        const spy = vi.fn(makeCreate);
        const cBuy = copyOf('c-buy', BUY_D);

        const {ops, expanded} = wireClonedRows([BUY_D], [cBuy], [FEE_D, TAX_D], spy);

        expect(ops).toHaveLength(3);
        expect(byTempId(ops, 'c-buy'), 'the parent clone comes out as it went in').toEqual(cBuy);
        for (const [id, date] of [
            [FEE_D.id, FEE_D.date],
            [TAX_D.id, TAX_D.date],
        ] as const) {
            const copy = byTempId(ops, `r-${id}`) as WithClone;
            expect(copy.chargeOf).toBe('c-buy');
            expect(copy.fields.date, 'its original’s date').toBe(date);
            expect(copy.clonedFields).toEqual(copy.fields);
        }
        expect(spy).toHaveBeenCalledTimes(2);
        expect(expanded).toEqual(['c-buy']);
    });

    // TL-10 reverses TL-3 here (the developer, 25/11): the copy of a charge cloned alone is free, its parent not cloned.
    it('TL-10: a charge cloned alone: its clone comes out as it went in — free (no parentLinkId, no chargeOf, no clonedFields), nothing read added', () => {
        const cFee = copyOf('c-fee', FEE_D);
        expect(FEE_D.parent_transaction_id, 'premise: the original FEE is linked to the BUY').toBe(BUY_D.id);

        const {ops, expanded} = wireClonedRows([FEE_D], [cFee], [], makeCreate);

        expect(tempIds(ops), 'only the FEE’s clone: the parent is not cloned').toEqual(['c-fee']);
        const fee = ops[0] as WithClone;
        expect({parentLinkId: fee.parentLinkId, chargeOf: fee.chargeOf, clonedFields: fee.clonedFields}, 'TL-10: a free copy').toEqual({parentLinkId: undefined, chargeOf: undefined, clonedFields: undefined});
        expect(fee, 'the clone exactly as it went in').toEqual(cFee);
        expect(fee.fields.date).toBe(FEE_D.date);
        expect(expanded).toEqual([]);
    });

    it('TL-10: a charge cloned beside another parent (not its own): free, and that parent’s group gets nothing of it', () => {
        const cFee = copyOf('c-fee', FEE_D);
        const cBuyB = copyOf('c-buyb', BUY_B);

        const {ops, expanded} = wireClonedRows([FEE_D, BUY_B], [cFee, cBuyB], [FEE_B], makeCreate);

        const fee = byTempId(ops, 'c-fee') as WithClone;
        expect({parentLinkId: fee.parentLinkId, chargeOf: fee.chargeOf, clonedFields: fee.clonedFields}, 'TL-10: the FEE’s copy is free').toEqual({parentLinkId: undefined, chargeOf: undefined, clonedFields: undefined});
        expect(byTempId(ops, `r-${FEE_B.id}`).chargeOf, 'guard: BUY B’s own charge read is copied under its clone').toBe('c-buyb');
        expect(expanded, 'only BUY B’s clone opens').toEqual(['c-buyb']);
    });

    it('TL-10: two sibling charges cloned without their parent: both free, nothing opens, nothing read added', () => {
        const cFee = copyOf('c-fee', FEE_D);
        const cTax = copyOf('c-tax', TAX_D);
        const spy = vi.fn(makeCreate);

        const {ops, expanded} = wireClonedRows([FEE_D, TAX_D], [cFee, cTax], [], spy);

        expect(tempIds(ops)).toEqual(['c-fee', 'c-tax']);
        for (const op of ops as WithClone[]) {
            expect({parentLinkId: op.parentLinkId, chargeOf: op.chargeOf, clonedFields: op.clonedFields}, `TL-10: ${op.tempId} is free`).toEqual({parentLinkId: undefined, chargeOf: undefined, clonedFields: undefined});
        }
        expect(spy).not.toHaveBeenCalled();
        expect(expanded).toEqual([]);
    });

    it('a parent and one of its charges selected together: the charge copied once, under the parent’s clone; the other read', () => {
        const spy = vi.fn(makeCreate);

        const {ops, expanded} = wireClonedRows([BUY_D, FEE_D], [copyOf('c-buy', BUY_D), copyOf('c-fee', FEE_D)], [FEE_D, TAX_D], spy);

        expect(ops).toHaveLength(3);
        const fee = byTempId(ops, 'c-fee') as WithClone;
        expect(fee.chargeOf).toBe('c-buy');
        expect(fee.parentLinkId, 'linked to the parent’s copy, not to the saved parent').toBeUndefined();
        expect(fee.clonedFields).toEqual(fee.fields);
        expect(byTempId(ops, `r-${TAX_D.id}`).chargeOf).toBe('c-buy');
        expect(spy, 'only the TAX is made from the read').toHaveBeenCalledTimes(1);
        expect(spy.mock.calls[0][0].id).toBe(TAX_D.id);
        expect(expanded).toEqual(['c-buy']);
    });

    it('the read failed (null): no extra copies; a charge selected with its parent is still wired to its clone', () => {
        const spy = vi.fn(makeCreate);
        const alone = wireClonedRows([BUY_D], [copyOf('c-buy', BUY_D)], null, spy);
        expect(tempIds(alone.ops)).toEqual(['c-buy']);
        expect(alone.expanded).toEqual([]);

        const both = wireClonedRows([BUY_D, FEE_D], [copyOf('c-buy', BUY_D), copyOf('c-fee', FEE_D)], null, spy);
        expect(both.ops).toHaveLength(2);
        expect(byTempId(both.ops, 'c-fee').chargeOf).toBe('c-buy');
        expect(both.expanded).toEqual(['c-buy']);
        expect(spy).not.toHaveBeenCalled();
    });

    it('a read charge of a parent not among the sources is ignored; two parents each get their own', () => {
        const one = wireClonedRows([BUY_D], [copyOf('c-buy', BUY_D)], [FEE_D, FEE_B], makeCreate);
        expect(tempIds(one.ops).sort()).toEqual(['c-buy', `r-${FEE_D.id}`].sort());

        const two = wireClonedRows([BUY_D, BUY_B], [copyOf('c-buy', BUY_D), copyOf('c-buyb', BUY_B)], [FEE_D, TAX_D, FEE_B], makeCreate);
        expect(two.ops).toHaveLength(5);
        expect(byTempId(two.ops, `r-${FEE_B.id}`).chargeOf).toBe('c-buyb');
        expect(byTempId(two.ops, `r-${TAX_D.id}`).chargeOf).toBe('c-buy');
        expect([...two.expanded].sort()).toEqual(['c-buy', 'c-buyb']);
    });

    it('reads its inputs as given', () => {
        const clones = [copyOf('c-buy', BUY_D), copyOf('c-fee', FEE_D)];
        const read = [FEE_D, TAX_D];
        const before = snapshot({clones, read});
        wireClonedRows([BUY_D, FEE_D], clones, read, makeCreate);
        expect({clones, read}).toEqual(before);
    });
});

describe('TL-3 withoutRows — a parent copy trashed takes its untouched charge copies', () => {
    it('the untouched copies leave with the parent copy', () => {
        const out = tl3WithoutRows([copyOf('c-buy', BUY_D), broughtCopy('c-fee', FEE_D, 'c-buy'), broughtCopy('c-tax', TAX_D, 'c-buy')], ['c-buy']);
        expect(tempIds(out)).toEqual([]);
    });

    it('a touched copy stays, a row of its own (no chargeOf), with its values', () => {
        const touched = broughtCopy('c-fee', FEE_D, 'c-buy');
        touched.fields = {...touched.fields, cash: {code: 'EUR', amount: '7'}};
        const out = tl3WithoutRows([copyOf('c-buy', BUY_D), touched, broughtCopy('c-tax', TAX_D, 'c-buy')], ['c-buy']);
        expect(tempIds(out)).toEqual(['c-fee']);
        expect(out[0].chargeOf).toBeUndefined();
        expect(out[0].fields).toMatchObject({cash: {code: 'EUR', amount: '7'}, date: FEE_D.date});
    });

    it('the copies under a parent copy that stays are untouched by the removal of another row', () => {
        const ops = [copyOf('c-buy', BUY_D), broughtCopy('c-fee', FEE_D, 'c-buy'), editOp(FEE_FREE)];
        const out = tl3WithoutRows(ops, [`t-${FEE_FREE.id}`]);
        expect(out).toEqual(ops.slice(0, 2));
    });

    it('the touched copy left by applyChargeDrafts stays when its parent copy is trashed (the two halves together)', () => {
        const parent = copyOf('c-buy', BUY_D);
        const ops = [parent, broughtCopy('c-fee', FEE_D, 'c-buy'), broughtCopy('c-tax', TAX_D, 'c-buy')];
        const drafts = chargeDraftsFor(parent, ops, get).map((d) => (d.key === 'op-c-fee' ? {...d, cash: {code: 'EUR', amount: '7'}} : d));
        const edited = applyChargeDrafts(parent, ops, drafts, makeDeps());

        const out = tl3WithoutRows(edited, ['c-buy']);

        expect(tempIds(out), 'the changed FEE copy stays; the untouched TAX copy leaves').toEqual(['c-fee']);
    });
});

describe('TL-3 clonedFields goes with the link', () => {
    it('unlinkCharge: a copy under a parent copy loses chargeOf and clonedFields', () => {
        const ops = [copyOf('c-buy', BUY_D), broughtCopy('c-fee', FEE_D, 'c-buy')];
        const out = tl3UnlinkCharge(ops[1], ops, get) as WithClone;
        expect({chargeOf: out.chargeOf, clonedFields: out.clonedFields}).toEqual({chargeOf: undefined, clonedFields: undefined});
        expect(out.fields).toEqual(ops[1].fields);
    });

    it('linkInBulk: a copy linked to another parent loses clonedFields', () => {
        const other = createOp('n-buy', newBuyFields());
        const ops = [copyOf('c-buy', BUY_D), broughtCopy('c-fee', FEE_D, 'c-buy'), other];
        const out = tl3LinkInBulk(ops, other, [ops[1]]);
        const fee = byTempId(out, 'c-fee') as WithClone;
        expect(fee.chargeOf).toBe('n-buy');
        expect(fee.clonedFields).toBeUndefined();
    });
});

// ---------------------------------------------------------------------------
// TL-2 — the form's charges picker sees the Bulk's rows (FEE consultant, lot TL-2)
// ---------------------------------------------------------------------------

/**
 * TL-2: inside the Bulk, «Link an existing charge…» of a parent's form reads the candidates on the Bulk's current state,
 * not only on the database. The pure half:
 *
 *   bulkChargeCandidates(parent, probe, ops, get, opts, typeOf?): {candidates: PendingOp[]; excluded: number[]}
 *       parent: the parent's operation, or null when its form creates it (a synthetic probe create stands in).
 *       probe:  the form's current broker, asset and type (`BulkChargeProbe`): they decide, not the parent's fields.
 *       Every charge-type operation (FEE/TAX through `typeOf`) other than the parent and not already owned by it (in the
 *       section): the «Link» rule (`bulkLinkSelection` on the probe parent and that operation) ok → a candidate; otherwise
 *       a saved one's txId goes to `excluded` (the form drops it from the DB rows).
 *
 * And the pick is the selection's «Link»: a saved charge picked in a parent's form comes out of `applyChargeDrafts` as
 * `linkInBulk` makes it (`byParentChoice` and `clonedFields` dropped as well).
 *
 * RED until `bulkCharges.ts` exports `bulkChargeCandidates` (read through the namespace, `c2`, so only these cases fail)
 * and `applyChargeDrafts`' saved «linked» branch drops `byParentChoice`.
 */
type BulkChargeProbe = {broker_id: number; asset_id: number | null; type: string};
type BulkChargeCandidatesFn = (parent: PendingOp | null, probe: BulkChargeProbe, ops: readonly PendingOp[], g: (id: number) => TXReadItem | undefined, opts: LinkOpts, typeOf?: (op: PendingOp) => string) => {candidates: PendingOp[]; excluded: number[]};

const bulkChargeCandidates: BulkChargeCandidatesFn = (parent, probe, ops, g, opts, typeOf) => c2<BulkChargeCandidatesFn>('bulkChargeCandidates')(parent, probe, ops, g, opts, typeOf);

/** The probe of a parent's form left as the parent is: its broker, asset and type. */
const probeOf = (op: PendingOp): BulkChargeProbe => ({broker_id: op.fields.broker_id, asset_id: op.fields.asset_id ?? null, type: op.fields.type});
/** The probe of a BUY form on BUY_A / BUY_B's broker and asset. */
const PROBE_BUY: BulkChargeProbe = {broker_id: 77, asset_id: 101, type: 'BUY'};
const sortedIds = (ids: readonly number[]): number[] => [...ids].sort((a, b) => a - b);

/** BUY_A with its FEE and TAX adopted (`chargeOf: 't-501'`), plus BUY_B with none of its own in the Bulk. */
function twoParents(): PendingOp[] {
    return [...adoptCharges([editOp(BUY_A), editOp(FEE_A), editOp(TAX_A)], get), editOp(BUY_B)];
}

describe('TL-2 bulkChargeCandidates — what the charges picker of a parent’s form may offer from the Bulk', () => {
    it('a new free charge of the Bulk is a candidate; nothing excluded', () => {
        const parent = editOp(BUY_B);
        const ops = [parent, createOp('n-fee', newFeeFields())];
        const result = bulkChargeCandidates(parent, probeOf(parent), ops, get, LINK_OPTS);
        expect(tempIds(result.candidates)).toEqual(['n-fee']);
        expect(result.excluded).toEqual([]);
    });

    it('a saved free charge of the Bulk, untouched, is a candidate (the form keeps one copy of it)', () => {
        const parent = editOp(BUY_B);
        const ops = [parent, editOp(FEE_FREE)];
        const result = bulkChargeCandidates(parent, probeOf(parent), ops, get, LINK_OPTS);
        expect(tempIds(result.candidates)).toEqual(['t-520']);
        expect(result.excluded).toEqual([]);
    });

    it('a saved charge unlinked here («scollega» in its parent’s form) is a candidate; its linked sibling is excluded', () => {
        const ops = twoParents().map((op) => (op.op === 'edit' && op.txId === FEE_A.id ? ({...op, parentUnlink: true} as PendingOp) : op));
        expect({chargeOf: byTxId(ops, FEE_A.id).chargeOf, parentUnlink: byTxId(ops, FEE_A.id).parentUnlink}, 'premise: the FEE is unlinked under its saved parent').toEqual({chargeOf: 't-501', parentUnlink: true});
        const parent = byTxId(ops, BUY_B.id);
        const result = bulkChargeCandidates(parent, probeOf(parent), ops, get, LINK_OPTS);
        expect(tempIds(result.candidates)).toEqual(['t-502']);
        expect(sortedIds(result.excluded), 'the TAX is still linked to BUY_A').toEqual([TAX_A.id]);
    });

    it('a saved charge kept with its parent «del» («Keep the charges») is a candidate', () => {
        const base = twoParents();
        const kept = applyDeleteChoice(base, planBulkDelete(base, ['t-501'], allRead), 'keep', get);
        const fee = byTxId(kept, FEE_A.id) as WithChoice;
        expect({parentUnlink: fee.parentUnlink, byParentChoice: fee.byParentChoice}, 'premise: kept by the parent’s choice').toEqual({parentUnlink: true, byParentChoice: true});
        const parent = byTxId(kept, BUY_B.id);
        const result = bulkChargeCandidates(parent, probeOf(parent), kept, get, LINK_OPTS);
        expect(tempIds(result.candidates)).toEqual(['t-502', 't-503']);
        expect(result.excluded).toEqual([]);
    });

    it('a saved charge marked «del» is excluded, never a candidate', () => {
        const parent = editOp(BUY_B);
        const ops = [parent, editOp(FEE_FREE, {markedDelete: true})];
        const result = bulkChargeCandidates(parent, probeOf(parent), ops, get, LINK_OPTS);
        expect(result.candidates).toEqual([]);
        expect(result.excluded).toEqual([FEE_FREE.id]);
    });

    it('a saved charge linked here to another parent (adopted, or a free one linked with «Link») is excluded', () => {
        const ops = [...twoParents(), editOp(FEE_FREE, {chargeOf: 't-501'})];
        const parent = byTxId(ops, BUY_B.id);
        const result = bulkChargeCandidates(parent, probeOf(parent), ops, get, LINK_OPTS);
        expect(result.candidates).toEqual([]);
        expect(sortedIds(result.excluded)).toEqual([FEE_A.id, TAX_A.id, FEE_FREE.id]);
    });

    it('a saved free charge linked here to a saved parent absent from the Bulk (parentLinkId) is excluded', () => {
        const parent = editOp(BUY_A);
        const ops = [parent, editOp(FEE_FREE, {parentLinkId: BUY_B.id})];
        const result = bulkChargeCandidates(parent, probeOf(parent), ops, get, LINK_OPTS);
        expect(result.candidates).toEqual([]);
        expect(result.excluded).toEqual([FEE_FREE.id]);
    });

    it('a saved charge whose saved parent is absent from the Bulk is excluded', () => {
        const parent = editOp(BUY_A);
        const ops = [parent, editOp(FEE_B)];
        const result = bulkChargeCandidates(parent, probeOf(parent), ops, get, LINK_OPTS);
        expect(result.candidates).toEqual([]);
        expect(result.excluded).toEqual([FEE_B.id]);
    });

    // Note for the implementer: `linkSelection` reads a parent id ≤ 0 as «no parent» (`parentOf`), and `bulkLinkSelection`
    // gives a create a negative mirror id, so a charge whose owner is a NEW row reads as free to the bare «Link» rule
    // (the selection bar never met it: an indented charge has no checkbox). These two cases ask for more than
    // «bulkLinkSelection ok»: a charge owned by another operation of the Bulk is linked, whatever that owner is.
    it('a new charge under another parent here is no candidate, and has no id to exclude (owner a new row)', () => {
        const parent = editOp(BUY_B);
        const ops = [createOp('n-buy', newBuyFields()), createOp('n-fee', newFeeFields(), {chargeOf: 'n-buy', followsParent: true}), parent];
        const result = bulkChargeCandidates(parent, probeOf(parent), ops, get, LINK_OPTS);
        expect(result.candidates).toEqual([]);
        expect(result.excluded).toEqual([]);
    });

    it('a new charge under another SAVED parent here is no candidate', () => {
        const parent = editOp(BUY_B);
        const ops = [editOp(BUY_A), createOp('n-fee', newFeeFields(), {chargeOf: 't-501', followsParent: true}), parent];
        const result = bulkChargeCandidates(parent, probeOf(parent), ops, get, LINK_OPTS);
        expect(result.candidates).toEqual([]);
        expect(result.excluded).toEqual([]);
    });

    it('a saved free charge linked here with «Link» to a NEW parent row is excluded (the DB still lists it as free)', () => {
        const parent = editOp(BUY_B);
        const ops = [createOp('n-buy', newBuyFields()), editOp(FEE_FREE, {chargeOf: 'n-buy'}), parent];
        const result = bulkChargeCandidates(parent, probeOf(parent), ops, get, LINK_OPTS);
        expect(result.candidates).toEqual([]);
        expect(result.excluded).toEqual([FEE_FREE.id]);
    });

    it('a charge already under this parent (linked, «scollega» in this form, or new) is neither: it is in the section', () => {
        const ops = [...twoParents(), createOp('n-fee', newFeeFields(), {chargeOf: 't-501', followsParent: true})].map((op) => (op.op === 'edit' && op.txId === TAX_A.id ? ({...op, parentUnlink: true} as PendingOp) : op));
        const parent = byTxId(ops, BUY_A.id);
        const result = bulkChargeCandidates(parent, probeOf(parent), ops, get, LINK_OPTS);
        expect(result.candidates).toEqual([]);
        expect(result.excluded).toEqual([]);
    });

    it('the probe’s asset decides, not the parent’s saved fields', () => {
        const parent = editOp(BUY_B);
        const ops = [parent, createOp('f-101', newFeeFields()), createOp('f-202', newFeeFields({asset_id: 202}))];
        expect(tempIds(bulkChargeCandidates(parent, probeOf(parent), ops, get, LINK_OPTS).candidates), 'the form left on asset 101').toEqual(['f-101']);
        expect(tempIds(bulkChargeCandidates(parent, {...probeOf(parent), asset_id: 202}, ops, get, LINK_OPTS).candidates), 'the form moved to asset 202').toEqual(['f-202']);
    });

    it('the probe’s broker decides: a charge on another broker is no candidate', () => {
        const parent = editOp(BUY_B);
        const ops = [parent, createOp('f-77', newFeeFields()), createOp('f-88', newFeeFields({broker_id: 88}))];
        expect(tempIds(bulkChargeCandidates(parent, probeOf(parent), ops, get, LINK_OPTS).candidates), 'the form on broker 77').toEqual(['f-77']);
        expect(tempIds(bulkChargeCandidates(parent, {...probeOf(parent), broker_id: 88}, ops, get, LINK_OPTS).candidates), 'the form moved to broker 88').toEqual(['f-88']);
    });

    it('parent null (its form creates it): the probe stands in, and the probe is never a candidate nor added to the operations', () => {
        const ops = [createOp('n-fee', newFeeFields()), editOp(FEE_FREE), editOp(FEE_A)];
        const result = bulkChargeCandidates(null, PROBE_BUY, ops, get, LINK_OPTS);
        expect(tempIds(result.candidates)).toEqual(['n-fee', 't-520']);
        expect(result.excluded, 'FEE_A still has its saved parent').toEqual([FEE_A.id]);
        expect(ops).toHaveLength(3);
    });

    it('a probe whose type is no parent offers nothing', () => {
        const ops = [createOp('n-fee', newFeeFields()), editOp(FEE_FREE)];
        for (const type of ['FEE', 'TAX', 'TRANSFER']) {
            expect(bulkChargeCandidates(null, {...PROBE_BUY, type}, ops, get, LINK_OPTS).candidates, `probe ${type}`).toEqual([]);
        }
    });

    it('the type of a row is read through typeOf: a row read as a FEE is a candidate, a FEE read as a parent type is not', () => {
        const parent = editOp(BUY_B);
        const ops = [parent, createOp('as-fee', {...newFeeFields(), type: 'BUY' as DraftFields['type']}), createOp('as-buy', newFeeFields())];
        const typeOf = (op: PendingOp): string => (op.tempId === 'as-fee' ? 'FEE' : op.tempId === 'as-buy' ? 'BUY' : op.fields.type);
        expect(tempIds(bulkChargeCandidates(parent, probeOf(parent), ops, get, LINK_OPTS, typeOf).candidates)).toEqual(['as-fee']);
    });

    it('a user who cannot edit the broker is offered nothing from the Bulk', () => {
        const parent = editOp(BUY_B);
        const ops = [parent, createOp('n-fee', newFeeFields()), editOp(FEE_FREE)];
        expect(bulkChargeCandidates(parent, probeOf(parent), ops, get, {...LINK_OPTS, canEdit: () => false}).candidates).toEqual([]);
    });

    it('reads its inputs as given', () => {
        const ops = [...twoParents(), createOp('n-fee', newFeeFields()), editOp(FEE_FREE, {markedDelete: true})];
        const before = snapshot(ops);
        const parent = byTxId(ops, BUY_B.id);
        const probe = {...probeOf(parent), asset_id: 101};
        const probeBefore = snapshot(probe);
        bulkChargeCandidates(parent, probe, ops, get, LINK_OPTS);
        bulkChargeCandidates(null, probe, ops, get, LINK_OPTS);
        expect(ops).toEqual(before);
        expect(probe).toEqual(probeBefore);
    });
});

describe('TL-2 applyChargeDrafts — a Bulk row picked in a parent’s form is the selection’s «Link»', () => {
    it('a saved charge kept with its parent «del», picked in ANOTHER parent’s form: the same operation as linkInBulk', () => {
        const base = twoParents();
        const kept = applyDeleteChoice(base, planBulkDelete(base, ['t-501'], allRead), 'keep', get);
        const fee = byTxId(kept, FEE_A.id) as WithChoice;
        expect({chargeOf: fee.chargeOf, parentUnlink: fee.parentUnlink, byParentChoice: fee.byParentChoice}, 'premise: kept under its parent «del»').toEqual({chargeOf: 't-501', parentUnlink: true, byParentChoice: true});
        const other = byTxId(kept, BUY_B.id);
        // The form of BUY_B: its own charges (none in the Bulk) plus the FEE picked from the Bulk's mirror (no parent).
        const picked = chargeFromPicked({...FEE_A, parent_transaction_id: null});
        expect(picked, 'premise: the picked FEE is a saved draft linked here').toMatchObject({key: `saved-${FEE_A.id}`, id: FEE_A.id, linkNew: true, state: 'linked'});
        const drafts = [...chargeDraftsFor(other, kept, get), picked as ChargeDraft];

        const viaForm = byTxId(applyChargeDrafts(other, kept, drafts, makeDeps()), FEE_A.id) as WithChoice;
        const viaLink = byTxId(tl3LinkInBulk(kept, other, [byTxId(kept, FEE_A.id)]), FEE_A.id);

        expect({chargeOf: viaForm.chargeOf, parentUnlink: viaForm.parentUnlink, byParentChoice: viaForm.byParentChoice}, '«Restore» on the old parent must not take it back').toEqual({chargeOf: 't-511', parentUnlink: undefined, byParentChoice: undefined});
        expect(viaForm).toEqual(viaLink);
    });

    it('a new free charge picked (its op-<tempId> draft): the same create, under the parent, no copy, no followsParent', () => {
        const parent = editOp(BUY_B);
        const fee = createOp('n-fee', newFeeFields());
        const ops = [parent, fee];
        const draft: ChargeDraft = {key: 'op-n-fee', id: null, type: 'FEE', cash: fee.fields.cash ? {...fee.fields.cash} : null, description: fee.fields.description ?? '', original: null, state: 'linked'};
        const deps = makeDeps();

        const out = applyChargeDrafts(parent, ops, [draft], deps);

        expect(tempIds(out), 'still one FEE: the Bulk row itself').toEqual(['t-511', 'n-fee']);
        expect(deps.newChargeOp).not.toHaveBeenCalled();
        const linked = byTempId(out, 'n-fee');
        expect({chargeOf: linked.chargeOf, followsParent: linked.followsParent}).toEqual({chargeOf: 't-511', followsParent: undefined});
        expect(linked).toEqual(byTempId(tl3LinkInBulk(ops, parent, [fee]), 'n-fee'));
    });

    it('a free «Clona» copy picked (its op-<tempId> draft) loses clonedFields, as linkInBulk does', () => {
        const parent = editOp(BUY_B);
        const fields = newFeeFields();
        const fee = {...createOp('c-fee', fields), clonedFields: structuredClone(fields)} as WithClone;
        const ops = [parent, fee];
        const draft: ChargeDraft = {key: 'op-c-fee', id: null, type: 'FEE', cash: fields.cash ? {...fields.cash} : null, description: fields.description ?? '', original: null, state: 'linked'};

        const linked = byTempId(applyChargeDrafts(parent, ops, [draft], makeDeps()), 'c-fee') as WithClone;

        expect({chargeOf: linked.chargeOf, clonedFields: linked.clonedFields}, 'linked by hand: it no longer leaves with a parent').toEqual({chargeOf: 't-511', clonedFields: undefined});
        expect(linked).toEqual(byTempId(tl3LinkInBulk(ops, parent, [fee]), 'c-fee'));
    });
});

/**
 * TL-2, case 1 — a Bulk row picked in a parent's form, then taken back out of the section before «Apply». The section
 * drops an id-null draft on the trash (`TxFormChargesSection.remove`), so the form's answer leaves it out; a `delete` or
 * an `unlink` draft for it can only reach `applyChargeDrafts` some other way, and must not hurt it either. The row was
 * never this parent's: it stays in the Bulk, free, with its values, and the picker offers it again.
 */
describe('TL-2 applyChargeDrafts — a Bulk row picked, then taken back out of the section, stays in the Bulk', () => {
    /** BUY_A with its FEE and TAX adopted (the form's own charges), plus a new free FEE typed in the Bulk. */
    function parentAndFreeFee(): {parent: PendingOp; fee: PendingOp; ops: PendingOp[]} {
        const fee = createOp('n-fee', newFeeFields());
        const ops = [...adoptCharges([editOp(BUY_A), editOp(FEE_A), editOp(TAX_A)], get), fee];
        return {parent: byTxId(ops, BUY_A.id), fee, ops};
    }

    /** The draft of a Bulk create as the picker hands it (`op-<tempId>`, no id), in `state`. */
    function pickedDraft(op: PendingOp, state: ChargeDraft['state']): ChargeDraft {
        return {key: `op-${op.tempId}`, id: null, type: op.fields.type as ChargeDraft['type'], cash: op.fields.cash ? {...op.fields.cash} : null, description: op.fields.description ?? '', original: null, state};
    }

    /** The row stayed as it was — free, its values unchanged — and the picker of the same parent offers it again. */
    function expectStillFreeAndOffered(out: readonly PendingOp[], parent: PendingOp, fee: PendingOp): void {
        const after = byTempId(out, fee.tempId);
        expect(after.chargeOf, 'free: no parent').toBeUndefined();
        expect(after, 'the same row, with its values').toEqual(fee);
        const offered = bulkChargeCandidates(byTxId(out, BUY_A.id), probeOf(parent), out, get, LINK_OPTS).candidates;
        expect(tempIds(offered), 'the picker offers it again').toContain(fee.tempId);
    }

    it('premise: the new free FEE is offered in the parent’s form', () => {
        const {parent, fee, ops} = parentAndFreeFee();
        expect(tempIds(bulkChargeCandidates(parent, probeOf(parent), ops, get, LINK_OPTS).candidates)).toContain(fee.tempId);
    });

    it('(a) trashed in the section (the form leaves its draft out): the free create stays as it was', () => {
        const {parent, fee, ops} = parentAndFreeFee();
        const before = snapshot(ops);
        const drafts = chargeDraftsFor(parent, ops, get);
        expect(
            drafts.map((d) => d.key),
            'premise: the form answers with its own charges only',
        ).not.toContain(`op-${fee.tempId}`);

        const out = applyChargeDrafts(parent, ops, drafts, makeDeps());

        expect(tempIds(out), 'no row lost, none added').toEqual(tempIds(ops));
        expectStillFreeAndOffered(out, parent, fee);
        expect(byTxId(out, FEE_A.id).chargeOf, 'the parent’s own charges untouched').toBe('t-501');
        expect(ops).toEqual(before);
    });

    it('(b) a `delete` draft for a free create not under this parent: it stays, unchanged, still free', () => {
        const {parent, fee, ops} = parentAndFreeFee();
        const before = snapshot(ops);
        const deps = makeDeps();

        const out = applyChargeDrafts(parent, ops, [...chargeDraftsFor(parent, ops, get), pickedDraft(fee, 'delete')], deps);

        expect(tempIds(out), 'still in the Bulk').toEqual(tempIds(ops));
        expectStillFreeAndOffered(out, parent, fee);
        expect(deps.newChargeOp).not.toHaveBeenCalled();
        expect(ops).toEqual(before);
    });

    it('(b) a `delete` draft for a create under ANOTHER parent: it stays under that parent', () => {
        const parent = editOp(BUY_B);
        const other = createOp('n-buy', newBuyFields());
        const fee = createOp('n-fee', newFeeFields(), {chargeOf: 'n-buy', followsParent: true});
        const ops = [other, fee, parent];

        const out = applyChargeDrafts(parent, ops, [pickedDraft(fee, 'delete')], makeDeps());

        expect(tempIds(out)).toEqual(['n-buy', 'n-fee', 't-511']);
        expect(byTempId(out, 'n-fee')).toEqual(fee);
    });

    it('(c) guard: a `delete` draft for a create under THIS parent still removes it', () => {
        const parent = editOp(BUY_B);
        const fee = createOp('n-fee', newFeeFields(), {chargeOf: 't-511', followsParent: true});
        const ops = [parent, fee];

        const out = applyChargeDrafts(parent, ops, [pickedDraft(fee, 'delete')], makeDeps());

        expect(tempIds(out), 'the parent’s own new charge leaves the Bulk').toEqual(['t-511']);
    });

    it('(d) an `unlink` draft for a picked new row (never linked): it stays, free, with its values', () => {
        const {parent, fee, ops} = parentAndFreeFee();
        const before = snapshot(ops);

        const out = applyChargeDrafts(parent, ops, [...chargeDraftsFor(parent, ops, get), pickedDraft(fee, 'unlink')], makeDeps());

        expect(tempIds(out)).toEqual(tempIds(ops));
        expectStillFreeAndOffered(out, parent, fee);
        expect(ops).toEqual(before);
    });
});

// ---------------------------------------------------------------------------
// TL-3b — an all-new group keeps broker and asset in step (project 66, lot TL-3b)
// ---------------------------------------------------------------------------

/**
 * TL-3b (developer's rule): in the Bulk a group is a parent row and the linked charges under it. When every row of the
 * group is new (op `create`), a broker or an asset changed in the form of ANY of its rows is written on all of them;
 * a group holding a saved row keeps today's behaviour (no sync: the Bulk flags the charge that differs).
 *
 *   - `newGroupOf(ops, tempId)`  the rows of the group of `tempId` (its parent first, then the charges still linked under
 *                                it) when every one is new; else `null`. Not counted: a charge «scollega»
 *                                (`parentUnlink`) and a saved charge marked «del». A pair leg is never a parent.
 *   - `syncNewGroup(ops, tempId, before, opts)`  after the row `tempId` changed in its form, the broker and the asset
 *                                that changed against `before` (its effective values before; «after» read through
 *                                `opts.effective`) are written on every row of its all-new group. Only the changed field
 *                                propagates (a divergent group is not straightened); an asset only when non-null and the
 *                                parent's type allows one, and only onto members whose type allows one. The date never.
 *                                Unchanged rows keep their reference; nothing changes outside an all-new group.
 *   - `isUntouchedClone`         leaves broker and asset out: a clone copy that only followed a sync is still untouched.
 *
 * The operations are given in the state the Bulk holds them right after the form's patch: the edited row already
 * carries its new values, `before` is passed apart. RED until `bulkCharges.ts` exports `newGroupOf` and `syncNewGroup`
 * (read through the namespace, `c2`, so only these cases fail) and `isUntouchedClone` drops broker and asset.
 */
type BrokerAsset = {broker_id: number; asset_id: number | null};
type SyncOpts = {effective: (op: PendingOp) => DraftFields; assetAllowed: (type: string) => boolean};
type NewGroupOfFn = (ops: readonly PendingOp[], tempId: string) => PendingOp[] | null;
type SyncNewGroupFn = (ops: readonly PendingOp[], tempId: string, before: BrokerAsset, opts: SyncOpts) => PendingOp[];

const newGroupOf: NewGroupOfFn = (ops, tempId) => c2<NewGroupOfFn>('newGroupOf')(ops, tempId);
const syncNewGroup: SyncNewGroupFn = (ops, tempId, before, opts) => c2<SyncNewGroupFn>('syncNewGroup')(ops, tempId, before, opts);

/** The broker and the asset of BUY_D's family (`row()`), and the ones a form moves them to. */
const OLD: BrokerAsset = {broker_id: 77, asset_id: 101};
const NEW_BROKER = 88;
const NEW_ASSET = 202;
/** The types whose rule forbids an asset (`getTypeRule(type).assetField === 'forbidden'`), as the Bulk reads them. */
const ASSET_FORBIDDEN = new Set(['DEPOSIT', 'WITHDRAWAL']);
const assetAllowed = (type: string): boolean => !ASSET_FORBIDDEN.has(type);

/** A local copy of the Bulk's `followedFields`: a create born in its parent's form shows the parent's broker, asset and
 *  date until it is opened on its own. */
function effectiveIn(ops: readonly PendingOp[]): (op: PendingOp) => DraftFields {
    return (op) => {
        if (op.op !== 'create' || !op.followsParent || op.chargeOf === undefined) return op.fields;
        const owner = ops.find((other) => other.tempId === op.chargeOf);
        if (!owner) return op.fields;
        return {...op.fields, broker_id: owner.fields.broker_id, asset_id: owner.fields.asset_id, date: owner.fields.date};
    };
}

function syncOpts(ops: readonly PendingOp[], allowed: (type: string) => boolean = assetAllowed): SyncOpts {
    return {effective: effectiveIn(ops), assetAllowed: allowed};
}

/** An all-new group: a new BUY and two new charges under it, each charge on a day of its own; plus a new free FEE outside
 *  any group, on the same broker and asset. */
function newGroup(): PendingOp[] {
    return [createOp('n-buy', fieldsOf(BUY_D)), createOp('n-fee', fieldsOf(FEE_D), {chargeOf: 'n-buy'}), createOp('n-tax', fieldsOf(TAX_D), {chargeOf: 'n-buy'}), createOp('n-free', {...fieldsOf(FEE_FREE), description: 'outside'})];
}

/** The operations as the Bulk holds them right after the form of `tempId` was applied: that row with these fields. */
function patched(ops: readonly PendingOp[], tempId: string, change: Partial<DraftFields>): PendingOp[] {
    return ops.map((op) => (op.tempId === tempId ? ({...op, fields: {...op.fields, ...change}} as PendingOp) : op));
}

const brokerAsset = (op: PendingOp): BrokerAsset => ({broker_id: op.fields.broker_id, asset_id: op.fields.asset_id ?? null});

describe('TL-3b newGroupOf — the rows of an all-new group, or null', () => {
    it('from the parent: the parent first, then its two charges', () => {
        const group = newGroupOf(newGroup(), 'n-buy');
        expect(group, 'an all-new group').not.toBeNull();
        expect(group![0].tempId, 'the parent first').toBe('n-buy');
        expect(tempIds(group!).sort()).toEqual(['n-buy', 'n-fee', 'n-tax']);
    });

    it('from a charge: the same group, its parent first', () => {
        const group = newGroupOf(newGroup(), 'n-tax');
        expect(group).not.toBeNull();
        expect(group![0].tempId).toBe('n-buy');
        expect(tempIds(group!).sort()).toEqual(['n-buy', 'n-fee', 'n-tax']);
    });

    it('a row alone (a free charge, a new parent with no charges): null', () => {
        expect(newGroupOf(newGroup(), 'n-free'), 'a free charge').toBeNull();
        expect(newGroupOf([createOp('lonely', fieldsOf(BUY_D))], 'lonely'), 'a parent without charges').toBeNull();
    });

    it('a saved charge under the new parent: null, from the parent and from a new sibling', () => {
        const ops = [...newGroup(), editOp(FEE_A, {chargeOf: 'n-buy'})];
        expect(newGroupOf(ops, 'n-buy')).toBeNull();
        expect(newGroupOf(ops, 'n-fee')).toBeNull();
    });

    it('a saved parent with new charges: null', () => {
        const ops = [editOp(BUY_D, {tempId: 's-buy'}), createOp('n-fee', fieldsOf(FEE_D), {chargeOf: 's-buy'}), createOp('n-tax', fieldsOf(TAX_D), {chargeOf: 's-buy'})];
        expect(newGroupOf(ops, 's-buy')).toBeNull();
        expect(newGroupOf(ops, 'n-tax')).toBeNull();
    });

    it('a saved charge marked «del» under the new parent does not count: still an all-new group, without it', () => {
        const ops = [...newGroup(), editOp(FEE_A, {chargeOf: 'n-buy', markedDelete: true})];
        const group = newGroupOf(ops, 'n-buy');
        expect(group, 'the «del» charge leaves with the save: the rest is all new').not.toBeNull();
        expect(tempIds(group!).sort()).toEqual(['n-buy', 'n-fee', 'n-tax']);
    });

    it('a charge «scollega» does not count: still an all-new group, without it', () => {
        const ops = [...newGroup(), editOp(FEE_A, {chargeOf: 'n-buy', parentUnlink: true})];
        const group = newGroupOf(ops, 'n-fee');
        expect(group).not.toBeNull();
        expect(tempIds(group!).sort()).toEqual(['n-buy', 'n-fee', 'n-tax']);
    });

    it('a follower (born in the parent’s form) is a member like any new charge', () => {
        const ops = [...newGroup(), createOp('n-follow', fieldsOf(FEE_D), {chargeOf: 'n-buy', followsParent: true})];
        expect(tempIds(newGroupOf(ops, 'n-follow') ?? []).sort()).toEqual(['n-buy', 'n-fee', 'n-follow', 'n-tax']);
    });

    it('a leg of a pair is never a parent: null', () => {
        const legFields: DraftFields = {...fieldsOf(BUY_D), type: 'TRANSFER' as DraftFields['type'], cash: null};
        const ops = [createOp('leg-a', legFields), createOp('leg-b', {...legFields, broker_id: NEW_BROKER}, {pairedWith: 'leg-a'}), createOp('n-fee', fieldsOf(FEE_D), {chargeOf: 'leg-a'})];
        expect(newGroupOf(ops, 'leg-a')).toBeNull();
        expect(newGroupOf(ops, 'n-fee')).toBeNull();
    });

    it('reads its input as given', () => {
        const ops = newGroup();
        const before = snapshot(ops);
        newGroupOf(ops, 'n-fee');
        expect(ops).toEqual(before);
    });
});

describe('TL-3b syncNewGroup — a changed broker or asset written on every row of an all-new group', () => {
    it('the broker changed on the parent: both charges take it; assets and dates unchanged; the row outside untouched', () => {
        const ops = patched(newGroup(), 'n-buy', {broker_id: NEW_BROKER});
        const out = syncNewGroup(ops, 'n-buy', OLD, syncOpts(ops));
        for (const id of ['n-buy', 'n-fee', 'n-tax']) expect(brokerAsset(byTempId(out, id)), id).toEqual({broker_id: NEW_BROKER, asset_id: OLD.asset_id});
        expect(byTempId(out, 'n-fee').fields.date, 'a charge keeps its own date').toBe(FEE_D.date);
        expect(byTempId(out, 'n-tax').fields.date).toBe(TAX_D.date);
        expect(byTempId(out, 'n-free'), 'outside the group: the same reference').toBe(byTempId(ops, 'n-free'));
    });

    it('the asset changed on the parent: both charges take it', () => {
        const ops = patched(newGroup(), 'n-buy', {asset_id: NEW_ASSET});
        const out = syncNewGroup(ops, 'n-buy', OLD, syncOpts(ops));
        for (const id of ['n-buy', 'n-fee', 'n-tax']) expect(brokerAsset(byTempId(out, id)), id).toEqual({broker_id: OLD.broker_id, asset_id: NEW_ASSET});
        expect(byTempId(out, 'n-free').fields.asset_id, 'outside the group').toBe(OLD.asset_id);
    });

    it('the asset changed on a charge: the parent and the sibling take it, the charge keeps it', () => {
        const ops = patched(newGroup(), 'n-fee', {asset_id: NEW_ASSET});
        const out = syncNewGroup(ops, 'n-fee', OLD, syncOpts(ops));
        for (const id of ['n-buy', 'n-fee', 'n-tax']) expect(byTempId(out, id).fields.asset_id, id).toBe(NEW_ASSET);
        expect(byTempId(out, 'n-buy').fields.date, 'the parent keeps its date').toBe(BUY_D.date);
        expect(byTempId(out, 'n-tax').fields.date, 'the sibling keeps its date').toBe(TAX_D.date);
    });

    it('the broker changed on a charge: the parent and the sibling take it, the assets stay', () => {
        const ops = patched(newGroup(), 'n-tax', {broker_id: NEW_BROKER});
        const out = syncNewGroup(ops, 'n-tax', OLD, syncOpts(ops));
        for (const id of ['n-buy', 'n-fee', 'n-tax']) expect(brokerAsset(byTempId(out, id)), id).toEqual({broker_id: NEW_BROKER, asset_id: OLD.asset_id});
    });

    it('broker and asset changed together on a charge: both written on every member', () => {
        const ops = patched(newGroup(), 'n-fee', {broker_id: NEW_BROKER, asset_id: NEW_ASSET});
        const out = syncNewGroup(ops, 'n-fee', OLD, syncOpts(ops));
        for (const id of ['n-buy', 'n-fee', 'n-tax']) expect(brokerAsset(byTempId(out, id)), id).toEqual({broker_id: NEW_BROKER, asset_id: NEW_ASSET});
    });

    it('the date never syncs: a parent’s new date stays its own', () => {
        const ops = patched(newGroup(), 'n-buy', {date: '2026-10-15', broker_id: NEW_BROKER});
        const out = syncNewGroup(ops, 'n-buy', OLD, syncOpts(ops));
        expect(byTempId(out, 'n-fee').fields.broker_id, 'premise: the group was synced').toBe(NEW_BROKER);
        expect([byTempId(out, 'n-fee').fields.date, byTempId(out, 'n-tax').fields.date]).toEqual([FEE_D.date, TAX_D.date]);
    });

    it('an asset cleared on a charge (to none) is not propagated: the parent and the sibling keep theirs, same references', () => {
        const ops = patched(newGroup(), 'n-fee', {asset_id: null});
        const out = syncNewGroup(ops, 'n-fee', OLD, syncOpts(ops));
        expect(byTempId(out, 'n-fee').fields.asset_id, 'the charge keeps what its form set').toBeNull();
        expect(byTempId(out, 'n-buy'), 'the parent untouched').toBe(byTempId(ops, 'n-buy'));
        expect(byTempId(out, 'n-tax'), 'the sibling untouched').toBe(byTempId(ops, 'n-tax'));
    });

    it('a DEPOSIT parent (no asset allowed): an asset set on a charge is not propagated, the broker is', () => {
        const deposit: DraftFields = {...fieldsOf(BUY_D), type: 'DEPOSIT' as DraftFields['type'], asset_id: null, quantity: '0', cash: {code: 'EUR', amount: '100'}};
        const charge = (id: string, r: TXReadItem): PendingOp => createOp(id, {...fieldsOf(r), asset_id: null}, {chargeOf: 'n-dep'});
        const base = [createOp('n-dep', deposit), charge('n-fee', FEE_D), charge('n-tax', TAX_D)];
        const ops = patched(base, 'n-fee', {asset_id: NEW_ASSET, broker_id: NEW_BROKER});
        const out = syncNewGroup(ops, 'n-fee', {broker_id: OLD.broker_id, asset_id: null}, syncOpts(ops));
        expect(brokerAsset(byTempId(out, 'n-dep')), 'the DEPOSIT takes the broker, never an asset').toEqual({broker_id: NEW_BROKER, asset_id: null});
        expect(brokerAsset(byTempId(out, 'n-tax')), 'the sibling takes the broker only').toEqual({broker_id: NEW_BROKER, asset_id: null});
    });

    it('the asset is written only on members whose type allows one', () => {
        const ops = patched(newGroup(), 'n-buy', {asset_id: NEW_ASSET});
        const out = syncNewGroup(
            ops,
            'n-buy',
            OLD,
            syncOpts(ops, (type) => type !== 'TAX'),
        );
        expect(byTempId(out, 'n-fee').fields.asset_id).toBe(NEW_ASSET);
        expect(byTempId(out, 'n-tax'), 'a type that forbids an asset: untouched').toBe(byTempId(ops, 'n-tax'));
    });

    it('a group holding a saved charge: no sync — every other row keeps its reference and its values', () => {
        const ops = patched([...newGroup(), editOp(FEE_A, {chargeOf: 'n-buy'})], 'n-buy', {asset_id: NEW_ASSET, broker_id: NEW_BROKER});
        const out = syncNewGroup(ops, 'n-buy', OLD, syncOpts(ops));
        expect(out).toHaveLength(ops.length);
        ops.forEach((op, at) => expect(out[at], op.tempId).toBe(op));
    });

    it('a saved charge marked «del» does not stop the sync, and is not written', () => {
        const ops = patched([...newGroup(), editOp(FEE_A, {chargeOf: 'n-buy', markedDelete: true})], 'n-buy', {asset_id: NEW_ASSET});
        const out = syncNewGroup(ops, 'n-buy', OLD, syncOpts(ops));
        expect([byTempId(out, 'n-fee').fields.asset_id, byTempId(out, 'n-tax').fields.asset_id], 'the new charges follow').toEqual([NEW_ASSET, NEW_ASSET]);
        expect(byTempId(out, 't-502'), 'the «del» charge untouched').toBe(byTempId(ops, 't-502'));
    });

    it('a charge «scollega» does not stop the sync, and keeps its values', () => {
        const ops = patched([...newGroup(), editOp(FEE_A, {chargeOf: 'n-buy', parentUnlink: true})], 'n-buy', {asset_id: NEW_ASSET});
        const out = syncNewGroup(ops, 'n-buy', OLD, syncOpts(ops));
        expect([byTempId(out, 'n-fee').fields.asset_id, byTempId(out, 'n-tax').fields.asset_id]).toEqual([NEW_ASSET, NEW_ASSET]);
        expect(byTempId(out, 't-502'), 'the unlinked charge untouched').toBe(byTempId(ops, 't-502'));
    });

    it('a follower member: its stored fields get the new values too', () => {
        const base = [...newGroup(), createOp('n-follow', {...fieldsOf(FEE_D), description: 'follow'}, {chargeOf: 'n-buy', followsParent: true})];
        const ops = patched(base, 'n-tax', {asset_id: NEW_ASSET});
        const out = syncNewGroup(ops, 'n-tax', OLD, syncOpts(ops));
        expect(byTempId(out, 'n-buy').fields.asset_id, 'the parent').toBe(NEW_ASSET);
        expect(byTempId(out, 'n-follow').fields.asset_id, 'the follower').toBe(NEW_ASSET);
    });

    it('«after» is read through `effective`: a follower whose stored fields are stale but shows `before` propagates nothing', () => {
        const stale: DraftFields = {...fieldsOf(FEE_D), broker_id: 55, asset_id: 999};
        const ops = [...newGroup(), createOp('n-follow', stale, {chargeOf: 'n-buy', followsParent: true})];
        const out = syncNewGroup(ops, 'n-follow', OLD, syncOpts(ops));
        for (const id of ['n-buy', 'n-fee', 'n-tax']) expect(byTempId(out, id), `${id}: nothing changed`).toBe(byTempId(ops, id));
    });

    it('a divergent group is not straightened: only the changed field propagates', () => {
        const ops = patched(patched(newGroup(), 'n-tax', {asset_id: 303}), 'n-buy', {broker_id: NEW_BROKER});
        const out = syncNewGroup(ops, 'n-buy', OLD, syncOpts(ops));
        expect(brokerAsset(byTempId(out, 'n-tax')), 'the broker follows; the asset it differed on stays').toEqual({broker_id: NEW_BROKER, asset_id: 303});
        expect(brokerAsset(byTempId(out, 'n-fee'))).toEqual({broker_id: NEW_BROKER, asset_id: OLD.asset_id});
    });

    it('nothing changed (after equals before): every row keeps its reference', () => {
        const ops = newGroup();
        const out = syncNewGroup(ops, 'n-fee', OLD, syncOpts(ops));
        ops.forEach((op, at) => expect(out[at], op.tempId).toBe(op));
    });

    it('a row alone: nothing else changes', () => {
        const ops = patched(newGroup(), 'n-free', {asset_id: NEW_ASSET, broker_id: NEW_BROKER});
        const out = syncNewGroup(ops, 'n-free', OLD, syncOpts(ops));
        ops.forEach((op, at) => expect(out[at], op.tempId).toBe(op));
    });

    it('a leg of a pair: its charge is not written', () => {
        const legFields: DraftFields = {...fieldsOf(BUY_D), type: 'TRANSFER' as DraftFields['type'], cash: null};
        const base = [createOp('leg-a', legFields), createOp('leg-b', {...legFields, broker_id: 99}, {pairedWith: 'leg-a'}), createOp('n-fee', fieldsOf(FEE_D), {chargeOf: 'leg-a'})];
        const ops = patched(base, 'leg-a', {asset_id: NEW_ASSET});
        const out = syncNewGroup(ops, 'leg-a', OLD, syncOpts(ops));
        expect(byTempId(out, 'n-fee')).toBe(byTempId(ops, 'n-fee'));
        expect(byTempId(out, 'leg-b')).toBe(byTempId(ops, 'leg-b'));
    });

    it('reads its input as given', () => {
        const ops = patched(newGroup(), 'n-fee', {asset_id: NEW_ASSET});
        const before = snapshot(ops);
        syncNewGroup(ops, 'n-fee', OLD, syncOpts(ops));
        expect(ops).toEqual(before);
    });

    // An imported all-new group: the rows arrived without an asset, the charges with an import todo on it. The asset
    // written by the sync answers that todo, as an asset typed in the row's own Form does (`patchRowFromForm` →
    // `remainingTodos`): gone, and the `todos` key deleted once empty. A todo on a field still empty stays.
    const assetTodo = (): ImportTodo => ({field: 'asset_id', severity: 'blocker', reasonCode: 'x', message: 'x'});
    const quantityTodo = (): ImportTodo => ({field: 'quantity', severity: 'blocker', reasonCode: 'x', message: 'x'});

    /** An imported group: a BUY and a FEE and a TAX with no asset; the charges hold an `asset_id` todo. */
    function importedGroup(feeExtra: ImportTodo[] = [], feeQuantity = '0'): PendingOp[] {
        const bare = (r: TXReadItem): DraftFields => ({...fieldsOf(r), asset_id: null});
        return [createOp('i-buy', bare(BUY_D)), {...createOp('i-fee', {...bare(FEE_D), quantity: feeQuantity}, {chargeOf: 'i-buy'}), todos: [assetTodo(), ...feeExtra]}, {...createOp('i-tax', bare(TAX_D), {chargeOf: 'i-buy'}), todos: [assetTodo()]}];
    }

    it('an imported group: the asset set on the parent reaches the charges and answers their asset todo (the key gone once empty)', () => {
        const ops = patched(importedGroup(), 'i-buy', {asset_id: NEW_ASSET});
        const out = syncNewGroup(ops, 'i-buy', {broker_id: OLD.broker_id, asset_id: null}, syncOpts(ops));
        for (const id of ['i-fee', 'i-tax']) {
            const charge = byTempId(out, id);
            expect(charge.fields.asset_id, `premise: ${id} took the asset`).toBe(NEW_ASSET);
            expect('todos' in charge, `${id}: its asset todo is answered, the key deleted`).toBe(false);
        }
    });

    it('guard: a todo on another field still empty stays; a member the sync did not change keeps its todos and its reference', () => {
        const ops = patched(importedGroup([quantityTodo()], ''), 'i-buy', {asset_id: NEW_ASSET});
        const out = syncNewGroup(
            ops,
            'i-buy',
            {broker_id: OLD.broker_id, asset_id: null},
            syncOpts(ops, (type) => type !== 'TAX'),
        );
        const fee = byTempId(out, 'i-fee');
        expect(fee.fields.asset_id, 'premise: the FEE took the asset').toBe(NEW_ASSET);
        expect(
            fee.todos?.map((todo) => todo.field),
            'only the quantity todo is left',
        ).toEqual(['quantity']);
        expect(byTempId(out, 'i-tax'), 'the TAX (no asset allowed here) is not written: same reference, its todo kept').toBe(byTempId(ops, 'i-tax'));
    });

    it('guard: the sync answers only the todos of the fields it wrote — a todo on another field stays, even one whose field holds a value', () => {
        const ops = patched(importedGroup([quantityTodo()], '0'), 'i-buy', {asset_id: NEW_ASSET});
        expect(byTempId(ops, 'i-fee').fields.quantity, 'premise: the FEE’s quantity is filled').toBe('0');
        const out = syncNewGroup(ops, 'i-buy', {broker_id: OLD.broker_id, asset_id: null}, syncOpts(ops));
        const fee = byTempId(out, 'i-fee');
        expect(fee.fields.asset_id, 'premise: the FEE took the asset').toBe(NEW_ASSET);
        expect(
            fee.todos?.map((todo) => todo.field),
            'the asset todo answered, the quantity todo untouched by the sync',
        ).toEqual(['quantity']);
    });
});

/**
 * 66 TL-16 point 2 — a NEW parent whose new type forbids the asset (BUY → DEPOSIT, applied in its Form) drops it with
 * the new charges of its all-new group: they lose the asset too (null), the ones that do not follow it included. Only when
 * the edited row is the group's parent, its new type forbids the asset, and it had one before (`before.asset_id`). A
 * manual clear on a type that takes an asset is still not propagated (TL-3b). RED FIRST: `syncNewGroup` propagates an
 * asset only when it is not empty.
 */
describe('66 TL-16 point 2: syncNewGroup — a parent whose new type forbids the asset drops it with its new charges', () => {
    /** The parent `n-buy` as its form applied it: turned into a DEPOSIT, no asset, no quantity. */
    const toDeposit: Partial<DraftFields> = {type: 'DEPOSIT' as DraftFields['type'], asset_id: null, quantity: '0', cash: {code: 'EUR', amount: '100'}};

    it('BUY → DEPOSIT: both charges (holding their own asset) take null; the broker untouched; the row outside untouched', () => {
        const ops = patched(newGroup(), 'n-buy', toDeposit);
        const out = syncNewGroup(ops, 'n-buy', OLD, syncOpts(ops));
        expect(
            ['n-fee', 'n-tax'].map((id) => byTempId(out, id).fields.asset_id ?? null),
            `66 TL-16: the charges keep asset ${OLD.asset_id} today — a null asset is never propagated`,
        ).toEqual([null, null]);
        for (const id of ['n-fee', 'n-tax']) expect(byTempId(out, id).fields.broker_id, `${id}: its broker`).toBe(OLD.broker_id);
        expect(byTempId(out, 'n-fee').fields.date, 'a charge keeps its own date').toBe(FEE_D.date);
        expect(byTempId(out, 'n-free'), 'outside the group: the same reference').toBe(byTempId(ops, 'n-free'));
    });

    it('BUY → DEPOSIT with a new broker in the same Apply: the charges take the broker AND lose the asset', () => {
        const ops = patched(newGroup(), 'n-buy', {...toDeposit, broker_id: NEW_BROKER});
        const out = syncNewGroup(ops, 'n-buy', OLD, syncOpts(ops));
        for (const id of ['n-fee', 'n-tax']) expect(brokerAsset(byTempId(out, id)), id).toEqual({broker_id: NEW_BROKER, asset_id: null});
    });

    it('guard: an asset cleared on a parent whose type takes one (INTEREST, asset optional) is not propagated — same references', () => {
        const ops = patched(newGroup(), 'n-buy', {type: 'INTEREST' as DraftFields['type'], asset_id: null});
        const out = syncNewGroup(ops, 'n-buy', OLD, syncOpts(ops));
        expect(byTempId(out, 'n-fee'), 'the FEE untouched').toBe(byTempId(ops, 'n-fee'));
        expect(byTempId(out, 'n-tax'), 'the TAX untouched').toBe(byTempId(ops, 'n-tax'));
    });

    it('guard: a parent that had no asset before (an imported group) turned into a DEPOSIT writes nothing on its charges', () => {
        const bare = newGroup().map((op) => ({...op, fields: {...op.fields, asset_id: null}}) as PendingOp);
        const ops = patched(bare, 'n-buy', toDeposit);
        const out = syncNewGroup(ops, 'n-buy', {broker_id: OLD.broker_id, asset_id: null}, syncOpts(ops));
        ops.forEach((op, at) => expect(out[at], op.tempId).toBe(op));
    });

    it('guard: a CHARGE turned asset-less is not a parent: nothing propagates (the TL-3b rule on a charge cleared)', () => {
        const ops = patched(newGroup(), 'n-fee', {asset_id: null});
        const out = syncNewGroup(ops, 'n-fee', OLD, syncOpts(ops));
        expect(byTempId(out, 'n-buy')).toBe(byTempId(ops, 'n-buy'));
        expect(byTempId(out, 'n-tax')).toBe(byTempId(ops, 'n-tax'));
    });
});

describe('TL-3b isUntouchedClone — broker and asset are left out; sameDraftFields unchanged', () => {
    it('a brought copy whose broker or asset only changed is still untouched', () => {
        const op = broughtCopy('c-fee', FEE_D, 'c-buy');
        expect(isUntouchedClone({...op, fields: {...op.fields, broker_id: NEW_BROKER}} as WithClone), 'broker').toBe(true);
        expect(isUntouchedClone({...op, fields: {...op.fields, asset_id: NEW_ASSET}} as WithClone), 'asset').toBe(true);
    });

    it('another field changed with them: touched', () => {
        const op = broughtCopy('c-fee', FEE_D, 'c-buy');
        expect(isUntouchedClone({...op, fields: {...op.fields, asset_id: NEW_ASSET, cash: {code: 'EUR', amount: '7'}}} as WithClone)).toBe(false);
        expect(isUntouchedClone({...op, fields: {...op.fields, broker_id: NEW_BROKER, date: '2026-10-09'}} as WithClone)).toBe(false);
    });

    it('the charge copies of a parent copy synced by its form stay untouched', () => {
        const base: PendingOp[] = [copyOf('c-buy', BUY_D), broughtCopy('c-fee', FEE_D, 'c-buy'), broughtCopy('c-tax', TAX_D, 'c-buy')];
        const ops = patched(base, 'c-buy', {asset_id: NEW_ASSET, broker_id: NEW_BROKER});
        const out = syncNewGroup(ops, 'c-buy', OLD, syncOpts(ops));
        for (const id of ['c-fee', 'c-tax']) {
            expect(byTempId(out, id).fields.asset_id, `premise: ${id} followed the sync`).toBe(NEW_ASSET);
            expect(isUntouchedClone(byTempId(out, id)), `${id}: still untouched`).toBe(true);
        }
    });

    it('guard: sameDraftFields still tells broker and asset apart', () => {
        const a = fieldsOf(FEE_D);
        expect(sameDraftFields(a, {...a, broker_id: NEW_BROKER}), 'broker').toBe(false);
        expect(sameDraftFields(a, {...a, asset_id: NEW_ASSET}), 'asset').toBe(false);
        expect(sameDraftFields(a, {...a, asset_id: null}), 'asset cleared').toBe(false);
    });
});

// ---------------------------------------------------------------------------
// TL-4 — a checkbox on the charges under their parent, and «Scollega» on the selection bar (P-2 = C, P-19)
// ---------------------------------------------------------------------------

/**
 * TL-4 (lane 66, the developer's P-2 = C): every charge sitting under its parent has its own checkbox, and the Bulk's
 * selection bar gets «Scollega». Its pure half (signatures fixed by the lane):
 *
 *   unlinkableCharges(rows, ops): PendingOp[]
 *       the ticked rows «Scollega» takes — charges still linked under their parent (`isUnderParent`, no `parentUnlink`),
 *       one marked «del» too; in the order of `rows`. A parent ticked is not a charge; a charge already «scollega»,
 *       a free charge, a charge under a leg of a pair are not taken.
 *   unlinkSelectedCharges(ops, tempIds, get): PendingOp[]
 *       «Scollega» on the selection: each of `tempIds` that is such a charge is unlinked as the form does
 *       (`unlinkCharge`: a saved parent → `parentUnlink`; a link made only in this Bulk → dropped; a `followsParent`
 *       create → a row of its own with the parent's broker, asset and date); a «del» one is no longer «del» (the step
 *       Del → Scollega of the 16/11 diagram). Every other operation comes out as the same reference.
 *
 * And two existing functions, signatures unchanged:
 *   planBulkDelete (P-19, the developer: «sì, ovviamente deve restare del»): a ticked parent going «del» together with
 *       a ticked charge of it already «del» leaves that charge «del» (today the toggle restores it). A «del» charge
 *       ticked alone still toggles back.
 *   bulkLinkSelection: a charge under a NEW parent (a create) is linked to it — new parent + its charge → hidden (as for
 *       a saved parent); another parent + that charge → off, `linked`.
 *
 * RED until `bulkCharges.ts` exports the two functions (read through the namespace, `c2`, so only their cases fail) and
 * the two rules above hold. The cases marked «guard» pin today's behaviour and must stay green.
 */
type UnlinkableChargesFn = (rows: readonly PendingOp[], ops: readonly PendingOp[]) => PendingOp[];
type UnlinkSelectedChargesFn = (ops: readonly PendingOp[], tempIds: readonly string[], g: (id: number) => TXReadItem | undefined) => PendingOp[];
const unlinkableCharges: UnlinkableChargesFn = (rows, ops) => c2<UnlinkableChargesFn>('unlinkableCharges')(rows, ops);
const unlinkSelectedCharges: UnlinkSelectedChargesFn = (ops, ids, g) => c2<UnlinkSelectedChargesFn>('unlinkSelectedCharges')(ops, ids, g);

/** `markedDelete` of an operation, which only an edit carries (`undefined` for a create). */
const deletedOf = (op: PendingOp): boolean | undefined => (op.op === 'edit' ? op.markedDelete : undefined);

/** A new FEE whose own broker, asset and date differ from BUY_A's, so that taking the parent's shows. */
const TL4_NEW_FEE_FIELDS: DraftFields = {...newBuyFields(), broker_id: 99, asset_id: 202, date: '2026-11-11', type: 'FEE' as DraftFields['type'], quantity: '0', cash: {code: 'EUR', amount: '1.000000'}, description: 'TL-4 new fee'};

describe('TL-4 unlinkableCharges — the ticked rows «Scollega» takes', () => {
    it('the charges still linked under their parent, saved and new, in the order of the selection', () => {
        const buy = editOp(BUY_A);
        const fee = editOp(FEE_A, {chargeOf: 't-501'});
        const tax = editOp(TAX_A, {chargeOf: 't-501'});
        const fresh = createOp('n-fee', {...TL4_NEW_FEE_FIELDS}, {chargeOf: 't-501', followsParent: true});
        const ops = [buy, fee, tax, fresh];
        expect(tempIds(unlinkableCharges([fresh, tax, fee], ops))).toEqual(['n-fee', 't-503', 't-502']);
    });

    it('a ticked parent is not taken, and does not bring its charges along', () => {
        const buy = editOp(BUY_A);
        const fee = editOp(FEE_A, {chargeOf: 't-501'});
        const tax = editOp(TAX_A, {chargeOf: 't-501'});
        const ops = [buy, fee, tax];
        expect(unlinkableCharges([buy], ops), 'the parent alone: nothing').toEqual([]);
        expect(tempIds(unlinkableCharges([buy, tax], ops)), 'the parent and the TAX: the TAX alone').toEqual(['t-503']);
    });

    it('a charge linked only in this Bulk (no saved parent) under its parent is taken', () => {
        const buy = editOp(BUY_A);
        const free = editOp(FEE_FREE, {chargeOf: 't-501'});
        expect(tempIds(unlinkableCharges([free], [buy, free]))).toEqual(['t-520']);
    });

    it('a charge marked «del» under a parent that stays is taken', () => {
        const buy = editOp(BUY_A);
        const fee = editOp(FEE_A, {chargeOf: 't-501', markedDelete: true});
        expect(tempIds(unlinkableCharges([fee], [buy, fee]))).toEqual(['t-502']);
    });

    it('a charge marked «del» under a parent «del» is taken (Del → Scollega)', () => {
        const buy = editOp(BUY_A, {markedDelete: true});
        const fee = {...editOp(FEE_A, {chargeOf: 't-501', markedDelete: true}), byParentChoice: true} as PendingOp;
        expect(tempIds(unlinkableCharges([fee], [buy, fee]))).toEqual(['t-502']);
    });

    it('a charge already «scollega» under a parent «del» is not taken: it is no longer linked', () => {
        const buy = editOp(BUY_A, {markedDelete: true});
        const fee = editOp(FEE_A, {chargeOf: 't-501', parentUnlink: true});
        expect(isUnderParent(fee, [buy, fee]), 'premise: it sits under the parent «del»').toBe(true);
        expect(unlinkableCharges([fee], [buy, fee])).toEqual([]);
    });

    it('a charge «scollega» at top level, a free charge, a row of another type: none is taken', () => {
        const buy = editOp(BUY_A);
        const unlinked = editOp(TAX_A, {chargeOf: 't-501', parentUnlink: true});
        const free = editOp(FEE_FREE);
        const other = editOp(BUY_B);
        const ops = [buy, unlinked, free, other];
        expect(unlinkableCharges([unlinked, free, other], ops)).toEqual([]);
    });

    it('a charge whose owner is a leg of a pair is not under it (rule 8): not taken', () => {
        const dep = createOp('n-dep', {...newBuyFields(), type: 'DEPOSIT' as DraftFields['type'], quantity: '0', description: 'TL-4 dep'});
        const wd = createOp('n-wd', {...newBuyFields(), type: 'WITHDRAWAL' as DraftFields['type'], quantity: '0', description: 'TL-4 wd'}, {pairedWith: 'n-dep'});
        const fee = editOp(FEE_FREE, {chargeOf: 'n-dep'});
        const ops = [dep, wd, fee];
        expect(isUnderParent(fee, ops), 'premise: not under a leg').toBe(false);
        expect(unlinkableCharges([fee], ops)).toEqual([]);
    });

    it('nothing ticked: nothing', () => {
        const buy = editOp(BUY_A);
        const fee = editOp(FEE_A, {chargeOf: 't-501'});
        expect(unlinkableCharges([], [buy, fee])).toEqual([]);
    });
});

describe('TL-4 unlinkSelectedCharges — «Scollega» on the selection, as «Scollega» in the form', () => {
    it('a charge with a saved parent: «scollega» (parentUnlink), the parent kept as owner; a row of its own; the payload sends 0', () => {
        const ops = [editOp(BUY_A), editOp(FEE_A, {chargeOf: 't-501'}), editOp(TAX_A, {chargeOf: 't-501'})];
        const out = unlinkSelectedCharges(ops, ['t-503'], get);
        const tax = byTempId(out, 't-503');
        expect({chargeOf: tax.chargeOf, parentUnlink: tax.parentUnlink, markedDelete: deletedOf(tax)}).toEqual({chargeOf: 't-501', parentUnlink: true, markedDelete: false});
        expect(isUnderParent(tax, out), 'under a parent that stays: a top-level row').toBe(false);
        expect(chargeParentFields(tax, out, get)).toEqual({parent_transaction_id: 0});
        expect(
            linkedChargesOf(byTempId(out, 't-501'), out).map((op) => op.tempId),
            'the BUY keeps the FEE alone',
        ).toEqual(['t-502']);
    });

    it('a charge linked only in this Bulk: the link dropped, the row back as it was, nothing sent about a parent', () => {
        const ops = [editOp(BUY_A), editOp(FEE_FREE, {chargeOf: 't-501'})];
        const out = unlinkSelectedCharges(ops, ['t-520'], get);
        const free = byTempId(out, 't-520');
        expect({chargeOf: free.chargeOf, parentUnlink: free.parentUnlink, parentLinkId: free.parentLinkId}).toEqual({chargeOf: undefined, parentUnlink: undefined, parentLinkId: undefined});
        expect(chargeParentFields(free, out, get)).toBeNull();
        expect(free.fields).toEqual(fieldsOf(FEE_FREE));
    });

    it('a new charge born in its parent’s form (followsParent): a new row of its own with the parent’s broker, asset and date', () => {
        const buy = editOp(BUY_A);
        const fresh = createOp('n-fee', {...TL4_NEW_FEE_FIELDS}, {chargeOf: 't-501', followsParent: true});
        const out = unlinkSelectedCharges([buy, fresh], ['n-fee'], get);
        const fee = byTempId(out, 'n-fee');
        expect({op: fee.op, chargeOf: fee.chargeOf, followsParent: fee.followsParent, parentUnlink: fee.parentUnlink}).toEqual({op: 'create', chargeOf: undefined, followsParent: undefined, parentUnlink: undefined});
        expect(fee.fields).toEqual({...TL4_NEW_FEE_FIELDS, broker_id: BUY_A.broker_id, asset_id: BUY_A.asset_id, date: BUY_A.date});
        expect(chargeParentFields(fee, out, get)).toBeNull();
    });

    it('a ticked charge «del» under a parent that stays: «scollega», no longer «del» (Del → Scollega)', () => {
        const ops = [editOp(BUY_A), editOp(FEE_A, {chargeOf: 't-501', markedDelete: true})];
        const out = unlinkSelectedCharges(ops, ['t-502'], get);
        const fee = byTempId(out, 't-502');
        expect({markedDelete: deletedOf(fee), parentUnlink: fee.parentUnlink, chargeOf: fee.chargeOf}).toEqual({markedDelete: false, parentUnlink: true, chargeOf: 't-501'});
        expect(chargeParentFields(fee, out, get), 'an update unlinking it, no longer a delete').toEqual({parent_transaction_id: 0});
    });

    it('a ticked charge «del» under a parent «del»: «scollega», no longer «del», still drawn under the parent', () => {
        const ops = [editOp(BUY_A, {markedDelete: true}), {...editOp(FEE_A, {chargeOf: 't-501', markedDelete: true}), byParentChoice: true} as PendingOp];
        const out = unlinkSelectedCharges(ops, ['t-502'], get);
        const fee = byTempId(out, 't-502');
        expect({markedDelete: deletedOf(fee), parentUnlink: fee.parentUnlink, chargeOf: fee.chargeOf}).toEqual({markedDelete: false, parentUnlink: true, chargeOf: 't-501'});
        expect(isUnderParent(fee, out), 'a «scollega» charge keeps its place under a parent «del»').toBe(true);
        expect(byTempId(out, 't-501'), 'the parent untouched').toBe(ops[0]);
    });

    // Derived (lane, not the spec's words): «a charge unlinked by hand stays» (`applyDeleteChoice`). A charge the user
    // took out with «Scollega» from under a parent «del» must not be linked back when the parent is restored.
    it('derived: a charge taken out with «Scollega» from under a parent «del» stays «scollega» when the parent is restored', () => {
        const ops = [editOp(BUY_A, {markedDelete: true}), {...editOp(FEE_A, {chargeOf: 't-501', markedDelete: true}), byParentChoice: true} as PendingOp, {...editOp(TAX_A, {chargeOf: 't-501', markedDelete: true}), byParentChoice: true} as PendingOp];
        const unlinked = unlinkSelectedCharges(ops, ['t-502'], get);
        const restored = applyDeleteChoice(unlinked, planBulkDelete(unlinked, ['t-501'], allRead), 'keep', get);
        const fee = byTempId(restored, 't-502');
        expect({markedDelete: deletedOf(fee), parentUnlink: fee.parentUnlink}, 'the FEE the user unlinked stays unlinked').toEqual({markedDelete: false, parentUnlink: true});
        const tax = byTempId(restored, 't-503');
        expect({markedDelete: deletedOf(tax), parentUnlink: tax.parentUnlink}, 'guard: the TAX the parent’s choice set comes back linked').toEqual({markedDelete: false, parentUnlink: undefined});
    });

    it('a ticked parent does not drag its charges: only the ticked charge is unlinked; parent and the other charge are the same references', () => {
        const ops = [editOp(BUY_A), editOp(FEE_A, {chargeOf: 't-501'}), editOp(TAX_A, {chargeOf: 't-501'})];
        const out = unlinkSelectedCharges(ops, ['t-501', 't-503'], get);
        expect(byTempId(out, 't-501'), 'the parent: same reference').toBe(ops[0]);
        expect(byTempId(out, 't-502'), 'the FEE, not ticked: same reference').toBe(ops[1]);
        expect(byTempId(out, 't-503').parentUnlink, 'the TAX unlinked').toBe(true);
    });

    it('the parent alone ticked: nothing changes, every operation the same reference', () => {
        const ops = [editOp(BUY_A), editOp(FEE_A, {chargeOf: 't-501'}), editOp(TAX_A, {chargeOf: 't-501'})];
        const out = unlinkSelectedCharges(ops, ['t-501'], get);
        expect(out).toHaveLength(ops.length);
        ops.forEach((op, i) => expect(out[i], op.tempId).toBe(op));
    });

    it('rows that are not linked charges are left as they are (same reference): a free FEE, a charge already «scollega», another parent', () => {
        const ops = [editOp(BUY_A), editOp(TAX_A, {chargeOf: 't-501', parentUnlink: true}), editOp(FEE_FREE), editOp(BUY_B), editOp(FEE_B, {chargeOf: 't-511'})];
        const out = unlinkSelectedCharges(ops, ['t-503', 't-520', 't-511', 't-512'], get);
        for (const i of [0, 1, 2, 3]) expect(out[i], ops[i].tempId).toBe(ops[i]);
        expect(byTempId(out, 't-512').parentUnlink, 'the one linked charge ticked is unlinked').toBe(true);
    });

    it('several charges of two parents at once, in one call', () => {
        const ops = [editOp(BUY_A), editOp(FEE_A, {chargeOf: 't-501'}), editOp(TAX_A, {chargeOf: 't-501'}), editOp(BUY_B), editOp(FEE_B, {chargeOf: 't-511'})];
        const out = unlinkSelectedCharges(ops, ['t-502', 't-512'], get);
        expect(['t-502', 't-503', 't-512'].map((id) => byTempId(out, id).parentUnlink ?? false)).toEqual([true, false, true]);
    });

    it('reads its inputs as given: the operations are not mutated', () => {
        const ops = [editOp(BUY_A), editOp(FEE_A, {chargeOf: 't-501', markedDelete: true}), createOp('n-fee', {...TL4_NEW_FEE_FIELDS}, {chargeOf: 't-501', followsParent: true})];
        const before = snapshot(ops);
        unlinkSelectedCharges(ops, ['t-502', 'n-fee'], get);
        expect(ops).toEqual(before);
    });
});

describe('TL-4 planBulkDelete — P-19: a parent going «del» with a ticked charge of it already «del» leaves that charge «del»', () => {
    it('parent + its two charges ticked, the FEE already «del»: no panel; the parent «del», the TAX «del», the FEE still «del»', () => {
        const ops = [editOp(BUY_A), editOp(FEE_A, {chargeOf: 't-501', markedDelete: true}), editOp(TAX_A, {chargeOf: 't-501'})];
        const plan = planBulkDelete(ops, ['t-501', 't-502', 't-503'], allRead);
        expect(plan.needsChoice, 'every charge of the parent is ticked: no panel').toEqual([]);
        expect(plan.toggles, 'the FEE is not restored').not.toContainEqual({tempId: 't-502', deleted: false});
        const out = applyDeleteChoice(ops, plan, 'keep', get);
        expect(['t-501', 't-502', 't-503'].map((id) => deletedOf(byTempId(out, id)))).toEqual([true, true, true]);
    });

    it('parent + its FEE already «del» ticked, its only charge: no panel; both «del»', () => {
        const buy = editOp(BUY_B);
        const fee = editOp(FEE_B, {chargeOf: 't-511', markedDelete: true});
        const ops = [buy, fee];
        const plan = planBulkDelete(ops, ['t-511', 't-512'], allRead);
        expect(plan.needsChoice).toEqual([]);
        const out = applyDeleteChoice(ops, plan, 'keep', get);
        expect({buy: deletedOf(byTempId(out, 't-511')), fee: deletedOf(byTempId(out, 't-512')), feeUnlink: byTempId(out, 't-512').parentUnlink}).toEqual({buy: true, fee: true, feeUnlink: undefined});
    });

    it.each(['keep', 'all'] as const)('parent + its FEE already «del» ticked, the TAX not: the panel asks for the TAX alone; after «%s» the FEE is still «del»', (choice) => {
        const ops = [editOp(BUY_A), editOp(FEE_A, {chargeOf: 't-501', markedDelete: true}), editOp(TAX_A, {chargeOf: 't-501'})];
        const plan = planBulkDelete(ops, ['t-501', 't-502'], allRead);
        expect(plan.needsChoice, 'the TAX, linked and not ticked, asks').toEqual(['t-501']);
        expect(plan.counts.keep, 'the panel counts the TAX alone').toBe(1);
        expect(plan.toggles, 'the FEE is not restored').not.toContainEqual({tempId: 't-502', deleted: false});
        const out = applyDeleteChoice(ops, plan, choice, get);
        const fee = byTempId(out, 't-502');
        expect({markedDelete: deletedOf(fee), parentUnlink: fee.parentUnlink}, 'the FEE stays «del»').toEqual({markedDelete: true, parentUnlink: undefined});
        expect(deletedOf(byTempId(out, 't-501'))).toBe(true);
    });

    // Lane (not the developer's words, which name a parent going «del»): a NEW parent leaves instead of going «del».
    it('a NEW parent ticked with its saved charge already «del»: the parent leaves, the charge stays «del», owned by nobody', () => {
        const ops = [createOp('n-buy', newBuyFields()), editOp(FEE_FREE, {chargeOf: 'n-buy', markedDelete: true})];
        const plan = planBulkDelete(ops, ['n-buy', 't-520'], allRead);
        expect({removals: plan.removals, toggles: plan.toggles, needsChoice: plan.needsChoice}).toEqual({removals: ['n-buy'], toggles: [], needsChoice: []});
        const out = applyDeleteChoice(ops, plan, 'keep', get);
        expect(out.map((op) => op.tempId)).toEqual(['t-520']);
        expect({markedDelete: deletedOf(out[0]), chargeOf: out[0].chargeOf}).toEqual({markedDelete: true, chargeOf: undefined});
    });

    it('guard: a «del» charge ticked ALONE still toggles back (restored, linked under a parent that stays)', () => {
        const ops = [editOp(BUY_A), editOp(FEE_A, {chargeOf: 't-501', markedDelete: true}), editOp(TAX_A, {chargeOf: 't-501'})];
        const plan = planBulkDelete(ops, ['t-502'], allRead);
        expect(plan.toggles).toEqual([{tempId: 't-502', deleted: false}]);
        const fee = byTempId(applyDeleteChoice(ops, plan, 'keep', get), 't-502');
        expect({markedDelete: deletedOf(fee), parentUnlink: fee.parentUnlink}).toEqual({markedDelete: false, parentUnlink: undefined});
    });

    it('guard: a parent already «del» and its charge «del», ticked together, both come back (the parent is restored, not going «del»)', () => {
        const ops = [editOp(BUY_A, {markedDelete: true}), {...editOp(FEE_A, {chargeOf: 't-501', markedDelete: true}), byParentChoice: true} as PendingOp, {...editOp(TAX_A, {chargeOf: 't-501', markedDelete: true}), byParentChoice: true} as PendingOp];
        const plan = planBulkDelete(ops, ['t-501', 't-502'], allRead);
        const out = applyDeleteChoice(ops, plan, 'keep', get);
        expect(['t-501', 't-502', 't-503'].map((id) => deletedOf(byTempId(out, id)))).toEqual([false, false, false]);
    });
});

describe('TL-4 bulkLinkSelection — a charge under a NEW parent is linked to it', () => {
    /** A new BUY and its new FEE born in its form, plus a saved BUY_B: the operations of every case. */
    function newGroup(): {p: PendingOp; c: PendingOp; q: PendingOp; ops: PendingOp[]} {
        const p = createOp('n-buy', newBuyFields());
        const c = createOp('n-fee', newFeeFields({date: '2026-10-20'}), {chargeOf: 'n-buy', followsParent: true});
        const q = editOp(BUY_B);
        return {p, c, q, ops: [p, c, q]};
    }

    it('new parent P + its charge C ticked: no «Link» (already linked to it), as for a saved parent', () => {
        const {p, c, ops} = newGroup();
        expect(bulkLinkSelection([p, c], ops, get, LINK_OPTS)).toEqual({kind: 'hidden'});
    });

    it('new parent P + a saved free FEE linked to P in this Bulk, ticked: no «Link»', () => {
        const p = createOp('n-buy', newBuyFields());
        const fee = editOp(FEE_FREE, {chargeOf: 'n-buy'});
        expect(bulkLinkSelection([p, fee], [p, fee], get, LINK_OPTS)).toEqual({kind: 'hidden'});
    });

    it('a saved parent Q + C (under the new P): off, linked — «unlink it first»', () => {
        const {c, q, ops} = newGroup();
        const result = bulkLinkSelection([q, c], ops, get, LINK_OPTS);
        expectOff(result, 'linked');
        if (result.kind === 'disabled') expect((result.params as {op: PendingOp}).op.tempId, 'the row named is C').toBe('n-fee');
    });

    it('another new parent R + C (under the new P): off, linked', () => {
        const {c, ops} = newGroup();
        const r = createOp('n-buy-2', {...newBuyFields(), description: 'another new buy'});
        expectOff(bulkLinkSelection([r, c], [...ops, r], get, LINK_OPTS), 'linked');
    });

    it('guard: a saved parent + its saved charge linked under it: no «Link»', () => {
        const buy = editOp(BUY_A);
        const fee = editOp(FEE_A, {chargeOf: 't-501'});
        expect(bulkLinkSelection([buy, fee], [buy, fee], get, LINK_OPTS)).toEqual({kind: 'hidden'});
    });

    it('guard: another saved parent + a charge under a saved parent: off, linked', () => {
        const a = editOp(BUY_A);
        const fee = editOp(FEE_A, {chargeOf: 't-501'});
        const b = editOp(BUY_B);
        expectOff(bulkLinkSelection([b, fee], [a, fee, b], get, LINK_OPTS), 'linked');
    });

    it('guard: new parent + new free charge (no owner): ok, the ids of new rows never mistaken for a saved parent', () => {
        const p = createOp('n-buy', newBuyFields());
        const fee = createOp('n-fee', newFeeFields({date: '2026-10-20'}));
        const saved = editOp(FEE_A, {chargeOf: undefined});
        expectOk(bulkLinkSelection([p, fee], [saved, p, fee], get, LINK_OPTS), 'n-buy', ['n-fee']);
    });

    it('guard: C unlinked out of the new P (a row of its own again) + Q: ok', () => {
        const p = createOp('n-buy', newBuyFields());
        const c = createOp('n-fee', newFeeFields({date: BUY_B.date}));
        const q = editOp(BUY_B);
        expectOk(bulkLinkSelection([q, c], [p, c, q], get, LINK_OPTS), 't-511', ['n-fee']);
    });
});

// ---------------------------------------------------------------------------
// TL-14 — the saved charges a saved parent loses in this Bulk (D-12, contract of the lane 01/12)
// ---------------------------------------------------------------------------

/**
 * TL-14 `lostCharges(ops, get): Map<parentTxId, PendingOp[]>` — the one rule behind the context row and «perde N spese».
 * The contract's sentence: the `edit` operations with `parentUnlink`, not «del», grouped by their SAVED parent
 * (`savedParentId`), with or without `chargeOf`. A saved charge linked here to another parent and then unlinked counts for
 * its saved parent (guard: outside the developer's words). Pure: which parent is in the Bulk is the editor's question,
 * not this rule's — the parent's own presence, «del» or a hidden half of a pair, changes nothing here.
 *
 * The operations are built by the module's own gestures (`unlinkCharge`, `linkInBulk`, `applyDeleteChoice`) wherever a
 * gesture exists, so a state no gesture produces is never pinned.
 *
 * RED until `lostCharges` exists: each case fails on the lookup below, by name.
 */
describe('TL-14 lostCharges — the saved charges a saved parent loses in the Bulk', () => {
    type LostCharges = (ops: readonly PendingOp[], get: (id: number) => TXReadItem | undefined) => Map<number, PendingOp[]>;
    type Gestures = {
        unlinkCharge: (op: PendingOp, ops: readonly PendingOp[], get: (id: number) => TXReadItem | undefined) => PendingOp;
        linkInBulk: (ops: readonly PendingOp[], parent: PendingOp, charges: readonly PendingOp[]) => PendingOp[];
    };

    function lostCharges(): LostCharges {
        const fn = (bulkChargesModule as unknown as {lostCharges?: LostCharges}).lostCharges;
        if (typeof fn !== 'function') throw new Error('TL-14: bulkCharges.ts exports no lostCharges(ops, get)');
        return fn;
    }

    const {unlinkCharge, linkInBulk} = bulkChargesModule as unknown as Gestures;

    /** The map as plain data: parent id → the tempIds of its lost charges, in the order the rule gives them. */
    function shape(map: Map<number, PendingOp[]>): Array<[number, string[]]> {
        return [...map.entries()].map(([parentId, charges]) => [parentId, charges.map((op) => op.tempId)]);
    }

    /** `op` replaced in `ops` by the module's unlink of it. */
    function unlinkIn(ops: PendingOp[], tempId: string): PendingOp[] {
        return ops.map((op) => (op.tempId === tempId ? unlinkCharge(op, ops, get) : op));
    }

    it('a saved FEE alone in the Bulk (its BUY absent), «unlink» in its Form: one group, under the saved BUY, no chargeOf needed', () => {
        const ops = unlinkIn([editOp(FEE_A), editOp(BUY_B)], 't-502');
        expect(ops[0], 'premise: the unlink of a charge whose parent is absent carries no owner').toMatchObject({parentUnlink: true});
        expect(ops[0].chargeOf, 'premise: no chargeOf').toBeUndefined();

        expect(shape(lostCharges()(ops, get))).toEqual([[BUY_A.id, ['t-502']]]);
    });

    it('a saved FEE unlinked under its BUY present (chargeOf kept): the same group, under the saved BUY', () => {
        const buy = editOp(BUY_A);
        const ops = unlinkIn([buy, editOp(FEE_A, {chargeOf: buy.tempId}), editOp(TAX_A, {chargeOf: buy.tempId})], 't-502');
        expect(ops[1], 'premise: the owner is kept').toMatchObject({parentUnlink: true, chargeOf: buy.tempId});

        expect(shape(lostCharges()(ops, get)), 'the TAX, still linked, is not lost').toEqual([[BUY_A.id, ['t-502']]]);
    });

    it('two charges of the same BUY unlinked: ONE group of two, in the order of the operations', () => {
        const ops = unlinkIn(unlinkIn([editOp(TAX_A), editOp(BUY_B), editOp(FEE_A)], 't-503'), 't-502');

        expect(shape(lostCharges()(ops, get))).toEqual([[BUY_A.id, ['t-503', 't-502']]]);
    });

    it('charges of two BUYs unlinked: two groups, each under its own saved parent', () => {
        const ops = unlinkIn(unlinkIn([editOp(FEE_A), editOp(FEE_B)], 't-502'), 't-512');
        const map = lostCharges()(ops, get);

        expect(map.get(BUY_A.id)?.map((op) => op.tempId)).toEqual(['t-502']);
        expect(map.get(BUY_B.id)?.map((op) => op.tempId)).toEqual(['t-512']);
        expect(map.size).toBe(2);
    });

    it('a charge unlinked and then marked «del» is not lost: the delete is what is sent', () => {
        const unlinked = unlinkIn([editOp(FEE_A), editOp(TAX_A)], 't-502');
        unlinked[1] = unlinkCharge(unlinked[1], unlinked, get);
        const ops = unlinked.map((op) => (op.tempId === 't-502' && op.op === 'edit' ? ({...op, markedDelete: true} as PendingOp) : op));
        expect(ops[0], 'premise: «del» with the unlink still on the operation').toMatchObject({parentUnlink: true, markedDelete: true});

        expect(shape(lostCharges()(ops, get)), 'the TAX alone').toEqual([[BUY_A.id, ['t-503']]]);
    });

    it('new rows are never lost: a create carries no saved parent, whatever its flags', () => {
        const newFee = createOp('n-fee', fieldsOf(FEE_FREE), {parentUnlink: true});
        const ops = [newFee, editOp(BUY_A)];

        expect(lostCharges()(ops, get).size).toBe(0);
    });

    it('guard: a saved charge with no saved parent, whatever its flags, is not lost (nothing to name)', () => {
        const ops = [editOp(FEE_FREE, {parentUnlink: true}), editOp(BUY_A)];

        expect(lostCharges()(ops, get).size).toBe(0);
    });

    it('guard: a charge still linked (under its BUY, or alone with no flag) is not lost', () => {
        const buy = editOp(BUY_A);
        const ops = [buy, editOp(FEE_A, {chargeOf: buy.tempId}), editOp(FEE_B)];

        expect(lostCharges()(ops, get).size).toBe(0);
    });

    // The contract's rule counts every `parentUnlink` edit not «del»: a charge «Keep» unlinked under its parent going «del»
    // (`byParentChoice`) is one. The parent table says a parent «del» in the Bulk brings «niente di nuovo»: that is the
    // editor's filter (a guard in TransactionBulkModal.test.ts), not this rule's — this case pins the rule's own words.
    it('a charge «Keep» unlinked under its BUY going «del» (byParentChoice): lost by the rule’s words, under the saved BUY', () => {
        const buy = editOp(BUY_A);
        const before = [buy, editOp(FEE_A, {chargeOf: buy.tempId}), editOp(TAX_A, {chargeOf: buy.tempId})];
        const plan = bulkChargesModule.planBulkDelete(before, [buy.tempId], () => null);
        const ops = bulkChargesModule.applyDeleteChoice(before, plan, 'keep', get);
        expect(
            ops.find((op) => op.tempId === buy.tempId),
            'premise: the BUY is «del»',
        ).toMatchObject({markedDelete: true});
        expect(
            ops.find((op) => op.tempId === 't-502'),
            'premise: the FEE is unlinked by the choice, still owned',
        ).toMatchObject({parentUnlink: true, byParentChoice: true, chargeOf: buy.tempId});

        expect(shape(lostCharges()(ops, get))).toEqual([[BUY_A.id, ['t-502', 't-503']]]);
    });

    it('guard: a saved FEE of A unlinked, then linked to B with «Link» — while under B it is not lost; unlinked from B, it counts for A, its SAVED parent', () => {
        const a = editOp(BUY_A);
        const b = editOp(BUY_B);
        let ops = unlinkIn([a, editOp(FEE_A, {chargeOf: a.tempId}), b], 't-502');
        ops = linkInBulk(ops, b, [ops[1]]);
        expect(ops[1], 'premise: the FEE sits under B, no unlink').toMatchObject({chargeOf: b.tempId});
        expect(ops[1].parentUnlink, 'premise: «Link» dropped the unlink').toBeUndefined();
        expect(lostCharges()(ops, get).size, 'linked to B: the rule names only `parentUnlink`').toBe(0);

        ops = unlinkIn(ops, 't-502');
        expect(ops[1], 'premise: unlinked from B, unlinked from A as before').toMatchObject({parentUnlink: true});

        expect(shape(lostCharges()(ops, get))).toEqual([[BUY_A.id, ['t-502']]]);
    });

    it('pair halves: a FEE unlinked from a saved DEPOSIT that is now the hidden half of a pair queued here — still grouped under the DEPOSIT’s id', () => {
        const dep = row(541, 'DEPOSIT', {asset_id: null, cash: {code: 'EUR', amount: '50.000000'}, charges_count: 1});
        const wd = row(543, 'WITHDRAWAL', {asset_id: null, broker_id: 88, cash: {code: 'EUR', amount: '-50.000000'}});
        const feeOfDep = row(542, 'FEE', {asset_id: null, parent_transaction_id: 541, cash: {code: 'EUR', amount: '-1.500000'}});
        const local = new Map<number, TXReadItem>([dep, wd, feeOfDep].map((r) => [r.id, r]));
        const getLocal = (id: number): TXReadItem | undefined => local.get(id) ?? get(id);
        const depOp = editOp(dep, {pairedWith: 't-543', link_uuid: 'tl14-pair'});
        const wdOp = editOp(wd, {link_uuid: 'tl14-pair'});
        const feeOp = {...editOp(feeOfDep), parentUnlink: true} as PendingOp;

        expect(shape(lostCharges()([wdOp, depOp, feeOp], getLocal))).toEqual([[dep.id, ['t-542']]]);
    });

    it('pure: the input is not mutated, and two calls give equal maps', () => {
        const ops = unlinkIn([editOp(FEE_A), editOp(TAX_A)], 't-502');
        const frozen = structuredClone(ops);
        const first = shape(lostCharges()(ops, get));

        expect(shape(lostCharges()(ops, get))).toEqual(first);
        expect(ops).toEqual(frozen);
    });
});

// ---------------------------------------------------------------------------
// 66 DLG-4 — the Bulk's say on the group of a SAVED parent (coordinator's decision, 04/12/2026): the group the form reads
// from the server joined with the Bulk, which is a workspace and shows what will be saved. `savedGroupInBulk` gives the
// parent's own operation (if the Bulk holds it), the operations linked to it now (in ops order: not «del», not unlinked,
// the form's own row aside), and every saved id the Bulk holds — for those the Bulk wins over the server.
// ---------------------------------------------------------------------------

describe('66 DLG-4: savedGroupInBulk', () => {
    type Group = {parent: PendingOp | null; charges: PendingOp[]; held: number[]};
    const savedGroupInBulk = (bulkChargesModule as unknown as {savedGroupInBulk?: (parentId: number, ops: readonly PendingOp[], get: (id: number) => TXReadItem | undefined, exclude: string | null) => Group}).savedGroupInBulk;
    const feeFields = (): DraftFields => ({...fieldsOf(FEE_A), description: 'new fee'});
    const taxFields = (): DraftFields => ({...fieldsOf(TAX_A), description: 'new tax'});
    const ids = (group: Group) => ({parent: group.parent?.tempId ?? null, charges: group.charges.map((op) => op.tempId), held: [...group.held].sort()});

    it('a parent the Bulk does not hold: its saved charge «del» goes, a new charge linked to it comes, the form’s row stays out', () => {
        expect(savedGroupInBulk, 'savedGroupInBulk does not exist').toBeTypeOf('function');
        const ops = [editOp(FEE_A, {markedDelete: true}), createOp('n-tax', taxFields(), {parentLinkId: 501}), createOp('self', feeFields(), {parentLinkId: 501}), editOp(FEE_B)];
        expect(ids(savedGroupInBulk!(501, ops, get, 'self'))).toEqual({parent: null, charges: ['n-tax'], held: [502, 512]});
    });

    it('a saved charge held and untouched stays in its saved parent’s group; one unlinked here leaves it', () => {
        expect(savedGroupInBulk, 'savedGroupInBulk does not exist').toBeTypeOf('function');
        expect(ids(savedGroupInBulk!(501, [editOp(TAX_A)], get, null))).toEqual({parent: null, charges: ['t-503'], held: [503]});
        expect(ids(savedGroupInBulk!(501, [editOp(TAX_A, {parentUnlink: true})], get, null))).toEqual({parent: null, charges: [], held: [503]});
    });

    it('a parent the Bulk holds: its operation, and the charges under it (saved and new)', () => {
        expect(savedGroupInBulk, 'savedGroupInBulk does not exist').toBeTypeOf('function');
        const ops = adoptCharges([editOp(BUY_A), editOp(FEE_A), createOp('n-fee', feeFields(), {chargeOf: 't-501'})], get);
        expect(ids(savedGroupInBulk!(501, ops, get, null))).toEqual({parent: 't-501', charges: ['t-502', 'n-fee'], held: [501, 502]});
    });

    it('a saved charge of this parent linked here under another parent is no longer in its group', () => {
        expect(savedGroupInBulk, 'savedGroupInBulk does not exist').toBeTypeOf('function');
        const ops = [editOp(BUY_B), editOp(FEE_A, {chargeOf: 't-511'})];
        expect(ids(savedGroupInBulk!(501, ops, get, null))).toEqual({parent: null, charges: [], held: [502, 511]});
    });
});

// ---------------------------------------------------------------------------
// 66 PARENT-PICK — the parent picker of a charge's form sees the Bulk's rows (twin of TL-2, contract LOT1 §1)
// ---------------------------------------------------------------------------

/**
 * Inside the Bulk, «Link to a transaction…» of a charge's form reads the candidates on the Bulk's current state, not only
 * on the database. The pure half:
 *
 *   bulkParentCandidates(charge, probe, ops, get, opts, typeOf?): {candidates: PendingOp[]; excluded: number[]}
 *       charge: the operation the form edits, or null while the form creates it.
 *       probe:  the form's current broker, asset and type (the charge as typed). The probe charge is built from these
 *               values only and is FREE: no `chargeOf`, `parentLinkId`, `parentUnlink` inherited from `charge`.
 *       Every op with a parent role (by `typeOf`), other than `charge`, not a hidden half of a pair: judged with
 *       `bulkLinkSelection([op, probeCharge])` — ok with `parent === op` → offered; otherwise a saved one is excluded
 *       (its txId: the form drops it from the database's rows), a new one is just not offered.
 *
 * RED until `bulkCharges.ts` exports `bulkParentCandidates`: read through the namespace (`c2`), so only these cases fail.
 * Each case first proves its premise with the existing `bulkLinkSelection` (green today), so its fixture is checked
 * before the missing export stops it.
 */
type BulkParentCandidatesFn = (charge: PendingOp | null, probe: BulkChargeProbe, ops: readonly PendingOp[], g: (id: number) => TXReadItem | undefined, opts: LinkOpts, typeOf?: (op: PendingOp) => string) => {candidates: PendingOp[]; excluded: number[]};
type BulkLinkSelectionTyped = (rows: readonly PendingOp[], ops: readonly PendingOp[], g: (id: number) => TXReadItem | undefined, opts: LinkOpts, typeOf?: (op: PendingOp) => string) => BulkLinkSelection;

const bulkParentCandidates: BulkParentCandidatesFn = (charge, probe, ops, g, opts, typeOf) => c2<BulkParentCandidatesFn>('bulkParentCandidates')(charge, probe, ops, g, opts, typeOf);
const bulkLinkSelectionTyped: BulkLinkSelectionTyped = (rows, ops, g, opts, typeOf) => c2<BulkLinkSelectionTyped>('bulkLinkSelection')(rows, ops, g, opts, typeOf);

/** The probe of a FEE form on BUY_A / BUY_B's broker and asset. */
const PROBE_FEE: BulkChargeProbe = {broker_id: 77, asset_id: 101, type: 'FEE'};

/** The probe charge as the rule must see it: a free create with the probe's values (premises only). */
function freeProbeCharge(probe: BulkChargeProbe = PROBE_FEE): PendingOp {
    return createOp('~premise-probe-charge', newFeeFields({broker_id: probe.broker_id, asset_id: probe.asset_id, type: probe.type as DraftFields['type']}));
}

/** The «Link» rule on one candidate parent and the free probe charge, the way the picker must judge it (premise). */
function premise(op: PendingOp, ops: readonly PendingOp[], g: (id: number) => TXReadItem | undefined = get, typeOf?: (op: PendingOp) => string): BulkLinkSelection {
    const probe = freeProbeCharge();
    return bulkLinkSelectionTyped([op, probe], [...ops, probe], g, LINK_OPTS, typeOf);
}

describe('66 PARENT-PICK bulkParentCandidates — what the parent picker of a charge’s form may offer from the Bulk', () => {
    it('a new BUY on the same broker and asset is offered; one on another asset or another broker is not; nothing excluded', () => {
        const ops = [createOp('n-buy', newBuyFields()), createOp('n-buy-202', {...newBuyFields(), asset_id: 202}), createOp('n-buy-88', {...newBuyFields(), broker_id: 88})];
        expectOk(premise(ops[0], ops), 'n-buy', ['~premise-probe-charge']);
        expectOff(premise(ops[1], ops), 'otherAsset');
        expectOff(premise(ops[2], ops), 'otherBroker');

        const result = bulkParentCandidates(null, PROBE_FEE, ops, get, LINK_OPTS);
        expect(tempIds(result.candidates), '66 PARENT-PICK: only the new BUY the FEE could be linked to').toEqual(['n-buy']);
        expect(result.excluded, 'a new row has no id to drop from the database’s rows').toEqual([]);
    });

    it('a saved BUY of the Bulk, untouched, is offered (one copy: the Bulk’s); on another asset it is excluded', () => {
        const ops = [editOp(BUY_B)];
        expectOk(premise(ops[0], ops), 't-511', ['~premise-probe-charge']);

        const same = bulkParentCandidates(null, PROBE_FEE, ops, get, LINK_OPTS);
        expect(tempIds(same.candidates), 'the saved BUY, as the Bulk holds it').toEqual(['t-511']);
        expect(same.excluded).toEqual([]);

        const other = bulkParentCandidates(null, {...PROBE_FEE, asset_id: 202}, ops, get, LINK_OPTS);
        expect(other.candidates, 'the probe’s asset decides').toEqual([]);
        expect(other.excluded).toEqual([BUY_B.id]);
    });

    it('a saved BUY marked «del» in the Bulk is excluded, never offered', () => {
        const ops = [editOp(BUY_B, {markedDelete: true})];
        expectOff(premise(ops[0], ops), 'deleted');

        const result = bulkParentCandidates(null, PROBE_FEE, ops, get, LINK_OPTS);
        expect(result.candidates).toEqual([]);
        expect(result.excluded, '66 PARENT-PICK: the database still lists it as a parent').toEqual([BUY_B.id]);
    });

    it('a leg of a pair is no parent (rule 8): a new pair’s legs are not offered; a saved pair’s legs, the hidden half too, are excluded', () => {
        const DEP_L = row(740, 'DEPOSIT', {related_transaction_id: 741, cash: {code: 'EUR', amount: '100.000000'}, description: 'PP paired deposit'});
        const WD_L = row(741, 'WITHDRAWAL', {related_transaction_id: 740, cash: {code: 'EUR', amount: '-100.000000'}, description: 'PP paired withdrawal'});
        const pairStore = new Map<number, TXReadItem>([DEP_L, WD_L].map((r) => [r.id, r]));
        const pairGet = (id: number): TXReadItem | undefined => pairStore.get(id) ?? get(id);
        const newDep = createOp('n-dep', {...fieldsOf(DEP_L), date: '2026-10-20', description: 'PP new paired deposit'}, {link_uuid: 'pp-pair'});
        const newWd = createOp('n-wd', {...fieldsOf(WD_L), date: '2026-10-20', description: 'PP new paired withdrawal'}, {pairedWith: 'n-dep', link_uuid: 'pp-pair'});
        const savedDep = editOp(DEP_L, {link_uuid: 'pp-saved'});
        const savedWd = editOp(WD_L, {tempId: 'h-741', pairedWith: 't-740', link_uuid: 'pp-saved'});
        const ops = [newDep, newWd, savedDep, savedWd];
        expectOff(premise(newDep, ops, pairGet), 'paired');
        expectOff(premise(savedDep, ops, pairGet), 'paired');

        const result = bulkParentCandidates(null, PROBE_FEE, ops, pairGet, LINK_OPTS);
        expect(result.candidates, '66 PARENT-PICK: a leg of a pair is never offered').toEqual([]);
        // Reversed after review (09/12): a saved hidden half paired only in this Bulk is still free in the database, which
        // would list it; it is excluded too, not skipped.
        expect(result.excluded, 'both saved legs are dropped from the database’s rows').toEqual([DEP_L.id, WD_L.id]);
    });

    // The contract's examples say a saved BUY retyped here to a non-parent is EXCLUDED (the database still lists it as a
    // BUY), though its rule judges only ops with a parent role: written to the example.
    it('a saved BUY whose type the Bulk changed to a charge is excluded (the database still lists it as a BUY)', () => {
        const retyped = {...editOp(BUY_B), fields: {...fieldsOf(BUY_B), type: 'TAX' as DraftFields['type']}} as PendingOp;
        const ops = [retyped];
        expect(premise(retyped, ops).kind, 'premise: two charges, «Link» has no parent').toBe('hidden');

        const result = bulkParentCandidates(null, PROBE_FEE, ops, get, LINK_OPTS);
        expect(result.candidates).toEqual([]);
        expect(result.excluded, '66 PARENT-PICK: a BUY of the database that the Bulk retyped is not offered').toEqual([BUY_B.id]);
    });

    it('a saved row whose Bulk type (typeOf) is now a parent is offered', () => {
        const ops = [editOp(FEE_FREE)];
        const typeOf = (op: PendingOp): string => (op.tempId === 't-520' ? 'BUY' : op.fields.type);
        expectOk(premise(ops[0], ops, get, typeOf), 't-520', ['~premise-probe-charge']);

        const result = bulkParentCandidates(null, PROBE_FEE, ops, get, LINK_OPTS, typeOf);
        expect(tempIds(result.candidates), '66 PARENT-PICK: read through typeOf, as the Bulk shows it').toEqual(['t-520']);
        expect(result.excluded).toEqual([]);
    });

    it('the row the form edits is never offered, even when the Bulk still holds it as a BUY (the form changed BUY → FEE)', () => {
        const edited = createOp('n-row', newBuyFields());
        const ops = [edited, createOp('n-buy', newBuyFields())];

        const result = bulkParentCandidates(edited, PROBE_FEE, ops, get, LINK_OPTS);
        expect(tempIds(result.candidates), '66 PARENT-PICK: never the row itself').toEqual(['n-buy']);
        expect(result.excluded).toEqual([]);
    });

    it('the probe charge is free: a charge linked here (chargeOf, parentLinkId) still sees the parents it could be linked to', () => {
        const others = [createOp('n-buy', newBuyFields()), editOp(BUY_B)];
        const underNew = createOp('n-fee', newFeeFields(), {chargeOf: 'n-old'});
        const linkedOut = editOp(FEE_FREE, {parentLinkId: BUY_A.id});
        for (const charge of [underNew, linkedOut]) {
            const ops = [createOp('n-old', newBuyFields()), ...others, charge];
            const result = bulkParentCandidates(charge, PROBE_FEE, ops, get, LINK_OPTS);
            expect(tempIds(result.candidates).sort(), `66 PARENT-PICK: the probe inherits ${charge.chargeOf ? 'chargeOf' : 'parentLinkId'} — «linked» switches every parent off`).toEqual(['n-buy', 'n-old', 't-511']);
            expect(result.excluded).toEqual([]);
        }
    });

    it('a user who cannot edit the broker is offered nothing from the Bulk', () => {
        const ops = [createOp('n-buy', newBuyFields()), editOp(BUY_B)];
        expect(bulkParentCandidates(null, PROBE_FEE, ops, get, {...LINK_OPTS, canEdit: () => false}).candidates).toEqual([]);
    });

    it('reads its inputs as given', () => {
        const edited = createOp('n-row', newFeeFields());
        const ops = [edited, createOp('n-buy', newBuyFields()), editOp(BUY_B, {markedDelete: true}), editOp(FEE_FREE, {parentLinkId: BUY_A.id})];
        const before = snapshot(ops);
        const probe = {...PROBE_FEE};
        const probeBefore = snapshot(probe);
        bulkParentCandidates(edited, probe, ops, get, LINK_OPTS);
        bulkParentCandidates(null, probe, ops, get, LINK_OPTS);
        expect(ops).toEqual(before);
        expect(probe).toEqual(probeBefore);
    });
});
