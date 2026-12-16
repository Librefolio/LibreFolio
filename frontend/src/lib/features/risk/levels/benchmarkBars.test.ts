import {describe, expect, it} from 'vitest';
import type {RiskAnalyticResult} from '$lib/features/risk/riskStore.svelte';
import {benchmarkOrder, buildYearBars, comparisonYears, initialLit, PORTFOLIO_BARS_ID} from './benchmarkBars';

// CF-6c: the yearly bars of risk level 3. Invented figures and names.

interface Year {
    year: number;
    start: string;
    end: string;
    primary: number;
    comparison: number;
    complete: boolean;
}

function year(year: number, primary: number, comparison: number, complete = true, start = `${year - 1}-12-31`, end = `${year}-12-31`): Year {
    return {year, start, end, primary, comparison, complete};
}

function comparison(assetId: number, years: Year[]): RiskAnalyticResult {
    return {
        analytic_code: 'comparison',
        instance_id: `single-comparison-${assetId}`,
        status: 'ok',
        output: {
            kind: 'comparison',
            comparison_asset_id: assetId,
            calendar_years: years.map((item) => ({year: item.year, start_date: item.start, end_date: item.end, primary_return: item.primary, comparison_return: item.comparison, complete: item.complete})),
        },
    } as unknown as RiskAnalyticResult;
}

const CHOSEN = comparison(7, [year(2023, 0.09, 0.14), year(2024, 0.081, 0.175), year(2025, 0.054, 0.042), year(2026, 0.04, 0.015, false, '2025-12-31', '2026-12-14')]);

describe('comparisonYears', () => {
    it('reads the calendar years of a comparison that answered', () => {
        expect(comparisonYears(CHOSEN).map((item) => item.year)).toEqual([2023, 2024, 2025, 2026]);
        expect(comparisonYears(CHOSEN)[3]).toEqual({year: 2026, startDate: '2025-12-31', endDate: '2026-12-14', primaryReturn: 0.04, comparisonReturn: 0.015, complete: false});
    });

    it('has no year for a comparison that did not answer, or answered without years', () => {
        expect(comparisonYears(null)).toEqual([]);
        expect(comparisonYears({analytic_code: 'comparison', instance_id: 'x', status: 'unavailable', output: null} as unknown as RiskAnalyticResult)).toEqual([]);
        expect(comparisonYears(comparison(7, []))).toEqual([]);
    });
});

describe('buildYearBars', () => {
    it('draws the portfolio and the chosen benchmark from the one comparison of the Difference', () => {
        const bars = buildYearBars(CHOSEN, new Map(), {portfolio: true, benchmarkIds: [7]});

        expect(bars?.years).toEqual([2023, 2024, 2025, 2026]);
        expect(bars?.series.map((series) => series.id)).toEqual([PORTFOLIO_BARS_ID, 'benchmark-7']);
        expect(bars?.series[0].values).toEqual([0.09, 0.081, 0.054, 0.04]);
        expect(bars?.series[1].values).toEqual([0.14, 0.175, 0.042, 0.015]);
        expect(bars?.series[1].assetId).toBe(7);
    });

    it('draws another benchmark from its own request, and leaves a year it does not cover empty', () => {
        const late = comparison(9, [year(2025, 0.05, 0.019, false, '2025-03-03', '2025-12-31'), year(2026, 0.041, 0.031, false, '2025-12-31', '2026-12-14')]);

        const bars = buildYearBars(CHOSEN, new Map([[9, late]]), {portfolio: true, benchmarkIds: [7, 9]});

        expect(bars?.series.map((series) => series.id)).toEqual([PORTFOLIO_BARS_ID, 'benchmark-7', 'benchmark-9']);
        expect(bars?.series[2].values).toEqual([null, null, 0.019, 0.031]);
        expect(bars?.series[2].spans[2]).toMatchObject({startDate: '2025-03-03', complete: false});
    });

    it('stars a year when any bar drawn in it does not cover the whole year', () => {
        const late = comparison(9, [year(2025, 0.05, 0.019, false, '2025-03-03', '2025-12-31'), year(2026, 0.041, 0.031, false, '2025-12-31', '2026-12-14')]);

        expect(buildYearBars(CHOSEN, new Map([[9, late]]), {portfolio: true, benchmarkIds: [7, 9]})?.incomplete).toEqual([false, false, true, true]);
        // Hidden, the late benchmark no longer stars 2025: only what is drawn counts.
        expect(buildYearBars(CHOSEN, new Map([[9, late]]), {portfolio: true, benchmarkIds: [7]})?.incomplete).toEqual([false, false, false, true]);
    });

    it('leaves out a benchmark still being asked, or one the engine could not measure', () => {
        const refused = {analytic_code: 'comparison', instance_id: 'x', status: 'unavailable', output: null} as unknown as RiskAnalyticResult;

        const bars = buildYearBars(CHOSEN, new Map<number, RiskAnalyticResult | null>([[9, refused]]), {portfolio: true, benchmarkIds: [7, 9, 11]});

        expect(bars?.series.map((series) => series.id)).toEqual([PORTFOLIO_BARS_ID, 'benchmark-7']);
    });

    it('hides the portfolio when its badge is off, and draws nothing without the chosen comparison', () => {
        expect(buildYearBars(CHOSEN, new Map(), {portfolio: false, benchmarkIds: [7]})?.series.map((series) => series.id)).toEqual(['benchmark-7']);
        expect(buildYearBars(null, new Map(), {portfolio: true, benchmarkIds: [7]})).toBeNull();
        expect(buildYearBars(comparison(7, []), new Map(), {portfolio: true, benchmarkIds: [7]})).toBeNull();
    });
});

describe('benchmarkOrder and initialLit', () => {
    const flagged = [
        {id: 9, name: 'Bond Index EUR'},
        {id: 7, name: 'World Equity Index'},
        {id: 11, name: 'Gold Spot'},
        {id: 12, name: 'Emerging Index'},
    ];

    it('puts the chosen benchmark first and lists every flagged one once', () => {
        expect(benchmarkOrder(7, flagged, 'World Equity Index').map((item) => item.id)).toEqual([7, 9, 11, 12]);
    });

    it('keeps a chosen benchmark that is not flagged, first', () => {
        expect(benchmarkOrder(3, flagged, 'A Held Fund').map((item) => item.id)).toEqual([3, 9, 7, 11, 12]);
        expect(benchmarkOrder(null, flagged, null).map((item) => item.id)).toEqual([9, 7, 11, 12]);
    });

    it('lights the first three', () => {
        expect(initialLit(benchmarkOrder(7, flagged, 'World Equity Index'))).toEqual([7, 9, 11]);
        expect(initialLit([{id: 7, name: 'World Equity Index'}])).toEqual([7]);
    });
});
