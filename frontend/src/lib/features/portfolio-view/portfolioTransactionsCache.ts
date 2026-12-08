/**
 * portfolioTransactionsCache.ts — the Transactions tab's rows of the Dashboard and of a broker's page, kept for the
 * session per broker/period key (PERF-5c, rule E1): a return to the page, or to a key read before, draws them at once.
 *
 * - Only a current entry is given back: one whose request left after the last move of the `transactionsFreshness`
 *   mark. An old or missing one is asked again, as before the cache, with the table's own loading state.
 * - An answer whose request left before the mark moved is not kept: it is old already. Another account moves the mark,
 *   so a request left under another account is not kept either. An older order never replaces a newer one.
 * - Kept only when the partners and the events were read too (the caller decides; a failed side read is asked again).
 * - At most eight keys are kept, the oldest kept first to go. Another account starts empty. No TTL.
 *
 * @module features/portfolio-view/portfolioTransactionsCache
 */

import {registerClientSessionReset} from '$lib/stores/app/clientSession';
import {transactionsMark} from '$lib/features/transactions/transactionsFreshness';
import type {AssetEvent, TXReadItem} from '$lib/features/transactions/types';

export interface PortfolioTransactionsList {
    main: TXReadItem[];
    partners: TXReadItem[];
    eventTooltipMap: Map<number, AssetEvent>;
}

const LIMIT = 8;

const entries = new Map<string, {list: PortfolioTransactionsList; mark: number; order: number}>();

/** The rows kept under `key`, when they are still current; null otherwise. */
export function heldPortfolioTransactions(key: string): PortfolioTransactionsList | null {
    const entry = entries.get(key);
    return entry && entry.mark === transactionsMark() ? entry.list : null;
}

/** Keeps `list` under `key`, as the answer of a request that left with `sentMark`, the `order`-th one asked. */
export function keepPortfolioTransactions(key: string, list: PortfolioTransactionsList, sentMark: number, order: number): void {
    if (sentMark !== transactionsMark()) return;
    if ((entries.get(key)?.order ?? 0) > order) return;
    entries.delete(key);
    entries.set(key, {list, mark: sentMark, order});
    if (entries.size > LIMIT) entries.delete(entries.keys().next().value!);
}

export function resetPortfolioTransactionsCacheForTests(): void {
    entries.clear();
}

// The rows are the signed-in account's data.
registerClientSessionReset('portfolioTransactions', () => entries.clear());
