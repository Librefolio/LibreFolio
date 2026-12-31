/**
 * The list of the Transactions page: the rows, their partners and events, and whether they are current (PERF-5).
 *
 * The page creates one (`createTransactionsList`) while it initialises and calls `destroy` when it is left.
 */
import {get} from 'svelte/store';
import {zodiosApi} from '$lib/api';
import {withRequestId} from '$lib/api/requestIdMessage';
import {logLocalError} from '$lib/api/apiErrorConsole';
import {_} from '$lib/i18n';
import {getClientSessionGeneration, isClientSessionCurrent} from '$lib/stores/app/clientSession';
import {notify} from '$lib/stores/app/notify.svelte';
import {invalidate as invalidatePortfolioCache} from '$lib/stores/portfolio/portfolioStore.svelte';
import {ensureAssetsLoaded} from '$lib/stores/reference/assetStore';
import {heldTransactionsList, readTransactionsList, type TransactionsList} from '../transactionsListCache';
import {txStoreAddExtras, txStoreGet, txStoreInvalidate, txStoreSetAll} from '../txStore.svelte';
import type {AssetEvent, TXReadItem} from '../types';

export async function fetchTransactionById(txId: number): Promise<TXReadItem | null> {
    try {
        const res = (await zodiosApi.query_transactions_api_v1_transactions_get({queries: {ids: [txId]}} as never)) as TXReadItem[];
        return (res ?? []).find((r) => r.id === txId) ?? null;
    } catch (e) {
        logLocalError('[transactions] failed to fetch highlighted transaction:', e, 'warn');
        return null;
    }
}

export function createTransactionsList() {
    let mainRows = $state<TXReadItem[]>([]);
    let partnerRows = $state<TXReadItem[]>([]);
    let eventTooltipMap = $state<Map<number, AssetEvent>>(new Map());
    let loading = $state(true);
    let error = $state<string | null>(null);

    /** The rows on screen are known old (PERF-5): the session's list, whose refresh has not been applied. Seen, not
     *  acted on: the commit has no precondition on the row, so an edit opened on an old one would write it back. */
    let listStale = $state(false);
    /** A request that will replace them is on the way. */
    let refreshing = $state(false);
    /** Only the latest request lands: an older one answering late changes nothing. */
    let listRequest = 0;
    let pageAlive = true;

    /** `old`: the list is only looked at. `txStore`, which the editors read their rows from (the Bulk's «Search and add»,
     *  its «Open», the import's comparison), then holds none of it: they ask the server by id instead. */
    function showList(list: TransactionsList, old = false): void {
        mainRows = list.main;
        partnerRows = list.partners;
        eventTooltipMap = list.eventTooltipMap;
        // Populate txStore (single source of truth for modals).
        if (old) txStoreInvalidate();
        else txStoreSetAll(list.main, list.partners);
    }

    /** `soft`: after a save, the rows stay on screen; `background`: they were drawn from the session's list, and a
     *  failure keeps them and says so. */
    async function reload(opts?: {soft?: boolean; background?: boolean}): Promise<void> {
        const sessionGeneration = getClientSessionGeneration();
        const request = ++listRequest;
        if (!opts?.soft && !opts?.background) loading = true;
        refreshing = listStale;
        error = null;
        // Any soft reload means a transaction mutation succeeded — bust the portfolio cache.
        if (opts?.soft) invalidatePortfolioCache();
        try {
            const [list] = await Promise.all([readTransactionsList(), ensureAssetsLoaded()]);
            // A page already left draws nothing: the table on screen now owns `txStore`. The session's list has the answer.
            if (request !== listRequest || !pageAlive || !isClientSessionCurrent(sessionGeneration)) return;
            showList(list);
            listStale = false;
        } catch (e) {
            if (request !== listRequest) return;
            if (!opts?.background) error = e instanceof Error ? e.message : String(e);
            else if (pageAlive && isClientSessionCurrent(sessionGeneration)) sayListNotRefreshed(e);
        } finally {
            if (request === listRequest) {
                loading = false;
                refreshing = false;
            }
        }
    }

    function sayListNotRefreshed(failure: unknown): void {
        notify({name: 'tx.list.reload-failed', detail: {}, toast: {variant: 'error', message: withRequestId(get(_), get(_)('transactions.reloadFailed', {values: {button: get(_)('transactions.refresh')}}), failure)}});
    }

    /** The list at mount (PERF-5, rule E1): what the session holds is drawn at once, and the server is asked only when
     *  that may have changed. */
    async function open(): Promise<void> {
        if (!heldTransactionsList()) return reload();
        try {
            await ensureAssetsLoaded();
        } catch {
            return reload();
        }
        if (!pageAlive) return;
        const held = heldTransactionsList();
        if (!held) return reload();
        listStale = !held.current;
        showList(held.list, listStale);
        loading = false;
        if (listStale) await reload({background: true});
    }

    function find(txId: number): TXReadItem | null {
        // A list known old (its refresh has not landed) is not read from: the row is asked by id.
        if (listStale) return null;
        return mainRows.find((r) => r.id === txId) ?? partnerRows.find((r) => r.id === txId) ?? txStoreGet(txId) ?? null;
    }

    /** Puts a row read by id (and its partner) beside the list; `true` when it was not there yet. */
    async function merge(row: TXReadItem, sessionGeneration: number): Promise<boolean> {
        if (!isClientSessionCurrent(sessionGeneration)) return false;
        if (mainRows.some((r) => r.id === row.id) || partnerRows.some((r) => r.id === row.id)) return false;
        mainRows = [row, ...mainRows];

        const justRead = [row];
        const partnerId = row.related_transaction_id;
        if (partnerId != null && !mainRows.some((r) => r.id === partnerId) && !partnerRows.some((r) => r.id === partnerId)) {
            const partner = await fetchTransactionById(partnerId);
            if (!isClientSessionCurrent(sessionGeneration)) return false;
            if (partner) {
                partnerRows = [...partnerRows, partner];
                justRead.push(partner);
            }
        }

        // On a list known old the store takes only the rows just read.
        if (listStale) txStoreAddExtras(justRead);
        else txStoreSetAll(mainRows, partnerRows);
        return true;
    }

    return {
        get mainRows() {
            return mainRows;
        },
        get partnerRows() {
            return partnerRows;
        },
        get eventTooltipMap() {
            return eventTooltipMap;
        },
        get loading() {
            return loading;
        },
        get error() {
            return error;
        },
        get listStale() {
            return listStale;
        },
        get refreshing() {
            return refreshing;
        },
        reload,
        open,
        find,
        merge,
        /** The page is left: a late answer draws nothing. */
        destroy() {
            pageAlive = false;
        },
    };
}

export type TransactionsListState = ReturnType<typeof createTransactionsList>;
