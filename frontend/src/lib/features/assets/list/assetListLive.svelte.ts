/**
 * assetListLive.svelte.ts — the live quotes of the Assets list: the poll while the period ends today, the price each card and row
 * shows from it, and the head of the cards' charts brought up to date.
 *
 * It holds an effect (the poll): create it while a component mounts, or inside an `$effect.root`.
 *
 * @module features/assets/list/assetListLive
 */

import {DEFAULT_COMPACT_PLOT_WIDTH_PX, compactMaxPoints} from '$lib/components/charts/timeSeriesAggregation';
import type {AssetState} from '$lib/features/assets/list/assetListPrices';
import {reducedPrices, type ReducedEntry} from '$lib/features/assets/reducedPriceCache';
import {startActivePolling, type ActivePolling, type ActivePollingState} from '$lib/features/live-updates/activePolling';
import {ASSET_LIST_LIVE_INTERVAL_MS} from '$lib/features/live-updates/cadence';
import {computeDirection, fetchCurrentPrices, livePollFailure, livePollOutcome, type LivePriceDirection, type LivePriceResult} from '$lib/services/livePriceService';
import {todayIso} from '$lib/utils/dateOnly';
import {rangeStartFor} from '$lib/utils/rangeChange';
import {logLocalError} from '$lib/api/apiErrorConsole';

/** What the page holds and the poll reads or writes: getters, so that each read sees the page as it is now. */
export interface AssetListLiveDeps {
    /** Every asset of the list. */
    assets: () => AssetState[];
    setAssets: (assets: AssetState[]) => void;
    /** The period on screen, as resolved dates. */
    period: () => {start: string; end: string};
    /** Whether «All» is still looking for its first day. */
    isMaxPending: () => boolean;
    /** Whether the period ends today: only then is there anything live to show. */
    isHeadToday: () => boolean;
    /** The measured width of a card's plot, which sets the step its series is sampled at. */
    plotWidthOf: (assetId: number) => number | undefined;
    /** The card's asset with the series of `entry`. */
    assetWithEntry: (asset: AssetState, entry: ReducedEntry) => AssetState;
    /** The quotes carry the Δ over the period: it goes where the other Δ are. */
    applyRangeDeltas: (results: LivePriceResult[], rangeStart: string, rangeEnd: string) => void;
}

export function createAssetListLive(deps: AssetListLiveDeps) {
    /** Live prices from bulk current-price endpoint (asset_id → {value, direction}) */
    let livePriceMap = $state<Map<number, {value: number; direction: LivePriceDirection}>>(new Map());
    /** The live poll of the list, while the range ends today and the list is not empty (F26). */
    let livePoller: ActivePolling | null = null;
    /** Its state, for the page root (`data-live-updates`) and the «Updates paused» pill. */
    let liveUpdatesState = $state<ActivePollingState>('stopped');

    /**
     * The set of assets the live poll asks about, as a stable key.
     *
     * The poll's effect used to read the list itself — directly, and through the
     * synchronous head of `fetchLivePrices` — so it re-ran on every reassignment of
     * the list. `fetchAllPriceData` reassigns it up to four times per refresh, and
     * every re-run fired an immediate `POST /assets/prices/current`: a write of
     * today's prices, and a portfolio mutation that drops every report and risk
     * answer in flight (`portfolioMutation.ts`). A string compares by value, so this
     * stays put while the ids do, and the effect re-runs only when the set of assets
     * really changes.
     */
    const liveAssetIdsKey = $derived(
        deps
            .assets()
            .map((asset) => asset.id)
            .sort((left, right) => left - right)
            .join(','),
    );

    /**
     * One live poll, now — for the refreshes a user asks for. The poll used to
     * re-fire on those as a side effect of the reassignments above; keeping that
     * immediacy is deliberate, and it costs one write per click instead of four.
     * The cadence restarts from it, so a refresh is never followed by a tick a
     * few seconds later. No poller, no poll: the range does not end today, or
     * the list is empty.
     */
    function pollNow(): void {
        livePoller?.pollNow();
    }

    // Live price polling — while the date range ends today, every minute, and only
    // while someone uses the page: hidden tab or two minutes without input pause it,
    // and it resumes by itself (F26, decision 31).
    $effect(() => {
        if (!deps.isHeadToday() || liveAssetIdsKey === '') {
            livePriceMap = new Map();
            liveUpdatesState = 'stopped';
            return;
        }
        // The poller calls `fetchLivePrices` from a timer, never inside this effect: its
        // synchronous head reads the list, which would subscribe the effect to the whole
        // list again (see `liveAssetIdsKey`).
        const poller = startActivePolling({
            run: fetchLivePrices,
            intervalMs: ASSET_LIST_LIVE_INTERVAL_MS,
            onstatechange: (state) => (liveUpdatesState = state),
        });
        livePoller = poller;
        return () => {
            poller.stop();
            if (livePoller === poller) livePoller = null;
        };
    });

    /**
     * The live quotes bring the head of the cards up to date, on the spot (Y6-1): the last point of each series, in the reduced cache and
     * on the card, takes the quote's price at the quote's day, with no cache dropped and nothing asked again.
     */
    function applyLiveHeads(results: LivePriceResult[]) {
        const touched = new Set<number>();
        for (const result of results) {
            if (result.value == null || result.asOfDate == null || result.error) continue;
            if (reducedPrices.applyLiveHead(result.assetId, result.asOfDate, result.value) > 0) touched.add(result.assetId);
        }
        if (touched.size === 0) return;
        const {start, end} = deps.period();
        deps.setAssets(
            deps.assets().map((asset) => {
                if (!touched.has(asset.id)) return asset;
                const entry = reducedPrices.getCard(asset.id, start, end, compactMaxPoints(deps.plotWidthOf(asset.id) ?? DEFAULT_COMPACT_PLOT_WIDTH_PX));
                return entry ? deps.assetWithEntry(asset, entry) : asset;
            }),
        );
    }

    /** Fetch live current prices for all assets (fire-and-forget, non-blocking); the outcome spaces the next poll (Z7). */
    async function fetchLivePrices() {
        if (deps.assets().length === 0) return;
        try {
            const ids = deps.assets().map((a) => a.id);
            // The Δ over the range comes with the quote while the range has a real first day (not while «All» is still to resolve).
            const {start: askedStart, end: askedEnd} = deps.period();
            const rangeStart = deps.isMaxPending() ? null : rangeStartFor(askedStart, todayIso());
            const results = await fetchCurrentPrices(ids, {rangeStart});
            const newMap = new Map<number, {value: number; direction: LivePriceDirection}>();
            for (const r of results) {
                if (r.value != null) {
                    const prev = livePriceMap.get(r.assetId)?.value ?? null;
                    newMap.set(r.assetId, {
                        value: r.value,
                        direction: computeDirection(r.value, prev),
                    });
                }
            }
            livePriceMap = newMap;
            // An answer for another range (the user moved while it was in flight) is not applied to this one.
            const {start, end} = deps.period();
            if (askedStart === start && askedEnd === end) {
                applyLiveHeads(results);
                if (rangeStart !== null) deps.applyRangeDeltas(results, askedStart, askedEnd);
            }
            return livePollOutcome(results);
        } catch (e: any) {
            logLocalError('[Assets] fetchLivePrices error (non-critical):', e, 'warn');
            return livePollFailure(e);
        }
    }

    return {
        /** The last live quote of each asset that has one. */
        get prices() {
            return livePriceMap;
        },
        /** The poll's state: `stopped` when the period does not end today or the list is empty. */
        get state() {
            return liveUpdatesState;
        },
        pollNow,
    };
}
