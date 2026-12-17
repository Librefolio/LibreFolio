/**
 * bulkChargeDrafts — the parent's form and its charges: `chargeDraftsFor` and `applyChargeDrafts`.
 *
 * Split out of `bulkCharges.test.ts` with its module (1.5, FS-E2); the cases are unchanged. The fixtures are in
 * `bulkCharges.fixture.ts`.
 */
import {describe, expect, it} from 'vitest';
import type {PendingOp} from './txBulkTypes';
import {chargeFromPicked, chargesFromRows, type ChargeDraft} from '../form/txCharges';
import {adoptCharges, applyChargeDrafts, chargeDraftsFor} from './bulkCharges';
import {
    BUY_A,
    BUY_B,
    BUY_D,
    FEE_A,
    FEE_B,
    FEE_D,
    FEE_FREE,
    LINK_OPTS,
    TAX_A,
    type WithChoice,
    type WithClone,
    allRead,
    applyDeleteChoice,
    broughtCopy,
    bulkChargeCandidates,
    byTempId,
    byTxId,
    copyOf,
    createOp,
    draftByKey,
    editOp,
    fieldsOf,
    get,
    isUntouchedClone,
    makeDeps,
    newBuyFields,
    newDraft,
    newFeeFields,
    planBulkDelete,
    probeOf,
    snapshot,
    tempIds,
    tl3LinkInBulk,
    twoParents,
} from './bulkCharges.fixture';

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
// TL-3 — «Clona» carries the linked-charges structure (project 66, lot TL-3)
// ---------------------------------------------------------------------------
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
