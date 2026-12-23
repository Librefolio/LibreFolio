/**
 * scatterTrajectory — where everything of the moving risk/return chart is, at one position of the time bar.
 *
 * The tracks are made up: weekly instants, round numbers. One block per piece the chart draws.
 */
import {describe, expect, it} from 'vitest';
import {drawnAt, GHOST_DAYS, isHeld, lineAt, monthStops, nearestInstant, pathPieces, pieceStyle, placeNames, positionDaysBefore, quadrantCentreAt, sampleAt, splitPath, trajectoryAxes, type Trajectory, type TrajectorySample, type TrajectorySubject} from './scatterTrajectory';

/** `count` Fridays from 02/01/2026. */
function fridays(count: number): string[] {
    return Array.from({length: count}, (_, index) => new Date(Date.UTC(2026, 0, 2 + 7 * index)).toISOString().slice(0, 10));
}

const DATES = fridays(20);
const RATE = 0.02;

/** A sample on a straight walk: the slope is deliberately NOT (return − rate) ÷ volatility, so that a test can tell them apart. */
function sample(volatility: number, annualReturn: number, extra: Partial<TrajectorySample> = {}): TrajectorySample {
    return {volatility, annualReturn, line: {riskFreeRate: RATE, slope: 0.5}, ...extra};
}

function subject(id: string, role: TrajectorySubject['role'], at: (index: number) => TrajectorySample | null, dates: readonly string[] = DATES): TrajectorySubject {
    const samples: Record<string, TrajectorySample> = {};
    dates.forEach((date, index) => {
        const value = at(index);
        if (value) samples[date] = value;
    });
    return {id, name: id, role, samples};
}

const portfolio = subject('portfolio', 'portfolio', (i) => sample(0.1 + i * 0.001, 0.05 + i * 0.002, {line: {riskFreeRate: RATE, slope: 0.1 + i * 0.01}}));
const benchmark = subject('bench', 'benchmark', (i) => sample(0.15, 0.08 - i * 0.001, {line: {riskFreeRate: RATE, slope: 1 + i * 0.1}}));
const young = subject('young', 'asset', (i) => (i < 8 ? null : sample(0.3, 0.2, {weight: 0.25})));
const trajectory: Trajectory = {dates: DATES, subjects: [portfolio, benchmark, young]};

describe('the instant under the head', () => {
    it('is the published instant nearest to the position, inside the list', () => {
        expect(nearestInstant(DATES, 3.4)).toBe(3);
        expect(nearestInstant(DATES, 3.6)).toBe(4);
        expect(nearestInstant(DATES, 40)).toBe(19);
        expect(nearestInstant(DATES, -2)).toBe(0);
    });

    it('has no sample for a subject that has no window that day', () => {
        expect(sampleAt(young, DATES[7])).toBeNull();
        expect(sampleAt(young, DATES[8])?.volatility).toBe(0.3);
    });

    it('does not place a sample whose coordinates are not numbers', () => {
        const broken = subject('broken', 'asset', () => sample(Number.NaN, 0.1));
        expect(sampleAt(broken, DATES[0])).toBeNull();
    });
});

describe('between two instants (the drawing only)', () => {
    const walker = subject('walker', 'asset', (i) => sample(0.1 + i * 0.1, 0.2 - i * 0.1, {weight: 0.1 * (i + 1), line: {riskFreeRate: RATE, slope: i}, volatilityError: 0.01 * (i + 1), annualReturnError: 0.1 * (i + 1)}));

    it('is the published sample on an instant', () => {
        expect(drawnAt(walker, DATES, 2)).toMatchObject({volatility: 0.30000000000000004, weight: 0.30000000000000004, line: {riskFreeRate: RATE, slope: 2}});
    });

    it('mixes position, size, uncertainty and slope of the two neighbours', () => {
        const mixed = drawnAt(walker, DATES, 2.25);
        expect(mixed?.volatility).toBeCloseTo(0.325, 10);
        expect(mixed?.annualReturn).toBeCloseTo(-0.025, 10);
        expect(mixed?.weight).toBeCloseTo(0.325, 10);
        expect(mixed?.volatilityError).toBeCloseTo(0.0325, 10);
        expect(mixed?.annualReturnError).toBeCloseTo(0.325, 10);
        expect(mixed?.line?.slope).toBeCloseTo(2.25, 10);
    });

    it('appears half-way towards its first instant', () => {
        expect(drawnAt(young, DATES, 7.4)).toBeNull();
        expect(drawnAt(young, DATES, 7.6)).toMatchObject({volatility: 0.3, annualReturn: 0.2});
    });

    it('stays on its last sample until the instant where it is missing', () => {
        const gone = subject('gone', 'asset', (i) => (i > 3 ? null : sample(0.1 * (i + 1), 0.1)));
        expect(drawnAt(gone, DATES, 3.9)?.volatility).toBeCloseTo(0.4, 10);
        expect(drawnAt(gone, DATES, 4)).toBeNull();
    });

    it('takes the weight of the nearer instant when one of the two days it was not held', () => {
        const sold = subject('sold', 'asset', (i) => sample(0.2, 0.1, {weight: i < 5 ? 0.4 : null}));
        expect(drawnAt(sold, DATES, 4.3)?.weight).toBe(0.4);
        expect(drawnAt(sold, DATES, 4.7)?.weight).toBeNull();
    });

    it('keeps «no weights at all» apart from «not held»', () => {
        const lab = subject('lab', 'asset', () => sample(0.2, 0.1));
        expect(drawnAt(lab, DATES, 1.5)?.weight).toBeUndefined();
        expect(isHeld('asset', undefined)).toBe(true);
        expect(isHeld('asset', null)).toBe(false);
        expect(isHeld('asset', 0)).toBe(false);
        expect(isHeld('asset', 0.2)).toBe(true);
        expect(isHeld('benchmark', null)).toBe(true);
    });

    it('counts a short position, a negative weight, as held, and its dust as not held', () => {
        expect(isHeld('asset', -0.2)).toBe(true);
        expect(isHeld('asset', -0.0005)).toBe(false);
    });
});

describe('the axes, fixed for the whole window', () => {
    it('hold every subject at every instant, start at zero volatility and include the 0 % line and the rate', () => {
        const axes = trajectoryAxes(trajectory)!;
        expect(axes.x0).toBe(0);
        expect(axes.x1).toBeGreaterThanOrEqual(0.3 * 1.06);
        expect(axes.y0).toBeLessThanOrEqual(0);
        expect(axes.y1).toBeGreaterThan(0.2);
    });

    it('leave no dot outside, at any position', () => {
        const axes = trajectoryAxes(trajectory)!;
        for (let position = 0; position <= DATES.length - 1; position += 0.13) {
            for (const one of trajectory.subjects) {
                const drawn = drawnAt(one, DATES, position);
                if (!drawn) continue;
                expect(drawn.volatility).toBeLessThanOrEqual(axes.x1);
                expect(drawn.annualReturn).toBeGreaterThanOrEqual(axes.y0);
                expect(drawn.annualReturn).toBeLessThanOrEqual(axes.y1);
            }
        }
    });

    it('go below zero when a return or the rate does', () => {
        const losing = subject('losing', 'asset', () => sample(0.2, -0.3, {line: {riskFreeRate: -0.005, slope: -1}}));
        expect(trajectoryAxes({dates: DATES, subjects: [losing]})!.y0).toBeLessThanOrEqual(-0.3);
    });

    it('are absent when there is nothing to place', () => {
        expect(trajectoryAxes({dates: DATES, subjects: [subject('empty', 'asset', () => null)]})).toBeNull();
    });
});

describe('the quadrants’ centre', () => {
    it('follows the benchmark, or the portfolio, of the instant', () => {
        expect(quadrantCentreAt(trajectory, 'benchmark', 4)).toMatchObject({volatility: 0.15, annualReturn: 0.076});
        expect(quadrantCentreAt(trajectory, 'portfolio', 4)?.annualReturn).toBeCloseTo(0.058, 10);
    });

    it('stays on today’s benchmark when fixed', () => {
        expect(quadrantCentreAt(trajectory, 'fixed', 2)?.annualReturn).toBeCloseTo(0.061, 10);
    });

    it('falls back on the portfolio without a benchmark, and is absent without both', () => {
        expect(quadrantCentreAt({dates: DATES, subjects: [portfolio, young]}, 'benchmark', 4)?.annualReturn).toBeCloseTo(0.058, 10);
        expect(quadrantCentreAt({dates: DATES, subjects: [young]}, 'benchmark', 9)).toBeNull();
    });
});

describe('the line from the risk-free rate', () => {
    it('is the published one of the benchmark, never worked out from the dot', () => {
        const line = lineAt(trajectory, 'benchmark', 5)!;
        expect(line).toEqual({riskFreeRate: RATE, slope: 1.5});
        const dot = drawnAt(benchmark, DATES, 5)!;
        expect((dot.annualReturn - RATE) / dot.volatility).not.toBeCloseTo(line.slope, 3);
    });

    it('is the portfolio’s when the quadrants are centred on it, or when there is no benchmark', () => {
        expect(lineAt(trajectory, 'portfolio', 5)!.slope).toBeCloseTo(0.15, 10);
        expect(lineAt({dates: DATES, subjects: [portfolio]}, 'benchmark', 5)!.slope).toBeCloseTo(0.15, 10);
    });

    it('keeps following the benchmark of the instant when the quadrants are fixed', () => {
        expect(lineAt(trajectory, 'fixed', 5)!.slope).toBeCloseTo(1.5, 10);
    });

    it('is absent for a set of assets without a benchmark, and where no slope was published', () => {
        expect(lineAt({dates: DATES, subjects: [young]}, 'benchmark', 9)).toBeNull();
        const flat = subject('flat', 'benchmark', () => ({volatility: 0, annualReturn: 0.02}));
        expect(lineAt({dates: DATES, subjects: [flat]}, 'benchmark', 3)).toBeNull();
    });

    it('has a ghost: the position three months before', () => {
        expect(GHOST_DAYS).toBe(91);
        expect(positionDaysBefore(DATES, 15, GHOST_DAYS)).toBe(2);
        expect(positionDaysBefore(DATES, 15.5, GHOST_DAYS)).toBeCloseTo(2.5, 1);
        expect(positionDaysBefore(DATES, 12, GHOST_DAYS)).toBeNull();
    });
});

describe('the path of a subject in evidence', () => {
    it('is one piece per pair of instants it has, none across a hole', () => {
        const holed = subject('holed', 'asset', (i) => (i === 3 ? null : sample(0.1 + i * 0.01, 0.1)));
        expect(pathPieces(holed, DATES, 0)).toHaveLength(DATES.length - 3);
    });

    it('is split at the head: behind it where the dot has been, ahead of it where it has to go', () => {
        const pieces = pathPieces(benchmark, DATES, 4.5);
        expect(pieces).toHaveLength(DATES.length);
        expect(pieces.filter((piece) => !piece.ahead)).toHaveLength(5);
        const half = pieces[4];
        expect(half.to).toEqual(pieces[5].from);
        expect(half.ahead).toBe(false);
        expect(pieces[5].ahead).toBe(true);
    });

    it('fades away from the head, never to nothing, dotted ahead', () => {
        const near = pieceStyle({at: 10, ahead: false}, 10, {compact: false, dark: false});
        const far = pieceStyle({at: 0, ahead: false}, 19, {compact: false, dark: false});
        expect(near.opacity).toBeCloseTo(0.8, 10);
        expect(far.opacity).toBeGreaterThanOrEqual(0.34);
        expect(far.opacity).toBeLessThan(0.45);
        expect(far.width).toBeLessThan(near.width);
        expect(pieceStyle({at: 0, ahead: false}, 19, {compact: false, dark: true}).opacity).toBeGreaterThanOrEqual(0.5);
        expect(pieceStyle({at: 12, ahead: true}, 10, {compact: false, dark: false}).dotted).toBe(true);
        expect(near.dotted).toBe(false);
        expect(pieceStyle({at: 10, ahead: false}, 10, {compact: true, dark: false}).width).toBeLessThan(near.width);
    });
});

describe('the grey path of the other assets', () => {
    it('is two lines that meet at the head', () => {
        const {past, ahead} = splitPath(benchmark, DATES, 4.5);
        expect(past).toHaveLength(6);
        expect(past.at(-1)).toEqual(ahead[0]);
        expect(ahead).toHaveLength(DATES.length - 4);
    });
});

describe('the months along the path of the selected asset', () => {
    it('marks the first instant of each month, and names one every three, away from the head', () => {
        const stops = monthStops(benchmark, DATES, 19, false);
        expect(stops.map((stop) => stop.date)).toEqual(['2026-02-06', '2026-03-06', '2026-04-03', '2026-05-01']);
        expect(stops.filter((stop) => stop.named).map((stop) => stop.date)).toEqual(['2026-04-03']);
        expect(stops[0].opacity).toBeLessThan(stops.at(-1)!.opacity);
    });

    it('names one every six on a narrow chart', () => {
        expect(monthStops(benchmark, DATES, 19, true).filter((stop) => stop.named)).toEqual([]);
    });
});

describe('the names beside the dots', () => {
    it('writes to the right of a dot on its own', () => {
        expect(placeNames([[10, 10]])).toEqual(['right']);
        expect(
            placeNames([
                [10, 10],
                [400, 10],
            ]),
        ).toEqual(['right', 'right']);
    });

    it('writes the left one of two close dots to the left and the other to the right', () => {
        expect(
            placeNames([
                [100, 50],
                [130, 55],
            ]),
        ).toEqual(['left', 'right']);
    });

    it('tells apart dots drawn one on the other', () => {
        expect(
            placeNames([
                [100, 50],
                [100, 50],
            ]),
        ).toEqual(['left', 'right']);
    });

    it('writes below the one in the middle', () => {
        expect(
            placeNames([
                [100, 50],
                [130, 55],
                [160, 50],
            ]),
        ).toEqual(['left', 'bottom', 'right']);
    });
});
