/**
 * The static demo's build switch, and the guard that keeps the demo out of every other build.
 *
 * `LF_DEMO=1` (set by `./dev.py front build --demo`) turns `__LF_DEMO__` on. In a build without it, an
 * `if (__LF_DEMO__)` branch is dropped by Rollup, and this plugin fails the build when a module of
 * `src/lib/features/demo/`, or a word only its code holds, is in what was written.
 */
import {filesWithMarker} from '../designer-lab/vite-plugin.mjs';

const DEMO_MODULES = '/src/lib/features/demo/';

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
    return {
        name: 'lf-static-demo',
        generateBundle(_options, bundle) {
            if (enabled) return;
            const traces = demoTraces(bundle);
            if (traces.length > 0) this.error(`The static demo reached a build without it: ${traces.join(', ')}. Every import of $lib/features/demo must sit inside an \`if (__LF_DEMO__)\` branch.`);
        },
    };
}
