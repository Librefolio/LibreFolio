/**
 * The widths of a `DataTable`'s cells, measured: which header or body cell holds more than its box shows
 * (`scrollWidth` against `clientWidth`, one pixel of rounding), and whether the table's own box scrolls sideways.
 * For phone-width checks: a column's `minWidth` must fit what the column draws.
 */
import type {Locator} from '@playwright/test';

export interface MeasuredTable {
    /** The ids of the columns measured: their header, and how many body cells each. */
    headers: string[];
    cells: Record<string, number>;
    /** `th:{id}` or `td:{id}`, with the two widths, for every cell that cuts its content. */
    cut: string[];
    /** `scrollWidth - clientWidth` of the table's scroller: above 0 the table scrolls sideways. */
    scrollerOverflow: number;
}

/** `table` is a container holding one `DataTable`; `exempt` names the columns whose overflow is by design. */
export async function measureTableCells(table: Locator, exempt: readonly string[] = []): Promise<MeasuredTable> {
    // The columns follow the text in the page's font: measured once the fonts are in.
    await table.page().evaluate(async () => {
        await document.fonts.ready;
    });
    return table.evaluate(
        (root, skipped) => {
            const headers: string[] = [];
            const cells: Record<string, number> = {};
            const cut: string[] = [];
            const check = (kind: string, id: string, element: Element) => {
                if (!skipped.includes(id) && element.scrollWidth > element.clientWidth + 1) cut.push(`${kind}:${id} ${element.scrollWidth}>${element.clientWidth}`);
            };
            for (const th of root.querySelectorAll('th[data-testid^="dt-header-"]')) {
                const id = th.getAttribute('data-testid')!.slice('dt-header-'.length);
                headers.push(id);
                check('th', id, th);
            }
            for (const td of root.querySelectorAll('tbody td[data-column-id]')) {
                const id = td.getAttribute('data-column-id')!;
                cells[id] = (cells[id] ?? 0) + 1;
                check('td', id, td);
            }
            const scroller = root.querySelector('[data-testid="dt-scroll"]');
            return {headers, cells, cut, scrollerOverflow: scroller ? scroller.scrollWidth - scroller.clientWidth : 0};
        },
        [...exempt],
    );
}
