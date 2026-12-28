/**
 * The designer's workbench (`scripts/visual_review/workbench/`): the sheets she judges colours on, built from our files.
 *
 * In round 5 the same sheets carried a copy of the palette written by hand, and six sectors took the wrong name. So the
 * committed files hold no colour and no name of a category, and what the builder writes is compared here with its
 * source: tokens.css, the tables of `lib/theme/`, the contexts of `$test/colourContexts`, the Italian catalogue.
 *
 * The sheets open with a double click, from any folder: the built page is loaded here from its `file://` address, its
 * scripts running, as a browser does.
 *
 * Node env: the builder runs as the command does, in a process of its own; the page runs in a jsdom window.
 *
 * @module lib/theme/reviewWorkbench.test
 */
import {execFileSync, spawnSync} from 'node:child_process';
import {existsSync, mkdtempSync, readdirSync, readFileSync, rmSync, writeFileSync} from 'node:fs';
import {createRequire} from 'node:module';
import {tmpdir} from 'node:os';
import {join, resolve} from 'node:path';
import {pathToFileURL} from 'node:url';

import {afterAll, beforeAll, describe, expect, it} from 'vitest';

import {ciede2000, deltaE00, type Lab, labOf, SHARMA_PAIRS, SRGB_LAB} from '$test/colorDistance';
import {CONTEXTS, DISTINCT} from '$test/colourContexts';

import {contrastRatio, FRONTEND_DIR, parseTokens, readTokens, resolveColour, toHex} from '../../../scripts/theme/theme-roles.mjs';
import {CATEGORY_KEYS} from './chartCategories';
import {SIGNAL_DEFAULT_PALETTE} from './chartPalettes';
import {PAC_EXPOSURE_COLORS} from './chartTheme';

const REPO = resolve(FRONTEND_DIR, '..');
const WORKBENCH = join(REPO, 'scripts', 'visual_review', 'workbench');
const BUILDER = join(WORKBENCH, 'build.mjs');
const PAGE = 'distance-matrix.html';

type Theme = 'light' | 'dark';
type Pair = Record<Theme, string>;
const THEMES: readonly Theme[] = ['light', 'dark'];

interface BuiltMember extends Pair {
    key: string;
    name: string;
    short: string;
}
interface BuiltContext {
    id: string;
    title: string;
    reach?: number;
    members: BuiltMember[];
    accepted: {theme: Theme; pair: [string, string]; measured: number}[];
}
interface Built {
    name: string;
    roles: Record<string, Pair>;
    tables: Record<string, Pair | Record<Theme, string[]>>;
    contexts: BuiltContext[];
    proposals: {title: string; colours: Record<string, Partial<Pair>>}[];
}
interface Engine {
    ciede2000: (first: Lab, second: Lab) => number;
    labOf: (hex: string) => Lab;
    deltaE00: (first: string, second: string) => number;
    contrastRatio: (first: string, second: string) => number;
    mixSrgb: (first: string, second: string, share: number) => string;
    distanceLevel: (distance: number) => 'bad' | 'warn' | 'ok';
    shownDistance: (distance: number) => string;
    contrastLevel: (ratio: number) => 'bad' | 'warn' | 'ok';
    shownContrast: (ratio: number) => string;
    readableTextOn: (hex: string) => string;
}

const committed = (name: string): string => readFileSync(join(WORKBENCH, name), 'utf8');

/** Runs a classic script as a page does: with a `window` of its own to write on. */
function runScript(code: string, page: Record<string, unknown>): void {
    new Function('window', code)(page);
}

const TOKENS = readTokens();
/** Every variable tokens.css declares: each one is a colour. */
const ROLES = [...new Set([...TOKENS.light.keys(), ...TOKENS.derived.keys(), ...TOKENS.dark.keys()])];
const catalogue = JSON.parse(readFileSync(join(FRONTEND_DIR, 'src', 'lib', 'i18n', 'it.json'), 'utf8'));

const PROPOSAL = {title: 'Prova di un oro', colours: {'cat-crypto': {light: '#8a6d00'}, Energy: {light: '#7a5a00', dark: '#ffd34d'}}};

/** A pair the gate accepts under the limit, and a proposal that brings it nearer still in that theme: halfway. */
const ACCEPTED = CONTEXTS.flatMap((context) => (context.exceptions ?? []).map((exception) => ({context, ...exception})))[0];
function nearer(): Built['proposals'][number] {
    const members = new Map(ACCEPTED.context.members(ACCEPTED.theme === 'dark'));
    const [first, second] = ACCEPTED.pair.map((key) => [1, 3, 5].map((start) => parseInt((members.get(key) as string).slice(start, start + 2), 16)));
    const halfway = first.map((channel, index) =>
        Math.round((channel + second[index]) / 2)
            .toString(16)
            .padStart(2, '0'),
    );
    return {title: 'Più vicini', colours: {[ACCEPTED.pair[0]]: {[ACCEPTED.theme]: `#${halfway.join('')}`}}};
}

let root: string;
let folder: string;
let built: Built;
let engine: Engine;

beforeAll(() => {
    root = mkdtempSync(join(tmpdir(), 'lf-workbench-'));
    folder = join(root, 'giro');
    const proposals = join(root, 'proposals.json');
    writeFileSync(proposals, JSON.stringify(ACCEPTED ? [PROPOSAL, nearer()] : [PROPOSAL]));
    execFileSync('node', [BUILDER, '--out', folder, '--proposals', proposals], {encoding: 'utf8', stdio: 'pipe'});
    const page: {LF_COLOURS?: Built; LF?: Engine} = {};
    runScript(readFileSync(join(folder, 'colours.js'), 'utf8'), page);
    runScript(committed('engine.js'), page);
    built = page.LF_COLOURS as Built;
    engine = page.LF as Engine;
}, 60_000);

afterAll(() => {
    if (root) rmSync(root, {recursive: true, force: true});
});

describe('the committed files — no copy of the palette', () => {
    const FILES = ['engine.js', 'workbench.css', PAGE];

    it.each(FILES)('%s writes no colour by hand', (name) => {
        const code = committed(name);
        expect(code.length, 'barrier: the file was read').toBeGreaterThan(1000);
        // A hue reference computed by the page (`hsl(${angle} …)`) is no value of the palette, and is not matched.
        expect(code.match(/#[0-9a-f]{8}\b|#[0-9a-f]{6}\b|#[0-9a-f]{3,4}\b|\b(?:rgb|hsl)a?\(\s*[\d.]+|\bokl(?:ch|ab)\(\s*[\d.]+/gi) ?? []).toEqual([]);
    });

    it.each(FILES)('%s reads only roles that exist: an unknown variable paints nothing and says nothing', (name) => {
        const read = [...committed(name).matchAll(/--lf-[\w-]+/g)].map(([role]) => role);
        expect(read.filter((role) => !ROLES.includes(role))).toEqual([]);
    });

    it('the stylesheet does read roles', () => {
        expect(committed('workbench.css').match(/var\(--lf-[\w-]+\)/g)?.length ?? 0).toBeGreaterThan(50);
    });
});

describe('what the builder writes — equal to its source', () => {
    it('every colour role, in both themes', () => {
        expect(ROLES.length, 'barrier: tokens.css was read').toBeGreaterThan(130);
        const opaque = ROLES.filter((role) => THEMES.every((theme) => resolveColour(TOKENS, `var(${role})`, theme).alpha === 1));
        expect(opaque.length, 'barrier: most roles are opaque').toBeGreaterThan(110);
        const expected = Object.fromEntries(opaque.map((role) => [role.replace('--lf-', ''), Object.fromEntries(THEMES.map((theme) => [theme, toHex(resolveColour(TOKENS, `var(${role})`, theme)).toUpperCase()]))]));
        expect(built.roles).toMatchObject(expected);
        expect(Object.keys(built.roles)).toHaveLength(ROLES.length);
    });

    it('a translucent role keeps its transparency', () => {
        const alpha = Math.round(resolveColour(TOKENS, 'var(--lf-selected)', 'light').alpha * 255);
        expect(alpha, 'barrier: the role is translucent').toBeLessThan(255);
        expect(built.roles.selected.light).toMatch(/^#[0-9A-F]{8}$/);
        expect(parseInt(built.roles.selected.light.slice(7), 16)).toBe(alpha);
    });

    it('every context, with its members, its reach and the pairs already accepted', () => {
        const shape = CONTEXTS.map((context) => ({
            id: context.id,
            reach: context.reach,
            members: context.members(false).map(([key, light], index) => ({key, light: light.toUpperCase(), dark: context.members(true)[index][1].toUpperCase()})),
            accepted: (context.exceptions ?? []).map(({theme, pair, measured}) => ({theme, pair: [...pair], measured})),
        }));
        expect(shape.length, 'barrier: the contexts were read').toBeGreaterThan(8);
        expect(new Set(shape.map(({id}) => id)).size, 'each context has an id of its own').toBe(shape.length);
        expect(built.contexts.map(({id, reach, members, accepted}) => ({id, reach, members: members.map(({key, light, dark}) => ({key, light, dark})), accepted}))).toEqual(shape);
    });

    it('the pairs of the chart tables, by their name in the code', () => {
        expect(Object.keys(built.tables).length).toBeGreaterThan(40);
        const {ideal} = PAC_EXPOSURE_COLORS;
        expect(ideal.light, 'barrier: the two themes differ').not.toBe(ideal.dark);
        expect(built.tables['PAC_EXPOSURE_COLORS.ideal']).toEqual({light: ideal.light.toUpperCase(), dark: ideal.dark.toUpperCase()});
        const list = (theme: Theme) => SIGNAL_DEFAULT_PALETTE[theme].map((colour) => colour.toUpperCase());
        expect(built.tables.SIGNAL_DEFAULT_PALETTE).toEqual({light: list('light'), dark: list('dark')});
    });

    it('a sector and an asset type have the name the app gives them', () => {
        const named = (id: string) => new Map(built.contexts.find((context) => context.id === id)?.members.map(({key, name}) => [key, name]));
        const sectors = named('sectors');
        const types = named('asset-types');
        for (const key of CATEGORY_KEYS.sector) expect(sectors.get(key), key).toBe(catalogue.sectors[key.replaceAll(' ', '')]);
        for (const key of CATEGORY_KEYS.type) expect(types.get(`cat-${key.toLowerCase().replaceAll('_', '-')}`), key).toBe(catalogue.assets.types[key]);
    });

    it('every context and every member has an Italian name, two members never the same one', () => {
        for (const {id, title, members} of built.contexts) {
            expect(title.trim().length, id).toBeGreaterThan(3);
            expect(new Set(members.map(({name}) => name)).size, id).toBe(members.length);
            expect(new Set(members.map(({short}) => short)).size, `${id}: the short names on the wheel`).toBe(members.length);
        }
    });

    it('tokens.css is copied whole but for the table of the utilities', () => {
        const copy = parseTokens(readFileSync(join(folder, 'tokens.css'), 'utf8'));
        expect(copy.utilities.size).toBe(0);
        for (const block of ['light', 'derived', 'dark'] as const) expect([...copy[block]], block).toEqual([...TOKENS[block]]);
    });

    it('the folder stands alone: every file it names is in it, nothing comes from the net', () => {
        const files = readdirSync(folder);
        expect(files.sort()).toEqual(['colours.js', PAGE, 'engine.js', 'tokens.css', 'workbench.css'].sort());
        const page = readFileSync(join(folder, PAGE), 'utf8');
        const named = [...page.matchAll(/\b(?:src|href)="([^"]+)"/g)].map(([, address]) => address);
        expect(named).toEqual(expect.arrayContaining(['tokens.css', 'workbench.css', 'colours.js', 'engine.js']));
        expect(named.filter((address) => !existsSync(join(folder, address)))).toEqual([]);
        for (const name of files) expect(readFileSync(join(folder, name), 'utf8'), name).not.toMatch(/https?:\/\/(?!www\.w3\.org\/2000\/svg)|\bfetch\(|type="module"|@import/);
    });
});

// Each of these starts a process, or draws whole pages in jsdom: seconds, on a machine that runs other suites.
describe('the builder refuses what it cannot judge', {timeout: 30_000}, () => {
    const run = (args: string[]) => spawnSync('node', [BUILDER, ...args], {encoding: 'utf8'});

    it.each([
        ['a name no context has', {title: 'x', colours: {'cat-stok': {light: '#112233'}}}, 'cat-stok'],
        ['a value that is not a colour', {title: 'x', colours: {'cat-stock': {light: 'viola'}}}, 'viola'],
        ['a proposal with no value', {title: 'x', colours: {'cat-stock': {}}}, 'cat-stock'],
    ])('%s', (_what, proposal, named) => {
        const file = join(root, 'wrong.json');
        writeFileSync(file, JSON.stringify([proposal]));
        const result = run(['--out', join(root, 'refused'), '--proposals', file]);
        expect(result.status).toBe(1);
        expect(result.stderr).toContain(named);
        expect(existsSync(join(root, 'refused')), 'nothing is written').toBe(false);
    });

    it('a folder inside the repository', () => {
        const inside = join(WORKBENCH, 'out');
        const result = run(['--out', inside]);
        expect(result.status).toBe(1);
        expect(result.stderr).toContain(inside);
        expect(existsSync(inside)).toBe(false);
    });
});

describe('the engine of the sheets — the same rulers as the gates', () => {
    it('CIEDE2000 on the published data', () => {
        for (const {first, second, deltaE, branch} of SHARMA_PAIRS) {
            expect(engine.ciede2000(first, second), branch).toBeCloseTo(deltaE, 4);
            expect(engine.ciede2000(second, first), branch).toBeCloseTo(ciede2000(second, first), 9);
        }
        for (const {hex, lab} of SRGB_LAB) engine.labOf(hex).forEach((value, axis) => expect(value, `${hex} ${axis}`).toBeCloseTo(lab[axis], 2));
    });

    it('every pair of every context: the distance and the contrast of the gates', () => {
        let pairs = 0;
        for (const {members} of built.contexts) {
            for (const theme of THEMES) {
                members.forEach((first, index) => {
                    for (const second of members.slice(0, index)) {
                        pairs += 1;
                        expect(engine.deltaE00(first[theme], second[theme])).toBeCloseTo(deltaE00(first[theme], second[theme]), 9);
                        expect(engine.contrastRatio(first[theme], second[theme])).toBeCloseTo(contrastRatio(resolveColour(TOKENS, first[theme], theme), resolveColour(TOKENS, second[theme], theme)), 9);
                    }
                });
            }
        }
        expect(pairs, 'barrier: pairs were measured').toBeGreaterThan(500);
    });

    it('the tint a sheet mixes for a badge is the one of the app', () => {
        for (const key of ['cat-stock', 'cat-bond', 'cat-liquidity', 'side-long']) {
            for (const theme of THEMES) expect(engine.mixSrgb(built.roles[key][theme], built.roles['surface-card'][theme], 0.14), `${key} ${theme}`).toBe(built.roles[`${key}-soft`][theme]);
        }
    });

    it('a figure rounded for the eye never crosses the limit it is judged by', () => {
        expect([4.99, 5, 9.96, 10].map((value) => engine.distanceLevel(value))).toEqual(['bad', 'warn', 'warn', 'ok']);
        expect([4.99, 5, 9.96, 10, 12.34].map((value) => engine.shownDistance(value))).toEqual(['4,9', '5,0', '9,9', '10,0', '12,3']);
        expect(engine.distanceLevel(DISTINCT), 'the limit of the gate').toBe('ok');
        expect([2.999, 3, 4.497, 4.5].map((value) => engine.contrastLevel(value))).toEqual(['bad', 'warn', 'warn', 'ok']);
        expect([2.999, 3, 4.497, 4.5].map((value) => engine.shownContrast(value))).toEqual(['2,99', '3,00', '4,49', '4,50']);
    });

    it('a value that is not an opaque colour is an error, not a black', () => {
        for (const wrong of ['', 'rosso', '#12345', built.roles.selected.light]) expect(() => engine.contrastRatio(wrong, '#FFFFFF'), wrong).toThrow(/colour/);
    });

    it('the text over a colour is the more readable of the two texts of the app', () => {
        const [ink, paper] = [built.roles['text-primary'].light, built.roles['text-primary'].dark];
        expect(engine.readableTextOn('#101010')).toBe(paper);
        expect(engine.readableTextOn('#F0F0F0')).toBe(ink);
    });
});

describe('the matrix of the distances — opened from its folder', {timeout: 30_000}, () => {
    interface Window {
        document: Document;
        close: () => void;
        prompt: (question: string, text: string) => void;
        Event: typeof Event;
        KeyboardEvent: typeof KeyboardEvent;
        MouseEvent: typeof MouseEvent;
    }
    let page: Window;
    const errors: string[] = [];
    const all = (selector: string): HTMLElement[] => [...page.document.querySelectorAll<HTMLElement>(selector)];
    const one = (selector: string): HTMLElement => {
        const found = all(selector);
        expect(found, selector).toHaveLength(1);
        return found[0];
    };
    const click = (element: Element) => element.dispatchEvent(new page.MouseEvent('click', {bubbles: true}));
    const openContext = (id: string) => click(one(`[data-context="${id}"]`));
    const cellOf = (theme: Theme, first: string, second: string) => all(`.mat-cell[data-theme="${theme}"]`).filter(({dataset}) => [dataset.first, dataset.second].sort().join() === [first, second].sort().join())[0];

    beforeAll(async () => {
        const {JSDOM, VirtualConsole} = createRequire(import.meta.url)('jsdom');
        const virtualConsole = new VirtualConsole();
        virtualConsole.on('jsdomError', (error: Error) => errors.push(error.message));
        virtualConsole.on('error', (message: string) => errors.push(message));
        const dom = await JSDOM.fromFile(join(folder, PAGE), {url: pathToFileURL(join(folder, PAGE)).href, runScripts: 'dangerously', resources: 'usable', virtualConsole});
        await new Promise<void>((done) => (dom.window.document.readyState === 'complete' ? done() : dom.window.addEventListener('load', () => done())));
        page = dom.window;
    }, 30_000);

    afterAll(() => page?.close());

    it('draws every context in both themes, with no error and no hole', () => {
        for (const {id, title, members} of built.contexts) {
            openContext(id);
            expect(one('#matrix-title').textContent).toContain(title);
            for (const theme of THEMES) {
                expect(all(`.mat-cell[data-theme="${theme}"]`), `${id} ${theme}`).toHaveLength((members.length * (members.length - 1)) / 2);
                expect(all(`.wheel-node[data-theme="${theme}"]`), `${id} ${theme}`).toHaveLength(members.length);
            }
            expect(
                all('body > :not(script)')
                    .map(({outerHTML}) => outerHTML)
                    .join(),
                id,
            ).not.toMatch(/undefined|NaN|null|\[object/);
        }
        expect(errors).toEqual([]);
        expect(one('#not-built').hidden, 'the notice of a page opened without its colours').toBe(true);
    });

    it('agrees with the gate: no pair to change, the accepted ones named', () => {
        for (const {id, accepted} of built.contexts) {
            openContext(id);
            for (const theme of THEMES) {
                const near = all(`.stat-card[data-theme="${theme}"] .pair-chip`);
                const expected = accepted.filter((entry) => entry.theme === theme);
                expect(
                    near.map(({dataset}) => [dataset.first, dataset.second].sort().join()),
                    `${id} ${theme}`,
                ).toEqual(expected.map(({pair}) => [...pair].sort().join()));
                expect(near.every(({dataset}) => dataset.state === 'accepted')).toBe(true);
            }
        }
    });

    it('a cell opens its pair, the other theme is one click away, Escape closes', () => {
        openContext('sectors');
        const {members} = built.contexts.find(({id}) => id === 'sectors') as BuiltContext;
        const [first, second] = members;
        click(cellOf('light', first.key, second.key));
        const box = one('#pair-popover');
        expect(box.dataset.state).toBe('open');
        for (const text of [first.name, second.name, first.light, second.light, engine.shownDistance(deltaE00(first.light, second.light))]) expect(box.textContent).toContain(text);
        click(one('#popover-theme'));
        expect(one('#pair-popover').dataset.state).toBe('open');
        expect(one('#pair-popover').textContent).toContain(first.dark);
        page.document.dispatchEvent(new page.KeyboardEvent('keydown', {key: 'Escape', bubbles: true}));
        expect(one('#pair-popover').dataset.state).toBe('closed');
    });

    it('a list used in order is judged by its neighbours, until every pair is asked for', () => {
        openContext('countries');
        const {members, reach} = built.contexts.find(({id}) => id === 'countries') as BuiltContext;
        const inReach = members.reduce((sum, _member, index) => sum + Math.min(index, reach as number), 0);
        expect(all('.mat-cell[data-theme="light"][data-reach="in"]')).toHaveLength(inReach);
        click(one('[data-window="0"]'));
        expect(all('.mat-cell[data-theme="light"][data-reach="in"]')).toHaveLength((members.length * (members.length - 1)) / 2);
        click(one(`[data-window="${reach}"]`));
    });

    it('a proposal changes its colours wherever they meet, and says from what to what', () => {
        openContext('sectors');
        const {members} = built.contexts.find(({id}) => id === 'sectors') as BuiltContext;
        const energy = members.find(({key}) => key === 'Energy') as BuiltMember;
        const other = members.find(({key}) => key === 'Technology') as BuiltMember;
        expect(cellOf('dark', energy.key, other.key).textContent).toBe(engine.shownDistance(deltaE00(energy.dark, other.dark)));
        click(one('[data-proposal="0"]'));
        expect(cellOf('dark', energy.key, other.key).textContent).toBe(engine.shownDistance(deltaE00(PROPOSAL.colours.Energy.dark, other.dark)));
        const rows = all('#changes tbody tr').map(({textContent}) => textContent ?? '');
        expect(rows, 'the colour of this context the proposal names, once for each theme').toHaveLength(2);
        for (const text of [energy.name, energy.dark, PROPOSAL.colours.Energy.dark.toUpperCase()]) expect(rows[1]).toContain(text);
        openContext('asset-types');
        expect(all('#changes tbody tr')).toHaveLength(1);

        const copied: string[] = [];
        page.prompt = (_question, text) => copied.push(text);
        click(one('#copy-proposal'));
        expect(copied, 'the whole proposal, whichever context is open').toHaveLength(1);
        for (const text of [PROPOSAL.title, 'cat-crypto', PROPOSAL.colours['cat-crypto'].light.toUpperCase(), 'Energy', energy.light, energy.dark]) expect(copied[0]).toContain(text);

        click(one('[data-proposal="in-use"]'));
        expect(one('#changes').hidden).toBe(true);
    });

    it.skipIf(!ACCEPTED)('an accepted pair that a proposal brings nearer is no longer accepted, as in the gate', () => {
        const {context, theme, pair} = ACCEPTED;
        const chip = () => all(`.stat-card[data-theme="${theme}"] .pair-chip`).filter(({dataset}) => [dataset.first, dataset.second].sort().join() === [...pair].sort().join())[0];
        openContext(context.id);
        expect(chip().dataset.state, 'barrier: accepted as it is today').toBe('accepted');
        click(one('[data-proposal="1"]'));
        expect(['bad', 'warn']).toContain(chip().dataset.state);
        click(one('[data-proposal="in-use"]'));
    });
});
