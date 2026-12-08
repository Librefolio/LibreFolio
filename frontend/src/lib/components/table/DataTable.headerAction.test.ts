// @vitest-environment jsdom
/**
 * DataTable — a column's header action (lot 66 TL-19). Component test (Vitest + jsdom).
 *
 * `ColumnDef.headerAction` (an object, or a function returning one or `null`) puts one standard `Button` (ghost, xs,
 * icon only) in the column's header, after the sort button and the filter button, the last control of the header and
 * pushed to its right edge (66 TL-19b). It publishes
 * `data-testid="dt-header-action-<columnId>"` and `data-state` (the action's `state`); its `label` is its name
 * (`aria-label`). It sits outside the sort button: a click runs `onClick` and never sorts. `null` draws nothing.
 *
 * Every label here is supplied by the test, so no catalogue string is asserted. Every absence sits behind a presence in
 * the same mount (a sibling column's action, the column's own sort button).
 */
import {afterEach, beforeAll, describe, expect, it, vi} from 'vitest';
import {Plus} from 'lucide-svelte';
import {cleanup, fireEvent, render, screen, setupI18n, waitFor} from '$test/component';
import DataTable from './DataTable.svelte';
import type {ColumnDef} from './types';

interface Row {
    id: string;
    name: string;
    qty: number;
}

const ROWS: Row[] = [
    {id: 'r1', name: 'Beta', qty: 2},
    {id: 'r2', name: 'Alpha', qty: 1},
];

const ACTION_LABEL = 'Header action under test';

let mountSeq = 0;

beforeAll(async () => {
    await setupI18n();
});

afterEach(() => {
    cleanup();
    vi.restoreAllMocks();
});

/**
 * `name` carries an action object; `qty` carries whatever `qtyAction` is (a function returning an action or `null`).
 * The column defs are built as plain objects and widened at the `render` seam only: `headerAction` is the field under
 * test, typed by `types.ts` once the feature lands.
 */
function mount(opts: {onClick?: () => void; state?: string; qtyAction?: () => unknown} = {}) {
    mountSeq += 1;
    const onSortChange = vi.fn();
    const onClick = opts.onClick ?? vi.fn();
    const columns = [
        {id: 'name', header: 'Name', type: 'text', cell: (r: Row) => r.name, getValue: (r: Row) => r.name, headerAction: {label: ACTION_LABEL, icon: Plus, onClick, state: opts.state ?? 'open-all'}},
        {id: 'qty', header: 'Qty', type: 'number', cell: (r: Row) => r.qty, getValue: (r: Row) => r.qty, ...(opts.qtyAction ? {headerAction: opts.qtyAction} : {})},
    ];
    render(DataTable, {
        data: ROWS.map((r) => ({...r})),
        columns: columns as unknown as ColumnDef<unknown>[],
        getRowId: ((r: Row) => r.id) as (row: unknown) => string,
        storageKey: `header-action-${mountSeq}`,
        onSortChange,
    });
    return {onSortChange, onClick};
}

/** Presence barrier: the rows and the column's own sort button are drawn. */
async function ready(columnId = 'name'): Promise<void> {
    await waitFor(() => expect(document.querySelector('tbody tr[data-row-id="r1"]')).not.toBeNull());
    expect(screen.getByTestId(`dt-sort-${columnId}`)).toBeInTheDocument();
}

describe('DataTable — headerAction', () => {
    it('a column with headerAction shows its button in its header, with its data-state and its name', async () => {
        mount({state: 'open-all'});
        await ready();

        const header = screen.getByTestId('dt-header-name');
        const sort = screen.getByTestId('dt-sort-name');
        const filter = screen.getByTestId('col-filter-trigger-name');

        const action = await screen.findByTestId('dt-header-action-name');
        expect(action).toHaveAttribute('data-state', 'open-all');
        expect(action, 'the label is the name of an icon button').toHaveAttribute('aria-label', ACTION_LABEL);
        expect(action.tagName).toBe('BUTTON');

        expect(header.contains(action), 'in the column’s own header').toBe(true);
        expect(sort.contains(action), 'outside the sort button').toBe(false);
        // After the sort button and after the filter button (66 TL-19b): the last control of the header.
        expect(sort.compareDocumentPosition(action) & Node.DOCUMENT_POSITION_FOLLOWING, 'after the sort button').toBeTruthy();
        expect(filter.compareDocumentPosition(action) & Node.DOCUMENT_POSITION_FOLLOWING, 'after the filter button').toBeTruthy();
        const buttons = [...header.querySelectorAll('button')];
        expect(buttons.at(-1), 'no control of the header comes after it').toBe(action);
    });

    it('publishes another state as given', async () => {
        mount({state: 'close-all'});
        await ready();

        expect(await screen.findByTestId('dt-header-action-name')).toHaveAttribute('data-state', 'close-all');
    });

    it('a click calls onClick and does not sort; the sort button still sorts', async () => {
        const {onSortChange, onClick} = mount();
        await ready();
        const header = screen.getByTestId('dt-header-name');
        expect(header).toHaveAttribute('data-sort', 'none');

        await fireEvent.click(await screen.findByTestId('dt-header-action-name'));

        expect(onClick).toHaveBeenCalledTimes(1);
        expect(header, 'the action does not sort').toHaveAttribute('data-sort', 'none');
        expect(
            onSortChange.mock.calls.some(([s]) => s != null),
            'no sort reached the parent',
        ).toBe(false);

        // Positive control in the same mount: the sort button of the same header does sort.
        await fireEvent.click(screen.getByTestId('dt-sort-name'));
        await waitFor(() => expect(header).toHaveAttribute('data-sort', 'asc'));
        expect(onClick, 'and sorting does not run the action').toHaveBeenCalledTimes(1);
    });

    it('a function returning an action shows it', async () => {
        const onQty = vi.fn();
        mount({qtyAction: () => ({label: 'Qty action', icon: Plus, onClick: onQty, state: 'close-all'})});
        await ready('qty');

        const action = await screen.findByTestId('dt-header-action-qty');
        expect(action).toHaveAttribute('data-state', 'close-all');
        await fireEvent.click(action);
        expect(onQty).toHaveBeenCalledTimes(1);
    });

    it('a function returning null shows nothing', async () => {
        mount({qtyAction: () => null});
        await ready('qty');

        // Presence barrier: the sibling column's action is drawn, so the mechanism is live in this mount.
        expect(await screen.findByTestId('dt-header-action-name')).toBeInTheDocument();
        expect(screen.queryByTestId('dt-header-action-qty')).toBeNull();
        expect(screen.getByTestId('dt-header-qty').querySelector('[data-testid^="dt-header-action-"]')).toBeNull();
    });
});
