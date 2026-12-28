#!/usr/bin/env node
/**
 * Builds the designer's workbench: a folder of sheets that open with a double click, with the app's own colours.
 *
 *     node scripts/visual_review/workbench/build.mjs --out <folder> [--proposals <proposals.json>]
 *
 * Or, to the visual-review work dir: `pipenv run python -m scripts.visual_review.build_workbench <name>`.
 *
 * Nothing is copied by hand: in round 5 the palette of the sheets was, and six sectors took the wrong name.
 *
 *   tokens.css             the app's, without the table of the Tailwind utilities
 *   colours.js             every role of tokens.css and every pair of the chart tables, by name; the contexts of
 *                          `frontend/src/__tests__/colourContexts.ts`, the ones the colour test judges; the proposals
 *   engine.js, workbench.css, distance-matrix.html    the files beside this one, as they are
 *
 * The TypeScript tables are loaded through the frontend's own Vite, as the AI Export probe does: the values are the
 * ones the app computes, shades and mixes included. It needs `frontend/node_modules` (`npm ci`).
 *
 * The names are Italian, for the designer: `names.it.json` gives them, and «=a.b.c» takes the app's own word from the
 * translation catalogue. A context or a colour with no name stops the build: a raw key on a sheet is a colour nobody
 * recognises.
 *
 * A proposal is a set of values to judge beside the ones in use, a JSON list outside the repository:
 *
 *     [{"title": "Un oro più caldo", "colours": {"cat-crypto": {"light": "#7a5a00"}, "Energy": {"dark": "#ffd34d"}}}]
 *
 * Each colour is named by its key on the sheets (the matrix shows it over a name). A colour drawn from another one does
 * not follow it: a proposal for `cat-stock` leaves «broker line 1» as it is, unless it names that one too.
 */
import {cpSync, mkdirSync, readFileSync, realpathSync, writeFileSync} from 'node:fs';
import {createRequire} from 'node:module';
import {basename, dirname, join, relative, resolve, sep} from 'node:path';
import {fileURLToPath, pathToFileURL} from 'node:url';
import {parseArgs} from 'node:util';

import buildCatalogue from '../../../frontend/scripts/i18n-catalog-build.mjs';
import {FRONTEND_DIR, readTokens, resolveColour, SRC_DIR, toHex, TOKENS_CSS} from '../../../frontend/scripts/theme/theme-roles.mjs';

const HERE = dirname(fileURLToPath(import.meta.url));
const REPO = resolve(HERE, '..', '..', '..');
const COPIED = ['engine.js', 'workbench.css', 'distance-matrix.html'];
const THEMES = /** @type {const} */ (['light', 'dark']);

/** @typedef {{light: string, dark: string}} Pair */

/** A refusal the person can act on: printed alone, without a stack. */
class Refusal extends Error {}

/** `#RRGGBB`, or `#RRGGBBAA` for a translucent colour. */
function hexOf(/** @type {{r: number, g: number, b: number, alpha: number}} */ colour) {
    const alpha =
        colour.alpha < 1
            ? Math.round(colour.alpha * 255)
                  .toString(16)
                  .padStart(2, '0')
            : '';
    return (toHex(colour) + alpha).toUpperCase();
}

/** Every role of tokens.css, without its prefix. */
function readRoles() {
    const tokens = readTokens();
    const names = new Set([...tokens.light.keys(), ...tokens.derived.keys(), ...tokens.dark.keys()]);
    return Object.fromEntries([...names].map((role) => [role.replace('--lf-', ''), Object.fromEntries(THEMES.map((theme) => [theme, hexOf(resolveColour(tokens, `var(${role})`, theme))]))]));
}

/** The modules of the app that hold colours, evaluated as the app does. */
async function loadModules() {
    const require = createRequire(join(FRONTEND_DIR, 'package.json'));
    const {createServer} = await import(pathToFileURL(require.resolve('vite')).href);
    const vite = await createServer({
        root: FRONTEND_DIR,
        configFile: false,
        appType: 'custom',
        logLevel: 'silent',
        server: {middlewareMode: true, hmr: false, ws: false},
        optimizeDeps: {noDiscovery: true},
        resolve: {alias: {$lib: join(SRC_DIR, 'lib')}},
    });
    try {
        const load = (/** @type {string} */ path) => vite.ssrLoadModule(path);
        return {contexts: (await load('/src/__tests__/colourContexts.ts')).CONTEXTS, chartTheme: await load('/src/lib/theme/chartTheme.ts'), chartPalettes: await load('/src/lib/theme/chartPalettes.ts')};
    } finally {
        await vite.close();
    }
}

/** The `{light, dark}` pairs a module exports, each by its name in the code: `PAC_EXPOSURE_COLORS.ideal`. */
function pairsOf(/** @type {Record<string, unknown>} */ module) {
    /** @type {Record<string, {light: string | string[], dark: string | string[]}>} */
    const pairs = {};
    const visit = (/** @type {string} */ name, /** @type {any} */ value) => {
        if (!value || typeof value !== 'object' || Array.isArray(value)) return;
        if ('light' in value && 'dark' in value) pairs[name] = {light: upper(value.light), dark: upper(value.dark)};
        else for (const key of Object.keys(value)) visit(`${name}.${key}`, value[key]);
    };
    for (const [name, value] of Object.entries(module)) visit(name, value);
    return pairs;
}

/** Hex values in capitals, as a sheet shows them; any other notation as it is. */
const upper = (/** @type {any} */ value) => (Array.isArray(value) ? value.map(upper) : typeof value === 'string' && value.startsWith('#') ? value.toUpperCase() : value);

/** The names a sheet shows, from `names.it.json` and the Italian catalogue. */
function namer() {
    buildCatalogue();
    const names = JSON.parse(readFileSync(join(HERE, 'names.it.json'), 'utf8'));
    const catalogue = JSON.parse(readFileSync(join(SRC_DIR, 'lib', 'i18n', 'it.json'), 'utf8'));

    const word = (/** @type {string} */ text) => {
        if (!text.startsWith('=')) return text;
        const found = text
            .slice(1)
            .split('.')
            .reduce((node, key) => node?.[key], catalogue);
        if (typeof found !== 'string') throw new Refusal(`names.it.json: the Italian catalogue has no «${text.slice(1)}»`);
        return found;
    };

    /** The name of a colour in a context: the context's own word first (a lot «Aperto» is drawn in the success's colour). */
    const nameOf = (/** @type {string} */ context, /** @type {string} */ key) => {
        const {members = {}, catalogue: branch} = names.contexts[context];
        const own = members[key] ?? (branch && catalogue[branch]?.[key.replaceAll(' ', '')]) ?? names.members[key];
        if (own) return {name: word(own), number: ''};
        const numbered = /^(.*) (\d+)$/.exec(key);
        const base = numbered && names.members[numbered[1]];
        if (!base) throw new Refusal(`no Italian name for «${key}» of the context «${context}»: add it to scripts/visual_review/workbench/names.it.json`);
        return {name: word(base), number: ` ${/** @type {RegExpExecArray} */ (numbered)[2]}`};
    };

    return {
        context(/** @type {string} */ id) {
            const entry = names.contexts[id];
            if (!entry) throw new Refusal(`no Italian title for the context «${id}»: add it to scripts/visual_review/workbench/names.it.json`);
            return {title: entry.title, where: entry.where};
        },
        members(/** @type {string} */ id, /** @type {string[]} */ keys) {
            const named = keys.map((key) => nameOf(id, key));
            const shorts = shortNames(named.map(({name}) => name));
            return named.map(({name, number}, index) => ({name: name + number, short: shorts[index] + number}));
        },
    };
}

/** What fits on the wheel: nine letters, a few more where two names start alike. */
function shortNames(/** @type {string[]} */ names) {
    const cut = (/** @type {string} */ name, /** @type {number} */ length) => (name.length <= length + 1 ? name : `${name.slice(0, length).trimEnd()}.`);
    return names.map((name) => {
        let length = 8;
        while (names.some((other) => other !== name && cut(other, length) === cut(name, length))) length += 1;
        return cut(name, length);
    });
}

/** The proposals of a file, checked: a wrong name would change nothing on the sheets, in silence. */
function readProposals(/** @type {string | undefined} */ path, /** @type {{members: {key: string}[]}[]} */ contexts) {
    if (!path) return [];
    const known = new Set(contexts.flatMap(({members}) => members.map(({key}) => key)));
    const list = JSON.parse(readFileSync(path, 'utf8'));
    if (!Array.isArray(list)) throw new Refusal(`${path}: a list of proposals is expected, [{"title": …, "colours": {…}}]`);
    return list.map(({title, colours}, index) => {
        if (!title || !colours) throw new Refusal(`${path}: proposal ${index + 1} needs a "title" and its "colours"`);
        const checked = Object.entries(colours).map(([key, pair]) => {
            if (!known.has(key)) throw new Refusal(`${path}: «${title}» names «${key}», which no context has. The names: ${[...known].join(', ')}`);
            const values = THEMES.filter((theme) => pair[theme] !== undefined).map((theme) => {
                if (!/^#([0-9a-f]{3}|[0-9a-f]{6})$/i.test(pair[theme])) throw new Refusal(`${path}: «${title}», «${key}» ${theme}: «${pair[theme]}» is not #RRGGBB`);
                return [theme, (pair[theme].length === 4 ? pair[theme].replace(/[^#]/g, '$&$&') : pair[theme]).toUpperCase()];
            });
            if (values.length === 0) throw new Refusal(`${path}: «${title}», «${key}»: neither a "light" nor a "dark" value`);
            return [key, Object.fromEntries(values)];
        });
        return {title, colours: Object.fromEntries(checked)};
    });
}

/** Everything a sheet reads: what `colours.js` holds. */
export async function readColours(/** @type {string} */ name, /** @type {string | undefined} */ proposals) {
    const {contexts, chartTheme, chartPalettes} = await loadModules();
    const names = namer();
    const drawn = contexts.map((/** @type {any} */ context) => {
        const light = context.members(false);
        const dark = context.members(true);
        const shown = names.members(
            context.id,
            light.map((/** @type {[string, string]} */ [key]) => key),
        );
        return {
            id: context.id,
            ...names.context(context.id),
            reach: context.reach,
            members: light.map((/** @type {[string, string]} */ [key, colour], /** @type {number} */ index) => ({key, ...shown[index], light: upper(colour), dark: upper(dark[index][1])})),
            accepted: (context.exceptions ?? []).map((/** @type {any} */ {theme, pair, measured}) => ({theme, pair, measured})),
        };
    });
    return {name, roles: readRoles(), tables: {...pairsOf(chartPalettes), ...pairsOf(chartTheme)}, contexts: drawn, proposals: readProposals(proposals, drawn)};
}

/** tokens.css without `@theme inline`, which only Tailwind reads. */
function plainTokens() {
    const css = readFileSync(TOKENS_CSS, 'utf8');
    const plain = css.replace(/^@theme inline \{[^}]*\}\n?/m, '');
    if (plain === css) throw new Refusal('tokens.css: no «@theme inline» table to leave out');
    return plain;
}

/** The real path of a folder that may not exist yet. */
function realPath(/** @type {string} */ path) {
    try {
        return realpathSync(path);
    } catch {
        return dirname(path) === path ? path : join(realPath(dirname(path)), basename(path));
    }
}

async function build(/** @type {string} */ out, /** @type {string | undefined} */ proposals) {
    const folder = realPath(resolve(out));
    const fromRepo = relative(realPath(REPO), folder);
    if (fromRepo === '' || !(fromRepo === '..' || fromRepo.startsWith(`..${sep}`))) throw new Refusal(`${folder} is inside the repository: choose a folder outside it`);
    const colours = await readColours(basename(folder), proposals);
    mkdirSync(folder, {recursive: true});
    writeFileSync(join(folder, 'tokens.css'), plainTokens());
    writeFileSync(join(folder, 'colours.js'), `// Written by scripts/visual_review/workbench/build.mjs from the app's own files: do not edit, build again.\nwindow.LF_COLOURS = ${JSON.stringify(colours, null, 2)};\n`);
    for (const name of COPIED) cpSync(join(HERE, name), join(folder, name));
    return {folder, colours};
}

if (process.argv[1] && realPath(resolve(process.argv[1])) === realPath(fileURLToPath(import.meta.url))) {
    try {
        const {values} = parseArgs({options: {out: {type: 'string'}, proposals: {type: 'string'}}});
        if (!values.out) throw new Refusal('usage: node scripts/visual_review/workbench/build.mjs --out <folder> [--proposals <proposals.json>]');
        const {folder, colours} = await build(values.out, values.proposals);
        console.log(`✅ ${colours.contexts.length} contexts, ${Object.keys(colours.roles).length} roles, ${colours.proposals.length} proposals\n👉 Open ${join(folder, 'distance-matrix.html')}`);
    } catch (error) {
        console.error(error instanceof Refusal ? `❌ ${error.message}` : error);
        process.exitCode = 1;
    }
}
