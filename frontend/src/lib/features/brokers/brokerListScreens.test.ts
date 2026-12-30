// @vitest-environment jsdom
/**
 * A Broker list that could not be read is said on screen, with «Retry» (BRK-2).
 *
 * Subject. `ensureBrokersLoaded()` resolves also when its request fails, so every screen drew an empty list: the
 * Dashboard and the Brokers page showed an empty account, and the Files page lost its «Upload» button. Each of them now
 * shows the one notice (`BrokerListNotice`): in place of the contents on the Dashboard and the Brokers page, at the top
 * elsewhere, with a second sentence where rows or figures stay on screen without the list.
 *
 * Nothing between the screen and the request is stubbed: the real pages, the real Broker store, the real API client. The
 * list request fails as with the server off (`__tests__/noNetwork.ts`); where an answer is needed, only that one call is
 * answered. The other requests of a page fail too and are not this file's subject.
 *
 * The other screens of the lot are covered beside their own harness: the Transactions page, the transaction form, the
 * bulk editor, the import wizard and the Risk asset picker.
 *
 * States are read from test ids and attributes, never from a translation.
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi, type MockInstance} from 'vitest';
import {zodiosApi} from '$lib/api';
import {cleanup, fireEvent, render, screen, setupI18n, waitFor, within} from '$test/component';
import {transitionClientSession} from '$lib/stores/app/clientSession';
import {resetBrokerStore} from '$lib/stores/reference/brokerStore';
import {readDashboardView, writeDashboardView} from '$lib/features/dashboard/dashboardViewStore';
import PortfolioView from '$lib/features/portfolio-view/PortfolioView.svelte';
import {createBrokerEditing} from '$lib/features/transactions/import/brokerEditing.svelte';
import BrokersPage from '../../../routes/(app)/brokers/+page.svelte';
import FilesPage from '../../../routes/(app)/files/+page.svelte';

// Node's own `localStorage` global shadows jsdom's and answers undefined.
vi.hoisted(() => {
    for (const name of ['localStorage', 'sessionStorage']) {
        const values = new Map<string, string>();
        Object.defineProperty(globalThis, name, {
            configurable: true,
            writable: true,
            value: {
                getItem: (key: string) => values.get(key) ?? null,
                setItem: (key: string, value: string) => void values.set(key, String(value)),
                removeItem: (key: string) => void values.delete(key),
                clear: () => values.clear(),
                key: (index: number) => [...values.keys()][index] ?? null,
                get length() {
                    return values.size;
                },
            },
        });
    }
});

const visited = vi.hoisted(() => ({search: ''}));

vi.mock('$app/environment', () => ({browser: true, dev: false, building: false, version: 'test'}));
vi.mock('$app/stores', () => {
    const value = () => ({url: new URL(`http://localhost/page${visited.search}`), params: {}, route: {id: '/(app)'}, status: 200, error: null, data: {}, form: null, state: {}});
    const page = {
        subscribe(run: (v: unknown) => void) {
            run(value());
            return () => undefined;
        },
    };
    return {page, navigating: page, updated: {subscribe: page.subscribe, check: async () => false}};
});
vi.mock('$app/navigation', () => ({
    goto: vi.fn(async () => undefined),
    replaceState: vi.fn(),
    afterNavigate: () => undefined,
    beforeNavigate: () => undefined,
    onNavigate: () => undefined,
    invalidate: async () => undefined,
    invalidateAll: async () => undefined,
}));

type ListAnswer = Awaited<ReturnType<typeof zodiosApi.list_brokers_api_v1_brokers_get>>;

const OWNED = {id: 7, name: 'Broker probe', user_role: 'OWNER', user_share_percentage: '1'};

function answer(...items: (typeof OWNED)[]): ListAnswer {
    return {items, inaccessible: []} as unknown as ListAnswer;
}

/** The list request as the spy sees it: the generated client's types are too deep for `vi.spyOn` to instantiate. */
type BrokerListRead = () => Promise<ListAnswer>;
/** The list request. It goes out for real, and fails, until a test answers it. */
let listRead: MockInstance<BrokerListRead>;
let nextUser = 1700;

beforeAll(async () => {
    await setupI18n();
});

beforeEach(() => {
    transitionClientSession(++nextUser);
    resetBrokerStore();
    localStorage.clear();
    sessionStorage.clear();
    visited.search = '';
    // The API client writes each failed request; that is its job, not this file's subject.
    vi.spyOn(console, 'error').mockImplementation(() => {});
    vi.spyOn(console, 'warn').mockImplementation(() => {});
    listRead = vi.spyOn(zodiosApi as unknown as {list_brokers_api_v1_brokers_get: BrokerListRead}, 'list_brokers_api_v1_brokers_get');
});

afterEach(() => {
    cleanup();
    vi.restoreAllMocks();
});

const notice = () => screen.findByTestId('broker-list-failed', undefined, {timeout: 3_000});
const retry = () => fireEvent.click(within(screen.getByTestId('broker-list-failed')).getByTestId('broker-list-retry'));
const noticeGone = () => waitFor(() => expect(screen.queryByTestId('broker-list-failed')).toBeNull(), {timeout: 3_000});

describe('the Brokers page', () => {
    it('shows the notice in place of the contents, and offers no new Broker', async () => {
        render(BrokersPage);
        expect(await notice()).toHaveAttribute('data-layout', 'box');
        expect(screen.queryByTestId('broker-page-views')).toBeNull();
        expect(screen.queryByTestId('add-broker-button')).toBeNull();
        expect(screen.getByTestId('brokers-page')).toHaveAttribute('data-busy', 'false');
    });

    it('«Retry» reads the list and the page comes back', async () => {
        render(BrokersPage);
        await notice();
        listRead.mockResolvedValue(answer(OWNED));
        await retry();
        await noticeGone();
        expect(await screen.findByTestId('add-broker-button')).toBeInTheDocument();
        expect(screen.getByTestId('broker-page-views')).toBeInTheDocument();
    });

    it('a user who really has no Broker sees the page of today', async () => {
        listRead.mockResolvedValue(answer());
        render(BrokersPage);
        // «Add broker» appears once the list is read; the loading box shares the contents' test id.
        expect(await screen.findByTestId('add-broker-button')).toBeInTheDocument();
        expect(screen.queryByTestId('broker-list-failed')).toBeNull();
    });
});

describe('the Dashboard', () => {
    it('shows the notice in place of the contents, not busy', async () => {
        render(PortfolioView);
        expect(await notice()).toHaveAttribute('data-layout', 'box');
        expect(screen.queryByTestId('dashboard-controls')).toBeNull();
        await waitFor(() => expect(screen.getByTestId('dashboard-page')).toHaveAttribute('data-busy', 'false'));
    });

    it('«Retry» reads the list and the toolbar comes back', async () => {
        render(PortfolioView);
        await notice();
        listRead.mockResolvedValue(answer(OWNED));
        await retry();
        await noticeGone();
        expect(await screen.findByTestId('dashboard-controls')).toBeInTheDocument();
    });

    it('a user who really has no Broker: the growth chart waits for no operation', async () => {
        listRead.mockResolvedValue(answer());
        const read = vi.spyOn(zodiosApi as unknown as {query_transactions_api_v1_transactions_get: () => Promise<unknown>}, 'query_transactions_api_v1_transactions_get');
        render(PortfolioView);
        const chart = await screen.findByTestId('growth-chart', undefined, {timeout: 3_000});
        await waitFor(() => expect(chart).toHaveAttribute('data-operations', 'drawn'));
        expect(chart).toHaveAttribute('data-operations-marks', '0');
        expect(read, 'who owns nothing is asked nothing').not.toHaveBeenCalled();
    });

    it('keeps the saved Broker filter: an unread list is not «none of them is left»', async () => {
        writeDashboardView({brokerIds: [OWNED.id]});
        render(PortfolioView);
        await notice();
        expect(readDashboardView().brokerIds).toEqual([OWNED.id]);
    });
});

describe('the Files page, «Broker reports»', () => {
    function reports(...files: unknown[]) {
        vi.spyOn(zodiosApi as unknown as {list_files_api_v1_brokers_import_files_get: () => Promise<unknown>}, 'list_files_api_v1_brokers_import_files_get').mockResolvedValue(files);
    }
    const REPORT = {file_id: 'probe', filename: 'probe.csv', size_bytes: 10, uploaded_at: '2026-01-02T00:00:00Z', broker_id: OWNED.id, status: 'uploaded', compatible_plugins: []};

    beforeEach(() => {
        visited.search = '?tab=brim';
    });

    it('with no report on screen, says only that the list was not read', async () => {
        reports();
        render(FilesPage);
        expect(await notice()).toHaveAttribute('data-incomplete', 'false');
    });

    it('with reports on screen, also says they may be incomplete', async () => {
        reports(REPORT);
        render(FilesPage);
        const box = await notice();
        await waitFor(() => expect(box).toHaveAttribute('data-incomplete', 'true'));
    });

    it('«Retry» brings back the «Upload» button', async () => {
        reports();
        render(FilesPage);
        await notice();
        expect(screen.queryByTestId('upload-button')).toBeNull();
        listRead.mockResolvedValue(answer(OWNED));
        await retry();
        await noticeGone();
        expect(await screen.findByTestId('upload-button')).toBeInTheDocument();
    });

    it('a user who really has no Broker sees the page of today', async () => {
        reports();
        listRead.mockResolvedValue(answer());
        render(FilesPage);
        await screen.findByTestId('brim-empty-state');
        expect(screen.queryByTestId('broker-list-failed')).toBeNull();
    });
});

describe('the import wizard’s list of Brokers', () => {
    function wizardBrokers() {
        return createBrokerEditing({t: (key) => key, ensureImportPlugins: async () => [], onGlobalBrokerChange: vi.fn(), onFileBrokerChange: vi.fn(), onOpeningsRefreshed: vi.fn()});
    }

    it('says it was not read, and reads it again on «Retry»', async () => {
        const wizard = wizardBrokers();
        await wizard.loadBrokers();
        expect(wizard.brokersUnread).toBe(true);
        listRead.mockResolvedValue(answer(OWNED));
        await wizard.loadBrokers();
        expect(wizard.brokersUnread).toBe(false);
        expect(wizard.brokers.map((broker) => broker.id)).toEqual([OWNED.id]);
    });

    it('a user with no Broker is not «unread»', async () => {
        listRead.mockResolvedValue(answer());
        const wizard = wizardBrokers();
        await wizard.loadBrokers();
        expect(wizard.brokersUnread).toBe(false);
    });
});
