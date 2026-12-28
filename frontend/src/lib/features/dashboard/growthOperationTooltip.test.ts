// @vitest-environment jsdom
/**
 * The list a mark of the Growth chart opens (CO-1): five operations and the count of the others, each in its own currency,
 * and the line's value exactly as the chart's own tooltip writes it.
 */
import {afterEach, beforeAll, describe, expect, it} from 'vitest';
import {get} from 'svelte/store';
import {_} from '$lib/i18n';
import {setupI18n} from '$test/component';
import {setPrivacyEnabled} from '$lib/stores/app/privacyStore.svelte';
import {buildTooltipTheme} from '$lib/components/charts/echartsTooltipHelpers';
import {buildGrowthTooltip, type GrowthTooltipView, type Translate} from './growthChartTooltip';
import {growthEurLabels, growthPnlLabels} from './growthChartSeries';
import type {AggregatedResolutionData, BucketInfo} from './growthChartData';
import type {OperationMark, OperationRow} from './growthOperationMarks';
import {buildOperationTooltip, OPERATION_LIST_LIMIT, operationLineValue} from './growthOperationTooltip';

const t: Translate = (key, options) => get(_)(key, options as never);
const DAYS = ['2026-01-01', '2026-01-05', '2026-01-09'];
const metric = (values: Array<number | null>) => ({values, points: []});
function entryOf(extra: Partial<AggregatedResolutionData> = {}): AggregatedResolutionData {
    const buckets: BucketInfo[] = DAYS.map((date) => ({date, bucketStart: date, bucketEnd: date, resolution: 'daily'}));
    const zero = metric([0, 0, 0]);
    return {
        resolution: 'daily',
        ladder: false,
        dates: DAYS,
        buckets,
        eur: {bookAssetLike: zero, cashContributed: zero, cashGenerated: zero, capitalBaseline: zero, totalPnl: zero, nav: metric([1000, 2000.5, 3000])},
        pct: {mwrrCum: metric([1, 2, 3]), twrr: metric([4, 5.25, 6]), roi: metric([7, 8, 9])},
        pnl: {
            total: metric([10, -442.48, 30]),
            brokers: [],
            candle: {points: DAYS.map((_day, index) => ({open: 1, high: 9, low: 0, close: 5 + index})) as never},
            income: {dividend: zero, interest: zero},
            costs: zero,
            deposits: zero,
            acquisition: {fromNewCapital: zero, fromReinvested: zero},
        },
        ...extra,
    };
}
const chartView = (extra: Partial<GrowthTooltipView> = {}): Omit<GrowthTooltipView, 'isDark' | 'theme'> => ({
    entry: entryOf(),
    viewMode: 'pnl',
    pnlSubmode: 'line',
    ladderActive: false,
    candleWidthCaption: () => '1W',
    eurLabels: growthEurLabels(t),
    pnlLabels: growthPnlLabels(t),
    baseCurrency: 'EUR',
    t,
    pctRows: [
        {key: 'mwrrCum', name: 'MWRR', colorKey: 'nav'},
        {key: 'twrr', name: 'TWRR', colorKey: 'invested'},
    ],
    mwrrAt: () => null,
    ...extra,
});
const theme = buildTooltipTheme(false);
const row = (id: number, extra: Partial<OperationRow> = {}): OperationRow => ({id, date: '2026-01-06', type: 'BUY', broker_id: 7, asset_id: 3, quantity: '0.0055', cash: {code: 'EUR', amount: '-380.00'}, ...extra});
const markOf = (rows: OperationRow[], extra: Partial<OperationMark> = {}): OperationMark => ({type: 'BUY', rows, from: '2026-01-06', to: '2026-01-06', slots: 1, index: 1, ...extra});
function box(mark: OperationMark, chart = chartView(), names: {asset?: string | null; broker?: string | null} = {}): HTMLElement {
    const host = document.createElement('template');
    host.innerHTML = buildOperationTooltip(mark, {chart, theme, assetName: () => (names.asset === undefined ? 'Bitcoin' : names.asset), brokerName: () => (names.broker === undefined ? 'Wallet' : names.broker), maxWidthPx: 300});
    return host.content.firstElementChild as HTMLElement;
}
const rowsOf = (element: HTMLElement) => [...element.querySelectorAll<HTMLElement>('[data-operation-row]')];

beforeAll(async () => {
    await setupI18n();
});
afterEach(() => setPrivacyEnabled(false));

describe('buildOperationTooltip', () => {
    it('one operation: the type, the day, the asset, the quantity without a sign, the broker, the amount', () => {
        const element = box(markOf([row(1)]));
        expect(element.firstElementChild?.textContent).toBe(t('transactions.types.BUY'));
        const text = rowsOf(element)[0].textContent ?? '';
        for (const part of ['Bitcoin', '0.0055', 'Wallet', '380.00', 'EUR']) expect(text).toContain(part);
        expect(element.querySelector('[data-tooltip-from]')?.getAttribute('data-tooltip-to')).toBe('2026-01-06');
    });

    it(`lists ${OPERATION_LIST_LIMIT} and counts the others, all of them at exactly ${OPERATION_LIST_LIMIT}`, () => {
        const many = (count: number) => Array.from({length: count}, (_row, index) => row(index + 1));
        const seven = box(markOf(many(7)));
        expect(rowsOf(seven)).toHaveLength(5);
        expect(seven.querySelector('[data-operation-more]')?.textContent).toBe(t('dashboard.operations.more', {values: {count: 2}}));
        expect(seven.firstElementChild?.textContent).toBe(t('dashboard.operations.many.BUY', {values: {count: 7}}));
        expect(box(markOf(many(5))).querySelector('[data-operation-more]')).toBeNull();
    });

    it('keeps each amount in its currency, and adds none up', () => {
        const element = box(markOf([row(1), row(2, {cash: {code: 'USD', amount: '-12.50'}}), row(3, {cash: null})]));
        const amounts = rowsOf(element).map((found) => found.querySelector('b')?.textContent ?? '');
        expect(amounts[0]).toContain('EUR');
        expect(amounts[1]).toContain('USD');
        expect(amounts[2]).toBe('');
        expect(element.textContent).not.toContain('392');
    });

    it('several days: the day of each, and no value of the line, which has one per day', () => {
        const element = box(markOf([row(1), row(2, {date: '2026-01-09'})], {to: '2026-01-09', slots: 2}));
        expect(rowsOf(element)[0].textContent).toContain('Jan 6');
        expect(element.children[1].textContent).not.toContain('€');
        expect(operationLineValue(markOf([row(1)], {slots: 2}), chartView())).toBeNull();
    });

    it('hides the amounts and the line’s value under privacy, not the quantity (D5′)', () => {
        setPrivacyEnabled(true);
        const text = box(markOf([row(1)])).textContent ?? '';
        expect(text).toContain('•');
        expect(text).not.toMatch(/380|442/);
        expect(text).toContain('0.0055');
    });

    it('writes a name as text, and an operation without an asset by its type', () => {
        const hostile = '<img src=x onerror="1">';
        const element = box(markOf([row(1)]), chartView(), {asset: hostile, broker: hostile});
        expect(element.querySelectorAll('img')).toHaveLength(1);
        expect(element.textContent).toContain(hostile);
        const deposit = box(markOf([row(1, {type: 'DEPOSIT', asset_id: null, quantity: undefined})], {type: 'DEPOSIT'}));
        expect(rowsOf(deposit)[0].textContent).toContain(t('transactions.types.DEPOSIT'));
        expect(box(markOf([row(1)]), chartView(), {asset: null, broker: null}).textContent).toContain('#3');
    });
});

describe('the line’s value is the one the chart’s own tooltip writes', () => {
    const own = (chart: ReturnType<typeof chartView>, index: number) => {
        const html = buildGrowthTooltip([{dataIndex: index}], {...chart, isDark: false, theme, pointedDay: chart.entry?.ladder ? null : '2026-01-06'});
        const host = document.createElement('template');
        host.innerHTML = html;
        return host.content.textContent ?? '';
    };
    const figure = (chart: ReturnType<typeof chartView>) => {
        const said = operationLineValue(markOf([row(1)]), chart);
        expect(said).not.toBeNull();
        return said!.replace(/ \(.*/, '').split(' ').pop()!;
    };

    it.each<[string, Partial<GrowthTooltipView>]>([
        ['P&L line', {}],
        ['Abs', {viewMode: 'eur'}],
        ['%: the MWRR of its own date', {viewMode: 'pct', mwrrAt: () => ({date: '2026-01-05', value: 2.75})}],
        ['%: the TWRR without an MWRR', {viewMode: 'pct'}],
    ])('%s', (_name, extra) => {
        const chart = chartView(extra);
        // The step that holds the 6th starts on the 5th, between two points of the line: no value in between is written.
        expect(own(chart, 1)).toContain(figure(chart));
    });

    it('a candle’s is its close', () => {
        const chart = chartView({pnlSubmode: 'candles', ladderActive: true, entry: entryOf({ladder: true})});
        expect(figure(chart)).toBe('+6.00');
        expect(own(chart, 1)).toContain('6.00');
    });
});
