// @vitest-environment jsdom
/**
 * The FX list and a reload of its configured routes that fails (PERF-1b).
 *
 * A reload of the list on screen (`soft`: «Reload All», a pair added, a pair added and synced) must not throw away what
 * is there: the pairs stay, no error box takes their place, the failure is said once, and the rates are still asked,
 * because «Reload All» has already emptied the cards. With `propagateError` (the sync of a new pair) the failure goes
 * back to `fxCreationSync`, which says it in its own toast, so the page says nothing. With no list to keep, and for a
 * load that is not soft (the first one, «Retry»), the error box is what there is to show.
 *
 * How it is tested: the real page with its real cards. Stand-ins are the API client (every alias answers `undefined`),
 * the read of the routes, the bulk request of the rates, the currency graph, `notify`, and the add-pair dialog, which
 * only keeps the props the page hands it so a case can call `oncreated` and `onsynced` and see what they return.
 *
 * The error box has no test id: it is found by the failure's own message, which the page writes in it, and each failure
 * here has its own.
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';
import {get} from 'svelte/store';
import {fireEvent, render, screen, setupI18n, waitFor, within} from '$test/component';

const boundary = vi.hoisted(() => ({
    fetchRoutes: vi.fn(),
    loadRates: vi.fn(),
    notify: vi.fn(),
    dialog: {props: null as null | {oncreated: (detail: unknown) => Promise<void>; onsynced: (detail: unknown) => Promise<void>}},
}));
vi.mock('$lib/api', () => {
    const cache = new Map<string, ReturnType<typeof vi.fn>>();
    const zodiosApi = new Proxy(
        {},
        {
            get(_target, alias: string) {
                if (!cache.has(alias))
                    cache.set(
                        alias,
                        vi.fn(async () => undefined),
                    );
                return cache.get(alias);
            },
        },
    );
    return {zodiosApi, ApiError: class ApiError extends Error {}, axiosInstance: {}};
});
vi.mock('$lib/stores/reference/fxRoutesStore', async (importOriginal) => ({...(await importOriginal<object>()), fetchFxRoutes: boundary.fetchRoutes}));
vi.mock('$lib/features/fx/fxStoreRegistry', async (importOriginal) => ({...(await importOriginal<object>()), loadFxRatesAndSignalsBulk: boundary.loadRates}));
vi.mock('$lib/stores/currencyGraphStore', async (importOriginal) => ({...(await importOriginal<object>()), getCurrencyGraph: vi.fn(async () => undefined)}));
vi.mock('$lib/stores/app/notify.svelte', () => ({notify: boundary.notify}));
vi.mock('$lib/features/fx/FxPairAddModal.svelte', () => ({
    default: (_anchor: unknown, props: NonNullable<typeof boundary.dialog.props>) => {
        boundary.dialog.props = props;
    },
}));

import {_} from '$lib/i18n';
import {withRequestId} from '$lib/api/requestIdMessage';
import {getClientSessionGeneration} from '$lib/stores/app/clientSession';
import {toasts} from '$lib/stores/app/toastStore.svelte';
import FxListPage from './+page.svelte';

const SLUGS = ['EUR-USD', 'GBP-USD'];
const route = (base: string, quote: string) => ({base, quote, priority: 1, is_chain: false, chain_steps: [{provider: 'ECB', from: base, to: quote}]});
const ROUTES = {items: [route('EUR', 'USD'), route('GBP', 'USD')]};

/** A server error with a request id: what the user is told then carries the id, never the error's own message. */
const serverFailure = () => Object.assign(new Error('routes-server-boom'), {response: {status: 503, headers: {'x-request-id': 'req-perf1b'}, data: {}}});
/** No answer at all: there is no id to quote. */
const networkFailure = () => new Error('routes-network-boom');

const refreshButton = () => screen.getByTestId('fx-refresh-all-button');
const card = (slug: string) => screen.queryByTestId(`fx-card-${slug}`);
/** A card that is not waiting any more and has no rate to show (the rates stand-in answers none). */
const settledCard = (slug: string) => within(screen.getByTestId(`fx-card-${slug}`)).queryByTestId('fx-card-rate-missing');
const idle = () => waitFor(() => expect(refreshButton()).toHaveAttribute('data-busy', 'false'));
/** A macrotask boundary: what a settled promise sets off has run, and the page has drawn it. */
const flush = () => new Promise((resolve) => setTimeout(resolve, 0));

let directToasts: ReturnType<typeof vi.spyOn>[] = [];

function dialog() {
    expect(boundary.dialog.props, 'precondition: the page mounted its add-pair dialog').not.toBeNull();
    return boundary.dialog.props!;
}
const addedPair = () => ({base: 'EUR', quote: 'USD', slug: 'EUR-USD', hasRealProvider: true, autoSyncStarted: false});
const syncedPair = () => ({...addedPair(), pairs: ['EUR-USD'], start: '2026-01-01', end: '2026-06-30', sessionGeneration: getClientSessionGeneration(), outcome: 'ok', results: [], missingPairs: []});

/** The page with two pairs on screen and nothing in flight; the calls are counted from here. */
async function mountWithList() {
    boundary.fetchRoutes.mockResolvedValueOnce(ROUTES);
    render(FxListPage);
    await screen.findByTestId('fx-card-EUR-USD');
    await idle();
    for (const slug of SLUGS) expect(settledCard(slug), `precondition: ${slug} is on screen and settled`).not.toBeNull();
    forgetCalls();
}

/** The page whose first read of the routes failed: the error box, and no list. */
async function mountWithoutList() {
    boundary.fetchRoutes.mockRejectedValueOnce(new Error('routes-first-boom'));
    render(FxListPage);
    await screen.findByText('routes-first-boom');
    await idle();
    forgetCalls();
}

function forgetCalls() {
    boundary.fetchRoutes.mockClear();
    boundary.loadRates.mockClear();
    boundary.notify.mockClear();
    for (const spy of directToasts) spy.mockClear();
}

/** One of the two reloads that answer for their own failure; resolves once the page has finished with it. */
async function reload(trigger: 'Reload All' | 'a pair added') {
    if (trigger === 'Reload All') await fireEvent.click(refreshButton());
    else await dialog().oncreated(addedPair());
    await waitFor(() => expect(boundary.fetchRoutes, 'precondition: the routes were asked again').toHaveBeenCalledTimes(1));
    await idle();
    await flush();
}

const TRIGGERS = ['Reload All', 'a pair added'] as const;

function expectListKept(failure: Error) {
    for (const slug of SLUGS) expect(card(slug), `the failed reload took ${slug} off the screen`).not.toBeNull();
    expect(screen.queryByText(failure.message), 'the error box took the place of the list').toBeNull();
}

function expectNothingSaid() {
    expect(boundary.notify).not.toHaveBeenCalled();
    for (const spy of directToasts) expect(spy).not.toHaveBeenCalled();
}

function expectSaidOnce(failure: Error) {
    const message = withRequestId(get(_), get(_)('fx.loadFailed'), failure);
    expect(message, 'control: the sentence expected does not carry the error’s own message').not.toContain(failure.message);
    expect(boundary.notify, 'the failed reload is said once').toHaveBeenCalledTimes(1);
    expect(boundary.notify).toHaveBeenCalledWith(expect.objectContaining({name: 'fx.pairs.reload-failed', toast: expect.objectContaining({variant: 'error', message})}));
    for (const spy of directToasts) expect(spy, 'a second toast beside the notification').not.toHaveBeenCalled();
}

beforeAll(async () => {
    await setupI18n();
});

beforeEach(() => {
    boundary.dialog.props = null;
    boundary.fetchRoutes.mockReset();
    boundary.loadRates.mockReset().mockImplementation(async () => ({dataBySlug: new Map(), signalsBySlug: new Map()}));
    boundary.notify.mockReset();
    directToasts = [vi.spyOn(toasts, 'error'), vi.spyOn(toasts, 'show')];
    // The page logs the failures these cases make, and the stand-in API's empty answers.
    vi.spyOn(console, 'error').mockImplementation(() => {});
});

afterEach(() => {
    vi.restoreAllMocks();
});

describe('FX list — a reload that fails keeps the list on screen (PERF-1b)', () => {
    it.each(TRIGGERS)('after %s, a failed read of the routes leaves the pairs there, with no error box', async (trigger) => {
        await mountWithList();
        const failure = serverFailure();
        boundary.fetchRoutes.mockRejectedValueOnce(failure);

        await reload(trigger);

        expectListKept(failure);
    });

    it.each(TRIGGERS)('after %s, it says so once: fx.pairs.reload-failed, with the code of the server error', async (trigger) => {
        await mountWithList();
        const failure = serverFailure();
        expect(withRequestId(get(_), get(_)('fx.loadFailed'), failure), 'control: this failure has a code to quote').toContain('req-perf1b');
        boundary.fetchRoutes.mockRejectedValueOnce(failure);

        await reload(trigger);

        expectSaidOnce(failure);
    });

    it('with no answer from the server, the notification is the plain sentence, never the error’s own message', async () => {
        await mountWithList();
        const failure = networkFailure();
        boundary.fetchRoutes.mockRejectedValueOnce(failure);

        await reload('Reload All');

        expectSaidOnce(failure);
    });

    // The rates stand-in fills no store, so a second wave always has something to ask.
    it.each(TRIGGERS)('after %s, the rates are still asked and no card is left waiting', async (trigger) => {
        await mountWithList();
        boundary.fetchRoutes.mockRejectedValueOnce(serverFailure());

        await reload(trigger);

        expect(boundary.loadRates, 'the second wave was skipped: after «Reload All» the emptied cards wait for ever').toHaveBeenCalledTimes(1);
        expect((boundary.loadRates.mock.calls[0][0] as {slug: string}[]).map((request) => request.slug).sort()).toEqual(SLUGS);
        for (const slug of SLUGS) expect(settledCard(slug), `${slug} is still waiting`).not.toBeNull();
    });

    it('the sync of a new pair keeps the list too', async () => {
        await mountWithList();
        const failure = serverFailure();
        boundary.fetchRoutes.mockRejectedValueOnce(failure);

        await dialog()
            .onsynced(syncedPair())
            .catch(() => undefined);
        await flush();

        expect(boundary.fetchRoutes, 'precondition: the routes were asked again').toHaveBeenCalledTimes(1);
        expectListKept(failure);
    });

    it('the sync of a new pair gets the failure back, and the page says nothing of its own', async () => {
        await mountWithList();
        const failure = serverFailure();
        boundary.fetchRoutes.mockRejectedValueOnce(failure);

        await expect(dialog().onsynced(syncedPair())).rejects.toBe(failure);
        await flush();

        expect(boundary.fetchRoutes, 'precondition: the routes were asked again').toHaveBeenCalledTimes(1);
        expectNothingSaid();
    });
});

describe('FX list — with no list to keep, or on a load that is not soft, the error box (PERF-1b)', () => {
    it.each(TRIGGERS)('after %s over a first load that failed, the box shows the new failure, and nothing else is said', async (trigger) => {
        await mountWithoutList();
        boundary.fetchRoutes.mockRejectedValueOnce(new Error('routes-again-boom'));

        await reload(trigger);

        expect(screen.getByText('routes-again-boom')).toBeInTheDocument();
        for (const slug of SLUGS) expect(card(slug)).toBeNull();
        expectNothingSaid();
    });

    it('the sync of a new pair over a first load that failed gets the failure back, and the box shows it', async () => {
        await mountWithoutList();
        const failure = new Error('routes-again-boom');
        boundary.fetchRoutes.mockRejectedValueOnce(failure);

        await expect(dialog().onsynced(syncedPair())).rejects.toBe(failure);
        await flush();

        expect(screen.getByText('routes-again-boom')).toBeInTheDocument();
        expectNothingSaid();
    });

    it('a first load that fails shows the box, and so does a Retry that fails', async () => {
        await mountWithoutList();
        boundary.fetchRoutes.mockRejectedValueOnce(new Error('routes-retry-boom'));

        // The box's one button is «Retry».
        await fireEvent.click(within(screen.getByText('routes-first-boom').parentElement!).getByRole('button'));

        expect(await screen.findByText('routes-retry-boom')).toBeInTheDocument();
        expect(boundary.fetchRoutes).toHaveBeenCalledTimes(1);
        for (const slug of SLUGS) expect(card(slug)).toBeNull();
        expectNothingSaid();
    });
});
