/**
 * The comparison chart's series: which lines there are in each mode, which points each one holds, where the income
 * markers and the hover dots sit, and when the hidden line that keeps the box of the pointed day alive is added.
 *
 * The points come from the chart's own groupings (`groupValuePoints`, `groupReturnPoints`, `aggregateValuePoints`), on
 * invented lots; the translator echoes its key, so a line is named by the key it asked for. Colours, widths and dashes
 * are the look and are not read.
 *
 * @vitest-environment node
 */
import {describe, expect, it} from 'vitest';
import type {ChartResolution} from '$lib/components/charts/timeSeriesAggregation';
import {aggregateNetPoints, aggregateValuePoints} from './lotComparisonChartHelpers';
import {groupReturnPoints, groupValuePoints, type ChartMode, type LotComparisonView, type LotModel, type LotReturnHistoryPoint, type LotValueHistoryPoint, type ReturnUnit} from './lotComparisonData';
import {buildLotComparisonLabels} from './lotComparisonLabels';
import {
    AGGREGATE_NET_RETURN_SERIES_ID,
    AGGREGATE_NET_VALUE_SERIES_ID,
    AGGREGATE_RETURN_SERIES_ID,
    AXIS_TRIGGER_ANCHOR_ID,
    buildPerLotHoverDotData,
    buildReturnSeries,
    buildValueSeries,
    ensureAxisTriggerAnchor,
    lineDataPoint,
    PER_LOT_LINE_TOOLTIP_OVERRIDE,
    seriesDataDateRange,
} from './lotComparisonSeries';
import {LOT_INCOME_MARKER_SERIES_ID, type LotIncomeEvent} from './lotIncomeMarkers';

const LABELS = buildLotComparisonLabels((key) => `«${key}»`, 'FIFO');

const lot = (lotId: number, label: string): LotModel => ({lotId, label, costBasis: 'KNOWN', valueSource: 'MARKET_PRICE'});
const ALPHA = lot(1, 'Alpha');
const BRAVO = lot(2, 'Bravo');

const text = (value: number | null) => (value == null ? null : String(value));
const value = (lot_id: number, date: string, open: number, proceeds: number, cost: number | null, pnl: number | null, income: number | null) =>
    ({lot_id, date, open_value: String(open), proceeds: String(proceeds), original_cost: text(cost), pnl: text(pnl), income: text(income)}) as unknown as LotValueHistoryPoint;
const ret = (lot_id: number, date: string, total: number | null) => ({lot_id, date, total_return: text(total), relative_return: null}) as unknown as LotReturnHistoryPoint;

/** Alpha is there from the 5th, Bravo from the 7th. */
const VALUES = [value(1, '2026-01-05', 100, 0, 90, 10, 0), value(1, '2026-01-07', 110, 5, 90, 25, 2), value(1, '2026-01-12', 120, 5, 90, 35, 3), value(2, '2026-01-07', 40, 0, 50, -10, 1), value(2, '2026-01-12', 45, 0, 50, -5, 1)];
const RETURNS = [ret(1, '2026-01-05', 0.1), ret(1, '2026-01-12', 0.4), ret(2, '2026-01-07', -0.2)];

interface Scenario {
    lots?: LotModel[];
    values?: LotValueHistoryPoint[];
    mode?: ChartMode;
    unit?: ReturnUnit;
    resolution?: ChartResolution;
    events?: LotIncomeEvent[];
    aggregate?: Array<{date: string; value: number}>;
    estimated?: boolean;
}

function viewOf({lots = [ALPHA, BRAVO], values = VALUES, mode = 'value', unit = 'pct', resolution = 'daily', events = [], aggregate = [], estimated = false}: Scenario = {}): LotComparisonView {
    const ids = lots.map((model) => model.lotId);
    const valuePointsByLotId = groupValuePoints(values.filter((point) => ids.includes(point.lot_id)));
    return {
        labels: LABELS,
        isDark: false,
        mode,
        returnUnit: unit,
        resolution,
        hasEstimatedAtCostLots: estimated,
        incomeMarkerEvents: events,
        incomeTooltip: () => '',
        valuePointsByLotId,
        returnPointsByLotId: groupReturnPoints(RETURNS.filter((point) => ids.includes(point.lot_id))),
        activeReturnLotsWithData: lots,
        aggregatedValuePoints: aggregateValuePoints(ids, valuePointsByLotId),
        aggregateNetPoints: aggregateNetPoints(ids, new Map(), valuePointsByLotId),
        aggregateReturnSeriesPoints: aggregate,
        showAggregateReturn: aggregate.length > 0,
    } as unknown as LotComparisonView;
}

type Series = ReturnType<typeof buildValueSeries>;
const read = (series: Series, id: string) => series.find((item) => item.id === id) as {name?: string; data?: any[]; tooltip?: unknown} | undefined;
const points = (series: Series, id: string) => read(series, id)?.data?.map((point) => point.value);
const ids = (series: Series) => series.map((item) => item.id);

const income = (date: string, lot_ids: number[] = [1]): LotIncomeEvent => ({type: 'DIVIDEND', date, broker_id: 61, amount: '2', lot_ids});
const VALUE_IDS = ['value-residual', 'value-proceeds', 'value-income', 'value-comprehensive', 'value-opening'];

describe('lineDataPoint', () => {
    it.each([null, undefined, Number.NaN, Number.POSITIVE_INFINITY])('makes no point of %s', (missing) => {
        expect(lineDataPoint('2026-01-05', missing)).toBeNull();
    });

    it('keeps zero and a negative figure', () => {
        expect([lineDataPoint('2026-01-05', 0), lineDataPoint('2026-01-05', -3)]).toEqual([
            {date: '2026-01-05', value: 0},
            {date: '2026-01-05', value: -3},
        ]);
    });
});

describe('buildValueSeries — the value of the lots together', () => {
    it('holds, day by day, what is left, what was sold, the income, their sum and the opening value', () => {
        const series = buildValueSeries(viewOf());

        expect(ids(series)).toEqual(VALUE_IDS);
        expect(points(series, 'value-residual')).toEqual([
            ['2026-01-05', 100],
            ['2026-01-07', 150],
            ['2026-01-12', 165],
        ]);
        expect(points(series, 'value-proceeds')?.map((point) => point[1])).toEqual([0, 5, 5]);
        expect(points(series, 'value-income')?.map((point) => point[1])).toEqual([0, 3, 4]);
        expect(points(series, 'value-comprehensive')?.map((point) => point[1])).toEqual([100, 158, 174]);
        expect(points(series, 'value-opening')?.map((point) => point[1])).toEqual([90, 140, 140]);
    });

    it('has no income, total or opening value on a day a lot’s own is unknown', () => {
        const values = [value(1, '2026-01-05', 100, 0, 90, 10, 0), value(1, '2026-01-07', 110, 0, null, null, null)];
        const series = buildValueSeries(viewOf({lots: [ALPHA], values}));

        expect(points(series, 'value-residual')).toHaveLength(2);
        for (const id of ['value-income', 'value-comprehensive', 'value-opening']) expect(points(series, id)?.map((point) => point[0])).toEqual(['2026-01-05']);
    });

    it('says in the name that the value left is estimated at cost when a lot’s is', () => {
        expect(read(buildValueSeries(viewOf()), 'value-residual')?.name).toBe(LABELS.residualValue);
        expect(read(buildValueSeries(viewOf({estimated: true})), 'value-residual')?.name).toBe(LABELS.residualValueEstimatedAtCost);
    });

    it('keeps one point a week when the chart reads by week, the last of the week, with its bounds', () => {
        const data = read(buildValueSeries(viewOf({resolution: 'weekly'})), 'value-residual')?.data ?? [];

        expect(data.map((point) => point.value[1])).toEqual([150, 165]);
        expect(data[0].resolution).toBe('weekly');
        expect(data[0].bucketStart <= '2026-01-05' && data[0].bucketEnd >= '2026-01-07').toBe(true);
    });

    it('a daily point is its own day', () => {
        const [first] = read(buildValueSeries(viewOf()), 'value-residual')?.data ?? [];

        expect([first.bucketStart, first.bucketEnd, first.resolution]).toEqual(['2026-01-05', '2026-01-05', 'daily']);
    });

    it('puts an income marker on the total of its day, or of the last day before it', () => {
        const series = buildValueSeries(viewOf({events: [income('2026-01-07'), income('2026-01-09')]}));

        expect(ids(series)).toEqual([...VALUE_IDS, LOT_INCOME_MARKER_SERIES_ID]);
        expect(points(series, LOT_INCOME_MARKER_SERIES_ID)).toEqual([
            ['2026-01-07', 158],
            ['2026-01-09', 158],
        ]);
    });

    it.each([
        ['before the first value', income('2026-01-01')],
        ['with no readable date', income('soon')],
    ])('adds no marker line for an income %s', (_case, event) => {
        expect(ids(buildValueSeries(viewOf({events: [event]})))).toEqual(VALUE_IDS);
    });
});

describe('buildReturnSeries — the returns', () => {
    const aggregate = [{date: '2026-01-05', value: 10}];

    it('draws the lots together, then each lot with a line of its own, which keeps its own box', () => {
        const series = buildReturnSeries(viewOf({mode: 'return', aggregate}));

        expect(ids(series)).toEqual([AGGREGATE_RETURN_SERIES_ID, 'return-1', 'return-2']);
        expect(read(series, AGGREGATE_RETURN_SERIES_ID)?.name).toBe(`${LABELS.aggregateReturn} (${LABELS.returnUnitPercent})`);
        expect(read(series, 'return-1')?.name).toBe(`Alpha (${LABELS.returnUnitPercent})`);
        expect(read(series, 'return-1')?.tooltip).toEqual(PER_LOT_LINE_TOOLTIP_OVERRIDE);
        expect(read(series, AGGREGATE_RETURN_SERIES_ID)?.tooltip).toBeUndefined();
    });

    it('with one lot draws the lots together alone', () => {
        expect(ids(buildReturnSeries(viewOf({lots: [ALPHA], mode: 'return', aggregate})))).toEqual([AGGREGATE_RETURN_SERIES_ID]);
    });

    it('draws no line for the lots together when there is nothing to add up', () => {
        expect(ids(buildReturnSeries(viewOf({mode: 'return'})))).toEqual(['return-1', 'return-2']);
    });

    it('a lot’s line reads its percentages, or its gain with income in money', () => {
        const percent = buildReturnSeries(viewOf({mode: 'return'}));
        const money = buildReturnSeries(viewOf({mode: 'return', unit: 'abs'}));

        expect(points(percent, 'return-1')?.map((point) => [point[0], Math.round(point[1])])).toEqual([
            ['2026-01-05', 10],
            ['2026-01-12', 40],
        ]);
        expect(points(money, 'return-1')?.map((point) => point[1])).toEqual([10, 27, 38]);
        expect(read(money, 'return-1')?.name).toBe(`Alpha (${LABELS.returnUnitAbs})`);
    });

    it('marks an income on the line of each lot it belongs to, at that lot’s height that day', () => {
        const series = buildReturnSeries(viewOf({mode: 'return', unit: 'abs', events: [income('2026-01-07', [1, 2, 99])]}));

        expect(points(series, LOT_INCOME_MARKER_SERIES_ID)).toEqual([
            ['2026-01-07', 27],
            ['2026-01-07', -9],
        ]);
    });

    it('marks nothing for a lot the chart does not plot, though its history is at hand', () => {
        const view = {...viewOf({mode: 'return', unit: 'abs', events: [income('2026-01-07', [1, 2])]}), activeReturnLotsWithData: [ALPHA]};

        expect(points(buildReturnSeries(view), LOT_INCOME_MARKER_SERIES_ID)).toEqual([['2026-01-07', 27]]);
    });

    it('skips a lot that has no point yet on the day of the income', () => {
        const series = buildReturnSeries(viewOf({mode: 'return', unit: 'abs', events: [income('2026-01-06', [1, 2])]}));

        expect(points(series, LOT_INCOME_MARKER_SERIES_ID)).toEqual([['2026-01-06', 10]]);
    });
});

describe('the line after fees and taxes', () => {
    const withCosts = (point: LotValueHistoryPoint, fees: number | null, taxes: number | null = 0) => ({...point, allocated_fees: text(fees), allocated_taxes: text(taxes)}) as LotValueHistoryPoint;
    /** Alpha alone: a fee known, then one that cannot be valued, then known again with a tax. */
    const COSTS = [withCosts(VALUES[0], 9), withCosts(VALUES[1], null), withCosts(VALUES[2], 9, 2)];
    const aggregate = [{date: '2026-01-05', value: 10}];
    const alone = (scenario: Scenario = {}) => viewOf({lots: [ALPHA], values: COSTS, aggregate, ...scenario});
    const net = (series: Series, id: string) => points(series, id)?.map((point) => [point[0], point[1] == null ? null : Math.round(point[1] * 100) / 100]);

    it('on values, follows the comprehensive value less the costs, and is interrupted on the day they are unknown', () => {
        const series = buildValueSeries(alone());

        expect(ids(series)).toEqual(['value-residual', 'value-proceeds', 'value-income', 'value-comprehensive', AGGREGATE_NET_VALUE_SERIES_ID, 'value-opening']);
        expect(net(series, AGGREGATE_NET_VALUE_SERIES_ID)).toEqual([
            ['2026-01-05', 91],
            ['2026-01-07', null],
            ['2026-01-12', 117],
        ]);
        expect(read(series, AGGREGATE_NET_VALUE_SERIES_ID)?.name).toBe(LABELS.netLine);
    });

    it('on returns, comes right after the lots together, in money or in percent of the opening value', () => {
        const money = buildReturnSeries(alone({mode: 'return', unit: 'abs'}));
        const percent = buildReturnSeries(alone({mode: 'return'}));

        expect(ids(money)).toEqual([AGGREGATE_RETURN_SERIES_ID, AGGREGATE_NET_RETURN_SERIES_ID]);
        expect(net(money, AGGREGATE_NET_RETURN_SERIES_ID)).toEqual([
            ['2026-01-05', 1],
            ['2026-01-07', null],
            ['2026-01-12', 27],
        ]);
        expect(net(percent, AGGREGATE_NET_RETURN_SERIES_ID)?.map((point) => point[1])).toEqual([1.11, null, 30]);
        expect(read(percent, AGGREGATE_NET_RETURN_SERIES_ID)?.name).toBe(`${LABELS.netLine} (${LABELS.returnUnitPercent})`);
        expect(read(percent, AGGREGATE_NET_RETURN_SERIES_ID)?.tooltip).toBeUndefined();
    });

    it('is one line for the lots together: a lot has none of its own', () => {
        const values = [...COSTS, withCosts(VALUES[3], 1), withCosts(VALUES[4], 1)];
        expect(ids(buildReturnSeries(alone({lots: [ALPHA, BRAVO], values, mode: 'return'})))).toEqual([AGGREGATE_RETURN_SERIES_ID, AGGREGATE_NET_RETURN_SERIES_ID, 'return-1', 'return-2']);
    });

    it('by week, reads the last day of each week: unknown there, the week is a gap', () => {
        expect(net(buildValueSeries(alone({resolution: 'weekly'})), AGGREGATE_NET_VALUE_SERIES_ID)?.map((point) => point[1])).toEqual([null, 117]);
    });

    it.each([
        ['with no fee and no tax', VALUES.slice(0, 3).map((point) => withCosts(point, 0))],
        ['when what is left is never known', VALUES.slice(0, 3).map((point) => withCosts(point, null))],
    ])('is not drawn %s', (_case, values) => {
        expect(ids(buildValueSeries(alone({values})))).toEqual(VALUE_IDS);
        expect(ids(buildReturnSeries(alone({values, mode: 'return'})))).toEqual([AGGREGATE_RETURN_SERIES_ID]);
    });

    it('is not drawn without the line of the lots together', () => {
        expect(ids(buildReturnSeries(alone({mode: 'return', aggregate: []})))).toEqual([]);
    });
});

describe('buildPerLotHoverDotData — the dots on the pointed day', () => {
    const at = (day: string) => Date.parse(day);
    const dots = (view: LotComparisonView, day: string) => buildPerLotHoverDotData(at(day), view).map((dot) => dot.value);

    it('puts one on each lot’s line, at its height that day', () => {
        expect(dots(viewOf({mode: 'return', unit: 'abs'}), '2026-01-09')).toEqual([
            [at('2026-01-09'), 27],
            [at('2026-01-09'), -9],
        ]);
    });

    it('puts none for a lot that has not started yet', () => {
        expect(dots(viewOf({mode: 'return', unit: 'abs'}), '2026-01-06')).toEqual([[at('2026-01-06'), 10]]);
    });

    it('puts none in value mode, nor when a single lot has no line of its own', () => {
        expect(dots(viewOf(), '2026-01-09')).toEqual([]);
        expect(dots(viewOf({lots: [ALPHA], mode: 'return'}), '2026-01-09')).toEqual([]);
    });
});

describe('the dates the series cover, and the line that keeps the box of the pointed day', () => {
    const line = (data: unknown[], extra: Record<string, unknown> = {}) => ({id: 'line', type: 'line' as const, data, ...extra});
    const own = (data: unknown[]) => line(data, {tooltip: PER_LOT_LINE_TOOLTIP_OVERRIDE});
    const anchorDates = (series: Series) => points(series, AXIS_TRIGGER_ANCHOR_ID)?.map((point) => point[0]);

    it('reads the first and last day of pairs and of named points, skipping what is no day', () => {
        const series = [line([['2026-03-05', 1], {value: ['2026-02-01', 2]}]), line([{value: ['2026-02-10', 3]}, ['', 4], [7, 5], 9]), {id: 'no-data', type: 'line' as const}];

        expect(seriesDataDateRange(series as Series)).toEqual(['2026-02-01', '2026-03-05']);
        expect(seriesDataDateRange([line([])] as Series)).toBeNull();
    });

    it('adds nothing while a line with points answers the pointer', () => {
        const series = [own([['2026-02-01', 1]]), line([['2026-02-02', 2]])] as Series;

        expect(ensureAxisTriggerAnchor(series, null)).toBe(series);
    });

    it('when every line keeps its own box, or the shared one is empty, puts one under all of their days, in order', () => {
        const series = [
            own([['2026-02-03', 1], {value: ['2026-02-01', 1]}]),
            own([
                ['2026-02-02', 1],
                ['2026-02-03', 1],
                ['', 1],
            ]),
            line([]),
        ] as Series;

        const anchored = ensureAxisTriggerAnchor(series, null);

        expect(ids(anchored)[0]).toBe(AXIS_TRIGGER_ANCHOR_ID);
        expect(anchored.slice(1)).toEqual(series);
        expect(anchorDates(anchored)).toEqual(['2026-02-01', '2026-02-02', '2026-02-03']);
    });

    it('with no day on any line spans the chart’s range, and adds nothing without one', () => {
        const series = [own([])] as Series;

        expect(anchorDates(ensureAxisTriggerAnchor(series, {min: '2026-01-01', max: '2026-01-31'}))).toEqual(['2026-01-01', '2026-01-31']);
        expect(ensureAxisTriggerAnchor(series, null)).toBe(series);
    });
});
