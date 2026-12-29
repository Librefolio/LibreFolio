/**
 * The marks of the user's operations on the growth chart (CO-1), for the specs that share a page with them.
 *
 * They are on from the start and arrive after the chart, from a request of their own. A spec about the chart itself — which day a pointer
 * opens on, which redraw a click causes — turns them off first (`withoutGrowthOperations`): a mark under the pointer opens its own list,
 * and its late drawing is one render more. A spec about the marks waits for `growthOperationsDrawn` and reads them from the chart.
 */
import {expect, type Locator, type Page} from '@playwright/test';
import {currentUserId} from './galleryRiskLab';

/** Leaves the marks off on every growth chart this page opens from now on, as the user's own choice would. Signed in, on a page of the app. */
export async function withoutGrowthOperations(page: Page): Promise<void> {
    const key = `lf_${await currentUserId(page)}_dashboard-growth-operations`;
    const off = (name: string) => {
        try {
            localStorage.setItem(name, 'off');
        } catch {
            // A page without a storage of its own (`about:blank`) has no chart either.
        }
    };
    await page.addInitScript(off, key);
    await page.evaluate(off, key);
}

/** The marks of `card` are painted. */
export async function growthOperationsDrawn(card: Locator): Promise<void> {
    await expect(card).toHaveAttribute('data-operations', 'drawn', {timeout: 20_000});
}

/** One mark on the chart: its type, the days it stands for, how many operations it holds, and where it is on the page. */
export interface GrowthMark {
    type: string;
    from: string;
    to: string;
    operations: number;
    x: number;
    y: number;
}

/** The marks inside the plot, asked of the chart itself at this moment (`__lfChart`). */
export async function growthMarks(card: Locator): Promise<GrowthMark[]> {
    return card.locator('[data-chart-ready]').evaluate((node) => {
        type Point = {value: [string, number]; symbolOffset: [number, number]; mark: {type: string; from: string; to: string; rows: unknown[]}};
        type Chart = {getOption(): {series: Array<{id: string; data: Point[]}>}; convertToPixel(finder: Record<string, number>, value: unknown): number; getWidth(): number};
        const chart = (node as unknown as {__lfChart: Chart}).__lfChart;
        const box = node.getBoundingClientRect();
        return chart
            .getOption()
            .series.filter((series) => String(series.id).startsWith('growth-ops-') && series.id !== 'growth-ops-dots')
            .flatMap((series) => series.data)
            .map(({value, symbolOffset, mark}) => ({type: mark.type, from: mark.from, to: mark.to, operations: mark.rows.length, x: chart.convertToPixel({xAxisIndex: 0}, value[0]), y: chart.convertToPixel({yAxisIndex: 0}, value[1]) + symbolOffset[1]}))
            .filter(({x}) => x > 0 && x < chart.getWidth())
            .map((mark) => ({...mark, x: mark.x + box.x, y: mark.y + box.y}));
    });
}
