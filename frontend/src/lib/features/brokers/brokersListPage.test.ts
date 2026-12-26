// @vitest-environment jsdom
/**
 * The Brokers page — what it does when a deletion is refused, who may change a sharing, and which currency the cards are
 * asked in (end-of-1.5 coverage, the broker page's branches). The list that cannot be read is in
 * `brokerListScreens.test.ts`.
 *
 * The real page, Broker store, API client, cards and dialogs. Faked: the transport
 * (`axiosInstance.defaults.adapter`), the cards' report (`fetchReport`, so what it was asked can be read), the
 * notification sink and the onboarding guide.
 *
 * What is read: test ids, what the fake server received, the notifications by name, detail and variant, and the values
 * their messages were formatted with. Never a translated word.
 */
import {afterAll, afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';
import {AxiosError, type AxiosAdapter, type AxiosResponse, type InternalAxiosRequestConfig} from 'axios';
import {cleanup, fireEvent, render, screen, setupI18n, waitFor, within} from '$test/component';
import {axiosInstance} from '$lib/api';
import {goto} from '$app/navigation';
import {notify} from '$lib/stores/app/notify.svelte';
import {fetchReport} from '$lib/stores/portfolio/portfolioStore.svelte';
import {transitionClientSession} from '$lib/stores/app/clientSession';
import {resetBrokerStore} from '$lib/stores/reference/brokerStore';
import {userSettings} from '$lib/stores/app/settings';
import BrokersPage from '../../../routes/(app)/brokers/+page.svelte';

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

vi.mock('$app/environment', () => ({browser: true, dev: false, building: false, version: 'test'}));
vi.mock('$app/stores', () => {
    const value = () => ({url: new URL('http://localhost/brokers'), params: {}, route: {id: '/(app)/brokers'}, status: 200, error: null, data: {}, form: null, state: {}});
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
vi.mock('$lib/stores/app/notify.svelte', async (importOriginal) => ({...(await importOriginal<object>()), notify: vi.fn()}));
vi.mock('$lib/stores/portfolio/portfolioStore.svelte', async (importOriginal) => ({...(await importOriginal<object>()), fetchReport: vi.fn()}));

const guide = vi.hoisted(() => ({
    active: null as null | {flow: string},
    dismissHost: vi.fn(),
    maybeStartContextual: vi.fn(),
}));
vi.mock('$lib/features/onboarding/onboardingGuide.svelte', async (importOriginal) => ({...(await importOriginal<object>()), onboardingGuide: guide}));

/** Every message formatted through `$_` or `$t`: its key and its values. */
const formatted = vi.hoisted(() => [] as Array<{key: string; values: Record<string, unknown> | undefined}>);

vi.mock('$lib/i18n', async (importOriginal) => {
    const actual = await importOriginal<typeof import('$lib/i18n')>();
    const {derived} = await import('svelte/store');
    const recording = derived(actual._, (format) => {
        const record: typeof format = (id, options) => {
            formatted.push(typeof id === 'string' ? {key: id, values: options?.values} : {key: id.id, values: id.values});
            return format(id, options);
        };
        return record;
    });
    return {...actual, _: recording, t: recording};
});

const OWNED = 61;
const SHARED = 62;
const HIDDEN = 63;

function broker(id: number, role: 'OWNER' | 'EDITOR' | 'VIEWER', name = `Broker ${id}`) {
    return {id, name, allow_cash_overdraft: false, allow_asset_shorting: false, is_active: true, created_at: '2026-01-01T00:00:00Z', updated_at: '2026-01-01T00:00:00Z', user_role: role, user_share_percentage: '1'};
}

interface DeleteResult {
    id: number;
    success: boolean;
    message?: string | null;
    transactions_deleted?: number;
    transaction_count?: number;
}

const server = {
    items: [] as ReturnType<typeof broker>[],
    inaccessible: [] as Array<{id: number; name: string}>,
    /** What a deletion answers; `null` fails the request. */
    deleteAnswer: null as null | ((force: boolean) => DeleteResult[]),
    /** A deletion waits for this before it answers. */
    deleteGate: null as null | Promise<void>,
    deletes: [] as Array<{ids: unknown; force: unknown}>,
    unexpected: [] as string[],
};

function answer(config: InternalAxiosRequestConfig, status: number, data: unknown): AxiosResponse {
    return {status, statusText: String(status), headers: {'content-type': 'application/json'}, config, request: {}, data};
}

function refusal(config: InternalAxiosRequestConfig, status: number): AxiosError {
    return new AxiosError(`fake server ${status}`, AxiosError.ERR_BAD_RESPONSE, config, {}, answer(config, status, {detail: 'fake server'}));
}

const fakeServer: AxiosAdapter = async (config) => {
    const method = (config.method ?? 'get').toLowerCase();
    const url = config.url ?? '';
    if (method === 'get' && url === '/api/v1/brokers') return answer(config, 200, {items: server.items, inaccessible: server.inaccessible});
    if (method === 'delete' && url === '/api/v1/brokers') {
        const params = config.params as {ids: unknown; force: boolean};
        server.deletes.push({ids: params.ids, force: params.force});
        if (server.deleteGate) await server.deleteGate;
        if (!server.deleteAnswer) throw refusal(config, 500);
        const results = server.deleteAnswer(params.force);
        const gone = results.filter((result) => result.success).map((result) => result.id);
        server.items = server.items.filter((item) => !gone.includes(item.id));
        return answer(config, 200, {results, success_count: gone.length, total_deleted: gone.length});
    }
    if (method === 'get' && /^\/api\/v1\/brokers\/\d+\/access$/.test(url)) {
        return answer(config, 200, {items: [{user_id: 5, username: 'owner-of-record', email: 'o@example.com', role: 'OWNER', share_percentage: '1', avatar_url: null, created_at: '2026-01-01T00:00:00Z'}]});
    }
    // The currency catalogue, the icons: a failure there is the component's own affair.
    server.unexpected.push(`${method} ${url}`);
    throw refusal(config, 404);
};

const report = vi.mocked(fetchReport);
const notified = () => vi.mocked(notify).mock.calls.map(([event]) => ({name: event.name, detail: event.detail, variant: event.toast?.variant}));
const valuesOf = (key: string) => formatted.filter((call) => call.key === key).map((call) => call.values);

const views = () => screen.getByTestId('broker-page-views');

async function openPage() {
    const view = render(BrokersPage);
    await screen.findByTestId('add-broker-button', undefined, {timeout: 3_000});
    await waitFor(() => expect(screen.getByTestId('brokers-page')).toHaveAttribute('data-busy', 'false'));
    return view;
}

/** Asks to delete `id` and confirms in the dialog. */
async function deleteBroker(id: number) {
    await fireEvent.click(screen.getByTestId(`broker-delete-${id}`));
    await fireEvent.click(await screen.findByTestId('delete-broker-confirm'));
}

const realAdapter = axiosInstance.defaults.adapter;
let nextUser = 6100;

beforeAll(async () => {
    await setupI18n();
});

afterAll(() => {
    axiosInstance.defaults.adapter = realAdapter;
});

beforeEach(() => {
    transitionClientSession(++nextUser);
    resetBrokerStore();
    localStorage.clear();
    sessionStorage.clear();
    Object.assign(server, {items: [broker(OWNED, 'OWNER'), broker(SHARED, 'VIEWER')], inaccessible: [], deleteAnswer: null, deleteGate: null, deletes: [], unexpected: []});
    axiosInstance.defaults.adapter = fakeServer;
    formatted.length = 0;
    guide.active = null;
    guide.dismissHost.mockClear();
    guide.maybeStartContextual.mockClear();
    vi.mocked(notify).mockClear();
    vi.mocked(goto).mockClear();
    report.mockReset();
    report.mockResolvedValue(null as never);
    // The API client writes each failed request; that is its job, not this file's subject.
    vi.spyOn(console, 'error').mockImplementation(() => {});
    vi.spyOn(console, 'warn').mockImplementation(() => {});
});

afterEach(() => {
    cleanup();
    vi.restoreAllMocks();
});

describe('the cards’ report', () => {
    it('counts each broker’s own holdings, and skips a holding that names no broker', async () => {
        report.mockResolvedValue({summary: {by_broker: [], holdings: [{broker_id: OWNED}, {broker_id: OWNED}, {broker_id: null}, {broker_id: SHARED}]}} as never);
        server.items = [broker(OWNED, 'OWNER')];
        await openPage();
        // No entry for this broker in `by_broker`: the card claims no figure, the count included.
        expect(valuesOf('brokers.assets').at(-1)).toEqual({n: '—'});

        cleanup();
        formatted.length = 0;
        resetBrokerStore();
        const zero = {code: 'EUR', amount: '0'};
        report.mockResolvedValue({
            summary: {
                by_broker: [{broker_id: OWNED, broker_name: 'x', net_worth: zero, gain_loss: zero, gain_loss_percent: '0', cash_total: zero, cash_balances: []}],
                holdings: [{broker_id: OWNED}, {broker_id: OWNED}, {broker_id: null}, {broker_id: SHARED}],
            },
        } as never);
        await openPage();
        expect(valuesOf('brokers.assets').at(-1)).toEqual({n: 2});
    });

    it('is not asked for an account without brokers', async () => {
        server.items = [];
        await openPage();
        expect(report).not.toHaveBeenCalled();
        expect(views()).toBeInTheDocument();
    });

    it('that cannot be read is said, and «Retry» asks it again', async () => {
        report.mockRejectedValueOnce(new Error('report down'));
        await openPage();
        expect(screen.queryByTestId(`broker-card-body-${OWNED}`)).toBeNull();

        await fireEvent.click(within(views()).getByRole('button'));
        await waitFor(() => expect(report).toHaveBeenCalledTimes(2));
        expect(await screen.findByTestId(`broker-card-body-${OWNED}`)).toBeInTheDocument();
    });

    it('follows the default currency when it changes under the open page', async () => {
        await openPage();
        expect(report.mock.calls.at(-1)?.[3]).toBe('EUR');

        userSettings.setDirect({language: 'en', base_currency: 'CHF', avatar_url: null, ui_preferences: {}, ui_preference_defaults: {}} as never);

        await waitFor(() => expect(report.mock.calls.at(-1)?.[3]).toBe('CHF'));
        userSettings.reset();
    });
});

describe('who may change a sharing', () => {
    async function openSharing(testId: string) {
        await fireEvent.click(screen.getByTestId(testId));
        const panel = await screen.findByTestId('broker-sharing-panel');
        await waitFor(() => expect(panel).toHaveAttribute('data-access-state', 'ready'));
        return panel;
    }

    it('an owner may save it', async () => {
        await openPage();
        const panel = await openSharing(`broker-share-${OWNED}`);
        expect(within(panel).getByTestId('sharing-save-btn')).toBeInTheDocument();
    });

    it('a viewer reads it only', async () => {
        await openPage();
        const panel = await openSharing(`broker-share-${SHARED}`);
        expect(within(panel).queryByTestId('sharing-save-btn')).toBeNull();
        expect(within(panel).queryByTestId('sharing-add-user-btn')).toBeNull();
    });

    it('a broker with no access is listed apart, and its sharing is read-only', async () => {
        server.inaccessible = [{id: HIDDEN, name: 'Someone else’s'}];
        await openPage();
        const other = screen.getByTestId('brokers-other-existing');
        expect(within(other).getByTestId(`broker-discovery-card-${HIDDEN}`)).toBeInTheDocument();
        expect(screen.queryByTestId(`broker-card-body-${HIDDEN}`)).toBeNull();

        const panel = await openSharing(`broker-share-${HIDDEN}`);
        expect(within(panel).queryByTestId('sharing-save-btn')).toBeNull();
    });
});

describe('deleting a broker', () => {
    it('without transactions: announces it, and the card is gone', async () => {
        server.deleteAnswer = () => [{id: OWNED, success: true}];
        await openPage();
        await deleteBroker(OWNED);

        await waitFor(() => expect(screen.queryByTestId(`broker-card-body-${OWNED}`)).toBeNull());
        expect(screen.queryByTestId('delete-broker-dialog')).toBeNull();
        expect(server.deletes).toEqual([{ids: [OWNED], force: false}]);
        expect(notified()).toEqual([{name: 'broker.deleted', detail: {brokerId: OWNED, transactionCount: 0}, variant: 'success'}]);
        expect(valuesOf('brokers.deleted').at(-1)).toEqual({name: `Broker ${OWNED}`, count: 0});
    });

    it('a name with markup reaches the toast escaped', async () => {
        server.items = [broker(OWNED, 'OWNER', '<img src=x onerror=1>')];
        server.deleteAnswer = () => [{id: OWNED, success: true}];
        await openPage();
        await deleteBroker(OWNED);

        await waitFor(() => expect(vi.mocked(notify)).toHaveBeenCalled());
        const message = vi.mocked(notify).mock.calls[0][0].toast?.message ?? '';
        expect(message).toContain('&lt;img');
        expect(message).not.toContain('<img');
    });

    it('with transactions: stops and says how many, then deletes them all when forced', async () => {
        server.deleteAnswer = (force) => (force ? [{id: OWNED, success: true, transactions_deleted: 4}] : [{id: OWNED, success: false, transaction_count: 4}]);
        await openPage();
        await deleteBroker(OWNED);

        const force = await screen.findByTestId('delete-broker-force-delete');
        expect(screen.queryByTestId('delete-broker-confirm')).toBeNull();
        expect(notified()).toEqual([{name: 'broker.delete.blocked', detail: {brokerId: OWNED, transactionCount: 4}, variant: undefined}]);
        expect(screen.getByTestId(`broker-card-body-${OWNED}`)).toBeInTheDocument();

        await fireEvent.click(force);
        await waitFor(() => expect(screen.queryByTestId(`broker-card-body-${OWNED}`)).toBeNull());
        expect(server.deletes).toEqual([
            {ids: [OWNED], force: false},
            {ids: [OWNED], force: true},
        ]);
        expect(notified().at(-1)).toEqual({name: 'broker.deleted', detail: {brokerId: OWNED, transactionCount: 4}, variant: 'success'});
        expect(valuesOf('brokers.deletedWithTransactions').at(-1)).toEqual({name: `Broker ${OWNED}`, count: 4});
    });

    it('with transactions: «View transactions» goes to that broker’s, and deletes nothing', async () => {
        server.deleteAnswer = () => [{id: OWNED, success: false, transaction_count: 2}];
        await openPage();
        await deleteBroker(OWNED);

        await fireEvent.click(await screen.findByTestId('delete-broker-view-transactions'));

        await waitFor(() => expect(goto).toHaveBeenCalledWith(`/transactions?broker_id=${OWNED}`));
        expect(screen.queryByTestId('delete-broker-dialog')).toBeNull();
        expect(server.deletes).toHaveLength(1);
    });

    it('«Cancel» closes the dialog and sends no deletion', async () => {
        await openPage();
        await fireEvent.click(screen.getByTestId(`broker-delete-${OWNED}`));

        await fireEvent.click(await screen.findByTestId('delete-broker-cancel'));

        await waitFor(() => expect(screen.queryByTestId('delete-broker-dialog')).toBeNull());
        expect(server.deletes).toEqual([]);
        expect(screen.getByTestId(`broker-card-body-${OWNED}`)).toBeInTheDocument();
    });

    it.each<[string, DeleteResult[] | null, string]>([
        ['refused with a reason', [{id: OWNED, success: false, message: 'reason-from-server'}], 'reason-from-server'],
        ['refused without a reason', [{id: OWNED, success: false}], 'unknown'],
        ['answered for no such broker', [{id: SHARED, success: false}], 'missing-result'],
        ['that fails', null, 'fake server 500'],
    ])('a deletion %s keeps the card and the dialog, and says why', async (_case, results, reason) => {
        server.deleteAnswer = results === null ? null : () => results;
        await openPage();
        await deleteBroker(OWNED);

        await waitFor(() => expect(notified()).toEqual([{name: 'broker.delete.failed', detail: {brokerId: OWNED, reason}, variant: 'error'}]));
        expect(screen.getByTestId('delete-broker-dialog')).toBeInTheDocument();
        await waitFor(() => expect(screen.getByTestId('delete-broker-confirm')).not.toHaveAttribute('aria-busy', 'true'));
        expect(screen.getByTestId(`broker-card-body-${OWNED}`)).toBeInTheDocument();
    });

    it.each<[string, DeleteResult[] | null]>([
        ['succeeds', [{id: OWNED, success: true}]],
        ['fails', null],
    ])('a deletion that %s after the session changed says nothing', async (_case, results) => {
        let release!: () => void;
        server.deleteGate = new Promise<void>((resolve) => (release = resolve));
        server.deleteAnswer = results === null ? null : () => results;
        await openPage();
        await deleteBroker(OWNED);
        await waitFor(() => expect(server.deletes).toHaveLength(1));

        transitionClientSession(++nextUser);
        release();

        await waitFor(() => expect(screen.getByTestId('delete-broker-confirm')).not.toHaveAttribute('aria-busy', 'true'));
        expect(notified()).toEqual([]);
    });
});

describe('«Add broker» and the guides', () => {
    it('closes the page guide before the form, then starts the form’s guide', async () => {
        await openPage();
        guide.active = {flow: 'broker_page_guide'};
        guide.maybeStartContextual.mockClear();

        await fireEvent.click(screen.getByTestId('add-broker-button'));

        expect(guide.dismissHost).toHaveBeenCalledTimes(1);
        expect(guide.maybeStartContextual).toHaveBeenCalledExactlyOnceWith('broker_guide');
    });

    it('closing the form during its guide restarts that guide next time', async () => {
        await openPage();
        await fireEvent.click(screen.getByTestId('add-broker-button'));
        guide.active = {flow: 'broker_guide'};

        await fireEvent.keyDown(await screen.findByTestId('broker-modal'), {key: 'Escape'});

        await waitFor(() => expect(guide.dismissHost).toHaveBeenCalledExactlyOnceWith({restartAtFirst: true}));
    });
});
