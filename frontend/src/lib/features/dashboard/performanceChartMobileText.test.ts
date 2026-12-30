// @vitest-environment jsdom
/**
 * The texts the Performance chart draws by hand on a narrow screen («Your positions», Period, bars): the row's name, the pill
 * of its state, its net, the section of the other effects. They are painted by a custom series, where the drawing library reads
 * `fill`: a rich text that names a `color` instead comes out black in both themes (seen by the developer on a phone, 29/12/2026).
 *
 * The option goes through the real ECharts, server-side, and the test reads what it is about to paint: the pieces of text and
 * the boxes of the display list, with their colours, fonts and places. Only the canvas that measures a text is stood in for: jsdom
 * has none, and both the chart and ECharts would fall back to two different estimates.
 */
import {afterAll, beforeAll, describe, expect, it, vi} from 'vitest';
import * as echarts from 'echarts';
import {CHART_FONT_FAMILY, CHART_INIT_THEME} from '$lib/components/charts/chartFont';
import {contrastRatio} from '$lib/theme/contrast';
import {chartRoles} from '$lib/theme/roleColors';
import {buildPerformanceLabels, buildAxisRich} from './performanceChartLabels';
import {buildPerformanceOption} from './performanceChartOption';
import {buildChartRows, buildDisplayRows, computeAxisBound, type AssetPeriodContribution} from './performanceChartRows';

const CAPTIONS: Record<string, string> = {'dashboard.openPositions': 'Ouvertes', 'dashboard.closedPositions': 'Fermées'};
const t = (key: string): string => CAPTIONS[key] ?? key;
const SECTION = 'Other effects of the period';

function position(name: string, pnl: string, percent: string, sold = false): AssetPeriodContribution {
    return {asset_id: name.length, asset_name: name, asset_ticker: 'TCK', asset_type: 'STOCK', broker_id: 1, broker_name: 'B', period_unrealized_delta: pnl, period_pnl: pnl, period_pnl_percent: percent, start_value: '1000', end_value: '1100', is_fully_sold: sold};
}

const LONG_NAME = 'Wide World Women Momentum Fund';
const POSITIONS = [position('Alpha', '5', '0.012'), position('Beta', '716.24', '0.071', true), position('Gamma', '-685.94', '-0.302'), position(LONG_NAME, '-120.5', '-0.02')];
const EFFECTS = [{description: 'Exchange effect', category: 'Other', period_pnl: '-33.78'}];

interface Box {
    x: number;
    y: number;
    width: number;
    height: number;
}
interface Painted extends Box {
    type: string;
    text?: string;
    fill?: string;
    font?: string;
}

/** What ECharts is about to paint on a chart `width` wide, each piece with its place on the canvas. */
function paint(dark: boolean, width: number, currency = 'EUR'): Painted[] {
    const chartRows = buildChartRows(POSITIONS, EFFECTS, SECTION);
    const displayRows = buildDisplayRows(chartRows, true);
    const chart = echarts.init(null as never, CHART_INIT_THEME, {renderer: 'svg', ssr: true, width, height: chartRows.length * 54 + 32});
    chart.setOption(
        buildPerformanceOption({isDark: dark, scope: undefined, currency, t, labels: buildPerformanceLabels(t), displayRows, isMobile: () => true, hoveredRowKey: () => null, axisBound: computeAxisBound(chartRows), visibleBottom: () => null} as unknown as Parameters<
            typeof buildPerformanceOption
        >[0]),
    );
    chart.renderToSVGString();
    interface Piece {
        type: string;
        style: {text?: string; fill?: string; font?: string};
        getBoundingRect(): Box & {clone(): Box & {applyTransform(m: unknown): void}};
        transform: unknown;
    }
    const list = (chart.getZr() as unknown as {storage: {getDisplayList(update: boolean): Piece[]}}).storage.getDisplayList(true);
    const painted = list.map((piece) => {
        const rect = piece.getBoundingRect().clone();
        if (piece.transform) rect.applyTransform(piece.transform);
        return {type: piece.type, text: piece.style.text, fill: piece.style.fill, font: piece.style.font, x: rect.x, y: rect.y, width: rect.width, height: rect.height};
    });
    chart.dispose();
    return painted;
}

const texts = (painted: Painted[]) => painted.filter((piece) => piece.type === 'tspan' && piece.text);
const inside = (outer: Painted, inner: Painted) => inner.x >= outer.x - 0.5 && inner.x + inner.width <= outer.x + outer.width + 0.5 && inner.y >= outer.y - 0.5 && inner.y + inner.height <= outer.y + outer.height + 0.5;
/** The box a pill's word stands on: the smallest one around it. */
const pillOf = (painted: Painted[], word: Painted) => painted.filter((piece) => piece.type === 'rect' && piece.fill && piece.fill !== 'none' && inside(piece, word)).sort((a, b) => a.width - b.width)[0];

const WIDE: Record<string, number> = {' ': 0.278, '.': 0.278, ',': 0.278, '(': 0.333, ')': 0.333, '%': 0.889, '-': 0.333};
const originalGetContext = HTMLCanvasElement.prototype.getContext;

beforeAll(() => {
    HTMLCanvasElement.prototype.getContext = vi.fn(function () {
        return {
            font: '',
            measureText(this: {font: string}, text: string) {
                const size = Number(/([\d.]+)px/.exec(this.font)?.[1] ?? 12);
                return {width: [...text].reduce((sum, char) => sum + (WIDE[char] ?? 0.58) * size, 0)};
            },
        };
    }) as never;
});
afterAll(() => {
    HTMLCanvasElement.prototype.getContext = originalGetContext;
});

describe.each([
    {theme: 'light', dark: false},
    {theme: 'dark', dark: true},
])('the hand-drawn texts of a narrow chart, $theme theme', ({dark}) => {
    const card = chartRoles(dark, undefined).color('--lf-surface-card');

    it('are readable where they stand: 4.5:1 on the card, and on its pill for the word of a pill', () => {
        const painted = paint(dark, 356);
        const written = texts(painted);
        for (const part of ['Alpha (TCK)', 'Beta (TCK)', SECTION, 'Exchange effect', 'Ouvertes', 'Fermées']) expect(written.map((piece) => piece.text)).toContain(part);
        for (const piece of written) {
            const pill = ['Ouvertes', 'Fermées'].includes(piece.text!) ? pillOf(painted, piece) : null;
            if (pill !== null) expect(pill, `«${piece.text}» stands on no pill`).toBeDefined();
            const background = pill?.fill ?? card;
            expect(contrastRatio(piece.fill!, background), `«${piece.text}» ${piece.fill} on ${background}`).toBeGreaterThanOrEqual(4.5);
        }
    });

    it('take the font of every chart', () => {
        for (const piece of texts(paint(dark, 356))) expect(piece.font, `the font of «${piece.text}»`).toContain(CHART_FONT_FAMILY);
    });

    it('every style of a row reads on the card or on its own pill, the desktop axis included', () => {
        for (const [name, style] of Object.entries(buildAxisRich(dark, undefined, true)) as [string, {color: string; backgroundColor?: string}][]) {
            expect(contrastRatio(style.color, style.backgroundColor ?? card), name).toBeGreaterThanOrEqual(4.5);
        }
    });
});

describe('a narrow row keeps its parts apart', () => {
    const NETS = /\d/;

    it.each([
        {width: 356, currency: 'EUR'},
        {width: 356, currency: 'CHF'},
        {width: 290, currency: 'EUR'},
        {width: 290, currency: 'CHF'},
        {width: 460, currency: 'EUR'},
    ])('neither the net nor the name goes under the pill ($width px, $currency)', ({width, currency}) => {
        const painted = paint(false, width, currency);
        const words = texts(painted).filter((piece) => ['Ouvertes', 'Fermées'].includes(piece.text!));
        expect(words).toHaveLength(4);
        for (const word of words) {
            const pill = pillOf(painted, word);
            const net = texts(painted).find((piece) => piece !== word && NETS.test(piece.text!) && piece.x > width / 2 && Math.abs(piece.y - word.y) < 10);
            expect(net, `no net beside «${word.text}»`).toBeDefined();
            expect(net!.x, `«${net!.text}» starts before the end of its pill`).toBeGreaterThanOrEqual(pill.x + pill.width);
            const name = texts(painted).find((piece) => piece.x < 10 && Math.abs(piece.y - word.y) < 10)!;
            expect(name.x + name.width, `«${name.text}» runs under its pill`).toBeLessThanOrEqual(pill.x);
        }
    });

    it('the rule of a section starts after its title, never through it', () => {
        const painted = paint(false, 356);
        const title = texts(painted).find((piece) => piece.text === SECTION)!;
        const through = painted.filter((piece) => piece.type === 'line' && piece.width > 50 && piece.y > title.y - 4 && piece.y < title.y + title.height + 4);
        expect(through.length, 'the section has its rule').toBeGreaterThan(0);
        for (const rule of through) expect(rule.x).toBeGreaterThanOrEqual(title.x + title.width);
    });
});
