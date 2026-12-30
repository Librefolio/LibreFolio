/**
 * The demo's build (`scripts/demo/`): the switch, the guard that keeps the demo out of any other build, and the pages. The
 * guard is tried on a planted trace: today no page imports the demo, so a guard that saw nothing would pass unnoticed.
 */
import {existsSync, mkdtempSync, readdirSync, readFileSync, rmSync, writeFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {afterEach, beforeEach, describe, expect, it} from 'vitest';
import {bundleBoot, DEMO_PREFIX, demoPage, DEMO_SCRIPTS, manifestScript, prepareDemoSite} from '../../../../scripts/demo/build.mjs';
import {DEMO_MARKERS, demoEnabled, demoPlugin, demoTraces, STOOD_IN} from '../../../../scripts/demo/vite-plugin.mjs';

const FRONTEND = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../../..');
const APP_PAGE = readFileSync(path.join(FRONTEND, 'src/app.html'), 'utf8');

type Bundle = Record<string, unknown>;
const chunk = (code: string, modules: Record<string, {renderedLength: number}> = {}) => ({type: 'chunk', code, modules});
/** Rollup's call: `this.error` ends the build. */
function generate(enabled: boolean, bundle: Bundle, plugin = demoPlugin({enabled})) {
    const {generateBundle} = plugin;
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
        expect(() => generate(true, bundle)).not.toThrow(trace);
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

describe("the app's code in the demo", () => {
    const APP = path.join(FRONTEND, 'src/routes/+page.svelte');
    const STANDIN = path.join(FRONTEND, 'src/lib/features/demo/standin/navigation.ts');
    const {resolveId, transform} = demoPlugin({enabled: true}) as unknown as Record<'resolveId' | 'transform', {handler: (...asked: string[]) => unknown}>;
    const off = demoPlugin({enabled: false}) as unknown as typeof demoPlugin & {resolveId: typeof resolveId; transform: typeof transform};
    const runtime = path.join(FRONTEND, 'node_modules/@sveltejs/kit/src/runtime/app');

    it.each([...Object.entries(STOOD_IN), [`${runtime}/navigation`, 'navigation.ts'], [`${runtime}/stores.js`, 'stores.ts'], [`${runtime}/state/index.js`, 'state.ts']])('asks %s of the stand-in, and only it does', (name, file) => {
        const stood = resolveId.handler(name, `${APP}?svelte&type=script`) as string;
        expect(path.basename(stood)).toBe(file);
        expect(existsSync(stood)).toBe(true);
        for (const importer of [STANDIN, path.join(FRONTEND, 'node_modules/x/index.js')]) expect(resolveId.handler(name, importer), importer).toBeNull();
        expect(off.resolveId.handler(name, APP)).toBeNull();
    });

    it('asks anything else where it is', () => {
        for (const name of ['$app/environment', '$lib/features/x', 'svelte']) expect(resolveId.handler(name, APP)).toBeNull();
    });

    it("reads the demo's `location`, and leaves a name of its own", async () => {
        const read = async (code: string, id = APP) => ((await transform.handler(code, id)) as {code: string} | null)?.code;
        expect(await read('window.location.assign(location.href)')).toContain('__lfDemoLocation.assign(__lfDemoLocation.href)');
        for (const own of ['(location) => location.name', 'asset.location', 'const {location} = asset;\nuse(location)']) expect(await read(own)).not.toContain('__lfDemoLocation');
        for (const id of [`${APP}?svelte&type=style`, STANDIN, path.join(FRONTEND, 'node_modules/x/index.js')]) expect(await read('location.href', id), id).toBeUndefined();
        expect(await off.transform.handler('location.href', APP)).toBeNull();
    });
});

describe('a stand-in nobody asks for ends the build: the app would meet the real one, and its addresses would leave the folder', () => {
    const APP = path.join(FRONTEND, 'src/routes/+page.svelte');
    const ALL = [...Object.keys(STOOD_IN), 'location'];
    async function built(asked: string[], ssr: unknown = false) {
        const plugin = demoPlugin({enabled: true});
        const {configResolved, resolveId, transform} = plugin as unknown as {configResolved: (config: object) => void; resolveId: {handler: (name: string, importer: string) => unknown}; transform: {handler: (code: string, id: string) => Promise<unknown>}};
        configResolved({build: {ssr}});
        for (const name of asked) await (name === 'location' ? transform.handler('go(location.href)', APP) : resolveId.handler(name, APP));
        return () => generate(true, {}, plugin);
    }

    it.each(ALL)('%s', async (name) => {
        const others = ALL.filter((one) => one !== name);
        const build = await built(others);
        expect(build).toThrow(name);
        for (const one of others.filter((other) => !name.includes(other))) expect(build, one).not.toThrow(one);
    });

    it('with all of them asked for the demo is built, and the half that runs on a server is not judged', async () => {
        expect(await built(ALL)).not.toThrow();
        expect(await built([], true)).not.toThrow();
    });

    it("a `location` that is the app's own name is not one", async () => {
        const plugin = demoPlugin({enabled: true}) as unknown as {transform: {handler: (code: string, id: string) => Promise<unknown>}};
        await plugin.transform.handler('use(asset.location)', APP);
        expect(() => generate(true, {}, plugin as unknown as ReturnType<typeof demoPlugin>)).toThrow('location');
    });
});

describe('the pages of the demo', () => {
    it("start with the recording and the demo's script, before any other", async () => {
        const page = await demoPage(APP_PAGE, 'app.html');
        expect(page.match(/<script\b[^>]*>/g)?.slice(0, 2)).toEqual([`<script src="${DEMO_PREFIX}/demo/manifest.js">`, `<script src="${DEMO_PREFIX}/demo/boot.js">`]);
        expect(page.split(DEMO_SCRIPTS)).toHaveLength(2);
    });

    it("are not for who searches, do not offer to install the app, and are otherwise the app's", async () => {
        expect(APP_PAGE).toContain('rel="manifest"');
        const page = await demoPage(APP_PAGE, 'app.html');
        expect(page).not.toContain('rel="manifest"');
        const lines = (html: string) => html.split('\n');
        const asWritten = page.replace(`<meta name="robots" content="noindex" />\n${DEMO_SCRIPTS}\n`, '').replaceAll(`="${DEMO_PREFIX}/`, '="/');
        expect(lines(asWritten)).toEqual(lines(APP_PAGE).filter((line) => !line.includes('rel="manifest"')));
    });

    it("ask nothing outside the demo's folder", async () => {
        const asked = [...(await demoPage(APP_PAGE, 'app.html')).matchAll(/\s(?:href|src)="(\/[^"]*)"/g)].map(([, address]) => address);
        expect(asked.length).toBeGreaterThan(3);
        expect(asked.filter((address) => !address.startsWith(`${DEMO_PREFIX}/`))).toEqual([]);
    });

    it('are refused when the place of the scripts is not there, or is there twice', async () => {
        await expect(demoPage('<html></html>', '200.html')).rejects.toThrow('200.html');
        await expect(demoPage(APP_PAGE + APP_PAGE, '200.html')).rejects.toThrow('200.html');
    });

    it('are refused when there is no link to take away: it would be written in another way, and still be there', async () => {
        await expect(demoPage(APP_PAGE.replace('rel="manifest"', 'rel=manifest'), '200.html')).rejects.toThrow('rel="manifest"');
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

    it('has the script and the page for every address, and neither the service worker, the install file nor the one for who searches', async () => {
        const CSS = "@font-face {src: url('/fonts/a.woff2')} b {background: url(data:image/png;base64,xx)}";
        for (const [name, text] of Object.entries({'200.html': APP_PAGE, 'index.html': APP_PAGE, 'sw.js': '//', 'manifest.json': '{}', 'robots.txt': '', 'logo.png': 'x', 'faces.css': CSS})) writeFileSync(path.join(folder, name), text);
        await prepareDemoSite(folder);
        const has = (name: string) => existsSync(path.join(folder, name));
        expect(['sw.js', 'manifest.json', 'robots.txt', 'index.html', 'logo.png', 'demo/boot.js'].map(has)).toEqual([false, false, false, false, true, true]);
        expect(readFileSync(path.join(folder, '200.html'), 'utf8')).toContain(DEMO_SCRIPTS);
        expect(readFileSync(path.join(folder, 'faces.css'), 'utf8')).toBe(CSS.replace("'/fonts", `'${DEMO_PREFIX}/fonts`));
    });

    it('is refused when no style asks a file of the site: the addresses would be written in another way', async () => {
        for (const [name, text] of Object.entries({'200.html': APP_PAGE, 'faces.css': '@import "/fonts/a.css";'})) writeFileSync(path.join(folder, name), text);
        await expect(prepareDemoSite(folder)).rejects.toThrow('url(');
    });

    it('is refused where there is no app', async () => {
        await expect(prepareDemoSite(folder)).rejects.toThrow('no page of the app');
    });
});
