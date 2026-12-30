// @vitest-environment node
/**
 * What a legend is painted with, on the real ECharts and the option of the Growth chart: ECharts' own colours for a
 * switched-off entry, the page counter and the arrows are the same in both themes. On the dark card a name switched off had
 * a contrast of 11.5, more than twice that of the names in use where they were in the muted text (5.0); the arrow of the first
 * page, which goes nowhere, had one over 12, the one to press 4.1 and the counter 3.4.
 */
import * as echarts from 'echarts';
import {describe, expect, it} from 'vitest';
import {CHART_INIT_THEME} from '$lib/components/charts/chartFont';
import {legendColours} from '$lib/components/charts/legendColours';
import {buildGrowthFullOption} from '$lib/features/dashboard/growthChartOption';
import {chartNeutrals} from '$lib/theme/chartTheme';
import {contrastRatio} from '$lib/theme/contrast';
import {chartRoles} from '$lib/theme/roleColors';

const NAMES = ['Purchase Cost', 'Capital', 'Returns', 'Net Asset Value', 'Deposit', 'Withdrawal', 'Dividend'];
const DATES = Array.from({length: 20}, (_, index) => `2026-01-${String(index + 1).padStart(2, '0')}`);

/** The texts and the icons ECharts is about to paint in the legend, `off` being switched off, on a chart too narrow for one page. */
function paintedLegend(dark: boolean, off: string) {
    const option = buildGrowthFullOption({
        isDark: dark,
        scope: undefined,
        viewMode: 'eur',
        pnlSubmode: 'line',
        dates: DATES,
        series: NAMES.map((name, index) => ({type: 'line', name, data: DATES.map((day, step) => [day, 100 + step + index])})) as echarts.SeriesOption[],
        zoomWindow: {start: 0, end: 100},
        xAxisPolicy: null,
        gridRight: '4%',
        ladderAxis: null,
        tooltip: () => ({}) as never,
    } as unknown as Parameters<typeof buildGrowthFullOption>[0]);
    const chart = echarts.init(null as never, CHART_INIT_THEME, {renderer: 'svg', ssr: true, width: 320, height: 300});
    chart.setOption(option);
    chart.dispatchAction({type: 'legendUnSelect', name: off});
    chart.renderToSVGString();
    interface Piece {
        type: string;
        name?: string;
        style: {text?: string; fill?: string};
    }
    const painted = (chart.getZr() as unknown as {storage: {getDisplayList(update: boolean): Piece[]}}).storage.getDisplayList(true).map(({type, name, style}) => ({type, name, text: style.text, fill: style.fill}));
    chart.dispose();
    return painted;
}

describe.each([
    ['light', false],
    ['dark', true],
])('the legend of a chart, %s theme', (_name, dark) => {
    const roles = chartRoles(dark, null);
    const card = roles.color('--lf-surface-card');
    const contrast = (colour: string | undefined) => contrastRatio(String(colour), card, card);
    const painted = paintedLegend(dark, NAMES[1]);
    const fillOf = (text: string | RegExp) => painted.find((piece) => piece.type === 'tspan' && (typeof text === 'string' ? piece.text === text : text.test(piece.text ?? '')))?.fill;

    it('writes the names in use to be read, and one switched off fainter than them', () => {
        expect(contrast(fillOf(NAMES[0]))).toBeGreaterThanOrEqual(4.5);
        expect(fillOf(NAMES[1]), 'the name switched off is drawn').toBeDefined();
        expect(contrast(fillOf(NAMES[1]))).toBeLessThan(contrast(fillOf(NAMES[0])) - 3);
        expect(contrast(fillOf(NAMES[1])), 'and still a word to read: a click brings it back').toBeGreaterThanOrEqual(4.5);
    });

    it('draws the arrow to press stronger than the one that goes nowhere: the first page has nothing before it', () => {
        const [back, forward] = painted.filter((piece) => piece.name?.startsWith('page')).map((piece) => piece.fill);
        const {pageIconColor, pageIconInactiveColor} = legendColours(chartNeutrals(dark, null));
        expect([back, forward]).toEqual([pageIconInactiveColor, pageIconColor]);
        expect(contrast(forward)).toBeGreaterThan(contrast(back) + 3);
    });

    it('writes the page counter as the names, not in a grey of ECharts’ own', () => {
        expect(fillOf(/^\d+\/\d+$/), 'the legend has more than one page').toBeDefined();
        expect(contrast(fillOf(/^\d+\/\d+$/))).toBeGreaterThanOrEqual(4.5);
    });
});
