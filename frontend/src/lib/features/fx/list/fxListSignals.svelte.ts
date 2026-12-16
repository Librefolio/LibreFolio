/**
 * fxListSignals.svelte.ts — what the cards of the FX list and their settings window draw from the signals (Y-39a, Y-41): the
 * daily series of the assets they compare, where each signal reads its data, the signals a card renders, and the backend's
 * preview of the settings window.
 *
 * The page keeps the catalogue, the results and the asset list; this module reads them through getters, so each read sees
 * the page as it is now, and holds the cache version and the queue of loads. The functions are used by their bare names
 * (`const {fetchComparisonSeries} = signals`).
 *
 * @module features/fx/list/fxListSignals
 */

import {zodiosApi} from '$lib/api';
import {_} from '$lib/i18n';
import type {LineDataPoint} from '$lib/components/charts/LineChart.svelte';
import {isCardInverted} from '$lib/features/fx/fxCardInversionStore';
import {getFxStore, type FxDataPoint} from '$lib/features/fx/fxStoreRegistry';
import {buildBackendSignalRequestPlan, mapSignalInstanceResults, type RenderedSignal, type SignalConfig, type SignalDefinition, type SignalInstanceResult} from '$lib/features/signals';
import {fxPointToLineDataPoint, renderBackendResults, renderLocalSignals, type SignalDataSources} from '$lib/features/signals/chartSignalRendering';
import {comparisonTargetFromStore, ensureComparisonSeries} from '$lib/features/signals/comparisonSeries';
import {countedQueue} from '$lib/features/signals/countedQueue';
import {getClientSessionGeneration, isClientSessionCurrent} from '$lib/stores/app/clientSession';
import {getSettingsForPair, getSettingsVersion} from '$lib/stores/chartSettingsStore.svelte';
import {comparisonTargetIds} from '$lib/utils/reducedPriceQuery';
import type {Readable} from 'svelte/store';

/** The page's translator, as the `$_` store holds it. */
type Translate = typeof _ extends Readable<infer Formatter> ? Formatter : never;

/** What the page holds and the signals read: getters, so that each read sees the page as it is now. */
export interface FxListSignalsDeps {
    /** The pairs the list shows, in order, with the rates each holds. */
    pairs: () => ReadonlyArray<{config: {slug: string}; data: FxDataPoint[]}>;
    /** The period on screen. */
    period: () => {start: string; end: string};
    /** Whether the page is still on screen. */
    alive: () => boolean;
    /** The translator, asked each time a text is built, so that a change of language is seen. */
    t: () => Translate;
    /** The asset catalogue the compared assets are named from. */
    assets: () => ReadonlyArray<{id: number; display_name: string; icon_url?: string | null; asset_type?: string | null; currency?: string | null}>;
    /** The pair the settings dialog is configuring, or `null` for the list's own settings. */
    settingsTarget: () => string | null;
    /** The signal catalogue, and the same by type. */
    definitions: () => SignalDefinition[];
    definitionsByType: () => Map<string, SignalDefinition>;
    /** The backend's results for one pair. */
    results: (slug: string) => SignalInstanceResult[];
}

export function createFxListSignals(deps: FxListSignalsDeps) {
    /**
     * Bumped when asset series reach the cache: the price stores are not reactive, so what reads them (the cards' signals)
     * reads this too, and draws again.
     */
    let comparisonSeriesVersion = $state(0);
    let comparisonSeriesLoading = $state(0);
    /** One load at a time; a load that is not silent counts from its call (FB-7e): queued behind a silent one (a price
     * catch-up), the page says busy for the whole wait — a settings save and its preview start such loads. */
    const comparisonSeriesQueue = countedQueue((delta) => (comparisonSeriesLoading += delta));

    /**
     * The daily series of the assets the cards compare (`comparisonSeries.ts`): one request for all of them, only for the
     * cards that have such a comparison, and only for what the cache does not cover (the asset detail page fills the same
     * cache). `extraIds` adds assets the settings window is about to draw. Never throws.
     */
    function fetchComparisonSeries(extraIds: readonly number[] = [], silent = false): Promise<void> {
        // One at a time: a call that follows another finds what it loaded in the cache, and asks nothing twice.
        return comparisonSeriesQueue.run(() => loadComparisonSeries(extraIds), !silent);
    }

    async function loadComparisonSeries(extraIds: readonly number[]) {
        const sessionGeneration = getClientSessionGeneration();
        const ids = new Set(extraIds);
        for (const pair of deps.pairs()) {
            for (const id of comparisonTargetIds(getSettingsForPair(pair.config.slug, 'fx').signals, 0)) ids.add(id);
        }
        const assets = [...ids].flatMap((id) => {
            const asset = deps.assets().find((candidate) => candidate.id === id);
            return asset?.currency ? [{id, currency: asset.currency}] : [];
        });
        if (assets.length === 0) return;
        const {start: dateStart, end: dateEnd} = deps.period();
        const range = {start: dateStart, end: dateEnd};
        await ensureComparisonSeries(assets, range);
        if (deps.alive() && isClientSessionCurrent(sessionGeneration)) comparisonSeriesVersion++;
    }

    /** An asset the settings window draws and the cache lacks is asked once per range, as the list of assets asks a target (Z-29d). */
    const wantedForPreview = new Set<string>();
    function wantComparisonSeries(assetId: number) {
        const {start: dateStart, end: dateEnd} = deps.period();
        const key = `${assetId}|${dateStart}|${dateEnd}`;
        if (wantedForPreview.has(key)) return;
        wantedForPreview.add(key);
        // Read from a derived: the load starts after it, never inside it.
        queueMicrotask(() => void fetchComparisonSeries([assetId]));
    }

    /**
     * Where the cards — and their settings preview — get the series their saved comparisons read (Y-39a, Y-41): an FX
     * pair from the FX stores, in the direction each signal shows by its own `_inverted` (the rate, or the backend's
     * inverse: DF-8h-7); an asset from the price
     * cache, its daily series in its own currency (`comparisonSeries.ts`, as the FX detail page draws it). With `readMissing`
     * (the settings window) an asset the cache lacks is asked.
     */
    function signalSourcesFor(readMissing: boolean): SignalDataSources {
        return {
            fxPairData: (pairSlug, inverted) =>
                getFxStore(pairSlug)
                    .getAllSorted()
                    .map((point) => fxPointToLineDataPoint(point, inverted)),
            comparisonTarget: (assetId) => {
                void comparisonSeriesVersion;
                const asset = deps.assets().find((candidate) => candidate.id === assetId);
                if (!asset?.currency) return null;
                const target = comparisonTargetFromStore({id: asset.id, currency: asset.currency, display_name: asset.display_name, icon_url: asset.icon_url, asset_type: asset.asset_type});
                if (!target && readMissing) wantComparisonSeries(assetId);
                return target;
            },
        };
    }
    const fxListSignalSources = signalSourcesFor(false);
    const settingsSignalSources = signalSourcesFor(true);

    /**
     * Render overlay signals for a pair. Called by FxCard reactively whenever
     * cardViewMode or inverted changes. Receives absolute chart data (post-inversion).
     */
    function getRenderedSignals(slug: string, absoluteData: LineDataPoint[], vm: 'absolute' | 'percentage'): RenderedSignal[] {
        // Access version to trigger reactivity
        void getSettingsVersion();
        const settings = getSettingsForPair(slug, 'fx');
        if (!settings.signals.length) return [];
        return [...renderLocalSignals(settings.signals, deps.definitionsByType(), absoluteData, vm, fxListSignalSources), ...renderBackendResults(settings.signals, deps.results(slug), deps.definitionsByType(), absoluteData, vm, (key) => deps.t()(key))];
    }

    /**
     * Global (filter-bar) mode: compute backend overlay signals live on the
     * modal's synthetic preview curve, so indicators like SMA render in the
     * preview without a real pair. Backend indicators can't run in the browser.
     */
    async function resolveGlobalBackendPreview(configs: SignalConfig[], points: LineDataPoint[], viewMode: 'absolute' | 'percentage'): Promise<RenderedSignal[]> {
        const plan = buildBackendSignalRequestPlan(configs, deps.definitions());
        if (plan.requests.length === 0 || points.length === 0) return [];
        const response = await zodiosApi.compute_signal_preview_api_v1_signals_preview_post({
            domain: 'fx',
            points: points.map((point) => ({date: point.date, value: point.value})),
            signals: plan.requests,
        });
        const mapped = mapSignalInstanceResults(configs, plan, response.signals ?? []);
        return renderBackendResults(configs, mapped, deps.definitionsByType(), points, viewMode, (key) => deps.t()(key));
    }

    function resolveSettingsBackendPreview(viewMode: 'absolute' | 'percentage'): RenderedSignal[] {
        const slug = deps.settingsTarget();
        if (!slug) return [];
        const pair = deps.pairs().find((item) => item.config.slug === slug);
        if (!pair?.data.length) return [];
        const inverted = isCardInverted(slug);
        const absoluteData = pair.data.map((point) => fxPointToLineDataPoint(point, inverted));
        return getRenderedSignals(slug, absoluteData, viewMode);
    }

    return {
        /** Whether a load of the compared assets' series is counted, queued or running: the page says busy. */
        get loading() {
            return comparisonSeriesLoading > 0;
        },
        fetchComparisonSeries,
        getRenderedSignals,
        resolveGlobalBackendPreview,
        resolveSettingsBackendPreview,
        fxListSignalSources,
        settingsSignalSources,
    };
}
