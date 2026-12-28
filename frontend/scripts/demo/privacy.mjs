/**
 * The site must say nothing of the computer it was made on. What would give it away is read from the computer itself, now:
 * a list written here would hold the very names it looks for, and only those of whoever wrote it.
 *
 * Where each mark is searched for keeps out the false alarms. A path, the kernel and a network address are like nothing
 * else: everywhere, the app's code included. The names of the user and of the host may be a word («runner», «mark»):
 * only in what was recorded, never the common ones, and one that the app's own texts say only where it can be nothing but
 * a name: a whole value, a step of a path, beside an «@».
 */
import {existsSync, readdirSync, readFileSync} from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {gunzipSync} from 'node:zlib';
import {NAMES} from './adminAnswers.mjs';

/** @typedef {{what: string, pattern: RegExp, recordedOnly?: boolean}} Mark */
/** @typedef {{user: string, home: string, host: string, system: string, kernel: string, addresses: string[], folders: string[]}} Computer */

/** Names a great many computers have, which say nothing of this one: systems, the accounts of a server or of a CI, the people the demo invents. */
const COMMON = new Set(['admin', 'administrator', 'arch', 'archlinux', 'build', 'builder', 'container', 'debian', 'docker', 'fedora', 'linux', 'localhost', 'node', 'root', 'runner', 'server', 'test', 'ubuntu', 'user', 'windows', ...NAMES.map((name) => name.toLowerCase())]);
/** Shorter ones are found inside anything. */
const SHORTEST_NAME = 3;
/** Every computer with Docker has it. */
const DOCKER = '172.17.0.1';
/** An address of a private network, whoever it belongs to. */
const PRIVATE_NETWORK = /(?<![\w.])(?:10(?:\.\d{1,3}){3}|192\.168(?:\.\d{1,3}){2}|172\.(?:1[6-9]|2\d|3[01])(?:\.\d{1,3}){2})(?![\w.])/;
/** What holds texts. The rest is an image or a font: only the paths and the like are searched for there. */
const TEXTS = new Set(['.html', '.js', '.mjs', '.css', '.json', '.svg', '.txt', '.xml', '.webmanifest', '']);
/** What was recorded, in the site. */
const RECORDED = `demo${path.sep}`;

/**
 * This computer, now.
 * @param {string[]} folders Those the app works in: the data, the code.
 * @returns {Computer}
 */
export const thisComputer = (folders) => ({
    user: os.userInfo().username,
    home: os.homedir(),
    host: os.hostname(),
    system: os.type(),
    kernel: os.release(),
    addresses: Object.values(os.networkInterfaces()).flatMap((all = []) => all.filter(({internal}) => !internal).map(({address}) => address.split('%')[0])),
    folders,
});

/** The files are read a byte for a character: so are the marks. */
const asBytes = (/** @type {string} */ text) => Buffer.from(text, 'utf8').toString('latin1');
const literal = (/** @type {string} */ text) => asBytes(text).replaceAll(/[.*+?^${}()|[\]\\/]/g, '\\$&');
const word = (/** @type {string} */ text) => `(?<![\\w.-])${literal(text)}(?![\\w-])`;
/** The ways a path is written: as it is, in a JSON text, in an address. */
const writings = (/** @type {string} */ one) => [...new Set([one, JSON.stringify(one).slice(1, -1), encodeURI(one), encodeURIComponent(one)])];

/**
 * What to look for, and what is not looked for, with the reason.
 * @param {Computer} computer
 * @param {string} [appTexts] What the app itself writes.
 * @returns {{marks: Mark[], skipped: string[]}}
 */
export function marksOf({user, home, host, system, kernel, addresses, folders}, appTexts = '') {
    /** @type {Mark[]} */
    const marks = [];
    /** @type {string[]} */
    const skipped = [];
    const depth = (/** @type {string} */ folder) => folder.split(/[\\/]/).filter(Boolean).length;
    for (const [what, folder] of [['the home folder', home], ...folders.map((one) => ['a folder of the app', one])]) {
        // «/root» and «/app» are on every server.
        if (depth(folder) < 2) skipped.push(`${what}: it is the same on many computers`);
        else marks.push({what, pattern: new RegExp(`(?:${writings(folder).map(literal).join('|')})(?![\\w-])`)});
    }
    // «25.1.0» may be the version of a library: alone, only a kernel with a name of its own is told apart.
    marks.push({what: 'the version of the system', pattern: new RegExp(/[a-z]/i.test(kernel) ? `(?<![\\w.])${literal(kernel)}(?!\\w)` : `${literal(system)}[^\\w]{1,4}${literal(kernel)}(?![\\w])`, 'i')});
    for (const address of new Set(addresses)) if (address !== DOCKER) marks.push({what: 'a network address of this computer', pattern: new RegExp(`(?<![\\w.:])${literal(address)}(?!\\w|\\.\\d${address.includes(':') ? '|:' : ''})`, 'i')});
    marks.push({what: 'an address of a private network', pattern: PRIVATE_NETWORK, recordedOnly: true});

    for (const [what, name] of [
        ['the name of the user', user],
        ['the name of the computer', host],
    ]) {
        if (name.length < SHORTEST_NAME || COMMON.has(name.toLowerCase())) skipped.push(`${what}: too short or too common to tell this one`);
        else if (new RegExp(word(name), 'i').test(asBytes(appTexts))) {
            skipped.push(`${what} inside a sentence: the app says that word too`);
            marks.push({what, pattern: new RegExp(`"${literal(name)}"|[\\\\/]${literal(name)}(?=[\\\\/"])|(?<![\\w.-])${literal(name)}@|@${literal(name)}(?![\\w-])`), recordedOnly: true});
        } else marks.push({what, pattern: new RegExp(word(name), 'i'), recordedOnly: true});
    }
    return {marks, skipped};
}

/** What a file holds, open: a recorded answer is compressed, and a mark in it would not be seen. */
function read(/** @type {string} */ file) {
    const bytes = readFileSync(file);
    return (bytes[0] === 0x1f && bytes[1] === 0x8b ? gunzipSync(bytes) : bytes).toString('latin1');
}

/** Which question each file of the recorded answers is of: its name says nothing. @returns {Map<string, string>} */
function questionsOf(/** @type {string} */ folder) {
    const manifest = path.join(folder, 'demo/manifest.js');
    if (!existsSync(manifest)) return new Map();
    return new Map([...readFileSync(manifest, 'utf8').matchAll(/"((?:GET|POST) (?:[^"\\]|\\.)*)":"([^"]+)"/g)].map(([, question, file]) => [file, question.slice(0, 120)]));
}

/**
 * Where a site speaks of the computer: the file and which mark, never the mark itself, for whoever reads the log.
 * @param {string} folder The site: every file of it, the compressed ones open.
 * @param {readonly Mark[]} marks
 */
export function privacyProblems(folder, marks) {
    const questions = questionsOf(folder);
    return readdirSync(folder, {recursive: true, withFileTypes: true}).flatMap((entry) => {
        if (!entry.isFile()) return [];
        const file = path.join(entry.parentPath, entry.name);
        const name = path.relative(folder, file);
        const recorded = name.startsWith(RECORDED);
        const isText = TEXTS.has(path.extname(name.replace(/\.gz$/, '')));
        const found = marks.filter(({recordedOnly}) => !recordedOnly || (recorded && isText));
        const content = `${asBytes(name)}\n${read(file)}`;
        return found.filter(({pattern}) => pattern.test(content)).map(({what}) => `${name}${questions.has(entry.name) ? ` (${questions.get(entry.name)})` : ''}: ${what}`);
    });
}
