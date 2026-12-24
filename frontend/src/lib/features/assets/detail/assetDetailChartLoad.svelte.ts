/**
 * assetDetailChartLoad.svelte.ts — what the asset detail page asks of the server for its chart: the asset's prices and
 * events, the backend signals drawn over them and the rolling return with its compared assets, in one request, with the
 * caches that may answer it; and, apart, the rolling return of the FX pairs its `fx-pair` signals compare (FB-11).
 *
 * It holds what those loads produce (the points, the events, the loading flags, the error, the signal catalogue and
 * results, the rolling-return views and their problems) and the counters that tell an answer it is no longer wanted. The
 * page draws, owns the period (the date picker binds it), the view and the signals, and decides when to load; it reads
 * what this module holds, through getters, and is called back for what touches its period or its comparisons. The FX
 * page's twin is `features/fx/detail/fxDetailChartLoad.svelte.ts`.
 *
 * @module features/assets/detail/assetDetailChartLoad
 */

import {axiosInstance, zodiosApi} from '$lib/api';
import {logLocalError} from '$lib/api/apiErrorConsole';
import {debug, isDebugEnabled} from '$lib/debug';
import type {AssetChartPrimaryMode} from '$lib/features/assets/detail/AssetChartModeToggle.svelte';
import {buildChartRequestBody, calendarPeerAssetIds, calendarReturnRequests, chartCurrencies, fxPairTargetsOf, heldPointsToChartPoints} from '$lib/features/assets/detail/assetDetailChartRequest';
import {assetChartAnswerForCache, assetChartAnswerKey, calendarComparisonFxFailuresFromResponse, calendarComparisonProblemsFromResponse, parseAssetPriceQueryWithSignalIsolation, preserveFactualCalendarPeersForCurrentUnavailable} from '$lib/features/assets/detail/assetDetailPriceQuery';
import {buildBackendSignalRequestPlan, getSignalProblem, getSignalProblemSeverity, mapSignalInstanceResults, SignalResultState, type BackendSignalResult, type SignalConfig, type SignalInstanceResult, type SignalProblem} from '$lib/features/signals';
import {CALENDAR_RETURN_INSTANCE_ID, emptyCalendarReturnView, extractCalendarReturnView, extractCalendarReturnViewsByAsset, isCalendarReturnSignalResult, type CalendarReturnView} from '$lib/features/signals/calendarReturn';
import {askMissing, splitHeldComparedPairs} from '$lib/features/signals/calendarReturnAnswers';
import {parseBackendSignalResults} from '$lib/features/signals/chartPageSignals';
import {buildFxPairComparisonQuery, fxPairComparisonViews} from '$lib/features/signals/crossTypeCalendar';
import {createSignalCatalogueLoader} from '$lib/features/signals/signalCatalogueLoader.svelte';
import {getClientSessionGeneration, isClientSessionCurrent} from '$lib/stores/app/clientSession';
import {settleOnKnownDays, type AllPeriodPage} from '$lib/stores/allPeriod';
import {apiPricesToAssetPricePoints, getAssetPriceStore} from '$lib/stores/assetPriceStoreRegistry';
import {rememberFirstDate} from '$lib/stores/firstSeriesDates';
import {assetChartAnswers} from '$lib/stores/signalResultCache';
import type {AssetDetail} from '$lib/types';

type AssetPriceBulkQueryBody = Parameters<typeof zodiosApi.query_prices_bulk_api_v1_assets_prices_query_post>[0];

/**
 * An error the banner words from the catalogue. The key is written whole at each call, so the
 * catalogue audit sees it; the page's banner translates it, with this asset's id as `{id}`.
 */
export function catalogueError(key: string): string {
    return `_i18n:${key}`;
}

/** What the page holds and the loads read: functions, so that each read sees the page as it is now. */
export interface AssetDetailChartLoadPage {
    assetId: () => number;
    /** The page is still mounted. */
    alive: () => boolean;
    /** The period on screen, resolved (never the `min` sentinel). */
    dateStart: () => string;
    dateEnd: () => string;
    /** «All» has not found its first day yet. */
    isMaxPending: () => boolean;
    allPeriod: () => AllPeriodPage;
    displayCurrency: () => string;
    assetInfo: () => AssetDetail | null;
    primaryMode: () => AssetChartPrimaryMode;
    signals: () => SignalConfig[];
    calendarWindowDays: () => number;
    allAssets: () => Array<{id: number; display_name: string; currency?: string}>;
    /** The rolling return answers the compared assets' events too: they go to the page's comparisons. */
    setComparisonEvents: (events: Map<number, any[]>) => void;
    /** «All» takes its first day from the points just loaded (a no-op once resolved or with no points). */
    resolveMaxStart: () => void;
    calendarComparisonFingerprint: (configs: SignalConfig[]) => string;
    calendarDataFingerprint: (configs: SignalConfig[], windowDays?: number) => string;
}

export function createAssetDetailChartLoad(page: AssetDetailChartLoadPage) {
    let chartData: any[] = $state([]);
    let events: any[] = $state([]);
    let loading = $state(true);
    /** Stores either a raw message or an i18n key prefixed with `_i18n:` for reactive translation */
    let error: string | null = $state(null);
    let calendarReturnView: CalendarReturnView = $state(emptyCalendarReturnView());
    let calendarComparisonViews: Map<number, CalendarReturnView> = $state(new Map());
    // FB-11: the rolling return of the FX pairs its `fx-pair` signals compare, by signal id; asked on its own, apart from the asset's
    let calendarPairViews: Map<string, CalendarReturnView> = $state(new Map());
    let calendarPairRequestGeneration = 0;
    let calendarComparisonProblems: Map<number, SignalProblem> = $state(new Map());
    let calendarComparisonFxFailures: Set<number> = $state(new Set());
    let calendarSnapshotFingerprint: string | null = $state(null);
    let chartRequestGeneration = 0;
    /**
     * The period and currency (`askedFor`) each layer on screen was asked for: a failed load keeps what still answers the
     * question and drops the rest, so nothing of the period or currency before stays beside the new one. `null`: nothing yet.
     */
    const shownFor: {prices: string | null; events: string | null; signals: string | null} = $state({prices: null, events: null, signals: null});
    /** The points on screen are the held ones and miss days of the period asked: until an answer fills them, a failure says so. */
    let pricesPartial = $state(false);

    /** What is asked now: the period and the currency. «All» is one period whatever its first day: a reload finds it again. */
    function askedNow(): string {
        return `${page.allPeriod().selected ? 'all' : page.dateStart()}|${page.dateEnd()}|${chartCurrencies(page.displayCurrency(), page.assetInfo()?.currency ?? '').effectiveCurrency}`;
    }

    /** `points` go on screen as the prices of `askedFor`; `partial`: they miss some of its days. */
    function showPrices(points: any[], askedFor: string, partial = false) {
        chartData = points;
        shownFor.prices = askedFor;
        pricesPartial = partial;
    }

    /** What the price store holds of a period, and whether days of it are missing (a stale store forgets what it fetched: its days without a point count). */
    function heldPrices(assetId: number, currency: string, start: string, end: string) {
        const store = getAssetPriceStore(assetId, currency);
        const {data, gaps} = store.getRange(start, end);
        return {points: heldPointsToChartPoints(data), partial: (store.isStale ? gaps : store.getMissingIntervals(start, end)).length > 0};
    }
    /**
     * N64 (Q1): whether the last call of `loadChartData` asked the server (`comparisons.lastLoadAskedServer` is the same of
     * `maybeLoadComparison`). Set before their first await, so the trigger reads it right after the call: the busy token goes
     * with a request, never with a load the caches answered whole (`trackChartLoad`, `trackComparisonLoad`,
     * `trackChartAndComparison`).
     */
    let lastChartLoadAskedServer = false;
    /** The signal catalog: the definitions the request plans are built on, and whether the server could give them. */
    const catalogue = createSignalCatalogueLoader('asset');
    let signalInstanceResults = $state<SignalInstanceResult[]>([]);
    let signalRequestFailed = $state(false);
    let signalsLoading = $state(false);
    const signalResultState = new SignalResultState();

    async function queryAssetPricesBulkWithSignalIsolation(body: AssetPriceBulkQueryBody): Promise<{items: Record<string, unknown>[]}> {
        const response = await axiosInstance.post<unknown>('/api/v1/assets/prices/query', body);
        return parseAssetPriceQueryWithSignalIsolation(response.data);
    }

    function applyBackendSignalResults(configs: SignalConfig[], requestVersion: number, results: BackendSignalResult[]) {
        const plan = buildBackendSignalRequestPlan(configs, catalogue.definitions);
        const mapped = mapSignalInstanceResults(configs, plan, results);
        if (signalResultState.apply(requestVersion, mapped)) {
            signalInstanceResults = [...signalResultState.values()];
            if (isDebugEnabled()) {
                const assetLabel = page.assetInfo()?.display_name ?? `Asset #${page.assetId()}`;
                for (const item of mapped) {
                    const problem = getSignalProblem(item);
                    if (!problem) continue;
                    const severity = getSignalProblemSeverity(problem);
                    const logProblem = severity === 'error' ? debug.error : severity === 'warning' ? debug.warn : debug.info;
                    logProblem('AssetSignals', `${assetLabel} (#${page.assetId()}) · ${item.result?.signal_code ?? item.config.signalType} · ${item.status}`, {
                        asset: {
                            id: page.assetId(),
                            name: assetLabel,
                            ticker: page.assetInfo()?.identifier_ticker ?? null,
                        },
                        signal: {
                            instanceId: item.config.id,
                            type: item.config.signalType,
                            code: item.result?.signal_code ?? null,
                            params: item.config.params,
                        },
                        status: item.status,
                        severity,
                        warningMessages: item.result?.warnings?.map((warning) => warning.message) ?? [],
                        problem,
                        availability: item.result?.availability ?? null,
                        warmup: item.result?.warmup ?? null,
                        error: item.result?.error ?? item.error,
                    });
                }
            }
        }
    }

    /** The signals on screen of another period or currency go: these ones have no result. */
    function dropSignalsOfAnother(askedFor: string, configs: SignalConfig[], requestVersion: number) {
        if (shownFor.signals === null || shownFor.signals === askedFor) return;
        applyBackendSignalResults(configs, requestVersion, []);
        shownFor.signals = null;
    }

    /**
     * FB-11: the rolling return of the FX pairs the `fx-pair` signals compare, asked of `POST /fx/currencies/convert` over the
     * period on screen and the window (`buildFxPairComparisonQuery`). Independent of the asset's own request: it never throws
     * and a failure marks each pair `error`; a request the page has moved past is dropped.
     */
    async function loadCalendarPairComparisons(configs: SignalConfig[] = page.signals()): Promise<void> {
        const requestedAssetId = page.assetId();
        const sessionGeneration = getClientSessionGeneration();
        const requestVersion = ++calendarPairRequestGeneration;
        const current = () => page.alive() && requestVersion === calendarPairRequestGeneration && page.primaryMode() === 'calendar-return' && page.assetId() === requestedAssetId && isClientSessionCurrent(sessionGeneration);
        const entries = buildFxPairComparisonQuery({start: page.dateStart(), end: page.dateEnd(), windowDays: page.calendarWindowDays(), pairTargets: fxPairTargetsOf(configs)});
        if (entries.length === 0) {
            calendarPairViews = new Map();
            return;
        }
        // What the session already holds is drawn at once; only the rest is asked.
        const split = splitHeldComparedPairs(entries, (entry) => entry.request);
        const viewsOf = (answers: ReadonlyArray<{entries: readonly (typeof entries)[number][]; answer: unknown}>) => new Map(answers.flatMap((part) => [...fxPairComparisonViews(part.answer, part.entries)]));
        try {
            const answers = await askMissing(split, (missing) => zodiosApi.convert_currency_bulk_api_v1_fx_currencies_convert_post(missing.map((entry) => entry.request)), current);
            if (!current()) return;
            calendarPairViews = viewsOf(answers);
        } catch (e) {
            if (!current()) return;
            logLocalError('Failed to load the rolling return of the compared FX pairs:', e);
            calendarPairViews = new Map([...viewsOf(split.held), ...split.missing.map((entry) => [entry.configId, emptyCalendarReturnView('error')] as const)]);
        }
    }

    /**
     * `silent`: the reload after a price catch-up (Y5-1) — the chart and the signals on screen stay as they are, and nothing
     * says the page is busy (no `loading`, no calendar `loading`, no `signalsLoading`): it is not a load the user asked for.
     */
    async function loadChartData(force = false, requestedSignalConfigs: SignalConfig[] = page.signals(), propagateError = false, silent = false) {
        lastChartLoadAskedServer = false;
        const requestedAssetId = page.assetId();
        const sessionGeneration = getClientSessionGeneration();
        const current = () => page.alive() && page.assetId() === requestedAssetId && isClientSessionCurrent(sessionGeneration);
        if (!current()) return;
        // FB-7b: «All» still pending and the asset's first day already known this session: start from it, and from the cache
        settleOnKnownDays(page.allPeriod(), 'asset', () => [requestedAssetId]);
        let requestedStart = page.dateStart();
        const requestedEnd = page.dateEnd();
        const requestedDisplayCurrency = page.displayCurrency();
        const requestedNativeCurrency = page.assetInfo()?.currency ?? '';
        const {effectiveCurrency, targetCurrency} = chartCurrencies(page.displayCurrency(), page.assetInfo()?.currency ?? '');
        const wantsCalendarReturn = page.primaryMode() === 'calendar-return';
        if (wantsCalendarReturn) void loadCalendarPairComparisons(requestedSignalConfigs);
        const backendSignalConfigs = wantsCalendarReturn ? [] : requestedSignalConfigs;
        const requestPlan = buildBackendSignalRequestPlan(backendSignalConfigs, catalogue.definitions);
        const requestVersion = signalResultState.beginRequest();
        const chartRequestVersion = ++chartRequestGeneration;
        const requestIsCurrent = () => current() && chartRequestVersion === chartRequestGeneration;
        const dataRequestIsCurrent = () => requestIsCurrent() && page.dateStart() === requestedStart && page.dateEnd() === requestedEnd && page.displayCurrency() === requestedDisplayCurrency && (page.assetInfo()?.currency ?? '') === requestedNativeCurrency;
        const requestedCalendarComparisonFingerprint = page.calendarComparisonFingerprint(requestedSignalConfigs);
        const calendarComparisonsAreCurrent = () => dataRequestIsCurrent() && page.calendarComparisonFingerprint(page.signals()) === requestedCalendarComparisonFingerprint;
        const requestedCalendarWindow = page.calendarWindowDays();
        const requestedCalendarFingerprint = wantsCalendarReturn ? page.calendarDataFingerprint(requestedSignalConfigs, requestedCalendarWindow) : null;
        const retainCurrentCalendarDiagnostics = requestedCalendarFingerprint !== null && calendarSnapshotFingerprint === requestedCalendarFingerprint;
        const calendarRequestIsCurrent = () => requestedCalendarFingerprint !== null && dataRequestIsCurrent() && page.primaryMode() === 'calendar-return' && page.calendarDataFingerprint(page.signals(), page.calendarWindowDays()) === requestedCalendarFingerprint;
        const calendarRequests = wantsCalendarReturn ? calendarReturnRequests(requestedCalendarWindow) : [];
        const calendarComparisonAssetIds = wantsCalendarReturn ? calendarPeerAssetIds(requestedSignalConfigs, requestedAssetId) : [];
        let pricesFromCache = false;
        // A store a catch-up marked stale that still holds points for the range (Y5-1, D3): they go on screen at once and the
        // prices are asked in background, with no loading state.
        let staleShown = false;
        // FB-7b: «All» still pending, its first day unknown: the series is asked from the sentinel `min` (the server answers the asset's
        // first stored day, whatever its year) and never from a made-up start; the store cannot answer a start it does not know
        const askedFromMin = page.isMaxPending();
        const askedFor = askedNow();

        // Cache-first: check if the price store already covers this range
        if (!force && effectiveCurrency && !askedFromMin) {
            const store = getAssetPriceStore(page.assetId(), effectiveCurrency);
            const gaps = store.getMissingIntervals(page.dateStart(), page.dateEnd());
            if (gaps.length > 0 && store.isStale) {
                const held = heldPrices(page.assetId(), effectiveCurrency, page.dateStart(), page.dateEnd());
                if (held.points.length > 0) {
                    staleShown = true;
                    // A silent reload of the range already on screen leaves the chart alone; a return to the page, or another range, shows them.
                    if (!silent || chartData.length === 0) {
                        // The chart already on screen stays as complete as it was
                        showPrices(held.points, askedFor, shownFor.prices === askedFor ? pricesPartial : held.partial);
                        error = null;
                    }
                }
            }
            if (gaps.length === 0) {
                // Cache hit — update chart data without loading spinner
                const cached = store.getRange(page.dateStart(), page.dateEnd()).data;
                showPrices(heldPointsToChartPoints(cached), askedFor);
                if (chartData.length === 0 && !error) {
                    error = catalogueError('assetDetail.noData');
                } else {
                    error = null;
                }
                page.resolveMaxStart();
                // This request resolved "All" itself: track the resolved start, so its own answer is not taken for a stale one.
                requestedStart = page.dateStart();
                pricesFromCache = true;
                // No early return here: events travel in the same response as prices,
                // so a price-cache hit would otherwise leave `events` empty and make
                // them vanish from the chart and the data editor. Fall through with
                // include_price:false to fetch just the events (a tiny payload).
            }
        }

        const requestBody: AssetPriceBulkQueryBody = buildChartRequestBody({
            assetId: page.assetId(),
            askedFromMin,
            dateStart: page.dateStart(),
            dateEnd: page.dateEnd(),
            includePrice: !pricesFromCache,
            targetCurrency,
            effectiveCurrency,
            signals: [...requestPlan.requests, ...calendarRequests],
            calendarRequests,
            peerAssetIds: calendarComparisonAssetIds,
        }) as AssetPriceBulkQueryBody;
        // N64: the same request, answered over the same price data (the generations of this asset's store and of each
        // peer's, read now), comes back from the signal cache with its events: no request, no spinner, no token (Q1).
        // Any invalidation of those stores — Refresh, a sync, a save, a catch-up marking them stale (Q2) — misses.
        const answerKey = effectiveCurrency ? assetChartAnswerKey(requestBody) : null;
        const answerGenerations = answerKey ? [requestedAssetId, ...calendarComparisonAssetIds].map((assetId) => getAssetPriceStore(assetId, effectiveCurrency).generation) : [];
        const cachedAnswer = answerKey && pricesFromCache && !force ? assetChartAnswers.get(answerKey, answerGenerations) : null;

        // Cache miss fetches prices + signals; cache hit requests events (+ signals) only.
        if (!silent) loading = !pricesFromCache && !staleShown;
        error = null;
        signalRequestFailed = false;
        signalsLoading = !silent && cachedAnswer === null && (requestPlan.requests.length > 0 || calendarComparisonAssetIds.length > 0);
        if (requestedCalendarFingerprint !== null) {
            calendarSnapshotFingerprint = requestedCalendarFingerprint;
            if (retainCurrentCalendarDiagnostics) {
                if (!silent) {
                    calendarReturnView = {
                        ...calendarReturnView,
                        state: 'loading',
                    };
                }
            } else {
                calendarReturnView = emptyCalendarReturnView('loading');
                calendarComparisonViews = new Map();
                calendarComparisonProblems = new Map();
                calendarComparisonFxFailures = new Set();
                page.setComparisonEvents(new Map());
            }
        }
        lastChartLoadAskedServer = cachedAnswer === null;
        try {
            // A hit never awaits: the whole load runs before this call returns, in the same tick.
            const response = cachedAnswer ?? (await queryAssetPricesBulkWithSignalIsolation(requestBody));
            if (!dataRequestIsCurrent()) return;
            const responseItems: any[] = Array.isArray((response as any)?.items) ? (response as any).items : [];
            const result = responseItems.find((item) => item?.asset_id === requestedAssetId);
            if (result) {
                if (!pricesFromCache) showPrices(result.prices ?? [], askedFor);
                events = result.events ?? [];
                shownFor.events = askedFor;
                const rawSignalResults: unknown[] = Array.isArray(result.signals) ? result.signals : [];
                const answeredCalendarView = wantsCalendarReturn ? extractCalendarReturnView(rawSignalResults, CALENDAR_RETURN_INSTANCE_ID) : null;
                // N64: only an answer the page can apply is kept — valid signal results, a calendar return that is not an error.
                let answerIsValid = answeredCalendarView === null || (answeredCalendarView.state !== 'error' && [...extractCalendarReturnViewsByAsset(responseItems, calendarComparisonAssetIds, CALENDAR_RETURN_INSTANCE_ID).values()].every((view) => view.state !== 'error'));
                if (wantsCalendarReturn && calendarRequestIsCurrent() && requestedCalendarWindow === page.calendarWindowDays() && answeredCalendarView) {
                    calendarReturnView = answeredCalendarView;
                    if (calendarComparisonsAreCurrent()) {
                        const nextComparisonViews = extractCalendarReturnViewsByAsset(responseItems, calendarComparisonAssetIds, CALENDAR_RETURN_INSTANCE_ID);
                        calendarComparisonViews = retainCurrentCalendarDiagnostics ? preserveFactualCalendarPeersForCurrentUnavailable(calendarComparisonViews, nextComparisonViews, responseItems, calendarComparisonAssetIds) : nextComparisonViews;
                        calendarComparisonProblems = calendarComparisonProblemsFromResponse(responseItems, requestedSignalConfigs, calendarComparisonAssetIds, calendarComparisonViews, {assets: page.allAssets(), displayCurrency: page.displayCurrency()});
                        calendarComparisonFxFailures = calendarComparisonFxFailuresFromResponse(responseItems, calendarComparisonAssetIds, calendarComparisonFxFailures);
                        page.setComparisonEvents(
                            new Map(
                                calendarComparisonAssetIds.map((assetId) => {
                                    const item = responseItems.find((candidate) => candidate?.asset_id === assetId);
                                    return [assetId, item && Array.isArray(item.events) ? [...item.events] : []];
                                }),
                            ),
                        );
                    }
                }
                if (!wantsCalendarReturn) {
                    // X-R16: an invalid signal result fails the signals only, as a failed request does: nothing applied, the
                    // banner says so. The prices below still reach the cache and resolve «All».
                    let backendSignalResults: BackendSignalResult[] | null = null;
                    try {
                        backendSignalResults = parseBackendSignalResults(rawSignalResults.filter((item) => !isCalendarReturnSignalResult(item, CALENDAR_RETURN_INSTANCE_ID)));
                    } catch (signalError) {
                        logLocalError('Invalid signal results:', signalError);
                        signalRequestFailed = requestPlan.requests.length > 0;
                    }
                    if (backendSignalResults !== null) {
                        applyBackendSignalResults(backendSignalConfigs, requestVersion, backendSignalResults);
                        shownFor.signals = askedFor;
                    } else {
                        dropSignalsOfAnother(askedFor, backendSignalConfigs, requestVersion);
                        answerIsValid = false;
                    }
                }
                if (cachedAnswer === null && answerKey !== null && answerIsValid) assetChartAnswers.set(answerKey, answerGenerations, assetChartAnswerForCache(response));
                // Populate the price cache (derive currency from response if not known yet)
                const cacheCurrency = effectiveCurrency || chartData[0]?.currency || '';
                if (!pricesFromCache && cacheCurrency && chartData.length > 0) {
                    const store = getAssetPriceStore(page.assetId(), cacheCurrency);
                    store.merge(apiPricesToAssetPricePoints(chartData));
                    // From the first day the server held, when the series was asked from `min`: nothing exists before it, and the
                    // placeholder start the page waits on was never asked
                    store.markFetched(askedFromMin ? chartData[0].date : page.dateStart(), page.dateEnd());
                    if (askedFromMin) rememberFirstDate('asset', requestedAssetId, chartData[0].date);
                }
            } else {
                if (!pricesFromCache) showPrices([], askedFor);
                events = [];
                shownFor.events = askedFor;
                if (!wantsCalendarReturn) {
                    applyBackendSignalResults(backendSignalConfigs, requestVersion, []);
                    shownFor.signals = askedFor;
                }
                if (wantsCalendarReturn && calendarRequestIsCurrent()) {
                    calendarReturnView = emptyCalendarReturnView('error');
                    calendarComparisonViews = new Map();
                    if (!retainCurrentCalendarDiagnostics) {
                        calendarComparisonProblems = new Map();
                        calendarComparisonFxFailures = new Set();
                    }
                }
            }
            if (chartData.length === 0 && !error) {
                error = catalogueError('assetDetail.noData');
            }
            page.resolveMaxStart();
        } catch (e: any) {
            if (!dataRequestIsCurrent()) return;
            logLocalError('Failed to load chart data:', e);
            signalRequestFailed = requestPlan.requests.length > 0;
            if (wantsCalendarReturn && calendarRequestIsCurrent()) {
                calendarReturnView = emptyCalendarReturnView('error');
                calendarComparisonViews = new Map();
                if (!retainCurrentCalendarDiagnostics) {
                    calendarComparisonProblems = new Map();
                    calendarComparisonFxFailures = new Set();
                }
            }
            if (!wantsCalendarReturn) dropSignalsOfAnother(askedFor, backendSignalConfigs, requestVersion);
            if (shownFor.events !== null && shownFor.events !== askedFor) {
                events = [];
                shownFor.events = null;
            }
            if (shownFor.prices !== null && shownFor.prices !== askedFor) {
                // The chart still shows another period or currency: what the store holds of this one takes its place. A
                // pending «All» has no first day yet, so no held point can stand for it.
                const held = effectiveCurrency && !askedFromMin ? heldPrices(requestedAssetId, effectiveCurrency, requestedStart, requestedEnd) : {points: [], partial: true};
                showPrices(held.points, askedFor, held.partial);
            }
            if (pricesPartial) error = catalogueError('assetDetail.pricesLoadFailed');
            else if (chartData.length === 0) error = e?.message || catalogueError('assetDetail.pricesLoadFailed');
            if (propagateError) throw e;
        } finally {
            if (requestIsCurrent()) {
                loading = false;
                signalsLoading = false;
            }
        }
    }

    return {
        /** The asset's points over the period on screen; the live quote and the syncs write their points here too. */
        get chartData() {
            return chartData;
        },
        set chartData(points: any[]) {
            chartData = points;
        },
        /** The points on screen are those of the period and currency asked now, all of them: not the ones before, still there while the new ones load. */
        get pricesAreOfThePeriod() {
            return !pricesPartial && shownFor.prices === askedNow();
        },
        get events() {
            return events;
        },
        get loading() {
            return loading;
        },
        /** The banner's error; the page writes the asset's own failures here, and the reader closes it with `null`. */
        get error() {
            return error;
        },
        set error(message: string | null) {
            error = message;
        },
        get calendarReturnView() {
            return calendarReturnView;
        },
        get calendarComparisonViews() {
            return calendarComparisonViews;
        },
        get calendarPairViews() {
            return calendarPairViews;
        },
        get calendarComparisonProblems() {
            return calendarComparisonProblems;
        },
        get calendarComparisonFxFailures() {
            return calendarComparisonFxFailures;
        },
        /** The data the rolling return on screen was asked over: the page compares it with the data it would ask now. */
        get calendarSnapshotFingerprint() {
            return calendarSnapshotFingerprint;
        },
        /** The signal catalog the page loads and retries (`load`, `retry`). */
        catalogue,
        get signalDefinitions() {
            return catalogue.definitions;
        },
        get signalDefinitionsByType() {
            return catalogue.definitionsByType;
        },
        get signalInstanceResults() {
            return signalInstanceResults;
        },
        get signalCatalogFailed() {
            return catalogue.failed;
        },
        get signalRequestFailed() {
            return signalRequestFailed;
        },
        get signalsLoading() {
            return signalsLoading;
        },
        /** Whether the last `loadChartData` asked the server (it sets it before its first await). */
        get lastLoadAskedServer() {
            return lastChartLoadAskedServer;
        },
        /** The generation of the last chart request: a sync moves it on, so an answer still on its way is dropped. */
        get chartRequestGeneration() {
            return chartRequestGeneration;
        },
        set chartRequestGeneration(value: number) {
            chartRequestGeneration = value;
        },
        /** The page moved to another asset: nothing of the asset before stays on screen, and nothing still on its way lands. */
        clearForAsset(): void {
            loading = true;
            error = null;
            chartData = [];
            events = [];
            signalInstanceResults = [];
            shownFor.prices = shownFor.events = shownFor.signals = null;
            pricesPartial = false;
            signalRequestFailed = false;
            chartRequestGeneration += 1;
            calendarReturnView = emptyCalendarReturnView();
            calendarComparisonViews = new Map();
            calendarPairViews = new Map();
            calendarPairRequestGeneration += 1;
            calendarComparisonProblems = new Map();
            calendarComparisonFxFailures = new Set();
            calendarSnapshotFingerprint = null;
        },
        loadCalendarPairComparisons,
        loadChartData,
    };
}
