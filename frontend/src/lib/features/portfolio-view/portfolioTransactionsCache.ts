/**
 * portfolioTransactionsCache.ts — the Transactions tab's rows of the Dashboard and of a broker's page, kept for the
 * session per broker/period key (PERF-5c, rule E1): a return to the page, or to a key read before, draws them at once.
 *
 * - An entry is given back with whether it is `current`: its stamp (`transactionsFreshness`) says no signal moved the mark
 *   since its request left and that request left at most ten minutes ago. A current entry is used as it is; an old one is
 *   drawn locked while the rows are read again (the view's choice). Only a missing key is asked with a spinner.
 * - An answer is kept even when a signal moved the mark while it was on the way: it is old, and still better than
 *   nothing to show. One that left under another account is not kept (`session`), and an older order never replaces a
 *   newer one.
 * - Kept only when the partners and the events were read too (the caller decides; a failed side read is asked again).
 * - At most eight keys are kept, the oldest kept first to go. Another account starts empty.
 *
 * @module features/portfolio-view/portfolioTransactionsCache
 */

import {isClientSessionCurrent, registerClientSessionReset} from '$lib/stores/app/clientSession';
import {isCurrentStamp, type TransactionsStamp} from '$lib/features/transactions/transactionsFreshness';
import type {AssetEvent, TXReadItem} from '$lib/features/transactions/types';

export interface PortfolioTransactionsList {
    main: TXReadItem[];
    partners: TXReadItem[];
    eventTooltipMap: Map<number, AssetEvent>;
}

const LIMIT = 8;

const entries = new Map<string, {list: PortfolioTransactionsList; stamp: TransactionsStamp; order: number}>();

/** The rows kept under `key`, with whether they are still current; null when the key was never kept. */
export function heldPortfolioTransactions(key: string): {list: PortfolioTransactionsList; current: boolean} | null {
    const entry = entries.get(key);
    return entry ? {list: entry.list, current: isCurrentStamp(entry.stamp)} : null;
}

/** Keeps `list` under `key`, as the answer of the `order`-th request, which left with `stamp` under client session `session`. */
export function keepPortfolioTransactions(key: string, list: PortfolioTransactionsList, stamp: TransactionsStamp, order: number, session: number): void {
    if (!isClientSessionCurrent(session)) return;
    if ((entries.get(key)?.order ?? 0) > order) return;
    entries.delete(key);
    entries.set(key, {list, stamp, order});
    if (entries.size > LIMIT) entries.delete(entries.keys().next().value!);
}

export function resetPortfolioTransactionsCacheForTests(): void {
    entries.clear();
}

// The rows are the signed-in account's data.
registerClientSessionReset('portfolioTransactions', () => entries.clear());
