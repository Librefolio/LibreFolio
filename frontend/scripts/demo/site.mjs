/** The static demo: the app's demo build and the recorded answers, as one folder a static host can serve. No backend. */
import {cpSync, createReadStream, existsSync, mkdirSync, readFileSync, rmSync, statSync, writeFileSync} from 'node:fs';
import {createServer} from 'node:http';
import path from 'node:path';
import {gzipSync} from 'node:zlib';
import {APP_PAGE, DEMO_PREFIX, DEMO_SCRIPTS, manifestScript} from './build.mjs';
import {shownCurrencies} from './currencies.mjs';
import {copyIcons} from './icons.mjs';
import {markedIndexes} from './indexes.mjs';
import {demoPages, writePages} from './pages.mjs';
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
    const built = path.join(app, APP_PAGE);
    if (!existsSync(built) || !readFileSync(built, 'utf8').includes(DEMO_SCRIPTS)) throw new Error(`${app} is not a build of the demo: make one with ./dev.py front build --demo`);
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
    const scripts = DEMO_SCRIPTS.replaceAll(/src="([^"]+)"/g, (_all, address) => `src="${address}?v=${digest(readFileSync(path.join(folder, address.slice(DEMO_PREFIX.length)), 'utf8'))}"`);
    const page = path.join(folder, APP_PAGE);
    writeFileSync(page, readFileSync(page, 'utf8').replace(DEMO_SCRIPTS, scripts));
    writePages(folder, await demoPages(answers));
    rmSync(page);
    // GitHub Pages must not filter the folders that begin with «_».
    writeFileSync(path.join(folder, '.nojekyll'), '');
    // The bar reads it at every visit: whoever publishes the site writes its links there, without a new recording.
    writeFileSync(path.join(folder, 'demo/links.json'), '{}');
    writeFileSync(path.join(folder, 'demo/recording.json'), JSON.stringify({recordedOn, api, versions, missing}));
    return {manifest, versions};
}

/** The guide beside the demo, as far as a visit needs it: a page that says it is not the demo. */
const GUIDE_PAGE = '<!doctype html><title>The guide</title><h1 data-testid="the-guide">The guide</h1>';
const GUIDE = path.posix.dirname(DEMO_PREFIX);

/**
 * The file GitHub Pages gives for an address of the folder: the file itself, the one with `.html`, or a folder's page; the
 * folder's address first gets its «/». Undefined where there is none.
 * @param {string} folder
 * @param {string} pathname
 * @returns {{file: string} | {goTo: string} | undefined}
 */
export function hosted(folder, pathname) {
    const wanted = path.join(folder, decodeURIComponent(pathname));
    if (wanted !== folder && !wanted.startsWith(folder + path.sep)) return undefined;
    const isFile = (/** @type {string} */ file) => existsSync(file) && statSync(file).isFile();
    if (pathname.endsWith('/')) return isFile(path.join(wanted, 'index.html')) ? {file: path.join(wanted, 'index.html')} : undefined;
    if (pathname !== '' && isFile(wanted)) return {file: wanted};
    if (pathname !== '' && isFile(`${wanted}.html`)) return {file: `${wanted}.html`};
    return isFile(path.join(wanted, 'index.html')) ? {goTo: `${pathname}/`} : undefined;
}

/**
 * A plain file server that does as GitHub Pages: the demo in its folder of the guide's site, and nothing for any other
 * address, `/api/` included.
 * @param {string} folder
 * @param {number} [port] 0: any free one.
 */
export async function serveSite(folder, port = 0) {
    /** @type {string[]} */
    const apiCalls = [];
    const server = createServer((request, response) => {
        const {pathname, search} = new URL(request.url ?? '/', 'http://demo.invalid');
        if (pathname.startsWith('/api/')) apiCalls.push(`${request.method} ${pathname}`);
        const isDemo = pathname === DEMO_PREFIX || pathname.startsWith(`${DEMO_PREFIX}/`);
        const found = isDemo ? hosted(folder, pathname.slice(DEMO_PREFIX.length)) : undefined;
        if (found && 'goTo' in found) response.writeHead(301, {location: DEMO_PREFIX + found.goTo + search}).end();
        else if (found) {
            response.writeHead(200, {'content-type': TYPES[path.extname(found.file)] ?? 'application/octet-stream', 'cache-control': 'no-store'});
            createReadStream(found.file).pipe(response);
        } else if (!isDemo && (pathname === GUIDE || pathname.startsWith(`${GUIDE}/`))) response.writeHead(200, {'content-type': TYPES['.html']}).end(GUIDE_PAGE);
        else response.writeHead(404).end();
    });
    await new Promise((done, fail) => server.once('error', fail).listen(port, '127.0.0.1', () => done(undefined)));
    const address = /** @type {import('node:net').AddressInfo} */ (server.address());
    return {
        origin: `http://127.0.0.1:${address.port}`,
        /** Where the demo opens. */
        address: `http://127.0.0.1:${address.port}${DEMO_PREFIX}/`,
        apiCalls,
        close: () => new Promise((done) => (server.closeAllConnections(), server.close(done))),
    };
}
