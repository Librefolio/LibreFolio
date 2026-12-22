/**
 * bulkChargeClone — «Clona» and the all-new group: `sameDraftFields`, `isUntouchedClone`, `cloneChargesUnder`, `wireClonedRows`, `newGroupOf`, `syncNewGroup`.
 *
 * Split out of `bulkCharges.test.ts` with its module (1.5, FS-E2); the cases are unchanged. The fixtures are in
 * `bulkCharges.fixture.ts`.
 */
import {describe, expect, it, vi} from 'vitest';
import {possibleSplitEntries, remainingTodos} from './bulkTodos';
import type {TXReadItem} from '../types';
import type {DraftFields, PendingOp} from './txBulkTypes';
import {type ImportTodo} from '../txPayloadHelpers';
import {adoptCharges} from './bulkCharges';
import {
    BUY_A,
    BUY_B,
    BUY_D,
    FEE_A,
    FEE_B,
    FEE_D,
    FEE_FREE,
    NEW_ASSET,
    NEW_BROKER,
    OLD,
    TAX_A,
    TAX_D,
    type WithClone,
    brokerAsset,
    broughtCopy,
    byTempId,
    byTxId,
    cloneChargesUnder,
    copyOf,
    createOp,
    editOp,
    fieldsOf,
    get,
    isUntouchedClone,
    newGroup,
    newGroupOf,
    patched,
    sameDraftFields,
    snapshot,
    syncNewGroup,
    syncOpts,
    tempIds,
    wireClonedRows,
} from './bulkCharges.fixture';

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

// ---------------------------------------------------------------------------
// TL-3b — an all-new group keeps broker and asset in step (project 66, lot TL-3b)
// ---------------------------------------------------------------------------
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

describe('syncNewGroup — a row that leaves its asset leaves the event linked to it', () => {
    const EVENT = 40;
    /** The group with its parent linked to an event of the asset it holds. */
    const linkedGroup = (over: Partial<DraftFields> = {}) => patched(newGroup(), 'n-buy', {asset_event_id: EVENT, ...over});
    const eventOf = (ops: readonly PendingOp[], tempId: string) => byTempId(ops, tempId).fields.asset_event_id;

    it('the asset changed on a charge: the parent takes it and loses its event', () => {
        const ops = patched(linkedGroup(), 'n-fee', {asset_id: NEW_ASSET});
        const out = syncNewGroup(ops, 'n-fee', OLD, syncOpts(ops));
        expect(byTempId(out, 'n-buy').fields.asset_id).toBe(NEW_ASSET);
        expect(eventOf(out, 'n-buy')).toBeNull();
    });

    it('every row the change reaches loses its event, not the parent alone', () => {
        const ops = patched(patched(linkedGroup(), 'n-tax', {asset_event_id: EVENT}), 'n-fee', {asset_id: NEW_ASSET});
        const out = syncNewGroup(ops, 'n-fee', OLD, syncOpts(ops));
        expect(eventOf(out, 'n-tax')).toBeNull();
    });

    it('the asset taken away from the group: the event goes with it', () => {
        const ops = patched(patched(linkedGroup(), 'n-fee', {asset_event_id: EVENT}), 'n-buy', {type: 'DEPOSIT' as DraftFields['type'], asset_id: null});
        const out = syncNewGroup(ops, 'n-buy', OLD, syncOpts(ops));
        expect(byTempId(out, 'n-fee').fields.asset_id).toBeNull();
        expect(eventOf(out, 'n-fee')).toBeNull();
    });

    it('the broker changed: the asset stays, and so does the event', () => {
        const ops = patched(linkedGroup(), 'n-fee', {broker_id: NEW_BROKER});
        const out = syncNewGroup(ops, 'n-fee', OLD, syncOpts(ops));
        expect(byTempId(out, 'n-buy').fields.broker_id).toBe(NEW_BROKER);
        expect(eventOf(out, 'n-buy')).toBe(EVENT);
    });

    it('the first asset of a parent that had none: the event stays', () => {
        const ops = patched(linkedGroup({asset_id: null}), 'n-fee', {asset_id: NEW_ASSET});
        const out = syncNewGroup(ops, 'n-fee', {...OLD, asset_id: null}, syncOpts(ops));
        expect(byTempId(out, 'n-buy').fields.asset_id).toBe(NEW_ASSET);
        expect(eventOf(out, 'n-buy')).toBe(EVENT);
    });

    it('a parent already on that asset keeps its event', () => {
        const ops = patched(linkedGroup({asset_id: NEW_ASSET}), 'n-fee', {asset_id: NEW_ASSET});
        const out = syncNewGroup(ops, 'n-fee', OLD, syncOpts(ops));
        expect(eventOf(out, 'n-buy')).toBe(EVENT);
    });
});

// A «possible split» row is an ADJUSTMENT, which holds no charges: this is the guarantee of the function, for a row that
// came to sit in a group under another type.
describe('syncNewGroup — the «possible split» reminder comes back with the link it loses', () => {
    it('a parent that carries it, linked and then moved to another asset: the banner lists it again', () => {
        const split = {field: 'asset_event_id', severity: 'warning', reasonCode: 'possible_split', message: '[[split]]', context: {}} as unknown as ImportTodo;
        const start = patched(newGroup(), 'n-buy', {asset_event_id: 40});
        const linked = start.map((op) => (op.tempId === 'n-buy' ? {...op, todos: remainingTodos([split], op.fields)} : op));
        expect(possibleSplitEntries(linked, String), 'premise: answered').toEqual([]);

        const ops = patched(linked, 'n-fee', {asset_id: NEW_ASSET});
        const out = syncNewGroup(ops, 'n-fee', OLD, syncOpts(ops));

        expect(possibleSplitEntries(out, String).map((entry) => [entry.tempId, entry.assetId])).toEqual([['n-buy', NEW_ASSET]]);
    });
});
