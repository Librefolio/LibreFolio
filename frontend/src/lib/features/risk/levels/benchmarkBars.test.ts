/**
 * The model of the yearly bars over the whole life of the portfolio (TJ-F7). Invented figures.
 *
 * The server says each series year by year (`yearly_returns`): the portfolio's years, and each benchmark's own. The
 * axis is the portfolio's, first year to last and without holes; a year a series has no answer for has no bar, never a
 * zero; the axis star speaks of the portfolio only (B34). The window the chart opens on is a count of years that fit its
 * width.
 */
import {describe, expect, it} from 'vitest';
import {itemsThatFit} from '$lib/components/charts/itemsThatFit';
import {buildYearBars, openingYears, parseYears, yearWindow, type YearReturn} from './benchmarkBars';

const year = (value: number, periodReturn: number, complete = true): YearReturn => ({year: value, startDate: `${value}-01-01`, endDate: `${value}-12-31`, periodReturn, complete});

/** No portfolio bar in 2023 (no value the whole year); 2022 entered late, 2025 not over. */
const PORTFOLIO = [year(2022, 0.03, false), year(2024, -0.02), year(2025, 0.11, false)];
const BENCHMARKS = new Map([
    [7, [year(2022, 0.05, false), year(2023, 0.2), year(2024, 0.07), year(2025, 0.01, false)]],
    [9, [year(2024, 0.04, false)]],
]);

describe('parseYears', () => {
    it('reads the server’s years and leaves out a malformed one', () => {
        const raw = [{year: 2024, start_date: '2024-01-02', end_date: '2024-12-31', period_return: 0.1, complete: true}, {year: 2025, start_date: '2025-01-01', end_date: '2025-06-30', period_return: null, complete: false}, 'nonsense'];
        expect(parseYears(raw)).toEqual([{year: 2024, startDate: '2024-01-02', endDate: '2024-12-31', periodReturn: 0.1, complete: true}]);
        expect(parseYears(undefined)).toEqual([]);
    });
});

describe('buildYearBars', () => {
    it('draws one axis from the portfolio’s first year to its last, with no bar where a series has no answer', () => {
        const model = buildYearBars(PORTFOLIO, BENCHMARKS, {portfolio: true, benchmarkIds: [7, 9]});

        expect(model?.years).toEqual([2022, 2023, 2024, 2025]);
        expect(model?.series.map((series) => [series.id, series.assetId, series.values])).toEqual([
            ['portfolio', null, [0.03, null, -0.02, 0.11]],
            ['benchmark-7', 7, [0.05, 0.2, 0.07, 0.01]],
            ['benchmark-9', 9, [null, null, 0.04, null]],
        ]);
    });

    it('stars a year on the axis only for the portfolio’s partial years', () => {
        const model = buildYearBars(PORTFOLIO, BENCHMARKS, {portfolio: true, benchmarkIds: [7, 9]});

        expect(model?.incomplete, '2024 is partial for one benchmark only').toEqual([true, false, false, true]);
    });

    it('keeps the portfolio’s axis and stars with its bars hidden, and a benchmark never asked has no series', () => {
        const model = buildYearBars(PORTFOLIO, BENCHMARKS, {portfolio: false, benchmarkIds: [9, 11]});

        expect(model?.years).toEqual([2022, 2023, 2024, 2025]);
        expect(model?.incomplete).toEqual([true, false, false, true]);
        expect(model?.series.map((series) => series.id)).toEqual(['benchmark-9']);
    });

    it('draws nothing without the portfolio’s years', () => {
        expect(buildYearBars([], BENCHMARKS, {portfolio: true, benchmarkIds: [7]})).toBeNull();
    });
});

describe('the window the chart opens on', () => {
    it('counts the items that fit a width, never less than the minimum', () => {
        expect(itemsThatFit(640, 64, 3)).toBe(10);
        expect(itemsThatFit(100, 64, 3)).toBe(3);
        expect(itemsThatFit(0, 64, 3)).toBe(3);
    });

    it('takes a group of bars 12 px each and 16 px between groups: phone, tablet and wide screen', () => {
        expect([340, 700, 1150].map((width) => openingYears(width, 4))).toEqual([5, 10, 17]);
        expect([340, 700, 1150].map((width) => openingYears(width, 1))).toEqual([12, 25, 41]);
    });

    it('opens on the last years, and keeps the reader’s window while its years exist', () => {
        const years = [2019, 2020, 2021, 2022, 2023, 2024, 2025];

        expect(yearWindow(years, null, 3)).toEqual({first: 4, last: 6});
        expect(yearWindow(years, null, 20)).toEqual({first: 0, last: 6});
        expect(yearWindow(years, {from: 2020, to: 2022}, 3)).toEqual({first: 1, last: 3});
        expect(yearWindow(years, {from: 2010, to: 2011}, 3), 'years the axis no longer has').toEqual({first: 4, last: 6});
    });
});
