/**
 * The trajectory's layers as plain functions (TJ-F0): which ones a page may ask, what a write ages, and how the answers
 * become one point per asset and day.
 */
import {describe, expect, it} from 'vitest';

import type {RiskAnalyticResult, RiskCatalogResponse} from '$lib/features/risk/riskStore.svelte';
import {joinTracks, mutationReach, trajectoryLayersFor, TRAJECTORY_ANALYTICS, type TrajectoryLayer} from '$lib/features/risk/trajectoryLayers';
import type {PortfolioMutation} from '$lib/stores/portfolio/portfolioMutation';

const ALL_SCOPES = ['asset', 'asset_set', 'portfolio'];

/** A catalog that publishes the given analytics, by code: the scopes and the modes each one takes. */
function catalogOf(published: Record<string, {scopes?: string[]; modes?: string[]}>): RiskCatalogResponse {
    return {items: Object.entries(published).map(([analytic_code, {scopes = ALL_SCOPES, modes = ['historical']}]) => ({analytic_code, supported_scopes: scopes, supported_modes: modes}))} as unknown as RiskCatalogResponse;
}

describe('trajectoryLayersFor', () => {
    // Published out of order, among other analytics: the order of the layers is the page's, not the catalog's.
    const TODAY = {trajectory_benchmark: {}, historical_kpi: {}, trajectory_ratios: {}, trajectory_positions: {}};
    const WITH_PORTFOLIO = {trajectory_portfolio: {scopes: ['portfolio']}, ...TODAY};

    it('names the analytic of each layer', () => {
        expect(TRAJECTORY_ANALYTICS).toEqual({positions: 'trajectory_positions', ratios: 'trajectory_ratios', benchmark: 'trajectory_benchmark', portfolio: 'trajectory_portfolio'});
    });

    it.each<[string, RiskCatalogResponse | null, 'asset' | 'asset_set' | 'portfolio', number | null, TrajectoryLayer[]]>([
        ['the three layers of today', catalogOf(TODAY), 'portfolio', 9, ['positions', 'ratios', 'benchmark']],
        ['the portfolio layer from the day the backend publishes it', catalogOf(WITH_PORTFOLIO), 'portfolio', 9, ['positions', 'ratios', 'benchmark', 'portfolio']],
        ['no benchmark layer without a benchmark', catalogOf(WITH_PORTFOLIO), 'portfolio', null, ['positions', 'ratios', 'portfolio']],
        ['no layer published for another scope', catalogOf(WITH_PORTFOLIO), 'asset_set', 9, ['positions', 'ratios', 'benchmark']],
        ['no layer published for another mode', catalogOf({...TODAY, trajectory_ratios: {modes: ['current_composition']}}), 'asset', 9, ['positions', 'benchmark']],
        ['nothing before the catalog is known', null, 'portfolio', 9, []],
        ['nothing from a catalog without a trajectory', catalogOf({historical_kpi: {}}), 'portfolio', 9, []],
    ])('gives %s', (_case, catalog, scopeKind, benchmarkId, layers) => {
        expect(trajectoryLayersFor(catalog, scopeKind, benchmarkId)).toEqual(layers);
    });
});

describe('mutationReach', () => {
    const write = (method: string, path: string): PortfolioMutation => ({kind: 'mutation', method, path});

    it.each([
        ['POST', '/api/v1/transactions/commit'],
        ['POST', '/api/v1/brokers'],
        ['DELETE', '/api/v1/brokers'],
        ['PATCH', '/api/v1/brokers/3'],
        ['PUT', '/api/v1/brokers/3/access'],
        ['DELETE', '/api/v1/brokers/3/access/me'],
        ['DELETE', '/api/v1/users/7'],
    ])('%s %s changes what is held', (method, path) => {
        expect(mutationReach(write(method, path))).toBe('holdings');
    });

    it.each([
        ['PATCH', '/api/v1/assets'],
        ['POST', '/api/v1/assets/merge'],
        ['POST', '/api/v1/assets/prices'],
        ['POST', '/api/v1/assets/prices/current'],
        ['POST', '/api/v1/assets/prices/sync'],
        ['POST', '/api/v1/assets/events'],
        ['DELETE', '/api/v1/assets/provider'],
        ['POST', '/api/v1/assets/profile/refresh'],
        ['POST', '/api/v1/fx/currencies/sync'],
        ['POST', '/api/v1/fx/currencies/rate'],
        ['POST', '/api/v1/fx/providers/routes'],
    ])('%s %s may change a price', (method, path) => {
        expect(mutationReach(write(method, path))).toBe('prices');
    });

    it.each(['/api/v1/born-tomorrow', '/api/v1/brokers-of-another-kind', '/'])('takes a path nobody has classified, %s, as a price: one request too many beats an old number', (path) => {
        expect(mutationReach(write('POST', path))).toBe('prices');
    });

    it('takes «Aggiorna» and the price catch-up as prices', () => {
        expect(mutationReach({kind: 'refresh'})).toBe('prices');
        expect(mutationReach({kind: 'prices'})).toBe('prices');
    });
});

// ---------------------------------------------------------------------------------------------------------------------
// joinTracks. Two assets and a benchmark on three Fridays; the second asset is there from the second Friday on.
// ---------------------------------------------------------------------------------------------------------------------

const [MARCH_6, MARCH_13, MARCH_20] = ['2026-03-06', '2026-03-13', '2026-03-20'];
const HEAD = {window_days: 91, step_weeks: 1, calendar_id: 'calendar-1', instants: [MARCH_6, MARCH_13, MARCH_20]};
type Head = Partial<typeof HEAD>;

function answered(layer: TrajectoryLayer, output: unknown, usedRate: number | null = null): RiskAnalyticResult {
    return {instance_id: layer, analytic_code: `trajectory_${layer}`, status: 'ok', output, metadata: {risk_free: usedRate === null ? null : {annual_rate: usedRate}}, warnings: []} as unknown as RiskAnalyticResult;
}

function refused(layer: TrajectoryLayer): RiskAnalyticResult {
    return {instance_id: layer, analytic_code: `trajectory_${layer}`, status: 'unavailable', output: null, error: {code: 'data_unavailable', message: 'no data'}} as unknown as RiskAnalyticResult;
}

const position = (x: number, y: number) => ({x, y, x_err: 0.01, y_err: 0.2, window_return: 0.05});
const ABSENT = [{reason: 'no_full_window', first: MARCH_6, last: MARCH_6}];

const positions = () =>
    answered('positions', {
        kind: 'trajectory_positions',
        ...HEAD,
        subjects: {
            'asset:1': {asset_id: 1, label: 'World shares', role: 'asset', points: {[MARCH_6]: position(0.1, 0.05), [MARCH_13]: position(0.11, 0.06), [MARCH_20]: position(0.12, 0.07)}, absent: []},
            'asset:2': {asset_id: 2, label: 'Young fund', role: 'asset', points: {[MARCH_13]: position(0.21, -0.02), [MARCH_20]: position(0.22, 0)}, absent: ABSENT},
            'asset:9': {asset_id: 9, label: 'Benchmark', role: 'benchmark', points: {[MARCH_20]: position(0.15, 0.08)}, absent: []},
        },
    });

const ratios = (head: Head = {}, usedRate: number | null = 0.02) =>
    answered(
        'ratios',
        {
            kind: 'trajectory_ratios',
            ...HEAD,
            ...head,
            subjects: {
                'asset:1': {points: {[MARCH_6]: {sharpe: 0.3, sortino: 0.4, capital_market_line_slope: 0.35}, [MARCH_20]: {sharpe: null, sortino: null, capital_market_line_slope: null}}},
                'asset:2': {points: {[MARCH_13]: {sharpe: -0.2, sortino: null, capital_market_line_slope: 0}}},
            },
        },
        usedRate,
    );

const benchmark = (head: Head = {}) =>
    answered('benchmark', {
        kind: 'trajectory_benchmark',
        ...HEAD,
        ...head,
        subjects: {'asset:1': {points: {[MARCH_6]: {beta: 0.9, correlation: 0.8, active_return: 0.01, tracking_error: 0.04, information_ratio: 0.25}, [MARCH_13]: {beta: null, correlation: null, active_return: 0, tracking_error: 0, information_ratio: null}}}},
    });

const measures = (x: number, y: number, figures: Record<string, number | null>) => ({...position(x, y), sharpe: null, sortino: null, capital_market_line_slope: null, beta: null, correlation: null, active_return: null, tracking_error: null, information_ratio: null, ...figures});

const TRACK = {
    first_day: '2025-11-03',
    appears_on: MARCH_6,
    longest_window_days: 91,
    points: {
        [MARCH_6]: measures(0.09, 0.04, {sharpe: 0.2, sortino: 0.3, capital_market_line_slope: 0.6, beta: 0.7, correlation: 0.6, active_return: -0.01, tracking_error: 0.03, information_ratio: -0.3}),
        [MARCH_13]: measures(0.1, 0.05, {}),
    },
    absent: [{reason: 'no_value', first: MARCH_20, last: MARCH_20}],
};

const portfolio = (head: Head = {}, usedRate: number | null = 0.03, track: unknown = TRACK) =>
    answered(
        'portfolio',
        {
            kind: 'trajectory_portfolio',
            ...HEAD,
            ...head,
            portfolio: track,
            subjects: {
                'asset:1': {asset_id: 1, label: 'World shares', weights: {[MARCH_6]: 0.6, [MARCH_13]: 0.55}, unvalued: []},
                'asset:2': {asset_id: 2, label: 'Young fund', weights: {[MARCH_6]: 0.2}, unvalued: [MARCH_6, MARCH_13]},
            },
            cash_weights: {[MARCH_6]: 0.15, [MARCH_13]: 0.45, [MARCH_20]: null},
            sold_weights: {[MARCH_6]: 0.05, [MARCH_13]: 0, [MARCH_20]: null},
        },
        usedRate,
    );

/** Freezes a value and everything in it: a write anywhere throws. */
function frozen<T>(value: T): T {
    if (value !== null && typeof value === 'object') {
        Object.values(value).forEach(frozen);
        Object.freeze(value);
    }
    return value;
}

// Every comparison of points is `toStrictEqual`: `toEqual` takes a key holding `undefined` for a missing one.
describe('joinTracks', () => {
    it('gives the positions alone as they were published, with no key of the other layers', () => {
        expect(joinTracks({positions: positions()})).toStrictEqual({
            windowDays: 91,
            stepWeeks: 1,
            calendarId: 'calendar-1',
            instants: [MARCH_6, MARCH_13, MARCH_20],
            subjects: {
                'asset:1': {assetId: 1, label: 'World shares', role: 'asset', absent: [], points: {[MARCH_6]: position(0.1, 0.05), [MARCH_13]: position(0.11, 0.06), [MARCH_20]: position(0.12, 0.07)}},
                'asset:2': {assetId: 2, label: 'Young fund', role: 'asset', absent: ABSENT, points: {[MARCH_13]: position(0.21, -0.02), [MARCH_20]: position(0.22, 0)}},
                'asset:9': {assetId: 9, label: 'Benchmark', role: 'benchmark', absent: [], points: {[MARCH_20]: position(0.15, 0.08)}},
            },
        });
    });

    it('adds to each point what the other layers say of it: a null stays null, a layer without that point adds no key', () => {
        const subjects = joinTracks({positions: positions(), ratios: ratios(), benchmark: benchmark()})?.subjects;

        expect(subjects?.['asset:1'].points).toStrictEqual({
            [MARCH_6]: {...position(0.1, 0.05), sharpe: 0.3, sortino: 0.4, line: {riskFreeRate: 0.02, slope: 0.35}, beta: 0.9, correlation: 0.8, active_return: 0.01, tracking_error: 0.04, information_ratio: 0.25},
            // No ratios on this day.
            [MARCH_13]: {...position(0.11, 0.06), beta: null, correlation: null, active_return: 0, tracking_error: 0, information_ratio: null},
            // No comparison on this day, and a slope that does not exist draws no line.
            [MARCH_20]: {...position(0.12, 0.07), sharpe: null, sortino: null},
        });
        expect(subjects?.['asset:2'].points).toStrictEqual({[MARCH_13]: {...position(0.21, -0.02), sharpe: -0.2, sortino: null, line: {riskFreeRate: 0.02, slope: 0}}, [MARCH_20]: position(0.22, 0)});
        expect(subjects?.['asset:9'].points).toStrictEqual({[MARCH_20]: position(0.15, 0.08)});
    });

    it('draws the line from the rate the answer says it used, and draws none when it says none', () => {
        const lineWith = (usedRate: number | null) => joinTracks({positions: positions(), ratios: ratios({}, usedRate)})?.subjects['asset:1'].points[MARCH_6];

        expect(lineWith(0)?.line).toEqual({riskFreeRate: 0, slope: 0.35});
        expect(lineWith(0.045)?.line).toEqual({riskFreeRate: 0.045, slope: 0.35});
        expect(lineWith(null)).toStrictEqual({...position(0.1, 0.05), sharpe: 0.3, sortino: 0.4});
    });

    describe.each<[string, Head]>([
        ['window_days', {window_days: 182}],
        ['step_weeks', {step_weeks: 2}],
        ['calendar_id', {calendar_id: 'calendar-2'}],
        ['instants (one day moved)', {instants: [MARCH_6, MARCH_13, '2026-03-19']}],
        ['instants (one day fewer)', {instants: [MARCH_6, MARCH_13]}],
    ])('a layer with another %s', (_field, head) => {
        it('is left out, and the other one is joined', () => {
            expect(joinTracks({positions: positions(), ratios: ratios(head), benchmark: benchmark()})).toStrictEqual(joinTracks({positions: positions(), benchmark: benchmark()}));
            expect(joinTracks({positions: positions(), ratios: ratios(), benchmark: benchmark(head)})).toStrictEqual(joinTracks({positions: positions(), ratios: ratios()}));
        });
    });

    it('reads a figure its layer does not write as not defined', () => {
        const only = (layer: 'ratios' | 'benchmark', figures: Record<string, number>) => answered(layer, {kind: `trajectory_${layer}`, ...HEAD, subjects: {'asset:1': {points: {[MARCH_6]: figures}}}}, 0.02);

        const point = joinTracks({positions: positions(), ratios: only('ratios', {sharpe: 0.3}), benchmark: only('benchmark', {active_return: 0.01, tracking_error: 0.04})})?.subjects['asset:1'].points[MARCH_6];

        expect(point).toStrictEqual({...position(0.1, 0.05), sharpe: 0.3, sortino: null, beta: null, correlation: null, active_return: 0.01, tracking_error: 0.04, information_ratio: null});
    });

    it('adds no point for a subject or a day that only a second layer has', () => {
        const stranger = {points: {[MARCH_20]: {sharpe: 1, sortino: 1, capital_market_line_slope: 1}}};
        const early = {points: {[MARCH_6]: {sharpe: 2, sortino: 2, capital_market_line_slope: 2}}};
        const extra = answered('ratios', {kind: 'trajectory_ratios', ...HEAD, subjects: {'asset:99': stranger, 'asset:2': early}}, 0.02);

        expect(joinTracks({positions: positions(), ratios: extra})).toStrictEqual(joinTracks({positions: positions()}));
    });

    it('has no tracks without the positions', () => {
        expect(joinTracks({})).toBeNull();
        expect(joinTracks({ratios: ratios(), benchmark: benchmark()})).toBeNull();
        expect(joinTracks({positions: refused('positions'), ratios: ratios()})).toBeNull();
    });

    it('takes a refused second layer as one that is not there', () => {
        expect(joinTracks({positions: positions(), ratios: refused('ratios'), benchmark: benchmark()})).toStrictEqual(joinTracks({positions: positions(), benchmark: benchmark()}));
    });

    it('leaves the answers as they came: they are the memory', () => {
        const answers = frozen({positions: positions(), ratios: ratios(), benchmark: benchmark(), portfolio: portfolio()});

        const joined = joinTracks(answers);

        expect(joined?.subjects['asset:1'].points[MARCH_6].sharpe).toBe(0.3);
        expect(joined?.portfolio?.points[MARCH_6].line).toEqual({riskFreeRate: 0.03, slope: 0.6});
        expect(answers).toEqual({positions: positions(), ratios: ratios(), benchmark: benchmark(), portfolio: portfolio()});
    });
});

describe('joinTracks: the portfolio layer', () => {
    // It answers on its own: its own point with every measure, and what it was made of.
    const PORTFOLIO_TRACK = {
        firstDay: '2025-11-03',
        appearsOn: MARCH_6,
        longestWindowDays: 91,
        points: {
            [MARCH_6]: {...position(0.09, 0.04), sharpe: 0.2, sortino: 0.3, line: {riskFreeRate: 0.03, slope: 0.6}, beta: 0.7, correlation: 0.6, active_return: -0.01, tracking_error: 0.03, information_ratio: -0.3},
            // A slope that does not exist draws no line; without a benchmark the comparisons are not defined.
            [MARCH_13]: {...position(0.1, 0.05), sharpe: null, sortino: null, beta: null, correlation: null, active_return: null, tracking_error: null, information_ratio: null},
        },
        absent: [{reason: 'no_value', first: MARCH_20, last: MARCH_20}],
        holdings: {
            'asset:1': {assetId: 1, label: 'World shares', weights: {[MARCH_6]: 0.6, [MARCH_13]: 0.55}, unvalued: []},
            // Held on both days: without a value on the second, at one broker on the first.
            'asset:2': {assetId: 2, label: 'Young fund', weights: {[MARCH_6]: 0.2}, unvalued: [MARCH_6, MARCH_13]},
        },
        cash: {[MARCH_6]: 0.15, [MARCH_13]: 0.45, [MARCH_20]: null},
        sold: {[MARCH_6]: 0.05, [MARCH_13]: 0, [MARCH_20]: null},
    };

    it('gives the portfolio its own track, with the line at the rate its own answer used', () => {
        const joined = joinTracks({positions: positions(), ratios: ratios(), benchmark: benchmark(), portfolio: portfolio()});

        expect(joined?.portfolio).toStrictEqual(PORTFOLIO_TRACK);
        // The other subjects stay as the other layers made them.
        expect(joined?.subjects).toStrictEqual(joinTracks({positions: positions(), ratios: ratios(), benchmark: benchmark()})?.subjects);
    });

    it('draws no line when its answer says no rate', () => {
        const point = joinTracks({positions: positions(), portfolio: portfolio({}, null)})?.portfolio?.points[MARCH_6];

        expect(point).not.toHaveProperty('line');
        expect(point).not.toHaveProperty('capital_market_line_slope');
    });

    it('reads a date it never had as none', () => {
        const never = portfolio({}, 0.03, {first_day: null, appears_on: null, longest_window_days: null, points: {}, absent: []});

        expect(joinTracks({positions: positions(), portfolio: never})?.portfolio).toMatchObject({firstDay: null, appearsOn: null, longestWindowDays: null, points: {}, absent: []});
    });

    it.each<[string, () => RiskAnalyticResult]>([
        ['refused', () => refused('portfolio')],
        ['on another calendar', () => portfolio({calendar_id: 'calendar-2'})],
    ])('is not there when its answer is %s', (_case, answer) => {
        expect(joinTracks({positions: positions(), portfolio: answer()})).toStrictEqual(joinTracks({positions: positions()}));
    });

    it('stands alone when the positions are refused: no subject, and the head its own', () => {
        const joined = joinTracks({positions: refused('positions'), ratios: ratios(), benchmark: benchmark(), portfolio: portfolio()});

        expect(joined).toStrictEqual({windowDays: 91, stepWeeks: 1, calendarId: 'calendar-1', instants: [MARCH_6, MARCH_13, MARCH_20], subjects: {}, portfolio: PORTFOLIO_TRACK});
    });

    it('has no tracks when the positions and the portfolio are both refused', () => {
        expect(joinTracks({positions: refused('positions'), portfolio: refused('portfolio')})).toBeNull();
    });
});
