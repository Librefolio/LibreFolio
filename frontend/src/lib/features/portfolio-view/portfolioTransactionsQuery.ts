/**
 * The question a portfolio view asks about its transactions, written once: the Transactions tab (`PortfolioTransactions`)
 * and the operations marked on the Growth chart (`PortfolioOperations`) send the same one, so a list one of them read
 * answers the other under the same key.
 *
 * @module features/portfolio-view/portfolioTransactionsQuery
 */
import {zodiosApi} from '$lib/api';
import type {TXReadItem} from '$lib/features/transactions/types';

export interface PortfolioTransactionsPeriod {
    historyStart: string;
    start: string;
    end: string;
    isMaxPending: boolean;
}

/** What the request sends: the brokers (one request each; undefined: all), the start (none while «All» is pending), the end. */
export function portfolioTransactionsKey(brokerIds: number[] | undefined, {historyStart, end}: PortfolioTransactionsPeriod): string {
    const brokersKey = brokerIds ? [...brokerIds].sort((a, b) => a - b).join(',') : 'all';
    return `${historyStart}|${end}|${brokersKey}`;
}

/**
 * The rows of the brokers in the period. The filter is the server's: the period always, `broker_id` per broker (the
 * endpoint takes a single one) when a subset is selected, omitted for «all». Each row once.
 */
export async function fetchPortfolioTransactionRows(brokerIds: number[] | undefined, period: PortfolioTransactionsPeriod): Promise<TXReadItem[]> {
    const fetchForBroker = async (brokerId?: number): Promise<TXReadItem[]> => {
        const queries: Record<string, unknown> = {};
        if (brokerId != null) queries.broker_id = brokerId;
        if (!period.isMaxPending) queries.date_start = period.start;
        if (period.end) queries.date_end = period.end;
        return (await zodiosApi.query_transactions_api_v1_transactions_get({queries})) as TXReadItem[];
    };
    if (!brokerIds || brokerIds.length === 0) return fetchForBroker(undefined);
    const answers = await Promise.all(brokerIds.map((id) => fetchForBroker(id)));
    return Array.from(new Map(answers.flat().map((tx) => [tx.id, tx])).values());
}
