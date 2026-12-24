// @vitest-environment jsdom
/**
 * DataTable — component test (Vitest + jsdom).
 *
 * Half the application is a DataTable: assets, transactions, files, brokers, FX,
 * the import wizard and the schedule editor all mount this one component. Its
 * E2E coverage is therefore wide but incidental — every spec drives it through
 * whatever the page under test happens to configure, so the props that only one
 * caller sets (`isRowSelectable`, `footerCells`, `hiddenByDefault`,
 * `selectionMode: 'single'`) are exercised by accident or not at all.
 *
 * Here every one of them is a prop, and the contract is observable in three
 * places: the rows in the DOM, the callbacks the parent is handed
 * (`onSelectionChange`, `onSortChange`, `onRowClick`, `onShowSelectedOnlyChange`)
 * and the imperative API the component exports (`navigateToRowId`,
 * `toggleRowSelectionById`, `clearSelection`, `getPageRowIds`,
 * `getColumnsForVisibility`, `toggleColumnVisibilityById`, `resetColumnLayout`).
 *
 * Rows are always addressed by `tr[data-row-id="…"]`, never by position: the
 * table sorts and paginates, so an index means nothing here.
 *
 * The pure decision logic that used to live inline — `extractRawValue`'s eleven
 * typed-cell shapes, the per-mode filter predicate, the typed comparison used to
 * sort, the column min/max and the enum-option builders — has been lifted into a
 * sibling module, `dataTableLogic.ts`, and is tested branch-by-branch in
 * `dataTableLogic.test.ts` (node env, no DOM). That is where those decisions are
 * covered now; this file mounts the component and asserts the wiring, the
 * rendering and the interactions that only exist once it is in a DOM. The two
 * suites are complementary — neither re-derives the other's branches.
 *
 * What it deliberately does NOT assert:
 *   - the `⋮` row-actions button. It opens the same ContextMenu the right-click
 *     path opens, but it passes the button as `anchorEl`, and ContextMenu's
 *     `syncToAnchor()` closes itself when the anchor measures zero — which in
 *     jsdom it always does. The menu's own logic is reached below through the
 *     right-click path, which passes `anchorEl = null`.
 *   - column resizing, drag-to-reorder and the sticky/pinned columns. All three
 *     are arithmetic on `getBoundingClientRect` and `offsetWidth`, which jsdom
 *     reports as zero; asserting on them would measure the absence of a layout
 *     engine, not the component.
 *   - localStorage persistence of page size, widths, order and visibility
 *     overrides — outside the Y-27 block at the bottom. This jsdom build
 *     exposes no `localStorage` at all, so `loadFromStorage`/`saveToStorage`
 *     silently no-op behind their try/catch (which is why no other test here
 *     needs to clear storage between cases). The Y-27 block stubs one of its
 *     own for each of its cases and removes it after each.
 *   - the `bulkActions` prop. `handleBulkAction` is defined but never called
 *     from the template: the bulk toolbar is a separate component that callers
 *     mount themselves. Nothing in the public surface can reach it.
 *   - translated text. `emptyMessage` is asserted because the test supplies it;
 *     the fallback label comes from the catalogue in four languages.
 *
 * Residual uncovered branches in DataTable.svelte, after the above, are all
 * either the jsdom-dead geometry/storage/menu already listed, or rendering
 * permutations that a component mount reaches only by enumerating column/prop
 * shapes one at a time and that the page-level E2E already drives for real:
 *   - the sort-indicator chevrons (asc vs desc vs unsorted) are a rendering
 *     variant of the sort logic already asserted through `onSortChange`; which
 *     glyph paints is not a decision the logic tests can't already see.
 *   - middle-click-to-open (`e.button === 1 && getRowHref`) opens a row's href in
 *     a new tab. Describable, but it needs the rare `getRowHref` prop and a
 *     synthetic middle-button event whose default jsdom cannot perform.
 * Editable cells are NOT in this list: the inline-editing gestures (arrow-step
 * with min/max clamp, commit-on-blur/Enter, the checkbox toggle and its disabled
 * guard, and the click that must not select the row) are covered below under
 * "DataTable — editable cells". Nor is `orderedColumns` dropping an id that is in
 * the persisted order but not in `columns`: the Y-27 block saves such a layout in
 * a stubbed `localStorage`, and once Y-27 keeps the id in the order, that
 * derivation is what keeps the absent column off screen.
 */
import {afterEach, beforeEach, describe, expect, it, vi} from 'vitest';
import type {Mock} from 'vitest';
import {Trash2} from 'lucide-svelte';
import {cleanup, fireEvent, render, screen, setupI18n, waitFor, within} from '$test/component';
import {getUserStorageKey} from '$lib/utils/storage';
import DataTable from './DataTable.svelte';
import enCatalogue from '$lib/i18n/en.json';
import itCatalogue from '$lib/i18n/it.json';
import type {ColumnDef, RowAction} from './types';

interface Row {
    id: string;
    name: string;
    qty: number | null;
}

const COLUMNS: ColumnDef<Row>[] = [
    {id: 'name', header: 'Name', type: 'text', cell: (r) => r.name, getValue: (r) => r.name},
    {id: 'qty', header: 'Qty', type: 'number', cell: (r) => r.qty ?? '', getValue: (r) => r.qty},
];

/** A column hidden until the user asks for it — only one caller in the app sets this. */
const NOTE_COLUMN: ColumnDef<Row> = {id: 'note', header: 'Note', type: 'text', cell: () => 'n', hiddenByDefault: true};

const getRowId = (r: Row) => r.id;

/** `n` rows named `Name 1…n` with ascending `qty`, ids `r1…rn`. */
function rows(n: number): Row[] {
    return Array.from({length: n}, (_, i) => ({id: `r${i + 1}`, name: `Name ${i + 1}`, qty: i + 1}));
}

/**
 * Mount with the props every case needs. `storageKey` is distinct per test so
 * that if this jsdom ever gains a real `localStorage`, the cases stay isolated.
 *
 * DataTable is generic over the row type, but `render` cannot carry a
 * component generic, so `T` widens to `unknown` at this call. The two casts
 * below are confined to that seam: the column defs themselves stay checked
 * against `Row`.
 */
function mount(key: string, props: Record<string, unknown> = {}) {
    const onSelectionChange = vi.fn();
    const onSortChange = vi.fn();
    const onRowClick = vi.fn();
    return {
        onSelectionChange,
        onSortChange,
        onRowClick,
        ...render(DataTable, {
            data: rows(3),
            columns: COLUMNS as ColumnDef<unknown>[],
            getRowId: getRowId as (row: unknown) => string,
            storageKey: key,
            onSelectionChange,
            onSortChange,
            onRowClick,
            ...props,
        }),
    };
}

/** The ids currently rendered in `<tbody>`, in DOM order. */
function pageIds(): string[] {
    return [...document.querySelectorAll('tbody tr[data-row-id]')].map((el) => el.getAttribute('data-row-id') ?? '');
}

function row(id: string): HTMLElement {
    const el = document.querySelector<HTMLElement>(`tbody tr[data-row-id="${id}"]`);
    if (!el) throw new Error(`row ${id} is not on the current page (page holds: ${pageIds().join(', ') || 'nothing'})`);
    return el;
}

/** The ids the parent was handed last. `undefined` means it was never called. */
function lastSelection(spy: Mock): string[] | undefined {
    return spy.mock.calls.at(-1)?.[0];
}

/** Svelte 5 hands callbacks a state proxy, so compare structurally. */
function lastSort(spy: Mock): {columnId: string; direction: string} | null | undefined {
    const arg = spy.mock.calls.at(-1)?.[0];
    return arg == null ? arg : {columnId: arg.columnId, direction: arg.direction};
}

describe('DataTable — rows and identity', () => {
    it('keys rows by getRowId, not by array position', async () => {
        await setupI18n();
        // The transactions table prefixes real ids with `tx-` and draft ids with
        // `ghost-` so the two id spaces cannot collide in the selection map.
        const data = [
            {id: 'tx-7', name: 'Real', qty: 1},
            {id: 'ghost-7', name: 'Draft', qty: 2},
        ];
        mount('identity', {data});

        expect(pageIds()).toEqual(['tx-7', 'ghost-7']);

        await fireEvent.click(screen.getByTestId('dt-row-checkbox-tx-7'));
        expect(screen.getByTestId('dt-row-checkbox-tx-7')).toHaveAttribute('data-state', 'checked');
        // Same numeric suffix, different id space: it must stay untouched.
        expect(screen.getByTestId('dt-row-checkbox-ghost-7')).toHaveAttribute('data-state', 'unchecked');
    });

    it('publishes the empty state and shows the caller-supplied message', async () => {
        await setupI18n();
        const {rerender} = mount('empty', {data: [], emptyMessage: 'NOTHING-HERE'});

        expect(screen.getByTestId('dt-empty')).toHaveTextContent('NOTHING-HERE');
        expect(screen.queryByTestId('dt-loading')).toBeNull();

        await rerender({isLoading: true});
        // Loading wins over empty: the table must not claim "no data" while it is fetching.
        expect(screen.getByTestId('dt-loading')).toBeInTheDocument();
        expect(screen.queryByTestId('dt-empty')).toBeNull();
    });

    // Each message has a box of its own, which stays in the visible part of a table wider than its card; its place is
    // measured in a browser (e2e/layout/datatable-mobile.spec.ts), jsdom draws no layout.
    it('draws the empty and the loading message in the box that follows the scroll area', async () => {
        await setupI18n();
        const {rerender} = mount('state-box', {data: [], emptyMessage: 'NOTHING-HERE'});

        expect(within(screen.getByTestId('dt-empty')).getByTestId('dt-state')).toHaveTextContent('NOTHING-HERE');

        await rerender({isLoading: true});
        expect(within(screen.getByTestId('dt-loading')).getByTestId('dt-state')).toBeInTheDocument();
    });

    it('hides the loading row as soon as data arrives', async () => {
        await setupI18n();
        const {rerender} = mount('loading-to-data', {data: [], isLoading: true});
        expect(screen.getByTestId('dt-loading')).toBeInTheDocument();

        await rerender({data: rows(2), isLoading: false});
        expect(screen.queryByTestId('dt-loading')).toBeNull();
        expect(pageIds()).toEqual(['r1', 'r2']);
    });
});

describe('DataTable — sorting', () => {
    it('cycles a column through ascending, descending and unsorted', async () => {
        await setupI18n();
        const {onSortChange} = mount('sort-cycle', {
            data: [
                {id: 'r1', name: 'B', qty: 2},
                {id: 'r2', name: 'A', qty: 1},
                {id: 'r3', name: 'C', qty: 3},
            ],
        });
        const original = pageIds();

        await fireEvent.click(screen.getByTestId('dt-sort-name'));
        expect(pageIds()).toEqual(['r2', 'r1', 'r3']);
        expect(screen.getByTestId('dt-header-name')).toHaveAttribute('data-sort', 'asc');
        expect(lastSort(onSortChange)).toEqual({columnId: 'name', direction: 'asc'});

        await fireEvent.click(screen.getByTestId('dt-sort-name'));
        expect(pageIds()).toEqual(['r3', 'r1', 'r2']);
        expect(screen.getByTestId('dt-header-name')).toHaveAttribute('data-sort', 'desc');
        expect(lastSort(onSortChange)).toEqual({columnId: 'name', direction: 'desc'});

        // Third click clears the sort and restores the caller's order — the state
        // the table started in, which a two-state toggle could never get back to.
        await fireEvent.click(screen.getByTestId('dt-sort-name'));
        expect(pageIds()).toEqual(original);
        expect(screen.getByTestId('dt-header-name')).toHaveAttribute('data-sort', 'none');
        expect(lastSort(onSortChange)).toBeNull();
    });

    it('sends empty cells to the bottom in both directions', async () => {
        await setupI18n();
        // `sortedData` used to have no branch for a missing value: it fell through to
        // String(aRaw) and compared the literal "null" with localeCompare, so
        // descending put the empty cells *above* the largest number — and whether they
        // led or trailed depended on whether the placeholder stringified as 'null',
        // 'undefined' or ''. A missing value is not a value; it belongs last.
        mount('sort-nulls', {
            data: [
                {id: 'r1', name: 'A', qty: 2},
                {id: 'r2', name: 'B', qty: null},
                {id: 'r3', name: 'C', qty: 9},
                {id: 'r4', name: 'D', qty: 5},
            ],
        });

        await fireEvent.click(screen.getByTestId('dt-sort-qty'));
        expect(pageIds()).toEqual(['r1', 'r4', 'r3', 'r2']);

        await fireEvent.click(screen.getByTestId('dt-sort-qty'));
        // The row with no quantity stays at the bottom instead of leapfrogging 9.
        expect(pageIds()).toEqual(['r3', 'r4', 'r1', 'r2']);
    });

    it('keeps two empty cells in the order the caller gave them', async () => {
        await setupI18n();
        mount('sort-nulls-stable', {
            data: [
                {id: 'r1', name: 'A', qty: null},
                {id: 'r2', name: 'B', qty: 4},
                {id: 'r3', name: 'C', qty: null},
            ],
        });

        await fireEvent.click(screen.getByTestId('dt-sort-qty'));
        expect(pageIds()).toEqual(['r2', 'r1', 'r3']);
    });

    it('sorts numbers by magnitude, not lexicographically', async () => {
        await setupI18n();
        // '2' > '10' as strings; the point of the numeric branch is that it isn't.
        mount('sort-number', {
            data: [
                {id: 'r1', name: 'a', qty: 2},
                {id: 'r2', name: 'b', qty: 10},
                {id: 'r3', name: 'c', qty: 1},
            ],
        });

        await fireEvent.click(screen.getByTestId('dt-sort-qty'));
        expect(pageIds()).toEqual(['r3', 'r1', 'r2']);
    });

    it('sorts Date values chronologically, not by their printed form', async () => {
        await setupI18n();
        // Locale date strings sort wrongly as text ('01/12' before '02/01'), so the
        // Date branch of the comparator is the only thing keeping this column honest.
        const columns: ColumnDef<Row>[] = [COLUMNS[0], {id: 'when', header: 'When', type: 'date', cell: (r) => r.name, getValue: (r) => new Date(`2024-0${r.qty}-01`)}];
        mount('sort-date', {
            columns,
            data: [
                {id: 'r1', name: 'a', qty: 3},
                {id: 'r2', name: 'b', qty: 1},
                {id: 'r3', name: 'c', qty: 2},
            ],
        });

        await fireEvent.click(screen.getByTestId('dt-sort-when'));
        expect(pageIds()).toEqual(['r2', 'r3', 'r1']);

        await fireEvent.click(screen.getByTestId('dt-sort-when'));
        expect(pageIds()).toEqual(['r1', 'r3', 'r2']);
    });

    it('keeps rows with equal keys in their original order', async () => {
        await setupI18n();
        mount('sort-stable', {
            data: [
                {id: 'r1', name: 'same', qty: 1},
                {id: 'r2', name: 'same', qty: 2},
                {id: 'r3', name: 'aaa', qty: 3},
                {id: 'r4', name: 'same', qty: 4},
            ],
        });

        await fireEvent.click(screen.getByTestId('dt-sort-name'));
        expect(pageIds()).toEqual(['r3', 'r1', 'r2', 'r4']);
    });

    // 85 BTN-3: the title of a column that cannot sort is plain text (a `span` with the same test id), no longer a
    // disabled button; its head publishes no `aria-sort`, and a click on it sorts nothing.
    it('does not offer sorting on a column that opted out', async () => {
        await setupI18n();
        const columns: ColumnDef<Row>[] = [COLUMNS[0], {...COLUMNS[1], sortable: false}];
        const data = [
            {id: 'r1', name: 'Name 1', qty: 3},
            {id: 'r2', name: 'Name 2', qty: 1},
            {id: 'r3', name: 'Name 3', qty: 2},
        ];
        const {onSortChange} = mount('sort-optout', {columns, data});

        const qty = screen.getByTestId('dt-sort-qty');
        expect(qty.tagName, 'the title of a column that cannot sort is not a control').not.toBe('BUTTON');
        expect(qty.closest('th'), 'premise: the title sits in its head').not.toBeNull();
        expect(qty.closest('th')).not.toHaveAttribute('aria-sort');
        const name = screen.getByTestId('dt-sort-name');
        expect(name.tagName, 'positive control: a sortable title is a button').toBe('BUTTON');
        expect(name).toBeEnabled();
        expect(name.closest('th'), 'positive control: a sortable head says how it is sorted').toHaveAttribute('aria-sort', 'none');

        const before = pageIds();
        await fireEvent.click(qty);
        expect(pageIds(), 'a click on the title of a column that cannot sort reordered the rows').toEqual(before);
        expect(onSortChange).not.toHaveBeenCalled();
    });
});

describe('DataTable — multi selection', () => {
    it('reports every id the user checked', async () => {
        await setupI18n();
        const {onSelectionChange} = mount('multi-basic');

        await fireEvent.click(screen.getByTestId('dt-row-checkbox-r1'));
        expect(lastSelection(onSelectionChange)).toEqual(['r1']);

        await fireEvent.click(screen.getByTestId('dt-row-checkbox-r3'));
        expect(lastSelection(onSelectionChange)?.sort()).toEqual(['r1', 'r3']);

        await fireEvent.click(screen.getByTestId('dt-row-checkbox-r1'));
        expect(lastSelection(onSelectionChange)).toEqual(['r3']);
        expect(screen.getByTestId('dt-row-checkbox-r1')).toHaveAttribute('data-state', 'unchecked');
    });

    it('publishes the header checkbox as unchecked, partial and checked', async () => {
        await setupI18n();
        mount('multi-tristate');
        expect(screen.getByTestId('dt-select-all')).toHaveAttribute('data-state', 'unchecked');

        await fireEvent.click(screen.getByTestId('dt-row-checkbox-r2'));
        expect(screen.getByTestId('dt-select-all')).toHaveAttribute('data-state', 'partial');

        await fireEvent.click(screen.getByTestId('dt-select-all'));
        expect(screen.getByTestId('dt-select-all')).toHaveAttribute('data-state', 'checked');

        await fireEvent.click(screen.getByTestId('dt-select-all'));
        expect(screen.getByTestId('dt-select-all')).toHaveAttribute('data-state', 'unchecked');
    });

    it('select-all replaces the selection with the current page, deselect-all only drops it', async () => {
        await setupI18n();
        // Documented as intentional in toggleAllPageRows (DataTable.svelte) — the asymmetry is the
        // contract, so it is pinned here rather than reported.
        const {component, onSelectionChange} = mount('multi-pages', {data: rows(6), defaultPageSize: 3, alwaysShowPagination: true});
        const api = component as unknown as {toggleRowSelectionById: (id: string) => void};

        api.toggleRowSelectionById('r5'); // lives on page 2
        await waitFor(() => expect(lastSelection(onSelectionChange)).toEqual(['r5']));

        await fireEvent.click(screen.getByTestId('dt-select-all'));
        // Page 1 replaces: the off-page id is gone.
        expect(lastSelection(onSelectionChange)?.sort()).toEqual(['r1', 'r2', 'r3']);

        await fireEvent.click(screen.getByTestId('pagination-next'));
        await waitFor(() => expect(pageIds()).toEqual(['r4', 'r5', 'r6']));
        await fireEvent.click(screen.getByTestId('dt-row-checkbox-r4'));
        expect(lastSelection(onSelectionChange)?.sort()).toEqual(['r1', 'r2', 'r3', 'r4']);

        await fireEvent.click(screen.getByTestId('dt-select-all'));
        // Not all of page 2 was selected, so this is a select — it replaces again.
        expect(lastSelection(onSelectionChange)?.sort()).toEqual(['r4', 'r5', 'r6']);

        await fireEvent.click(screen.getByTestId('dt-select-all'));
        // Now it is a deselect, and it only removes this page's rows.
        expect(lastSelection(onSelectionChange)).toEqual([]);
    });

    it('toggleRowSelectionById and clearSelection reach rows through the public API', async () => {
        await setupI18n();
        const {component, onSelectionChange} = mount('multi-api');
        const api = component as unknown as {toggleRowSelectionById: (id: string) => void; clearSelection: () => void};

        api.toggleRowSelectionById('r2');
        await waitFor(() => expect(screen.getByTestId('dt-row-checkbox-r2')).toHaveAttribute('data-state', 'checked'));
        expect(lastSelection(onSelectionChange)).toEqual(['r2']);

        api.toggleRowSelectionById('r2');
        await waitFor(() => expect(screen.getByTestId('dt-row-checkbox-r2')).toHaveAttribute('data-state', 'unchecked'));

        api.toggleRowSelectionById('r1');
        api.toggleRowSelectionById('r3');
        await waitFor(() => expect(lastSelection(onSelectionChange)?.sort()).toEqual(['r1', 'r3']));

        api.clearSelection();
        await waitFor(() => expect(lastSelection(onSelectionChange)).toEqual([]));
        expect(screen.getByTestId('dt-row-checkbox-r1')).toHaveAttribute('data-state', 'unchecked');
    });

    it('marks the selected row on the element itself, not only through a CSS class', async () => {
        await setupI18n();
        mount('multi-attr');
        expect(row('r2')).toHaveAttribute('data-selected', 'false');

        await fireEvent.click(screen.getByTestId('dt-row-checkbox-r2'));
        expect(row('r2')).toHaveAttribute('data-selected', 'true');
        expect(row('r1')).toHaveAttribute('data-selected', 'false');
    });

    /**
     * `getRowSelectionState` (79 STK-2c): a row that stands for others (the Lots table's reward group) draws its
     * checkbox in the mixed state while part of what it stands for is selected. Drawing only: a click still selects the
     * row and nothing else, a selected row is `checked` whatever the prop says, and the header's state counts selected
     * rows only.
     */
    it('draws an unselected row the caller calls partial in the mixed state, and selects it as any other row', async () => {
        await setupI18n();
        const getRowSelectionState = vi.fn((r: Row) => (r.id === 'r2' ? ('partial' as const) : null));
        const {onSelectionChange} = mount('multi-row-partial', {getRowSelectionState});

        expect(screen.getByTestId('dt-row-checkbox-r2')).toHaveAttribute('data-state', 'partial');
        expect(screen.getByTestId('dt-row-checkbox-r1')).toHaveAttribute('data-state', 'unchecked');
        expect(screen.getByTestId('dt-row-checkbox-r3')).toHaveAttribute('data-state', 'unchecked');
        // A partial row is not a selected one: the header and the row element say so
        expect(screen.getByTestId('dt-select-all')).toHaveAttribute('data-state', 'unchecked');
        expect(row('r2')).toHaveAttribute('data-selected', 'false');

        await fireEvent.click(screen.getByTestId('dt-row-checkbox-r2'));
        expect(lastSelection(onSelectionChange)).toEqual(['r2']);
        // Selected wins over the caller's 'partial'
        expect(screen.getByTestId('dt-row-checkbox-r2')).toHaveAttribute('data-state', 'checked');
        expect(screen.getByTestId('dt-select-all')).toHaveAttribute('data-state', 'partial');

        await fireEvent.click(screen.getByTestId('dt-row-checkbox-r2'));
        expect(lastSelection(onSelectionChange)).toEqual([]);
        expect(screen.getByTestId('dt-row-checkbox-r2')).toHaveAttribute('data-state', 'partial');

        await fireEvent.click(screen.getByTestId('dt-row-checkbox-r1'));
        expect(lastSelection(onSelectionChange)).toEqual(['r1']);
        expect(screen.getByTestId('dt-row-checkbox-r1')).toHaveAttribute('data-state', 'checked');
        expect(screen.getByTestId('dt-row-checkbox-r2')).toHaveAttribute('data-state', 'partial');
    });

    it('without getRowSelectionState draws only checked and unchecked', async () => {
        await setupI18n();
        const {onSelectionChange} = mount('multi-row-no-partial');
        const states = () => ['r1', 'r2', 'r3'].map((id) => screen.getByTestId(`dt-row-checkbox-${id}`).getAttribute('data-state'));

        expect(states()).toEqual(['unchecked', 'unchecked', 'unchecked']);
        await fireEvent.click(screen.getByTestId('dt-row-checkbox-r2'));
        expect(lastSelection(onSelectionChange)).toEqual(['r2']);
        expect(states()).toEqual(['unchecked', 'checked', 'unchecked']);
        await fireEvent.click(screen.getByTestId('dt-row-checkbox-r2'));
        expect(lastSelection(onSelectionChange)).toEqual([]);
        expect(states()).toEqual(['unchecked', 'unchecked', 'unchecked']);
    });
});

describe('DataTable — non-selectable rows', () => {
    it('offers no checkbox and swallows the click on a row the caller refuses', async () => {
        await setupI18n();
        const {onRowClick, onSelectionChange} = mount('locked', {isRowSelectable: (r: Row) => r.id !== 'r2'});

        expect(screen.queryByTestId('dt-row-checkbox-r2')).toBeNull();
        expect(screen.getByTestId('dt-row-checkbox-r1')).toBeInTheDocument();

        await fireEvent.click(row('r2'));
        expect(onRowClick).not.toHaveBeenCalled();
        expect(onSelectionChange).not.toHaveBeenCalled();

        await fireEvent.click(row('r1'));
        expect(onRowClick).toHaveBeenCalledTimes(1);
        expect(onRowClick.mock.calls[0][0]).toMatchObject({id: 'r1'});
    });

    it('never lets a double click through on a locked row', async () => {
        await setupI18n();
        const onRowDoubleClick = vi.fn();
        mount('locked-dbl', {isRowSelectable: (r: Row) => r.id !== 'r2', onRowDoubleClick});

        await fireEvent.dblClick(row('r2'));
        expect(onRowDoubleClick).not.toHaveBeenCalled();

        await fireEvent.dblClick(row('r1'));
        expect(onRowDoubleClick).toHaveBeenCalledTimes(1);
    });
});

describe('DataTable — single selection', () => {
    it('replaces the selection on each row click and mirrors the selectedRowId prop', async () => {
        await setupI18n();
        const {onSelectionChange, onRowClick, rerender} = mount('single', {selectionMode: 'single'});

        // Single mode has no checkbox column at all.
        expect(screen.queryByTestId('dt-select-all')).toBeNull();
        expect(screen.queryByTestId('dt-row-checkbox-r1')).toBeNull();

        await fireEvent.click(row('r1'));
        expect(lastSelection(onSelectionChange)).toEqual(['r1']);
        expect(onRowClick).toHaveBeenCalledTimes(1);

        await fireEvent.click(row('r3'));
        // Replaced, not added: single means single.
        expect(lastSelection(onSelectionChange)).toEqual(['r3']);
        expect(row('r1')).toHaveAttribute('data-selected', 'false');
        expect(row('r3')).toHaveAttribute('data-selected', 'true');

        // The parent can drive the selection from outside too.
        await rerender({selectedRowId: 'r2'});
        await waitFor(() => expect(row('r2')).toHaveAttribute('data-selected', 'true'));
        expect(row('r3')).toHaveAttribute('data-selected', 'false');
    });
});

describe('DataTable — show-selected-only', () => {
    it('narrows the table to the selection and switches itself off when it empties', async () => {
        await setupI18n();
        const onShowSelectedOnlyChange = vi.fn();
        mount('selected-only', {data: rows(4), onShowSelectedOnlyChange});

        await fireEvent.click(screen.getByTestId('dt-row-checkbox-r2'));
        await fireEvent.click(screen.getByTestId('dt-show-selected-only'));

        expect(screen.getByTestId('dt-show-selected-only')).toHaveAttribute('data-state', 'on');
        expect(pageIds()).toEqual(['r2']);
        expect(onShowSelectedOnlyChange).toHaveBeenLastCalledWith(true);

        // Unchecking the last row would otherwise leave the user staring at an
        // empty table with no visible way back — the filter has to release itself.
        await fireEvent.click(screen.getByTestId('dt-row-checkbox-r2'));
        await waitFor(() => expect(onShowSelectedOnlyChange).toHaveBeenLastCalledWith(false));
        expect(screen.getByTestId('dt-show-selected-only')).toHaveAttribute('data-state', 'off');
        expect(pageIds()).toEqual(['r1', 'r2', 'r3', 'r4']);
    });

    // 85 BTN-2c: the button used to say «Show selected only» in English in every language (a literal title).
    // 85 BTN-3: a standard Button, so its name is its aria-label and it has no `title` (the name shows on rest, long press, Tab).
    it('is named from the catalogue in the interface language: aria-label, no title, never English or the raw key', async () => {
        const expected = itCatalogue.table.showSelectedOnly;
        expect(expected, 'premise: the Italian text differs from the English one').not.toBe(enCatalogue.table.showSelectedOnly);
        await setupI18n('it');
        try {
            mount('selected-only-it', {data: rows(2)});
            const button = screen.getByTestId('dt-show-selected-only');
            expect(button).toHaveAttribute('aria-label', expected);
            expect(button).toHaveAccessibleName(expected);
            expect(button).not.toHaveAttribute('title');
            expect(button.getAttribute('aria-label')).not.toBe('Show selected only');
            expect(button.getAttribute('aria-label')).not.toBe('table.showSelectedOnly');
        } finally {
            await setupI18n('en');
        }
    });
});

describe('DataTable — pagination', () => {
    it('stays out of the way until there is more than one page of rows', async () => {
        await setupI18n();
        const {rerender} = mount('pg-visibility', {data: rows(3), defaultPageSize: 10});
        expect(screen.queryByTestId('data-table-pagination')).toBeNull();

        await rerender({data: rows(25)});
        await waitFor(() => expect(screen.getByTestId('data-table-pagination')).toBeInTheDocument());
    });

    it('walks pages and reports the page contents through getPageRowIds', async () => {
        await setupI18n();
        const {component} = mount('pg-walk', {data: rows(25), defaultPageSize: 10});
        const api = component as unknown as {getPageRowIds: () => string[]};

        expect(pageIds()).toEqual(['r1', 'r2', 'r3', 'r4', 'r5', 'r6', 'r7', 'r8', 'r9', 'r10']);
        expect(api.getPageRowIds()).toEqual(pageIds());

        await fireEvent.click(screen.getByTestId('pagination-next'));
        await waitFor(() => expect(pageIds()).toContain('r11'));
        expect(api.getPageRowIds()).toEqual(pageIds());

        await fireEvent.click(screen.getByTestId('pagination-prev'));
        await waitFor(() => expect(pageIds()).toContain('r1'));
    });

    it('jumps to the page holding the requested row and marks it', async () => {
        await setupI18n();
        const {component} = mount('pg-navigate', {data: rows(25), defaultPageSize: 10});
        const api = component as unknown as {navigateToRowId: (id: string) => void};

        expect(pageIds()).not.toContain('r23');
        api.navigateToRowId('r23');

        await waitFor(() => expect(pageIds()).toContain('r23'));
        expect(row('r23')).toHaveAttribute('data-highlighted', 'true');
        expect(row('r21')).toHaveAttribute('data-highlighted', 'false');
    });

    it('accounts for the active sort when working out which page a row is on', async () => {
        await setupI18n();
        const {component} = mount('pg-navigate-sorted', {data: rows(25), defaultPageSize: 10});
        const api = component as unknown as {navigateToRowId: (id: string) => void};

        // Descending by qty puts r1 last, so navigating to it must land on page 3
        // and not on the page it occupied before the sort.
        await fireEvent.click(screen.getByTestId('dt-sort-qty'));
        await fireEvent.click(screen.getByTestId('dt-sort-qty'));
        await waitFor(() => expect(pageIds()[0]).toBe('r25'));

        api.navigateToRowId('r1');
        await waitFor(() => expect(pageIds()).toContain('r1'));
        expect(row('r1')).toHaveAttribute('data-highlighted', 'true');
    });

    it('ignores a navigation request for an id it does not hold', async () => {
        await setupI18n();
        const {component} = mount('pg-navigate-missing', {data: rows(25), defaultPageSize: 10});
        const api = component as unknown as {navigateToRowId: (id: string) => void};

        api.navigateToRowId('does-not-exist');
        await waitFor(() => expect(pageIds()).toContain('r1'));
        // Still on page one, and nothing is pretending to be the target.
        expect(document.querySelector('tbody tr[data-highlighted="true"]')).toBeNull();
    });
});

describe('DataTable — column visibility', () => {
    it('keeps a hiddenByDefault column out of the header until it is asked for', async () => {
        await setupI18n();
        const {component} = mount('cols', {columns: [...COLUMNS, NOTE_COLUMN]});
        const api = component as unknown as {
            getColumnsForVisibility: () => {id: string; visible: boolean}[];
            toggleColumnVisibilityById: (id: string) => void;
            resetColumnLayout: () => void;
        };

        expect(screen.getByTestId('dt-header-name')).toBeInTheDocument();
        expect(screen.queryByTestId('dt-header-note')).toBeNull();

        const listed = api.getColumnsForVisibility();
        expect(listed.map((c) => c.id)).toEqual(['name', 'qty', 'note']);
        expect(listed.find((c) => c.id === 'note')?.visible).toBe(false);
        expect(listed.find((c) => c.id === 'name')?.visible).toBe(true);

        api.toggleColumnVisibilityById('note');
        await waitFor(() => expect(screen.getByTestId('dt-header-note')).toBeInTheDocument());

        api.toggleColumnVisibilityById('qty');
        await waitFor(() => expect(screen.queryByTestId('dt-header-qty')).toBeNull());
        expect(screen.getByTestId('dt-header-name')).toBeInTheDocument();

        api.resetColumnLayout();
        await waitFor(() => expect(screen.getByTestId('dt-header-qty')).toBeInTheDocument());
        // Reset means back to the caller's declaration, so `note` hides again.
        expect(screen.queryByTestId('dt-header-note')).toBeNull();
    });

    it('drops the hidden column from every body row, not just from the header', async () => {
        await setupI18n();
        const {component} = mount('cols-body');
        const api = component as unknown as {toggleColumnVisibilityById: (id: string) => void};

        const cellsBefore = row('r1').querySelectorAll('td.td-data').length;
        api.toggleColumnVisibilityById('qty');

        await waitFor(() => expect(row('r1').querySelectorAll('td.td-data')).toHaveLength(cellsBefore - 1));
    });
});

describe('DataTable — footer', () => {
    it('summarises the filtered rows, then the selection once there is one', async () => {
        await setupI18n();
        const footerCells = vi.fn((src: Row[]) => ({qty: `SUM ${src.reduce((a, b) => a + (b.qty ?? 0), 0)}`}));
        mount('footer', {data: rows(4), footerCells});

        // 1+2+3+4 with nothing selected.
        expect(screen.getByTestId('dt-footer-qty')).toHaveTextContent('SUM 10');

        await fireEvent.click(screen.getByTestId('dt-row-checkbox-r1'));
        await fireEvent.click(screen.getByTestId('dt-row-checkbox-r3'));
        // The footer follows the selection: 1+3.
        await waitFor(() => expect(screen.getByTestId('dt-footer-qty')).toHaveTextContent('SUM 4'));

        const [sourceRows, selected] = footerCells.mock.calls.at(-1) as unknown as [Row[], Row[]];
        expect(sourceRows.map((r) => r.id).sort()).toEqual(['r1', 'r3']);
        expect(selected.map((r) => r.id).sort()).toEqual(['r1', 'r3']);
    });

    it('renders a column with no footer entry as an empty cell rather than dropping it', async () => {
        await setupI18n();
        mount('footer-partial', {footerCells: {qty: 'TOTAL'}});

        expect(screen.getByTestId('dt-footer-qty')).toHaveTextContent('TOTAL');
        expect(screen.getByTestId('dt-footer-name')).toHaveTextContent('');
    });
});

describe('DataTable — row actions', () => {
    /** Opens the row context menu; the right-click path is the one jsdom can measure. */
    async function openMenu(rowId: string) {
        await fireEvent.contextMenu(row(rowId));
        return screen.getByTestId('context-menu');
    }

    const actions = (onEdit: Mock, onDelete: Mock): RowAction<Row>[] => [
        {id: 'edit', label: 'Edit', icon: Trash2, onClick: onEdit, testid: 'act-edit'},
        {
            id: 'delete',
            label: 'Delete',
            icon: Trash2,
            onClick: onDelete,
            testid: 'act-delete',
            requireConfirm: true,
            visible: (r) => r.id !== 'r3',
            blocked: (r) => (r.id === 'r2' ? {hint: 'Locked row', reason: 'locked'} : null),
        },
    ];

    it('offers an action only on the rows its visible predicate accepts', async () => {
        await setupI18n();
        const onEdit = vi.fn();
        const onDelete = vi.fn();
        mount('actions-visible', {rowActions: actions(onEdit, onDelete)});

        const menu1 = await openMenu('r1');
        expect(within(menu1).getByTestId('act-edit')).toBeInTheDocument();
        expect(within(menu1).getByTestId('act-delete')).toBeInTheDocument();
        await fireEvent.keyDown(window, {key: 'Escape'});

        const menu3 = await openMenu('r3');
        expect(within(menu3).getByTestId('act-edit')).toBeInTheDocument();
        expect(within(menu3).queryByTestId('act-delete')).toBeNull();
    });

    it('renders a blocked action off with its reason rather than hiding it (77 SEL-M)', async () => {
        await setupI18n();
        const onEdit = vi.fn();
        const onDelete = vi.fn();
        mount('actions-disabled', {rowActions: actions(onEdit, onDelete)});

        const menu = await openMenu('r2');
        const del = within(menu).getByTestId('act-delete');
        expect(del).toHaveAttribute('aria-disabled', 'true');
        expect(del).toHaveAttribute('data-disabled-reason', 'locked');

        await fireEvent.click(del);
        expect(onDelete).not.toHaveBeenCalled();
    });

    it('runs an unguarded action immediately and hands it the row', async () => {
        await setupI18n();
        const onEdit = vi.fn();
        const onDelete = vi.fn();
        mount('actions-run', {rowActions: actions(onEdit, onDelete)});

        const menu = await openMenu('r1');
        await fireEvent.click(within(menu).getByTestId('act-edit'));

        expect(onEdit).toHaveBeenCalledTimes(1);
        expect(onEdit.mock.calls[0][0]).toMatchObject({id: 'r1'});
        await waitFor(() => expect(screen.queryByTestId('context-menu')).toBeNull());
    });

    it('holds a requireConfirm action behind the modal and runs it only on confirm', async () => {
        await setupI18n();
        const onEdit = vi.fn();
        const onDelete = vi.fn();
        mount('actions-confirm', {rowActions: actions(onEdit, onDelete)});

        const menu = await openMenu('r1');
        await fireEvent.click(within(menu).getByTestId('act-delete'));

        expect(onDelete).not.toHaveBeenCalled();
        await waitFor(() => expect(screen.getByTestId('confirm-modal-confirm')).toBeInTheDocument());

        await fireEvent.click(screen.getByTestId('confirm-modal-confirm'));
        expect(onDelete).toHaveBeenCalledTimes(1);
        expect(onDelete.mock.calls[0][0]).toMatchObject({id: 'r1'});
    });

    it('drops the pending action when the modal is cancelled', async () => {
        await setupI18n();
        const onEdit = vi.fn();
        const onDelete = vi.fn();
        mount('actions-cancel', {rowActions: actions(onEdit, onDelete)});

        const menu = await openMenu('r1');
        await fireEvent.click(within(menu).getByTestId('act-delete'));
        await waitFor(() => expect(screen.getByTestId('confirm-modal-cancel')).toBeInTheDocument());

        await fireEvent.click(screen.getByTestId('confirm-modal-cancel'));
        expect(onDelete).not.toHaveBeenCalled();

        // And the dismissal must not leave the action armed for the next confirm.
        const menu2 = await openMenu('r1');
        await fireEvent.click(within(menu2).getByTestId('act-edit'));
        expect(onDelete).not.toHaveBeenCalled();
        expect(onEdit).toHaveBeenCalledTimes(1);
    });

    // 81 U15 — the right click is the ⋮'s twin, but a field inside the row keeps the browser's own menu (Paste).
    it.each(['input', 'textarea', 'editable'])('leaves the browser menu on a %s inside the row', async (kind) => {
        await setupI18n();
        mount(`actions-field-${kind}`, {rowActions: actions(vi.fn(), vi.fn())});

        const field = kind === 'input' ? document.createElement('input') : kind === 'textarea' ? document.createElement('textarea') : document.createElement('div');
        if (kind === 'editable') field.setAttribute('contenteditable', 'true');
        row('r1').querySelector('td.td-data')!.appendChild(field);

        const notCancelled = await fireEvent.contextMenu(field);
        expect(notCancelled).toBe(true);
        expect(screen.queryByTestId('context-menu')).toBeNull();

        // The rest of the row still opens the menu, and swallows the browser's.
        const cancelled = await fireEvent.contextMenu(row('r1').querySelector('td.td-data')!);
        expect(cancelled).toBe(false);
        expect(screen.getByTestId('context-menu')).toBeInTheDocument();
    });

    it('anchors the menu to the ⋮ when the contextmenu comes from the keyboard on it, and Esc gives the focus back', async () => {
        await setupI18n();
        mount('actions-keyboard', {rowActions: actions(vi.fn(), vi.fn())});

        const button = screen.getByTestId('row-actions-r1');
        // jsdom measures every box as zero, and an anchored menu closes itself on a zero box: give the ⋮ a real one.
        button.getBoundingClientRect = () => ({x: 10, y: 10, left: 10, top: 10, right: 30, bottom: 30, width: 20, height: 20, toJSON: () => ({})});

        await fireEvent.contextMenu(button);
        expect(screen.getByTestId('context-menu')).toBeInTheDocument();
        expect(document.activeElement).not.toBe(button);

        await fireEvent.keyDown(window, {key: 'Escape'});
        await waitFor(() => expect(screen.queryByTestId('context-menu')).toBeNull());
        expect(document.activeElement).toBe(button);
    });

    // 85 BTN-0d: the selection is an item of the menu too, so «nothing to offer» means no action and no selection.
    it('opens no menu at all on a row where every action is hidden and nothing can be selected', async () => {
        await setupI18n();
        const onDelete = vi.fn();
        mount('actions-none', {
            enableSelection: false,
            rowActions: [{id: 'delete', label: 'Delete', icon: Trash2, onClick: onDelete, testid: 'act-delete', visible: (r: Row) => r.id === 'r1'}],
        });

        expect(await fireEvent.contextMenu(row('r2')), 'the browser’s own menu').toBe(true);
        expect(screen.queryByTestId('context-menu')).toBeNull();

        await fireEvent.contextMenu(row('r1'));
        expect(screen.getByTestId('context-menu')).toBeInTheDocument();
    });

    it('on a row where every action is hidden, a table with selection still offers the selection', async () => {
        await setupI18n();
        mount('actions-none-selectable', {
            rowActions: [{id: 'delete', label: 'Delete', icon: Trash2, onClick: vi.fn(), testid: 'act-delete', visible: (r: Row) => r.id === 'r1'}],
        });

        const menu = await openMenu('r2');
        expect(within(menu).getByTestId('context-menu-select')).toBeInTheDocument();
        expect(within(menu).queryByTestId('act-delete')).toBeNull();
    });
});

// ===========================================================================
// Typed cells
//
// A cell can be a plain value or one of eleven tagged shapes, and each shape is
// rendered one way and *sorted* another: `extractRawValue` is what turns the
// shape back into something comparable. The distinction matters because the two
// can disagree — a `size` cell shows "1.5 kB" and sorts on 1536, an `html` cell
// shows markup and sorts on the text inside it. Reaching these through Playwright
// means finding a page that happens to use that shape; here each one is a column.
// ===========================================================================

interface CellRow {
    id: string;
    v: unknown;
}

/** Mount one column whose cell is whatever the case needs, sorted ascending. */
function mountCells(key: string, values: unknown[], type: ColumnDef<CellRow>['type'] = 'text') {
    const data: CellRow[] = values.map((v, i) => ({id: `c${i + 1}`, v}));
    return render(DataTable, {
        data,
        columns: [{id: 'v', header: 'V', type, cell: (r: CellRow) => r.v, sortable: true}] as unknown as ColumnDef<unknown>[],
        getRowId: ((r: CellRow) => r.id) as (row: unknown) => string,
        storageKey: key,
    });
}

async function sortByV() {
    await fireEvent.click(screen.getByTestId('dt-sort-v'));
}

describe('DataTable — typed cells', () => {
    it('sorts a badge cell by its text, not by its variant', async () => {
        await setupI18n();
        mountCells('cells-badge', [
            {type: 'badge', text: 'zulu', variant: 'success'},
            {type: 'badge', text: 'alpha', variant: 'error'},
        ]);
        await sortByV();
        expect(pageIds()).toEqual(['c2', 'c1']);
    });

    it('sorts a size cell on its byte count, not on the string shown', async () => {
        // "1.5 kB" < "900 B" as text, and the inverse as bytes. This is the case
        // the tagged shape exists for.
        await setupI18n();
        mountCells(
            'cells-size',
            [
                {type: 'size', bytes: 1536},
                {type: 'size', bytes: 900},
            ],
            'size',
        );
        await sortByV();
        expect(pageIds()).toEqual(['c2', 'c1']);
    });

    it('sorts an html cell on the text inside the markup', async () => {
        await setupI18n();
        mountCells('cells-html', [
            {type: 'html', html: '<b>zulu</b>'},
            {type: 'html', html: '<i>alpha</i>'},
        ]);
        await sortByV();
        expect(pageIds()).toEqual(['c2', 'c1']);
    });

    it('sorts a link cell on its label, not on its href', async () => {
        await setupI18n();
        mountCells('cells-link', [
            {type: 'link', text: 'zulu', href: 'https://a.example'},
            {type: 'link', text: 'alpha', href: 'https://z.example'},
        ]);
        await sortByV();
        expect(pageIds()).toEqual(['c2', 'c1']);
    });

    it('sorts an icon-text cell on its text', async () => {
        await setupI18n();
        const {Trash2: Icon} = await import('lucide-svelte');
        mountCells('cells-icon', [
            {type: 'icon-text', icon: Icon, text: 'zulu'},
            {type: 'icon-text', icon: Icon, text: 'alpha'},
        ]);
        await sortByV();
        expect(pageIds()).toEqual(['c2', 'c1']);
    });

    it('sorts a date cell chronologically, not alphabetically', async () => {
        // '2024-01-02' vs '2023-12-31': the string order and the calendar order
        // agree here only because ISO happens to sort; the point is that the cell
        // is turned into a Date and compared as one.
        await setupI18n();
        mountCells(
            'cells-date',
            [
                {type: 'date', value: '2024-01-02'},
                {type: 'date', value: '2023-12-31'},
            ],
            'date',
        );
        await sortByV();
        expect(pageIds()).toEqual(['c2', 'c1']);
    });

    it('sorts each editable shape on its underlying value', async () => {
        await setupI18n();
        mountCells('cells-editable', [
            {type: 'editable-number', value: 20, onSave: () => {}},
            {type: 'editable-number', value: 3, onSave: () => {}},
        ]);
        await sortByV();
        expect(pageIds()).toEqual(['c2', 'c1']);
    });

    it('renders a badge with its variant published as data, not only as a class', async () => {
        // The variant is a contract — a spec asserts "this row failed" by reading
        // it — so it has to be legible without depending on the stylesheet.
        await setupI18n();
        mountCells('cells-variant', [{type: 'badge', text: 'x', variant: 'error'}]);
        expect(document.querySelector('[data-badge-variant="error"]')).not.toBeNull();
    });
});

// ===========================================================================
// Footer, the empty case
//
// The block above already pins the computed footer and the arguments it is
// handed. What it does not cover is the answer "nothing to summarise": a caller
// whose function returns {} for the current data must get no footer row at all,
// not an empty one taking up space at the bottom of every table in the app.
// ===========================================================================

describe('DataTable — empty footer', () => {
    it('draws no footer row when the function returns nothing', async () => {
        await setupI18n();
        mount('footer-fn-empty', {footerCells: () => ({})});
        expect(document.querySelector('tfoot')).toBeNull();
    });

    it('draws no footer row when no footerCells prop is given at all', async () => {
        await setupI18n();
        mount('footer-absent');
        expect(document.querySelector('tfoot')).toBeNull();
    });
});

// ===========================================================================
// Editable cells
//
// The typed-cells block above renders every editable shape (it has to, to sort
// them) but never touches one: the arrow-stepping, the min/max clamp, the
// commit-on-blur/Enter and the checkbox toggle are all interaction branches no
// sort exercises. Each is a real inline-editing gesture — a user changing a
// quantity in a schedule row, ticking a flag, renaming an identifier — reachable
// with a keystroke and observable through the cell's own `onchange`.
// ===========================================================================
/** One editable cell in row `e1`, plus any extra DataTable props the case needs. */
function mountEditable(key: string, cellValue: unknown, extra: Record<string, unknown> = {}) {
    const data: CellRow[] = [{id: 'e1', v: cellValue}];
    render(DataTable, {
        data,
        columns: [{id: 'v', header: 'V', type: 'text', cell: (r: CellRow) => r.v}] as unknown as ColumnDef<unknown>[],
        getRowId: ((r: CellRow) => r.id) as (row: unknown) => string,
        storageKey: key,
        ...extra,
    });
}

const numberInput = () => document.querySelector('input.cell-editable-number') as HTMLInputElement;
const textInput = () => document.querySelector('input.cell-editable-text') as HTMLInputElement;
/** The switch of an `editable-checkbox` cell with no name of its own: the generic one, read from the catalogue the test loads. */
const toggleButton = () => document.querySelector(`button[aria-label="${enCatalogue.table.toggle}"]`) as HTMLButtonElement;

// 81 U48 (issue #89) — a table sorted on a column holds its order while a field in it is being edited, and sorts again
// when the field is left (blur or Enter): the row under the cursor does not run away from it at the first digit.
describe('DataTable — the order holds while a field is edited (81 U48)', () => {
    interface QtyRow {
        id: string;
        qty: number;
    }

    /** A table sorted ascending on an editable `qty`, whose parent takes each change back as new data, as the editors do. */
    async function mountSorted() {
        await setupI18n();
        let data: QtyRow[] = [
            {id: 'a', qty: 1},
            {id: 'b', qty: 2},
            {id: 'c', qty: 3},
        ];
        const view: {rerender: (props: Record<string, unknown>) => Promise<void>} = {rerender: async () => {}};
        const columns = [
            {
                id: 'qty',
                header: 'Qty',
                type: 'number',
                sortable: true,
                getValue: (r: QtyRow) => r.qty,
                cell: (r: QtyRow) => ({
                    type: 'editable-number' as const,
                    value: r.qty,
                    onchange: (value: number | null) => {
                        data = data.map((x) => (x.id === r.id ? {...x, qty: value ?? 0} : x));
                        void view.rerender({data});
                    },
                }),
            },
        ] as unknown as ColumnDef<unknown>[];
        const {rerender} = render(DataTable, {data, columns, getRowId: ((r: QtyRow) => r.id) as (row: unknown) => string, storageKey: 'order-hold', enablePagination: false});
        view.rerender = rerender as typeof view.rerender;
        await fireEvent.click(screen.getByTestId('dt-sort-qty'));
        expect(screen.getByTestId('dt-header-qty')).toHaveAttribute('data-sort', 'asc');
        expect(pageIds()).toEqual(['a', 'b', 'c']);
        return (id: string) => row(id).querySelector('input.cell-editable-number') as HTMLInputElement;
    }

    it('keeps every row in place, and the focus in the same field, while a number is typed out of order', async () => {
        const field = await mountSorted();
        const input = field('a');
        input.focus();
        await fireEvent.input(input, {target: {value: '10'}});

        await waitFor(() => expect(field('a').value).toBe('10'));
        expect(pageIds(), 'the row did not move under the cursor').toEqual(['a', 'b', 'c']);
        expect(field('a')).toBe(input);
        expect(document.activeElement).toBe(input);
    });

    it('sorts again when the field is left', async () => {
        const field = await mountSorted();
        const input = field('a');
        input.focus();
        await fireEvent.input(input, {target: {value: '10'}});
        expect(pageIds()).toEqual(['a', 'b', 'c']);

        input.blur();
        await waitFor(() => expect(pageIds()).toEqual(['b', 'c', 'a']));
    });

    it('sorts again on Enter, which leaves the field', async () => {
        const field = await mountSorted();
        const input = field('a');
        input.focus();
        await fireEvent.input(input, {target: {value: '10'}});
        expect(pageIds()).toEqual(['a', 'b', 'c']);

        await fireEvent.keyDown(input, {key: 'Enter'});
        await waitFor(() => expect(pageIds()).toEqual(['b', 'c', 'a']));
    });
});

describe('DataTable — editable cells', () => {
    describe('editable-number', () => {
        it('steps the value up with the arrow key', async () => {
            await setupI18n();
            const onchange = vi.fn();
            mountEditable('en-arrow', {type: 'editable-number', value: 5, onchange});

            await fireEvent.keyDown(numberInput(), {key: 'ArrowUp'});

            expect(onchange).toHaveBeenLastCalledWith(6);
        });

        it('will not let the arrow key step past the column maximum', async () => {
            await setupI18n();
            const onchange = vi.fn();
            mountEditable('en-arrow-max', {type: 'editable-number', value: 10, max: 10, onchange});

            await fireEvent.keyDown(numberInput(), {key: 'ArrowUp'});

            // 10 → 11 clamped back to the column's ceiling.
            expect(onchange).toHaveBeenLastCalledWith(10);
        });

        it('clamps a typed value up to the column minimum', async () => {
            await setupI18n();
            const onchange = vi.fn();
            mountEditable('en-min', {type: 'editable-number', value: null, min: 5, onchange});

            await fireEvent.input(numberInput(), {target: {value: '2'}});

            expect(onchange).toHaveBeenLastCalledWith(5);
        });

        it('reads a cleared field as null, not as zero', async () => {
            await setupI18n();
            const onchange = vi.fn();
            mountEditable('en-null', {type: 'editable-number', value: 7, onchange});

            await fireEvent.input(numberInput(), {target: {value: ''}});

            expect(onchange).toHaveBeenLastCalledWith(null);
        });

        it('leaves a half-typed decimal uncommitted', async () => {
            await setupI18n();
            const onchange = vi.fn();
            mountEditable('en-half', {type: 'editable-number', value: null, onchange});

            // "5." would reformat to "5" and eat the separator the user just pressed.
            await fireEvent.input(numberInput(), {target: {value: '5.'}});

            expect(onchange).not.toHaveBeenCalled();
        });

        it('commits the clamped value on blur', async () => {
            await setupI18n();
            const onchange = vi.fn();
            mountEditable('en-blur', {type: 'editable-number', value: null, max: 10, onchange});
            const input = numberInput();

            input.value = '999';
            await fireEvent.blur(input);

            expect(onchange).toHaveBeenLastCalledWith(10);
        });
    });

    describe('editable-text', () => {
        it('commits the edited text on blur', async () => {
            await setupI18n();
            const onchange = vi.fn();
            mountEditable('et-blur', {type: 'editable-text', value: 'foo', onchange});
            const input = textInput();

            await fireEvent.input(input, {target: {value: 'bar'}});
            await fireEvent.blur(input);

            expect(onchange).toHaveBeenLastCalledWith('bar');
        });

        it('commits the edited text when Enter is pressed', async () => {
            await setupI18n();
            const onchange = vi.fn();
            mountEditable('et-enter', {type: 'editable-text', value: 'foo', onchange});
            const input = textInput();
            input.focus(); // Enter calls blur(); jsdom only fires blur on the focused element.

            await fireEvent.input(input, {target: {value: 'baz'}});
            await fireEvent.keyDown(input, {key: 'Enter'});

            expect(onchange).toHaveBeenLastCalledWith('baz');
        });
    });

    describe('editable-checkbox', () => {
        it('flips the value when the toggle is enabled', async () => {
            await setupI18n();
            const onchange = vi.fn();
            mountEditable('ec-on', {type: 'editable-checkbox', value: false, onchange});

            await fireEvent.click(toggleButton());

            expect(onchange).toHaveBeenLastCalledWith(true);
        });

        it('ignores the click when disabled', async () => {
            await setupI18n();
            const onchange = vi.fn();
            mountEditable('ec-off', {type: 'editable-checkbox', value: false, disabled: true, onchange});

            await fireEvent.click(toggleButton());

            expect(onchange).not.toHaveBeenCalled();
        });
    });

    it('does not select the row when its editable cell is clicked', async () => {
        await setupI18n();
        const onRowClick = vi.fn();
        mountEditable('ec-stop', {type: 'editable-text', value: 'x', onchange: () => {}}, {selectionMode: 'single', onRowClick});

        // Clicking the field edits it; the click must not bubble up and select the row.
        await fireEvent.click(textInput());
        expect(onRowClick).not.toHaveBeenCalled();

        // Positive control: the row itself still selects, so the negative above is real.
        await fireEvent.click(document.querySelector('tr[data-row-id="e1"]') as HTMLElement);
        expect(onRowClick).toHaveBeenCalledTimes(1);
    });
});

// ===========================================================================
// Y-27 — the saved layout of a column that is absent for a moment
//
// Protected: a column the user moved, hid or resized keeps that place,
// visibility and width across a render that does not have it. Since X-R53 the
// Assets and FX tables build their Δ period columns (`delta_1W` … `delta_5Y`)
// from the backend's period list, which is empty until the first answer, so
// every page load renders once without them.
//
// Red today: `onMount` loads only the visibility overrides of the columns
// present, and the sync `$effect` treats an id it does not see as gone — it
// drops it from `columnOrder` and saves at once, prunes its override, deletes
// its width, and gives it the default width when it comes back. A reorder made
// meanwhile (`setColumnOrder`, which ColumnVisibilityToggle calls with the
// drawn columns only) saves an order without it. The periods come back at their
// natural place, visible, at the default width, on every page load.
//
// Tested: this block stubs a `localStorage` of its own over a Map (the file's
// jsdom has none; see the docblock at the top), seeds it under the keys
// DataTable derives (`getUserStorageKey('dataTable_<key>_<suffix>')`), mounts
// without `delta_1Y` and hands the table the columns with it through
// `rerender`, as the period list does when it arrives. Positions are read from
// the `dt-header-<id>` testids in DOM order, widths from the header cell's
// inline style (jsdom lays nothing out, but it parses the attribute). After
// each case the block unmounts and removes the stub, so the rest of the file
// keeps its storage-less jsdom. The order decisions themselves are unit
// tested in dataTableLogic.test.ts (withNewColumns, reorderKeepingAbsent).
//
// The guards at the end are green before and after the fix: a column never
// seen still goes to its natural place, a reset still means the defaults of
// the columns present, and with nothing saved the columns keep their declared
// order.
// ===========================================================================

type LayoutSuffix = 'columnOrder' | 'columnVisibilityOverrides' | 'columnWidths';

/** The exports this block drives, as ColumnVisibilityToggle reaches them. */
interface LayoutApi {
    getColumnsForVisibility: () => {id: string; visible: boolean}[];
    toggleColumnVisibilityById: (id: string) => void;
    setColumnOrder: (order: string[]) => void;
    resetColumnLayout: () => void;
}

/** A column of this block: its id and header are the test's own, never a translated label. */
function layoutColumn(id: string, width?: number): ColumnDef<Row> {
    return {id, header: `H ${id}`, type: 'text', cell: (r) => `${id} ${r.id}`, ...(width === undefined ? {} : {width})};
}

const COL_A = layoutColumn('a');
const COL_B = layoutColumn('b');
const COL_C = layoutColumn('c');
/** Δ period columns as AssetTable and FxTable build them: 80 px unless the user resized them. */
const COL_DELTA_1Y = layoutColumn('delta_1Y', 80);
const COL_DELTA_5Y = layoutColumn('delta_5Y', 80);

/** The table before the period list has arrived, and after. */
const BEFORE_PERIODS = [COL_A, COL_B, COL_C] as ColumnDef<unknown>[];
const WITH_PERIODS = [COL_A, COL_B, COL_C, COL_DELTA_1Y] as ColumnDef<unknown>[];

/** The data columns drawn in the header, in DOM order, read from their `dt-header-<id>` testids. */
function headerIds(): string[] {
    return [...document.querySelectorAll('thead th[data-testid^="dt-header-"]')].map((th) => (th.getAttribute('data-testid') ?? '').slice('dt-header-'.length));
}

/** The width a column's header cell is given inline, e.g. `222px`. */
function headerWidth(id: string): string {
    return screen.getByTestId(`dt-header-${id}`).style.width;
}

describe('DataTable — the saved layout of a column absent for a moment (Y-27)', () => {
    let storage: Map<string, string>;
    let getItem: Mock<(key: string) => string | null>;

    const keyOf = (storageKey: string, suffix: LayoutSuffix) => getUserStorageKey(`dataTable_${storageKey}_${suffix}`);
    const seed = (storageKey: string, suffix: LayoutSuffix, value: unknown) => void storage.set(keyOf(storageKey, suffix), JSON.stringify(value));
    function stored(storageKey: string, suffix: LayoutSuffix): unknown {
        const raw = storage.get(keyOf(storageKey, suffix));
        return raw === undefined ? undefined : JSON.parse(raw);
    }

    beforeEach(() => {
        storage = new Map();
        getItem = vi.fn((key: string) => storage.get(key) ?? null);
        vi.stubGlobal('localStorage', {
            getItem,
            setItem: (key: string, value: string) => void storage.set(key, value),
            removeItem: (key: string) => void storage.delete(key),
        });
    });

    afterEach(() => {
        // Unmount while the stub is still in place (the library's own cleanup runs after this hook), then give the
        // rest of the file back its storage-less jsdom.
        cleanup();
        vi.unstubAllGlobals();
    });

    /** Mount before the periods have arrived; the layout API is the component's exports. */
    function mountLayout(key: string) {
        const result = mount(key, {columns: BEFORE_PERIODS});
        return {...result, api: result.component as unknown as LayoutApi};
    }

    it('leaves the saved order of a column absent at mount as it was', async () => {
        await setupI18n();
        seed('y27-order-mount', 'columnOrder', ['a', 'delta_1Y', 'b', 'c']);
        mountLayout('y27-order-mount');

        // Barrier: the table is drawn with the columns it has.
        await waitFor(() => expect(headerIds()).toEqual(['a', 'b', 'c']));
        expect(getItem, 'control: the table read the saved order, so an unchanged value is not a table that never looked').toHaveBeenCalledWith(keyOf('y27-order-mount', 'columnOrder'));
        expect(stored('y27-order-mount', 'columnOrder'), 'Y-27: mounting without delta_1Y must not save the order without it').toEqual(['a', 'delta_1Y', 'b', 'c']);
    });

    it('draws a column that arrives late at its saved place', async () => {
        await setupI18n();
        seed('y27-order-arrival', 'columnOrder', ['a', 'delta_1Y', 'b', 'c']);
        const {rerender} = mountLayout('y27-order-arrival');
        await waitFor(() => expect(headerIds()).toEqual(['a', 'b', 'c']));

        await rerender({columns: WITH_PERIODS});

        // Barrier: the period has arrived.
        await waitFor(() => expect(headerIds()).toContain('delta_1Y'));
        expect(headerIds(), 'Y-27: delta_1Y must come back after a, where it was saved — not last, where the columns declare it').toEqual(['a', 'delta_1Y', 'b', 'c']);
    });

    it('keeps a column that was saved hidden out of the header when it arrives late', async () => {
        await setupI18n();
        seed('y27-hidden-arrival', 'columnVisibilityOverrides', {delta_1Y: false});
        const {rerender, api} = mountLayout('y27-hidden-arrival');
        await waitFor(() => expect(headerIds()).toEqual(['a', 'b', 'c']));

        await rerender({columns: WITH_PERIODS});

        // Barrier: the table knows the period now (the visibility menu lists it), so a missing header below means
        // hidden, not late.
        await waitFor(() => expect(api.getColumnsForVisibility().map((c) => c.id)).toContain('delta_1Y'));
        expect(api.getColumnsForVisibility().find((c) => c.id === 'delta_1Y')?.visible, 'Y-27: delta_1Y was saved hidden, so it must arrive hidden').toBe(false);
        expect(screen.getByTestId('dt-header-c')).toBeInTheDocument();
        expect(screen.queryByTestId('dt-header-delta_1Y'), 'Y-27: no header cell for the hidden period').toBeNull();
    });

    it('keeps the saved override of an absent column when another column is toggled', async () => {
        await setupI18n();
        seed('y27-hidden-toggle', 'columnVisibilityOverrides', {delta_1Y: false});
        const {api} = mountLayout('y27-hidden-toggle');
        await waitFor(() => expect(headerIds()).toEqual(['a', 'b', 'c']));

        api.toggleColumnVisibilityById('b');

        // Barrier: the toggle took effect — b is gone, its neighbours are still drawn — and it saves as it applies.
        await waitFor(() => expect(headerIds()).toEqual(['a', 'c']));
        expect(stored('y27-hidden-toggle', 'columnVisibilityOverrides'), 'Y-27: saving b hidden must keep delta_1Y hidden in storage, though delta_1Y is not drawn yet').toEqual({delta_1Y: false, b: false});
    });

    it('keeps the saved width of a column that arrives late', async () => {
        await setupI18n();
        seed('y27-width-arrival', 'columnWidths', {a: 111, delta_1Y: 222});
        const {rerender} = mountLayout('y27-width-arrival');
        await waitFor(() => expect(headerIds()).toEqual(['a', 'b', 'c']));
        expect(headerWidth('a'), 'control: the saved widths are read — a present column is drawn at its own').toBe('111px');

        await rerender({columns: WITH_PERIODS});

        await waitFor(() => expect(headerIds()).toContain('delta_1Y'));
        expect(headerWidth('delta_1Y'), 'Y-27: delta_1Y must keep its saved 222 px, not get its default 80 px').toBe('222px');
        expect(headerWidth('a'), 'and a keeps its own').toBe('111px');
    });

    it('keeps an absent column after the one it followed when the columns are reordered meanwhile', async () => {
        await setupI18n();
        seed('y27-reorder', 'columnOrder', ['a', 'delta_1Y', 'b', 'c']);
        const {rerender, api} = mountLayout('y27-reorder');
        await waitFor(() => expect(headerIds()).toEqual(['a', 'b', 'c']));

        // What ColumnVisibilityToggle.handleReorder hands in: the drawn columns, and only those.
        api.setColumnOrder(['c', 'a', 'b']);
        await waitFor(() => expect(headerIds()).toEqual(['c', 'a', 'b']));

        await rerender({columns: WITH_PERIODS});

        await waitFor(() => expect(headerIds()).toContain('delta_1Y'));
        expect(headerIds(), 'Y-27: delta_1Y followed a before the reorder, so it must still follow a').toEqual(['c', 'a', 'delta_1Y', 'b']);
        expect(stored('y27-reorder', 'columnOrder'), 'Y-27: and the next page load must read the same order').toEqual(['c', 'a', 'delta_1Y', 'b']);
    });

    it('guard: puts a column never seen at its natural place within the saved order', async () => {
        await setupI18n();
        seed('y27-guard-new', 'columnOrder', ['c', 'a', 'b']);
        const {rerender} = mountLayout('y27-guard-new');
        await waitFor(() => expect(headerIds(), 'control: the saved order is read').toEqual(['c', 'a', 'b']));

        // delta_5Y is in no saved order; the columns declare it right after a.
        await rerender({columns: [COL_A, COL_DELTA_5Y, COL_B, COL_C] as ColumnDef<unknown>[]});

        await waitFor(() => expect(headerIds()).toContain('delta_5Y'));
        expect(headerIds(), 'a column never seen goes right after its predecessor in the columns').toEqual(['c', 'a', 'delta_5Y', 'b']);
        expect(stored('y27-guard-new', 'columnOrder'), 'and that place is saved').toEqual(['c', 'a', 'delta_5Y', 'b']);
    });

    it('guard: resetColumnLayout gives the defaults back, to an absent column too', async () => {
        await setupI18n();
        seed('y27-guard-reset', 'columnOrder', ['c', 'delta_1Y', 'a', 'b']);
        seed('y27-guard-reset', 'columnVisibilityOverrides', {delta_1Y: false, b: false});
        seed('y27-guard-reset', 'columnWidths', {a: 111, delta_1Y: 222});
        const {rerender, api} = mountLayout('y27-guard-reset');
        await waitFor(() => expect(headerIds(), 'control: the saved layout is read').toEqual(['c', 'a']));
        expect(headerWidth('a'), 'control: the saved width is read').toBe('111px');

        api.resetColumnLayout();
        await waitFor(() => expect(headerIds()).toEqual(['a', 'b', 'c']));
        expect(headerWidth('a'), 'reset: the default width').toBe('150px');

        await rerender({columns: WITH_PERIODS});

        // The reset happened while delta_1Y was absent, and it means the defaults for delta_1Y too.
        await waitFor(() => expect(headerIds()).toContain('delta_1Y'));
        expect(headerIds(), 'reset: the declared order, delta_1Y drawn and last').toEqual(['a', 'b', 'c', 'delta_1Y']);
        expect(headerWidth('delta_1Y'), 'reset: its default width').toBe('80px');
    });

    it('guard: with nothing saved, the declared order — a late column included', async () => {
        await setupI18n();
        const {rerender} = mountLayout('y27-guard-empty');
        await waitFor(() => expect(headerIds()).toEqual(['a', 'b', 'c']));

        // The Assets table declares its periods in the middle (before `provider`), not at the end.
        await rerender({columns: [COL_A, COL_DELTA_1Y, COL_B, COL_C] as ColumnDef<unknown>[]});

        await waitFor(() => expect(headerIds()).toContain('delta_1Y'));
        expect(headerIds(), 'nothing saved: the declared order').toEqual(['a', 'delta_1Y', 'b', 'c']);
        expect(headerWidth('delta_1Y'), 'nothing saved: the default width').toBe('80px');
    });
});
