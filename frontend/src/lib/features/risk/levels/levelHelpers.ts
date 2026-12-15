/**
 * Pure logic for the four risk levels.
 *
 * Everything here is a plain function over plain data: no runes, no stores, no
 * components. That is deliberate — it is the part of the four levels that can be
 * asserted without mounting anything, and it keeps each level component down to
 * markup plus a handful of `$derived` reads.
 */
import type {RiskAnalyticResult} from '$lib/features/risk/riskStore.svelte';
import {singleValue} from '$lib/features/risk/riskTypes';

import {DAILY_VAR_INSTANCE, MONTHLY_VAR_INSTANCE, resultByCode, resultByInstance} from '../riskAnalysisHelpers';
import {errorDisplayCode} from './errorDisplayCode';
import {warningAssetIds, warningReason, warningSentence, type WarningTranslator} from './warningSentence';

// Provenance lives in its own module — this file is at its size ceiling and the
// subject is a separate one — but consumers keep a single door onto the level
// helpers, so it is re-exported rather than imported from two places.
export type {LevelMetadataRow} from './levelMetadata';
export {levelMetadata, translateOrRaw} from './levelMetadata';
export type {RiskResultWarning, WarningTranslator} from './warningSentence';
export {warningSentence} from './warningSentence';
export {errorDisplayCode, RESOURCE_LIMIT_REMEDIES} from './errorDisplayCode';

/**
 * View a value as a plain record without discarding anything.
 *
 * Deliberately not `numberRecord`, which keeps only numeric entries: L1 reads a
 * peak *date* and L2 reads an *array* of items, and both would silently vanish.
 */
export function record(value: unknown): Record<string, unknown> {
    if (value === null || typeof value !== 'object' || Array.isArray(value)) return {};
    return value as Record<string, unknown>;
}

/** A finite number, or null for anything else — including `NaN` and `Infinity`. */
export function finite(value: unknown): number | null {
    return typeof value === 'number' && Number.isFinite(value) ? value : null;
}

/**
 * The output of a result that produced one, `ok` or `partial` alike.
 *
 * `partial` is not an exotic state: the server returns it whenever a degrading
 * warning fired, an asset was excluded for want of a usable series, or the data
 * quality was anything but clean (`success_result`, `risk/results.py`). A portfolio with one
 * unpriceable holding is `partial`. Refusing it would blank every level for a
 * reader whose answer is merely incomplete — and it would blank L2 exactly in
 * the case L2 exists to explain, since `cash_weight` is where those excluded
 * assets go.
 *
 * So the numbers are read, and `degradedResults` says out loud that they are
 * partial. Showing less than everything is fine; showing nothing, or showing
 * everything as if it were whole, is not.
 */
export function okOutput(result: RiskAnalyticResult | null): Record<string, unknown> | null {
    if (!result || !result.output) return null;
    if (result.status !== 'ok' && result.status !== 'partial') return null;
    return record(result.output);
}

/** A measurement that did not come back whole, and which way it fell short. */
export interface ResultHealth {
    /**
     * Identity of the measurement, and the only field unique per entry.
     *
     * `analytic_code` is **not** unique: L1 asks for `historical_var` twice, at
     * one day and at one month, and the two are told apart solely by instance.
     * Keying a list by the code would therefore collide precisely when both
     * horizons fail — the case the disclosure exists for.
     */
    instanceId: string;
    code: string;
    status: 'partial' | 'unavailable' | 'failed';
    /**
     * i18n key naming this measurement, when the analytic name would be ambiguous.
     *
     * Two `historical_var` instances both render as "Historical VaR", which tells
     * the reader that a VaR is missing but not *which* — and the whole point of
     * L1's scale is that a day and a month are not interchangeable.
     */
    label?: string;
}

/**
 * Every result in a wave that is not whole.
 *
 * Exists because omission is not disclosure. A level that simply leaves out the
 * rung it could not compute shows a shorter list, and a shorter list is
 * indistinguishable from a portfolio that has less to say. The reader cannot
 * tell "not computed" from "not applicable" — and of the two, only one is worth
 * retrying.
 *
 * Callers pass **only the results their level actually renders**: disclosing a
 * fault under a question that never consulted it is not transparency, it is a
 * false accusation the reader has no way to check.
 */
export function degradedResults(results: ReadonlyArray<RiskAnalyticResult | null | undefined>, labels: Readonly<Record<string, string>> = {}): ResultHealth[] {
    const health: ResultHealth[] = [];
    for (const result of results) {
        if (!result) continue;
        const status = result.status;
        if (status === 'partial' || status === 'unavailable' || status === 'failed') {
            const label = labels[result.instance_id];
            health.push(label ? {instanceId: result.instance_id, code: result.analytic_code, status, label} : {instanceId: result.instance_id, code: result.analytic_code, status});
        }
    }
    return health;
}

/** One reason a wave did not come back whole, as a finished sentence. */
export interface ResultReason {
    /** Stable identity for keying; the message may repeat across analytics. */
    key: string;
    /** The warning's sentence: from the backend's key and values when a translator is given,
     *  otherwise the backend's own words. */
    message: string;
    /** How many results carried this same sentence. */
    occurrences: number;
    /** The cause the warnings state in `details.reason` — for an exclusion, `no_price_source` is a
     *  permanent one. Absent when a warning of the sentence states none, or another one. */
    reason?: string;
    /** The assets the warnings are about, as the backend names them in the sentence. Absent when a
     *  warning of the sentence names none, names them in a form that cannot be trusted, or names others. */
    assetIds?: number[];
}

/**
 * The reasons behind a degraded wave, deduplicated but counted.
 *
 * `degradedResults` says *that* a measurement fell short; this says *why*. Status
 * without cause leaves the reader's real question — "can I trust this number?" —
 * open while appearing to have answered it.
 *
 * Two deliberate choices:
 *
 * **Nothing is filtered on `degrades_result`.** That flag decides the *status*,
 * which is already on screen, and it is not a synonym for "worth reading". The
 * warnings that set it to `false` say what the status cannot: that an asset's
 * sector metadata was missing and it was treated as "Other" at 100% — the number
 * is not degraded, the *meaning* of a sector shock computed that way is — or that
 * a total loss leaves no gain to recover from (`total_loss_no_recovery`, with no
 * recovery figure on screen). Hiding them would withhold exactly the sentence that
 * explains what is on screen, or missing from it.
 *
 * **Translated only through the backend's own key.** With a translator, each
 * sentence comes from the warning's `message_i18n_key` and `message_params` (see
 * `warningSentence`); without one, or when the key does not resolve, it is the
 * backend's English sentence, verbatim. No key is ever built here from a code:
 * that was the defect of the legacy frame, where an unseen value printed its own
 * key on screen — and where a code-named key with arguments showed its braces.
 *
 * Note that a `partial` with **no** warnings at all is ordinary, not a bug:
 * `success_result` (`risk/results.py`) also turns a wave partial for context exclusions, excluded
 * assets, or data quality — each disclosed by its own surface.
 */
export function resultReasons(results: ReadonlyArray<RiskAnalyticResult | null | undefined>, translate?: WarningTranslator): ResultReason[] {
    const byMessage = new Map<string, ResultReason>();
    for (const result of results) {
        if (!result) continue;
        for (const warning of result.warnings ?? []) {
            const message = warningSentence(warning, translate);
            if (!message) continue;
            const reason = warningReason(warning);
            const assetIds = warningAssetIds(warning);
            const existing = byMessage.get(message);
            // Deduplicated by the sentence rather than by `code`, because the
            // sentence *is* what is shown: printing it twice would read as a
            // rendering fault, not as "two assets". The arity is kept in
            // `occurrences` so it is published instead of lost.
            if (existing) {
                existing.occurrences += 1;
                // A merged sentence keeps a cause or a list of assets only while every warning
                // behind it agrees, and never takes one back: the untranslated fallback words
                // every exclusion alike, and a permanent cause read off one of them could be
                // an occasional cause of another.
                if (existing.reason !== reason) delete existing.reason;
                if (existing.assetIds && !sameAssets(existing.assetIds, assetIds)) delete existing.assetIds;
            } else {
                byMessage.set(message, {key: `${warning?.code ?? 'warning'}:${message}`, message, occurrences: 1, ...(reason === undefined ? {} : {reason}), ...(assetIds === undefined ? {} : {assetIds})});
            }
        }
    }
    return [...byMessage.values()];
}

/** Whether two warnings name the same assets, in whatever order. */
function sameAssets(left: readonly number[], right: readonly number[] | undefined): boolean {
    if (!right) return false;
    const a = new Set(left);
    const b = new Set(right);
    return a.size === b.size && [...a].every((id) => b.has(id));
}

/**
 * The error codes of results that failed outright, deduplicated, in arrival order.
 *
 * **Codes, never sentences.** `resultReasons` above carries finished
 * sentences — translated from the backend's key, or the backend's own words —
 * and mixing identifiers into that list would make its contract unreadable: a
 * caller could no longer tell which entries it may show as they are. So the two
 * travel separately, and this one carries the *identifier* while the rendering
 * layer owns the wording. A size limit's identifier carries its remedy
 * (`errorDisplayCode`), because the remedy is what its sentence says.
 *
 * ⚠️ Read through `singleValue`, exactly as `RiskResultFrame` does. The field
 * is typed as a value *or a list* by the generated client, so `result.error.code`
 * happens to work on today's payload and returns `undefined` the day one arrives
 * wrapped — disclosing nothing, silently.
 *
 * Why this exists at all: the levels decide their empty state from the *shape of
 * the derived rows*, so "out of scope", "not enough history", "no result" and
 * "the answer has not arrived yet" all render one sentence — and that sentence
 * blames the user's data for a limit of the analytic. The legacy frame told the
 * truth here, and the redesign lost it.
 */
export function resultErrorCodes(results: ReadonlyArray<RiskAnalyticResult | null | undefined>): string[] {
    const codes: string[] = [];
    for (const result of results) {
        if (!result) continue;
        const code = errorDisplayCode(singleValue(result.error));
        if (code === null || codes.includes(code)) continue;
        codes.push(code);
    }
    return codes;
}

/**
 * One backend error code as a sentence, falling back rather than leaking the key.
 *
 * ⚠️ `translated === key` is the whole mechanism, and it is not a precaution:
 * `svelte-i18n` returns the key itself when no message exists, so without this
 * comparison an error code the backend gains tomorrow prints `risk.errors.foo`
 * on screen. That is the defect recorded at the return-basis line of `RiskResultFrame`, which is why
 * this is a function with tests rather than three lines inlined in a component.
 *
 * The translator is **passed in** rather than imported. `$t` is a store, and a
 * module reading it through `get()` computes the sentence once, at derivation
 * time: the text would then survive a language change unchanged until the data
 * happened to move. Taking it as an argument keeps the call inside the caller's
 * reactive scope, where switching locale re-runs it.
 */
export function translateErrorCode(code: string | null | undefined, translate: (key: string) => string, fallbackKey: string): string {
    if (!code) return translate(fallbackKey);
    const key = `risk.errors.${code}`;
    const translated = translate(key);
    return translated === key ? translate(fallbackKey) : translated;
}

/**
 * Which asset the comparison figures were actually computed against.
 *
 * Read from the **answer**, never from the picker. The two disagree for as long
 * as a run is in flight, and during that window a label taken from the picker
 * would put the newly chosen benchmark's name under a beta still measured
 * against the previous one — a mislabelled number, which reads as a right answer
 * rather than as a missing one.
 */
export function comparedAssetId(result: RiskAnalyticResult | null | undefined): number | null {
    const output = okOutput(result ?? null);
    return finite(output?.comparison_asset_id);
}

/**
 * The value `return_basis` carries when the series is a backtest, not a report.
 *
 * Compared as a **literal string**, never as an enum member: C's
 * `RiskReturnBasis.CURRENT_COMPOSITION_BACKTEST` does not exist in this tree yet,
 * so importing it would not compile — while the wire has always carried a plain
 * string. The comparison is therefore correct *before* the integration, where it
 * simply never matches and nothing appears, and correct *after* it, with nobody
 * having to come back and change it.
 */
export const BACKTEST_RETURN_BASIS = 'current_composition_backtest';

/**
 * Whether the historical series stopped being a record of what happened.
 *
 * With a slice active, the backend cannot use the report's TWRR — that filters by
 * broker only — so it recomposes the series from **today's weights**. The two
 * answer different questions: TWRR says *how it actually went*, a weighted
 * recomposition says *how today's composition would have gone*. The second is a
 * backtest, and a backtest presented as a report is a wrong answer that reads as
 * a right one.
 *
 * Read across the whole wave rather than from one result, because the basis is a
 * property of the series every historical analytic consumed — so the notice
 * belongs above all of them, not inside the one that happened to be inspected.
 */
export function backtestDeclared(results: ReadonlyArray<RiskAnalyticResult | null | undefined>): boolean {
    for (const result of results) {
        if (!result) continue;
        const metadata = record(result.metadata);
        if (metadata.return_basis === BACKTEST_RETURN_BASIS) return true;
    }
    return false;
}

/**
 * Which side of zero a field states its losses on.
 *
 * The backend carries **two opposite conventions**, each self-consistent and
 * mutually contradictory: `RiskKpiOutput.max_drawdown` is constrained `le=0`,
 * `RiskVarCvarOutput.value_at_risk` is constrained `ge=0`. Neither is wrong —
 * but L1 stacks them in one column, so it must pick one and convert at the read.
 */
export type LossSign = 'negative' | 'positive';

/**
 * Read a loss as a positive magnitude, honouring the field's declared convention.
 *
 * The convention is **declared per field, never sniffed from the value**. A bare
 * `Math.abs` would look equivalent and is not: it silently rescues a number that
 * contradicts its own contract, so a `le=0` field arriving positive would render
 * as a plausible loss instead of as a fault. The server validates its side, but a
 * *fixture* is not validated by Pydantic — and a mock that drifts from the schema
 * does not fail, it reassures.
 *
 * A contradiction therefore reads as **absent**, which L1 already knows how to
 * render, rather than as a number nobody can distinguish from a real one.
 */
export function lossMagnitude(value: unknown, sign: LossSign): number | null {
    const raw = finite(value);
    if (raw === null) return null;
    if (raw === 0) return 0;
    return raw < 0 === (sign === 'negative') ? Math.abs(raw) : null;
}

/* ------------------------------------------------------------------ L1 --- */

/**
 * One rung of L1's scale of harm.
 *
 * `loss` is a **positive magnitude** — the sign lives in the
 * presentation, not in the datum, because the whole section is about losses and
 * a column of minus signs carries no information.
 */
export interface HurtRow {
    /** Stable id, used for the test id, the i18n key and the doc link. */
    id: 'day' | 'month' | 'worst';
    /** The headline loss as a positive fraction, e.g. `0.018` for −1,8%. */
    loss: number;
    /** Days the worst fall lasted; only the `worst` row has it. */
    durationDays: number | null;
    /**
     * Gain needed to get back to the prior peak, as a positive fraction: the backend's
     * `maximum_drawdown_trough_to_peak_ratio` (P19, rule 10), as it comes. Null when the
     * backend has none — a total loss — or when the depth came from the KPI, which carries
     * no recovery: there is no fallback.
     */
    requiredRecovery: number | null;
    /**
     * The stretch of days the row's figure is about, when the backend names it (F-6, testlist 1.3): for `worst`, from the
     * peak the fall started at to its trough; for `month`, the worst window the series really went through (`worst_horizon`),
     * first and last day. The `day` row has its own date, the worst realization's (`buildTailMeasures`). ISO dates, as they come.
     */
    period: {from: string; to: string} | null;
    /** `worst` only: the day a recovered fall got back to its peak (CF-6b), ISO; null while it is open or unnamed. */
    recoveryDate: string | null;
    /**
     * `month` only: the compounded return of that worst window as a positive loss. The row's headline is the average of the worst
     * 5 % of the windows, which no single month ever printed; this is the one a reader can look up in `period`.
     */
    worstSeen: number | null;
}

/** The worst fall's recovery day: only a recovered episode of the summary names one. */
function recoveryDay(output: Record<string, unknown> | null | undefined): string | null {
    const day = output?.maximum_drawdown_recovery_date;
    return output?.maximum_drawdown_recovery_status === 'recovered' && typeof day === 'string' ? day : null;
}

/** A pair of ISO dates from the payload, in order, or null: a lone date would point at a stretch nobody stated. */
function datePeriod(from: unknown, to: unknown): {from: string; to: string} | null {
    return typeof from === 'string' && typeof to === 'string' && from <= to ? {from, to} : null;
}

/**
 * Build L1's rows from the base wave.
 *
 * Rules that are not negotiable, and why:
 * - the **CVaR leads** and the VaR follows: a VaR states a threshold and then
 *   says nothing whatsoever about how bad things are beyond it, which is the
 *   half the reader actually cares about;
 * - a rung whose analytic failed or never ran is **omitted**, never zero-filled:
 *   an absent measurement and a measurement of zero are different claims;
 * - the order is fixed day → month → worst, because the point of the section is
 *   that the three are on *different scales* and the scale must be legible.
 */
export function buildHurtRows(historicalResults: RiskAnalyticResult[]): HurtRow[] {
    const rows: HurtRow[] = [];

    /** The worst window of a monthly row; the daily row has the worst realization's date instead. */
    const monthWindow = (id: 'day' | 'month', output: Record<string, unknown>): Pick<HurtRow, 'period' | 'worstSeen'> => {
        const window = id === 'month' ? record(output.worst_horizon) : {};
        const worstSeen = lossMagnitude(window.compounded_return, 'negative');
        // A window with no loss in it is not a "worst month" worth stating: the stretch is only named beside a loss.
        return worstSeen !== null && worstSeen > 0 ? {period: datePeriod(window.start_date, window.end_date), worstSeen} : {period: null, worstSeen: null};
    };

    const varRow = (id: 'day' | 'month', instanceId: string): void => {
        const output = okOutput(resultByInstance(historicalResults, instanceId));
        if (!output) return;
        const cvar = lossMagnitude(output.conditional_value_at_risk, 'positive');
        const value = lossMagnitude(output.value_at_risk, 'positive');
        // Both are positive magnitudes in the API. The CVaR leads; the VaR stands in only when the CVaR is absent.
        const loss = cvar ?? value;
        if (loss === null) return;
        rows.push({
            id,
            loss,
            durationDays: null,
            requiredRecovery: null,
            recoveryDate: null,
            ...monthWindow(id, output),
        });
    };

    varRow('day', DAILY_VAR_INSTANCE);
    varRow('month', MONTHLY_VAR_INSTANCE);

    // The worst fall prefers the drawdown summary, which carries the dates and
    // the duration, and falls back to the KPI, which carries the depth alone.
    const drawdown = okOutput(resultByCode(historicalResults, 'drawdown_summary'));
    const kpi = okOutput(resultByCode(historicalResults, 'historical_kpi'));
    const summaryDepth = lossMagnitude(drawdown?.maximum_drawdown, 'negative');
    const depth = summaryDepth ?? lossMagnitude(kpi?.max_drawdown, 'negative');
    if (depth !== null) {
        // Already a magnitude: the sign was consumed by its declared convention.
        const loss = depth;
        rows.push({
            id: 'worst',
            loss,
            durationDays: summaryDepth !== null ? finite(drawdown?.maximum_drawdown_duration_days) : finite(kpi?.max_drawdown_duration_days),
            // The asymmetry that makes drawdowns expensive (−50% needs +100%), as the backend states it. It belongs to
            // the summary's own depth: none when the depth came from the KPI, nor for a zero fall with nothing to recover.
            requiredRecovery: summaryDepth !== null && loss > 0 ? finite(drawdown?.maximum_drawdown_trough_to_peak_ratio) : null,
            // From the peak it fell from to the trough it reached: only the summary names them, the KPI fallback does not.
            period: summaryDepth !== null && loss > 0 ? datePeriod(drawdown?.maximum_drawdown_peak_date, drawdown?.maximum_drawdown_trough_date) : null,
            // CF-6b: the day the fall got back to its peak. The summary's own episode only: the KPI fallback names none.
            recoveryDate: summaryDepth !== null && loss > 0 ? recoveryDay(drawdown) : null,
            worstSeen: null,
        });
    }

    return rows;
}

/** The live fall from the last peak, which is a different question from the worst one. */
export interface CurrentDrawdown {
    loss: number;
    peakDate: string | null;
    durationDays: number | null;
    /** The backend's `remaining_to_peak_ratio`, as it comes; null for a total loss. */
    requiredRecovery: number | null;
}

/**
 * The drawdown the portfolio is in *right now*, or null when it sits at a peak.
 *
 * Kept apart from {@link buildHurtRows} on purpose: the rows answer "how bad has
 * it been", this answers "where am I now", and merging them would invite the
 * reader to add a historical worst case to a present position.
 */
export function buildCurrentDrawdown(historicalResults: RiskAnalyticResult[]): CurrentDrawdown | null {
    const output = okOutput(resultByCode(historicalResults, 'drawdown_summary'));
    if (!output) return null;
    const current = finite(output.current_drawdown);
    if (current === null || current >= 0) return null;
    const loss = Math.abs(current);
    const peak = output.current_peak_date;
    return {
        loss,
        peakDate: typeof peak === 'string' ? peak : null,
        durationDays: finite(output.current_drawdown_duration_days),
        requiredRecovery: finite(output.remaining_to_peak_ratio),
    };
}

/* ------------------------------------------------------------------ L2 --- */

/**
 * One asset's answer to "am I diversified like I think I am".
 *
 * `divergence` is the whole point: the gap between what a holding *weighs* and
 * how much risk it *produces*. Weight alone flatters a concentrated book; risk
 * contribution alone does not say whether that contribution is surprising.
 */
export interface DivergenceRow {
    assetId: number;
    weight: number;
    contribution: number;
    divergence: number;
}

/**
 * Weight against risk contribution, ordered by the gap between them.
 *
 * Sorted by **signed** divergence descending, so the assets that risk more than
 * they weigh come first — that is the row the reader came for. Risk-reducing
 * assets have a negative contribution and land at the bottom, which is also why
 * the chart must be a diverging bar and never a pie or a treemap: neither can
 * draw a negative slice.
 *
 * Rows whose contribution the backend could not compute are dropped rather than
 * treated as zero, which would frame an unknown as "produces no risk".
 */
export function buildDivergenceRows(contributionResult: RiskAnalyticResult | null): DivergenceRow[] {
    const output = okOutput(contributionResult);
    const items = Array.isArray(output?.items) ? output.items : [];
    const rows: DivergenceRow[] = [];
    for (const raw of items) {
        const item = record(raw);
        const assetId = finite(item.asset_id);
        const weight = finite(item.weight);
        const percentage = finite(item.percentage_contribution);
        if (assetId === null || weight === null || percentage === null) continue;
        // Both arrive as **fractions**. `percentage_contribution` is named for the
        // question it answers, not for its scale: the backend computes it as
        // `component / portfolio_volatility` (`risk_contributions_from_covariance`, `services/risk/metrics.py`), and
        // its own API test asserts the items sum to 1,0 — not to 100. Dividing by
        // a hundred here made every contribution a hundredth of itself, so every
        // holding read as a risk *reducer* and the diverging bars pointed the
        // wrong way: a 60% weight producing 65% of the risk rendered as −59,4pp.
        const contribution = percentage;
        rows.push({assetId, weight, contribution, divergence: contribution - weight});
    }
    rows.sort((a, b) => b.divergence - a.divergence || a.assetId - b.assetId);
    return rows;
}

/**
 * The single sentence L2 leads with, as data rather than prose.
 *
 * Returns the most divergent row only when the gap is worth a headline; below
 * that the honest answer is that nothing stands out, and inventing a headline
 * out of noise would be worse than staying quiet.
 */
export function leadDivergence(rows: DivergenceRow[], minimumGap = 0.05): DivergenceRow | null {
    const top = rows[0];
    if (!top || top.divergence < minimumGap) return null;
    return top;
}

/**
 * How many *independent* bets the portfolio really holds.
 *
 * The two numbers are returned **together or not at all**, and that is the whole
 * point of the type. The effective number of assets is blind to correlation:
 * ten equally weighted holdings score 10,00 whether their pairwise correlation
 * is 0 or 0,95. Shown alone it congratulates a portfolio that is one bet wearing
 * ten names — precisely the illusion L2 exists to break. The diversification
 * ratio is what notices: for those ten holdings it is `1/√(0,1 + 0,9ρ)`, so it
 * reads 3,16 at ρ = 0, about 1,35 at ρ = 0,5, and 1,02 at ρ = 0,95 — collapsing
 * to "no benefit" exactly where the other number still says ten.
 *
 * Making the pair a single nullable value means a caller *cannot* render one
 * without the other by accident. It is not a guideline if the type enforces it.
 */
export interface Concentration {
    /**
     * Concentration index, **not** a count of holdings, despite the name.
     *
     * `1/Σw²` over weights that are fractions of NAV, with cash in the
     * denominator but never a term of its own. So whenever cash is a large
     * share of NAV the positions' own weights are small, their squares smaller
     * still, and the index rises **far above the number of holdings** — it can
     * read in double figures over a mere handful of positions. The arithmetic is
     * right and the parity with AI Export (`concentration_metrics`, `broker_concentration_context.py`)
     * depends on it; the word "count" is what would be wrong. An index promises
     * no maximum, a count does — and a card whose "effective number of assets"
     * plainly exceeds the holdings listed beneath it tells the reader the
     * software is broken.
     *
     * The case is described in shape and not in figures on purpose: the mock
     * seeds its RNG per `(asset, date)` (`populate_price_history`, `populate_mock_data.py`) while the
     * window ends at `date.today()`, so a single date's price is stable forever
     * but **anything integrating over the window moves every day**. A measured
     * aggregate written here would be false tomorrow, and nothing would fail.
     *
     * Never alone, and never without the cash weight beside it.
     */
    effectiveNumberOfAssets: number;
    /** Weighted average volatility over portfolio volatility; 1,0 = no benefit. */
    diversificationRatio: number;
}

export function buildConcentration(contributionResult: RiskAnalyticResult | null): Concentration | null {
    const output = okOutput(contributionResult);
    if (!output) return null;
    const effectiveNumberOfAssets = finite(output.effective_number_of_assets);
    const diversificationRatio = finite(output.diversification_ratio);
    // Both are constrained `gt=0`; a non-positive value is a contract fault, not
    // a portfolio with zero independent bets, so it reads as absent.
    if (effectiveNumberOfAssets === null || effectiveNumberOfAssets <= 0) return null;
    if (diversificationRatio === null || diversificationRatio <= 0) return null;
    return {effectiveNumberOfAssets, diversificationRatio};
}

/**
 * What a diversification ratio means in words, for the card's caption (D5, developer's decision of 07/11/2026).
 *
 * Two numbers an example needs and the payload does not carry: how far the portfolio's volatility stands below the weighted average of
 * its holdings' (`1 − 1 / DR`: with `DR = 1.28`, about 22 % below) and the ceiling the ratio can reach with the positions measured
 * (about `√N`). Both are an illustration of the figure the backend published, never a figure of their own: nothing else reads them,
 * and the card says what the number MEANS, not how it is computed. They live here, in one place with a test, so the caption's two
 * sentences cannot disagree; if they ever have to be published numbers, the backend's `concentration` output is where they belong.
 *
 * `reduction` is a fraction in `0…1`, `0` at a ratio of 1 or below (no benefit, and a ratio under 1 is a fault, read as none).
 * `ceiling` is `null` below two positions, where the ratio has nowhere to go.
 */
export function diversificationReading(ratio: number, positions: number): {reduction: number; ceiling: number | null} {
    const reduction = Number.isFinite(ratio) && ratio > 1 ? 1 - 1 / ratio : 0;
    const ceiling = Number.isFinite(positions) && positions >= 2 ? Math.sqrt(positions) : null;
    return {reduction, ceiling};
}

/** The share of the portfolio the risk model does **not** speak for, and what it is made of. */
export interface UncoveredWeight {
    /** `cash_weight` exactly as published: the whole zero-return residual. */
    total: number;
    /** `excluded_weight` exactly as published: the holdings left without a usable price series. `null` when the payload does not state it. */
    unpriced: number | null;
    /** What the residual holds besides them — cash and value in transit —, with float noise read as none. `null` with `unpriced`. */
    cash: number | null;
}

/**
 * Below this, a weight is noise, not money: the risk service's own tolerance on weights
 * (`backend/app/services/risk/service.py`, the leverage and in-transit checks). The backend
 * publishes `cash_weight` and `excluded_weight` from two separate sums, so with no true cash
 * their difference lands a unit in the last place either side of zero — and a positive one
 * would put a «0 % cash» on screen.
 */
const WEIGHT_NOISE = 1e-9;

/**
 * The share of the portfolio the risk model does **not** speak for.
 *
 * `cash_weight` is a residual — `max(0, 1 − Σ usable weights)` — so it absorbs
 * genuine cash *and* every holding dropped for want of a usable price series.
 * Calling it "cash" on screen is false the moment one asset cannot be priced,
 * and the reader would take a modelling gap for a deliberate allocation. The
 * payload names the second part (`excluded_weight`), so the two are told apart
 * here; both published numbers are reported as published, and only the cash
 * derived from them is cleaned.
 *
 * Read from any output of today's composition that publishes the two weights —
 * `risk_contribution` (L2) and `asset_risk_return` (L3) — with no check on `kind`.
 */
export function uncoveredWeight(weightedResult: RiskAnalyticResult | null): UncoveredWeight | null {
    const output = okOutput(weightedResult);
    if (!output) return null;
    const total = finite(output.cash_weight);
    if (total === null || total < 0) return null;
    const unpriced = finite(output.excluded_weight);
    if (unpriced === null || unpriced < 0) return {total, unpriced: null, cash: null};
    const cash = total - unpriced;
    return {total, unpriced, cash: cash < WEIGHT_NOISE ? 0 : cash};
}

/* ------------------------------------------------------------------ L3 --- */

/** The risk-adjusted view: is the risk being paid for, and against what. */
export interface RiskAdjusted {
    sortino: number | null;
    sharpe: number | null;
    volatility: number | null;
    beta: number | null;
}

/**
 * Collect L3's figures.
 *
 * Sortino comes first everywhere it is shown: Sharpe divides by total
 * volatility, so it penalises violent *rises* exactly as it penalises falls,
 * which flatters a flat portfolio over a lumpy but rewarding one. Sharpe still
 * appears, quietly, because it is the number most readers have seen elsewhere
 * and omitting it would read as hiding it. Neither is rendered as a grade.
 */
export function buildRiskAdjusted(historicalResults: RiskAnalyticResult[], comparisonResult: RiskAnalyticResult | null): RiskAdjusted {
    const kpi = okOutput(resultByCode(historicalResults, 'historical_kpi'));
    const comparison = okOutput(comparisonResult);
    return {
        sortino: finite(kpi?.sortino),
        sharpe: finite(kpi?.sharpe),
        volatility: finite(kpi?.volatility),
        beta: finite(comparison?.beta),
    };
}

/**
 * How the portfolio did against the benchmark (CF-6b): three figures of `RiskComparisonOutput`, under the picker.
 *
 * - `activeReturn`: the portfolio's compounded return over the period minus the benchmark's, **not annualized**, read
 *   as percentage points;
 * - `trackingError`: how far the two series drift apart, annualized;
 * - `informationRatio`: the annualized excess per unit of tracking error, as the engine sent it.
 *
 * The first is over the period and the other two are annualized, so the ratio of the first two is in general not the
 * third: nothing here derives one figure from the others, and an information ratio the engine could not measure (a zero
 * tracking error) stays null. Null as a whole when the comparison did not answer or carries none of the three.
 */
export interface ActiveMeasures {
    activeReturn: number | null;
    trackingError: number | null;
    informationRatio: number | null;
    /** CF-6c: each side's return over the window of the pairs, as the engine sent them; their gap is `activeReturn`. */
    primaryReturn: number | null;
    comparisonReturn: number | null;
    /** CF-6c: that window, ISO days, for the caption under the three boxes. */
    periodStart: string | null;
    periodEnd: string | null;
}

/** An ISO day (`YYYY-MM-DD`) as the engine sends it, or null for anything else. */
export function isoDay(value: unknown): string | null {
    return typeof value === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(value) ? value : null;
}

export function buildActiveMeasures(comparisonResult: RiskAnalyticResult | null): ActiveMeasures | null {
    const comparison = okOutput(comparisonResult);
    if (!comparison) return null;
    const activeReturn = finite(comparison.active_return);
    const trackingError = finite(comparison.tracking_error);
    const informationRatio = finite(comparison.information_ratio);
    if (activeReturn === null && trackingError === null && informationRatio === null) return null;
    return {
        activeReturn,
        trackingError,
        informationRatio,
        primaryReturn: finite(comparison.primary_cumulative_return),
        comparisonReturn: finite(comparison.comparison_cumulative_return),
        periodStart: isoDay(comparison.period_start),
        periodEnd: isoDay(comparison.period_end),
    };
}
