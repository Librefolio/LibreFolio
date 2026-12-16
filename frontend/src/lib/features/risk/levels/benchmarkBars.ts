/**
 * CF-6c: the yearly bars of risk level 3 — the portfolio's return in each calendar year beside the benchmarks'.
 *
 * Every number is the engine's: each `comparison` answer carries its pairs year by year (`calendar_years`), the
 * portfolio and the benchmark compounded on the same days. This module only arranges them for the chart.
 *
 * The portfolio's bars come from the comparison of the benchmark chosen above the table, the very pairs of the
 * «Difference»: compounded, they give it back, and they do not move when a badge is toggled. Each other benchmark
 * comes from a request of its own, so a short history narrows only its own bars (the joint calendar of one request
 * would narrow everyone's).
 */
import type {RiskAnalyticResult} from '$lib/features/risk/riskStore.svelte';
import {comparedAssetId, finite, isoDay, okOutput, record} from './levelHelpers';

export const PORTFOLIO_BARS_ID = 'portfolio';

/** How many benchmarks are lit when the chart first opens (the plan: «accesi i primi tre»). */
export const INITIAL_LIT = 3;

export interface ComparisonYear {
    year: number;
    startDate: string;
    endDate: string;
    primaryReturn: number;
    comparisonReturn: number;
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
    spans: (ComparisonYear | null)[];
}

export interface YearBarsModel {
    years: number[];
    /** Per year: some bar drawn in it does not cover the whole year (the axis label takes «*»). */
    incomplete: boolean[];
    series: YearBarSeries[];
}

/** The calendar years of a comparison that answered; none for one that did not, or answered without them. */
export function comparisonYears(result: RiskAnalyticResult | null | undefined): ComparisonYear[] {
    const output = okOutput(result ?? null);
    const raw = output?.calendar_years;
    if (!Array.isArray(raw)) return [];
    const years: ComparisonYear[] = [];
    for (const entry of raw) {
        const item = record(entry);
        const year = finite(item.year);
        const startDate = isoDay(item.start_date);
        const endDate = isoDay(item.end_date);
        const primaryReturn = finite(item.primary_return);
        const comparisonReturn = finite(item.comparison_return);
        if (year === null || startDate === null || endDate === null || primaryReturn === null || comparisonReturn === null || typeof item.complete !== 'boolean') continue;
        years.push({year, startDate, endDate, primaryReturn, comparisonReturn, complete: item.complete});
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
 * The chart's model, or null when the chosen comparison has no years to draw.
 *
 * `others` holds the answers of the other benchmarks' requests; a benchmark still being asked, or one the engine
 * could not measure over the period, has no bars and is left out. A year is starred when any bar drawn in it is not
 * a whole calendar year: the hidden series do not count.
 */
export function buildYearBars(chosen: RiskAnalyticResult | null, others: ReadonlyMap<number, RiskAnalyticResult | null | undefined>, shown: {portfolio: boolean; benchmarkIds: readonly number[]}): YearBarsModel | null {
    const chosenYears = comparisonYears(chosen);
    if (chosenYears.length === 0) return null;
    const chosenId = comparedAssetId(chosen);
    const drawn: {id: string; assetId: number | null; byYear: Map<number, ComparisonYear>; pick: (year: ComparisonYear) => number}[] = [];
    if (shown.portfolio) drawn.push({id: PORTFOLIO_BARS_ID, assetId: null, byYear: new Map(chosenYears.map((item) => [item.year, item])), pick: (item) => item.primaryReturn});
    for (const assetId of shown.benchmarkIds) {
        const years = assetId === chosenId ? chosenYears : comparisonYears(others.get(assetId));
        if (years.length === 0) continue;
        drawn.push({id: benchmarkBarsId(assetId), assetId, byYear: new Map(years.map((item) => [item.year, item])), pick: (item) => item.comparisonReturn});
    }
    const years = [...new Set([...chosenYears.map((item) => item.year), ...drawn.flatMap((series) => [...series.byYear.keys()])])].sort((left, right) => left - right);
    const series = drawn.map((entry) => {
        const spans = years.map((year) => entry.byYear.get(year) ?? null);
        return {id: entry.id, assetId: entry.assetId, values: spans.map((span) => (span ? entry.pick(span) : null)), spans};
    });
    const incomplete = years.map((_, index) => series.some((entry) => entry.spans[index] !== null && entry.spans[index]?.complete === false));
    return {years, incomplete, series};
}
