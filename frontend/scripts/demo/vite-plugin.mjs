/**
 * The static demo's build switch, and the guard that keeps the demo out of every other build.
 *
 * `LF_DEMO=1` (set by `./dev.py front build --demo`) turns `__LF_DEMO__` on. In a build without it, an
 * `if (__LF_DEMO__)` branch is dropped by Rollup, and this plugin fails the build when a module of
 * `src/lib/features/demo/`, or a word only its code holds, is in what was written.
 *
 * With it, the app's own code meets the demo's stand-ins where SvelteKit and `location` would tell it the addresses of the
 * site (`demoAddress.ts`). The packages keep the real ones: SvelteKit's router works with the site as it is. A stand-in that
 * nothing asks for ends the build: the app, or SvelteKit, writes that name in another way, and would get the real one.
 */
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {transform} from 'esbuild';
import {DEMO_PREFIX} from './build.mjs';
import {filesWithMarker} from '../designer-lab/vite-plugin.mjs';

const DEMO_MODULES = '/src/lib/features/demo/';
const SOURCES = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../src');
const STANDINS = path.join(SOURCES, 'lib/features/demo/standin');
/** What the app imports, and the file it gets instead. */
export const STOOD_IN = {'$app/navigation': 'navigation.ts', '$app/stores': 'stores.ts', '$app/state': 'state.ts', '@sveltejs/kit': 'kit.ts'};
const isIn = (/** @type {string} */ folder, /** @type {string} */ file) => file.startsWith(folder + path.sep);
/** The app's code: not a package, not the stand-ins, which need the real modules. */
const isApp = (/** @type {string | undefined} */ file) => file !== undefined && isIn(SOURCES, path.normalize(file)) && !isIn(STANDINS, path.normalize(file));
const PLACE = Object.fromEntries(['location', 'window.location', 'globalThis.location', 'document.location'].map((name) => [name, '__lfDemoLocation']));

/**
 * Words only the demo's code holds. Never a translation key: the catalogue of the four languages is one for every build.
 * Never `demo_read_only` either: the app itself reads that refusal (`features/backup/backupApi.ts`), in every build.
 */
export const DEMO_MARKERS = ['__lfDemo', 'lf-demo-notice', '__LF_DEMO_MANIFEST__', 'demo_not_recorded'];

/** @param {Record<string, string | undefined>} [env] */
export const demoEnabled = (env = process.env) => env.LF_DEMO === '1';

/**
 * What of the demo is in a bundle, one line for each trace.
 * @param {Record<string, any>} bundle
 * @returns {string[]}
 */
export function demoTraces(bundle) {
    const modules = Object.entries(bundle).flatMap(([file, out]) =>
        Object.entries(/** @type {Record<string, {renderedLength: number}>} */ (out.modules ?? {}))
            .filter(([id, {renderedLength}]) => renderedLength > 0 && id.replaceAll('\\', '/').includes(DEMO_MODULES))
            .map(([id]) => `${id.replaceAll('\\', '/').split(DEMO_MODULES)[1]} in ${file}`),
    );
    return [...modules, ...DEMO_MARKERS.flatMap((marker) => filesWithMarker(bundle, marker).map((file) => `«${marker}» in ${file}`))];
}

/**
 * @param {{enabled: boolean}} options
 * @returns {import('vite').Plugin}
 */
export function demoPlugin({enabled}) {
    /** @type {Set<string>} */
    const used = new Set();
    let isForBrowser = true;
    return {
        name: 'lf-static-demo',
        configResolved(config) {
            // SvelteKit builds twice: the half for a server decides nothing of what a visitor gets.
            isForBrowser = !config.build.ssr;
        },
        config: () => (enabled ? {define: {__LF_DEMO_PREFIX__: JSON.stringify(DEMO_PREFIX)}} : {}),
        resolveId: {
            order: 'pre',
            handler(name, importer) {
                if (!enabled || !isApp(importer?.split('?')[0])) return null;
                // An alias may have turned the name into the file of SvelteKit already.
                const stood = Object.entries(STOOD_IN).find(([one]) => name === one || (one.startsWith('$app/') && new RegExp(`/runtime${one.replace('$', '/')}(?:/index)?(?:\\.js)?$`).test(name)));
                if (!stood) return null;
                used.add(stood[0]);
                return path.join(STANDINS, stood[1]);
            },
        },
        transform: {
            order: 'post',
            async handler(code, id) {
                // A name with a question is a part of a file, as its style, or a file as it is.
                if (!enabled || id.includes('?') || !isApp(id) || !/\.(?:ts|js|svelte)$/.test(id) || !/\blocation\b/.test(code)) return null;
                const {code: placed} = await transform(code, {loader: 'js', target: 'esnext', define: PLACE});
                if (placed.includes(PLACE.location)) used.add('location');
                return {code: placed, map: null};
            },
        },
        generateBundle(_options, bundle) {
            if (enabled) {
                const unused = [...Object.keys(STOOD_IN), 'location'].filter((name) => !used.has(name));
                if (isForBrowser && unused.length > 0) this.error(`The demo has a stand-in that nothing in the app asks for: ${unused.join(', ')}. Either the app no longer needs it, and it goes, or its name is written in another way, and the demo's addresses leave its folder.`);
                return;
            }
            const traces = demoTraces(bundle);
            if (traces.length > 0) this.error(`The static demo reached a build without it: ${traces.join(', ')}. Every import of $lib/features/demo must sit inside an \`if (__LF_DEMO__)\` branch.`);
        },
    };
}
