/**
 * txGroupRows — the rows of «The group» (lane 66, DLG-1): pure functions, no DOM.
 *
 *   - `groupTrees(parents, charges)`: one tree per parent, the parent first and then its charges (a charge goes under the
 *     parent whose id is its `parent_transaction_id`, each charge once, in the order given); the charges of no listed
 *     parent close the list as a tree of their own. Grouped by object, never by id: in the Bulk two new charges both
 *     have id 0.
 *   - `linkTrees(parent, linked, charges)`: «Link the charges» — «before» the rows apart (the parent, then the charges
 *     chosen), «after» one tree: the parent, the charges it already has, then the ones being linked.
 *   - `deleteBadges(trees, {markSaved})`: «this row» on the parent when there is one tree, «selected» on every parent
 *     when there are several; «already saved» on every saved row (id > 0) only with `markSaved` (the Bulk).
 *
 * Ids are in the 940000s so no count or index can collide with one.
 */
import {describe, expect, it} from 'vitest';
import type {TXReadItem} from '../types';
import * as groupRows from './txGroupRows';
import {deleteBadges, groupTrees, linkTrees, type GroupRow, type GroupRowSource} from './txGroupRows';

const base = {broker_id: 1, asset_id: 2, date: '2026-05-10', tags: [], description: null, related_transaction_id: null, quantity: '0'};
const tx = (id: number, type: string, parent: number | null = null): TXReadItem => ({...base, id, type, cash: {code: 'EUR', amount: '-1.00'}, parent_transaction_id: parent}) as TXReadItem;
const src = (t: TXReadItem, ref: string): GroupRowSource => ({tx: t, ref});

const BUY = src(tx(940_101, 'BUY'), '#940101');
const FEE = src(tx(940_102, 'FEE', 940_101), '#940102');
const TAX = src(tx(940_103, 'TAX', 940_101), '#940103');
const SELL = src(tx(940_201, 'SELL'), '#940201');
const SELL_FEE = src(tx(940_202, 'FEE', 940_201), '#940202');

const shape = (trees: ReturnType<typeof groupTrees>) => trees.map((tree) => tree.rows.map((r) => `${r.role}:${r.ref}`));

describe('groupTrees', () => {
    it('one parent: the parent first, then its charges in the order given', () => {
        expect(shape(groupTrees([BUY], [FEE, TAX]))).toEqual([['parent:#940101', 'charge:#940102', 'charge:#940103']]);
    });

    it('several parents: one tree each, every charge under its own parent whatever the order of the charges', () => {
        expect(shape(groupTrees([BUY, SELL], [SELL_FEE, FEE, TAX]))).toEqual([
            ['parent:#940101', 'charge:#940102', 'charge:#940103'],
            ['parent:#940201', 'charge:#940202'],
        ]);
    });

    it('two new charges with id 0 under two new-id parents: each charge is placed once, not twice', () => {
        const p1 = src(tx(940_301, 'BUY'), '#940301');
        const p2 = src(tx(940_302, 'BUY'), '#940302');
        const c1 = src(tx(0, 'FEE', 940_301), 'row 3');
        const c2 = src(tx(0, 'FEE', 940_302), 'row 4');
        expect(shape(groupTrees([p1, p2], [c1, c2]))).toEqual([
            ['parent:#940301', 'charge:row 3'],
            ['parent:#940302', 'charge:row 4'],
        ]);
    });

    it('a charge of no listed parent closes the list, in a tree of its own', () => {
        const stray = src(tx(940_401, 'TAX', 940_999), '#940401');
        expect(shape(groupTrees([BUY], [FEE, stray]))).toEqual([['parent:#940101', 'charge:#940102'], ['charge:#940401']]);
    });

    it('every row keeps its transaction object and its reference', () => {
        const [tree] = groupTrees([BUY], [FEE]);
        expect(tree.rows[0].tx).toBe(BUY.tx);
        expect(tree.rows[1].tx).toBe(FEE.tx);
        expect(new Set(tree.rows.map((r) => r.key)).size, 'keys are unique').toBe(2);
    });
});

describe('linkTrees', () => {
    const free = (s: GroupRowSource): GroupRowSource => ({...s, tx: {...s.tx, parent_transaction_id: null}});

    it('before: the rows apart — the parent, then the charges chosen; after: one tree with the charges under the parent', () => {
        const {before, after} = linkTrees(BUY, [], [free(FEE), free(TAX)]);
        expect(before.rows.map((r) => `${r.role}:${r.ref}`)).toEqual(['parent:#940101', 'charge:#940102', 'charge:#940103']);
        expect(after.rows.map((r) => `${r.role}:${r.ref}`)).toEqual(['parent:#940101', 'charge:#940102', 'charge:#940103']);
    });

    it('the parent’s charges already linked are in «after» only, before the ones being linked', () => {
        const linked = src(tx(940_105, 'FEE', 940_101), '#940105');
        const {before, after} = linkTrees(BUY, [linked], [free(TAX)]);
        expect(
            before.rows.map((r) => r.ref),
            'before: the separate rows only',
        ).toEqual(['#940101', '#940103']);
        expect(after.rows.map((r) => `${r.role}:${r.ref}`)).toEqual(['parent:#940101', 'charge:#940105', 'charge:#940103']);
    });

    it('no badge but the reference', () => {
        const {before, after} = linkTrees(BUY, [], [free(FEE)]);
        for (const r of [...before.rows, ...after.rows]) expect([r.current, r.saved, r.selected]).toEqual([false, false, false]);
    });
});

describe('deleteBadges', () => {
    const flags = (trees: ReturnType<typeof groupTrees>) => trees.map((tree) => tree.rows.map((r) => [r.ref, r.current, r.selected, r.saved].join('|')));

    it('one parent: «this row» on it, nothing «selected»', () => {
        expect(flags(deleteBadges(groupTrees([BUY], [FEE]), {markSaved: false}))).toEqual([['#940101|true|false|false', '#940102|false|false|false']]);
    });

    it('several parents: «selected» on every parent, «this row» on none', () => {
        expect(flags(deleteBadges(groupTrees([BUY, SELL], [FEE, SELL_FEE]), {markSaved: false}))).toEqual([
            ['#940101|false|true|false', '#940102|false|false|false'],
            ['#940201|false|true|false', '#940202|false|false|false'],
        ]);
    });

    it('markSaved (the Bulk): «already saved» on every row with an id, never on a new one', () => {
        const fresh = src(tx(0, 'TAX', 940_101), 'row 2');
        expect(flags(deleteBadges(groupTrees([BUY], [FEE, fresh]), {markSaved: true}))).toEqual([['#940101|true|false|true', '#940102|false|false|true', 'row 2|false|false|false']]);
    });

    it('without markSaved (the page, the tabs: every row is saved) no «already saved»', () => {
        const rows = deleteBadges(groupTrees([BUY], [FEE, TAX]), {markSaved: false}).flatMap((t) => t.rows);
        expect(rows.every((r) => !r.saved)).toBe(true);
    });
});

// ---------------------------------------------------------------------------------------------------------------
//  66 DLG-4 — the tree of «The link cannot stay» (window 1). `roleBreakTree` puts the parent first and the row the window
//  is about («this row», `current`) right under it, then the other charges; `affected` marks the other end of the link
//  (the parent for a charge, the charges for a parent); «already saved» on every row with an id (the Bulk mixes new and
//  saved rows). A source's `rowKey` (the Bulk's key) comes along, for the tests and the window's handles.
// ---------------------------------------------------------------------------------------------------------------

describe('66 DLG-4: roleBreakTree', () => {
    type Tree = (input: {case: 'charge' | 'parent'; parent?: GroupRowSource | null; self: GroupRowSource; others: GroupRowSource[]}) => GroupRow[];
    const roleBreakTree = (groupRows as unknown as {roleBreakTree?: Tree}).roleBreakTree;
    const flagsOf = (rows: GroupRow[]) => rows.map((r) => `${r.role}:${r.ref}|${r.current ? 'current' : ''}|${r.saved ? 'saved' : ''}|${r.affected ? 'affected' : ''}|${r.rowKey ?? ''}`);
    const NEW_BUY: GroupRowSource = {tx: tx(0, 'BUY'), ref: 'row 1', rowKey: 'op-b'};
    const SELF_FEE: GroupRowSource = {tx: tx(0, 'FEE'), ref: 'row 2'};
    const NEW_TAX: GroupRowSource = {tx: tx(0, 'TAX'), ref: 'row 3', rowKey: 'op-t'};

    it('a charge: the parent (the other end), this row under it, then the sisters', () => {
        expect(roleBreakTree, 'roleBreakTree does not exist').toBeTypeOf('function');
        expect(flagsOf(roleBreakTree!({case: 'charge', parent: NEW_BUY, self: SELF_FEE, others: [NEW_TAX, FEE]}))).toEqual(['parent:row 1|||affected|op-b', 'charge:row 2|current|||', 'charge:row 3||||op-t', 'charge:#940102||saved||']);
    });

    it('a charge under a saved parent: the parent is «already saved»', () => {
        expect(roleBreakTree, 'roleBreakTree does not exist').toBeTypeOf('function');
        expect(flagsOf(roleBreakTree!({case: 'charge', parent: BUY, self: SELF_FEE, others: []}))).toEqual(['parent:#940101||saved|affected|', 'charge:row 2|current|||']);
    });

    it('a parent: this row first, its charges under it are the other end', () => {
        expect(roleBreakTree, 'roleBreakTree does not exist').toBeTypeOf('function');
        expect(flagsOf(roleBreakTree!({case: 'parent', self: {tx: tx(0, 'BUY'), ref: 'row 1'}, others: [NEW_TAX, FEE]}))).toEqual(['parent:row 1|current|||', 'charge:row 3|||affected|op-t', 'charge:#940102||saved|affected|']);
    });

    it('every row has its own key, even two new rows of one type', () => {
        expect(roleBreakTree, 'roleBreakTree does not exist').toBeTypeOf('function');
        const rows = roleBreakTree!({case: 'parent', self: {tx: tx(0, 'BUY'), ref: 'row 1'}, others: [NEW_TAX, {...NEW_TAX, rowKey: 'new-1'}]});
        expect(new Set(rows.map((r) => r.key)).size).toBe(rows.length);
    });
});

// ---------------------------------------------------------------------------------------------------------------
//  66 DLG-5 — the tree of «Unlink a saved transaction?» (window 2). The same order as window 1 (the parent, this row,
//  the other charges; a parent row first when it is this row), but the other end is not fixed by the row's role: what
//  cannot follow the change is named by the caller (`affected` on a source) — a saved charge under a new parent, the
//  saved parent of a new charge, a saved sister.
// ---------------------------------------------------------------------------------------------------------------

describe('66 DLG-5: savedLinksTree', () => {
    type Source = GroupRowSource & {affected?: boolean};
    type Tree = (input: {parent?: Source | null; self: GroupRowSource; others: readonly Source[]}) => GroupRow[];
    const savedLinksTree = (groupRows as unknown as {savedLinksTree?: Tree}).savedLinksTree;
    const flagsOf = (rows: GroupRow[]) => rows.map((r) => `${r.role}:${r.ref}|${r.current ? 'current' : ''}|${r.saved ? 'saved' : ''}|${r.affected ? 'affected' : ''}|${r.rowKey ?? ''}`);
    const SELF_FEE: GroupRowSource = {tx: tx(0, 'FEE'), ref: 'row 2'};
    const NEW_TAX: GroupRowSource = {tx: tx(0, 'TAX'), ref: 'row 3', rowKey: 'op-t'};

    it('this row is the parent: it comes first; the saved charge that stays behind is the other end, the new one follows', () => {
        expect(savedLinksTree, 'savedLinksTree does not exist').toBeTypeOf('function');
        expect(flagsOf(savedLinksTree!({self: {tx: tx(0, 'BUY'), ref: 'row 1'}, others: [{...FEE, affected: true}, NEW_TAX]}))).toEqual(['parent:row 1|current|||', 'charge:#940102||saved|affected|', 'charge:row 3||||op-t']);
    });

    it('a new charge under a saved parent: the parent is the other end, this row under it, then the sisters', () => {
        expect(savedLinksTree, 'savedLinksTree does not exist').toBeTypeOf('function');
        expect(flagsOf(savedLinksTree!({parent: {...BUY, affected: true}, self: SELF_FEE, others: [FEE]}))).toEqual(['parent:#940101||saved|affected|', 'charge:row 2|current|||', 'charge:#940102||saved||']);
    });

    it('a new charge under a new parent: only the saved sister is the other end', () => {
        expect(savedLinksTree, 'savedLinksTree does not exist').toBeTypeOf('function');
        const NEW_BUY: GroupRowSource = {tx: tx(0, 'BUY'), ref: 'row 1', rowKey: 'op-b'};
        expect(flagsOf(savedLinksTree!({parent: NEW_BUY, self: SELF_FEE, others: [{...FEE, affected: true}, NEW_TAX]}))).toEqual(['parent:row 1||||op-b', 'charge:row 2|current|||', 'charge:#940102||saved|affected|', 'charge:row 3||||op-t']);
    });

    it('every row has its own key, even two new rows of one type', () => {
        expect(savedLinksTree, 'savedLinksTree does not exist').toBeTypeOf('function');
        const rows = savedLinksTree!({parent: BUY, self: SELF_FEE, others: [NEW_TAX, {...NEW_TAX, rowKey: 'new-1'}]});
        expect(new Set(rows.map((r) => r.key)).size).toBe(rows.length);
    });
});

// ---------------------------------------------------------------------------------------------------------------
//  66 DLG-6 — «Unlink the charges» (panel 5): one tree per parent with ALL its charges (the ones read, `siblings`), the
//  charges being unlinked «selected», none on the ones that stay. A chosen charge the read did not return still sits
//  under its parent. With no parent (the read failed) the chosen charges alone, one list, each «selected».
// ---------------------------------------------------------------------------------------------------------------

describe('66 DLG-6: unlinkTrees', () => {
    type Trees = (parents: readonly GroupRowSource[], siblings: readonly GroupRowSource[], chosen: readonly GroupRowSource[]) => ReturnType<typeof groupTrees>;
    const unlinkTrees = (groupRows as unknown as {unlinkTrees?: Trees}).unlinkTrees;
    const flags = (trees: ReturnType<typeof groupTrees>) => trees.map((tree) => tree.rows.map((r) => `${r.role}:${r.ref}${r.selected ? ' selected' : ''}${r.current ? ' current' : ''}${r.saved ? ' saved' : ''}`));
    const SELL_TAX = src(tx(940_203, 'TAX', 940_201), '#940203');

    it('one parent: all its charges, only the chosen one «selected»', () => {
        expect(unlinkTrees, 'unlinkTrees does not exist').toBeTypeOf('function');
        expect(flags(unlinkTrees!([BUY], [FEE, TAX], [TAX]))).toEqual([['parent:#940101', 'charge:#940102', 'charge:#940103 selected']]);
    });

    it('two parents: one tree each, the chosen charges «selected» under their own parent', () => {
        expect(unlinkTrees, 'unlinkTrees does not exist').toBeTypeOf('function');
        expect(flags(unlinkTrees!([BUY, SELL], [FEE, TAX, SELL_FEE, SELL_TAX], [SELL_TAX, FEE]))).toEqual([
            ['parent:#940101', 'charge:#940102 selected', 'charge:#940103'],
            ['parent:#940201', 'charge:#940202', 'charge:#940203 selected'],
        ]);
    });

    it('a chosen charge the read did not return still sits under its parent, once', () => {
        expect(unlinkTrees, 'unlinkTrees does not exist').toBeTypeOf('function');
        expect(flags(unlinkTrees!([BUY], [FEE], [TAX, FEE]))).toEqual([['parent:#940101', 'charge:#940102 selected', 'charge:#940103 selected']]);
    });

    it('a parent missing from the read: its chosen charge alone, «selected», with none of its unchosen sisters', () => {
        expect(unlinkTrees, 'unlinkTrees does not exist').toBeTypeOf('function');
        expect(flags(unlinkTrees!([BUY], [FEE, TAX, SELL_FEE, SELL_TAX], [TAX, SELL_TAX]))).toEqual([['parent:#940101', 'charge:#940102', 'charge:#940103 selected'], ['charge:#940203 selected']]);
    });

    it('no parent (the read failed): the chosen charges alone, one list, each «selected»', () => {
        expect(unlinkTrees, 'unlinkTrees does not exist').toBeTypeOf('function');
        expect(flags(unlinkTrees!([], [], [TAX, SELL_FEE]))).toEqual([['charge:#940103 selected', 'charge:#940202 selected']]);
    });
});
