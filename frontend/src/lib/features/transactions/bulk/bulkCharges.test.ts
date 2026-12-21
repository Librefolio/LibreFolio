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
import {describe, expect, it} from 'vitest';
import type {PendingOp} from './txBulkTypes';
import {chargeFromPicked, type ChargeDraft} from '../form/txCharges';
import {adoptCharges, applyChargeDrafts, chargeDraftsFor, remapChargeOf} from './bulkCharges';
import * as bulkChargesModule from './bulkCharges';
import {BUY_A, BUY_B, FEE_A, FEE_B, FEE_FREE, PAIR_FROM, PAIR_TO, type Payload, TAX_A, byTxId, createOp, editOp, get, invariantViolations, makeDeps, newBuyFields, newDraft, payloadOf} from './bulkCharges.fixture';

// ---------------------------------------------------------------------------
// The invariants of the payload
// ---------------------------------------------------------------------------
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
