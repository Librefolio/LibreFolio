// @vitest-environment jsdom
/**
 * ContributionTable — component test (Vitest + jsdom).
 *
 * Subject: the same F9 analyzed-row highlight as ExposureTable, on the
 * performance (contribution) twin of the dashboard tables. A sold row renders
 * italic through the same `getRowClass`, so the two classes must compose, not
 * overwrite each other.
 *
 * Rows are addressed by `data-row-id` (`pos-{brokerId}-{assetId}`), never by
 * position.
 */
import {get} from 'svelte/store';
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';

vi.mock('$lib/api', () => ({
    zodiosApi: new Proxy(
        {},
        {
            get() {
                return vi.fn(async () => undefined);
            },
        },
    ),
}));

import {cleanup, fireEvent, render, screen, setupI18n, waitFor} from '$test/component';
import {tick} from 'svelte';
import {mouseRest} from '$test/longPress';
import {_} from '$lib/i18n';
import {getUserStorageKey} from '$lib/utils/storage';
import ContributionTable from './ContributionTable.svelte';

function position(asset_id: number, broker_id: number, opts: {is_fully_sold?: boolean} = {}) {
    return {
        asset_id,
        asset_name: `Asset ${asset_id}`,
        asset_type: 'STOCK',
        broker_id,
        broker_name: `Broker ${broker_id}`,
        period_pnl: '100',
        start_value: '1000',
        end_value: '1100',
        is_fully_sold: opts.is_fully_sold ?? false,
    };
}

function rowEl(assetId: number, brokerId: number): HTMLElement {
    const el = document.querySelector<HTMLElement>(`tbody tr[data-row-id="pos-${brokerId}-${assetId}"]`);
    if (!el) throw new Error(`row pos-${brokerId}-${assetId} not rendered`);
    return el;
}

beforeAll(async () => {
    await setupI18n();
});

describe('ContributionTable — analyzedAssetId row highlight (F9)', () => {
    it('marks only the analyzed asset row with row-analyzed', async () => {
        render(ContributionTable, {
            positions: [position(11, 1), position(22, 1), position(33, 2)],
            analyzedAssetId: 33,
        });

        await waitFor(() => expect(document.querySelectorAll('tbody tr[data-row-id]')).toHaveLength(3));

        expect(rowEl(33, 2).className).toContain('row-analyzed');
        expect(rowEl(11, 1).className).not.toContain('row-analyzed');
        expect(rowEl(22, 1).className).not.toContain('row-analyzed');
    });

    it('composes with the italic of a fully-sold row instead of overwriting it', async () => {
        render(ContributionTable, {
            positions: [position(11, 1, {is_fully_sold: true})],
            analyzedAssetId: 11,
        });

        await waitFor(() => expect(document.querySelectorAll('tbody tr[data-row-id]')).toHaveLength(1));

        const cls = rowEl(11, 1).className;
        expect(cls).toContain('row-analyzed');
        expect(cls).toContain('italic');
    });
});

/**
 * The tooltips of the hidden columns «Start Value» and «End Value» (discussion #49, promised to a user on 17/10).
 *
 * The two columns are hidden by default and had no tooltip, so nobody could tell what a «0» in them meant. The contract: each
 * has a header tooltip, from the catalogue (`dashboard.startValueTooltip`, `dashboard.endValueTooltip`), that says — as the
 * answer given in the discussion does — that it is the position's value at the start (end) of the period, as the Value column
 * of the Portfolio, 0 when the position was not there (was closed), and, for the start, that it is the base of the period's
 * percentages. The text is read from the catalogue, in the interface language (never typed here, so the file passes in any
 * language); the cases pin that the columns have a tooltip, that it is the catalogue's, and that the columns stay hidden by default.
 *
 * Red today: the two columns have no header tooltip.
 */
describe('ContributionTable — the tooltips of Start Value and End Value (#49)', () => {
    // The jsdom here has no storage: a plain one in memory, as the table reads and writes its saved overrides through it.
    let stored = new Map<string, string>();
    beforeEach(() => {
        stored = new Map();
        vi.stubGlobal('localStorage', {getItem: (key: string) => stored.get(key) ?? null, setItem: (key: string, value: string) => void stored.set(key, value), removeItem: (key: string) => void stored.delete(key), clear: () => stored.clear()});
    });
    afterEach(() => {
        vi.unstubAllGlobals();
    });

    /** Show the two hidden columns as a user does, through the table's saved overrides, before it mounts. */
    function showHiddenValueColumns() {
        stored.set(getUserStorageKey('dataTable_dashboard-performance-v2_columnVisibilityOverrides'), JSON.stringify({'start-value': true, 'end-value': true}));
    }

    it('keeps both columns hidden by default', async () => {
        render(ContributionTable, {positions: [position(11, 1)]});
        await waitFor(() => expect(document.querySelectorAll('tbody tr[data-row-id]')).toHaveLength(1));

        expect(screen.queryByTestId('dt-sort-start-value')).toBeNull();
        expect(screen.queryByTestId('dt-sort-end-value')).toBeNull();
    });

    it.each([
        {column: 'start-value', key: 'dashboard.startValueTooltip'},
        {column: 'end-value', key: 'dashboard.endValueTooltip'},
    ])('shows the catalogue’s $key on the $column header', async ({column, key}) => {
        showHiddenValueColumns();
        render(ContributionTable, {positions: [position(11, 1)]});
        await waitFor(() => expect(document.querySelectorAll('tbody tr[data-row-id]')).toHaveLength(1));

        // The help sits on the title (`DataTableColumnHeader`, 85 BTN-9): a resting mouse opens it; a click sorts.
        const header = await screen.findByTestId(`dt-sort-${column}`);
        expect(header, `precondition: the ${column} column is shown through the saved overrides`).toBeInTheDocument();

        const expected = get(_)(key);
        expect(expected, `the catalogue holds ${key}`).not.toBe(key);
        expect(await mouseRest(header)).toHaveTextContent(expected);
    });
});

describe('ContributionTable — row selection, to draw the positions chart under Period too (FB-12)', () => {
    const three = () => [position(11, 1), position(22, 1), position(33, 2, {is_fully_sold: true})];
    const checkbox = (rowId: string) => screen.getByTestId(`dt-row-checkbox-${rowId}`);

    async function mountSelectable(options: {selectable?: boolean; selectedKeys?: string[]} = {}) {
        const onSelectionChange = vi.fn();
        render(ContributionTable, {positions: three(), selectable: options.selectable ?? true, onSelectionChange, ...(options.selectedKeys === undefined ? {} : {selectedKeys: options.selectedKeys})});
        await waitFor(() => expect(document.querySelectorAll('tbody tr[data-row-id]')).toHaveLength(3));
        return {onSelectionChange};
    }

    it('without `selectable` there are no checkboxes (today’s behaviour)', async () => {
        await mountSelectable({selectable: false});
        expect(document.querySelectorAll('[data-testid^="dt-row-checkbox-"]')).toHaveLength(0);
    });

    it('with `selectable` every row has a checkbox, unchecked', async () => {
        await mountSelectable();
        for (const id of ['pos-1-11', 'pos-1-22', 'pos-2-33']) expect(checkbox(id)).toHaveAttribute('data-state', 'unchecked');
    });

    it('reports a ticked row with the key of a position (asset-broker), the same the chart asks for', async () => {
        const {onSelectionChange} = await mountSelectable();

        await fireEvent.click(checkbox('pos-2-33'));

        await waitFor(() => expect(onSelectionChange).toHaveBeenCalledWith([{key: '33-2', assetId: 33, brokerId: 2}]));
    });

    it('ticking does not open the lots analysis', async () => {
        const onAnalyze = vi.fn();
        render(ContributionTable, {positions: three(), selectable: true, onAnalyze});
        await waitFor(() => expect(document.querySelectorAll('tbody tr[data-row-id]')).toHaveLength(3));

        await fireEvent.click(checkbox('pos-1-11'));

        expect(onAnalyze).not.toHaveBeenCalled();
    });

    it('selectedKeys (position keys) seed the selection without announcing it back; unknown keys are ignored', async () => {
        const {onSelectionChange} = await mountSelectable({selectedKeys: ['22-1', '999-9']});

        expect(checkbox('pos-1-22')).toHaveAttribute('data-state', 'checked');
        expect(checkbox('pos-1-11')).toHaveAttribute('data-state', 'unchecked');
        expect(onSelectionChange).not.toHaveBeenCalled();
    });
});

describe('ContributionTable — «Globale» (project 74): the brokers of a summed row', () => {
    it('a row summed over two brokers shows their icons', async () => {
        const summed = {...position(11, 1), broker_id: null, broker_name: null, broker_ids: [1, 2]};
        render(ContributionTable, {
            positions: [summed, position(22, 2)],
            brokers: [
                {id: 1, name: 'One'},
                {id: 2, name: 'Two'},
            ],
        } as never);
        await waitFor(() => expect(screen.getByTestId('broker-badge-stack').getAttribute('data-count')).toBe('2'));
    });
});

/**
 * 86 ANIM step 2 (the developer's decision of 01/12/2026): after a new answer the figures of the table move from the value
 * on screen to the new one instead of jumping. Right after the change no animation frame has run: a figure that already
 * reads its new value jumped. The new values are read from a fresh mount of the new answer, so the test assumes no format.
 * jsdom has no `matchMedia`: motion is on.
 */
describe('ContributionTable — after a new answer the figures move (86 ANIM step 2)', () => {
    it('every figure moves to its new value, none jumps', async () => {
        const read = (columns: string[]) => Object.fromEntries(columns.map((column) => [column, (document.querySelector(`tbody tr[data-row-id="pos-1-11"] td[data-column-id="${column}"]`)?.textContent ?? '').trim()]));
        const IDS = ['pnl'];
        render(ContributionTable, {positions: [{...position(11, 1), period_pnl: '250'}]});
        const after = read(IDS);
        cleanup();

        const {rerender} = render(ContributionTable, {positions: [position(11, 1)]});
        const before = read(IDS);
        for (const id of IDS) expect(before[id], `control: ${id} differs between the two answers`).not.toBe(after[id]);

        await rerender({positions: [{...position(11, 1), period_pnl: '250'}]});
        await tick();
        const moving = read(IDS);
        for (const id of IDS) expect(moving[id], `${id} jumped to its new value`).not.toBe(after[id]);
        await waitFor(() => expect(read(IDS)).toEqual(after), {timeout: 3000});
    });
});

describe('ContributionTable — compact amounts, whole copies (DF-8h-5)', () => {
    it('a P&L of 0.0034567 reads its first 2 significant digits; «Copy» takes the whole value', async () => {
        render(ContributionTable, {positions: [{...position(11, 1), period_pnl: '0.0034567'}]});
        const cell = rowEl(11, 1).querySelector<HTMLElement>('td[data-column-id="pnl"]')!;
        await waitFor(() => expect(cell.textContent ?? '').toMatch(/^\s*\+0\.0035\b/));
        expect(cell.querySelector('[data-copy-text]')?.getAttribute('data-copy-text')).toBe('+0.0034567');
    });
});

// =============================================================================
// Pointing: the charts below follow the row under the mouse or under the keyboard's focus
// =============================================================================

describe('ContributionTable — pointing at a row (`onPoint`)', () => {
    async function mountPointing() {
        const onPoint = vi.fn();
        const view = render(ContributionTable, {positions: [position(11, 1), position(22, 2)], selectable: true, onPoint});
        await waitFor(() => expect(rowEl(11, 1)).toBeInTheDocument());
        return {onPoint, view};
    }
    const cell = (assetId: number, brokerId: number) => rowEl(assetId, brokerId).querySelector('td')!;
    const table = () => screen.getByTestId('contribution-table');

    it('the mouse on a row points at its position (the chart’s key, the asset and its name), once per row', async () => {
        const {onPoint} = await mountPointing();
        await fireEvent.pointerOver(cell(22, 2), {pointerType: 'mouse'});
        expect(onPoint).toHaveBeenLastCalledWith({key: '22-2', assetId: 22, assetName: 'Asset 22'});
        await fireEvent.pointerOver(rowEl(22, 2).querySelectorAll('td')[1], {pointerType: 'mouse'});
        expect(onPoint).toHaveBeenCalledTimes(1);
        await fireEvent.pointerOver(cell(11, 1), {pointerType: 'mouse'});
        expect(onPoint).toHaveBeenLastCalledWith({key: '11-1', assetId: 11, assetName: 'Asset 11'});
    });

    it('leaving the table points at nothing', async () => {
        const {onPoint} = await mountPointing();
        await fireEvent.pointerOver(cell(11, 1), {pointerType: 'mouse'});
        await fireEvent.pointerLeave(table(), {pointerType: 'mouse'});
        expect(onPoint).toHaveBeenLastCalledWith(null);
    });

    it('a finger points at nothing: a tap never leaves a slice lit', async () => {
        const {onPoint} = await mountPointing();
        await fireEvent.pointerOver(cell(11, 1), {pointerType: 'touch'});
        expect(onPoint).not.toHaveBeenCalled();
    });

    it('the keyboard’s focus on a row points at it, and leaving it points at nothing', async () => {
        const {onPoint} = await mountPointing();
        const box = screen.getByTestId('dt-row-checkbox-pos-2-22');
        // jsdom cannot tell how the focus arrived: say it shows, as after a Tab.
        const real = box.matches.bind(box);
        box.matches = ((selector: string) => (selector === ':focus-visible' ? true : real(selector))) as typeof box.matches;
        await fireEvent.focusIn(box);
        expect(onPoint).toHaveBeenLastCalledWith({key: '22-2', assetId: 22, assetName: 'Asset 22'});
        await fireEvent.focusOut(box);
        expect(onPoint).toHaveBeenLastCalledWith(null);
    });

    it('a focus that does not show (a click, a tap) points at nothing', async () => {
        const {onPoint} = await mountPointing();
        const box = screen.getByTestId('dt-row-checkbox-pos-2-22');
        const real = box.matches.bind(box);
        box.matches = ((selector: string) => (selector === ':focus-visible' ? false : real(selector))) as typeof box.matches;
        await fireEvent.focusIn(box);
        expect(onPoint).not.toHaveBeenCalled();
    });

    it('a table that goes away points at nothing', async () => {
        const {onPoint, view} = await mountPointing();
        await fireEvent.pointerOver(cell(11, 1), {pointerType: 'mouse'});
        view.unmount();
        expect(onPoint).toHaveBeenLastCalledWith(null);
    });
});

describe('ContributionTable — a short position says so (SH-5)', () => {
    it('badges the row the backend calls SHORT, and no other', async () => {
        render(ContributionTable, {
            positions: [
                {...position(11, 1), direction: 'SHORT'},
                {...position(22, 1), direction: 'LONG'},
            ],
        });

        await waitFor(() => expect(document.querySelectorAll('tbody tr[data-row-id]')).toHaveLength(2));

        expect(rowEl(11, 1).querySelector('[data-testid="direction-badge"]')?.getAttribute('data-direction')).toBe('SHORT');
        expect(rowEl(22, 1).querySelector('[data-testid="direction-badge"]')).toBeNull();
    });
});
