// @vitest-environment jsdom
/**
 * `static/offline.html`, the «Server Unreachable» page the service worker shows (`serviceWorker.test.ts` says when): it
 * asks the server every ten seconds whether it answers, and opens the address again as soon as it does.
 *
 * One question at a time: a server that keeps a request without answering would otherwise hold one more connection every
 * ten seconds, and a browser has six for an address over HTTP/1.1, the page itself included.
 *
 * The page's own script runs, on its own markup, with a `fetch`, a `location` and a storage of the test. The time is the test's.
 */
import {readFileSync} from 'node:fs';
import {join} from 'node:path';
import {afterEach, beforeEach, expect, it, vi} from 'vitest';

const HTML = readFileSync(join(process.cwd(), 'static/offline.html'), 'utf-8');
const HEALTH = '/api/v1/system/health';

const network = vi.fn<(path: string, options: RequestInit) => Promise<{ok: boolean}>>().mockName('fetch');
const reload = vi.fn().mockName('location.reload');
const secondsLeft = () => document.getElementById('countdown')!.textContent;

beforeEach(() => {
    vi.useFakeTimers();
    vi.stubGlobal('matchMedia', () => ({matches: false}));
    network.mockReset();
    reload.mockReset();
    const page = new DOMParser().parseFromString(HTML, 'text/html');
    const script = page.querySelector('body script')!;
    script.remove();
    document.body.innerHTML = page.body.innerHTML;
    new Function('fetch', 'location', 'localStorage', script.textContent!)(network, {reload}, {getItem: () => null});
});

afterEach(() => {
    vi.useRealTimers();
    vi.unstubAllGlobals();
});

it('asks after ten seconds, and opens the address again when the server answers', async () => {
    network.mockResolvedValue({ok: true});
    expect(secondsLeft()).toBe('10s');

    await vi.advanceTimersByTimeAsync(9_000);
    expect(network).not.toHaveBeenCalled();

    await vi.advanceTimersByTimeAsync(1_000);
    expect(network).toHaveBeenCalledExactlyOnceWith(HEALTH, expect.objectContaining({cache: 'no-store'}));
    expect(reload).toHaveBeenCalledTimes(1);
});

it('keeps asking every ten seconds while the server does not answer well, or does not answer', async () => {
    network.mockResolvedValueOnce({ok: false}).mockRejectedValueOnce(new TypeError('Failed to fetch')).mockResolvedValue({ok: true});

    await vi.advanceTimersByTimeAsync(20_000);
    expect(network).toHaveBeenCalledTimes(2);
    expect(reload).not.toHaveBeenCalled();
    expect(secondsLeft()).toBe('10s');

    await vi.advanceTimersByTimeAsync(10_000);
    expect(reload).toHaveBeenCalledTimes(1);
});

it('drops a question that still hangs before it asks the next one', async () => {
    // As a browser does: the question dropped fails, and the next one is on its way by then
    network.mockImplementation((_path, options) => new Promise((_resolve, reject) => options.signal?.addEventListener('abort', () => reject(new DOMException('Aborted', 'AbortError')))));

    await vi.advanceTimersByTimeAsync(40_000);

    expect(network).toHaveBeenCalledTimes(4);
    expect(network.mock.calls.map(([, options]) => options.signal?.aborted)).toEqual([true, true, true, false]);
    expect(secondsLeft()).toBe('10s');
    expect(reload).not.toHaveBeenCalled();
});
