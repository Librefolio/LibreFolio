/**
 * The recording of the public demo, on disk: the one place an answer is written, and the one it is read from.
 *
 * It is made of sections, a folder each (`parts.mjs` lists them), so that one can be recorded again alone. An answer is written, compressed, as soon as it is kept: a whole recording never stands in memory. What must
 * not enter it stops the recording: in a file nobody would notice it.
 */
import {createHash} from 'node:crypto';
import {existsSync, mkdirSync, readFileSync, rmSync, writeFileSync} from 'node:fs';
import path from 'node:path';
import {gunzipSync, gzipSync} from 'node:zlib';
import {basketOf} from './adminAnswers.mjs';
import {pluginSettingsProblems} from './checks.mjs';
import {differences} from './compare.mjs';
import {scrub} from './scrub.mjs';
import {leftovers, showcase} from './showcase.mjs';

/** @typedef {{method: string, url: string, body: unknown}} Request */
/** @typedef {{key: string, ask: Request}} Piece What `demoQuestion.readQuestion` reads in a request. */
/** @typedef {'backend' | 'offline' | 'written' | 'admin'} Origin Who answered: the test backend to «Demo», the script in place of a route that calls a supplier, the answers written by hand (`adminAnswers.mjs`), or the test backend to its administrator. */
/** @typedef {{status: number, body: unknown}} Refusal */
/** @typedef {{recordedOn: string, periods: {name: string, start: string, firstDay?: string}[], api: string, version: string, database: string}} Head `database`: when the one that answered was made; every new test database is another. */
/** @typedef {Head & {answers: Record<string, string>, refusals: Record<string, Refusal>}} Section */
/** @typedef {Omit<Section, 'version'> & {versions: string[]}} Recording */

/** Written last: a folder without it was not finished. */
export const INDEX = 'section.json';
/** The only answers, besides the administration's, that may not be the backend's to «Demo»: it would ask the suppliers for them. */
const OFFLINE = new Set(['GET /api/v1/fx/providers']);
const PLUGIN_SETTINGS = 'GET /api/v1/settings/plugins';

export const digest = (/** @type {string} */ text) => createHash('sha256').update(text).digest('hex').slice(0, 16);

/**
 * What the API is, whatever the version it was built from: the recording and the code of the demo must agree on it.
 * @param {string} openapi The text of `src/lib/api/openapi.json`.
 */
export function apiFingerprint(openapi) {
    const {info: _version, ...api} = JSON.parse(openapi);
    // A field may be called «description» too: only the texts go. The one of the rates' suppliers lists the installed ones, and the tests have two more.
    return digest(JSON.stringify(api, (name, value) => (name === 'description' && typeof value === 'string' ? undefined : value)));
}

/** A question in an error: a plan's body is long, and the reason comes after it. */
const brief = (/** @type {string} */ key) => (key.length > 160 ? `${key.slice(0, 160)}…` : key);
const pathOf = (/** @type {Request} */ request) => new URL(request.url, 'http://demo.invalid').pathname;
const same = (/** @type {unknown} */ a, /** @type {unknown} */ b) => JSON.stringify(a) === JSON.stringify(b);

/**
 * The answer as the demo hands it out, or an error naming what is still in it.
 * @param {string} at
 * @param {string} route
 * @param {unknown} answer
 */
function shown(at, route, answer) {
    if (typeof answer === 'string') throw new Error(`${brief(at)}: the answer is a text or a file, not data`);
    const clean = showcase(scrub(route, answer));
    const left = leftovers(clean);
    if (left.length > 0) throw new Error(`${brief(at)}: the answer still holds what the demo must not show:\n  ${left.slice(0, 10).join('\n  ')}`);
    return clean;
}

/**
 * Begins a section again, from nothing.
 * @param {string} folder
 * @param {Head & {whole: (ask: any) => unknown}} head `whole`: the body of a question that is answered in part, whole
 *   (`demoQuestion.wholeBody`).
 */
export function openSection(folder, {recordedOn, periods, api, version, database, whole}) {
    const born = new Date(database).toLocaleDateString('sv');
    if (born !== recordedOn) throw new Error(`The test database is of ${born}, and its portfolio stops there: record on ${recordedOn} from a new one, without --no-populate`);
    rmSync(folder, {recursive: true, force: true});
    mkdirSync(folder, {recursive: true});
    /** @type {Map<string, string>} */
    const answers = new Map();
    /** @type {Map<string, Refusal>} */
    const refusals = new Map();

    /**
     * @param {Piece} piece
     * @param {Origin} from
     */
    function check({key, ask}, from) {
        const route = `${ask.method.toUpperCase()} ${pathOf(ask)}`;
        const basket = basketOf(ask.method, pathOf(ask));
        if (basket === 'demo' && from !== 'backend' && !(from === 'offline' && OFFLINE.has(route))) throw new Error(`${route}: only the real backend's answers are recorded`);
        // Asked as «Demo» the administration is refused, and asked for real it speaks of this computer.
        if (basket !== 'demo' && (from !== basket || (basket !== 'written' && basket !== 'admin'))) throw new Error(`${route}: this answer of the administration is «${basket}», and came as «${from}»`);
        const {searchParams} = new URL(ask.url, 'http://demo.invalid');
        const values = [...searchParams].map(([name, value]) => ({[name]: value}));
        const said = [values, ask.body ?? null];
        if (!same(showcase(said), said) || leftovers(said).length > 0) throw new Error(`${brief(key)}: the question carries a value the demo rewrites, so its page would ask another one`);
        // The name of a question that is cut leaves its choices out: one recorded in part would answer for the whole.
        if (!same(ask.body ?? null, whole(ask) ?? null)) throw new Error(`${route}: a question the demo answers in part is recorded whole`);
        return route;
    }

    return {
        /** Whether the question has its answer already. */
        has: (/** @type {string} */ key) => answers.has(key) || refusals.has(key),
        /**
         * @param {Piece} piece
         * @param {unknown} answer
         * @param {Origin} from
         */
        keep(piece, answer, from) {
            const set = check(piece, from) === PLUGIN_SETTINGS ? pluginSettingsProblems(answer) : [];
            if (set.length > 0) throw new Error(`${PLUGIN_SETTINGS}: settings of this computer, not the defaults:\n  ${set.slice(0, 10).join('\n  ')}`);
            const text = JSON.stringify(shown(piece.key, pathOf(piece.ask), answer));
            const name = `${digest(text)}.json.gz`;
            const before = answers.get(piece.key);
            if (before !== undefined && before !== name) throw new Error(`${brief(piece.key)}: answered twice, with two different answers`);
            const file = path.join(folder, name);
            if (!existsSync(file)) writeFileSync(file, gzipSync(text, {level: 9}));
            answers.set(piece.key, name);
        },
        /**
         * What the live app refuses, the demo refuses in the same words.
         * @param {Piece} piece
         * @param {Refusal} refusal
         * @param {Origin} from
         */
        refuse(piece, {status, body}, from) {
            check(piece, from);
            refusals.set(piece.key, {status, body: shown(piece.key, pathOf(piece.ask), body)});
        },
        /** What is written so far, as `readRecording` gives it: to be checked before `close`. */
        recorded: () => ({answers: Object.fromEntries([...answers].map(([key, name]) => [key, path.join(folder, name)]))}),
        /** The section is good: one that is not closed is as if it had never been recorded. */
        close() {
            /** @type {Section} */
            const index = {recordedOn, periods, api, version, database, answers: Object.fromEntries(answers), refusals: Object.fromEntries(refusals)};
            writeFileSync(path.join(folder, INDEX), JSON.stringify(index));
            return {answers: answers.size, refusals: refusals.size};
        },
    };
}

const open = (/** @type {string} */ file) => JSON.parse(gunzipSync(readFileSync(file)).toString('utf8'));

/** @returns {Section | null} */
export const readIndex = (/** @type {string} */ folder) => (existsSync(path.join(folder, INDEX)) ? JSON.parse(readFileSync(path.join(folder, INDEX), 'utf8')) : null);

/** Whether a section is there already, of the same day, API and database: it can stay beside one recorded now. */
export function isRecorded(/** @type {string} */ folder, /** @type {Pick<Head, 'recordedOn' | 'api' | 'database'>} */ {recordedOn, api, database}) {
    const index = readIndex(folder);
    return index !== null && index.recordedOn === recordedOn && index.api === api && index.database === database;
}

/**
 * The pages of the brokers ask the Dashboard's questions in their own way (`asDashboard` of `demoQuestion.ts`), and the backend
 * may write one number in two ways: every section of theirs, `brokers-…`. Any other two sections receive the same text.
 */
const BROKER_PAGES = 'brokers-';
const OF_THE_PORTFOLIO = /^\/api\/v1\/(?:portfolio\/|risk\/query$)/;

/** What two sections must agree on, in the words for one that does not. @type {[(one: Head) => string, (one: Head) => string][]} */
const AGREED = [
    [(one) => one.recordedOn, (one) => `recorded on ${one.recordedOn}`],
    [(one) => one.api, () => 'another version of the API'],
    [(one) => one.database, () => 'another test database'],
    [(one) => JSON.stringify(one.periods), () => 'other periods'],
];

/**
 * The sections as one recording, in their order: of two answers as close, the demo hands out the first. `answers` gives
 * each question's file, with its path. A question two sections hold has one answer, or they are refused. So are sections that do
 * not belong together: the ones unlike most of the others are named.
 * @param {string[]} folders
 * @param {string} [current] The API of the build: the sections of another one are the odd ones, however many.
 * @returns {Recording}
 */
export function readRecording(folders, current) {
    const sections = folders.map((folder) => {
        const index = readIndex(folder);
        if (index === null) throw new Error(`${folder}: this section was not finished, or never recorded`);
        return {folder, ...index};
    });
    const identity = (/** @type {Head} */ one) => AGREED.map(([value]) => value(one)).join('\n');
    const most = Object.values(Object.groupBy(sections, identity)).sort((a, b) => Number(b?.[0].api === current) - Number(a?.[0].api === current) || (b?.length ?? 0) - (a?.length ?? 0))[0]?.[0];
    if (!most) throw new Error('Nothing of the demo is recorded yet');
    const odd = sections
        .filter((one) => identity(one) !== identity(most))
        .map(
            (one) =>
                `${path.basename(one.folder)}: ${AGREED.filter(([value]) => value(one) !== value(most))
                    .map(([, words]) => words(one))
                    .join(', ')}`,
        );
    if (odd.length > 0) throw new Error(`These parts do not belong with the others, record them again:\n  ${odd.join('\n  ')}`);

    const {recordedOn, periods, api, database} = most;
    /** @type {Recording} */
    const recording = {recordedOn, periods, api, versions: [...new Set(sections.map(({version}) => version))], database, answers: {}, refusals: {}};
    for (const one of sections) {
        for (const [key, name] of Object.entries(one.answers)) {
            const file = path.join(one.folder, name);
            const before = (recording.answers[key] ??= file);
            // Named after its content: another name may only be another time of the calculation.
            if (path.basename(before) === name) continue;
            const [route, url] = key.split(' ');
            const names = [before, file].map((each) => path.basename(path.dirname(each)));
            const asNumbers = names.some((name) => name.startsWith(BROKER_PAGES)) && OF_THE_PORTFOLIO.test(url);
            const found = differences(open(before), open(file), {route: `${route} ${url}`, asNumbers});
            if (found.length > 0) throw new Error(`${names.join(' and ')} answer the same question differently: ${key.slice(0, 200)}\n  ${found.join('\n  ')}`);
        }
        for (const [key, refusal] of Object.entries(one.refusals)) recording.refusals[key] ??= refusal;
    }
    return recording;
}
