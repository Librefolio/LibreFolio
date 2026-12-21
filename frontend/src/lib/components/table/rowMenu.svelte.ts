/**
 * The row menu of a DataTable: what opens it (right click, keyboard, the ⋮, a finger's long press), the items it
 * offers — the row's own actions, then the table's: selection, copy the cell, the row, the selected rows — and what
 * choosing one does.
 */
import type {Component} from 'svelte';
import {CheckSquare, ClipboardCopy, ClipboardList, Copy, Square} from 'lucide-svelte';
import type {ContextMenuItem} from '$lib/components/ui/ContextMenu.svelte';
import {notify} from '$lib/stores/app/notify.svelte';
import {writeTextToClipboard} from '$lib/utils/clipboard';
import {cellScreenText, rowScreenText} from './rowCopyText';
import {createRowTouch, isOnNativeMenuField, isOnRowControl, textSelectionTouches, type RowPress} from './rowTouch';
import type {RowAction, RowActions} from './types';

/** The table's own items of the row menu (85 BTN-0, BTN-0d), the same however it opened, after the row's actions:
 *  the selection, the cell, the row. An item that would copy nothing is not offered. */
const SELECT_ID = '__lf-select';
const COPY_CELL_ID = '__lf-copy-cell';
const COPY_ROW_ID = '__lf-copy-row';
const COPY_ROWS_ID = '__lf-copy-rows';

interface RowMenuInput<T> {
    getRowId: (row: T) => string;
    rowActions: () => RowActions<T>;
    enableContextMenu: () => boolean;
    selectionMode: () => 'multi' | 'single' | 'none';
    isRowSelectable: () => ((row: T) => boolean) | undefined;
    isSelected: (rowId: string) => boolean;
    /** How many rows «Copy rows» would copy. */
    rowsToCopyCount: () => number;
    /** The interface's translator, read at the moment of use. */
    t: () => (key: string, options?: {values: Record<string, string | number>}) => string;
    /** «Select» / «Deselect» chosen on a row. */
    onSelect: (row: T) => void;
    onCopyRows: () => void;
    /** A row action chosen (a blocked one never gets here). */
    onRowAction: (action: RowAction<T>, row: T) => void;
}

export function createRowMenu<T>(input: RowMenuInput<T>) {
    let menuRow = $state<T | null>(null);
    let menuPos = $state<{x: number; y: number} | null>(null);
    /** What opened the row menu, taken when it opens: a finger's long
     *  press places it to the left of the finger and above (85 BTN-0); a mouse, a key and the ⋮ keep today's placement. */
    let menuOrigin = $state<'pointer' | 'finger'>('pointer');
    /** The row and, when there is one (never from the ⋮), the data cell the menu opened on: the copies read them. */
    let menuRowElement: HTMLElement | null = null;
    let menuCell: HTMLElement | null = null;
    let menuAnchor = $state<HTMLElement | null>(null);

    /** A finger rests on a row (and for 100 ms after it lifts): the class `dt-touching` on the body of the table, so its
     *  text cannot be selected and iOS shows no callout — the long press opens the menu only, and the copies are in it
     *  (85 BTN-0, the developer's choice). A mouse never sets it. */
    let touching = $state(false);

    /** The finger's one gesture on a row (85 BTN-0d): the long press opens the row menu. */
    const touch = createRowTouch<T>({
        hasMenu: (row, rowElement) => hasFingerMenu(row, rowElement),
        openMenu: (press) => open(press, 'finger'),
        setTouching: (on) => (touching = on),
    });

    /** The row's actions, those `visible` lets through. */
    function visibleActions(row: T): RowAction<T>[] {
        const rowActions = input.rowActions();
        const actions = typeof rowActions === 'function' ? rowActions(row) : rowActions;
        return actions.filter((action) => !action.visible || action.visible(row));
    }

    function actionsToMenuItems(actions: RowAction<T>[], row: T): ContextMenuItem[] {
        return actions.map((action) => {
            const block = action.blocked?.(row) ?? null;
            return {
                id: action.id,
                label: typeof action.label === 'function' ? action.label(row) : action.label,
                icon: action.icon,
                variant: action.variant,
                blocked: block ? {hint: typeof block.hint === 'function' ? block.hint() : block.hint, reason: block.reason} : undefined,
                title: typeof action.title === 'function' ? action.title(row) : action.title,
                testid: typeof action.testid === 'function' ? action.testid(row) : action.testid,
                iconClass: action.iconClass?.(row),
                labelClass: typeof action.labelClass === 'function' ? action.labelClass(row) : action.labelClass,
            };
        });
    }

    /** The row menu opened by the ⋮ (or by the keyboard on it): the row's, with no cell. */
    function openFromButton(row: T, button: HTMLElement): void {
        const rect = button.getBoundingClientRect();
        menuRow = row;
        menuAnchor = button;
        menuOrigin = 'pointer';
        menuRowElement = button.closest('tr');
        menuCell = null;
        menuPos = {x: rect.left, y: rect.bottom + 4};
    }

    function open(press: RowPress<T>, origin: 'pointer' | 'finger'): void {
        menuRow = press.row;
        menuAnchor = null;
        menuOrigin = origin;
        menuRowElement = press.rowElement;
        menuCell = press.target?.closest<HTMLElement>('td.td-data') ?? null;
        menuPos = {x: press.x, y: press.y};
    }

    function close(): void {
        menuRow = null;
        menuPos = null;
        menuAnchor = null;
        menuRowElement = null;
        menuCell = null;
    }

    /** Whether the row menu offers the selection of `row`. A single choice is made from the menu, never undone. */
    function offersSelection(row: T): boolean {
        if (!input.enableContextMenu() || input.selectionMode() === 'none') return false;
        const isRowSelectable = input.isRowSelectable();
        if (isRowSelectable && !isRowSelectable(row)) return false;
        return input.selectionMode() === 'multi' || !input.isSelected(input.getRowId(row));
    }

    /** Whether a mouse right click (or the keyboard) opens the row menu: it needs something of the row's own. A menu of the
     *  copies alone is a finger's: the mouse selects the text, and the browser's menu copies it. */
    function hasPointerMenu(row: T): boolean {
        return input.enableContextMenu() && (visibleActions(row).length > 0 || offersSelection(row));
    }

    /** Whether a finger's long press opens the menu: a row with nothing to do, to select or to copy has none. */
    function hasFingerMenu(row: T, rowElement: HTMLElement): boolean {
        return hasPointerMenu(row) || rowScreenText(rowElement).trim() !== '';
    }

    /** A text selection already touched the row when the right button went down; null: no press seen (the keyboard). Read
     *  at the press because some systems select the word under a right click, before `contextmenu`. */
    let textSelectedAtPress: boolean | null = null;

    function handleMouseDown(event: MouseEvent): void {
        // The right button (or Ctrl+click on a Mac) alone: any other press says nothing of the menu that may follow.
        textSelectedAtPress = event.button === 2 || event.ctrlKey ? textSelectionTouches(event.currentTarget as HTMLElement) : null;
    }

    function handleContextMenu(row: T, event: MouseEvent): void {
        const finger = touch.isFinger();
        const rowElement = event.currentTarget as HTMLElement;
        const textSelected = textSelectedAtPress ?? textSelectionTouches(rowElement);
        textSelectedAtPress = null;
        // The menu of a finger's long press on a standard button of the row (Android): neither the row's menu nor the
        // browser's opens over the button's name (85 D6).
        if (finger && isOnRowControl(event.target)) {
            event.preventDefault();
            return;
        }
        // A field inside the row keeps the browser's own menu, so «Paste» still works there (81 U15).
        if (isOnNativeMenuField(event.target)) return;
        if (finger) {
            if (!hasFingerMenu(row, rowElement)) return;
            event.preventDefault();
            // The timer opened this press's menu already: one menu, not two.
            if (touch.opened()) return;
            touch.claim();
        } else {
            // Selected text keeps the browser's menu: copy, search, translate (85 BTN-0d, Q-b).
            if (textSelected) return;
            if (!hasPointerMenu(row)) return;
            event.preventDefault();
        }
        const target = event.target instanceof Element ? event.target : null;
        // From the keyboard (Shift+F10, the Menu key) the event comes from the ⋮: open the menu on it, so Esc gives the
        // focus back to it.
        const actionsButton = finger ? null : target?.closest<HTMLButtonElement>('button.row-actions-btn');
        if (actionsButton) {
            openFromButton(row, actionsButton);
            return;
        }
        open({row, rowElement, target, x: event.clientX, y: event.clientY}, finger ? 'finger' : 'pointer');
    }

    function items(row: T): ContextMenuItem[] {
        const t = input.t();
        const actionItems = input.enableContextMenu() ? actionsToMenuItems(visibleActions(row), row) : [];
        const own: ContextMenuItem[] = [];
        if (offersSelection(row)) {
            const selected = input.isSelected(input.getRowId(row));
            own.push({id: SELECT_ID, label: selected ? t('common.deselect') : t('common.select'), icon: (selected ? Square : CheckSquare) as unknown as Component, testid: 'context-menu-select'});
        }
        if (menuCell && cellScreenText(menuCell) !== '') own.push({id: COPY_CELL_ID, label: t('table.copyCell'), icon: Copy as unknown as Component, testid: 'context-menu-copy-cell'});
        if (menuRowElement && rowScreenText(menuRowElement).trim() !== '') own.push({id: COPY_ROW_ID, label: t('table.copyRow'), icon: ClipboardCopy as unknown as Component, testid: 'context-menu-copy-row'});
        // On a selected row with others: the selected rows too (the bar's «Copy ▾» is out of a phone's bar at the top).
        const count = input.rowsToCopyCount();
        if (input.isSelected(input.getRowId(row)) && count >= 2) own.push({id: COPY_ROWS_ID, label: t('table.copyRowsN', {values: {count}}), icon: ClipboardList as unknown as Component, testid: 'context-menu-copy-rows'});
        if (own.length === 0) return actionItems;
        return actionItems.length > 0 ? [...actionItems, {type: 'separator'}, ...own] : own;
    }

    /** Copies what the screen shows (privacy masks included), started inside the tap that chose the item. */
    function copyFromRow(kind: 'cell' | 'row'): void {
        const source = kind === 'cell' ? menuCell : menuRowElement;
        if (!source) return;
        const t = input.t();
        const text = kind === 'cell' ? cellScreenText(source) : rowScreenText(source);
        let writing: Promise<void>;
        try {
            writing = writeTextToClipboard(text);
        } catch (refusal) {
            writing = Promise.reject(refusal);
        }
        writing.then(
            () => notify({name: `table.${kind}.copied`, detail: {chars: text.length}, toast: {variant: 'success', message: t(kind === 'cell' ? 'table.cellCopied' : 'table.rowCopied'), duration: 2000}}),
            () => notify({name: 'table.copy.failed', detail: {kind}, toast: {variant: 'error', message: t('table.copyFailed')}}),
        );
    }

    function choose(actionId: string, row: T): void {
        if (actionId === SELECT_ID) {
            close();
            input.onSelect(row);
            return;
        }
        if (actionId === COPY_ROWS_ID) {
            close();
            input.onCopyRows();
            return;
        }
        if (actionId === COPY_CELL_ID || actionId === COPY_ROW_ID) {
            copyFromRow(actionId === COPY_CELL_ID ? 'cell' : 'row');
            close();
            return;
        }
        const action = visibleActions(row).find((candidate) => candidate.id === actionId);
        close();
        if (action) input.onRowAction(action, row);
    }

    return {
        get row() {
            return menuRow;
        },
        get pos() {
            return menuPos;
        },
        get origin() {
            return menuOrigin;
        },
        get anchor() {
            return menuAnchor;
        },
        get touching() {
            return touching;
        },
        touch,
        visibleActions,
        openFromButton,
        handleMouseDown,
        handleContextMenu,
        items,
        choose,
        close,
    };
}
