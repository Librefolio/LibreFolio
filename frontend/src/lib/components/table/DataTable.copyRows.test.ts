// @vitest-environment jsdom
/**
 * DataTable — «Copy ▾» of the selection bar (85 BTN-0d, Q-c and Q-d, the consultant's one button).
 *
 * In every table with the panel (`selectionPanel`), with a selection, one button `selection-copy`: the last of the safe
 * actions (a destructive one stays last, apart), no number of its own, `aria-haspopup="menu"` and `aria-expanded`, no
 * native title (its name is in its Tooltip). It opens a menu anchored to it with two items, in this order:
 * `selection-copy-rows` and `selection-copy-rows-header`, each naming the number of rows. An item runs and closes the menu;
 * a second press on the button closes it; Escape closes it and stops there — the selection stays. While a copy runs the
 * button is `aria-busy` and opens nothing.
 *   - **Every selected row**, the ones on other pages and the ones a page outside the table keeps (`fullData`) included,
 *     in the table's sort order: cells joined by tabs, rows by newlines.
 *   - **The bar counts them all** (`data-selected-count`, its presence): a selection on a page kept outside the table keeps
 *     the bar. The table's own actions take the same rows, each with its number (66 BULK-SEL).
 *   - **The same cells**: a row that is not drawn is drawn off screen through them, read, and taken away, so a masked
 *     value stays masked and no `[data-copy-row-id]` is left in the page — after a refused write neither.
 *   - **The heads** (the visible columns only, in their order) are a line of their own, with the second action alone.
 *   - `table.rows.copied` `{rows, header, chars}` when done, `table.copy.failed` `{kind: 'rows'}` when refused, read from
 *     the app's event ring (`window.__lf`), never from a text.
 *
 * Real timers: the copy waits for a turn of the page between the blocks it draws. The clipboard is mocked: the subject is
 * what is handed to it. A row is known to be off screen by the table's own page, read before the copy.
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';
import {Link2, Trash2} from 'lucide-svelte';
import {cleanup, fireEvent, render, screen, setupI18n, waitFor} from '$test/component';
import {setPrivacyEnabled} from '$lib/stores/app/privacyStore.svelte';
import {PRIVACY_PLACEHOLDER} from '$lib/utils/privacy/maskable';
import {formatCurrencyAmountPlain} from '$lib/utils/currency/currencyFormat';
import {alignedMinFraction} from '$lib/utils/core/formatFixed';
import DataTable from './DataTable.svelte';
import {formatCompactQuantityHtml} from '$lib/utils/core/quantityHtml';
import type {BulkAction, ColumnDef} from './types';

const clipboard = vi.hoisted(() => ({writeTextToClipboard: vi.fn<(text: string) => Promise<void>>()}));
vi.mock('$lib/utils/clipboard', async (importOriginal) => ({...(await importOriginal<object>()), writeTextToClipboard: clipboard.writeTextToClipboard}));

interface Row {
    id: string;
    name: string;
    value: number;
}

/** `n` rows r1…rn; the value falls as the number grows, so an order by value is the reverse of the data's. */
const rowsOf = (n: number): Row[] => Array.from({length: n}, (_, i) => ({id: `r${i + 1}`, name: `Asset ${i + 1}`, value: 1000 - i}));

const NAME: ColumnDef<Row> = {id: 'name', header: 'Name', type: 'text', cell: (r) => r.name, getValue: (r) => r.name};
const PLAIN_VALUE: ColumnDef<Row> = {id: 'value', header: 'Value', type: 'number', cell: (r) => r.value, getValue: (r) => r.value};
/** The real formatter, wealth-sensitive: masked while the privacy mode is on. */
const MASKED_VALUE: ColumnDef<Row> = {...PLAIN_VALUE, cell: (r) => formatCurrencyAmountPlain(r.value, 'EUR', {sensitivity: 'personal'})};
const NOTE: ColumnDef<Row> = {id: 'note', header: 'Note', type: 'text', cell: (r) => `note ${r.id}`, getValue: (r) => r.id, hiddenByDefault: true};

interface AppEventLike {
    seq: number;
    name: string;
    detail?: Record<string, unknown>;
}

function appEvents(): {events: AppEventLike[]; seq: () => number} {
    return (window as unknown as {__lf: {events: AppEventLike[]; seq: () => number}}).__lf;
}

async function eventAfter(since: number, name: string): Promise<AppEventLike> {
    let found: AppEventLike | undefined;
    await waitFor(() => {
        found = appEvents().events.find((event) => event.seq > since && event.name === name);
        expect(found, `the event ${name}`).toBeDefined();
    });
    return found!;
}

beforeAll(async () => {
    await setupI18n();
});

beforeEach(() => {
    clipboard.writeTextToClipboard.mockReset();
    clipboard.writeTextToClipboard.mockResolvedValue(undefined);
});

afterEach(() => {
    cleanup();
    setPrivacyEnabled(false);
});

function propsOf(key: string, props: Record<string, unknown> = {}) {
    return {
        data: rowsOf(12),
        columns: [NAME, PLAIN_VALUE],
        getRowId: (r: Row) => r.id,
        storageKey: key,
        enableActions: false,
        selectionPanel: true,
        bulkActions: [],
        defaultPageSize: 10,
        ...props,
    } as never;
}

function mount(key: string, props: Record<string, unknown> = {}) {
    return render(DataTable, {props: propsOf(key, props)});
}

const drawn = () => [...document.querySelectorAll<HTMLElement>('tbody tr[data-row-id]')].map((el) => el.dataset.rowId);
const offscreen = () => document.querySelectorAll('[data-copy-row-id]');
/** How many rows the bar says are selected: the copy takes them all. */
const copyCount = () => screen.getByTestId('selection-toolbar').getAttribute('data-selected-count');

/** Opens «Copy ▾». jsdom measures every box as zero, and an anchored menu closes itself on a zero box: the button gets a
 *  real one. */
async function openCopyMenu(): Promise<HTMLElement> {
    const button = screen.getByTestId('selection-copy');
    button.getBoundingClientRect = () => ({x: 10, y: 10, left: 10, top: 10, right: 90, bottom: 40, width: 80, height: 30, toJSON: () => ({})});
    await fireEvent.click(button);
    const menu = screen.getByTestId('context-menu');
    expect(button).toHaveAttribute('aria-expanded', 'true');
    return menu;
}

/** The items of the open menu, in order. */
const menuItems = () => [...screen.getByTestId('context-menu').querySelectorAll('[role="menuitem"]')].map((el) => el.getAttribute('data-testid') ?? '');

/** Chooses `item` of «Copy ▾» and returns what it handed to the clipboard, with its event. */
async function copy(item: 'selection-copy-rows' | 'selection-copy-rows-header' = 'selection-copy-rows') {
    const since = appEvents().seq();
    await openCopyMenu();
    await fireEvent.click(screen.getByTestId(item));
    const event = await eventAfter(since, 'table.rows.copied');
    expect(clipboard.writeTextToClipboard).toHaveBeenCalledTimes(1);
    return {text: clipboard.writeTextToClipboard.mock.calls[0][0], event};
}

describe('DataTable — «Copy ▾» in the selection bar', () => {
    it('is the last of the safe actions, before the destructive one, with no number of its own', async () => {
        const list: BulkAction<Row>[] = [
            {id: 'link', icon: Link2, label: 'Link', onClick: vi.fn()},
            {id: 'delete', icon: Trash2, label: 'Delete', variant: 'danger', onClick: vi.fn()},
        ];
        mount('copy-rows-bar', {bulkActions: list, initialSelectedIds: ['r1', 'r3']});
        const buttons = [...screen.getByTestId('selection-toolbar').querySelectorAll('button[data-testid]')].map((el) => el.getAttribute('data-testid'));
        expect(buttons.filter((id) => id !== 'selection-toolbar-clear')).toEqual(['toolbar-action-link', 'selection-copy', 'toolbar-action-delete']);
        const button = screen.getByTestId('selection-copy');
        expect(screen.queryByTestId('selection-copy-count')).toBeNull();
        expect(button).toHaveAttribute('aria-haspopup', 'menu');
        expect(button).toHaveAttribute('aria-expanded', 'false');
        expect(button).not.toHaveAttribute('aria-busy');
        expect(button.hasAttribute('title'), 'its name is in its Tooltip, not a native title').toBe(false);
        expect(screen.queryByTestId('context-menu'), 'nothing open before the press').toBeNull();
    });

    it('opens a menu of two items, in this order, each naming the number of rows', async () => {
        mount('copy-rows-menu', {initialSelectedIds: ['r1', 'r3', 'r11']});
        await openCopyMenu();
        expect(menuItems()).toEqual(['selection-copy-rows', 'selection-copy-rows-header']);
        for (const id of ['selection-copy-rows', 'selection-copy-rows-header']) expect(screen.getByTestId(id).textContent, `${id} says how many`).toMatch(/(^|\D)3(\D|$)/);
    });

    it('a second press closes it; an item runs once and closes it', async () => {
        mount('copy-rows-toggle', {initialSelectedIds: ['r1']});
        await openCopyMenu();
        await fireEvent.click(screen.getByTestId('selection-copy'));
        expect(screen.queryByTestId('context-menu')).toBeNull();
        expect(screen.getByTestId('selection-copy')).toHaveAttribute('aria-expanded', 'false');

        const {text} = await copy();
        expect(text).toBe('Asset 1\t1000');
        await waitFor(() => expect(screen.queryByTestId('context-menu')).toBeNull());
        expect(screen.getByTestId('selection-copy')).toHaveAttribute('aria-expanded', 'false');
    });

    it('Escape closes the menu and stops there: the selection stays, nothing is copied', async () => {
        mount('copy-rows-escape', {initialSelectedIds: ['r1', 'r3']});
        await openCopyMenu();
        await fireEvent.keyDown(screen.getByTestId('context-menu'), {key: 'Escape'});
        expect(screen.queryByTestId('context-menu')).toBeNull();
        expect(screen.getByTestId('selection-toolbar')).toHaveAttribute('data-selected-count', '2');
        expect(screen.getByTestId('dt-row-checkbox-r1')).toHaveAttribute('data-state', 'checked');
        expect(clipboard.writeTextToClipboard).not.toHaveBeenCalled();
        // The control: Escape in the bar, with no menu open, clears the selection.
        await fireEvent.keyDown(screen.getByTestId('selection-copy'), {key: 'Escape'});
        expect(screen.queryByTestId('selection-toolbar')).toBeNull();
    });

    it('is busy while a copy runs: aria-busy, and a press opens nothing; done, it is itself again', async () => {
        let release!: () => void;
        clipboard.writeTextToClipboard.mockImplementation(() => new Promise<void>((resolve) => (release = resolve)));
        mount('copy-rows-busy', {initialSelectedIds: ['r1', 'r11']});
        const since = appEvents().seq();
        await openCopyMenu();
        await fireEvent.click(screen.getByTestId('selection-copy-rows'));
        await waitFor(() => expect(clipboard.writeTextToClipboard).toHaveBeenCalledTimes(1));
        const button = screen.getByTestId('selection-copy');
        await waitFor(() => expect(button).toHaveAttribute('aria-busy', 'true'));
        await fireEvent.click(button);
        expect(screen.queryByTestId('context-menu'), 'busy: no menu').toBeNull();

        release();
        await eventAfter(since, 'table.rows.copied');
        await waitFor(() => expect(screen.getByTestId('selection-copy')).not.toHaveAttribute('aria-busy'));
        expect(clipboard.writeTextToClipboard).toHaveBeenCalledTimes(1);
        await openCopyMenu();
        expect(menuItems()).toHaveLength(2);
    });

    it('is there in a table with no action of its own, and only with a selection', async () => {
        mount('copy-rows-bare');
        expect(screen.queryByTestId('selection-copy')).toBeNull();
        await fireEvent.click(screen.getByTestId('dt-row-checkbox-r2'));
        expect(screen.getByTestId('selection-copy')).toBeInTheDocument();
        await fireEvent.click(screen.getByTestId('dt-row-checkbox-r2'));
        expect(screen.queryByTestId('selection-copy')).toBeNull();
    });

    it('is not drawn without the panel', async () => {
        mount('copy-rows-no-panel', {selectionPanel: false, initialSelectedIds: ['r1']});
        expect(screen.getByTestId('dt-row-checkbox-r1'), 'barrier: r1 is selected').toHaveAttribute('data-state', 'checked');
        expect(screen.queryByTestId('selection-copy')).toBeNull();
    });
});

describe('DataTable — the rows copied', () => {
    it('the selected rows of this page: cells by tabs, rows by newlines, in the order of the table, no head', async () => {
        mount('copy-rows-page', {initialSelectedIds: ['r3', 'r1']});
        const {text, event} = await copy();
        expect(text).toBe('Asset 1\t1000\nAsset 3\t998');
        expect(event.detail).toEqual({rows: 2, header: false, chars: text.length});
        // The selection stays: a copy takes nothing.
        expect(screen.getByTestId('dt-row-checkbox-r1')).toHaveAttribute('data-state', 'checked');
    });

    it('a row of another page too, and nothing of it is left in the page', async () => {
        mount('copy-rows-pages', {initialSelectedIds: ['r11', 'r2']});
        expect(drawn(), 'barrier: r11 is on the second page').not.toContain('r11');
        expect(copyCount()).toBe('2');
        const {text, event} = await copy();
        expect(text).toBe('Asset 2\t999\nAsset 11\t990');
        expect(event.detail).toEqual({rows: 2, header: false, chars: text.length});
        expect(offscreen()).toHaveLength(0);
        expect(drawn(), 'the table’s own rows are as they were').not.toContain('r11');
    });

    it('in the table’s sort order, the rows of other pages in their place', async () => {
        mount('copy-rows-sorted', {initialSelectedIds: ['r1', 'r5', 'r12']});
        await fireEvent.click(screen.getByTestId('dt-sort-value'));
        await waitFor(() => expect(screen.getByTestId('dt-header-value')).toHaveAttribute('data-sort', 'asc'));
        expect(drawn(), 'barrier: ascending by value, r1 is on the second page').not.toContain('r1');
        expect((await copy()).text).toBe('Asset 12\t989\nAsset 5\t996\nAsset 1\t1000');
    });

    it('more rows off screen than one block, all of them, in order', async () => {
        const ids = rowsOf(130).map((r) => r.id);
        mount('copy-rows-blocks', {data: rowsOf(130), initialSelectedIds: ids});
        expect(copyCount()).toBe('130');
        const {text, event} = await copy();
        const lines = text.split('\n');
        expect(lines).toHaveLength(130);
        expect(lines).toEqual(rowsOf(130).map((r) => `${r.name}\t${r.value}`));
        expect(event.detail).toMatchObject({rows: 130});
        expect(offscreen()).toHaveLength(0);
    });

    it('a row of a page kept outside the table (fullData), beside one drawn', async () => {
        const all = rowsOf(4);
        mount('copy-rows-full-data', {data: all.slice(0, 2), fullData: all, initialSelectedIds: ['r1', 'r4']});
        expect(drawn()).toEqual(['r1', 'r2']);
        expect(copyCount()).toBe('2');
        expect((await copy()).text).toBe('Asset 1\t1000\nAsset 4\t997');
        expect(offscreen()).toHaveLength(0);
    });

    it('rows of pages kept outside the table alone (fullData): the bar is there and copies them', async () => {
        const all = rowsOf(4);
        mount('copy-rows-full-data-only', {data: all.slice(0, 2), fullData: all, initialSelectedIds: ['r3', 'r4']});
        expect(drawn()).toEqual(['r1', 'r2']);
        expect(screen.getByTestId('selection-toolbar')).toHaveAttribute('data-selected-count', '2');
        expect((await copy()).text).toBe('Asset 3\t998\nAsset 4\t997');
        expect(offscreen()).toHaveLength(0);
    });

    it('a selected row read from selectionData, out of data (a closed group’s charge): counted and copied', async () => {
        const all = rowsOf(3);
        mount('copy-rows-selection-data', {data: all.slice(0, 2), selectionData: all, initialSelectedIds: ['r1', 'r3']});
        expect(drawn()).toEqual(['r1', 'r2']);
        expect(screen.getByTestId('selection-toolbar')).toHaveAttribute('data-selected-count', '2');
        expect(copyCount()).toBe('2');
        expect((await copy()).text).toBe('Asset 1\t1000\nAsset 3\t998');
        expect(offscreen()).toHaveLength(0);
    });

    it('the bar and the table’s own actions take every selected row, the pages it does not hold included (fullData, 66 BULK-SEL)', async () => {
        const all = rowsOf(4);
        const link = vi.fn();
        const list: BulkAction<Row>[] = [{id: 'link', icon: Link2, label: 'Link', onClick: link}];
        const props = {data: all.slice(0, 2), fullData: all, bulkActions: list, initialSelectedIds: ['r1', 'r3', 'r4']};
        const {rerender} = mount('copy-rows-full-data-counts', props);
        expect(screen.getByTestId('selection-toolbar')).toHaveAttribute('data-selected-count', '3');
        expect(copyCount()).toBe('3');
        expect(screen.getByTestId('toolbar-action-link-count').textContent?.trim()).toBe('3');
        await fireEvent.click(screen.getByTestId('toolbar-action-link'));
        expect(link).toHaveBeenCalledExactlyOnceWith([expect.objectContaining({id: 'r1'}), expect.objectContaining({id: 'r3'}), expect.objectContaining({id: 'r4'})]);

        // The next page: the same selection, the same rows for the action.
        await rerender({data: all.slice(2)} as never);
        expect(screen.getByTestId('selection-toolbar')).toHaveAttribute('data-selected-count', '3');
        expect(screen.getByTestId('toolbar-action-link-count').textContent?.trim()).toBe('3');

        // The × clears them all, the ones on the other page too.
        await fireEvent.click(screen.getByTestId('selection-toolbar-clear'));
        expect(screen.queryByTestId('selection-toolbar')).toBeNull();
        await rerender({data: all.slice(0, 2)} as never);
        expect(screen.getByTestId('dt-row-checkbox-r1')).toHaveAttribute('data-state', 'unchecked');
        expect(screen.queryByTestId('selection-toolbar')).toBeNull();
    });

    it('a selection changed since: only what is selected now', async () => {
        mount('copy-rows-changes', {initialSelectedIds: ['r1', 'r11']});
        await fireEvent.click(screen.getByTestId('dt-row-checkbox-r1'));
        await fireEvent.click(screen.getByTestId('dt-row-checkbox-r4'));
        expect((await copy()).text).toBe('Asset 4\t997\nAsset 11\t990');
    });

    it('a hidden column is not in the rows', async () => {
        mount('copy-rows-hidden', {columns: [NAME, NOTE, PLAIN_VALUE], initialSelectedIds: ['r1', 'r11']});
        expect(screen.queryByTestId('dt-header-note'), 'barrier: the note column is hidden').toBeNull();
        expect((await copy()).text).toBe('Asset 1\t1000\nAsset 11\t990');
    });
});

describe('DataTable — copy with the header', () => {
    it('puts the visible heads first, on one line, and no hidden column', async () => {
        mount('copy-header', {columns: [NAME, NOTE, PLAIN_VALUE], initialSelectedIds: ['r1', 'r11']});
        expect(screen.queryByTestId('dt-header-note'), 'barrier: the note column is hidden').toBeNull();
        const {text, event} = await copy('selection-copy-rows-header');
        expect(text).toBe('Name\tValue\nAsset 1\t1000\nAsset 11\t990');
        expect(event.detail).toEqual({rows: 2, header: true, chars: text.length});
    });

    it('a head is its words: not its sort mark, nor its tooltip', async () => {
        mount('copy-header-words', {columns: [{...NAME, headerTooltip: 'What the name is'}, PLAIN_VALUE], initialSelectedIds: ['r1']});
        await fireEvent.click(screen.getByTestId('dt-sort-name'));
        await waitFor(() => expect(screen.getByTestId('dt-header-name')).toHaveAttribute('data-sort', 'asc'));
        expect((await copy('selection-copy-rows-header')).text.split('\n')[0]).toBe('Name\tValue');
    });
});

describe('DataTable — the privacy mode', () => {
    it('a row of another page is copied with its mask, never the number', async () => {
        setPrivacyEnabled(true);
        mount('copy-rows-privacy', {columns: [NAME, MASKED_VALUE], initialSelectedIds: ['r1', 'r11']});
        const shown = document.querySelector('tr[data-row-id="r1"] td[data-column-id="value"]')?.textContent?.trim() ?? '';
        expect(shown, 'barrier: the cell on screen shows the mask').toContain(PRIVACY_PLACEHOLDER);
        expect(drawn(), 'barrier: r11 is not drawn').not.toContain('r11');
        const {text} = await copy();
        const [first, other] = text.split('\n').map((line) => line.split('\t'));
        expect(first[0]).toBe('Asset 1');
        expect(other[0], 'barrier: the off-screen row was read').toBe('Asset 11');
        expect(other[1]).toBe(first[1]);
        expect(other[1]).toContain(PRIVACY_PLACEHOLDER);
        expect(text).not.toMatch(/990|1[.,\s]?000/);
    });

    it('with the privacy mode off the same cells give the number (the mask above is the mode’s)', async () => {
        mount('copy-rows-privacy-off', {columns: [NAME, MASKED_VALUE], initialSelectedIds: ['r11']});
        await fireEvent.click(screen.getByTestId('dt-row-checkbox-r1'));
        const {text} = await copy();
        expect(text.split('\n')[1]).toMatch(/^Asset 11\t.*990/);
    });
});

describe('DataTable — a refused write', () => {
    it.each([
        {name: 'rejects', refuse: () => clipboard.writeTextToClipboard.mockRejectedValue(new Error('denied'))},
        {
            name: 'throws at once',
            refuse: () =>
                clipboard.writeTextToClipboard.mockImplementation(() => {
                    throw new Error('no clipboard');
                }),
        },
    ])('a write that $name publishes table.copy.failed, leaves nothing behind, and the action can be tried again', async ({refuse}) => {
        refuse();
        mount('copy-rows-refused', {initialSelectedIds: ['r1', 'r11']});
        const since = appEvents().seq();
        await openCopyMenu();
        await fireEvent.click(screen.getByTestId('selection-copy-rows'));
        expect((await eventAfter(since, 'table.copy.failed')).detail).toEqual({kind: 'rows'});
        expect(clipboard.writeTextToClipboard.mock.calls[0][0], 'barrier: the off-screen row was drawn and read').toContain('Asset 11');
        expect(appEvents().events.some((event) => event.seq > since && event.name === 'table.rows.copied')).toBe(false);
        expect(offscreen()).toHaveLength(0);

        clipboard.writeTextToClipboard.mockReset();
        clipboard.writeTextToClipboard.mockResolvedValue(undefined);
        await waitFor(() => expect(screen.getByTestId('selection-copy')).not.toHaveAttribute('aria-busy'));
        expect((await copy()).text).toBe('Asset 1\t1000\nAsset 11\t990');
    });
});

describe('DataTable — a table taken away while it copies', () => {
    it('leaves no row behind', async () => {
        const {unmount} = mount('copy-rows-gone', {initialSelectedIds: ['r1', 'r11']});
        await openCopyMenu();
        screen.getByTestId('selection-copy-rows').click();
        unmount();
        await waitFor(() => expect(offscreen()).toHaveLength(0));
        expect(document.querySelector('.offscreen-rows')).toBeNull();
    });
});

/**
 * The row menu's «Copy N rows» (`context-menu-copy-rows`): on a selected row while two or more rows are selected, in a
 * table with the panel, the last item, after copy-row. It copies what the bar's first item copies, with the same event
 * (a phone's bar at the top has no «Copy ▾»: the menu of a row is where the selection is copied there).
 */
describe('DataTable — «Copy N rows» in the row menu', () => {
    /** Right-click on the name cell of `id`; returns the menu's item ids in order. */
    async function rowMenuOf(id: string): Promise<string[]> {
        const cell = document.querySelector<HTMLElement>(`tr[data-row-id="${id}"] td.td-data[data-column-id="name"]`);
        if (!cell) throw new Error(`row ${id} is not drawn`);
        await fireEvent.contextMenu(cell, {clientX: 40, clientY: 60});
        return menuItems();
    }

    it('on a selected row with another selected: last, after copy-row; it copies every selected row and closes', async () => {
        mount('copy-rows-row-menu', {initialSelectedIds: ['r1', 'r11']});
        expect(drawn(), 'barrier: r11 is on another page').not.toContain('r11');
        const items = await rowMenuOf('r1');
        expect(items.slice(-2)).toEqual(['context-menu-copy-row', 'context-menu-copy-rows']);
        expect(screen.getByTestId('context-menu-copy-rows').textContent, 'it says how many').toMatch(/(^|\D)2(\D|$)/);

        const since = appEvents().seq();
        await fireEvent.click(screen.getByTestId('context-menu-copy-rows'));
        const event = await eventAfter(since, 'table.rows.copied');
        expect(clipboard.writeTextToClipboard).toHaveBeenCalledExactlyOnceWith('Asset 1\t1000\nAsset 11\t990');
        expect(event.detail).toEqual({rows: 2, header: false, chars: 'Asset 1\t1000\nAsset 11\t990'.length});
        await waitFor(() => expect(screen.queryByTestId('context-menu')).toBeNull());
        expect(offscreen()).toHaveLength(0);
        expect(screen.getByTestId('selection-toolbar'), 'the selection stays').toHaveAttribute('data-selected-count', '2');
    });

    it('not on a row that is not selected, though two others are', async () => {
        mount('copy-rows-row-menu-other', {initialSelectedIds: ['r1', 'r3']});
        const items = await rowMenuOf('r2');
        expect(items.at(-1), 'barrier: the menu is the row’s').toBe('context-menu-copy-row');
        expect(items).not.toContain('context-menu-copy-rows');
    });

    it('not with one row selected', async () => {
        mount('copy-rows-row-menu-one', {initialSelectedIds: ['r1']});
        const items = await rowMenuOf('r1');
        expect(items.at(-1)).toBe('context-menu-copy-row');
        expect(items).not.toContain('context-menu-copy-rows');
    });

    it('not in a table without the panel', async () => {
        mount('copy-rows-row-menu-no-panel', {selectionPanel: false, initialSelectedIds: ['r1', 'r2']});
        expect(screen.getByTestId('dt-row-checkbox-r2'), 'barrier: two rows are selected').toHaveAttribute('data-state', 'checked');
        const items = await rowMenuOf('r1');
        expect(items.at(-1)).toBe('context-menu-copy-row');
        expect(items).not.toContain('context-menu-copy-rows');
    });

    it('follows the selection: a second tick brings it, unticking takes it away', async () => {
        mount('copy-rows-row-menu-follows', {initialSelectedIds: ['r1']});
        await fireEvent.click(screen.getByTestId('dt-row-checkbox-r2'));
        expect(await rowMenuOf('r1')).toContain('context-menu-copy-rows');
        await fireEvent.keyDown(window, {key: 'Escape'});
        await waitFor(() => expect(screen.queryByTestId('context-menu')).toBeNull());
        await fireEvent.click(screen.getByTestId('dt-row-checkbox-r2'));
        expect(await rowMenuOf('r1')).not.toContain('context-menu-copy-rows');
    });
});

/**
 * When the write starts (the review, 85 BTN-0d): on plain HTTP a browser copies only inside the tap. With every selected row
 * on screen the write starts in the item's click itself, before anything is awaited; with a row of another page that row is
 * drawn first (awaited), so the write comes after. The click is dispatched synchronously and the clipboard read at once,
 * with no wait in between.
 */
describe('DataTable — the write starts inside the click when it can', () => {
    async function chooseNow(item: 'selection-copy-rows' | 'selection-copy-rows-header') {
        await openCopyMenu();
        screen.getByTestId(item).click();
    }

    it.each(['selection-copy-rows', 'selection-copy-rows-header'] as const)('%s, every row on this page: the write is already under way', async (item) => {
        mount('copy-rows-sync', {initialSelectedIds: ['r1', 'r3']});
        await chooseNow(item);
        expect(clipboard.writeTextToClipboard).toHaveBeenCalledTimes(1);
        expect(clipboard.writeTextToClipboard.mock.calls[0][0]).toMatch(/Asset 1\t1000\nAsset 3\t998$/);
    });

    it('the row menu’s «Copy N rows», every row on this page: the same', async () => {
        mount('copy-rows-sync-row-menu', {initialSelectedIds: ['r1', 'r3']});
        await fireEvent.contextMenu(document.querySelector<HTMLElement>('tr[data-row-id="r1"] td.td-data')!, {clientX: 40, clientY: 60});
        screen.getByTestId('context-menu-copy-rows').click();
        expect(clipboard.writeTextToClipboard).toHaveBeenCalledExactlyOnceWith('Asset 1\t1000\nAsset 3\t998');
    });

    it('a row of another page: drawn first, the write after', async () => {
        mount('copy-rows-async', {initialSelectedIds: ['r1', 'r11']});
        expect(drawn(), 'barrier: r11 is on another page').not.toContain('r11');
        await chooseNow('selection-copy-rows');
        expect(clipboard.writeTextToClipboard, 'not before the other page’s row is drawn').not.toHaveBeenCalled();
        await waitFor(() => expect(clipboard.writeTextToClipboard).toHaveBeenCalledExactlyOnceWith('Asset 1\t1000\nAsset 11\t990'));
    });
});

/**
 * DF-8h-4b: a column that lines up its decimals copies whole. A row on screen copies what its page shows; a row of another
 * page is drawn off screen in a block counted as a page of its own (`DataTableOffscreenRows`), and its compact number
 * copies the whole value of its `data-copy-text`, never the two decimals it shows.
 */
describe('DataTable — «Copy ▾» with a column whose decimals line up (DF-8h-4b)', () => {
    const quantities = ['1', '2', '3', '4', '5', '6', '7', '8', '9', '10', '3.14159', '12'];
    const QTY = {
        id: 'qty',
        header: 'Quantity',
        type: 'number',
        cell: (row: Row, ctx?: {fractionDigits?: number}) => ({type: 'html' as const, html: formatCompactQuantityHtml(quantities[Number(row.id.slice(1)) - 1], {locale: 'en-US', minFraction: alignedMinFraction(quantities[Number(row.id.slice(1)) - 1], ctx?.fractionDigits ?? 0)})}),
        getValue: (row: Row) => row.value,
        alignDecimals: (row: Row) => quantities[Number(row.id.slice(1)) - 1],
    } as unknown as ColumnDef<Row>;

    it('a row of another page copies its whole quantity; a row on screen copies what its page shows', async () => {
        mount('copy-rows-aligned', {columns: [NAME, QTY], initialSelectedIds: ['r1', 'r11']});
        const {text} = await copy();
        const [first, eleventh] = text.split('\n');
        expect(first).toBe('Asset 1\t1');
        expect(eleventh).toBe('Asset 11\t3.14159');
    });
});
