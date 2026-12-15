/**
 * fxListCalendar.svelte.ts — the rolling return of the cards of the FX list (Y-40): the view each card shows, the return of
 * the pair and of the pairs and assets it compares, and the one the settings preview draws.
 *
 * The page draws and decides when to load; this module holds what the server answered (by card), drops an answer that a
 * newer request or a new session has passed, and builds what a card and the preview are given. The functions are used by
 * their bare names (`const {fetchCalendarReturns} = calendar`).
 *
 * @module features/fx/list/fxListCalendar
 */

import {zodiosApi} from '$lib/api';
import {bulkRefusalMessage} from '$lib/api/bulkRefusal';
import {MIN_START, sendBulkBatches} from '$lib/api/bulkBatches';
import {_} from '$lib/i18n';
import type {LineDataPoint} from '$lib/components/charts/LineChart.svelte';
import {calendarReturnRangeDays, calendarReturnWindowDays} from '$lib/components/charts/calendarReturnWindow';
import {DEFAULT_COMPACT_PLOT_WIDTH_PX} from '$lib/components/charts/timeSeriesAggregation';
import {isCardInverted} from '$lib/features/fx/fxCardInversionStore';
import type {RenderedSignal, SignalConfig} from '$lib/features/signals';
import {CALENDAR_RETURN_INSTANCE_ID, emptyCalendarReturnView, extractCalendarReturnView, type CalendarReturnView} from '$lib/features/signals/calendarReturn';
import {askMissing, splitHeldComparedAssets, splitHeldConversions} from '$lib/features/signals/calendarReturnAnswers';
import {formatSignalProblem} from '$lib/features/signals/components/chartSignalsHelpers';
import {buildListAssetComparisonQuery, estimateListAssetDays, listAssetComparisonViews, type ListAssetEntry} from '$lib/features/signals/crossTypeCalendar';
import {problemTranslator} from '$lib/features/signals/pageSignalHelpers';
import {renderCalendarComparisons, renderCalendarPairComparisons} from '$lib/features/signals/chartSignalRendering';
import {getClientSessionGeneration, isClientSessionCurrent} from '$lib/stores/app/clientSession';
import {toasts} from '$lib/stores/app/toastStore.svelte';
import {effectiveCalendarReturnWindow, getSettingsForPair, getSettingsVersion, setItemPrimaryView, setScopePrimaryView, type ChartPrimaryView} from '$lib/stores/chartSettingsStore.svelte';
import {todayIso} from '$lib/utils/dateOnly';
import {buildFxCalendarQuery, estimateFxCalendarDays, fxCalendarRequest, type FxCalendarCardInput, type FxCalendarEntry} from '$lib/utils/reducedFxQuery';
import {comparisonTargetIds} from '$lib/utils/reducedPriceQuery';
import type {Readable} from 'svelte/store';

/** The page's translator, as the `$_` store holds it. */
type Translate = typeof _ extends Readable<infer Formatter> ? Formatter : never;

/** What the page holds and the rolling returns read: getters, so that each read sees the page as it is now. */
export interface FxListCalendarDeps {
    /** The pairs the list shows, in order. */
    pairs: () => ReadonlyArray<{config: {slug: string; base: string; quote: string}}>;
    /** The period on screen; `maxPending`: «All» has not found its first day yet. */
    period: () => {start: string; end: string; maxPending: boolean};
    /** Whether the page is still on screen. */
    alive: () => boolean;
    /** The translator, asked each time a text is built, so that a change of language is seen. */
    t: () => Translate;
    /** The asset catalogue the compared assets are named from. */
    assets: () => ReadonlyArray<{id: number; display_name: string; icon_url?: string | null; asset_type?: string | null}>;
    /** The pair the settings dialog is configuring, or `null` for the list's own settings. */
    settingsTarget: () => string | null;
    /** The page's busy token around a load the user started. */
    track: (label: string, load: () => Promise<void>) => Promise<unknown>;
}

export function createFxListCalendar(deps: FxListCalendarDeps) {
    /** The rolling return of each card in that view, and its compared pairs' by signal id (Y-40), by pair. */
    let calendarBySlug = $state(new Map<string, {own: CalendarReturnView; targets: Map<string, CalendarReturnView>}>());
    /** The last request of each card's rolling return: an older answer arriving later is dropped. */
    const calendarRequestOfSlug = new Map<string, number>();
    let calendarRequestSeq = 0;
    /** FB-11 follow-up: the rolling return of the assets each card in that view compares, by asset id, by pair. */
    let calendarAssetsBySlug = $state(new Map<string, Map<number, CalendarReturnView>>());
    const calendarAssetRequestOfSlug = new Map<string, number>();
    let calendarAssetSeq = 0;
    let calendarAssetsLoading = $state(0);

    /** The view a card shows: its own saved one, else the FX list's (Y-40). */
    function cardPrimaryView(slug: string): ChartPrimaryView {
        void getSettingsVersion();
        return getSettingsForPair(slug, 'fx').primaryView;
    }

    /** The top bar (V-3 a): every card takes the view; the cards entering or leaving the rolling return ask it, or drop it. */
    function handleListPrimaryView(view: ChartPrimaryView) {
        const toCalendar = view === 'calendar-return';
        const changed = new Set(
            deps
                .pairs()
                .filter((pair) => (cardPrimaryView(pair.config.slug) === 'calendar-return') !== toCalendar)
                .map((pair) => pair.config.slug),
        );
        setScopePrimaryView(view, 'fx');
        if (changed.size > 0) void deps.track('fx-view', () => fetchCalendarReturns(changed));
    }

    /** A card's button (V-1 a): that card keeps the view; entering or leaving the rolling return, it asks it, or drops it. */
    function handleCardPrimaryView(slug: string, view: ChartPrimaryView) {
        const wasCalendar = cardPrimaryView(slug) === 'calendar-return';
        setItemPrimaryView(slug, view, 'fx');
        if (wasCalendar !== (view === 'calendar-return')) void deps.track('fx-view', () => fetchCalendarReturns(new Set([slug])));
    }

    /** The FX pairs a card's `fx-pair` signals compare, the way each shows its pair. */
    function pairTargetsOf(configs: SignalConfig[]): FxCalendarCardInput['pairTargets'] {
        return configs.filter((config) => config.signalType === 'fx-pair' && config.params.pairSlug).map((config) => ({configId: config.id, pairSlug: String(config.params.pairSlug), inverted: Boolean(config.params._inverted)}));
    }

    /** The cards' rolling returns and their compared pairs', by entry, from the answers of a convert request (Y-40). */
    function calendarViewsOf(answers: ReadonlyArray<{batch: {items: readonly FxCalendarEntry[]}; answer: unknown}>) {
        const own = new Map<string, CalendarReturnView>();
        const targets = new Map<string, Map<string, CalendarReturnView>>();
        for (const {batch, answer} of answers) {
            // A request_index is local to the request that carried it: it points into that batch's entries.
            const groups: unknown[] = (answer as {signal_results?: unknown[]})?.signal_results ?? [];
            for (const group of groups) {
                const {request_index: index, signals} = group as {request_index?: number; signals?: unknown};
                const entry = typeof index === 'number' ? batch.items[index] : undefined;
                if (!entry) continue;
                const view = extractCalendarReturnView(signals, CALENDAR_RETURN_INSTANCE_ID);
                if (entry.role === 'card') own.set(entry.cardSlug, view);
                else if (entry.configId) {
                    if (!targets.has(entry.cardSlug)) targets.set(entry.cardSlug, new Map());
                    targets.get(entry.cardSlug)!.set(entry.configId, view);
                }
            }
        }
        return {own, targets};
    }

    /**
     * The rolling return of the cards in that view (Y-40), with their compared pairs', from the backend's sampled
     * conversions (Z-29fx, `utils/reducedFxQuery.ts`); the cards in another view drop theirs. `only` limits it to some cards.
     * The conversions' rates are not the cards' daily rates: they never reach the FX stores.
     */
    async function fetchCalendarReturns(only?: ReadonlySet<string>, silent = false) {
        await Promise.all([fetchOwnCalendarReturns(only, silent), fetchCalendarAssets(only)]);
    }

    /**
     * FB-11 follow-up: the rolling return of the assets the cards in that view compare, asked of `POST /assets/prices/query` in
     * one request for the whole list (a round per repeat of an asset over another window, and the batches the caps need), as the
     * FX detail asks them: no prices, no events, the asset's own currency, and no filter on the assets the Assets page lists.
     * Never throws: a failure marks each compared asset `error`; an answer the page has moved past, or a session that ended, is dropped.
     */
    async function fetchCalendarAssets(only?: ReadonlySet<string>) {
        const {start: dateStart, end: dateEnd, maxPending: isMaxPending} = deps.period();
        void getSettingsVersion();
        const sessionGeneration = getClientSessionGeneration();
        const requestId = ++calendarAssetSeq;
        const rangeDays = calendarReturnRangeDays(dateStart, dateEnd);
        const cards: Array<{cardKey: string; start: string; end: string; windowDays: number; assetIds: number[]}> = [];
        const next = new Map(calendarAssetsBySlug);
        for (const pair of deps.pairs()) {
            const slug = pair.config.slug;
            if (only && !only.has(slug)) continue;
            const settings = getSettingsForPair(slug, 'fx');
            const assetIds = settings.primaryView === 'calendar-return' ? comparisonTargetIds(settings.signals, 0) : [];
            if (assetIds.length === 0) {
                next.delete(slug);
                continue;
            }
            calendarAssetRequestOfSlug.set(slug, requestId);
            cards.push({cardKey: slug, start: isMaxPending ? MIN_START : dateStart, end: dateEnd, windowDays: calendarReturnWindowDays(effectiveCalendarReturnWindow(settings, rangeDays)) ?? 30, assetIds});
        }
        calendarAssetsBySlug = next;
        if (cards.length === 0) return;

        // What the session already holds is drawn at once; only the rest is asked.
        const split = splitHeldComparedAssets(buildListAssetComparisonQuery(cards));
        const settle = (byCard: Map<string, Map<number, CalendarReturnView>>) => {
            if (sessionGeneration !== getClientSessionGeneration() || !isClientSessionCurrent(sessionGeneration)) return;
            const settled = new Map(calendarAssetsBySlug);
            for (const card of cards) {
                if (calendarAssetRequestOfSlug.get(card.cardKey) !== requestId) continue;
                const views = new Map(card.assetIds.map((assetId) => [assetId, emptyCalendarReturnView('error')]));
                for (const [assetId, view] of byCard.get(card.cardKey) ?? []) views.set(assetId, view);
                settled.set(card.cardKey, views);
            }
            calendarAssetsBySlug = settled;
        };
        if (split.missing.length === 0) {
            settle(listAssetComparisonViews(split.held));
            return;
        }
        calendarAssetsLoading += 1;
        try {
            const today = todayIso();
            const rounds = new Map<number, ListAssetEntry[]>();
            for (const entry of split.missing) rounds.set(entry.round, [...(rounds.get(entry.round) ?? []), entry]);
            const answers: Array<{entries: readonly ListAssetEntry[]; answer: unknown}> = [];
            for (const roundEntries of rounds.values()) {
                const outcome = await sendBulkBatches(
                    roundEntries,
                    (entry) => estimateListAssetDays(entry, today),
                    (batch) => zodiosApi.query_prices_bulk_api_v1_assets_prices_query_post(batch.map((entry) => entry.item)),
                );
                if (outcome.failed) console.error('Failed to fetch the compared assets of the cards:', outcome.error);
                answers.push(...outcome.answers.map(({batch, answer}) => ({entries: batch.items, answer})));
            }
            if (deps.alive() && isClientSessionCurrent(sessionGeneration)) split.keep(answers);
            settle(listAssetComparisonViews([...split.held, ...answers]));
        } catch (requestError) {
            console.error('Failed to fetch the compared assets of the cards:', requestError);
            settle(listAssetComparisonViews(split.held));
        } finally {
            calendarAssetsLoading -= 1;
        }
    }

    async function fetchOwnCalendarReturns(only?: ReadonlySet<string>, silent = false) {
        const {start: dateStart, end: dateEnd, maxPending: isMaxPending} = deps.period();
        const sessionGeneration = getClientSessionGeneration();
        const current = () => deps.alive() && isClientSessionCurrent(sessionGeneration);
        if (!current()) return;
        const rangeDays = calendarReturnRangeDays(dateStart, dateEnd);
        const next = new Map(calendarBySlug);
        const cards: FxCalendarCardInput[] = [];
        const requestId = ++calendarRequestSeq;
        for (const pair of deps.pairs()) {
            const slug = pair.config.slug;
            if (only && !only.has(slug)) continue;
            const settings = getSettingsForPair(slug, 'fx');
            if (settings.primaryView !== 'calendar-return') {
                next.delete(slug);
                continue;
            }
            const windowDays = calendarReturnWindowDays(effectiveCalendarReturnWindow(settings, rangeDays)) ?? 30;
            cards.push({slug, base: pair.config.base, quote: pair.config.quote, inverted: isCardInverted(slug), plotWidthPx: DEFAULT_COMPACT_PLOT_WIDTH_PX, start: isMaxPending ? MIN_START : dateStart, end: dateEnd, windowDays, pairTargets: pairTargetsOf(settings.signals)});
            calendarRequestOfSlug.set(slug, requestId);
        }
        // What the session already holds is drawn at once; only the rest is asked, a card and its compared pairs together.
        const split = splitHeldConversions(
            buildFxCalendarQuery(cards),
            (entry) => entry.request,
            (entry) => entry.group,
        );
        const asked = new Set(split.missing.map((entry) => entry.cardSlug));
        const askedCards = cards.filter((card) => asked.has(card.slug));
        for (const card of cards) {
            // While the new return loads, the old one stays on screen. A silent reload (a catch-up) keeps its state as well: the page does not say busy.
            const previous = next.get(card.slug);
            const state = asked.has(card.slug) && !(silent && previous) ? 'loading' : (previous?.own.state ?? 'idle');
            next.set(card.slug, {own: {...(previous?.own ?? emptyCalendarReturnView()), state}, targets: previous?.targets ?? new Map()});
        }
        calendarBySlug = next;
        if (cards.length === 0) return;

        const settle = (settling: readonly FxCalendarCardInput[], views: ReturnType<typeof calendarViewsOf> | null) => {
            const settled = new Map(calendarBySlug);
            for (const card of settling) {
                const previous = settled.get(card.slug);
                if (!previous || calendarRequestOfSlug.get(card.slug) !== requestId) continue;
                const own = views?.own.get(card.slug);
                settled.set(card.slug, own ? {own, targets: views?.targets.get(card.slug) ?? new Map()} : {own: {...previous.own, state: 'error'}, targets: previous.targets});
            }
            calendarBySlug = settled;
        };
        settle(
            cards.filter((card) => !asked.has(card.slug)),
            calendarViewsOf(split.held.map(({entries, answer}) => ({batch: {items: entries}, answer}))),
        );
        if (askedCards.length === 0) return;
        const today = todayIso();
        try {
            const outcome = await sendBulkBatches(
                split.missing,
                (entry) => estimateFxCalendarDays(entry, today),
                (batch) => zodiosApi.convert_currency_bulk_api_v1_fx_currencies_convert_post(batch.map((entry) => entry.request)),
                {groupOf: (entry) => entry.group},
            );
            if (!current()) return;
            split.keep(outcome.answers.map(({batch, answer}) => ({entries: batch.items, answer})));
            settle(askedCards, calendarViewsOf(outcome.answers));
            if (outcome.failed) {
                console.error('Failed to fetch the FX rolling returns:', outcome.error);
                const refusal = bulkRefusalMessage(outcome.error, deps.t());
                if (refusal !== null) toasts.error(refusal);
            }
        } catch (requestError) {
            if (!current()) return;
            console.error('Failed to fetch the FX rolling returns:', requestError);
            settle(askedCards, null);
        }
    }

    /** A card's rolling return, with the detail's message when the backend has none (V-7 a). */
    function cardCalendarReturn(slug: string) {
        const view = calendarBySlug.get(slug)?.own ?? emptyCalendarReturnView('loading');
        const problemMessage = view.problem ? formatSignalProblem(view.problem, problemTranslator(deps.t()), (field) => deps.t()(`signals.dataFields.${field}`)) : view.state === 'error' ? deps.t()('chartSettings.signalResultsUnavailable') : null;
        return {state: view.state, points: view.points, problemCode: view.problem?.code ?? null, problemMessage};
    }

    /** A card's compared pairs in the rolling-return view (V-5 a): their returns. */
    function cardCalendarOverlays(slug: string): RenderedSignal[] {
        const views = calendarBySlug.get(slug)?.targets;
        const settings = getSettingsForPair(slug, 'fx').signals;
        const assetViews = calendarAssetsBySlug.get(slug);
        return [...(views ? renderCalendarPairComparisons(settings, views) : []), ...(assetViews ? calendarAssetLines(settings, assetViews) : [])];
    }

    /** The compared assets as lines: name and icon from the asset list, a fallback name for an asset it no longer holds (as the FX detail). */
    function calendarAssetLines(configs: SignalConfig[], views: ReadonlyMap<number, CalendarReturnView>): RenderedSignal[] {
        return renderCalendarComparisons(
            configs,
            views,
            (assetId) => {
                const asset = deps.assets().find((candidate) => candidate.id === assetId);
                return asset ? {displayName: asset.display_name, iconUrl: asset.icon_url ?? null, assetType: asset.asset_type ?? null} : null;
            },
            (assetId) => deps.t()('chartSettings.signals.assetFallback', {values: {id: String(assetId)}}),
        );
    }

    /** The plot width the settings preview asks its rolling return for (Y-40): about the preview chart's. */
    const CALENDAR_PREVIEW_PLOT_WIDTH_PX = 600;

    /**
     * The rolling return of the settings preview (Y-40). A card's: its pair's over the range on screen, the way the card
     * shows it, with its compared pairs', as the card asks them. The global settings': the synthetic curve the modal hands,
     * through `/signals/preview`, as the other backend signals of that preview.
     */
    async function resolveCalendarPreview(windowDays: number, configs: SignalConfig[], points: LineDataPoint[]): Promise<{points: LineDataPoint[]; overlays: RenderedSignal[]} | null> {
        const slug = deps.settingsTarget();
        if (!slug) {
            if (points.length === 0) return null;
            const response = await zodiosApi.compute_signal_preview_api_v1_signals_preview_post({domain: 'fx', points: points.map((point) => ({date: point.date, value: point.value})), signals: [fxCalendarRequest(windowDays)]});
            const view = extractCalendarReturnView(response.signals ?? [], CALENDAR_RETURN_INSTANCE_ID);
            return view.state === 'ready' || view.state === 'partial' ? {points: view.points, overlays: []} : null;
        }
        const pair = deps.pairs().find((item) => item.config.slug === slug);
        if (!pair) return null;
        const {start: dateStart, end: dateEnd} = deps.period();
        const entries = buildFxCalendarQuery([{slug, base: pair.config.base, quote: pair.config.quote, inverted: isCardInverted(slug), plotWidthPx: CALENDAR_PREVIEW_PLOT_WIDTH_PX, start: dateStart, end: dateEnd, windowDays, pairTargets: pairTargetsOf(configs)}]);
        const sessionGeneration = getClientSessionGeneration();
        const split = splitHeldConversions(
            entries,
            (entry) => entry.request,
            (entry) => entry.group,
        );
        const answers = await askMissing(
            split,
            (missing) => zodiosApi.convert_currency_bulk_api_v1_fx_currencies_convert_post(missing.map((entry) => entry.request)),
            () => isClientSessionCurrent(sessionGeneration),
        );
        const views = calendarViewsOf(answers.map(({entries: items, answer}) => ({batch: {items}, answer})));
        const own = views.own.get(slug);
        if (!own || (own.state !== 'ready' && own.state !== 'partial')) return null;
        const assetViews = await previewAssetViews(configs, windowDays);
        return {points: own.points, overlays: [...renderCalendarPairComparisons(configs, views.targets.get(slug) ?? new Map()), ...calendarAssetLines(configs, assetViews)]};
    }

    /** The compared assets of the settings preview, asked as the card asks them; a failure draws none of them. */
    async function previewAssetViews(configs: SignalConfig[], windowDays: number): Promise<Map<number, CalendarReturnView>> {
        const {start: dateStart, end: dateEnd} = deps.period();
        const assetIds = comparisonTargetIds(configs, 0);
        if (assetIds.length === 0) return new Map();
        try {
            const sessionGeneration = getClientSessionGeneration();
            const split = splitHeldComparedAssets(buildListAssetComparisonQuery([{cardKey: 'preview', start: dateStart, end: dateEnd, windowDays, assetIds}]));
            const answers = await askMissing(
                split,
                (missing) => zodiosApi.query_prices_bulk_api_v1_assets_prices_query_post(missing.map((entry) => entry.item)),
                () => isClientSessionCurrent(sessionGeneration),
            );
            return listAssetComparisonViews(answers).get('preview') ?? new Map();
        } catch (error) {
            console.error('Failed to fetch the compared assets of the preview:', error);
            return new Map();
        }
    }

    return {
        /** Whether a card's own rolling return, or the compared assets of the cards, are on their way. */
        get loading() {
            return calendarAssetsLoading > 0 || [...calendarBySlug.values()].some((entry) => entry.own.state === 'loading');
        },
        cardPrimaryView,
        handleListPrimaryView,
        handleCardPrimaryView,
        fetchCalendarReturns,
        cardCalendarReturn,
        cardCalendarOverlays,
        resolveCalendarPreview,
    };
}
