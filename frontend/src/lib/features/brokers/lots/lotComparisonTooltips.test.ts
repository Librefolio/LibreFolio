/**
 * The comparison chart's tooltips: which lots get a block or a row, in what order, with which figures.
 *
 * The view is built as `LotComparisonChart.svelte` builds it (the same functions, the same derivations of
 * `activeReturnLotsWithData`, `returnPctUndefinedLots` and `showAggregateReturn`), from invented lots:
 *
 * | lot | cost basis  | what it shows                                                       |
 * |-----|-------------|---------------------------------------------------------------------|
 * | 1   | KNOWN       | two points (5 and 20 January) with a return and a P&L               |
 * | 2   | FREE_REWARD | a value point, no percentage: «free reward» in %, its gain in money |
 * | 3   | UNKNOWN     | a value point, no cost, no P&L: «unknown cost» in both units         |
 * | 4   | KNOWN       | cost nothing: no percentage, «not definable»                         |
 * | 5   | KNOWN       | one point with a return                                             |
 *
 * The translator echoes its key (and the values it was given), so the cases read keys and figures, never a word of a
 * catalogue. Figures and dates are compared with the app's own formatters, never written out. The series of the chart's
 * own (axis anchor, hover dots, income markers) are pinned in `lotComparisonChartHelpers.test.ts`.
 *
 * @vitest-environment node
 */

import {afterEach, beforeEach, describe, expect, it} from 'vitest';
import {setPrivacyEnabled} from '$lib/stores/app/privacyStore.svelte';
import {escapeHtml} from '$lib/utils/core/escapeHtml';
import {formatAxisDate, formatDayWithWeekday} from '$lib/utils/core/formatAxisDate';
import {formatPercent} from '$lib/utils/core/formatPercent';
import {formatCurrencyAmountPlain} from '$lib/utils/currency/currencyFormat';
import {aggregateNetPoints, aggregateReturnPoints, aggregateValuePoints, pointKey, type LotValueSeriesPoint} from './lotComparisonChartHelpers';
import {groupReturnPoints, groupValuePoints, type LotComparisonView, type LotModel, type LotReturnHistoryPoint, type LotValueHistoryPoint, type ReturnUnit} from './lotComparisonData';
import {buildLotComparisonLabels} from './lotComparisonLabels';
import {AGGREGATE_NET_VALUE_SERIES_ID, AGGREGATE_RETURN_SERIES_ID, lineDataPoint, returnSeriesName} from './lotComparisonSeries';
import {buildIncomeEventTooltip, buildReturnTooltip, buildValueTooltip} from './lotComparisonTooltips';
import type {LotIncomeEvent} from './lotIncomeMarkers';
import type {LotCostBasisKind} from './unifiedLotsTableHelpers';

/** A translator that says which key it was asked for, and with which values. */
function t(key: string, options?: {values?: Record<string, string | number>}): string {
    if (!options?.values) return `«${key}»`;
    const values = Object.entries(options.values)
        .map(([name, value]) => `${name}=${value}`)
        .join(';');
    return `«${key}|${values}»`;
}

const LABELS = buildLotComparisonLabels(t, 'FIFO');

const lotModel = (lotId: number, label: string, costBasis: LotCostBasisKind = 'KNOWN'): LotModel => ({lotId, label, costBasis, valueSource: 'MARKET_PRICE'});

const ALPHA = lotModel(1, 'Alpha');
const BRAVO = lotModel(2, 'Bravo', 'FREE_REWARD');
const CHARLIE = lotModel(3, 'Charlie', 'UNKNOWN');
const DELTA = lotModel(4, 'Delta');
const ECHO = lotModel(5, 'Echo');

const value = (lot_id: number, date: string, open_value: number, proceeds: number, original_cost: number | null, pnl: number | null, income: number | null) =>
    ({lot_id, date, open_value: String(open_value), proceeds: String(proceeds), original_cost: original_cost == null ? null : String(original_cost), pnl: pnl == null ? null : String(pnl), income: income == null ? null : String(income)}) as unknown as LotValueHistoryPoint;
const ret = (lot_id: number, date: string, total_return: number | null, relative_return: number | null) =>
    ({lot_id, date, total_return: total_return == null ? null : String(total_return), relative_return: relative_return == null ? null : String(relative_return)}) as unknown as LotReturnHistoryPoint;

const VALUES = [value(1, '2026-01-05', 111, 5, 100, 16, 2), value(1, '2026-01-20', 130, 7, 100, 37, 3), value(2, '2026-01-20', 50, 0, 0, 50, 1), value(3, '2026-01-20', 80, 0, null, null, 0), value(4, '2026-01-20', 60, 0, 0, 60, 4), value(5, '2026-01-20', 209, 0, 200, 9, 1)];
const RETURNS = [ret(1, '2026-01-05', 0.18, 0.11), ret(1, '2026-01-20', 0.4, 0.33), ret(2, '2026-01-20', null, null), ret(3, '2026-01-20', null, null), ret(4, '2026-01-20', null, null), ret(5, '2026-01-20', 0.05, null)];

interface Scenario {
    lots: LotModel[];
    unit?: ReturnUnit;
    currency?: string;
    values?: LotValueHistoryPoint[];
    returns?: LotReturnHistoryPoint[];
}

/** The view `LotComparisonChart.svelte` hands its tooltips (`chartView`), derived as it derives it. */
function viewOf({lots, unit = 'pct', currency = 'EUR', values = VALUES, returns = RETURNS}: Scenario): LotComparisonView {
    const ids = new Set(lots.map((lot) => lot.lotId));
    const valuePointsByLotId = groupValuePoints(values.filter((point) => ids.has(point.lot_id)));
    const returnPointsByLotId = groupReturnPoints(returns.filter((point) => ids.has(point.lot_id)));
    const valuePointByLotDate = new Map<string, LotValueSeriesPoint>();
    for (const [lotId, points] of valuePointsByLotId) for (const point of points) valuePointByLotDate.set(pointKey(lotId, point.date), point);

    const absLots = lots.filter((lot) => (valuePointsByLotId.get(lot.lotId)?.length ?? 0) > 0);
    const hasReturn = (lotId: number): boolean => returnPointsByLotId.get(lotId)?.some((point) => point.totalReturnPct != null) ?? false;
    const pctLots = lots.filter((lot) => hasReturn(lot.lotId));
    const returnPctUndefinedLots = lots.filter((lot) => ((valuePointsByLotId.get(lot.lotId)?.length ?? 0) > 0 || (returnPointsByLotId.get(lot.lotId)?.length ?? 0) > 0) && !hasReturn(lot.lotId));
    const activeReturnLotsWithData = unit === 'pct' ? pctLots : absLots;
    const aggregate = aggregateReturnPoints(
        absLots.map((lot) => lot.lotId),
        new Map(absLots.map((lot) => [lot.lotId, lot.costBasis])),
        valuePointsByLotId,
    );
    const netPoints = aggregateNetPoints(
        lots.map((lot) => lot.lotId),
        new Map(lots.map((lot) => [lot.lotId, lot.costBasis])),
        valuePointsByLotId,
    );
    const aggregateReturnSeriesPoints = aggregate.map((point) => lineDataPoint(point.date, unit === 'pct' ? (point.totalReturn == null ? null : point.totalReturn * 100) : point.pnlWithIncome)).filter((point) => point != null);

    return {
        t,
        labels: LABELS,
        currency,
        isDark: false,
        mode: 'return',
        returnUnit: unit,
        resolution: 'daily',
        xAxisRange: null,
        visibleLots: lots,
        hasEstimatedAtCostLots: false,
        incomeMarkerEvents: [],
        valuePointsByLotId,
        valuePointByLotDate,
        returnPointsByLotId,
        activeReturnLotsWithData,
        returnPctUndefinedLots,
        aggregatedValuePoints: aggregateValuePoints(
            lots.map((lot) => lot.lotId),
            valuePointsByLotId,
        ),
        aggregateReturnPoints: aggregate,
        aggregateNetPoints: netPoints,
        aggregateReturnSeriesPoints,
        showAggregateReturn: activeReturnLotsWithData.length >= 1 && aggregateReturnSeriesPoints.length > 0,
        brokerName: (brokerId) => (brokerId == null ? '—' : `Broker ${brokerId}`),
        incomeTooltip: () => '',
    };
}

/** A hovered point of a lot's own line, on `day` at height `y`. */
const hover = (lot: LotModel, day: string, y: number, extra: Record<string, unknown> = {}) => ({seriesId: `return-${lot.lotId}`, seriesName: lot.label, value: [day, y], ...extra});
/** The pointer on the hidden anchor: the day and nothing else. */
const pointerOn = (day: string) => ({seriesId: AGGREGATE_RETURN_SERIES_ID, seriesName: 'aggregate-line', value: [day, 0]});

const row = (label: string, figure: string) => `<span>${label}</span><b>${figure}</b>`;
/** A row with its colour dot before the label: the dot is between the `<span>` and the label. */
const dotRow = (label: string, figure: string) => `${label}</span><b>${figure}</b>`;
const money = (amount: number, currency = 'EUR') => escapeHtml(formatCurrencyAmountPlain(amount, currency));
const signedMoney = (amount: number, currency = 'EUR') => escapeHtml(formatCurrencyAmountPlain(amount, currency, {showSign: true}));
const percent = (points: number) => escapeHtml(formatPercent(points));
const heading = (lot: LotModel, day: string) => escapeHtml(`${lot.label} · ${formatDayWithWeekday(day)}`);
/** How many rows or headings carry `label`. */
const timesIn = (html: string, label: string) => html.split(label).length - 1;

beforeEach(() => setPrivacyEnabled(false));
afterEach(() => setPrivacyEnabled(false));

describe('buildReturnTooltip — the hovered lot', () => {
    it('writes its return, its open return, its value, its sales and its P&L, dated by the point the figures come from', () => {
        // 12 January holds the step of 5 January: the block says 5 January.
        const html = buildReturnTooltip([hover(ALPHA, '2026-01-12', 18)], viewOf({lots: [ALPHA, ECHO]}));

        expect(html).toContain(heading(ALPHA, '2026-01-05'));
        expect(html).toContain(dotRow(LABELS.totalReturn, percent(18)));
        expect(html).toContain(row(LABELS.openReturn, percent(11)));
        expect(html).toContain(row(LABELS.residualValue, money(111)));
        expect(html).toContain(row(LABELS.saleProceeds, money(5)));
        expect(html).toContain(LABELS.fifoPnl);
        expect(html).toContain(signedMoney(16));
    });

    it('writes in money the total P&L with its sign, and no percentage', () => {
        const html = buildReturnTooltip([hover(ALPHA, '2026-01-20', 40)], viewOf({lots: [ALPHA, ECHO], unit: 'abs'}));

        expect(html).toContain(dotRow(LABELS.totalPnl, signedMoney(40)));
        expect(html).not.toContain(LABELS.totalReturn);
        expect(html).toContain(row(LABELS.residualValue, money(130)));
    });

    it('writes the amounts in the chart currency', () => {
        const html = buildReturnTooltip([hover(ALPHA, '2026-01-20', 40)], viewOf({lots: [ALPHA, ECHO], unit: 'abs', currency: 'CHF'}));

        expect(html).toContain(row(LABELS.residualValue, money(130, 'CHF')));
        expect(html).not.toContain(money(130, 'EUR'));
    });

    it('leaves the open return out when the lot has none', () => {
        const html = buildReturnTooltip([hover(ECHO, '2026-01-20', 5)], viewOf({lots: [ALPHA, ECHO]}));

        expect(html).toContain(row(LABELS.saleProceeds, money(0)));
        const echoBlock = html.slice(html.indexOf(heading(ECHO, '2026-01-20')), html.indexOf(LABELS.fifoPnl));
        expect(echoBlock).not.toContain(LABELS.openReturn);
    });

    it('writes «—», never 0, for the P&L of a point whose cost is not known', () => {
        const values = [value(1, '2026-01-20', 130, 7, null, null, 3), value(5, '2026-01-20', 209, 0, 200, 9, 1)];
        const html = buildReturnTooltip([hover(ALPHA, '2026-01-20', 40)], viewOf({lots: [ALPHA, ECHO], values}));

        expect(html).toContain(row(LABELS.fifoPnl, '—'));
    });

    it.each([
        ['by the series id', {seriesId: 'return-1', seriesName: 'whatever'}],
        ['by the lot name, on a series with no id', {seriesName: ALPHA.label}],
        ['by the name of its return line', {seriesName: returnSeriesName(ALPHA.label, viewOf({lots: [ALPHA, ECHO]}))}],
    ])('recognises the hovered lot %s', (_case, series) => {
        const html = buildReturnTooltip([{...series, value: ['2026-01-20', 40]}], viewOf({lots: [ALPHA, ECHO]}));

        expect(html).toContain(heading(ALPHA, '2026-01-20'));
        // Its own block: the list of the other lots does not repeat it.
        expect(timesIn(html, ALPHA.label)).toBe(1);
        expect(html).toContain(dotRow(ECHO.label, percent(5)));
    });

    it('gives no block to a series that is no lot, and lists the lots below', () => {
        const html = buildReturnTooltip([{seriesId: 'return-99', seriesName: 'stranger', value: ['2026-01-20', 1]}], viewOf({lots: [ALPHA, ECHO]}));

        expect(html).not.toContain('stranger');
        expect(html).not.toContain(LABELS.residualValue);
        expect(html).toContain(dotRow(ALPHA.label, percent(40)));
    });

    it('gives no block to a point with no value, nor to one before the lot’s first day', () => {
        const view = viewOf({lots: [ALPHA, ECHO]});

        const gap = buildReturnTooltip([{...hover(ALPHA, '2026-01-20', 0), value: ['2026-01-20', null]}], view);
        expect(gap).not.toContain(LABELS.residualValue);
        expect(gap).toContain(dotRow(ECHO.label, percent(5)));

        // 10 January: the second lot has no point yet, the first holds the step of the 5th.
        const early = buildReturnTooltip([hover(ECHO, '2026-01-10', 5)], view);
        expect(early).not.toContain(heading(ECHO, '2026-01-10'));
        expect(early).not.toContain(LABELS.residualValue);
        expect(early).toContain(dotRow(ALPHA.label, percent(18)));
        expect(early).not.toContain(ECHO.label);
    });
});

describe('buildReturnTooltip — the lots not under the pointer', () => {
    const lots = [ALPHA, BRAVO, CHARLIE, DELTA, ECHO];

    it('in percent, lists each lot once: its return, or why it has none', () => {
        const html = buildReturnTooltip([pointerOn('2026-01-20')], viewOf({lots}));

        expect(html).toContain(dotRow(ALPHA.label, percent(40)));
        expect(html).toContain(dotRow(ECHO.label, percent(5)));
        expect(html).toContain(dotRow(BRAVO.label, LABELS.freeRewardNoReturn));
        expect(html).toContain(dotRow(CHARLIE.label, LABELS.costUnknown));
        expect(html).toContain(dotRow(DELTA.label, LABELS.returnPctUndefined));
        for (const lot of lots) expect(timesIn(html, lot.label), lot.label).toBe(1);
    });

    it('in percent, does not list a lot without a return as such while it is the hovered one', () => {
        const html = buildReturnTooltip([hover(DELTA, '2026-01-20', 0)], viewOf({lots}));

        expect(html).not.toContain(LABELS.returnPctUndefined);
        expect(html).toContain(dotRow(BRAVO.label, LABELS.freeRewardNoReturn));
    });

    it('in money, lists every lot with its P&L with income, and «unknown cost» for the one without', () => {
        const html = buildReturnTooltip([pointerOn('2026-01-20')], viewOf({lots, unit: 'abs'}));

        expect(html).toContain(dotRow(ALPHA.label, signedMoney(40)));
        expect(html).toContain(dotRow(BRAVO.label, signedMoney(51)));
        expect(html).toContain(dotRow(DELTA.label, signedMoney(64)));
        expect(html).toContain(dotRow(ECHO.label, signedMoney(10)));
        expect(html).toContain(dotRow(CHARLIE.label, LABELS.costUnknown));
        expect(html).not.toContain(LABELS.freeRewardNoReturn);
    });

    it('in money, leaves out a lot with a known cost and nothing to show that day', () => {
        const html = buildReturnTooltip([pointerOn('2026-01-10')], viewOf({lots: [ALPHA, ECHO], unit: 'abs'}));

        expect(html).toContain(dotRow(ALPHA.label, signedMoney(18)));
        expect(html).not.toContain(ECHO.label);
    });
});

describe('buildReturnTooltip — the aggregate', () => {
    // Paid lots 1 and 5: gains 40 + 10 on costs 100 + 200. The free reward (lot 2) is out of the percentage: 51 beside it.
    const lots = [ALPHA, BRAVO, ECHO];

    it('comes first, in percent with the free rewards’ gain beside it', () => {
        const html = buildReturnTooltip([hover(ALPHA, '2026-01-20', 40)], viewOf({lots}));

        const aggregate = html.indexOf(dotRow(LABELS.aggregateReturn, percent((50 / 300) * 100)));
        const freeRewards = html.indexOf(dotRow(LABELS.freeRewardGain, signedMoney(51)));
        expect(aggregate).toBeGreaterThan(-1);
        expect(freeRewards).toBeGreaterThan(aggregate);
        expect(html.indexOf(heading(ALPHA, '2026-01-20'))).toBeGreaterThan(freeRewards);
        expect(html.indexOf(dotRow(ECHO.label, percent(5)))).toBeGreaterThan(html.indexOf(heading(ALPHA, '2026-01-20')));
    });

    it('in money, is the P&L with income of every lot, the free rewards within it', () => {
        const html = buildReturnTooltip([pointerOn('2026-01-20')], viewOf({lots, unit: 'abs'}));

        expect(html).toContain(dotRow(LABELS.aggregateReturn, signedMoney(101)));
        expect(html).not.toContain(LABELS.freeRewardGain);
    });

    it('has no free-reward row when the selection has none', () => {
        const html = buildReturnTooltip([pointerOn('2026-01-20')], viewOf({lots: [ALPHA, ECHO]}));

        expect(html).toContain(dotRow(LABELS.aggregateReturn, percent((50 / 300) * 100)));
        expect(html).not.toContain(LABELS.freeRewardGain);
    });

    it('is not written with a lot whose cost is not known', () => {
        const html = buildReturnTooltip([pointerOn('2026-01-20')], viewOf({lots: [ALPHA, CHARLIE]}));

        expect(html).toContain(dotRow(ALPHA.label, percent(40)));
        expect(html).not.toContain(LABELS.aggregateReturn);
    });

    it('is not written on a day before its first point', () => {
        const view = viewOf({lots: [ALPHA, ECHO], values: [value(5, '2026-01-20', 209, 0, 200, 9, 1)]});
        const html = buildReturnTooltip([pointerOn('2026-01-10')], view);

        expect(html).toContain(dotRow(ALPHA.label, percent(18)));
        expect(html).not.toContain(LABELS.aggregateReturn);
    });

    it('is not written when the chart does not draw it', () => {
        const html = buildReturnTooltip([pointerOn('2026-01-20')], {...viewOf({lots: [ALPHA, ECHO]}), showAggregateReturn: false});

        expect(html).toContain(dotRow(ALPHA.label, percent(40)));
        expect(html).not.toContain(LABELS.aggregateReturn);
    });
});

describe('the rows after fees and taxes', () => {
    const cost = (point: LotValueHistoryPoint, fees: number | null, taxes: number | null = 0) => ({...point, allocated_fees: fees == null ? null : String(fees), allocated_taxes: taxes == null ? null : String(taxes)}) as LotValueHistoryPoint;
    const lots = [ALPHA, ECHO];
    /** Gains 40 + 10 on costs 100 + 200 on 20 January; `fees` and `taxes` are Alpha's. */
    const costs = (fees: number | null, taxes: number | null = 0) => [cost(VALUES[0], 2), cost(VALUES[1], fees, taxes), cost(VALUES[5], 0)];

    it('on returns, follow the aggregate: the costs in money with their sign, then the net return', () => {
        const html = buildReturnTooltip([pointerOn('2026-01-20')], viewOf({lots, values: costs(9, 11)}));
        const order = [dotRow(LABELS.aggregateReturn, percent((50 / 300) * 100)), row(LABELS.allocatedFees, signedMoney(-9)), row(LABELS.allocatedTaxes, signedMoney(-11)), dotRow(LABELS.aggregateNetReturn, percent(10)), dotRow(ALPHA.label, percent(40))].map((text) => html.indexOf(text));

        expect(order).not.toContain(-1);
        expect(order).toEqual([...order].sort((left, right) => left - right));
    });

    it('on returns in money, end with the net gain', () => {
        expect(buildReturnTooltip([pointerOn('2026-01-20')], viewOf({lots, unit: 'abs', values: costs(9, 11)}))).toContain(dotRow(LABELS.aggregateNetReturn, signedMoney(30)));
    });

    it('leave out a cost there is not', () => {
        const html = buildReturnTooltip([pointerOn('2026-01-20')], viewOf({lots, values: costs(9)}));

        expect(html).toContain(LABELS.allocatedFees);
        expect(html).not.toContain(LABELS.allocatedTaxes);
    });

    it('write «—», never 0 nor the gross, for a cost that cannot be valued and for the net of that day', () => {
        const html = buildReturnTooltip([pointerOn('2026-01-20')], viewOf({lots, values: costs(null)}));

        expect(html).toContain(row(LABELS.allocatedFees, '—'));
        expect(html).toContain(dotRow(LABELS.aggregateNetReturn, '—'));
    });

    it('are not there without fees or taxes', () => {
        const html = buildReturnTooltip([pointerOn('2026-01-20')], viewOf({lots}));

        for (const label of [LABELS.allocatedFees, LABELS.allocatedTaxes, LABELS.aggregateNetReturn]) expect(html).not.toContain(label);
    });

    it.each([
        ['the net value', 9, 11, 330],
        ['«—» on a day it is unknown', null, 0, null],
    ])('on values, come with the net line, before it, and name it in full: %s', (_case, fees, taxes, net) => {
        const view: LotComparisonView = {...viewOf({lots, values: costs(fees, taxes)}), mode: 'value'};
        const at = (seriesId: string, seriesName: string, y: number | null) => ({seriesId, seriesName, value: ['2026-01-20', y]});
        const html = buildValueTooltip([at('value-comprehensive', 'gross-line', 350), at(AGGREGATE_NET_VALUE_SERIES_ID, 'short-name', net), at('value-opening', 'opening-line', 300)], view);
        const order = ['gross-line', row(LABELS.allocatedFees, fees == null ? '—' : signedMoney(-fees)), row(LABELS.aggregateNetValue, net == null ? '—' : money(net)), 'opening-line'].map((text) => html.indexOf(text));

        expect(order).not.toContain(-1);
        expect(order).toEqual([...order].sort((left, right) => left - right));
        expect(html).not.toContain('short-name');
    });

    it('hide their amounts under privacy', () => {
        const amount = signedMoney(-9);
        setPrivacyEnabled(true);

        const html = buildReturnTooltip([pointerOn('2026-01-20')], viewOf({lots, values: costs(9)}));
        expect(html).toContain(LABELS.allocatedFees);
        expect(html).not.toContain(amount);
    });
});

describe('buildReturnTooltip — nothing to say', () => {
    it('is empty with no point under the pointer', () => {
        expect(buildReturnTooltip([], viewOf({lots: [ALPHA, ECHO]}))).toBe('');
    });

    it('is empty on a day before every lot', () => {
        expect(buildReturnTooltip([pointerOn('2025-12-31')], viewOf({lots: [ALPHA, ECHO]}))).toBe('');
    });
});

describe('the tooltip header — the period the pointed value stands for', () => {
    const view = viewOf({lots: [ALPHA, ECHO], unit: 'abs'});
    const point = (day: string, bucket?: {bucketStart: string; bucketEnd: string; resolution: string}) => hover(ALPHA, day, 40, bucket ? {data: {name: day, value: [day, 40], ...bucket}} : {});

    it('is the day itself at the daily resolution', () => {
        for (const bucket of [undefined, {bucketStart: '2026-01-20', bucketEnd: '2026-01-20', resolution: 'daily'}]) {
            const html = buildReturnTooltip([point('2026-01-20', bucket)], view);

            expect(html).toContain('data-tooltip-from="2026-01-20" data-tooltip-to="2026-01-20"');
            expect(html).toContain(escapeHtml(formatDayWithWeekday('2026-01-20')));
            expect(html).not.toContain('chart.tooltip.valueAt');
        }
    });

    it('is the week up to the last day with data, with the day the value is read on', () => {
        const html = buildReturnTooltip([point('2026-01-22', {bucketStart: '2026-01-19', bucketEnd: '2026-01-25', resolution: 'weekly'})], view);
        const from = formatAxisDate(undefined, '2026-01-19', true);
        const to = formatAxisDate(undefined, '2026-01-22', true);

        expect(html).toContain('data-tooltip-from="2026-01-19" data-tooltip-to="2026-01-22"');
        expect(html).toContain(escapeHtml(t('chart.tooltip.weekRange', {values: {start: from, end: to}})));
        expect(html).toContain(escapeHtml(t('chart.tooltip.valueAt', {values: {date: to}})));
    });

    it('is the month, named, up to the last day with data', () => {
        const html = buildValueTooltip([{seriesId: 'value-residual', seriesName: 'residual-line', value: ['2026-01-31', 130], data: {name: '2026-01-31', value: ['2026-01-31', 130], bucketStart: '2026-01-01', bucketEnd: '2026-01-31', resolution: 'monthly'}}], view);

        expect(html).toContain('data-tooltip-from="2026-01-01" data-tooltip-to="2026-01-31"');
        expect(html).toContain('chart.tooltip.monthLabel|month=');
        expect(html).not.toContain('chart.tooltip.weekRange');
    });

    it('is the pointed day when the pointer gives a time and not a date', () => {
        const axisValue = new Date(2026, 0, 20, 12).getTime();
        const html = buildValueTooltip([{seriesId: 'value-residual', seriesName: 'residual-line', axisValue, value: ['2026-01-20', 130]}], view);

        expect(html).toContain('data-tooltip-from="2026-01-20" data-tooltip-to="2026-01-20"');
    });
});

describe('buildValueTooltip — one row per line with a value', () => {
    const view = viewOf({lots: [ALPHA], currency: 'CHF'});
    const line = (seriesName: string, y: number | null) => ({seriesId: `value-${seriesName}`, seriesName, value: ['2026-01-20', y]});

    it('writes each line’s amount in the chart currency, in the chart’s order, without the lines that have none', () => {
        const html = buildValueTooltip([line('first-line', 130), line('gap-line', null), line('second-line', 7)], view);

        expect(html).toContain(row('first-line', money(130, 'CHF')));
        expect(html).toContain(row('second-line', money(7, 'CHF')));
        expect(html).not.toContain('gap-line');
        expect(html.indexOf('first-line')).toBeLessThan(html.indexOf('second-line'));
    });

    it('is empty when no line has a value, and with no point at all', () => {
        expect(buildValueTooltip([line('gap-line', null)], view)).toBe('');
        expect(buildValueTooltip([], view)).toBe('');
    });
});

describe('privacy', () => {
    it('hides the amounts of a lot and keeps the currency and the percentages', () => {
        const clear = [money(111), money(5), signedMoney(16), signedMoney(51)];
        setPrivacyEnabled(true);
        const html = buildReturnTooltip([hover(ALPHA, '2026-01-12', 18)], viewOf({lots: [ALPHA, ECHO]}));
        const inMoney = buildReturnTooltip([pointerOn('2026-01-20')], viewOf({lots: [ALPHA, BRAVO], unit: 'abs'}));

        for (const amount of clear.slice(0, 3)) expect(html).not.toContain(amount);
        expect(inMoney).not.toContain(clear[3]);
        expect(html).toContain('•••');
        expect(html).toContain('EUR');
        expect(html).toContain(percent(18));
    });
});

describe('buildIncomeEventTooltip', () => {
    const view = viewOf({lots: [ALPHA], currency: 'CHF'});
    const event = (overrides: Partial<LotIncomeEvent> = {}): LotIncomeEvent => ({type: 'DIVIDEND', date: '2026-01-20', broker_id: 7, amount: '12.5', lot_ids: [1, 5, 9], ...overrides});

    it('writes the kind, the day, the broker, the amount with its sign and how many lots it reaches', () => {
        const html = buildIncomeEventTooltip(event(), view);

        expect(html).toContain(dotRow(LABELS.income.type, LABELS.income.dividend));
        expect(html).toContain(row(LABELS.income.date, escapeHtml(formatAxisDate(undefined, '2026-01-20', true))));
        expect(html).toContain(row(LABELS.income.broker, 'Broker 7'));
        expect(html).toContain(row(LABELS.income.amount, signedMoney(12.5, 'CHF')));
        expect(html).toContain(row(LABELS.income.lotCount, '3'));
    });

    it.each([
        ['INTEREST', LABELS.income.interest],
        ['REWARD', LABELS.income.reward],
    ] as const)('names a %s as such', (type, label) => {
        const html = buildIncomeEventTooltip(event({type}), view);

        expect(html).toContain(dotRow(LABELS.income.type, label));
        expect(html).not.toContain(LABELS.income.dividend);
    });

    it('writes «—», never 0, for an amount with no rate to the chart currency, and «—» for no broker', () => {
        const html = buildIncomeEventTooltip(event({amount: null, broker_id: null}), view);

        expect(html).toContain(row(LABELS.income.amount, '—'));
        expect(html).toContain(row(LABELS.income.broker, '—'));
    });

    it('is empty on a point with no event', () => {
        expect(buildIncomeEventTooltip(null, view)).toBe('');
    });
});
