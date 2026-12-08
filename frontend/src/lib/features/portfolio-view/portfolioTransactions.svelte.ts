/**
 * The Transactions tab's rows of the portfolio view (Y6-7, delivery 2) — moved whole out of `PortfolioView.svelte`.
 *
 * Filtered by the SAME broker filter and date range as the rest of the view (not "the recent 10" whatever the period), with
 * real pagination through `TransactionsTable`'s own. The rows are loaded when the tab is active and the broker/date key
 * changes; they live here, not in the tab component, so leaving the tab and coming back with the same key asks nothing again.
 *
 * `sync(active)` is called from an effect of the view, as the old inline effect was: what it reads on the way (the key's
 * parts, and what the load reads before its first await) is what that effect depends on.
 *
 * PERF-5c: the rows of a key are kept for the session (`portfolioTransactionsCache`), so a return to the page, or to a
 * key read before, draws them at once and asks nothing while they are current. Only the last `sync`/`reload` draws: an
 * older answer landing late is kept under its own key and leaves the table, `loading` and `onLoaded` alone, and so does
 * any answer after `dispose()`.
 */
import {untrack} from 'svelte';
import {zodiosApi} from '$lib/api';
import {pageBusy} from '$lib/stores/app/pageBusy.svelte';
import {fetchEventTooltipMap, fetchPartnerRows} from '$lib/features/transactions/loadTransactionRows';
import {transactionsMark} from '$lib/features/transactions/transactionsFreshness';
import type {TXReadItem, AssetEvent} from '$lib/features/transactions/types';
import {heldPortfolioTransactions, keepPortfolioTransactions, type PortfolioTransactionsList} from './portfolioTransactionsCache';

export interface PortfolioTransactionsInputs {
    /** The brokers the user owns: nothing owned → nothing to show (F2). */
    ownedBrokerIds: () => number[];
    /** The brokers the view shows; undefined asks every broker. */
    brokerIds: () => number[] | undefined;
    period: () => {historyStart: string; start: string; end: string; isMaxPending: boolean};
    /** The `pageBusy` key of the load: `dashboard-transactions` (default) or `broker-transactions`. */
    busyKey?: string;
    /** The rows and their partner legs are in: the bulk workspace of a page that writes reads them from its store (FB-17). */
    onLoaded?: (mainRows: TXReadItem[], partnerRows: TXReadItem[]) => void;
}

/** Orders the requests of every instance: an older answer never replaces a newer one in the cache. */
let asked = 0;

async function orEmpty<T>(read: Promise<T>, empty: T): Promise<{value: T; read: boolean}> {
    try {
        return {value: await read, read: true};
    } catch {
        // The API client has already written the failure to the console (H-60).
        return {value: empty, read: false};
    }
}

export class PortfolioTransactions {
    mainRows = $state<TXReadItem[]>([]);
    partnerRows = $state<TXReadItem[]>([]);
    eventTooltipMap = $state<Map<number, AssetEvent>>(new Map());
    loading = $state(false);
    currentPage = $state(1);
    pageSize = $state(50);
    private lastKey = $state('');
    /** Bumped by every draw and every request: only the latest one touches the table. */
    private ticket = 0;

    constructor(private readonly inputs: PortfolioTransactionsInputs) {}

    /** Loads the rows when `active` and the key moved since the last load. */
    sync(active: boolean): void {
        if (!active) return;
        const key = this.key();
        if (key === this.lastKey) return;
        this.lastKey = key;
        this.currentPage = 1;
        // F2 first: a user who owns nothing gets nothing, whatever is kept.
        const held = this.inputs.ownedBrokerIds().length > 0 ? heldPortfolioTransactions(key) : null;
        if (held) {
            // Drawn inside the view's effect: what the draw (and `onLoaded`) reads is not a dependency of it.
            untrack(() => this.draw(++this.ticket, held));
            return;
        }
        void pageBusy.track(this.inputs.busyKey ?? 'dashboard-transactions', () => this.load(key));
    }

    /** The answer of a load landing after this is dropped (the page is gone); it is still kept for the next visit. */
    dispose(): void {
        this.ticket += 1;
    }

    /** What the request sends: the brokers (one request each), the start (none while «All» is pending), the end. */
    private key(): string {
        const brokerIds = this.inputs.brokerIds();
        const brokersKey = brokerIds ? [...brokerIds].sort((a, b) => a - b).join(',') : 'all';
        const {historyStart, end} = this.inputs.period();
        return `${historyStart}|${end}|${brokersKey}`;
    }

    private draw(ticket: number, list: PortfolioTransactionsList): void {
        if (ticket !== this.ticket) return;
        this.mainRows = list.main;
        this.partnerRows = list.partners;
        this.eventTooltipMap = list.eventTooltipMap;
        this.loading = false;
        this.inputs.onLoaded?.(this.mainRows, this.partnerRows);
    }

    /** The table's page size changed: back to page 1. */
    setPageSize(size: number): void {
        this.pageSize = size;
        this.currentPage = 1;
    }

    /** Asks the rows again, when the tab was opened before (the page's Refresh, a save of the bulk workspace), even when
     *  they are current. The rows on screen stay until the new ones land. */
    async reload(): Promise<void> {
        if (this.lastKey === '') return;
        await this.load(this.key());
    }

    private async load(key: string): Promise<void> {
        const ticket = ++this.ticket;
        // F2: nothing owned → the view (including this tab) shows nothing.
        if (this.inputs.ownedBrokerIds().length === 0) {
            this.mainRows = [];
            this.partnerRows = [];
            this.loading = false;
            return;
        }
        this.loading = true;
        const sentMark = transactionsMark();
        const order = ++asked;
        try {
            // Server-side filter: date range always applied; broker_id per-broker (the endpoint
            // only accepts a single broker_id) when a subset is selected, omitted for "all".
            const fetchForBroker = async (brokerId?: number): Promise<TXReadItem[]> => {
                const queries: Record<string, unknown> = {};
                if (brokerId != null) queries.broker_id = brokerId;
                const period = this.inputs.period();
                if (!period.isMaxPending) queries.date_start = period.start;
                if (period.end) queries.date_end = period.end;
                return (await zodiosApi.query_transactions_api_v1_transactions_get({queries})) as TXReadItem[];
            };

            const brokerIds = this.inputs.brokerIds();
            const all = brokerIds && brokerIds.length > 0 ? Array.from(new Map((await Promise.all(brokerIds.map((id) => fetchForBroker(id)))).flat().map((tx) => [tx.id, tx])).values()) : await fetchForBroker(undefined);

            if (ticket === this.ticket) this.mainRows = all;
            const [partners, events] = await Promise.all([orEmpty(fetchPartnerRows(all), []), orEmpty(fetchEventTooltipMap(all), new Map<number, AssetEvent>())]);
            const list = {main: all, partners: partners.value, eventTooltipMap: events.value};
            // A failed side read is asked again next time: only a whole answer is kept.
            if (partners.read && events.read) keepPortfolioTransactions(key, list, sentMark, order);
            this.draw(ticket, list);
        } finally {
            if (ticket === this.ticket) this.loading = false;
        }
    }
}
