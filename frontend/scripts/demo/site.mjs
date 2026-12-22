/** The static demo: the app's build, the recorded answers, and the script that puts them together. No backend. */
import {createReadStream, cpSync, existsSync, mkdirSync, readFileSync, rmSync, statSync, writeFileSync} from 'node:fs';
import {createServer} from 'node:http';
import path from 'node:path';
import {FRONTEND, bundleBoot, writeJson} from './lane.mjs';

const BUILD = path.join(FRONTEND, 'build');
const TYPES = {'.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.svg': 'image/svg+xml', '.png': 'image/png', '.woff2': 'font/woff2', '.txt': 'text/plain'};

/** `answers` maps a question's key to its answer. Equal answers share a file. Returns the manifest. */
export async function writeSite(folder, {recordedOn, periods, answers}) {
    rmSync(folder, {recursive: true, force: true});
    mkdirSync(folder, {recursive: true});
    cpSync(BUILD, folder, {recursive: true, filter: (file) => !file.endsWith('.map')});

    const files = new Map();
    const manifest = {recordedOn, periods, answers: {}};
    for (const [key, answer] of Object.entries(answers)) {
        const text = JSON.stringify(answer);
        if (!files.has(text)) {
            const name = `${String(files.size + 1).padStart(4, '0')}.json`;
            files.set(text, name);
            writeJson(path.join(folder, 'demo/answers', name), answer);
        }
        manifest.answers[key] = files.get(text);
    }
    // Written inside a <script>: «<» would close it early.
    const literal = JSON.stringify(manifest).replaceAll('<', '\\u003c');
    writeFileSync(path.join(folder, 'demo/boot.js'), `globalThis.__LF_DEMO_MANIFEST__=${literal};\n${await bundleBoot()}`);
    for (const page of ['200.html', 'index.html']) {
        const file = path.join(folder, page);
        if (!existsSync(file)) continue;
        const html = readFileSync(file, 'utf8');
        const head = '<meta charset="utf-8" />';
        if (!html.includes(head)) throw new Error(`${page}: no «${head}», where the demo's script goes`);
        writeFileSync(file, html.replace(head, `${head}\n<script src="/demo/boot.js"></script>`));
    }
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
