/**
 * transactionsFreshness.ts — what makes kept transaction rows old (PERF-5, rule E1): one mark, read by every cache of
 * transaction rows (the Transactions page's list, the Transactions tab of the Dashboard and of a broker's page).
 *
 * - Every signal of the portfolio bus moves it: any write that counts there, «Aggiorna», a price catch-up. Two are left
 *   out, for they cannot touch a transaction row: the live quote (`prices/current` writes today's price alone) and the
 *   writes under `/fx/` (a transaction row carries no converted value).
 * - «Aggiorna» of a page that holds rows moves it too (`ageTransactions`), even when the read that follows fails.
 * - Another account moves it.
 * - Time is the other way a kept list grows old: ten minutes after its read left (developer decision of 09/12/2026, on top
 *   of rule E1). A write by someone else cannot be heard here, so a list is trusted for ten minutes at most.
 *
 * A cache files each answer with the stamp its request left with (the mark and the time): an answer whose stamp is no
 * longer current is old, and a view draws it locked while it reads the list again (`isCurrentStamp`).
 *
 * @module features/transactions/transactionsFreshness
 */

import {registerClientSessionReset} from '$lib/stores/app/clientSession';
import {registerPortfolioMutationListener} from '$lib/stores/portfolio/portfolioMutation';

let mark = 0;

/** How long a kept list is trusted, counted from the moment its read left. */
export const TRANSACTIONS_FRESH_MS = 10 * 60_000;

/** What a read leaves with, filed with its answer. */
export interface TransactionsStamp {
    mark: number;
    /** `Date.now()` when the request left. */
    at: number;
}

/** The current mark: read when a request leaves, filed with its answer. */
export function transactionsMark(): number {
    return mark;
}

/** The stamp of a read that leaves now. */
export function transactionsStamp(): TransactionsStamp {
    return {mark, at: Date.now()};
}

/** Whether an answer filed with `stamp` may still be trusted: no signal since, and read at most ten minutes ago. A clock
 *  set back (a negative age) is not trusted. */
export function isCurrentStamp(stamp: TransactionsStamp): boolean {
    const age = Date.now() - stamp.at;
    return stamp.mark === mark && age >= 0 && age <= TRANSACTIONS_FRESH_MS;
}

/** Whatever is kept stops being current. */
export function ageTransactions(): void {
    mark += 1;
}

// Registered under the key the Transactions page's list used before the mark moved here (PERF-5c): one listener.
registerPortfolioMutationListener('transactionsList', (signal) => {
    if (signal.kind === 'mutation' && (signal.path === '/api/v1/assets/prices/current' || signal.path.startsWith('/api/v1/fx/'))) return;
    mark += 1;
});

// The rows are the signed-in account's data.
registerClientSessionReset('transactionsFreshness', () => {
    mark += 1;
});
