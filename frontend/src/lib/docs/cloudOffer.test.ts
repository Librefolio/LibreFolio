// @vitest-environment jsdom
/**
 * The box at the top of the guide's installation page (`mkdocs_src/docs/javascripts/cloud-offer.js`): hidden in every build,
 * shown on the public site alone and only while the switch beside the public demo is on.
 *
 * The same build goes inside every installed app, so what matters most is what the script does not do there: nothing is asked,
 * nothing is shown. It is a classic script of the docs site, read as text and run with a page of its own.
 */
import {readFileSync} from 'node:fs';
import {resolve} from 'node:path';
import {afterEach, beforeEach, describe, expect, it, vi} from 'vitest';

const ROOT = resolve(__dirname, '../../../../mkdocs_src');
const read = (file: string) => readFileSync(resolve(ROOT, file), 'utf-8');
const SCRIPT = read('docs/javascripts/cloud-offer.js');
const SITE = 'https://librefolio.github.io/LibreFolio/';
const PAGE = `${SITE}it/user/installation/`;
const ON = {cloud: 'https://button.example/?from=bar'};

const answers = (body: unknown, ok = true) => vi.fn(async () => ({ok, json: async () => body}) as unknown as Response);
const box = () => document.querySelector<HTMLElement>('.lf-cloud-offer')!;

/** The script run on a page at that address; `fallback` is what overrides/main.html writes in the page. */
async function run(address: string, fetched: ReturnType<typeof answers>, {fallback = SITE as string | undefined, storage = sessionStorage as Pick<Storage, 'getItem' | 'setItem'>} = {}) {
    new Function('window', 'location', 'fetch', 'sessionStorage', SCRIPT)({LF_GALLERY_FALLBACK_BASE: fallback}, new URL(address), fetched, storage);
    await new Promise((done) => setTimeout(done));
}

beforeEach(() => {
    sessionStorage.clear();
    document.body.innerHTML = '<button id="here"></button><div class="lf-cloud-offer" hidden><a href="https://box.example/">More</a></div>';
});
afterEach(() => {
    document.body.innerHTML = '';
});

describe('on the public site', () => {
    it('the box shows while the switch is on, with the address of the page, and the focus stays where it was', async () => {
        document.getElementById('here')!.focus();
        const fetched = answers(ON);
        await run(PAGE, fetched);
        expect(fetched).toHaveBeenCalledExactlyOnceWith(`${SITE}demo/demo/links.json`, {cache: 'no-cache', credentials: 'omit'});
        expect(box().hidden).toBe(false);
        expect(box().querySelector('a')!.getAttribute('href')).toBe('https://box.example/');
        expect(document.activeElement?.id).toBe('here');
        expect(box().closest('[aria-live]')).toBeNull();
    });

    it.each([
        ['there is no file', answers(null, false)],
        ['the switch is off', answers({})],
        ['the file holds nothing', answers(null)],
        ['the address is not a secure one', answers({cloud: 'http://button.example/'})],
        ['the address is a script', answers({cloud: 'javascript:alert(1)'})],
        ['the address is no address', answers({cloud: 'https:'})],
        ['the address is not a text', answers({cloud: true})],
        ['there is no network', vi.fn(async () => Promise.reject(new TypeError('offline')))],
    ])('it stays hidden when %s', async (_case, fetched) => {
        await run(PAGE, fetched);
        expect(fetched).toHaveBeenCalledOnce();
        expect(box().hidden).toBe(true);
    });

    it('the next page of the tab shows it without asking; one found off is asked again', async () => {
        await run(PAGE, answers({}));
        const second = answers(ON);
        await run(PAGE, second);
        expect(second).toHaveBeenCalledOnce();
        box().hidden = true;
        const third = answers(ON);
        await run(PAGE, third);
        expect(third).not.toHaveBeenCalled();
        expect(box().hidden).toBe(false);
    });

    it('asks once a page, as Material tells of it', async () => {
        const fetched = answers({});
        let show = () => {};
        const pages = {subscribe: (page: () => void) => (show = page)};
        new Function('window', 'location', 'fetch', 'document$', SCRIPT)({LF_GALLERY_FALLBACK_BASE: SITE}, new URL(PAGE), fetched, pages);
        expect(fetched, 'before the page is shown').not.toHaveBeenCalled();
        show();
        expect(fetched).toHaveBeenCalledOnce();
    });

    it('works in a browser that keeps nothing', async () => {
        const refuse = () => {
            throw new DOMException('blocked', 'SecurityError');
        };
        await run(PAGE, answers(ON), {storage: {getItem: refuse, setItem: refuse}});
        expect(box().hidden).toBe(false);
    });

    it('a page without the box asks nothing', async () => {
        document.body.innerHTML = '';
        const fetched = answers(ON);
        await run(SITE, fetched);
        expect(fetched).not.toHaveBeenCalled();
    });
});

describe('anywhere else nothing is asked and nothing is shown', () => {
    it.each([
        ['an installed app', 'https://folio.example/mkdocs/it/user/installation/'],
        ['an app on this computer', 'http://localhost:6040/mkdocs/user/installation/'],
        ['a file', 'file:///LibreFolio/user/installation/index.html'],
        ['the public address without its security', 'http://librefolio.github.io/LibreFolio/user/installation/'],
        ['another folder of the same host that begins the same', 'https://librefolio.github.io/LibreFolio-x/user/installation/'],
        ['another folder of the same host', 'https://librefolio.github.io/other/LibreFolio/user/installation/'],
        ['a host that begins the same', 'https://librefolio.github.io.example/LibreFolio/user/installation/'],
        ['the same host on another port', 'https://librefolio.github.io:8443/LibreFolio/user/installation/'],
    ])('%s', async (_case, address) => {
        const fetched = answers(ON);
        sessionStorage.setItem('lf-cloud-offer', 'on');
        await run(address, fetched);
        expect(fetched).not.toHaveBeenCalled();
        expect(box().hidden).toBe(true);
    });

    it.each([undefined, '', 'nonsense'])('a page that does not know the public address (%s)', async (fallback) => {
        const fetched = answers(ON);
        new Function('window', 'location', 'fetch', SCRIPT)({LF_GALLERY_FALLBACK_BASE: fallback}, new URL(PAGE), fetched);
        await new Promise((done) => setTimeout(done));
        expect(fetched).not.toHaveBeenCalled();
        expect(box().hidden).toBe(true);
    });
});

describe('the pages', () => {
    it.each(['en', 'it', 'fr', 'es'])('%s: the box is hidden, out of the search, right under the title, with its fixed address', (language) => {
        const page = read(`docs/user/installation.${language}.md`);
        const [title, opening] = page.split('\n\n');
        expect(title).toMatch(/^# [^\n]+$/);
        expect(opening).toBe('<div class="lf-cloud-offer" hidden data-search-exclude markdown>');
        const inside = page.slice(page.indexOf(opening), page.indexOf('</div>'));
        expect(inside.match(/\]\(([^)]+)\)/g)).toEqual(['](https://librefolio.eu/?da=guida)']);
    });

    it('the site loads the script, and leaves the box out of what is printed', () => {
        expect(read('mkdocs.yml')).toMatch(/^ {2}- javascripts\/cloud-offer\.js$/m);
        expect(read('docs/static/extra.css')).toMatch(/@media print \{\s*\.md-typeset \.lf-cloud-offer \{\s*display: none;/);
    });
});
