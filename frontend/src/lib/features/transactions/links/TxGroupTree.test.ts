// @vitest-environment jsdom
/**
 * TxGroupTree — one tree of «The group» (lane 66, DLG-1). Component test (Vitest + jsdom).
 *
 * `rows` (from `txGroupRows`) draws one `tx-group-tree` (`data-part` when given) with one `tx-group-row` per row:
 * `data-tx-id` for a saved row (id > 0) or `data-row-ref` (its reference) for a new one, `data-role`, and `data-current`,
 * `data-saved`, `data-selected` only when that badge is shown. Each row has two zones: the data (the type's logo, its
 * name, the amount signed and masked as a personal figure) and the badges (the reference first). A charge sits under its
 * parent with «↳» (`data-indent`); `flat` draws every row at the same level (the rows apart of «Link», before).
 *
 * The type names and badges come from the catalogue: nothing here asserts a translated string; the amount is compared
 * with the formatter the contract names.
 */
import {afterEach, beforeAll, describe, expect, it} from 'vitest';
import {cleanup, render, screen, setupI18n, within} from '$test/component';
import {formatCurrencyAmountPlain} from '$lib/utils/currency/currencyFormat';
import type {TXReadItem} from '../types';
import {deleteBadges, groupTrees, type GroupRow} from './txGroupRows';
import TxGroupTree from './TxGroupTree.svelte';

const base = {broker_id: 1, asset_id: 2, date: '2026-05-10', tags: [], description: null, related_transaction_id: null, quantity: '0'};
const tx = (id: number, type: string, amount: string | null, parent: number | null = null): TXReadItem => ({...base, id, type, cash: amount === null ? null : {code: 'EUR', amount}, parent_transaction_id: parent}) as TXReadItem;

const BUY = tx(950_101, 'BUY', '-1250.00');
const FEE = tx(950_102, 'FEE', '-2.95', BUY.id);
const NEW_TAX = tx(0, 'TAX', '-1.20', BUY.id);

beforeAll(async () => {
    await setupI18n();
});

afterEach(() => cleanup());

function rowsOf(markSaved = true): GroupRow[] {
    const [tree] = deleteBadges(
        groupTrees(
            [{tx: BUY, ref: '#950101'}],
            [
                {tx: FEE, ref: '#950102'},
                {tx: NEW_TAX, ref: 'R-2'},
            ],
        ),
        {markSaved},
    );
    return tree.rows;
}

const rowEls = () => Array.from(screen.getByTestId('tx-group-tree').querySelectorAll<HTMLElement>('[data-testid="tx-group-row"]'));

describe('66 DLG-4: the window 1 handles', () => {
    const one = (over: Partial<GroupRow>): GroupRow[] => [{tx: NEW_TAX, ref: 'R-2', key: 'k', role: 'charge', current: false, saved: false, selected: false, ...over} as GroupRow];

    it('`affected` → data-affected; a source key → data-row-key; neither when absent', () => {
        render(TxGroupTree, {rows: one({affected: true, rowKey: 'op-n-tax'} as Partial<GroupRow>)});
        const [row] = rowEls();
        expect(row, '66 DLG-4: no data-affected').toHaveAttribute('data-affected', 'true');
        expect(row).toHaveAttribute('data-row-key', 'op-n-tax');
        cleanup();
        render(TxGroupTree, {rows: one({})});
        expect(rowEls()[0].hasAttribute('data-affected')).toBe(false);
        expect(rowEls()[0].hasAttribute('data-row-key')).toBe(false);
    });

    it('a parent never read (no type, no amount): no logo, no type name, no catalogue key, the dash for the amount', () => {
        render(TxGroupTree, {rows: one({tx: tx(950_110, '', null), ref: '#950110', role: 'parent'})});
        const [row] = rowEls();
        expect(within(row).queryByTestId('tx-group-type-icon')).toBeNull();
        expect(within(row).getByTestId('tx-group-type').textContent?.trim(), 'no type name').toBe('');
        expect(row.textContent, 'no catalogue key').not.toMatch(/transactions\.types/);
        expect(within(row).getByTestId('tx-group-badge')).toHaveTextContent('#950110');
    });
});

describe('TxGroupTree', () => {
    it('one row per transaction, in order, saved rows by data-tx-id and a new one by data-row-ref', () => {
        render(TxGroupTree, {rows: rowsOf()});
        const rows = rowEls();
        expect(rows).toHaveLength(3);
        expect(rows.map((r) => r.getAttribute('data-tx-id'))).toEqual([String(BUY.id), String(FEE.id), null]);
        expect(rows[2].getAttribute('data-row-ref')).toBe('R-2');
        expect(rows[0].hasAttribute('data-row-ref'), 'a saved row is named by its id').toBe(false);
        expect(rows.map((r) => r.getAttribute('data-role'))).toEqual(['parent', 'charge', 'charge']);
    });

    it('publishes the part it is given', () => {
        render(TxGroupTree, {rows: rowsOf(), part: 'after'});
        expect(screen.getByTestId('tx-group-tree')).toHaveAttribute('data-part', 'after');
    });

    it('the badges: data-current on the parent, data-saved on the saved rows only, each attribute only when its badge shows', () => {
        render(TxGroupTree, {rows: rowsOf()});
        const [parent, fee, tax] = rowEls();
        expect(parent).toHaveAttribute('data-current', 'true');
        expect(parent).toHaveAttribute('data-saved', 'true');
        expect(fee.hasAttribute('data-current')).toBe(false);
        expect(fee).toHaveAttribute('data-saved', 'true');
        expect(tax.hasAttribute('data-saved'), 'a new row is not «already saved»').toBe(false);
        expect([parent, fee, tax].some((r) => r.hasAttribute('data-selected'))).toBe(false);
        // Each badge is a chip in the badge zone, after the reference.
        expect(
            within(parent)
                .getAllByTestId('tx-group-badge')
                .map((b) => b.getAttribute('data-badge')),
        ).toEqual(['ref', 'current', 'saved']);
        expect(
            within(tax)
                .getAllByTestId('tx-group-badge')
                .map((b) => b.getAttribute('data-badge')),
        ).toEqual(['ref']);
        expect(within(tax).getByTestId('tx-group-badge').textContent?.trim()).toBe('R-2');
    });

    it('without markSaved no row shows «already saved»', () => {
        render(TxGroupTree, {rows: rowsOf(false)});
        expect(rowEls().some((r) => r.hasAttribute('data-saved'))).toBe(false);
    });

    it('the amount: signed and formatted as a personal figure; no cash reads «—»', () => {
        const noCash = tx(950_103, 'ADJUSTMENT', null);
        render(TxGroupTree, {rows: [...rowsOf(), {key: 'x', tx: noCash, ref: '#950103', role: 'parent', current: false, saved: false, selected: false}]});
        const amounts = rowEls().map((r) => within(r).getByTestId('tx-group-amount').textContent?.trim());
        expect(amounts[0]).toBe(formatCurrencyAmountPlain(-1250, 'EUR', {showSign: true, sensitivity: 'personal'}));
        expect(amounts[1]).toBe(formatCurrencyAmountPlain(-2.95, 'EUR', {showSign: true, sensitivity: 'personal'}));
        expect(amounts[0]?.startsWith('-'), 'the sign is shown').toBe(true);
        expect(amounts[3]).toBe('—');
    });

    it('the type: its logo and its name from the catalogue, never the raw code', () => {
        render(TxGroupTree, {rows: rowsOf()});
        const [parent] = rowEls();
        expect(within(parent).getByTestId('tx-group-type-icon').getAttribute('src') ?? '').not.toBe('');
        const name = within(parent).getByTestId('tx-group-type').textContent?.trim() ?? '';
        expect(name).not.toBe('');
        expect(name).not.toBe('BUY');
        expect(name).not.toBe('transactions.types.BUY');
    });

    it('a charge sits under its parent (data-indent); flat draws every row at the same level', () => {
        render(TxGroupTree, {rows: rowsOf()});
        expect(rowEls().map((r) => r.hasAttribute('data-indent'))).toEqual([false, true, true]);
        cleanup();
        render(TxGroupTree, {rows: rowsOf(), flat: true});
        expect(rowEls().some((r) => r.hasAttribute('data-indent'))).toBe(false);
        expect(
            rowEls().map((r) => r.getAttribute('data-role')),
            'the roles stay',
        ).toEqual(['parent', 'charge', 'charge']);
    });

    it('is a list, not a table', () => {
        render(TxGroupTree, {rows: rowsOf()});
        const tree = screen.getByTestId('tx-group-tree');
        expect(tree.querySelector('table')).toBeNull();
        expect(tree.tagName).toBe('UL');
        expect(rowEls().every((r) => r.tagName === 'LI')).toBe(true);
    });
});
