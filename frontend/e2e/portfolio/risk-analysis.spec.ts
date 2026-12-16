import {expect, test, type Locator, type Page} from '../fixtures/playwright';

import {login, navigateTo} from '../fixtures/auth-helpers';
import {expectChartCanvas} from '../fixtures/charts';
import {t as catalogueText} from '../fixtures/i18n-data';
import {TEST_USER} from '../fixtures/test-users';
import {measureFieldRow} from '../fixtures/phone-field-row';
import {schemas} from '../../src/lib/api/generated';

type RiskScope = {kind: 'asset'; asset_id: number} | {kind: 'asset_set'; asset_ids: number[]} | {kind: 'portfolio'; broker_ids?: number[] | null};

interface RiskAnalyticRequest {
    instance_id: string;
    analytic_code: string;
    parameters?: Record<string, unknown>;
}

interface RiskRequest {
    scope: RiskScope;
    date_range: {start: string; end?: string | null};
    target_currency: string;
    mode: 'historical' | 'current_composition';
    composition_policy?: 'current_buy_and_hold' | null;
    analytics: RiskAnalyticRequest[];
}

interface RiskMockOptions {
    unavailableVar?: boolean;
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
     * Keyed by instance, unlike every sibling above, because one code now answers
     * for two levels: `historical_kpi` travels in both waves — the historical one
     * is L1's (`base-historical-historical_kpi`), the current composition's is the
     * one L3 draws (`base-current_composition-historical_kpi`). An option keyed by
     * code would degrade both at once, and a test asking *under which level* a
     * measurement is disclosed could not tell the two claims apart.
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
    /**
     * The verdicts of the stub's eligibility engine, `POST /risk/eligibility`, by asset id (D378).
     *
     * Since D378 the L3 picker asks the engine itself, with the page's period and currency, which
     * benchmarks can be measured there: one it rules out is listed apart, read-only, and a stored
     * choice it rules out is `blocked` and never measured. Left to the lane, the question reached the
     * real engine, whose verdicts follow the seed's prices and today's date: on 06/10/2026 it ruled
     * out the benchmark `openWithUnheldBenchmark` stores (`too_few_quotes`), and four tests waited for
     * that benchmark's row behind a comparison the page rightly never asked.
     *
     * So `installRiskMocks` answers every eligibility question, and by default it admits every asset
     * asked about, with no reasons: what the Dashboard's picker had before D378, when it never asked
     * and everything was selectable. Every test that names no verdict is unmoved by D378. An id listed
     * here gets its own verdict instead. The map is read when each question arrives, so a test may rule
     * an asset out between two questions — before moving the period, say — and leave the answer
     * already given as it was.
     *
     * The answer passes the generated `RiskEligibilityResponse` schema before it leaves, as
     * `risk-lab.spec.ts`'s `answerEligibility` does. The client validates every response, so a stub
     * drifted from the contract would otherwise reach the picker as `failed` — which locks nothing, and
     * every test on the default would stay green over it. Parsed in the stub, the drift throws in the
     * route handler instead: Playwright takes the throw as an unhandled error of the running test,
     * which fails at once with the schema's `ZodError` as its first error, pointing at the stub's parse.
     */
    eligibilityVerdicts?: Record<number, {level: 'eligible' | 'warning' | 'ineligible'; reasons: ReadonlyArray<'no_price_history' | 'no_prices' | 'too_few_quotes' | 'missing_fx' | 'starts_late' | 'stale_at_end'>}>;
    /**
     * Answers every eligibility question with a 500, the way an engine that failed does. D378's fourth
     * decision: a failed question locks nothing, so the picker reads `failed`, its choice `set`, and
     * the comparison is asked. Opt-in.
     */
    eligibilityFails?: boolean;
    /**
     * Holds every eligibility answer until this settles, so a test can read the picker while its
     * question is at the engine (`pending`); questions asked after it settles are answered at once.
     * Release it in `finally`: an answer still held when the page closes is dropped, never sent.
     */
    eligibilityGate?: Promise<unknown>;
    /**
     * Where each eligibility question is kept, as the page asked it — ids deduplicated, in the order
     * asked — and when it was asked and answered.
     *
     * `askedAt` and `answeredAt` are read on the clock of the risk queries: the length of the log
     * `installRiskMocks` returns, when the question arrived and when its answer left (`null` while it
     * is held). A risk query at index `i` of that log therefore left after the answer exactly when
     * `i >= answeredAt` — one ordering for both endpoints, so "the comparison waited for the verdict"
     * is read off the log and never inferred from two timelines.
     */
    eligibilityCalls?: Array<{assetIds: number[]; dateRange: {start: string; end: string | null}; targetCurrency: string; askedAt: number; answeredAt: number | null}>;
}

/**
 * The horizon the four-level panel asks its "bad month" VaR for.
 *
 * Mirrors `MONTHLY_VAR_HORIZON_DAYS` in `riskAnalysisHelpers`, on purpose rather
 * than imported: the dashboard test asserts that the panel really puts this
 * number on the wire, so a drift in the product shows up as a red here instead
 * of a constant that silently agrees with whatever was sent.
 *
 * The unit is calendar days: the backend turns them into the observations the
 * series holds (21 of a weekday series), and states that count beside them.
 */
const MONTHLY_VAR_HORIZON_DAYS = 30;

/**
 * A loss as the panel writes it: a real minus sign (U+2212), not a hyphen.
 *
 * Spelled with an escape because the two are indistinguishable in a diff, and a
 * test that fails on an invisible character costs an hour to read.
 */
function loss(percent: string): string {
    return `\u2212${percent}`;
}

const CATALOG = {
    items: [
        definition('historical_kpi', ['asset', 'portfolio'], ['historical', 'current_composition']),
        definition('correlation', ['asset_set', 'portfolio'], ['historical', 'current_composition']),
        definition('risk_contribution', ['portfolio'], ['current_composition']),
        definition('stress', ['asset', 'asset_set', 'portfolio'], ['current_composition']),
        definition('comparison', ['asset', 'portfolio'], ['historical', 'current_composition']),
        definition('historical_var', ['asset', 'portfolio'], ['historical', 'current_composition']),
        definition('drawdown_summary', ['asset', 'portfolio'], ['historical']),
        definition('simulation', ['asset', 'portfolio'], ['current_composition']),
        // Portfolio only, current composition only — copied from the plugin's own
        // declaration (`supported_scopes`/`supported_modes` in `risk_plugins/asset_risk_return/plugin.py`), not guessed. The
        // narrowness is the point: `buildBaseAnalytics` drops any code the
        // catalogue does not advertise *for this scope and this mode*, so a
        // fixture that advertised it for `historical` too would let the panel ask
        // in a mode the backend refuses and this suite would never notice.
        //
        // ⚠️ Until this line existed the analytic was unrequestable **in the
        // fixture**: the stub answered every code it was asked for, so a missing
        // entry here looked exactly like a panel that chose not to ask.
        definition('asset_risk_return', ['portfolio'], ['current_composition']),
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

function resultFor(request: RiskRequest, analytic: RiskAnalyticRequest, options: RiskMockOptions): Record<string, unknown> {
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
                    // RN-14, the positive twins «How does it move?» (RN-18) reads — the same numbers as
                    // `risk-mocks.ts`. The best day +3.4% lies in bin 6 (0.02 ≤ 0.034 < 0.04), the bar the green tail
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
                    items: [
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
            // original numbers byte for byte, and no other scope in this file
            // ever asks for a longer horizon, so nothing existing moves.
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
                    return_basis: 'twrr',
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

/**
 * Hold the live-price poll, unanswered, for the whole test.
 *
 * Mirrors `holdLivePricePoll` in `risk-lab.spec.ts`, with exactly its behaviour:
 * the same pattern and the same empty handler. A copy rather than an import,
 * because Playwright refuses to let one test file import another — so a change to
 * one is a change to both.
 *
 * Two pages poll `POST /assets/prices/current`: `/assets` for every listed asset
 * at once, and `/assets/{id}` for its own, each on load and every 30 s — Asset
 * Detail from a second timer too, 5 s in and every minute after. This file no
 * longer visits either (Asset Detail's risk tab lives in `risk-asset-detail.spec.ts`),
 * but keeps the hold so a test that ever does cannot reach the providers. Each
 * answered call is a portfolio mutation
 * twice over. The backend asks the live providers and writes today's prices into
 * the shared test database — measured on the test lane on 05/10/2026: one full run
 * of this file made real provider calls (eight live quotes, JustETF's live feeds,
 * two scraped pages) and wrote today's prices twice. And `zodios-client`'s
 * response interceptor calls `notifyPortfolioMutation`, which marks every cached
 * report and risk answer stale. Since the page cache (decision E1) a mark discards
 * nothing in flight, but each answer it marks is asked again on its next read:
 * refreshes these tests do not control, racing the very requests they measure.
 *
 * Held, never answered, because nothing else is inert: a stubbed answer, even an
 * empty one, still passes through that interceptor and still marks the caches
 * stale. An unanswered call does nothing at all. Each poller awaits it and, after
 * axios's 30 s timeout, catches the error — silently on Asset Detail, with one
 * non-critical warning on `/assets` — and none of them feeds `data-busy`, so the
 * pages' `data-busy="false"` still arrives. The handler
 * calls no route method, so nothing can throw when the context closes.
 *
 * Installed by `installRiskMocks`, so every test in this file holds it. Dashboard
 * and Broker Detail never poll, so for the tests that stay there it is inert.
 *
 * ⚠️ This isolates the tests; it repairs nothing. Outside this file the poll still
 * reaches the providers, writes on every visit and marks every cached answer
 * stale. All this does is stop these tests from depending on a race nobody
 * controls: a test that turns green only behind it was losing a race the product
 * still runs.
 */
async function holdLivePricePoll(page: Page): Promise<void> {
    await page.route(/\/api\/v1\/assets\/prices\/current(?:\?|$)/, () => {
        // Deliberately neither fulfilled nor continued: see above.
    });
}

/**
 * Answer the FX provider catalogue with an empty list, for the whole test.
 *
 * Matches `/api/v1/fx/providers` with or without a query string — GET is the only
 * method on that path — and never `/fx/providers/routes`, a different endpoint
 * that only reads the database and that Asset Detail awaits on load.
 *
 * Measured on the test lane on 05/10/2026, with `holdLivePricePoll` in place: one
 * full run of this file left a single real provider call in the backend log,
 * «SNB dimensions loaded: 25 currencies mapped» (`fx_providers.snb`) — an HTTP GET
 * to the Swiss National Bank's public API, from `SNBProvider._ensure_currency_map`.
 * The chain: `risk-sync-button` opens `PageSyncModal`, whose `$effect` fires
 * `getCurrencyGraph()` as it opens; that fetches this catalogue, and the backend's
 * `list_providers` awaits `get_supported_currencies()` from every provider it
 * lists, which for SNB is that GET. Once loaded, the map is cached for the life of
 * the backend process, so one line in the log is one process paying, not one
 * request. It writes nothing to the database; it is still an external dependency
 * of the suite, paid for by a test that only asserts that the modal is visible.
 *
 * Answered, no longer held (06/10/2026). A held request is not inert for ever:
 * axios rejects it after its 30 s timeout, and `getCurrencyGraph()` has no catch
 * and is not awaited by `PageSyncModal`, so a test that outlived the timeout would
 * leave an unhandled rejection on its page. An empty list is inert from the first
 * millisecond: a GET is never a portfolio mutation, so its answer invalidates
 * nothing (`isPortfolioAffectingMutation`); the graph is built from the currencies
 * alone, with no provider edge, and nothing here reads it; and the only trace is
 * an empty FX provider cache — an FX provider badge would show its code instead of
 * its icon. None is drawn here: those badges belong to sync results, and no test in
 * this file starts a sync. The currencies fetched beside it come from their own
 * request and still load.
 *
 * Installed by `installRiskMocks` beside the price poll, so every test in this
 * file answers it; the only one that ever sends it is the one that opens the modal.
 *
 * ⚠️ This isolates the tests; it repairs nothing. Outside this file, opening the
 * sync modal still asks SNB whenever the backend process has not loaded its map
 * yet. All this does is keep a call to a third party out of tests that never
 * needed one.
 */
async function emptyFxProviderCatalog(page: Page): Promise<void> {
    await page.route(/\/api\/v1\/fx\/providers(?:\?|$)/, async (route) => {
        await route.fulfill({status: 200, contentType: 'application/json', body: '[]'});
    });
}

async function installRiskMocks(page: Page, options: RiskMockOptions = {}): Promise<RiskRequest[]> {
    await holdLivePricePoll(page);
    await emptyFxProviderCatalog(page);

    const requests: RiskRequest[] = [];

    await page.route('**/api/v1/risk/catalog', async (route) => {
        await route.fulfill({
            status: 200,
            contentType: 'application/json',
            body: JSON.stringify(CATALOG),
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

    // The picker's own question since D378 (`eligibilityVerdicts` says why it is answered here). Every
    // asked id gets a verdict, deduplicated and in request order, as the engine answers, and the answer
    // passes the generated schema before it leaves.
    type EligibilityVerdict = NonNullable<RiskMockOptions['eligibilityVerdicts']>[number];
    const admitted: EligibilityVerdict = {level: 'eligible', reasons: []};
    await page.route('**/api/v1/risk/eligibility', async (route) => {
        const sent = (route.request().postDataJSON() ?? {}) as {asset_ids?: number[]; date_range?: {start?: string; end?: string | null}; target_currency?: string};
        const assetIds = [...new Set(sent.asset_ids ?? [])];
        const start = sent.date_range?.start ?? '';
        const end = sent.date_range?.end ?? null;
        const call = {assetIds, dateRange: {start, end}, targetCurrency: sent.target_currency ?? '', askedAt: requests.length, answeredAt: null as number | null};
        options.eligibilityCalls?.push(call);
        if (options.eligibilityGate) await options.eligibilityGate;

        const body = options.eligibilityFails
            ? {detail: 'E2E eligibility failure'}
            : schemas.RiskEligibilityResponse.parse({
                  items: assetIds.map((assetId) => {
                      const verdict = options.eligibilityVerdicts?.[assetId] ?? admitted;
                      // Never quoted, or not once in the period: no first or last quote to report either.
                      const quoted = !verdict.reasons.some((reason) => reason === 'no_prices' || reason === 'no_price_history');
                      // Too few quotes is fewer than the engine needs; every other verdict has plenty.
                      const quotes = !quoted ? 0 : verdict.reasons.includes('too_few_quotes') ? 3 : 60;
                      return {asset_id: assetId, level: verdict.level, reasons: [...verdict.reasons], first_quote: quoted ? start : null, last_quote: quoted ? (end ?? start) : null, quotes_in_period: quotes};
                  }),
                  // The engine's thresholds, `RISK_MIN_OBSERVATIONS` and `STALE_PRICE_THRESHOLD_DAYS`, as
                  // `risk-lab.spec.ts` copies them: the picker quotes them in its sentences, nothing reads them here.
                  min_quotes: 20,
                  stale_days: 7,
              });
        // Stamped as the answer leaves, with nothing awaited in between: no risk query can land between the two.
        call.answeredAt = requests.length;
        // A held answer released after the page closed has nowhere to go: dropped, never thrown at the next test.
        await route.fulfill({status: options.eligibilityFails ? 500 : 200, contentType: 'application/json', body: JSON.stringify(body)}).catch(() => undefined);
    });

    return requests;
}

/**
 * Every section of the four-level panel is gated on the capability catalog, so an
 * absent section means "unsupported" *or* "not loaded yet". The panel publishes
 * which one via `data-catalog`; wait for it before asserting on any section, or
 * the assertion is really a bet on fetch latency.
 *
 * Waits for the capability catalogue, then for the base wave to land. The second
 * half is what makes every section assertion below a statement about the answer
 * instead of a bet on fetch latency.
 */
async function waitForRiskLevels(page: Page): Promise<Locator> {
    const panel = page.getByTestId('risk-levels-panel');
    await expect(panel).toHaveAttribute('data-catalog', 'ready', {timeout: 20_000});
    await expect(panel).toHaveAttribute('data-busy', 'false', {timeout: 20_000});
    return panel;
}

async function openDashboardRisk(page: Page): Promise<Locator> {
    await navigateTo(page, '/dashboard');
    await expect(page.getByTestId('dashboard-page')).toBeVisible({timeout: 15_000});
    await page.getByTestId('dashboard-tab-risk').click();
    await expect(page.getByTestId('dashboard-risk-tab')).toBeVisible({timeout: 8_000});
    return waitForRiskLevels(page);
}

/**
 * Open L4's drawer and leave it demonstrably open, whichever state it was in — and nothing more.
 *
 * Asks before clicking rather than toggling blind: L4 starts closed today, but a
 * helper that assumes so would *close* it the day the panel remembers the
 * reader's last drawer, and the caller would then be asserting on an absence it
 * caused itself.
 *
 * Ends on L4's body being on screen, not merely on the section's attribute:
 * `data-open` flips synchronously with the click, so it says the drawer was
 * asked to open, not that anything inside it mounted. Which tools are open is
 * left as the reader's storage says (D377): the selector's own test reads the
 * first visit through this helper, and every other caller goes through
 * `openLevel4`.
 */
async function openLevel4Drawer(panel: Locator): Promise<Locator> {
    const level4 = panel.getByTestId('risk-level-4');
    await expect(level4).toBeVisible({timeout: 10_000});
    if ((await level4.getAttribute('data-open')) !== 'true') await panel.getByTestId('risk-level-4-toggle').click();
    await expect(level4).toHaveAttribute('data-open', 'true');
    await expect(panel.getByTestId('risk-l4')).toBeVisible({timeout: 8_000});
    return level4;
}

/** L4's tools, in the one order they are ever drawn in: observed, assumed, modelled. */
const L4_TOOLS = ['replay', 'shock', 'simulation'] as const;

/**
 * Open L4 with its three tools on screen, whichever of them were open before.
 *
 * Since D377 the reader picks L4's tools: none is open on a first visit, and the
 * ones left open come back from per-user storage. Every caller reads the three
 * rungs, so this adds each tool still closed — and only those: a tool remembered
 * from earlier in the same test is already open, and a click on it would be a
 * click on nothing.
 *
 * Not decided by a probe. Each tool is first seen settled into exactly one of its
 * two states, its box or its add button, so the click is chosen on a selector that
 * has rendered rather than on a read that may have arrived before it. Neither, or
 * both at once, fails here by name.
 *
 * Ends on what it promises: the three boxes on screen, and nothing left to add.
 */
async function openLevel4(panel: Locator): Promise<Locator> {
    const level4 = await openLevel4Drawer(panel);
    for (const tool of L4_TOOLS) {
        const box = level4.getByTestId(`risk-l4-${tool}`);
        const add = level4.getByTestId(`risk-l4-add-${tool}`);
        await expect(box.or(add), `L4 must show the ${tool} either open or offered, exactly once`).toHaveCount(1);
        if ((await add.count()) > 0) await add.click();
        await expect(box, `the ${tool} did not open`).toBeVisible({timeout: 8_000});
    }
    await expect(level4.locator('[data-testid^="risk-l4-add-"]'), 'a tool is still offered with all three open').toHaveCount(0);
    return level4;
}

async function openFirstBrokerRisk(page: Page): Promise<{brokerId: number; panel: Locator}> {
    await navigateTo(page, '/brokers');
    const firstBroker = page.getByTestId(/^broker-card-\d+$/).first();
    await expect(firstBroker).toBeVisible({timeout: 8_000});
    await firstBroker.click();
    await expect(page.getByTestId('broker-detail-page')).toBeVisible({timeout: 10_000});
    const match = page.url().match(/\/brokers\/(\d+)/);
    if (!match) throw new Error('Broker detail URL must contain a numeric broker ID.');
    await page.getByTestId('broker-tab-risk').click();
    await expect(page.getByTestId('broker-risk-tab')).toBeVisible({timeout: 8_000});
    return {brokerId: Number(match[1]), panel: await waitForRiskLevels(page)};
}

/**
 * Come back to the Broker Detail page the caller is already on, cold.
 *
 * A *document* load, not a route change, and the distinction is the whole reason
 * this helper exists. The capability catalogue is cached in a module
 * (`catalogCache` in `riskStore`), so a client-side navigation hands the next
 * panel a catalogue that is already present when it mounts, and every launcher
 * gated on that catalogue works by accident. Only a cold load puts a network
 * round trip between the panel mounting and the catalogue arriving, which is the
 * window a launcher can fall into.
 *
 * `reload` rather than a constructed URL: the tab lives in the query string
 * (`handleTabChange` → `buildTabUrl`), so coming back lands on Risk with the
 * panel mounted by the first render instead of by a later click — what a reader
 * who bookmarked or refreshed the Risk tab actually gets. The tab is then
 * checked rather than assumed: if it ever stopped being addressable the reload
 * would land on Overview, and a test waiting on a panel that never mounts would
 * be blaming the wrong thing.
 */
async function reloadBrokerRiskCold(page: Page): Promise<Locator> {
    await page.reload();
    await page.waitForSelector('html[data-i18n-ready="true"]', {timeout: 15_000});
    await expect(page.getByTestId('broker-risk-tab')).toBeVisible({timeout: 10_000});
    return waitForRiskLevels(page);
}

/** The analytic codes the mocked catalogue advertises for `portfolio` in one mode. */
function advertisedForPortfolio(mode: RiskRequest['mode']): Set<string> {
    return new Set(CATALOG.items.filter((item) => item.supported_scopes.includes('portfolio') && item.supported_modes.includes(mode)).map((item) => item.analytic_code));
}

/** Every analytic the panel asked for in one mode, across all portfolio requests. */
function portfolioAnalytics(requests: RiskRequest[], mode: RiskRequest['mode']): RiskAnalyticRequest[] {
    return requests.filter((request) => request.scope.kind === 'portfolio' && request.mode === mode).flatMap((request) => request.analytics);
}

/**
 * Pick the L3 benchmark from the picker on `panel`, and say which one was picked.
 *
 * `AssetSelect` forwards its `testid` to the `SearchSelect` it wraps — it hands it
 * down as `testId` and keeps none on its own layout div — so
 * `risk-l3-benchmark-select` names the select's root and its trigger carries
 * `risk-l3-benchmark-select-trigger`, the handle the shared-benchmark block at the
 * end of this file reads the shown choice from. The click below still goes
 * through `role=combobox`, which inside that root resolves to that very trigger:
 * a `SearchSelect` has exactly one.
 *
 * The id is read off the option rather than hardcoded, and *which* asset comes
 * first is deliberately not this helper's concern. On these two scopes the list
 * offers every asset, held ones included: what is measured is the portfolio, not
 * an asset, so nothing in it is excluded (developer's decision of 01/10/2026,
 * pinned by that same block). And the catalogue is seed data every other spec
 * shares, so no id in it is this test's to assume.
 *
 * Ends on the choice being in force on the page that made it — the click having
 * landed is what the caller is owed, and it is a stronger statement than the
 * dropdown merely having closed.
 */
async function chooseBenchmark(page: Page, panel: Locator): Promise<number> {
    const select = panel.getByTestId('risk-l3-benchmark-select');
    await expect(select).toBeVisible({timeout: 10_000});
    await select.getByRole('combobox').click();

    // Retried, not slept on: `AssetSelect` fetches the asset cache on mount, so
    // an open dropdown legitimately shows "loading" before it shows options.
    const option = page.getByTestId(/^search-select-option-\d+$/).first();
    await expect(option).toBeVisible({timeout: 10_000});
    const optionTestId = await option.getAttribute('data-testid');
    const assetId = Number(optionTestId?.replace('search-select-option-', ''));
    if (!Number.isInteger(assetId) || assetId <= 0) throw new Error(`Benchmark option must expose a numeric asset id, got ${optionTestId}.`);

    await option.click();
    await expect(panel.getByTestId('risk-l3-benchmark')).toHaveAttribute('data-benchmark-id', String(assetId), {timeout: 8_000});
    return assetId;
}

/**
 * Put the shared benchmark back to "never chosen".
 *
 * Required rather than tidy: the choice is persisted, and `L3Benchmark` launches
 * a `comparison` run by itself whenever it finds one stored. A test that walked
 * away from its pick would hand every later mount an extra analytic nobody asked
 * for — an intermittent that shows up in full runs and evaporates on re-run alone.
 *
 * Matched by suffix because the key is user-scoped (`lf_<userId>_...`) and a test
 * has no business knowing the numeric id of the account it logged in as. The
 * blast radius is still exactly the key this spec writes, not "whatever is in
 * storage".
 *
 * Never throws: it runs in a `finally`, where the only thing worse than a failed
 * cleanup is a failed cleanup that hides the failure it was cleaning up after.
 */
async function clearRiskBenchmark(page: Page): Promise<void> {
    await page
        .evaluate(() => {
            for (const key of Object.keys(localStorage)) {
                if (key.endsWith('_risk_benchmark_asset')) localStorage.removeItem(key);
            }
        })
        .catch(() => undefined);
}

/**
 * The broker sets one page's portfolio requests may be asked over: a single one for a
 * page whose scope is fixed (Broker Detail's `[[brokerId]]`), every reading of the owned
 * set for the Dashboard's (`ownedBrokerIds`).
 */
type BrokerSets = readonly (readonly number[])[];

/**
 * A portfolio request over exactly one of `brokerSets`, each compared as a set: both
 * sides sorted, so the order either lists them in is not the question. Never over an
 * empty set: no page asks one, and to the backend a missing or empty `broker_ids` is
 * "every broker the user can access" — the question the Dashboard no longer asks (R2/N)
 * — so an owned set read empty cannot let it pass for the Dashboard's.
 */
function portfolioOver(request: RiskRequest, brokerSets: BrokerSets): boolean {
    if (request.scope.kind !== 'portfolio') return false;
    const sorted = (ids: readonly number[]) => [...ids].sort((left, right) => left - right).join(',');
    const asked = sorted(request.scope.broker_ids ?? []);
    return brokerSets.some((ids) => ids.length > 0 && sorted(ids) === asked);
}

/** Every `comparison_asset_id` put on the wire by portfolio requests over one of `brokerSets` (`portfolioOver`). */
function comparisonAssetIds(requests: RiskRequest[], brokerSets: BrokerSets): number[] {
    return requests
        .filter((request) => portfolioOver(request, brokerSets))
        .flatMap((request) => request.analytics)
        .filter((analytic) => analytic.analytic_code === 'comparison')
        .map((analytic) => Number(analytic.parameters?.comparison_asset_id));
}

/**
 * The brokers this user owns, ascending: OWNER, with a share unset or above zero, as
 * `getOwnedBrokers()` keeps them. Since R2/N the Dashboard with no broker filter asks its
 * risk over every one of them — the scope that tells its requests apart from Broker
 * Detail's; a filter narrows it (RSK-F) — and `heldBenchmarkCandidate` walks them.
 *
 * Read from the backend through `page.request`, which no route of `installRiskMocks`
 * intercepts, and never hard-coded. The Dashboard's tests read it twice, just before the
 * page loads and once it has settled, and accept a request over either reading
 * (`portfolioOver`): a neighbour may create or delete a broker of this user while the page
 * reads its own (`dashboard-broker-filter-label.spec.ts`, in this category, creates one),
 * and that moves only which of the two the page saw.
 */
async function ownedBrokerIds(page: Page): Promise<number[]> {
    const response = await page.request.get('/api/v1/brokers');
    expect(response.ok(), 'the brokers this user can see must be listable').toBe(true);
    const brokers = ((await response.json()) as {items?: Array<{id: number; user_role?: string | null; user_share_percentage?: string | number | null}>}).items ?? [];
    return brokers
        .filter((broker) => broker.user_role === 'OWNER' && (broker.user_share_percentage == null || parseFloat(String(broker.user_share_percentage)) > 0))
        .map((broker) => broker.id)
        .sort((left, right) => left - right);
}

/** Owned-set readings as a message names them: `[3, 4]`, or `[3, 4] or [3, 4, 9]` when a neighbour moved the set in between. */
function readingsText(brokerSets: BrokerSets): string {
    return brokerSets.map((ids) => `[${ids.join(', ')}]`).join(' or ');
}

/**
 * Store `assetId` as the shared benchmark before the next document boots.
 *
 * Seeded through `addInitScript` rather than through the picker, because the
 * state under test is "already stored when the page loads": `riskBenchmark`
 * hydrates on its first read, and a value an init script writes is in
 * `localStorage` before any module of the app has evaluated, so the very first
 * mount reads it. The script runs again on every document load of this page,
 * which no navigation in between can therefore lose; `clearRiskBenchmark`, in
 * the caller's `finally`, takes it out of the document the test ends on.
 *
 * Writing, unlike clearing, cannot match by suffix: the store reads exactly one
 * key, so the seed has to spell it — `lf_<userId>_risk_benchmark_asset`, as
 * `storageKey()` in `riskBenchmarkStore` builds it — and the account's id is
 * asked of `/auth/me`, the endpoint the app resolves it from. The user-scoped
 * spelling only: on Dashboard and Broker Detail the `(app)` layout renders the
 * page once `checkAuth` has moved the client session to this user, so no read of
 * the `anon` key can come first.
 */
async function seedRiskBenchmark(page: Page, assetId: number): Promise<void> {
    const response = await page.request.get('/api/v1/auth/me');
    expect(response.ok(), 'the benchmark is stored under a user-scoped key, so the seed needs the id the app resolves').toBe(true);
    const userId = ((await response.json()) as {user?: {id?: number}}).user?.id;
    expect(Number.isInteger(userId), `auth/me must publish an integer user id, read ${String(userId)}`).toBe(true);
    await page.addInitScript(
        ({key, value}) => {
            try {
                window.localStorage.setItem(key, value);
            } catch {
                // Storage disabled: the choice never arrives, and the assertions that read it say so.
            }
        },
        {key: `lf_${userId}_risk_benchmark_asset`, value: String(assetId)},
    );
}

/** Every asset on the list the picker is built from — `/assets/query`, what `assetStore` loads — with the name it is drawn by. */
async function assetDisplayNames(page: Page): Promise<Map<number, string>> {
    const response = await page.request.get('/api/v1/assets/query');
    expect(response.ok(), 'the asset list the picker is built from must be readable').toBe(true);
    const items = (await response.json()) as Array<{id: number; display_name?: string | null}>;
    return new Map(items.map((item) => [Number(item.id), String(item.display_name ?? '').trim()]));
}

/**
 * What one broker holds now: its report's summary holdings, deduplicated and
 * ascending — or `null` when the report is refused, as for a broker deleted
 * between the listing and this request.
 */
async function brokerHoldings(page: Page, brokerId: number): Promise<number[] | null> {
    const response = await page.request.post('/api/v1/portfolio/report', {
        data: {
            broker_ids: [brokerId],
            include_summary: true,
            include_history: false,
            include_allocation_history: false,
            include_breakdown: false,
            include_positions_contribution: false,
        },
    });
    if (!response.ok()) return null;
    const report = (await response.json()) as {summary?: unknown};
    // The generated union types let a scalar arrive wrapped, so it is read the way the pages read it.
    const summary = (Array.isArray(report.summary) ? report.summary[0] : report.summary) as {holdings?: Array<{asset_id: number}>} | null | undefined;
    return [...new Set((summary?.holdings ?? []).map((holding) => holding.asset_id))].sort((left, right) => left - right);
}

/** A held asset to store as the benchmark: the broker that holds it, and the name the picker draws it by. */
interface HeldBenchmark {
    brokerId: number;
    assetId: number;
    displayName: string;
}

/**
 * An asset this user holds now, through a broker the Dashboard counts.
 *
 * Read from the backend, never from the page under test, and through
 * `page.request`, which the routes of `installRiskMocks` do not intercept. The
 * holdings come from `/portfolio/report` — the question both pages ask for
 * theirs — one broker at a time, over the brokers `getOwnedBrokers()` keeps
 * (owner, share unset or above zero). So one answer serves both scopes: Broker
 * Detail filtered its picker by what its own report holds, and the Dashboard by
 * what the report over every such broker holds — which contains it, since a
 * positive holding in one broker is still held in their sum.
 *
 * Oldest broker first, by id rather than by the name order the list arrives in.
 * The seed creates its brokers before any test runs, so the lowest ids are
 * fixture; a broker another spec creates — and may delete mid-run — can carry a
 * name such as `CA Contract …`, which sorts ahead of every seeded one. A broker
 * that vanished under this test would turn a red about the picker into a red
 * about a missing page.
 *
 * The asset must also be on the list the picker is built from, under a
 * non-empty name: the tests read the trigger by that name.
 */
async function heldBenchmarkCandidate(page: Page): Promise<HeldBenchmark> {
    const owned = await ownedBrokerIds(page);

    const names = await assetDisplayNames(page);
    const refused: number[] = [];
    for (const brokerId of owned) {
        const held = await brokerHoldings(page, brokerId);
        if (held === null) {
            refused.push(brokerId);
            continue;
        }
        const assetId = held.find((id) => (names.get(id) ?? '') !== '');
        if (assetId !== undefined) return {brokerId, assetId, displayName: names.get(assetId) ?? ''};
    }
    throw new Error(`No broker this user owns holds an asset the picker can name (owned: ${owned.join(', ') || 'none'}; report refused: ${refused.join(', ') || 'none'}). Check populate_mock_data.py.`);
}

/**
 * The Dashboard's risk tab, handed back only once the page knows what the
 * portfolio holds.
 *
 * The picker's options are a function of the holdings — they used to be
 * filtered by them — and the Dashboard learns its holdings from its own report,
 * which it asks for only after the asset cache has landed (`onMount` awaits
 * `ensureAssetsLoaded()` first). So there is a window, often the whole of
 * `openDashboardRisk`, in which the list is complete and the holdings are still
 * unknown: a filter on holdings has nothing to filter yet, and a claim about held
 * assets read there says nothing about held assets.
 *
 * `data-busy` on `dashboard-page` is the page's own signal that its report has
 * landed: it starts `true`, and drops only after `summary` — the object
 * `assetIds` is drawn from — has been assigned.
 */
async function openDashboardRiskWithHoldings(page: Page): Promise<Locator> {
    const panel = await openDashboardRisk(page);
    await expect(page.getByTestId('dashboard-page')).toHaveAttribute('data-busy', 'false', {timeout: 20_000});
    return panel;
}

/**
 * One broker's Risk tab, mounted only after its page knows what the broker holds.
 *
 * Opened by id rather than through the list, which `openFirstBrokerRisk` walks
 * by position: these tests need a broker that holds something, and the first
 * card is whichever name sorts first.
 *
 * Broker Detail loads the asset cache and its report side by side and publishes
 * no busy flag on its root, so the barrier is its refresh control, disabled
 * while `pageBusy.busy`: the first load is tracked (`broker-first-load`) and
 * ends only after the `Promise.all` of the broker, its overview and the broker
 * and asset caches, and `loadOverview` assigns `portfolioSummary` — the object
 * `assetIds` is drawn from — before it resolves. The Risk tab is opened after
 * it, so the picker mounts with the holdings already known.
 */
async function openBrokerRiskWithHoldings(page: Page, brokerId: number): Promise<Locator> {
    await navigateTo(page, `/brokers/${brokerId}`);
    await expect(page.getByTestId('broker-detail-page')).toBeVisible({timeout: 10_000});
    await expect(page.getByTestId('broker-refresh')).toBeEnabled({timeout: 20_000});
    await page.getByTestId('broker-tab-risk').click();
    await expect(page.getByTestId('broker-risk-tab')).toBeVisible({timeout: 8_000});
    return waitForRiskLevels(page);
}

/**
 * Open the benchmark picker on `panel`, and hand it back open on a loaded list.
 *
 * Ends on an option being drawn, not on the click: `AssetSelect` fetches the
 * asset cache on mount and the open list reads "loading" until it lands, so an
 * absence read before this line would be about latency. Every locator is scoped
 * to the picker's own root — the dropdown renders inside it, fixed-positioned —
 * because every `SearchSelect` in the app names its options
 * `search-select-option-*`.
 */
async function openBenchmarkPicker(panel: Locator): Promise<Locator> {
    const picker = panel.getByTestId('risk-l3-benchmark-select');
    await expect(picker).toBeVisible({timeout: 10_000});
    await picker.getByTestId('risk-l3-benchmark-select-trigger').click();
    await expect(picker.getByTestId(/^search-select-option-\d+$/).first()).toBeVisible({timeout: 10_000});
    return picker;
}

/**
 * Close the picker, and end on the trigger at rest.
 *
 * Escape from the inline search box, which `SearchSelect` handles as a close.
 * The post-condition has three parts because each absence needs the presence
 * beside it: no option and no search box say the list is gone, and the visible
 * trigger says what replaced it — without it, "nothing drawn in the trigger" would
 * also hold for a trigger that is not there.
 */
async function closeBenchmarkPicker(picker: Locator): Promise<void> {
    await picker.getByTestId('risk-l3-benchmark-select-search').press('Escape');
    await expect(picker.getByTestId(/^search-select-option-\d+$/)).toHaveCount(0);
    await expect(picker.getByTestId('risk-l3-benchmark-select-search')).toHaveCount(0);
    await expect(picker.getByTestId('risk-l3-benchmark-select-trigger')).toBeVisible();
}

/**
 * L3's table: one row per holding, and the references it opens with (developer's reviews 3 and 4,
 * 06/10/2026). The four L3 cards are gone — «si assorbono nella tabella» — and their figures are the
 * portfolio's row, `ref-portfolio`, whose cells are `risk-l3-row-ref-<column>`.
 *
 * A benchmark nobody holds is a row added too, `ref-<assetId>`, and its cells share the portfolio's
 * testids: a cell is therefore always read inside its own row, never by testid alone.
 */
function l3Table(scope: Locator): Locator {
    return scope.getByTestId('risk-l3-table');
}

/** The portfolio's row of L3's table. */
function l3PortfolioRow(scope: Locator): Locator {
    return l3Table(scope).locator('tbody tr[data-row-id="ref-portfolio"]');
}

/** One figure of the portfolio's row: `weight`, `volatility`, `expectedReturn`, `sortino`, `sharpe`, `beta`, `correlation`. */
function l3PortfolioCell(scope: Locator, column: string): Locator {
    return l3PortfolioRow(scope).getByTestId(`risk-l3-row-ref-${column}`);
}

/**
 * The benchmark's row of L3's table, whichever it is: added (`ref-<id>`) when nobody holds it, the
 * holding's own (`<id>`) when someone does — the one of the two carrying the benchmark's mark.
 */
function l3BenchmarkRow(scope: Locator, assetId: number): Locator {
    return l3Table(scope)
        .locator(`tbody tr[data-row-id="ref-${assetId}"], tbody tr[data-row-id="${assetId}"]`)
        .filter({has: scope.page().locator('[data-role-mark="benchmark"]')});
}

/** The holdings `asset_risk_return` reports in this file's stub (`resultFor`): ids 1 and 2, nothing else. */
const STUB_HOLDINGS: readonly number[] = [1, 2];

/**
 * An asset the stub's portfolio does not hold, to stand as a benchmark nobody holds: L3 adds a row of
 * its own for it, `ref-<id>`. Read from the list the picker is built from, so the stored id is one the
 * page can put in force (`set`), and never one of `STUB_HOLDINGS`, which would be a held benchmark.
 */
async function unheldBenchmarkId(page: Page): Promise<number> {
    const names = await assetDisplayNames(page);
    const candidate = [...names].find(([assetId, name]) => !STUB_HOLDINGS.includes(assetId) && name !== '');
    if (!candidate) throw new Error(`No asset outside ${STUB_HOLDINGS.join(', ')} to stand as a benchmark nobody holds. Check populate_mock_data.py.`);
    return candidate[0];
}

/**
 * The catalogue's sentence for `key`, in the language the page is drawn in.
 *
 * Read from `<html lang>`, which the root layout keeps on the language actually shown — the same reading
 * as `risk-lab.spec.ts`'s, replicated rather than imported because a spec does not reach into another
 * spec's helpers. A key the catalogue lacks fails here, by name.
 */
async function catalogueSentence(page: Page, key: string): Promise<string> {
    const lang = ((await page.locator('html').getAttribute('lang')) ?? '').split('-')[0];
    const sentence = catalogueText(lang, key);
    expect(sentence, `the "${lang}" catalogue has no message for ${key}`).not.toBe(key);
    return sentence;
}

/**
 * Drag a column's right edge by `dx` pixels, the way a reader does.
 *
 * DataTable's resize handle is the last 6 px of the title cell: absolutely placed on its right edge,
 * shown only while the pointer is over the cell, and listened to on `mousedown`, after which the
 * document follows the pointer until `mouseup`. It carries no testid, so it is found by what it is to
 * the pointer — the element under the cell's right edge, whose cursor is `col-resize` — and never by
 * a class. A handle that is not there fails here, by name, instead of a drag that silently did nothing.
 */
async function dragColumnEdge(page: Page, header: Locator, dx: number): Promise<void> {
    await header.scrollIntoViewIfNeeded();
    const edge = await header.evaluate((cell) => {
        const box = cell.getBoundingClientRect();
        const x = box.right - 3;
        const y = box.top + box.height / 2;
        const hit = document.elementFromPoint(x, y);
        return {x, y, handle: hit !== null && hit !== cell && cell.contains(hit) && getComputedStyle(hit).cursor === 'col-resize'};
    });
    expect(edge.handle, `no resize handle under the right edge of ${await header.getAttribute('data-testid')}`).toBe(true);
    await page.mouse.move(edge.x, edge.y);
    await page.mouse.down();
    await page.mouse.move(edge.x + dx / 2, edge.y, {steps: 4});
    await page.mouse.move(edge.x + dx, edge.y, {steps: 4});
    await page.mouse.up();
}

/**
 * One rest of the pointer on a trigger, in `hoverUntilHelpOpens`: six times the Tooltip's own delay (`showDelayMs`,
 * 500 ms). It is all the room a delay run late gets: the next attempt's move to the corner disarms a delay still
 * pending (`handlePointerLeave`), so a wider deadline buys more rests, never a longer one. Widened on 17/10/2026 from
 * 2 s, four times the delay, together with the deadline: on the deadline's evidence, not a measurement of its own.
 */
const HELP_REST_MS = 3_000;

/**
 * How long `hoverUntilHelpOpens` rests on a trigger again before a help that never opened is a red: a deadline, not a
 * delay. 17/10/2026, load 94–115: 10 s did not fit; 20 s — inside the 90 s budget of «Risk analysis functional
 * integration», so a help that never opens still fails here, by name.
 */
const HELP_OPEN_DEADLINE_MS = 20_000;

/**
 * Rest the pointer on `trigger` until the help it carries is open, and hand that help back.
 *
 * The project's Tooltip arms its delay on `mouseenter` and opens only if the pointer is still on the
 * trigger when the delay ends: a `mouseleave` in between disarms it. A single hover is therefore a bet
 * that nothing moves under the pointer for that long, and a parallel run takes the other side of it: L3's
 * table may still be fitting its columns to their titles after the hover, or a busy main thread runs the
 * delay late. Measured on `front-portfolio risk` at 2 workers (16/10/2026): no help in the snapshot taken
 * when a single hover's assertion gave up, the right help open in the screenshot taken after it.
 *
 * So every attempt enters the trigger afresh and gives its help a few times that delay to open, and the
 * attempts repeat until the deadline. Afresh means from the page's corner, where no Tooltip is drawn: a
 * pointer already resting on the trigger fires no new `mouseenter`, and a hover alone would never arm
 * the delay again. Leaving for the corner also disarms a delay the last attempt left pending, so attempts
 * never add up: a delay run late must fit in one rest, and the deadline only buys more of them. For the
 * deadline, on the same category at 2 workers — 17/10/2026, load 94–115: 10 s did not fit; 20 s. No sleep:
 * every attempt ends on an assertion.
 *
 * The help is portalled to `<body>`, so it is found by its testid on the whole page: the caller starts
 * from a pointer that left no other help open, and reads the help's text itself.
 */
async function hoverUntilHelpOpens(page: Page, trigger: Locator, why: string): Promise<Locator> {
    const help = page.getByTestId('tooltip-content');
    await expect(async () => {
        await page.mouse.move(0, 0);
        await trigger.hover();
        await expect(help).toBeVisible({timeout: HELP_REST_MS});
    }, why).toPass({timeout: HELP_OPEN_DEADLINE_MS});
    return help;
}

/**
 * The figure titles of a DataTable that do not fit their column, each said with how; empty when every
 * one fits.
 *
 * A title is cut two ways. As drawn now: it spills out of its cell's content box — DataTable writes its
 * titles on one line and does not clip them, so a narrow column lets its title run into the next one.
 * And at the column's own width — the `width` DataTable sets on the cell, what the column is drawn at
 * when the table has no room to spare — when that width cannot hold the title and the cell's padding:
 * a table with room to spare stretches its columns and would hide that.
 */
async function cutTitles(table: Locator, columns: readonly string[]): Promise<string[]> {
    return table.evaluate(
        (root, ids) =>
            ids.flatMap((id) => {
                const cell = root.querySelector<HTMLElement>(`thead th[data-testid="dt-header-${id}"]`);
                const title = cell?.querySelector<HTMLElement>(`[data-testid="dt-sort-${id}"]`);
                if (!cell || !title) return [`${id}: no title drawn`];
                const style = getComputedStyle(cell);
                const padding = parseFloat(style.paddingLeft) + parseFloat(style.paddingRight);
                const box = cell.getBoundingClientRect();
                const drawn = title.getBoundingClientRect();
                const needs = Math.max(title.scrollWidth, drawn.width);
                const own = parseFloat(cell.style.width) - padding;
                const problems: string[] = [];
                if (drawn.left < box.left + parseFloat(style.paddingLeft) - 0.5 || drawn.right > box.right - parseFloat(style.paddingRight) + 0.5) problems.push(`spills out of its cell (title ${drawn.left.toFixed(1)}–${drawn.right.toFixed(1)}, cell ${box.left.toFixed(1)}–${box.right.toFixed(1)})`);
                if (!(needs <= own + 0.5)) problems.push(`needs ${needs.toFixed(1)} px, its column's own width holds ${own.toFixed(1)}`);
                return problems.length > 0 ? [`${id}: ${problems.join('; ')}`] : [];
            }),
        [...columns],
    );
}

// Earned parallel: this file's blocks own the data they touch and wait on published
// state, so they share the backend with their neighbours instead of queueing behind
// them. Verified by a green run of the whole category at 4 workers.
test.describe.configure({mode: 'parallel'});

test.describe('Risk analysis functional integration', () => {
    // A budget, not a wait: room for each test's own deadlines (barriers, the
    // benchmark picker, polls) to run out first on a busy machine, so a red names
    // its step instead of «Test timeout of 30000ms exceeded».
    test.describe.configure({timeout: 90_000});

    test.beforeEach(async ({page}) => {
        await login(page, TEST_USER);
    });

    test('dashboard renders base analytics, quality, warnings, sync and capability gate', async ({page}) => {
        const requests = await installRiskMocks(page);

        // Armed before the first navigation: a request is an *edge*, and a
        // listener attached after the click would be unable to say whether the
        // closed level had already paid for its catalogue.
        const scenarioCatalogCalls: string[] = [];
        page.on('request', (request) => {
            if (request.url().includes('/api/v1/risk/scenario-catalog')) scenarioCatalogCalls.push(request.url());
        });

        const panel = await openDashboardRisk(page);

        // The Dashboard opens with no beta notice at all, and that absence is the
        // claim: every level has left beta, the simulation last (RN-06, Q6). The
        // simulation rung, opened, carries none either: the level-4 test reads it.
        // `toHaveCount(0)` rather than `not.toBeVisible()`: only a count tells an
        // absent node from a hidden one.
        await expect(page.getByTestId('risk-beta-banner')).toHaveCount(0);

        // The unfiltered Dashboard's scope is every owned broker, so it must carry
        // no subset label (a broker filter adds it, RSK-F: dashboard-cache). Broker Detail asserts the mirror image; the pair is what makes
        // the label mean something, since its text is translated and unassertable.
        await expect(panel.getByTestId('risk-scope-label')).toHaveCount(0);

        // --- L1: the scale of harm, every figure straight from the stub -------
        await expect(panel.getByTestId('risk-level-1')).toBeVisible();
        // A bad day and a bad month are separate observations carried by two
        // instances of one analytic: equal numbers here would pass even if the
        // panel read both rows off whichever result happened to arrive first.
        await expect(panel.getByTestId('risk-l1-card-day-value')).toHaveText(loss('3.1%'));
        await expect(panel.getByTestId('risk-l1-card-month-value')).toHaveText(loss('9.4%'));
        // The worst fall arrives as `-0.087` under the `le=0` convention and must
        // read as a positive magnitude of 8,7%, not as a dropped contradiction.
        await expect(panel.getByTestId('risk-l1-card-worst-value')).toHaveText(loss('8.7%'));
        await expect(panel.getByTestId('risk-l1-duration-worst')).toBeVisible();
        // F-6: which one it was. The worst fall from its peak to its trough, and the worst month the series really
        // went through beside the average of the worst 5 % the card prints; the day has its own date (below).
        await expect(panel.getByTestId('risk-l1-period-worst')).toHaveAttribute('data-from', '2023-11-14');
        await expect(panel.getByTestId('risk-l1-period-worst')).toHaveAttribute('data-to', '2023-12-03');
        await expect(panel.getByTestId('risk-l1-worst-month')).toContainText(loss('12.1%'));
        await expect(panel.getByTestId('risk-l1-period-month')).toHaveAttribute('data-from', '2023-11-14');
        await expect(panel.getByTestId('risk-l1-period-month')).toHaveAttribute('data-to', '2023-12-14');
        await expect(panel.getByTestId('risk-l1-period-day')).toHaveCount(0);
        await expect(panel.getByTestId('risk-l1-recovery-worst')).toBeVisible();
        // Where the portfolio stands now is a different question from its worst
        // moment, and the drawdown summary is what answers it.
        await expect(panel.getByTestId('risk-l1-card-current-value')).toHaveText(loss('3.2%'));

        // --- L1: the acquired measures, as second rows and never as cards -----
        //
        // The count is the assertion. These four measures refine two figures that
        // are already on screen, so promoting any of them to a card of its own
        // would restate the change of scale this level exists to remove. Four
        // cards is the contract: three rungs plus the current drawdown.
        //
        // ⚠️ Scoped to the grid's DIRECT children on purpose. A plain
        // `[data-testid^="risk-l1-card-"]` counts 28, not 4: `RiskMetricCard`
        // derives its label, value, caption, technical name, docs link and accent
        // testids from the card's own, so the prefix that reads like "the cards"
        // matches every part of every card. Anchoring to the grid counts objects
        // instead of fragments, and still fails if a fifth card appears.
        await expect(panel.getByTestId('risk-l1-cards').locator('> div > [data-testid^="risk-l1-card-"]')).toHaveCount(4);
        await expect(panel.getByTestId('risk-l1-worst-realization')).toContainText(loss('3.8%'));
        // The day is written the way the language writes a day (F8, 06/11/2026), never as an ISO date.
        const worstDayDate = panel.getByTestId('risk-l1-worst-realization-date-value');
        await expect(worstDayDate).toContainText('2023');
        await expect(worstDayDate).toContainText('21');
        await expect(worstDayDate).not.toHaveText(/\d{4}-\d{2}-\d{2}/);
        // ⚠️ 90%, from the fixture's `drawdown_confidence_level`. The usual 95% is
        // a default the backend publishes, not a constant: this assertion turns red
        // the moment anyone writes the familiar number into the label.
        await expect(panel.getByTestId('risk-l1-drawdown-at-risk')).toContainText('90');
        await expect(panel.getByTestId('risk-l1-drawdown-at-risk')).toContainText(loss('7.1%'));
        await expect(panel.getByTestId('risk-l1-conditional-drawdown-at-risk')).toContainText(loss('7.9%'));

        // --- L1: the two representations that had no reader until now ---------
        //
        // Six points, and the count matters: the series is shorter than the
        // window it spans because only trading days appear. A chart fed by an
        // interpolation would have some other number here.
        await expect(panel.getByTestId('risk-l1-underwater-chart')).toHaveAttribute('data-point-count', '6');
        // The ulcer index is a row of the worst fall's card, beside the drawdown at risk (D4, 07/11/2026), and no longer the
        // caption of that curve.
        await expect(panel.getByTestId('risk-l1-card-worst').getByTestId('risk-l1-ulcer')).toBeVisible();
        await expect(panel.getByTestId('risk-l1-underwater').getByTestId('risk-l1-ulcer')).toHaveCount(0);

        await expect(panel.getByTestId('risk-l1-histogram-bars')).toHaveAttribute('data-bin-count', '7');
        await expect(panel.getByTestId('risk-l1-histogram-observations')).toContainText('60');
        // The cut lands in bin 2 by the half-open rule −0,03 ≤ −0,021 < −0,02, and
        // in exactly one bin. Asserting the neighbours is what separates "the
        // right bar" from "a bar": an off-by-one would still highlight something.
        await expect(panel.getByTestId('risk-l1-histogram-bin-2')).toHaveAttribute('data-holds-cut', 'true');
        await expect(panel.getByTestId('risk-l1-histogram-bars').locator('[data-holds-cut="true"]')).toHaveCount(1);
        // Two bars lie entirely beyond the cut. This is the shading that gives the
        // threshold a meaning: without it the marker points at nothing.
        await expect(panel.getByTestId('risk-l1-histogram-bars').locator('[data-below-cut="true"]')).toHaveCount(2);
        await expect(panel.getByTestId('risk-l1-histogram-bin-2')).toHaveAttribute('data-below-cut', 'false');
        // The cut label as text (D380): the stub's −0.021 reads «−2.1%». `cut` is in percent
        // units while `figurePercent` takes a fraction, so the label divides by 100 on the way
        // in — the one conversion the unit tests cannot see. Without it the same stub prints
        // «−210.0%», which does not contain «−2.1%». The figure is not translated.
        await expect(panel.getByTestId('risk-l1-histogram-cut')).toContainText(loss('2.1%'));
        // The axis ends, read off the stub's first lower bound (−0.06) and last upper bound (0.04): positions, one decimal.
        // The chart is a canvas since F-5, so the section publishes the two ends as text (the same `axisPercent` the axis labels
        // use), and the bars' tooltips as the entries of a hidden list: this is what a test, and a screen reader, can read.
        const histogram = panel.getByTestId('risk-l1-histogram');
        await expect(histogram.getByTestId('risk-l1-histogram-axis-min')).toHaveText(loss('6.0%'));
        await expect(histogram.getByTestId('risk-l1-histogram-axis-max')).toHaveText('4.0%');
        // The chart itself is drawn, by ECharts, and says when it is done.
        await expect(histogram.getByTestId('risk-l1-histogram-chart')).toHaveAttribute('data-chart-ready', 'true');
        // What it drew, read off the instance the chart publishes (`__lfChart`): one bar per bin of the stub, and the threshold
        // line at the stub's cut (−0.021, written in percent units).
        const drawn = await histogram.getByTestId('risk-l1-histogram-chart').evaluate((element) => {
            const chart = (element as unknown as {__lfChart: {getOption(): {series: {data: unknown[]; markLine?: {data?: ({xAxis?: number} | {xAxis?: number}[])[]}}[]}}}).__lfChart;
            const series = chart.getOption().series[0];
            const line = series.markLine?.data?.[0];
            return {bars: series.data.length, cut: (Array.isArray(line) ? line[0] : line)?.xAxis ?? null};
        });
        expect(drawn.bars, 'the chart drew a different number of bars than the engine binned').toBe(7);
        expect(drawn.cut, 'the chart has no threshold line at the cut').toBeCloseTo(-2.1, 6);
        // The tooltip of a bar (F8, 06/11/2026): the interval typeset by KaTeX, in a box of the chart's own, with the days beneath.
        await histogram.getByTestId('risk-l1-histogram-chart').evaluate((element) => (element as unknown as {__lfChart: {dispatchAction(action: unknown): void}}).__lfChart.dispatchAction({type: 'showTip', seriesIndex: 0, dataIndex: 2}));
        await expect(histogram.getByTestId('risk-l1-histogram-chart').locator('.katex').first(), 'the interval of the bar is not typeset').toBeVisible();
        // Zoom (D3, 07/11/2026): the chart takes a zoom window like the others do — seven bars carry no slider, and the window the
        // chart is given is the one it holds.
        const zoom = await histogram.getByTestId('risk-l1-histogram-chart').evaluate((element) => {
            const chart = (element as unknown as {__lfChart: {dispatchAction(action: unknown): void; getOption(): {dataZoom: {type: string; start: number; end: number}[]}}}).__lfChart;
            const before = chart.getOption().dataZoom.map((entry) => entry.type);
            chart.dispatchAction({type: 'dataZoom', start: 10, end: 60});
            const after = chart.getOption().dataZoom[0];
            return {before, start: Math.round(after.start), end: Math.round(after.end)};
        });
        expect(zoom.before, 'the histogram has no zoom').toContain('inside');
        expect(zoom.before, 'a slider for seven bars').not.toContain('slider');
        expect([zoom.start, zoom.end]).toEqual([10, 60]);
        await expect(histogram.getByTestId('risk-l1-histogram-chart')).toHaveAttribute('data-has-slider', 'false');

        // Nothing came back degraded, so nothing is disclosed. The mirror of the
        // two-entry assertion in the unavailable test: without this half, a
        // disclosure row that rendered unconditionally — or one wired to a
        // constant — would satisfy that half and never be noticed here.
        await expect(panel.getByTestId('risk-level-1-health')).toHaveCount(0);
        await expect(panel.getByTestId('risk-level-3-health')).toHaveCount(0);

        // --- L2: weight against risk contribution -----------------------------
        await expect(panel.getByTestId('risk-level-2')).toBeVisible();
        await expect(panel.getByTestId('risk-l2-weight-1')).toHaveText('60.0%');
        await expect(panel.getByTestId('risk-l2-contribution-1')).toHaveText('65.0%');
        await expect(panel.getByTestId('risk-l2-divergence-1')).toHaveText('+5.0pp');
        // The holding that produces more risk than it weighs leads: the ordering
        // is the argument, and an unordered list would answer a different question.
        // `.first()` is safe on a collection this test's own stub populated.
        await expect(panel.getByTestId('risk-l2-rows').locator('[data-testid^="risk-l2-row-"]').first()).toHaveAttribute('data-testid', 'risk-l2-row-1');
        // The rows are fractions of NAV, so they describe less than the whole
        // portfolio whenever something cannot be priced. The residual is read off
        // the attribute rather than the rendered line, because the label beside it
        // is translated and a text assertion would pass or fail by locale.
        await expect(panel.getByTestId('risk-l2-uncovered')).toHaveAttribute('data-uncovered', '0.05');

        // --- L3: is the risk being paid for -----------------------------------
        // The four cards are the table's portfolio row since the developer's review of 06/10/2026.
        // Its Sortino and Sharpe are the KPI's; its volatility is its dot's — `asset_risk_return`'s
        // 0.118, not the KPI's 0.142, which this stub sets apart on purpose — so the row and the
        // dot it stands for always agree.
        await expect(panel.getByTestId('risk-level-3')).toBeVisible();
        await expect(l3PortfolioCell(panel, 'sortino')).toHaveText('1.68');
        await expect(l3PortfolioCell(panel, 'sharpe')).toHaveText('1.21');
        await expect(l3PortfolioCell(panel, 'volatility')).toHaveText('11.8%');

        // --- Provenance: what the figures were computed over -------------------
        // `RiskResultFrame` publishes this and only the legacy panel uses it, so
        // the four levels rendered measurements with no window attached. The same
        // asset pair correlates 0.96 over one month and 0.67 over one year: a
        // number without its window is an assertion, not a measurement.
        const l1Metadata = panel.getByTestId('risk-level-1-metadata');
        await expect(l1Metadata).toBeVisible();

        // **Two rows, and the fixture did not have to be bent to produce them.**
        // `historical_kpi` reports `twrr` while `historical_var` and
        // `drawdown_summary` report `price_only`, so L1 aggregates figures
        // computed on two different bases — something no surface has ever said.
        // A design that picked one result as representative would print a single
        // basis over all three, which is the failure this split exists to avoid.
        await expect(l1Metadata).toHaveAttribute('data-rows', '2');

        // Open it the way a reader would. Asserting through a closed `<details>`
        // would pass on `textContent` alone and prove nothing about the
        // disclosure working.
        await l1Metadata.locator('summary').click();
        await expect(panel.getByTestId('risk-level-1-metadata-observations').first()).toBeVisible();
        await expect(panel.getByTestId('risk-level-1-metadata-observations').first()).toHaveText('60');

        const bases = panel.getByTestId('risk-level-1-metadata-basis');
        await expect(bases).toHaveCount(2);
        // Read off the attribute, which carries the backend token, rather than
        // off the rendered sentence, which is translated.
        await expect(panel.locator('[data-testid="risk-level-1-metadata-row"][data-codes="historical_var drawdown_summary"]')).toHaveCount(1);
        await expect(panel.locator('[data-testid="risk-level-1-metadata-row"][data-codes="historical_kpi"]')).toHaveCount(1);

        // The guard of `translateOrRaw` on the real catalogue: the return-basis line of `RiskResultFrame`
        // builds this same key unguarded, and a basis it has not seen prints
        // `risk.returnBasis.<value>` on screen. Neither row may do that.
        for (const text of await bases.allTextContents()) {
            expect(text).not.toContain('risk.returnBasis.');
            expect(text.trim().length).toBeGreaterThan(0);
        }

        // --- Data quality -----------------------------------------------------
        // Scoped to the panel: the dashboard renders a banner of its own, and an
        // unscoped locator would be satisfied by the wrong one.
        const banner = panel.getByTestId('data-quality-banner');
        await expect(banner).toBeVisible();
        const bannerToggle = banner.getByTestId('data-quality-toggle');
        await expect(bannerToggle).toBeVisible();
        // Grouped mode starts folded, but asking beats assuming: a banner that
        // opened itself would otherwise be closed by an unconditional click.
        if ((await bannerToggle.getAttribute('aria-expanded')) !== 'true') await bannerToggle.click();
        await expect(bannerToggle).toHaveAttribute('aria-expanded', 'true');
        // The issue the risk payload carried, not merely "a banner exists".
        await expect(banner.getByTestId('data-quality-issue-STALE_PRICE')).toBeVisible();
        await expect(banner.getByTestId('data-quality-issue-STALE_PRICE')).toHaveAttribute('data-severity', 'warning');

        // --- The capability gate ----------------------------------------------
        // The old hidden `risk-frontier-capability` probe is gone with the legacy
        // panel. What it stood for is not: the catalogue decides what may be
        // asked, and the wire is where that decision is now observable.
        await expect.poll(() => portfolioAnalytics(requests, 'historical').map((analytic) => analytic.analytic_code), {timeout: 15_000}).toEqual(expect.arrayContaining(['historical_kpi', 'historical_var', 'drawdown_summary']));
        await expect.poll(() => portfolioAnalytics(requests, 'current_composition').length, {timeout: 15_000}).toBeGreaterThan(0);

        // Nothing the catalogue does not advertise for this scope *and* this
        // mode. Derived from CATALOG rather than restated, so the gate cannot go
        // vacuous when the fixture changes.
        const outsideCatalog = (mode: RiskRequest['mode']) => [...new Set(portfolioAnalytics(requests, mode).map((analytic) => analytic.analytic_code))].filter((code) => !advertisedForPortfolio(mode).has(code));
        expect(outsideCatalog('historical')).toEqual([]);
        expect(outsideCatalog('current_composition')).toEqual([]);

        // The two VaRs are one analytic asked twice, told apart by horizon. One
        // instance would collapse L1's day and month into the same rung.
        const varHorizons = portfolioAnalytics(requests, 'historical')
            .filter((analytic) => analytic.analytic_code === 'historical_var')
            .map((analytic) => Number(analytic.parameters?.horizon_days));
        expect([...new Set(varHorizons)].sort((left, right) => left - right)).toEqual([1, MONTHLY_VAR_HORIZON_DAYS]);

        // L4 is closed, and a closed level costs nothing: neither its analytics
        // (both advertised for this scope, so only the drawer can be keeping them
        // off the wire) nor its scenario catalogue.
        const onDemandCodes = ['stress', 'simulation'];
        expect(portfolioAnalytics(requests, 'current_composition').filter((analytic) => onDemandCodes.includes(analytic.analytic_code))).toEqual([]);
        expect(scenarioCatalogCalls).toEqual([]);
        await expect(panel.getByTestId('risk-level-4')).toHaveAttribute('data-open', 'false');

        await panel.getByTestId('risk-level-4-toggle').click();
        await expect(panel.getByTestId('risk-level-4')).toHaveAttribute('data-open', 'true');
        // …and opening it is what pays for the catalogue, once.
        await expect.poll(() => scenarioCatalogCalls.length, {timeout: 10_000}).toBe(1);

        // --- Sync -------------------------------------------------------------
        // Enabled only once the Dashboard knows what it syncs — its holdings and their FX pairs, from
        // its own report, which nothing above waits for. `data-busy="false"` is that report landed, the
        // barrier `openDashboardRiskWithHoldings` uses; without it the 3 s default was a bet on its speed.
        await expect(page.getByTestId('dashboard-page')).toHaveAttribute('data-busy', 'false', {timeout: 20_000});
        const syncButton = panel.getByTestId('risk-sync-button');
        await expect(syncButton).toBeEnabled();
        await syncButton.click();
        await expect(page.getByTestId('page-sync-modal')).toBeVisible({timeout: 5_000});
    });

    /**
     * RN-18 (Q21 c, Q22 a): «How does it move?», the positive twin of L1, sits right after it and reads L1's own
     * answers — the historical KPI, the 30-day VaR's best window, the drawdown summary — so each card's figure is the
     * stub's RN-14 field and nothing else. L1's histogram paints the gains' tail from `gain_bin_edge`: whole bars at or
     * past the edge, and the legend from `gain_threshold`. Every figure below is one the stub sends; nothing is read
     * off a label.
     */
    test('«How does it move?» follows L1 with its four figures, and the histogram paints the gains’ tail', async ({page}) => {
        await installRiskMocks(page);
        const panel = await openDashboardRisk(page);

        // Right after L1. `data-level` is published by other nodes too (the partial notice's groups, eligibility
        // options), so only the level sections are read, in document order.
        await expect
            .poll(() => panel.locator('section[data-testid^="risk-level-"][data-level]').evaluateAll((nodes) => nodes.slice(0, 2).map((node) => node.getAttribute('data-level'))), {
                timeout: 10_000,
                message: 'the first two levels are not L1 and «How does it move?»',
            })
            .toEqual(['1', 'move']);

        const move = panel.getByTestId('risk-level-move');
        const cards = move.getByTestId('risk-move-cards');
        await expect(cards).toBeVisible({timeout: 10_000});
        // Four cards, and only these four: volatility, Sharpe and Sortino live in L3's table (Q22).
        await expect(cards.locator('> div > [data-testid^="risk-move-card-"]')).toHaveCount(4);
        // Behind the cards, so the absences are about a drawn block.
        await expect(move.getByTestId('risk-move-empty')).toHaveCount(0);
        await expect(move.getByTestId('risk-move-loading')).toHaveCount(0);

        // The best day: the KPI's `best_realization` (0.034) on its date.
        await expect(move.getByTestId('risk-move-card-bestDay-value')).toHaveText('+3.4%');
        await expect(move.getByTestId('risk-move-card-bestDay')).toHaveAttribute('data-sentiment', 'positive');
        await expect(move.getByTestId('risk-move-best-day-date-value')).toContainText('2024');
        await expect(move.getByTestId('risk-move-mean-up-down')).toBeVisible();
        // The best 30 days: the month VaR's `best_horizon`, with its own window.
        await expect(move.getByTestId('risk-move-card-bestMonth-value')).toHaveText('+8.7%');
        await expect(move.getByTestId('risk-move-card-bestMonth')).toHaveAttribute('data-sentiment', 'positive');
        await expect(move.getByTestId('risk-move-best-month-period')).toHaveAttribute('data-from', '2024-01-05');
        await expect(move.getByTestId('risk-move-best-month-period')).toHaveAttribute('data-to', '2024-02-04');
        // The largest rally: the drawdown summary's, from the trough back to the peak, and how long it took.
        await expect(move.getByTestId('risk-move-card-rally-value')).toHaveText('+11.2%');
        await expect(move.getByTestId('risk-move-card-rally')).toHaveAttribute('data-sentiment', 'positive');
        await expect(move.getByTestId('risk-move-rally-period')).toHaveAttribute('data-from', '2023-12-03');
        await expect(move.getByTestId('risk-move-rally-period')).toHaveAttribute('data-to', '2024-02-05');
        await expect(move.getByTestId('risk-move-rally-duration-value')).toContainText('64');
        await expect(move.getByTestId('risk-move-streak')).toHaveAttribute('data-from', '2024-01-08');
        await expect(move.getByTestId('risk-move-streak')).toHaveAttribute('data-to', '2024-01-15');
        // What the days were like: Omega 1.34, then the KPI's rows and the drawdown's average.
        await expect(move.getByTestId('risk-move-card-days-value')).toContainText('1.34');
        for (const row of ['risk-move-positive-share', 'risk-move-semi-deviation', 'risk-move-average-drawdown', 'risk-move-extreme-days']) {
            await expect(move.getByTestId(`${row}-value`), `${row} carries no figure`).toHaveText(/\d/);
        }
        await expect(move.getByTestId('risk-move-positive-share-value')).toContainText('55');
        await expect(move.getByTestId('risk-move-average-drawdown-value')).toContainText('3.4');
        // Omega is defined, so the block has its headline.
        await expect(panel.getByTestId('risk-level-move-lead')).toBeVisible();

        // --- L1's histogram: the green tail ---------------------------------
        // `gain_bin_edge` is 0.02, the lower edge of bin 6: that bar alone is green, its neighbour is not, and no
        // bar that holds or lies beyond the VaR's cut is.
        const histogram = panel.getByTestId('risk-l1-histogram');
        await expect(histogram.getByTestId('risk-l1-histogram-bin-6')).toHaveAttribute('data-above-gain', 'true');
        await expect(histogram.getByTestId('risk-l1-histogram-bin-5')).toHaveAttribute('data-above-gain', 'false');
        await expect(histogram.getByTestId('risk-l1-histogram-bin-2')).toHaveAttribute('data-above-gain', 'false');
        await expect(histogram.locator('[data-above-gain="true"]')).toHaveCount(1);
        // The legend, from `gain_threshold` > 0: the share is the answer's `1 − confidence_level`, the edge its threshold.
        const gainLegend = histogram.getByTestId('risk-l1-histogram-gain');
        await expect(gainLegend).toBeVisible();
        await expect(gainLegend).toContainText('5%');
        await expect(gainLegend).toContainText('+1.7%');
    });

    test('per-analytic unavailable state remains isolated', async ({page}) => {
        await installRiskMocks(page, {unavailableVar: true});
        const panel = await openDashboardRisk(page);

        // The barrier first. "No VaR row" is also true of a panel that never
        // rendered, so L1 has to be demonstrably present and fed by the same wave
        // that carried the unavailable result before its absence means anything.
        await expect(panel.getByTestId('risk-l1-cards')).toBeVisible({timeout: 8_000});
        await expect(panel.getByTestId('risk-l1-card-worst-value')).toHaveText(loss('8.7%'));

        // Both VaR instances came back `unavailable`. Their cards are omitted,
        // never zero-filled: an absent measurement and a measurement of zero are
        // different claims, and a 0,0% card would read as "it cannot hurt you".
        //
        // ⚠️ The count of 1 on the worst card is not decoration. Two absences
        // prove nothing on their own: a typo in the selector family would also
        // return zero, and would do it for every scenario, silently. Proving that
        // *this exact shape* resolves to 1 where the measurement exists is what
        // makes the two zeros beside it a measurement rather than a spelling.
        await expect(panel.getByTestId('risk-l1-card-worst')).toHaveCount(1);
        await expect(panel.getByTestId('risk-l1-card-day')).toHaveCount(0);
        await expect(panel.getByTestId('risk-l1-card-month')).toHaveCount(0);
        await expect(panel.getByTestId('risk-l1-empty')).toHaveCount(0);

        // …and the omission is *disclosed*, which is the other half of the same
        // claim: a level that quietly drops the rungs it could not compute shows
        // a shorter list, and a shorter list is indistinguishable from a
        // portfolio with less to say. Only one of the two is worth retrying.
        //
        // Two entries, not one, and the count is the whole assertion. L1 asks
        // `historical_var` **twice** — a day and a month — told apart solely by
        // `instance_id`, so a disclosure keyed or deduped by `analytic_code`
        // collapses to a single "Historical VaR: Unavailable". That reads as
        // perfectly plausible prose while hiding one of the two horizons, and it
        // is a bug this subsystem has already had once. Presence alone would
        // have passed straight through it.
        const health = panel.getByTestId('risk-level-1-health');
        await expect(health).toBeVisible();
        await expect(health).toHaveAttribute('data-count', '2');

        // …and its cause stays with it. Developer's decision of 24/09/2026: under
        // L1–L3 only what did not come back at all remains, with its error. Both
        // horizons failed for the same reason, so the level words one code, not two.
        await expect(panel.locator('[data-testid="risk-level-1-error"][data-code="insufficient_history"]')).toHaveCount(1);

        // The isolation itself: every level fed by a different analytic is intact,
        // and the failure did not escalate into a whole-panel error.
        await expect(panel.getByTestId('risk-l2-weight-1')).toHaveText('60.0%');
        await expect(panel.getByTestId('risk-l2-divergence-1')).toHaveText('+5.0pp');
        await expect(l3PortfolioCell(panel, 'sortino')).toHaveText('1.68');
        await expect(panel.getByTestId('risk-l1-card-current-value')).toHaveText(loss('3.2%'));
        await expect(panel.getByTestId('risk-load-error')).toHaveCount(0);
        await expect(panel).toHaveAttribute('data-catalog', 'ready');

        // The same wave, seen from above. `correlation` travels in this very
        // historical answer and comes back `partial` from the stub: it is disclosed
        // by the one notice above the levels — named once, its warning once — and
        // not as a level's status line. The two unavailable horizons are *not* in
        // that notice: they did not come back partial, they did not come back, and
        // their disclosure is L1's own, asserted above.
        const notice = panel.getByTestId('risk-partial-notice');
        await expect(notice).toBeVisible();
        await expect(notice).toHaveAttribute('data-partial-count', '1');
        await expect(notice.getByTestId('risk-partial-measurements')).toHaveAttribute('data-count', '1');
        const correlationEntry = notice.getByTestId('risk-partial-reason').filter({hasText: 'E2E partial fixture'});
        await expect(correlationEntry).toHaveCount(1);
        await expect(correlationEntry).toHaveAttribute('data-occurrences', '1');
        // An error is not a warning: the unavailable VaR's own message stays out of it.
        await expect(notice.getByTestId('risk-partial-reason').filter({hasText: 'E2E unavailable fixture'})).toHaveCount(0);

        // Barriers above — the notice and every level on screen — so these absences
        // are about routing, not rendering. L2 renders the heatmap and L3 never
        // consulted it; neither carries it as a status line any more.
        await expect(panel.getByTestId('risk-level-2-health')).toHaveCount(0);
        await expect(panel.getByTestId('risk-level-3-health')).toHaveCount(0);
    });

    test('broker tab sends a single-broker portfolio subset and labels it', async ({page}) => {
        const requests = await installRiskMocks(page);
        const {brokerId, panel} = await openFirstBrokerRisk(page);

        // The Dashboard's claim, on the page that mounts the same
        // `RiskLevelsPanel` through a narrower scope. Asserted here too rather
        // than inferred from that shared mount: these are the two pages the whole
        // redesign exists to keep comparable, and a maturity notice on one and not
        // the other is exactly the kind of drift that would break the comparison.
        await expect(page.getByTestId('risk-beta-banner')).toHaveCount(0);

        // The label is the user-visible half of the subset: this page runs the
        // whole portfolio's machinery over one broker's holdings, and a reader
        // who misses that reads these numbers as their portfolio's. Its text is
        // translated and therefore unassertable — what is assertable is that the
        // label is here and absent on the unfiltered dashboard, which the
        // dashboard test pins as the other half of the pair.
        await expect(panel.getByTestId('risk-scope-label')).toBeVisible();

        // One component, two scopes: Broker Detail is asserted with the very
        // testids the dashboard uses, because "the two pages cannot drift" is the
        // property the redesign exists to build. Two vocabularies here would let
        // them drift while both suites stayed green.
        await expect(panel.getByTestId('risk-level-1')).toBeVisible();
        await expect(panel.getByTestId('risk-l1-card-day-value')).toHaveText(loss('3.1%'));
        await expect(panel.getByTestId('risk-l1-card-month-value')).toHaveText(loss('9.4%'));
        await expect(panel.getByTestId('risk-l1-card-worst-value')).toHaveText(loss('8.7%'));
        await expect(panel.getByTestId('risk-l2-weight-1')).toHaveText('60.0%');
        await expect(l3PortfolioCell(panel, 'sortino')).toHaveText('1.68');

        await expect.poll(() => requests.some((request) => request.scope.kind === 'portfolio' && request.scope.broker_ids?.length === 1 && request.scope.broker_ids[0] === brokerId), {timeout: 15_000}).toBe(true);

        // And *only* that broker. A subset page that also asked the unfiltered
        // question would compute one portfolio and label another — which is
        // exactly the confusion the label above exists to prevent.
        const askedScopes = requests.filter((request) => request.scope.kind === 'portfolio').map((request) => (request.scope.kind === 'portfolio' ? (request.scope.broker_ids ?? []).join(',') : ''));
        expect([...new Set(askedScopes)]).toEqual([String(brokerId)]);
    });

    test('level 4 pays for its catalogue once, orders its three rungs and answers both scenarios', async ({page}) => {
        const requests = await installRiskMocks(page);

        // Armed before the first navigation, for the same reason test 1 arms it
        // there: a request is an *edge*, and a listener attached after the click
        // cannot say whether the closed drawer had already paid for its fetch.
        const scenarioCatalogCalls: string[] = [];
        page.on('request', (request) => {
            if (request.url().includes('/api/v1/risk/scenario-catalog')) scenarioCatalogCalls.push(request.url());
        });

        const panel = await openDashboardRisk(page);
        const level4 = await openLevel4(panel);
        await expect.poll(() => scenarioCatalogCalls.length, {timeout: 10_000}).toBe(1);

        // Closing and reopening is not a change of question, so it must not start
        // the work over. The barrier is the preset pill: it can only render from
        // a catalogue the controller still holds, so "the pill is back" and "the
        // counter is still one" together say the drawer *remembered* rather than
        // that the second fetch merely had not landed yet.
        await panel.getByTestId('risk-level-4-toggle').click();
        await expect(level4).toHaveAttribute('data-open', 'false');
        await expect(panel.getByTestId('risk-l4')).toHaveCount(0);
        await panel.getByTestId('risk-level-4-toggle').click();
        await expect(level4).toHaveAttribute('data-open', 'true');
        const shockPreset = panel.locator('[data-testid="risk-shock-preset"][data-preset-id="global_risk_off"]');
        await expect(shockPreset).toBeVisible({timeout: 8_000});
        expect(scenarioCatalogCalls).toHaveLength(1);

        // --- The three rungs, in order ----------------------------------------
        // L4 is the only level that is not homogeneous: it holds three answers at
        // increasing distance from observed data, and the order is the argument.
        // A replay is what happened; a shock is an assumption; a simulation is a
        // model. Shuffled, the reader has no way to tell which is which — so the
        // sequence is asserted, not merely the membership.
        const rungs = panel.getByTestId('risk-l4').locator('[data-distance]');
        await expect(rungs).toHaveCount(3);
        await expect.poll(() => rungs.evaluateAll((nodes) => nodes.map((node) => `${node.getAttribute('data-testid')}:${node.getAttribute('data-distance')}`)), {timeout: 5_000}).toEqual(['risk-l4-replay:observed', 'risk-l4-shock:assumed', 'risk-l4-simulation:modelled']);

        // Only the modelled rung carries the beta warning. On the section it
        // would tar the replay, which is simply what happened, and a warning that
        // is everywhere is read nowhere.
        await expect(panel.getByTestId('risk-l4-simulation').getByTestId('risk-l4-model-warning')).toBeVisible();
        await expect(panel.getByTestId('risk-l4-replay').getByTestId('risk-l4-model-warning')).toHaveCount(0);

        // And no beta banner, on this rung or anywhere on the page (RN-06, Q6: the
        // simulation left beta on 16/11/2026). The model warning above stays: it is
        // about epistemics, not maturity, and a model stays a model. Read once the
        // simulation rung is on screen, so the zero is an absence and not a page
        // still loading.
        await expect(panel.getByTestId('risk-l4-simulation')).toBeVisible();
        await expect(page.getByTestId('risk-beta-banner'), 'a beta banner on the Dashboard: no part of the four levels is in beta any more').toHaveCount(0);

        // Every editor really mounted, with the defaults the request will carry.
        await expect(panel.getByTestId('risk-replay')).toBeVisible();
        await expect(panel.getByTestId('risk-replay-preset')).toBeVisible();
        // One range picker for the replay's period, read inside L4's own replay block —
        // the block, not the page, owns these testids. Bound
        // to the panel's own window rather than frozen at mount: which window it holds
        // is read after the run below, against the question the replay puts on the wire.
        // Its quick ranges sit beside the dates, all but MAX: D376 (05/10/2026) brings them
        // back at the developer's request, reversing F3's "no quick presets", and a replay
        // cannot ask about all of history — MAX's min/max sentinels resolve to no period.
        // YTD, drawn beside where MAX was, is the barrier that makes its absence a
        // statement. The two single-date pickers the range picker replaces are gone.
        const l4Replay = level4.getByTestId('risk-replay');
        const replayPeriod = l4Replay.getByTestId('risk-replay-period');
        await expect(replayPeriod.getByTestId('date-range-input-start')).toBeVisible();
        await expect(replayPeriod.getByTestId('date-range-input-end')).toBeVisible();
        for (const key of ['1w', '1m', '3m', '6m', '1y', '2y', 'ytd']) await expect(replayPeriod.getByTestId(`date-preset-${key}`), `the replay's period does not offer its ${key} quick range (D376)`).toBeVisible();
        await expect(replayPeriod.getByTestId('date-preset-max'), 'the replay offers MAX, a period it cannot ask about (D376)').toHaveCount(0);
        await expect(l4Replay.getByTestId('risk-replay-start')).toHaveCount(0);
        await expect(l4Replay.getByTestId('risk-replay-end')).toHaveCount(0);
        await expect(panel.getByTestId('risk-simulation-horizon')).toHaveValue('365');
        await expect(panel.getByTestId('risk-simulation-paths')).toHaveValue('8192');

        // Sampling is deliberately *not* asserted here, and its absence is the
        // assertion. The control belongs to the geometric process alone, so in
        // the default block-bootstrap mode it is not rendered at all — a reader
        // is never offered a knob that the regime they chose does not turn.
        // Asserting `toHaveValue('mc')` on it would fail twice over: the node is
        // absent, and `SimpleSelect` publishes its testId on a `<div>`, which has
        // no value to have. Which mode reveals it is S4's own subject; what this
        // test owns is that the defaults on screen are the defaults the request
        // will carry.
        await expect(panel.getByTestId('risk-simulation-sampling')).toHaveCount(0);
        const defaultMode = panel.locator('[data-testid="risk-simulation-mode"][data-mode-id="block_bootstrap"]');
        await expect(defaultMode).toHaveAttribute('data-selected', 'true');
        await expect(panel.getByTestId('risk-simulation-modes')).toBeVisible();

        // --- Rung 2: one click adopts the assumption *and* asks the question ---
        // The old panel made the reader fill in a shock per bucket before
        // anything would run, and a form nobody fills in produces no answers —
        // which reads exactly like a portfolio with nothing to worry about.
        await expect(panel.getByTestId('risk-shock-total')).toHaveCount(0);
        await shockPreset.click();
        await expect(shockPreset).toHaveAttribute('data-selected', 'true');
        const shockTotal = panel.getByTestId('risk-shock-total');
        await expect(shockTotal).toBeVisible({timeout: 10_000});
        // −5,00% is the stub's answer to *this* preset: BOND is the alphabetically
        // first non-zero bucket of `global_risk_off`, so the figure can only
        // appear if the scenario's own defaults reached the server. A pill that
        // ran an empty shock would render +0,00% and still look like a result.
        await expect(shockTotal).toContainText(loss('5.00%'));
        await expect(panel.getByTestId('risk-shock-tornado')).toBeVisible();

        // The detail is disclosure, not the price of admission: the buckets the
        // preset implied become visible only when someone asks to see them.
        await expect(panel.getByTestId('risk-shock-buckets')).toHaveCount(0);
        await panel.getByTestId('risk-shock-detail-toggle').click();
        await expect(panel.getByTestId('risk-shock-detail-toggle')).toHaveAttribute('aria-expanded', 'true');
        await expect(panel.locator('[data-testid="risk-shock-bucket"][data-bucket-id="STOCK"]')).toHaveValue('-20');

        // The barrier above (a rendered total) means the answer arrived, so the
        // request it answered is already in the array: a one-shot read, not a bet.
        const shockParameters = requests.flatMap((request) => request.analytics).find((analytic) => analytic.analytic_code === 'stress' && analytic.parameters?.method === 'hypothetical')?.parameters;
        expect(shockParameters).toMatchObject({
            method: 'hypothetical',
            dimension: 'asset_class',
            bucket_shocks: {STOCK: -0.2, CRYPTO: -0.3, BOND: -0.05, OTHER: 0},
        });

        // --- Rung 1: the replay, its total, and what it left out ---------------
        await expect(panel.getByTestId('risk-replay-total')).toHaveCount(0);
        await panel.getByTestId('risk-replay-run').click();
        const replayTotal = panel.getByTestId('risk-replay-total');
        await expect(replayTotal).toBeVisible({timeout: 10_000});
        await expect(replayTotal).toContainText(loss('12.00%'));
        await expect(panel.getByTestId('risk-replay-tornado')).toBeVisible();

        // Nothing was left out of this replay, so there is no block to read and no
        // warning above the figure: the answer speaks for the whole portfolio. The total
        // above is the barrier that makes these absences statements, and the one-line
        // audit and the exclude-and-retry flow are gone from the block for good (D372).
        await expect(l4Replay.getByTestId('risk-replay-excluded')).toHaveCount(0);
        await expect(l4Replay.getByTestId('risk-replay-coverage')).toHaveCount(0);
        for (const testId of RETIRED_REPLAY_TEST_IDS) await expect(l4Replay.getByTestId(testId), `${testId} belongs to the retired flow`).toHaveCount(0);

        // The question went out over the window the picker holds — the panel's own,
        // since nobody moved it — with nothing excluded by hand and no stand-in. The
        // rendered total means the answer arrived, so its request is already in the
        // array: a one-shot read, not a bet.
        const replayRequest = requests.find((request) => request.analytics.some((analytic) => analytic.analytic_code === 'stress' && analytic.parameters?.method === 'historical_replay'));
        if (!replayRequest) throw new Error('the replay answered on screen and no replay request was recorded');
        const panelWindow = {start: replayRequest.date_range.start, end: replayRequest.date_range.end ?? replayRequest.date_range.start};
        expect(replayRequest.analytics.find((analytic) => analytic.parameters?.method === 'historical_replay')?.parameters).toEqual({
            method: 'historical_replay',
            replay_range: panelWindow,
            missing_history_policy: 'manual_proxy_or_exclude',
            proxy_assets: [],
            excluded_assets: [],
        });
        // Read last, because a focused field opens the calendar over the rungs: a field
        // shows its ISO date while it is being edited, compact or not.
        const replayStart = replayPeriod.getByTestId('date-range-input-start');
        await replayStart.focus();
        await expect(replayStart).toHaveValue(panelWindow.start);
        const replayEnd = replayPeriod.getByTestId('date-range-input-end');
        await replayEnd.focus();
        await expect(replayEnd).toHaveValue(panelWindow.end);
    });

    /**
     * Every handle of the retired exclude-and-retry flow and of the one-line audit (D372):
     * none may come back, in any state of L4's replay. Asserted inside L4's own replay block,
     * never on the page.
     */
    const RETIRED_REPLAY_TEST_IDS = ['risk-replay-blocker', 'risk-replay-exclude', 'risk-replay-exclusions', 'risk-replay-exclusion', 'risk-replay-audit'];

    test('a replay that leaves most of the portfolio out says so beside its figure, and its common period is one click away', async ({page}) => {
        const requests = await installRiskMocks(page, {replayExclusions: 'partial'});
        const panel = await openDashboardRisk(page);
        const level4 = await openLevel4(panel);
        // Every replay handle below is read inside L4's own replay block.
        const replay = level4.getByTestId('risk-replay');
        await expect(replay).toBeVisible();

        /** Every replay the panel has put on the wire, in order: the panel's window, and the parameters it asked with. */
        const replayQuestions = () => requests.flatMap((request) => request.analytics.filter((analytic) => analytic.analytic_code === 'stress' && analytic.parameters?.method === 'historical_replay').map((analytic) => ({panelWindow: request.date_range, parameters: analytic.parameters ?? {}})));

        await expect(replay.getByTestId('risk-replay-run')).toBeEnabled();
        await replay.getByTestId('risk-replay-run').click();

        // Barrier: the answer reached the renderer — the figure everything below qualifies.
        const total = replay.getByTestId('risk-replay-total');
        await expect(total).toBeVisible({timeout: 10_000});

        // --- Who was left out, why, and the share each held -------------------
        // Read off attributes, never off the translated sentences: the reason and
        // the raw weight are the claims, the words are the catalogue's. The numbers
        // are the stub's (`replayExclusions: 'partial'`): holding 1 starts late with
        // 0.6 of the value, holding 3 has no price with 0.05, 0.65 together.
        const block = replay.getByTestId('risk-replay-excluded');
        await expect(block).toBeVisible();
        await expect(block).toHaveAttribute('data-count', '2');
        await expect(block).toHaveAttribute('data-treatment', 'zero_return_residual');
        await expect(block).toHaveAttribute('data-weight-total', '0.65');
        // In the block's order of reasons, which is not the order the engine lists them in.
        await expect.poll(() => block.getByTestId('risk-replay-excluded-group').evaluateAll((groups) => groups.map((group) => group.getAttribute('data-reason')))).toEqual(['no_prices_in_window', 'starts_after_window_start']);
        for (const {reason, assetId, weight} of [
            {reason: 'no_prices_in_window', assetId: 3, weight: '0.05'},
            {reason: 'starts_after_window_start', assetId: 1, weight: '0.6'},
        ]) {
            const item = block.locator(`[data-testid="risk-replay-excluded-group"][data-reason="${reason}"] [data-testid="risk-replay-excluded-asset"][data-asset-id="${assetId}"]`);
            await expect(item, `holding ${assetId} is not listed under ${reason}`).toHaveCount(1);
            await expect(item).toHaveAttribute('data-weight', weight);
        }

        // --- The strong warning, above the figure it qualifies ----------------
        const coverage = replay.getByTestId('risk-replay-coverage');
        await expect(coverage).toBeVisible();
        // Both are on screen (the barriers above), so their order is read once.
        const coverageFirst = await replay.evaluate((root) => {
            const warning = root.querySelector('[data-testid="risk-replay-coverage"]');
            const figure = root.querySelector('[data-testid="risk-replay-total"]');
            return Boolean(warning && figure && warning.compareDocumentPosition(figure) & Node.DOCUMENT_POSITION_FOLLOWING);
        });
        expect(coverageFirst, 'the strong warning is read after the figure it qualifies').toBe(true);

        // --- …and not a second time, far from it, in the level's list ---------
        // The answer carries four warnings: the strong one, two exclusions and the
        // stale prices. Only the last is not the block's, so it is the one left in
        // the level's reasons — the positive control that makes the rest an absence.
        // Told apart by the stub's own synthetic names, never by translated words.
        const reasons = level4.getByTestId('risk-level-4-reasons');
        await expect(reasons).toHaveAttribute('data-count', '1');
        await expect(reasons).toContainText('E2E replay stale prices');
        await expect(reasons).not.toContainText('E2E replay left out');
        // The level's own status line still says the replay is partial.
        await expect(level4.getByTestId('risk-level-4-health')).toHaveAttribute('data-count', '1');

        // The retired flow is nowhere in the block — behind the total and the list above.
        for (const testId of RETIRED_REPLAY_TEST_IDS) await expect(replay.getByTestId(testId), `${testId} belongs to the retired flow`).toHaveCount(0);

        // --- The common period: one click sets the dates and asks, once -------
        const [firstQuestion] = replayQuestions();
        const firstWindow = firstQuestion?.parameters.replay_range as {start: string; end: string} | undefined;
        if (!firstQuestion || !firstWindow) throw new Error('the replay answered on screen and no replay request was recorded');
        // The stub's own proposal: from the late listing's first quote — 10 days after
        // the panel's window starts, by the stub's rule — to the end of the window.
        const proposal = {start: new Date(Date.parse(`${firstQuestion.panelWindow.start}T00:00:00Z`) + 10 * 86_400_000).toISOString().slice(0, 10), end: firstWindow.end};
        const suggested = replay.getByTestId('risk-replay-suggested');
        await expect(suggested).toHaveAttribute('data-start', proposal.start);
        await expect(suggested).toHaveAttribute('data-end', proposal.end);
        await expect(suggested).toHaveAttribute('data-recovers', '1');

        const askedBefore = replayQuestions().length;
        await suggested.click();

        // Barrier: the answer over the common period. The late listing is back, so
        // one holding is left out, and the share it held no longer trips the warning.
        await expect(block).toHaveAttribute('data-count', '1', {timeout: 10_000});
        await expect(block.locator('[data-testid="risk-replay-excluded-asset"]')).toHaveAttribute('data-asset-id', '3');
        await expect(replay.getByTestId('risk-replay-coverage')).toHaveCount(0);

        // One click, one question — over the proposal, with nothing excluded by hand and no stand-in.
        const asked = replayQuestions().slice(askedBefore);
        expect(
            asked.map((question) => question.parameters.replay_range),
            'one click on the common period must put exactly one replay on the wire, over that period',
        ).toEqual([proposal]);
        expect(asked[0]?.parameters).toMatchObject({excluded_assets: [], proxy_assets: []});

        // …and the picker shows the period it asked over. Read last: a focused field
        // shows its ISO date, compact or not, and opens the calendar over the rungs.
        const period = replay.getByTestId('risk-replay-period');
        const startInput = period.getByTestId('date-range-input-start');
        await startInput.focus();
        await expect(startInput).toHaveValue(proposal.start);
        const endInput = period.getByTestId('date-range-input-end');
        await endInput.focus();
        await expect(endInput).toHaveValue(proposal.end);
    });

    test('a replay with nothing left to run says so in its block, not as an error of the level', async ({page}) => {
        await installRiskMocks(page, {replayExclusions: 'nothingLeft'});
        const panel = await openDashboardRisk(page);
        const level4 = await openLevel4(panel);
        // Every replay handle below is read inside L4's own replay block.
        const replay = level4.getByTestId('risk-replay');
        await expect(replay).toBeVisible();

        await expect(replay.getByTestId('risk-replay-run')).toBeEnabled();
        await replay.getByTestId('risk-replay-run').click();

        // Barrier, and the block's half of the claim: the refusal is read as
        // "nothing left to replay", not as a failure to explain.
        await expect(replay.getByTestId('risk-replay-nothing')).toBeVisible({timeout: 10_000});

        // Who and why, with the share each held — read off the refusal's details, whose
        // numbers are the stub's (`replayExclusions: 'nothingLeft'`): holding 2 has no
        // price with 0.35 of the value, holding 1 starts late with 0.6.
        await expect.poll(() => replay.getByTestId('risk-replay-excluded-group').evaluateAll((groups) => groups.map((group) => group.getAttribute('data-reason')))).toEqual(['no_prices_in_window', 'starts_after_window_start']);
        await expect(replay.locator('[data-testid="risk-replay-excluded-asset"][data-asset-id="2"]')).toHaveAttribute('data-weight', '0.35');
        await expect(replay.locator('[data-testid="risk-replay-excluded-asset"][data-asset-id="1"]')).toHaveAttribute('data-weight', '0.6');
        // The period that would bring the late listing back is still offered.
        await expect(replay.getByTestId('risk-replay-suggested')).toHaveAttribute('data-recovers', '1');

        // Nothing was replayed: no header naming a treatment, and no figure.
        await expect(replay.getByTestId('risk-replay-excluded-header')).toHaveCount(0);
        await expect(replay.getByTestId('risk-replay-total')).toHaveCount(0);
        await expect(replay.getByTestId('risk-replay-tornado')).toHaveCount(0);

        // The level keeps its status line — the replay is still unavailable — and
        // does not call it an insufficient history beside the block that already
        // said what happened.
        await expect(level4.getByTestId('risk-level-4-health')).toHaveAttribute('data-count', '1');
        await expect(level4.locator('[data-testid="risk-level-4-error"][data-code="insufficient_history"]')).toHaveCount(0);

        // The retired flow is nowhere in the block — behind the nothing-left line above.
        for (const testId of RETIRED_REPLAY_TEST_IDS) await expect(replay.getByTestId(testId), `${testId} belongs to the retired flow`).toHaveCount(0);
    });

    // RN-16 (developer's Q4 c; consultant, 17/11/2026): the simulation is estimated on its own history, never the page's
    // period, so a new period leaves its cone on screen; a new currency changes what it projects, so it drops it.
    test('a new period keeps the simulation on screen, a new currency drops it', async ({page}) => {
        const requests = await installRiskMocks(page);

        const panel = await openDashboardRisk(page);
        await openLevel4(panel);
        await expect(panel.getByTestId('risk-simulation-run')).toBeEnabled({timeout: 8_000});
        await panel.getByTestId('risk-simulation-run').click();
        await expect(panel.getByTestId('risk-simulation-terminal')).toBeVisible({timeout: 8_000});
        await expect(panel.getByTestId('risk-simulation-estimation')).toBeVisible();

        // A period the page demonstrably moves to, and the base wave demonstrably asked again for it: the barrier that
        // makes the presence below a fact about the new period, not about a change not yet applied.
        const asked = requests.length;
        // The page's period, in the Dashboard's controls: L4 open, the replay's own picker offers the same presets.
        const oneYear = page.getByTestId('dashboard-controls').getByTestId('date-preset-1y');
        await expect(oneYear).toHaveAttribute('data-active', 'false');
        await oneYear.click();
        await expect(oneYear).toHaveAttribute('data-active', 'true');
        await expect.poll(() => requests.length, {timeout: 15_000}).toBeGreaterThan(asked);
        await expect(panel.getByTestId('risk-simulation-terminal')).toBeVisible();
        await expect(panel.getByTestId('risk-simulation-estimation')).toBeVisible();

        await page.getByTestId('dashboard-target-currency-trigger').click();
        await page.getByTestId('dashboard-target-currency').getByTestId('search-select-option-USD').click();
        await expect(panel.getByTestId('risk-simulation-terminal')).toHaveCount(0, {timeout: 15_000});
        await expect(panel.getByTestId('risk-simulation-estimation')).toHaveCount(0);
    });

    test('an unavailable simulation names the step and its state instead of rendering nothing', async ({page}) => {
        await installRiskMocks(page, {unavailableSimulation: true});

        const panel = await openDashboardRisk(page);
        await openLevel4(panel);

        await expect(panel.getByTestId('risk-simulation-run')).toBeEnabled({timeout: 8_000});
        await panel.getByTestId('risk-simulation-run').click();

        // `RiskAnalyticResult.validate_status_payload` (`schemas/risk/results.py`)
        // forbids an `unavailable` result from carrying an output, and every
        // rung renders on `{#if output}`. So the absence below is guaranteed by
        // the contract, not by this fixture's choices — which is exactly why the
        // *presence* of the disclosure is the whole assertion.
        const health = panel.getByTestId('risk-level-4-health');
        await expect(health).toBeVisible({timeout: 8_000});
        await expect(health).toHaveAttribute('data-count', '1');

        // The state is read as text because that is what the reader is given, but
        // the step is identified by the rendered analytic name rather than by
        // position: L4 holds three rungs and any of them can degrade.
        await expect(health).toContainText('Simulation');
        await expect(health).toContainText('Unavailable for the selected data');

        // And the blank the disclosure replaces is still blank: naming the fault
        // must not conjure a figure. A rung that printed a number here would be
        // worse than the silence it fixed.
        await expect(panel.getByTestId('risk-simulation-terminal')).toHaveCount(0);

        // The other two rungs are untouched: an isolated failure, not a dead level.
        await expect(panel.getByTestId('risk-l4-replay')).toBeVisible();
        await expect(panel.getByTestId('risk-l4-shock')).toBeVisible();
    });

    /**
     * L4's status line names each step by the title its block wears, in the blocks' order (T16–T17,
     * developer's decision of 05/10/2026: «Replay storico: Parziale», not «Stress test: Parziale»).
     *
     * The shock and the replay are both the `stress` analytic, asked one at a time, so both answer as
     * `single-stress`: a line that named a step by its analytic called the replay a stress test nobody
     * ran, and listed the steps in the order the controller holds them. Degraded here by instance
     * (`instanceStatus`), each of the two comes back partial when it is run, and the simulation does not
     * come back at all — three entries, one per block.
     *
     * The expected line is built from the page, not written down: the blocks' order as L4 draws them
     * (`data-distance`, whose own order the level-4 test pins), each block's title and each state as the
     * catalogue words them in the page's language.
     */
    test("L4's status line names each step by its block's title, in the blocks' order", async ({page}) => {
        await installRiskMocks(page, {instanceStatus: {'single-stress': 'partial'}, unavailableSimulation: true});
        const panel = await openDashboardRisk(page);
        const level4 = await openLevel4(panel);

        // Each step run to its own end — a figure, or for the simulation the state the line reports.
        const shockPreset = panel.locator('[data-testid="risk-shock-preset"][data-preset-id="global_risk_off"]');
        await expect(shockPreset).toBeVisible({timeout: 8_000});
        await shockPreset.click();
        await expect(panel.getByTestId('risk-shock-total')).toBeVisible({timeout: 10_000});
        await panel.getByTestId('risk-replay-run').click();
        await expect(panel.getByTestId('risk-replay-total')).toBeVisible({timeout: 10_000});
        await expect(panel.getByTestId('risk-simulation-run')).toBeEnabled({timeout: 8_000});
        await panel.getByTestId('risk-simulation-run').click();

        const health = level4.getByTestId('risk-level-4-health');
        await expect(health, 'one entry per degraded step').toHaveAttribute('data-count', '3', {timeout: 10_000});

        const states: Record<string, string> = {replay: 'partial', shock: 'partial', simulation: 'unavailable'};
        const steps = await panel
            .getByTestId('risk-l4')
            .locator('[data-distance]')
            .evaluateAll((blocks) => blocks.map((block) => (block.getAttribute('data-testid') ?? '').replace(/^risk-l4-/, '')));
        expect([...steps].sort(), 'premise: L4 draws its three blocks, and the stub degraded each').toEqual(Object.keys(states).sort());
        const entries: string[] = [];
        for (const step of steps) entries.push(`${await catalogueSentence(page, `risk.levels.l4.${step}`)}: ${await catalogueSentence(page, `risk.states.${states[step]}`)}`);

        await expect(health, "L4's status line does not name each step by its block's title, in the blocks' order").toHaveText(entries.join(' · '));
    });

    /** How long the D377 test polls L4's offered tools before a red: a deadline for a page whose main thread can stay busy for seconds after a tool opens, not a wait. */
    const L4_OFFER_DEADLINE_MS = 10_000;

    /**
     * L4's tool selector (D377): the reader picks L4's tools, and the pick is theirs to keep.
     *
     * The first visit is read in this test's own browser context — Playwright gives every test a
     * fresh one — and that is checked, not assumed: no L4 set is remembered in it yet. Nothing is
     * cleared, so no other test's storage is ever touched.
     *
     * One tool is then added, and comes back after a reload while the two others stay closed: the
     * set is remembered per user in this browser. And closing a tool drops its answer with it. The
     * replay is run until the level's status line names it — `instanceStatus` brings it back
     * partial, as in the status-line test above — then closed, and the line stops naming it.
     *
     * The line is one sentence whose only handle is `data-count`, so the step it names is read the
     * way the status-line test reads it: the block's title and its state resolved from the catalogue
     * in the page's language, never written down here.
     */
    test('L4 opens no tool on a first visit, keeps the one added across a reload, and drops its answer when it is closed (D377)', async ({page}) => {
        await installRiskMocks(page, {instanceStatus: {'single-stress': 'partial'}});
        const panel = await openDashboardRisk(page);
        const remembered = await page.evaluate(() => Object.keys(localStorage).filter((key) => key.endsWith('_risk.l4.openTools')));
        expect(remembered, 'this browser context already remembers an L4 set: the first visit cannot be read in it').toEqual([]);

        // --- The first visit: no tool, the hint, and each tool offered in the fixed order ---
        let level4 = await openLevel4Drawer(panel);
        const offered = () => level4.locator('[data-testid^="risk-l4-add-"]').evaluateAll((buttons) => buttons.map((button) => button.getAttribute('data-testid')));
        await expect(level4.getByTestId('risk-l4-empty'), 'a first visit does not say that no tool is open').toBeVisible();
        await expect.poll(offered, {message: 'a first visit does not offer the three tools, in the fixed order', timeout: L4_OFFER_DEADLINE_MS}).toEqual(L4_TOOLS.map((tool) => `risk-l4-add-${tool}`));
        for (const tool of L4_TOOLS) await expect(level4.getByTestId(`risk-l4-${tool}`), `the ${tool} is open on a first visit`).toHaveCount(0);

        // --- Adding the replay opens its box, and leaves the two others offered ---
        await level4.getByTestId('risk-l4-add-replay').click();
        await expect(level4.getByTestId('risk-l4-replay'), 'adding the replay did not open its box').toBeVisible();
        await expect.poll(offered, {message: 'the replay is still offered once open, or another tool stopped being offered', timeout: L4_OFFER_DEADLINE_MS}).toEqual(['risk-l4-add-shock', 'risk-l4-add-simulation']);
        await expect(level4.getByTestId('risk-l4-empty'), 'L4 says it is empty with the replay open').toHaveCount(0);

        // --- A reload brings the replay back open, and only the replay ---
        // A document load, so the set can only come from storage. The Dashboard keeps its
        // tab in the URL, so the reload lands on Risk again — checked, not assumed — and
        // L4's drawer starts closed there, as on any visit.
        await page.reload();
        await page.waitForSelector('html[data-i18n-ready="true"]', {timeout: 15_000});
        await expect(page.getByTestId('dashboard-risk-tab')).toBeVisible({timeout: 10_000});
        level4 = await openLevel4Drawer(await waitForRiskLevels(page));
        const replayBox = level4.getByTestId('risk-l4-replay');
        await expect(replayBox, 'the replay added before the reload is not open after it: the set was not remembered').toBeVisible();
        await expect.poll(offered, {message: 'after the reload the shock and the simulation are not both still offered', timeout: L4_OFFER_DEADLINE_MS}).toEqual(['risk-l4-add-shock', 'risk-l4-add-simulation']);
        await expect(level4.getByTestId('risk-l4-shock')).toHaveCount(0);
        await expect(level4.getByTestId('risk-l4-simulation')).toHaveCount(0);

        // --- The replay, run until the status line names it ---
        const run = replayBox.getByTestId('risk-replay-run');
        await expect(run).toBeEnabled({timeout: 8_000});
        await run.click();
        await expect(replayBox.getByTestId('risk-replay-total')).toBeVisible({timeout: 10_000});
        const health = level4.getByTestId('risk-level-4-health');
        await expect(health, 'the replay came back partial and the status line does not say so').toHaveAttribute('data-count', '1', {timeout: 10_000});
        const replayEntry = `${await catalogueSentence(page, 'risk.levels.l4.replay')}: ${await catalogueSentence(page, 'risk.states.partial')}`;
        await expect(health, 'the status line does not name the replay by its block title').toHaveText(replayEntry);

        // --- Closed: the box goes, and the line stops naming the replay ---
        await replayBox.getByTestId('risk-l4-replay-close').click();
        await expect(replayBox, 'the closed replay is still on screen').toHaveCount(0);
        await expect(level4.getByTestId('risk-l4-empty'), 'with its one tool closed, L4 does not say it is empty').toBeVisible();
        await expect.poll(offered, {message: 'the closed replay is not offered again beside the two others', timeout: L4_OFFER_DEADLINE_MS}).toEqual(L4_TOOLS.map((tool) => `risk-l4-add-${tool}`));
        await expect(health, 'the status line still names the replay the reader closed: its answer was kept').toHaveCount(0);
    });

    test('a benchmark chosen on the Dashboard is the benchmark in force on Broker Detail', async ({page}) => {
        const requests = await installRiskMocks(page);

        try {
            // The Dashboard's scope, every broker the user owns (R2/N): read before the page
            // loads and once it has settled (`ownedBrokerIds`). It is what tells its requests
            // apart from Broker Detail's.
            const owned = [await ownedBrokerIds(page)];
            const dashboard = await openDashboardRisk(page);
            owned.push(await ownedBrokerIds(page));
            const dashboardBenchmark = dashboard.getByTestId('risk-l3-benchmark');

            // The precondition, checked rather than assumed: without it, a page
            // that arrived already carrying the id would make the assertion at
            // the bottom true before this test had done anything at all.
            await expect(dashboardBenchmark).toBeVisible({timeout: 10_000});
            await expect(dashboardBenchmark).toHaveAttribute('data-benchmark-id', '');

            const benchmarkId = await chooseBenchmark(page, dashboard);

            // The choice is a real question put to the server, not a value parked
            // in a widget: the scope that made it asks its comparison against
            // exactly this id. Asserted here because this is where the pick
            // happens; the receiving page is asked the same question at the
            // bottom, where it is a harder one.
            await expect.poll(() => comparisonAssetIds(requests, owned), {timeout: 15_000}).toContain(benchmarkId);

            // `openFirstBrokerRisk` navigates with `page.goto`, so this is a full
            // document load: the module that holds the choice is torn down and
            // re-evaluated, and the broker page can only know the benchmark by
            // reading it back out of storage. A per-component choice — or a
            // per-page one — cannot survive this line, which is precisely why
            // the assertion is worth making here and not after a client-side
            // route change.
            const {brokerId, panel} = await openFirstBrokerRisk(page);
            // Premise: the two pages are told apart by their scopes alone, so they must
            // differ. Were the owned set exactly this broker, every sample below would
            // credit Broker Detail with the Dashboard's comparisons.
            if (owned.some((ids) => ids.length === 1 && ids[0] === brokerId)) {
                throw new Error(
                    `${TEST_USER.username} owns only broker ${brokerId} (owned: ${readingsText(owned)}), the one Broker Detail opened: the Dashboard's risk scope and Broker Detail's are the same set, and this test cannot tell their requests apart. Check populate_mock_data.py (the seed gives this user two owned brokers).`,
                );
            }
            const brokerBenchmark = panel.getByTestId('risk-l3-benchmark');
            await expect(brokerBenchmark).toBeVisible({timeout: 10_000});
            await expect(brokerBenchmark).toHaveAttribute('data-benchmark-id', String(benchmarkId), {timeout: 10_000});

            // The attribute above is not the claim, and on its own it is not even
            // evidence: it was already correct while the feature was broken. The
            // picker showed the right benchmark over a comparison that was never
            // computed, because `L3Benchmark`'s hydration effect launched in the
            // same tick it read the store — `controller.catalog` still null — and
            // `runSingle`'s capability gate declines silently while `launched` has
            // already latched. So the display is pinned by the sample below, which
            // is the question actually put to the server.
            //
            // Sampled *before* the cold load rather than counted from zero: the
            // first visit legitimately sends its own comparison, so "has one ever
            // been sent" would go green on that one and never look at the reload
            // at all. Only the delta is about the load under test.
            //
            // The sample is an ordering barrier, and it is worth being precise
            // about its one weakness: a first-visit request handed to the recorder
            // after this line would land in the delta and be credited to the
            // reload. That degrades this assertion to the un-sliced one — which is
            // still a true statement about a cold catalogue, since the first visit
            // arrives through a `goto` that wipes the module cache too. It cannot
            // degrade to green over a scope that sent nothing, which is the failure
            // this exists to catch.
            const askedBeforeReload = comparisonAssetIds(requests, [[brokerId]]).length;

            // The cold load, and it is a *document* load of Broker Detail itself:
            // a fresh module cache by construction, so the panel is mounted by the
            // first render with the catalogue still a request away. That is the
            // order a reader gets when they open or refresh the Risk tab directly
            // with a benchmark already saved, and the order under which a launcher
            // that fires once, early and silently, leaves a page showing a
            // benchmark it never measured against.
            //
            // Structural rather than incidental, which is the reason for the extra
            // load: the walk-in above is cold only because `openFirstBrokerRisk`
            // happens to cross a `goto`, and it would quietly go warm the day the
            // brokers list prefetched the risk catalogue. A reload cannot.
            const coldPanel = await reloadBrokerRiskCold(page);
            await expect(coldPanel.getByTestId('risk-l3-benchmark')).toHaveAttribute('data-benchmark-id', String(benchmarkId), {timeout: 10_000});

            // Nothing was clicked after the reload. If the persisted choice is
            // worth persisting, that alone has to reach the backend as this
            // scope's comparison, carrying this id.
            await expect.poll(() => comparisonAssetIds(requests, [[brokerId]]).slice(askedBeforeReload), {timeout: 15_000}).toContain(benchmarkId);
        } finally {
            await clearRiskBenchmark(page);
        }
    });

    /**
     * Its own test rather than a tail on the one above, and the reason is what a
     * red would have to mean. That one is about *place*: the same benchmark on
     * two pages, which a per-page choice fails. This one is about *time*: the
     * same benchmark still measured after the question underneath it changed,
     * which a choice that asks itself once fails. Folding them together would
     * put a period change in the middle of a journey whose own assertion is a
     * sampled delta across a cold reload, so a failure could no longer name
     * which of the two properties broke — and the test's title would be a
     * statement about place over a body that also tested time.
     */
    test('a benchmark in force is re-measured when the period moves', async ({page}) => {
        const requests = await installRiskMocks(page);
        // The Dashboard's scope, every broker the user owns (R2/N): read here, before the page loads, and
        // again once it has settled (`ownedBrokerIds`).
        const owned = [await ownedBrokerIds(page)];
        /** The Dashboard's requests — over every broker the user owns — that carry a comparison. */
        const dashboardComparisons = () => requests.filter((request) => portfolioOver(request, owned) && request.analytics.some((analytic) => analytic.analytic_code === 'comparison'));

        try {
            // The Dashboard rather than Broker Detail, though both mount a period
            // control: its scope is every broker the user owns, read around the
            // load, so `comparisonAssetIds(requests, owned)` names it exactly
            // without the test first having to resolve which broker it landed on,
            // and one levels panel is mounted on the page, so every locator below
            // is unambiguous.
            const dashboard = await openDashboardRisk(page);
            owned.push(await ownedBrokerIds(page));

            // The precondition, checked rather than assumed: a page that arrived
            // already carrying a benchmark would make the rest of this true before
            // the test had chosen anything.
            const picker = dashboard.getByTestId('risk-l3-benchmark');
            await expect(picker).toBeVisible({timeout: 10_000});
            await expect(picker).toHaveAttribute('data-benchmark-id', '');

            const benchmarkId = await chooseBenchmark(page, dashboard);

            // The barrier the whole test turns on, and the reason it is these
            // two and not the picker's attribute. The portfolio row's beta and
            // the benchmark's own row are drawn from `controller.comparisonResult`
            // — the *answer*: the beta is its `beta`, and the row is built from
            // its `comparison_asset_id` (`buildRiskReturnRows`) — so both are on
            // screen only once the comparison has come back. (They replace
            // `risk-l3-beta-benchmark`, the hidden name under the beta card, which
            // left with the cards on 06/10/2026.) The property below only exists
            // for an analysis that has already finished: `discardOnDemand`
            // re-issues whatever was still in flight, so a comparison still on the
            // wire when the period moves is relaunched by the controller itself and
            // nothing is lost. Moving the period before this line would exercise
            // that other branch and go green over a benchmark that never re-asks.
            const portfolioBeta = l3PortfolioCell(dashboard, 'beta');
            await expect(portfolioBeta).toHaveText('0.91', {timeout: 15_000});
            await expect(l3BenchmarkRow(dashboard, benchmarkId), "the benchmark's row is missing from L3's table").toHaveCount(1);

            // Sampled before the click, for the reason the test above samples
            // before its reload: choosing a benchmark legitimately sends its own
            // comparison, so "one was sent at some point" is already green before
            // the period has moved at all. Only the delta is about the change.
            const askedBeforePeriodChange = comparisonAssetIds(requests, owned).length;
            const windowBefore = dashboardComparisons()[0]?.date_range.start;
            expect(windowBefore).toBeTruthy();

            // The period control the Dashboard actually gives the reader, driven
            // through the preset badges `DateRangePicker` publishes — the same
            // handle `gallery.spec.ts` uses. `1Y` because the ambient window is
            // the 3-month default, so this is one click that demonstrably moves
            // `dateStart`; `data-active` is asserted on both sides of it so the
            // test states which window it started in instead of assuming, and a
            // click that moved nothing fails here rather than three lines down.
            const oneYear = page.getByTestId('date-preset-1y');
            await expect(oneYear).toHaveAttribute('data-active', 'false');
            await oneYear.click();
            await expect(oneYear).toHaveAttribute('data-active', 'true');

            // The claim. Nothing was re-chosen and nothing was clicked in the
            // panel: a standing benchmark has to re-ask itself, because the answer
            // it had was discarded along with the question that produced it.
            await expect.poll(() => comparisonAssetIds(requests, owned).slice(askedBeforePeriodChange), {timeout: 20_000}).toContain(benchmarkId);

            // …and it has to ask the *new* question. A re-ask that replayed the
            // old window would put the same id back on the wire and satisfy the
            // line above while showing the reader a beta measured over a period
            // they have left. Read once rather than polled because the poll is the
            // barrier: the request is already in the log by the time this runs,
            // and the index is into a collection filtered to comparisons only.
            const fresh = dashboardComparisons();
            expect(fresh[fresh.length - 1]?.date_range.start).not.toBe(windowBefore);

            // The reader's half of the same fact, and the state the defect leaves
            // behind: a benchmark named in the picker standing over a table that
            // measures nothing against it, because the portfolio's beta and the
            // benchmark's row are drawn from an answer nobody re-asked.
            await expect(portfolioBeta).toHaveText('0.91', {timeout: 15_000});
            await expect(l3BenchmarkRow(dashboard, benchmarkId), "the benchmark's row did not come back with the new answer").toHaveCount(1);
        } finally {
            await clearRiskBenchmark(page);
        }
    });

    /**
     * The third member of the disclosure trio, and the one that was missing.
     *
     * Test 1 proves nothing is disclosed when nothing fell short; test 2 proves
     * the *status* is disclosed when two horizons did. Neither ever put a
     * `warning` in front of a level that renders, because the only one this
     * stub ever sent rides on `correlation` — which no level shows. So the
     * reasons list had shipped, had unit tests, and had never once been
     * rendered by the suite.
     */
    test('a partial measurement and every warning are disclosed once, in one notice above the levels', async ({page}) => {
        // Developer's decision of 24/09/2026: the partial-result disclosure leaves the
        // levels. One notice at the top of the panel names what came back partial and
        // lists every warning once; under L1–L3 only what did not come back at all
        // stays. The fixture is the one this test always used, so what changed is
        // where the sentences land, not what arrives.
        //
        // Written as full prose rather than as codes because that is what the panel
        // puts on screen: none of these warnings carries a catalogue key, so
        // `warningSentence` renders the backend's string verbatim and the fixture
        // sentence *is* the contract under test. It is not translated, so asserting
        // on it is not the mistake the no-translated-text rule is about.
        const varReason = 'Only 41 of the 60 sessions had a usable close at this horizon';
        const drawdownReason = 'Peak-to-trough window truncated at the start of available history';
        // Shipped by the stub on `correlation`, which it always answers `partial`.
        const correlationReason = 'E2E partial fixture';

        await installRiskMocks(page, {
            analyticWarnings: {
                // Asked twice per wave — one day, one month — so this single
                // entry arrives on two results carrying identical text.
                historical_var: [{code: 'sparse_history', message: varReason}],
                // Asked once. Deliberately not `historical_kpi`, which L1 and L3 both
                // read: that double reading is `uniqueByInstance`'s case, pinned in
                // `partialNotice.test.ts`, and here it would blur which count is read.
                drawdown_summary: [{code: 'truncated_window', message: drawdownReason}],
            },
        });

        const panel = await openDashboardRisk(page);

        // The barriers, and the preconditions with them. Both VaR rungs on screen
        // with different figures prove two VaR results really came back, which is
        // what makes `data-occurrences="2"` below mean anything; the L2 and L3
        // figures prove both other levels are fed by this same wave, so their empty
        // disclosures further down are about routing, not about a panel that had not
        // finished rendering.
        await expect(panel.getByTestId('risk-level-1')).toBeVisible();
        await expect(panel.getByTestId('risk-l1-card-day-value')).toHaveText(loss('3.1%'));
        await expect(panel.getByTestId('risk-l1-card-month-value')).toHaveText(loss('9.4%'));
        await expect(panel.getByTestId('risk-l2-weight-1')).toHaveText('60.0%');
        await expect(l3PortfolioCell(panel, 'sortino')).toHaveText('1.68');

        // ONE notice, and above the levels: one notice per level, or one below them,
        // would each still show every sentence — and each would be the wrong design.
        const notice = panel.getByTestId('risk-partial-notice');
        await expect(notice).toHaveCount(1);
        await expect(notice).toBeVisible();
        await expect
            .poll(
                () =>
                    notice.evaluate((element) => {
                        const firstLevel = element.closest('[data-testid="risk-levels-panel"]')?.querySelector('[data-testid="risk-level-1"]');
                        return firstLevel ? Boolean(element.compareDocumentPosition(firstLevel) & Node.DOCUMENT_POSITION_FOLLOWING) : null;
                    }),
                {message: 'the notice is not above the first level'},
            )
            .toBe(true);

        // Only the heatmap came back `partial`: every other result in L1–L3 is `ok`,
        // warned or not. Asserted by arity rather than by the name, which is
        // translated: the one entry is the correlation because nothing else in this
        // wave is partial.
        await expect(notice).toHaveAttribute('data-partial-count', '1');
        const measurements = notice.getByTestId('risk-partial-measurements');
        await expect(measurements).toHaveAttribute('data-count', '1');
        await expect(measurements, 'a catalogue key reached the screen instead of a name').not.toContainText(/risk\.[a-zA-Z]+\./);

        // Four warnings on four results, three sentences out. The count is the
        // deduplication stated as a number instead of inferred from the prose.
        await expect(notice.getByTestId('risk-partial-reasons')).toHaveAttribute('data-count', '3');
        const entries = notice.getByTestId('risk-partial-reason');
        await expect(entries).toHaveCount(3);

        // The sentence both horizons carried: rendered once, counted twice. Two
        // `<li>` would read as a rendering fault rather than as two affected
        // measurements; one saying "1" would drop a horizon on the floor and look
        // entirely plausible doing it.
        const varEntry = entries.filter({hasText: varReason});
        await expect(varEntry).toHaveCount(1);
        await expect(varEntry).toHaveAttribute('data-occurrences', '2');
        await expect(varEntry).toHaveText(varReason);

        // …and the ones that arrived alone still say "1", so the counter is read off
        // the data and not printed from a constant that happens to be right. One used
        // to live under L1, the other under L2: both are in the same list now.
        for (const sentence of [drawdownReason, correlationReason]) {
            const entry = entries.filter({hasText: sentence});
            await expect(entry).toHaveCount(1);
            await expect(entry).toHaveAttribute('data-occurrences', '1');
            await expect(entry).toHaveText(sentence);
        }

        // And nowhere else. After the barriers above, these absences say the
        // sentences moved, not that the levels had not rendered yet. A panel that
        // added the notice but kept feeding the levels would show every sentence
        // twice — each copy plausible, the pair a rendering fault.
        for (const level of [1, 2, 3]) {
            await expect(panel.getByTestId(`risk-level-${level}-reasons`)).toHaveCount(0);
        }
        // `partial` is no longer a level's status line: the heatmap is named once,
        // above. L1 has nothing of its own to report — every result there is `ok`.
        await expect(panel.getByTestId('risk-level-2-health')).toHaveCount(0);
        await expect(panel.getByTestId('risk-level-1-health')).toHaveCount(0);

        // Provenance does not move with the disclosure. Both L2 results still
        // collapse to one row because this fixture gives them the same window —
        // which is what the tuple deduplication is for. It is not a promise that the
        // two waves always agree: if they ever diverged the reader would get two
        // rows, and that would be the correct answer rather than a fault.
        await expect(panel.getByTestId('risk-level-2-metadata')).toHaveAttribute('data-rows', '1');
    });

    /**
     * The twin of the test above, for the measurements that never ran.
     *
     * A level with no rows renders the same shape whether its analytic is out of
     * scope, short of history, or still in flight — and the one sentence it
     * showed, "unavailable for the selected data", blames the reader's portfolio
     * for a limit of the analytic. The legacy frame said which of the two it was;
     * the redesign lost that and nothing turned red, because the fixture answers
     * every code the panel asks for and so no level here had ever failed.
     *
     * ⚠️ **The codes are real enum members, not invented ones.** `RiskErrorCode`
     * is closed — thirteen values — and Zodios validates the response, so a stub
     * carrying a made-up code does not produce a failed *analytic*: it throws on
     * the whole wave, sets `loadError`, and renders **no levels at all**. The
     * first draft of this test did exactly that and failed on `risk-level-1` not
     * existing, an error whose obvious reading ("the level is broken") is the
     * wrong one.
     *
     * 📌 **The boundary that follows**: because the enum is closed at the client,
     * a code the UI has never seen cannot arrive through a validated response.
     * The fallback in `translateErrorCode` is therefore **unreachable from here
     * by construction**, and is covered by unit test instead. What this test can
     * prove — and what actually regressed — is that codes the catalogue *did* not
     * cover now speak: `worker_busy` and `execution_timeout` were two of five
     * enum values with no translation at all.
     *
     * ⚠️ **Not one assertion on the rendered wording.** The sentences are
     * translated, so pinning the English would fail the day the suite runs in
     * another locale. What is pinned is the *relation*: three codes, three
     * different sentences, none of them a key. Break the catalogue lookup so
     * everything falls back and the three collapse to one — red. Break the guard
     * so a key leaks — red on the `risk.errors.` check.
     */
    test('a measurement that never ran says which limit stopped it, and never says it in keys', async ({page}) => {
        // L1's three codes, so all three failures land in one list and the
        // comparison is between siblings rather than across levels. The last two
        // are the regression: until the catalogue gained them, both rendered the
        // same generic sentence as each other.
        await installRiskMocks(page, {
            analyticErrors: {
                historical_var: 'incompatible_scope',
                drawdown_summary: 'worker_busy',
                historical_kpi: 'execution_timeout',
            },
        });

        const panel = await openDashboardRisk(page);

        await expect(panel.getByTestId('risk-level-1')).toBeVisible();
        const errors = panel.getByTestId('risk-level-1-errors');
        await expect(errors).toBeVisible();
        await expect(errors).toHaveAttribute('data-count', '3');

        // Targeted by `data-code`, which carries the backend's identifier: the
        // one part of this row the UI does not word, and so the only safe handle
        // for saying *which* sentence is being read.
        const texts: string[] = [];
        for (const code of ['incompatible_scope', 'worker_busy', 'execution_timeout']) {
            const row = panel.locator(`[data-testid="risk-level-1-error"][data-code="${code}"]`);
            await expect(row).toHaveCount(1);
            texts.push(((await row.textContent()) ?? '').trim());
        }

        // The guard, against the real `svelte-i18n` rather than the double the
        // unit test hands `translateErrorCode`.
        for (const text of texts) {
            expect(text).not.toContain('risk.errors.');
            expect(text.length).toBeGreaterThan(0);
        }

        // Three causes, three sentences. Collapse the lookup and this is the
        // assertion that notices, because every code would fall back to one.
        expect(new Set(texts).size).toBe(3);

        // The failure is disclosed *and* the level is honest about having
        // nothing: with every L1 analytic failed there are no cards to draw, and
        // an error list next to a stale grid would be worse than either alone.
        // Same locator shape as the count assertion above, direct children only,
        // because `risk-l1-card-` also prefixes each card's own inner parts.
        await expect(panel.getByTestId('risk-l1-cards').locator('> div > [data-testid^="risk-l1-card-"]')).toHaveCount(0);

        // The generic sentence is still there, underneath. Not a contradiction
        // but the division the panel already uses for health and reasons: the
        // empty state says there is nothing to read, the error says what stopped
        // it. Pinned so a later attempt to suppress one of the two comes through
        // this test.
        await expect(panel.getByTestId('risk-l1-empty')).toBeVisible();

        // Confined to the level that asked. `risk_contribution` answered
        // normally, so L2 shows no error at all — a failure broadcast to every
        // level would read as a whole-panel outage.
        await expect(panel.getByTestId('risk-level-2-errors')).toHaveCount(0);
    });

    /**
     * L3's scatter: asked for, and then drawn.
     *
     * ⚠️ TWO FAILURES IN SERIES, SO TWO ASSERTIONS. The chart has never appeared
     * on any surface, and not for one reason: the panel does not *ask* for
     * `asset_risk_return` (its controller never opts into
     * `includeCurrentCompositionRiskReturn`, so `buildBaseAnalytics` never adds
     * the code), and it does not *hand over* the wave that would carry the answer
     * (`L3RiskAdjusted` is mounted without `currentResults`, which therefore
     * defaults to `[]`, so `riskReturnResult` is null and `hasScatter` is false).
     *
     * Either one alone is enough to leave the section absent. That is why one
     * assertion is not enough either: "the chart is on screen" goes red for both
     * causes and names neither, since an absent chart is the symptom they share.
     * A reader who fixes the wiring and sees the same red learns nothing about
     * which half is still broken. The wire assertion names the first cause on its
     * own, in the only place a request can be observed.
     *
     * The order below is the causal order. A panel that asks and does not render
     * is a wiring mistake in one component; a panel that renders without asking
     * is impossible. So the wire is checked first: when both are broken it is the
     * upstream red, and fixing the render alone cannot turn it green.
     *
     * Not one assertion on rendered wording. The scatter's title, axis labels and
     * note are translated; what is pinned here is the testid, the plotted-point
     * count published by the component, and the canvas actually having been
     * drawn — `expectChartCanvas` exists because a visible container proves
     * nothing about ECharts having painted inside it.
     */
    test('L3 asks for the risk/return pair in the current composition wave and draws the scatter', async ({page}) => {
        const requests = await installRiskMocks(page);
        const panel = await openDashboardRisk(page);

        // --- The fixture offers it --------------------------------------------
        // Checked first, and synchronously, because it separates the two ways the
        // next assertion can go red. `buildBaseAnalytics` drops any code the
        // catalogue does not advertise, so a stub that stopped offering
        // `asset_risk_return` would produce the identical "the panel never asked"
        // failure as the product bug this test is aimed at — and the reader would
        // spend the afternoon in the wrong file.
        expect([...advertisedForPortfolio('current_composition')]).toContain('asset_risk_return');

        // --- Half one: the question reaches the server -------------------------
        // Polled rather than read once: `waitForRiskLevels` already waits for both
        // base waves to land, but the array is filled by a route handler and the
        // poll is what turns a race into a deadline. The failure prints the codes
        // that *were* asked for, which is the diagnosis and not merely the verdict.
        await expect.poll(() => portfolioAnalytics(requests, 'current_composition').map((analytic) => analytic.analytic_code), {timeout: 15_000}).toContain('asset_risk_return');

        // The mode gate, both ways round. The analytic supports
        // `current_composition` only — today's weights replayed over past returns
        // — so the historical wave must not carry it. The positive half of the
        // pair is the barrier that gives the negative its meaning: without it,
        // "the historical wave does not ask for the scatter" would also be
        // satisfied by a historical wave that never happened at all.
        const historicalCodes = portfolioAnalytics(requests, 'historical').map((analytic) => analytic.analytic_code);
        expect(historicalCodes).toContain('historical_kpi');
        expect(historicalCodes).not.toContain('asset_risk_return');

        // --- Half two: the answer reaches the chart ----------------------------
        const level3 = panel.getByTestId('risk-level-3');
        await expect(level3).toBeVisible();

        // --- The perimeter actually moved, and that is not a side effect -------
        // Asking for the current-composition wave does more than feed the scatter:
        // it adds `historical_kpi` on that wave, and `selectKpiWave` *prefers* it.
        // So Sortino, Sharpe, volatility and beta stop being measured over the
        // portfolio's own history and start being measured over today's weights
        // replayed on past returns. The two can disagree by more than half their
        // own value.
        //
        // That is the designed behaviour — `L3RiskAdjusted`'s docstring argues for
        // it — but it is a change in what the numbers *mean*, and the reason both
        // halves of this outage survived is that nothing ever looked. A test that
        // asserted only "the chart appears" would let the perimeter drift back to
        // historical without a word. This is the assertion that watches it.
        //
        // Read from `data-perimeter`, which the component publishes from the
        // payload's own `metadata.mode` rather than from the wave it was handed —
        // so a fixture that mislabelled its answer could not make this pass.
        await expect(level3.getByTestId('risk-l3')).toHaveAttribute('data-perimeter', 'current_composition', {timeout: 10_000});

        // Scoped to L3 rather than to the page: the section is what must contain
        // the chart, and an unscoped locator would be satisfied by a scatter
        // rendered anywhere else on the dashboard.
        const riskReturn = level3.getByTestId('risk-l3-risk-return');
        await expect(riskReturn).toBeVisible({timeout: 10_000});

        // The container is necessary and not sufficient: `ScatterChart` mounts its
        // host div before ECharts paints, and an instance bound to a detached node
        // leaves a canvas of 0×0 that is still "visible".
        await expectChartCanvas(page, 'risk-l3-scatter', 8_000);

        const scatter = riskReturn.getByTestId('risk-l3-scatter');

        // Three dots: the portfolio itself, plus the two items this test's own
        // stub sent. A count of the test's own fixture, not of the database — and
        // there is deliberately no fourth, because the benchmark dot rides on a
        // `comparison` answer and no benchmark is stored in a fresh context.
        //
        // The count is what separates "a chart" from "this chart". A single
        // portfolio dot would still draw a canvas, and `hasScatter` is the only
        // thing standing between that and the reader.
        await expect(scatter).toHaveAttribute('data-point-count', '3');
        // Nothing was silently discarded on the way in: a dot lost to a
        // non-finite coordinate is invisible inside a canvas, so the component
        // publishes the loss rather than leaving the test unable to see it.
        await expect(scatter).toHaveAttribute('data-dropped-count', '0');

        // The sentence that carries what the chart refuses to draw. Cash would sit
        // at (0, 0) with a weight of its own and read as a measurement, when a
        // zero return for cash is a modelling assumption — so it is stated in
        // words instead, and the stub's `cash_weight` is strictly positive
        // precisely so that clause is reachable.
        //
        // Each of the note's two clauses is now a span with a testid of its own
        // inside this `<p>` — `risk-l3-scatter-cash` and `risk-l3-scatter-unpriced`
        // — so which of them is said is pinned below by testid, while their
        // translated text stays unasserted.
        await expect(riskReturn.getByTestId('risk-l3-scatter-note')).toBeVisible();

        // Which clause, and why that is a claim about the app rather than the stub.
        // The stub's `asset_risk_return` answer sends `cash_weight: 0.05` and
        // deliberately NO `excluded_weight`. In the app the response passes through
        // Zodios with `validate: 'response'`, and the generated schema defaults a
        // missing `excluded_weight` to 0, so the split is known — unpriced 0, cash
        // 0.05 — and the cash clause is said while the unpriced one is not. Were
        // that default not applied, `uncoveredWeight()` would return `cash: null`
        // and the cash clause would vanish: this pair pins that it really applies.
        // It pins as well that each share lands in its own clause: swapped, the
        // note would call the cash unpriced and say nothing about cash.
        //
        // The unpriced clause is removed with `{#if}`, not hidden, so its absence
        // is a count of 0 — and the visible cash clause beside it is the barrier
        // that keeps that count from being satisfied by a note that never rendered.
        await expect(riskReturn.getByTestId('risk-l3-scatter-cash')).toBeVisible();
        await expect(riskReturn.getByTestId('risk-l3-scatter-unpriced')).toHaveCount(0);
    });

    /**
     * L3 words a small unpriced share through the share rule (developer's decision
     * of 01/10/2026: a small share is never printed as zero).
     *
     * The rule, `formatShare`, is unit-tested on its own; what nothing pinned was
     * L3's USE of it. The scatter's note words both parts of the residual at no
     * decimal, and under the old `formatPercent(…, digits: 0)` an unpriced share of
     * 0.4 % read «0%»: a clause announcing holdings the model could not measure,
     * then weighing them at nothing. Reverting the call site turned no test red.
     *
     * The stub's one change is `excludedWeight: 0.004`, carried by both
     * current-composition outputs so L2 and L3 still describe one portfolio, and
     * inside the stub's `cash_weight` of 0.05: 0.046 of it stays true cash.
     *
     * No assertion on the sentences, which are translated. What is read is a
     * formatted NUMBER, which no locale translates: `formatPercent` ends in
     * `toFixed`, so the figure is written alike inside all four catalogues'
     * sentences, each of which carries the `{share}` argument.
     */
    test('L3 words a small unpriced share through the share rule instead of rounding it to zero', async ({page}) => {
        await installRiskMocks(page, {excludedWeight: 0.004});
        const panel = await openDashboardRisk(page);

        // Barriers, the same three as the scatter test above: the section is on screen,
        // it was drawn out of this stub's answer — the portfolio and its two holdings —
        // and the note that carries both clauses rendered. Without them, a red below
        // could be a note that never mounted rather than a share worded wrong.
        const level3 = panel.getByTestId('risk-level-3');
        const riskReturn = level3.getByTestId('risk-l3-risk-return');
        await expect(riskReturn).toBeVisible({timeout: 10_000});
        await expect(riskReturn.getByTestId('risk-l3-scatter')).toHaveAttribute('data-point-count', '3');
        await expect(riskReturn.getByTestId('risk-l3-scatter-note')).toBeVisible();

        // The clause is rendered only for an unpriced share above zero, so its presence
        // says the option's weight reached L3 and was read as unpriced. Red here with the
        // barriers green: the stub no longer sends `excluded_weight` on `asset_risk_return`,
        // or L3 stopped reading it through `uncoveredWeight`.
        const unpriced = riskReturn.getByTestId('risk-l3-scatter-unpriced');
        await expect(unpriced).toBeVisible();

        // The subject. `formatShare(0.004, 0)` prints «0.4%»: below 1 % the rule gives a
        // share a decimal whatever the caller's base. The old wiring printed «0%». Red
        // here: L3's unpriced clause is no longer worded through `formatShare`.
        await expect(unpriced).toContainText('0.4%');

        // The sibling that proves the split happened: 0.05 − 0.004 leaves 0.046 of true
        // cash, so the cash clause is still said beside the unpriced one. Red here: the
        // residual was handed to the unpriced clause whole instead of being split.
        await expect(riskReturn.getByTestId('risk-l3-scatter-cash')).toBeVisible();
    });

    /**
     * L3 is one table, the portfolio first (developer's visual reviews 3 and 4, 06/10/2026: «tutto
     * perfetto»). What only a browser can show is measured here — computed colours, positions and
     * widths, a drag, a hover; what a DOM can show is `L3RiskAdjusted.test.ts`'s.
     *
     * Review 4 found the reference rows white on screen while the check before it had read their
     * class: DataTable paints every row white with a selector the class lost to. So every colour below
     * is the computed one, read in the light theme and with the pointer away from the table, since a
     * hovered row is painted the hover's colour. The tints are the dots' hues at a tenth
     * (`colorForRole`: sky 2 132 199, amber 217 119 6); the selected row is the table's green, lighter.
     *
     * The benchmark is one nobody holds in the stub (`unheldBenchmarkId`), stored before the page loads:
     * its row is added, `ref-<id>`, second, and its comparison brings beta and correlation, so the table
     * has every column it can have.
     */
    test.describe("L3's table, as the developer approved it on 06/10/2026", () => {
        /** Every figure column with a benchmark in force, in order. */
        const L3_FIGURE_COLUMNS = ['weight', 'volatility', 'expectedReturn', 'sortino', 'sharpe', 'beta', 'correlation'] as const;

        /**
         * Opens L3 with a benchmark nobody holds already in force, and hands it back once every row is drawn,
         * with the requests the page put on the wire. `options` go to the stub (`installRiskMocks`).
         *
         * In force because the stub's eligibility engine admits it: since D378 the picker asks the engine
         * about the page's period before L3 measures anything, and `installRiskMocks` admits every asset
         * unless a test names a verdict (`eligibilityVerdicts`). The lane's own engine ruled this benchmark
         * out on 06/10/2026 (`too_few_quotes`), which left it `blocked` — no comparison, no row.
         */
        async function openWithUnheldBenchmark(page: Page, options: RiskMockOptions = {}): Promise<{panel: Locator; benchmarkId: number; requests: RiskRequest[]}> {
            const benchmarkId = await unheldBenchmarkId(page);
            const requests = await installRiskMocks(page, options);
            await seedRiskBenchmark(page, benchmarkId);
            const panel = await openDashboardRisk(page);
            // Barriers: the portfolio's row, the benchmark's — added only once the comparison has answered — and both holdings.
            await expect(l3PortfolioRow(panel)).toBeVisible({timeout: 10_000});
            await expect(l3Table(panel).locator(`tbody tr[data-row-id="ref-${benchmarkId}"]`)).toBeVisible({timeout: 15_000});
            for (const assetId of STUB_HOLDINGS) await expect(l3Table(panel).locator(`tbody tr[data-row-id="${assetId}"]`)).toBeVisible();
            return {panel, benchmarkId, requests};
        }

        /** The light theme is the one the colours below are written for; `ScatterChart` reads the same class. */
        async function expectLightTheme(page: Page): Promise<void> {
            expect(await page.evaluate(() => document.documentElement.classList.contains('dark')), 'premise: the page is drawn in the light theme').toBe(false);
        }

        /**
         * A colour role as this page resolves it: a probe painted with the role, read and removed, the way
         * `expectComputedBorderColor` does in `transactions-modals.spec.ts` (design system, rule 10). A row's
         * `background-color` is read by the same `getComputedStyle` under the same `:root` properties, so the
         * two strings agree to the digit, a `color-mix()` written out as `oklab(…)` included. A row is held to
         * its role, never to a hex: the value is T's to tune. Call it after `expectLightTheme`, since a role
         * changes with the theme. Premise: the role resolves — an unknown one paints transparent, like a row
         * that lost it, and the comparison would pass on two absences.
         */
        async function roleBackground(page: Page, role: `--lf-${string}`): Promise<string> {
            const resolved = await page.evaluate((name) => {
                const probe = document.createElement('span');
                probe.style.backgroundColor = `var(${name})`;
                document.body.appendChild(probe);
                const colour = getComputedStyle(probe).backgroundColor;
                probe.remove();
                return colour;
            }, role);
            expect(resolved, `premise: ${role} resolves in the page`).not.toBe('rgba(0, 0, 0, 0)');
            return resolved;
        }

        test('CF-6b: under the picker, the portfolio against its benchmark — the difference, the tracking error and the information ratio, with their guide', async ({page}) => {
            try {
                const {panel} = await openWithUnheldBenchmark(page);
                const line = panel.getByTestId('risk-l3-active');
                await expect(line, 'the three measures against the benchmark are not under the picker').toBeVisible({timeout: 10_000});
                // The stub's comparison (`resultFor` in this file): invented figures, each read back as the engine sent it and never
                // derived on the page — the difference is over the period, the other two annualized.
                await expect(line.getByTestId('risk-l3-active-return')).toHaveAttribute('data-value', '0.034');
                await expect(line.getByTestId('risk-l3-tracking-error')).toHaveAttribute('data-value', '0.071');
                await expect(line.getByTestId('risk-l3-information-ratio')).toHaveAttribute('data-value', '0.48');
                await expect(line.getByTestId('risk-l3-active-docs'), 'the guide that defines the three is not linked').toBeVisible();
                // The portfolio's table keeps its columns: its holdings carry no such figures (the lab's table shows them).
                await expect(l3Table(panel).locator('thead th[data-testid="dt-header-activeReturn"]')).toHaveCount(0);
            } finally {
                await clearRiskBenchmark(page);
            }
        });

        test('CF-6c: three boxes say what each measure means over which window, and the yearly bars set the portfolio beside its benchmark', async ({page}) => {
            try {
                const {panel, benchmarkId} = await openWithUnheldBenchmark(page);
                const boxes = panel.getByTestId('risk-l3-active');
                await expect(boxes, 'the three boxes are not under the picker').toBeVisible({timeout: 10_000});
                // Each box reads its figure in a sentence; the information ratio's says the gap paid off, above 0.
                for (const id of ['risk-l3-active-return-hint', 'risk-l3-tracking-error-hint', 'risk-l3-information-ratio-hint']) await expect(boxes.getByTestId(id), `${id} is missing`).toBeVisible();
                // The window is the engine's, as it sent it (`resultFor` in this file).
                const period = boxes.getByTestId('risk-l3-active-period');
                await expect(period).toHaveAttribute('data-start', '2024-12-31');
                await expect(period).toHaveAttribute('data-end', '2026-06-30');

                // The bars: the chosen benchmark's comparison draws the portfolio and the benchmark, year by year; the
                // year in course is not whole, so its label is starred.
                const bars = panel.getByTestId('risk-l3-bars');
                await expect(bars, 'the yearly bars are not under the table').toBeVisible({timeout: 10_000});
                await expect(bars).toHaveAttribute('data-years', '2025,2026');
                await expect(bars).toHaveAttribute('data-incomplete', '2026');
                await expect.poll(async () => (await bars.getAttribute('data-series'))?.split(',') ?? []).toEqual(expect.arrayContaining(['portfolio', `benchmark-${benchmarkId}`]));
                await expect(bars.getByTestId(`risk-l3-bars-legend-${benchmarkId}`)).toHaveAttribute('data-state', 'ready');
                // Its badge toggles its bars; the portfolio's stay.
                await bars.getByTestId(`risk-l3-bars-legend-${benchmarkId}`).click();
                await expect(bars.getByTestId(`risk-l3-bars-legend-${benchmarkId}`)).toHaveAttribute('data-state', 'off');
                await expect.poll(async () => (await bars.getAttribute('data-series'))?.split(',') ?? []).not.toContain(`benchmark-${benchmarkId}`);
                await expect.poll(async () => (await bars.getAttribute('data-series'))?.split(',') ?? []).toContain('portfolio');
            } finally {
                await clearRiskBenchmark(page);
            }
        });

        test('the portfolio and the benchmark open the table, tinted like their dots and marked by their shape, their names written like any holding’s', async ({page}) => {
            try {
                const {panel, benchmarkId} = await openWithUnheldBenchmark(page);
                const table = l3Table(panel);
                const portfolioRow = l3PortfolioRow(panel);
                const benchmarkRow = table.locator(`tbody tr[data-row-id="ref-${benchmarkId}"]`);
                const holdingRow = table.locator('tbody tr[data-row-id="1"]');
                const names = {portfolio: portfolioRow.getByTestId('risk-l3-row-ref-name'), benchmark: benchmarkRow.getByTestId('risk-l3-row-ref-name'), holding: holdingRow.getByTestId('risk-l3-row-name')};

                // The references open the table, the holdings follow, heaviest first.
                await expect.poll(() => table.locator('tbody tr[data-row-id]').evaluateAll((rows) => rows.map((row) => row.getAttribute('data-row-id')))).toEqual(['ref-portfolio', `ref-${benchmarkId}`, '1', '2']);

                await expectLightTheme(page);
                await page.mouse.move(0, 0);

                // 1. The tints, computed. Red: the references are plain again, painted like any row — the
                //    review-4 defect. The sky and the amber are categorical and stay written out. A plain row
                //    is the card role, no longer white since T's lot «le tabelle» (16/10): a holding row is
                //    compared with `--lf-surface-card` as the page resolves it, never with a hex.
                await expect.soft(portfolioRow, 'the portfolio row is not tinted like its dot (sky, at a tenth)').toHaveCSS('background-color', 'rgba(2, 132, 199, 0.1)');
                await expect.soft(benchmarkRow, 'the benchmark row is not tinted like its dot (amber, at a tenth)').toHaveCSS('background-color', 'rgba(217, 119, 6, 0.1)');
                const plainRowColour = await roleBackground(page, '--lf-surface-card');
                await expect.soft(holdingRow, 'a holding row is tinted: only the references are').toHaveCSS('background-color', plainRowColour);

                // 2. The name cell scrolls with its row and paints nothing of its own, so the tint shows
                //    once. Red: the names are pinned again — a sticky cell with an inherited background,
                //    which repaints the translucent tint over itself («li hai resi fissi, ma non li volevo fissi»).
                for (const [what, name] of Object.entries(names)) {
                    await expect.soft
                        .poll(
                            () =>
                                name.evaluate((element) => {
                                    const cell = element.closest('td');
                                    if (!cell) return 'no cell';
                                    const style = getComputedStyle(cell);
                                    return `${style.position} ${style.backgroundColor}`;
                                }),
                            {message: `${what}: the name cell is pinned, or paints the row's tint a second time`},
                        )
                        .toBe('static rgba(0, 0, 0, 0)');
                }

                // 3. The marks: a circle before the portfolio, a diamond before the benchmark, each in a
                //    colour of its own and with no text. Red: no mark, or one shape for both. Read in one
                //    pass over every mark in the table, so a missing one is an absence in the list.
                const marks = await table.locator('[data-role-mark]').evaluateAll((elements) =>
                    elements.map((element) => {
                        const style = getComputedStyle(element);
                        const matrix = /^matrix\(([^,]+), ([^,]+)/.exec(style.transform);
                        const turned = style.rotate === '45deg' || (matrix !== null && Math.abs((Math.atan2(Number(matrix[2]), Number(matrix[1])) * 180) / Math.PI - 45) < 0.5);
                        return {
                            at: `${element.closest('tr')?.getAttribute('data-row-id')}:${element.getAttribute('data-role-mark')}`,
                            round: parseFloat(style.borderTopLeftRadius) >= element.getBoundingClientRect().width / 2,
                            turned,
                            colour: style.backgroundColor,
                            text: element.textContent ?? '',
                            first: element.parentElement?.firstElementChild === element,
                        };
                    }),
                );
                expect
                    .soft(
                        marks.map((mark) => mark.at),
                        'one mark before each reference, and none before a holding',
                    )
                    .toEqual(['ref-portfolio:portfolio', `ref-${benchmarkId}:benchmark`]);
                const portfolioMark = marks.find((mark) => mark.at.endsWith(':portfolio'));
                const benchmarkMark = marks.find((mark) => mark.at.endsWith(':benchmark'));
                expect.soft({round: portfolioMark?.round, turned: portfolioMark?.turned}, "the portfolio's mark is not a circle").toEqual({round: true, turned: false});
                expect.soft({round: benchmarkMark?.round, turned: benchmarkMark?.turned}, "the benchmark's mark is not a square turned on its corner").toEqual({round: false, turned: true});
                expect.soft([portfolioMark?.colour, benchmarkMark?.colour], 'a mark is transparent').not.toContain('rgba(0, 0, 0, 0)');
                expect.soft(portfolioMark?.colour, 'the two marks share a colour').not.toBe(benchmarkMark?.colour);
                expect.soft([portfolioMark?.text, benchmarkMark?.text], 'a mark carries text: the cell would no longer read as the name alone').toEqual(['', '']);
                expect.soft([portfolioMark?.first, benchmarkMark?.first], 'a mark does not come first in its name cell').toEqual([true, true]);

                // 4. The references' names are written as any holding's. Red: they stand out again — the
                //    weight and the darker grey review 4 took away («i nomi più intensi»).
                const writing = (name: Locator) =>
                    name.evaluate((element) => {
                        const text = element.lastElementChild;
                        if (!text) return null;
                        const style = getComputedStyle(text);
                        return {colour: style.color, weight: style.fontWeight};
                    });
                const ordinary = await writing(names.holding);
                expect(ordinary, "premise: the holding's name is drawn").not.toBeNull();
                expect.soft(await writing(names.portfolio), "the portfolio's name is written apart from the holdings'").toEqual(ordinary);
                expect.soft(await writing(names.benchmark), "the benchmark's name is written apart from the holdings'").toEqual(ordinary);
            } finally {
                await clearRiskBenchmark(page);
            }
        });

        test("a selected row is the table's green, lighter, over a reference's tint too", async ({page}) => {
            await installRiskMocks(page);
            const panel = await openDashboardRisk(page);
            const holdingRow = l3Table(panel).locator('tbody tr[data-row-id="1"]');
            await expect(holdingRow).toHaveAttribute('data-selected', 'false', {timeout: 10_000});
            await expectLightTheme(page);

            // A click on a figure — a measured one, which sits in no tooltip — selects the row.
            await holdingRow.getByTestId('risk-l3-row-volatility').click();
            await expect(holdingRow).toHaveAttribute('data-selected', 'true');
            await page.mouse.move(0, 0);
            // Every table selects with the light role `--lf-selected` since T's lot «le tabelle» (16/10): the
            // focus green at 12%, lighter than DataTable's old green, as review 4 asked. Compared with the role
            // as the page resolves it, never with a hex. Red: the L3 row lost the selection role.
            const selectionColour = await roleBackground(page, '--lf-selected');
            await expect.soft(holdingRow, 'the selected row is not the lighter green').toHaveCSS('background-color', selectionColour);

            // The selection shows over a reference's tint as well: the same role, in the tint's place.
            const portfolioRow = l3PortfolioRow(panel);
            await l3PortfolioCell(panel, 'volatility').click();
            await expect(portfolioRow).toHaveAttribute('data-selected', 'true');
            await expect(holdingRow).toHaveAttribute('data-selected', 'false');
            await page.mouse.move(0, 0);
            await expect.soft(portfolioRow, "the selected portfolio row keeps its tint instead of the selection's green").toHaveCSS('background-color', selectionColour);
        });

        /**
         * The developer's situation in review 4 was a table wider than its box: under an `auto` layout
         * every column then sits at its minimum, and a drag wrote a width the column ignored. At 1280 px
         * this stub's table has room to spare, and a table with room to spare stretches its columns —
         * which moves a dragged column under either layout. So the page is narrowed to 1024 px, where
         * the box is narrower than the columns' own widths, and that premise is checked, not assumed,
         * before the drags it is for. The layout and the titles are read first: they do not depend on it,
         * since a title is checked both as drawn and at its column's own width.
         */
        test("its figure columns are the reader's to size: laid out fixed, every title inside its column, a drag widens one, and no drag cuts its title", async ({page}) => {
            await page.setViewportSize({width: 1024, height: 768});
            try {
                const {panel} = await openWithUnheldBenchmark(page);
                const table = l3Table(panel);
                for (const column of L3_FIGURE_COLUMNS) await expect(table.getByTestId(`dt-header-${column}`)).toBeVisible();

                const weight = table.getByTestId('dt-header-weight');
                const drawnWidth = () => weight.evaluate((cell) => cell.getBoundingClientRect().width);
                const atRest = await drawnWidth();

                // 1. Laid out fixed, the only layout in which a dragged width holds. Red: `auto`.
                await expect.soft(table.locator('table'), "L3's table is not laid out fixed: under auto a drag writes a width the column ignores").toHaveCSS('table-layout', 'fixed');

                // 2. Every title inside its column, as drawn and at the column's own width. Red: a column
                //    opened narrower than its title in the reader's language (`headerWidth`).
                await expect.soft.poll(() => cutTitles(table, L3_FIGURE_COLUMNS), {message: 'a figure title does not fit its column'}).toEqual([]);

                // The premise of the drags: the developer's situation, a box narrower than the columns' own widths.
                const premise = await table.evaluate((root) => {
                    const element = root.querySelector('table');
                    const box = element?.parentElement;
                    const own = [...root.querySelectorAll<HTMLElement>('thead th[data-testid^="dt-header-"]')].reduce((sum, cell) => sum + parseFloat(cell.style.width), 0);
                    return {box: box?.clientWidth ?? null, own};
                });
                expect(premise.box !== null && premise.own > premise.box, `premise: the columns' own widths (${premise.own} px) must be wider than the table's box (${premise.box} px) — the developer's situation`).toBe(true);

                // 3. A drag on a figure column's edge widens it — by about as much as the pointer moved.
                await dragColumnEdge(page, weight, 60);
                await expect.soft.poll(drawnWidth, {message: "a drag on the weight column's edge did not widen it"}).toBeGreaterThan(atRest + 45);

                // 4. Dragged far narrower, it stops at its title: back where it opened, the title whole.
                //    Red: DataTable's floor of 50 px, below the title.
                await dragColumnEdge(page, weight, -500);
                await expect.soft.poll(drawnWidth, {message: 'dragged far narrower, the weight column did not stop where it opened, at its title'}).toBeGreaterThanOrEqual(atRest - 0.5);
                await expect.soft.poll(() => cutTitles(table, ['weight']), {message: 'a drag cut the weight title'}).toEqual([]);
            } finally {
                await clearRiskBenchmark(page);
            }
        });

        test("the return's title is the short name, and resting on it opens the full name first", async ({page}) => {
            await installRiskMocks(page);
            const panel = await openDashboardRisk(page);
            const title = l3Table(panel).getByTestId('dt-sort-expectedReturn');
            await expect(title).toBeVisible({timeout: 10_000});

            // As written, before the header's style writes it in capitals: the text, not its rendering.
            await expect(title, "the return's title is not the short name (review 4: «va accorciato»)").toHaveText(await catalogueSentence(page, 'risk.levels.l3.table.expectedReturnShort'));

            // The tooltip opens after its own hover delay, and only if the title is still under the pointer
            // when the delay ends: `hoverUntilHelpOpens` rests on the title again until the help is open,
            // within a deadline.
            const help = await hoverUntilHelpOpens(page, title, "resting on the return's title must open its help");
            const fullName = await catalogueSentence(page, 'risk.assetSet.levels.l3.expectedReturn');
            await expect.poll(() => help.evaluate((element) => (element.textContent ?? '').split('\n')[0].trim()), {message: "the help does not open with the return's full name, on a line of its own"}).toBe(fullName);
        });

        /**
         * Risk's k6, as the developer approved it on his own data (06/10/2026): with a benchmark in force,
         * every holding shows its own beta and correlation against it, measured in the comparison's request
         * (`comparison.items`). The stub lists holding 1 and leaves holding 2 off (`holdingRelatives`), as the
         * backend leaves off a holding it could not measure — whose dash must explain itself, and not read as
         * a figure nobody calculated.
         *
         * Each cell is read inside its own row. The figures are formatted numbers, which no locale
         * translates; the dash's sentence is read from the catalogue in the language the page is drawn in.
         */
        test("each holding's beta and correlation are its own, from the comparison, and a holding it could not measure explains its dash", async ({page}) => {
            try {
                const {panel} = await openWithUnheldBenchmark(page, {holdingRelatives: true});
                const table = l3Table(panel);
                const listed = table.locator('tbody tr[data-row-id="1"]');
                const leftOut = table.locator('tbody tr[data-row-id="2"]');

                // Barrier: the comparison answered, and was read — the portfolio's beta is its own top-level one.
                await expect(l3PortfolioCell(panel, 'beta')).toHaveText('0.91', {timeout: 15_000});

                // Holding 1 is on the list: its own figures, measured. Red: the plain dash of an answer from before k6.
                for (const [column, figure] of [
                    ['beta', '1.07'],
                    ['correlation', '0.74'],
                ] as const) {
                    const cell = listed.getByTestId(`risk-l3-row-${column}`);
                    await expect(cell, `holding 1's ${column} is not its own item's figure`).toHaveText(figure);
                    await expect(cell, `holding 1's ${column} is not a measured figure`).toHaveAttribute('data-measured', 'true');
                }

                // Holding 2 is not: measured and not measurable — the dash that explains itself, never the plain one.
                for (const column of ['beta', 'correlation'] as const) {
                    const cell = leftOut.getByTestId(`risk-l3-row-${column}`);
                    await expect(cell, `holding 2's ${column}`).toHaveText('\u2014');
                    await expect(cell, `holding 2's ${column}`).toHaveAttribute('data-measured', 'false');
                    await expect(cell, `holding 2's ${column} reads as never calculated, not as measured and blank`).not.toHaveAttribute('data-calculated');
                }

                // A clean slate: the pointer rests on a figure, which has no help to open, so the help that
                // opens next is the dash's. The Tooltip opens after its own hover delay, and only if the dash
                // is still under the pointer when the delay ends: `hoverUntilHelpOpens` rests on the dash again
                // until the help is open, within a deadline — nothing here waits on a clock.
                await listed.getByTestId('risk-l3-row-beta').hover();
                const help = page.getByTestId('tooltip-content');
                await expect(help, 'a help is still open with the pointer resting on a measured figure').toHaveCount(0);
                await hoverUntilHelpOpens(page, leftOut.getByTestId('risk-l3-row-beta'), 'resting on the dash of a holding the comparison could not measure must open its help');
                await expect(help, 'resting on the dash of a holding the comparison could not measure must open its explanation').toHaveText(await catalogueSentence(page, 'risk.assetSet.levels.blankNote'));
            } finally {
                await clearRiskBenchmark(page);
            }
        });

        /**
         * The benchmark's Sharpe and Sortino are measured at the rates the page applies to the portfolio's
         * (06/10/2026): the `comparison` request carries the risk-free rate and a zero target beside the
         * benchmark's id — the pair `historical_kpi` sends — or the benchmark's row would be rated on another
         * footing than the portfolio's above it.
         *
         * The page states its rate on the wire and nowhere else: `RiskLevelsPanel` seeds every KPI with
         * `appliedRiskFreePercent / 100` and draws no control to move it. So the oracle is the page's own KPI
         * of the same wave, read off the same capture, and the claim is that the comparison asks at that rate.
         */
        test('the comparison is asked at the rates the page applies: its risk-free rate, and the same threshold (RN-21), beside the benchmark', async ({page}) => {
            try {
                // The Dashboard's scope, every broker the user owns (R2/N): read before the page loads and once
                // it has settled (`ownedBrokerIds`).
                const owned = [await ownedBrokerIds(page)];
                const {benchmarkId, requests} = await openWithUnheldBenchmark(page);
                owned.push(await ownedBrokerIds(page));

                // The page's applied rate, as it puts it on the wire: the current composition's KPI, the wave
                // the comparison is asked in.
                const kpis = portfolioAnalytics(requests, 'current_composition').filter((analytic) => analytic.analytic_code === 'historical_kpi');
                expect(kpis.length, 'premise: the current composition wave asked for its KPI').toBeGreaterThan(0);
                const appliedRate = kpis[0].parameters?.risk_free_annual_rate;
                expect(typeof appliedRate === 'number' && Number.isFinite(appliedRate), `premise: the KPI carries the applied risk-free rate as a number, read ${JSON.stringify(appliedRate)}`).toBe(true);
                for (const kpi of kpis) expect(kpi.parameters, 'premise: the wave asks every KPI at one rate, its threshold the same').toEqual({risk_free_annual_rate: appliedRate, target_annual_return: appliedRate});

                // The claim. Barrier first: the benchmark's row is drawn (`openWithUnheldBenchmark`), so its
                // comparison was asked and recorded. Only the chosen benchmark's: the yearly bars (CF-6c) ask the other
                // benchmarks too, without a rate — no bar reads it.
                const comparisons = requests.filter((request) => portfolioOver(request, owned)).flatMap((request) => request.analytics.filter((analytic) => analytic.analytic_code === 'comparison' && Number(analytic.parameters?.comparison_asset_id) === benchmarkId));
                expect(comparisons.length, `barrier: the Dashboard's comparison is in the capture, asked over every broker the user owns (${readingsText(owned)})`).toBeGreaterThan(0);
                for (const comparison of comparisons) {
                    expect(comparison.parameters, 'the comparison is not asked at the rates the page applies, beside its benchmark').toEqual({comparison_asset_id: benchmarkId, risk_free_annual_rate: appliedRate, target_annual_return: appliedRate});
                }
            } finally {
                await clearRiskBenchmark(page);
            }
        });
    });

    /**
     * D378 on the Dashboard's L3 (the developer's decisions of 06/10/2026): the benchmark picker asks the
     * engine which benchmarks can be measured over the page's period, in the page's currency
     * (`POST /risk/eligibility`), and L3 measures only a benchmark the engine admits.
     *
     *  1. One picker on every page: a benchmark the engine rules out for the period is listed apart,
     *     read-only, with the engine's reasons.
     *  2. A stored choice the engine rules out is `blocked` — «Non lo prova: la riga del benchmark sparisce,
     *     e il motivo lo dice solo il selettore». It stays the choice: in the trigger, and in the read-only
     *     section, marked current.
     *  3. With a period, a stored choice is `pending` until its verdict for the page's period and currency
     *     is in, and again after the period moves: no page asks a comparison it would then have to drop.
     *  4. A failed question locks nothing: the choice is `set`, and measured.
     *
     * The verdicts are this block's, through the stub's engine (`installRiskMocks`), never the lane's. Every
     * question is kept with when it was asked and answered, on the clock of the risk queries' log
     * (`eligibilityCalls`), so "measured only after the verdict" is one ordering read off one log. The
     * decision is read off the picker's root (`-control`: `data-benchmark-state`, `data-eligibility`,
     * `data-benchmark-id`) and off L3's wrapper; a reason off `data-reasons`, never off its sentence.
     *
     * The benchmark is one nobody holds in the stub (`unheldBenchmarkId`), stored before the page loads and
     * taken out in `finally`: measured, it is a row of its own, `ref-<id>`, so "its row" is a fact about this
     * benchmark alone. Every absence of a comparison is read after the barriers that make it one — the
     * question at the engine or its verdict in, the base wave landed, L3's table drawn from it — never after
     * a sleep.
     */
    test.describe("D378: the Dashboard's L3 measures its benchmark only once the engine admits it for the period", () => {
        type EligibilityCall = NonNullable<RiskMockOptions['eligibilityCalls']>[number];
        type EligibilityVerdict = NonNullable<RiskMockOptions['eligibilityVerdicts']>[number];

        /** Ruled out for the period: fewer quotes in it than the engine needs — the lane's own verdict of 06/10/2026. */
        const TOO_FEW_QUOTES: EligibilityVerdict = {level: 'ineligible', reasons: ['too_few_quotes']};

        /** The picker's root, which publishes the decision. */
        function pickerRoot(panel: Locator): Locator {
            return panel.getByTestId('risk-l3-benchmark-select-control');
        }

        /** The benchmark's own row in L3's table: added, `ref-<id>`, since nobody holds it. */
        function benchmarkRow(panel: Locator, assetId: number): Locator {
            return l3Table(panel).locator(`tbody tr[data-row-id="ref-${assetId}"]`);
        }

        /** The Dashboard's comparisons against `assetId` — asked over one of the `owned` readings, every broker the user owns — each with its index in the log: the clock the questions are stamped on. */
        function comparisonsAgainst(requests: readonly RiskRequest[], owned: BrokerSets, assetId: number): Array<{at: number; request: RiskRequest}> {
            return requests.flatMap((request, at) => (portfolioOver(request, owned) && request.analytics.some((analytic) => analytic.analytic_code === 'comparison' && Number(analytic.parameters?.comparison_asset_id) === assetId) ? [{at, request}] : []));
        }

        /** The questions about `assetId` that were answered, in the order they were asked. */
        function answeredAbout(calls: readonly EligibilityCall[], assetId: number): EligibilityCall[] {
            return calls.filter((call) => call.answeredAt !== null && call.assetIds.includes(assetId));
        }

        /** The answered questions about `assetId` over a window other than the one starting on `firstStart`, among those asked after the first `askedBefore`. */
        function newWindowVerdicts(calls: readonly EligibilityCall[], askedBefore: number, assetId: number, firstStart: string): EligibilityCall[] {
            return answeredAbout(calls.slice(askedBefore), assetId).filter((call) => call.dateRange.start !== firstStart);
        }

        /**
         * Stores `benchmarkId` before the page loads and opens the Dashboard's Risk tab over the stub's
         * `options`. Ends on the base wave landed, and claims nothing about the benchmark: what it became is
         * each test's question.
         *
         * Hands back `owned`, the scope the Dashboard asks its risk over (`ownedBrokerIds`, read before the
         * page loads and once it has settled), checked on the base wave itself: every absence of a comparison
         * below is read through that scope, and one that matched no request at all would make each of them
         * true for nothing.
         */
        async function openWithStoredBenchmark(page: Page, benchmarkId: number, options: RiskMockOptions): Promise<{panel: Locator; requests: RiskRequest[]; owned: number[][]}> {
            const requests = await installRiskMocks(page, options);
            await seedRiskBenchmark(page, benchmarkId);
            const owned = [await ownedBrokerIds(page)];
            const panel = await openDashboardRisk(page);
            owned.push(await ownedBrokerIds(page));
            const asked = [...new Set(requests.map((request) => JSON.stringify(request.scope)))].join(' ');
            expect(
                requests.some((request) => portfolioOver(request, owned)),
                `premise: the Dashboard's base wave is asked over every broker the user owns (${readingsText(owned)}); asked: ${asked}`,
            ).toBe(true);
            return {panel, requests, owned};
        }

        /**
         * The presence every absence of a comparison is read against: the base wave has landed, and L3 drew its
         * table from it — the portfolio's row and the stub's two holdings. A comparison the page meant to ask on
         * the way is in the log by then.
         */
        async function expectBaseTable(panel: Locator): Promise<void> {
            await expect(panel).toHaveAttribute('data-busy', 'false');
            await expect(l3PortfolioRow(panel)).toBeVisible({timeout: 10_000});
            for (const assetId of STUB_HOLDINGS) await expect(l3Table(panel).locator(`tbody tr[data-row-id="${assetId}"]`)).toBeVisible();
        }

        /**
         * The reader's situation before the period moves: the stored benchmark measured over the first window,
         * its row drawn. Hands back that window's start, read off the comparison that drew the row, beside what
         * `openWithStoredBenchmark` hands back. Claims nothing about eligibility, so the code before D378 gets
         * this far too, and its red is a D378 one.
         */
        async function measuredOverFirstWindow(page: Page, benchmarkId: number, options: RiskMockOptions): Promise<{panel: Locator; requests: RiskRequest[]; owned: number[][]; firstStart: string}> {
            const {panel, requests, owned} = await openWithStoredBenchmark(page, benchmarkId, options);
            await expect(benchmarkRow(panel, benchmarkId), 'premise: the stored benchmark is measured over the first window, its row drawn').toBeVisible({timeout: 15_000});
            const first = comparisonsAgainst(requests, owned, benchmarkId);
            expect(first.length, 'premise: the row was drawn from a comparison against the stored benchmark').toBeGreaterThan(0);
            return {panel, requests, owned, firstStart: first[first.length - 1].request.date_range.start};
        }

        /**
         * Moves the Dashboard's period from the 3-month default to one year, through the preset a reader clicks,
         * `data-active` read on both sides so a click that moved nothing fails here — the pattern of «a benchmark
         * in force is re-measured when the period moves».
         */
        async function moveToOneYear(page: Page): Promise<void> {
            const oneYear = page.getByTestId('date-preset-1y');
            await expect(oneYear).toHaveAttribute('data-active', 'false');
            await oneYear.click();
            await expect(oneYear).toHaveAttribute('data-active', 'true');
        }

        test('a stored benchmark the engine rules out is blocked: no comparison, no row, and only the picker says why', async ({page}) => {
            const benchmarkId = await unheldBenchmarkId(page);
            const name = (await assetDisplayNames(page)).get(benchmarkId) ?? '';
            expect(name, 'premise: the stored benchmark has a name its trigger can be read by').not.toBe('');
            const calls: EligibilityCall[] = [];
            try {
                const {panel, requests, owned} = await openWithStoredBenchmark(page, benchmarkId, {eligibilityVerdicts: {[benchmarkId]: TOO_FEW_QUOTES}, eligibilityCalls: calls});
                const root = pickerRoot(panel);

                // The decision. `ready` first: `blocked` is a verdict, and read before one it would be about a question still in flight.
                await expect(root, "D378: the picker never had the engine's verdict on the page's period").toHaveAttribute('data-eligibility', 'ready', {timeout: 10_000});
                await expect(root, 'D378: a stored benchmark the engine rules out for the period is not blocked').toHaveAttribute('data-benchmark-state', 'blocked');
                await expect(root, 'D378: the blocked benchmark is no longer the choice').toHaveAttribute('data-benchmark-id', String(benchmarkId));
                await expect(panel.getByTestId('risk-l3-benchmark'), "L3's wrapper does not republish the picker's decision").toHaveAttribute('data-benchmark-state', 'blocked');
                expect(answeredAbout(calls, benchmarkId), 'premise: the engine was asked about the stored benchmark, and answered').not.toEqual([]);

                // Not tried. Barriers: the verdict above, and the base wave landed with L3's table drawn from it.
                await expectBaseTable(panel);
                expect(comparisonsAgainst(requests, owned, benchmarkId), 'D378: a comparison was asked against a benchmark the engine rules out').toEqual([]);
                await expect(benchmarkRow(panel, benchmarkId), "D378: the blocked benchmark's row is drawn").toHaveCount(0);

                // Kept as the choice: in the trigger, by its name — data, not a translation…
                const picker = panel.getByTestId('risk-l3-benchmark-select');
                await expect(picker.getByTestId('risk-l3-benchmark-select-trigger'), 'D378: the trigger dropped the blocked choice').toContainText(name);
                // …and in the section apart: read-only, marked current, the engine's reason as its code.
                await openBenchmarkPicker(panel);
                const section = picker.getByTestId('risk-l3-benchmark-select-blocked');
                await expect(section, 'D378: the picker lists nothing apart').toBeVisible();
                await expect(section).toHaveAttribute('role', 'group');
                const option = section.getByTestId(`search-select-option-${benchmarkId}`);
                await expect(option, 'D378: the blocked benchmark is not in the section apart').toBeVisible();
                await expect(option, 'the blocked benchmark can be chosen').toBeDisabled();
                await expect(option).toHaveAttribute('aria-disabled', 'true');
                await expect(option).toHaveAttribute('data-level', 'ineligible');
                await expect(option, "the section does not carry the engine's reason").toHaveAttribute('data-reasons', /(?:^|\s)too_few_quotes(?:\s|$)/);
                await expect(option, 'the blocked benchmark is not marked as the current choice').toHaveAttribute('aria-selected', 'true');

                // Still never tried, for as long as the picker was read.
                expect(comparisonsAgainst(requests, owned, benchmarkId), 'D378: a comparison was asked against a benchmark the engine rules out').toEqual([]);
            } finally {
                await clearRiskBenchmark(page);
            }
        });

        test('a stored benchmark is pending while its verdict is held, then measured exactly once, after the verdict admits it', async ({page}) => {
            const benchmarkId = await unheldBenchmarkId(page);
            const calls: EligibilityCall[] = [];
            let release: () => void = () => undefined;
            const verdictHeld = new Promise<void>((resolve) => {
                release = () => resolve();
            });
            try {
                const {panel, requests, owned} = await openWithStoredBenchmark(page, benchmarkId, {eligibilityGate: verdictHeld, eligibilityCalls: calls});
                const root = pickerRoot(panel);

                // Asked, and held: the question about the stored benchmark is at the engine, unanswered.
                await expect(root, 'D378: with a period, the picker is not waiting on the engine').toHaveAttribute('data-eligibility', 'pending', {timeout: 10_000});
                await expect.poll(() => calls.some((call) => call.assetIds.includes(benchmarkId)), {timeout: 10_000, message: 'D378: the picker never asked the engine about the stored benchmark'}).toBe(true);
                expect(answeredAbout(calls, benchmarkId), 'premise: the question is still held').toEqual([]);

                // Pending on its verdict, not on the asset list: the list has confirmed the choice, whose id is in force.
                await expect(root, 'premise: the asset list confirmed the stored choice').toHaveAttribute('data-benchmark-id', String(benchmarkId));
                await expect(root, 'D378: a stored choice whose verdict is not in is not pending').toHaveAttribute('data-benchmark-state', 'pending');
                await expect(panel.getByTestId('risk-l3-benchmark'), "L3's wrapper does not republish the picker's decision").toHaveAttribute('data-benchmark-state', 'pending');

                // Nothing measured meanwhile. Barriers: the question at the engine, and the base wave landed with
                // L3's table drawn from it — a comparison asked on the confirmed choice would be in the log.
                await expectBaseTable(panel);
                expect(comparisonsAgainst(requests, owned, benchmarkId), 'D378: a comparison left while the verdict on its benchmark was held').toEqual([]);
                await expect(benchmarkRow(panel, benchmarkId), "the benchmark's row is drawn before its verdict").toHaveCount(0);

                // The verdict admits it: `set`, then measured — once, and after the answer left.
                release();
                await expect(root, 'D378: the choice the verdict admits did not become set').toHaveAttribute('data-benchmark-state', 'set', {timeout: 10_000});
                await expect(root).toHaveAttribute('data-eligibility', 'ready');
                await expect(benchmarkRow(panel, benchmarkId), "the admitted benchmark's row was not drawn").toBeVisible({timeout: 15_000});
                const [verdict] = answeredAbout(calls, benchmarkId);
                const comparisons = comparisonsAgainst(requests, owned, benchmarkId);
                expect(
                    comparisons.map(({at}) => at),
                    'D378: the admitted benchmark was not measured exactly once',
                ).toHaveLength(1);
                expect(comparisons[0].at >= (verdict?.answeredAt ?? Number.POSITIVE_INFINITY), `D378: the comparison left before the verdict (log index ${comparisons[0].at}, verdict answered at ${verdict?.answeredAt})`).toBe(true);
            } finally {
                release();
                await clearRiskBenchmark(page);
            }
        });

        test('a move of the period asks the engine again, and re-measures the benchmark over the new window only after its verdict', async ({page}) => {
            const benchmarkId = await unheldBenchmarkId(page);
            const calls: EligibilityCall[] = [];
            try {
                const {panel, requests, owned, firstStart} = await measuredOverFirstWindow(page, benchmarkId, {eligibilityCalls: calls});
                const askedBefore = calls.length;
                const loggedBefore = requests.length;

                await moveToOneYear(page);

                // A new question, about the new window, answered.
                await expect.poll(() => newWindowVerdicts(calls, askedBefore, benchmarkId, firstStart).length, {timeout: 10_000, message: 'D378: the period moved and the picker did not ask the engine about the new window'}).toBeGreaterThan(0);
                const [verdict] = newWindowVerdicts(calls, askedBefore, benchmarkId, firstStart);

                // Re-measured over the new window — and only once that verdict had left.
                const remeasured = () => comparisonsAgainst(requests, owned, benchmarkId).filter(({at}) => at >= loggedBefore);
                await expect.poll(() => remeasured().length, {timeout: 15_000, message: 'the benchmark was not re-measured after the period moved'}).toBeGreaterThan(0);
                for (const {at, request} of remeasured()) {
                    expect(at >= (verdict.answeredAt ?? Number.POSITIVE_INFINITY), `D378: a comparison left before the verdict on the new window (log index ${at}, verdict answered at ${verdict.answeredAt})`).toBe(true);
                    expect(request.date_range.start, 'the comparison was not asked over the new window').toBe(verdict.dateRange.start);
                }

                // The reader's half: the row is back, over a choice still in force.
                await expect(benchmarkRow(panel, benchmarkId), "the benchmark's row did not come back over the new window").toBeVisible({timeout: 15_000});
                await expect(pickerRoot(panel)).toHaveAttribute('data-benchmark-state', 'set');
            } finally {
                await clearRiskBenchmark(page);
            }
        });

        test('a move of the period to a window the engine rules the benchmark out of blocks it: its row goes, and nothing is measured over that window', async ({page}) => {
            const benchmarkId = await unheldBenchmarkId(page);
            const calls: EligibilityCall[] = [];
            const verdicts: Record<number, EligibilityVerdict> = {};
            try {
                const {panel, requests, owned, firstStart} = await measuredOverFirstWindow(page, benchmarkId, {eligibilityCalls: calls, eligibilityVerdicts: verdicts});
                const askedBefore = calls.length;
                const loggedBefore = requests.length;

                // From here the engine rules the benchmark out. The first window's verdict was given already — the
                // row above stands on it — so only the new window's question reads this.
                verdicts[benchmarkId] = TOO_FEW_QUOTES;
                await moveToOneYear(page);

                await expect.poll(() => newWindowVerdicts(calls, askedBefore, benchmarkId, firstStart).length, {timeout: 10_000, message: 'D378: the period moved and the picker did not ask the engine about the new window'}).toBeGreaterThan(0);
                const [verdict] = newWindowVerdicts(calls, askedBefore, benchmarkId, firstStart);
                const root = pickerRoot(panel);
                await expect(root, "D378: the picker does not hold the new window's verdict").toHaveAttribute('data-eligibility', 'ready');
                await expect(root, 'D378: a benchmark the engine rules out over the new window is not blocked').toHaveAttribute('data-benchmark-state', 'blocked');
                await expect(panel.getByTestId('risk-l3-benchmark'), "L3's wrapper does not republish the picker's decision").toHaveAttribute('data-benchmark-state', 'blocked');
                await expect(benchmarkRow(panel, benchmarkId), "D378: the benchmark's row outlived the verdict that rules it out").toHaveCount(0);

                // Nothing measured over the new window. Barriers: the verdict above, and the new window's base wave
                // asked and landed — the page's Refresh is idle again: it waits for the panel's base wave, the panel
                // having no Refresh of its own (Y11, decision 48) — with L3's table drawn from it.
                const newWave = () =>
                    new Set(
                        requests
                            .slice(loggedBefore)
                            .filter((request) => portfolioOver(request, owned) && request.date_range.start === verdict.dateRange.start && !request.analytics.some((analytic) => analytic.analytic_code === 'comparison'))
                            .map((request) => request.mode),
                    );
                await expect.poll(newWave, {timeout: 10_000, message: "premise: the new window's base wave was never asked"}).toEqual(new Set(['historical', 'current_composition']));
                await expect(page.getByTestId('sync-button'), "premise: the new window's base wave never landed").toHaveAttribute('data-busy', 'false', {timeout: 20_000});
                await expectBaseTable(panel);
                expect(
                    comparisonsAgainst(requests, owned, benchmarkId).filter(({at}) => at >= loggedBefore),
                    'D378: a comparison was asked against a benchmark the engine rules out over the new window',
                ).toEqual([]);
            } finally {
                await clearRiskBenchmark(page);
            }
        });

        test('a failed question locks nothing: the stored benchmark is measured, and the picker lists nothing apart', async ({page}) => {
            const benchmarkId = await unheldBenchmarkId(page);
            const calls: EligibilityCall[] = [];
            try {
                const {panel, requests, owned} = await openWithStoredBenchmark(page, benchmarkId, {eligibilityFails: true, eligibilityCalls: calls});
                const root = pickerRoot(panel);

                await expect(root, 'D378: a failed question does not read failed on the picker').toHaveAttribute('data-eligibility', 'failed', {timeout: 10_000});
                expect(answeredAbout(calls, benchmarkId), 'premise: the engine was asked about the stored benchmark, and failed').not.toEqual([]);
                await expect(root, 'D378: a failed question locked the stored choice').toHaveAttribute('data-benchmark-state', 'set');
                await expect(root).toHaveAttribute('data-benchmark-id', String(benchmarkId));

                // Measured as if nothing had been asked: the comparison leaves, and the row is drawn.
                await expect.poll(() => comparisonsAgainst(requests, owned, benchmarkId).length, {timeout: 15_000, message: 'D378: the benchmark was not measured after a failed question'}).toBeGreaterThan(0);
                await expect(benchmarkRow(panel, benchmarkId), "the benchmark's row is not drawn after a failed question").toBeVisible({timeout: 15_000});

                // Everything selectable. The choice's own option, on offer and current, is the presence the two
                // absences are read against: nothing listed apart, no option disabled.
                const picker = await openBenchmarkPicker(panel);
                const option = picker.getByTestId(`search-select-option-${benchmarkId}`);
                await expect(option, 'the stored benchmark is not on offer after a failed question').toBeVisible();
                await expect(option).toBeEnabled();
                await expect(option).toHaveAttribute('aria-selected', 'true');
                await expect(picker.getByTestId('risk-l3-benchmark-select-blocked'), 'D378: a failed question listed benchmarks apart').toHaveCount(0);
                await expect(picker.locator('[data-testid^="search-select-option-"][aria-disabled="true"]'), 'D378: a failed question left an option disabled').toHaveCount(0);
            } finally {
                await clearRiskBenchmark(page);
            }
        });
    });

    /**
     * L2's uncovered card is read whole: its caption wraps instead of being cut, stops at
     * two lines, and carries no native tooltip (developer's decision of 05/10/2026).
     *
     * The caption was one line clipped with an ellipsis, the rest left to a `title` — a
     * hover a reader has no reason to try and a touch screen never offers. It now says what
     * the number is made of, with shares, so a cut would land on the very figures it was
     * changed to show.
     *
     * Layout is the subject, so it is measured on the page: jsdom has none. The stub opts
     * into two things. `excludedWeight: 0.004` puts L2 in its wordiest case, cash beside
     * unpriced holdings, both with their shares (4.6 % and 0.4 % of the stub's 0.05).
     * `concentration` gives L2 the two cards a real answer gives it: without them the
     * uncovered card is alone in an `auto-fit` grid and spans the whole level, some 900 px
     * here, where no caption is cut and the first two checks below would pass on width
     * alone. With them it is a third of the row — some 300 px here, near the grid's 17rem
     * floor — where the old caption, one fixed sentence (54 characters in English, more in
     * the other three catalogues) on one clipped line, overflowed its box: the red this
     * test had before the code landed was the first check's.
     *
     * With today's sentences the stub's caption fits that card on one line, so the first two
     * checks hold even for a caption forced back onto one clipped line, or wrapped with no
     * bound: there is no overflow for the first to find, and no third line for the second.
     * The fourth check reads the caption's computed style, which declares the wrap and the
     * two-line bound whatever the sentence's length.
     *
     * Nothing reads the sentence, which is translated. What is read is the caption's box,
     * its computed style, and one attribute.
     */
    test('L2 wraps the uncovered caption within its card instead of cutting it, and drops the native tooltip', async ({page}) => {
        await installRiskMocks(page, {excludedWeight: 0.004, concentration: true});
        const panel = await openDashboardRisk(page);

        // Barriers: the card is on screen and its number is the stub's whole residual, so
        // what is measured below is this stub's caption on a card that finished drawing.
        const level2 = panel.getByTestId('risk-level-2');
        const card = level2.getByTestId('risk-l2-card-uncovered');
        await expect(card).toBeVisible({timeout: 10_000});
        await expect(level2.getByTestId('risk-l2-uncovered')).toHaveAttribute('data-uncovered', '0.05');

        // The width barrier: the two concentration cards are drawn, and the three share one
        // row, so the uncovered card is a third of the level. Read in one evaluation, so a
        // block above still settling moves the three cards together and never between two
        // reads. Red here, with the barriers above green: the stub's pair no longer reaches L2,
        // or the grid gives this card a row of its own — wide enough for the checks below to
        // pass on width alone.
        const rowCards = ['risk-l2-card-effective-assets', 'risk-l2-card-diversification-ratio', 'risk-l2-card-uncovered'];
        for (const testId of rowCards) await expect(level2.getByTestId(testId)).toBeVisible();
        const tops = await level2.evaluate((section, testIds) => testIds.map((testId) => section.querySelector(`[data-testid="${testId}"]`)?.getBoundingClientRect().top ?? null), rowCards);
        expect(tops, 'an L2 card has no box although it is visible').not.toContain(null);
        expect(new Set(tops.map((top) => Math.round(top ?? 0))).size, `L2's three cards do not share one row (tops: ${tops.join(', ')}): the uncovered card is wider than the width this test measures at`).toBe(1);

        // The caption rendered a sentence: an empty node would satisfy every check below.
        const caption = card.getByTestId('risk-l2-card-uncovered-caption');
        await expect(caption).toBeVisible();
        await expect(caption).not.toBeEmpty();

        // 1. Not cut. `scrollWidth` is the width the text asks for, `clientWidth` the width the
        //    card gives it, and a line clipped with an ellipsis asks for more than it is given.
        //    Polled as the overflow in pixels, so a red says by how much. Red: the caption is cut
        //    — `truncate` or any other clip — and the end of the sentence, where the shares are,
        //    is not on screen.
        await expect.poll(() => caption.evaluate((element) => element.scrollWidth - element.clientWidth), {message: 'the uncovered caption is cut: its sentence is wider than the card and does not wrap'}).toBeLessThanOrEqual(1);

        // 2. At most two lines. Wrapping is half the decision; the other half is the bound that
        //    keeps the card in line with its row. Polled as the height beyond two lines, in
        //    pixels. A `normal` line height resolves to no length that can be read back:
        //    browsers draw it at about 1.2 × the font size, so that is what it is measured as.
        //    Red: the caption runs to a third line — it wraps, but nothing clamps it.
        await expect
            .poll(
                () =>
                    caption.evaluate((element) => {
                        const style = getComputedStyle(element);
                        const lineHeight = style.lineHeight === 'normal' ? parseFloat(style.fontSize) * 1.2 : parseFloat(style.lineHeight);
                        return element.getBoundingClientRect().height - 2 * lineHeight;
                    }),
                {message: 'the uncovered caption runs past two lines'},
            )
            .toBeLessThanOrEqual(1);

        // 3. No native tooltip. The whole sentence is on the card, so a `title` would only repeat
        //    it in the browser's own box. Red: the caption still carries one.
        await expect(caption, 'the uncovered caption still carries a native title').not.toHaveAttribute('title');

        // 4. Declared to wrap, and to stop at two lines. Today's sentence fits this card on one
        //    line, so checks 1 and 2 also pass for a caption held on one clipped line, or wrapped
        //    with no bound; the computed style says both whatever the sentence's length. Read
        //    once, not polled: the class is static, and the width barrier above already needed
        //    the stylesheet that carries it. Red on `white-space`: the caption is held on one
        //    line, the way `truncate` holds it. Red on the clamp: nothing stops it at two lines.
        const captionStyle = await caption.evaluate((element) => {
            const style = getComputedStyle(element);
            return {whiteSpace: style.whiteSpace, lineClamp: style.getPropertyValue('-webkit-line-clamp') || style.webkitLineClamp};
        });
        expect(captionStyle.whiteSpace, 'the uncovered caption is held on one line: its style does not let it wrap').not.toBe('nowrap');
        expect(captionStyle.lineClamp, 'the uncovered caption has no two-line clamp: a longer sentence would run past two lines').toBe('2');
    });

    /**
     * F-7 (testlist 1.3): on a narrow screen the rows of «Sono diversificato come credo?» stack — the name above, then the bar,
     * then the weight and the contribution — and no row leaves the screen. Wide, they stay as they were: name, bar and
     * figure on one line. The switch follows the room the row has (a container query), so it is read on boxes, not on a width.
     */
    test('F-7: an L2 row stacks on a phone and no row leaves the screen; wide, it stays on one line', async ({page}) => {
        await installRiskMocks(page, {concentration: true});
        const panel = await openDashboardRisk(page);
        const level2 = panel.getByTestId('risk-level-2');
        const rows = level2.locator('[data-testid^="risk-l2-divergence-bar-"]');
        await expect(rows.first(), 'the stub draws no L2 row').toBeVisible({timeout: 10_000});

        /** The three boxes of the first row, read together: the name cell, the bar's track and the figures line. */
        const geometry = () =>
            level2.evaluate((section) => {
                const bar = section.querySelector<HTMLElement>('[data-testid^="risk-l2-divergence-bar-"]');
                const item = bar?.closest('li');
                if (!bar || !item) return null;
                const id = bar.getAttribute('data-testid')!.replace('risk-l2-divergence-bar-', '');
                const label = bar.querySelector<HTMLElement>('[title]');
                const track = bar.querySelector<HTMLElement>('.rounded-l-full')?.parentElement?.parentElement;
                const figures = section.querySelector<HTMLElement>(`[data-testid="risk-l2-figures-${id}"]`);
                if (!label || !track || !figures) return null;
                const top = (element: Element) => Math.round(element.getBoundingClientRect().top);
                const middle = (element: Element) => Math.round(element.getBoundingClientRect().top + element.getBoundingClientRect().height / 2);
                return {
                    labelTop: top(label),
                    labelBottom: Math.round(label.getBoundingClientRect().bottom),
                    trackTop: top(track),
                    trackMiddle: middle(track),
                    figuresTop: top(figures),
                    itemOverflow: item.scrollWidth - item.clientWidth,
                    pageOverflow: document.documentElement.scrollWidth - document.documentElement.clientWidth,
                    itemRight: Math.round(item.getBoundingClientRect().right),
                    viewport: window.innerWidth,
                };
            });

        // Desktop first: one line for the name and the bar, the figures under them.
        const wide = await geometry();
        expect(wide, 'the first L2 row has no name, bar or figures line').not.toBeNull();
        // Beside the name: the bar's middle falls within the name's own line (the cells are centred, so their tops differ).
        expect(wide!.trackMiddle, 'wide, the bar is not beside the name').toBeGreaterThanOrEqual(wide!.labelTop);
        expect(wide!.trackMiddle, 'wide, the bar is not beside the name').toBeLessThanOrEqual(wide!.labelBottom);
        expect(wide!.figuresTop, 'the figures are not under the bar').toBeGreaterThan(wide!.trackTop);

        await page.setViewportSize({width: 375, height: 812});
        await expect
            .poll(
                async () => {
                    const narrow = await geometry();
                    return narrow !== null && narrow.trackTop >= narrow.labelBottom - 1;
                },
                {message: 'at 375 px the bar is not under the name'},
            )
            .toBe(true);
        const narrow = (await geometry())!;
        expect(narrow.figuresTop, 'at 375 px the figures are not under the bar').toBeGreaterThan(narrow.trackTop);
        expect(narrow.itemOverflow, 'an L2 row is wider than its box at 375 px').toBeLessThanOrEqual(1);
        expect(narrow.pageOverflow, 'the page scrolls sideways at 375 px').toBeLessThanOrEqual(1);
        expect(narrow.itemRight, 'a row leaves the screen at 375 px').toBeLessThanOrEqual(narrow.viewport);
    });

    /**
     * D6 (07/11/2026): on a phone, nothing of L2 is cut. Not the cards, not the rows, not the matrix and its two lists: each either fits the
     * width of the screen or scrolls inside its own box (the matrix does, by design, and says so with `data-overflowing`). Measured on
     * boxes at 375 px, level and page: a figure that leaves the screen on the right is cut, wherever it leaves from.
     */
    test('D6: nothing in L2 is cut at 375 px: every part fits the screen or scrolls inside its own box', async ({page}) => {
        await page.setViewportSize({width: 375, height: 812});
        await installRiskMocks(page, {concentration: true});
        const panel = await openDashboardRisk(page);
        const level2 = panel.getByTestId('risk-level-2');
        await expect(level2.getByTestId('risk-correlation-heatmap'), 'the stub draws no matrix').toBeVisible({timeout: 15_000});
        await expect(level2.locator('[data-testid^="risk-l2-divergence-bar-"]').first()).toBeVisible();

        const cut = await level2.evaluate((section) => {
            const viewport = window.innerWidth;
            const offenders: string[] = [];
            /** A part is inside a scroller when an ancestor below the level scrolls sideways: what it hides is reachable, not cut. */
            const scrolls = (element: Element) => {
                for (let node = element.parentElement; node && node !== section.parentElement; node = node.parentElement) {
                    const style = getComputedStyle(node);
                    if ((style.overflowX === 'auto' || style.overflowX === 'scroll') && node.scrollWidth > node.clientWidth) return true;
                }
                return false;
            };
            for (const element of section.querySelectorAll<HTMLElement>('[data-testid]')) {
                const box = element.getBoundingClientRect();
                if (box.width === 0 || box.height === 0) continue;
                if (box.right > viewport + 1 && !scrolls(element)) offenders.push(`${element.dataset.testid} right=${Math.round(box.right)}`);
            }
            return {offenders, pageOverflow: document.documentElement.scrollWidth - document.documentElement.clientWidth};
        });
        expect(cut.offenders, 'a part of L2 leaves the screen on the right and nothing scrolls it').toEqual([]);
        expect(cut.pageOverflow, 'the page scrolls sideways at 375 px').toBeLessThanOrEqual(1);

        // The matrix: its box fits the screen, and when its squares are wider than it, it scrolls (and says so) rather than shrinking them.
        const matrix = level2.getByTestId('risk-correlation-heatmap');
        const geometry = await matrix.evaluate((element) => ({right: Math.round(element.getBoundingClientRect().right), viewport: window.innerWidth, scrollable: element.scrollWidth > element.clientWidth, overflowX: getComputedStyle(element).overflowX}));
        expect(geometry.right, 'the matrix box leaves the screen').toBeLessThanOrEqual(geometry.viewport);
        await expect(matrix).toHaveAttribute('data-overflowing', String(geometry.scrollable));
        // The colour scale under the matrix: inside the box when the matrix fits it (it used to run past the right edge, cut).
        if (!geometry.scrollable) {
            const legend = await level2.getByTestId('risk-correlation-legend').evaluate((element) => ({right: Math.round(element.getBoundingClientRect().right), box: Math.round(element.parentElement!.getBoundingClientRect().right)}));
            expect(legend.right, 'the colour scale under the matrix is cut on the right').toBeLessThanOrEqual(legend.box);
        }
        if (geometry.scrollable) expect(['auto', 'scroll'], 'a matrix wider than its box does not scroll').toContain(geometry.overflowX);
    });

    /**
     * T-4 (testlist of 07/11/2026): on a phone the simulation's parameters are one per row, the label on the left and the field on
     * the right, every field on one right edge and of one width (81 U30); the days line of the horizon sits under its field and never on the row below.
     */
    test('T-4: at 375 px each simulation parameter is a row, label left and field right, all fields of one width, and the horizon days stay off the next row', async ({page}) => {
        await page.setViewportSize({width: 375, height: 812});
        await installRiskMocks(page);
        const panel = await openDashboardRisk(page);
        const level4 = await openLevel4(panel);
        await expect(level4.getByTestId('risk-simulation-horizon-days')).toHaveAttribute('data-days', '365');

        const layout = await level4.evaluate((section) => {
            const box = (id: string) => {
                const element = section.querySelector<HTMLElement>(`[data-testid="${id}"]`);
                if (!element) return null;
                const rect = element.getBoundingClientRect();
                return {left: rect.left, right: rect.right, top: rect.top, bottom: rect.bottom};
            };
            const horizonRow = section.querySelector<HTMLElement>('[data-testid="risk-simulation-horizon-field"] label')!.getBoundingClientRect();
            // Each row: the box of the row and of its field. The sampling and seed rows exist when the catalogue offers them.
            const rows = [
                {id: 'horizon', row: {left: horizonRow.left, right: horizonRow.right, top: horizonRow.top, bottom: horizonRow.bottom}, field: box('risk-simulation-horizon')},
                {id: 'paths', row: box('risk-simulation-paths-row'), field: box('risk-simulation-paths')},
                {id: 'sampling', row: box('risk-simulation-sampling-row'), field: box('risk-simulation-sampling')},
                {id: 'seed', row: box('risk-simulation-seed-row'), field: box('risk-simulation-seed')},
            ].filter((entry) => entry.row !== null && entry.field !== null);
            return {rows, days: box('risk-simulation-horizon-days')!, pathsRow: box('risk-simulation-paths-row')!};
        });

        expect(layout.rows.map((entry) => entry.id).slice(0, 2), 'the horizon and the paths rows are drawn').toEqual(['horizon', 'paths']);
        for (const {id, row, field} of layout.rows) {
            expect(Math.abs(field!.right - row!.right), `${id}: the field is not on the right of its row`).toBeLessThanOrEqual(1);
            const middle = (field!.top + field!.bottom) / 2;
            expect(middle >= row!.top && middle <= row!.bottom, `${id}: the field is not on the line of its label`).toBe(true);
        }
        const rights = layout.rows.map((entry) => Math.round(entry.field!.right));
        expect(Math.max(...rights) - Math.min(...rights), 'the fields do not share one right edge').toBeLessThanOrEqual(1);
        // 81 U30: and they are of one width, not a width each (the testlist of 23/11: «campi di input tutti della stessa larghezza»).
        const widths = layout.rows.map((entry) => ({id: entry.id, width: Math.round(entry.field!.right - entry.field!.left)}));
        expect(Math.max(...widths.map((entry) => entry.width)) - Math.min(...widths.map((entry) => entry.width)), `the fields are not of one width: ${widths.map((entry) => `${entry.id} ${entry.width}px`).join(', ')}`).toBeLessThanOrEqual(1);
        const horizonField = layout.rows[0].field!;
        expect(layout.days.top, 'the days line is not under the horizon field').toBeGreaterThanOrEqual(horizonField.bottom - 1);
        expect(layout.days.bottom, 'the days line lies on the paths row').toBeLessThanOrEqual(layout.pathsRow.top + 1);
    });

    /**
     * F-8 (testlist 1.3): the simulation horizon takes a number of days as before, and also years, months and days in the
     * interface language (`2y3m5d` in English), as a fixed sum: a year is 365 days, a month 30. The days it comes to are written under the field, a text that is no horizon is an
     * error of the field and keeps the run button off, and what goes to the engine is always calendar days. The unit letters
     * are read from the catalogue of the language the page is drawn in, never written here.
     */
    test('F-8: the simulation horizon accepts 1y, shows its days, refuses a bad text and sends calendar days', async ({page}) => {
        const requests = await installRiskMocks(page);
        const panel = await openDashboardRisk(page);
        const level4 = await openLevel4(panel);
        const horizon = level4.getByTestId('risk-simulation-horizon');
        await expect(horizon).toHaveValue('365');
        await expect(level4.getByTestId('risk-simulation-horizon-days')).toHaveAttribute('data-days', '365');

        const year = await catalogueSentence(page, 'risk.params.horizonExpr.units.year');
        const month = await catalogueSentence(page, 'risk.params.horizonExpr.units.month');

        await horizon.fill(`1${year}6${month}`);
        // A fixed sum (developer's decision, 05/11/2026): a year is 365 days and a month 30, so a year and six months are 545.
        const days = Number(await level4.getByTestId('risk-simulation-horizon-days').getAttribute('data-days'));
        expect(days).toBe(545);
        await expect(horizon).toHaveAttribute('aria-invalid', 'false');

        await level4.getByTestId('risk-simulation-run').click();
        await expect.poll(() => requests.some((request) => request.analytics.some((analytic) => analytic.analytic_code === 'simulation' && analytic.parameters?.horizon_days === days)), {message: 'the run did not send the days the field showed', timeout: 10_000}).toBe(true);

        // The letters in any order, repeated, all counting (06/11/2026): 30 days, a year and two months is 455.
        const day = await catalogueSentence(page, 'risk.params.horizonExpr.units.day');
        await horizon.fill(`30${day} 1${year} 2${month}`);
        await expect(level4.getByTestId('risk-simulation-horizon-days')).toHaveAttribute('data-days', '455');

        // The field sits on the baseline of its neighbours, with the days line under it and nothing moved by it: the bottoms of the
        // horizon and paths inputs are the same.
        const bottoms = await level4.evaluate((section) => ['risk-simulation-horizon', 'risk-simulation-paths'].map((id) => Math.round(section.querySelector(`[data-testid="${id}"]`)!.getBoundingClientRect().bottom)));
        expect(bottoms[0], 'the horizon input is not aligned with the paths input').toBe(bottoms[1]);

        // A text that is no horizon: the red border and the reason in the tooltip; the days line keeps its place; the run button is off.
        await horizon.fill('1x');
        await expect(level4.getByTestId('risk-simulation-horizon-field')).toHaveAttribute('data-error', 'format');
        await expect(horizon).toHaveAttribute('aria-invalid', 'true');
        await expect(level4.getByTestId('risk-simulation-horizon-days')).toHaveAttribute('data-days', '');
        await expect(level4.getByTestId('risk-simulation-run')).toBeDisabled();
        const bottomsInError = await level4.evaluate((section) => ['risk-simulation-horizon', 'risk-simulation-paths'].map((id) => Math.round(section.querySelector(`[data-testid="${id}"]`)!.getBoundingClientRect().bottom)));
        expect(bottomsInError, 'the error moved a field').toEqual(bottoms);
        // A number with no letter beside letters is an error too.
        await horizon.fill(`1${year} 30`);
        await expect(level4.getByTestId('risk-simulation-horizon-field')).toHaveAttribute('data-error', 'format');

        // Past the engine's ten years: its own error, not a request the engine would refuse.
        await horizon.fill('3651');
        await expect(level4.getByTestId('risk-simulation-horizon-field')).toHaveAttribute('data-error', 'tooLong');
        await horizon.fill('30');
        await expect(level4.getByTestId('risk-simulation-horizon-field')).toHaveAttribute('data-error', '');
        await expect(level4.getByTestId('risk-simulation-run')).toBeEnabled();
    });

    /**
     * V3, on the cards L1 and L2 still draw (developer's decision of 05/10/2026, «a capo come la
     * didascalia»): a card's title and subtitle are read whole, as its caption is (the test above) —
     * they wrap, stop at two lines, and carry no native tooltip. They were cut to one line, the rest
     * left to a `title` a reader has no reason to hover and a touch screen never offers. The L3 cards
     * this was first written for are gone (06/10/2026); the rule stays with `RiskMetricCard`.
     *
     * The four checks of the caption test, on every title and subtitle of both levels: not cut, at
     * most two lines, no native title — and the computed style, which declares the wrap and the bound
     * whatever the text's length, since most of today's titles fit their card on one line. `concentration`
     * gives L2 the two cards a real answer gives it. Nothing reads the text, which is translated.
     */
    test('the cards of L1 and L2 wrap their title and subtitle within two lines, and carry no native tooltip', async ({page}) => {
        await installRiskMocks(page, {concentration: true});
        const panel = await openDashboardRisk(page);

        const cards = ['risk-l1-card-day', 'risk-l1-card-month', 'risk-l1-card-worst', 'risk-l1-card-current', 'risk-l2-card-effective-assets', 'risk-l2-card-diversification-ratio', 'risk-l2-card-uncovered'];
        // Barriers: every card drawn, so every node read below belongs to a card that finished drawing.
        for (const card of cards) await expect(panel.getByTestId(card)).toBeVisible({timeout: 10_000});

        for (const card of cards) {
            for (const part of ['label', 'technical']) {
                const node = panel.getByTestId(`${card}-${part}`);
                const name = `${card}-${part}`;
                await expect(node, `${name} is not drawn`).toBeVisible();
                await expect(node, `${name} is empty: every check below would pass on nothing`).not.toBeEmpty();

                // 1. Not cut: the text asks for no more width than its box gives it.
                await expect.soft.poll(() => node.evaluate((element) => element.scrollWidth - element.clientWidth), {message: `${name} is cut: its text is wider than the card and does not wrap`}).toBeLessThanOrEqual(1);
                // 2. At most two lines, a `normal` line height measured as 1.2 × the font size.
                await expect.soft
                    .poll(
                        () =>
                            node.evaluate((element) => {
                                const style = getComputedStyle(element);
                                const lineHeight = style.lineHeight === 'normal' ? parseFloat(style.fontSize) * 1.2 : parseFloat(style.lineHeight);
                                return element.getBoundingClientRect().height - 2 * lineHeight;
                            }),
                        {message: `${name} runs past two lines`},
                    )
                    .toBeLessThanOrEqual(1);
                // 3. No native tooltip: the whole text is on the card.
                await expect.soft(node, `${name} still carries a native title`).not.toHaveAttribute('title');
                // 4. Declared to wrap, and to stop at two lines. Red on `white-space`: held on one line, the
                //    way `truncate` holds it. Red on the clamp: nothing stops it at two lines.
                const style = await node.evaluate((element) => {
                    const computed = getComputedStyle(element);
                    return {whiteSpace: computed.whiteSpace, lineClamp: computed.getPropertyValue('-webkit-line-clamp') || computed.webkitLineClamp};
                });
                expect.soft(style.whiteSpace, `${name} is held on one line: its style does not let it wrap`).not.toBe('nowrap');
                expect.soft(style.lineClamp, `${name} has no two-line clamp`).toBe('2');
            }
        }
    });

    /**
     * L3 discloses what it draws (F2b).
     *
     * L3 draws two measurements out of the current composition wave — the KPI
     * `selectKpiWave` picks, and the risk/return scatter — but declared the
     * *historical* KPI in their place. So the notice above the levels never named
     * those two when they came back partial, and L3 said nothing when the scatter
     * did not come back at all: the level disclosed a measurement it did not draw,
     * and neither of the two it did.
     *
     * Each test degrades ONE current-composition result, by instance id
     * (`instanceStatus`): `historical_kpi` travels in both waves, and a code would
     * degrade L1's as well. Everything else is the stub's usual answer —
     * `correlation` included, which it always sends back `partial` — so every
     * count below is a count of this stub's own payload.
     *
     * Chips are read by `data-instance` and groups by `data-level`; the names are
     * translated, so no assertion reads them beyond "never a key".
     */
    test.describe('L3 discloses the current composition measurements it draws', () => {
        const RISK_RETURN = 'base-current_composition-asset_risk_return';
        const L3_KPI = 'base-current_composition-historical_kpi';
        const L1_KPI = 'base-historical-historical_kpi';
        const CORRELATION = 'base-historical-correlation';

        /** One measurement of the notice, by the instance it names. */
        const chip = (instanceId: string) => `[data-testid="risk-partial-measurement"][data-instance="${instanceId}"]`;
        /** The notice's group for one level: `1`, `2`, `3`, or `none`. */
        const group = (notice: Locator, level: string) => notice.locator(`[data-testid="risk-partial-level"][data-level="${level}"]`);

        test('a partial risk/return scatter is named under L3 in the notice, not in the L3 status line', async ({page}) => {
            await installRiskMocks(page, {instanceStatus: {[RISK_RETURN]: 'partial'}});
            const panel = await openDashboardRisk(page);

            // Barrier: L3 drew the scatter out of this very answer. A partial result keeps
            // its output, so the three dots — the portfolio and the stub's two holdings —
            // are still on screen: that is what makes it a partial measurement rather than
            // a missing one, and what the absence at the end is measured against.
            const level3 = panel.getByTestId('risk-level-3');
            await expect(level3.getByTestId('risk-l3-scatter')).toHaveAttribute('data-point-count', '3', {timeout: 10_000});

            // Named once, above the levels, under the question of the level that shows it.
            const notice = panel.getByTestId('risk-partial-notice');
            await expect(group(notice, '3').locator(chip(RISK_RETURN))).toBeVisible();
            await expect(notice.locator(chip(RISK_RETURN)), 'the scatter is named more than once').toHaveCount(1);
            await expect(notice.locator(chip(RISK_RETURN)), 'a catalogue key reached the screen instead of a name').not.toContainText(/risk\.[a-zA-Z]+\./);
            // Two, both from the stub: its own `correlation`, always partial, and the
            // scatter this test degraded.
            await expect(notice).toHaveAttribute('data-partial-count', '2');
            await expect(notice.getByTestId('risk-partial-measurements')).toHaveAttribute('data-count', '2');

            // `partial` is not a status line: under L3 only what did not come back at all
            // stays. Read after the chip above, so this absence is about routing.
            await expect(panel.getByTestId('risk-level-3-health')).toHaveCount(0);
        });

        test('a partial current composition KPI is named under L3, and the historical KPI of L1 is not', async ({page}) => {
            await installRiskMocks(page, {instanceStatus: {[L3_KPI]: 'partial'}});
            const panel = await openDashboardRisk(page);

            // Barrier, and the premise: L3 still draws this KPI. `selectKpiWave` accepts a
            // partial answer, so the perimeter stays the current composition's — read from
            // the payload's own `metadata.mode` — and the Sortino on screen, the portfolio row's, is this result's.
            const level3 = panel.getByTestId('risk-level-3');
            await expect(level3.getByTestId('risk-l3')).toHaveAttribute('data-perimeter', 'current_composition', {timeout: 10_000});
            await expect(l3PortfolioCell(level3, 'sortino')).toHaveText('1.68');

            const notice = panel.getByTestId('risk-partial-notice');
            const level3Group = group(notice, '3');
            await expect(level3Group.locator(chip(L3_KPI))).toBeVisible();
            await expect(notice.locator(chip(L3_KPI)), 'the KPI is named more than once').toHaveCount(1);
            // Named for what L3 shows from it (`risk.levels.l3.rows.kpi`), never by a key.
            await expect(notice.locator(chip(L3_KPI)), 'a catalogue key reached the screen instead of a name').not.toContainText(/risk\.[a-zA-Z]+\./);
            // Two, both from the stub: its own `correlation`, always partial, and this KPI.
            await expect(notice).toHaveAttribute('data-partial-count', '2');

            // The KPI L3 declares is the one it draws, not L1's historical one. The chip
            // above is the barrier that makes this absence about L3's slice rather than
            // about a group that had not rendered.
            await expect(level3Group.locator(chip(L1_KPI))).toHaveCount(0);
            await expect(panel.getByTestId('risk-level-3-health')).toHaveCount(0);
        });

        test('an unavailable risk/return scatter stays under L3 with its status and is not named in the notice', async ({page}) => {
            await installRiskMocks(page, {instanceStatus: {[RISK_RETURN]: 'unavailable'}});
            const panel = await openDashboardRisk(page);

            // Barrier: L3 rendered out of this wave — its KPI came back whole and is drawn, in the
            // portfolio's row, which stands without the scatter's pair.
            const level3 = panel.getByTestId('risk-level-3');
            await expect(l3PortfolioCell(level3, 'sortino')).toHaveText('1.68', {timeout: 10_000});

            // What did not come back at all is disclosed where it is missing: one entry,
            // the one measurement of L3 this test took away…
            const health = panel.getByTestId('risk-level-3-health');
            await expect(health).toBeVisible();
            await expect(health).toHaveAttribute('data-count', '1');
            // …and its cause with it, the code the stub sent.
            await expect(level3.locator('[data-testid="risk-level-3-error"][data-code="insufficient_history"]')).toHaveCount(1);

            // Not in the notice: it did not come back partial, it did not come back. The
            // stub's `correlation`, always partial, keeps a notice on screen with a chip of
            // its own — the sibling that gives the absence its teeth — while the absence is
            // read across the whole panel, so it holds with or without a notice.
            await expect(panel.getByTestId('risk-partial-notice').locator(chip(CORRELATION))).toBeVisible();
            await expect(panel.locator(chip(RISK_RETURN))).toHaveCount(0);
        });
    });

    /**
     * The shared benchmark: what may be chosen, what the picker shows, and what an
     * id that names nothing means.
     *
     * Developer's decision of 01/10/2026: "A held asset may be the benchmark.
     * Wherever a benchmark is chosen there is a selector, and on page load it shows
     * the current benchmark — never empty, except when no asset is set." The rule
     * under it is to exclude only what is measured. On Dashboard and Broker Detail
     * the portfolio is measured, not an asset, so nothing is excluded: "am I paid
     * more than the asset I hold most of" is a question with an answer, not a
     * comparison of something with itself.
     *
     * The three defects this block was written against:
     *  - the picker dropped every held asset (`excludeAssetIds`), so a held
     *    benchmark already stored found no option to draw and the trigger showed
     *    its placeholder over a comparison still being run against it — a
     *    benchmark in force that the reader could not see;
     *  - for the same reason a held asset could not be chosen at all;
     *  - a stored id that names no asset was hydrated as it was and sent to the
     *    server.
     *
     * `risk-l3-benchmark` publishes the decision: `data-benchmark-state` is `none`
     * (nothing stored), `pending` (stored, asset list not loaded yet), `set`
     * (stored, and the asset exists) or `unknown` (stored, list loaded, id absent),
     * and `data-benchmark-id` is the id in force — the id when `set`, `''`
     * otherwise. Only `set` computes. A dead id stays in storage, ignored; that
     * half is not asserted here.
     *
     * The held asset is read from the backend (`heldBenchmarkCandidate`), never
     * from the page under test, and Dashboard and Broker Detail run the same body,
     * as the rest of this file asserts them: one component, two scopes, one
     * property. Each scope is read only once its page knows what it holds (the two
     * openers), because "a held asset is offered" read before the holdings arrive
     * is a statement about an empty filter.
     */
    test.describe('the shared benchmark: a held asset is allowed, the choice is always shown, a dead id is ignored', () => {
        const SCOPES: Array<{surface: string; open: (page: Page, brokerId: number) => Promise<{panel: Locator; brokerSets: BrokerSets}>}> = [
            // The Dashboard counts every broker the candidate can come from (`getOwnedBrokers()`), so what that broker holds, the portfolio holds;
            // and it asks its risk over every one of them (R2/N), read before the page loads and once it has settled (`ownedBrokerIds`).
            {
                surface: 'Dashboard',
                open: async (page) => {
                    const owned = [await ownedBrokerIds(page)];
                    const panel = await openDashboardRiskWithHoldings(page);
                    owned.push(await ownedBrokerIds(page));
                    return {panel, brokerSets: owned};
                },
            },
            {surface: 'Broker Detail', open: async (page, brokerId) => ({panel: await openBrokerRiskWithHoldings(page, brokerId), brokerSets: [[brokerId]]})},
        ];

        /** Positive and integral, so the store accepts it as an id; far above anything the seed or a spec creates. */
        const DEAD_ASSET_ID = 2_000_000_000;

        for (const scope of SCOPES) {
            test(`${scope.surface}: a held benchmark already stored is shown on load and measured against`, async ({page}) => {
                const held = await heldBenchmarkCandidate(page);
                const requests = await installRiskMocks(page);

                try {
                    await seedRiskBenchmark(page, held.assetId);
                    // Barriers, in the opener: the catalogue is ready, the base wave has landed,
                    // and the page knows what the scope holds — so the asset below is held *as far
                    // as the page is concerned*, not merely as far as this test is.
                    const {panel, brokerSets} = await scope.open(page, held.brokerId);
                    const benchmark = panel.getByTestId('risk-l3-benchmark');
                    await expect(benchmark).toBeVisible({timeout: 10_000});

                    // Soft, all four: four faces of one fact, and a red should name every face that
                    // broke rather than stop at the first.
                    //
                    // The reader's face, and the defect. `SearchSelect` draws the chosen option only
                    // when the value is among its options (`selectedOption`), so a held asset dropped
                    // from the list left the trigger nothing to draw but its placeholder — over a
                    // benchmark in force. A red here is that again. The display name is data, not a
                    // translation, and `AssetSelect` draws it in the trigger with or without a ticker.
                    // First and the longest wait: the name can only be drawn once the asset list has
                    // landed, which makes this the list's barrier for the two clauses after it.
                    await expect.soft(benchmark.getByTestId('risk-l3-benchmark-select-trigger'), 'the stored benchmark is in force but the picker does not show it').toContainText(held.displayName, {timeout: 10_000});

                    // The page's face: the stored choice is the one in force, and it is because the
                    // asset exists — `set`, the only state that computes. The id is also what proves
                    // the seed reached the store: a key the app never reads would leave it `''`.
                    await expect.soft(benchmark, 'the stored held benchmark is not the one in force').toHaveAttribute('data-benchmark-id', String(held.assetId), {timeout: 5_000});
                    await expect.soft(benchmark, 'a stored benchmark whose asset exists is not published as set').toHaveAttribute('data-benchmark-state', 'set', {timeout: 5_000});

                    // The server's face: shown and measured are one claim, or the picker names a
                    // reference nothing was compared with. Nothing was clicked, so the load alone has
                    // to put this id on the wire as this scope's comparison.
                    await expect.soft.poll(() => comparisonAssetIds(requests, brokerSets), {timeout: 15_000, message: 'the stored benchmark was never measured against'}).toContain(held.assetId);
                } finally {
                    await clearRiskBenchmark(page);
                }
            });

            test(`${scope.surface}: the picker offers an asset the scope holds`, async ({page}) => {
                const held = await heldBenchmarkCandidate(page);
                await installRiskMocks(page);

                // Barriers, in the opener: catalogue ready, base wave landed, holdings known. A list
                // read before the holdings arrive offers held assets for free — nothing has been
                // filtered yet — and would pass this test on the code it exists to fail.
                const {panel} = await scope.open(page, held.brokerId);

                // Barrier: the list has loaded — an option is drawn — so the absence a red reports
                // is about what the list holds, not about how far the asset cache had got.
                const picker = await openBenchmarkPicker(panel);

                // Narrowed by name, the way a reader looks for one asset in a long list; asserted
                // by id, because the name is only how it is found. Nothing is clicked: offering is
                // the claim, and choosing it would write a benchmark this test would then own.
                await picker.getByTestId('risk-l3-benchmark-select-search').fill(held.displayName);
                await expect(picker.getByTestId(`search-select-option-${held.assetId}`), 'the picker does not offer an asset the scope holds').toBeVisible({timeout: 5_000});
            });
        }

        test('a stored id that matches no asset is not in force: no choice drawn, nothing computed', async ({page}) => {
            // The precondition, checked rather than assumed: the id names nothing on the very
            // list the picker is built from.
            const names = await assetDisplayNames(page);
            expect(names.has(DEAD_ASSET_ID), `asset ${DEAD_ASSET_ID} exists, so it cannot stand for a benchmark that names nothing`).toBe(false);
            const requests = await installRiskMocks(page);

            try {
                await seedRiskBenchmark(page, DEAD_ASSET_ID);
                const panel = await openDashboardRisk(page);

                // Barrier 1: the levels rendered out of this wave — L3's own KPI is drawn, in the portfolio's row.
                await expect(l3PortfolioCell(panel, 'sortino')).toHaveText('1.68', {timeout: 10_000});

                // Barrier 2: the asset list has loaded — an option was drawn — and the picker is
                // closed again, so the trigger is back at rest rather than showing its search box.
                // Before the list lands a dead id cannot be told from a live one still loading:
                // that is `pending`, a different state from the one this test is about.
                const picker = await openBenchmarkPicker(panel);
                await closeBenchmarkPicker(picker);

                const benchmark = panel.getByTestId('risk-l3-benchmark');

                // Soft, all four: one fact seen from four sides, and every side that breaks should
                // say so in the same red.
                //
                // The decision. `unknown` and not `none` is also what proves the seed reached the
                // store: a key the app never reads would leave `none`, and the three absences below
                // would pass for a reason that has nothing to do with dead ids.
                await expect.soft(benchmark, 'a stored id that matches no asset is not published as unknown').toHaveAttribute('data-benchmark-state', 'unknown', {timeout: 5_000});

                // Not in force. The attribute carries the id in force, and an id that names
                // nothing is not one.
                await expect.soft(benchmark, 'a stored id that matches no asset is in force').toHaveAttribute('data-benchmark-id', '', {timeout: 5_000});

                // Nothing drawn, read off structure rather than off the placeholder's words, which
                // are translated. `SearchSelect` draws a chosen option inside a `div` and the
                // placeholder as a bare `span`, so a `div` under the closed trigger is a drawn
                // choice, whatever it says. The visible trigger in `closeBenchmarkPicker` is the
                // presence that keeps this zero from being a trigger that is not there.
                await expect.soft(picker.getByTestId('risk-l3-benchmark-select-trigger').locator('> div'), 'the picker draws a choice for an id that matches no asset').toHaveCount(0);

                // Nothing computed, on any scope. Read once, after both barriers and the state above
                // had their time: a comparison the page meant to send is in the log by now. It used
                // to leave the moment the catalogue was ready, with the dead id as its benchmark.
                const asked = requests
                    .flatMap((request) => request.analytics)
                    .filter((analytic) => analytic.analytic_code === 'comparison')
                    .map((analytic) => Number(analytic.parameters?.comparison_asset_id));
                expect.soft(asked, 'an id that matches no asset was sent to the server as a benchmark').not.toContain(DEAD_ASSET_ID);
            } finally {
                await clearRiskBenchmark(page);
            }
        });
    });
});

/**
 * RN-21 — the reader's risk-free rate: one field under the period line, one value for every risk page.
 *
 * On the real backend: a rate typed on the Dashboard goes with the next question as both the Sharpe's rate and the
 * threshold of Sortino, Omega and the semi-deviation (Q9 bis), the field says what the page uses, and a broker's page
 * opens on the same value. The browser keeps the value per user, so each test's fresh context starts at 0 %.
 */
test.describe('Risk analysis — the reader’s risk-free rate (RN-21)', () => {
    test.describe.configure({timeout: 90_000});

    test.beforeEach(async ({page}) => {
        await login(page, TEST_USER);
    });

    /**
     * D-24 (developer, 25/11/2026): a new rate keeps the benchmark's row, beta and correlation on screen until the comparison
     * charged the new rate comes back, and that comparison is asked. Its answer is held here, so the wait is a state, not a race.
     */
    test('a new rate keeps the benchmark row and asks the comparison again at the new rate (D-24)', async ({page}) => {
        const panel = await openDashboardRisk(page);
        try {
            await chooseBenchmark(page, panel);
            const table = panel.getByTestId('risk-l3-table');
            await expect(table.locator('thead th[data-testid="dt-header-beta"]'), 'the benchmark was never measured').toHaveCount(1, {timeout: 30_000});
            await expect(panel).toHaveAttribute('data-busy', 'false', {timeout: 30_000});

            // The benchmark's row is an added reference row when nobody holds it: the count before the change is the one to keep
            const referenceRows = await table.getAttribute('data-reference-count');
            let release: () => void = () => {};
            const held = new Promise<void>((resolve) => (release = resolve));
            const isComparisonAt = (rate: number) => (request: import('@playwright/test').Request) => {
                if (request.method() !== 'POST' || !request.url().includes('/api/v1/risk/query')) return false;
                const body = request.postDataJSON() as {analytics?: Array<{analytic_code?: string; parameters?: Record<string, unknown>}>};
                return (body.analytics ?? []).some((analytic) => analytic.analytic_code === 'comparison' && analytic.parameters?.risk_free_annual_rate === rate);
            };
            await page.route('**/api/v1/risk/query', async (route) => {
                if (isComparisonAt(0.025)(route.request())) await held;
                await route.continue();
            });
            const asked = page.waitForRequest(isComparisonAt(0.025), {timeout: 20_000});

            const field = panel.getByTestId('risk-free-rate');
            await field.fill('2.5');
            await field.press('Enter');
            await asked;

            // While the new comparison is held: the eight columns and the benchmark's row are still there
            await expect(table.locator('thead th[data-testid="dt-header-beta"]'), 'beta vanished while the new answer was awaited').toHaveCount(1);
            await expect(table.locator('thead th[data-testid="dt-header-correlation"]')).toHaveCount(1);
            await expect(table, 'the benchmark row vanished while the new answer was awaited').toHaveAttribute('data-reference-count', referenceRows ?? '');
            await expect(table.locator('tbody [data-testid$="-beta"][data-measured="true"]').first(), 'no measured beta while the new answer was awaited').toBeVisible();

            release();
            await expect(panel.getByTestId('risk-l3')).toHaveAttribute('data-risk-free-rate', '0.025', {timeout: 30_000});
            await expect(table.locator('thead th[data-testid="dt-header-beta"]')).toHaveCount(1);
        } finally {
            await page.unrouteAll({behavior: 'ignoreErrors'});
            await clearRiskBenchmark(page);
        }
    });

    /**
     * TL-E (developer, 01/12/2026): on a phone «Compare with» and the rate put their label on the left and their field on the
     * right edge of L3's row, as the simulator's rows do; from `sm` up the rate stays a compact group beside the picker.
     */
    test('on a phone the benchmark and the rate end at the right edge of their row (TL-E)', async ({page}) => {
        await page.setViewportSize({width: 375, height: 812});
        const panel = await openDashboardRisk(page);
        const row = panel.getByTestId('risk-l3-benchmark');
        await expect(row).toBeVisible({timeout: 30_000});
        await row.scrollIntoViewIfNeeded();
        // 600: a phone held wide, still under sm, where the label and the 256 px picker no longer fill the row by themselves.
        for (const width of [375, 600]) {
            await page.setViewportSize({width, height: 812});
            for (const [name, group] of [
                ['«Compare with»', row.getByTestId('risk-l3-benchmark-compare')],
                ['the rate', row.getByTestId('risk-free-rate-field')],
            ] as const) {
                const edges = await measureFieldRow(group, row);
                expect(Math.abs(edges.labelLeft - edges.boxLeft), `${width} px, ${name}: the label is not at the row's left edge`).toBeLessThanOrEqual(1);
                expect(Math.abs(edges.boxRight - edges.controlRight), `${width} px, ${name}: the field does not end at the row's right edge`).toBeLessThanOrEqual(1);
                expect(edges.centreGap, `${width} px, ${name}: the label and the field are not on one line`).toBeLessThanOrEqual(4);
            }
        }

        await page.setViewportSize({width: 1280, height: 800});
        const wide = await measureFieldRow(row.getByTestId('risk-free-rate-field'), row);
        expect(wide.controlRight - wide.labelLeft, 'from sm up the rate is no longer one compact group').toBeLessThanOrEqual(300);
    });

    test('a rate set on the Dashboard is asked with every question that reads it, and a broker page opens on it', async ({page}) => {
        const panel = await openDashboardRisk(page);
        const field = panel.getByTestId('risk-free-rate');
        await expect(field).toHaveValue('0');
        // 81 U25: the field sits in L3's row, beside «Compare with», and nowhere else on the page.
        await expect(panel.getByTestId('risk-l3-benchmark').getByTestId('risk-free-rate'), 'the rate is not beside «Compare with»').toHaveCount(1);
        await expect(panel.getByTestId('risk-free-rate')).toHaveCount(1);

        const charged = page.waitForRequest(
            (request) => {
                if (request.method() !== 'POST' || !request.url().includes('/api/v1/risk/query')) return false;
                const body = request.postDataJSON() as {analytics?: Array<{analytic_code?: string; parameters?: Record<string, unknown>}>};
                return (body.analytics ?? []).some((analytic) => analytic.analytic_code === 'historical_kpi' && analytic.parameters?.risk_free_annual_rate === 0.025);
            },
            {timeout: 20_000},
        );
        await field.fill('2.5');
        await field.press('Enter');

        const body = (await charged).postDataJSON() as {analytics: Array<{analytic_code: string; parameters?: Record<string, unknown>}>};
        for (const analytic of body.analytics.filter((item) => item.parameters && 'risk_free_annual_rate' in item.parameters)) {
            expect(analytic.parameters, `${analytic.analytic_code}: the threshold is the rate`).toMatchObject({risk_free_annual_rate: 0.025, target_annual_return: 0.025});
        }
        await expect(panel.getByTestId('risk-free-rate-field')).toHaveAttribute('data-percent', '2.5');
        await expect(panel).toHaveAttribute('data-busy', 'false', {timeout: 30_000});
        // The answers came back charged: «How does it move?» and L3 say the rate their answers used, not the field's.
        await expect(panel.getByTestId('risk-move')).toHaveAttribute('data-risk-free-rate', '0.025', {timeout: 30_000});
        await expect(panel.getByTestId('risk-l3')).toHaveAttribute('data-risk-free-rate', '0.025', {timeout: 30_000});

        // A full load: the stored rate is read cold, inside the panel's derivations, and the broker's KPI is asked with it.
        const brokerKpi = page.waitForRequest(
            (request) => {
                if (request.method() !== 'POST' || !request.url().includes('/api/v1/risk/query')) return false;
                const asked = request.postDataJSON() as {analytics?: Array<{analytic_code?: string; parameters?: Record<string, unknown>}>};
                return (asked.analytics ?? []).some((analytic) => analytic.analytic_code === 'historical_kpi' && analytic.parameters?.risk_free_annual_rate === 0.025 && analytic.parameters?.target_annual_return === 0.025);
            },
            {timeout: 30_000},
        );
        const {panel: brokerPanel} = await openFirstBrokerRisk(page);
        await brokerKpi;
        await expect(brokerPanel.getByTestId('risk-free-rate')).toHaveValue('2.5');

        // The chart's Rolling Sharpe uses the same rate: it says so, and asks for it, with no field of its own.
        await navigateTo(page, '/assets');
        const apple = page.locator('[data-testid^="asset-card-"]').filter({hasText: /Apple/i}).first();
        await expect(apple, 'the seeded Apple asset must be on the list').toBeVisible({timeout: 30_000});
        await apple.click();
        await expect(page.getByTestId('asset-detail-page')).toBeVisible({timeout: 30_000});
        await page.getByTestId('asset-detail-signals-toggle').click();
        await expect(page.getByTestId('asset-detail-signals-panel')).toBeVisible({timeout: 10_000});
        const sharpeRequest = page.waitForRequest(
            (request) => {
                if (request.method() !== 'POST' || !request.url().includes('/api/v1/assets/prices/query')) return false;
                const items = request.postDataJSON() as Array<{signals?: Array<{signal_code?: string; params?: {risk_free_annual_rate?: number}}>}>;
                return Array.isArray(items) && items.some((item) => item.signals?.some((signal) => signal.signal_code === 'RISK_ROLLING_SHARPE' && signal.params?.risk_free_annual_rate === 0.025));
            },
            {timeout: 20_000},
        );
        await page.getByTestId('signals-indicator-select-button').click();
        await page.getByTestId('signal-tree-group-risk').click();
        await page.getByTestId('signal-tree-option-risk-rolling-sharpe').click();
        await sharpeRequest;
        await expect(page.getByTestId('signal-param-risk-free-rate')).toHaveAttribute('data-percent', '2.5');
    });

    // 81 U25: one row of controls in L3, «Compare with» and the rate. Wide enough they share the row; on a phone the rate
    // wraps under the picker, and nothing — the field included — pushes the page sideways.
    for (const [width, sameRow] of [
        [1280, true],
        [375, false],
    ] as const) {
        test(`the rate sits beside «Compare with» in L3's row and stays on screen at ${width} px (81 U25)`, async ({page}) => {
            await page.setViewportSize({width, height: 900});
            const panel = await openDashboardRisk(page);
            const picker = panel.getByTestId('risk-l3-benchmark-select');
            const field = panel.getByTestId('risk-free-rate-field');
            await picker.scrollIntoViewIfNeeded();
            const pickerBox = await picker.boundingBox();
            const fieldBox = await field.boundingBox();
            if (!pickerBox || !fieldBox) throw new Error('L3 drew no picker or no rate field, so there is no row to measure.');

            const overlapsVertically = fieldBox.y < pickerBox.y + pickerBox.height && pickerBox.y < fieldBox.y + fieldBox.height;
            expect(overlapsVertically, `the field and the picker ${sameRow ? 'are not' : 'are'} on one row at ${width} px`).toBe(sameRow);
            expect(fieldBox.x + fieldBox.width, 'the rate field leaves the screen').toBeLessThanOrEqual(width);
            const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
            expect(overflow, 'the page scrolls sideways').toBeLessThanOrEqual(0);
        });
    }
});
