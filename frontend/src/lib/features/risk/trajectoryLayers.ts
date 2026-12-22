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

export interface TrajectoryTracks {
    windowDays: number;
    stepWeeks: number;
    calendarId: string;
    /** Every instant of the time bar, also those a subject is missing from. */
    instants: readonly string[];
    subjects: Readonly<Record<string, TrajectoryTrack>>;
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

/**
 * The tracks: the positions, with the figures of the other layers on the same subject and instant. Null without positions.
 * A layer measured on other days (another head) is left out, never mixed in. The portfolio's own layer is not folded in yet.
 */
export function joinTracks(results: TrajectoryResults): TrajectoryTracks | null {
    const positions = riskOutput(results.positions, schemas.RiskTrajectoryPositionsOutput);
    if (!positions) return null;
    const head = trajectoryHead(results.positions);
    const joinable = (result: RiskAnalyticResult | undefined) => (trajectoryHead(result) === head ? result : undefined);
    const ratios = riskOutput(joinable(results.ratios), schemas.RiskTrajectoryRatiosOutput);
    const comparisons = riskOutput(joinable(results.benchmark), schemas.RiskTrajectoryBenchmarkOutput);

    const subjects: Record<string, TrajectoryTrack> = {};
    for (const [key, subject] of Object.entries(positions.subjects)) {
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
    return {windowDays: positions.window_days, stepWeeks: positions.step_weeks, calendarId: positions.calendar_id, instants: positions.instants, subjects};
}
