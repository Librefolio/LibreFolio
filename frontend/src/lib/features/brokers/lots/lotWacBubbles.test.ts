/**
 * The per-lot bubbles of the WAC chart: which lots get one, where it sits and how large it is in each unit, how the lots
 * opened on one day stand apart, and what a bubble's tooltip says. No colour or size in pixels is asserted as such:
 * only which lot is larger, on which side a lot moves and which lots are dimmed.
 *
 * Invented lots; the translator echoes its key, and figures are compared with the app's own formatters.
 *
 * @vitest-environment node
 */

import {afterEach, beforeEach, describe, expect, it} from 'vitest';
import {setPrivacyEnabled} from '$lib/stores/app/privacyStore.svelte';
import {chartNeutrals, LOT_WAC_COLORS} from '$lib/theme/chartTheme';
import {mixOklab} from '$lib/theme/chartShades';
import {contrastRatio} from '$lib/theme/contrast';
import {chartRoles} from '$lib/theme/roleColors';
import {themed} from '$lib/theme/themePair';
import {deltaE00} from '$test/colorDistance';
import {escapeHtml} from '$lib/utils/core/escapeHtml';
import {formatPercent} from '$lib/utils/core/formatPercent';
import {formatCurrencyAmountPlain} from '$lib/utils/currency/currencyFormat';
import {buildLotBubblePoints, buildLotBubbleSeries, buildLotBubbleTooltip, buildRenderableLotBubbles, type LotBubblePoint, type LotBubbleView, type RenderableLotBubble} from './lotWacBubbles';
import type {LotSummarySchema, MarketPriceLookupPoint} from './lotWacChartData';
import {buildLotWacSeries, type LotWacSeriesView} from './lotWacSeries';
import {buildLotWacLabels} from './lotWacLabels';
import {LOT_BUBBLE_MAX_RADIUS, LOT_BUBBLE_MIN_RADIUS} from './lotWacPriceChartHelpers';
import {formatLotDate} from './lotWacTooltips';

const LABELS = buildLotWacLabels((key: string) => `«${key}»`);

const PRICES: MarketPriceLookupPoint[] = [
    {date: '2026-01-02', absolute: 90, percent: null},
    {date: '2026-01-05', absolute: 95, percent: null},
    {date: '2026-01-20', absolute: 99, percent: null},
];

interface LotSpec {
    id: number;
    date?: string;
    direction?: 'LONG' | 'SHORT';
    broker?: number | null;
    open?: string | null;
    original?: string;
    unitPrice?: string | null;
    totalReturn?: string | null;
    totalUnitValue?: string | null;
    totalPnl?: string | null;
    cost?: string | null;
    income?: string | null;
    source?: 'MARKET_PRICE' | 'ESTIMATED_AT_COST';
}

const lot = ({id, date = '2026-01-05', direction = 'LONG', broker = 7, open = '10', original = '10', unitPrice = '100', totalReturn = '0.2', totalUnitValue = '120', totalPnl = '200', cost = '1000', income = '0', source = 'MARKET_PRICE'}: LotSpec) =>
    ({
        lot_id: id,
        opening_date: date,
        direction,
        opening_broker_id: broker,
        open_quantity: open,
        original_quantity: original,
        opening_unit_price: unitPrice,
        total_return: totalReturn,
        total_unit_value: totalUnitValue,
        total_pnl: totalPnl,
        original_cost: cost,
        asset_income: income,
        value_source: source,
    }) as unknown as LotSummarySchema;

const points = (lots: LotSummarySchema[], selected: number[] = []) =>
    buildLotBubblePoints({
        lots,
        priceLookupPoints: PRICES,
        selectedLotIds: new Set(selected),
        brokers: [{id: 7, name: 'Seven'}],
        brokerName: (brokerId) => (brokerId == null ? 'no broker' : `Broker ${brokerId}`),
        isDark: false,
        neutrals: chartNeutrals(false),
    });

/** The chart's scale of a unit price: recognisable, so a test sees where it was applied. */
const tenfold = (value: number | null) => (value == null ? null : value * 10);
const absolute = (lots: LotSummarySchema[], selected: number[] = []) => buildRenderableLotBubbles(points(lots, selected), 'absolute', tenfold);
const percentage = (lots: LotSummarySchema[]) => buildRenderableLotBubbles(points(lots), 'percentage', tenfold);
const byId = (bubbles: RenderableLotBubble[]) => new Map(bubbles.map((bubble) => [bubble.point.lotId, bubble]));
const idsOf = (bubbles: RenderableLotBubble[]) => bubbles.map((bubble) => bubble.point.lotId);

beforeEach(() => setPrivacyEnabled(false));
afterEach(() => setPrivacyEnabled(false));

describe('buildLotBubblePoints', () => {
    it('takes the long lots only, in their order', () => {
        expect(points([lot({id: 2}), lot({id: 3, direction: 'SHORT'}), lot({id: 1})]).map((point) => point.lotId)).toEqual([2, 1]);
    });

    it.each([
        ['open', '10', '10', 'OPEN', 10],
        ['partly closed', '4', '10', 'PARTIAL', 4],
        ['closed', '0', '10', 'CLOSED', 0],
        ['closed, for an open quantity below zero', '-1', '10', 'CLOSED', 0],
        ['closed, for no open quantity', null, '10', 'CLOSED', 0],
    ])('reads a lot as %s', (_case, open, original, state, quantity) => {
        const [point] = points([lot({id: 1, open, original})]);

        expect(point).toMatchObject({state, openQuantity: quantity, originalQuantity: 10});
    });

    it('reads the market price of the opening day, or the last one before it, and none before the first', () => {
        const [onDay, between, early] = points([lot({id: 1, date: '2026-01-05'}), lot({id: 2, date: '2026-01-12'}), lot({id: 3, date: '2025-12-31'})]);

        expect([onDay.priceAtOpening, between.priceAtOpening, early.priceAtOpening]).toEqual([95, 95, null]);
    });

    it('keeps an unknown figure unknown, and never an opening value below zero', () => {
        const [unknown, negative] = points([lot({id: 1, totalReturn: null, totalUnitValue: null, totalPnl: null, cost: null, unitPrice: null, income: null}), lot({id: 2, cost: '-5'})]);

        expect(unknown).toMatchObject({totalReturn: null, totalReturnPct: null, totalUnitValue: null, totalPnl: null, openingValue: null, openingUnitPrice: null, assetIncome: null});
        expect(negative.openingValue).toBe(0);
    });

    it('writes the return in percent, keeps the broker’s name and says when the value is estimated at cost', () => {
        const [estimated, priced] = points([lot({id: 1, totalReturn: '-0.125', source: 'ESTIMATED_AT_COST', broker: null}), lot({id: 2})]);

        expect(estimated).toMatchObject({totalReturnPct: -12.5, estimatedAtCost: true, brokerId: null, brokerName: 'no broker', label: formatLotDate('2026-01-05')});
        expect(priced).toMatchObject({totalReturnPct: 20, estimatedAtCost: false, brokerName: 'Broker 7'});
    });

    it('lights every lot with no selection, and only the selected ones with one', () => {
        const lots = [lot({id: 1}), lot({id: 2})];

        expect(points(lots).map((point) => point.active)).toEqual([true, true]);
        expect(points(lots, [2]).map((point) => point.active)).toEqual([false, true]);
    });
});

describe('buildRenderableLotBubbles — absolute', () => {
    it('puts a lot at its value per unit, on the price’s scale, from the market price of its opening day', () => {
        const [bubble] = absolute([lot({id: 1})]);

        expect(bubble).toMatchObject({yValue: 1200, baseY: 1000, connectorBaseY: 95});
    });

    it('starts the connector on the cost when that day has no market price', () => {
        const [bubble] = absolute([lot({id: 1, date: '2025-12-31'})]);

        expect(bubble).toMatchObject({baseY: 1000, connectorBaseY: 1000});
    });

    it('draws no bubble for a lot with no return, no opening price or no value per unit', () => {
        const drawn = absolute([lot({id: 1, totalReturn: null}), lot({id: 2, unitPrice: null}), lot({id: 3, totalUnitValue: null}), lot({id: 4})]);

        expect(idsOf(drawn)).toEqual([4]);
    });

    it('sizes a lot by its open quantity, and a closed one by the quantity it had', () => {
        const bubbles = byId(absolute([lot({id: 1, open: '10', original: '10'}), lot({id: 2, open: '4', original: '40'}), lot({id: 3, open: '0', original: '20'})]));

        expect([bubbles.get(1)!.metric, bubbles.get(2)!.metric, bubbles.get(3)!.metric]).toEqual([10, 4, 20]);
        expect(bubbles.get(3)!.radius).toBe(LOT_BUBBLE_MAX_RADIUS);
        expect(bubbles.get(2)!.radius).toBe(LOT_BUBBLE_MIN_RADIUS);
        expect(bubbles.get(1)!.radius).toBeGreaterThan(bubbles.get(2)!.radius);
        expect(bubbles.get(1)!.radius).toBeLessThan(bubbles.get(3)!.radius);
    });

    it('draws nothing when no lot can be placed', () => {
        expect(absolute([lot({id: 1, totalReturn: null})])).toEqual([]);
        expect(absolute([])).toEqual([]);
    });
});

describe('buildRenderableLotBubbles — percentage', () => {
    it('puts a lot at its return from the zero line, needing no price', () => {
        const [bubble] = percentage([lot({id: 1, date: '2025-12-31', unitPrice: null, totalUnitValue: null, totalReturn: '-0.05'})]);

        expect(bubble).toMatchObject({yValue: -5, baseY: 0, connectorBaseY: 0});
    });

    it('sizes a lot by its opening value, an unknown one as the smallest', () => {
        const bubbles = byId(percentage([lot({id: 1, cost: '900'}), lot({id: 2, cost: null}), lot({id: 3, cost: '100'})]));

        expect([bubbles.get(1)!.metric, bubbles.get(2)!.metric, bubbles.get(3)!.metric]).toEqual([900, 0, 100]);
        expect(bubbles.get(2)!.radius).toBe(LOT_BUBBLE_MIN_RADIUS);
        expect(bubbles.get(1)!.radius).toBe(LOT_BUBBLE_MAX_RADIUS);
    });

    it('draws no bubble for a lot with no return', () => {
        expect(idsOf(percentage([lot({id: 1, totalReturn: null}), lot({id: 2})]))).toEqual([2]);
    });
});

describe('buildRenderableLotBubbles — lots opened on the same day', () => {
    /** The offsets of the lots of `date`, in the order of the lots. */
    const offsetsOn = (bubbles: RenderableLotBubble[], date: string) => bubbles.filter((bubble) => bubble.point.openingDate === date).map((bubble) => bubble.offsetX);
    const apart = (bubbles: RenderableLotBubble[], date: string) => {
        const group = bubbles.filter((bubble) => bubble.point.openingDate === date);
        const widest = Math.max(...group.map((bubble) => bubble.radius));
        for (let index = 1; index < group.length; index++) expect(group[index].offsetX - group[index - 1].offsetX).toBeGreaterThanOrEqual(2 * widest);
    };
    const EARLY = '2026-01-02';
    const MIDDLE = '2026-01-05';
    const LATE = '2026-01-20';
    const lots = [lot({id: 1, date: EARLY}), lot({id: 2, date: EARLY, open: '4'}), lot({id: 3, date: MIDDLE}), lot({id: 4, date: MIDDLE, open: '4'}), lot({id: 5, date: MIDDLE}), lot({id: 6, date: LATE}), lot({id: 7, date: LATE, open: '4'})];

    it('fans them apart: inward on the first and last day, around the day between', () => {
        const bubbles = absolute(lots);

        const [first, second] = offsetsOn(bubbles, EARLY);
        expect(first).toBe(0);
        expect(second).toBeGreaterThan(0);

        const [left, middle, right] = offsetsOn(bubbles, MIDDLE);
        expect(middle).toBe(0);
        expect(left).toBeLessThan(0);
        expect(right).toBe(-left);

        const [before, last] = offsetsOn(bubbles, LATE);
        expect(last).toBe(0);
        expect(before).toBeLessThan(0);

        for (const date of [EARLY, MIDDLE, LATE]) apart(bubbles, date);
    });

    it('grows rightwards when every lot shares one day', () => {
        const [first, second] = offsetsOn(absolute([lot({id: 1}), lot({id: 2})]), '2026-01-05');

        expect(first).toBe(0);
        expect(second).toBeGreaterThan(0);
    });

    it('leaves a lot alone on its day where it is', () => {
        expect(absolute([lot({id: 1, date: EARLY}), lot({id: 2, date: LATE})]).map((bubble) => bubble.offsetX)).toEqual([0, 0]);
    });
});

describe('buildLotBubbleSeries', () => {
    const view = (overrides: Partial<LotBubbleView> = {}): LotBubbleView => ({
        labels: LABELS,
        currency: 'EUR',
        isDark: false,
        neutrals: chartNeutrals(false),
        selectable: true,
        bubbleTooltip: (point) => (point ? `tooltip of ${point.lotId}` : 'no point'),
        ...overrides,
    });
    interface Drawn {
        id?: string;
        name?: string;
        cursor?: string;
        data: Array<{name?: string; value: [string, number]; symbolSize?: number; symbolOffset?: [number, number]; itemStyle: {opacity: number}}>;
        symbolSize?: (value: unknown, params: unknown) => number;
        tooltip?: {formatter?: (param: unknown) => string};
        renderItem?: (params: {dataIndex: number}, api: {coord: (point: [string, number]) => [number, number] | null}) => {shape: {x1: number; y1: number; x2: number; y2: number}; style: {opacity: number}} | null;
    }
    const seriesOf = (bubbles: RenderableLotBubble[], overrides: Partial<LotBubbleView> = {}) => buildLotBubbleSeries(bubbles, view(overrides)) as unknown as Drawn[];
    const named = (series: Drawn[], id: string) => series.find((item) => item.id === id)!;
    /** The names of the empty series that only explain a state in the legend. */
    const legend = (series: Drawn[]) => series.filter((item) => item.id === undefined).map((item) => item.name);

    it('is nothing with no bubble', () => {
        expect(buildLotBubbleSeries([], view())).toEqual([]);
    });

    it('draws each lot once, at its day, with its place beside it', () => {
        const bubbles = absolute([lot({id: 1}), lot({id: 2, totalUnitValue: '150'})]);
        const series = seriesOf(bubbles);
        const drawn = named(series, 'lot-performance-bubbles');

        expect(drawn.data.map((datum) => [datum.name, datum.value])).toEqual([
            ['lot-bubble-1', ['2026-01-05', 1200]],
            ['lot-bubble-2', ['2026-01-05', 1500]],
        ]);
        expect(drawn.data.map((datum) => datum.symbolOffset?.[0])).toEqual(bubbles.map((bubble) => bubble.offsetX));
        expect(named(series, 'lot-performance-bubble-centers').data.map((datum) => datum.value)).toEqual(drawn.data.map((datum) => datum.value));
        expect(drawn.symbolSize!(null, {data: drawn.data[0]})).toBe(drawn.data[0].symbolSize);
    });

    it('explains in the legend the states on screen only, open before partly closed before closed', () => {
        const closedAndOpen = seriesOf(absolute([lot({id: 1, open: '0'}), lot({id: 2})]));
        const all = seriesOf(absolute([lot({id: 1, open: '0'}), lot({id: 2, open: '4'}), lot({id: 3})]));

        expect(legend(closedAndOpen)).toEqual([LABELS.bubbleStateOpen, LABELS.bubbleStateClosed]);
        expect(legend(all)).toEqual([LABELS.bubbleStateOpen, LABELS.bubbleStatePartial, LABELS.bubbleStateClosed]);
    });

    it('dims the lots that are not selected', () => {
        const series = seriesOf(absolute([lot({id: 1}), lot({id: 2})], [2]));

        for (const id of ['lot-performance-bubbles', 'lot-performance-bubble-centers']) {
            const [other, selected] = named(series, id).data.map((datum) => datum.itemStyle.opacity);
            expect(other, id).toBeLessThan(selected);
        }
    });

    it('offers the pointer only when a click selects the lot', () => {
        const bubbles = absolute([lot({id: 1})]);

        expect(named(seriesOf(bubbles), 'lot-performance-bubbles').cursor).toBe('pointer');
        expect(named(seriesOf(bubbles, {selectable: false}), 'lot-performance-bubbles').cursor).toBe('default');
    });

    it('asks for the tooltip of the hovered lot', () => {
        const drawn = named(seriesOf(absolute([lot({id: 4})])), 'lot-performance-bubbles');

        expect(drawn.tooltip!.formatter!({data: drawn.data[0]})).toBe('tooltip of 4');
        expect(drawn.tooltip!.formatter!({})).toBe('no point');
    });

    it('joins each bubble to the price of its opening day, following it where it was moved', () => {
        const bubbles = absolute([lot({id: 1}), lot({id: 2})], [2]);
        const connectors = named(seriesOf(bubbles), 'lot-bubble-connectors');
        const coord = ([, y]: [string, number]): [number, number] => [300, y];

        const moved = connectors.renderItem!({dataIndex: 1}, {coord})!;
        expect(bubbles[1].offsetX).toBeGreaterThan(0);
        expect(moved.shape).toEqual({x1: 300, y1: 95, x2: 300 + bubbles[1].offsetX, y2: 1200});
        expect(moved.style.opacity).toBeGreaterThan(connectors.renderItem!({dataIndex: 0}, {coord})!.style.opacity);

        expect(connectors.renderItem!({dataIndex: 9}, {coord})).toBeNull();
        expect(connectors.renderItem!({dataIndex: 0}, {coord: () => null})).toBeNull();
    });
});

describe('buildLotBubbleTooltip', () => {
    const view: LotBubbleView = {labels: LABELS, currency: 'CHF', isDark: false, neutrals: chartNeutrals(false), selectable: false, bubbleTooltip: () => ''};
    const tooltipOf = (spec: LotSpec) => buildLotBubbleTooltip(points([lot(spec)])[0], view);
    const row = (label: string, figure: string) => `${label}</span><b>${figure}</b>`;
    const money = (amount: number) => escapeHtml(formatCurrencyAmountPlain(amount, 'CHF'));
    /** A P&L or a return sits in its own coloured span. */
    const signed = (label: string, figure: string) => new RegExp(`${label}</span><b><span style="[^"]*">${figure.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}</span></b>`);

    it('writes the lot’s day, broker, state, opening value, P&L and return, in the chart currency', () => {
        const html = tooltipOf({id: 1, open: '4'});

        expect(html).toContain(row(LABELS.bubbleOpeningDate, escapeHtml(formatLotDate('2026-01-05'))));
        expect(html).toContain(row(LABELS.broker, 'Broker 7'));
        expect(html).toContain(row(LABELS.bubbleState, LABELS.bubbleStatePartial));
        expect(html).toContain(row(LABELS.bubbleOpeningValue, money(1000)));
        expect(html).toMatch(signed(LABELS.bubbleTotalPnl, money(200)));
        expect(html).toMatch(signed(LABELS.bubbleTotalReturn, escapeHtml(formatPercent(20))));
    });

    it.each([
        ['open', '10', () => LABELS.bubbleStateOpen],
        ['closed', '0', () => LABELS.bubbleStateClosed],
    ])('names a lot that is %s', (_case, open, label) => {
        expect(tooltipOf({id: 1, open})).toContain(row(LABELS.bubbleState, label()));
    });

    it('writes «—», never 0, for what is not known', () => {
        const html = tooltipOf({id: 1, cost: null, totalPnl: null, totalReturn: null, income: null});

        for (const label of [LABELS.bubbleOpeningValue, LABELS.bubbleTotalPnl, LABELS.bubbleTotalReturn, LABELS.bubbleAssetIncome]) expect(html).toContain(row(label, '—'));
    });

    it('names the asset’s income when the lot had some, and not when it had none', () => {
        expect(tooltipOf({id: 1, income: '12.5'})).toContain(row(LABELS.bubbleAssetIncome, money(12.5)));
        const none = tooltipOf({id: 1, income: '0'});
        expect(none).toContain(row(LABELS.bubbleOpeningValue, money(1000)));
        expect(none).not.toContain(LABELS.bubbleAssetIncome);
    });

    it('says when the value is estimated at cost, and only then', () => {
        expect(tooltipOf({id: 1, source: 'ESTIMATED_AT_COST'})).toContain(LABELS.bubbleEstimatedAtCost);
        const priced = tooltipOf({id: 1});
        expect(priced).toContain(LABELS.bubbleTotalReturn);
        expect(priced).not.toContain(LABELS.bubbleEstimatedAtCost);
    });

    it('writes a broker’s name as text', () => {
        const [point] = points([lot({id: 1})]);
        const html = buildLotBubbleTooltip({...point, brokerName: '<b>Seven</b> & co'}, view);

        expect(html).toContain(escapeHtml('<b>Seven</b> & co'));
        expect(html).not.toContain('<b>Seven</b>');
    });

    it('hides the amounts in privacy mode and keeps the currency and the return', () => {
        const clear = [money(1000), money(200)];
        setPrivacyEnabled(true);
        const html = tooltipOf({id: 1});

        for (const amount of clear) expect(html).not.toContain(amount);
        expect(html).toContain('•••');
        expect(html).toContain('CHF');
        expect(html).toContain(escapeHtml(formatPercent(20)));
    });

    it('is empty with no lot', () => {
        expect(buildLotBubbleTooltip(null as LotBubblePoint | null, view)).toBe('');
    });
});

describe('the colour of a broker on the price chart', () => {
    const brokers = Array.from({length: 12}, (_, index) => ({id: index + 1, name: `Broker ${index + 1}`}));

    it.each([
        ['light', false],
        ['dark', true],
    ])('is seen on the panel, apart from the price line, the same for its line and its bubbles, %s theme', (_name, dark) => {
        const neutrals = chartNeutrals(dark);
        const panel = chartRoles(dark, null).color('--lf-surface-panel');
        const lines = buildLotWacSeries({
            displayMode: 'absolute',
            data: {realSeries: brokers.map(({id, name}) => ({brokerId: id, name, isCombined: false, hasAbsoluteData: true, hasPercentData: false, points: []})), combinedSeries: null, marketPricePoints: [], markerSeries: [], estimatedByDate: new Map()},
            labels: LABELS,
            isDark: dark,
            neutrals,
            brokers,
            resolution: 'daily',
            markerTooltip: () => '',
            bubbleSeries: () => [],
        } as unknown as LotWacSeriesView).slice(0, brokers.length);
        const drawn = brokers.map(({id}, index) => ({id, line: (lines[index] as {itemStyle: {color: string}}).itemStyle.color}));
        const bubbles = buildLotBubblePoints({lots: brokers.map(({id}) => lot({id, broker: id})), priceLookupPoints: PRICES, selectedLotIds: new Set(), brokers, brokerName: String, isDark: dark, neutrals});
        expect(bubbles.map((bubble) => bubble.fillColor)).toEqual(drawn.map(({line}) => line));

        const price = themed(LOT_WAC_COLORS.marketLine, dark);
        expect(drawn.filter(({line}) => contrastRatio(line, panel, panel) < 3)).toEqual([]);
        const hex = (colour: string) => mixOklab(colour, colour, 0);
        expect(drawn.filter(({line}) => deltaE00(hex(line), hex(price)) < 12)).toEqual([]);
    });
});
