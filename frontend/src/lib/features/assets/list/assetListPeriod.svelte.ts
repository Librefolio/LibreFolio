/**
 * assetListPeriod.svelte.ts — the figures of the Assets list that belong to its period: the Δ columns (1D … 5Y) and the Δ over the
 * range on its cards, both from the backend (X-R53, X-R59), and the risk columns of its table (RN-23).
 *
 * Kept apart from the price flow, so a price refresh never wipes them. It holds an effect (the risk columns): create it while a
 * component mounts, or inside an `$effect.root`.
 *
 * @module features/assets/list/assetListPeriod
 */

import {untrack} from 'svelte';
import {assetListRiskKey, loadAssetListRisk, type AssetListRiskFigures, type AssetListRiskQuery} from '$lib/features/risk/assetListRisk';
import {riskFreeRate} from '$lib/features/risk/riskFreeRateStore.svelte';
import {fetchRiskCatalog, markRiskStale} from '$lib/features/risk/riskStore.svelte';
import {fetchAssetPeriodChanges, PeriodChangesLedger, visiblePeriodColumns, type PeriodDeltas, type PeriodSpec} from '$lib/utils/periodChanges';
import {assetRangeDelta, rangeKey, type RangeDelta} from '$lib/utils/rangeChange';
import {logLocalError} from '$lib/api/apiErrorConsole';

/** What the page holds and these figures read: getters, so that each read sees the page as it is now. */
export interface AssetListPeriodDeps {
    /** Every asset of the list. */
    assets: () => ReadonlyArray<{id: number}>;
    /** The period on screen, as resolved dates. */
    period: () => {start: string; end: string};
    /** Whether «All» is still looking for its first day. */
    isMaxPending: () => boolean;
    viewMode: () => 'grid' | 'list';
    /** The reader's display currency, or nothing while it is not known. */
    currency: () => string | null | undefined;
}

export function createAssetListPeriod(deps: AssetListPeriodDeps) {
    // The Δ columns (1D … 5Y): the backend computes them up to the end of the range and lists the periods (X-R53).
    // Which answer is kept while several are in flight, the ledger says (X-R60); `periodChangesLoading` copies its `busy`.
    let periodSpecs = $state<PeriodSpec[]>([]);
    let periodDeltas = $state<Map<number, PeriodDeltas>>(new Map());
    let periodChangesLoading = $state(false);
    const periodChangesLedger = new PeriodChangesLedger<number>();
    // The cards' Δ over the whole range comes in the same answer (X-R59), kept by a ledger of its own: it belongs to the
    // range's first day too, so a failed request keeps only the values of the same range (`rangeKey`).
    let rangeDeltas = $state<Map<number, RangeDelta>>(new Map());
    const rangeDeltaLedger = new PeriodChangesLedger<number>();

    // Which delta periods are visible for the selected date range
    const visiblePeriods = $derived(visiblePeriodColumns(periodSpecs, deps.period().start, deps.period().end));

    /** The Δ columns of every listed asset up to the end of the range, and each card's Δ over the range, from the backend (X-R53, X-R59). */
    async function loadPeriodChanges(silent = false) {
        const ticket = periodChangesLedger.begin(deps.period().end, true);
        const rangeStart = deps.period().start;
        const rangeTicket = rangeDeltaLedger.begin(rangeKey(rangeStart, ticket.asOf), true);
        if (!silent) periodChangesLoading = periodChangesLedger.busy || rangeDeltaLedger.busy;
        try {
            const result = await fetchAssetPeriodChanges(
                deps.assets().map((asset) => asset.id),
                ticket.asOf,
                rangeStart,
            );
            const nextRange = rangeDeltaLedger.settle(rangeTicket, rangeDeltas, result.rangeDeltaByAssetId);
            if (nextRange !== null) rangeDeltas = nextRange;
            const next = periodChangesLedger.settle(ticket, periodDeltas, result.deltasByAssetId);
            if (next === null) return;
            if (result.periods.length > 0) periodSpecs = result.periods;
            periodDeltas = next;
        } catch (e: any) {
            // The Δ computed up to the same day stay: only those of another range go (X-R60); the cards' Δ, only for the same range.
            const nextRange = rangeDeltaLedger.fail(rangeTicket, rangeDeltas);
            if (nextRange !== null) rangeDeltas = nextRange;
            const next = periodChangesLedger.fail(ticket, periodDeltas);
            if (next === null) return;
            logLocalError('Failed to fetch period changes:', e);
            periodDeltas = next;
        } finally {
            periodChangesLedger.end(ticket);
            rangeDeltaLedger.end(rangeTicket);
            periodChangesLoading = periodChangesLedger.busy || rangeDeltaLedger.busy;
        }
    }

    /**
     * Each card's Δ over the range comes with its quote (`range_start`), so price, chart and Δ agree on the latest information.
     * The quote's Δ is a one-key answer of the range ledger, begun when it is applied: a full answer asked before it and
     * landing later keeps it, a full request asked after it replaces it (T8-FIX).
     */
    function applyLiveRangeDeltas(results: ReadonlyArray<{assetId: number; rangeChange?: Parameters<typeof assetRangeDelta>[0] | null}>, rangeStart: string, rangeEnd: string) {
        const answer = new Map<number, RangeDelta>();
        for (const result of results) {
            if (result.rangeChange == null) continue;
            const delta = assetRangeDelta(result.rangeChange);
            if (delta.abs === null && delta.pct === null) continue;
            answer.set(result.assetId, delta);
        }
        if (answer.size === 0) return;
        const ticket = rangeDeltaLedger.begin(rangeKey(rangeStart, rangeEnd), false);
        try {
            const next = rangeDeltaLedger.settle(ticket, rangeDeltas, answer);
            if (next !== null) rangeDeltas = next;
        } finally {
            rangeDeltaLedger.end(ticket);
        }
    }

    // =========================================================================
    // RN-23 — the risk columns of the table: each asset measured alone, over the page's period, in its currency, at the reader's
    // risk-free rate (`assetListRisk.ts`): the same figure as that asset's Risk tab with the same settings.
    // =========================================================================
    let riskFigures = $state<Map<number, AssetListRiskFigures>>(new Map());
    /** `idle` outside the table, `loading` while the current question is asked, `ready` once it is answered: `data-risk-columns`. */
    let riskColumnsState = $state<'idle' | 'loading' | 'ready'>('idle');
    /** Bumped after a sync or a price catch-up: the same question is asked again (its answers were marked stale). */
    let riskRefresh = $state(0);
    /** The question in flight; a row of an older one never lands. Not reactive: only the loader reads it. */
    let riskQuestion = '';
    /** The period, currency and rate the figures on screen answer (`assetListRiskKey`). */
    let shownRiskQuestion = '';
    const riskQuery = $derived.by<AssetListRiskQuery | null>(() => {
        const currency = deps.currency();
        if (deps.isMaxPending() || !currency) return null;
        return {start: deps.period().start, end: deps.period().end, currency, riskFreePercent: riskFreeRate.percent};
    });
    // A text, not the array: the list changes identity at every price load, and the list of ids only when the list does.
    const riskAssetKey = $derived(
        deps
            .assets()
            .map((asset) => asset.id)
            .sort((left, right) => left - right)
            .join(','),
    );

    function refreshRiskColumns(): void {
        markRiskStale();
        riskRefresh += 1;
    }

    async function loadRiskColumns(query: AssetListRiskQuery, assetIds: number[], refresh: number): Promise<void> {
        const question = `${assetListRiskKey(query)} [${assetIds.join(',')}] #${refresh}`;
        const sameFigures = shownRiskQuestion === assetListRiskKey(query);
        riskQuestion = question;
        shownRiskQuestion = assetListRiskKey(query);
        // Another period, currency or rate: the old figures are another question's, gone at once. A new list or a refresh keeps them
        // on screen until each row's new answer lands.
        if (!sameFigures) riskFigures = new Map();
        riskColumnsState = 'loading';
        try {
            const catalog = await fetchRiskCatalog();
            if (riskQuestion !== question) return;
            await loadAssetListRisk(assetIds, query, catalog, {
                stillWanted: () => riskQuestion === question,
                onRow: (assetId, figures) => {
                    riskFigures = new Map(riskFigures).set(assetId, figures);
                },
            });
        } catch {
            // The catalogue could not be read: the cells stay «…» until the next question; the API client logged the failure (H-60).
        } finally {
            if (riskQuestion === question) riskColumnsState = 'ready';
        }
    }

    // Only the table shows them: the card grid asks nothing, and a question in flight stops when the table goes.
    $effect(() => {
        const query = riskQuery;
        const assetKey = riskAssetKey;
        const refresh = riskRefresh;
        if (deps.viewMode() !== 'list') {
            untrack(() => {
                riskQuestion = '';
                riskColumnsState = 'idle';
            });
            return;
        }
        if (!query || assetKey === '') {
            // «All» still resolving its first day, or no asset: no question, and no figures of an older one left on screen.
            untrack(() => {
                riskQuestion = '';
                shownRiskQuestion = '';
                riskFigures = new Map();
                riskColumnsState = 'idle';
            });
            return;
        }
        untrack(() => void loadRiskColumns(query, assetKey.split(',').map(Number), refresh));
    });

    return {
        /** Whether a request for the Δ columns, or for the Δ over the range, is on its way. */
        get loading() {
            return periodChangesLoading;
        },
        /** The Δ columns the selected range shows. */
        get visiblePeriods() {
            return visiblePeriods;
        },
        /** One asset's Δ columns, or `undefined` while the backend has not answered for it. */
        deltasOf: (assetId: number) => periodDeltas.get(assetId),
        /** One asset's Δ over the range, or `undefined`. */
        rangeDeltaOf: (assetId: number) => rangeDeltas.get(assetId),
        /** The risk columns' figures, by asset id. */
        get riskFigures() {
            return riskFigures;
        },
        /** `idle` outside the table, `loading` while the question is asked, `ready` once answered. */
        get riskColumnsState() {
            return riskColumnsState;
        },
        loadPeriodChanges,
        applyLiveRangeDeltas,
        refreshRiskColumns,
    };
}
