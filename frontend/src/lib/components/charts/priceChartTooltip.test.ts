/**
 * `priceChartTooltip.ts`: the tooltips of the full price chart, driven without the component. What the component hands them
 * (the view) is checked end to end in `PriceChartFull.test.ts` and `PriceChartFull.tooltipEscape.test.ts`; here each rule
 * of the axis tooltip and of the event tooltip is checked on its own.
 *
 * @vitest-environment jsdom
 */
import {existsSync} from 'node:fs';
import {join} from 'node:path';
import {afterEach, beforeAll, describe, expect, it} from 'vitest';
import type {PriceAxisTooltipView, PriceTooltipTranslate} from './priceChartTooltip';
import type {LineDataPoint} from './LineChart.svelte';
import {formatDay} from '$lib/utils/core/formatAxisDate';
import {formatMonthLabel} from './priceChartHelpers';
import {formatPrice, formatExactDecimal} from '$lib/utils/core/formatFixed';
import {formatPercent} from '$lib/utils/core/formatPercent';
import {CHART_TOOLTIP_COLORS, INCOME_EVENT_COLORS} from '$lib/theme/chartTheme';
import {toRgba} from '$lib/theme/colorAlpha';
import {contrastRatio} from '$lib/theme/contrast';
import {chartRoles} from '$lib/theme/roleColors';
import {rolePair} from '$lib/theme/seriesRoles';
import {escapeHtml} from '$lib/utils/core/escapeHtml';

type Module = typeof import('./priceChartTooltip');
let mod: Module;

beforeAll(async () => {
    // `signalLabel.ts` reads the generated client at module load.
    expect(existsSync(join(process.cwd(), 'src', 'lib', 'api', 'generated.ts')), 'src/lib/api/generated.ts is absent: run `./dev.py api sync`.').toBe(true);
    mod = await import('./priceChartTooltip');
}, 180_000);

/** The translator echoes the key and its values: the tests assert the structure, not a language. */
const t: PriceTooltipTranslate = (key, options) => `[${key}${options?.values ? ' ' + JSON.stringify(options.values) : ''}]`;

const DAY = '2024-03-04';
const MAIN = 'Main <asset>';
const LINE: LineDataPoint[] = [
    {date: '2024-03-01', value: 100},
    {date: DAY, value: 110},
];

function axisView(overrides: Partial<PriceAxisTooltipView> = {}): PriceAxisTooltipView {
    return {
        activeResolution: 'daily',
        bucketInfoByDate: new Map(),
        resolvedOverlaySignals: [],
        resolvedLineData: LINE,
        hasOriginalValues: false,
        ghostLabel: '',
        displayCurrencyProp: undefined,
        displayCurrencyFlag: undefined,
        mainCurrencyProp: undefined,
        mainCurrencyFlagProp: undefined,
        mainSeriesName: MAIN,
        mainIconUrl: undefined,
        mainAssetType: undefined,
        overlaySignalInfoMap: undefined,
        mainPointContext: undefined,
        overlayPointMeta: new Map(),
        isPercentage: false,
        showMainDelta: true,
        staleLookup: new Map(),
        fxStaleLookup: new Map(),
        staleLabel: undefined,
        fxStaleLabel: undefined,
        tooltipColors: {aside: '#111111', staleWarning: '#222222'},
        t,
        chartWidth: () => 0,
        ...overrides,
    };
}

const row = (seriesName: string, value: unknown, extra: Record<string, unknown> = {}) => ({axisValue: DAY, seriesName, seriesType: 'line', color: '#2563eb', value, ...extra});
const text = (html: string): string => {
    const host = document.createElement('div');
    host.innerHTML = html;
    return host.textContent ?? '';
};

describe('buildTooltipHeader', () => {
    it('tags a day with itself, whatever form the axis value has', () => {
        expect(mod.buildTooltipHeader(DAY, 'daily', t)).toContain('data-tooltip-from="2024-03-04" data-tooltip-to="2024-03-04"');
        expect(mod.buildTooltipHeader('2024-03-04T00:00:00', 'daily', t)).toContain('data-tooltip-from="2024-03-04"');
    });

    it('tags a week with its first and last day, and names it with the week-range key', () => {
        const header = mod.buildTooltipHeader('2024-03-08', 'weekly', t, {bucketStart: '2024-03-04', bucketEnd: '2024-03-10'});
        expect(header).toContain('data-tooltip-from="2024-03-04"');
        // The point stands for its week up to its own day, the last one with data: not the Sunday.
        expect(header).toContain(`[chart.tooltip.weekRange ${JSON.stringify({start: formatDay('2024-03-04'), end: formatDay('2024-03-08')})}]`);
        expect(header).toContain('data-tooltip-to="2024-03-08"');
    });

    it('names a month with the month key and the last day it has data for', () => {
        const header = mod.buildTooltipHeader('2024-03-29', 'monthly', t, {bucketStart: '2024-03-01', bucketEnd: '2024-03-31'});
        expect(header).toContain(`[chart.tooltip.monthLabel ${JSON.stringify({month: formatMonthLabel('2024-03-29')})}]`);
        // The note is escaped, and this stub's values carry quotes.
        expect(header).toContain(escapeHtml(`[chart.tooltip.valueAt ${JSON.stringify({date: formatDay('2024-03-29')})}]`));
    });
});

describe('buildAxisTooltip', () => {
    it('opens on the header, writes one row per series with its value, and shows the delta from the first point on the main row', () => {
        const out = text(mod.buildAxisTooltip([row(MAIN, 110)], axisView()));
        expect(out).toContain(MAIN);
        expect(out).toContain('110.0000');
        expect(out, 'barrier: the delta from 100 to 110').toContain('+10');
    });

    it('shows no delta when the view says so, or when the first point has no price', () => {
        expect(text(mod.buildAxisTooltip([row(MAIN, 110)], axisView({showMainDelta: false})))).not.toContain('Δ');
        expect(text(mod.buildAxisTooltip([row(MAIN, 110)], axisView({resolvedLineData: [{date: DAY, value: 0, missing: true}]})))).not.toContain('Δ');
    });

    it('skips the helper series, the events, an empty value and a name it has already written', () => {
        const rows = [row(MAIN, 110), row('Pending', 1), row('__baseline__', 1), row('__overview__', 1), row('Events: BUY', 1), row('Peer', null), row('Peer', undefined), row(MAIN, 111)];
        const out = text(mod.buildAxisTooltip(rows, axisView()));
        expect(out.match(/110\.0000/g)).toHaveLength(1);
        expect(out).not.toContain('111.0000');
        expect(out).not.toContain('Pending');
        expect(out).not.toContain('Peer');
    });

    it('hides the lower line and the band of a band signal, and keeps its middle', () => {
        const view = axisView({resolvedOverlaySignals: [{label: 'BB', seriesType: 'band', yAxisIndex: 0}]});
        const out = text(mod.buildAxisTooltip([row(MAIN, 110), row('BB Lower', 9), row('BB Band', 8), row('BB', 7)], view));
        expect(out).toContain('7.0000');
        expect(out).not.toContain('9.0000');
        expect(out).not.toContain('8.0000');
    });

    it('writes a % after a main-axis value in percentage view, and none after a value on a secondary axis, which carries its own note', () => {
        const view = axisView({isPercentage: true, resolvedOverlaySignals: [{label: 'RSI', yAxisIndex: 1, axisLabel: 'RSI <0-100>'}]});
        const html = mod.buildAxisTooltip([row(MAIN, 10), row('RSI', 55)], view);
        const out = text(html);
        expect(out).toContain('10.0000%');
        expect(out).toContain('55.0000');
        expect(out).not.toContain('55.0000%');
        expect(out, 'the axis note is escaped, not parsed').toContain('[RSI <0-100>]');
        expect(html).not.toContain('<0-100>');
    });

    it('writes no delta after a main-axis value in percentage view: the row already is the change from the start (L10)', () => {
        const out = text(mod.buildAxisTooltip([row(MAIN, 10)], axisView({isPercentage: true})));
        expect(out).toContain('10.0000%');
        expect(out).not.toContain('Δ');
        expect(text(mod.buildAxisTooltip([row(MAIN, 110)], axisView())), 'the absolute view keeps its delta').toContain('Δ');
    });

    it('draws the ghost row with the dashed look and without a delta', () => {
        const view = axisView({hasOriginalValues: true, ghostLabel: '💱 Main (🇺🇸 USD)'});
        const html = mod.buildAxisTooltip([row('💱 Main (🇺🇸 USD)', 120)], view);
        expect(html).toContain('opacity:0.7');
        expect(text(html)).not.toContain('Δ');
    });

    it('names the display currency of a converted main series and the main currency of a native one, escaped', () => {
        const converted = axisView({hasOriginalValues: true, ghostLabel: 'g', displayCurrencyProp: 'EUR', displayCurrencyFlag: '🇪🇺', mainCurrencyProp: 'USD', mainCurrencyFlagProp: '🇺🇸'});
        expect(text(mod.buildAxisTooltip([row(MAIN, 110)], converted))).toContain('(🇪🇺 EUR) 💱');
        const native = axisView({mainCurrencyProp: '<b>', mainCurrencyFlagProp: '🇺🇸'});
        const html = mod.buildAxisTooltip([row(MAIN, 110)], native);
        expect(html).toContain('(🇺🇸 &lt;b&gt;)');
    });

    it('adds the reference, price and FX dates of the point under the pointer to the main row', () => {
        const context = {referenceTargetDate: '2024-03-01', referencePriceDate: '2024-02-29', currentPriceDate: '2024-03-01', currentFxDate: '2024-03-01', referenceFxDate: null};
        const view = axisView({mainPointContext: new Map([[DAY, context]]) as unknown as PriceAxisTooltipView['mainPointContext']});
        const out = text(mod.buildAxisTooltip([row(MAIN, 110)], view));
        expect(out).toContain('↩');
        expect(out).toContain('📅');
        expect(out).toContain('💱');
        expect(out, 'a missing FX date is a dash').toContain('/ —');
    });

    it('appends the stale warning of the day', () => {
        const view = axisView({staleLookup: new Map([[DAY, 3]]), staleLabel: (days: number) => `stale ${days}d`});
        expect(text(mod.buildAxisTooltip([row(MAIN, 110)], view))).toContain('stale 3d');
    });

    it('fits the tooltip to the chart width read at the hover, not at the draw', () => {
        let width = 0;
        const view = axisView({chartWidth: () => width});
        const loose = mod.buildAxisTooltip([row(MAIN, 110)], view);
        expect(loose.startsWith('<div style="max-width'), 'a chart of unknown width leaves the tooltip as it is, unwrapped').toBe(false);
        width = 300;
        expect(mod.buildAxisTooltip([row(MAIN, 110)], view).startsWith('<div style="max-width:268px')).toBe(true);
    });

    it('is empty when no series is under the pointer', () => {
        expect(mod.buildAxisTooltip([], axisView())).toBe('');
    });
});

describe('buildEventMarkerTooltip', () => {
    const line = {name: MAIN, currency: 'EUR', currencyFlag: '🇪🇺', isPercentage: false};
    const view = {activeResolution: 'daily' as const, line, t};
    const point = (markers: Array<Record<string, unknown>>, extra: Record<string, unknown> = {}) => ({
        data: {marker: markers[0], markers, value: [DAY, 110], bucketValue: 110, ...extra},
    });
    const div = (marker: Record<string, unknown> = {}) => ({date: DAY, type: 'DIVIDEND', emoji: '💰', value: 0.4, currency: 'EUR', currencyFlag: '🇪🇺', quoteBase: 1, ...marker});
    const interest = (marker: Record<string, unknown> = {}) => ({date: DAY, type: 'INTEREST', emoji: '📈', value: 1.25, currency: 'EUR', currencyFlag: '🇪🇺', quoteBase: 1, ...marker});
    const split = (marker: Record<string, unknown> = {}) => ({date: DAY, type: 'SPLIT', emoji: '✂️', value: 2, currency: 'EUR', quoteBase: 1, ...marker});

    it('is empty when the point carries no marker', () => {
        expect(mod.buildEventMarkerTooltip({data: {}}, view)).toBe('');
        expect(mod.buildEventMarkerTooltip({}, view)).toBe('');
    });

    it('opens on the day, then the event: its emoji from the backend, its translated type, its amount in bold and its base (V3)', () => {
        const html = mod.buildEventMarkerTooltip(point([div({value: 1234.5})]), view);
        const out = text(html);
        expect(html).toContain('data-tooltip-from="2024-03-04"');
        expect(out).toContain('💰 [assetDetail.eventType.DIVIDEND]');
        expect(html, 'the amount is bold').toContain(`<strong>${formatPrice(1234.5, {minDecimals: 4})}</strong>`);
        expect(out).toContain('(🇪🇺 EUR)');
        expect(out, 'a quote on a base of 1 says «per unit»').toContain('[chart.tooltip.perUnits {"base":1}]');
        expect(out.indexOf('assetDetail.eventType.DIVIDEND'), 'the day is above the event').toBeGreaterThan(out.indexOf(formatDay(DAY)));
    });

    it('says «per N units» for a quote on a base of N, and nothing when the base is not known', () => {
        expect(text(mod.buildEventMarkerTooltip(point([div({quoteBase: 100})]), view))).toContain('[chart.tooltip.perUnits {"base":100}]');
        expect(text(mod.buildEventMarkerTooltip(point([div({quoteBase: undefined})]), view))).not.toContain('perUnits');
    });

    it("writes the line below the event, in the line's own unit: its name, its currency and its value (no delta)", () => {
        const out = text(mod.buildEventMarkerTooltip(point([div()]), view));
        const lineRow = out.slice(out.indexOf(MAIN));
        expect(out.indexOf(MAIN), 'the line is under the event').toBeGreaterThan(out.indexOf('assetDetail.eventType.DIVIDEND'));
        expect(lineRow).toContain('(🇪🇺 EUR)');
        expect(lineRow).toContain(formatPrice(110, {minDecimals: 4}));
        expect(out).not.toContain('Δ');
        const percent = text(mod.buildEventMarkerTooltip(point([div()], {bucketValue: 10}), {...view, line: {...line, isPercentage: true}}));
        expect(percent, 'in percentage view the line value is a percentage').toContain(formatPercent(10, {digits: 4, signed: false}));
        expect(percent).not.toContain('Δ');
    });

    it('colours the type badge from the theme tables, not from a literal', () => {
        const html = mod.buildEventMarkerTooltip(point([div(), interest()]), view);
        expect(html).toContain(CHART_TOOLTIP_COLORS.eventBadge('DIVIDEND').text);
        expect(html).toContain(CHART_TOOLTIP_COLORS.eventBadge('INTEREST').text);
        expect(CHART_TOOLTIP_COLORS.eventBadge('DIVIDEND').text, 'a dividend and an interest do not share a badge').not.toBe(CHART_TOOLTIP_COLORS.eventBadge('INTEREST').text);
    });

    it('writes a split as its ratio, with no currency and no «per unit», and names the number', () => {
        const out = text(mod.buildEventMarkerTooltip(point([split({value: 0.1})]), view));
        expect(out).toContain('✂️ [assetDetail.eventType.SPLIT]');
        expect(out).toContain(`${formatExactDecimal(0.1)} [chart.tooltip.splitRatio]`);
        expect(out.slice(0, out.indexOf(MAIN)), 'the split row has no currency').not.toContain('EUR');
        expect(out).not.toContain('perUnits');
    });

    it('lists the events of one day as one row each, the base said once under the list (V3 compact)', () => {
        const html = mod.buildEventMarkerTooltip(point([div(), interest(), split()]), view);
        const out = text(html);
        expect(out.match(/\[assetDetail\.eventType\.\w+\]/g), 'one row per event, in the order they arrive').toEqual(['[assetDetail.eventType.DIVIDEND]', '[assetDetail.eventType.INTEREST]', '[assetDetail.eventType.SPLIT]']);
        expect(out).toContain(formatPrice(0.4, {minDecimals: 4}));
        expect(out).toContain(formatPrice(1.25, {minDecimals: 4}));
        expect(out.match(/chart\.tooltip\.perUnits/g), 'the base is said once, not per row').toBeNull();
        expect(out.match(/chart\.tooltip\.amountsPerUnits/g)).toHaveLength(1);
        expect(out, 'with a split in the list the footer names the ratio too').toContain('chart.tooltip.splitRatio');
        expect(out.indexOf(MAIN), 'the line stays last').toBeGreaterThan(out.lastIndexOf('assetDetail.eventType.SPLIT'));
    });

    it("leaves the footer's base out when the base is not known, and its ratio out when no split is listed", () => {
        const noBase = text(mod.buildEventMarkerTooltip(point([div({quoteBase: undefined}), interest({quoteBase: undefined})]), view));
        expect(noBase).not.toContain('amountsPerUnits');
        const noSplit = text(mod.buildEventMarkerTooltip(point([div(), interest()]), view));
        expect(noSplit).toContain('[chart.tooltip.amountsPerUnits {"base":1}]');
        expect(noSplit).not.toContain('splitRatio');
    });

    it('keeps the notes, the original value, the exchange date and the compared asset of an event, escaped, in both forms', () => {
        const rich = div({notes: 'n<b>', originalValue: 1.25, originalCurrency: 'USD', originalCurrencyFlag: '🇺🇸', fxRateDate: '2024-03-01', fxDaysBack: 3, assetLabel: 'Beta <i>'});
        for (const markers of [[rich], [rich, interest()]]) {
            const html = mod.buildEventMarkerTooltip(point(markers), view);
            const out = text(html);
            expect(html).toContain('n&lt;b&gt;');
            expect(html).not.toContain('<i>');
            expect(out).toContain('💱');
            expect(out).toContain('[chart.tooltip.originalValue {"value":"1.2500"}]');
            expect(out).toContain(`[chart.tooltip.fxRateDate ${JSON.stringify({date: formatDay('2024-03-01')})}]`);
            expect(out).toContain('[chart.tooltip.fxDaysBack {"days":"3"}]');
            expect(out).toContain('🔗');
        }
    });

    it("names an unknown type as it came, escaped, and keeps the marker's own emoji", () => {
        const echo: PriceTooltipTranslate = (key) => key;
        const html = mod.buildEventMarkerTooltip(point([div({type: '<i>ODD</i>', emoji: '📌'})]), {...view, t: echo});
        expect(html).toContain('📌 &lt;i&gt;ODD&lt;/i&gt;');
        expect(html).not.toContain('<i>');
    });

    it('lists every marker of a period, all types, each with its own day, on a coarser resolution', () => {
        const markers = [div({date: '2024-03-04'}), interest({date: '2024-03-06'})];
        const html = mod.buildEventMarkerTooltip({data: {markers, value: ['2024-03-08', 110], bucketInfo: {bucketStart: '2024-03-04', bucketEnd: '2024-03-10'}}}, {...view, activeResolution: 'weekly'});
        const out = text(html);
        expect(out).toContain('chart.tooltip.eventsInPeriod');
        expect(out).toContain(formatDay('2024-03-04'));
        expect(out).toContain(formatDay('2024-03-06'));
        expect(out).toContain('assetDetail.eventType.DIVIDEND');
        expect(out).toContain('assetDetail.eventType.INTEREST');
    });
});

/**
 * One colour per event (the designer's round 5, D17): the badge that names an event reads the entry the Growth chart and the
 * lots draw it with, `INCOME_EVENT_COLORS`; a maturity, a price adjustment and a split are no income, so they stay neutral.
 */
describe('the badge of an event wears the colour of its income in the other charts', () => {
    afterEach(() => {
        document.documentElement.classList.remove('dark');
    });

    describe.each([
        ['light', false],
        ['dark', true],
    ] as const)('the badge of the event tooltip, %s theme', (theme, dark) => {
        const badge = (type: string) => {
            document.documentElement.classList.toggle('dark', dark);
            return CHART_TOOLTIP_COLORS.eventBadge(type);
        };

        it.each([
            ['DIVIDEND', INCOME_EVENT_COLORS.dividend],
            ['INTEREST', INCOME_EVENT_COLORS.lotInterest],
            ['REWARD', INCOME_EVENT_COLORS.reward],
            ['MATURITY_SETTLEMENT', rolePair('--lf-text-secondary')],
            ['PRICE_ADJUSTMENT', rolePair('--lf-text-secondary')],
            ['SPLIT', rolePair('--lf-text-secondary')],
        ])('%s', (type, pair) => {
            expect(badge(type)).toEqual({text: pair[theme], background: toRgba(pair[theme], 0.15)});
        });

        it.each(['DIVIDEND', 'INTEREST', 'REWARD', 'SPLIT'])('%s: its text reads at 4.5:1 or more on its own tint, on the card', (type) => {
            const {text, background} = badge(type);
            expect(contrastRatio(text, background, chartRoles(dark).color('--lf-surface-card'))).toBeGreaterThanOrEqual(4.5);
        });
    });
});
