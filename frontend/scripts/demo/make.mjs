/**
 * The static demo, ready to open: `demo-site/`, from the demo build and the recording. Then, with `--serve`, a plain file
 * server on this computer, with no backend, until Ctrl+C. `--serve` alone opens a site already made.
 *
 *     node frontend/scripts/demo/make.mjs [--list | --pick | --outcome] [<category> [<part>]] [--currency EUR] [--filter text]
 *     node frontend/scripts/demo/make.mjs [--new [--some]] [--make] [--serve]
 *
 * A demo is made with the parts there are; the missing ones are named, and the command exits 3. `--new`
 * throws the recording away, before a new test database; with `--some`, only if no part of it is still good.
 */
import {existsSync, readdirSync, readFileSync, rmSync, statSync} from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {parseArgs} from 'node:util';
import {MOST_BYTES, snapshotProblems, weightProblems} from './checks.mjs';
import {toolFingerprints} from './plans.mjs';
import {CATEGORIES, LEFT_OUT, oldParts, partFolder, PARTS, partsOnDisk, pickParts} from './parts.mjs';
import {marksOf, privacyProblems, thisComputer} from './privacy.mjs';
import {apiFingerprint, readIndex, readRecording} from './recording.mjs';
import {serveSite, writeSite} from './site.mjs';

const FRONTEND = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const SITE = path.join(FRONTEND, 'demo-site');
/** The exit code of a demo made with parts missing (`dev.py` reads it). */
const PARTIAL = 3;
const RECORDING = path.join(FRONTEND, 'demo-recording');
const text = (/** @type {string} */ name) => readFileSync(path.join(FRONTEND, 'src/lib/api', name), 'utf8');

const flag = /** @type {const} */ ({type: 'boolean', default: false});
const {
    values: options,
    positionals: [category = 'all', part],
} = parseArgs({allowPositionals: true, options: {list: flag, pick: flag, outcome: flag, new: flag, some: flag, make: flag, serve: flag, currency: {type: 'string'}, filter: {type: 'string'}}});
/** The folders the app works in, whichever this one was started with. */
const FOLDERS = [path.dirname(FRONTEND), ...['LIBREFOLIO_TEST_DATA_DIR', 'LIBREFOLIO_DATA_DIR'].flatMap((name) => (process.env[name] ? [path.resolve(path.dirname(FRONTEND), process.env[name])] : []))];
const listed = (/** @type {string[]} */ lines) => lines.map((line) => `\n  ${line}`).join('');

const now = () => ({recordedOn: new Date().toLocaleDateString('sv'), api: apiFingerprint(text('openapi.json'))});

/** The parts the command names, every one when it names none; or it stops here. */
function chosen() {
    try {
        return pickParts({category, part, currency: options.currency, filter: options.filter});
    } catch (error) {
        console.error(`❌ ${error instanceof Error ? error.message : error}`);
        process.exit(1);
    }
}

// What Playwright's `--grep` takes, for exactly those parts.
if (options.pick)
    console.log(
        ` (${chosen()
            .map(({name}) => name)
            .join('|')})$`,
    );
if (options.list) {
    const {recorded} = partsOnDisk(RECORDING);
    const old = oldParts(RECORDING, now());
    const mark = (/** @type {string} */ name) => (old.includes(name) ? '🕰️' : recorded.includes(name) ? '✅' : '▫️');
    console.log(`🎬 The parts of the demo (✅ recorded, 🕰️ of another day, API or database, ▫️ not recorded):${listed(chosen().map(({name}) => `${mark(name)} ${name}`))}`);
    console.log(`🚫 Left out by choice:${listed(Object.entries(LEFT_OUT).map(([name, reason]) => `${name}: ${reason}`))}`);
}
if (options.outcome) {
    const {recorded, untouched} = partsOnDisk(RECORDING);
    const lines = chosen().flatMap(({name}) => {
        const file = path.join(RECORDING, 'reports', `${path.basename(partFolder(RECORDING, name))}.json`);
        if (untouched.includes(name) && !existsSync(file)) return [`➖ ${name}: not recorded, no run has started it`];
        /** @type {{seconds?: number, problems?: string[], differences?: string[], refused?: string[]}} */
        const {seconds, problems = [], differences = [], refused = []} = existsSync(file) ? JSON.parse(readFileSync(file, 'utf8')) : {problems: ['it did not finish: no report']};
        const took = seconds ? ` · ${(seconds / 60).toFixed(1)} min` : '';
        if (recorded.includes(name)) return [`✅ ${name}${took}`];
        const reasons = [...problems, ...refused, ...differences];
        return [`❌ ${name}${took}`, ...reasons.slice(0, 15).map((reason) => `     ${reason.slice(0, 300)}`), ...(reasons.length > 15 ? [`     … and ${reasons.length - 15} more: ${path.relative(process.cwd(), file)}`] : [])];
    });
    console.log(`🎬 How each part ended:${listed(lines)}`);
    // An answer two parts have is one file, and counts once: in the first category, and in the total.
    const seen = new Set();
    let questions = 0;
    const weights = Object.keys(CATEGORIES).flatMap((name) => {
        let sum = 0;
        for (const one of recorded.filter((part) => part.startsWith(`${name} `))) {
            const {answers = {}} = readIndex(partFolder(RECORDING, one)) ?? {};
            questions += Object.keys(answers).length;
            for (const file of Object.values(answers)) {
                if (seen.has(file)) continue;
                seen.add(file);
                sum += statSync(path.join(partFolder(RECORDING, one), file)).size;
            }
        }
        return sum > 0 ? [{name, sum}] : [];
    });
    const megabytes = (/** @type {number} */ bytes) => `${(bytes / 1e6).toFixed(1)} MB`;
    console.log(
        `⚖️ The answers recorded so far, before their common parts are joined (the whole site may weigh ${megabytes(MOST_BYTES)}):${listed([...weights.map(({name, sum}) => `${name}: ${megabytes(sum)}`), `total: ${megabytes(weights.reduce((sum, one) => sum + one.sum, 0))}, ${questions} questions in ${seen.size} files`])}`,
    );
}
if (options.new) {
    // The parts go with the database they were recorded from, and it is about to be made again.
    const {recorded} = partsOnDisk(RECORDING);
    const good = recorded.length - oldParts(RECORDING, now()).length;
    if (options.some && good > 0) {
        console.error(`❌ Nothing was done: a new test database would void the ${good} parts recorded today\n👉 Add --no-populate to keep them, or record every part`);
        process.exit(1);
    }
    rmSync(RECORDING, {recursive: true, force: true});
}
if (options.make) {
    try {
        await make();
    } catch (error) {
        console.error(`❌ The demo was not made: ${error instanceof Error ? error.message : error}`);
        process.exit(1);
    }
}

async function make() {
    const {recorded, missing} = partsOnDisk(RECORDING);
    const sections = recorded.map((name) => partFolder(RECORDING, name));
    const snapshots = snapshotProblems(readRecording(sections, now().api), JSON.parse(readFileSync(path.join(FRONTEND, 'e2e/dashboard-report.json'), 'utf8')));
    if (snapshots.length > 0) throw new Error(listed(snapshots.slice(0, 20)));
    const {manifest, versions} = await writeSite({
        folder: SITE,
        app: path.join(FRONTEND, 'build-demo'),
        sections,
        missing,
        api: now().api,
        // A plan that is not recorded is a missing part already.
        tools: Object.fromEntries(Object.entries(toolFingerprints(text('tool-contracts.openapi.json'))).filter(([tool]) => PARTS.some((one) => one.tool === tool && recorded.includes(one.name)))),
    });
    const bytes = readdirSync(SITE, {recursive: true, withFileTypes: true}).reduce((sum, entry) => (entry.isFile() ? sum + statSync(path.join(entry.parentPath, entry.name)).size : sum), 0);
    console.log(`✅ The demo is made: ${Object.keys(manifest.answers).length} answers, ${(bytes / 1e6).toFixed(1)} MB in ${path.relative(process.cwd(), SITE)}`);
    if (versions.length > 1) console.warn(`⚠️ Recorded by ${versions.length} versions of the app, so it cannot be published:${listed(versions)}`);
    const heavy = weightProblems(bytes);
    if (heavy.length > 0) throw new Error(heavy.join());
    const {marks, skipped} = marksOf(thisComputer(FOLDERS), text('../i18n/en.json') + readFileSync(path.join(FRONTEND, '../CHANGELOG.md'), 'utf8'));
    const telling = privacyProblems(SITE, marks);
    if (telling.length > 0) {
        // Left there, it could be published all the same.
        rmSync(SITE, {recursive: true, force: true});
        throw new Error(`the site speaks of this computer, and was thrown away:${listed([...telling.slice(0, 20), ...(telling.length > 20 ? [`… and ${telling.length - 20} more`] : [])])}`);
    }
    console.log(`🔒 Nothing in the site speaks of this computer${skipped.length > 0 ? `. Not looked for:${listed(skipped)}` : ''}`);
    if (missing.length === 0) return;
    console.warn(`⚠️ To look at, not to publish: ${missing.length} of ${PARTS.length} parts are not recorded:${listed(missing)}`);
    process.exitCode = PARTIAL;
}

if (options.serve) {
    if (!existsSync(path.join(SITE, 'demo/manifest.js'))) throw new Error('There is no demo to open yet: record it with ./dev.py mkdocs demo');
    const {address} = await serveSite(SITE, Number(process.env.LF_DEMO_PORT ?? 0));
    console.log(`🌍 The demo is open: ${address}\n👉 Ctrl+C to stop`);
}
