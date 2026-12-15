/**
 * fxDetailChartLoad.svelte.ts — what the FX pair page asks of the server for its chart: the rates of the pair and the
 * backend signals drawn over them, in one request, with the caches that may answer it.
 *
 * It holds what that load produces (the points, the loading flags, the error, the signal catalogue and results) and the
 * counters that tell an answer it is no longer wanted. The page draws, owns the period (the date picker binds it) and
 * decides when to load; it reads what this module holds and is called back for the two things that touch its period.
 *
 * @module features/fx/detail/fxDetailChartLoad
 */

import {axiosInstance, zodiosApi} from '$lib/api';
import {_ as t} from '$lib/i18n';
import {get} from 'svelte/store';
import {parseFxConvertWithSignalIsolation, type FxConvertAnswer} from '$lib/features/fx/fxDetailConvertQuery';
import {apiResultsToCanonicalFxDataPoints, type FxDataPoint, getFxStore} from '$lib/features/fx/fxStoreRegistry';
import {buildBackendSignalRequestPlan, getLocalSignalDefinitions, mapSignalInstanceResults, SignalResultState, type BackendSignalResult, type SignalConfig, type SignalDefinition, type SignalInstanceResult} from '$lib/features/signals';
import {parseBackendSignalResults} from '$lib/features/signals/chartPageSignals';
import {signalCatalogStore} from '$lib/features/signals/signalCatalogStore.svelte';
import {getClientSessionGeneration, isClientSessionCurrent} from '$lib/stores/app/clientSession';
import {firstDateOf, rememberFirstDate} from '$lib/stores/firstSeriesDates';
import {canonicalCacheKey, fxSignalAnswers} from '$lib/stores/signalResultCache';

type FxConvertBulkBody = Parameters<typeof zodiosApi.convert_currency_bulk_api_v1_fx_currencies_convert_post>[0];

/** What the page holds and the load reads: getters, so that each read sees the page as it is now. */
export interface FxDetailChartLoadDeps {
    pair: () => {canonicalSlug: string; urlBase: string; urlQuote: string; inverted: boolean; canonicalBase: string; canonicalQuote: string};
    signals: () => SignalConfig[];
    /** The period on screen; `maxPending`: «All» has not found its first day yet. */
    period: () => {start: string; end: string; maxPending: boolean};
    mounted: () => boolean;
    /** FB-7b: «All» is pending and the pair's first day is already known: the page starts from it and stops waiting. */
    adoptFirstDay: (day: string) => void;
    /** «All» takes its first day from the points just loaded (a no-op once resolved or with no points). */
    resolveMaxStart: () => void;
}

export function createFxDetailChartLoad(deps: FxDetailChartLoadDeps) {
    let chartData: FxDataPoint[] = $state([]);
    let discardedChartLoads = $state(0);
    let loading = $state(true);
    /** Stores either a raw message or an i18n key prefixed with `_i18n:` for reactive translation */
    let error: string | null = $state(null);
    let signalDefinitions = $state<SignalDefinition[]>([]);
    let signalInstanceResults = $state<SignalInstanceResult[]>([]);
    let signalCatalogFailed = $state(false);
    let signalRequestFailed = $state(false);
    let signalsLoading = $state(false);
    const signalResultState = new SignalResultState();
    let chartLoadVersion = 0;
    /**
     * N64 (Q1): whether the last call of `loadChartData` asked the server. Set before its first await, so the trigger reads
     * it right after the call: the busy token goes with a request, never with a load the caches answered whole.
     */
    let lastChartLoadAskedServer = false;

    async function loadFxSignalDefinitions(force = false) {
        try {
            signalDefinitions = await signalCatalogStore.load('fx', force);
            signalCatalogFailed = false;
        } catch (catalogError) {
            console.error('Failed to load FX signal catalog:', catalogError);
            signalDefinitions = getLocalSignalDefinitions();
            signalCatalogFailed = true;
        }
    }

    /** X-R16: the conversion read with signal isolation, as on the asset page, so an invalid signal result keeps the rates. */
    async function convertBulkWithSignalIsolation(body: FxConvertBulkBody): Promise<FxConvertAnswer> {
        const response = await axiosInstance.post<unknown>('/api/v1/fx/currencies/convert', body);
        return parseFxConvertWithSignalIsolation(response.data);
    }

    function applyBackendSignalResults(configs: SignalConfig[], requestVersion: number, results: BackendSignalResult[]) {
        const plan = buildBackendSignalRequestPlan(configs, signalDefinitions);
        const mapped = mapSignalInstanceResults(configs, plan, results);
        if (signalResultState.apply(requestVersion, mapped)) {
            signalInstanceResults = [...signalResultState.values()];
        }
    }

    /**
     * `silent`: the reload after a price catch-up (Y5-1) — the chart and the signals on screen stay as they are and nothing says
     * the page is busy (no `loading`, no `signalsLoading`): it is not a load the user asked for.
     */
    async function loadChartData(requestedSignalConfigs: SignalConfig[] = deps.signals(), propagateError = false, silent = false) {
        lastChartLoadAskedServer = false;
        if (!deps.mounted()) return;
        const {canonicalSlug: slug, urlBase: base, urlQuote: quote, inverted, canonicalBase, canonicalQuote} = deps.pair();
        // FB-7b: «All» still pending and the pair's first day already known this session: start from it, and from the cache
        if (deps.period().maxPending) {
            const knownFirstDay = firstDateOf('fx', slug);
            if (knownFirstDay !== undefined) deps.adoptFirstDay(knownFirstDay);
        }
        // FB-7b: «All» pending, its first day unknown: the rates are asked from the sentinel `min` (the server answers the pair's first
        // stored day, whatever its year), never from a made-up start; the store cannot answer a start it does not know
        const {start, end, maxPending: askedFromMin} = deps.period();
        const sessionGeneration = getClientSessionGeneration();
        const loadVersion = ++chartLoadVersion;
        const current = () => deps.mounted() && loadVersion === chartLoadVersion && isClientSessionCurrent(sessionGeneration) && deps.pair().canonicalSlug === slug && deps.pair().urlBase === base && deps.pair().urlQuote === quote;
        const discardObsoleteResponse = () => {
            if (current()) return false;
            if (deps.mounted() && isClientSessionCurrent(sessionGeneration)) discardedChartLoads += 1;
            return true;
        };
        error = null;
        const store = getFxStore(slug);
        const gaps = askedFromMin ? [{start, end}] : store.getMissingIntervals(start, end);
        const hasCachedRange = gaps.length === 0;
        // A store a catch-up marked stale that still holds points for the range (Y5-1, D3): they go on screen at once and the rates
        // are asked in background, with no loading state.
        const staleHeld = !hasCachedRange && store.isStale ? store.getRange(start, end).data : [];
        const staleShown = staleHeld.length > 0;
        const requestPlan = buildBackendSignalRequestPlan(requestedSignalConfigs, signalDefinitions);
        const requestVersion = signalResultState.beginRequest();
        const withSignals = requestPlan.requests.length > 0;

        if (hasCachedRange) {
            chartData = store.getRange(start, end).data;
            if (chartData.length === 0) error = '_i18n:fxDetail.noData';
            deps.resolveMaxStart();
        } else if (staleShown && (!silent || chartData.length === 0)) {
            // A silent reload of the range already on screen leaves the chart alone; a return to the page, or another range, shows them.
            chartData = staleHeld;
        }

        if (!withSignals && hasCachedRange) {
            applyBackendSignalResults(requestedSignalConfigs, requestVersion, []);
            signalRequestFailed = false;
            loading = false;
            signalsLoading = false;
            return;
        }

        // Keep gap requests canonical; only signal requests follow the displayed orientation.
        const ranges = withSignals ? [{start, end}] : gaps;
        const requestBody: FxConvertBulkBody = ranges.map((range) => ({
            from_amount: {code: withSignals ? base : canonicalBase, amount: '1'},
            to: withSignals ? quote : canonicalQuote,
            date_range: {start: askedFromMin ? ('min' as const) : range.start, end: range.end},
            ...(withSignals ? {signals: requestPlan.requests} : {}),
        }));
        // N64: the same signal request, answered over the same rates (the generation of the pair's store, read now), comes
        // back from the signal cache while the rates cover the range: no request, no spinner, no token (Q1). Any
        // invalidation of the store — Refresh, a sync, a catch-up marking it stale (Q2) — misses.
        const answerKey = withSignals ? canonicalCacheKey(requestBody) : null;
        const answerGenerations = [store.generation];
        const cachedSignalResults = answerKey !== null && hasCachedRange ? fxSignalAnswers.get(answerKey, answerGenerations) : null;
        if (cachedSignalResults !== null) {
            applyBackendSignalResults(requestedSignalConfigs, requestVersion, cachedSignalResults);
            signalRequestFailed = false;
            loading = false;
            signalsLoading = false;
            return;
        }

        if (!silent) loading = !hasCachedRange && !staleShown;
        signalRequestFailed = false;
        signalsLoading = !silent && withSignals;
        lastChartLoadAskedServer = true;
        try {
            const response = await convertBulkWithSignalIsolation(requestBody);
            if (discardObsoleteResponse()) return;
            const canonicalPoints = apiResultsToCanonicalFxDataPoints(response.results, withSignals && inverted);
            if (canonicalPoints.length > 0) {
                store.merge(canonicalPoints);
            }
            // From the first day the server held, when the rates were asked from `min`: nothing exists before it, and the placeholder
            // start the page waits on was never asked
            const firstDay = askedFromMin && canonicalPoints.length > 0 ? canonicalPoints.reduce((earliest, point) => (point.date < earliest ? point.date : earliest), canonicalPoints[0].date) : null;
            for (const range of ranges) store.markFetched(firstDay ?? range.start, range.end);
            if (firstDay !== null) rememberFirstDate('fx', slug, firstDay);
            chartData = store.getRange(firstDay ?? start, end).data;

            const signalGroup = withSignals ? response.signal_results?.find((group) => group.request_index === 0) : undefined;
            // X-R16: an invalid signal result fails the signals only, as a failed request does: nothing applied, the banner
            // says so. The rates are already in the cache (the answer is read with signal isolation), and «All» resolves below.
            let signalResults: BackendSignalResult[] | null = null;
            try {
                signalResults = parseBackendSignalResults(signalGroup?.signals);
            } catch (signalError) {
                console.error('Invalid FX signal results:', signalError);
                signalRequestFailed = withSignals;
            }
            if (signalResults !== null) {
                applyBackendSignalResults(requestedSignalConfigs, requestVersion, signalResults);
                // N64: only valid signal results are kept, never a failed request or an invalid answer.
                if (answerKey !== null) fxSignalAnswers.set(answerKey, answerGenerations, signalResults);
            }
            if (chartData.length === 0 && !error) {
                error = '_i18n:fxDetail.noData';
            }
            deps.resolveMaxStart();
        } catch (e: any) {
            if (discardObsoleteResponse()) return;
            signalRequestFailed = withSignals;
            const existingData = store.getRange(start, end).data;
            if (!withSignals) {
                if (e?.response?.status === 404) {
                    for (const gap of gaps) store.markFetched(gap.start, gap.end);
                } else {
                    console.error('Failed to load FX chart range:', e);
                }
                chartData = existingData;
                if (chartData.length === 0) error = '_i18n:fxDetail.noData';
                applyBackendSignalResults(requestedSignalConfigs, requestVersion, []);
                deps.resolveMaxStart();
            } else if (existingData.length > 0) {
                chartData = existingData;
            } else if (e?.response?.status === 404) {
                chartData = [];
                store.invalidateRange(start, end);
                error = '_i18n:fxDetail.noData';
            } else {
                console.error('Failed to load chart data:', e);
                chartData = [];
                error = e?.message || get(t)('fxDetail.loadFailed');
            }
            if (propagateError && e?.response?.status !== 404) throw e;
        } finally {
            if (current()) {
                loading = false;
                signalsLoading = false;
            }
        }
    }

    return {
        /** The points of the pair over the period on screen, in the direction the store keeps them. */
        get chartData() {
            return chartData;
        },
        /** Responses dropped because the page had moved on: the tests read it to know a late answer was seen. */
        get discardedChartLoads() {
            return discardedChartLoads;
        },
        get loading() {
            return loading;
        },
        get error() {
            return error;
        },
        get signalDefinitions() {
            return signalDefinitions;
        },
        get signalInstanceResults() {
            return signalInstanceResults;
        },
        get signalCatalogFailed() {
            return signalCatalogFailed;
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
        /** The version of the last load: a load that finds it moved is not wanted any more. */
        get version() {
            return chartLoadVersion;
        },
        /** Whatever is still on its way is not wanted any more (the page is left, or a sync is announced). */
        invalidate(): void {
            chartLoadVersion += 1;
        },
        /** The reader closes the error line. */
        dismissError(): void {
            error = null;
        },
        /** The first load failed: the page says it and stops showing its loading state. */
        failInitialization(message: string): void {
            error = message;
            loading = false;
            signalsLoading = false;
        },
        /** The page moved to another pair: nothing of the pair before stays on screen. */
        clearForPair(): void {
            chartData = [];
            signalInstanceResults = [];
        },
        loadFxSignalDefinitions,
        loadChartData,
    };
}
