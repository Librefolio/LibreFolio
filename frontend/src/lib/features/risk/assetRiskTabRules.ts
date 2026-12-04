/**
 * The Asset Detail's risk tab (RN-17): the two rules it applies before mounting the levels on the asset.
 *
 * The browser computes no value here: the position's value is the backend portfolio report's, and the rule for «prices
 * from the plan» reads fields the page already holds.
 */
import {fetchReport, peekReport, type PortfolioReport, type ReportOptions} from '$lib/stores/portfolio/portfolioStore.svelte';
import {safeScalar} from '$lib/types/common';

/** The asset types whose prices are not observed on a market (Q20): kept by hand or built from a plan. */
const PLAN_PRICED_TYPES: ReadonlySet<string> = new Set(['HOLD', 'CROWDFUND', 'CROWDFUND_REAL_ESTATE']);

/**
 * Whether the asset's prices come from its plan rather than a market (Q20 a): a parametric provider (a scheduled
 * investment generates its series from its schedule), or a type nobody quotes. Its volatility and VaR then only say
 * the plan is regular, and the tab says so.
 */
export function pricesFromPlan(assetType: string | null | undefined, parametricProvider: boolean): boolean {
    return parametricProvider || PLAN_PRICED_TYPES.has((assetType ?? '').toUpperCase());
}

/** A row of the report's holdings, as far as this tab reads it. */
interface HoldingRow {
    asset_id: number;
    current_value?: string | number | null;
}

/**
 * The value the tab's amounts are on (Q17 A1): the asset's own row of the report grouped by asset — the backend's sum
 * over your brokers, at your share, in the page's currency. `null` when the asset is not held, not valued or worth
 * nothing: then no amount is shown in any level.
 */
export function positionValueFromHoldings(holdings: readonly HoldingRow[] | null | undefined, assetId: number): number | null {
    const row = (holdings ?? []).find((holding) => holding.asset_id === assetId);
    const value = row?.current_value == null ? Number.NaN : Number(row.current_value);
    return Number.isFinite(value) && value > 0 ? value : null;
}

/**
 * The report the position is read from: summary only, grouped by asset, every broker you can see at your share, and no
 * period — so the summary is today's, «your position today» (Q17), never the end of a past period the page shows.
 */
const POSITION_REPORT: ReportOptions = {groupByAsset: true};

function positionValueFromReport(report: PortfolioReport, assetId: number): number | null {
    // The generated client types a scalar field as «a value or a list of values»: read through `safeScalar`.
    return positionValueFromHoldings(safeScalar(report.summary)?.holdings as readonly HoldingRow[] | undefined, assetId);
}

/** The position's value as the session's report cache holds it, without asking; `null` when that report was never read. */
export function peekAssetPositionValue(assetId: number, currency: string): {value: number | null} | null {
    const cached = peekReport(undefined, undefined, undefined, currency, false, false, false, false, POSITION_REPORT);
    return cached ? {value: positionValueFromReport(cached.report, assetId)} : null;
}

/**
 * The position's value, from the session's report cache (`portfolioStore`): asked once per currency while the answer is
 * fresh, again after a portfolio write, or when `force` says the reader asked for it. A failed read leaves the value the
 * cache already held; with none, `null` — no amounts — never a guess.
 */
export async function loadAssetPositionValue(assetId: number, currency: string, force = false): Promise<number | null> {
    const report = await fetchReport(undefined, undefined, undefined, currency, force, false, false, false, false, POSITION_REPORT);
    return report ? positionValueFromReport(report, assetId) : (peekAssetPositionValue(assetId, currency)?.value ?? null);
}
