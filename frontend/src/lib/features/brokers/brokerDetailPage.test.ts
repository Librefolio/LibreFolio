// @vitest-environment jsdom
/**
 * The broker page — what each role is offered, what its head says, and what happens while the broker cannot be read
 * (end-of-1.5 coverage, the broker page's branches).
 *
 * The page's own part is mounted: its snippets and its windows. `PortfolioView` is a stub
 * (`$test/harness/PortfolioViewStub.svelte`, see its header) because it is the Dashboard's body and has its own tests.
 * The transactions bar, the sharing panel, the edit form and the import-files window are the real ones; only the
 * transport is faked (`axiosInstance.defaults.adapter`).
 *
 * What is read: test ids, attributes, and the data the fake server holds. Never a translated word.
 */
import {afterAll, afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';
import {addMessages, dictionary} from 'svelte-i18n';
import {get} from 'svelte/store';
import {AxiosError, type AxiosAdapter, type AxiosResponse, type InternalAxiosRequestConfig} from 'axios';
import {cleanup, fireEvent, render, screen, setupI18n, waitFor, within} from '$test/component';
import {axiosInstance} from '$lib/api';
import {goto} from '$app/navigation';
import {goBack} from '$lib/stores/app/navigationStore';
import BrokerPage from '../../../routes/(app)/brokers/[id]/+page.svelte';
import {load} from '../../../routes/(app)/brokers/[id]/+page';

vi.mock('$app/environment', () => ({browser: true, dev: false, building: false, version: 'test'}));
vi.mock('$app/stores', () => {
    const value = () => ({url: new URL('http://localhost/brokers/71'), params: {id: '71'}, route: {id: '/(app)/brokers/[id]'}, status: 200, error: null, data: {}, form: null, state: {}});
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
vi.mock('$lib/stores/app/navigationStore', async (importOriginal) => ({...(await importOriginal<object>()), goBack: vi.fn()}));
vi.mock('$lib/features/portfolio-view/PortfolioView.svelte', async () => ({default: (await import('$test/harness/PortfolioViewStub.svelte')).default}));
// The ownership donut draws on a canvas, which jsdom lacks.
vi.mock('$lib/components/charts/SemiDonutChart.svelte', async () => ({default: (await import('$test/harness/SemiDonutChartStub.svelte')).default}));

const guide = vi.hoisted(() => ({active: null as null | {flow: string}, dismissHost: vi.fn(), maybeStartContextual: vi.fn(), clearQueued: vi.fn()}));
vi.mock('$lib/features/onboarding/onboardingGuide.svelte', async (importOriginal) => ({...(await importOriginal<object>()), onboardingGuide: guide}));

const BROKER_ID = 71;

type Role = 'OWNER' | 'EDITOR' | 'VIEWER';

function broker(over: Record<string, unknown> = {}) {
    return {
        id: BROKER_ID,
        name: 'Detail probe',
        allow_cash_overdraft: false,
        allow_asset_shorting: false,
        is_active: true,
        created_at: '2026-01-02T00:00:00Z',
        updated_at: '2026-01-02T00:00:00Z',
        user_role: 'OWNER' as Role | null,
        user_share_percentage: '0.25',
        ...over,
    };
}

const server = {
    broker: broker(),
    fails: false,
    reads: 0,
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
    if (method === 'get' && url === `/api/v1/brokers/${BROKER_ID}`) {
        server.reads++;
        if (server.fails) throw refusal(config, 500);
        return answer(config, 200, server.broker);
    }
    if (method === 'get' && url === `/api/v1/brokers/${BROKER_ID}/access`) {
        return answer(config, 200, {items: [{user_id: 5, username: 'owner-of-record', email: 'o@example.com', role: 'OWNER', share_percentage: '1', avatar_url: null, created_at: '2026-01-01T00:00:00Z'}]});
    }
    if (method === 'put' && url === `/api/v1/brokers/${BROKER_ID}/access`) {
        // What a saved share changes on the broker itself: the reader's own percentage.
        server.broker = broker({user_share_percentage: '0.5'});
        return answer(config, 200, {results: [], success_count: 1});
    }
    // The other requests of the windows (icons, plugins, files, profile): a failure there is their own affair.
    throw refusal(config, 404);
};

const realAdapter = axiosInstance.defaults.adapter;

beforeAll(async () => {
    await setupI18n();
});

afterAll(() => {
    axiosInstance.defaults.adapter = realAdapter;
});

beforeEach(() => {
    Object.assign(server, {broker: broker(), fails: false, reads: 0});
    axiosInstance.defaults.adapter = fakeServer;
    guide.maybeStartContextual.mockClear();
    vi.mocked(goto).mockClear();
    vi.mocked(goBack).mockClear();
    vi.spyOn(console, 'error').mockImplementation(() => {});
    vi.spyOn(console, 'warn').mockImplementation(() => {});
});

afterEach(() => {
    cleanup();
    vi.restoreAllMocks();
});

async function openPage() {
    render(BrokerPage, {data: {brokerId: BROKER_ID}});
    await screen.findByTestId('broker-name', undefined, {timeout: 3_000});
}

const shareSaveButton = async () => {
    const panel = await screen.findByTestId('broker-sharing-panel');
    await waitFor(() => expect(panel).toHaveAttribute('data-access-state', 'ready'));
    return within(panel).queryByTestId('sharing-save-btn');
};

it('takes the broker’s number from the address', async () => {
    expect(await load({params: {id: '71'}} as never)).toEqual({brokerId: 71});
});

describe('while the broker is not read', () => {
    it('keeps the tabs back, then says the failure and reads it again on «Retry»', async () => {
        server.fails = true;
        render(BrokerPage, {data: {brokerId: BROKER_ID}});
        const gate = await screen.findByTestId('stub-gate');
        const retry = await within(gate).findByRole('button');
        expect(screen.queryByTestId('broker-name')).toBeNull();
        expect(screen.queryByTestId('broker-info-tab')).toBeNull();
        // Nothing is offered on a broker that was not read, and no guide starts over it.
        expect(screen.queryByTestId('broker-edit-button')).toBeNull();
        expect(guide.maybeStartContextual).not.toHaveBeenCalled();

        server.fails = false;
        await fireEvent.click(retry);
        expect(await screen.findByTestId('broker-name')).toHaveTextContent('Detail probe');
        expect(screen.queryByTestId('stub-gate')).toBeNull();
        expect(server.reads).toBe(2);
    });

    it('starts the page’s guide once the first load brought the broker', async () => {
        await openPage();
        await waitFor(() => expect(guide.maybeStartContextual).toHaveBeenCalledExactlyOnceWith('broker_detail_guide'));
    });
});

describe('what each role is offered', () => {
    it.each<[Role, boolean, boolean]>([
        ['OWNER', true, true],
        ['EDITOR', true, false],
        ['VIEWER', false, false],
    ])('%s: writes %s, changes the sharing %s', async (role, writes, shares) => {
        server.broker = broker({user_role: role});
        await openPage();

        expect(screen.queryByTestId('broker-edit-button') !== null).toBe(writes);
        expect(screen.queryByTestId('broker-new-transaction') !== null).toBe(writes);
        expect(screen.queryByTestId('broker-import-transactions') !== null).toBe(writes);
        expect((await shareSaveButton()) !== null).toBe(shares);
        expect(screen.getByTestId('broker-quota-badge')).toHaveAttribute('data-role', role);
    });

    it('with no role at all: no badge, nothing to write, the sharing read-only', async () => {
        server.broker = broker({user_role: null});
        await openPage();

        expect(screen.queryByTestId('broker-quota-badge')).toBeNull();
        expect(screen.queryByTestId('broker-edit-button')).toBeNull();
        expect(await shareSaveButton()).toBeNull();
    });
});

describe('a sharing saved on the Info tab', () => {
    it('reads the broker again, so the head shows the new share', async () => {
        await openPage();
        const save = (await shareSaveButton())!;
        expect(screen.getByTestId('broker-quota-badge')).toHaveTextContent('25');

        await fireEvent.click(screen.getByTestId('access-entry-5'));
        const dialog = await screen.findByTestId('sharing-edit-user-modal');
        await fireEvent.input(within(dialog).getByRole('spinbutton'), {target: {value: '50'}});
        await fireEvent.click(within(dialog).getByTestId('sharing-confirm-edit'));
        await waitFor(() => expect(save).toBeEnabled());
        await fireEvent.click(save);

        await waitFor(() => expect(screen.getByTestId('broker-quota-badge')).toHaveTextContent('50'));
        expect(server.reads).toBe(2);
    });
});

describe('the head and the Info tab', () => {
    it('show what the broker has', async () => {
        server.broker = broker({description: 'described', portal_url: 'https://portal.example.com', opened_at: '2025-03-04', is_active: false, allow_cash_overdraft: true});
        await openPage();

        expect(screen.getByTestId('broker-quota-badge')).toHaveTextContent('25');
        expect(screen.getByTestId('broker-description')).toHaveTextContent('described');
        expect(screen.getByTestId('broker-opened-at')).toHaveTextContent('2025');
        expect(within(screen.getByTestId('broker-detail-header')).getByRole('link')).toHaveAttribute('href', 'https://portal.example.com');
    });

    it('leave out what it does not have: no description, portal, opening day or share', async () => {
        server.broker = broker({user_share_percentage: null});
        await openPage();

        expect(screen.getByTestId('broker-quota-badge')).not.toHaveTextContent('%');
        expect(screen.queryByTestId('broker-description')).toBeNull();
        expect(screen.queryByTestId('broker-opened-at')).toBeNull();
        // An anchor without an address has no link role: the element itself must be missing.
        expect(screen.getByTestId('broker-detail-header').querySelector('a')).toBeNull();
    });

    it.each<[string, boolean, string]>([
        ['an active account', true, '✓ open-marker'],
        ['a closed one', false, '✗ closed-marker'],
    ])('say the state of %s from the catalogue, with its sign', async (_state, active, said) => {
        // Synthetic words: what is read is that the catalogue is asked, never a translation.
        const dictionaryBefore = structuredClone(get(dictionary));
        addMessages('en', {brokers: {statusActive: 'open-marker', statusClosed: 'closed-marker'}});
        try {
            server.broker = broker({is_active: active});
            await openPage();
            expect(screen.getByTestId('broker-active-state')).toHaveTextContent(said);
        } finally {
            dictionary.set(dictionaryBefore);
        }
    });

    it('name the broker to the panels, with empty values for what it lacks', async () => {
        await openPage();
        const named = JSON.parse(screen.getByTestId('portfolio-view-stub').dataset.broker ?? 'null');
        expect(named).toMatchObject({id: BROKER_ID, name: 'Detail probe'});
        expect(named.portal_url ?? null).toBeNull();
    });
});

describe('the page’s commands', () => {
    it('«Back» returns, to the list when there is nowhere to return to', async () => {
        await openPage();
        await fireEvent.click(screen.getByTestId('broker-back-button'));
        expect(goBack).toHaveBeenCalledExactlyOnceWith('/brokers');
    });

    it('«Share» opens the Info tab without adding a history step', async () => {
        await openPage();
        await fireEvent.click(screen.getByTestId('broker-share-button'));

        const [url, options] = vi.mocked(goto).mock.calls[0];
        expect(new URL(String(url), 'http://localhost').searchParams.get('tab')).toBe('info');
        expect(options).toEqual({replaceState: true, noScroll: true});
    });

    it('«View in Transactions» keeps the broker and the period on screen', async () => {
        await openPage();
        const url = new URL(screen.getByTestId('broker-view-in-transactions').getAttribute('href') ?? '', 'http://localhost');
        expect(url.pathname).toBe('/transactions');
        expect(url.search).toContain(String(BROKER_ID));
        expect(url.search).toContain('2026-01-01');
        expect(url.search).toContain('2026-02-01');
    });

    it('«Import history» opens this broker’s files window, and «Edit» its form', async () => {
        server.broker = broker({name: 'Form probe'});
        await openPage();
        expect(screen.queryByTestId('import-files-modal')).toBeNull();
        expect(screen.queryByTestId('broker-modal')).toBeNull();

        await fireEvent.click(screen.getByTestId('broker-show-import-history'));
        expect(await screen.findByTestId('import-files-modal')).toBeInTheDocument();

        await fireEvent.click(screen.getByTestId('broker-edit-button'));
        const form = await screen.findByTestId('broker-modal');
        expect(form.querySelector<HTMLInputElement>('#broker-name')?.value).toBe('Form probe');
    });
});
