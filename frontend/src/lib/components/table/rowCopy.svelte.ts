/**
 * «Copy rows» of a DataTable: the selected rows as text, the screen's own (privacy masks included). Rows the table
 * does not draw now (other pages, hidden by a filter) are drawn off screen from the same cells (Q-c).
 */
import {mount, tick, unmount} from 'svelte';
import {notify} from '$lib/stores/app/notify.svelte';
import {writeTextToClipboard} from '$lib/utils/clipboard';
import DataTableOffscreenRows from './DataTableOffscreenRows.svelte';
import {cellScreenText, rowScreenText} from './rowCopyText';
import type {ColumnDef} from './types';

/** Rows drawn at a time off screen: a selection of hundreds never blocks the page. */
const OFFSCREEN_ROWS = 50;

interface RowsCopyInput<T> {
    /** The rows to copy, in the order of the table. */
    rows: () => T[];
    getRowId: (row: T) => string;
    visibleColumns: () => ColumnDef<T>[];
    container: () => HTMLElement | null;
    /** The component's contexts (`getAllContexts()`), so the cells drawn off screen read what the table's cells read. */
    contexts: Map<unknown, unknown>;
    /** The interface's translator, read at the moment of use. */
    t: () => (key: string, options?: {values: Record<string, string | number>}) => string;
    /** The table is gone: a copy still drawing its rows stops, and writes nothing (half a selection is not a copy). */
    isDestroyed: () => boolean;
}

export function createRowsCopy<T>(input: RowsCopyInput<T>) {
    let busy = $state(false);

    async function offscreenRowTexts(rows: T[]): Promise<Map<string, string>> {
        const texts = new Map<string, string>();
        for (let start = 0; start < rows.length; start += OFFSCREEN_ROWS) {
            const containerEl = input.container();
            if (!containerEl) break;
            const drawn = mount(DataTableOffscreenRows, {
                target: containerEl,
                props: {rows: rows.slice(start, start + OFFSCREEN_ROWS), columns: input.visibleColumns() as ColumnDef<unknown>[], getRowId: input.getRowId as (row: unknown) => string},
                context: input.contexts,
            });
            try {
                // The cells settle: their effects first, then a turn of the page between one block and the next.
                await tick();
                await new Promise((resolve) => setTimeout(resolve, 0));
                for (const element of input.container()?.querySelectorAll<HTMLElement>('tr[data-copy-row-id]') ?? []) texts.set(element.dataset.copyRowId ?? '', rowScreenText(element));
            } finally {
                await unmount(drawn);
            }
        }
        return texts;
    }

    async function copy(withHeader: boolean): Promise<void> {
        if (busy) return;
        const rows = input.rows();
        busy = true;
        try {
            const onScreen = new Map([...(input.container()?.querySelectorAll<HTMLElement>('tr[data-row-id]') ?? [])].map((element) => [element.dataset.rowId ?? '', element]));
            const missing = rows.filter((row) => !onScreen.has(input.getRowId(row)));
            // With every row on screen the write starts inside the tap, before anything is awaited: on plain HTTP the
            // browser copies only there. Rows of other pages are drawn first, a short wait (`clipboard.ts`).
            const drawn = missing.length > 0 ? await offscreenRowTexts(missing) : new Map<string, string>();
            if (input.isDestroyed()) return;
            const lines = rows.map((row) => {
                const element = onScreen.get(input.getRowId(row));
                return element ? rowScreenText(element) : (drawn.get(input.getRowId(row)) ?? '');
            });
            if (withHeader) lines.unshift([...(input.container()?.querySelectorAll('thead th.th-data') ?? [])].map((head) => cellScreenText(head.querySelector('.header-text') ?? head)).join('\t'));
            const text = lines.join('\n');
            await writeTextToClipboard(text);
            notify({name: 'table.rows.copied', detail: {rows: rows.length, header: withHeader, chars: text.length}, toast: {variant: 'success', message: input.t()('table.rowsCopied', {values: {count: rows.length}}), duration: 2000}});
        } catch {
            notify({name: 'table.copy.failed', detail: {kind: 'rows'}, toast: {variant: 'error', message: input.t()('table.copyFailed')}});
        } finally {
            busy = false;
        }
    }

    return {
        get busy() {
            return busy;
        },
        copy,
    };
}
