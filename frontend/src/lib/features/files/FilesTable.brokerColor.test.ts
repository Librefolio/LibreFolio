// @vitest-environment jsdom
/**
 * One broker, one colour: the Broker column of the Files page and of the Transactions table — component test.
 *
 * Both tables put a coloured dot beside each broker in their «Broker» column filter. The Transactions table takes it
 * from `utils/broker/brokerColors` (the broker's position in the list of the brokers the user can read); the files
 * table had a generator of its own, keyed by the id, so the same broker had two colours.
 *
 * What is compared is one dot with the other, never with a written colour. The fixture makes the two traps visible:
 *   - ids that are not consecutive, so a colour keyed by the id differs from one keyed by the position;
 *   - a broker the user only views, with the lowest id. The Files page hands the table only the brokers the user can
 *     edit, so a position taken in that list is one short of the position the Transactions table uses.
 */
import {afterEach, beforeAll, describe, expect, it, vi} from 'vitest';

vi.mock('$lib/api', () => ({
    zodiosApi: new Proxy(
        {},
        {
            get(_target, property) {
                if (property === 'search_users_endpoint_api_v1_users_search_get') return vi.fn(async () => ({items: []}));
                if (property === 'list_currencies_api_v1_utilities_currencies_get') return vi.fn(async () => ({items: []}));
                return vi.fn(async () => []);
            },
        },
    ),
    ApiError: class ApiError extends Error {},
    axiosInstance: {},
}));

import {cleanup, fireEvent, render, screen, setupI18n, within} from '$test/component';
import {mergeBrokers, resetBrokerStore} from '$lib/stores/reference/brokerStore';
import TransactionsTable from '$lib/features/transactions/TransactionsTable.svelte';
import type {TXReadItem} from '$lib/features/transactions/types';
import type {BrimFile} from '$lib/types';
import FilesTable from './FilesTable.svelte';

const broker = (id: number, role: 'OWNER' | 'EDITOR' | 'VIEWER') => ({id, name: `Review broker ${id}`, portal_url: `https://broker-${id}.example.com`, portal_icon_url: `/broker-${id}.png`, icon_url: null, default_import_plugin: null, user_role: role});
const VIEWED = broker(4, 'VIEWER');
const OWNED = broker(9, 'OWNER');
const EDITED = broker(23, 'EDITOR');
const READABLE = [VIEWED, OWNED, EDITED];
/** What the Files page passes as `brokers`: the editable ones only. */
const EDITABLE = [OWNED, EDITED];

const reportOf = (brokerId: number): BrimFile => ({file_id: `report-${brokerId}`, filename: `report-${brokerId}.csv`, status: 'uploaded', size_bytes: 128, uploaded_at: '2024-03-15T12:00:00Z', uploaded_by_user_id: 1, target_broker_id: brokerId});

const depositOn = (brokerId: number): TXReadItem => ({id: 9000 + brokerId, broker_id: brokerId, type: 'DEPOSIT', date: '2026-03-10', quantity: '0', asset_id: null, asset_event_id: null, tags: [], description: null, cash: {code: 'EUR', amount: '25.00'}, related_transaction_id: null});

/** Open the Broker filter of the one table mounted, and read the dot of each broker asked for. */
async function brokerDots(brokerIds: number[]): Promise<string[]> {
    await fireEvent.click(await screen.findByTestId('col-filter-trigger-broker'));
    const popover = await screen.findByTestId('column-filter');
    return brokerIds.map((id) => {
        const dot = within(popover).getByTestId(`filter-enum-option-${id}`).querySelector<HTMLElement>('[style*="background"]');
        expect(dot, `broker ${id} has a coloured dot`).not.toBeNull();
        return dot!.style.background;
    });
}

beforeAll(async () => {
    await setupI18n();
});

afterEach(() => {
    cleanup();
    resetBrokerStore();
});

describe('The broker colour of the files table and of the transactions table', () => {
    it('is the same for the same broker', async () => {
        mergeBrokers(READABLE);
        const ids = EDITABLE.map((b) => b.id);

        render(TransactionsTable, {mainRows: ids.map(depositOn), partnerRows: [], brokers: READABLE, eventTooltipMap: new Map()});
        const inTransactions = await brokerDots(ids);
        cleanup();

        render(FilesTable, {type: 'brim', files: ids.map(reportOf), brokers: new Map(EDITABLE.map((b) => [b.id, b])), onDelete: vi.fn()});
        const inFiles = await brokerDots(ids);

        expect(inTransactions[0], 'control: the two brokers have two colours').not.toBe(inTransactions[1]);
        expect(inFiles).toEqual(inTransactions);
    });
});
