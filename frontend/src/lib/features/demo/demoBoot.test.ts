/** demoBoot: the first script of the page. Each case runs it on invented globals, as a browser would before the app. */
import path from 'node:path';
import {pathToFileURL} from 'node:url';
import {afterEach, beforeEach, describe, expect, it, vi} from 'vitest';
import type {DemoManifest} from './demoBackend';

interface Page {
    __lfDemo: {shift: {shiftDays: number; today: string}; log: Array<{outcome: string}>};
}
const MANIFEST: DemoManifest = {recordedOn: '2027-02-11', periods: [], answers: {'GET /api/v1/brokers [[],null]': 'brokers.json'}};
const VISIT = new Date(2027, 2, 31, 9, 30);

const register = vi.fn(async () => {});
const network = vi.fn(async (_input: RequestInfo | URL) => Response.json([{opened_on: '2026-02-11'}]));
let offers: Array<(event: Event) => void>;

async function open(manifest: DemoManifest | null = MANIFEST) {
    if (manifest) vi.stubGlobal('__LF_DEMO_MANIFEST__', manifest);
    vi.resetModules();
    await import('./demoBoot');
    return (globalThis as unknown as Page).__lfDemo;
}

beforeEach(() => {
    vi.useFakeTimers({now: VISIT, toFake: ['Date']});
    offers = [];
    register.mockClear();
    network.mockClear();
    vi.stubGlobal('location', {origin: 'https://demo.example'});
    vi.stubGlobal('navigator', {serviceWorker: {register}});
    vi.stubGlobal('fetch', network);
    vi.stubGlobal('XMLHttpRequest', class {});
    vi.stubGlobal('addEventListener', (name: string, listener: (event: Event) => void) => name === 'beforeinstallprompt' && offers.push(listener));
    vi.stubGlobal('Date', Date);
});
afterEach(() => {
    vi.unstubAllGlobals();
    vi.useRealTimers();
    delete (globalThis as Partial<Page>).__lfDemo;
});

it("every way of reading the time says the last recorded day, moved, at the visitor's hour", async () => {
    const {shift} = await open();
    expect(shift).toMatchObject({shiftDays: 42, today: '2027-03-25'});
    const expected = new Date(2027, 2, 25, 9, 30).getTime();
    expect([new Date().getTime(), Date.now(), new Date(Date()).getTime()]).toEqual([expected, expected, expected]);
    // A date that is written stays the one written.
    expect(new Date(2020, 1, 29).getDate()).toBe(29);
});

it('the app asks through the stand-in, and has no other way out', async () => {
    const {log} = await open();
    expect(globalThis.XMLHttpRequest).toBeUndefined();
    expect(await (await fetch('/api/v1/brokers')).json()).toEqual([{opened_on: '2026-03-25'}]);
    expect(network.mock.calls).toEqual([['/demo/answers/brokers.json']]);
    expect(log).toEqual([expect.objectContaining({outcome: 'recorded'})]);
});

it("axios, with no XMLHttpRequest, asks through the page's fetch", async () => {
    await open();
    // The file a browser loads: Node's own axios would ask through `http`.
    const browserFile = pathToFileURL(path.resolve('node_modules/axios/dist/esm/axios.js')).href;
    const {default: axios} = (await import(/* @vite-ignore */ browserFile)) as typeof import('axios');
    const {data} = await axios.create({baseURL: 'https://demo.example'}).get('/api/v1/brokers');
    expect(data).toEqual([{opened_on: '2026-03-25'}]);
});

it('/sw.js is not registered', async () => {
    await open();
    void navigator.serviceWorker.register('/sw.js');
    expect(register).not.toHaveBeenCalled();
});

it('the offer to install the app stops before the app hears it', async () => {
    await open();
    expect(offers).toHaveLength(1);
    const offer = {preventDefault: vi.fn(), stopImmediatePropagation: vi.fn()};
    offers[0](offer as unknown as Event);
    expect(offer.preventDefault).toHaveBeenCalledOnce();
    expect(offer.stopImmediatePropagation).toHaveBeenCalledOnce();
});

describe('without a recording', () => {
    it('nothing is available, nothing is asked of the network, and today is today', async () => {
        const {shift} = await open(null);
        expect(shift).toMatchObject({shiftDays: 0, today: '2027-03-31'});
        expect((await fetch('/api/v1/brokers')).status).toBe(404);
        expect(network).not.toHaveBeenCalled();
    });
});
