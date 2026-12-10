/**
 * Did a `POST /assets/prices/current` answer change a number? (ALLOC-2, decision of the developer, 09/12/2026.)
 *
 * The endpoint writes today's candle, but only when a provider's quote for today differs from the stored close
 * (`price_query.py`, F.2 and F.3). A live poll — the Dashboard's, every 60 s — mostly brings the same quote back, and
 * counting each answer as a write made every report, risk and lots answer stale every minute for nothing. So the bus asks
 * this module: the answer is compared with the last one seen, per asset, with no new field in the backend.
 *
 * - An item counts only when it carries a number and its `source` is not `db:*`: a fallback to the stored price, an
 *   error or a paused provider (`RATE_LIMITED`) writes nothing, so it neither is a change nor moves what is held.
 * - The first quote of an asset is a change: nothing to compare it with, and it may be the day's first candle.
 * - A later quote is a change when its value (a number: `102.5` and `102.50` are the same) or its `as_of_date` differs.
 * - An answer that cannot be read counts as a change, as for the syncs: a stale view nobody refreshes is worse than one
 *   request too many.
 *
 * What is held is dropped whenever the bus carries any other signal (a sync that wrote, a manual price, a refresh, a
 * catch-up…: the stored close may now differ from the quote held, and the next poll, which would rewrite it, must count)
 * and when the account changes.
 */
import {registerClientSessionReset} from '$lib/stores/app/clientSession';

interface HeldQuote {
    value: number;
    asOf: string | null;
}

const held = new Map<number, HeldQuote>();

function asRecord(value: unknown): Record<string, unknown> | null {
    return value !== null && typeof value === 'object' && !Array.isArray(value) ? (value as Record<string, unknown>) : null;
}

/** The item's quote: a number from a provider, with no error and not the stored fallback; null for any other item. */
function quoteOf(item: unknown): ({assetId: number} & HeldQuote) | null {
    const record = asRecord(item);
    if (record === null) return null;
    const assetId = record.asset_id;
    if (typeof assetId !== 'number' || !Number.isFinite(assetId)) return null;
    if (record.value === null || record.value === undefined || record.value === '') return null;
    const value = Number(record.value);
    if (!Number.isFinite(value)) return null;
    // An error, or a paused provider (`RATE_LIMITED`), even beside the last saved number: nothing was fetched.
    if (record.error != null || record.error_code != null) return null;
    if (typeof record.source === 'string' && record.source.startsWith('db:')) return null;
    return {assetId, value, asOf: typeof record.as_of_date === 'string' ? record.as_of_date : null};
}

/**
 * Compares a `prices/current` answer with the last quotes seen, keeps the new ones and says whether any asset changed.
 *
 * @param data — the response body (`FACurrentPriceResponse`); an unreadable one counts as a change.
 */
export function currentPricesChanged(data: unknown): boolean {
    const results = asRecord(data)?.results;
    if (!Array.isArray(results)) return true;
    let changed = false;
    for (const item of results) {
        const quote = quoteOf(item);
        if (quote === null) continue;
        const before = held.get(quote.assetId);
        if (before === undefined || before.value !== quote.value || before.asOf !== quote.asOf) changed = true;
        held.set(quote.assetId, {value: quote.value, asOf: quote.asOf});
    }
    return changed;
}

/** Drops every quote held: the next answer counts as a first one. */
export function forgetCurrentPrices(): void {
    held.clear();
}

registerClientSessionReset('currentPriceChange', forgetCurrentPrices);
