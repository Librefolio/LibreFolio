/**
 * The runtime lane of the demo's proof: its folders, its test backend and the small tools the steps share.
 *
 * The backend is always the test one, on the lane's own port and data folder. It is a child of this process and is
 * stopped by its own process group: nothing here looks for a process by name.
 */
import {spawn} from 'node:child_process';
import {randomBytes} from 'node:crypto';
import {createWriteStream, mkdirSync, readFileSync, writeFileSync} from 'node:fs';
import {createServer} from 'node:net';
import {homedir} from 'node:os';
import path from 'node:path';
import {fileURLToPath, pathToFileURL} from 'node:url';
import {gzipSync} from 'node:zlib';
import {build} from 'esbuild';

export const FRONTEND = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
export const ROOT = path.dirname(FRONTEND);
export const LANE = path.join(homedir(), '.cache/librefolio-test-tmp/r15-sd0');
export const DATA_DIR = path.join(LANE, 'data');
export const OUT = path.join(LANE, 'demo');
export const PORT = 6225;
export const BACKEND = `http://127.0.0.1:${PORT}`;

// The browser's own temporary files too: /tmp is a RAM disk on this machine.
mkdirSync(LANE, {recursive: true});
process.env.TMPDIR = LANE;
const PIPENV = {PIPENV_CUSTOM_VENV_NAME: 'LibreFolio-SAUMUTtc', PIPENV_DONT_LOAD_ENV: '1', TMPDIR: LANE};

export const say = (text) => console.log(`[sd0 ${new Date().toTimeString().slice(0, 8)}] ${text}`);
export const sleep = (ms) => new Promise((done) => setTimeout(done, ms));
export const readJson = (file) => JSON.parse(readFileSync(file, 'utf8'));

export function writeJson(file, value) {
    mkdirSync(path.dirname(file), {recursive: true});
    writeFileSync(file, JSON.stringify(value));
}

/** Files, bytes on disk and bytes once compressed, as a web server would send them. */
export function weigh(texts) {
    const sizes = texts.map((text) => Buffer.from(text));
    return {files: sizes.length, raw: sizes.reduce((sum, one) => sum + one.length, 0), gzip: sizes.reduce((sum, one) => sum + gzipSync(one).length, 0)};
}

function start(args, log, env = {}) {
    mkdirSync(LANE, {recursive: true});
    const child = spawn('pipenv', ['run', 'python', 'dev.py', ...args], {cwd: ROOT, env: {...process.env, ...PIPENV, ...env}, detached: true, stdio: ['ignore', 'pipe', 'pipe']});
    const file = createWriteStream(path.join(LANE, log));
    child.stdout.pipe(file, {end: false});
    child.stderr.pipe(file, {end: false});
    return child;
}

export async function devpy(args, log) {
    say(`dev.py ${args.join(' ')} → ${log}`);
    const child = start(args, log);
    const code = await new Promise((done, fail) => child.on('error', fail).on('close', done));
    if (code !== 0) throw new Error(`dev.py ${args[0]} ended with ${code}: read ${path.join(LANE, log)}`);
}

/** Refuses a port somebody else holds: another lane's server is never stopped. */
export async function assertPortFree(port) {
    for (const host of ['127.0.0.1', '0.0.0.0']) {
        await new Promise((done, fail) => {
            const probe = createServer();
            probe.once('error', () => fail(new Error(`Port ${port} is taken (${host}): stop its owner first`)));
            probe.listen(port, host, () => probe.close(done));
        });
    }
}

export async function startBackend() {
    await assertPortFree(PORT);
    const token = randomBytes(16).toString('hex');
    const child = start(['server', '--test', '--no-reload', '--no-scheduler', '--host', '127.0.0.1', '--port', String(PORT), '--data-dir', DATA_DIR], 'server.log', {LIBREFOLIO_TEST_LANE_ID: token});
    let ended = false;
    const closed = new Promise((done) => child.on('close', done).on('error', done)).then(() => (ended = true));
    const signal = (name) => {
        try {
            process.kill(-child.pid, name);
        } catch {
            /* the group is gone */
        }
    };
    const stop = async () => {
        if (ended) return;
        signal('SIGTERM');
        await Promise.race([closed, sleep(20_000)]);
        if (!ended) {
            signal('SIGKILL');
            await closed;
        }
    };
    const url = `${BACKEND}/api/v1/system/test-lane-health?token=${token}`;
    for (let waited = 0; waited < 300; waited++) {
        if (ended) throw new Error(`The test backend stopped while starting: read ${path.join(LANE, 'server.log')}`);
        const ready = await fetch(url).then(
            (answer) => answer.ok,
            () => false,
        );
        if (ready) return {stop};
        await sleep(1000);
    }
    await stop();
    throw new Error('The test backend was not ready in 300 s');
}

const bundle = (entry, options) => build({entryPoints: [entry], bundle: true, write: false, target: 'es2022', alias: {$lib: path.join(FRONTEND, 'src/lib')}, logLevel: 'warning', ...options});

/** The demo's own modules, for Node: the recorder names a question with the code the demo reads it with. */
export async function loadDemoModules() {
    const entry = `export * from '$lib/features/demo/demoCalendar'; export * from '$lib/features/demo/demoQuestion'; export {READS_BY_POST} from '$lib/features/demo/demoBackend'; export {calendarReturnRangeDays, calendarReturnWindowDays, DEFAULT_CALENDAR_RETURN_WINDOW, largestCalendarReturnPresetFor} from '$lib/components/charts/calendarReturnWindow'; export {addDays, addMonths, daysBetween, localIso} from '$lib/utils/dateOnly';`;
    const {outputFiles} = await bundle(undefined, {entryPoints: undefined, stdin: {contents: entry, resolveDir: FRONTEND, loader: 'ts'}, format: 'esm', platform: 'node'});
    const file = path.join(OUT, 'work/demo-modules.mjs');
    mkdirSync(path.dirname(file), {recursive: true});
    writeFileSync(file, outputFiles[0].text);
    return import(`${pathToFileURL(file).href}?${Date.now()}`);
}

export async function bundleBoot() {
    const {outputFiles} = await bundle(path.join(FRONTEND, 'src/lib/features/demo/demoBoot.ts'), {format: 'iife', platform: 'browser', minify: true});
    return outputFiles[0].text;
}
