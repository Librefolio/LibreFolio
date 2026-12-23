/**
 * trajectoryLayers — what the tracks of the moving risk/return chart are made of: the layers the backend answers one by
 * one, what each of them reads, how they are joined, and what a write makes old. Pure: the memory and the requests are in
 * `trajectoryStore.svelte.ts`.
 *
 * Nothing is computed here: every number is the one the backend published, joined by subject and instant.
 */
import type {z} from 'zod';

import {schemas} from '$lib/api';
import type {CapitalMarketLine} from '$lib/components/charts/scatterChartHelpers';
import {publishedLine, riskFreeParameters} from '$lib/features/risk/riskFreeRate';
import {buildRiskAnalyticRequest, buildRiskQueryRequest, type RiskAnalyticParameters, type RiskQueryRequest, type RiskScope, type RiskScopeKind} from '$lib/features/risk/riskRequest';
import {hasRiskCapability, type RiskAnalyticResult, type RiskCatalogResponse} from '$lib/features/risk/riskStore.svelte';
import {riskOutput, singleValue} from '$lib/features/risk/riskTypes';
import type {PortfolioMutation} from '$lib/stores/portfolio/portfolioMutation';
import {finiteNumber} from '$lib/utils/core/finiteNumber';
import {asRecord, recordOrEmpty} from '$lib/utils/core/guards';

/** `portfolio` is the portfolio's own track and the weights: asked as soon as the backend's catalog publishes it. */
export type TrajectoryLayer = 'positions' | 'ratios' | 'benchmark' | 'portfolio';

export const TRAJECTORY_ANALYTICS: Readonly<Record<TrajectoryLayer, string>> = {
    positions: 'trajectory_positions',
    ratios: 'trajectory_ratios',
    benchmark: 'trajectory_benchmark',
    portfolio: 'trajectory_portfolio',
};

const LAYERS = Object.keys(TRAJECTORY_ANALYTICS) as TrajectoryLayer[];

/** The layers whose figures are charged the risk-free rate: the only ones a new rate asks again. */
const RATE_LAYERS: ReadonlySet<TrajectoryLayer> = new Set(['ratios', 'portfolio']);

export interface TrajectoryQuestion {
    scope: RiskScope;
    dateStart: string;
    dateEnd: string;
    targetCurrency: string;
    /** Calendar days; null is «the period»: the backend counts its length and says it in the answer. */
    windowDays: number | null;
    benchmarkId: number | null;
    riskFreePercent: number;
    /** See `trajectoryLayersFor`. */
    layers: readonly TrajectoryLayer[];
}

export type TrajectoryResults = Partial<Record<TrajectoryLayer, RiskAnalyticResult>>;

type PublishedSubject = z.infer<typeof schemas.RiskTrajectoryPositionsOutput>['subjects'][string];
type PublishedPoint = PublishedSubject['points'][string];
type PortfolioOutput = z.infer<typeof schemas.RiskTrajectoryPortfolioOutput>;

/** The figures a portfolio point writes besides its position, each null when not defined. */
const PORTFOLIO_FIGURES = ['sharpe', 'sortino', 'beta', 'correlation', 'active_return', 'tracking_error', 'information_ratio'] as const;

/** A subject on one instant. A figure is null when it is not defined, and absent while its layer is not there. */
export interface TrajectoryPoint extends PublishedPoint {
    sharpe?: number | null;
    sortino?: number | null;
    /** The line through this point, at the rate its answer was charged. */
    line?: CapitalMarketLine;
    beta?: number | null;
    correlation?: number | null;
    active_return?: number | null;
    tracking_error?: number | null;
    information_ratio?: number | null;
}

export interface TrajectoryTrack {
    assetId: number;
    label: string;
    role: PublishedSubject['role'];
    /** By instant, `YYYY-MM-DD`. A missing instant: the subject is not there that day, and `absent` says why. */
    points: Readonly<Record<string, TrajectoryPoint>>;
    absent: PublishedSubject['absent'];
}

/** What one asset held at the end of the period weighed: an instant in neither list, it was not held that day. */
export interface TrajectoryHolding {
    assetId: number;
    label: string;
    /** Share of the portfolio by instant. */
    weights: Readonly<Record<string, number>>;
    /** Instants it was held on without a value, at one broker at least: the weight, if any, is of the rest. */
    unvalued: readonly string[];
}

/** The portfolio's own track (`trajectory_portfolio`) and what it was made of. It stands alone without the positions. */
export interface TrajectoryPortfolio {
    /** The first day it was worth something, also before the period; null when it never was. */
    firstDay: string | null;
    /** The first day its window is full, which may be in the future. */
    appearsOn: string | null;
    /** The longest window it fills on the last instant; null under the shortest one. */
    longestWindowDays: number | null;
    points: Readonly<Record<string, TrajectoryPoint>>;
    absent: PublishedSubject['absent'];
    /** By `asset:<id>`. */
    holdings: Readonly<Record<string, TrajectoryHolding>>;
    /** Cash and value in transit, and assets sold since, by instant; null when the portfolio was worth nothing. */
    cash: Readonly<Record<string, number | null>>;
    sold: Readonly<Record<string, number | null>>;
}

export interface TrajectoryTracks {
    windowDays: number;
    stepWeeks: number;
    calendarId: string;
    /** Every instant of the time bar, also those a subject is missing from. */
    instants: readonly string[];
    subjects: Readonly<Record<string, TrajectoryTrack>>;
    /** Absent while its layer is not there. */
    portfolio?: TrajectoryPortfolio;
}

/** The layers a scope can ask: those the catalog publishes for it, and the comparison only with a benchmark. */
export function trajectoryLayersFor(catalog: RiskCatalogResponse | null | undefined, scopeKind: RiskScopeKind, benchmarkId: number | null): TrajectoryLayer[] {
    return LAYERS.filter((layer) => (layer !== 'benchmark' || benchmarkId !== null) && hasRiskCapability(catalog, TRAJECTORY_ANALYTICS[layer], scopeKind, 'historical'));
}

/** One request for `layers`, each under its own name: the backend prepares the series once per request. */
export function trajectoryRequest(question: TrajectoryQuestion, layers: readonly TrajectoryLayer[]): RiskQueryRequest {
    const shared: RiskAnalyticParameters = {
        ...(question.windowDays === null ? {} : {window_days: question.windowDays}),
        ...(question.benchmarkId === null ? {} : {comparison_asset_id: question.benchmarkId}),
    };
    return buildRiskQueryRequest({
        scope: question.scope,
        dateStart: question.dateStart,
        dateEnd: question.dateEnd,
        targetCurrency: question.targetCurrency,
        mode: 'historical',
        analytics: layers.map((layer) => buildRiskAnalyticRequest(layer, TRAJECTORY_ANALYTICS[layer], RATE_LAYERS.has(layer) ? {...shared, ...riskFreeParameters(question.riskFreePercent)} : shared)),
    });
}

/** The name a layer is remembered under among those of one window and benchmark: with the rate, when it reads it. */
export function layerSlot(question: TrajectoryQuestion, layer: TrajectoryLayer): string {
    return RATE_LAYERS.has(layer) ? `${layer}@${riskFreeParameters(question.riskFreePercent).risk_free_annual_rate}` : layer;
}

/** What a write may have changed: what is held (transactions, brokers, accounts), or anything a track is measured on. */
export type MutationReach = 'holdings' | 'prices';

const HOLDINGS_PATH = /^\/api\/v1\/(transactions|brokers|users)(\/|$)/;

/** A path this rule does not know counts as prices: one request too many is better than an old number. */
export function mutationReach(mutation: PortfolioMutation): MutationReach {
    return mutation.kind === 'mutation' && HOLDINGS_PATH.test(mutation.path) ? 'holdings' : 'prices';
}

/**
 * Whether a change in what is held makes a layer old: the portfolio's own does. The other three follow the prices of the
 * scope's assets, and the portfolio layer's next answer tells when those assets are no longer the same; asked without it, a
 * portfolio scope has nobody to tell, so all of them do. A named asset or a set of assets never changes with a transaction.
 */
export function readsHoldings(question: TrajectoryQuestion, layer: TrajectoryLayer): boolean {
    return layer === 'portfolio' || (question.scope.kind === 'portfolio' && !question.layers.includes('portfolio'));
}

/**
 * The head of a layer's answer, as one text: two answers can be joined by subject and instant only when theirs are equal.
 * Null for a refused layer, which has nothing to agree or disagree with.
 */
export function trajectoryHead(result: RiskAnalyticResult | undefined): string | null {
    const output = recordOrEmpty(singleValue(result?.output));
    return typeof output.calendar_id === 'string' ? JSON.stringify([output.window_days, output.step_weeks, output.calendar_id, output.instants]) : null;
}

/** The assets a portfolio layer speaks of, as one text: when it changes, an asset came in or went out. Null for a refused one. */
export function portfolioAssets(result: RiskAnalyticResult | undefined): string | null {
    const subjects = asRecord(asRecord(singleValue(result?.output))?.subjects);
    return subjects && Object.keys(subjects).sort().join(',');
}

/** A portfolio point carries every measure itself: its line is charged the rate of its own answer. */
function portfolioPoint(published: PortfolioOutput['portfolio']['points'][string], result: RiskAnalyticResult | undefined): TrajectoryPoint {
    const {x, y, x_err, y_err, window_return, capital_market_line_slope} = published;
    const point: TrajectoryPoint = {x, y, x_err, y_err, window_return};
    for (const figure of PORTFOLIO_FIGURES) point[figure] = finiteNumber(published[figure]);
    const line = publishedLine(capital_market_line_slope, result);
    if (line) point.line = line;
    return point;
}

function portfolioTrack(output: PortfolioOutput, result: RiskAnalyticResult | undefined): TrajectoryPortfolio {
    const {first_day, appears_on, longest_window_days, points, absent} = output.portfolio;
    return {
        firstDay: first_day ?? null,
        appearsOn: appears_on ?? null,
        longestWindowDays: longest_window_days ?? null,
        points: Object.fromEntries(Object.entries(points).map(([instant, point]) => [instant, portfolioPoint(point, result)])),
        absent,
        holdings: Object.fromEntries(Object.entries(output.subjects).map(([key, {asset_id, label, weights, unvalued}]) => [key, {assetId: asset_id, label, weights, unvalued}])),
        cash: output.cash_weights,
        sold: output.sold_weights,
    };
}

/**
 * The tracks: the positions, with the figures of the other layers on the same subject and instant, and the portfolio's own
 * track beside them. A layer measured on other days (another head) is left out, never mixed in. The portfolio's layer
 * answers on its own, so it stands alone when the positions are refused; null when neither is there.
 */
export function joinTracks(results: TrajectoryResults): TrajectoryTracks | null {
    const positions = riskOutput(results.positions, schemas.RiskTrajectoryPositionsOutput);
    const head = trajectoryHead(positions ? results.positions : results.portfolio);
    const joinable = (result: RiskAnalyticResult | undefined) => (trajectoryHead(result) === head ? result : undefined);
    const portfolio = riskOutput(joinable(results.portfolio), schemas.RiskTrajectoryPortfolioOutput);
    const measured = positions ?? portfolio;
    if (!measured) return null;
    const ratios = riskOutput(joinable(results.ratios), schemas.RiskTrajectoryRatiosOutput);
    const comparisons = riskOutput(joinable(results.benchmark), schemas.RiskTrajectoryBenchmarkOutput);

    const subjects: Record<string, TrajectoryTrack> = {};
    for (const [key, subject] of Object.entries(positions?.subjects ?? {})) {
        const points: Record<string, TrajectoryPoint> = {};
        for (const [instant, published] of Object.entries(subject.points)) {
            const point: TrajectoryPoint = {...published};
            const ratio = ratios?.subjects[key]?.points[instant];
            if (ratio) {
                point.sharpe = finiteNumber(ratio.sharpe);
                point.sortino = finiteNumber(ratio.sortino);
                const line = publishedLine(ratio.capital_market_line_slope, results.ratios);
                if (line) point.line = line;
            }
            const comparison = comparisons?.subjects[key]?.points[instant];
            if (comparison) {
                point.beta = finiteNumber(comparison.beta);
                point.correlation = finiteNumber(comparison.correlation);
                point.active_return = finiteNumber(comparison.active_return);
                point.tracking_error = finiteNumber(comparison.tracking_error);
                point.information_ratio = finiteNumber(comparison.information_ratio);
            }
            points[instant] = point;
        }
        subjects[key] = {assetId: subject.asset_id, label: subject.label, role: subject.role, points, absent: subject.absent};
    }
    const tracks: TrajectoryTracks = {windowDays: measured.window_days, stepWeeks: measured.step_weeks, calendarId: measured.calendar_id, instants: measured.instants, subjects};
    if (portfolio) tracks.portfolio = portfolioTrack(portfolio, results.portfolio);
    return tracks;
}
