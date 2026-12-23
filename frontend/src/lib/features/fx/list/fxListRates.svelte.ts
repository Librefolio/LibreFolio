/**
 * fxListRates.svelte.ts — the rates and signals of the cards of the FX list: one bulk read for the whole list, one pair's read
 * after its sync, and what a failed read leaves on screen.
 *
 * The page keeps the list of pairs and the period; this module reads them through getters, writes a pair's rates through
 * `setPair`/`setPairs`, and holds the backend's signal results by pair and whether their request failed. The functions are
 * used by their bare names (`const {fetchAllPairSeries} = rates`).
 *
 * @module features/fx/list/fxListRates
 */

import {bulkRefusalMessage} from '$lib/api/bulkRefusal';
import {MIN_START} from '$lib/api/bulkBatches';
import {withRequestId} from '$lib/api/requestIdMessage';
import {logLocalError} from '$lib/api/apiErrorConsole';
import {_} from '$lib/i18n';
import {isCardInverted} from '$lib/features/fx/fxCardInversionStore';
import {type FxDataPoint, type FxPairConfig, getFxStore, loadFxRatesAndSignalsBulk} from '$lib/features/fx/fxStoreRegistry';
import {buildBackendSignalRequestPlan, mapSignalInstanceResults, SignalResultState, type SignalConfig, type SignalDefinition, type SignalInstanceResult} from '$lib/features/signals';
import {getClientSessionGeneration, isClientSessionCurrent} from '$lib/stores/app/clientSession';
import {notify} from '$lib/stores/app/notify.svelte';
import {toasts} from '$lib/stores/app/toastStore.svelte';
import {getSettingsForPair, getSettingsVersion} from '$lib/stores/chartSettingsStore.svelte';
import {firstDateOf} from '$lib/stores/firstSeriesDates';
import type {Readable} from 'svelte/store';

/** The page's translator, as the `$_` store holds it. */
type Translate = typeof _ extends Readable<infer Formatter> ? Formatter : never;

/** A pair of the list, with the rates its card shows and whether they are on their way. */
export interface FxPairState {
    config: FxPairConfig;
    data: FxDataPoint[];
    loading: boolean;
}

/** What the page holds and the rates read: getters and setters, so that each read sees the page as it is now. */
export interface FxListRatesDeps {
    /** The pairs the list shows, in order; a pair's rates are written through the array itself, by index. */
    pairs: () => FxPairState[];
    /** Replaces the list of pairs. */
    setPairs: (next: FxPairState[]) => void;
    /** The period on screen; `maxPending`: «All» has not found its first day yet. */
    period: () => {start: string; end: string; maxPending: boolean};
    /** Whether the page is still on screen. */
    alive: () => boolean;
    /** The translator, asked each time a text is built, so that a change of language is seen. */
    t: () => Translate;
    /** The signal catalogue. */
    definitions: () => SignalDefinition[];
    /** «All» pending: take the first days this session already knows. */
    adoptKnownFirstDays: () => void;
    /** «All» pending: take the oldest first day of the rates now on screen. */
    resolveMaxStart: () => void;
    /** One pair's Δ columns, asked with its rates. */
    loadPairPeriodChanges: (index: number) => Promise<void>;
}

export function createFxListRates(deps: FxListRatesDeps) {
    let signalResultsByPair = $state(new Map<string, SignalInstanceResult[]>());
    let signalRequestFailed = $state(false);
    const signalResultStates = new Map<string, SignalResultState>();

    function resultStateForPair(slug: string): SignalResultState {
        let state = signalResultStates.get(slug);
        if (!state) {
            state = new SignalResultState();
            signalResultStates.set(slug, state);
        }
        return state;
    }

    /** `unread` is told a failure of the read that nothing else says: a 404 is an answer, a refusal has its own message. */
    async function fetchAllPairSeries(propagateError = false, silent = false, unread?: (failure: unknown) => void) {
        const sessionGeneration = getClientSessionGeneration();
        const current = () => deps.alive() && isClientSessionCurrent(sessionGeneration);
        if (!current() || deps.pairs().length === 0) return;
        void getSettingsVersion();
        deps.adoptKnownFirstDays();
        // FB-7b: «All» pending, the first days unknown: the rates are asked from the sentinel `min` (the server answers each pair's first
        // stored day, whatever its year), never from a made-up start; the stores are marked from the first rate that came
        const askedFromMin = deps.period().maxPending;

        const bulkRequests: Array<{
            slug: string;
            start: string;
            end: string;
            signals: ReturnType<typeof buildBackendSignalRequestPlan>['requests'];
            displayedInverted: boolean;
        }> = [];
        const needFetch: Array<{index: number; slug: string}> = [];
        const requestContexts = new Map<
            string,
            {
                configs: SignalConfig[];
                plan: ReturnType<typeof buildBackendSignalRequestPlan>;
                requestVersion: number;
            }
        >();
        const nextSignalResults = new Map(signalResultsByPair);

        for (let i = 0; i < deps.pairs().length; i++) {
            const pair = deps.pairs()[i];
            const store = getFxStore(pair.config.slug);
            const configs = getSettingsForPair(pair.config.slug, 'fx').signals;
            const plan = buildBackendSignalRequestPlan(configs, deps.definitions());
            const state = resultStateForPair(pair.config.slug);
            const requestVersion = state.beginRequest();
            requestContexts.set(pair.config.slug, {
                configs,
                plan,
                requestVersion,
            });

            // FB-7c: «All» pending, only a pair this session has no first day for is asked from `min` (a pair known to have no rate
            // too: never the 2000 placeholder); a pair with a first day starts from it, and from its store when that holds it. One
            // newcomer (a pair added meanwhile) never sends every pair back
            const knownFirstDay = askedFromMin ? firstDateOf('fx', pair.config.slug) : undefined;
            const pairFromMin = askedFromMin && knownFirstDay === undefined;
            const pairStart = knownFirstDay ?? deps.period().start;
            const needsRates = pairFromMin || store.getMissingIntervals(pairStart, deps.period().end).length > 0;
            if (!needsRates) {
                // Fast path: already cached — nothing to wait for, so clear the
                // per-card skeleton here too (this branch never reaches the bulk
                // call below, which is the only other place that clears it).
                deps.pairs()[i] = {...pair, data: store.getRange(pairStart, deps.period().end).data, loading: false};
            } else {
                needFetch.push({index: i, slug: pair.config.slug});
                // A store a catch-up marked stale that still holds points for the range (Y5-1, D3): they go on screen at once and the rates
                // are asked in background, with no skeleton. A silent reload of the range already on screen leaves the card as it is.
                const staleHeld = store.isStale ? store.getRange(deps.period().start, deps.period().end).data : [];
                deps.pairs()[i] = staleHeld.length > 0 ? {...pair, data: silent && pair.data.length > 0 ? pair.data : staleHeld, loading: false} : silent ? pair : {...pair, loading: true};
            }

            if (needsRates || plan.requests.length > 0) {
                bulkRequests.push({
                    slug: pair.config.slug,
                    start: pairFromMin ? MIN_START : pairStart,
                    end: deps.period().end,
                    signals: plan.requests,
                    displayedInverted: isCardInverted(pair.config.slug),
                });
            } else {
                const mapped = mapSignalInstanceResults(configs, plan, []);
                if (state.apply(requestVersion, mapped)) {
                    nextSignalResults.set(pair.config.slug, [...state.values()]);
                }
            }
        }

        if (bulkRequests.length === 0) {
            signalResultsByPair = nextSignalResults;
            signalRequestFailed = false;
            deps.resolveMaxStart();
            return;
        }

        // One bulk call for every pair needing rates and/or signals, in batches under the backend's caps (Z-27).
        signalRequestFailed = false;
        try {
            const bulkResult = await loadFxRatesAndSignalsBulk(bulkRequests);
            if (!current()) return;
            for (const [slug, context] of requestContexts) {
                const state = resultStateForPair(slug);
                const mapped = mapSignalInstanceResults(context.configs, context.plan, bulkResult.signalsBySlug.get(slug) ?? []);
                if (state.apply(context.requestVersion, mapped)) {
                    nextSignalResults.set(slug, [...state.values()]);
                }
            }
            signalResultsByPair = nextSignalResults;
            deps.setPairs(
                deps.pairs().map((pair) => ({
                    ...pair,
                    data: bulkResult.dataBySlug.get(pair.config.slug) ?? getFxStore(pair.config.slug).getRange(deps.period().start, deps.period().end).data,
                    loading: false,
                })),
            );
            deps.resolveMaxStart();
        } catch (requestError) {
            if (!current()) return;
            logLocalError('Failed to fetch FX rates/signals bulk:', requestError);
            // FB-7b: asked from `min`, the list goes in more batches than from a made-up start, and a batch whose pairs all have no
            // rate is answered 404, `All conversions failed`: the pairs of the batches that answered are already in their stores. A 404
            // is «no rates here», not a failure: those pairs stay without data, and «All» settles on the others'.
            if (askedFromMin && (requestError as {response?: {status?: number}})?.response?.status === 404) {
                for (const nf of needFetch) {
                    const stored = getFxStore(nf.slug);
                    deps.pairs()[nf.index] = {...deps.pairs()[nf.index], data: stored.getRange(firstDateOf('fx', nf.slug) ?? deps.period().end, deps.period().end).data, loading: false};
                }
                deps.resolveMaxStart();
                return;
            }
            // X-R58: a request the backend refused as too large is said, not left as cards without rates.
            const refusal = bulkRefusalMessage(requestError, deps.t());
            if (refusal !== null) toasts.error(refusal);
            signalRequestFailed = [...requestContexts.values()].some((context) => context.plan.requests.length > 0);
            // Fallback: whatever is cached, else what the card shows
            for (const nf of needFetch) {
                deps.pairs()[nf.index] = {...deps.pairs()[nf.index], data: ratesAfterFailure(nf.slug, deps.pairs()[nf.index].data, requestError), loading: false};
            }
            if (propagateError) throw requestError;
            if (refusal === null && !isNoRatesAnswer(requestError)) unread?.(requestError);
        }
    }

    /** The server answers 404 when a call holds no rate at all: an answer, not a failed read. */
    function isNoRatesAnswer(failure: unknown): boolean {
        return (failure as {response?: {status?: number}})?.response?.status === 404;
    }

    /**
     * The rates a card keeps when its read fails: those the store holds for the range asked, else what the card already shows of it.
     * A reload empties the store first, and what is on screen is not thrown away. «All» still pending has no first day yet.
     */
    function ratesAfterFailure(slug: string, shown: FxDataPoint[], failure: unknown): FxDataPoint[] {
        const stored = getFxStore(slug).getRange(deps.period().start, deps.period().end).data;
        if (stored.length > 0 || isNoRatesAnswer(failure)) return stored;
        return shown.filter((point) => (deps.period().maxPending || point.date >= deps.period().start) && point.date <= deps.period().end);
    }

    /** A reload the user asked for could not read the rates: the cards keep theirs, and the page says it. */
    function sayRatesNotReloaded(failure: unknown) {
        if (deps.alive()) notify({name: 'fx.rates.reload-failed', detail: {}, toast: {variant: 'error', message: withRequestId(deps.t(), deps.t()('fxDetail.loadFailed'), failure)}});
    }

    /** One pair's rates and signals, and its Δ columns, together. */
    async function fetchPairData(index: number, unread?: (failure: unknown) => void) {
        await Promise.all([fetchPairSeries(index, unread), deps.loadPairPeriodChanges(index)]);
    }

    async function fetchPairSeries(index: number, unread?: (failure: unknown) => void) {
        const pair = deps.pairs()[index];
        if (!pair) return;
        const store = getFxStore(pair.config.slug);
        const configs = getSettingsForPair(pair.config.slug, 'fx').signals;
        const plan = buildBackendSignalRequestPlan(configs, deps.definitions());
        const state = resultStateForPair(pair.config.slug);
        const requestVersion = state.beginRequest();
        // FB-7c: as in the bulk read, only a pair with no first day remembered this session is asked from `min`
        const knownFirstDay = deps.period().maxPending ? firstDateOf('fx', pair.config.slug) : undefined;
        const askedFromMin = deps.period().maxPending && knownFirstDay === undefined;
        const pairStart = knownFirstDay ?? deps.period().start;
        const needsRates = askedFromMin || store.getMissingIntervals(pairStart, deps.period().end).length > 0;

        if (!needsRates && plan.requests.length === 0) {
            deps.pairs()[index] = {...pair, data: store.getRange(pairStart, deps.period().end).data};
            const mapped = mapSignalInstanceResults(configs, plan, []);
            if (state.apply(requestVersion, mapped)) {
                signalResultsByPair = new Map(signalResultsByPair).set(pair.config.slug, [...state.values()]);
            }
            return;
        }

        deps.pairs()[index] = {...pair, loading: needsRates};

        try {
            const result = await loadFxRatesAndSignalsBulk([
                {
                    slug: pair.config.slug,
                    start: askedFromMin ? MIN_START : pairStart,
                    end: deps.period().end,
                    signals: plan.requests,
                    displayedInverted: isCardInverted(pair.config.slug),
                },
            ]);
            const mapped = mapSignalInstanceResults(configs, plan, result.signalsBySlug.get(pair.config.slug) ?? []);
            if (state.apply(requestVersion, mapped)) {
                signalResultsByPair = new Map(signalResultsByPair).set(pair.config.slug, [...state.values()]);
            }
            deps.pairs()[index] = {
                ...pair,
                data: result.dataBySlug.get(pair.config.slug) ?? store.getRange(deps.period().start, deps.period().end).data,
                loading: false,
            };
            signalRequestFailed = false;
        } catch (e: any) {
            signalRequestFailed = plan.requests.length > 0;
            deps.pairs()[index] = {...pair, data: ratesAfterFailure(pair.config.slug, pair.data, e), loading: false};
            if (!isNoRatesAnswer(e)) {
                logLocalError(`Failed to fetch data for ${pair.config.slug}:`, e);
            }
            const refusal = bulkRefusalMessage(e, deps.t());
            if (refusal !== null) toasts.error(refusal);
            else if (!isNoRatesAnswer(e)) unread?.(e);
        }
    }

    return {
        /** The backend's signal results of one pair. */
        resultsOf: (slug: string) => signalResultsByPair.get(slug) ?? [],
        /** Whether the last request that asked for signals failed. */
        get requestFailed() {
            return signalRequestFailed;
        },
        fetchAllPairSeries,
        fetchPairData,
        sayRatesNotReloaded,
    };
}
