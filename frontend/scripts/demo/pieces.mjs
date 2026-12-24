/**
 * What two answers of the demo have in common, stored once: the reports of a choice differ in a few rows, and the periods
 * that begin before the portfolio draw the same days. Only what is equal to the byte is shared, and each answer is put
 * together again and compared before the site is made. The app puts it together in `demoBackend.ts`.
 */
import {createHash} from 'node:crypto';
import {copyFileSync, readFileSync, writeFileSync} from 'node:fs';
import path from 'node:path';
import {gunzipSync, gzipSync} from 'node:zlib';

/** Under this many characters a file of its own weighs more than the copy, and the page waits for one more. */
const LEAST = 4000;
/** How deep a part may stand: the points of a layer of an analysis are `items / 0 / output / subjects`. */
const DEEPEST = 4;

/** @typedef {{answer: any, pieces: Array<[Array<string | number>, string]>}} Split An answer with `null` where each piece goes. */

const digest = (/** @type {string} */ text) => createHash('sha256').update(text).digest('hex').slice(0, 16);
const textOf = (/** @type {string} */ file) => gunzipSync(readFileSync(file)).toString('utf8');

/**
 * Every part big enough of an answer, from the outside in; `take` says whether it is a piece, and then nothing inside it is.
 * @param {any} node
 * @param {(text: string, at: Array<string | number>) => boolean} take
 * @param {Array<string | number>} [at]
 * @returns {any} The answer without its pieces.
 */
function walk(node, take, at = []) {
    if (node === null || typeof node !== 'object') return node;
    if (at.length > 0) {
        const text = JSON.stringify(node);
        if (text.length < LEAST) return node;
        if (take(text, at)) return null;
    }
    if (at.length === DEEPEST) return node;
    if (Array.isArray(node)) return node.map((one, index) => walk(one, take, [...at, index]));
    return Object.fromEntries(Object.entries(node).map(([name, one]) => [name, walk(one, take, [...at, name])]));
}

/** The answer as it was. @param {Split} split @param {(file: string) => any} read */
export function join({answer, pieces}, read) {
    const whole = structuredClone(answer);
    for (const [at, file] of pieces) {
        const last = /** @type {string | number} */ (at.at(-1));
        at.slice(0, -1).reduce((node, step) => node[step], whole)[last] = read(file);
    }
    return whole;
}

/**
 * Writes the recorded files in `folder`, with what they share in files of its own.
 * @param {string[]} files The recorded files, each once.
 * @param {string} folder
 * @returns {Map<string, string>} The file each one is in now: `*.split.json.gz` is to be put together (`SPLIT` of `demoBackend.ts`).
 */
export function writeAnswers(files, folder) {
    /** @type {Map<string, number>} */
    const times = new Map();
    for (const file of files)
        walk(JSON.parse(textOf(file)), (text) => {
            const name = digest(text);
            times.set(name, (times.get(name) ?? 0) + 1);
            return false;
        });

    /** @type {Map<string, string>} */
    const written = new Map();
    for (const file of files) {
        const name = path.basename(file);
        const split = name.replace('.json.gz', '.split.json.gz');
        const whole = textOf(file);
        /** @type {Split['pieces']} */
        const pieces = [];
        const answer = walk(JSON.parse(whole), (text, at) => {
            const piece = `${digest(text)}.json.gz`;
            if ((times.get(digest(text)) ?? 0) < 2) return false;
            writeFileSync(path.join(folder, piece), gzipSync(text, {level: 9}));
            pieces.push([at, piece]);
            return true;
        });
        if (pieces.length === 0) {
            copyFileSync(file, path.join(folder, name));
            written.set(file, name);
            continue;
        }
        writeFileSync(path.join(folder, split), gzipSync(JSON.stringify({answer, pieces}), {level: 9}));
        const again = join(JSON.parse(textOf(path.join(folder, split))), (piece) => JSON.parse(textOf(path.join(folder, piece))));
        if (JSON.stringify(again) !== whole) throw new Error(`${name}: put together again, it is not the answer that was recorded`);
        written.set(file, split);
    }
    return written;
}
