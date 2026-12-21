/**
 * riskAnalysisHelpers — the pure decision logic behind RiskAnalysisPanel.
 *
 * RiskAnalysisPanel mounts ECharts and subscribes to reference stores, so it can
 * only be exercised end-to-end. Everything here is the part that runs *before*
 * any of that: it normalises the shapes the risk API returns (scalars that may
 * arrive as arrays, per-language text, bucket→shock maps), decides which stress
 * buckets and base analytics to request, and formats the leaf values.
 *
 * One deliberate exception to the "no store" rule: `formatCurrencyAmount` reads
 * the global privacy flag. It is the only currency formatter in the codebase
 * living outside `utils/currency/currencyFormat.ts`, so masking it at its caller
 * instead would place the decision at the *site* rather than in the channel —
 * and the whole point of deciding in a formatter is that it is decided once.
 * Every branch here stays unit-testable: the flag defaults to off, and the
 * masked branch is reached by turning it on.
 *
 * Nothing else touches a store, a canvas, or the DOM — which is exactly where an
 * off-by-one in a fallback chain would otherwise hide.
 *
 * Anything that needs a translation ($t) or an emoji/flag lookup stays in the
 * component: those are presentation, and asserting on translated output is
 * forbidden. What is extracted is the logic that decides *which* value to show,
 * never the localized string itself.
 */
import {buildRiskAnalyticRequest, type RiskAnalyticParameters, type RiskAnalyticRequest, type RiskMode, type RiskScenarioDimension} from '$lib/features/risk/riskRequest';
import {singleValue, type RiskDataQualityReport} from '$lib/features/risk/riskTypes';
import {maskCurrencyParts, maskFormattedNumber, shouldMaskAmount} from '$lib/utils/privacy/maskable';
import type {RiskAnalyticResult} from '$lib/features/risk/riskStore.svelte';
import type {DataQualityIssue} from '$lib/components/ui/feedback/DataQualityBanner.svelte';
import {compactDecimalText, formatFixed} from '$lib/utils/core/formatFixed';
import {decimalDigitCounts} from '$lib/utils/core/parseDecimalInput';
import {uiLocale} from '$lib/stores/app/uiLocale';
import {annualRiskFreeRate, riskFreeParameters} from './riskFreeRate';

/**
 * The scenario description in the user's current language. A scenario carries a
 * `{lang: text}` map; we prefer the requested language, then English, then
 * Italian, then any string present, and finally the empty string when the value
 * is not a usable translation object at all (null, array, or a scalar).
 */
export function localizedScenarioText(value: unknown, language: string): string {
    if (value === null || typeof value !== 'object' || Array.isArray(value)) return '';
    const translations = value as Record<string, unknown>;
    const requested = translations[language];
    if (typeof requested === 'string') return requested;
    if (typeof translations.en === 'string') return translations.en;
    if (typeof translations.it === 'string') return translations.it;
    return Object.values(translations).find((candidate): candidate is string => typeof candidate === 'string') ?? '';
}

/**
 * The dimension the backend actually stressed, echoed in the impact row. A valid
 * echoed dimension is trusted; anything else falls back to the dimension the UI
 * currently has selected, so a malformed echo never blanks the row's labels.
 */
export function stressImpactDimension(value: unknown, fallback: RiskScenarioDimension): RiskScenarioDimension {
    const dimension = singleValue(value);
    return dimension === 'asset_class' || dimension === 'sector' || dimension === 'geography' ? dimension : fallback;
}

/** Find the analytic result for a code, or null when the batch did not run it. */
export function resultByCode(results: RiskAnalyticResult[], analyticCode: string): RiskAnalyticResult | null {
    return results.find((result) => result.analytic_code === analyticCode) ?? null;
}

/**
 * Find a result by its instance id.
 *
 * Needed as soon as one batch runs the *same* analytic twice with different
 * parameters — the daily and monthly VaR — where `resultByCode` would keep
 * returning whichever came first and quietly label a monthly loss as daily.
 */
export function resultByInstance(results: RiskAnalyticResult[], instanceId: string): RiskAnalyticResult | null {
    return results.find((result) => result.instance_id === instanceId) ?? null;
}

/**
 * Flatten a raw data-quality issue into the typed shape the banner consumes:
 * every scalar field the API may widen to an array (`count`, the CTA fields,
 * `group_key`) is narrowed back with `singleValue`; the list fields pass through.
 */
export function normalizeQualityIssue(issue: NonNullable<RiskDataQualityReport['issues']>[number]): DataQualityIssue {
    return {
        domain: issue.domain,
        code: issue.code,
        severity: issue.severity,
        message_i18n_key: issue.message_i18n_key,
        message_params: issue.message_params as Record<string, string | number | boolean | null | undefined> | undefined,
        count: singleValue(issue.count),
        affected_asset_ids: issue.affected_asset_ids,
        affected_asset_names: issue.affected_asset_names,
        affected_fx_pairs: issue.affected_fx_pairs,
        cta_action: singleValue(issue.cta_action),
        cta_target: singleValue(issue.cta_target),
        group_key: singleValue(issue.group_key),
    };
}

/** A ratio metric to two decimals, or an em-dash when the value is absent. */
export function formatRatio(value: number | null | undefined): string {
    return value == null ? '—' : formatFixed(value, 2);
}

/**
 * An amount on a value the page states — Q17 A1, your position on the Asset Detail; the scope's worth on the Dashboard:
 * the fraction times that value. `null` without a usable value (not owned, not valued), so no amount is shown.
 * Declared exception to «the frontend computes no financial quantity» (`frontend.md`, «Financial numbers»): one
 * presentation-only multiplication of two numbers the backend gave, in one shared helper (decision 1, 25/10/2026) —
 * the one place a risk level turns a fraction into money.
 */
export function amountOnValue(fraction: number | null | undefined, value: number | null | undefined): number | null {
    if (fraction == null || !Number.isFinite(fraction) || value == null || !Number.isFinite(value) || value <= 0) return null;
    return fraction * value;
}

/**
 * A currency amount, or an em-dash when the value is absent or not finite. The
 * value may arrive as a string or an array of them (`singleValue` narrows it).
 * `locale` is optional so callers get the process default in the app but tests
 * can pin it — `Intl.NumberFormat` output otherwise depends on the host locale.
 *
 * Under privacy the digits are masked and the currency and the sign stay, like
 * every other money formatter (`maskCurrencyParts`): privacy hides the number,
 * not the currency (product owner, 2026-09-22). This formatter used to return
 * the bare placeholder on the argument that the currency labels the column; the
 * product owner's rule replaced that argument.
 *
 * The privacy check sits *after* the absence checks on purpose: an absent value
 * keeps its em-dash. Masking it would turn "there is no figure here" into "there
 * is a figure here and you may not see it", which is a different statement.
 *
 * A code `Intl` rejects (`978`, `EURO`: saved before E-18 made the writes strict,
 * and still served, since reads stay tolerant) makes `Intl.NumberFormat` throw.
 * The amount is then written with two decimals and followed by the code as
 * stored, as the lots chart does: a risk view must not break on a legacy row.
 */
export function formatCurrencyAmount(value: string | readonly (string | null)[] | null | undefined, currency: string, locale: string = uiLocale()): string {
    const scalar = singleValue(value);
    if (scalar == null) return '—';
    const amount = Number(scalar);
    if (!Number.isFinite(amount)) return '—';
    try {
        return maskCurrencyParts(new Intl.NumberFormat(locale, {style: 'currency', currency, maximumFractionDigits: 2}).formatToParts(amount));
    } catch {
        return `${maskFormattedNumber(amount.toLocaleString(locale, {minimumFractionDigits: 2, maximumFractionDigits: 2}))} ${currency}`;
    }
}

/** `amount` in `currency` with exactly `digits` decimals, masked; the fallback of `formatCurrencyAmount` for a code Intl rejects. */
function currencyWithDigits(amount: number, currency: string, digits: number, locale: string): string {
    try {
        return maskCurrencyParts(new Intl.NumberFormat(locale, {style: 'currency', currency, minimumFractionDigits: digits, maximumFractionDigits: digits}).formatToParts(amount));
    } catch {
        return `${maskFormattedNumber(amount.toLocaleString(locale, {minimumFractionDigits: digits, maximumFractionDigits: digits}))} ${currency}`;
    }
}

/** The compact text of an amount (DF-8h-5) and the decimals of its whole value; null for an absent or invalid one. */
function compactAmountDigits(value: string | readonly (string | null)[] | null | undefined): {compact: string; shownDigits: number; wholeDigits: number} | null {
    const scalar = singleValue(value);
    if (scalar == null) return null;
    const counts = decimalDigitCounts(String(scalar).trim());
    const compact = counts === null ? null : compactDecimalText(counts.stripped, 2);
    if (counts === null || compact === null) return null;
    return {compact, shownDigits: compact.split('.')[1]?.length ?? 0, wholeDigits: counts.stripped.split('.')[1]?.length ?? 0};
}

/**
 * An amount of a table (DF-8h-5: the tornado's «impact»), compact: 2 decimals, or the first 2 significant digits of an
 * amount under a cent, half-up on its text; masked as `formatCurrencyAmount`, «—» when absent.
 */
export function formatCompactCurrencyAmount(value: string | readonly (string | null)[] | null | undefined, currency: string, locale: string = uiLocale()): string {
    const parts = compactAmountDigits(value);
    return parts === null ? '—' : currencyWithDigits(Number(parts.compact), currency, parts.shownDigits, locale);
}

/** What «Copy» takes for `formatCompactCurrencyAmount`: the whole value when digits were dropped; null otherwise, or masked. */
export function compactCurrencyAmountCopy(value: string | readonly (string | null)[] | null | undefined, currency: string, locale: string = uiLocale()): string | null {
    const parts = compactAmountDigits(value);
    if (parts === null || parts.wholeDigits <= parts.shownDigits || shouldMaskAmount('personal')) return null;
    return currencyWithDigits(Number(singleValue(value)), currency, Math.min(parts.wholeDigits, 20), locale);
}

/**
 * Shift an ISO `YYYY-MM-DD` date by `days` (UTC-anchored so it never drifts
 * across a timezone boundary), used to label the simulation horizon axis. An
 * unparseable base date degrades to a stable `day-N` label rather than throwing.
 */
export function addDays(baseDate: string, days: number): string {
    const parsed = new Date(`${baseDate}T00:00:00Z`);
    if (Number.isNaN(parsed.getTime())) return `day-${days}`;
    parsed.setUTCDate(parsed.getUTCDate() + days);
    return parsed.toISOString().slice(0, 10);
}

/** The state `buildBaseAnalytics` needs, decoupled from the store and catalog. */
export interface BaseAnalyticsContext {
    appliedRiskFreePercent: number;
    /** True when the backend advertises `code` for the current scope in `mode`. */
    hasCapability: (code: string, mode: RiskMode) => boolean;
    /**
     * Opt-in, per call site, never a default.
     *
     * Only the four-level composition asks for the drawdown summary, because it
     * is the only surface that renders it. Turning it on here for everyone would
     * silently change what Asset Detail puts on the wire — a parked surface —
     * from a shared helper three files away. The asset-detail E2E asserts an
     * exact set of requested analytic codes and would catch it, which is the
     * point: the net is right and the default would have been wrong.
     */
    includeDrawdownSummary?: boolean;
    /**
     * Adds a second historical VaR over a ~1-month horizon, alongside the daily one.
     *
     * L1 puts a bad day and a bad month on the same scale, and the month may not
     * be the day scaled by √21: that would be a model, and L1 states only what the
     * sample actually did. The backend compounds real overlapping windows
     * (`horizon_compounded_returns`), so this is a second observation, not an
     * extrapolation — which is why it costs a second request.
     */
    includeMonthlyVar?: boolean;
    /**
     * Adds the risk/return pair for the composition held today: the KPI wave a
     * second time on the backtest series, plus the per-asset scatter points.
     *
     * Opt-in for the same reason as the two above, and with a sharper edge. L3
     * asks "am I being paid for this risk" in the present tense, so it needs a
     * Sharpe, a Sortino and a beta that share one perimeter. The historical and
     * current-composition perimeters can disagree on those ratios by more than
     * half their own value, so mixing them is not untidy — it prints two
     * incompatible claims on one row.
     *
     * Only the level panel renders either, so only the level panel pays. Asset
     * Detail and the asset-set panel keep the wire they have.
     */
    includeCurrentCompositionRiskReturn?: boolean;
    /**
     * Adds the asset's rates scenario (RN-25, `rate_shock`), every step of the page at once (`RATE_SHOCK_STEPS`): its
     * answer says whether the profile holds a duration, so the page knows from it whether to offer the tool, and
     * switching between the steps asks nothing. The capability gate keeps it on the asset scope.
     */
    includeRateShock?: boolean;
    /**
     * Adds the five per-asset analytics an asset set can answer.
     *
     * **Opt-in like the three above**, and for a sharper reason than tidiness:
     * the five codes are `ASSET_SET`-only, so on any other scope the capability
     * gate would drop them anyway and the flag would be decoration. It exists so
     * that the two comparison levels ask for the identical set and share one
     * flight — `queryRisk` caches and de-duplicates on the canonical request.
     *
     * 🔑 Clause ⓪ of the asset-set contract asks for *one preparation per
     * request*, and the backend's half of it is measured: `RiskService.execute`
     * prepares the joint series once per request, from the scope, window and
     * currency — never from the analytics list. So sections that ask different
     * questions over the same scope and window still get the same joint calendar,
     * and their figures stay commensurable even when they travel separately.
     */
    includeAssetSetLevels?: boolean;
    /**
     * Only L1°'s share of the per-asset wave: the two VaR horizons and the drawdown.
     * Never the comparison, whatever the benchmark: the developer decided (02/10) that
     * L1° is measured without it, because a benchmark prepared inside the request joins
     * the joint window and would move L1°'s figures for an instrument L1° does not show.
     */
    includeAssetSetLossLevels?: boolean;
    /** Only L3°'s share: the KPI, the risk/return pair and, with a benchmark, the comparison. */
    includeAssetSetPaidLevels?: boolean;
    /**
     * The shared L3 benchmark, when one is chosen — possibly one of the selected assets
     * (D371). Drives `asset_set_comparison` inside the same request — see the note where
     * it is added.
     */
    assetSetBenchmarkId?: number | null;
}

/**
 * Horizon of L1's "bad month" row, in calendar days. The backend compounds it over
 * the observations the series holds in 30 days at its observed frequency — 21 for a
 * series quoted on trading days, 30 for one quoted every day — and publishes that
 * count as `horizon_observations`.
 */
export const MONTHLY_VAR_HORIZON_DAYS = 30;

/** Instance id of the 1-day base VaR. */
export const DAILY_VAR_INSTANCE = 'base-historical-historical_var';

/** Instance id of the ~1-month base VaR, distinct so the two never get mixed up. */
export const MONTHLY_VAR_INSTANCE = 'base-historical-historical_var-monthly';

/** The two horizons of the per-asset VaR, kept apart for the same reason as the singular pair. */
export const ASSET_SET_DAILY_VAR_INSTANCE = 'base-historical-asset_set_var';
export const ASSET_SET_MONTHLY_VAR_INSTANCE = 'base-historical-asset_set_var-monthly';

/**
 * The per-asset KPI the lab's «How did each one move?» table reads (RN-19), in L1°'s request: its best day, Omega and
 * positive days sit beside the best 30 days and the largest rally of L1°'s own analytics, so the row must come from one
 * calendar — L1°'s, which no benchmark joins. L3°'s KPI rides with the benchmark and may be measured on a narrower one.
 */
/**
 * The yield moves of the asset's rates scenario (RN-25; the consultant, 18/11/2026): half a point, one point and two
 * points, up and down, as decimal ratios. The backend refuses any move past two points.
 */
export const RATE_SHOCK_STEPS: readonly number[] = [0.005, 0.01, 0.02, -0.005, -0.01, -0.02];

export const ASSET_SET_MOVE_KPI_INSTANCE = 'base-historical-asset_set_kpi-move';

/**
 * The base analytics the panel requests for a mode, keeping only those the
 * backend advertises for the current scope:
 * - `historical` → KPI (seeded with the applied risk-free rate), correlation,
 *   1-day 95% historical VaR, and — only when the call site opts in — the
 *   drawdown summary;
 * - `current_composition` → risk contribution.
 * A capability the catalog does not list is silently omitted, so the request
 * never asks for something the backend cannot compute — `drawdown_summary`, for
 * one, does not accept an asset set, because there is no single primary series
 * to draw down.
 */
export function buildBaseAnalytics(mode: RiskMode, ctx: BaseAnalyticsContext): RiskAnalyticRequest[] {
    const analytics: RiskAnalyticRequest[] = [];
    const add = (code: string, parameters: RiskAnalyticParameters = {}, instanceId?: string) => {
        if (ctx.hasCapability(code, mode)) {
            analytics.push(buildRiskAnalyticRequest(instanceId ?? `base-${mode}-${code}`, code, parameters));
        }
    };
    if (mode === 'historical') {
        add('historical_kpi', riskFreeParameters(ctx.appliedRiskFreePercent));
        add('correlation');
        add('historical_var', {confidence_level: 0.95, horizon_days: 1}, DAILY_VAR_INSTANCE);
        if (ctx.includeMonthlyVar) {
            add('historical_var', {confidence_level: 0.95, horizon_days: MONTHLY_VAR_HORIZON_DAYS}, MONTHLY_VAR_INSTANCE);
        }
        if (ctx.includeDrawdownSummary) add('drawdown_summary');
        // L1°'s share and L3°'s share of the per-asset wave. The union is the order the
        // single request has always had — kpi, the two VaRs, drawdown, risk/return,
        // comparison — so a caller asking for both still sends today's request byte for byte.
        const lossLevels = ctx.includeAssetSetLevels === true || ctx.includeAssetSetLossLevels === true;
        const paidLevels = ctx.includeAssetSetLevels === true || ctx.includeAssetSetPaidLevels === true;
        if (lossLevels || paidLevels) {
            // The per-asset wave. Every code is `ASSET_SET`-only, so `add`'s
            // capability guard makes this block inert on every other scope.
            //
            // The risk-free rate is threaded into the KPI exactly as the singular
            // wave threads it: Sharpe and Sortino are charged against the reader's
            // setting, not against a constant this file chose.
            if (paidLevels) add('asset_set_kpi', riskFreeParameters(ctx.appliedRiskFreePercent));
            if (lossLevels) {
                add('asset_set_var', {confidence_level: 0.95, horizon_days: 1}, ASSET_SET_DAILY_VAR_INSTANCE);
                // The bad month is compounded by the backend over real overlapping
                // windows, never scaled from the bad day — the same second observation
                // the singular L1 pays for, for the same reason.
                add('asset_set_var', {confidence_level: 0.95, horizon_days: MONTHLY_VAR_HORIZON_DAYS}, ASSET_SET_MONTHLY_VAR_INSTANCE);
                add('asset_set_drawdown');
                // The move table's KPI, on this calendar (RN-19). When one request carries both levels (the union), the
                // KPI already in it is on that same calendar and is read instead: the union stays byte for byte.
                if (!paidLevels) add('asset_set_kpi', riskFreeParameters(ctx.appliedRiskFreePercent), ASSET_SET_MOVE_KPI_INSTANCE);
            }
            // The rate of the line through a selected benchmark: the rate alone, a target is refused here (422).
            if (paidLevels) add('asset_set_risk_return', {risk_free_annual_rate: annualRiskFreeRate(ctx.appliedRiskFreePercent)});
            // 🔴 The benchmark rides in **this** request, not in one of its own.
            //
            // `RiskAssetSetComparisonOutput` publishes the reference's own
            // volatility and expected return so a scatter can place it beside the
            // holdings, and its docstring says why that is sound: "the reference
            // is prepared inside the same request as the scope". Asking for it
            // separately would prepare it against a joint calendar that does not
            // include the selection — the benchmark dot would then land on a
            // chart whose other dots were measured over different dates, which is
            // the failure `l3Helpers.buildRiskReturnPoints` already documents at
            // length for the singular case: "the dot would land in a place no
            // measurement puts it, on a chart that still looks right".
            //
            // The reference may also be one of the selected assets (D371): the engine
            // keeps it in the selection, measures it like the others and leaves it out
            // of the comparison's `items` — the payload validator still refuses a
            // yardstick among the measured, and it never is one.
            //
            // L3°'s share only: L1°'s request never carries the benchmark, so it never
            // joins L1°'s window.
            //
            // It also states the reference's own Sharpe and Sortino, charged the same rate and
            // target as the KPI beside it, so the benchmark's row reads the reader's setting.
            if (paidLevels && ctx.assetSetBenchmarkId != null) {
                add('asset_set_comparison', {
                    comparison_asset_id: ctx.assetSetBenchmarkId,
                    ...riskFreeParameters(ctx.appliedRiskFreePercent),
                });
            }
        }
    } else {
        add('risk_contribution');
        if (ctx.includeRateShock) add('rate_shock', {yield_changes: [...RATE_SHOCK_STEPS]});
        if (ctx.includeCurrentCompositionRiskReturn) {
            // Same params as the historical wave: the risk-free rate is a property of
            // the reader's setting, not of the series it is charged against.
            add('historical_kpi', riskFreeParameters(ctx.appliedRiskFreePercent));
            // Each point carries its own Sharpe and Sortino, charged the same rate and target as
            // the KPI above, so a holding's row and the portfolio's cards read one setting.
            add('asset_risk_return', riskFreeParameters(ctx.appliedRiskFreePercent));
        }
    }
    return analytics;
}
