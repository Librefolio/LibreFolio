/**
 * The rows behind the marks of the user's operations on the Growth chart (CO-1).
 *
 * A reader of its own, not the Transactions tab's (`PortfolioTransactions`): the marks need the rows alone, without the
 * partner legs, the events, the locks and the bulk workspace that come with the tab. It asks the tab's own question
 * (`portfolioTransactionsQuery`), and a current list the tab already holds answers it. That shared cache is only read: an
 * entry there must have its partners and events. What this reader asked is kept here, by the same key and the same
 * freshness (`transactionsFreshness`), and forgotten with the account.
 *
 * `request()` is called by the chart from an effect, while its marks are on. What it reads on the way is what that effect
 * depends on: the brokers being known, the key, and the signal that the rows may have changed. So a write reads them again
 * by itself, the old rows staying until the new ones land. A failed read is said (`failed`) and not repeated by itself:
 * the user presses again (`request(true)`), or the next signal asks.
 */
import {untrack} from 'svelte';
import {getClientSessionGeneration, isClientSessionCurrent, registerClientSessionReset} from '$lib/stores/app/clientSession';
import {registerPortfolioMutationListener} from '$lib/stores/portfolio/portfolioMutation';
import {isCurrentStamp, transactionsMark, transactionsStamp, type TransactionsStamp} from '$lib/features/transactions/transactionsFreshness';
import type {TXReadItem} from '$lib/features/transactions/types';
import {heldPortfolioTransactions} from './portfolioTransactionsCache';
import {fetchPortfolioTransactionRows, portfolioTransactionsKey, type PortfolioTransactionsPeriod} from './portfolioTransactionsQuery';

export interface PortfolioOperationsInputs {
    /** The brokers are known: before, nothing is asked. */
    canAsk: () => boolean;
    /** The brokers the user owns: nothing owned → nothing to ask (F2). */
    ownedBrokerIds: () => number[];
    /** The brokers the view shows; undefined asks every broker. */
    brokerIds: () => number[] | undefined;
    period: () => PortfolioTransactionsPeriod;
}

/** As many keys as the shared cache keeps, the oldest first to go. */
const LIMIT = 8;
const kept = new Map<string, {rows: TXReadItem[]; stamp: TransactionsStamp}>();
let listeners = 0;

function held(key: string): {rows: TXReadItem[]; current: boolean} | null {
    const shared = heldPortfolioTransactions(key);
    if (shared?.current) return {rows: shared.list.main, current: true};
    const own = kept.get(key);
    if (own) return {rows: own.rows, current: isCurrentStamp(own.stamp)};
    return shared ? {rows: shared.list.main, current: false} : null;
}

export class PortfolioOperations {
    /** The rows of what was asked last; null while there are none to show for it. */
    rows = $state.raw<TXReadItem[] | null>(null);
    loading = $state(false);
    failed = $state(false);
    /** Moves with the freshness mark, which is not reactive. */
    private signals = $state(0);
    private shownKey: string | null = null;
    /** The question on its way or refused: the same one is not sent twice while nothing moved. */
    private asked: {key: string; stamp: TransactionsStamp} | null = null;
    private ticket = 0;
    private readonly unlisten: () => void;

    constructor(private readonly inputs: PortfolioOperationsInputs) {
        // `transactionsFreshness` is imported above, so its listener is registered first and the mark has already moved here.
        let mark = transactionsMark();
        this.unlisten = registerPortfolioMutationListener(`portfolioOperations:${(listeners += 1)}`, () => {
            if (transactionsMark() === mark) return;
            mark = transactionsMark();
            this.signals += 1;
        });
    }

    /** Shows the rows held for the view on screen and asks them when none are current. `retry`: after a failure, by hand. */
    request(retry = false): Promise<void> {
        void this.signals;
        const owned = this.inputs.ownedBrokerIds();
        const brokerIds = this.inputs.brokerIds();
        const period = this.inputs.period();
        if (!this.inputs.canAsk()) return Promise.resolve();
        if (owned.length === 0) {
            untrack(() => this.show(null, []));
            return Promise.resolve();
        }
        // «All» without its first day: the line is not there yet either, and the question would be asked twice.
        if (period.isMaxPending) return Promise.resolve();
        const key = portfolioTransactionsKey(brokerIds, period);
        return untrack(() => this.read(key, brokerIds, period, retry));
    }

    /** The page is gone: a late answer is dropped, and no signal is heard. */
    dispose(): void {
        this.ticket += 1;
        this.unlisten();
    }

    private show(key: string | null, rows: TXReadItem[] | null): void {
        this.shownKey = key;
        this.rows = rows;
    }

    private async read(key: string, brokerIds: number[] | undefined, period: PortfolioTransactionsPeriod, retry: boolean): Promise<void> {
        const same = this.asked?.key === key && isCurrentStamp(this.asked.stamp);
        if (same && (this.loading || (this.failed && !retry))) return;
        const found = held(key);
        // Rows of another period or other brokers are not this line's.
        if (found) this.show(key, found.rows);
        else if (this.shownKey !== key) this.show(key, null);

        const ticket = ++this.ticket;
        this.failed = false;
        if (found?.current) {
            this.asked = null;
            this.loading = false;
            return;
        }
        const stamp = transactionsStamp();
        const session = getClientSessionGeneration();
        this.asked = {key, stamp};
        this.loading = true;
        try {
            const rows = await fetchPortfolioTransactionRows(brokerIds, period);
            if (!isClientSessionCurrent(session)) return;
            kept.delete(key);
            kept.set(key, {rows, stamp});
            if (kept.size > LIMIT) kept.delete(kept.keys().next().value!);
            if (ticket === this.ticket) this.show(key, rows);
        } catch {
            // The API client has already written the failure to the console (H-60); the chart's button says it.
            if (ticket === this.ticket) this.failed = true;
        } finally {
            if (ticket === this.ticket) this.loading = false;
        }
    }
}

export function resetPortfolioOperationsForTests(): void {
    kept.clear();
}

// The rows are the signed-in account's data.
registerClientSessionReset('portfolioOperations', () => kept.clear());
