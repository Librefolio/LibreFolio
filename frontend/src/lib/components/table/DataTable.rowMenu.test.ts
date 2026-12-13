// @vitest-environment jsdom
/**
 * DataTable — the row menu's selection, and the mouse's right click (85 BTN-0d).
 *
 * - **«Select» / «Deselect»** (`context-menu-select`) is in the menu of a row that can be selected. With `multi` it
 *   toggles the row and closes the menu. With `single` it is offered only on a row not selected, and it goes through the
 *   row's click (`onRowClick`), where the caller chooses. It is absent on a row that cannot be selected, without
 *   selection, and with `enableContextMenu={false}`.
 * - **A mouse right click is the browser's** when the menu would hold the copies alone (no action, no selection), and when
 *   some selected text touches the row: «Copy» and «Search» of the browser are for it. The text counts as it was when the
 *   button went down (some systems select the word under a right click, before `contextmenu`): the right button, or Ctrl+click on
 *   a Mac. With no such press (the keyboard, after a left click too), as it is now. Text selected elsewhere changes nothing.
 *
 * Native means: the `contextmenu` is not cancelled (`fireEvent` returns true) and no menu of ours opens; every native
 * case has its opposite beside it. Rows are addressed by `tr[data-row-id]`, items by test id.
 */
import {afterEach, beforeAll, describe, expect, it, vi} from 'vitest';
import {Pencil} from 'lucide-svelte';
import {cleanup, fireEvent, render, screen, setupI18n, waitFor} from '$test/component';
import DataTable from './DataTable.svelte';
import type {ColumnDef, RowAction} from './types';

interface Row {
    id: string;
    name: string;
}

const ROWS: Row[] = [
    {id: 'r1', name: 'First asset'},
    {id: 'r2', name: 'Second asset'},
];

const COLUMNS: ColumnDef<Row>[] = [{id: 'name', header: 'Name', type: 'text', cell: (r) => r.name, getValue: (r) => r.name}];
const ROW_ACTIONS: RowAction<Row>[] = [{id: 'edit', label: 'Edit', icon: Pencil, onClick: vi.fn(), testid: 'act-edit'}];

beforeAll(async () => {
    await setupI18n();
});

afterEach(() => {
    window.getSelection()?.removeAllRanges();
    cleanup();
});

function mount(key: string, props: Record<string, unknown> = {}) {
    const onSelectionChange = vi.fn();
    const onRowClick = vi.fn();
    render(DataTable, {
        data: ROWS,
        columns: COLUMNS as ColumnDef<unknown>[],
        getRowId: ((r: Row) => r.id) as (row: unknown) => string,
        storageKey: key,
        rowActions: ROW_ACTIONS as RowAction<unknown>[],
        onSelectionChange,
        onRowClick,
        ...props,
    });
    onSelectionChange.mockClear();
    return {onSelectionChange, onRowClick};
}

function row(id: string): HTMLElement {
    const el = document.querySelector<HTMLElement>(`tbody tr[data-row-id="${id}"]`);
    if (!el) throw new Error(`row ${id} is not rendered`);
    return el;
}

const cell = (id: string) => row(id).querySelector<HTMLElement>('td.td-data[data-column-id="name"]')!;

/** The menu's entries in DOM order: each item's test id, a separator as `—`. */
function menuOrder(): string[] {
    return [...screen.getByTestId('context-menu').querySelectorAll('[role="menuitem"], hr')].map((el) => (el.tagName === 'HR' ? '—' : (el.getAttribute('data-testid') ?? '?')));
}

/** The `contextmenu` alone: what the keyboard sends, with no press before it. True: the browser's menu opens. */
const contextMenu = (target: HTMLElement) => fireEvent.contextMenu(target, {clientX: 40, clientY: 60});

/** A mouse right click: the press, then the `contextmenu`. */
async function rightClick(target: HTMLElement): Promise<boolean> {
    await fireEvent.mouseDown(target, {button: 2});
    return contextMenu(target);
}

async function expectNative(open: Promise<boolean>) {
    expect(await open, 'the browser’s menu is not cancelled').toBe(true);
    expect(screen.queryByTestId('context-menu')).toBeNull();
}

async function expectRowMenu(open: Promise<boolean>) {
    expect(await open, 'the browser’s menu is cancelled').toBe(false);
    expect(screen.getByTestId('context-menu')).toHaveAttribute('data-origin', 'pointer');
}

/** Selects the whole text of `element`, and checks the page really has it. */
function selectText(element: HTMLElement) {
    const range = document.createRange();
    range.selectNodeContents(element);
    window.getSelection()!.removeAllRanges();
    window.getSelection()!.addRange(range);
    expect(window.getSelection()!.toString().trim(), 'barrier: some text is selected').not.toBe('');
}

describe('DataTable — «Select» in the row menu, multiple selection', () => {
    it('selects the row and closes the menu; opened again, it deselects it', async () => {
        const {onSelectionChange, onRowClick} = mount('menu-select-multi');
        await expectRowMenu(rightClick(cell('r1')));
        expect(menuOrder()).toEqual(['act-edit', '—', 'context-menu-select', 'context-menu-copy-cell', 'context-menu-copy-row']);
        const selectWords = screen.getByTestId('context-menu-select').textContent?.trim();
        await fireEvent.click(screen.getByTestId('context-menu-select'));
        expect(onSelectionChange).toHaveBeenLastCalledWith(['r1']);
        expect(row('r1')).toHaveAttribute('data-selected', 'true');
        await waitFor(() => expect(screen.queryByTestId('context-menu')).toBeNull());

        await expectRowMenu(rightClick(cell('r1')));
        expect(screen.getByTestId('context-menu-select').textContent?.trim(), 'it says the other thing now').not.toBe(selectWords);
        await fireEvent.click(screen.getByTestId('context-menu-select'));
        expect(onSelectionChange).toHaveBeenLastCalledWith([]);
        expect(row('r1')).toHaveAttribute('data-selected', 'false');
        expect(onRowClick, 'a multiple selection is not a click on the row').not.toHaveBeenCalled();
    });

    it('adds to the rows already selected', async () => {
        const {onSelectionChange} = mount('menu-select-adds', {initialSelectedIds: ['r2']});
        await rightClick(cell('r1'));
        await fireEvent.click(screen.getByTestId('context-menu-select'));
        expect([...(onSelectionChange.mock.calls.at(-1)![0] as string[])].sort()).toEqual(['r1', 'r2']);
    });

    it('from the ⋮ too', async () => {
        const {onSelectionChange} = mount('menu-select-kebab');
        const kebab = screen.getByTestId('row-actions-r2');
        // jsdom measures every box as zero, and an anchored menu closes itself on a zero box: give the ⋮ a real one.
        kebab.getBoundingClientRect = () => ({x: 10, y: 10, left: 10, top: 10, right: 30, bottom: 30, width: 20, height: 20, toJSON: () => ({})});
        await fireEvent.click(kebab);
        await fireEvent.click(screen.getByTestId('context-menu-select'));
        expect(onSelectionChange).toHaveBeenLastCalledWith(['r2']);
    });

    it('is absent on a row that cannot be selected, present on one that can', async () => {
        mount('menu-select-unselectable', {isRowSelectable: ((r: Row) => r.id !== 'r1') as (row: unknown) => boolean});
        await expectRowMenu(rightClick(cell('r1')));
        expect(menuOrder()).toEqual(['act-edit', '—', 'context-menu-copy-cell', 'context-menu-copy-row']);
        await fireEvent.keyDown(window, {key: 'Escape'});
        await expectRowMenu(rightClick(cell('r2')));
        expect(menuOrder()).toContain('context-menu-select');
    });

    it.each([{props: {enableSelection: false}}, {props: {selectionMode: 'none'}}])('is absent with no selection ($props)', async ({props}) => {
        mount('menu-select-none', props);
        await expectRowMenu(rightClick(cell('r1')));
        expect(menuOrder()).toEqual(['act-edit', '—', 'context-menu-copy-cell', 'context-menu-copy-row']);
    });
});

describe('DataTable — «Select» in the row menu, single selection', () => {
    it('goes through the row’s click, once, and selects the row', async () => {
        const {onRowClick} = mount('menu-select-single', {selectionMode: 'single', rowActions: []});
        await expectRowMenu(rightClick(cell('r1')));
        expect(menuOrder()).toEqual(['context-menu-select', 'context-menu-copy-cell', 'context-menu-copy-row']);
        await fireEvent.click(screen.getByTestId('context-menu-select'));
        expect(onRowClick).toHaveBeenCalledTimes(1);
        expect(onRowClick.mock.calls[0][0]).toMatchObject({id: 'r1'});
        expect(row('r1')).toHaveAttribute('data-selected', 'true');
    });

    it('on the selected row it is not offered (a choice is made from the menu, never undone); on another one it is', async () => {
        const {onRowClick} = mount('menu-select-single-chosen', {selectionMode: 'single'});
        await fireEvent.click(cell('r1'));
        expect(row('r1'), 'barrier: r1 is the choice').toHaveAttribute('data-selected', 'true');
        onRowClick.mockClear();
        await expectRowMenu(rightClick(cell('r1')));
        expect(menuOrder()).toEqual(['act-edit', '—', 'context-menu-copy-cell', 'context-menu-copy-row']);
        await fireEvent.keyDown(window, {key: 'Escape'});

        await expectRowMenu(rightClick(cell('r2')));
        await fireEvent.click(screen.getByTestId('context-menu-select'));
        expect(onRowClick).toHaveBeenCalledTimes(1);
        expect(row('r2')).toHaveAttribute('data-selected', 'true');
        expect(row('r1')).toHaveAttribute('data-selected', 'false');
    });
});

describe('DataTable — a right click with nothing of the row’s own is the browser’s', () => {
    it('no action and no selection: native', async () => {
        mount('menu-native-bare', {rowActions: [], enableSelection: false});
        await expectNative(rightClick(cell('r1')));
    });

    it('enableContextMenu={false}: native, though the row has actions and can be selected', async () => {
        mount('menu-native-off', {enableContextMenu: false});
        await expectNative(rightClick(cell('r1')));
    });

    it('no visible action and a row that cannot be selected: native; a row that can: the menu', async () => {
        mount('menu-native-row', {
            rowActions: [{...ROW_ACTIONS[0], visible: () => false}],
            isRowSelectable: ((r: Row) => r.id !== 'r1') as (row: unknown) => boolean,
        });
        await expectNative(rightClick(cell('r1')));
        await expectRowMenu(rightClick(cell('r2')));
        expect(menuOrder()).toEqual(['context-menu-select', 'context-menu-copy-cell', 'context-menu-copy-row']);
    });

    it('no action and the single choice already made: native', async () => {
        mount('menu-native-single', {rowActions: [], selectionMode: 'single'});
        await fireEvent.click(cell('r1'));
        await expectNative(rightClick(cell('r1')));
        await expectRowMenu(rightClick(cell('r2')));
    });

    it('actions and no selection: the menu', async () => {
        mount('menu-actions-only', {enableSelection: false});
        await expectRowMenu(rightClick(cell('r1')));
    });

    it('a selection and no actions (a picker): the menu, with the selection and the copies', async () => {
        mount('menu-selection-only', {rowActions: [], enableActions: false});
        await expectRowMenu(rightClick(cell('r1')));
        expect(menuOrder()).toEqual(['context-menu-select', 'context-menu-copy-cell', 'context-menu-copy-row']);
    });
});

describe('DataTable — a right click on selected text is the browser’s', () => {
    it('text of the row: native; unselected, the row’s menu again', async () => {
        mount('menu-text-row');
        selectText(cell('r1'));
        await expectNative(rightClick(cell('r1')));
        window.getSelection()!.removeAllRanges();
        await expectRowMenu(rightClick(cell('r1')));
    });

    it('text that spans rows touches each of them', async () => {
        mount('menu-text-span');
        selectText(row('r1').closest('tbody')!);
        await expectNative(rightClick(cell('r2')));
    });

    it('text of another row changes nothing', async () => {
        mount('menu-text-elsewhere');
        selectText(cell('r2'));
        await expectRowMenu(rightClick(cell('r1')));
    });

    it('a caret in the row (nothing selected) changes nothing', async () => {
        mount('menu-text-caret');
        window.getSelection()!.collapse(cell('r1').firstChild, 0);
        await expectRowMenu(rightClick(cell('r1')));
    });

    it('text selected before the press and gone after it still counts', async () => {
        mount('menu-text-before');
        selectText(cell('r1'));
        await fireEvent.mouseDown(cell('r1'), {button: 2});
        window.getSelection()!.removeAllRanges();
        await expectNative(contextMenu(cell('r1')));
    });

    it('the word the system selects under the right click, after the press, does not', async () => {
        mount('menu-text-after');
        await fireEvent.mouseDown(cell('r1'), {button: 2});
        selectText(cell('r1'));
        await expectRowMenu(contextMenu(cell('r1')));
    });

    // On a Mac a Ctrl+click is the right click: the left button goes down, with Ctrl.
    it('a Ctrl+click press counts as the right button’s: selected before it, native; the word selected after it, the menu', async () => {
        mount('menu-text-ctrl');
        selectText(cell('r1'));
        await fireEvent.mouseDown(cell('r1'), {button: 0, ctrlKey: true});
        window.getSelection()!.removeAllRanges();
        await expectNative(contextMenu(cell('r1')));

        await fireEvent.mouseDown(cell('r1'), {button: 0, ctrlKey: true});
        selectText(cell('r1'));
        await expectRowMenu(contextMenu(cell('r1')));
    });

    it('from the keyboard (no press): read when the menu is asked for', async () => {
        mount('menu-text-keyboard');
        selectText(cell('r1'));
        await expectNative(contextMenu(cell('r1')));
        window.getSelection()!.removeAllRanges();
        await expectRowMenu(contextMenu(cell('r1')));
    });

    // The press that counts is the right click's own: a left click made before says nothing about the menu asked for
    // later from the keyboard (its own selection may be gone, or made, since).
    it('from the keyboard after a left click: read when the menu is asked for, not at that click', async () => {
        mount('menu-text-left-then-keyboard');
        selectText(cell('r1'));
        await fireEvent.mouseDown(cell('r1'), {button: 0});
        await fireEvent.mouseUp(cell('r1'), {button: 0});
        window.getSelection()!.removeAllRanges();
        await expectRowMenu(contextMenu(cell('r1')));
        await fireEvent.keyDown(window, {key: 'Escape'});

        await fireEvent.mouseDown(cell('r1'), {button: 0});
        selectText(cell('r1'));
        await fireEvent.mouseUp(cell('r1'), {button: 0});
        await expectNative(contextMenu(cell('r1')));
    });
});
