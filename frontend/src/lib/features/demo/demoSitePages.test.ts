/** The pages of the demo (`scripts/demo/pages.mjs`), and the server that gives them as GitHub Pages does (`site.mjs`). */
import {existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import path from 'node:path';
import {gzipSync} from 'node:zlib';
import {afterEach, beforeEach, describe, expect, it} from 'vitest';
import {DEMO_PREFIX} from '../../../../scripts/demo/build.mjs';
import {appRoutes, demoPages, LEFT_OUT_PAGES, writePages} from '../../../../scripts/demo/pages.mjs';
import {serveSite} from '../../../../scripts/demo/site.mjs';

let folder: string;
beforeEach(() => (folder = mkdtempSync(path.join(tmpdir(), 'lf-pages-'))));
afterEach(() => rmSync(folder, {recursive: true, force: true}));

let files = 0;
function recorded(answer: unknown): string {
    const file = path.join(folder, `answer-${(files += 1)}.json.gz`);
    writeFileSync(file, gzipSync(JSON.stringify(answer)));
    return file;
}

describe('the pages of the demo', () => {
    it('are the fixed ones, and one for each thing the lists show', async () => {
        const pages = await demoPages({
            'GET /api/v1/assets/query [[],null]': recorded([{id: 3}, {id: 14}]),
            'GET /api/v1/brokers [["include_inaccessible=true"],null]': recorded({items: [{id: 7}]}),
            'GET /api/v1/brokers [[],null]': recorded({items: [{id: 7}]}),
            // The last one is between currencies the demo never shows.
            'GET /api/v1/fx/providers/routes [[],null]': recorded({
                items: [
                    {base: 'EUR', quote: 'USD'},
                    {base: 'JPY', quote: 'KRW'},
                ],
            }),
            'GET /api/v1/tools/catalog [[],null]': recorded({items: [{tool_code: 'pac_allocator'}]}),
        });
        expect(pages.filter((page) => /^\/(assets|brokers|fx|tools)\//.test(page)).sort()).toEqual(['/assets/14', '/assets/3', '/brokers/7', '/fx/EUR-USD', '/fx/USD-EUR', '/tools/pac_allocator']);
        for (const page of ['/', '/dashboard', '/welcome', '/settings', '/settings/profile', '/settings/admin', '/settings/admin/backup']) expect(pages).toContain(page);
        expect(pages.filter((page) => LEFT_OUT_PAGES.includes(page))).toEqual([]);
        expect(new Set(pages).size).toBe(pages.length);
    });

    it('left out by name are pages the app still has', () => {
        expect(LEFT_OUT_PAGES.filter((page) => !appRoutes().includes(page))).toEqual([]);
    });

    it('a page whose addresses nobody told stops the site', async () => {
        await expect(demoPages({}, ['/dashboard', '/reports/[id]'])).rejects.toThrow('/reports/[id]');
    });
});

describe('the host', () => {
    const PAGE = '<p>the app</p>';
    let host: Awaited<ReturnType<typeof serveSite>>;
    const ask = async (address: string) => {
        const answer = await fetch(host.origin + address, {redirect: 'manual'});
        return {status: answer.status, text: await answer.text(), to: answer.headers.get('location')};
    };
    beforeEach(async () => {
        writeFileSync(path.join(folder, '200.html'), PAGE);
        writePages(folder, ['/', '/assets', '/assets/3']);
        mkdirSync(path.join(folder, 'demo'));
        writeFileSync(path.join(folder, 'demo/links.json'), '{}');
        host = await serveSite(folder);
    });
    afterEach(() => host.close());

    it('has one file for each address, with the «/» at its end and without', () => {
        for (const file of ['index.html', 'assets.html', 'assets/index.html', 'assets/3.html', 'assets/3/index.html']) expect(readFileSync(path.join(folder, file), 'utf8'), file).toBe(PAGE);
        expect(existsSync(path.join(folder, '.html'))).toBe(false);
    });

    it.each(['/', '/assets', '/assets/', '/assets/3?from=2026-01-01', '/assets/3/'])('gives the page at %s', async (address) => {
        expect(await ask(DEMO_PREFIX + address)).toMatchObject({status: 200, text: PAGE});
    });

    it("sends the demo's address to the one with «/», question included", async () => {
        expect(await ask(`${DEMO_PREFIX}?x=1`)).toMatchObject({status: 301, to: `${DEMO_PREFIX}/?x=1`});
        expect(host.address).toBe(`${host.origin}${DEMO_PREFIX}/`);
    });

    it.each([`${DEMO_PREFIX}/assets/4`, `${DEMO_PREFIX}/demo/`, `${DEMO_PREFIX}/..%2f..%2fetc/passwd`, '/assets', '/', '/api/v1/brokers'])('has nothing at %s', async (address) => {
        expect((await ask(address)).status).toBe(404);
    });

    it('has the guide beside the demo, and tells what was asked of the API', async () => {
        expect((await ask(`${path.posix.dirname(DEMO_PREFIX)}/it/user/`)).text).toContain('the-guide');
        expect((await ask(`${DEMO_PREFIX}/demo/links.json`)).text).toBe('{}');
        await ask('/api/v1/brokers');
        expect(host.apiCalls).toEqual(['GET /api/v1/brokers']);
    });
});
