/**
 * Shared scaffolding for the risk E2E specs: the engine's answers.
 *
 * One stub for every spec that mocks the risk engine — `risk-analysis.spec.ts`, `risk-asset-detail.spec.ts`,
 * `asset-picker-readable.spec.ts` and `press-no-select.spec.ts` — so a payload field added for one test reaches them
 * all. Two copies drifted once: a field added here never reached the Dashboard's tests, which read their own copy.
 * What a single spec needs beside the engine's answers (the eligibility engine, a held price poll) stays in that spec,
 * since each installs its own routes for those.
 *
 * ⚠️ `resultFor` encodes the SHAPE OF THE RISK PAYLOAD. When the backend
 * changes that shape — the underwater series and histogram bins (K1), the
 * acquired KPIs (K8) — this mock has to change with it. Otherwise the specs
 * keep passing while serving a payload the backend no longer produces, and a
 * stale mock does not fail: it reassures.
 *
 * ⚠️ This module is ADDITIVE for the specs that import it: whatever they import may be extended, never removed and
 * never renamed without moving it too.
 */
import {expect, type Locator, type Page} from '../fixtures/playwright';

import {navigateTo} from '../fixtures/auth-helpers';

export type RiskScope = {kind: 'asset'; asset_id: number} | {kind: 'asset_set'; asset_ids: number[]} | {kind: 'portfolio'; broker_ids?: number[] | null};

export interface RiskAnalyticRequest {
    instance_id: string;
    analytic_code: string;
    parameters?: Record<string, unknown>;
}

export interface RiskRequest {
    scope: RiskScope;
    date_range: {start: string; end?: string | null};
    target_currency: string;
    mode: 'historical' | 'current_composition';
    composition_policy?: 'current_buy_and_hold' | null;
    analytics: RiskAnalyticRequest[];
}

/** What a test asks of the engine's answers; every option is opt-in, and absent leaves the payload as it is. */
export interface RiskMockOptions {
    unavailableVar?: boolean;
    /**
     * The risk/return tracks over time (release 1.5, Trajectory): the catalog publishes their four layers and they are
     * answered (`trajectoryAnswer`). Absent, the Dashboard and the broker's page draw L3 over the whole period.
     */
    trajectory?: boolean;
    /**
     * Shapes the *portfolio* historical replay the way the engine answers when the
     * window's edges leave holdings out (D372). Since 24/09 the engine excludes on
     * its own every holding whose quotes do not cover the window, so there is no
     * longer a question for the reader to answer — only a block to read:
     *
     *  - `'partial'`: a late listing (holding 1, 0.6 of the value) and a holding
     *    with no price in the window (holding 3, 0.05) are left out, carried as cash
     *    at zero return, and together they hold more than half of the value — so
     *    the answer carries the strong warning, the two exclusion warnings, and the
     *    common period that brings the late listing back. Asked again from the
     *    late listing's first quote, the replay gets it back, as the engine would.
     *  - `'nothingLeft'`: both holdings are left out (1 starting late, 2 with no
     *    price in the window), so the engine refuses with `insufficient_history`
     *    and lists who and why in the error's details.
     *
     * The stories are told inside the replay stub (`resultFor`, `case 'stress'`).
     * Opt-in, and the asset scope is never touched: with it absent the replay
     * answers exactly as it always has, so every other test is unmoved.
     */
    replayExclusions?: 'partial' | 'nothingLeft';
    /**
     * Answers the simulation with `unavailable`, the way a busy worker, a
     * timeout or a series too short does.
     *
     * `RiskAnalyticResult.validate_status_payload` (`schemas/risk/results.py`)
     * forbids an `unavailable` result from carrying an output, so this is not
     * an unlikely corner: it is the **only** shape that branch can take. Every
     * step of L4 renders on `{#if output}`, so before the level disclosed its
     * health the reader got a blank panel with no cause — and no fixture in
     * this suite had ever produced the state that reveals it. Opt-in, so every
     * other test is unmoved.
     */
    unavailableSimulation?: boolean;
    /**
     * Warnings to hang on every result carrying one of these analytic codes.
     *
     * The wave already ships exactly one warning — `correlation` answers
     * `partial` with `E2E partial fixture` — and for as long as no level
     * rendered correlation, nothing in the four-level panel ever had a reason
     * to display. The suite was green over a surface it never reached. L2 has
     * rendered the heatmap since, so that one warning is now routed rather than
     * dropped; this option exists to put sentences on the *other* levels.
     *
     * Keyed by code rather than by instance on purpose: `historical_var` is
     * asked twice in one wave, so one entry here puts the *same sentence* on two
     * results — which is the only way to exercise the deduplication, and the
     * reason `ResultReason` carries `occurrences` at all.
     *
     * Opt-in, like `replayExclusions` above: with it absent
     * `withInjectedWarnings` hands the result straight back, so every other
     * test's payload is unchanged down to the byte.
     */
    analyticWarnings?: Record<string, Array<{code: string; message: string}>>;
    /**
     * Turns every result carrying one of these analytic codes into an outright
     * failure, with the given code.
     *
     * The twin of `analyticWarnings`, and it exists for the same reason: the
     * fixture answers **every** code the panel asks for, so no level in this
     * suite has ever rendered a failure. A level that computed nothing looked
     * identical to one whose analytic does not support the scope, and said so
     * in a sentence that blamed the reader's data.
     *
     * The code travels rather than a sentence, because that is the real
     * asymmetry: a warning arrives as backend prose shown verbatim, an error
     * arrives as an identifier the UI has to word itself. Asserting on the
     * wording is therefore asserting on the i18n catalogue — which is the point
     * of the unknown-code case, where the only correct behaviour is to *not*
     * render `risk.errors.<code>`.
     *
     * Opt-in: absent, `withInjectedError` hands the result straight back.
     */
    analyticErrors?: Record<string, string>;
    /**
     * Gives the results carrying one of these instance ids the status named here.
     *
     * Keyed by instance, unlike every sibling above, because an instance id names one request of
     * one wave (`base-<mode>-<code>`): a test asking *under which level* a measurement is disclosed
     * degrades exactly that one.
     *
     * Each status keeps a shape that
     * `RiskAnalyticResult.validate_status_payload` (`schemas/risk/results.py`)
     * accepts. `partial` keeps the output the stub answered with — a partial
     * measurement is still drawn, which is what makes it partial rather than
     * missing — and `unavailable` drops it (`output: null`) and carries an
     * `error` whose code is a real `RiskErrorCode` member: Zodios validates the
     * response, and an invented code would fail the whole wave instead of this
     * one result.
     *
     * Opt-in: absent, `withInjectedStatus` hands the result straight back.
     */
    instanceStatus?: Record<string, 'partial' | 'unavailable'>;
    /**
     * Puts this `excluded_weight` on both outputs of today's composition that
     * publish one: `risk_contribution` (L2) and `asset_risk_return` (L3).
     *
     * Both, because in one `current_composition` wave the two plugins read the
     * same `context.excluded_weight`, as they read the same `cash_weight` (see the
     * `asset_risk_return` branch of `resultFor`): one without the other would model
     * a payload the backend cannot emit, and teach L2 and L3 two portfolios under
     * one date.
     *
     * A part of the stub's `cash_weight` (0.05), never an addition to it: the
     * backend's residual, `max(0, 1 − Σ usable weights)`, already holds every
     * holding left without a series, and the items are only the usable ones — so
     * they keep summing to 0.95 and the value given here must not exceed 0.05.
     * What is left of the residual is true cash.
     *
     * What it does NOT model: a real exclusion also brings an `assets_excluded`
     * warning and a `partial` status (and names the holding in
     * `metadata.excluded_assets`, which this stub always sends empty). They are
     * left out because the test that uses this option reads the weight alone.
     *
     * Opt-in, and absent means ABSENT: without it neither output carries an
     * `excluded_weight` key at all, byte for byte the payload of every other test.
     * The L3 scatter test relies on that absence to prove that the in-app Zod
     * default fills the field with 0, so this option never writes a 0 of its own.
     */
    excludedWeight?: number;
    /**
     * Puts the concentration pair — `effective_number_of_assets` and
     * `diversification_ratio` — on the `risk_contribution` output, so L2 draws the
     * three cards a real answer gives it instead of the uncovered card alone.
     *
     * It exists for a measurement of layout. L2's cards sit in a `RiskCardGrid`,
     * `repeat(auto-fit, minmax(min(17rem, 100%), 1fr))`, and `auto-fit` collapses
     * the empty tracks: a lone card stretches across the whole level — some 900 px
     * on the desktop project — where no caption is long enough to be cut. With the
     * pair, the row holds three cards of some 300 px, near the grid's 17rem floor: the
     * width a reader with real data sees, and the only one at which "cut or wrapped"
     * is a question.
     *
     * Invented figures, like the rest of the branch, and read by no assertion; the
     * backend constrains both to be strictly positive, and that is all L2 checks
     * before drawing the two cards. 1.87 is the inverse Herfindahl of the stub's two
     * weights (0.6 and 0.35) re-taken over their own sum, as the backend computes it
     * since RN-15 (it was 2.07, cash in the denominator); 1.15 is a ratio above one,
     * which a long-only pair that is not perfectly correlated has.
     *
     * Opt-in, and absent means ABSENT: without it the output carries neither key,
     * byte for byte the payload of every other test.
     */
    concentration?: boolean;
    /**
     * Answers `comparison` as Risk's k6 answers it (06/10/2026): with `items`, one per holding the
     * comparison could measure against the benchmark, carrying that holding's beta and correlation,
     * beside the portfolio's own pair (`STUB_HOLDING_RELATIVES`).
     *
     * Holding 1 is on the list. Holding 2 is left off it, as the backend leaves off a holding with no
     * prepared series or fewer than two pairs: its beta and correlation were measured and could not be,
     * so its cells are the dash that explains itself — the case the list exists to tell apart from an
     * answer that predates it. And the benchmark itself is never an item, held or not.
     *
     * Opt-in, and absent means ABSENT: without it the output carries no `items` key — an answer from
     * before k6, which the contract still allows, since the field is optional — byte for byte the
     * payload of every other test.
     */
    holdingRelatives?: boolean;
}

export const CATALOG = {
    items: [
        // `current_composition` is advertised so the E2E exercises L3's *primary*
        // branch. The card falls back to the historical KPI when the backend does not
        // offer this mode, and a catalogue that withheld it here would have pinned the
        // fallback forever: green, and measuring the road users do not take.
        definition('historical_kpi', ['asset', 'portfolio'], ['historical', 'current_composition']),
        definition('correlation', ['asset_set', 'portfolio'], ['historical', 'current_composition']),
        definition('risk_contribution', ['portfolio'], ['current_composition']),
        definition('stress', ['asset', 'asset_set', 'portfolio'], ['current_composition']),
        definition('comparison', ['asset', 'portfolio'], ['historical', 'current_composition']),
        definition('historical_var', ['asset', 'portfolio'], ['historical', 'current_composition']),
        definition('simulation', ['asset', 'portfolio'], ['current_composition']),
        // RN-18: «How does it move?» reads the drawdown summary's rally and average drawdown, and on one asset L3's
        // asset row reads its annual return from `asset_risk_return`. Scopes and modes copied from the plugins'
        // declarations (`risk_plugins/drawdown_summary/plugin.py`, `risk_plugins/asset_risk_return/plugin.py`): a
        // catalogue wider than the backend's would let the panel ask what the engine refuses.
        definition('drawdown_summary', ['asset', 'portfolio'], ['historical']),
        definition('asset_risk_return', ['asset', 'portfolio'], ['current_composition', 'historical']),
    ],
};

const SCENARIO_CATALOG = {
    items: [
        {
            source: 'built_in',
            scenario: {
                id: 'custom_period',
                kind: 'historical_replay',
                name: {
                    en: 'Custom period',
                    it: 'Periodo personalizzato',
                    fr: 'Période personnalisée',
                    es: 'Período personalizado',
                },
                description: {
                    en: 'Choose the historical dates to replay.',
                    it: 'Scegli le date storiche da riprodurre.',
                    fr: 'Choisissez les dates historiques à rejouer.',
                    es: 'Elige las fechas históricas que se reproducirán.',
                },
                defaults: {
                    start: null,
                    end: null,
                    composition_policy: 'current_buy_and_hold',
                },
            },
        },
        {
            source: 'built_in',
            scenario: {
                id: 'global_risk_off',
                kind: 'hypothetical_shock',
                name: {
                    en: 'Global risk-off',
                    it: 'Avversione globale al rischio',
                    fr: 'Aversion mondiale au risque',
                    es: 'Aversión global al riesgo',
                },
                description: {
                    en: 'Editable asset-class shocks.',
                    it: 'Shock modificabili per classe di asset.',
                    fr: "Chocs modifiables par classe d'actifs.",
                    es: 'Choques editables por clase de activo.',
                },
                defaults: {
                    dimension: 'asset_class',
                    bucket_shocks: {
                        STOCK: -0.2,
                        ETF: -0.15,
                        FUND: -0.15,
                        BOND: -0.05,
                        CRYPTO: -0.3,
                        CROWDFUND: -0.1,
                        HOLD: -0.05,
                        INDEX: -0.2,
                        OTHER: 0,
                    },
                },
            },
        },
    ],
    geography_groups: [],
    warnings: [],
};

function definition(analyticCode: string, supportedScopes: string[], supportedModes: string[]) {
    return {
        analytic_code: analyticCode,
        supported_scopes: supportedScopes,
        supported_modes: supportedModes,
    };
}

function metadata(request: RiskRequest, analytic: RiskAnalyticRequest) {
    const observations = 60;
    const calendarDays = 87;
    const brokerIds = request.scope.kind === 'portfolio' ? (request.scope.broker_ids ?? null) : null;
    return {
        analyzed_range: {
            start: request.date_range.start,
            end: request.date_range.end ?? request.date_range.start,
        },
        frequency: 'daily',
        n_observations: observations,
        calendar_days: calendarDays,
        annualization_factor: (observations * 365) / calendarDays,
        coverage: 0.92,
        currency: request.target_currency,
        scope: request.scope.kind,
        scope_reference: request.scope.kind === 'portfolio' ? (brokerIds ? `portfolio:${brokerIds.join(',')}` : 'portfolio:all') : request.scope.kind,
        ...(brokerIds ? {broker_ids: brokerIds} : {}),
        ...(request.scope.kind === 'portfolio' ? {composition_as_of: request.date_range.end ?? request.date_range.start} : {}),
        // The rate a request states, echoed as the engine echoes it: the line of the risk/return chart starts there.
        ...(typeof analytic.parameters?.risk_free_annual_rate === 'number' ? {risk_free: {annual_rate: analytic.parameters.risk_free_annual_rate, source: 'analytic_param', currency: request.target_currency}} : {}),
        method: analytic.analytic_code,
        params: analytic.parameters ?? {},
        mode: request.mode,
        ...(request.composition_policy ? {composition_policy: request.composition_policy} : {}),
        return_basis: analytic.analytic_code === 'historical_kpi' && request.scope.kind === 'portfolio' ? 'twrr' : 'price_only',
        excluded_assets: [],
        algorithm_version: 'e2e-mock-v1',
        computed_at: '2026-01-31T12:00:00Z',
    };
}

function dataQuality() {
    return {
        issues: [
            {
                domain: 'asset',
                code: 'STALE_PRICE',
                severity: 'warning',
                message_i18n_key: 'dataQuality.stalePrice',
                message_params: {count: 1},
                count: 1,
                affected_asset_ids: [1],
            },
        ],
        carried_forward_price_points: 3,
        carried_forward_fx_points: 1,
        carried_forward_price_asset_ids: [1],
        carried_forward_fx_pairs: ['EUR-USD'],
        data_quality_status: 'carried_forward',
    };
}

function matrixAssetIds(request: RiskRequest): number[] {
    if (request.scope.kind === 'asset_set') return request.scope.asset_ids.slice(0, 8);
    return [1, 2];
}

/**
 * How the stub's 0.05 residual splits, on both current-composition outputs, so the two cannot disagree.
 *
 * `held_cash_weight` is what the backend publishes as `cash_weight − excluded_weight`, so it follows the share a test
 * asked for. `excluded_weight` itself is added only then (`excludedWeight`): with the option absent the key is not
 * there, not even as a 0, and the generated schema's default is what fills it in the app.
 */
function residualFields(options: RiskMockOptions): {excluded_weight?: number; held_cash_weight: number} {
    if (options.excludedWeight === undefined) return {held_cash_weight: 0.05};
    return {excluded_weight: options.excludedWeight, held_cash_weight: 0.05 - options.excludedWeight};
}

/**
 * The concentration pair of the `risk_contribution` output, only when a test asked for
 * it (`concentration`). Spread like `residualFields`: with the option absent no
 * key is added, so the payload every other test reads is unchanged.
 */
function concentrationFields(options: RiskMockOptions): {effective_number_of_assets?: number; diversification_ratio?: number; volatility_reduction?: number; diversification_ceiling?: number} {
    // 1.87, what the backend gives these two items since RN-15: the weights 0.6 and 0.35 re-taken over their own sum,
    // cash out — 1 / (0.632² + 0.368²). It can no longer exceed the two positions, as the old 2.07 did.
    // The backend's reading of 1.15 on two positions: 1 − 1/1.15, and √2.
    return options.concentration ? {effective_number_of_assets: 1.87, diversification_ratio: 1.15, volatility_reduction: 0.1304, diversification_ceiling: 1.4142} : {};
}

/** One `comparison` item as Risk's k6 sends it: a holding's beta and correlation, each optional, as the contract declares them. */
interface StubComparisonItem {
    asset_id: number;
    beta?: number | null;
    correlation?: number | null;
}

/**
 * The holdings `comparison` measured, when a test asks for them (`holdingRelatives`): holding 1 alone, with
 * a beta and a correlation of its own. ⚠️ INVENTED, like the rest of this stub, and apart from the
 * portfolio's own pair (0.91 and 0.62), so a cell that read the wrong one shows it. Holding 2, the stub's
 * other holding, is left off on purpose: see `holdingRelatives`.
 */
const STUB_HOLDING_RELATIVES: readonly StubComparisonItem[] = [{asset_id: 1, beta: 1.07, correlation: 0.74}];

/**
 * The `items` of the `comparison` output, only when a test asked for them (`holdingRelatives`). Spread like
 * `residualFields`: with the option absent no key is added. The benchmark is never one of its own
 * items, so a held one is left off whatever the list holds.
 */
function holdingRelativesField(comparisonAssetId: number, options: RiskMockOptions): {items?: StubComparisonItem[]} {
    return options.holdingRelatives ? {items: STUB_HOLDING_RELATIVES.filter((item) => item.asset_id !== comparisonAssetId)} : {};
}

/** The four layers of the tracks, with the scopes and modes their plugins declare (`risk_plugins/trajectory_*`). */
export const TRAJECTORY_DEFINITIONS = [
    definition('trajectory_positions', ['asset', 'asset_set', 'portfolio'], ['historical']),
    definition('trajectory_ratios', ['asset', 'asset_set', 'portfolio'], ['historical']),
    definition('trajectory_benchmark', ['asset', 'asset_set', 'portfolio'], ['historical']),
    definition('trajectory_portfolio', ['portfolio'], ['historical']),
];

/** The instants of the mocked time bar: the last three weeks of the period, the period's end last. */
export function trajectoryInstants(request: RiskRequest): string[] {
    const end = Date.parse(`${request.date_range.end ?? request.date_range.start}T00:00:00Z`);
    return [14, 7, 0].map((daysBefore) => new Date(end - daysBefore * 86_400_000).toISOString().slice(0, 10));
}

/**
 * One layer of the tracks, invented: each figure differs by asset and by instant, so a test sees the time bar move it.
 * The second asset has no point on the first instant: it is younger than the window then. `served` false: the layer is
 * refused, and the page draws L3 over the whole period.
 */
export function trajectoryAnswer(base: Record<string, unknown>, request: RiskRequest, analytic: RiskAnalyticRequest, assetIds: readonly number[], served: boolean): Record<string, unknown> {
    if (!served) return {...base, status: 'unavailable', output: null, error: {code: 'insufficient_history', message: 'E2E: no tracks in this fixture'}};

    const instants = trajectoryInstants(request);
    const benchmarkId = analytic.parameters?.comparison_asset_id;
    const ids = typeof benchmarkId === 'number' && !assetIds.includes(benchmarkId) ? [...assetIds, benchmarkId] : [...assetIds];
    const late = assetIds[1];
    const present = (assetId: number) => instants.filter((_, index) => assetId !== late || index > 0);
    const figure = (assetId: number, instant: string) => 0.1 + 0.02 * ids.indexOf(assetId) + 0.01 * instants.indexOf(instant);
    const subjects = <T>(build: (assetId: number) => T) => Object.fromEntries(ids.map((assetId) => [`asset:${assetId}`, build(assetId)]));
    const points = <T>(assetId: number, build: (value: number) => T) => Object.fromEntries(present(assetId).map((instant) => [instant, build(figure(assetId, instant))]));
    const head = {window_days: typeof analytic.parameters?.window_days === 'number' ? analytic.parameters.window_days : 365, step_weeks: 1, calendar_id: 'e2e-calendar', instants};
    const position = (value: number) => ({x: value, y: value / 2, x_err: 0.01, y_err: 0.05, window_return: value / 4});
    const absent = (assetId: number) => (assetId === late ? [{reason: 'no_full_window', first: instants[0], last: instants[0]}] : []);

    const output = (() => {
        switch (analytic.analytic_code) {
            case 'trajectory_positions':
                return {kind: analytic.analytic_code, ...head, subjects: subjects((assetId) => ({asset_id: assetId, label: `E2E asset ${assetId}`, role: assetIds.includes(assetId) ? 'asset' : 'benchmark', points: points(assetId, position), absent: absent(assetId)}))};
            case 'trajectory_ratios':
                return {kind: analytic.analytic_code, ...head, subjects: subjects((assetId) => ({points: points(assetId, (value) => ({sharpe: value * 3, sortino: value * 4, capital_market_line_slope: 0.4}))}))};
            case 'trajectory_benchmark':
                return {kind: analytic.analytic_code, ...head, subjects: subjects((assetId) => ({points: points(assetId, (value) => ({beta: value * 5, correlation: value * 2, active_return: value / 10, tracking_error: value / 5, information_ratio: value}))}))};
            default: {
                const byInstant = (value: number) => Object.fromEntries(instants.map((instant) => [instant, value]));
                const measures = (instant: string) => ({...position(0.08 + 0.01 * instants.indexOf(instant)), sharpe: 0.9, sortino: 1.1, capital_market_line_slope: 0.3});
                return {
                    kind: analytic.analytic_code,
                    ...head,
                    portfolio: {first_day: instants[0], appears_on: instants[0], longest_window_days: 1095, points: Object.fromEntries(instants.map((instant) => [instant, measures(instant)])), absent: []},
                    subjects: Object.fromEntries(assetIds.map((assetId) => [`asset:${assetId}`, {asset_id: assetId, label: `E2E asset ${assetId}`, weights: byInstant(0.3), unvalued: []}])),
                    cash_weights: byInstant(0.4),
                    sold_weights: byInstant(0),
                };
            }
        }
    })();
    return {...base, status: 'ok', output};
}

export function resultFor(request: RiskRequest, analytic: RiskAnalyticRequest, options: RiskMockOptions): Record<string, unknown> {
    const base = {
        instance_id: analytic.instance_id,
        analytic_code: analytic.analytic_code,
        metadata: metadata(request, analytic),
        data_quality: dataQuality(),
        warnings: [],
    };

    if (analytic.analytic_code === 'historical_var' && options.unavailableVar) {
        return {
            ...base,
            status: 'unavailable',
            output: null,
            error: {
                code: 'insufficient_history',
                message: 'E2E unavailable fixture',
            },
        };
    }

    if (analytic.analytic_code === 'simulation' && options.unavailableSimulation) {
        return {
            ...base,
            status: 'unavailable',
            output: null,
            error: {
                code: 'insufficient_history',
                message: 'E2E unavailable simulation fixture',
            },
        };
    }

    // The holdings of the stub are ids 1 and 2, as `asset_risk_return` answers them.
    if (analytic.analytic_code.startsWith('trajectory_')) return trajectoryAnswer(base, request, analytic, [1, 2], options.trajectory === true);

    switch (analytic.analytic_code) {
        case 'historical_kpi':
            return {
                ...base,
                status: 'ok',
                output: {
                    kind: 'kpi',
                    volatility: 0.142,
                    max_drawdown: -0.087,
                    max_drawdown_duration_days: 19,
                    sharpe: 1.21,
                    sortino: 1.68,
                    // The four acquired measures. Signs follow the schema's own
                    // declared convention — drawdowns and returns negative,
                    // dispersions non-negative — so a fixture with a positive
                    // `worst_realization` would teach the panel a shape the
                    // backend forbids, and the validator enforces
                    // `max_drawdown <= CDaR <= DaR <= 0`: −0,087 ≤ −0,079 ≤ −0,071 ≤ 0.
                    //
                    // ⚠️ The confidence is deliberately 90% and NOT 95%. It is a
                    // parameter the backend publishes, not a constant, and the
                    // panel must read the field rather than assume the usual
                    // value. A fixture at 95% would let a hard-coded "95%" pass
                    // forever; at 90% that shortcut fails the moment it is taken.
                    worst_realization: -0.038,
                    worst_realization_date: '2023-11-21',
                    drawdown_at_risk: -0.071,
                    conditional_drawdown_at_risk: -0.079,
                    drawdown_confidence_level: 0.9,
                    ulcer_index: 0.041,
                    // RN-14, the positive twins «How does it move?» (RN-18) reads, on every scope. The best day +3.4% lies in bin 6 (0.02 ≤ 0.034 < 0.04), the bar the green tail
                    // paints; the streak and the best day sit inside the rally below, which climbs from the
                    // max-drawdown trough to the current peak.
                    best_realization: 0.034,
                    best_realization_date: '2024-01-15',
                    positive_observation_share: 0.55,
                    mean_positive_return: 0.0072,
                    mean_negative_return: -0.0081,
                    longest_positive_run_observations: 6,
                    longest_positive_run_start_date: '2024-01-08',
                    longest_positive_run_end_date: '2024-01-15',
                    omega_ratio: 1.34,
                    downside_deviation: 0.097,
                    extreme_day_ratio: 1.8,
                },
            };
        case 'correlation': {
            const assetIds = matrixAssetIds(request);
            return {
                ...base,
                status: 'partial',
                warnings: [{code: 'low_pair_coverage', message: 'E2E partial fixture'}],
                output: {
                    kind: 'matrix',
                    asset_ids: assetIds,
                    cells: assetIds.flatMap((rowAssetId) =>
                        assetIds.map((columnAssetId) => ({
                            row_asset_id: rowAssetId,
                            column_asset_id: columnAssetId,
                            value: rowAssetId === columnAssetId ? 1 : 0.35,
                            observations: 60,
                            coverage: rowAssetId === columnAssetId ? 1 : 0.82,
                            status: 'ok',
                        })),
                    ),
                },
            };
        }
        case 'risk_contribution':
            return {
                ...base,
                status: 'ok',
                output: {
                    kind: 'contribution',
                    portfolio_volatility: 0.13,
                    cash_weight: 0.05,
                    ...residualFields(options),
                    ...concentrationFields(options),
                    items: [
                        {asset_id: 1, weight: 0.6, percentage_contribution: 0.65, divergence: 0.05},
                        {asset_id: 2, weight: 0.35, percentage_contribution: 0.35, divergence: 0},
                    ],
                },
            };
        case 'asset_risk_return':
            // One asset answers its own pair at weight 1 (RN-17); a portfolio answers ids 1 and 2 with the weights
            // and cash share the `risk_contribution` branch states, as one current-composition wave would.
            if (request.scope.kind === 'asset') {
                return {
                    ...base,
                    status: 'ok',
                    output: {
                        kind: 'risk_return',
                        portfolio_volatility: 0.139,
                        portfolio_expected_annual_return: 0.128,
                        capital_market_line_slope: 0.92,
                        cash_weight: 0,
                        held_cash_weight: 0,
                        items: [{asset_id: request.scope.asset_id, weight: 1, volatility: 0.139, expected_annual_return: 0.128, capital_market_line_slope: 0.92}],
                    },
                };
            }
            // ⚠️ INVENTED NUMBERS, NOT MEASURED ONES. Nothing here was read off a
            // running backend: these are values chosen so the renderer has
            // something to draw, and so that each of them is *load-bearing* for a
            // branch the scatter would otherwise never take. They are a snapshot
            // of a shape, and they may be replaced by any other set that keeps the
            // four properties below — which is exactly why the properties are
            // written down and the provenance is not dressed up as a measurement.
            //
            //  1. `portfolio_volatility` is strictly positive. At zero
            //     `capitalMarketLine` (`scatterChartHelpers.ts`) returns null
            //     and the line vanishes *silently*, leaving a chart that still
            //     looks finished.
            //  2. Two items with **different** volatilities. `hasScatter` is
            //     `points.length >= 2`, and the portfolio's own dot would satisfy
            //     a count of one all by itself; two identical dots would satisfy
            //     the count while drawing a chart with nothing to compare.
            //  3. `cash_weight` is strictly positive, so `risk-l3-scatter-cash`, the
            //     cash clause of `risk-l3-scatter-note`, is reachable. A zero there
            //     is not a neutral default: it deletes a sentence. `excluded_weight`
            //     is deliberately ABSENT, not 0: the L3 test relies on the in-app
            //     default — the response passes through Zodios, whose generated
            //     schema fills a missing `excluded_weight` with 0 — to know the
            //     split between cash and unpriced. Writing the 0 here would leave
            //     that test blind to whether the default applies. Only a test that
            //     opts in through `excludedWeight` gets the key, with its own value.
            //  4. Ids 1 and 2, the pair every other portfolio-scope answer in this
            //     stub uses (`matrixAssetIds`, the contribution items, the
            //     `dataQuality` issue), so the dots resolve to real names instead
            //     of the `#id` fallback.
            //
            // The weights and the cash share are deliberately **identical** to the
            // `risk_contribution` branch above: in one `current_composition` wave
            // both plugins read the same `context.weights` and the same
            // `context.cash_weight`, so a fixture where they disagreed would model
            // a payload the backend cannot emit — and would teach L2 and L3 to
            // report two different portfolios under one date. The same holds for
            // `context.excluded_weight`, which is why `residualFields` feeds
            // both branches.
            //
            // The *volatility* of the whole is another matter and is intentionally
            // not 0.13: `risk_contribution` publishes the covariance decomposition's
            // figure, while this analytic measures the buy-and-hold primary series
            // (see its docstring — the weighted average of the parts lands about a
            // point away from the whole). Forcing the two equal would pin an
            // agreement the backend does not promise. 0.118 also sits *below* the
            // weighted average of the two items (0.122), which is the one relation
            // that must hold for a pair that is not perfectly correlated.
            return {
                ...base,
                status: 'ok',
                output: {
                    kind: 'risk_return',
                    portfolio_volatility: 0.118,
                    portfolio_expected_annual_return: 0.071,
                    capital_market_line_slope: 0.6,
                    cash_weight: 0.05,
                    ...residualFields(options),
                    // As the backend: in historical mode a portfolio gets the whole only, the points are today's.
                    items:
                        request.mode === 'historical'
                            ? []
                            : [
                                  {asset_id: 1, weight: 0.6, volatility: 0.152, expected_annual_return: 0.094, capital_market_line_slope: 0.62},
                                  {asset_id: 2, weight: 0.35, volatility: 0.087, expected_annual_return: 0.041, capital_market_line_slope: 0.47},
                              ],
                },
            };
        case 'historical_var': {
            // Two VaRs travel in one historical wave — a 1-day and a ~1-month —
            // and only `instance_id` tells them apart. A fixture answering both
            // with the same figures would let `resultByInstance` be swapped for
            // `resultByCode` and still pass, which is exactly the mix-up that
            // helper was written to prevent. The horizon-1 branch keeps its
            // original numbers byte for byte.
            //
            // The month is deliberately *not* the day scaled by √21 (which would
            // be 14,2%): the backend compounds real overlapping windows, so the
            // two are independent observations, and a fixture that scaled one
            // from the other would teach the panel a model the server never ran.
            const longHorizon = Number(analytic.parameters?.horizon_days ?? 1) > 1;
            return {
                ...base,
                status: 'ok',
                output: {
                    kind: 'var_cvar',
                    confidence_level: 0.95,
                    horizon_observations: longHorizon ? 21 : 1,
                    observations: 60,
                    value_at_risk: longHorizon ? 0.068 : 0.021,
                    conditional_value_at_risk: longHorizon ? 0.094 : 0.031,
                    // The distribution behind the number, and the cut located in it.
                    //
                    // ⚠️ The grid is deliberately NON-uniform — three bins are
                    // twice as wide as the others. `validate_return_bins` polices
                    // only that lower bounds ascend, not that widths match, so a
                    // uniform fixture would let the renderer divide the width by
                    // the bin count and still look right. Here that shortcut
                    // draws the wrong picture.
                    //
                    // The counts sum to 60, the declared `observations`: a
                    // histogram whose bars contradict its own total would be
                    // teaching a shape the backend never emits.
                    //
                    // Only the day carries bins. The month having none is what
                    // proves the histogram reads the *daily instance* and not
                    // merely the first `historical_var` result it finds.
                    return_bins: longHorizon
                        ? []
                        : [
                              {lower_bound: -0.06, upper_bound: -0.04, count: 1},
                              {lower_bound: -0.04, upper_bound: -0.03, count: 2},
                              {lower_bound: -0.03, upper_bound: -0.02, count: 5},
                              {lower_bound: -0.02, upper_bound: -0.01, count: 12},
                              {lower_bound: -0.01, upper_bound: 0.01, count: 28},
                              {lower_bound: 0.01, upper_bound: 0.02, count: 9},
                              {lower_bound: 0.02, upper_bound: 0.04, count: 3},
                          ],
                    // Falls inside bin 2 by the half-open rule −0,03 ≤ −0,021 < −0,02,
                    // and strictly beyond bins 0 and 1. Never on a boundary: a
                    // fixture sitting exactly on an edge would pass under both the
                    // half-open rule and the closed one it exists to distinguish.
                    var_bin_edge: longHorizon ? null : -0.021,
                    // F-6: the worst compounded window the series really lived through, dated; only the month states one
                    // (the day has the worst realization's date). −0,121 is worse than the 0,094 average of the worst 5 %,
                    // as a worst window always is.
                    ...(longHorizon ? {worst_horizon: {compounded_return: -0.121, start_date: '2023-11-14', end_date: '2023-12-14'}} : {}),
                    // RN-14: the twin of the worst window — the best 30 days, dated, which «How does it move?» prints.
                    ...(longHorizon ? {best_horizon: {compounded_return: 0.087, start_date: '2024-01-05', end_date: '2024-02-04'}} : {}),
                    // RN-14: the green tail, the mirror of the cut. 0.017 falls inside bin 5 (0.01 ≤ 0.017 < 0.02), so the
                    // edge the backend pins is the first one past it, 0.02 — the lower bound of bin 6, whose 3 of 60
                    // observations are the best 5 %. Never on an edge: an edge would pass under `>` and `>=` alike.
                    // The month has no bins, so no edge: only its threshold.
                    gain_threshold: longHorizon ? 0.061 : 0.017,
                    gain_bin_edge: longHorizon ? null : 0.02,
                },
            };
        }
        case 'drawdown_summary':
            // Kept numerically consistent with the `historical_kpi` fixture above:
            // a mock that contradicts itself would teach the panel a shape the
            // backend never emits, and still pass.
            return {
                ...base,
                status: 'ok',
                output: {
                    kind: 'drawdown',
                    current_drawdown: -0.032,
                    current_peak_date: '2024-02-05',
                    current_drawdown_duration_days: 41,
                    // Dated at the source, and deliberately at IRREGULAR intervals.
                    // Only trading days appear, so the series is shorter than the
                    // window it spans; a renderer that spread the points evenly
                    // would misplace every interior one, and an evenly-spaced
                    // fixture would never catch it doing so.
                    //
                    // Numerically consistent with the rest of this output: the
                    // deepest point is −0,087 on the max-drawdown trough date, the
                    // curve returns to 0 at the current peak date, and the last
                    // point is the −0,032 current drawdown.
                    underwater_series: [
                        {date: '2023-11-14', drawdown: 0},
                        {date: '2023-11-21', drawdown: -0.052},
                        {date: '2023-12-03', drawdown: -0.087},
                        {date: '2024-01-10', drawdown: -0.031},
                        {date: '2024-02-05', drawdown: 0},
                        {date: '2024-03-18', drawdown: -0.032},
                    ],
                    maximum_drawdown: -0.087,
                    // The rise from the trough back to the prior peak, which L1
                    // reads as is: the backend's −MDD/(1+MDD), drawdown_summary 1.2.0.
                    maximum_drawdown_trough_to_peak_ratio: 0.087 / 0.913,
                    maximum_drawdown_peak_date: '2023-11-14',
                    maximum_drawdown_trough_date: '2023-12-03',
                    maximum_drawdown_recovery_status: 'open',
                    maximum_drawdown_recovery_date: null,
                    maximum_drawdown_duration_days: 19,
                    maximum_drawdown_recovered_ratio: 0.63,
                    remaining_to_peak_ratio: 0.033,
                    available_start: '2023-09-01',
                    available_end: '2024-03-17',
                    n_observations: 60,
                    coverage: 0.98,
                    calculation_basis: 'daily_close',
                    return_basis: request.scope.kind === 'portfolio' ? 'twrr' : 'price_only',
                    // RN-14: the twin of the maximum drawdown — from its trough (2023-12-03) to the current peak
                    // (2024-02-05), 64 calendar days — and the mean of the six underwater points above.
                    largest_rally: 0.112,
                    largest_rally_start_date: '2023-12-03',
                    largest_rally_end_date: '2024-02-05',
                    largest_rally_duration_days: 64,
                    average_drawdown: -0.034,
                },
            };
        case 'comparison': {
            const comparisonAssetId = Number(analytic.parameters?.comparison_asset_id ?? 2);
            return {
                ...base,
                status: 'ok',
                output: {
                    kind: 'comparison',
                    comparison_asset_id: comparisonAssetId,
                    active_return: 0.034,
                    tracking_error: 0.071,
                    information_ratio: 0.48,
                    correlation: 0.62,
                    beta: 0.91,
                    observations: 60,
                    // CF-6c, invented: the window of the pairs, each side's return over it (0.129 − 0.095 = the 0.034
                    // above), and the same pairs year by year — 2026 is the year in course, not whole.
                    period_start: '2024-12-31',
                    period_end: '2026-06-30',
                    primary_cumulative_return: 0.129,
                    comparison_cumulative_return: 0.095,
                    calendar_years: [
                        {year: 2025, start_date: '2024-12-31', end_date: '2025-12-31', primary_return: 0.05, comparison_return: 0.03, complete: true},
                        {year: 2026, start_date: '2025-12-31', end_date: '2026-06-30', primary_return: 0.0752, comparison_return: 0.0631, complete: false},
                    ],
                    ...holdingRelativesField(comparisonAssetId, options),
                },
            };
        }
        case 'stress': {
            const method = String(analytic.parameters?.method ?? 'hypothetical');
            const assetId = request.scope.kind === 'asset' ? request.scope.asset_id : matrixAssetIds(request)[0];
            if (method === 'historical_replay') {
                // The portfolio stories of `replayExclusions`, told as `stress/plugin.py::_historical`
                // answers them. ⚠️ INVENTED, NOT MEASURED: holdings 1 and 2 keep the weights the
                // `risk_contribution` answer above gives them (0.6 and 0.35), and the 0.05 that
                // answer calls cash is here a third holding, with no price in the window. Every
                // weight travels as the raw fraction it is, and the names are synthetic markers
                // where `with_warning_asset_names` (`risk/results.py`) would put display names — so a
                // test reads these numbers back and tells the sentences apart without reading a
                // translated word. With the option absent, and on every other scope, the replay
                // answers as it always has.
                if (request.scope.kind === 'portfolio' && options.replayExclusions) {
                    const askedRange = (analytic.parameters?.replay_range ?? request.date_range) as {start: string; end: string};
                    // The late listing's first quote: 10 days after the panel's own window starts,
                    // whatever window the replay asks over. The common period starts there.
                    const lateListing = new Date(Date.parse(`${request.date_range.start}T00:00:00Z`) + 10 * 86_400_000).toISOString().slice(0, 10);
                    if (options.replayExclusions === 'nothingLeft') {
                        // Both holdings left out: `insufficient_history`, and with no audit to carry
                        // them, who and why — with their weights — in the details, beside the period
                        // that brings the late listing back. No output and no warnings, as
                        // `_unavailable` answers.
                        return {
                            ...base,
                            status: 'unavailable',
                            output: null,
                            error: {
                                code: 'insufficient_history',
                                message: 'No asset in the replay scope covers the replay window',
                                details: {
                                    excluded_asset_ids: [1, 2],
                                    excluded_assets: [
                                        {asset_id: 1, reason: 'starts_after_window_start', weight: 0.6},
                                        {asset_id: 2, reason: 'no_prices_in_window', weight: 0.35},
                                    ],
                                    excluded_weight_total: 0.95,
                                    suggested_range: {start: lateListing, end: askedRange.end},
                                    suggested_range_recovers: [1],
                                },
                            },
                        };
                    }
                    // 'partial': holding 3 has no price in the window, and holding 1 is left out
                    // while the window starts before its first quote. Both are carried as cash at
                    // zero return, and past half of the value (0.6 + 0.05 = 0.65, written out) the
                    // strong warning rides along. A replay asked over the proposal gets holding 1
                    // back and proposes nothing more — what a real engine answers, and what makes
                    // the one-click common period observable on screen, not only on the wire.
                    const lateLeftOut = askedRange.start < lateListing;
                    const leftOut = [...(lateLeftOut ? [{asset_id: 1, reason: 'starts_after_window_start', weight: 0.6}] : []), {asset_id: 3, reason: 'no_prices_in_window', weight: 0.05}];
                    const leftOutTotal = lateLeftOut ? 0.65 : 0.05;
                    const replayed = [...(lateLeftOut ? [] : [{asset_id: 1, weight: 0.6, shock: -0.2}]), {asset_id: 2, weight: 0.35, shock: -0.12}];
                    const portfolioReturn = replayed.reduce((total, holding) => total + holding.weight * holding.shock, 0);
                    const covered = Math.round((1 - leftOutTotal) * 10_000) / 10_000;
                    const exclusionWarning = (reason: string, key: string, message: string, assetIds: number[]) => ({
                        code: 'historical_replay_assets_excluded',
                        message,
                        details: {asset_ids: assetIds, treatment: 'zero_return_residual', reason},
                        message_i18n_key: key,
                        message_params: {treatment: 'zero_return_residual', names: assetIds.map((id) => `E2E replay left out #${id}`).join(', '), count: assetIds.length},
                    });
                    return {
                        ...base,
                        status: 'partial',
                        warnings: [
                            ...(leftOutTotal > 0.5
                                ? [
                                      {
                                          code: 'historical_replay_mostly_excluded',
                                          message: `Historical replay describes only ${Math.round(covered * 100)}% of the portfolio: the rest is excluded.`,
                                          details: {excluded_weight_total: leftOutTotal, threshold: 0.5},
                                          message_i18n_key: 'risk.warnings.historical_replay_mostly_excluded',
                                          message_params: {covered},
                                      },
                                  ]
                                : []),
                            exclusionWarning('no_prices_in_window', 'risk.warnings.historical_replay_excluded_no_prices', 'Historical replay excluded assets with no prices in the replay window.', [3]),
                            ...(lateLeftOut ? [exclusionWarning('starts_after_window_start', 'risk.warnings.historical_replay_excluded_starts_late', 'Historical replay excluded assets that start quoting after the replay window begins.', [1])] : []),
                            // The stale prices `dataQuality()` reports for holding 1, as
                            // `_data_quality_warnings` words them on any degraded answer: a warning
                            // the section keeps, so the block's are the only ones that leave it.
                            {
                                code: 'data_quality_degraded',
                                message: 'Risk result uses incomplete or carried-forward source data.',
                                details: {status: 'carried_forward', cause: 'stale_prices', asset_ids: [1]},
                                message_i18n_key: 'risk.warnings.data_quality_stale_prices',
                                message_params: {days: 7, names: 'E2E replay stale prices', count: 1},
                            },
                        ],
                        metadata: {
                            ...base.metadata,
                            analyzed_range: askedRange,
                            historical_replay_audit: {
                                proxy_assets: [],
                                excluded_assets: leftOut.map((item) => ({...item, treatment: 'zero_return_residual'})),
                                excluded_weight_total: leftOutTotal,
                                composition_policy: 'current_buy_and_hold',
                                suggested_range: lateLeftOut ? {start: lateListing, end: askedRange.end} : null,
                                suggested_range_recovers: lateLeftOut ? [1] : [],
                            },
                        },
                        output: {
                            kind: 'stress',
                            method: 'historical_replay',
                            portfolio_return: portfolioReturn,
                            impact_amount: (portfolioReturn * 10000).toFixed(2),
                            impacts: [
                                ...replayed.map((holding) => ({
                                    asset_id: holding.asset_id,
                                    weight: holding.weight,
                                    shock_return: holding.shock,
                                    contribution_return: holding.weight * holding.shock,
                                    impact_amount: (holding.weight * holding.shock * 10000).toFixed(2),
                                    bucket_audit: [],
                                })),
                                // The residual: what was left out stays in the composition, at zero return.
                                ...leftOut.map((item) => ({asset_id: item.asset_id, weight: item.weight, shock_return: 0, contribution_return: 0, impact_amount: '0.00', bucket_audit: []})),
                            ],
                            configured_buckets: [],
                        },
                    };
                }
                const proxyAssets = (analytic.parameters?.proxy_assets ?? []) as Array<{asset_id: number; proxy_asset_id: number}>;
                const excludedAssetIds = (analytic.parameters?.excluded_assets ?? []) as number[];
                const proxy = proxyAssets.find((mapping) => mapping.asset_id === assetId);
                const excluded = excludedAssetIds.includes(assetId);
                const replayRange = (analytic.parameters?.replay_range ?? request.date_range) as {start: string; end: string};
                const replayReturn = excluded ? 0 : -0.12;
                return {
                    ...base,
                    status: proxy || excluded ? 'partial' : 'ok',
                    metadata: {
                        ...base.metadata,
                        analyzed_range: replayRange,
                        historical_replay_audit: {
                            proxy_assets: proxyAssets,
                            excluded_assets: excludedAssetIds.map((excludedAssetId) => ({
                                asset_id: excludedAssetId,
                                reason: 'manual_exclusion',
                                weight: request.scope.kind === 'asset' ? 1 : 0.5,
                                treatment: request.scope.kind === 'portfolio' ? 'zero_return_residual' : 'omitted_from_replay',
                            })),
                            excluded_weight_total: excludedAssetIds.length > 0 ? (request.scope.kind === 'asset' ? 1 : 0.5 * excludedAssetIds.length) : 0,
                            composition_policy: 'current_buy_and_hold',
                        },
                    },
                    output: {
                        kind: 'stress',
                        method: 'historical_replay',
                        portfolio_return: replayReturn,
                        impact_amount: String(replayReturn * 10000),
                        impacts: excluded
                            ? []
                            : [
                                  {
                                      asset_id: assetId,
                                      weight: 1,
                                      shock_return: replayReturn,
                                      contribution_return: replayReturn,
                                      impact_amount: String(replayReturn * 10000),
                                      bucket_audit: [],
                                  },
                              ],
                        configured_buckets: [],
                    },
                };
            }

            const dimension = String(analytic.parameters?.dimension ?? 'asset_class');
            const bucketShocks = (analytic.parameters?.bucket_shocks ?? {OTHER: 0}) as Record<string, number>;
            const configuredBucketIds = Object.keys(bucketShocks).sort((left, right) => left.localeCompare(right));
            const appliedBucketId = configuredBucketIds.find((bucketId) => bucketShocks[bucketId] !== 0) ?? configuredBucketIds[0] ?? 'OTHER';
            const shock = bucketShocks[appliedBucketId] ?? 0;
            return {
                ...base,
                status: 'ok',
                output: {
                    kind: 'stress',
                    method: 'hypothetical',
                    dimension,
                    portfolio_return: shock,
                    impact_amount: String(shock * 10000),
                    classification_coverage: 1,
                    impacts: [
                        {
                            asset_id: assetId,
                            weight: 1,
                            shock_return: shock,
                            contribution_return: shock,
                            impact_amount: String(shock * 10000),
                            dimension,
                            bucket_audit: [
                                {
                                    exposure_bucket_id: appliedBucketId,
                                    exposure: 1,
                                    applied_bucket_id: appliedBucketId,
                                    rule: 'direct',
                                },
                            ],
                        },
                    ],
                    configured_buckets: configuredBucketIds.map((bucketId) => ({
                        bucket_id: bucketId,
                        shock: bucketShocks[bucketId],
                        contribution_return: bucketId === appliedBucketId ? shock : 0,
                        weight: bucketId === appliedBucketId ? 1 : 0,
                    })),
                },
            };
        }
        case 'simulation': {
            const horizonDays = Number(analytic.parameters?.horizon_days ?? 365);
            const pathCount = Number(analytic.parameters?.path_count ?? 8192);
            const samplingMethod = String(analytic.parameters?.sampling_method ?? 'mc');
            return {
                ...base,
                status: 'ok',
                output: {
                    kind: 'simulation',
                    process: 'gbm',
                    sampling_method: samplingMethod,
                    path_count: pathCount,
                    drift_estimator: 'historical_log_mle',
                    covariance_estimator: 'sample_log_returns',
                    aggregation_policy: 'current_buy_and_hold',
                    costs_included: false,
                    cash_flows_included: false,
                    inflation_included: false,
                    rebalanced: false,
                    percentile_bands: [
                        {day: 0, p05: 0, p50: 0, p95: 0},
                        {day: Math.max(1, Math.floor(horizonDays / 2)), p05: -0.08, p50: 0.04, p95: 0.18},
                        {day: horizonDays, p05: -0.13, p50: 0.09, p95: 0.31},
                    ],
                    terminal_mean_return: 0.095,
                    probability_of_loss: 0.27,
                    // RN-16: the simulation's own history, stated with the answer (invented, like the rest).
                    requested_path_count: pathCount,
                    estimation_start: '2022-09-01',
                    estimation_end: '2026-11-13',
                    estimation_observations: 1050,
                    history_truncated: false,
                },
            };
        }
        default:
            return {
                ...base,
                status: 'failed',
                output: null,
                error: {
                    code: 'analytic_not_found',
                    message: `Unexpected E2E analytic ${analytic.analytic_code}`,
                },
            };
    }
}

/**
 * Append the configured warnings to one result, leaving every other alone.
 *
 * Applied at the boundary rather than folded into `resultFor`, which builds
 * `warnings` in **two** places — once in `base`, and again in the `correlation`
 * branch which *replaces* the array wholesale. An injection written into `base`
 * would therefore be silently dropped for exactly one analytic, and a stub that
 * quietly discards what the test asked it to send is worse than one that never
 * offered the option: the test would fail describing the panel.
 *
 * Returns the very same object when nothing is configured for the code. That is
 * not an optimisation, it is the guarantee: the fixtures the pinned tests are
 * written against cannot move if no new object is ever built for them.
 */
function withInjectedWarnings(result: Record<string, unknown>, options: RiskMockOptions): Record<string, unknown> {
    const injected = options.analyticWarnings?.[String(result.analytic_code)];
    if (!injected || injected.length === 0) return result;
    return {...result, warnings: [...((result.warnings as unknown[] | undefined) ?? []), ...injected]};
}

/**
 * Replaces a result with the failure its analytic would have returned.
 *
 * `output: null` and `status: 'failed'` together, never one without the other:
 * `RiskAnalyticResult.validate_status_payload` (`schemas/risk/results.py`)
 * forbids a failed result from carrying an output, so a stub that kept the
 * output while flipping the status would model a payload the backend cannot
 * emit — and the level would render its rows *and* its error.
 */
function withInjectedError(result: Record<string, unknown>, options: RiskMockOptions): Record<string, unknown> {
    const code = options.analyticErrors?.[String(result.analytic_code)];
    if (!code) return result;
    return {...result, status: 'failed', output: null, error: {code, message: `E2E injected ${code}`}};
}

/**
 * Gives one result, chosen by instance id, the status the test asked for.
 *
 * Applied first, under `withInjectedError`, so a failure injected by code on the
 * same result still wins and every combination stays a payload the backend can
 * emit. Meant for a result the stub answers whole — every base analytic here —
 * since `partial` keeps that output and only changes the status.
 *
 * Returns the very same object when nothing is configured for the instance: the
 * fixtures the pinned tests are written against cannot move.
 */
function withInjectedStatus(result: Record<string, unknown>, options: RiskMockOptions): Record<string, unknown> {
    const status = options.instanceStatus?.[String(result.instance_id)];
    if (!status) return result;
    if (status === 'partial') return {...result, status: 'partial'};
    return {...result, status: 'unavailable', output: null, error: {code: 'insufficient_history', message: `E2E injected unavailable ${String(result.instance_id)}`}};
}

export async function installRiskMocks(page: Page, options: RiskMockOptions = {}): Promise<RiskRequest[]> {
    const requests: RiskRequest[] = [];

    await page.route('**/api/v1/risk/catalog', async (route) => {
        await route.fulfill({
            status: 200,
            contentType: 'application/json',
            body: JSON.stringify(options.trajectory ? {items: [...CATALOG.items, ...TRAJECTORY_DEFINITIONS]} : CATALOG),
        });
    });

    await page.route('**/api/v1/risk/scenario-catalog', async (route) => {
        await route.fulfill({
            status: 200,
            contentType: 'application/json',
            body: JSON.stringify(SCENARIO_CATALOG),
        });
    });

    await page.route('**/api/v1/risk/query', async (route) => {
        const request = route.request().postDataJSON() as RiskRequest;
        requests.push(request);
        await route.fulfill({
            status: 200,
            contentType: 'application/json',
            body: JSON.stringify({
                items: request.analytics.map((analytic) => withInjectedWarnings(withInjectedError(withInjectedStatus(resultFor(request, analytic, options), options), options), options)),
            }),
        });
    });

    return requests;
}

/**
 * Every section of the levels panel (`RiskLevelsPanel`, on the Dashboard, Broker
 * Detail and Asset Detail alike) is gated on the capability catalog, so an absent
 * section means "unsupported" *or* "not loaded yet". The panel publishes which one
 * via `data-catalog`; wait for it before asserting on any section, or the assertion
 * is really a bet on fetch latency. One panel per page: the locator is strict, so a
 * page that ever mounted two would fail here by name. Returns the panel; a caller
 * that also needs the base wave waits on its `data-busy="false"`.
 */
export async function waitForRiskCatalog(page: Page): Promise<Locator> {
    const panel = page.getByTestId('risk-levels-panel');
    await expect(panel).toHaveAttribute('data-catalog', 'ready', {timeout: 20_000});
    return panel;
}

export async function openDashboardRisk(page: Page): Promise<void> {
    await navigateTo(page, '/dashboard');
    await expect(page.getByTestId('dashboard-page')).toBeVisible({timeout: 15_000});
    await page.getByTestId('dashboard-tab-risk').click();
    await expect(page.getByTestId('dashboard-risk-tab')).toBeVisible({timeout: 8_000});
    await waitForRiskCatalog(page);
}

export async function openFirstBrokerRisk(page: Page): Promise<number> {
    await navigateTo(page, '/brokers');
    const firstBroker = page.getByTestId(/^broker-card-\d+$/).first();
    await expect(firstBroker).toBeVisible({timeout: 8_000});
    await firstBroker.click();
    await expect(page.getByTestId('broker-detail-page')).toBeVisible({timeout: 10_000});
    const match = page.url().match(/\/brokers\/(\d+)/);
    if (!match) throw new Error('Broker detail URL must contain a numeric broker ID.');
    await page.getByTestId('broker-tab-risk').click();
    await expect(page.getByTestId('broker-risk-tab')).toBeVisible({timeout: 8_000});
    await waitForRiskCatalog(page);
    return Number(match[1]);
}
export async function brokerWithHoldings(page: Page): Promise<{brokerId: number; assetIds: number[]}> {
    const brokersResponse = await page.request.get('/api/v1/brokers');
    expect(brokersResponse.ok()).toBe(true);
    const brokersPayload = (await brokersResponse.json()) as {items?: Array<{id: number}>};

    for (const broker of brokersPayload.items ?? []) {
        const reportResponse = await page.request.post('/api/v1/portfolio/report', {
            data: {
                broker_ids: [broker.id],
                include_summary: true,
                include_history: false,
                include_allocation_history: false,
                include_breakdown: false,
                include_positions_contribution: false,
            },
        });
        if (!reportResponse.ok()) continue;
        const report = (await reportResponse.json()) as {summary?: {holdings?: Array<{asset_id: number}>} | null};
        const assetIds = [...new Set((report.summary?.holdings ?? []).map((holding) => holding.asset_id))].sort((left, right) => left - right);
        if (assetIds.length > 0) return {brokerId: broker.id, assetIds};
    }

    throw new Error('No seeded broker has holdings. Check populate_mock_data.py.');
}

/** The asset IDs the panel currently shows as selected, sorted and capped like the request payload. */
export async function selectedAssetIds(page: Page): Promise<number[]> {
    const ids = await page.getByTestId(/^risk-selected-asset-\d+$/).evaluateAll((nodes) => nodes.map((node) => Number(node.getAttribute('data-testid')?.replace('risk-selected-asset-', ''))));
    return ids
        .filter(Number.isInteger)
        .sort((left, right) => left - right)
        .slice(0, 100);
}
