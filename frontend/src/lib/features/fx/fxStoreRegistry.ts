/**
 * FX Store Registry — Global registry of TimeSeriesStore instances for FX pairs.
 *
 * Provides a shared TimeSeriesStore<FxDataPoint> for each currency pair.
 * The same instance is used by FxCard in the list page and the FX detail page,
 * so navigating from card → detail preserves cached data (only gaps are fetched).
 *
 * Keys are slugs in alphabetical order (e.g., "EUR-USD"), matching the backend
 * convention where base < quote.
 *
 * After a price catch-up on the server (`{kind: 'prices'}` on the portfolio bus) every store is marked stale: the
 * next read of a range, or of a date through lookupFxRate, asks the server again, while the points stay readable
 * (Z-14).
 *
 * @module features/fx/fxStoreRegistry
 */

import type {TimeSeriesPoint} from '../../stores/core/TimeSeriesStore';
import {TimeSeriesStore} from '../../stores/core/TimeSeriesStore';
import {registerPortfolioMutationListener} from '../../stores/portfolio/portfolioMutation';
import {firstDateOf, rememberFirstDate} from '../../stores/firstSeriesDates';
import {canonicalCacheKey, fxAnswerGenerations, fxCardSignalAnswers} from '../../stores/signalResultCache';
import type {ChainStep} from '$lib/utils/currency/currencyGraph';
import {zodiosApi} from '$lib/api';
import {BULK_SIGNAL_MARGIN_DAYS, MIN_START, bulkRangeDays, sendBulkBatches} from '$lib/api/bulkBatches';
import {todayIso} from '$lib/utils/dateOnly';
import {schemas} from '$lib/api/generated';
import {z} from 'zod';

// Re-export ChainStep for consumers that import from fxStoreRegistry
export type {ChainStep};

// ============================================================================
// FX DATA TYPES
// ============================================================================

/**
 * FX time-series data point.
 * Derived from POST /fx/currencies/convert response with amount=1.
 */
export interface FxDataPoint extends TimeSeriesPoint {
    /** ISO date YYYY-MM-DD */
    date: string;
    /** Exchange rate (1 base = rate * quote); null means API has a point without a rate */
    rate: number | null;
    /**
     * The pair read the other way, the backend's `inverse_rate` (one over `rate` at 15 significant digits, DF-8h-7):
     * the registry never divides. Null where `rate` is, or where the backend sent none.
     */
    inverseRate: number | null;
    /** Backward-fill info — null means exact date match */
    backwardFillInfo: {
        actualRateDate: string;
        daysBack: number; // = staleDays for gradient opacity
    } | null;
}

export function parseFxRate(rate: string | number | null | undefined): number | null {
    if (rate === null || rate === undefined || rate === '') return null;
    const parsed = Number(rate);
    return Number.isFinite(parsed) && parsed > 0 ? parsed : null;
}

/** The two rates of a point, as far as reading a direction needs them. */
export type FxRatePair = {rate: number | null; inverseRate: number | null};

/**
 * The rate of `point` in the direction shown: its `rate`, or the backend's `inverseRate` when the pair is read the other
 * way (DF-8h-7). It picks a field and never divides. A missing or legacy zero rate is null.
 */
export function displayFxRate(point: FxRatePair, inverted: boolean): number | null {
    const value = inverted ? point.inverseRate : point.rate;
    return value !== null && value !== undefined && value > 0 ? value : null;
}

/** `point` read in the direction asked: read the other way, its two rates swap (DF-8h-7). Zero rates become null. */
export function orientedFxPoint<P extends FxRatePair>(point: P, inverted: boolean): P {
    return {...point, rate: displayFxRate(point, inverted), inverseRate: displayFxRate(point, !inverted)};
}

/**
 * FX pair configuration derived from GET /fx/providers/routes.
 * Represents a unique currency pair with its route configuration.
 */
export interface FxPairConfig {
    /** Base currency ISO code (alphabetically first) */
    base: string;
    /** Quote currency ISO code (alphabetically second) */
    quote: string;
    /** Slug for routing: "EUR-USD" */
    slug: string;
    /** Route configurations ordered by priority */
    providers: Array<{
        /** Direct provider code or ordered CHAIN: provider label, including repeated steps */
        providerCode: string;
        priority: number;
        /** Full chain steps — 1 step = direct, 2+ = chain */
        chainSteps: ChainStep[];
        fetchInterval?: number | null;
    }>;
}

// ============================================================================
// REGISTRY
// ============================================================================

/** Global registry of FX TimeSeriesStore instances, keyed by pair slug */
const fxStores: Map<string, TimeSeriesStore<FxDataPoint>> = new Map();

// A catch-up may have filled or corrected any range a store holds (Z-14). The live poll's writes (`kind: 'mutation'`,
// every 30 s) and the portfolio's Refresh (`kind: 'refresh'`) leave the stores alone.
registerPortfolioMutationListener('fxStoreRegistry', (signal) => {
    if (signal.kind !== 'prices') return;
    for (const store of fxStores.values()) store.markStale();
});

/**
 * Create a pair slug from base and quote currencies.
 * Always in alphabetical order (matching backend convention).
 *
 * @example
 * createPairSlug('EUR', 'USD') → 'EUR-USD'
 * createPairSlug('USD', 'EUR') → 'EUR-USD'  // normalized
 */
export function createPairSlug(base: string, quote: string): string {
    const a = base.toUpperCase();
    const b = quote.toUpperCase();
    return a < b ? `${a}-${b}` : `${b}-${a}`;
}

/**
 * Parse a pair slug back into base and quote currencies.
 *
 * @example
 * parsePairSlug('EUR-USD') → { base: 'EUR', quote: 'USD' }
 */
export function parsePairSlug(slug: string): {base: string; quote: string} {
    const parts = slug.split('-');
    if (parts.length !== 2) {
        throw new Error(`Invalid pair slug: "${slug}". Expected format: "AAA-BBB"`);
    }
    return {base: parts[0].toUpperCase(), quote: parts[1].toUpperCase()};
}

/**
 * Get or create a TimeSeriesStore for a currency pair.
 * If the store already exists, returns the shared instance.
 *
 * @param slug - Pair slug in alphabetical order (e.g., "EUR-USD")
 */
export function getFxStore(slug: string): TimeSeriesStore<FxDataPoint> {
    let store = fxStores.get(slug);
    if (!store) {
        store = new TimeSeriesStore<FxDataPoint>();
        fxStores.set(slug, store);
    }
    return store;
}

/**
 * Get a store by base/quote currencies (convenience wrapper).
 * Normalizes to alphabetical order automatically.
 */
export function getFxStoreByPair(base: string, quote: string): TimeSeriesStore<FxDataPoint> {
    return getFxStore(createPairSlug(base, quote));
}

/**
 * Invalidate all FX stores (for global refresh).
 */
export function invalidateAllFxStores(): void {
    for (const store of fxStores.values()) {
        store.invalidateAll();
    }
}

/**
 * Remove a specific FX store from the registry (for pair deletion).
 */
export function removeFxStore(slug: string): boolean {
    const store = fxStores.get(slug);
    if (store) {
        store.invalidateAll();
        fxStores.delete(slug);
        return true;
    }
    return false;
}

/**
 * Get all registered pair slugs.
 */
export function getRegisteredPairs(): string[] {
    return Array.from(fxStores.keys());
}

/**
 * Convert a FXConversionResult from the API to an FxDataPoint.
 *
 * @param result - Single conversion result from POST /fx/currencies/convert
 */
type FxApiDataPoint = {
    conversion_date: string;
    rate?: string | null | Array<string | null>;
    inverse_rate?: string | null | Array<string | null>;
    backward_fill_info?:
        | {
              actual_rate_date: string;
              days_back: number;
          }
        | null
        | Array<{
              actual_rate_date: string;
              days_back: number;
          } | null>;
};

export function apiResultToFxDataPoint(result: FxApiDataPoint): FxDataPoint {
    if (Array.isArray(result.rate) || Array.isArray(result.inverse_rate) || Array.isArray(result.backward_fill_info)) {
        throw new TypeError('Expected one FX conversion result per requested date');
    }
    return {
        date: result.conversion_date,
        rate: parseFxRate(result.rate),
        inverseRate: parseFxRate(result.inverse_rate),
        backwardFillInfo: result.backward_fill_info
            ? {
                  actualRateDate: result.backward_fill_info.actual_rate_date,
                  daysBack: result.backward_fill_info.days_back,
              }
            : null,
    };
}

export function apiResultsToCanonicalFxDataPoints(results: Array<Parameters<typeof apiResultToFxDataPoint>[0]>, displayedOrientationIsInverted: boolean): FxDataPoint[] {
    // Asked in the displayed direction, a result is the canonical one read the other way: its two rates swap (DF-8h-7)
    return results.map(apiResultToFxDataPoint).map((point) => (displayedOrientationIsInverted ? orientedFxPoint(point, true) : point));
}

// ============================================================================
// SPOT LOOKUPS
// ============================================================================

/**
 * Synchronous cache-only lookup. Returns the FxDataPoint if already cached,
 * undefined otherwise. Use for instant reads without triggering fetches.
 */
export function lookupFxRateSync(base: string, quote: string, date: string): FxDataPoint | undefined {
    const slug = createPairSlug(base, quote);
    const store = fxStores.get(slug);
    if (!store) return undefined;
    const point = store.get(date);
    if (!point) return undefined;
    const {base: canonBase} = parsePairSlug(slug);
    // Stored is canonBase→canonQuote; the other way its two rates swap, nothing is divided (DF-8h-7)
    return orientedFxPoint(point, canonBase !== base.toUpperCase());
}

// ============================================================================
// RANGE HELPERS
// ============================================================================

/**
 * Ensure FX data for the given pair and date range is loaded into the cache.
 * Gap-detection + bulk fetch + merge — all in one call.
 *
 * @param slug   Pair slug in alphabetical order (e.g. "EUR-USD")
 * @param start  Start date YYYY-MM-DD (inclusive)
 * @param end    End date YYYY-MM-DD (inclusive)
 * @returns      All cached FxDataPoints in [start, end] after loading
 */
export async function ensureFxRangeLoaded(slug: string, start: string, end: string): Promise<FxDataPoint[]> {
    const store = getFxStore(slug);
    const gaps = store.getMissingIntervals(start, end);

    if (gaps.length > 0) {
        const {base: canonBase, quote: canonQuote} = parsePairSlug(slug);
        const convertRequests = gaps.map((gap) => ({
            from_amount: {code: canonBase, amount: '1'},
            to: canonQuote,
            date_range: {start: gap.start, end: gap.end},
        }));

        try {
            const response = await zodiosApi.convert_currency_bulk_api_v1_fx_currencies_convert_post(convertRequests);
            const results = (response as any)?.results ?? [];
            const points = results.map(apiResultToFxDataPoint);
            if (points.length > 0) store.merge(points);
            // Mark all fetched gaps so getMissingIntervals won't re-detect them
            for (const gap of gaps) store.markFetched(gap.start, gap.end);
        } catch (e: any) {
            if (e?.response?.status === 404) {
                // No rates available for this pair/range — mark fetched to avoid re-fetching
                for (const gap of gaps) store.markFetched(gap.start, gap.end);
            }
            // Network / 5xx errors: don't mark — allow retry on next call
        }
    }

    return store.getRange(start, end).data;
}

/**
 * Load a pair's rates from its first stored day to `end` (Y2-CMP): the comparison of a detail page on «All» starts where the pair begins.
 * The server resolves the sentinel `min`; the day it answers with is remembered for the session (`firstSeriesDates`), so a next call asks
 * the store's own gaps from there. A pair the server does not know, or a failed request, leaves the store as it was. Never throws.
 */
export async function ensureFxRangeFromFirstDay(slug: string, end: string): Promise<void> {
    const known = firstDateOf('fx', slug);
    if (known !== undefined) {
        await ensureFxRangeLoaded(slug, known, end);
        return;
    }
    const {base, quote} = parsePairSlug(slug);
    try {
        const response = await zodiosApi.convert_currency_bulk_api_v1_fx_currencies_convert_post([{from_amount: {code: base, amount: '1'}, to: quote, date_range: {start: 'min' as const, end}}]);
        const points = ((response as any)?.results ?? []).map(apiResultToFxDataPoint) as FxDataPoint[];
        if (points.length === 0) return;
        const store = getFxStore(slug);
        store.merge(points);
        const first = points.reduce((earliest, point) => (point.date < earliest ? point.date : earliest), points[0].date);
        rememberFirstDate('fx', slug, first);
        store.markFetched(first, end);
    } catch {
        // Network or server failure: nothing marked, the next call asks again
    }
}

/**
 * Bulk-load FX data for multiple pairs in a single HTTP call.
 * Collects gaps from all pairs, issues one /fx/currencies/convert request,
 * and distributes results back to per-pair stores.
 *
 * @param requests  Array of { slug, start, end } for each pair
 * @returns         Map from slug to FxDataPoint[] (all cached data in [start, end])
 */
export async function ensureFxRangeLoadedBulk(requests: Array<{slug: string; start: string; end: string}>): Promise<Map<string, FxDataPoint[]>> {
    // Collect all gaps across all pairs
    type GapEntry = {slug: string; base: string; quote: string; gap: {start: string; end: string}};
    const allGaps: GapEntry[] = [];

    for (const req of requests) {
        const store = getFxStore(req.slug);
        const gaps = store.getMissingIntervals(req.start, req.end);
        if (gaps.length > 0) {
            const {base, quote} = parsePairSlug(req.slug);
            for (const gap of gaps) {
                allGaps.push({slug: req.slug, base, quote, gap});
            }
        }
    }

    // If there are gaps, fetch them all in one bulk call
    if (allGaps.length > 0) {
        const convertRequests = allGaps.map((entry) => ({
            from_amount: {code: entry.base, amount: '1'},
            to: entry.quote,
            date_range: {start: entry.gap.start, end: entry.gap.end},
        }));

        try {
            const response = await zodiosApi.convert_currency_bulk_api_v1_fx_currencies_convert_post(convertRequests);
            const results = (response as any)?.results ?? [];

            // Group results by pair slug for efficient store updates
            const pointsBySlug = new Map<string, FxDataPoint[]>();
            for (const result of results) {
                const fromCode = result.from_amount?.code;
                const toCode = result.to_amount?.code;
                if (!fromCode || !toCode) continue;
                const slug = createPairSlug(fromCode, toCode);
                const point = apiResultToFxDataPoint(result);
                if (!pointsBySlug.has(slug)) pointsBySlug.set(slug, []);
                pointsBySlug.get(slug)!.push(point);
            }

            // Merge results into each pair's store
            for (const [slug, points] of pointsBySlug) {
                if (points.length > 0) {
                    getFxStore(slug).merge(points);
                }
            }

            // Mark all gaps as fetched (even those with no results — avoids re-fetch)
            for (const entry of allGaps) {
                getFxStore(entry.slug).markFetched(entry.gap.start, entry.gap.end);
            }
        } catch (e: any) {
            if (e?.response?.status === 404) {
                // No rates for any pair — mark all fetched to avoid re-fetch
                for (const entry of allGaps) {
                    getFxStore(entry.slug).markFetched(entry.gap.start, entry.gap.end);
                }
            }
            // Network / 5xx errors: don't mark — allow retry
        }
    }

    // Return all cached data for each requested pair
    const resultMap = new Map<string, FxDataPoint[]>();
    for (const req of requests) {
        resultMap.set(req.slug, getFxStore(req.slug).getRange(req.start, req.end).data);
    }
    return resultMap;
}

export interface FxRatesAndSignalsBulkRequest {
    slug: string;
    /**
     * The first day asked, or the sentinel `min` (FB-7b): the pair's first stored rate, which the server answers. The store is then
     * marked fetched from the first rate that came, and the session remembers that day.
     */
    start: string;
    end: string;
    signals: Array<z.input<typeof schemas.SignalRequest>>;
    displayedInverted: boolean;
}

export interface FxRatesAndSignalsBulkResult {
    dataBySlug: Map<string, FxDataPoint[]>;
    signalsBySlug: Map<string, Array<z.output<typeof schemas.SignalResult>>>;
}

/**
 * Load every FX pair requiring rates and/or signals through one bulk POST, split into batches when the pairs would
 * pass the backend's caps (lot Z-27, `lib/api/bulkBatches.ts`); what answered is applied once every batch settled.
 * Rates stay in canonical stores; signal results preserve each card's displayed orientation.
 *
 * Signals already answered for the very same request, over rates the store still holds, come back without being asked
 * (PERF-4a, `fxCardSignalAnswers`). Only a whole answer is kept, and never one with a failed signal: «retry» asks it
 * again without invalidating anything. A request from `min` is always sent: its answer says the pair's first day.
 */
export async function loadFxRatesAndSignalsBulk(requests: FxRatesAndSignalsBulkRequest[]): Promise<FxRatesAndSignalsBulkResult> {
    type RequestEntry = {
        slug: string;
        start: string;
        end: string;
        displayedInverted: boolean;
        signals: FxRatesAndSignalsBulkRequest['signals'];
    };
    const entries: RequestEntry[] = [];

    for (const request of requests) {
        const store = getFxStore(request.slug);
        const gaps = request.start === MIN_START ? [] : store.getMissingIntervals(request.start, request.end);
        if (request.signals.length > 0 || request.start === MIN_START) {
            entries.push(request);
            continue;
        }
        for (const gap of gaps) {
            entries.push({
                ...request,
                start: gap.start,
                end: gap.end,
            });
        }
    }

    const signalsBySlug = new Map<string, Array<z.output<typeof schemas.SignalResult>>>();
    const firstDaysAsked = new Map<string, string>();

    const toConvertRequest = (entry: RequestEntry) => {
        const {base, quote} = parsePairSlug(entry.slug);
        const from = entry.displayedInverted ? quote : base;
        const to = entry.displayedInverted ? base : quote;
        return {
            from_amount: {code: from, amount: '1'},
            to,
            date_range: {start: entry.start, end: entry.end},
            signals: entry.signals,
        };
    };

    /** Where the signals of each entry that may be kept are filed, read before anything is sent. */
    const filings = new Map<RequestEntry, {key: string; generations: number[]}>();
    const toSend = entries.filter((entry) => {
        if (entry.signals.length === 0 || entry.start === MIN_START) return true;
        const store = getFxStore(entry.slug);
        const filing = {key: canonicalCacheKey(toConvertRequest(entry)), generations: fxAnswerGenerations(store.generation)};
        filings.set(entry, filing);
        if (store.getMissingIntervals(entry.start, entry.end).length > 0) return true;
        const kept = fxCardSignalAnswers.get(filing.key, filing.generations);
        if (kept === null) return true;
        signalsBySlug.set(entry.slug, kept);
        return false;
    });

    if (toSend.length > 0) {
        // An entry with signals builds its daily items and its signal items, warm-up included.
        const today = todayIso();
        const outcome = await sendBulkBatches(
            toSend,
            (entry) => {
                const days = bulkRangeDays(entry.start, entry.end, today);
                return entry.signals.length > 0 ? 2 * days + BULK_SIGNAL_MARGIN_DAYS : days;
            },
            (batch) => zodiosApi.convert_currency_bulk_api_v1_fx_currencies_convert_post(batch.map(toConvertRequest)),
        );

        const pointsBySlug = new Map<string, FxDataPoint[]>();
        for (const {answer} of outcome.answers) {
            for (const result of (answer as any)?.results ?? []) {
                const fromCode = result.from_amount?.code;
                const toCode = result.to_amount?.code;
                if (!fromCode || !toCode) continue;
                const slug = createPairSlug(fromCode, toCode);
                const {base: canonicalBase} = parsePairSlug(slug);
                const [point] = apiResultsToCanonicalFxDataPoints([result], fromCode !== canonicalBase);
                if (!pointsBySlug.has(slug)) pointsBySlug.set(slug, []);
                pointsBySlug.get(slug)!.push(point);
            }
        }

        for (const [slug, points] of pointsBySlug) {
            if (points.length > 0) getFxStore(slug).merge(points);
        }
        // Asked from `min`: nothing exists before the first rate that came, and the session keeps its day
        for (const entry of toSend) {
            if (entry.start !== MIN_START) continue;
            const days = (pointsBySlug.get(entry.slug) ?? []).map((point) => point.date);
            if (days.length === 0) continue;
            const firstDay = days.reduce((earliest, day) => (day < earliest ? day : earliest));
            firstDaysAsked.set(entry.slug, firstDay);
            rememberFirstDate('fx', entry.slug, firstDay);
        }

        // A request_index is local to the request that carried it: it points into that batch's entries.
        const answered = new Map<RequestEntry, Array<z.output<typeof schemas.SignalResult>>>();
        for (const {batch, answer} of outcome.answers) {
            for (const group of (answer as any)?.signal_results ?? []) {
                const entry = batch.items[group.request_index];
                if (!entry) continue;
                const parsedSignals = Array.isArray(group.signals) ? group.signals.map((signal: unknown) => schemas.SignalResult.parse(signal)) : [];
                signalsBySlug.set(entry.slug, parsedSignals);
                answered.set(entry, parsedSignals);
            }
        }

        for (const {batch} of outcome.answers) {
            for (const entry of batch.items) {
                const firstDay = entry.start === MIN_START ? firstDaysAsked.get(entry.slug) : entry.start;
                if (firstDay !== undefined) getFxStore(entry.slug).markFetched(firstDay, entry.end);
            }
        }

        if (outcome.failed) {
            const error = outcome.error as any;
            if (error?.response?.status === 404) {
                for (const entry of outcome.failedBatch?.items ?? []) {
                    if (entry.start !== MIN_START) getFxStore(entry.slug).markFetched(entry.start, entry.end);
                }
            }
            // The server answers 404 when nothing in a call converts and nothing in it carries signals. With signals
            // answered from memory the cards left to send can be such a call on their own: they have no rate, as in a
            // call that held the others, and the kept signals are still given. Only when that call was the whole
            // sending: a refused batch stops it, and what comes after never left.
            const wholeSending = outcome.failedBatch?.items.length === toSend.length;
            const noRatesLeft = error?.response?.status === 404 && wholeSending && toSend.length < entries.length && toSend.every((entry) => entry.signals.length === 0);
            if (!noRatesLeft) throw error;
        }

        for (const [entry, signals] of answered) {
            const filing = filings.get(entry);
            if (filing && !signals.some((signal) => signal.status === 'failed')) fxCardSignalAnswers.set(filing.key, filing.generations, signals);
        }
    }

    return {
        dataBySlug: new Map(requests.map((request) => [request.slug, getFxStore(request.slug).getRange(request.start === MIN_START ? (firstDaysAsked.get(request.slug) ?? request.end) : request.start, request.end).data])),
        signalsBySlug,
    };
}

/**
 * Async lookup with auto-fetch. Checks cache first, fetches from backend if miss.
 * Result is merged into TimeSeriesStore for future cache hits.
 * Returns null if the pair is not configured (404) or fetch fails.
 * A returned point may carry rate:null when the API has the date but no rate.
 */
export async function lookupFxRate(base: string, quote: string, date: string): Promise<FxDataPoint | null> {
    const cached = lookupFxRateSync(base, quote, date);
    // A point a price catch-up made stale is asked again (Z-14).
    if (cached && getFxStoreByPair(base, quote).getMissingIntervals(date, date).length === 0) return cached;

    const slug = createPairSlug(base, quote);
    const {base: canonBase, quote: canonQuote} = parsePairSlug(slug);
    try {
        const response = await zodiosApi.convert_currency_bulk_api_v1_fx_currencies_convert_post([
            {
                from_amount: {code: canonBase, amount: '1'},
                to: canonQuote,
                date_range: {start: date, end: date},
            },
        ]);
        const results = (response as any)?.results || [];
        if (results.length === 0) return null;
        const point = apiResultToFxDataPoint(results[0]);
        // Merge into cache
        const store = getFxStore(slug);
        store.merge([point]);
        store.markFetched(date, date);
        // Return in requested direction: the other way, its two rates swap (DF-8h-7)
        return orientedFxPoint(point, canonBase !== base.toUpperCase());
    } catch {
        return null;
    }
}
