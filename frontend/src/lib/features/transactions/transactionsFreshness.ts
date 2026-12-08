/**
 * transactionsFreshness.ts — what makes kept transaction rows old (PERF-5, rule E1): one mark, read by every cache of
 * transaction rows (the Transactions page's list, the Transactions tab of the Dashboard and of a broker's page).
 *
 * - Every signal of the portfolio bus moves it: any write that counts there, «Aggiorna», a price catch-up. Two are left
 *   out, for they cannot touch a transaction row: the live quote (`prices/current` writes today's price alone) and the
 *   writes under `/fx/` (a transaction row carries no converted value).
 * - «Aggiorna» of a page that holds rows moves it too (`ageTransactions`), even when the read that follows fails.
 * - Another account moves it. No TTL.
 *
 * A cache files each answer with the mark its request left with: below the current one, the answer is old.
 *
 * @module features/transactions/transactionsFreshness
 */

import {registerClientSessionReset} from '$lib/stores/app/clientSession';
import {registerPortfolioMutationListener} from '$lib/stores/portfolio/portfolioMutation';

let mark = 0;

/** The current mark: read when a request leaves, filed with its answer. */
export function transactionsMark(): number {
    return mark;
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
