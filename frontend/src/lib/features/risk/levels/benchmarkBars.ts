/**
 * TJ-F7: the yearly bars of risk level 3 — the portfolio's return in each calendar year beside the benchmarks', over the
 * whole life of the portfolio.
 *
 * Every number is the engine's (`yearly_returns`): each series is measured on its own days, the portfolio on what was
 * really held, a benchmark on its own prices inside the portfolio's life. This module only arranges them for the chart:
 * one axis from the portfolio's first year to its last, a year a series has no answer for left without a bar (never a
 * zero), a star on the axis where the portfolio's year is not whole (B34), the window of years the chart opens on, and
 * which benchmarks a sync may give the bars they lack there (TJ-F10).
 */
import {itemsThatFit} from '$lib/components/charts/itemsThatFit';
import {addDays} from '$lib/utils/dateOnly';
import {finite, isoDay, record} from './levelHelpers';

export const PORTFOLIO_BARS_ID = 'portfolio';

/** How many benchmarks are lit when the chart first opens (the plan: «accesi i primi tre»). */
export const INITIAL_LIT = 3;

/** The room one bar takes, and the room between two years, when counting the years that fit. */
const BAR_WIDTH = 12;
const GROUP_GAP = 16;
const MIN_YEARS = 3;

/**
 * How many days before the first year a sync asks: that year's return runs from the last close before it. The engine
 * calls a year whole when that close is at most a week old (`YEAR_EDGE_DAYS`, `risk/metrics.py`); three more days for
 * the holidays around the new year.
 */
const SYNC_LEAD_DAYS = 10;

/** Why a benchmark has no bars at all, when prices or rates still to download may be the cure; not a wrong figure. */
const SYNC_MAY_HELP: ReadonlySet<string> = new Set(['missing_price', 'no_price_source', 'insufficient_history', 'missing_fx']);

export interface YearReturn {
    year: number;
    startDate: string;
    endDate: string;
    periodReturn: number;
    /** Measured from 1 January to 31 December; false for a year entered late or not over yet. */
    complete: boolean;
}

export interface BarsBenchmark {
    id: number;
    name: string;
}

export interface YearBarSeries {
    id: string;
    /** The benchmark's asset, null for the portfolio. */
    assetId: number | null;
    /** One value per year of the model, null where this series has no bar. */
    values: (number | null)[];
    /** The year each value covers, for the tooltip of an incomplete one. */
    spans: (YearReturn | null)[];
}

export interface YearBarsModel {
    years: number[];
    /** Per year: the portfolio's bar does not cover the whole year (the axis label takes «*»). */
    incomplete: boolean[];
    series: YearBarSeries[];
}

/** The window of years on screen, by their first and last year. */
export interface YearSpan {
    from: number;
    to: number;
}

/** A list of the server's years; a malformed entry is left out. */
export function parseYears(raw: unknown): YearReturn[] {
    if (!Array.isArray(raw)) return [];
    const years: YearReturn[] = [];
    for (const entry of raw) {
        const item = record(entry);
        const year = finite(item.year);
        const startDate = isoDay(item.start_date);
        const endDate = isoDay(item.end_date);
        const periodReturn = finite(item.period_return);
        if (year === null || startDate === null || endDate === null || periodReturn === null || typeof item.complete !== 'boolean') continue;
        years.push({year, startDate, endDate, periodReturn, complete: item.complete});
    }
    return years;
}

/** The chosen benchmark first, even when it is not flagged, then every flagged one, each once. */
export function benchmarkOrder(chosenId: number | null, flagged: readonly BarsBenchmark[], chosenName: string | null): BarsBenchmark[] {
    const order: BarsBenchmark[] = [];
    if (chosenId !== null) order.push(flagged.find((item) => item.id === chosenId) ?? {id: chosenId, name: chosenName ?? String(chosenId)});
    for (const item of flagged) if (item.id !== chosenId) order.push(item);
    return order;
}

/** The benchmarks lit when the chart opens: the first three of the order. */
export function initialLit(order: readonly BarsBenchmark[], count = INITIAL_LIT): number[] {
    return order.slice(0, count).map((item) => item.id);
}

export function benchmarkBarsId(assetId: number): string {
    return `benchmark-${assetId}`;
}

/**
 * The chart's model, or null without the portfolio's years: they make the axis. `benchmarks` holds each benchmark
 * answered; one still being asked has no series yet.
 */
export function buildYearBars(portfolio: readonly YearReturn[], benchmarks: ReadonlyMap<number, readonly YearReturn[]>, shown: {portfolio: boolean; benchmarkIds: readonly number[]}): YearBarsModel | null {
    if (portfolio.length === 0) return null;
    const first = Math.min(...portfolio.map((item) => item.year));
    const last = Math.max(...portfolio.map((item) => item.year));
    const years = Array.from({length: last - first + 1}, (_, index) => first + index);
    const own = new Map(portfolio.map((item) => [item.year, item]));

    const drawn: {id: string; assetId: number | null; byYear: Map<number, YearReturn>}[] = [];
    if (shown.portfolio) drawn.push({id: PORTFOLIO_BARS_ID, assetId: null, byYear: own});
    for (const assetId of shown.benchmarkIds) {
        const answered = benchmarks.get(assetId);
        if (!answered || answered.length === 0) continue;
        drawn.push({id: benchmarkBarsId(assetId), assetId, byYear: new Map(answered.map((item) => [item.year, item]))});
    }
    const series = drawn.map((entry) => {
        const spans = years.map((year) => entry.byYear.get(year) ?? null);
        return {id: entry.id, assetId: entry.assetId, values: spans.map((span) => span?.periodReturn ?? null), spans};
    });
    return {years, incomplete: years.map((year) => own.get(year)?.complete === false), series};
}

/** The years the chart opens on: a group per year, one bar per series drawn. */
export function openingYears(width: number, seriesCount: number): number {
    return itemsThatFit(width, Math.max(seriesCount, 1) * BAR_WIDTH + GROUP_GAP, MIN_YEARS);
}

/** The window of the axis, as indexes: the reader's while its years exist, else the last `count` years. */
export function yearWindow(years: readonly number[], chosen: YearSpan | null, count: number): {first: number; last: number} {
    if (chosen) {
        const first = years.indexOf(chosen.from);
        const last = years.indexOf(chosen.to);
        if (first >= 0 && last >= first) return {first, last};
    }
    const last = years.length - 1;
    return {first: Math.max(0, last - count + 1), last};
}

/** The benchmarks with a bar missing in the years on screen, and the days whose prices would draw it. */
export interface BarsSyncGap {
    assetIds: number[];
    start: string;
    end: string;
}

interface BarsSyncQuestion {
    portfolio: readonly YearReturn[];
    /** The benchmarks answered: their years, or why there are none. */
    benchmarks: ReadonlyMap<number, {years: readonly YearReturn[]; reason: string | null}>;
    lit: readonly number[];
    /** Whether an asset has a source its prices can be downloaded from. */
    syncable: (assetId: number) => boolean;
    /** The years on screen. */
    span: YearSpan;
    today: string;
}

/**
 * What a sync may add to the years on screen, or null. A lit benchmark with a price source counts when it lacks the bar
 * of a year the portfolio has one for, when its bar is not whole and the portfolio's is, or when it could not be measured
 * for a reason prices or rates may cure. Whether the asset existed in those years is not known here: the note says it.
 */
export function barsSyncGap({portfolio, benchmarks, lit, syncable, span, today}: BarsSyncQuestion): BarsSyncGap | null {
    const onScreen = portfolio.filter((item) => item.year >= span.from && item.year <= span.to);
    const lacks = (assetId: number): boolean => {
        const answer = benchmarks.get(assetId);
        if (!answer) return false;
        if (answer.years.length === 0) return SYNC_MAY_HELP.has(answer.reason ?? '');
        const byYear = new Map(answer.years.map((item) => [item.year, item]));
        return onScreen.some((own) => {
            const bar = byYear.get(own.year);
            return bar === undefined || (own.complete && !bar.complete);
        });
    };
    const assetIds = lit.filter((assetId) => syncable(assetId) && lacks(assetId));
    if (assetIds.length === 0) return null;

    // Nothing to download before the portfolio: its life is where the benchmarks are measured.
    const newYear = `${span.from}-01-01`;
    const born = portfolio.find((item) => item.year === span.from && portfolio.every((other) => other.year >= item.year))?.startDate;
    const lastDay = `${span.to}-12-31`;
    return {assetIds, start: addDays(born ?? newYear, -SYNC_LEAD_DAYS), end: lastDay < today ? lastDay : today};
}
