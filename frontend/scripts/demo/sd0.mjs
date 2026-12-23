/**
 * SD-0, the proof of the static demo, in one command: records the Dashboard from the test backend in two periods, weighs
 * what the whole demo would hold, stops the backend, opens the static copy on three different days, and takes the photos
 * of the two Dashboards.
 *
 *     ~/.cache/librefolio-test-tmp/heavy.sh node frontend/scripts/demo/sd0.mjs
 *
 * It starts from nothing at each run: the test database is filled again and the output folder rewritten. `--replay-only`
 * repeats what comes after the recording, from the last one, without a backend. Exit code 1: a check of the report says no.
 */
import {execFileSync} from 'node:child_process';
import {existsSync, mkdirSync, rmSync, writeFileSync} from 'node:fs';
import path from 'node:path';
import {chromium} from '@playwright/test';
import {DATA_DIR, FRONTEND, LANE, OUT, PORT, ROOT, assertPortFree, devpy, loadDemoModules, readJson, say, startBackend, writeJson} from './lane.mjs';
import {record} from './record.mjs';
import {replay, takePhotos} from './replay.mjs';
import {verdict, writeReport} from './report.mjs';
import {serveSite, writeSite} from './site.mjs';
import {weighDemo} from './weigh.mjs';

const RECORDING = path.join(OUT, 'work/recording.json');
const replayOnly = process.argv.includes('--replay-only');
const began = Date.now();
/** What must be closed whatever happens, last opened first. */
const open = [];

async function closeAll() {
    while (open.length > 0)
        await open
            .pop()()
            .catch((error) => say(`while closing: ${error}`));
}
for (const signal of ['SIGINT', 'SIGTERM']) {
    process.once(signal, () => {
        say(`${signal}: closing`);
        void closeAll().finally(() => process.exit(130));
    });
}

async function recordAndWeigh(browser, demo) {
    await assertPortFree(PORT);
    await devpy(['test', '--test-port', String(PORT), '--data-dir', DATA_DIR, 'db', 'populate', '--force'], 'populate.log');
    await devpy(['server', '--test', '--build-only', '--port', String(PORT), '--data-dir', DATA_DIR], 'build.log');
    say('starting the test backend');
    const backend = await startBackend();
    open.push(backend.stop);
    const recordedOn = demo.localIso(new Date());
    say(`recording the Dashboard of ${recordedOn}`);
    const live = await record(browser, demo, recordedOn);
    // Kept before the weighing: a failure there does not cost the recording.
    const {captured, ask, close, ...recording} = live;
    writeJson(RECORDING, recording);
    say('weighing the whole demo');
    recording.weights = await weighDemo(demo, live);
    await close();
    if (demo.localIso(new Date()) !== recordedOn) throw new Error('Midnight passed during the recording: its days are mixed. Run it again');
    writeJson(RECORDING, recording);
    open.pop();
    await backend.stop();
    await assertPortFree(PORT);
    say('backend stopped, port free');
    return recording;
}

/** Site A of S6: the gallery's snapshot answers every report, moved so that its last day is the recording's. */
function withSnapshot(demo, recording) {
    const snapshot = readJson(path.join(FRONTEND, 'e2e/dashboard-report.json'));
    const days = [];
    const look = (node) => {
        if (typeof node === 'string') {
            const day = demo.dayOf(node);
            if (day) days.push(day);
        } else if (node !== null && typeof node === 'object') Object.values(node).forEach(look);
    };
    look(snapshot);
    const last = days.reduce((latest, day) => (day > latest ? day : latest));
    const moved = demo.shiftDates(snapshot, demo.daysBetween(last, recording.recordedOn));
    return {...recording, answers: Object.fromEntries(Object.entries(recording.answers).map(([key, answer]) => [key, key.startsWith(`POST ${demo.REPORT} `) ? moved : answer]))};
}

async function siteOf(name, recording) {
    const folder = path.join(OUT, name);
    await writeSite(folder, recording);
    const site = await serveSite(folder);
    open.push(site.close);
    return site;
}

async function main() {
    if (!replayOnly) rmSync(OUT, {recursive: true, force: true});
    mkdirSync(path.join(OUT, 'work'), {recursive: true});
    if (replayOnly && !existsSync(RECORDING)) throw new Error(`No recording in ${RECORDING}: run without --replay-only first`);
    const demo = await loadDemoModules();
    const browser = await chromium.launch();
    open.push(() => browser.close());

    const recording = replayOnly ? readJson(RECORDING) : await recordAndWeigh(browser, demo);
    say('writing the two static sites');
    const testSite = await siteOf('site-test-database', recording);
    const snapshotSite = await siteOf('site-gallery-snapshot', withSnapshot(demo, recording));

    say('opening the demo with no backend');
    const visits = await replay(browser, demo, testSite, recording);
    const apiCalls = [...testSite.apiCalls];
    say('taking the photos of the two Dashboards');
    const photos = await takePhotos(
        browser,
        demo,
        [
            {name: 'a-galleria', title: 'A. Istantanea della galleria', site: snapshotSite},
            {name: 'b-database-di-prova', title: 'B. Database di prova', site: testSite},
        ],
        recording.recordedOn,
        path.join(OUT, 'photos'),
    );

    const head = execFileSync('git', ['-C', ROOT, 'rev-parse', '--short', 'HEAD'], {encoding: 'utf8'}).trim();
    const proof = {recording, weights: recording.weights, visits, apiCalls, photos, took: (Date.now() - began) / 1000, head};
    writeFileSync(path.join(OUT, 'report.md'), writeReport(proof));
    const {answers, ...light} = recording;
    writeJson(path.join(OUT, 'report.json'), {...proof, recording: {...light, questions: Object.keys(answers)}});
    const checks = verdict(proof);
    for (const [name, ok] of checks) say(`${{true: 'yes', false: 'NO', known: 'known'}[ok].padEnd(5)}  ${name}`);
    say(`report: ${path.join(OUT, 'report.md')} (logs in ${LANE})`);
    return checks.every(([, ok]) => ok !== false) ? 0 : 1;
}

let code = 1;
try {
    code = await main();
} catch (error) {
    say(`FAILED: ${error.stack ?? error}`);
} finally {
    await closeAll();
}
process.exit(code);
