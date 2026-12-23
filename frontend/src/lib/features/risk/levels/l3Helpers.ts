/**
 * l3Helpers — what L3 decides before it draws anything: which series its KPI was measured on, which
 * dots go on the chart and which rows go in the table.
 *
 * Kept out of the component for the house reason: arithmetic and choice get a spec, drawing does not.
 *
 * ⚠️ WHICH SERIES, AND WHY THE TITLE NAMES IT (release 1.5, Trajectory).
 * L3 asks "am I being paid for this risk?" of the portfolio the reader really held, day by day, so
 * its KPI and its comparison read the portfolio's own series. On a portfolio with a lot of cash, or
 * with many movements that are not market ones, beta and correlation can sit near zero there: that
 * is the right figure, and the guide says so.
 */
import {finite, okOutput, record} from './levelHelpers';
import type {RiskAnalyticResult} from '$lib/features/risk/riskStore.svelte';
import {resultByCode} from '../riskAnalysisHelpers';
import type {RiskReturnPoint} from '$lib/components/charts/scatterChartHelpers';
import type {RiskReturnRow} from '../riskReturnLevel';
import {formatShare} from './shareFormat';
import {publishedLine} from '../riskFreeRate';

/**
 * The series the portfolio's KPI was measured on: its own (`historical`), or `null` when the answer does
 * not say — read from the payload's `metadata.mode`, never assumed by the caller.
 */
export function kpiPerimeter(results: RiskAnalyticResult[]): 'historical' | null {
    const result = resultByCode(results, 'historical_kpi');
    if (!okOutput(result)) return null;
    return record(result?.metadata).mode === 'historical' ? 'historical' : null;
}

export interface RiskReturnInput {
    /** `asset_risk_return`, from the current-composition wave: today's holdings. */
    riskReturnResult: RiskAnalyticResult | null;
    /** `asset_risk_return`, from the historical wave: the portfolio's pair on its real series, and the line through it. */
    portfolioReturnResult: RiskAnalyticResult | null;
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
export function buildRiskReturnPoints({riskReturnResult, portfolioReturnResult, comparisonResult, assetNames, benchmarkName, portfolioLabel, details}: RiskReturnInput): RiskReturnPoint[] {
    const output = okOutput(riskReturnResult);
    const portfolio = okOutput(portfolioReturnResult);
    if (!output && !portfolio) return [];

    const comparison = okOutput(comparisonResult);
    const benchmarkId = finite(comparison?.comparison_asset_id);

    const points: RiskReturnPoint[] = [];
    const portfolioVolatility = finite(portfolio?.portfolio_volatility);
    const portfolioReturn = finite(portfolio?.portfolio_expected_annual_return);
    if (portfolioVolatility !== null && portfolioReturn !== null) {
        points.push({
            id: 'portfolio',
            name: portfolioLabel,
            volatility: portfolioVolatility,
            annualReturn: portfolioReturn,
            weight: 1,
            role: 'portfolio',
            ...lineOf(portfolio?.capital_market_line_slope, portfolioReturnResult),
        });
    }

    let benchmarkHeld = false;
    const items = output && Array.isArray(output.items) ? output.items : [];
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
    /** `asset_risk_return`, from the current-composition wave: today's holdings. */
    riskReturnResult: RiskAnalyticResult | null;
    /** `asset_risk_return`, from the historical wave: the portfolio's volatility and return. */
    portfolioReturnResult: RiskAnalyticResult | null;
    /** `comparison`: which asset is the benchmark, its own figures, and the portfolio's beta against it. */
    comparisonResult: RiskAnalyticResult | null;
    /** Display names, resolved by the panel. */
    assetNames: Record<number, string>;
    /** The benchmark's name, or null when none is chosen. */
    benchmarkName: string | null;
    /** Label of the portfolio's own row, already translated. */
    portfolioLabel: string;
    /**
     * The portfolio's Sortino, Sharpe and volatility from the historical wave's `historical_kpi`
     * (`buildRiskAdjusted`).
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
 * ⚠️ EACH ROW AGREES WITH ITS OWN DOT, AND HAS ONE BASIS. The portfolio's volatility and return are the dot's pair
 * (`asset_risk_return` in the historical wave, on its real series); its Sortino and Sharpe are
 * `historical_kpi`'s, which read the same primary returns with the same annualization in the same
 * request — so its Sharpe is the slope from the risk-free rate through its dot at a rate of 0, and
 * close to it otherwise (the line takes the annual rate, the Sharpe the rate of each observation).
 * A holding's figures are its item's (today's composition), its beta and correlation the
 * comparison's item for it (`holdingRelatives`); the benchmark nobody holds takes its figures from
 * `comparison`, on beta's calendar, like its dot.
 *
 * A figure the payload does not carry stays `undefined` — an answer from before the per-holding
 * ratios (Risk's k6) — so its cell says "not calculated here", never "not measurable".
 */
export function buildRiskReturnRows({riskReturnResult, portfolioReturnResult, comparisonResult, assetNames, benchmarkName, portfolioLabel, portfolioKpi}: RiskReturnRowsInput): RiskReturnRow[] {
    const output = okOutput(riskReturnResult);
    const portfolio = okOutput(portfolioReturnResult);
    const comparison = okOutput(comparisonResult);
    const benchmarkId = finite(comparison?.comparison_asset_id);
    const rows: RiskReturnRow[] = [];

    // The portfolio is the whole of itself: weight 1, as its dot. Its asset id is never read — an
    // added row is identified by its role (`rowIdOf`) — and 0 is no asset's id.
    const hasKpi = portfolioKpi.sortino !== null || portfolioKpi.sharpe !== null || portfolioKpi.volatility !== null;
    if (output || portfolio || hasKpi) {
        rows.push({
            assetId: 0,
            name: portfolioLabel,
            role: 'portfolio',
            added: true,
            weight: 1,
            // Without the pair, the KPI's own volatility: the same series. A portfolio with too little history has
            // neither, and its row is dashes beside its holdings'.
            volatility: portfolio ? finite(portfolio.portfolio_volatility) : portfolioKpi.volatility,
            expectedReturn: finite(portfolio?.portfolio_expected_annual_return),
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
