/**
 * transactionsListCache.ts — what the Transactions page asks for its list, kept for the session (PERF-5, rule E1): the
 * rows, the partners that fell outside them and the linked asset events. A return to the page draws it at once, and
 * asks the server again only when something may have changed it.
 *
 * - Current while no signal of the portfolio bus has passed since it left: any write that counts there, «Aggiorna»,
 *   a price catch-up. Two are left out, for they cannot touch what is kept: the live quote (`prices/current` writes
 *   today's price alone) and the writes under `/fx/` (a transaction row carries no converted value).
 * - Kept as current only when all three reads answered: a failed partner or event read is asked again next time.
 * - Another account starts empty. No TTL.
 *
 * It is not `txStore`: that one holds whatever table is on screen (a broker's tab replaces it with its own rows), so
 * the page fills it again whenever it draws this list.
 *
 * @module features/transactions/transactionsListCache
 */

import {zodiosApi} from '$lib/api';
import {getClientSessionGeneration, isClientSessionCurrent, registerClientSessionReset} from '$lib/stores/app/clientSession';
import {registerPortfolioMutationListener} from '$lib/stores/portfolio/portfolioMutation';
import {fetchEventTooltipMap, fetchPartnerRows} from './loadTransactionRows';
import type {AssetEvent, TXReadItem} from './types';

export interface TransactionsList {
    main: TXReadItem[];
    partners: TXReadItem[];
    eventTooltipMap: Map<number, AssetEvent>;
}

/** Bumped by whatever may have changed the list; read when a request leaves and filed with its answer. */
let mark = 0;
/** Orders the reads: an older answer landing late never replaces a newer one. */
let asked = 0;
let held: {list: TransactionsList; mark: number; order: number; complete: boolean} | null = null;

/** The list the session holds, and whether it is still current; null when none was read. */
export function heldTransactionsList(): {list: TransactionsList; current: boolean} | null {
    return held ? {list: held.list, current: held.complete && held.mark === mark} : null;
}

/** «Aggiorna» on the page (rule E1): what is held stops being current, even when the read that follows fails. */
export function ageTransactionsList(): void {
    mark += 1;
}

async function orEmpty<T>(read: Promise<T>, empty: T): Promise<{value: T; read: boolean}> {
    try {
        return {value: await read, read: true};
    } catch (error) {
        console.warn('[transactions] a read beside the list failed:', error);
        return {value: empty, read: false};
    }
}

/** Asks the whole list (the rows, then their partners and events) and keeps it. A failed list read throws and keeps
 *  what was held. */
export async function readTransactionsList(): Promise<TransactionsList> {
    const sentAt = mark;
    const order = ++asked;
    const session = getClientSessionGeneration();
    // The backend returns every transaction the user sees: filtering, sorting and pages are the table's (W28).
    const main = ((await zodiosApi.query_transactions_api_v1_transactions_get({} as never)) as TXReadItem[]) ?? [];
    const [partners, events] = await Promise.all([orEmpty(fetchPartnerRows(main), []), orEmpty(fetchEventTooltipMap(main), new Map<number, AssetEvent>())]);
    const list = {main, partners: partners.value, eventTooltipMap: events.value};
    if (isClientSessionCurrent(session) && order > (held?.order ?? 0)) held = {list, mark: sentAt, order, complete: partners.read && events.read};
    return list;
}

registerPortfolioMutationListener('transactionsList', (signal) => {
    if (signal.kind === 'mutation' && (signal.path === '/api/v1/assets/prices/current' || signal.path.startsWith('/api/v1/fx/'))) return;
    mark += 1;
});

// The list is the signed-in account's data.
registerClientSessionReset('transactionsList', () => {
    held = null;
    mark += 1;
});
