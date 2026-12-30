/** demoBoot: the first script of the page. Each case runs it on invented globals, as a browser would before the app. */
import path from 'node:path';
import {pathToFileURL} from 'node:url';
import {afterEach, beforeEach, describe, expect, it, vi} from 'vitest';
import {computeStartDate} from '$lib/components/ui/date/datePresets';
import {todayIso} from '$lib/utils/dateOnly';
import type {DemoManifest} from './demoBackend';
import {DEMO_NOTICE_EVENT, type DemoNotices} from './demoNotice';

const DEMO = await vi.hoisted(async () => {
    const {DEMO_PREFIX} = await import('../../../../scripts/demo/build.mjs');
    return Object.assign(globalThis, {__LF_DEMO_PREFIX__: DEMO_PREFIX}).__LF_DEMO_PREFIX__;
});
/** The edges are the browser's, and have tests of their own (`demoAddress.test.ts`). */
const edges = vi.hoisted(() => vi.fn());
vi.mock('./demoEdges', async (original) => ({...(await original<typeof import('./demoEdges')>()), translateEdges: edges}));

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
    network.mockReset().mockImplementation(async () => Response.json([{opened_on: '2026-02-11'}]));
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

const PRESETS = ['1W', '1M', '3M', '6M', '1Y', '2Y', 'YTD', 'MAX', '3Y', '5Y', '10Y', 'MTD', 'QTD', 'WTD'] as const;
const asked = () => [todayIso(), ...PRESETS.map((preset) => computeStartDate(preset))];

it('400 days later the 14 ready periods ask the recorded days', async () => {
    vi.setSystemTime(new Date(2027, 1, 11, 9, 30));
    const onTheDay = asked();
    vi.setSystemTime(new Date(2027, 1, 11 + 400, 9, 30));
    expect(asked(), 'premise: without the demo they would be other days').not.toEqual(onTheDay);
    await open();
    expect(asked()).toEqual(onTheDay);
});

it('a tab left open past midnight, or shown again days later, is still on the recording day, and no wait is lost', async () => {
    const OPENED = new Date(2027, 2, 27, 23, 50).getTime();
    vi.setSystemTime(OPENED);
    await open();
    const onOpening = asked();
    expect(onOpening[0]).toBe('2027-02-11');
    const began = Date.now();
    // The clocks go forward in between, where they do; the last one is another year.
    for (const later of [new Date(2027, 2, 28, 0, 5), new Date(2027, 2, 28, 23, 59), new Date(2027, 2, 31, 8, 0), new Date(2028, 0, 1, 0, 0)]) {
        vi.setSystemTime(later);
        const read = new Date();
        expect(asked(), String(later)).toEqual(onOpening);
        expect([read.getHours(), read.getMinutes()], "the visitor's hour").toEqual([later.getHours(), later.getMinutes()]);
        // «Since the last tap», «since the last save»: on a clock put back at midnight they would come out negative, and the tap be ignored.
        expect(Date.now() - began, 'what passed').toBe(later.getTime() - OPENED);
    }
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

describe('the language the app is read in', () => {
    const PREFERENCES = '/api/v1/settings/user';
    const RECORDED = {...MANIFEST, answers: {[`GET ${PREFERENCES} [[],null]`]: 'preferences.json'}};
    /** The app as the browser finds it: what it kept from before, and the browser's own language. */
    async function read(kept: string | null, language: string | undefined) {
        const storage = {kept};
        vi.stubGlobal('localStorage', {getItem: (name: string) => (name === 'librefolio-locale' ? storage.kept : null)});
        vi.stubGlobal('navigator', {serviceWorker: {register}, language});
        network.mockImplementation(async () => Response.json({language: 'en', theme: 'light'}));
        await open(RECORDED);
        const refused = async () => ((await (await fetch('/api/v1/brokers', {method: 'POST', body: '{}'})).json()) as {detail: {message: string}}).detail.message;
        const preferred = async () => ((await (await fetch(PREFERENCES)).json()) as {language: string}).language;
        return {storage, refused, preferred};
    }
    const WORDS: Record<string, string> = {en: 'Nothing can be saved in the demo', it: 'Nella demo non è possibile salvare', fr: 'Dans la démo, il n’est pas possible d’enregistrer', es: 'En la demo no es posible guardar'};

    it.each([
        ['nothing kept, a browser in Italian', null, 'it-IT', 'it'],
        ['nothing kept, a browser in a language the app has not', null, 'de-DE', 'en'],
        ['nothing kept, a browser that does not say', null, undefined, 'en'],
        ['the one kept wins over the browser', 'fr', 'it-IT', 'fr'],
        ['one kept that the app has not leaves it to the browser', 'de', 'es-MX', 'es'],
    ])('%s: the refusals speak it and the preferences say it', async (_case, kept, browser, language) => {
        const {refused, preferred} = await read(kept, browser);
        expect(await refused()).toBe(WORDS[language]);
        expect(await preferred()).toBe(language);
    });

    it('a language saved in the preferences is read there again', async () => {
        const {preferred} = await read(null, 'it-IT');
        await fetch(PREFERENCES, {method: 'PUT', body: JSON.stringify({language: 'fr'})});
        expect(await preferred()).toBe('fr');
    });

    it('the flag of the header changes the refusals at once, and leaves the preferences as they were', async () => {
        const {storage, refused, preferred} = await read(null, 'it-IT');
        storage.kept = 'es';
        expect(await refused()).toBe(WORDS.es);
        expect(await preferred()).toBe('it');
    });
});

it('the app asks through the stand-in, and has no other way out', async () => {
    const {log} = await open();
    expect(globalThis.XMLHttpRequest).toBeUndefined();
    expect(await (await fetch('/api/v1/brokers')).json()).toEqual([{opened_on: '2026-02-11'}]);
    expect(network.mock.calls).toEqual([[`${DEMO}/demo/answers/brokers.json`, undefined]]);
    expect(edges).toHaveBeenCalled();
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

describe('a file the site does not have any more', () => {
    /** The page opened in a tab, with the list of the answers at that address. */
    async function opened(list: string, kept: Pick<Storage, 'getItem' | 'setItem'>) {
        const reload = vi.fn();
        vi.stubGlobal('sessionStorage', kept);
        vi.stubGlobal('location', {origin: 'https://demo.example', reload});
        vi.stubGlobal('document', {querySelector: () => ({getAttribute: () => list})});
        const demo = await open();
        network.mockImplementation(async () => new Response('', {status: 404}));
        return {demo, reload};
    }
    const tab = () => {
        const kept = new Map<string, string>();
        return {getItem: (name: string) => kept.get(name) ?? null, setItem: (name: string, value: string) => void kept.set(name, value)};
    };
    const ask = () => expect(fetch('/api/v1/brokers')).rejects.toBeInstanceOf(TypeError);

    it('has the page read again, once for each site: still gone, however late, the page stays and the bar says it', async () => {
        const kept = tab();
        const before = await opened('/demo/manifest.js?v=1', kept);
        await ask();
        expect(before.reload).toHaveBeenCalledOnce();

        const after = await opened('/demo/manifest.js?v=1', kept);
        for (const minutes of [0, 2, 60]) {
            vi.setSystemTime(VISIT.getTime() + minutes * 60_000);
            await ask();
        }
        expect(after.reload, 'the same site: never again').not.toHaveBeenCalled();
        expect(after.demo.notice).toEqual({kind: 'missing'});

        const newer = await opened('/demo/manifest.js?v=2', kept);
        await ask();
        expect(newer.reload, 'published once more').toHaveBeenCalledOnce();
    });

    it('is left to the page where the tab keeps nothing: it could not tell the first time from the next', async () => {
        const refuse = () => {
            throw new Error('denied');
        };
        const {demo, reload} = await opened('/demo/manifest.js?v=1', {getItem: refuse, setItem: refuse});
        await ask();
        expect(reload).not.toHaveBeenCalled();
        expect(demo.notice).toEqual({kind: 'missing'});
    });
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
