/**
 * The colours of a chart's legend: its names, and the arrows and the counter of a paged one.
 *
 * ECharts has colours of its own for all of them, the same in both themes: on the dark card the arrow that goes nowhere shone
 * more than the one to press, and the page counter fell under a readable contrast. So every legend spreads this, and names
 * only what is its own (its place, its entries, the size of its counter).
 *
 * @module lib/components/charts/legendColours
 */
import type {chartNeutrals} from '$lib/theme/chartTheme';

/**
 * The colours of a legend, its names `fontSize` px high, from the neutrals the chart took for this draw. `strong`: names in the
 * primary text, for a chart whose other labels are written in it too.
 */
export function legendColours(neutrals: ReturnType<typeof chartNeutrals>, fontSize = 12, strong = false) {
    const {on} = strong ? neutrals.legend.strong : neutrals.legend;
    return {
        textStyle: {color: on, fontSize},
        pageTextStyle: {color: on},
        pageIconColor: on,
        pageIconInactiveColor: neutrals.legendPageIconInactive,
    };
}
