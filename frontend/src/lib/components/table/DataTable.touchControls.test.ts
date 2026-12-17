// @vitest-environment jsdom
/**
 * DataTable — a finger on a row (85 BTN-0d, D6): one gesture for every table, a long press opens the row menu.
 *
 * - **500 ms on a cell open the menu**, from the table's own timer (iOS sends no `contextmenu`), marked as a finger's
 *   (`data-origin="finger"`). It selects nothing, opens nothing and is no double click: `onRowClick`, `onRowDoubleClick`
 *   and the selection stay still, whatever the table. Android's `contextmenu` before the timer opens the menu and stops
 *   the timer; after it, it opens nothing more (the menu keeps the cell of the press). Over 10 px, a second finger and
 *   `touchcancel` stop the press; a table taken away mid-press opens nothing.
 * - **On a control of the row** the press is the control's: a standard button (`ROW_TOUCH_CONTROLS`, `.lf-btn`) shows its
 *   name, a field keeps the browser's menu. A hand-written `<button>` has no long press of its own yet: the row's menu.
 *   The row's `contextmenu` on a standard button during a touch is cancelled and opens nothing.
 * - **In a cell whose content sits in a `Tooltip`** (it stops `touchstart`) the press is heard too, in the capture phase,
 *   and the tooltip it opened closes with the menu — when the timer opens it and when Android's `contextmenu` does.
 * - **The click of the release** neither opens the row nor chooses the item under the finger.
 * - **What is in the finger's menu** of a table with nothing of its own: the copies alone. A row with nothing to do, to
 *   select or to copy has no menu: the touch is not marked (`dt-touching`) and the `contextmenu` is the browser's.
 *
 * The gesture itself (tolerance, windows, timers) is `rowTouch.test.ts`; here, its wiring into the table. Only
 * `touchstart` is fired on the button, never a `pointerdown`: `pressable` stops a touch press's `contextmenu` at the
 * button by itself, and this file is about the row's own branch, which must hold for any standard button of a row.
 * The clock is faked and stepped; rows are addressed by `tr[data-row-id]`, never by position. An item of a menu the
 * timer opened is chosen as a finger does: a `pointerdown`, then the click.
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';
import {createRawSnippet, flushSync} from 'svelte';
import {Download, Pencil} from 'lucide-svelte';
import {cleanup, fireEvent, render, screen, setupI18n, within} from '$test/component';
import Button from '$lib/components/ui/button/Button.svelte';
import Tooltip from '$lib/components/ui/feedback/Tooltip.svelte';
import DataTable from './DataTable.svelte';
import type {ColumnDef, RowAction} from './types';
import {keepSvelteEventTimerOffTheFakeClock} from '$test/svelteTimers';

interface Row {
    id: string;
    name: string;
}

const ROWS: Row[] = [
    {id: 'r1', name: 'First'},
    {id: 'r2', name: 'Second'},
];

const NAME: ColumnDef<Row> = {id: 'name', header: 'Name', type: 'text', cell: (r) => r.name, getValue: (r) => r.name};

const COLUMNS: ColumnDef<Row>[] = [
    NAME,
    {
        id: 'open',
        header: 'Open',
        type: 'custom',
        cell: (r) => ({type: 'custom', component: Button, props: {label: `Open ${r.name}`, icon: Download, display: 'icon', size: 'sm', variant: 'ghost', 'data-testid': `probe-open-${r.id}`}}),
    },
    {
        id: 'raw',
        header: 'Raw',
        type: 'custom',
        // A hand-written button, not yet migrated to the standard one.
        cell: (r) => ({type: 'html', html: `<button type="button" data-testid="probe-raw-${r.id}">Raw</button>`}),
    },
    {id: 'field', header: 'Field', type: 'text', cell: (r) => ({type: 'editable-text', value: `note ${r.id}`, onchange: vi.fn()}), getValue: (r) => r.id},
    {
        id: 'tip',
        header: 'Tip',
        type: 'custom',
        // Content inside the real Tooltip, which stops its touchstart.
        cell: (r) => ({type: 'custom', component: Tooltip, props: {text: `Tip of ${r.name}`, children: createRawSnippet(() => ({render: () => `<span data-testid="probe-tip-${r.id}">?</span>`}))}}),
    },
];

const ROW_ACTIONS: RowAction<Row>[] = [{id: 'edit', label: 'Edit', icon: Pencil, onClick: vi.fn(), testid: 'act-edit'}];

beforeAll(async () => {
    await setupI18n();
});

beforeEach(() => {
    vi.useFakeTimers();
    keepSvelteEventTimerOffTheFakeClock();
});

afterEach(() => {
    vi.runOnlyPendingTimers();
    cleanup();
    vi.useRealTimers();
});

async function advance(ms: number) {
    await vi.advanceTimersByTimeAsync(ms);
    flushSync();
}

function row(id: string): HTMLElement {
    const el = document.querySelector<HTMLElement>(`tbody tr[data-row-id="${id}"]`);
    if (!el) throw new Error(`row ${id} is not rendered`);
    return el;
}

function cellOf(id: string, columnId: string): HTMLElement {
    const el = row(id).querySelector<HTMLElement>(`td.td-data[data-column-id="${columnId}"]`);
    if (!el) throw new Error(`no ${columnId} cell in ${id}`);
    return el;
}

const nameCell = (id: string) => cellOf(id, 'name');

function mount(key: string, props: Record<string, unknown> = {}) {
    const onSelectionChange = vi.fn();
    const onRowClick = vi.fn();
    const onRowDoubleClick = vi.fn();
    const {unmount} = render(DataTable, {
        data: ROWS,
        columns: COLUMNS as ColumnDef<unknown>[],
        getRowId: ((r: Row) => r.id) as (row: unknown) => string,
        storageKey: key,
        enableSelection: true,
        onSelectionChange,
        onRowClick,
        onRowDoubleClick,
        ...props,
    });
    return {onSelectionChange, onRowClick, onRowDoubleClick, unmount};
}

/** The menu's entries in DOM order: each item's test id, a separator as `—`. */
function menuOrder(): string[] {
    return [...screen.getByTestId('context-menu').querySelectorAll('[role="menuitem"], hr')].map((el) => (el.tagName === 'HR' ? '—' : (el.getAttribute('data-testid') ?? '?')));
}

/** A finger rests on `target` for `ms`, and stays down. */
async function hold(target: Element, ms = 500) {
    await fireEvent.touchStart(target, {touches: [{clientX: 120, clientY: 300}]});
    await advance(ms);
}

function expectFingerMenu() {
    expect(screen.getByTestId('context-menu')).toHaveAttribute('data-origin', 'finger');
}

/** A finger's tap on a menu item: the press first, so the click is the user's own. */
async function tapItem(testId: string) {
    const item = screen.getByTestId(testId);
    await fireEvent.pointerDown(item);
    await fireEvent.click(item);
}

describe('DataTable — a long press on a row opens its menu, whatever the table (85 BTN-0d)', () => {
    it('500 ms on a cell open a finger’s menu; nothing is selected, opened or double-clicked', async () => {
        const {onSelectionChange, onRowClick, onRowDoubleClick} = mount('touch-menu', {rowActions: ROW_ACTIONS});
        onSelectionChange.mockClear();
        await hold(nameCell('r1'), 499);
        expect(screen.queryByTestId('context-menu'), 'not before 500 ms').toBeNull();
        await advance(1);
        expectFingerMenu();
        expect(menuOrder()).toEqual(['act-edit', '—', 'context-menu-select', 'context-menu-copy-cell', 'context-menu-copy-row']);
        await fireEvent.touchEnd(nameCell('r1'));
        await fireEvent.click(nameCell('r1'));
        expect(row('r1')).toHaveAttribute('data-selected', 'false');
        expect(onSelectionChange).not.toHaveBeenCalled();
        expect(onRowClick).not.toHaveBeenCalled();
        expect(onRowDoubleClick).not.toHaveBeenCalled();
        expectFingerMenu();
    });

    it('a table with neither actions nor selection: the copies alone, and no double click', async () => {
        const {onRowDoubleClick} = mount('touch-menu-bare', {enableSelection: false, rowActions: []});
        await hold(nameCell('r1'));
        expectFingerMenu();
        expect(menuOrder()).toEqual(['context-menu-copy-cell', 'context-menu-copy-row']);
        expect(onRowDoubleClick).not.toHaveBeenCalled();
    });

    it('enableContextMenu={false}: the copies alone, though the row has actions and can be selected', async () => {
        mount('touch-menu-off', {enableContextMenu: false, rowActions: ROW_ACTIONS});
        await hold(nameCell('r1'));
        expectFingerMenu();
        expect(menuOrder()).toEqual(['context-menu-copy-cell', 'context-menu-copy-row']);
    });

    it('a row that cannot be selected opens the menu too, without the selection', async () => {
        mount('touch-menu-unselectable', {rowActions: ROW_ACTIONS, isRowSelectable: ((r: Row) => r.id !== 'r1') as (row: unknown) => boolean});
        await hold(nameCell('r1'));
        expectFingerMenu();
        expect(menuOrder()).toEqual(['act-edit', '—', 'context-menu-copy-cell', 'context-menu-copy-row']);
    });

    it('a row with nothing to offer and nothing to copy opens no empty menu', async () => {
        mount('touch-menu-empty', {
            data: [{id: 'r1', name: ''}],
            columns: [NAME] as ColumnDef<unknown>[],
            enableSelection: false,
            rowActions: [],
        });
        expect(row('r1').textContent?.trim(), 'barrier: the row shows nothing').toBe('');
        await hold(nameCell('r1'));
        expect(screen.queryByTestId('context-menu')).toBeNull();
        expect(row('r1').closest('tbody')!.classList.contains('dt-touching'), 'the browser keeps its text selection there').toBe(false);
        expect(await fireEvent.contextMenu(nameCell('r1')), 'the browser’s own menu is not cancelled').toBe(true);
        expect(screen.queryByTestId('context-menu')).toBeNull();
    });

    it.each([
        {name: 'an action', props: {rowActions: ROW_ACTIONS, enableSelection: false}, items: ['act-edit']},
        {name: 'a selection', props: {rowActions: [], enableSelection: true}, items: ['context-menu-select']},
    ])('an empty row with $name has its menu, of that alone', async ({props, items}) => {
        mount('touch-menu-empty-with', {data: [{id: 'r1', name: ''}], columns: [NAME] as ColumnDef<unknown>[], ...props});
        await hold(nameCell('r1'));
        expectFingerMenu();
        expect(menuOrder()).toEqual(items);
    });

    it.each([
        {name: 'a tap', act: () => fireEvent.touchEnd(nameCell('r1'))},
        {name: 'touchcancel', act: () => fireEvent.touchCancel(nameCell('r1'))},
        {name: 'a move over 10 px', act: () => fireEvent.touchMove(nameCell('r1'), {touches: [{clientX: 120, clientY: 311}]})},
        {
            name: 'a second finger',
            act: () =>
                fireEvent.touchStart(nameCell('r1'), {
                    touches: [
                        {clientX: 120, clientY: 300},
                        {clientX: 180, clientY: 340},
                    ],
                }),
        },
    ])('$name stops it', async ({act}) => {
        mount('touch-menu-stopped', {rowActions: ROW_ACTIONS});
        await hold(nameCell('r1'), 300);
        await act();
        await advance(1_000);
        expect(screen.queryByTestId('context-menu')).toBeNull();
    });

    it('a move within 10 px does not', async () => {
        mount('touch-menu-still', {rowActions: ROW_ACTIONS});
        await hold(nameCell('r1'), 300);
        await fireEvent.touchMove(nameCell('r1'), {touches: [{clientX: 126, clientY: 308}]});
        await advance(200);
        expectFingerMenu();
    });

    it('a contextmenu before the timer opens the menu and stops the timer: closed, it stays closed', async () => {
        mount('touch-menu-android-first', {rowActions: ROW_ACTIONS});
        await hold(nameCell('r1'), 300);
        expect(await fireEvent.contextMenu(nameCell('r1'), {clientX: 120, clientY: 300}), 'the browser’s menu is cancelled').toBe(false);
        expectFingerMenu();
        await fireEvent.keyDown(window, {key: 'Escape'});
        flushSync();
        expect(screen.queryByTestId('context-menu')).toBeNull();
        await advance(1_000);
        expect(screen.queryByTestId('context-menu'), 'the timer opened a second menu').toBeNull();
    });

    it('a contextmenu after the timer is cancelled and opens nothing more: the menu keeps the cell of the press', async () => {
        mount('touch-menu-android-late', {rowActions: ROW_ACTIONS});
        await hold(nameCell('r1'));
        const menu = screen.getByTestId('context-menu');
        // On the selection cell: were the menu opened again there, «Copy cell» would go.
        expect(await fireEvent.contextMenu(screen.getByTestId('dt-select-cell-r1'), {clientX: 10, clientY: 300})).toBe(false);
        flushSync();
        expect(screen.getByTestId('context-menu')).toBe(menu);
        expect(menuOrder()).toContain('context-menu-copy-cell');

        // And when it comes just after the lift (some browsers).
        await fireEvent.touchEnd(nameCell('r1'));
        await advance(50);
        expect(await fireEvent.contextMenu(screen.getByTestId('dt-select-cell-r1'), {clientX: 10, clientY: 300})).toBe(false);
        flushSync();
        expect(menuOrder()).toContain('context-menu-copy-cell');
    });

    it('the click of the release chooses no item of the menu; the next press does', async () => {
        const onEdit = vi.fn();
        mount('touch-menu-release', {rowActions: [{...ROW_ACTIONS[0], onClick: onEdit}]});
        await hold(nameCell('r1'));
        await fireEvent.touchEnd(nameCell('r1'));
        await fireEvent.click(screen.getByTestId('act-edit'));
        expect(onEdit).not.toHaveBeenCalled();
        expectFingerMenu();
        await tapItem('act-edit');
        expect(onEdit).toHaveBeenCalledTimes(1);
        expect(onEdit.mock.calls[0][0]).toMatchObject({id: 'r1'});
    });

    it('400 ms after the lift a click is the user’s, with no pointerdown seen', async () => {
        const {onRowClick} = mount('touch-menu-window', {rowActions: ROW_ACTIONS});
        await hold(nameCell('r1'));
        await fireEvent.touchEnd(nameCell('r1'));
        await advance(400);
        await fireEvent.click(nameCell('r2'));
        expect(onRowClick).toHaveBeenCalledTimes(1);
        expect(onRowClick.mock.calls[0][0]).toMatchObject({id: 'r2'});
    });

    it('a table taken away during the press opens nothing and leaves no timer', async () => {
        const {unmount} = mount('touch-menu-destroyed', {rowActions: ROW_ACTIONS});
        // Let whatever the mount itself scheduled run out, so what is counted is the press.
        await advance(2_000);
        const before = vi.getTimerCount();
        await hold(nameCell('r1'), 100);
        expect(vi.getTimerCount(), 'barrier: the press is timed').toBeGreaterThan(before);
        unmount();
        expect(vi.getTimerCount()).toBeLessThanOrEqual(before);
        await advance(1_000);
        expect(screen.queryByTestId('context-menu')).toBeNull();
    });
});

describe('DataTable — a long press in a cell whose content sits in a Tooltip', () => {
    it('opens the menu, though the Tooltip stops the touch, and the tooltip it opened closes', async () => {
        mount('touch-tooltip-cell', {rowActions: ROW_ACTIONS});
        const trigger = screen.getByTestId('probe-tip-r1');
        await hold(trigger, 100);
        const tip = screen.getByTestId('tooltip-content');
        expect(tip.textContent?.trim(), 'barrier: the touch opened the cell’s tooltip').toBe('Tip of First');
        expect(tip, 'barrier: it can be dismissed').toHaveAttribute('data-dismissable', 'true');
        await advance(400);
        expectFingerMenu();
        expect(screen.queryByTestId('tooltip-content')).toBeNull();
    });

    it('a contextmenu before the timer (Android): one finger’s menu, the tooltip closed, the release’s click dropped, and the timer opens nothing more', async () => {
        const {onRowClick} = mount('touch-tooltip-android-first', {rowActions: ROW_ACTIONS});
        const trigger = screen.getByTestId('probe-tip-r1');
        await hold(trigger, 100);
        const tip = screen.getByTestId('tooltip-content');
        expect(tip.textContent?.trim(), 'barrier: the touch opened the cell’s tooltip').toBe('Tip of First');
        expect(tip, 'barrier: it can be dismissed').toHaveAttribute('data-dismissable', 'true');

        expect(await fireEvent.contextMenu(trigger, {clientX: 120, clientY: 300}), 'the browser’s menu is cancelled').toBe(false);
        flushSync();
        expectFingerMenu();
        const menu = screen.getByTestId('context-menu');
        expect(screen.queryByTestId('tooltip-content'), 'the tooltip closed with the menu').toBeNull();

        await fireEvent.touchEnd(trigger);
        await fireEvent.click(trigger);
        expect(onRowClick, 'the release’s click is dropped').not.toHaveBeenCalled();
        expect(screen.getByTestId('context-menu')).toBe(menu);

        await advance(1_000);
        expect(screen.getAllByTestId('context-menu')).toHaveLength(1);
        expect(screen.getByTestId('context-menu'), 'the timer opened nothing more').toBe(menu);
    });

    it('a short tap on it leaves its tooltip open and opens no menu', async () => {
        mount('touch-tooltip-tap', {rowActions: ROW_ACTIONS});
        const trigger = screen.getByTestId('probe-tip-r1');
        await hold(trigger, 100);
        await fireEvent.touchEnd(trigger);
        await advance(600);
        expect(screen.getByTestId('tooltip-content').textContent?.trim()).toBe('Tip of First');
        expect(screen.queryByTestId('context-menu')).toBeNull();
    });
});

describe('DataTable — a long press on a row control is the control’s (85 D6)', () => {
    it('500 ms on a standard button of the row open no menu; 500 ms on a cell of the row open it', async () => {
        const {onSelectionChange} = mount('touch-controls-select');
        onSelectionChange.mockClear();
        const button = screen.getByTestId('probe-open-r1');
        expect(row('r1').contains(button), 'barrier: the button sits inside the row').toBe(true);

        await hold(button, 600);
        expect(screen.queryByTestId('context-menu')).toBeNull();
        await fireEvent.touchEnd(button);
        expect(row('r1')).toHaveAttribute('data-selected', 'false');
        expect(onSelectionChange).not.toHaveBeenCalled();

        await hold(nameCell('r1'));
        expectFingerMenu();
    });

    it('500 ms on a hand-written button of the row open the menu (no long press of its own yet)', async () => {
        mount('touch-controls-raw');
        const raw = screen.getByTestId('probe-raw-r2');
        expect(row('r2').contains(raw), 'barrier: the button sits inside the row').toBe(true);
        await hold(raw);
        expectFingerMenu();
        expect(row('r2')).toHaveAttribute('data-selected', 'false');
    });

    it('500 ms on a field of the row open no menu, and its contextmenu is the browser’s («Paste», 81 U15)', async () => {
        mount('touch-controls-field', {rowActions: ROW_ACTIONS});
        const field = within(cellOf('r1', 'field')).getByTestId('cell-editable-text');
        await hold(field, 600);
        expect(screen.queryByTestId('context-menu')).toBeNull();
        expect(await fireEvent.contextMenu(field), 'not cancelled').toBe(true);
        expect(screen.queryByTestId('context-menu')).toBeNull();
    });

    it('a touch contextmenu on a button of the row opens no row menu and is cancelled; a mouse right click on the row opens it', async () => {
        mount('touch-controls-menu', {enableContextMenu: true, rowActions: ROW_ACTIONS});
        const button = screen.getByTestId('probe-open-r1');

        await fireEvent.touchStart(button);
        const notCancelled = await fireEvent.contextMenu(button);
        expect(notCancelled, 'neither the browser menu nor the row menu over the button’s name').toBe(false);
        expect(screen.queryByTestId('context-menu')).toBeNull();
        await fireEvent.touchEnd(button);

        // The touch flag clears shortly after the finger lifts; a mouse right click then is a mouse's.
        await advance(200);
        await fireEvent.contextMenu(nameCell('r1'));
        expect(screen.getByTestId('context-menu')).toHaveAttribute('data-origin', 'pointer');
    });

    it('a touch contextmenu on a cell of the row still opens the row menu (only controls are excluded)', async () => {
        mount('touch-controls-menu-cell', {enableContextMenu: true, rowActions: ROW_ACTIONS});
        await fireEvent.touchStart(nameCell('r2'));
        await fireEvent.contextMenu(nameCell('r2'));
        expectFingerMenu();
    });
});

/**
 * Where the row menu opens (85 BTN-0): a menu opened by a finger's long press (the timer, or a `contextmenu` while a touch is active)
 * is the finger's (`ContextMenu` `origin="finger"`, to the left of the finger and above it); a mouse right click and the
 * ⋮ are a pointer's. The origin is taken when the menu opens: a finger's menu closed, the ⋮ opens a pointer's.
 */
describe('DataTable — the origin of the row menu (85 BTN-0)', () => {
    const rowActions = ROW_ACTIONS;

    it('a contextmenu during a touch on a cell opens a finger’s menu', async () => {
        mount('origin-finger', {enableContextMenu: true, rowActions});
        const cell = nameCell('r1');
        await fireEvent.touchStart(cell);
        await fireEvent.contextMenu(cell, {clientX: 200, clientY: 300});
        expect(screen.getByTestId('context-menu')).toHaveAttribute('data-origin', 'finger');
        expect(screen.getByTestId('context-menu').hasAttribute('data-placement')).toBe(true);
    });

    it('a mouse right click with no touch opens a pointer’s menu', async () => {
        mount('origin-pointer', {enableContextMenu: true, rowActions});
        const cell = nameCell('r1');
        await fireEvent.contextMenu(cell, {clientX: 200, clientY: 300});
        const menu = screen.getByTestId('context-menu');
        expect(menu).toHaveAttribute('data-origin', 'pointer');
        expect(menu.hasAttribute('data-placement')).toBe(false);
    });

    it('the ⋮ opens a pointer’s menu, even right after a finger’s one', async () => {
        mount('origin-kebab', {enableContextMenu: true, rowActions});
        const cell = nameCell('r1');
        await fireEvent.touchStart(cell);
        await fireEvent.contextMenu(cell, {clientX: 200, clientY: 300});
        expect(screen.getByTestId('context-menu')).toHaveAttribute('data-origin', 'finger');
        await fireEvent.touchEnd(cell);
        await fireEvent.keyDown(window, {key: 'Escape'});
        await advance(200);
        expect(screen.queryByTestId('context-menu')).toBeNull();

        const kebab = screen.getByTestId('row-actions-r1');
        // jsdom measures every box as zero, and an anchored menu closes itself on a zero box: give the ⋮ a real one.
        kebab.getBoundingClientRect = () => ({x: 10, y: 10, left: 10, top: 10, right: 30, bottom: 30, width: 20, height: 20, toJSON: () => ({})});
        // A new press: the click of the finger's release, dropped after the finger's menu, is not this one.
        await fireEvent.pointerDown(kebab);
        await fireEvent.click(kebab);
        expect(screen.getByTestId('context-menu')).toHaveAttribute('data-origin', 'pointer');
    });
});

/**
 * The standard button inside a row keeps its own long press (85 D6 with BTN-0): the finger's touch marks the table
 * (`dt-touching`), and that must not re-render the cell under the finger — a remounted button loses
 * the press it was timing and never shows its name.
 */
describe('DataTable — a Button in a row keeps its long press while the table marks the touch', () => {
    function touchPointer(element: Element, type: string): void {
        const event = new MouseEvent(type, {bubbles: true, cancelable: true, clientX: 10, clientY: 10});
        Object.defineProperty(event, 'pointerType', {value: 'touch'});
        element.dispatchEvent(event);
        flushSync();
    }

    it('the button under the finger stays the same node, and 500 ms show its name', async () => {
        mount('touch-controls-name');
        const button = screen.getByTestId('probe-open-r1');
        touchPointer(button, 'pointerdown');
        await fireEvent.touchStart(button);
        expect(screen.getByTestId('probe-open-r1'), 'the touch re-rendered the cell: a new button lost the press').toBe(button);
        expect(button.isConnected).toBe(true);
        await advance(500);
        expect(screen.getByTestId('probe-open-r1')).toBe(button);
        const tip = document.querySelector('[role="tooltip"]');
        expect(tip?.textContent?.trim()).toBe('Open First');
        expect(screen.queryByTestId('context-menu'), 'the button’s name, never the row’s menu').toBeNull();
        touchPointer(button, 'pointerup');
        await fireEvent.touchEnd(button);
    });
});
