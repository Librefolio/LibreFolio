/**
 * The pages of the demo, one file for each address. A folder of a static host has no page of its own for an unknown address:
 * without its file, a page read again, or a link opened from a message, would find the «not found» of the guide.
 */
import {copyFileSync, mkdirSync, readdirSync} from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {APP_PAGE, fromApp} from './build.mjs';
import {open, shownPairs} from './pairs.mjs';

const ROUTES = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../src/routes');

/** What the demo has no page for: nobody signs in, or opens a link of an email, and the labs are for who writes the app. */
export const LEFT_OUT_PAGES = ['/button-lab', '/confirm-email-change', '/designer-lab', '/invite', '/reset-password', '/setup', '/verify-email'];

/** @typedef {Record<string, string>} Answers Each question's file, as `readRecording` gives them. */
const recorded = (/** @type {Answers} */ answers, /** @type {string} */ route) => Object.keys(answers).flatMap((key) => (key.startsWith(`GET ${route} `) ? [open(answers[key])] : []));

/** The pages whose address names a thing, from the recorded lists: what a list shows can be opened. @type {Record<string, (answers: Answers) => string[] | Promise<string[]>>} */
const NAMED = {
    '/assets/[id]': (answers) => recorded(answers, '/api/v1/assets/query').flatMap((all) => all.map((/** @type {{id: number}} */ {id}) => `/assets/${id}`)),
    '/brokers/[id]': (answers) => recorded(answers, '/api/v1/brokers').flatMap(({items}) => items.map((/** @type {{id: number}} */ {id}) => `/brokers/${id}`)),
    // The page turns a pair around by itself.
    '/fx/[pair]': (answers) => (shownPairs(answers)?.answer.items ?? []).flatMap(({base, quote}) => [`/fx/${base}-${quote}`, `/fx/${quote}-${base}`]),
    '/tools/[tool_code]': (answers) => recorded(answers, '/api/v1/tools/catalog').flatMap(({items}) => items.map((/** @type {{tool_code: string}} */ {tool_code}) => `/tools/${tool_code}`)),
    async '/settings/[...path]'() {
        /** @type {typeof import('../../src/lib/features/settings/settingsPaths')} */
        const {SETTINGS_ROOT, SETTINGS_GROUP_PATHS, SETTINGS_TAB_PATHS} = await fromApp('features/settings/settingsPaths.ts');
        return [SETTINGS_ROOT, ...Object.values(SETTINGS_GROUP_PATHS), ...Object.values(SETTINGS_TAB_PATHS)];
    },
};

/** The routes of the app, as `/assets/[id]`. */
export const appRoutes = (folder = ROUTES) =>
    readdirSync(folder, {recursive: true, encoding: 'utf8'})
        .filter((file) => path.basename(file) === '+page.svelte')
        .map(
            (file) =>
                `/${path
                    .dirname(file)
                    .split(path.sep)
                    .filter((part) => part !== '.' && !/^\(.*\)$/.test(part))
                    .join('/')}`,
        )
        .sort();

/**
 * The addresses of the demo's pages, as the app writes them. Throws for a route nobody said anything about.
 * @param {Answers} answers
 * @param {string[]} [routes]
 */
export async function demoPages(answers, routes = appRoutes()) {
    const pages = [];
    for (const route of routes.filter((one) => !LEFT_OUT_PAGES.includes(one))) {
        if (!route.includes('[')) pages.push(route);
        else if (Object.hasOwn(NAMED, route)) pages.push(...(await NAMED[route](answers)));
        else throw new Error(`${route}: a page of the app the demo does not know. Say in scripts/demo/pages.mjs which addresses it has`);
    }
    return [...new Set(pages)];
}

/**
 * Writes each page twice: a host finds `/assets/3` in `assets/3.html`, and `/assets/3/` in `assets/3/index.html`.
 * @param {string} site
 * @param {string[]} pages
 */
export function writePages(site, pages) {
    const page = path.join(site, APP_PAGE);
    for (const address of pages) {
        const folder = path.join(site, address);
        mkdirSync(folder, {recursive: true});
        copyFileSync(page, path.join(folder, 'index.html'));
        if (address !== '/') copyFileSync(page, `${folder}.html`);
    }
}
