/**
 * What a DataTable draws outside its column: the check behind «no clipped text in a table» (developer, 23/12).
 *
 * A fixed-layout table ignores the minimum width of a header and cuts a cell that does not fit, so a column too narrow
 * pushes its filter button over the next title, or cuts a badge; an `auto` table whose cells count nothing towards the
 * width (`max-width: 0`) squeezes them. Geometry only, no text: the same check holds in every language.
 */
import type {Locator, Page} from './playwright';

/** Layout boxes are fractional: half a pixel of rounding is allowed. */
const TOLERANCE_PX = 0.5;

/**
 * The CSS transitions still running. After a change of width the sidebar slides away and the content widens over 300 ms:
 * a layout is read once this is 0.
 */
export async function runningTransitions(page: Page): Promise<number> {
    return page.evaluate(() => document.getAnimations().filter((animation) => animation instanceof CSSTransition).length);
}

/**
 * The spills of the table inside `root`, as readable strings: a header's own controls past the header, and every data
 * cell of `columns` whose content is wider than the cell. Columns that truncate on purpose (a long name) are not listed.
 */
export async function tableSpills(root: Locator, columns: readonly string[]): Promise<string[]> {
    return root.evaluate(
        (element, {columns, tolerance}) => {
            const spills: string[] = [];
            for (const header of element.querySelectorAll<HTMLElement>('th[data-testid^="dt-header-"]')) {
                const box = header.getBoundingClientRect();
                for (const part of header.querySelectorAll<HTMLElement>('button, .header-text')) {
                    const rect = part.getBoundingClientRect();
                    // A right-aligned title that does not fit sticks out on the left.
                    const past = Math.max(rect.right - box.right, box.left - rect.left) - tolerance;
                    if (past > 0) spills.push(`${header.dataset.testid}: ${part.dataset.testid ?? 'title'} ${Math.ceil(past)}px past its header`);
                }
            }
            for (const column of columns) {
                for (const cell of element.querySelectorAll<HTMLElement>(`tbody td[data-column-id="${column}"]`)) {
                    const cut = cell.scrollWidth - cell.clientWidth;
                    if (cut > 0) spills.push(`${column}: ${cut}px cut (${cell.textContent?.trim()})`);
                }
            }
            return spills;
        },
        {columns: [...columns], tolerance: TOLERANCE_PX},
    );
}
