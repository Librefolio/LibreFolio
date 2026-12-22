/**
 * transactionsListCache.ts — what the Transactions page asks for its list, kept for the session (PERF-5, rule E1): the
 * rows, the partners that fell outside them and the linked asset events. A return to the page draws it at once, and
 * asks the server again only when something may have changed it.
 *
 * - Current while the stamp it left with (`transactionsFreshness`) is: the mark has not moved since — any write that
 *   counts on the portfolio bus, «Aggiorna», a price catch-up, another account; the live quote and the writes under `/fx/`
 *   are left out there — and the read left no more than ten minutes ago. An old list is still given back (`current:
 *   false`): the page draws it locked and reads again.
 * - Kept as current only when all three reads answered: a failed partner or event read is asked again next time.
 * - Another account starts empty.
 *
 * It is not `txStore`: that one holds whatever table is on screen (a broker's tab replaces it with its own rows), so
 * the page fills it again whenever it draws this list.
 *
 * @module features/transactions/transactionsListCache
 */

import {zodiosApi} from '$lib/api';
import {logLocalError} from '$lib/api/apiErrorConsole';
import {getClientSessionGeneration, isClientSessionCurrent, registerClientSessionReset} from '$lib/stores/app/clientSession';
import {fetchEventTooltipMap, fetchPartnerRows} from './loadTransactionRows';
import {ageTransactions, isCurrentStamp, transactionsStamp, type TransactionsStamp} from './transactionsFreshness';
import type {AssetEvent, TXReadItem} from './types';

export interface TransactionsList {
    main: TXReadItem[];
    partners: TXReadItem[];
    eventTooltipMap: Map<number, AssetEvent>;
}

/** Orders the reads: an older answer landing late never replaces a newer one. */
let asked = 0;
let held: {list: TransactionsList; stamp: TransactionsStamp; order: number; complete: boolean} | null = null;

/** The list the session holds, and whether it is still current; null when none was read. */
export function heldTransactionsList(): {list: TransactionsList; current: boolean} | null {
    return held ? {list: held.list, current: held.complete && isCurrentStamp(held.stamp)} : null;
}

/** «Aggiorna» on the page (rule E1): what is held stops being current, even when the read that follows fails. */
export function ageTransactionsList(): void {
    ageTransactions();
}

async function orEmpty<T>(read: Promise<T>, empty: T): Promise<{value: T; read: boolean}> {
    try {
        return {value: await read, read: true};
    } catch (error) {
        logLocalError('[transactions] a read beside the list failed:', error, 'warn');
        return {value: empty, read: false};
    }
}

/** Asks the whole list (the rows, then their partners and events) and keeps it. A failed list read throws and keeps
 *  what was held. */
export async function readTransactionsList(): Promise<TransactionsList> {
    const sentAt = transactionsStamp();
    const order = ++asked;
    const session = getClientSessionGeneration();
    // The backend returns every transaction the user sees: filtering, sorting and pages are the table's (W28).
    const main = ((await zodiosApi.query_transactions_api_v1_transactions_get({} as never)) as TXReadItem[]) ?? [];
    const [partners, events] = await Promise.all([orEmpty(fetchPartnerRows(main), []), orEmpty(fetchEventTooltipMap(main), new Map<number, AssetEvent>())]);
    const list = {main, partners: partners.value, eventTooltipMap: events.value};
    if (isClientSessionCurrent(session) && order > (held?.order ?? 0)) held = {list, stamp: sentAt, order, complete: partners.read && events.read};
    return list;
}

// The list is the signed-in account's data (the mark moves too, in `transactionsFreshness`).
registerClientSessionReset('transactionsList', () => {
    held = null;
});
