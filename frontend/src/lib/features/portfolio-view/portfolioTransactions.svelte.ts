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
 * key read before, draws them at once and asks nothing while they are current (no signal since, read ten minutes ago at
 * most: `transactionsFreshness`). An old entry is drawn too, but locked (`stale`: the tab makes it `inert`), and read
 * again in background: the new rows replace the old ones at once, and `onLoaded` — the bulk workspace, `txStore` — hears
 * only of rows that are current or just read. If that read fails the old rows stay, locked, and `onReloadFailed` says so.
 * Coming back to the tab of a page still open asks the same question: the same key, old by now, is drawn locked and read
 * again, on the same table page. `reload` (a write, «Aggiorna») locks the rows on screen the same way until its answer is
 * whole. Only a key never read waits behind a spinner. Only the last `sync`/`reload` draws: an older answer landing late is kept
 * under its own key and leaves the table, `loading` and `onLoaded` alone, and so does any answer after `dispose()`.
 */
import {untrack} from 'svelte';
import {zodiosApi} from '$lib/api';
import {pageBusy} from '$lib/stores/app/pageBusy.svelte';
import {fetchEventTooltipMap, fetchPartnerRows} from '$lib/features/transactions/loadTransactionRows';
import {getClientSessionGeneration, isClientSessionCurrent} from '$lib/stores/app/clientSession';
import {transactionsStamp} from '$lib/features/transactions/transactionsFreshness';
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
    /** The old rows on screen could not be read again: they stay, locked, and the page says so. */
    onReloadFailed?: (error: unknown) => void;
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
    /** The rows on screen come from an old entry (or its rereading failed): they are looked at, not acted on. */
    stale = $state(false);
    /** An old entry's rows are being read again in background. */
    refreshing = $state(false);
    /**
     * The last read failed and there are no rows to show for what was asked: the tab says so, and draws no table. Not
     * cleared by asking again, only by rows that answer (or by having nothing to ask), so a retry keeps the notice.
     */
    failed = $state(false);
    currentPage = $state(1);
    pageSize = $state(50);
    private lastKey = $state('');
    /** The key of the rows on screen, '' before any: a failed read leaves them only under the question they answer. */
    private shownKey = '';
    /** Bumped by every draw and every request: only the latest one touches the table. */
    private ticket = 0;
    /** `sync(false)` since the last active one: the next `sync(true)` is the user coming back to the tab. */
    private wasAway = false;

    constructor(private readonly inputs: PortfolioTransactionsInputs) {}

    /** Loads the rows when `active` and the key moved since the last load, or when the user comes back to the tab and
     *  the entry of that key is old by now. */
    sync(active: boolean): void {
        if (!active) {
            this.wasAway = true;
            return;
        }
        const returning = this.wasAway;
        this.wasAway = false;
        const key = this.key();
        const moved = key !== this.lastKey;
        // Same key: only coming back to the tab asks the age of what is on screen, and never beside a read on the way.
        if (!moved && (!returning || this.loading || this.refreshing)) return;
        if (moved) {
            this.lastKey = key;
            this.currentPage = 1;
        }
        // F2 first: a user who owns nothing gets nothing, whatever is kept.
        const held = this.inputs.ownedBrokerIds().length > 0 ? heldPortfolioTransactions(key) : null;
        // The rows on screen are this key's: none kept, or a current entry over unlocked rows, leaves them as they are. Rows
        // left locked by a failed reload are drawn again from a current entry, as leaving the page and coming back would.
        if (!moved && (!held || (held.current && !this.stale))) return;
        if (held?.current) {
            // Drawn inside the view's effect: what the draw (and `onLoaded`) reads is not a dependency of it.
            const ticket = ++this.ticket;
            untrack(() => this.draw(ticket, held.list, key));
            return;
        }
        if (held) {
            // An old entry: its rows are shown locked at once and read again; `onLoaded` hears nothing of them.
            const ticket = ++this.ticket;
            untrack(() => this.showOld(ticket, held.list, key));
            void pageBusy.track(this.busyKey, () => this.load(key, true));
            return;
        }
        void this.tracked(key);
    }

    /** «Retry» under the notice of a failed read: asks the rows again. */
    retry(): Promise<void> {
        return this.tracked(this.key());
    }

    private get busyKey(): string {
        return this.inputs.busyKey ?? 'dashboard-transactions';
    }

    /** A read nobody awaits for its error: the tab says it (`failed`, or the notice of the old rows). */
    private tracked(key: string): Promise<void> {
        return pageBusy.track(this.busyKey, () => this.load(key)).catch(() => undefined);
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

    /** Rows that are current, or were just read: they are the table's and the bulk workspace's. */
    private draw(ticket: number, list: PortfolioTransactionsList, key: string): void {
        if (ticket !== this.ticket) return;
        this.shownKey = key;
        this.failed = false;
        this.mainRows = list.main;
        this.partnerRows = list.partners;
        this.eventTooltipMap = list.eventTooltipMap;
        this.loading = false;
        this.stale = false;
        this.refreshing = false;
        this.inputs.onLoaded?.(this.mainRows, this.partnerRows);
    }

    /** An old entry's rows: seen, locked, with a read on the way, and never handed to `onLoaded`. */
    private showOld(ticket: number, list: PortfolioTransactionsList, key: string): void {
        if (ticket !== this.ticket) return;
        this.shownKey = key;
        this.failed = false;
        this.mainRows = list.main;
        this.partnerRows = list.partners;
        this.eventTooltipMap = list.eventTooltipMap;
        this.loading = false;
        this.stale = true;
        this.refreshing = true;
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
        // Rows on screen are old now (a write, «Aggiorna»): locked until the new ones land, all at once.
        const lock = this.mainRows.length > 0 && this.inputs.ownedBrokerIds().length > 0;
        if (lock) this.stale = true;
        await this.load(this.key());
    }

    /** `background`: old rows are on screen and stay (locked) until the whole answer lands; no spinner, and a failure is told. */
    private async load(key: string, background = false): Promise<void> {
        const ticket = ++this.ticket;
        // F2: nothing owned → the view (including this tab) shows nothing.
        if (this.inputs.ownedBrokerIds().length === 0) {
            this.mainRows = [];
            this.partnerRows = [];
            this.loading = false;
            this.stale = false;
            this.refreshing = false;
            this.failed = false;
            return;
        }
        if (!background) this.loading = true;
        // A read is on the way for old rows too (this one, or «Aggiorna» taking over the background one): no notice meanwhile.
        if (background || this.stale) this.refreshing = true;
        // What this read leaves with, before its first await: the answer is filed with it, whenever it lands.
        const stamp = transactionsStamp();
        const order = ++asked;
        const session = getClientSessionGeneration();
        const latest = () => ticket === this.ticket && isClientSessionCurrent(session);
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

            // Old rows stay until the whole answer is in: they arrive together, not in two steps.
            if (!background && !this.stale && latest()) {
                this.mainRows = all;
                this.shownKey = key;
            }
            const [partners, events] = await Promise.all([orEmpty(fetchPartnerRows(all), []), orEmpty(fetchEventTooltipMap(all), new Map<number, AssetEvent>())]);
            const list = {main: all, partners: partners.value, eventTooltipMap: events.value};
            // A failed side read is asked again next time: only a whole answer is kept.
            if (partners.read && events.read) keepPortfolioTransactions(key, list, stamp, order, session);
            if (isClientSessionCurrent(session)) this.draw(ticket, list, key);
        } catch (error) {
            if (latest()) this.refreshing = false;
            if (!background) {
                if (latest()) this.markFailed(key);
                throw error;
            }
            // The old rows stay, locked: the read that was to replace them failed, and nothing else is on the way.
            if (latest()) this.inputs.onReloadFailed?.(error);
        } finally {
            if (ticket === this.ticket) this.loading = false;
        }
    }

    /** Rows that answer this question stay, locked; with none, or rows of another period or brokers, the tab says it failed. */
    private markFailed(key: string): void {
        if (this.mainRows.length > 0 && this.shownKey === key) {
            this.stale = true;
            return;
        }
        this.mainRows = [];
        this.partnerRows = [];
        this.eventTooltipMap = new Map();
        this.shownKey = '';
        this.stale = false;
        this.failed = true;
    }
}
