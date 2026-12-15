/**
 * What the asset list page asks for the prices of its cards, and what it does with the answers (Z-29b).
 *
 * - `fetchPriceSeries`: each card asks for the series its plot takes (one point a day, a week or a month), and each
 *   comparison target for the same buckets; only what the reduced cache does not hold, or holds for another step or
 *   stale, is asked. The rolling return of the cards in that view, and of the FX pairs they compare, is read too.
 * - `assetWithEntry`: the card on screen from a series the backend sampled for it.
 * - `cardCalendarReturn`, `cardCalendarOverlays`: what a card in the rolling-return view draws.
 *
 * The page owns the state (`$state`) and hands it in as getters (and setters where this module writes); what only this
 * module needs, the request counters of the compared FX pairs, it keeps itself.
 *
 * @module features/assets/list/assetListPrices
 */

import {zodiosApi, axiosInstance} from '$lib/api';
import {getClientSessionGeneration, isClientSessionCurrent} from '$lib/stores/app/clientSession';
import {toasts} from '$lib/stores/app/toastStore.svelte';
import {type ChartSettings, effectiveCalendarReturnWindow, getSettingsForPair, getSettingsVersion} from '$lib/stores/chartSettingsStore.svelte';
import {CALENDAR_RETURN_INSTANCE_ID, CALENDAR_RETURN_SIGNAL_CODE, emptyCalendarReturnView, extractCalendarReturnView, type CalendarReturnView} from '$lib/features/signals/calendarReturn';
import {calendarReturnRangeDays, calendarReturnWindowDays} from '$lib/components/charts/calendarReturnWindow';
import {formatSignalProblem} from '$lib/features/signals/components/chartSignalsHelpers';
import {todayIso} from '$lib/utils/dateOnly';
import {buildBackendSignalRequestPlan, mapSignalInstanceResults, type RenderedSignal, type SignalConfig, type SignalDefinition, type SignalInstanceResult, type SignalResultState} from '$lib/features/signals';
import {renderCalendarComparisons, renderCalendarPairComparisons} from '$lib/features/signals/chartSignalRendering';
import {reducedPrices, type ReducedEntry} from '$lib/features/assets/reducedPriceCache';
import {buildReducedQuery, comparisonTargetIds, estimateEntryDays, type CardQueryInput} from '$lib/utils/reducedPriceQuery';
import {DEFAULT_COMPACT_PLOT_WIDTH_PX, compactMaxPoints, type ChartResolution} from '$lib/components/charts/timeSeriesAggregation';
import {processPriceItemsInParallel} from '$lib/workers/priceProcessingPool';
import {MIN_START, sendBulkBatches} from '$lib/api/bulkBatches';
import {buildListFxPairComparisonQuery, estimateListFxPairDays, listFxPairComparisonViews} from '$lib/features/signals/crossTypeCalendar';
import {problemTranslator} from '$lib/features/signals/pageSignalHelpers';
import {splitHeldComparedPairs} from '$lib/features/signals/calendarReturnAnswers';
import {fxPairTargetsOf} from '$lib/features/assets/detail/assetDetailChartRequest';
import {bulkRefusalMessage} from '$lib/api/bulkRefusal';
import type {ProcessedAssetResult} from '$lib/workers/priceProcessing.worker';
import {_ as t} from '$lib/i18n';
import {get} from 'svelte/store';
import type {DerivedBase} from '$lib/features/assets/assetPriceDerived';

/** A list asset as the page holds it. */
export interface AssetInfo {
    id: number;
    display_name: string;
    currency: string;
    icon_url?: string | null;
    asset_type?: string | null;
    provider_code?: string | null;
    active: boolean;
    /** Eligible as a comparison benchmark: the comparison picker lists these first (Y5-F4). */
    is_benchmark?: boolean;
    quote_base_quantity?: number | null;
    /** The user's own link for the asset (notes, a dashboard): read by the bulk edit. */
    user_url?: string | null;
    tx_count?: number;
    /** The transactions in the brokers the user can see (Seg.2): the Tx column and the card's «N tx». */
    tx_count_visible?: number;
    /** A positive quantity is held **now** in a broker the user owns (Risk, `FAinfoResponse`). */
    held_by_me?: boolean;
    /** A positive quantity is held **now** in a broker the user does not own. */
    held_by_others?: boolean;
}

export interface AssetState extends AssetInfo {
    lastPrice: number | null;
    /** The card's series, as the backend sampled it for the card's plot (Z-29b): one point a day, a week or a month. */
    chartData: Array<{date: string; value: number; staleDays?: number}>;
    /** The step of `chartData`: `daily`, or `weekly` or `monthly` when the card's plot is narrower than its days. */
    resolution?: ChartResolution;
    /** The point on the fill's first day (`sample_bounds.first`, else the first price): the base of the percentage view and of the line's colour. */
    base?: DerivedBase | null;
    loadingPrices: boolean;
}

/** The page's state and calls this module needs. */
export interface AssetListPricesInput {
    assets: AssetState[];
    refreshing: boolean;
    calendarByCard: Map<number, {own: CalendarReturnView; targets: Map<number, CalendarReturnView>}>;
    calendarPairsByCard: Map<number, Map<string, CalendarReturnView>>;
    signalRequestFailed: boolean;
    signalResultsByAsset: Map<number, SignalInstanceResult[]>;
    targetSamples: Map<string, ReducedEntry>;
    readonly dateStart: string;
    readonly dateEnd: string;
    /** «All» is pending: the first days are not known yet. */
    readonly isMaxPending: boolean;
    readonly plotWidths: Map<number, number>;
    readonly signalDefinitions: SignalDefinition[];
    adoptKnownFirstDays(): void;
    firstDayOf(asset: AssetState): string | undefined;
    resolveMaxStartFromAssets(): void;
    resultStateForAsset(assetId: number): SignalResultState;
    scheduleWidthReload(assetIds: Iterable<number>): void;
}

export function createAssetListPrices(input: AssetListPricesInput) {
    /** The request of each card's compared FX pairs that may still settle it, and the counter that numbers them. */
    const calendarPairRequestOfCard = new Map<number, number>();
    let calendarPairSeq = 0;

    /**
     * The point of an asset's card on screen from a series the backend sampled for it (or none: what the card already drew
     * stays, a stale-but-valid previous read included, and only its loading flag clears).
     */
    function assetWithEntry(asset: AssetState, entry: ReducedEntry | null): AssetState {
        if (!entry || entry.derived.chartData.length === 0) return {...asset, loadingPrices: false};
        return {...asset, ...entry.derived, resolution: entry.resolution, loadingPrices: false};
    }

    /**
     * The rolling return a card in that view asks (Y-40): over the window in force for the range on screen — the one chosen,
     * else the largest preset that fits it.
     */
    function calendarReturnRequest(settings: ChartSettings, start: string, end: string) {
        const windowDays = calendarReturnWindowDays(effectiveCalendarReturnWindow(settings, calendarReturnRangeDays(start, end))) ?? 30;
        return {instance_id: CALENDAR_RETURN_INSTANCE_ID, signal_code: CALENDAR_RETURN_SIGNAL_CODE, params: {window_days: windowDays}};
    }

    /** A card's rolling return, with the detail's message when the backend has none (V-7 a). */
    function cardCalendarReturn(assetId: number) {
        const view = input.calendarByCard.get(assetId)?.own ?? emptyCalendarReturnView('loading');
        const problemMessage = view.problem ? formatSignalProblem(view.problem, problemTranslator(get(t)), (field) => get(t)(`signals.dataFields.${field}`)) : view.state === 'error' ? get(t)('chartSettings.signalResultsUnavailable') : null;
        return {state: view.state, points: view.points, problemCode: view.problem?.code ?? null, problemMessage};
    }

    /** A card's comparisons in the rolling-return view: their targets' returns (V-5 a), drawn as the detail draws them, the compared FX pairs' too (FB-11). */
    function cardCalendarOverlays(assetId: number): RenderedSignal[] {
        const settings = getSettingsForPair(`asset-${assetId}`, 'assets');
        const views = input.calendarByCard.get(assetId)?.targets;
        const target = (id: number) => {
            const asset = input.assets.find((item) => item.id === id);
            return asset ? {displayName: asset.display_name, iconUrl: asset.icon_url, assetType: asset.asset_type} : null;
        };
        const assetLines = views ? renderCalendarComparisons(settings.signals, views, target, (id) => get(t)('chartSettings.signals.assetFallback', {values: {id: String(id)}}), assetId) : [];
        const pairViews = input.calendarPairsByCard.get(assetId);
        return pairViews ? [...assetLines, ...renderCalendarPairComparisons(settings.signals, pairViews)] : assetLines;
    }

    /**
     * FB-11 follow-up: the rolling return of the FX pairs the cards in that view compare, asked of `POST /fx/currencies/convert` in one
     * request for the whole list (the batches the caps need), apart from the cards' own request. Never throws: a failure marks each
     * compared pair of the cards `error`; an answer the page has moved past, or a session that ended, is dropped.
     */
    async function fetchCalendarPairs(only?: ReadonlySet<number>) {
        void getSettingsVersion();
        const sessionGeneration = getClientSessionGeneration();
        const requestId = ++calendarPairSeq;
        const rangeStart = input.isMaxPending ? MIN_START : input.dateStart;
        const cards: Array<{cardKey: string; start: string; end: string; windowDays: number; pairTargets: ReturnType<typeof fxPairTargetsOf>}> = [];
        const next = new Map(input.calendarPairsByCard);
        for (const asset of input.assets) {
            if (only && !only.has(asset.id)) continue;
            const settings = getSettingsForPair(`asset-${asset.id}`, 'assets');
            if (settings.primaryView !== 'calendar-return') {
                next.delete(asset.id);
                continue;
            }
            const pairTargets = fxPairTargetsOf(settings.signals);
            if (pairTargets.length === 0) {
                next.delete(asset.id);
                continue;
            }
            calendarPairRequestOfCard.set(asset.id, requestId);
            cards.push({cardKey: String(asset.id), start: rangeStart, end: input.dateEnd, windowDays: calendarReturnRequest(settings, input.dateStart, input.dateEnd).params.window_days, pairTargets});
        }
        input.calendarPairsByCard = next;
        if (cards.length === 0) return;

        // What the session already holds is drawn at once; only the rest is asked.
        const split = splitHeldComparedPairs(buildListFxPairComparisonQuery(cards), (entry) => entry.request);
        const settle = (byCard: Map<string, Map<string, CalendarReturnView>>) => {
            if (sessionGeneration !== getClientSessionGeneration() || !isClientSessionCurrent(sessionGeneration)) return;
            const settled = new Map(input.calendarPairsByCard);
            for (const card of cards) {
                const id = Number(card.cardKey);
                if (calendarPairRequestOfCard.get(id) !== requestId) continue;
                settled.set(id, byCard.get(card.cardKey) ?? new Map());
            }
            input.calendarPairsByCard = settled;
        };
        if (split.missing.length === 0) {
            settle(listFxPairComparisonViews(split.held));
            return;
        }
        try {
            const outcome = await sendBulkBatches(
                split.missing,
                (entry) => estimateListFxPairDays(entry, todayIso()),
                (batch) => zodiosApi.convert_currency_bulk_api_v1_fx_currencies_convert_post(batch.map((entry) => entry.request)),
            );
            if (outcome.failed) console.error('Failed to fetch the compared FX pairs of the cards:', outcome.error);
            const answers = outcome.answers.map(({batch, answer}) => ({entries: batch.items, answer}));
            if (isClientSessionCurrent(sessionGeneration)) split.keep(answers);
            settle(listFxPairComparisonViews([...split.held, ...answers]));
        } catch (requestError) {
            console.error('Failed to fetch the compared FX pairs of the cards:', requestError);
            const byCard = listFxPairComparisonViews(split.held);
            for (const {cardKey, configId} of split.missing.flatMap((entry) => entry.owners)) byCard.set(cardKey, (byCard.get(cardKey) ?? new Map()).set(configId, emptyCalendarReturnView('error')));
            settle(byCard);
        }
    }

    /**
     * The prices and backend signals of the cards (Z-29b). Each card asks for the series its plot takes, one point a day, a
     * week or a month (`max_points` from its measured width; `utils/reducedPriceQuery.ts`), and each comparison target for
     * the same buckets (`sample_like`). Only what the reduced cache (`features/assets/reducedPriceCache.ts`) does not hold, or holds
     * for another step or stale, is asked; the answers go to the cache and the cards draw them as they are. `only` limits it
     * to some cards: a settings change reloads its own card, a width that changes the step its own.
     */
    async function fetchPriceSeries(only?: ReadonlySet<number>, silent = false) {
        await Promise.all([fetchOwnPriceSeries(only, silent), fetchCalendarPairs(only)]);
    }

    async function fetchOwnPriceSeries(only?: ReadonlySet<number>, silent = false) {
        if (input.assets.length === 0) return;
        void getSettingsVersion();

        input.adoptKnownFirstDays();
        const wanted = only ? input.assets.filter((asset) => only.has(asset.id)) : input.assets;
        if (wanted.length === 0) return;
        const wantedIds = new Set(wanted.map((asset) => asset.id));
        const listedIds = new Set(input.assets.map((asset) => asset.id));
        // The range the answers belong to: the page may move on while the request is in flight.
        const rangeStart = input.dateStart;
        const rangeEnd = input.dateEnd;
        // FB-7b: «All» pending, the first days unknown: each card is asked from the sentinel `min` (the server answers each asset's
        // first stored day, whatever its year), never from a made-up start; the answers are filed under the range «All» settles on
        const askedFromMin = input.isMaxPending;

        const cards: CardQueryInput[] = [];
        const cached = new Map<number, ReducedEntry>();
        const needFetchIds = new Set<number>();
        const requestContexts = new Map<
            number,
            {
                configs: SignalConfig[];
                plan: ReturnType<typeof buildBackendSignalRequestPlan>;
                requestVersion: number;
            }
        >();
        const nextSignalResults = new Map(input.signalResultsByAsset);
        const nextTargetSamples = new Map(input.targetSamples);
        /** The cards in the rolling-return view (Y-40): each asks its return, and its comparisons' on its buckets. */
        const calendarCards = new Set<number>();

        for (const asset of wanted) {
            const settings = getSettingsForPair(`asset-${asset.id}`, 'assets');
            const calendarRequest = settings.primaryView === 'calendar-return' ? calendarReturnRequest(settings, rangeStart, rangeEnd) : null;
            if (calendarRequest) calendarCards.add(asset.id);
            // V-5 a: in the rolling-return view the comparisons are the only signals; the others stay saved and are not asked.
            const configs = calendarRequest ? [] : settings.signals;
            const plan = buildBackendSignalRequestPlan(configs, input.signalDefinitions);
            const state = input.resultStateForAsset(asset.id);
            const requestVersion = state.beginRequest();
            requestContexts.set(asset.id, {configs, plan, requestVersion});

            const plotWidthPx = input.plotWidths.get(asset.id) ?? DEFAULT_COMPACT_PLOT_WIDTH_PX;
            const own = reducedPrices.getCard(asset.id, rangeStart, rangeEnd, compactMaxPoints(plotWidthPx));
            const needsPrice = own === null || own.stale;
            if (own) cached.set(asset.id, own);
            if (needsPrice) needFetchIds.add(asset.id);

            const targetIds = comparisonTargetIds(settings.signals, asset.id).filter((id) => listedIds.has(id));
            const prefix = `${asset.id}|`;
            for (const key of [...nextTargetSamples.keys()]) {
                if (key.startsWith(prefix) && !targetIds.includes(Number(key.slice(prefix.length)))) nextTargetSamples.delete(key);
            }
            const targets = targetIds.map((assetId) => {
                const sample = own ? reducedPrices.getTarget(assetId, asset.id, rangeStart, rangeEnd, own.resolution) : null;
                if (sample) nextTargetSamples.set(`${asset.id}|${assetId}`, sample);
                return {assetId, needsRead: needsPrice || sample === null || sample.stale};
            });
            cards.push({
                assetId: asset.id,
                plotWidthPx,
                start: askedFromMin ? MIN_START : rangeStart,
                end: rangeEnd,
                needsPrice,
                signals: calendarRequest ? [calendarRequest] : plan.requests,
                targets,
                // The comparisons' returns in the card's currency, as the detail page asks them.
                ...(calendarRequest ? {calendar: {signals: [calendarRequest], targetCurrency: asset.currency}} : {}),
            });
        }

        // The cards leaving the rolling-return view drop their returns; those in it keep theirs on screen while the new ones load.
        const nextCalendar = new Map(input.calendarByCard);
        for (const asset of wanted) {
            const previous = nextCalendar.get(asset.id);
            if (!calendarCards.has(asset.id)) nextCalendar.delete(asset.id);
            else nextCalendar.set(asset.id, {own: {...(previous?.own ?? emptyCalendarReturnView()), state: silent && previous ? previous.own.state : 'loading'}, targets: previous?.targets ?? new Map()});
        }
        input.calendarByCard = nextCalendar;

        const entries = buildReducedQuery(cards);
        const sentCardIds = new Set(entries.map((entry) => entry.cardId));
        // A card with nothing to ask has no backend signals either: its signal results are emptied, as for a card without any.
        for (const [assetId, context] of requestContexts) {
            if (sentCardIds.has(assetId)) continue;
            const state = input.resultStateForAsset(assetId);
            const mapped = mapSignalInstanceResults(context.configs, context.plan, []);
            if (state.apply(context.requestVersion, mapped)) {
                nextSignalResults.set(assetId, [...state.values()]);
            }
        }

        // If everything is cached and no backend signals are selected, update instantly.
        if (entries.length === 0) {
            input.assets = input.assets.map((asset) => (wantedIds.has(asset.id) ? assetWithEntry(asset, cached.get(asset.id) ?? null) : asset));
            input.signalResultsByAsset = nextSignalResults;
            input.targetSamples = nextTargetSamples;
            input.signalRequestFailed = false;
            input.resolveMaxStartFromAssets();
            return;
        }

        input.refreshing = true;
        input.signalRequestFailed = false;
        // A silent reload (a catch-up) leaves the cards as they are: the page does not say it is busy. Otherwise a card whose cached series a
        // catch-up marked stale shows it at once, and the read goes on in background with no skeleton (Y5-1, D3); the others load as before.
        if (!silent) input.assets = input.assets.map((a) => (wantedIds.has(a.id) ? (needFetchIds.has(a.id) && (cached.get(a.id)?.derived.chartData.length ?? 0) > 0 ? assetWithEntry(a, cached.get(a.id)!) : {...a, loadingPrices: needFetchIds.has(a.id)}) : a));

        try {
            // One request for the cards with something to ask while it stays under the backend's caps: the backend then runs
            // one SQL query for all of them. A larger list is split into batches (lot Z-27, `lib/api/bulkBatches.ts`) cut
            // between cards, never between a card and its targets (they name its `key`), sent one after the other and applied
            // together at the end. Each batch uses axiosInstance directly (bypassing Zodios' automatic response validation)
            // so its raw, not-yet-validated body can be handed to the shared worker pool: validating + computing derived
            // state for every asset in one synchronous main-thread block was what monopolized the thread long enough to
            // delay click/navigation handling on large "ALL date range" loads.
            const today = todayIso();
            const outcome = await sendBulkBatches(
                entries,
                (entry) => estimateEntryDays(entry, today),
                async (batch) => {
                    const rawResponse = await axiosInstance.post(
                        '/api/v1/assets/prices/query',
                        batch.map((entry) => entry.item),
                    );
                    const rawItems: unknown[] = rawResponse.data?.items ?? [];
                    return processPriceItemsInParallel(rawItems);
                },
                {groupOf: (entry) => entry.group},
            );
            const invalidItemErrors = outcome.answers.flatMap(({answer}) => answer.invalidItemErrors);
            if (invalidItemErrors.length > 0) {
                console.error('Some price-query items failed validation:', invalidItemErrors);
            }
            // The cards of a batch that got no answer are left as the catch below leaves them:
            // their cache kept, their signals untouched and reported as failed.
            const answeredCardIds = new Set(outcome.answers.flatMap(({batch}) => batch.items.map((entry) => entry.cardId)));
            const unansweredCardIds = new Set([...sentCardIds].filter((assetId) => !answeredCardIds.has(assetId)));
            if (outcome.failed) {
                console.error('Failed to fetch prices bulk:', outcome.error);
                // X-R58: a request the backend refused as too large is said, not left as cards without prices.
                const refusal = bulkRefusalMessage(outcome.error, get(t));
                if (refusal !== null) toasts.error(refusal);
            }
            const sentContexts = [...requestContexts].filter(([assetId]) => sentCardIds.has(assetId));
            const anySignals = sentContexts.some(([, context]) => context.plan.requests.length > 0);
            const unansweredSignals = sentContexts.some(([assetId, context]) => unansweredCardIds.has(assetId) && context.plan.requests.length > 0);
            input.signalRequestFailed = (invalidItemErrors.length > 0 && anySignals) || unansweredSignals;

            // Put what was read into the cache (cheap: Map.set calls); a result is tied to its entry by its position in the batch.
            // Asked from `min`, the answers belong to the range «All» is about to settle on: the oldest first day of the listed assets.
            let filedStart = rangeStart;
            if (askedFromMin) {
                const readFirstDays = new Map<number, string>();
                for (const {batch, answer} of outcome.answers) {
                    for (const result of answer.results) {
                        const entry = batch.items[result.requestIndex];
                        if (entry?.role !== 'card' || !entry.item.include_price) continue;
                        const first = result.derived.base?.date ?? result.derived.chartData[0]?.date;
                        if (first) readFirstDays.set(entry.cardId, first);
                    }
                }
                const firstDays = input.assets.map((asset) => readFirstDays.get(asset.id) ?? input.firstDayOf(asset)).filter((day): day is string => !!day);
                if (firstDays.length > 0) filedStart = firstDays.reduce((min, day) => (day < min ? day : min));
            }
            const read = new Map<number, ReducedEntry>();
            const signalsByCard = new Map<number, ProcessedAssetResult['signals']>();
            const calendarTargets = new Map<number, Map<number, CalendarReturnView>>();
            for (const {batch, answer} of outcome.answers) {
                for (const result of answer.results) {
                    const entry = batch.items[result.requestIndex];
                    if (!entry) continue;
                    if (entry.role === 'target' && calendarCards.has(entry.cardId)) {
                        // A comparison's return, asked without prices: its sample in the cache is not touched.
                        if (!calendarTargets.has(entry.cardId)) calendarTargets.set(entry.cardId, new Map());
                        calendarTargets.get(entry.cardId)!.set(entry.targetId!, extractCalendarReturnView(result.signals, CALENDAR_RETURN_INSTANCE_ID));
                        continue;
                    }
                    if (entry.role === 'target') {
                        nextTargetSamples.set(`${entry.cardId}|${entry.targetId}`, reducedPrices.putTarget(entry.targetId!, entry.cardId, filedStart, rangeEnd, {resolution: result.resolution, derived: result.derived}));
                        continue;
                    }
                    signalsByCard.set(entry.cardId, result.signals);
                    // An item without prices (its signals only, or a step for its targets) has no series to keep.
                    if (entry.item.include_price) read.set(entry.cardId, reducedPrices.putCard(entry.cardId, filedStart, rangeEnd, {resolution: result.resolution, derived: result.derived}));
                }
            }

            for (const [assetId, context] of sentContexts) {
                if (unansweredCardIds.has(assetId)) continue;
                const state = input.resultStateForAsset(assetId);
                const mapped = mapSignalInstanceResults(context.configs, context.plan, signalsByCard.get(assetId) ?? []);
                if (state.apply(context.requestVersion, mapped)) {
                    nextSignalResults.set(assetId, [...state.values()]);
                }
            }
            input.signalResultsByAsset = nextSignalResults;
            input.targetSamples = nextTargetSamples;
            const answeredCalendar = new Map(input.calendarByCard);
            for (const assetId of calendarCards) {
                const previous = answeredCalendar.get(assetId);
                if (!previous) continue;
                answeredCalendar.set(assetId, unansweredCardIds.has(assetId) ? {own: {...previous.own, state: 'error'}, targets: previous.targets} : {own: extractCalendarReturnView(signalsByCard.get(assetId) ?? [], CALENDAR_RETURN_INSTANCE_ID), targets: calendarTargets.get(assetId) ?? new Map()});
            }
            input.calendarByCard = answeredCalendar;

            // The series read now, else the cached one (a card that asked only for its targets or signals).
            input.assets = input.assets.map((asset) => (wantedIds.has(asset.id) ? assetWithEntry(asset, read.get(asset.id) ?? cached.get(asset.id) ?? null) : asset));
            // As before a failure: «All» resolves only from a complete load, never from part of it.
            if (!outcome.failed) input.resolveMaxStartFromAssets();
        } catch (e: any) {
            console.error('Failed to fetch prices bulk:', e);
            input.signalRequestFailed = [...requestContexts.values()].some((context) => context.plan.requests.length > 0);
            const failedCalendar = new Map(input.calendarByCard);
            for (const assetId of calendarCards) {
                const previous = failedCalendar.get(assetId);
                if (previous) failedCalendar.set(assetId, {own: {...previous.own, state: 'error'}, targets: previous.targets});
            }
            input.calendarByCard = failedCalendar;
            // For cached assets, still use cached data; for others, clear loading
            input.assets = input.assets.map((a) => (wantedIds.has(a.id) ? assetWithEntry(a, cached.get(a.id) ?? null) : a));
        } finally {
            input.refreshing = false;
            // A card measured while this was in flight asked for its width then: look again.
            input.scheduleWidthReload([...input.plotWidths.keys()]);
        }
    }

    return {assetWithEntry, calendarReturnRequest, cardCalendarReturn, cardCalendarOverlays, fetchCalendarPairs, fetchPriceSeries, fetchOwnPriceSeries};
}
