/**
 * The colours of a chart's legend: its names, the entries switched off, and the arrows and the counter of a paged one.
 *
 * ECharts has colours of its own for all of them, the same in both themes: on the dark card a switched-off name and the
 * arrow that goes nowhere shone more than the ones in use, and the page counter fell under a readable contrast. So every legend
 * spreads this, and names only what is its own (its place, its entries, the size of its counter).
 *
 * @module lib/components/charts/legendColours
 */
import type {chartNeutrals} from '$lib/theme/chartTheme';

/** The colours of a legend, its names `fontSize` px high, from the neutrals the chart took for this draw. */
export function legendColours(neutrals: ReturnType<typeof chartNeutrals>, fontSize = 12) {
    const {on, off} = neutrals.legend;
    return {
        textStyle: {color: on, fontSize},
        inactiveColor: off,
        inactiveBorderColor: off,
        lineStyle: {inactiveColor: off},
        pageTextStyle: {color: on},
        pageIconColor: on,
        pageIconInactiveColor: neutrals.legendPageIconInactive,
    };
}
