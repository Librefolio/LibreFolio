/**
 * What the asset list page does with signals: the series its cards and the settings preview read, and what it draws.
 *
 * - `signalSourcesFor`: where a card's FX-pair and comparison signals get their series (Y-39a, Z-29b): the pairs from
 *   the FX stores, the comparison targets sampled like the card, or, before they are read, from the cards of the list.
 * - `getRenderedSignals`: the overlays of one card, local and backend.
 * - `resolveCalendarPreview`, `resolveGlobalBackendPreview`, `resolveSettingsBackendPreview`: what the settings preview
 *   asks for before anything is saved.
 * - `loadFxPairSlugs`, `loadFxRateData`: the FX pairs and their rates, for the signals that compare one.
 * - `targetSampleLoader`: a comparison target the preview of a sampled card asks for (Z-29d, reduced).
 *
 * The page owns the state (`$state`) and hands it in as getters (and setters where this module writes): the module holds
 * none of its own, so every read happens where the page's template or effect tracks it.
 *
 * @module features/assets/list/assetListSignals
 */

import {zodiosApi, axiosInstance} from '$lib/api';
import {_ as t} from '$lib/i18n';
import {get} from 'svelte/store';
import {getClientSessionGeneration, isClientSessionCurrent} from '$lib/stores/app/clientSession';
import {getSettingsForPair, getSettingsVersion} from '$lib/stores/chartSettingsStore.svelte';
import {CALENDAR_RETURN_INSTANCE_ID, CALENDAR_RETURN_SIGNAL_CODE, extractCalendarReturnView} from '$lib/features/signals/calendarReturn';
import {buildBackendSignalRequestPlan, mapSignalInstanceResults, type RenderedSignal, type SignalConfig, type SignalDefinition, type SignalInstanceResult} from '$lib/features/signals';
import {fxPointToLineDataPoint, renderBackendResults, renderCalendarComparisons, renderCalendarPairComparisons, renderLocalSignals, type SignalDataSources} from '$lib/features/signals/chartSignalRendering';
import type {LineDataPoint} from '$lib/components/charts/LineChart.svelte';
import {createPairSlug, ensureFxRangeLoaded, getFxStore} from '$lib/features/fx/fxStoreRegistry';
import {reducedPrices, type ReducedEntry} from '$lib/features/assets/reducedPriceCache';
import type {DerivedBase} from '$lib/features/assets/assetPriceDerived';
import {buildReducedQuery, comparisonTargetFrom, comparisonTargetIds, signalBaseData} from '$lib/utils/reducedPriceQuery';
import {DEFAULT_COMPACT_PLOT_WIDTH_PX, compactMaxPoints, type ChartResolution} from '$lib/components/charts/timeSeriesAggregation';
import {processPriceItemsInParallel} from '$lib/workers/priceProcessingPool';
import {TargetSampleLoader, type TargetSampleRequest} from '$lib/features/assets/targetSampleLoader';
import {buildFxPairComparisonQuery, fxPairComparisonViews} from '$lib/features/signals/crossTypeCalendar';
import {askMissing, splitHeldComparedPairs} from '$lib/features/signals/calendarReturnAnswers';
import {fxPairTargetsOf} from '$lib/features/assets/detail/assetDetailChartRequest';
import {fetchFxRoutes} from '$lib/stores/reference/fxRoutesStore';

/** What this module reads of a list asset. The page's own row has more. */
export interface AssetListSignalsAsset {
    id: number;
    display_name: string;
    currency: string;
    icon_url?: string | null;
    asset_type?: string | null;
    /** The card's series, as the backend sampled it for the card's plot (Z-29b). */
    chartData: Array<{date: string; value: number; staleDays?: number}>;
    resolution?: ChartResolution;
    base?: DerivedBase | null;
}

/** The page's state this module reads (and, where it has a setter, writes). */
export interface AssetListSignalsInput {
    readonly assets: ReadonlyArray<AssetListSignalsAsset>;
    readonly dateStart: string;
    readonly dateEnd: string;
    /** The card whose settings are open, or `null` for the global settings. */
    readonly settingsTargetId: string | null;
    readonly signalDefinitions: SignalDefinition[];
    readonly signalDefinitionsByType: Map<string, SignalDefinition>;
    readonly signalResultsByAsset: Map<number, SignalInstanceResult[]>;
    /** The plot width each card reported, in pixels; what its `max_points` is sized by. */
    readonly plotWidths: Map<number, number>;
    /** The comparison targets of each card, sampled like the card, by `<card>|<target>` (Z-29b). */
    targetSamples: Map<string, ReducedEntry>;
    /** Bumped when the FX stores are filled: they are not reactive, and the cards' compared pairs read them (Y-41). */
    fxRatesVersion: number;
    /** FX pair slugs for cross-domain signal selection. */
    fxPairSlugs: string[];
}

export function createAssetListSignals(input: AssetListSignalsInput) {
    /** The plot width the settings preview asks its rolling return for (Y-40): about the preview chart's. */
    const CALENDAR_PREVIEW_PLOT_WIDTH_PX = 600;

    /**
     * The rolling return of the settings preview (Y-40). A card's: its own return over the range on screen, and its
     * comparisons', as the card asks them. The global settings': the synthetic curve the modal hands, through
     * `/signals/preview`, as the other backend signals of that preview.
     */
    async function resolveCalendarPreview(windowDays: number, configs: SignalConfig[], points: LineDataPoint[]): Promise<{points: LineDataPoint[]; overlays: RenderedSignal[]} | null> {
        const request = {instance_id: CALENDAR_RETURN_INSTANCE_ID, signal_code: CALENDAR_RETURN_SIGNAL_CODE, params: {window_days: windowDays}};
        const cardId = input.settingsTargetId ? Number(input.settingsTargetId) : null;
        if (cardId === null) {
            if (points.length === 0) return null;
            const response = await zodiosApi.compute_signal_preview_api_v1_signals_preview_post({domain: 'asset', points: points.map((point) => ({date: point.date, value: point.value})), signals: [request]});
            const view = extractCalendarReturnView(response.signals ?? [], CALENDAR_RETURN_INSTANCE_ID);
            return view.state === 'ready' || view.state === 'partial' ? {points: view.points, overlays: []} : null;
        }
        const card = input.assets.find((asset) => asset.id === cardId);
        if (!card) return null;
        const targets = comparisonTargetIds(configs, cardId).filter((assetId) => input.assets.some((asset) => asset.id === assetId));
        const entries = buildReducedQuery([
            {
                assetId: cardId,
                plotWidthPx: CALENDAR_PREVIEW_PLOT_WIDTH_PX,
                start: input.dateStart,
                end: input.dateEnd,
                needsPrice: false,
                signals: [request],
                targets: targets.map((assetId) => ({assetId, needsRead: false})),
                calendar: {signals: [request], targetCurrency: card.currency},
            },
        ]);
        const response = await axiosInstance.post(
            '/api/v1/assets/prices/query',
            entries.map((entry) => entry.item),
        );
        // The answer's items come in the request's order.
        const items: unknown[] = Array.isArray(response.data?.items) ? response.data.items : [];
        const signalsOf = (index: number): unknown => {
            const item = items[index];
            return typeof item === 'object' && item !== null ? (item as {signals?: unknown}).signals : undefined;
        };
        const own = extractCalendarReturnView(signalsOf(0), CALENDAR_RETURN_INSTANCE_ID);
        if (own.state !== 'ready' && own.state !== 'partial') return null;
        const views = new Map(entries.slice(1).map((entry, index) => [entry.targetId!, extractCalendarReturnView(signalsOf(index + 1), CALENDAR_RETURN_INSTANCE_ID)]));
        const target = (id: number) => {
            const asset = input.assets.find((item) => item.id === id);
            return asset ? {displayName: asset.display_name, iconUrl: asset.icon_url, assetType: asset.asset_type} : null;
        };
        // FB-11: the compared FX pairs, asked as the cards ask them (one conversion each); a failure leaves them out of the preview.
        const pairEntries = buildFxPairComparisonQuery({start: input.dateStart, end: input.dateEnd, windowDays, pairTargets: fxPairTargetsOf(configs)});
        let pairLines: RenderedSignal[] = [];
        if (pairEntries.length > 0) {
            try {
                const sessionGeneration = getClientSessionGeneration();
                const answers = await askMissing(
                    splitHeldComparedPairs(pairEntries, (entry) => entry.request),
                    (missing) => zodiosApi.convert_currency_bulk_api_v1_fx_currencies_convert_post(missing.map((entry) => entry.request)),
                    () => isClientSessionCurrent(sessionGeneration),
                );
                pairLines = renderCalendarPairComparisons(configs, new Map(answers.flatMap((part) => [...fxPairComparisonViews(part.answer, part.entries)])));
            } catch (pairError) {
                console.error('Failed to fetch the compared FX pairs of the preview:', pairError);
            }
        }
        return {points: own.points, overlays: [...renderCalendarComparisons(configs, views, target, (id) => get(t)('chartSettings.signals.assetFallback', {values: {id: String(id)}}), cardId), ...pairLines]};
    }

    /** Load FX pair slugs and their rate data for cross-domain signal resolution */
    async function loadFxPairSlugs() {
        try {
            const response = await fetchFxRoutes();
            const items = (response as any)?.items || [];
            const slugSet = new Set<string>();
            for (const item of items) {
                slugSet.add(createPairSlug(item.base, item.quote));
            }
            input.fxPairSlugs = [...slugSet].sort();
            // Load FX rate data into stores for signal rendering on cards + preview
            await loadFxRateData();
        } catch {
            // Non-critical — FX pair dropdown will just be empty
        }
    }

    /** Fetch FX rate data for all configured pairs (populates FxStores) */
    async function loadFxRateData() {
        const promises = input.fxPairSlugs.map(async (slug) => {
            await ensureFxRangeLoaded(slug, input.dateStart, input.dateEnd);
        });
        await Promise.allSettled(promises);
        // The FX stores are not reactive: the cards that draw a compared pair read this, and draw again (Y-41).
        input.fxRatesVersion++;
    }

    /**
     * A comparison target the settings preview of a sampled card asks for before it is saved (Z-29d, reduced): read once,
     * sampled like the card, into the reduced cache and `targetSamples`, where the preview reads it and redraws. The card's
     * item gives only its step (`include_price: false`, no signals: Z-29a-f).
     */
    async function readTargetSample(request: TargetSampleRequest): Promise<void> {
        const width = input.plotWidths.get(request.cardId) ?? DEFAULT_COMPACT_PLOT_WIDTH_PX;
        const entries = buildReducedQuery([{assetId: request.cardId, plotWidthPx: width, start: request.start, end: request.end, needsPrice: false, signals: [], targets: [{assetId: request.targetId, needsRead: true}]}]);
        const response = await axiosInstance.post(
            '/api/v1/assets/prices/query',
            entries.map((entry) => entry.item),
        );
        const {results} = await processPriceItemsInParallel(response.data?.items ?? []);
        const next = new Map(input.targetSamples);
        for (const result of results) {
            const entry = entries[result.requestIndex];
            if (entry?.role !== 'target' || entry.targetId === null) continue;
            next.set(`${entry.cardId}|${entry.targetId}`, reducedPrices.putTarget(entry.targetId, entry.cardId, request.start, request.end, {resolution: result.resolution, derived: result.derived}));
        }
        input.targetSamples = next;
    }

    const targetSampleLoader = new TargetSampleLoader(readTargetSample, (request, error) => console.error('Failed to read a comparison target for the settings preview:', request, error));

    /**
     * Where the cards — and their settings preview — get the series their FX pair and comparison signals read (Y-39a):
     * the pairs from the FX stores, straight; the comparison targets sampled like the card (Z-29b), or, before they are
     * read, from the cards of the list when both are daily. A card never draws a comparison with its own asset. With
     * `readMissing` (the settings preview), a target a sampled card has not read yet is asked for (Z-29d, reduced).
     */
    function signalSourcesFor(selfAssetId: number | null, readMissing = false): SignalDataSources {
        return {
            fxPairData: (pairSlug, inverted) => {
                void input.fxRatesVersion;
                // In the direction the signal shows: the rate, or the backend's inverse (DF-8h-7)
                return getFxStore(pairSlug)
                    .getAllSorted()
                    .map((point) => fxPointToLineDataPoint(point, inverted));
            },
            comparisonTarget: (assetId) => {
                const target = input.assets.find((asset) => asset.id === assetId);
                if (!target) return null;
                const names = {displayName: target.display_name, iconUrl: target.icon_url, assetType: target.asset_type};
                // The target sampled like the card (Z-29b): its dates are the card's, and its percentage base the day it starts.
                const sample = selfAssetId === null ? undefined : input.targetSamples.get(`${selfAssetId}|${assetId}`);
                if (sample) return comparisonTargetFrom(sample, names);
                // Not read yet: its own series, only where it has the card's dates, both daily (the preview of the global settings has none).
                const self = selfAssetId === null ? undefined : input.assets.find((asset) => asset.id === selfAssetId);
                if (readMissing && self && (self.resolution ?? 'daily') !== 'daily') {
                    targetSampleLoader.want({cardId: self.id, targetId: assetId, start: input.dateStart, end: input.dateEnd, maxPoints: compactMaxPoints(input.plotWidths.get(self.id) ?? DEFAULT_COMPACT_PLOT_WIDTH_PX)});
                }
                if ((self?.resolution ?? 'daily') !== 'daily' || (target.resolution ?? 'daily') !== 'daily' || !target.chartData.length) return null;
                return {data: target.chartData, ...names};
            },
            selfAssetId,
        };
    }

    /**
     * Global (filter-bar) mode: compute backend overlay signals live on the
     * modal's synthetic preview curve, so indicators like SMA render in the
     * preview without a real asset. Backend indicators can't run in the browser.
     */
    async function resolveGlobalBackendPreview(configs: SignalConfig[], points: LineDataPoint[], viewMode: 'absolute' | 'percentage'): Promise<RenderedSignal[]> {
        const plan = buildBackendSignalRequestPlan(configs, input.signalDefinitions);
        if (plan.requests.length === 0 || points.length === 0) return [];
        const response = await zodiosApi.compute_signal_preview_api_v1_signals_preview_post({
            domain: 'asset',
            points: points.map((point) => ({date: point.date, value: point.value})),
            signals: plan.requests,
        });
        const mapped = mapSignalInstanceResults(configs, plan, response.signals ?? []);
        return renderBackendResults(configs, mapped, input.signalDefinitionsByType, points, viewMode, (key) => get(t)(key));
    }

    function resolveSettingsBackendPreview(viewMode: 'absolute' | 'percentage'): RenderedSignal[] {
        if (!input.settingsTargetId) return [];
        const asset = input.assets.find((item) => item.id === Number(input.settingsTargetId));
        if (!asset?.chartData.length) return [];
        return getRenderedSignals(asset.id, asset.chartData, viewMode);
    }

    /**
     * Render overlay signals for an asset card. Called by AssetCard reactively
     * whenever cardViewMode changes. Receives absolute chart data.
     */
    function getRenderedSignals(assetId: number, absoluteData: LineDataPoint[], vm: 'absolute' | 'percentage'): RenderedSignal[] {
        void getSettingsVersion();
        const settings = getSettingsForPair(`asset-${assetId}`, 'assets');
        if (!settings.signals.length) return [];
        const asset = input.assets.find((item) => item.id === assetId);
        // The backend signals measure a percentage from the first point they are given: a sampled card gives the point on the first day (MF n3).
        const backendBase = signalBaseData(absoluteData, asset?.base, asset?.resolution);
        return [...renderLocalSignals(settings.signals, input.signalDefinitionsByType, absoluteData, vm, signalSourcesFor(assetId)), ...renderBackendResults(settings.signals, input.signalResultsByAsset.get(assetId) ?? [], input.signalDefinitionsByType, backendBase, vm, (key) => get(t)(key))];
    }

    return {
        resolveCalendarPreview,
        loadFxPairSlugs,
        loadFxRateData,
        targetSampleLoader,
        signalSourcesFor,
        resolveGlobalBackendPreview,
        resolveSettingsBackendPreview,
        getRenderedSignals,
    };
}
