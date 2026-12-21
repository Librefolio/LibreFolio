/**
 * bulkChargeDelete — «Delete» in the Bulk: `planBulkDelete`, `applyDeleteChoice`, `withoutRows`.
 *
 * Split out of `bulkCharges.test.ts` with its module (1.5, FS-E2); the cases are unchanged. The fixtures are in
 * `bulkCharges.fixture.ts`.
 */
import {describe, expect, it} from 'vitest';
import type {DraftFields, PendingOp} from './txBulkTypes';
import {applyChargeDrafts, chargeDraftsFor, chargeParentFields, isUnderParent} from './bulkCharges';
import {
    BUY_A,
    BUY_B,
    BUY_D,
    FEE_A,
    FEE_B,
    FEE_D,
    FEE_FREE,
    TAX_A,
    TAX_D,
    type Unread,
    type WithChoice,
    allRead,
    applyDeleteChoice,
    broughtCopy,
    byTempId,
    c2,
    copyOf,
    createOp,
    deletedOf,
    editOp,
    fieldsOf,
    get,
    makeDeps,
    newBuyFields,
    newFeeFields,
    planBulkDelete,
    snapshot,
    tempIds,
    tl3WithoutRows,
} from './bulkCharges.fixture';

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
