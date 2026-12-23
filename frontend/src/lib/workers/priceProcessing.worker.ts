/**
 * priceProcessing.worker.ts — Web Worker script that validates + transforms a CHUNK of
 * the bulk asset-prices-query response, off the main thread.
 *
 * Run by instances spawned from a shared `WorkerPool` (see `workerPool.ts`). Each task
 * receives a subset of the `items` array from `POST /api/v1/assets/prices/query`'s raw
 * (not-yet-validated) response, validates every item with a schema that matches the
 * one the generated Zodios client would use (`priceQuerySchema.ts`), then computes the SAME
 * derived UI state (last price, the delta over the range, chart-ready points) the Assets list
 * page already computed on the main thread — identical schema, identical algorithm,
 * only WHERE it runs changes.
 *
 * Why this exists: the single bulk request itself is intentional (backend runs one SQL
 * query for all requested assets) and must not be split into many smaller requests.
 * What WAS blocking the main thread (and, transitively, delaying click/navigation
 * handling — same-thread, single-threaded JS) was validating + transforming the
 * response for every asset in one synchronous block. Splitting that CPU-bound work
 * across a worker pool moves it off the main thread entirely, and distributing it
 * across multiple worker instances lets it run on separate CPU cores in parallel.
 *
 * @module workers/priceProcessing.worker
 */

// Nothing but types from the API client: its schema object alone would put every API
// schema in the worker's bundle, and the `$lib/api` barrel cannot be bundled in a worker
// at all (its Zodios HTTP client imports SvelteKit runtime modules).
import {priceQueryResultSchema, type PriceSignalResult} from './priceQuerySchema';
import {apiPricesToAssetPricePoints, computeDerivedPriceState, type AssetPricePoint, type DerivedPriceState} from '$lib/features/assets/assetPriceDerived';
import type {WorkerRequestMessage, WorkerResponseMessage} from './workerPool';

/** One raw (unvalidated) bulk-query result item, as received over the wire. */
export type RawPriceQueryResultItem = unknown;

export interface PriceProcessingRequest {
    /** Raw (unvalidated) `items` entries from the bulk prices query response. */
    items: RawPriceQueryResultItem[];
}

export interface ProcessedAssetResult {
    assetId: number;
    /** The position of the item in the request it answers (the workers' chunks and the pool's balancing reorder the results). */
    requestIndex: number;
    /** The step of the item's prices: `daily`, or `weekly` or `monthly` when the item was sampled (Z-29b). */
    resolution: 'daily' | 'weekly' | 'monthly';
    mappedPoints: AssetPricePoint[];
    derived: DerivedPriceState;
    signals: PriceSignalResult[];
}

export interface PriceProcessingResponse {
    results: ProcessedAssetResult[];
    /** Items that failed Zod validation — surfaced so the caller can log/report them
     *  instead of silently dropping malformed entries. */
    invalidItemErrors: string[];
}

export function processPriceRequest(request: PriceProcessingRequest): PriceProcessingResponse {
    const results: ProcessedAssetResult[] = [];
    const invalidItemErrors: string[] = [];

    for (const [requestIndex, rawItem] of request.items.entries()) {
        const parsed = priceQueryResultSchema.safeParse(rawItem);
        if (!parsed.success) {
            // Paths and codes only: a schema message can quote the value it refused, and these lines reach the console.
            invalidItemErrors.push(parsed.error.issues.map((issue) => `${issue.path.join('.')}: ${issue.code}`).join('; '));
            continue;
        }

        const item = parsed.data;
        const prices = item.prices ?? [];
        results.push({
            assetId: item.asset_id,
            requestIndex,
            resolution: item.resolution ?? 'daily',
            mappedPoints: apiPricesToAssetPricePoints(prices),
            // The generated type of a nullable object is wider than the schema's: an array is never what the backend sends.
            derived: computeDerivedPriceState(prices, Array.isArray(item.sample_bounds) ? null : item.sample_bounds),
            signals: item.signals ?? [],
        });
    }

    return {results, invalidItemErrors};
}

if (typeof self !== 'undefined') {
    self.onmessage = (event: MessageEvent<WorkerRequestMessage<PriceProcessingRequest>>) => {
        const {id, payload} = event.data;

        try {
            const result = processPriceRequest(payload);
            const response: WorkerResponseMessage<PriceProcessingResponse> = {id, result};
            (self as unknown as Worker).postMessage(response);
        } catch (error) {
            const response: WorkerResponseMessage<PriceProcessingResponse> = {
                id,
                error: error instanceof Error ? error.message : 'Unknown error while processing price chunk.',
            };
            (self as unknown as Worker).postMessage(response);
        }
    };
}
