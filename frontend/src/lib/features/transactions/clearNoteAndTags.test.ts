/**
 * clearNoteAndTags.test.ts — what the editors send when the user empties the note or the tags of a saved transaction, and
 * when the user does not touch them (1.5, FM-14).
 *
 * In an update a field sent empty (`null`, `[]`) clears the saved value and a field left out keeps it, so two things must
 * hold wherever an update is built: an emptied field is sent, on both rows of a pair, and one that did not change never is.
 *
 *   - The Form on a pair builds its updates from the payloads of a creation, which leave an empty field out: the emptying
 *     was lost. RED before the cure in `dualUpdatesOf`.
 *   - The Form on one transaction and the Bulk (single row, pair, charge) go through `buildUpdateDiff`: guards.
 */
import {describe, expect, it} from 'vitest';
import type {TXReadItem} from './types';
import {collapsePairedOps} from './bulk/bulkPairs';
import {createBulkPayloads} from './bulk/bulkPayloads';
import {editOp, row} from './bulk/bulkCharges.fixture';
import {applyFormPayload, fieldsFromTx} from './bulk/bulkRowModel';
import type {DraftFields, PendingOp} from './bulk/txBulkTypes';
import {draftFromTx, dualCreatesOf, dualUpdatesOf, emptyDualTo, txFieldsOf, withPartnerSides} from './form/txFormDraft';
import type {FormDraft} from './form/txFormTypes';
import {getTypeRule, type PairFormLayout} from './transactionTypeStore';
import {buildCreatePayload, buildUpdateDiff, type TxOriginal} from './txPayloadHelpers';
import {txStoreAddExtras} from './txStore.svelte';

const NOTE = 'a saved note';
const TAGS = ['alpha', 'beta'];
const NEXT_DAY = '2026-10-02';
const SAVED: Partial<TXReadItem> = {description: NOTE, tags: TAGS};
const NOTHING: Partial<TXReadItem> = {description: null, tags: []};
/** What the user leaves in the fields after emptying them. */
const EMPTIED: {description: string; tags: string[]} = {description: '', tags: []};

type Update = Record<string, unknown>;

/** The two saved rows of a pair, the giving one first. */
function pairOf(layout: PairFormLayout, from: Partial<TXReadItem> = SAVED, to: Partial<TXReadItem> = SAVED): [TXReadItem, TXReadItem] {
    const type = {fx: 'FX_CONVERSION', transfer_asset: 'TRANSFER', transfer_cash: 'CASH_TRANSFER'}[layout];
    const moved = layout === 'transfer_asset';
    const legs = {
        from: moved ? {quantity: '-2.000000', cash: null} : {asset_id: null, cash: {code: 'EUR', amount: '-10.000000'}},
        to: moved ? {quantity: '2.000000', cash: null} : {asset_id: null, cash: {code: layout === 'fx' ? 'USD' : 'EUR', amount: '10.000000'}},
    };
    return [row(801, type, {related_transaction_id: 802, ...legs.from, ...from}), row(802, type, {related_transaction_id: 801, broker_id: layout === 'fx' ? 77 : 88, ...legs.to, ...to})];
}

/** The updates of the Form opened on `main`, a saved half, after `change`: the draft it loads, then what it sends. */
function pairUpdates(layout: PairFormLayout, main: TXReadItem, partner: TXReadItem, change: Partial<FormDraft>): Update[] {
    const sides = withPartnerSides(main, partner, layout, {draft: draftFromTx(main, 'edit'), dualTo: emptyDualTo()}, 'edit');
    const fields = txFieldsOf({...sides.draft, ...change}, 'manual', null);
    return dualUpdatesOf(dualCreatesOf(layout, fields, sides.dualTo, 'link'), layout, main, partner, 'manual');
}

const noteAndTags = (updates: Update[]): Update[] => updates.map((u) => Object.fromEntries(['id', 'description', 'tags'].filter((key) => key in u).map((key) => [key, u[key]]))).sort((a, b) => Number(a.id) - Number(b.id));

const LAYOUTS: PairFormLayout[] = ['fx', 'transfer_asset', 'transfer_cash'];

describe.each(LAYOUTS)('the Form on a saved pair: %s', (layout) => {
    it.each<[string, number]>([
        ['the giving half', 0],
        ['the receiving half', 1],
    ])('sends an emptied note and tags on both rows, opened on %s', (_half, opened) => {
        const pair = pairOf(layout);
        expect(noteAndTags(pairUpdates(layout, pair[opened], pair[1 - opened], EMPTIED))).toEqual([
            {id: 801, description: null, tags: []},
            {id: 802, description: null, tags: []},
        ]);
    });

    it('sends only the emptied one of the two', () => {
        const [from, to] = pairOf(layout);
        expect(noteAndTags(pairUpdates(layout, from, to, {description: ''}))).toEqual([
            {id: 801, description: null},
            {id: 802, description: null},
        ]);
        expect(noteAndTags(pairUpdates(layout, from, to, {tags: []}))).toEqual([
            {id: 801, tags: []},
            {id: 802, tags: []},
        ]);
    });

    it('a note of spaces only is an emptied note', () => {
        const [from, to] = pairOf(layout);
        expect(noteAndTags(pairUpdates(layout, from, to, {description: '   '}))).toEqual([
            {id: 801, description: null},
            {id: 802, description: null},
        ]);
    });

    it.each<[string, Partial<TXReadItem>]>([
        ['with a note and tags', SAVED],
        ['with neither', NOTHING],
    ])('a change of date alone names neither, on a pair %s', (_label, saved) => {
        const [from, to] = pairOf(layout, saved, saved);
        const updates = pairUpdates(layout, from, to, {date: NEXT_DAY});
        expect(updates.find((u) => u.id === 801)).toMatchObject({date: NEXT_DAY});
        for (const update of updates) {
            expect(update).not.toHaveProperty('description');
            expect(update).not.toHaveProperty('tags');
        }
    });

    // An old pair whose two rows differ: the Form joins them (`withPartnerSides`), so nothing the user did not empty goes.
    it.each<[string, number]>([
        ['the giving half', 0],
        ['the receiving half', 1],
    ])('a change of date alone never empties a note and tags only one row holds, opened on %s', (_half, opened) => {
        for (const holder of [0, 1]) {
            const pair = pairOf(layout, holder === 0 ? SAVED : NOTHING, holder === 1 ? SAVED : NOTHING);
            const updates = pairUpdates(layout, pair[opened], pair[1 - opened], {date: NEXT_DAY});
            expect(updates.some((u) => u.date === NEXT_DAY)).toBe(true);
            for (const update of updates) {
                expect(update.description, `row ${update.id}, held by ${holder}`).not.toBeNull();
                expect(update.tags, `row ${update.id}, held by ${holder}`).not.toEqual([]);
            }
        }
    });

    it('a new pair without a note and tags still leaves them out', () => {
        const [from, to] = pairOf(layout, EMPTIED, EMPTIED);
        const sides = withPartnerSides(from, to, layout, {draft: draftFromTx(from, 'create'), dualTo: emptyDualTo()}, 'create');
        for (const item of dualCreatesOf(layout, txFieldsOf(sides.draft, 'manual', null), sides.dualTo, 'link')) {
            expect(item).not.toHaveProperty('description');
            expect(item).not.toHaveProperty('tags');
        }
    });
});

describe('the Form on one saved transaction', () => {
    const saved = row(811, 'DEPOSIT', {asset_id: null, cash: {code: 'EUR', amount: '10.000000'}, ...SAVED});
    const update = (change: Partial<FormDraft>): Update => {
        const rule = getTypeRule(saved.type);
        return buildUpdateDiff(txFieldsOf({...draftFromTx(saved, 'edit'), ...change}, 'manual', null), saved as unknown as TxOriginal, rule, rule);
    };

    it('sends an emptied note and tags', () => {
        expect(update(EMPTIED)).toEqual({id: 811, description: null, tags: []});
    });

    it('a change of date alone names neither', () => {
        expect(update({date: NEXT_DAY})).toEqual({id: 811, date: NEXT_DAY});
    });
});

describe('the Bulk', () => {
    const [FROM, TO] = pairOf('transfer_cash');
    const SINGLE = row(821, 'DEPOSIT', {asset_id: null, cash: {code: 'EUR', amount: '10.000000'}, ...SAVED});
    const FEE = row(831, 'FEE', {parent_transaction_id: 830, cash: {code: 'EUR', amount: '-1.500000'}, ...SAVED});
    txStoreAddExtras([FROM, TO, SINGLE, FEE]);

    /** The updates the Bulk sends for `rows`, saved ones, once `change` has touched the fields of each. */
    function bulkUpdates(rows: TXReadItem[], change: (fields: DraftFields) => void): Update[] {
        const ops: PendingOp[] = collapsePairedOps(
            rows.map((r) => ({...editOp(r), fields: fieldsFromTx(r)})),
            () => 0,
        );
        for (const op of ops) change(op.fields);
        const payloads = createBulkPayloads({ops, pendingSplits: [], pendingPromotes: [], hasChargeLinks: false, getPartnerOp: (id) => ops.find((op) => op.pairedWith === id)});
        return payloads.resolveOps().flatMap((op) => [op.payload, op.partnerPayload].filter((p): p is Update => !!p));
    }

    it.each<[string, TXReadItem[]]>([
        ['a single row', [SINGLE]],
        ['a pair', [FROM, TO]],
        ['a linked charge', [FEE]],
    ])('%s: an emptied note and tags are sent, a change of date alone names neither', (_label, rows) => {
        expect(bulkUpdates(rows, (fields) => Object.assign(fields, EMPTIED))).toEqual(rows.map((r) => ({id: r.id, description: null, tags: []})));
        expect(bulkUpdates(rows, (fields) => Object.assign(fields, {date: NEXT_DAY}))).toEqual(rows.map((r) => ({id: r.id, date: NEXT_DAY})));
    });

    // The user's way: «Apply» hands the Bulk the payload of a creation, which leaves an empty note and empty tags out.
    it('one transaction emptied in its Form and applied: the Bulk sends both', () => {
        const handed = buildCreatePayload(txFieldsOf({...draftFromTx(SINGLE, 'edit'), ...EMPTIED}, 'manual', null), getTypeRule(SINGLE.type));
        expect(handed).not.toHaveProperty('description');
        expect(handed).not.toHaveProperty('tags');
        expect(bulkUpdates([SINGLE], (fields) => applyFormPayload(fields, handed))).toEqual([{id: SINGLE.id, description: null, tags: []}]);
    });

    it('a pair emptied in its Form and applied: the Bulk sends both on the two rows', () => {
        const sides = withPartnerSides(FROM, TO, 'transfer_cash', {draft: draftFromTx(FROM, 'edit'), dualTo: emptyDualTo()}, 'edit');
        const [from, to] = dualCreatesOf('transfer_cash', txFieldsOf({...sides.draft, ...EMPTIED}, 'manual', null), sides.dualTo, 'link');
        const updates = bulkUpdates([FROM, TO], (fields) => applyFormPayload(fields, fields.broker_id === FROM.broker_id ? from : to));
        expect(noteAndTags(updates)).toEqual([
            {id: 801, description: null, tags: []},
            {id: 802, description: null, tags: []},
        ]);
    });
});
