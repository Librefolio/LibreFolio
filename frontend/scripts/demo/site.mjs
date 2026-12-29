/** The static demo: the app's demo build and the recorded answers, as one folder a static host can serve. No backend. */
import {copyFileSync, cpSync, createReadStream, existsSync, mkdirSync, readFileSync, rmSync, statSync, writeFileSync} from 'node:fs';
import {createServer} from 'node:http';
import path from 'node:path';
import {gzipSync} from 'node:zlib';
import {DEMO_SCRIPTS, manifestScript} from './build.mjs';
import {shownCurrencies} from './currencies.mjs';
import {copyIcons} from './icons.mjs';
import {markedIndexes} from './indexes.mjs';
import {isOfHiddenPair, shownPairs} from './pairs.mjs';
import {CURRENCIES, PORTFOLIO_PERIODS} from './parts.mjs';
import {writeAnswers} from './pieces.mjs';
import {checkPlans} from './plans.mjs';
import {digest, readRecording} from './recording.mjs';
import {weightedSets} from './weights.mjs';

/** @type {Record<string, string>} */
const TYPES = {'.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.svg': 'image/svg+xml', '.png': 'image/png', '.woff2': 'font/woff2', '.txt': 'text/plain', '.gz': 'application/gzip'};

/**
 * Writes the site in `folder`, from nothing, and returns its manifest with the versions of the app that were recorded.
 * @param {{folder: string, app: string, sections: string[], api: string, tools: Record<string, string>, missing?: string[]}} parts `app`: the demo build (`front build --demo`).
 *   `api`: the fingerprint of the API that build was made for; another one than the recording's stops here. `tools`: the contract each of its Tools has.
 *   `missing`: the parts the recording lacks, written in the site for whoever publishes it.
 */
export async function writeSite({folder, app, sections, api, tools, missing = []}) {
    const page = path.join(app, '200.html');
    if (!existsSync(page) || !readFileSync(page, 'utf8').includes(DEMO_SCRIPTS)) throw new Error(`${app} is not a build of the demo: make one with ./dev.py front build --demo`);
    const recording = readRecording(sections, api);
    const {recordedOn, periods, refusals, versions, api: recordedApi} = recording;
    const answers = Object.fromEntries(Object.entries(recording.answers).filter(([key]) => !isOfHiddenPair(key)));
    if (recordedApi !== api) throw new Error('The API changed after the recording: record the demo again');
    checkPlans(recording, tools);

    rmSync(folder, {recursive: true, force: true});
    cpSync(app, folder, {recursive: true, filter: (file) => !file.endsWith('.map')});
    copyIcons(folder);
    mkdirSync(path.join(folder, 'demo/answers'), {recursive: true});
    // Named after its content: two sections with the same answer share its file.
    const once = new Map(Object.values(answers).map((file) => [path.basename(file), file]));
    const written = writeAnswers([...once.values()], path.join(folder, 'demo/answers'));
    const named = Object.entries(answers).map(([key, file]) => [key, written.get(once.get(path.basename(file)) ?? file)]);
    // The only answers the site changes: two lists whose other entries would lead to figures nobody recorded.
    for (const {key, answer} of [shownPairs(answers) ?? [], shownCurrencies(answers)].flat()) {
        const text = JSON.stringify(answer);
        const name = `${digest(text)}.json.gz`;
        writeFileSync(path.join(folder, 'demo/answers', name), gzipSync(text, {level: 9}));
        named.push([key, name]);
    }
    const manifest = {recordedOn, periods, portfolioPeriods: PORTFOLIO_PERIODS, currencies: CURRENCIES, indexes: markedIndexes(answers), weightSets: weightedSets(answers), refusals, answers: Object.fromEntries(named)};
    writeFileSync(path.join(folder, 'demo/manifest.js'), manifestScript(manifest));
    // A host lets a browser keep a file for some minutes. Kept from the site before, the manifest would name answers that are gone:
    // its address changes with it, and so does the script's.
    const scripts = DEMO_SCRIPTS.replaceAll(/src="\/([^"]+)"/g, (_all, file) => `src="/${file}?v=${digest(readFileSync(path.join(folder, file), 'utf8'))}"`);
    for (const name of ['200.html', 'index.html'].map((one) => path.join(folder, one)).filter((one) => existsSync(one))) writeFileSync(name, readFileSync(name, 'utf8').replace(DEMO_SCRIPTS, scripts));
    // A static host gives `404.html` for an address it has no file for, and must not filter the folders that begin with «_».
    copyFileSync(path.join(folder, '200.html'), path.join(folder, '404.html'));
    writeFileSync(path.join(folder, '.nojekyll'), '');
    // The bar reads it at every visit: whoever publishes the site writes its links there, without a new recording.
    writeFileSync(path.join(folder, 'demo/links.json'), '{}');
    writeFileSync(path.join(folder, 'demo/recording.json'), JSON.stringify({recordedOn, api, versions, missing}));
    return {manifest, versions};
}

/**
 * A plain file server, as a static host is: unknown pages get `200.html`, and `/api/` does not exist.
 * @param {string} folder
 * @param {number} [port] 0: any free one.
 */
export async function serveSite(folder, port = 0) {
    /** @type {string[]} */
    const apiCalls = [];
    const server = createServer((request, response) => {
        const {pathname} = new URL(request.url ?? '/', 'http://demo.invalid');
        if (pathname.startsWith('/api/')) {
            apiCalls.push(`${request.method} ${pathname}`);
            response.writeHead(502).end();
            return;
        }
        const wanted = path.normalize(path.join(folder, decodeURIComponent(pathname)));
        const inside = wanted.startsWith(folder + path.sep) && existsSync(wanted) && statSync(wanted).isFile();
        if (!inside && path.extname(pathname) !== '') {
            response.writeHead(404).end();
            return;
        }
        const file = inside ? wanted : path.join(folder, '200.html');
        response.writeHead(200, {'content-type': TYPES[path.extname(file)] ?? 'application/octet-stream', 'cache-control': 'no-store'});
        createReadStream(file).pipe(response);
    });
    await new Promise((done, fail) => server.once('error', fail).listen(port, '127.0.0.1', () => done(undefined)));
    const address = /** @type {import('node:net').AddressInfo} */ (server.address());
    return {
        origin: `http://127.0.0.1:${address.port}`,
        apiCalls,
        close: () => new Promise((done) => (server.closeAllConnections(), server.close(done))),
    };
}
