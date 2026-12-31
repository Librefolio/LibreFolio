/**
 * The service worker (`static/sw.js`): when opening a page shows «Server Unreachable» (`static/offline.html`).
 *
 * Three reasons, all for the opening of a page only:
 *   - the network fails: no answer at all;
 *   - the proxy in front of a server that is off answers in its place: 502, 503 or 504 with no `Content-Type`. With one,
 *     the answer is the app's own (for example a server with no frontend build) and is shown as it is;
 *   - no answer within 15 seconds. A server that a proxy wakes up answers well before.
 *
 * The clock stops at the answer's first bytes, and nothing is ever aborted: a long page or a large file goes on for as
 * long as it needs. A page opened again while its first request still hangs leaves the browser's cache out: there a second
 * request for the same address queues behind the first, and the page would not come back with the server.
 *
 * An address of the API opened as a page (the sign-in with a provider, the download of a file) keeps the first reason
 * only: the offline page opens its address again by itself, and those must not be opened twice.
 *
 * The file is read as it is served, and run with a `self`, a `caches` and a `fetch` of the test. The time is the test's.
 */
import {readFileSync} from 'node:fs';
import {afterEach, beforeEach, describe, expect, it, vi} from 'vitest';

const SOURCE = readFileSync(new URL('../static/sw.js', import.meta.url), 'utf-8');
const ORIGIN = 'https://portfolio.example.com';
const OFFLINE_PAGE = {name: 'the offline page'};
const WAIT_MS = 15_000;

type Listener = (event: unknown) => void;

/** The worker, with a cache that holds the offline page unless `cached` is false. */
function worker({cached = true} = {}) {
    const listeners = new Map<string, Listener>();
    const network = vi.fn<(...args: unknown[]) => Promise<unknown>>().mockName('fetch');
    const self = {addEventListener: (type: string, listener: Listener) => listeners.set(type, listener), skipWaiting: vi.fn(), clients: {claim: vi.fn()}};
    const caches = {match: vi.fn(async (url: string) => (cached && url === '/offline.html' ? OFFLINE_PAGE : undefined))};
    new Function('self', 'caches', 'fetch', SOURCE)(self, caches, network);

    /** The browser asks for `path`; `answer` is what it shows, or null when the worker leaves the request alone. */
    function ask(path: string, mode: string, method = 'GET') {
        const request = {url: ORIGIN + path, mode, method, headers: new Headers({Accept: 'text/html'})};
        let answer: Promise<unknown> | null = null;
        listeners.get('fetch')!({request, respondWith: (given: Promise<unknown>) => (answer = Promise.resolve(given))});
        return {request, answer: answer as Promise<unknown> | null};
    }

    return {network, open: (path = '/dashboard', method = 'GET') => ask(path, 'navigate', method) as {request: unknown; answer: Promise<unknown>}, ask};
}

/** An answer with this status; `type` null leaves the Content-Type out, as a proxy does with an empty body. */
function answered(status: number, type: string | null = null): {status: number; headers: Headers} {
    return {status, headers: new Headers(type === null ? {} : {'Content-Type': type})};
}

/** Follows a promise without waiting for it: `shown.value` stays undefined until it settles. */
function follow(answer: Promise<unknown>): {value?: unknown} {
    const shown: {value?: unknown} = {};
    void answer.then((value) => (shown.value = value));
    return shown;
}

beforeEach(() => void vi.useFakeTimers());
afterEach(() => void vi.useRealTimers());

describe('sw.js — what it leaves alone', () => {
    it.each([
        ['a call of the API', '/api/v1/system/health', 'cors'],
        ['a call of the API from the same origin', '/api/v1/brokers', 'same-origin'],
        ['a file of the app', '/_app/immutable/entry/start.js', 'no-cors'],
    ])('never touches %s', (_label, path, mode) => {
        const {ask, network} = worker();

        expect(ask(path, mode).answer).toBeNull();
        expect(network).not.toHaveBeenCalled();
    });

    it.each([
        ['a page', answered(200, 'text/html')],
        ['the 503 of the app, a page', answered(503, 'text/html; charset=utf-8')],
        ['the 503 of the app, JSON', answered(503, 'application/json')],
        ['the 502 of a proxy that writes its own page', answered(502, 'text/html')],
        ['a 500 with no Content-Type', answered(500)],
        ['a 404 with no Content-Type', answered(404)],
        ['a redirect, whose status the worker cannot read', answered(0)],
    ])('shows %s as it came', async (_label, response) => {
        const {open, network} = worker();
        network.mockResolvedValue(response);

        expect(await open().answer).toBe(response);
    });

    it('asks the network for the very request of the browser, with nothing added: no abort, no other mode', () => {
        const {open, network} = worker();
        network.mockReturnValue(new Promise(() => {}));

        const {request} = open();

        expect(network.mock.calls).toEqual([[request]]);
        expect(network.mock.calls[0][0]).toBe(request);
    });
});

describe('sw.js — «Server Unreachable»', () => {
    it('is shown when the network fails', async () => {
        const {open, network} = worker();
        network.mockRejectedValue(new TypeError('Failed to fetch'));

        expect(await open().answer).toBe(OFFLINE_PAGE);
    });

    it.each([502, 503, 504])('is shown when a proxy answers %i in place of the server, with no Content-Type', async (status) => {
        const {open, network} = worker();
        network.mockResolvedValue(answered(status));

        expect(await open().answer).toBe(OFFLINE_PAGE);
    });

    it('is shown after 15 seconds without an answer, and not before', async () => {
        const {open, network} = worker();
        network.mockReturnValue(new Promise(() => {}));
        const shown = follow(open().answer);

        await vi.advanceTimersByTimeAsync(WAIT_MS - 1);
        expect(shown.value, 'one millisecond before').toBeUndefined();

        await vi.advanceTimersByTimeAsync(1);
        expect(shown.value).toBe(OFFLINE_PAGE);
    });

    it('is not shown when the server wakes up in time, and its clock ends there', async () => {
        const {open, network} = worker();
        const page = answered(200, 'text/html');
        network.mockReturnValue(new Promise((resolve) => setTimeout(resolve, 8_000, page)));
        const shown = follow(open().answer);

        await vi.advanceTimersByTimeAsync(8_000);

        expect(shown.value).toBe(page);
        expect(vi.getTimerCount(), 'nothing left to run').toBe(0);
    });
});

describe('sw.js — the page opened again after 15 seconds of silence', () => {
    /** Opens the page and lets the wait end, the first request still hanging; `end` ends it. */
    async function givenUp() {
        const opened = worker();
        let end!: (response: unknown) => void;
        opened.network.mockReturnValueOnce(new Promise((resolve) => (end = resolve)));
        const shown = follow(opened.open('/dashboard?tab=risk').answer);
        await vi.advanceTimersByTimeAsync(WAIT_MS);
        expect(shown.value).toBe(OFFLINE_PAGE);
        opened.network.mockClear();
        return {...opened, end};
    }

    it('does not queue behind the request that still hangs: it leaves the cache of the browser out', async () => {
        const {open, network} = await givenUp();
        const page = answered(200, 'text/html');
        network.mockResolvedValue(page);

        const {request, answer} = open('/dashboard?tab=risk');

        expect(await answer).toBe(page);
        // By its address: some browsers refuse a new request made from the one of a page
        expect(network.mock.calls).toEqual([[`${ORIGIN}/dashboard?tab=risk`, {headers: (request as Request).headers, redirect: 'manual', cache: 'no-store'}]]);
    });

    it('waits 15 seconds again, and shows the offline page again', async () => {
        const {open, network} = await givenUp();
        network.mockReturnValue(new Promise(() => {}));
        const shown = follow(open('/dashboard?tab=risk').answer);

        await vi.advanceTimersByTimeAsync(WAIT_MS - 1);
        expect(shown.value).toBeUndefined();

        await vi.advanceTimersByTimeAsync(1);
        expect(shown.value).toBe(OFFLINE_PAGE);
    });

    it.each([
        ['another page', '/assets', false],
        ['the same page, once the first request has ended', '/dashboard?tab=risk', true],
    ])('passes on the very request of the browser for %s', async (_label, path, ended) => {
        const {open, network, end} = await givenUp();
        if (ended) end(answered(503));
        await vi.advanceTimersByTimeAsync(0);
        network.mockResolvedValue(answered(200, 'text/html'));

        const {request, answer} = open(path);
        await answer;

        expect(network.mock.calls).toEqual([[request]]);
    });

    it('leaves the cache out as long as one of two requests for the address still hangs', async () => {
        const {open, network, end} = await givenUp();
        network.mockReturnValueOnce(new Promise(() => {}));
        open('/dashboard?tab=risk');
        await vi.advanceTimersByTimeAsync(WAIT_MS);
        end(answered(503));
        await vi.advanceTimersByTimeAsync(0);
        network.mockClear();
        network.mockResolvedValue(answered(200, 'text/html'));

        await open('/dashboard?tab=risk').answer;

        expect(network.mock.calls).toEqual([[`${ORIGIN}/dashboard?tab=risk`, expect.objectContaining({cache: 'no-store'})]]);
    });

    it('passes on a form sent to the address as the browser made it: asked by address it would lose what it carries', async () => {
        const {open, network} = await givenUp();
        network.mockResolvedValue(answered(200, 'text/html'));

        const {request, answer} = open('/dashboard?tab=risk', 'POST');
        await answer;

        expect(network.mock.calls).toEqual([[request]]);
    });
});

describe('sw.js — an address of the API opened as a page', () => {
    it.each(['/api/v1/auth/oidc/callback?code=x&state=y', '/api/v1/brokers/import/files/7/download'])('waits for %s as long as it needs: opening it twice is not the same', async (path) => {
        const {open, network} = worker();
        const late = answered(302);
        network.mockReturnValue(new Promise((resolve) => setTimeout(resolve, 40_000, late)));
        const shown = follow(open(path).answer);

        await vi.advanceTimersByTimeAsync(39_999);
        expect(shown.value).toBeUndefined();

        await vi.advanceTimersByTimeAsync(1);
        expect(shown.value).toBe(late);
    });

    it('shows a 503 with no Content-Type as it came', async () => {
        const {open, network} = worker();
        const response = answered(503);
        network.mockResolvedValue(response);

        expect(await open('/api/v1/auth/oidc/start').answer).toBe(response);
    });

    it('still shows the offline page when the network fails', async () => {
        const {open, network} = worker();
        network.mockRejectedValue(new TypeError('Failed to fetch'));

        expect(await open('/api/v1/auth/oidc/start').answer).toBe(OFFLINE_PAGE);
    });
});

describe('sw.js — the browser has dropped the offline page from its cache', () => {
    it('shows what the proxy answered', async () => {
        const {open, network} = worker({cached: false});
        const response = answered(503);
        network.mockResolvedValue(response);

        expect(await open().answer).toBe(response);
    });

    it('goes on waiting for the server', async () => {
        const {open, network} = worker({cached: false});
        const page = answered(200, 'text/html');
        network.mockReturnValue(new Promise((resolve) => setTimeout(resolve, 30_000, page)));
        const shown = follow(open().answer);

        await vi.advanceTimersByTimeAsync(30_000);

        expect(shown.value).toBe(page);
    });
});
