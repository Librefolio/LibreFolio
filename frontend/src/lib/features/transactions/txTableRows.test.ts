/**
 * The rows of the transactions table and their pages (`txTableRows.ts`), as pure functions.
 *
 * Two parts:
 *
 *  1. CHARACTERIZATION of `paginateRows` as it was moved out of `TransactionsTable.svelte`: flat mode slices at a fixed
 *     size; grouped mode closes a page only before a row that does not follow the previous one, so the receiver half of
 *     a pair overflows a full page (N+1) and nothing is pushed to the next page. These are green before lot F5 and must
 *     stay green after it.
 *
 *  2. Lot F5 (project 66, linked charges — contract `66-F5-contract.md` §2): `foldCharges(rows, {folded, expandedIds,
 *     passes})` folds a parent's FEE/TAX (`parent_transaction_id`) under it, and `paginateRows` keeps an open group on
 *     one page as it keeps a pair.
 *     Lot TL-19 (developer decision, 02/12/2026): in grouped mode a charge shown under its open parent takes no room —
 *     the page size counts only the rows that open a page, so opening or closing a parent never moves a row to another
 *     page. Pairs keep their rule (the receiver stays with its giver). The decision names grouped mode only: the flat
 *     branch (`paginateFlat`, shared with the Bulk's grid, also used while the charges fold under a filter that is not
 *     on the type) keeps its characterization below until that is settled.
 *
 * The module is imported as a namespace, so a function that does not exist yet fails its own tests and not the
 * characterization ones in the same file.
 */
import {describe, expect, it} from 'vitest';
import * as txRows from './txTableRows';
import type {DisplayRow} from './txTableRows';
import type {TXReadItem} from './types';

// ---------------------------------------------------------------------------
// Builders
// ---------------------------------------------------------------------------

const BROKER_ID = 7;

function tx(id: number, type: string, extra: Partial<TXReadItem> = {}): TXReadItem {
    return {
        id,
        broker_id: BROKER_ID,
        asset_id: null,
        type,
        date: '2026-05-01',
        quantity: '0',
        cash: {code: 'EUR', amount: '-1.00'},
        related_transaction_id: null,
        parent_transaction_id: null,
        asset_event_id: null,
        tags: [],
        description: null,
        ...extra,
    } as TXReadItem;
}

/** A display row with the F5 fields at their defaults (what the pair-building pass produces). */
function row(t: TXReadItem, extra: Partial<DisplayRow> = {}): DisplayRow {
    return {
        tx: t,
        isGhost: false,
        isReceiver: false,
        pairAnchorId: null,
        sortIndex: t.id,
        chargeCount: 0,
        chargeOfId: null,
        isChargeRow: false,
        followTx: null,
        ...extra,
    } as DisplayRow;
}

/** A standalone row of type `type`. */
function standalone(id: number, type = 'DEPOSIT'): DisplayRow {
    return row(tx(id, type));
}

/** A linked pair: giver then receiver, both anchored on the giver. */
function pair(giverId: number, receiverId: number): [DisplayRow, DisplayRow] {
    const g = tx(giverId, 'FX_CONVERSION', {related_transaction_id: receiverId, cash: {code: 'EUR', amount: '-100.00'}});
    const r = tx(receiverId, 'FX_CONVERSION', {related_transaction_id: giverId, cash: {code: 'USD', amount: '109.00'}});
    return [row(g, {pairAnchorId: giverId}), row(r, {isReceiver: true, pairAnchorId: giverId})];
}

/** A charge (FEE or TAX) linked to `parentId`. */
function charge(id: number, parentId: number, type: 'FEE' | 'TAX' = 'FEE'): DisplayRow {
    return row(tx(id, type, {parent_transaction_id: parentId, cash: {code: 'EUR', amount: '-2.00'}}));
}

function ids(rows: DisplayRow[]): number[] {
    return rows.map((d) => d.tx.id);
}

function pageIds(pages: DisplayRow[][]): number[][] {
    return pages.map(ids);
}

// ---------------------------------------------------------------------------
// 0. Characterization of the display rows, as they were moved out of `TransactionsTable.svelte`
// ---------------------------------------------------------------------------

describe('buildDisplayRows (characterization)', () => {
    const leg = (id: number, partnerId: number, amount: string) => tx(id, 'FX_CONVERSION', {related_transaction_id: partnerId, cash: {code: 'EUR', amount}});
    const receiver = leg(12, 11, '109.00');
    const giver = leg(11, 12, '-100.00');
    const lone = tx(1, 'DEPOSIT', {cash: {code: 'EUR', amount: '5.00'}});

    const shape = (rows: DisplayRow[]) => rows.map((d) => [d.tx.id, d.isGhost, d.isReceiver, d.pairAnchorId]);
    const build = (mainRows: TXReadItem[], partnerRows: TXReadItem[], grouped: boolean) => txRows.buildDisplayRows(mainRows, txRows.partnerLookupOf(mainRows, partnerRows), grouped);

    it('grouped: the giver above its receiver, whichever comes first in the list', () => {
        expect(shape(build([receiver, lone, giver], [], true))).toEqual([
            [11, false, false, 11],
            [12, false, true, 11],
            [1, false, false, null],
        ]);
    });

    it('grouped: a partner outside the list is shown as a ghost', () => {
        expect(shape(build([receiver], [giver], true))).toEqual([
            [11, true, false, 11],
            [12, false, true, 11],
        ]);
    });

    it('flat: the pair stays adjacent, each anchored on its partner; no ghost is made up', () => {
        expect(shape(build([receiver, lone, giver], [], false))).toEqual([
            [11, false, false, 12],
            [12, false, true, 11],
            [1, false, false, null],
        ]);
        expect(shape(build([receiver], [giver], false))).toEqual([[12, false, true, 11]]);
    });
});

// ---------------------------------------------------------------------------
// 1. Characterization of paginateRows (green before F5)
// ---------------------------------------------------------------------------

describe('paginateRows — flat mode (characterization)', () => {
    const rows = [1, 2, 3, 4, 5].map((id) => standalone(id));

    it('slices at a fixed size, the last page holding the rest', () => {
        expect(pageIds(txRows.paginateRows(rows, 2, false))).toEqual([[1, 2], [3, 4], [5]]);
    });

    it('a pair is two independent rows: the receiver goes to the next page when the page is full', () => {
        const [g, r] = pair(11, 12);
        expect(pageIds(txRows.paginateRows([standalone(1), g, r, standalone(2)], 2, false))).toEqual([
            [1, 11],
            [12, 2],
        ]);
    });

    it('pageSize 0 or below is one page with every row', () => {
        expect(pageIds(txRows.paginateRows(rows, 0, false))).toEqual([[1, 2, 3, 4, 5]]);
        expect(pageIds(txRows.paginateRows(rows, -1, false))).toEqual([[1, 2, 3, 4, 5]]);
    });

    it('«all» (999999) is one page', () => {
        expect(pageIds(txRows.paginateRows(rows, 999999, false))).toEqual([[1, 2, 3, 4, 5]]);
    });

    it('no rows is one empty page', () => {
        expect(txRows.paginateRows([], 10, false)).toEqual([[]]);
        expect(txRows.paginateRows([], 0, false)).toEqual([[]]);
    });
});

describe('paginateRows — grouped mode (characterization)', () => {
    it('standalone rows slice at the page size', () => {
        const rows = [1, 2, 3, 4, 5].map((id) => standalone(id));
        expect(pageIds(txRows.paginateRows(rows, 2, true))).toEqual([[1, 2], [3, 4], [5]]);
    });

    it('a receiver arriving on a full page overflows it (N+1): nothing is pushed to the next page', () => {
        const [g, r] = pair(11, 12);
        // Page 1 is full after [1, 11]; the receiver 12 still joins it.
        expect(pageIds(txRows.paginateRows([standalone(1), g, r, standalone(2)], 2, true))).toEqual([[1, 11, 12], [2]]);
    });

    it('a giver arriving on a full page opens the next one, its receiver follows it there', () => {
        const [g, r] = pair(11, 12);
        expect(pageIds(txRows.paginateRows([standalone(1), standalone(2), g, r, standalone(3)], 2, true))).toEqual([[1, 2], [11, 12], [3]]);
    });

    it('a pair that fits stays where it is', () => {
        const [g, r] = pair(11, 12);
        expect(pageIds(txRows.paginateRows([g, r, standalone(1), standalone(2)], 2, true))).toEqual([
            [11, 12],
            [1, 2],
        ]);
    });

    it('«all» (999999) is one page', () => {
        const [g, r] = pair(11, 12);
        expect(pageIds(txRows.paginateRows([standalone(1), g, r, standalone(2)], 999999, true))).toEqual([[1, 11, 12, 2]]);
    });

    it('no rows is one empty page', () => {
        expect(txRows.paginateRows([], 10, true)).toEqual([[]]);
    });
});

// ---------------------------------------------------------------------------
// 2. Lot F5 — foldCharges
// ---------------------------------------------------------------------------

type FoldOptions = {folded: boolean; expandedIds: Set<number>; passes: (row: DisplayRow) => boolean};
type FoldCharges = (rows: DisplayRow[], options: FoldOptions) => DisplayRow[];

/** The function under test, or a clear failure naming it when it does not exist yet. */
function foldCharges(rows: DisplayRow[], options: FoldOptions): DisplayRow[] {
    const fn = (txRows as unknown as {foldCharges?: FoldCharges}).foldCharges;
    expect(fn, 'txTableRows exports foldCharges').toBeTypeOf('function');
    return fn!(rows, options);
}

const ALL = () => true;

/**
 * The fixture: a BUY (100) with a FEE (101) and a TAX (102), listed in the order the backend might give them — a charge
 * before its parent — around an unrelated DEPOSIT (200) and a pair (300/301).
 */
function fixture() {
    const buy = row(tx(100, 'BUY', {quantity: '10', cash: {code: 'EUR', amount: '-100.00'}}));
    const fee = charge(101, 100, 'FEE');
    const tax = charge(102, 100, 'TAX');
    const deposit = standalone(200);
    const [giver, receiver] = pair(300, 301);
    // Order: FEE, BUY, DEPOSIT, TAX, giver, receiver.
    const rows = [fee, buy, deposit, tax, giver, receiver];
    return {buy, fee, tax, deposit, giver, receiver, rows};
}

function byId(rows: DisplayRow[], id: number): DisplayRow {
    const found = rows.find((d) => d.tx.id === id);
    if (!found) throw new Error(`row ${id} not in [${ids(rows).join(', ')}]`);
    return found;
}

describe('foldCharges — folded, nothing open', () => {
    it('hides the charges and gives their parent the count', () => {
        const {rows} = fixture();

        const out = foldCharges(rows, {folded: true, expandedIds: new Set(), passes: ALL});

        expect(ids(out)).toEqual([100, 200, 300, 301]);
        expect(byId(out, 100)).toMatchObject({chargeCount: 2, chargeOfId: null, isChargeRow: false, followTx: null});
        expect(byId(out, 200)).toMatchObject({chargeCount: 0, chargeOfId: null, isChargeRow: false});
    });

    it('leaves a pair as it is', () => {
        const {rows} = fixture();

        const out = foldCharges(rows, {folded: true, expandedIds: new Set(), passes: ALL});

        expect(byId(out, 300)).toMatchObject({isReceiver: false, pairAnchorId: 300, isGhost: false, chargeCount: 0, isChargeRow: false, chargeOfId: null});
        expect(byId(out, 301)).toMatchObject({isReceiver: true, pairAnchorId: 300, isGhost: false, chargeCount: 0, isChargeRow: false, chargeOfId: null});
    });
});

describe('foldCharges — folded, the parent open', () => {
    it('emits the charges right after the parent, in list order, each pointing at it', () => {
        const {rows, buy} = fixture();

        const out = foldCharges(rows, {folded: true, expandedIds: new Set([100]), passes: ALL});

        expect(ids(out)).toEqual([100, 101, 102, 200, 300, 301]);
        expect(byId(out, 100)).toMatchObject({chargeCount: 2, chargeOfId: null, isChargeRow: false});
        for (const id of [101, 102]) {
            const d = byId(out, id);
            expect(d, `charge ${id}`).toMatchObject({chargeOfId: 100, isChargeRow: true, chargeCount: 0});
            expect(d.followTx, `charge ${id} follows its parent`).toBe(buy.tx);
        }
    });

    it('opening another id changes nothing', () => {
        const {rows} = fixture();

        const out = foldCharges(rows, {folded: true, expandedIds: new Set([200, 999]), passes: ALL});

        expect(ids(out)).toEqual([100, 200, 300, 301]);
    });
});

describe('foldCharges — folded, with a filter that is not on the type', () => {
    it('a parent that passes keeps its charges under it, even a charge that does not pass', () => {
        const {rows} = fixture();
        // The filter keeps the BUY and the TAX, not the FEE: the FEE follows its parent all the same.
        const passes = (d: DisplayRow) => d.tx.id !== 101;

        const closed = foldCharges(rows, {folded: true, expandedIds: new Set(), passes});
        expect(ids(closed)).toEqual([100, 200, 300, 301]);
        expect(byId(closed, 100).chargeCount).toBe(2);

        const open = foldCharges(rows, {folded: true, expandedIds: new Set([100]), passes});
        expect(ids(open)).toEqual([100, 101, 102, 200, 300, 301]);
        expect(byId(open, 101)).toMatchObject({chargeOfId: 100, isChargeRow: true});
    });

    it('a parent that does not pass hides itself; its charge that passes is a row of its own', () => {
        const {rows} = fixture();
        // The filter drops the BUY, keeps the FEE, drops the TAX.
        const passes = (d: DisplayRow) => d.tx.id !== 100 && d.tx.id !== 102;

        const out = foldCharges(rows, {folded: true, expandedIds: new Set([100]), passes});

        expect(ids(out)).toEqual([101, 200, 300, 301]);
        expect(byId(out, 101)).toMatchObject({chargeOfId: null, isChargeRow: true, followTx: null, chargeCount: 0});
    });

    it('rows that do not pass are not emitted', () => {
        const {rows} = fixture();
        const passes = (d: DisplayRow) => d.tx.id === 200;

        const out = foldCharges(rows, {folded: true, expandedIds: new Set([100]), passes});

        expect(ids(out)).toEqual([200]);
    });
});

describe('foldCharges — folded, a charge whose parent is not in the list', () => {
    it('is a row of its own', () => {
        const orphan = charge(401, 999, 'TAX');
        const deposit = standalone(200);

        const out = foldCharges([orphan, deposit], {folded: true, expandedIds: new Set([999]), passes: ALL});

        expect(ids(out)).toEqual([401, 200]);
        expect(byId(out, 401)).toMatchObject({chargeOfId: null, isChargeRow: true, followTx: null});
    });
});

describe('foldCharges — flat (not folded): annotate only', () => {
    it('keeps every row and the order, marks the charges and counts on the parent', () => {
        const {rows} = fixture();

        const out = foldCharges(rows, {folded: false, expandedIds: new Set(), passes: ALL});

        expect(ids(out)).toEqual([101, 100, 200, 102, 300, 301]);
        expect(byId(out, 100)).toMatchObject({chargeCount: 2, isChargeRow: false, chargeOfId: null});
        expect(byId(out, 101)).toMatchObject({isChargeRow: true, chargeOfId: null, followTx: null, chargeCount: 0});
        expect(byId(out, 102)).toMatchObject({isChargeRow: true, chargeOfId: null, followTx: null, chargeCount: 0});
        expect(byId(out, 200)).toMatchObject({isChargeRow: false, chargeCount: 0});
        expect(byId(out, 301)).toMatchObject({isReceiver: true, pairAnchorId: 300, isChargeRow: false});
    });

    it('an open parent changes nothing: no row moves, none is repeated', () => {
        const {rows} = fixture();

        const out = foldCharges(rows, {folded: false, expandedIds: new Set([100]), passes: ALL});

        expect(ids(out)).toEqual([101, 100, 200, 102, 300, 301]);
    });

    it("the predicate is not applied: filtering is DataTable's in flat mode", () => {
        const {rows} = fixture();

        const out = foldCharges(rows, {folded: false, expandedIds: new Set(), passes: () => false});

        expect(ids(out)).toEqual([101, 100, 200, 102, 300, 301]);
    });
});

// ---------------------------------------------------------------------------
// 2. Lot F5 — paginateRows with an open group
// ---------------------------------------------------------------------------

describe('paginateRows — grouped mode with an open parent', () => {
    it('a charge under its parent never starts a page: it stays with its group', () => {
        const parent = row(tx(100, 'BUY'), {chargeCount: 2});
        const fee = charge(101, 100, 'FEE');
        const tax = charge(102, 100, 'TAX');
        const under = [row(fee.tx, {isChargeRow: true, chargeOfId: 100, followTx: parent.tx}), row(tax.tx, {isChargeRow: true, chargeOfId: 100, followTx: parent.tx})];

        const pages = txRows.paginateRows([standalone(1), parent, ...under, standalone(2)], 2, true);

        expect(pageIds(pages)).toEqual([[1, 100, 101, 102], [2]]);
    });

    // TL-19: rewritten. It pinned the F5 rule (the charge took a place, so 3 went to a third page); now the charge takes
    // no room and the page of the parent still has a place for 3.
    it('a parent arriving on a full page takes its open charges to the next one, which they do not fill (TL-19)', () => {
        const parent = row(tx(100, 'BUY'), {chargeCount: 1});
        const under = row(tx(101, 'FEE', {parent_transaction_id: 100}), {isChargeRow: true, chargeOfId: 100, followTx: parent.tx});

        const pages = txRows.paginateRows([standalone(1), standalone(2), parent, under, standalone(3)], 2, true);

        expect(pageIds(pages)).toEqual([
            [1, 2],
            [100, 101, 3],
        ]);
    });

    it('a charge standing on its own (no parent shown) is an ordinary row: it starts a page like any other', () => {
        const lone = row(tx(101, 'FEE', {parent_transaction_id: 100}), {isChargeRow: true, chargeOfId: null});

        const pages = txRows.paginateRows([standalone(1), standalone(2), lone, standalone(3)], 2, true);

        expect(pageIds(pages)).toEqual([
            [1, 2],
            [101, 3],
        ]);
    });
});

// ---------------------------------------------------------------------------
// 2b. Lot 66 TL-19 — grouped mode: an open charge takes no room on its page
// ---------------------------------------------------------------------------

/** An open charge of `parentId`, as `foldCharges` emits it under its open parent. */
function under(id: number, parent: DisplayRow, type: 'FEE' | 'TAX' = 'FEE'): DisplayRow {
    return row(tx(id, type, {parent_transaction_id: parent.tx.id}), {isChargeRow: true, chargeOfId: parent.tx.id, followTx: parent.tx});
}

/** The rows that open a page (what the page size counts), page by page. */
function openerIds(pages: DisplayRow[][]): number[][] {
    return pages.map((page) => ids(page.filter((d) => d.chargeOfId == null)));
}

describe('paginateRows — grouped mode, open charges take no room (TL-19)', () => {
    it('rows after an open group stay on its page while the page has room for them', () => {
        const parent = row(tx(100, 'BUY'), {chargeCount: 2});

        const pages = txRows.paginateRows([parent, under(101, parent), under(102, parent, 'TAX'), standalone(1), standalone(2)], 2, true);

        // Page size 2 counts the BUY and 1; the two charges ride along. F5 sent 1 to page 2.
        expect(pageIds(pages)).toEqual([[100, 101, 102, 1], [2]]);
    });

    it('a page of N holds N rows that open a page, whatever the number of open charges among them', () => {
        const parents = [100, 200, 300].map((id) => row(tx(id, 'BUY'), {chargeCount: 3}));
        const rows = parents.flatMap((p) => [p, under(p.tx.id + 1, p), under(p.tx.id + 2, p, 'TAX'), under(p.tx.id + 3, p)]);

        const pages = txRows.paginateRows([...rows, standalone(1)], 3, true);

        expect(openerIds(pages)).toEqual([[100, 200, 300], [1]]);
        expect(pages[0]).toHaveLength(12);
    });

    it('a pair after an open group keeps its rule: the receiver stays with its giver, the charges take no room', () => {
        const parent = row(tx(100, 'BUY'), {chargeCount: 1});
        const [g, r] = pair(11, 12);

        // Size 2: the BUY and the giver fill the page (the FEE takes no room); the receiver follows its giver (N+1).
        const pages = txRows.paginateRows([parent, under(101, parent), g, r, standalone(1)], 2, true);

        expect(pageIds(pages)).toEqual([[100, 101, 11, 12], [1]]);
    });

    /**
     * The invariant behind the rule: the same list, folded with every parent closed and with every parent open, gives the
     * same number of pages and the same rows opening each page. A list with parents of 0–3 charges, pairs, a lone charge
     * and plain rows, at every page size.
     */
    it.each([1, 2, 3, 4, 5, 7, 999999])('page size %s: opening every parent moves no row and adds no page', (size) => {
        const p1 = tx(100, 'BUY');
        const p2 = tx(200, 'SELL');
        const p3 = tx(300, 'BUY');
        const charges = [
            tx(101, 'FEE', {parent_transaction_id: 100}),
            tx(102, 'TAX', {parent_transaction_id: 100}),
            tx(201, 'FEE', {parent_transaction_id: 200}),
            tx(301, 'FEE', {parent_transaction_id: 300}),
            tx(302, 'TAX', {parent_transaction_id: 300}),
            tx(303, 'FEE', {parent_transaction_id: 300}),
        ];
        const lone = tx(901, 'FEE', {parent_transaction_id: 999});
        const [g1, r1] = pair(11, 12);
        const [g2, r2] = pair(21, 22);
        const listed: DisplayRow[] = [row(p1), standalone(1), g1, r1, row(charges[0]), row(charges[1]), row(p2), row(charges[2]), standalone(2), row(lone), row(p3), g2, r2, ...charges.slice(3).map((c) => row(c)), standalone(3), standalone(4)];
        const fold = (expandedIds: ReadonlySet<number>) => txRows.foldCharges(listed, {folded: true, expandedIds, passes: () => true});

        const closed = txRows.paginateRows(fold(new Set()), size, true);
        const open = txRows.paginateRows(fold(new Set([100, 200, 300])), size, true);

        // Barrier: the open fold really shows the six charges, under their parents.
        expect(open.flat().filter((d) => d.chargeOfId != null)).toHaveLength(6);
        expect(open.length, 'the number of pages').toBe(closed.length);
        expect(openerIds(open), 'the rows opening each page').toEqual(openerIds(closed));
    });

    it('opening one parent moves no row of a later page', () => {
        const parent = row(tx(100, 'BUY'));
        const listed = [parent, row(tx(101, 'FEE', {parent_transaction_id: 100})), row(tx(102, 'TAX', {parent_transaction_id: 100})), standalone(1), standalone(2), standalone(3), standalone(4)];
        const fold = (expandedIds: ReadonlySet<number>) => txRows.foldCharges(listed, {folded: true, expandedIds, passes: () => true});

        const closed = txRows.paginateRows(fold(new Set()), 2, true);
        const open = txRows.paginateRows(fold(new Set([100])), 2, true);

        expect(pageIds(closed)).toEqual([[100, 1], [2, 3], [4]]);
        // F5 gave [[100, 101, 102], [1, 2], [3, 4]]: every later row moved one place.
        expect(pageIds(open)).toEqual([[100, 101, 102, 1], [2, 3], [4]]);
    });
});

// ---------------------------------------------------------------------------
// 3. Lot 66 F7-c1 — the flat branch is `paginateFlat` (one implementation, D2; contract 66-F7 §14.4)
// ---------------------------------------------------------------------------

describe('paginateRows — flat mode with an open parent (characterization, green before F7-c1)', () => {
    it('a charge under its open parent at the page boundary overflows the full page', () => {
        const parent = row(tx(100, 'BUY'), {chargeCount: 2});
        const under = [101, 102].map((id) => row(tx(id, 'FEE', {parent_transaction_id: 100}), {isChargeRow: true, chargeOfId: 100, followTx: parent.tx}));

        expect(pageIds(txRows.paginateRows([standalone(1), parent, ...under, standalone(2)], 2, false))).toEqual([[1, 100, 101, 102], [2]]);
    });

    it('a parent arriving on a full page starts the next one with its open charges, which take no room there (TL-19)', () => {
        const parent = row(tx(100, 'BUY'), {chargeCount: 1});
        const under = row(tx(101, 'FEE', {parent_transaction_id: 100}), {isChargeRow: true, chargeOfId: 100, followTx: parent.tx});

        expect(pageIds(txRows.paginateRows([standalone(1), standalone(2), parent, under, standalone(3)], 2, false))).toEqual([
            [1, 2],
            [100, 101, 3],
        ]);
    });
});

type PaginateFlat = <R>(rows: readonly R[], pageSize: number, opensPage: (row: R) => boolean, fill?: 'rows' | 'openers') => R[][];

describe("paginateRows — flat mode is paginateFlat(rows, size, r => r.chargeOfId == null, 'openers')", () => {
    /** `paginateFlat` from the table's own module, where the component can import it without reaching into `features`. */
    async function paginateFlat(): Promise<PaginateFlat> {
        const mod = (await import('$lib/components/table/dataTableLogic')) as unknown as {paginateFlat?: PaginateFlat};
        expect(mod.paginateFlat, 'components/table/dataTableLogic exports paginateFlat').toBeTypeOf('function');
        return mod.paginateFlat!;
    }

    /** Every shape the flat branch meets: plain rows, a pair (two independent rows in flat mode), open groups at every
     *  position, a lone charge, a group first in the list. */
    function shapes(): DisplayRow[][] {
        const parent = row(tx(100, 'BUY'), {chargeCount: 2});
        const under = [101, 102].map((id) => row(tx(id, 'TAX', {parent_transaction_id: 100}), {isChargeRow: true, chargeOfId: 100, followTx: parent.tx}));
        const lone = row(tx(201, 'FEE', {parent_transaction_id: 200}), {isChargeRow: true, chargeOfId: null});
        const [g, r] = pair(11, 12);
        return [
            [],
            [1, 2, 3, 4, 5].map((id) => standalone(id)),
            [standalone(1), g, r, standalone(2)],
            [standalone(1), parent, ...under, standalone(2)],
            [standalone(1), standalone(2), parent, ...under, standalone(3)],
            [parent, ...under, standalone(1), standalone(2), standalone(3)],
            [standalone(1), lone, standalone(2), parent, ...under],
        ];
    }

    it.each([1, 2, 3, 5, 0, -1, 999999])('page size %s: identical pages, row for row', async (size) => {
        const flat = await paginateFlat();
        for (const rows of shapes()) {
            const viaRows = txRows.paginateRows(rows, size, false);
            const viaFlat = flat(rows, size, (d: DisplayRow) => d.chargeOfId == null, 'openers');
            expect(pageIds(viaFlat), `rows ${JSON.stringify(ids(rows))}`).toEqual(pageIds(viaRows));
        }
    });

    it("paginateFlat's default (the Bulk's grid) still fills a page with every row: an open group overflows it (TL-19)", async () => {
        const flat = await paginateFlat();
        const parent = row(tx(100, 'BUY'), {chargeCount: 1});
        const under = row(tx(101, 'FEE', {parent_transaction_id: 100}), {isChargeRow: true, chargeOfId: 100, followTx: parent.tx});
        const rows = [standalone(1), standalone(2), parent, under, standalone(3)];
        expect(pageIds(flat(rows, 2, (d: DisplayRow) => d.chargeOfId == null))).toEqual([[1, 2], [100, 101], [3]]);
    });
});
