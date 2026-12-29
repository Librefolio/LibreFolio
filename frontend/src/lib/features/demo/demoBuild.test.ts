/**
 * The demo's build (`scripts/demo/`): the switch, the guard that keeps the demo out of any other build, and the pages. The
 * guard is tried on a planted trace: today no page imports the demo, so a guard that saw nothing would pass unnoticed.
 */
import {existsSync, mkdtempSync, readdirSync, readFileSync, rmSync, writeFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {afterEach, beforeEach, describe, expect, it} from 'vitest';
import {bundleBoot, demoPage, DEMO_SCRIPTS, manifestScript, prepareDemoSite} from '../../../../scripts/demo/build.mjs';
import {DEMO_MARKERS, demoEnabled, demoPlugin, demoTraces} from '../../../../scripts/demo/vite-plugin.mjs';

const FRONTEND = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../../..');
const APP_PAGE = readFileSync(path.join(FRONTEND, 'src/app.html'), 'utf8');

type Bundle = Record<string, unknown>;
const chunk = (code: string, modules: Record<string, {renderedLength: number}> = {}) => ({type: 'chunk', code, modules});
/** Rollup's call: `this.error` ends the build. */
function generate(enabled: boolean, bundle: Bundle) {
    const {generateBundle} = demoPlugin({enabled});
    const context = {
        error(message: string): never {
            throw new Error(message);
        },
    };
    (generateBundle as unknown as (this: typeof context, options: object, bundle: Bundle) => void).call(context, {}, bundle);
}

it('the switch is on only for LF_DEMO=1', () => {
    expect([undefined, '', '0', 'true', '1'].map((LF_DEMO) => demoEnabled({LF_DEMO}))).toEqual([false, false, false, false, true]);
});

describe('no trace of the demo in another build', () => {
    const BACKEND = {'/repo/frontend/src/lib/features/demo/demoBackend.ts': {renderedLength: 40}};

    it.each([
        ['a module of the demo', {'app.js': chunk('x', BACKEND)}, 'demoBackend.ts in app.js'],
        ['a module of the demo, on Windows', {'app.js': chunk('x', {'C:\\repo\\src\\lib\\features\\demo\\DemoBar.svelte': {renderedLength: 1}})}, 'DemoBar.svelte in app.js'],
        ...DEMO_MARKERS.map((marker): [string, Bundle, string] => [`the word ${marker}`, {'app.js': chunk(`a("${marker}")`)}, `«${marker}» in app.js`]),
        ['a word in a file that is not code', {'page.html': {type: 'asset', source: new TextEncoder().encode('__lfDemo')}}, 'page.html'],
    ])('%s ends the build', (_case, bundle, trace) => {
        expect(() => generate(false, bundle)).toThrow(trace);
        expect(() => generate(true, bundle)).not.toThrow();
    });

    it('a module that Rollup dropped, the other modules and the translations are no trace', () => {
        const bundle = {
            'app.js': chunk('{"demo":{"bar":"This is a demo"}}', {
                '/repo/frontend/src/lib/features/demo/demoBackend.ts': {renderedLength: 0},
                '/repo/frontend/src/lib/features/dashboard/x.ts': {renderedLength: 9},
            }),
        };
        expect(demoTraces(bundle)).toEqual([]);
        expect(() => generate(false, bundle)).not.toThrow();
    });

    it("every word looked for is in the demo's code", async () => {
        const code = await bundleBoot();
        for (const marker of DEMO_MARKERS) expect(code, marker).toContain(marker);
    });

    it("no word looked for is in the app's own code, which every build holds", () => {
        const src = path.join(FRONTEND, 'src');
        const own = readdirSync(src, {recursive: true, encoding: 'utf8'}).filter((file) => /\.(ts|js|svelte)$/.test(file) && !/\.test\.ts$/.test(file) && !file.replaceAll('\\', '/').startsWith('lib/features/demo/'));
        expect(own.length).toBeGreaterThan(1000);
        const held = own.flatMap((file) => {
            const code = readFileSync(path.join(src, file), 'utf8');
            return DEMO_MARKERS.filter((marker) => code.includes(marker)).map((marker) => `${marker} in ${file}`);
        });
        expect(held).toEqual([]);
    });
});

describe('the pages of the demo', () => {
    it("start with the recording and the demo's script, before any other", () => {
        const page = demoPage(APP_PAGE, 'app.html');
        expect(page.match(/<script\b[^>]*>/g)?.slice(0, 2)).toEqual(['<script src="/demo/manifest.js">', '<script src="/demo/boot.js">']);
        expect(page.split(DEMO_SCRIPTS)).toHaveLength(2);
    });

    it("do not offer to install the app, and are otherwise the app's", () => {
        expect(APP_PAGE).toContain('rel="manifest"');
        const page = demoPage(APP_PAGE, 'app.html');
        expect(page).not.toContain('rel="manifest"');
        const lines = (html: string) => html.split('\n');
        expect(lines(page.replace(`${DEMO_SCRIPTS}\n`, ''))).toEqual(lines(APP_PAGE).filter((line) => !line.includes('rel="manifest"')));
    });

    it('are refused when the place of the scripts is not there, or is there twice', () => {
        expect(() => demoPage('<html></html>', '200.html')).toThrow('200.html');
        expect(() => demoPage(APP_PAGE + APP_PAGE, '200.html')).toThrow('200.html');
    });

    it('the recording cannot close its own script', () => {
        const manifest = {recordedOn: '2027-02-11', answers: {'</script><script>alert(1)': 'a.json'}};
        const text = manifestScript(manifest);
        expect(text).not.toContain('</script>');
        const page: {__LF_DEMO_MANIFEST__?: unknown} = {};
        new Function('globalThis', text)(page);
        expect(page.__LF_DEMO_MANIFEST__).toEqual(manifest);
    });
});

describe('the site', () => {
    let folder: string;
    beforeEach(() => (folder = mkdtempSync(path.join(tmpdir(), 'lf-demo-'))));
    afterEach(() => rmSync(folder, {recursive: true, force: true}));

    it('has the script, and neither the service worker nor the install file', async () => {
        for (const [name, text] of Object.entries({'200.html': APP_PAGE, 'index.html': APP_PAGE, 'sw.js': '//', 'manifest.json': '{}', 'logo.png': 'x'})) writeFileSync(path.join(folder, name), text);
        await prepareDemoSite(folder);
        const has = (name: string) => existsSync(path.join(folder, name));
        expect(['sw.js', 'manifest.json', 'logo.png', 'demo/boot.js'].map(has)).toEqual([false, false, true, true]);
        for (const page of ['200.html', 'index.html']) expect(readFileSync(path.join(folder, page), 'utf8')).toContain(DEMO_SCRIPTS);
    });

    it('is refused where there is no app', async () => {
        await expect(prepareDemoSite(folder)).rejects.toThrow('no page of the app');
    });
});
