/**
 * Pure helpers extracted from LotComparisonChart.svelte.
 *
 * LotComparisonChart overlays several lots' value and return series on a shared
 * time axis, with stacked areas, income markers and a resolution cascade. As
 * with the WAC chart, everything that is a function of inputs — parsing a
 * tooltip callback's opaque payload, colouring a lot deterministically from its
 * id, padding an auto Y range, walking the stack totals to find the plotted
 * min/max, bucketing dates and turning a zoom window into a logical date range —
 * is lifted here so it can be unit tested without an ECharts canvas.
 *
 * The long date and the month label are the app's own (`formatAxisDate`,
 * `formatMonthLabel`); the numeric `dd/mm/yy` of the category axis stays in the
 * component.
 *
 * @financial-math-exception The lot comparison chart's aggregate (D-MF6(b)): the value and the return of the lots the
 * user selects, summed per day from each lot's backend series. The return is the table's rule (`selectionReturn`,
 * EX-L1): Σ P&L with income ÷ Σ original cost of the lots with a real cost, a free reward's gain apart, unknown with a
 * lot whose cost is not known. The net line takes the fees and the taxes the backend allocates to each lot off the same
 * sums (`aggregateNetPoints`), by the same rule. The selection is the user's, so no backend field can hold it.
 *
 * @module brokers/lots/lotComparisonChartHelpers
 */

import {safeDecimal, safeString} from '$lib/types';
import {finiteNumber} from '$lib/utils/core/finiteNumber';
import {mapDateToBucket, type ChartResolution, countDateBuckets} from '$lib/components/charts/timeSeriesAggregation';
import {normalizeZero, addOrNull} from './lotChartShared';
import {formatCompactNumber} from '$lib/utils/core/formatFixed';
import {formatPercent} from '$lib/utils/core/formatPercent';
import {selectionReturn, sumCompleteOrNull, type LotCostBasisKind, type SelectionReturnLot} from './unifiedLotsTableHelpers';
import {maskCurrencyParts, maskFormattedNumber} from '$lib/utils/privacy/maskable';
import {uiLocale} from '$lib/stores/app/uiLocale';
import {themed} from '$lib/theme/themePair';
import {INCOME_EVENT_COLORS} from '$lib/theme/chartTheme';

/** The two value provenances a lot's series can carry. */
export type LotValueSource = 'MARKET_PRICE' | 'ESTIMATED_AT_COST';

/** A padded numeric axis range. */
export interface AutoYAxisRange {
    min: number;
    max: number;
}

/** One resolved chart bucket (a day, or a week/month rollup). */
export interface BucketInfo {
    date: string;
    bucketStart: string;
    bucketEnd: string;
    resolution: ChartResolution;
}

/** The running positive/negative stack totals, keyed by x, while scanning a stacked series. */
interface StackAccumulator {
    positive: Map<string, number>;
    negative: Map<string, number>;
}

/** The shape of an ECharts tooltip/label callback param this module reads from. */
interface CallbackParam {
    axisValue?: unknown;
    data?: unknown;
    value?: unknown;
    seriesId?: unknown;
}

// ---------------------------------------------------------------------------
// Small parsers & keys
// ---------------------------------------------------------------------------

/** Narrow an arbitrary `value_source` to a known provenance, or `null`. */
export function safeValueSource(value: unknown): LotValueSource | null {
    const source = safeString(value);
    return source === 'MARKET_PRICE' || source === 'ESTIMATED_AT_COST' ? source : null;
}

/** Parse a decimal-ish value, defaulting a missing/unparseable one to 0. */
export function parseRequiredNumber(value: unknown): number {
    return safeDecimal(value) ?? 0;
}

// ---------------------------------------------------------------------------
// Value and return series (a lot's cumulative income can be unknown)
// ---------------------------------------------------------------------------

/** One lot's value point. `income` is `null` when an income pool reaching the lot has no FX rate: unknown, never 0. */
export interface LotValueSeriesPoint {
    date: string;
    proceeds: number;
    openValue: number;
    /** Null when the lot's cost is not known (EX-L1). */
    originalCost: number | null;
    /** Null when the lot's cost is not known (EX-L1). */
    pnl: number | null;
    income: number | null;
    /** The fees the lot bears so far, a positive amount; null when one of them cannot be valued. */
    fees: number | null;
    /** The taxes the lot bears so far, a positive amount; null when one of them cannot be valued. */
    taxes: number | null;
}

/** The value points of several lots summed per date; `income` is `null` on a date where one lot's is. */
export interface AggregatedValuePoint {
    date: string;
    openValue: number;
    proceeds: number;
    /** Null on a date where one lot's cost is not known. */
    originalCost: number | null;
    income: number | null;
}

/** The P&L with income of several lots per date, their return (`selectionReturn`) and the gain of their free rewards. */
export interface AggregateReturnPoint {
    date: string;
    totalReturn: number | null;
    pnlWithIncome: number | null;
    freeRewardGain: number | null;
}

/** What several lots bear per date, and what is left of them after it; each figure is null on a date it is unknown. */
export interface AggregateNetPoint {
    date: string;
    fees: number | null;
    taxes: number | null;
    /** The comprehensive value less fees and taxes. */
    netValue: number | null;
    /** The P&L with income less fees and taxes. */
    netPnl: number | null;
    /** The return of `netPnl`, by the table's rule (`selectionReturn`), as a ratio. */
    netReturn: number | null;
}

/**
 * Parse one API value-history point. The proceeds and the open value read a missing value as 0, as before; the cost and
 * the P&L are null when the lot's cost is not known (EX-L1), and so are an unknown income, fee or tax.
 */
export function parseValueSeriesPoint(point: {date: string; proceeds: unknown; open_value: unknown; original_cost: unknown; pnl: unknown; income?: unknown; allocated_fees?: unknown; allocated_taxes?: unknown}): LotValueSeriesPoint {
    return {
        date: point.date,
        proceeds: parseRequiredNumber(point.proceeds),
        openValue: parseRequiredNumber(point.open_value),
        originalCost: safeDecimal(point.original_cost),
        pnl: safeDecimal(point.pnl),
        income: safeDecimal(point.income),
        fees: safeDecimal(point.allocated_fees),
        taxes: safeDecimal(point.allocated_taxes),
    };
}

/** FIFO P&L plus cumulative income, or `null` when either is unknown. */
export function pnlWithIncome(point: {pnl: number | null; income: number | null}): number | null {
    return addOrNull(point.pnl, point.income);
}

/** Residual value + sale proceeds + cumulative income, or `null` when the income is unknown. */
export function comprehensiveValue(point: {openValue: number; proceeds: number; income: number | null}): number | null {
    return addOrNull(point.openValue + point.proceeds, point.income);
}

/** An amount less the fees and the taxes of its point, or `null` when any of them is unknown. */
function lessCosts(amount: number | null, point: {fees: number | null; taxes: number | null}): number | null {
    const costs = addOrNull(point.fees, point.taxes);
    return amount == null || costs == null ? null : amount - costs;
}

/** Sum the given lots' value points per date, sorted by date. A date's income or cost is unknown as soon as one lot's is. */
export function aggregateValuePoints(lotIds: readonly number[], pointsByLotId: ReadonlyMap<number, readonly LotValueSeriesPoint[]>): AggregatedValuePoint[] {
    const totals = new Map<string, AggregatedValuePoint>();
    for (const lotId of lotIds) {
        for (const point of pointsByLotId.get(lotId) ?? []) {
            const current = totals.get(point.date) ?? {date: point.date, openValue: 0, proceeds: 0, originalCost: 0, income: 0};
            current.openValue += point.openValue;
            current.proceeds += point.proceeds;
            current.originalCost = addOrNull(current.originalCost, point.originalCost);
            current.income = addOrNull(current.income, point.income);
            totals.set(point.date, current);
        }
    }
    return Array.from(totals.values()).sort((left, right) => left.date.localeCompare(right.date));
}

/**
 * Per date: the P&L with income of the lots, unknown as soon as one lot's is, and their return by the table's rule
 * (`selectionReturn`, EX-L1) with the gain of their free rewards. `costBasisByLot` says what each lot's cost is (the
 * backend's `cost_basis`); a lot it does not name has a known cost.
 */
export function aggregateReturnPoints(lotIds: readonly number[], costBasisByLot: ReadonlyMap<number, LotCostBasisKind>, pointsByLotId: ReadonlyMap<number, readonly LotValueSeriesPoint[]>): AggregateReturnPoint[] {
    const lotsByDate = new Map<string, SelectionReturnLot[]>();
    for (const lotId of lotIds) {
        const costBasis = costBasisByLot.get(lotId);
        for (const point of pointsByLotId.get(lotId) ?? []) {
            const lots = lotsByDate.get(point.date) ?? [];
            lots.push({gain: pnlWithIncome(point), cost: point.originalCost, costBasis});
            lotsByDate.set(point.date, lots);
        }
    }
    return Array.from(lotsByDate.entries())
        .map(([date, lots]) => {
            const {ratio, freeRewardGain} = selectionReturn(lots);
            return {date, totalReturn: ratio, pnlWithIncome: sumCompleteOrNull(lots, (lot) => lot.gain), freeRewardGain};
        })
        .sort((left, right) => left.date.localeCompare(right.date));
}

/**
 * Per date: the fees and the taxes of the lots, and their value, P&L and return after them. A figure is unknown as soon as
 * one lot's is; the return is the one of the summed net gains (`selectionReturn`), never a mean of the lots' own.
 */
export function aggregateNetPoints(lotIds: readonly number[], costBasisByLot: ReadonlyMap<number, LotCostBasisKind>, pointsByLotId: ReadonlyMap<number, readonly LotValueSeriesPoint[]>): AggregateNetPoint[] {
    const lotsByDate = new Map<string, Array<{point: LotValueSeriesPoint; costBasis: LotCostBasisKind | undefined}>>();
    for (const lotId of lotIds) {
        const costBasis = costBasisByLot.get(lotId);
        for (const point of pointsByLotId.get(lotId) ?? []) {
            const lots = lotsByDate.get(point.date) ?? [];
            lots.push({point, costBasis});
            lotsByDate.set(point.date, lots);
        }
    }
    return Array.from(lotsByDate.entries())
        .map(([date, lots]) => {
            const netLots: SelectionReturnLot[] = lots.map(({point, costBasis}) => ({gain: lessCosts(pnlWithIncome(point), point), cost: point.originalCost, costBasis}));
            return {
                date,
                fees: sumCompleteOrNull(lots, ({point}) => point.fees),
                taxes: sumCompleteOrNull(lots, ({point}) => point.taxes),
                netValue: sumCompleteOrNull(lots, ({point}) => lessCosts(comprehensiveValue(point), point)),
                netPnl: sumCompleteOrNull(netLots, (lot) => lot.gain),
                netReturn: selectionReturn(netLots).ratio,
            };
        })
        .sort((left, right) => left.date.localeCompare(right.date));
}

/** The `lotId:date` composite key used to look a point up by lot and day. */
export function pointKey(lotId: number, date: string): string {
    return `${lotId}:${date}`;
}

/**
 * A deterministic per-lot line color from the lot id, spread around the hue
 * wheel by the golden angle so adjacent ids stay visually distinct; brighter and
 * less saturated in dark mode.
 */
export function lotColor(lotId: number, isDark: boolean): string {
    const hue = Math.round((lotId * 137.508) % 360);
    return isDark ? `hsl(${hue} 78% 68%)` : `hsl(${hue} 68% 44%)`;
}

/** The kinds of asset-linked income the lots analysis returns (`LotIncomeEventKind`): REWARD is income in kind (project 79). */
export type LotIncomeKind = 'DIVIDEND' | 'INTEREST' | 'REWARD';

/** Whether a value is one of the income kinds the lot charts draw. */
export function isLotIncomeKind(value: unknown): value is LotIncomeKind {
    return value === 'DIVIDEND' || value === 'INTEREST' || value === 'REWARD';
}

/**
 * Gold for dividends, violet for interest, magenta for rewards in kind, per theme. The dividend gold and the reward
 * magenta are the Growth chart's too: one entry each, `INCOME_EVENT_COLORS` in `$lib/theme/chartTheme`.
 */
export function incomeEventColor(type: LotIncomeKind, isDark: boolean): string {
    if (type === 'DIVIDEND') return themed(INCOME_EVENT_COLORS.dividend, isDark);
    if (type === 'REWARD') return themed(INCOME_EVENT_COLORS.reward, isDark);
    return themed(INCOME_EVENT_COLORS.lotInterest, isDark);
}

/**
 * Format a value that is already a percentage, through `formatPercent` (FS-B9): unsigned, with two fraction digits only
 * for small non-integers (|v| < 10 and not whole), one otherwise, trailing zeros dropped — and the `%` the language
 * writes («12,5 %» in French). `locale` is exposed for deterministic tests; it defaults to the interface locale
 * (`uiLocale()`, M-18).
 */
export function formatAxisPercent(value: number, locale: string = uiLocale()): string {
    const normalized = normalizeZero(value);
    const abs = Math.abs(normalized);
    const digits = abs < 10 && abs % 1 !== 0 ? 2 : 1;
    return formatPercent(normalized, {signed: false, trim: true, digits, locale});
}

/**
 * Format an axis tick of the absolute-return mode as compact money in `currency`, with exact digits (D18).
 *
 * Two exits, each masked on its own. The `Intl` path keeps the symbol through
 * `maskCurrencyParts`; the fallback, taken when `Intl` rejects the currency code, masks
 * only the number and keeps the code. The Round 1 shape checked privacy once at the
 * function boundary and returned the bare placeholder, which covered both exits but also
 * hid the currency — ruled out on 2026-09-22 (privacy hides the number, not the currency).
 * The sign stays outside the mask, as in D8. `locale` is exposed for deterministic tests.
 */
export function formatAxisCurrency(value: number, currency: string, locale: string = uiLocale()): string {
    const normalized = normalizeZero(value);
    try {
        const formatter = new Intl.NumberFormat(locale, {
            style: 'currency',
            currency,
            currencyDisplay: 'narrowSymbol',
            notation: 'compact',
            maximumSignificantDigits: 15,
        });
        return maskCurrencyParts(formatter.formatToParts(normalized));
    } catch (_) {
        return `${maskFormattedNumber(formatCompactNumber(normalized, {locale}))} ${currency}`;
    }
}

/**
 * Recover a lot id encoded into a series id as `${prefix}${id}` (e.g.
 * `return-42`). Returns `null` when the series id is not a string/number, does
 * not carry the prefix, or the suffix is not an integer.
 */
export function lotIdFromSeriesId(param: CallbackParam, prefix: string): number | null {
    const raw = typeof param?.seriesId === 'string' || typeof param?.seriesId === 'number' ? String(param.seriesId) : '';
    if (!raw.startsWith(prefix)) return null;
    const lotId = Number(raw.slice(prefix.length));
    return Number.isInteger(lotId) ? lotId : null;
}

// ---------------------------------------------------------------------------
// Tooltip payload extraction
// ---------------------------------------------------------------------------

/**
 * The numeric y of a tooltip param, unwrapping the `[x, y]` array form, and
 * treating null / empty / non-finite as absent.
 */
export function seriesValue(param: CallbackParam): number | null {
    const rawValue = Array.isArray(param?.value) ? param.value[1] : param?.value;
    if (rawValue == null || rawValue === '') return null;
    const value = Number(rawValue);
    return Number.isFinite(value) ? value : null;
}

/**
 * Parse anything ECharts might hand back as an x value into an epoch ms: a Date,
 * a finite number (already ms), a numeric string, or a parseable date string.
 * Everything else (blank, non-finite, unparseable) is `null`.
 */
export function parseTimeMs(value: unknown): number | null {
    if (value instanceof Date) {
        const time = value.getTime();
        return Number.isFinite(time) ? time : null;
    }
    if (typeof value === 'number') return Number.isFinite(value) ? value : null;
    if (typeof value !== 'string' || value.trim() === '') return null;

    const numeric = Number(value);
    if (Number.isFinite(numeric)) return numeric;

    const parsed = Date.parse(value);
    return Number.isFinite(parsed) ? parsed : null;
}

/**
 * The x value of a single tooltip param, trying `axisValue` first and then the
 * various `[x, …]` array shapes ECharts uses for `data` / `value`.
 */
export function tooltipXValue(param: CallbackParam): unknown {
    if (param?.axisValue != null) return param.axisValue;
    const nestedValue = (param?.data as {value?: unknown} | null | undefined)?.value;
    if (Array.isArray(nestedValue)) return nestedValue[0];
    if (Array.isArray(param?.data)) return (param.data as unknown[])[0];
    if (Array.isArray(param?.value)) return (param.value as unknown[])[0];
    return null;
}

/** The first usable (number or non-blank string) x value across all hovered params. */
export function tooltipRawDate(params: ReadonlyArray<CallbackParam>): number | string {
    for (const param of params) {
        const raw = tooltipXValue(param);
        if (typeof raw === 'number' || (typeof raw === 'string' && raw.trim() !== '')) return raw;
    }
    return '';
}

/** {@link tooltipRawDate} parsed to epoch ms, or `null`. */
export function tooltipTimestamp(params: ReadonlyArray<CallbackParam>): number | null {
    return parseTimeMs(tooltipRawDate(params));
}

/** A bare ISO calendar day, the only shape a coarse point's own day is read from. */
const ISO_DAY_PATTERN = /^\d{4}-\d{2}-\d{2}$/;

/** The day a coarse point is drawn on: its plotted x (`value[0]`), else its `name`, when either is an ISO day. */
function pointOwnDay(data: {name?: unknown; value?: unknown}): string | null {
    const plotted = Array.isArray(data.value) ? data.value[0] : undefined;
    if (typeof plotted === 'string' && ISO_DAY_PATTERN.test(plotted)) return plotted;
    return typeof data.name === 'string' && ISO_DAY_PATTERN.test(data.name) ? data.name : null;
}

/**
 * The bucket the tooltip header names, read from the first hovered param whose `data` carries the bucket
 * meta of a coarse series point; the internal series (axis anchor, hover dots, income markers) carry none.
 * `date` is the point's own day, the bucket's last day with data, which comes before `bucketEnd` in the
 * period still running or for a lot that stops inside one; `bucketEnd` when no day can be read.
 */
export function tooltipBucketInfo(params: ReadonlyArray<CallbackParam>): BucketInfo | null {
    for (const param of params) {
        const data = param?.data;
        if (data == null || typeof data !== 'object') continue;
        const {bucketStart, bucketEnd, resolution} = data as {bucketStart?: unknown; bucketEnd?: unknown; resolution?: unknown};
        if (typeof bucketStart !== 'string' || typeof bucketEnd !== 'string') continue;
        if (resolution !== 'daily' && resolution !== 'weekly' && resolution !== 'monthly') continue;
        return {date: pointOwnDay(data) ?? bucketEnd, bucketStart, bucketEnd, resolution};
    }
    return null;
}

/**
 * The last point whose date is at or before `timestampMs`, scanning a
 * date-ordered array forward and stopping at the first point past the target.
 * Points with an unparseable date are skipped.
 */
export function findPointAtOrBefore<T extends {date: string}>(points: ReadonlyArray<T>, timestampMs: number): T | null {
    let found: T | null = null;
    for (const point of points) {
        const pointTime = parseTimeMs(point.date);
        if (pointTime == null) continue;
        if (pointTime > timestampMs) break;
        found = point;
    }
    return found;
}

// ---------------------------------------------------------------------------
// Auto Y-axis range
// ---------------------------------------------------------------------------

/**
 * Unwrap one series datum (an `[x, y]` tuple, a `{value}` wrapper, or a bare
 * number) into a `{key, value}` for stacking. The key is the x for tuples, or a
 * synthetic per-index key for bare values so unstacked points never collide.
 * Non-finite / null values yield `null` (skip).
 */
export function chartSeriesPointValue(raw: unknown, index: number): {key: string; value: number | null} | null {
    const source = Array.isArray(raw) ? raw : raw && typeof raw === 'object' && 'value' in raw ? (raw as {value?: unknown}).value : raw;

    if (Array.isArray(source)) {
        const x = source[0];
        if (typeof x !== 'string' && typeof x !== 'number') return null;
        const y = source[1];
        return {key: String(x), value: y == null ? null : finiteNumber(y)};
    }

    const value = source == null ? null : finiteNumber(source);
    return value == null ? null : {key: `__index_${index}`, value};
}

/**
 * Pad a `[min, max]` by 5% of its span (or 5% of the magnitude when the span is
 * zero, floored at EPSILON), then pull a padded bound back across zero so a
 * strictly-positive series never shows a negative floor and vice-versa.
 */
export function paddedAutoYAxisRange(min: number, max: number): AutoYAxisRange {
    const range = max - min;
    const magnitude = Math.max(Math.abs(min), Math.abs(max));
    const padding = range > 0 ? range * 0.05 : Math.max(magnitude * 0.05, Number.EPSILON);
    let paddedMin = min - padding;
    let paddedMax = max + padding;

    if (min > 0 && paddedMin <= 0) paddedMin = min * 0.95;
    if (max < 0 && paddedMax >= 0) paddedMax = max * 0.95;

    return {min: paddedMin, max: paddedMax};
}

/**
 * The padded auto Y range across a set of series, honouring stacks: within a
 * named stack, values at the same x accumulate (separately for the positive and
 * negative sides, as ECharts stacks them), and it is the running totals that set
 * the extent. Zero-height contributions are ignored. Returns `null` when nothing
 * plottable was found.
 */
export function computeAutoYAxisRange(series: ReadonlyArray<{data?: unknown; stack?: unknown}>): AutoYAxisRange | null {
    let min: number | null = null;
    let max: number | null = null;
    const stackTotals = new Map<string, StackAccumulator>();

    for (const item of series) {
        const data = item.data;
        if (!Array.isArray(data)) continue;

        const stack = item.stack;
        const stackKey = typeof stack === 'string' && stack.trim() !== '' ? stack : null;
        let accumulator: StackAccumulator | null = null;
        if (stackKey) {
            accumulator = stackTotals.get(stackKey) ?? {positive: new Map<string, number>(), negative: new Map<string, number>()};
            stackTotals.set(stackKey, accumulator);
        }

        for (const [index, raw] of data.entries()) {
            const point = chartSeriesPointValue(raw, index);
            if (!point || point.value == null) continue;

            let plottedValue = point.value;
            if (accumulator) {
                const totals = plottedValue >= 0 ? accumulator.positive : accumulator.negative;
                plottedValue = (totals.get(point.key) ?? 0) + plottedValue;
                totals.set(point.key, plottedValue);
            }

            if (plottedValue === 0) continue;
            min = min == null ? plottedValue : Math.min(min, plottedValue);
            max = max == null ? plottedValue : Math.max(max, plottedValue);
        }
    }

    return min == null || max == null ? null : paddedAutoYAxisRange(min, max);
}

// ---------------------------------------------------------------------------
// Bucketing, counts & zoom windows
// ---------------------------------------------------------------------------

/**
 * Collapse source dates into buckets for a resolution. At daily resolution each
 * date is its own bucket; otherwise consecutive dates that fall in the same
 * week/month bucket are merged, keyed by the bucket end.
 */
export function buildBucketInfos(sourceDates: ReadonlyArray<string>, resolution: ChartResolution): BucketInfo[] {
    if (resolution === 'daily') {
        return sourceDates.map((date) => ({date, bucketStart: date, bucketEnd: date, resolution}));
    }

    const buckets: BucketInfo[] = [];
    let lastBucketEnd: string | null = null;

    for (const date of sourceDates) {
        const {bucketStart, bucketEnd} = mapDateToBucket(date, resolution);
        if (bucketEnd === lastBucketEnd) continue;

        buckets.push({date: bucketEnd, bucketStart, bucketEnd, resolution});
        lastBucketEnd = bucketEnd;
    }

    return buckets;
}

/**
 * How many daily / weekly / monthly buckets the source dates span within an
 * inclusive `[startDate, endDate]` window. Weekly and monthly are distinct
 * bucket-end counts; dates outside the window are ignored.
 */
export function computeBucketCounts(sourceDates: ReadonlyArray<string>, startDate: string, endDate: string): {dailyCount: number; weeklyCount: number; monthlyCount: number} {
    return countDateBuckets(sourceDates, {startDate, endDate});
}

/**
 * The dataZoom `{start, end}` percentages that frame `[startDate, endDate]` at a
 * given resolution. With one bucket or fewer the whole 0..100 is returned; the
 * start bucket is the first ending at-or-after `startDate`, the end bucket the
 * last starting at-or-before `endDate`.
 */
export function buildZoomWindowForRange(sourceDates: ReadonlyArray<string>, resolution: ChartResolution, startDate: string, endDate: string): {start: number; end: number} {
    const buckets = buildBucketInfos(sourceDates, resolution);
    if (buckets.length <= 1) return {start: 0, end: 100};

    const startIndex = Math.max(
        0,
        buckets.findIndex((bucket) => bucket.bucketEnd >= startDate),
    );
    const endIndex = Math.max(
        startIndex,
        buckets.findLastIndex((bucket) => bucket.bucketStart <= endDate),
    );
    const denominator = buckets.length - 1;

    return {
        start: (startIndex / denominator) * 100,
        end: (endIndex / denominator) * 100,
    };
}

/**
 * Map a zoom `{start, end}` percentage window onto a bucket list to get the
 * visible `[startDate, endDate]`. Returns `null` for an empty bucket list. The
 * start index floors, the end index ceils (and never precedes start), so a
 * narrow window still resolves to at least one bucket.
 */
export function logicalRangeFromBuckets(buckets: ReadonlyArray<BucketInfo>, start: number, end: number): {startDate: string; endDate: string} | null {
    if (buckets.length === 0) return null;
    const maxIndex = Math.max(buckets.length - 1, 0);
    const startIndex = Math.max(0, Math.min(maxIndex, Math.floor((start / 100) * maxIndex)));
    const endIndex = Math.max(startIndex, Math.min(maxIndex, Math.ceil((end / 100) * maxIndex)));
    return {startDate: buckets[startIndex].bucketStart, endDate: buckets[endIndex].bucketEnd};
}
