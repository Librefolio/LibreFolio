/**
 * bulkChargeLinks — who owns a charge, the grid's groups, the payload's parent, the group held now, «Link», «Scollega», the forms' pickers.
 *
 * Split out of `bulkCharges.test.ts` with its module (1.5, FS-E2); the cases are unchanged. The fixtures are in
 * `bulkCharges.fixture.ts`.
 */
import {describe, expect, it} from 'vitest';
import type {TXReadItem} from '../types';
import type {DraftFields, PendingOp} from './txBulkTypes';
import {adoptCharges, applyChargeDrafts, chargeDraftsFor, chargeParentFields, isUnderParent, parentNeedsRef, remapChargeOf} from './bulkCharges';
import * as bulkChargesModule from './bulkCharges';
import {
    BUY_A,
    BUY_B,
    BUY_D,
    type BulkLinkSelection,
    FEE_A,
    FEE_B,
    FEE_D,
    FEE_FREE,
    LINK_OPTS,
    type LinkOpts,
    PAIR_FROM,
    PAIR_TO,
    PROBE_BUY,
    PROBE_FEE,
    TAX_A,
    TL4_NEW_FEE_FIELDS,
    type WithChoice,
    type WithClone,
    allRead,
    applyDeleteChoice,
    broughtCopy,
    bulkChargeCandidates,
    bulkLinkSelection,
    bulkParentCandidates,
    byTempId,
    byTxId,
    c2,
    copyOf,
    createOp,
    deletedOf,
    draftByKey,
    editOp,
    expectOff,
    expectOk,
    fieldsOf,
    foldBulkCharges,
    get,
    linkedChargesOf,
    makeDeps,
    newBuyFields,
    newFeeFields,
    planBulkDelete,
    premise,
    probeOf,
    row,
    rowAnchor,
    snapshot,
    sortedIds,
    tempIds,
    tl3LinkInBulk,
    tl3UnlinkCharge,
    twoParents,
    unlinkSelectedCharges,
    unlinkableCharges,
} from './bulkCharges.fixture';

// ---------------------------------------------------------------------------
// Fixtures: a store of saved rows, and operations built from them
// ---------------------------------------------------------------------------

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
// F7-c1 — foldBulkCharges and rowAnchor (contract 66-F7 §13 F7-c1, corrected by §14)
// ---------------------------------------------------------------------------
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

// ---------------------------------------------------------------------------
// F7-d — U3 «Link» inside the Bulk, and the rows that leave (contract 66-F7 §20.5, corrected by §21.2, §21.3, §22.2, §22.3)
// ---------------------------------------------------------------------------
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

// ---------------------------------------------------------------------------
// TL-4 — a checkbox on the charges under their parent, and «Scollega» on the selection bar (P-2 = C, P-19)
// ---------------------------------------------------------------------------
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
