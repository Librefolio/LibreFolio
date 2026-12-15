/**
 * `priceChartTooltip.ts`: the tooltips of the full price chart, driven without the component. What the component hands them
 * (the view) is checked end to end in `PriceChartFull.test.ts` and `PriceChartFull.tooltipEscape.test.ts`; here each rule
 * of the axis tooltip and of the event tooltip is checked on its own.
 *
 * @vitest-environment jsdom
 */
import {existsSync} from 'node:fs';
import {join} from 'node:path';
import {beforeAll, describe, expect, it} from 'vitest';
import type {PriceAxisTooltipView, PriceTooltipTranslate} from './priceChartTooltip';
import type {LineDataPoint} from './LineChart.svelte';
import {formatDay} from '$lib/utils/core/formatAxisDate';
import {formatMonthLabel} from './priceChartHelpers';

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
        expect(header).toContain(`[chart.tooltip.valueAt ${JSON.stringify({date: formatDay('2024-03-29')})}]`);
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
    const view = {activeResolution: 'daily' as const, eventColor: '#ff0000', t};

    it('is empty when the point carries no marker', () => {
        expect(mod.buildEventMarkerTooltip({data: {}}, view)).toBe('');
        expect(mod.buildEventMarkerTooltip({}, view)).toBe('');
    });

    it('writes one marker at the daily resolution: its day in the header, its type and its amount, escaped', () => {
        const marker = {date: DAY, type: '<i>BUY</i>', value: 9.5, currency: 'EUR', currencyFlag: '🇪🇺', notes: 'n<b>'};
        const html = mod.buildEventMarkerTooltip({data: {marker, value: [DAY, 110], bucketValue: 110}}, view);
        expect(html).toContain('data-tooltip-from="2024-03-04"');
        expect(html).toContain('&lt;i&gt;BUY');
        expect(html).toContain('9.5000');
        expect(html).toContain('(🇪🇺 EUR)');
        expect(html).toContain('n&lt;b&gt;');
        expect(html).not.toContain('eventsInPeriod');
    });

    it('lists every marker of a bucket on a coarser resolution, each with its own day', () => {
        const markers = [
            {date: '2024-03-04', type: 'BUY', value: 1},
            {date: '2024-03-06', type: 'SELL', value: 2},
        ];
        const html = mod.buildEventMarkerTooltip({data: {markers, value: ['2024-03-08', 110], bucketInfo: {bucketStart: '2024-03-04', bucketEnd: '2024-03-10'}}}, {...view, activeResolution: 'weekly'});
        expect(html).toContain('chart.tooltip.eventsInPeriod');
        expect(html).toContain('BUY');
        expect(html).toContain('SELL');
    });

    it('marks a converted amount and names its original value, currency and FX date', () => {
        const marker = {date: DAY, type: 'DIVIDEND', value: 1.1, currency: 'EUR', originalValue: 1.25, originalCurrency: 'USD', fxRateDate: '2024-03-01', fxDaysBack: 3};
        const out = text(mod.buildEventMarkerTooltip({data: {marker, value: [DAY, 110]}}, view));
        expect(out).toContain('💱');
        expect(out).toContain('[chart.tooltip.originalValue {"value":"1.2500"}]');
        expect(out).toContain(`[chart.tooltip.fxRateDate ${JSON.stringify({date: formatDay('2024-03-01')})}]`);
        expect(out, 'a rate older than the day says how many days back').toContain('[chart.tooltip.fxDaysBack {"days":"3"}]');
    });
});
