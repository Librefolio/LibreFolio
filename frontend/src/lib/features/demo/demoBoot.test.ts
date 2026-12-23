/** demoBoot: the first script of the page. Each case runs it on invented globals, as a browser would before the app. */
import path from 'node:path';
import {pathToFileURL} from 'node:url';
import {afterEach, beforeEach, describe, expect, it, vi} from 'vitest';
import {computeStartDate} from '$lib/components/ui/date/datePresets';
import {todayIso} from '$lib/utils/dateOnly';
import type {DemoManifest} from './demoBackend';
import {DEMO_NOTICE_EVENT, type DemoNotices} from './demoNotice';

interface Page {
    __lfDemo: DemoNotices & {recordedOn: string; clockLagDays: number; log: Array<{outcome: string}>};
}
const MANIFEST: DemoManifest = {recordedOn: '2027-02-11', periods: [], answers: {'GET /api/v1/brokers [[],null]': 'brokers.json'}};
const VISIT = new Date(2027, 2, 31, 9, 30);

const register = vi.fn(async () => {});
const network = vi.fn(async (_input: RequestInfo | URL) => Response.json([{opened_on: '2026-02-11'}]));
let offers: Array<(event: Event) => void>;
let notices: unknown[];

async function open(manifest: DemoManifest | null = MANIFEST) {
    if (manifest) vi.stubGlobal('__LF_DEMO_MANIFEST__', manifest);
    vi.resetModules();
    await import('./demoBoot');
    return (globalThis as unknown as Page).__lfDemo;
}

beforeEach(() => {
    vi.useFakeTimers({now: VISIT, toFake: ['Date']});
    offers = [];
    notices = [];
    register.mockClear();
    network.mockClear();
    vi.stubGlobal('location', {origin: 'https://demo.example'});
    vi.stubGlobal('navigator', {serviceWorker: {register}});
    vi.stubGlobal('fetch', network);
    vi.stubGlobal('XMLHttpRequest', class {});
    vi.stubGlobal('addEventListener', (name: string, listener: (event: Event) => void) => name === 'beforeinstallprompt' && offers.push(listener));
    vi.stubGlobal('dispatchEvent', (event: CustomEvent) => event.type === DEMO_NOTICE_EVENT && notices.push(event.detail));
    vi.stubGlobal('localStorage', {getItem: (name: string) => (name === 'librefolio-locale' ? 'it' : null)});
    vi.stubGlobal('Date', Date);
});
afterEach(() => {
    vi.unstubAllGlobals();
    vi.useRealTimers();
    delete (globalThis as Partial<Page>).__lfDemo;
});

it("every way of reading the time says the recording day, at the visitor's hour", async () => {
    expect(await open()).toMatchObject({recordedOn: '2027-02-11', clockLagDays: 48});
    const expected = new Date(2027, 1, 11, 9, 30).getTime();
    expect([new Date().getTime(), Date.now(), new Date(Date()).getTime()]).toEqual([expected, expected, expected]);
    // A date that is written stays the one written.
    expect(new Date(2020, 1, 29).getDate()).toBe(29);
});

it('400 days later the 14 ready periods ask the recorded days', async () => {
    const PRESETS = ['1W', '1M', '3M', '6M', '1Y', '2Y', 'YTD', 'MAX', '3Y', '5Y', '10Y', 'MTD', 'QTD', 'WTD'] as const;
    const asked = () => [todayIso(), ...PRESETS.map((preset) => computeStartDate(preset))];
    vi.setSystemTime(new Date(2027, 1, 11, 9, 30));
    const onTheDay = asked();
    vi.setSystemTime(new Date(2027, 1, 11 + 400, 9, 30));
    expect(asked(), 'premise: without the demo they would be other days').not.toEqual(onTheDay);
    await open();
    expect(asked()).toEqual(onTheDay);
});

it('what the bar must say is at hand, fired when it changes, and taken away on request', async () => {
    const page = await open();
    expect(page.notice).toBeNull();
    await fetch('/api/v1/auth/logout', {method: 'POST'});
    expect(page.notice).toEqual({kind: 'signed_in'});
    page.clearNotices();
    expect(page.notice).toBeNull();
    expect(notices).toEqual([{kind: 'signed_in'}, null]);
});

it('a refusal speaks the language the app is read in', async () => {
    await open();
    expect(await (await fetch('/api/v1/brokers', {method: 'POST', body: '{}'})).json()).toMatchObject({detail: {message: 'Nella demo non si salva'}});
});

it('the app asks through the stand-in, and has no other way out', async () => {
    const {log} = await open();
    expect(globalThis.XMLHttpRequest).toBeUndefined();
    expect(await (await fetch('/api/v1/brokers')).json()).toEqual([{opened_on: '2026-02-11'}]);
    expect(network.mock.calls).toEqual([['/demo/answers/brokers.json']]);
    expect(log).toEqual([expect.objectContaining({outcome: 'recorded'})]);
});

it("axios, with no XMLHttpRequest, asks through the page's fetch", async () => {
    await open();
    // The file a browser loads: Node's own axios would ask through `http`.
    const browserFile = pathToFileURL(path.resolve('node_modules/axios/dist/esm/axios.js')).href;
    const {default: axios} = (await import(/* @vite-ignore */ browserFile)) as typeof import('axios');
    const {data} = await axios.create({baseURL: 'https://demo.example'}).get('/api/v1/brokers');
    expect(data).toEqual([{opened_on: '2026-02-11'}]);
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
        expect(await open(null)).toMatchObject({recordedOn: '2027-03-31', clockLagDays: 0});
        expect((await fetch('/api/v1/brokers')).status).toBe(404);
        expect(network).not.toHaveBeenCalled();
    });
});
