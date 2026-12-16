/**
 * Dragging a column's resize handle in a DataTable.
 *
 * A handle answers Pointer Events, so a finger or a pen resizes a column like a mouse (D-Y18). The drag starts from
 * the width the column is drawn at, and the drawn width follows the pointer (C-62): a table that shares its spare
 * width among its columns (`tableLayout="auto"`, or a fixed table narrower than its box) draws a column wider than
 * the width it is given, so the width written is corrected on the cell until the drawn one matches.
 */
import type {ColumnDef} from './types';

interface ColumnResizeInput<T> {
    columns: () => ColumnDef<T>[];
    widthOf: (columnId: string) => number | undefined;
    setWidth: (columnId: string, width: number) => void;
    /** A drag ended on a column: the widths are to be saved and the owner told. */
    onDone: (columnId: string) => void;
}

export function createColumnResize<T>(input: ColumnResizeInput<T>) {
    let resizing = $state<{columnId: string; pointerId: number; startX: number; startWidth: number} | null>(null);

    /** The header cell being resized: a plain variable, read only while dragging. */
    let resizeCell: HTMLElement | null = null;

    function startResize(columnId: string, event: PointerEvent) {
        if (event.pointerType === 'mouse' && event.button !== 0) return;
        event.preventDefault();
        event.stopPropagation();
        const handle = event.currentTarget instanceof HTMLElement ? event.currentTarget : null;
        try {
            handle?.setPointerCapture?.(event.pointerId);
        } catch {
            // A pointer the browser no longer tracks: the document listeners below still see its moves.
        }
        resizeCell = handle?.closest('th') ?? null;
        resizing = {
            columnId,
            pointerId: event.pointerId,
            startX: event.clientX,
            startWidth: resizeCell?.getBoundingClientRect().width || input.widthOf(columnId) || input.columns().find((c) => c.id === columnId)?.width || 150,
        };
        document.addEventListener('pointermove', handleResize);
        document.addEventListener('pointerup', stopResize);
        document.addEventListener('pointercancel', stopResize);
    }

    function handleResize(event: PointerEvent) {
        if (!resizing || event.pointerId !== resizing.pointerId) return;
        const {columnId, startWidth, startX} = resizing;
        const col = input.columns().find((c) => c.id === columnId);
        const minWidth = col?.minWidth ?? 50;
        const maxWidth = col?.maxWidth ?? 600;
        const target = Math.min(maxWidth, Math.max(minWidth, startWidth + event.clientX - startX));
        input.setWidth(columnId, fitDrawnWidth(target, input.widthOf(columnId) ?? target, minWidth, maxWidth));
    }

    /**
     * The width to give the header cell being resized so that it is drawn `target` px wide. The cell is measured after
     * each guess: the first scales the given width by drawn/given, the next ones are secant steps. On a table that draws
     * every column at its given width (fixed, wider than its box) the first guess is exact.
     */
    function fitDrawnWidth(target: number, given: number, minWidth: number, maxWidth: number): number {
        const cell = resizeCell;
        if (!cell) return target;
        const clamp = (width: number) => Math.min(maxWidth, Math.max(minWidth, width));
        const draw = (width: number) => {
            cell.style.width = `${width}px`;
            cell.style.minWidth = `${width}px`;
            return cell.getBoundingClientRect().width;
        };
        let previous = {width: given, drawn: cell.getBoundingClientRect().width};
        let width = clamp(previous.drawn > 0 ? (given * target) / previous.drawn : target);
        for (let step = 0; step < 4; step++) {
            const drawn = draw(width);
            if (Math.abs(drawn - target) < 0.5) break;
            const slope = (drawn - previous.drawn) / (width - previous.width);
            const next = clamp(Number.isFinite(slope) && slope > 0 ? width + (target - drawn) / slope : width + target - drawn);
            previous = {width, drawn};
            if (Math.abs(next - width) < 0.1) break;
            width = next;
        }
        return Math.round(width * 10) / 10;
    }

    function stopResize(event?: PointerEvent) {
        if (event && resizing && event.pointerId !== resizing.pointerId) return;
        if (resizing) input.onDone(resizing.columnId);
        end();
    }

    /** Drops the drag and its document listeners (also when the table is destroyed mid-drag). */
    function end() {
        resizing = null;
        resizeCell = null;
        document.removeEventListener('pointermove', handleResize);
        document.removeEventListener('pointerup', stopResize);
        document.removeEventListener('pointercancel', stopResize);
    }

    return {
        get resizing() {
            return resizing;
        },
        start: startResize,
        end,
    };
}
