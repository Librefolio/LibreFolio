/**
 * L3 over time (release 1.5, Trajectory, TJ-F3): what the table and the moving chart read off the joined tracks at one
 * instant, and which window the section opens with. Three Fridays, two assets, a benchmark nobody holds and the
 * portfolio; every figure is invented.
 */
import {describe, expect, it} from 'vitest';

import {pointIdOf, rowIdOf} from '$lib/features/risk/riskReturnLevel';
import type {TrajectoryPoint, TrajectoryTracks} from '$lib/features/risk/trajectoryLayers';

import {absenceAt, buildL3TrajectoryRows, buildL3Trajectory, defaultWindow, fallbackWindow, instantIndex, isAllowedWindow, outsideAt, pointsAt, windowDaysOf, windowStart, type L3TrajectoryInput} from './l3Trajectory';

const [MARCH_6, MARCH_13, MARCH_20] = ['2026-03-06', '2026-03-13', '2026-03-20'];

const at = (x: number, extra: Partial<TrajectoryPoint> = {}): TrajectoryPoint => ({x, y: x / 2, x_err: 0.01, y_err: 0.1, window_return: x / 4, ...extra});

const TRACKS: TrajectoryTracks = {
    windowDays: 91,
    stepWeeks: 1,
    calendarId: 'calendar-1',
    instants: [MARCH_6, MARCH_13, MARCH_20],
    subjects: {
        'asset:1': {
            assetId: 1,
            label: 'World shares',
            role: 'asset',
            absent: [],
            points: {
                [MARCH_6]: at(0.1, {sharpe: 0.1, sortino: 0.2, beta: 0.9, correlation: 0.8, line: {riskFreeRate: 0.02, slope: 0.3}}),
                [MARCH_13]: at(0.11, {sharpe: 0.3, sortino: null, beta: null, correlation: null}),
                [MARCH_20]: at(0.12, {sharpe: 0.5, sortino: 0.6, beta: 1.1, correlation: 0.7}),
            },
        },
        // Younger than the window on the first Friday.
        'asset:2': {assetId: 2, label: 'Young fund', role: 'asset', absent: [{reason: 'no_full_window', first: MARCH_6, last: MARCH_6}], points: {[MARCH_13]: at(0.21), [MARCH_20]: at(0.22)}},
        'asset:9': {assetId: 9, label: 'World index', role: 'benchmark', absent: [], points: {[MARCH_6]: at(0.15), [MARCH_13]: at(0.16), [MARCH_20]: at(0.17)}},
    },
    portfolio: {
        firstDay: '2025-11-03',
        appearsOn: MARCH_13,
        longestWindowDays: 91,
        absent: [{reason: 'no_full_window', first: MARCH_6, last: MARCH_6}],
        points: {[MARCH_13]: at(0.08, {sharpe: 0.9, sortino: 1.1, beta: 0.7, correlation: 0.6, line: {riskFreeRate: 0.02, slope: 0.4}}), [MARCH_20]: at(0.09, {sharpe: 0.95, sortino: 1.2, beta: 0.75, correlation: 0.65})},
        holdings: {
            'asset:1': {assetId: 1, label: 'World shares', weights: {[MARCH_6]: 0.6, [MARCH_13]: 0.55, [MARCH_20]: 0.5}, unvalued: []},
            // Not held on the first Friday, held without a value on the second, at one broker without a value on the third.
            'asset:2': {assetId: 2, label: 'Young fund', weights: {[MARCH_20]: 0.2}, unvalued: [MARCH_13, MARCH_20]},
            // Held, never priced: no track of its own.
            'asset:3': {assetId: 3, label: 'Private note', weights: {[MARCH_13]: 0.1, [MARCH_20]: 0.1}, unvalued: []},
        },
        cash: {[MARCH_6]: 0.4, [MARCH_13]: 0.35, [MARCH_20]: null},
        sold: {[MARCH_6]: 0, [MARCH_13]: 0.3, [MARCH_20]: null},
    },
};

const NAMES = {1: 'World shares ETF', 3: 'Private note'};

function input(changes: Partial<L3TrajectoryInput> = {}): L3TrajectoryInput {
    return {
        tracks: TRACKS,
        instant: MARCH_20,
        benchmarkId: 9,
        assetNames: NAMES,
        portfolioLabel: 'Portfolio',
        benchmarkLabel: 'Bench',
        texts: {
            notHeld: (day) => `not held ${day}`,
            weightUnknown: (day) => `unknown ${day}`,
            absent: (name, reason, appearsOn) => `${name} ${reason} ${appearsOn ?? 'never'}`,
        },
        ...changes,
    };
}

const byId = (rows: ReturnType<typeof buildL3TrajectoryRows>) => new Map(rows.map((row) => [rowIdOf(row), row]));

describe('buildL3TrajectoryRows', () => {
    it('gives one row per subject and holding, the same set at every instant, references first', () => {
        const ids = (instant: string) => buildL3TrajectoryRows(input({instant})).map(rowIdOf);

        expect(ids(MARCH_6)).toEqual(ids(MARCH_20));
        expect(ids(MARCH_20)).toEqual(['ref-portfolio', 'ref-9', '1', '2', '3']);
        expect(buildL3TrajectoryRows(input()).map(pointIdOf)).toEqual(['portfolio', 'benchmark', 'asset-1', 'asset-2', 'asset-3']);
    });

    it('writes the figures of the instant, as published', () => {
        const rows = byId(buildL3TrajectoryRows(input({instant: MARCH_13})));

        expect(rows.get('1')).toMatchObject({name: 'World shares ETF', weight: 0.55, volatility: 0.11, expectedReturn: 0.055, sharpe: 0.3, sortino: null, beta: null, correlation: null});
        expect(rows.get('ref-portfolio')).toMatchObject({name: 'Portfolio', role: 'portfolio', added: true, weight: 1, volatility: 0.08, sharpe: 0.9, sortino: 1.1, beta: 0.7, correlation: 0.6});
        expect(rows.get('ref-9')).toMatchObject({name: 'World index', role: 'benchmark', added: true, isReference: true, weight: null, volatility: 0.16});
    });

    it('takes a held benchmark as the holding it is', () => {
        const rows = buildL3TrajectoryRows(input({benchmarkId: 1, tracks: {...TRACKS, subjects: {'asset:1': TRACKS.subjects['asset:1']}}}));
        const held = rows.find((row) => row.assetId === 1);

        expect(held).toMatchObject({role: 'benchmark', isReference: true, weight: 0.5});
        expect(held?.added).toBeUndefined();
        expect(held && pointIdOf(held)).toBe('asset-1');
    });

    it('blanks every measure of a subject absent that day, and says why; its weight stays a fact', () => {
        const rows = byId(buildL3TrajectoryRows(input({instant: MARCH_6})));

        expect(rows.get('2')).toMatchObject({blank: `Young fund no_full_window ${MARCH_13}`, volatility: null, expectedReturn: null});
        expect(rows.get('ref-portfolio')).toMatchObject({blank: `Portfolio no_full_window ${MARCH_13}`, weight: 1});
        expect(rows.get('1')?.blank).toBeUndefined();
    });

    it('tells a weight apart: held, not held, held without a value', () => {
        const first = byId(buildL3TrajectoryRows(input({instant: MARCH_6})));
        const second = byId(buildL3TrajectoryRows(input({instant: MARCH_13})));
        const third = byId(buildL3TrajectoryRows(input({instant: MARCH_20})));

        expect(first.get('2')).toMatchObject({weight: null, notHeld: `not held ${MARCH_6}`});
        expect(second.get('2')).toMatchObject({weight: null, weightUnknown: `unknown ${MARCH_13}`});
        expect(second.get('2')?.notHeld).toBeUndefined();
        expect(third.get('2')).toMatchObject({weight: 0.2});
        expect(third.get('2')?.weightUnknown).toBeUndefined();
    });

    it('lists a holding that was never priced, with no measure', () => {
        const row = byId(buildL3TrajectoryRows(input())).get('3');

        expect(row).toMatchObject({name: 'Private note', weight: 0.1, volatility: null, expectedReturn: null});
        expect(row?.blank).toBeUndefined();
    });

    it('leaves the weights uncalculated, and draws no portfolio row, while the portfolio layer is missing', () => {
        const {portfolio: _portfolio, ...without} = TRACKS;
        const rows = buildL3TrajectoryRows(input({tracks: without}));

        expect(rows.map(rowIdOf)).toEqual(['ref-9', '1', '2']);
        expect(byId(rows).get('1')?.weight).toBeUndefined();
    });

    it('writes what an asset did against the benchmark, the three figures of the lab’s columns', () => {
        const compared = {...TRACKS.subjects['asset:1'], points: {[MARCH_6]: at(0.1, {active_return: 0.01, tracking_error: 0.04, information_ratio: 0.25}), [MARCH_20]: at(0.12, {active_return: -0.02, tracking_error: 0.05, information_ratio: null})}};
        const row = byId(buildL3TrajectoryRows(input({instant: MARCH_20, sortInstant: MARCH_6, tracks: {...TRACKS, subjects: {'asset:1': compared}}}))).get('1');

        expect(row).toMatchObject({activeReturn: -0.02, trackingError: 0.05, informationRatio: null});
        expect(row?.sortBy).toMatchObject({activeReturn: 0.01, trackingError: 0.04, informationRatio: 0.25});
    });

    it('keeps the order of a selection, with a row for every selected asset and none for one no longer selected', () => {
        const {portfolio: _portfolio, ...without} = TRACKS;
        // 5 is selected and in no track; 1 is in the tracks still on screen and no longer selected.
        const rows = buildL3TrajectoryRows(input({tracks: without, order: [2, 5], assetNames: {5: 'Unquoted note'}}));

        expect(rows.map(rowIdOf)).toEqual(['ref-9', '2', '5']);
        expect(rows[2]).toMatchObject({name: 'Unquoted note', volatility: null, expectedReturn: null});
        expect(buildL3Trajectory({tracks: without, order: [2, 5], benchmarkId: 9, assetNames: {}, portfolioLabel: 'Portfolio', benchmarkLabel: 'Bench'}).subjects.map((subject) => subject.id)).toEqual(['benchmark', 'asset-2']);
    });

    it('sorts by the figures of another instant when one is given, and shows the current ones', () => {
        const row = byId(buildL3TrajectoryRows(input({instant: MARCH_20, sortInstant: MARCH_6}))).get('1');

        expect(row?.volatility).toBe(0.12);
        expect(row?.sortBy).toMatchObject({volatility: 0.1, sharpe: 0.1, weight: 0.6});
    });

    it('stamps each row with its instant: a figure of another day is a jump, never a tween', () => {
        const stamp = (instant: string) => byId(buildL3TrajectoryRows(input({instant}))).get('1')?.stamp;

        expect(stamp(MARCH_6)).not.toBe(stamp(MARCH_13));
    });
});

describe('buildL3Trajectory', () => {
    const view = () => buildL3Trajectory(input());
    const subject = (id: string) => view().subjects.find((candidate) => candidate.id === id);

    it('draws every subject under its row id, on the tracks instants', () => {
        expect(view().dates).toEqual(TRACKS.instants);
        expect(view().subjects.map((candidate) => [candidate.id, candidate.role])).toEqual([
            ['portfolio', 'portfolio'],
            ['benchmark', 'benchmark'],
            ['asset-1', 'asset'],
            ['asset-2', 'asset'],
        ]);
    });

    // B26: on a phone the benchmark's dot says «Benchmark», not «iShares Core MSCI World…». The chart reads it when narrow.
    it('gives the benchmark a short name for a narrow chart, and nobody else', () => {
        expect(view().subjects.map((candidate) => [candidate.id, candidate.name, candidate.shortName])).toEqual([
            ['portfolio', 'Portfolio', undefined],
            ['benchmark', 'World index', 'Bench'],
            ['asset-1', 'World shares ETF', undefined],
            ['asset-2', 'Young fund', undefined],
        ]);
    });

    it('gives it to a benchmark that is also a holding, unless its own name is no longer than that', () => {
        const held = (name: string) => buildL3Trajectory(input({benchmarkId: 1, assetNames: {1: name}})).subjects.find((candidate) => candidate.id === 'asset-1');

        expect(held('World shares ETF')).toMatchObject({role: 'benchmark', shortName: 'Bench'});
        expect(held('SPY')).not.toHaveProperty('shortName');
        expect(held('World')).not.toHaveProperty('shortName');
    });

    it('gives each sample the measures of its instant, the line only where published', () => {
        expect(subject('asset-1')?.samples[MARCH_6]).toEqual({volatility: 0.1, annualReturn: 0.05, volatilityError: 0.01, annualReturnError: 0.1, windowReturn: 0.025, weight: 0.6, line: {riskFreeRate: 0.02, slope: 0.3}});
        expect(subject('asset-1')?.samples[MARCH_13]).not.toHaveProperty('line');
        expect(subject('asset-2')?.samples[MARCH_6]).toBeUndefined();
    });

    // S20: a short is in the portfolio. Its negative weight is a weight, never read as «not held» (SH-5).
    it('reads a negative weight as held: an asset sold short is not «not held»', () => {
        const holdings = {...TRACKS.portfolio!.holdings, 'asset:1': {assetId: 1, label: 'World shares', weights: {[MARCH_20]: -0.125}, unvalued: []}};
        const row = byId(buildL3TrajectoryRows(input({tracks: {...TRACKS, portfolio: {...TRACKS.portfolio!, holdings}}}))).get('1');

        expect(row).toMatchObject({weight: -0.125});
        expect(row?.notHeld).toBeUndefined();
        expect(row?.weightUnknown).toBeUndefined();
    });

    it('says whether an asset was held: a share, not held (null), or held without a value (no weight)', () => {
        const samples = subject('asset-2')?.samples;

        expect(samples?.[MARCH_13].weight).toBeUndefined();
        expect(samples?.[MARCH_20].weight).toBe(0.2);
        expect(subject('benchmark')?.samples[MARCH_20].weight).toBeNull();
    });

    it('gives the points of one instant, for the notes under the chart', () => {
        const points = pointsAt(view(), MARCH_13);

        expect(points.map((point) => point.id)).toEqual(['portfolio', 'benchmark', 'asset-1', 'asset-2']);
        expect(points[0]).toMatchObject({role: 'portfolio', volatility: 0.08, line: {riskFreeRate: 0.02, slope: 0.4}});
    });
});

describe('what the instant leaves out', () => {
    it('says cash and assets since sold, and nothing where the portfolio was worth nothing', () => {
        expect(outsideAt(TRACKS, MARCH_13)).toEqual({cash: 0.35, sold: 0.3, unpriced: null});
        expect(outsideAt(TRACKS, MARCH_20)).toEqual({cash: null, sold: null, unpriced: null});
        expect(outsideAt({...TRACKS, portfolio: undefined}, MARCH_13)).toBeNull();
    });

    it('finds the stretch a day is absent in', () => {
        const absent = [
            {reason: 'no_full_window' as const, first: MARCH_6, last: MARCH_13},
            {reason: 'total_loss' as const, first: MARCH_20, last: MARCH_20},
        ];

        expect(absenceAt(absent, MARCH_13)?.reason).toBe('no_full_window');
        expect(absenceAt(absent, MARCH_20)?.reason).toBe('total_loss');
        expect(absenceAt([], MARCH_20)).toBeNull();
    });
});

describe('the time bar position', () => {
    it.each<[string, string | null, number]>([
        ['no date: the last instant', null, 2],
        ['a date on an instant', MARCH_13, 1],
        ['a date between two: the nearest', '2026-03-12', 1],
        ['a date before the first', '2026-01-01', 0],
        ['a date after the last', '2026-04-01', 2],
    ])('keeps %s', (_case, date, index) => {
        expect(instantIndex(TRACKS.instants, date)).toBe(index);
    });

    it('starts the window that many calendar days before the instant', () => {
        expect(windowStart(MARCH_20, 91)).toBe('2025-12-19');
    });
});

describe('the window', () => {
    it.each<[string, number, 'period' | '1y']>([
        ['a short period', 40, 'period'],
        ['a year', 366, 'period'],
        ['a longer one', 367, '1y'],
    ])('opens %s on %s', (_case, periodDays, preset) => {
        expect(defaultWindow(periodDays)).toEqual({kind: 'preset', preset});
    });

    it('asks «Periodo» with no number of days', () => {
        expect(windowDaysOf({kind: 'preset', preset: 'period'})).toBeNull();
        expect(windowDaysOf({kind: 'preset', preset: '3m'})).toBe(91);
        expect(windowDaysOf({kind: 'preset', preset: '6m'})).toBe(182);
        expect(windowDaysOf({kind: 'preset', preset: '1y'})).toBe(365);
    });

    it.each<[number, 'weeks' | 'months' | 'years', number, boolean]>([
        [13, 'weeks', 91, true],
        [12, 'weeks', 84, false],
        [3, 'months', 91, true],
        [2, 'months', 60, false],
        [18, 'months', 547, true],
        [3, 'years', 1095, true],
        [4, 'years', 1460, false],
    ])('counts a custom %i %s as %i days, allowed: %s', (amount, unit, days, allowed) => {
        expect(windowDaysOf({kind: 'custom', amount, unit})).toBe(days);
        expect(isAllowedWindow(amount, unit)).toBe(allowed);
    });

    it.each<[string, number | null, number, string | null]>([
        ['the portfolio fills it', 400, 365, null],
        ['it is too young for a year', 200, 365, '6m'],
        ['it fills only three months', 120, 365, '3m'],
        ['it fills nothing', null, 365, null],
        ['the period is longer than it', 100, 300, '3m'],
    ])('when %s, falls back to %s', (_case, longest, answered, preset) => {
        expect(fallbackWindow(longest, answered)).toEqual(preset === null ? null : {kind: 'preset', preset});
    });
});
