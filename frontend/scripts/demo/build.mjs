/**
 * From the app's pages to the demo's: the first script goes in, what a demo must not leave in a visitor's browser goes out.
 *
 * `svelte.config.js` wraps the adapter with `demoAdapter` when `LF_DEMO=1` (`./dev.py front build --demo`).
 */
import {existsSync, mkdirSync, readFileSync, rmSync, writeFileSync} from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {build} from 'esbuild';

const FRONTEND = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');

const HEAD = '<meta charset="utf-8" />';
/** The recording's own file first: the script reads it. */
export const DEMO_SCRIPTS = '<script src="/demo/manifest.js"></script>\n<script src="/demo/boot.js"></script>';
const INSTALL_LINK = /[ \t]*<link\b[^>]*\brel="manifest"[^>]*>\n?/g;

/**
 * A page of the app as the demo serves it. Throws when the page is not the one it knows how to change.
 * @param {string} html
 * @param {string} name
 */
export function demoPage(html, name) {
    if (html.includes(DEMO_SCRIPTS)) throw new Error(`${name}: the demo's scripts are there already`);
    if (html.split(HEAD).length !== 2) throw new Error(`${name}: «${HEAD}», where the demo's scripts go, must be there once`);
    return html.replace(HEAD, `${HEAD}\n${DEMO_SCRIPTS}`).replaceAll(INSTALL_LINK, '');
}

/**
 * The demo's code, or a module of it, as one file.
 * @param {import('esbuild').BuildOptions} options
 */
export async function bundleDemo(options) {
    const {outputFiles} = await build({bundle: true, write: false, target: 'es2022', alias: {$lib: path.join(FRONTEND, 'src/lib')}, logLevel: 'warning', ...options});
    return /** @type {{text: string}[]} */ (outputFiles)[0].text;
}

export const bundleBoot = () => bundleDemo({entryPoints: [path.join(FRONTEND, 'src/lib/features/demo/demoBoot.ts')], format: 'iife', platform: 'browser', minify: true});

/** Written inside a <script>: «<» would close it early. */
export const manifestScript = (/** @type {unknown} */ manifest) => `globalThis.__LF_DEMO_MANIFEST__=${JSON.stringify(manifest).replaceAll('<', '\\u003c')};\n`;

/**
 * The app built in `folder`, turned into the demo. The recording (`demo/manifest.js`, `demo/answers/`) is added later.
 * @param {string} folder
 */
export async function prepareDemoSite(folder) {
    const pages = ['200.html', 'index.html'].filter((page) => existsSync(path.join(folder, page)));
    if (pages.length === 0) throw new Error(`${folder}: no page of the app`);
    for (const page of pages) {
        const file = path.join(folder, page);
        writeFileSync(file, demoPage(readFileSync(file, 'utf8'), page));
    }
    // The app's service worker, at the root of the site, would also answer for the pages beside the demo.
    for (const file of ['sw.js', 'manifest.json']) rmSync(path.join(folder, file), {force: true});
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
