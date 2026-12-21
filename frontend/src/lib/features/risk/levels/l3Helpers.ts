/**
 * l3Helpers — the two decisions L3 makes before it draws anything.
 *
 * Kept out of the component for the house reason: arithmetic and choice get a
 * spec, drawing does not. There are exactly two things here, and both are
 * decisions rather than formatting.
 *
 * ⚠️ WHY A PERIMETER HAS TO BE CHOSEN AT ALL, AND WHY THE CARD MUST NAME IT.
 * The backend can measure this portfolio two ways. In `historical` the series is
 * what the portfolio actually did — which, for a portfolio that was mostly cash
 * for most of the window, is dominated by deposits rather than by markets. In
 * `current_composition` it is today's weights replayed over past asset returns.
 *
 * On such a portfolio the first can correlate with a stock index at essentially
 * zero, and a beta computed there is not an imprecise estimate: with no
 * covariance there is nothing to estimate. The same portfolio, the same
 * benchmark and the same days can correlate strongly under the second. The
 * ratios move too: Sharpe and Sortino can differ between the perimeters by more
 * than half their own value.
 *
 * L3 asks "am I being paid for this risk" in the present tense, so it wants the
 * second. But a gap that size may not be left implicit: a Sortino from one
 * perimeter beside a beta from the other is two incompatible claims printed on
 * one row, and nothing on screen would say so. Hence `selectKpiWave`, which
 * returns the perimeter it picked so the card can state it, read from the
 * payload's own `metadata` rather than assumed by the caller.
 *
 * The measured case that settled this — with its fixture, its lane and the day
 * it was taken — is recorded in the journal, under
 * `Release_2/Phase_1.1-1.2/02_riskfolioIntegration/implementation_2/progress/`. The
 * figures are deliberately not copied here: the mock dataset moves, and a number
 * quoted without its dataset turns into a claim about the product.
 */
import {finite, okOutput, record} from './levelHelpers';
import type {RiskAnalyticResult} from '$lib/features/risk/riskStore.svelte';
import {resultByCode} from '../riskAnalysisHelpers';
import type {RiskReturnPoint} from '$lib/components/charts/scatterChartHelpers';
import type {RiskReturnRow} from '../riskReturnLevel';
import {formatShare} from './shareFormat';
import {publishedLine} from '../riskFreeRate';

/** Which series the figures on screen were measured on. */
export type KpiPerimeter = 'current_composition' | 'historical';

export interface KpiWave {
    /** The wave to read `historical_kpi` out of. Empty when neither has it. */
    results: RiskAnalyticResult[];
    /** What that wave measured, or `null` when there is nothing to declare. */
    perimeter: KpiPerimeter | null;
}

/**
 * Prefer the current composition, fall back to the historical wave.
 *
 * The fallback is not defensive padding: a backend that does not advertise
 * `historical_kpi` for `current_composition` never receives the request, so on
 * an older install — and on any scope where the mode does not apply — the
 * current wave simply has no KPI. Showing em-dashes there would be a regression
 * caused by an improvement.
 *
 * The perimeter is taken from the chosen result's own `metadata.mode`, never
 * from which array it came out of. The two agree today; if they ever stop
 * agreeing, the payload is right and the caller's bookkeeping is wrong.
 */
export function selectKpiWave(currentResults: RiskAnalyticResult[], historicalResults: RiskAnalyticResult[]): KpiWave {
    for (const candidate of [currentResults, historicalResults]) {
        const result = resultByCode(candidate, 'historical_kpi');
        if (!okOutput(result)) continue;
        const mode = record(result?.metadata).mode;
        return {
            results: candidate,
            perimeter: mode === 'current_composition' || mode === 'historical' ? mode : null,
        };
    }
    return {results: historicalResults, perimeter: null};
}

export interface RiskReturnInput {
    /** `asset_risk_return`, from the current-composition wave. */
    riskReturnResult: RiskAnalyticResult | null;
    /** `comparison`, which carries the benchmark's own risk and reward. */
    comparisonResult: RiskAnalyticResult | null;
    /** Display names, resolved by the panel where every other name already is. */
    assetNames: Record<number, string>;
    /** The benchmark's name, or null when none is chosen. */
    benchmarkName: string | null;
    /** Label for the portfolio's own dot, already translated. */
    portfolioLabel: string;
    /** The tooltip's extra line per dot, already translated. Absent → no dot carries one. */
    details?: RiskReturnDetails;
}

/** The sentences a dot's tooltip adds under its name; each share comes in already formatted. */
export interface RiskReturnDetails {
    /** A holding: what it weighs in the portfolio. */
    weight: (share: string) => string;
    /** The benchmark, when the reader does not hold it. */
    benchmark: string;
    /** The benchmark, when the reader holds it: one dot, with that holding's weight. */
    heldBenchmark: (share: string) => string;
}

/** The `line` field of a dot, left out when its answer publishes none. */
function lineOf(slope: unknown, result: RiskAnalyticResult | null): Pick<RiskReturnPoint, 'line'> {
    const line = publishedLine(slope, result);
    return line ? {line} : {};
}

/**
 * Assemble the scatter's points: every holding, the portfolio, the benchmark.
 *
 * ⚠️ THE BUBBLE IS PROPORTIONAL TO WEIGHT ONLY FOR THE HOLDINGS, and the weights
 * are the real ones — share of net worth, exactly as the backend states them,
 * **not** renormalised to the invested part. So the asset bubbles do not add up
 * to the portfolio's: the missing area is the cash, and that is a fact about the
 * portfolio rather than a gap in the chart. The portfolio carries weight 1
 * because it is the whole of itself; sizing it by anything else would encode a
 * quantity that does not exist.
 *
 * ⚠️ CASH IS NOT A POINT. It would sit at (0, 0) with roughly half the weight,
 * and under the backtest's model that is exactly right — which is the problem.
 * A zero return for cash is a modelling assumption, and drawing it as a dot
 * would publish an assumption in the same ink as seven measurements. The card
 * states the cash share in words instead.
 *
 * Both coordinates are fractions, as `ScatterChart` requires, and the return is
 * the arithmetic expected one: paired with the volatility it makes the line's
 * slope identically the Sharpe ratio, which is what licenses reading "above the
 * line" as "better paid for the risk taken".
 *
 * ⚠️ A BENCHMARK THE READER HOLDS IS ONE DOT, NOT TWO. It is that holding's dot,
 * re-roled: where the holding sits, as large as it weighs, drawn as the benchmark.
 * Drawn from both sources, the same asset appeared twice a little apart — once grey
 * and sized, once orange — and the reader saw two things where there is one
 * (developer's review of 05/10/2026). The holding's coordinates win because they
 * share the calendar of every other dot on the plot; the comparison's are kept for
 * the benchmark the reader does not hold, which has no other place to come from.
 * Its id stays the holding's, `asset-<id>`, as the lab's D371 reference does: the dot
 * still selects its row in the table above it, and only its role says "benchmark".
 */
export function buildRiskReturnPoints({riskReturnResult, comparisonResult, assetNames, benchmarkName, portfolioLabel, details}: RiskReturnInput): RiskReturnPoint[] {
    const output = okOutput(riskReturnResult);
    if (!output) return [];

    const comparison = okOutput(comparisonResult);
    const benchmarkId = finite(comparison?.comparison_asset_id);

    const points: RiskReturnPoint[] = [];
    const portfolioVolatility = finite(output.portfolio_volatility);
    const portfolioReturn = finite(output.portfolio_expected_annual_return);
    if (portfolioVolatility !== null && portfolioReturn !== null) {
        points.push({
            id: 'portfolio',
            name: portfolioLabel,
            volatility: portfolioVolatility,
            annualReturn: portfolioReturn,
            weight: 1,
            role: 'portfolio',
            ...lineOf(output.capital_market_line_slope, riskReturnResult),
        });
    }

    let benchmarkHeld = false;
    const items = Array.isArray(output.items) ? output.items : [];
    for (const raw of items) {
        const item = record(raw);
        const assetId = finite(item.asset_id);
        const volatility = finite(item.volatility);
        const annualReturn = finite(item.expected_annual_return);
        if (assetId === null || volatility === null || annualReturn === null) continue;
        const weight = finite(item.weight);
        const share = weight === null ? null : formatShare(weight, 1);
        const isBenchmark = benchmarkId !== null && assetId === benchmarkId;
        if (isBenchmark) benchmarkHeld = true;
        const detail = !details ? undefined : isBenchmark ? (share === null ? details.benchmark : details.heldBenchmark(share)) : share === null ? undefined : details.weight(share);
        points.push({
            id: `asset-${assetId}`,
            name: assetNames[assetId] ?? (isBenchmark ? benchmarkName : null) ?? `#${assetId}`,
            volatility,
            annualReturn,
            weight: weight === null ? undefined : weight,
            role: isBenchmark ? 'benchmark' : 'asset',
            // A held benchmark is this dot, so its line is this answer's too, never the comparison's.
            ...(isBenchmark ? lineOf(item.capital_market_line_slope, riskReturnResult) : {}),
            ...(detail === undefined ? {} : {detail}),
        });
    }

    // The benchmark rides on the comparison answer, so it appears only once that
    // answer exists — and it is measured on the same common days as the beta above
    // it, never on the reference's full history.
    //
    // ⚠️ AND IT MUST NOT BE TAKEN FROM `historical_kpi` ON THE BENCHMARK ASSET, even
    // though that analytic publishes a volatility for it and the request would look
    // tidier. That figure is prepared differently: asset scope, historical mode, its
    // own joint calendar — a different number of observations over the *same*
    // reported `analyzed_range`. Mixing it with a beta from this wave breaks the
    // textbook identity `sigma_b = rho * sigma_p / beta` by roughly a fifth, and
    // nothing on screen would show why, because `n_observations` is the only field
    // that differs and no card displays it. The dot would land in a place no
    // measurement puts it, on a chart that still looks right.
    //
    // Read from `comparison` instead, and the identity closes to machine precision —
    // structurally, not by luck of the dataset: the service folds the comparison
    // asset into the joint preparation, so the primary series and the reference are
    // born on the same dates. Measured on both seeded benchmarks; the figures, the
    // lane and the window are in the journal, under
    // `Release_2/Phase_1.1-1.2/02_riskfolioIntegration/implementation_2/progress/`.
    const benchmarkVolatility = finite(comparison?.comparison_volatility);
    const benchmarkReturn = finite(comparison?.comparison_expected_annual_return);
    if (!benchmarkHeld && benchmarkVolatility !== null && benchmarkReturn !== null) {
        points.push({
            id: 'benchmark',
            name: benchmarkName ?? (benchmarkId === null ? '' : (assetNames[benchmarkId] ?? `#${benchmarkId}`)),
            volatility: benchmarkVolatility,
            annualReturn: benchmarkReturn,
            role: 'benchmark',
            ...lineOf(comparison?.capital_market_line_slope, comparisonResult),
            ...(details ? {detail: details.benchmark} : {}),
        });
    }

    return points;
}

export interface RiskReturnRowsInput {
    /** `asset_risk_return`, from the current-composition wave. */
    riskReturnResult: RiskAnalyticResult | null;
    /** `comparison`: which asset is the benchmark, its own figures, and the portfolio's beta against it. */
    comparisonResult: RiskAnalyticResult | null;
    /** Display names, resolved by the panel. */
    assetNames: Record<number, string>;
    /** The benchmark's name, or null when none is chosen. */
    benchmarkName: string | null;
    /** Label of the portfolio's own row, already translated. */
    portfolioLabel: string;
    /**
     * The portfolio's Sortino, Sharpe and volatility from `historical_kpi` (`buildRiskAdjusted`),
     * on the wave `selectKpiWave` picked.
     */
    portfolioKpi: {sortino: number | null; sharpe: number | null; volatility: number | null};
}

/** A ratio the payload may not carry at all: `undefined` when the field is absent, else a number or `null`. */
function carried(source: Record<string, unknown>, field: string): number | null | undefined {
    return field in source && source[field] !== undefined ? finite(source[field]) : undefined;
}

/** A holding's beta and correlation against the benchmark, as `comparison` measured them. */
type HoldingRelatives = Pick<RiskReturnRow, 'beta' | 'correlation'>;

/**
 * Each holding's beta and correlation, read off `comparison.items` (Risk's k6, 06/10/2026: one
 * item per holding, measured in the same request, on the same calendar and with the same pairing
 * as the portfolio's own beta).
 *
 * - No comparison, or an answer from before the field: `undefined`, not calculated here.
 * - A list without the holding: `null`. The backend measured the others and could not measure
 *   this one (no prepared series, fewer than two pairs), so its dash explains itself, never a 0.
 *
 * The benchmark itself is never an item: its own row says "against itself" (`isReference`).
 */
function holdingRelatives(comparison: Record<string, unknown> | null): (assetId: number) => HoldingRelatives {
    if (!comparison || !Array.isArray(comparison.items)) return () => ({beta: undefined, correlation: undefined});
    const byAsset = new Map<number, Record<string, unknown>>();
    for (const raw of comparison.items) {
        const item = record(raw);
        const assetId = finite(item.asset_id);
        if (assetId !== null) byAsset.set(assetId, item);
    }
    return (assetId) => {
        const item = byAsset.get(assetId);
        return item ? {beta: finite(item.beta), correlation: finite(item.correlation)} : {beta: null, correlation: null};
    };
}

/**
 * The table's rows on a portfolio page (developer's review of 06/10/2026): the portfolio first,
 * the benchmark second, each tinted like its dot, then one row per holding the analytic measured,
 * heaviest first. The four L3 cards are gone: their figures are the portfolio's row.
 *
 * ⚠️ EACH ROW AGREES WITH ITS OWN DOT. The portfolio's volatility and return are the dot's pair
 * (`asset_risk_return`); its Sortino and Sharpe are `historical_kpi`'s, which read the same primary
 * returns with the same annualization in the same current-composition request — so its Sharpe is
 * the slope from the risk-free rate through its dot, up to the rate's daily conversion (confirmed
 * by Risk, 06/10/2026). A holding's figures are its item's, its beta and correlation the
 * comparison's item for it (`holdingRelatives`); the benchmark nobody holds takes its figures from
 * `comparison`, on beta's calendar, like its dot.
 *
 * A figure the payload does not carry stays `undefined` — an answer from before the per-holding
 * ratios (Risk's k6) — so its cell says "not calculated here", never "not measurable".
 */
export function buildRiskReturnRows({riskReturnResult, comparisonResult, assetNames, benchmarkName, portfolioLabel, portfolioKpi}: RiskReturnRowsInput): RiskReturnRow[] {
    const output = okOutput(riskReturnResult);
    const comparison = okOutput(comparisonResult);
    const benchmarkId = finite(comparison?.comparison_asset_id);
    const rows: RiskReturnRow[] = [];

    // The portfolio is the whole of itself: weight 1, as its dot. Its asset id is never read — an
    // added row is identified by its role (`rowIdOf`) — and 0 is no asset's id.
    const hasKpi = portfolioKpi.sortino !== null || portfolioKpi.sharpe !== null || portfolioKpi.volatility !== null;
    if (output || hasKpi) {
        rows.push({
            assetId: 0,
            name: portfolioLabel,
            role: 'portfolio',
            added: true,
            weight: 1,
            // Without the current-composition answer, the KPI's own volatility, on its own perimeter.
            volatility: output ? finite(output.portfolio_volatility) : portfolioKpi.volatility,
            expectedReturn: output ? finite(output.portfolio_expected_annual_return) : null,
            sortino: portfolioKpi.sortino,
            sharpe: portfolioKpi.sharpe,
            beta: comparison ? finite(comparison.beta) : undefined,
            correlation: comparison ? finite(comparison.correlation) : undefined,
        });
    }

    let benchmarkHeld = false;
    const holdings: RiskReturnRow[] = [];
    const relativesOf = holdingRelatives(comparison);
    const items = output && Array.isArray(output.items) ? output.items : [];
    for (const raw of items) {
        const item = record(raw);
        const assetId = finite(item.asset_id);
        if (assetId === null) continue;
        const isBenchmark = benchmarkId !== null && assetId === benchmarkId;
        if (isBenchmark) benchmarkHeld = true;
        holdings.push({
            assetId,
            name: assetNames[assetId] ?? `#${assetId}`,
            weight: finite(item.weight),
            volatility: finite(item.volatility),
            expectedReturn: finite(item.expected_annual_return),
            sortino: carried(item, 'sortino'),
            sharpe: carried(item, 'sharpe'),
            isReference: isBenchmark,
            ...(isBenchmark ? {role: 'benchmark' as const} : relativesOf(assetId)),
        });
    }

    // A benchmark nobody holds is a row of its own, added for the comparison: no weight, and its
    // beta and correlation are against itself — the dash that says so (`isReference`).
    if (comparison && benchmarkId !== null && !benchmarkHeld) {
        rows.push({
            assetId: benchmarkId,
            name: benchmarkName ?? assetNames[benchmarkId] ?? `#${benchmarkId}`,
            role: 'benchmark',
            added: true,
            isReference: true,
            weight: null,
            volatility: finite(comparison.comparison_volatility),
            expectedReturn: finite(comparison.comparison_expected_annual_return),
            sortino: carried(comparison, 'comparison_sortino'),
            sharpe: carried(comparison, 'comparison_sharpe'),
        });
    }

    // Holdings heaviest first; one without a weight goes last, then by id so the order is stable.
    holdings.sort((left, right) => (right.weight ?? -Infinity) - (left.weight ?? -Infinity) || left.assetId - right.assetId);
    return [...rows, ...holdings];
}
