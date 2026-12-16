// @vitest-environment jsdom
/**
 * The guide's "Buy Me a Coffee" links (`mkdocs_src/docs/javascripts/bmc-widget.js`): the image is the site's own copy.
 *
 * The footer link the script builds and every `a.bmc-button` of the page start as text links. The script then tries
 * `javascripts/vendor/bmc-button/default-green.png` under the site's root, which it reads from its own address
 * (`document.currentScript.src`, as `lib-loader.js` does): the copy the build fetched, which may be absent. When the image
 * loads, a link's content becomes that image (alt: the text it had, 217×60); when it fails, the text stays. The header
 * button is as before. Nothing asks the coffee CDN for anything.
 *
 * jsdom fetches no image here (no `canvas` package) and so never fires `load` or `error`: the test records every image the
 * script gives an address to and fires the event itself.
 *
 * Registered in `front_utility_unit` (`scripts/test_runner/_frontend_utility.py`, action `core-unit`).
 */
import {readFileSync} from 'node:fs';
import {dirname, resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
import {afterEach, beforeEach, describe, expect, it, vi} from 'vitest';

const SOURCE = readFileSync(resolve(dirname(fileURLToPath(import.meta.url)), '../../../../../mkdocs_src/docs/javascripts/bmc-widget.js'), 'utf8');

const BMC_URL = 'https://www.buymeacoffee.com/librefolio';
const PAGE_TEXTS = ['Offrez-moi un café', 'Second coffee link'];
const PAGE = `
<header><div class="md-header__inner"><div class="md-header__option"></div></div></header>
<article class="md-content__inner">${PAGE_TEXTS.map((text) => `<p><a class="bmc-button" href="${BMC_URL}" target="_blank" rel="noopener">${text}</a></p>`).join('')}</article>`;

const ROOT_SITE = {name: 'a site at the origin root', script: '/javascripts/bmc-widget.js', page: '/community/contribute/', image: '/javascripts/vendor/bmc-button/default-green.png'};
const NESTED_SITE = {name: 'a language page of a site served under /mkdocs/', script: '/mkdocs/javascripts/bmc-widget.js', page: '/mkdocs/it/community/contribute/', image: '/mkdocs/javascripts/vendor/bmc-button/default-green.png'};

/** Every image given an address, whatever gave it, and every address given. */
let images: Set<HTMLImageElement>;
let addresses: string[];

/** Runs the script as a page does: read while the document is loading, `currentScript` set only meanwhile, the DOM ready later. */
function runOnPage(site: {script: string; page: string}): void {
    window.history.pushState({}, '', site.page);
    const script = document.createElement('script');
    script.src = window.location.origin + site.script;
    let current: HTMLScriptElement | null = script;
    let state: DocumentReadyState = 'loading';
    Object.defineProperty(document, 'currentScript', {configurable: true, get: () => current});
    Object.defineProperty(document, 'readyState', {configurable: true, get: () => state});

    // Kept here, not registered: a listener left on the document would run again for the next test.
    const ready: EventListener[] = [];
    const listen = vi.spyOn(document, 'addEventListener').mockImplementation((type, listener) => {
        if (type === 'DOMContentLoaded') ready.push(listener as EventListener);
    });
    new Function(SOURCE)();
    listen.mockRestore();

    current = null;
    state = 'interactive';
    expect(ready, 'positive control: the script waits for the DOM').toHaveLength(1);
    ready[0](new Event('DOMContentLoaded'));
}

const headerLink = () => document.querySelector<HTMLAnchorElement>('.md-header__inner a.bmc-header-btn')!;
const footerLink = () => document.querySelector<HTMLAnchorElement>('.bmc-footer-container a')!;
const imageLinks = () => [footerLink(), ...document.querySelectorAll<HTMLAnchorElement>('.md-content__inner p a')];
const textOf = (element: Element) => (element.textContent ?? '').trim();
const allImages = () => new Set<HTMLImageElement>([...images, ...document.querySelectorAll('img')]);
const allAddresses = () => [...new Set([...addresses, ...[...allImages()].map((image) => image.src)])];

function answer(event: 'load' | 'error'): void {
    for (const image of allImages()) image.dispatchEvent(new Event(event));
}

beforeEach(() => {
    images = new Set();
    addresses = [];
    const setAttribute = Element.prototype.setAttribute;
    vi.spyOn(Element.prototype, 'setAttribute').mockImplementation(function (this: Element, name: string, value: string) {
        if (this instanceof HTMLImageElement && name.toLowerCase() === 'src') {
            images.add(this);
            addresses.push(new URL(value, window.location.href).href);
        }
        setAttribute.call(this, name, value);
    });
    vi.spyOn(HTMLImageElement.prototype, 'src', 'set').mockImplementation(function (this: HTMLImageElement, value: string) {
        this.setAttribute('src', value);
    });
    document.body.innerHTML = PAGE;
});

afterEach(() => {
    vi.restoreAllMocks();
    // Own properties set over the prototype's getters: removing them gives the getters back.
    Reflect.deleteProperty(document, 'currentScript');
    Reflect.deleteProperty(document, 'readyState');
    window.history.pushState({}, '', '/');
    document.body.innerHTML = '';
});

describe('the coffee links of the guide', () => {
    it.each([ROOT_SITE, NESTED_SITE])('start as text and ask only for the copy under the root: $name', (site) => {
        runOnPage(site);

        for (const link of imageLinks()) expect(link.querySelector('img'), 'no image before it has loaded').toBeNull();
        expect(textOf(footerLink()), "the footer link says the script's own localized label").toBe(headerLink().title);
        expect(footerLink().href).toBe(BMC_URL);
        expect(imageLinks().slice(1).map(textOf)).toEqual(PAGE_TEXTS);
        expect(allAddresses()).toEqual([window.location.origin + site.image]);
    });

    it('become the image when it loads: alt the text each had, 217×60; the header button stays as it is', () => {
        runOnPage(NESTED_SITE);
        const links = imageLinks();
        const texts = links.map(textOf);
        const headerBefore = headerLink().outerHTML;

        answer('load');

        links.forEach((link, index) => {
            expect(link.querySelectorAll('img')).toHaveLength(1);
            expect(textOf(link), 'the image takes the place of the text').toBe('');
            const image = link.querySelector('img')!;
            expect(image.getAttribute('alt')).toBe(texts[index]);
            expect(image.src).toBe(window.location.origin + NESTED_SITE.image);
            expect([image.getAttribute('width') || image.style.width, image.getAttribute('height') || image.style.height].map((size) => parseInt(size, 10))).toEqual([217, 60]);
            expect(link.href).toBe(BMC_URL);
        });
        expect(headerLink().outerHTML).toBe(headerBefore);
        expect(headerLink().querySelector('img')).toBeNull();
        expect(allAddresses()).toEqual([window.location.origin + NESTED_SITE.image]);
    });

    it('stay text when it fails to load', () => {
        runOnPage(NESTED_SITE);
        const texts = imageLinks().map(textOf);
        expect(allImages().size, 'positive control: an image was tried').toBeGreaterThan(0);

        answer('error');

        for (const link of imageLinks()) expect(link.querySelector('img')).toBeNull();
        expect(imageLinks().map(textOf)).toEqual(texts);
    });
});
