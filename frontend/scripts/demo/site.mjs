/** The static demo: the app's build, the recorded answers, and the script that puts them together. No backend. */
import {createReadStream, cpSync, existsSync, mkdirSync, rmSync, statSync, writeFileSync} from 'node:fs';
import {createServer} from 'node:http';
import path from 'node:path';
import {answerFiles, manifestScript, prepareDemoSite} from './build.mjs';
import {FRONTEND} from './lane.mjs';

const BUILD = path.join(FRONTEND, 'build');
const TYPES = {'.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.svg': 'image/svg+xml', '.png': 'image/png', '.woff2': 'font/woff2', '.txt': 'text/plain'};

/**
 * The build and the recording, as one site. `rewrite` is what a public demo shows in place of each answer (SD-1's
 * `showcase`), here and not while recording: a page that received rewritten codes would send them to the live app. The SD-0
 * proof passes none, as it compares the demo's text with the live one. Returns the manifest.
 */
export async function writeSite(folder, {recordedOn, periods, startTolerance, refusals = {}, answers}, rewrite = undefined) {
    rmSync(folder, {recursive: true, force: true});
    mkdirSync(folder, {recursive: true});
    cpSync(BUILD, folder, {recursive: true, filter: (file) => !file.endsWith('.map')});

    const recorded = answerFiles({answers, refusals}, rewrite);
    mkdirSync(path.join(folder, 'demo/answers'), {recursive: true});
    for (const [name, text] of recorded.files) writeFileSync(path.join(folder, 'demo/answers', name), text);
    const manifest = {recordedOn, periods, startTolerance, refusals: recorded.refusals, answers: recorded.answers};
    await prepareDemoSite(folder);
    writeFileSync(path.join(folder, 'demo/manifest.js'), manifestScript(manifest));
    return manifest;
}

/** A plain file server, as a static host is: unknown pages get `200.html`, and `/api/` does not exist. */
export async function serveSite(folder) {
    const apiCalls = [];
    const server = createServer((request, response) => {
        const {pathname} = new URL(request.url, 'http://demo.invalid');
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
    await new Promise((done, fail) => server.once('error', fail).listen(0, '127.0.0.1', done));
    return {
        origin: `http://127.0.0.1:${server.address().port}`,
        apiCalls,
        close: () => new Promise((done) => (server.closeAllConnections(), server.close(done))),
    };
}
