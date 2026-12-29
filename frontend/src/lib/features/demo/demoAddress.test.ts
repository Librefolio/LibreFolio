// @vitest-environment jsdom
/** demoAddress, demoEdges and the stand-ins: the app writes and reads its own addresses, the browser and SvelteKit those of the site. */
import {readFileSync} from 'node:fs';
import path from 'node:path';
import {afterAll, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';

const DEMO = await vi.hoisted(async () => {
    const {DEMO_PREFIX} = await import('../../../../scripts/demo/build.mjs');
    return Object.assign(globalThis, {__LF_DEMO_PREFIX__: DEMO_PREFIX}).__LF_DEMO_PREFIX__;
});
const GUIDE = path.posix.dirname(DEMO);

import {appUrl, inApp, markupOnSite, onSite, toSite} from './demoAddress';
import {siteFetch, translateEdges} from './demoEdges';
import {appNavigation, appPage} from './standin/moved';

const PAIRS = [
    ['a page', '/assets/3?from=2026-01-01#chart', `${DEMO}/assets/3?from=2026-01-01#chart`],
    ['the first page', '/', `${DEMO}/`],
    ['a page that begins as the API', '/apiary', `${DEMO}/apiary`],
    ['a page that begins as the guide', '/mkdocs-x', `${DEMO}/mkdocs-x`],
    ['the guide', '/mkdocs/it/user/', `${GUIDE}/it/user/`],
    ['the guide alone', '/mkdocs', GUIDE],
];

describe('an address', () => {
    it.each(PAIRS)('%s goes to the site and comes back', (_case, app, site) => {
        expect(onSite(app)).toBe(site);
        expect(onSite(site), 'one already moved').toBe(site);
        expect(inApp(site)).toBe(app);
    });

    it.each(['/api/v1/brokers', '//other.example/x', '/\\other.example', 'https://other.example/assets', '?tab=x', '#top', '', 'assets', 'data:image/png;base64,/assets', 'blob:http://x/1'])('«%s» stays as it is', (address) => {
        expect(toSite(address)).toBe(address);
    });

    it("the demo's folder alone is the app's first page", () => {
        expect(inApp(DEMO)).toBe('/');
        expect(inApp(`${DEMO}?x=1`)).toBe('/?x=1');
    });

    it('a whole address of this site moves, of another one does not, and the one given is not changed', () => {
        expect(toSite(`${location.origin}/assets`)).toBe(`${location.origin}${DEMO}/assets`);
        const given = new URL('/fx?a=1', location.origin);
        expect(toSite(given).href).toBe(`${location.origin}${DEMO}/fx?a=1`);
        expect(given.pathname).toBe('/fx');
        const other = new URL('https://other.example/fx');
        expect(toSite(other)).toBe(other);
    });

    it('those in a piece of HTML move, and nothing else does', () => {
        expect(markupOnSite(`<a href="/mkdocs/it/">/assets</a><img alt="/x" src='/icons/a.png'><i data-href="/x">`)).toBe(`<a href="${GUIDE}/it/">/assets</a><img alt="/x" src='${DEMO}/icons/a.png'><i data-href="/x">`);
    });
});

describe('what SvelteKit tells', () => {
    const url = new URL(`https://site.example${DEMO}/assets/3?x=1`);

    it("a page has the app's address, one object as long as the page's is", () => {
        const now = {url, params: {id: '3'}};
        const page = appPage(now);
        expect(page.url.href).toBe('https://site.example/assets/3?x=1');
        expect(page.url).toBe(appPage({url}).url);
        expect(page.params).toBe(now.params);
        expect(appUrl(new URL(url)), 'another address').not.toBe(page.url);
        now.params = {id: '4'};
        expect(page.params.id, 'read when it is asked').toBe('4');
    });

    it('a page left before SvelteKit knew its address still has none', () => {
        expect(appNavigation({from: {url: null}, to: {url}}).from).toEqual({url: null});
    });

    it('a navigation has them for the pages it goes from and to, and can still be stopped', () => {
        const cancel = vi.fn();
        const told = appNavigation({from: null, to: {url, route: {id: 'x'}}, type: 'link', cancel});
        expect(told.from).toBeNull();
        expect(told.to).toMatchObject({route: {id: 'x'}});
        expect((told.to as {url: URL}).url.pathname).toBe('/assets/3');
        told.cancel();
        expect(cancel).toHaveBeenCalledOnce();
    });
});

describe('the edges', () => {
    const opened = vi.fn();
    const copied = vi.fn(async (_text: string) => {});
    const {setAttribute, getAttribute} = Element.prototype;
    const kept = [
        [Element, 'innerHTML'],
        [HTMLAnchorElement, 'href'],
        [HTMLImageElement, 'src'],
        [HTMLIFrameElement, 'src'],
    ].map(([type, name]) => [type as typeof Element, name as string, Object.getOwnPropertyDescriptor((type as typeof Element).prototype, name as string)!] as const);
    const read = (element: Element, name: string) => getAttribute.call(element, name);

    beforeAll(() => {
        vi.stubGlobal('open', opened);
        Object.defineProperty(navigator, 'clipboard', {configurable: true, value: {writeText: copied}});
        translateEdges();
    });
    afterAll(() => {
        vi.unstubAllGlobals();
        Object.assign(Element.prototype, {setAttribute, getAttribute});
        for (const [type, name, own] of kept) Object.defineProperty(type.prototype, name, own);
        for (const name of ['pushState', 'replaceState']) Reflect.deleteProperty(history, name);
        Reflect.deleteProperty(navigator, 'clipboard');
    });
    beforeEach(() => history.replaceState(null, '', '/'));

    it('an attribute goes out moved, and is read as it was written', () => {
        const link = document.createElement('a');
        link.setAttribute('href', '/assets');
        link.setAttribute('title', '/assets');
        expect([read(link, 'href'), read(link, 'title')]).toEqual([`${DEMO}/assets`, '/assets']);
        expect(link.getAttribute('href')).toBe('/assets');
        expect(link.getAttribute('src')).toBeNull();
    });

    it.each([
        ['a', 'href'],
        ['img', 'src'],
        ['iframe', 'src'],
    ])('the property of <%s> too', (tag, name) => {
        const element = document.createElement(tag);
        Reflect.set(element, name, '/files');
        expect(read(element, name)).toBe(`${DEMO}/files`);
    });

    it('HTML written as a text, or as the object Svelte gives', () => {
        const box = document.createElement('div');
        for (const html of ['<a href="/assets">x</a>', {toString: () => '<a href="/assets">x</a>'}]) {
            box.innerHTML = html as string;
            expect(read(box.firstElementChild!, 'href')).toBe(`${DEMO}/assets`);
        }
        box.innerHTML = null as unknown as string;
        expect(box.childNodes).toHaveLength(0);
    });

    it('a new tab, and the history', () => {
        window.open('/mkdocs/', '_blank', 'noopener');
        expect(opened).toHaveBeenCalledWith(`${GUIDE}/`, '_blank', 'noopener');
        history.pushState({a: 1}, '', '/assets?x=1');
        expect(location.pathname + location.search).toBe(`${DEMO}/assets?x=1`);
        history.replaceState({a: 2}, '');
        expect([location.pathname, history.state]).toEqual([`${DEMO}/assets`, {a: 2}]);
    });

    it('an address copied, to give to somebody; any other text is copied as it is', async () => {
        const other = `see ${location.origin}/files`;
        for (const text of [`${location.origin}/demo/icons/a.png`, other, '/files']) await navigator.clipboard.writeText(text);
        expect(copied.mock.calls).toEqual([[`${location.origin}${DEMO}/demo/icons/a.png`], [other], ['/files']]);
    });

    it("the files are asked at the site's addresses", async () => {
        const native = vi.fn(async (_input: RequestInfo | URL, _init?: RequestInit) => new Response());
        await siteFetch(native)('/demo/links.json', {cache: 'no-store'});
        expect(native).toHaveBeenCalledWith(`${DEMO}/demo/links.json`, {cache: 'no-store'});
    });

    it("the app's `location` says its own address, and goes to the site's", () => {
        const app = (globalThis as unknown as {__lfDemoLocation: Location}).__lfDemoLocation;
        history.replaceState(null, '', `${DEMO}/fx/EUR-USD?a=1#b`);
        const {origin} = location;
        expect(app).toMatchObject({pathname: '/fx/EUR-USD', search: '?a=1', hash: '#b', origin, href: `${origin}/fx/EUR-USD?a=1#b`});
        expect(String(app)).toBe(app.href);
        app.hash = 'c';
        expect(location.href).toBe(`${origin}${DEMO}/fx/EUR-USD?a=1#c`);
    });
});

it('every function of `$app/navigation` that takes an address is stood in for', () => {
    // The real module's list: one more, in a later SvelteKit, must be looked at here.
    const real = readFileSync(path.resolve('node_modules/@sveltejs/kit/src/runtime/app/navigation.js'), 'utf8');
    const names = [...real.slice(0, real.indexOf('}')).matchAll(/^\t(\w+)/gm)].map(([, name]) => name);
    const stood = [...readFileSync(path.resolve('src/lib/features/demo/standin/navigation.ts'), 'utf8').matchAll(/export const (\w+)/g)].map(([, name]) => name);
    const NO_ADDRESS = ['applyAction', 'disableScrollHandling', 'invalidate', 'invalidateAll', 'refreshAll'];
    expect(names.filter((name) => !stood.includes(name) && !NO_ADDRESS.includes(name))).toEqual([]);
});
