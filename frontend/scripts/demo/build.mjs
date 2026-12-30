/**
 * From the app's pages to the demo's: the first script goes in, what a demo must not leave in a visitor's browser goes out.
 *
 * `svelte.config.js` wraps the adapter with `demoAdapter` when `LF_DEMO=1` (`./dev.py front build --demo`).
 */
import {existsSync, mkdirSync, readdirSync, readFileSync, rmSync, writeFileSync} from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';

const FRONTEND = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');

/** The folder of the guide's site the demo lives in. Written here alone: the app's side is `demoAddress.ts`, and `scripts/pages_site.py` publishes it there. */
export const DEMO_PREFIX = '/LibreFolio/demo';

const HEAD = '<meta charset="utf-8" />';
/** The recording's own file first: the script reads it. */
export const DEMO_SCRIPTS = `<script src="${DEMO_PREFIX}/demo/manifest.js"></script>\n<script src="${DEMO_PREFIX}/demo/boot.js"></script>`;
/** Dozens of pages with one content: whoever searches must find the guide's page about the demo. */
const NOT_SEARCHED = '<meta name="robots" content="noindex" />';
/** The page SvelteKit makes for any address. */
export const APP_PAGE = '200.html';
const INSTALL_LINK = /[ \t]*<link\b[^>]*\brel="manifest"[^>]*>\n?/g;

/**
 * A page of the app as the demo serves it: the browser reads its addresses before any script, so they are moved here. Throws
 * when the page is not the one it knows how to change.
 * @param {string} html
 * @param {string} name
 */
export async function demoPage(html, name) {
    if (html.includes(DEMO_SCRIPTS)) throw new Error(`${name}: the demo's scripts are there already`);
    if (html.split(HEAD).length !== 2) throw new Error(`${name}: «${HEAD}», where the demo's scripts go, must be there once`);
    if (html.search(INSTALL_LINK) === -1) throw new Error(`${name}: no <link rel="manifest"> to take away: gone from the app, or written in another way`);
    const {markupOnSite} = await addresses();
    return markupOnSite(html.replace(HEAD, `${HEAD}\n${NOT_SEARCHED}\n${DEMO_SCRIPTS}`).replaceAll(INSTALL_LINK, ''));
}

/**
 * The demo's code, or a module of it, as one file.
 * @param {import('esbuild').BuildOptions} options
 */
export async function bundleDemo(options) {
    // Asked for here: the tests of the browser's side read the folder above where esbuild does not start.
    const {build} = await import('esbuild');
    const {outputFiles} = await build({bundle: true, write: false, target: 'es2022', alias: {$lib: path.join(FRONTEND, 'src/lib')}, define: {__LF_DEMO_PREFIX__: JSON.stringify(DEMO_PREFIX)}, logLevel: 'warning', ...options});
    return /** @type {{text: string}[]} */ (outputFiles)[0].text;
}

/**
 * A module of the app that needs no browser, for the scripts that make the demo.
 * @param {string} file From `src/lib/`.
 */
export const fromApp = async (file) => import(`data:text/javascript;base64,${Buffer.from(await bundleDemo({entryPoints: [path.join(FRONTEND, 'src/lib', file)], format: 'esm', platform: 'node'})).toString('base64')}`);
/** @returns {Promise<typeof import('../../src/lib/features/demo/demoAddress')>} */
const addresses = () => fromApp('features/demo/demoAddress.ts');

export const bundleBoot = () => bundleDemo({entryPoints: [path.join(FRONTEND, 'src/lib/features/demo/demoBoot.ts')], format: 'iife', platform: 'browser', minify: true});

/** Written inside a <script>: «<» would close it early. */
export const manifestScript = (/** @type {unknown} */ manifest) => `globalThis.__LF_DEMO_MANIFEST__=${JSON.stringify(manifest).replaceAll('<', '\\u003c')};\n`;

/**
 * The app built in `folder`, turned into the demo. The recording (`demo/manifest.js`, `demo/answers/`) is added later.
 * @param {string} folder
 */
export async function prepareDemoSite(folder) {
    const page = path.join(folder, APP_PAGE);
    if (!existsSync(page)) throw new Error(`${folder}: no page of the app`);
    writeFileSync(page, await demoPage(readFileSync(page, 'utf8'), APP_PAGE));
    const {onSite} = await addresses();
    let moved = 0;
    for (const name of readdirSync(folder).filter((one) => one.endsWith('.css'))) {
        const file = path.join(folder, name);
        writeFileSync(
            file,
            readFileSync(file, 'utf8').replaceAll(/(url\(\s*["']?)(\/[^"')]*)/g, (_all, before, address) => {
                moved += 1;
                return before + onSite(address);
            }),
        );
    }
    if (moved === 0) throw new Error(`${folder}: no style asks a file with url(/…): none does any more, or they are written in another way`);
    // `index.html` is made for the root alone: every page of the site is a copy of the other one (`pages.mjs`). A browser asks for
    // `robots.txt` at the root of a site only. The app's service worker would also answer for the guide.
    for (const file of ['index.html', 'robots.txt', 'sw.js', 'manifest.json']) rmSync(path.join(folder, file), {force: true});
    mkdirSync(path.join(folder, 'demo'), {recursive: true});
    writeFileSync(path.join(folder, 'demo/boot.js'), await bundleBoot());
}

/**
 * The adapter, followed by the change of its output.
 * @param {import('@sveltejs/kit').Adapter} adapter
 * @param {string} folder
 * @returns {import('@sveltejs/kit').Adapter}
 */
export const demoAdapter = (adapter, folder) => ({
    ...adapter,
    name: `${adapter.name} (static demo)`,
    async adapt(builder) {
        await adapter.adapt(builder);
        await prepareDemoSite(path.join(FRONTEND, folder));
    },
});
