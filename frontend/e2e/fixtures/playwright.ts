/**
 * Barrel Playwright con raccolta di coverage JS.
 *
 * Gli spec importano da qui invece che da '@playwright/test'. Il modulo
 * ri-esporta gli stessi simboli, quindi per gli spec cambia solo il percorso.
 *
 * La raccolta è attiva solo con COVERAGE_JS=1 (impostato da
 * `./dev.py test --coverage js|all`): a flag spento la fixture esce subito e
 * la corsa normale non paga nulla.
 *
 * Architecture: each worker sums its tests' counters in one istanbul map and
 * writes it to one file per worker (`./js-coverage-sink.ts`); the report is
 * produced at the end of the run by `scripts/js-coverage-report.js`. It is the
 * scheme the backend follows with its `.coverage.<pid>` files and
 * `coverage combine`. Until 08/11/2026 the fixture wrote one file per test —
 * ~17 MB each, ~30 GB over a full run — because the V8-era accumulator had
 * reached 8 GB; why an istanbul map does not grow that way is in the sink.
 */
import {test as testBase, expect, request as playwrightRequest} from '@playwright/test';
import type {APIRequestContext, Browser, BrowserContext, Locator, Page, Request, Response} from '@playwright/test';
import {existsSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {TEST_USER} from './test-users';
import {cspCollectorEnabled, isKnown, loadBaseline, type CspViolation} from './csp';
import {collectPageErrors} from './pageErrors';
import {WorkerCoverageSink, TimingLog, addToTimeout, collectBeforeLeaving, giveMoreTime, installHandOver, parsePageRead, payloadBytes, readCoverageInPage, timingEnabled, timingRecord, type CoveragePayload, type PageRead} from './js-coverage-sink';

const COVERAGE_ON = process.env.COVERAGE_JS === '1';

/**
 * Is the build under test instrumented by `vite-plugin-istanbul`?
 *
 * The sentinel is written by `_ensure_frontend_build()`; timestamps cannot tell
 * the two *kinds* of build apart. Collecting does not depend on it: the
 * teardown reads `window.__coverage__` from whatever page carries one. It only
 * decides how an empty collection is read. On an instrumented build, a test
 * whose pages carry no counters (it opened no app page, or they had closed)
 * simply has nothing to add; on a plain build every collection is empty, and
 * `warnUninstrumentedOnce()` says so instead of letting a report of zero pass
 * for a measurement.
 */
const INSTRUMENTED_BUILD = (() => {
    if (!COVERAGE_ON) return false;
    try {
        return existsSync(new URL('../../build/.coverage-instrumented', import.meta.url));
    } catch {
        return false;
    }
})();

/** Where each worker writes the sum of its tests' `window.__coverage__` (`worker-<parallelIndex>-<pid>.json`). */
const E2E_COVERAGE_DIR = fileURLToPath(new URL('../../coverage-js/e2e-raw', import.meta.url));

/** `LF_COV_TIMING=1`: one line per test of what its collection cost, in `coverage-js/timing/` (measure only, project 71 step 3.6). */
const TIMING_ON = COVERAGE_ON && timingEnabled();
const E2E_TIMING_DIR = fileURLToPath(new URL('../../coverage-js/timing', import.meta.url));

/**
 * `LF_COV_COMPARE=1` (project 71 step 3.8, acceptance only): a second sink, fed the full objects of the same reads, writes
 * `coverage-js/e2e-raw-full/`, which no report reads; `scripts/js-coverage-probe.mjs compare` then holds the light sum to it.
 */
const COMPARE_ON = COVERAGE_ON && process.env.LF_COV_COMPARE === '1';
const E2E_FULL_DIR = fileURLToPath(new URL('../../coverage-js/e2e-raw-full', import.meta.url));

/**
 * The JS coverage collection's own time budget. Collecting is not the test's work: once the test is over, the
 * `jsCoverage` teardown reads `window.__coverage__` from every page (about 17 MB of JSON per test on the
 * instrumented build) and merges it into the worker's sum, which it writes every few tests. A fixture without a
 * `timeout` has its teardown charged to the slot Playwright gives the test's after-hooks — the test timeout again,
 * 30 s, shared with every `afterEach` and every other teardown — and under load the collection overran it: 15 reds
 * «Tearing down "jsCoverage" exceeded the test timeout of 30000ms» in R's coverage run (12/10, load 45–112), after 40–49 s, on tests that pass in 11–19 s
 * alone, collection included. With a `timeout`, Playwright gives the fixture a slot of its own, shared only by its
 * setup (a bare `use()`) and its teardown: the test's budget stays the test's, and a slow collection fails as
 * «Fixture "jsCoverage" timeout of 120000ms exceeded during teardown», naming the collection rather than a slow
 * test. 120 s is four times the 30 s it overran — the only measurement under load, and a censored one — and still
 * short enough for a hung `page.evaluate` to fail rather than hold the worker. Unconditional on purpose: without
 * COVERAGE_JS the teardown returns at once, the slot can never fire, and every run exercises the registration the
 * coverage run relies on. The worker-scoped `jsCoverageSink` takes the same budget for its setup (reading the files
 * of dead predecessors) and its teardown (the last write).
 */
const JS_COVERAGE_TIMEOUT_MS = 120_000;

/**
 * The longest a call that leaves its document (`page.goto`, `reload`, `close`…) waits for the read of that document's
 * counters (sink module, «A page that leaves its document»): half the collection's budget. The first read of a worker,
 * every file in full, takes about 2 s with one page at work (25/12/2026); past this the call goes on, and the read
 * finishes on its own.
 */
const LEAVING_READ_BUDGET_MS = JS_COVERAGE_TIMEOUT_MS / 2;

/**
 * What every test gets on top of its limit in a run under JS coverage, and only there (`coverageTime`): the limit of the
 * configuration (30 s) and those a test sets itself (`test.setTimeout`, `describe.configure`) alike.
 *
 * A limit must tell a test that hangs from a slow page, and the instrumented app is slow: after the sign-in every page
 * load brings 55 MB of code instead of 13. In the coverage run of 25/12/2026 a page load took about 10 s, and nine tests
 * with two or three of them were cut at 30 s while still going on. 90 s is nine such page loads, and all that a test
 * which does hang costs on top of its own limit.
 */
const COVERAGE_EXTRA_TIME_MS = 90_000;

let warnedUninstrumented = false;

/**
 * Say once, per worker, that the measurement is silently empty.
 *
 * Without instrumentation there is nothing to read and the run would produce a
 * report of zero without failing — the exact shape of a green that means
 * nothing. `_ensure_frontend_build()` normally prevents this; the warning is
 * for when someone runs Playwright directly against a plain build.
 */
function warnUninstrumentedOnce(): void {
    if (warnedUninstrumented) return;
    warnedUninstrumented = true;
    console.warn('[coverage-js] the build under test is not instrumented — no coverage will be collected. Rebuild with COVERAGE_INSTRUMENT=1.');
}

/**
 * Transaction hygiene — active only when specs share one invocation.
 *
 * `Transaction` is a global table with no `user_id`, so a spec that commits and
 * walks away leaves its rows in every later spec's table. That used to be
 * harmless: one Playwright process per action meant `globalSetup` re-populated
 * before each one, and the leftovers were wiped before anyone tripped over them.
 *
 * Consolidation removes that accident, and the damage is not what one might
 * expect. It is rarely a duplicate key — it is **row inflation**: a spec that
 * scans "the first 20 rows", or reads page one, stops finding the fixture it
 * needs because a hundred rows from earlier specs now sort ahead of it. The
 * failure then names the innocent spec.
 *
 * ### The granularity is per spec file, not per test — and that is the whole point
 *
 * Cleaning after every *test* looks tidier and is wrong. When this was measured,
 * specs were written sequentially: `tx-commit-all-types` committed a BUY and
 * then sold part of it, `tx-delete` created a pair in one test and deleted it in
 * the next. Wiping between tests broke those chains, and measurably did: it
 * turned three reds into five. Neither chains any more: `tx-commit-all-types`
 * funds each SELL inside its own batch, and `tx-delete` stopped at V-25 (13/10)
 * — its confirm tests now delete rows they create. State may still accumulate
 * inside a file, though, and this net must not be the thing that breaks it.
 *
 * What consolidation actually removed was the *inter-file* reset — before it,
 * every spec file ran in its own process against a freshly populated database.
 * So that is exactly what this restores: state accumulates freely inside a file,
 * and is rolled back when the file changes and once more at the end of the
 * worker.
 *
 * ### The rollback has to work in both directions
 *
 * Deleting the rows a file added is the cheap half. A file that *destroys* mock
 * rows — `tx-delete` did, until V-25 (13/10): its confirm tests now delete rows
 * they create — cannot be repaired that way, because no API call brings back a
 * row with its original id and its original half of a linked pair. When the
 * baseline ids are no longer all there, the database is repopulated instead. It
 * costs about ten seconds and, measured over the whole `transactions/`
 * directory, fired once — for `tx-delete`, whose rows were the only seed rows
 * the 12/10 category gate found missing. Since V-25 no spec there triggers it;
 * it remains the guard for the next file that does.
 *
 * Runs only under `LF_TX_HYGIENE=1`, set by the consolidated pass, so a
 * single-spec run behaves exactly as before.
 *
 * ### Why it switches itself off under parallelism
 *
 * The whole mechanism rests on one assumption: **a worker runs a spec file from
 * start to finish, alone.** That is what makes "delete every transaction id that
 * appeared since I opened this file" a correct description of *my* leftovers.
 *
 * With `fullyParallel: true` the unit of scheduling is the test, not the file:
 * four workers interleave tests from four different files against one database.
 * "Since I opened this file" then also covers the rows the other three workers
 * created for tests that are still running — and `restore()` would delete them
 * out from under them. The repopulate path is worse still: it runs
 * `populate_mock_data --force`, wiping the database while three tests are
 * mid-assertion.
 *
 * So hygiene and cross-file interleaving are mutually exclusive by construction,
 * and hygiene is the half that is no longer needed: it exists to protect tests
 * that read data they did not create, and those are exactly the tests this
 * migration rewrote. Measured without it at four workers: transactions 216/216,
 * assets+fx+utility 298/298.
 */
const HYGIENE_REQUESTED = process.env.LF_TX_HYGIENE === '1';
const HYGIENE_ON = HYGIENE_REQUESTED && Math.max(1, Number(process.env.E2E_WORKERS || '1') || 1) <= 1;
const TX_ENDPOINT = '/api/v1/transactions';
/** Extra time granted to the test that happens to pay for a repopulate. */
const REPOPULATE_BUDGET_MS = 25_000;

async function loggedInApi(baseURL: string | undefined): Promise<APIRequestContext | null> {
    if (!baseURL) return null;
    try {
        const ctx = await playwrightRequest.newContext({baseURL});
        const res = await ctx.post('/api/v1/auth/login', {
            data: {username: TEST_USER.username, password: TEST_USER.password},
        });
        if (!res.ok()) {
            await ctx.dispose();
            return null;
        }
        return ctx;
    } catch {
        return null;
    }
}

async function txIds(api: APIRequestContext): Promise<Set<number>> {
    const res = await api.get(TX_ENDPOINT);
    if (!res.ok()) return new Set();
    const rows = (await res.json()) as Array<{id: number}>;
    return new Set(rows.map((r) => r.id));
}

/** Delete every transaction created since `before`, including rows created
 *  indirectly — the other half of a pair, a promoted transfer. Working by id
 *  difference rather than by "the ids I made" is what catches those. */
async function dropSince(api: APIRequestContext, before: Set<number>): Promise<void> {
    try {
        const after = await txIds(api);
        const created = [...after].filter((id) => !before.has(id));
        if (created.length > 0) {
            await api.post(`${TX_ENDPOINT}/commit`, {
                data: {creates: [], updates: [], deletes: created, splits: [], promotes: []},
            });
        }
    } catch {
        // Cleanup must never turn a passing test red: a failure here shows up as
        // the next spec's problem, which is bad, but inventing a red in the
        // innocent test that happened to run first is worse.
    }
}

/**
 * Restore the mock data wholesale.
 *
 * Deleting what a file added is only half the invariant. A file that *destroys*
 * mock rows and never puts them back cannot be undone through the API: no call
 * resurrects a row with its original id and its original half of a linked pair.
 * `tx-delete` did, until V-25 (13/10): its confirm tests now delete rows they
 * create. Measured while it still did: after that file, `tx-picker-pagination`
 * picked two rows that turned out to be one pair, the BulkModal auto-opened a
 * FormModal for the single entity, and four tests then timed out clicking a
 * button behind the modal's backdrop — 5/5 green on a fresh database, 4 red on
 * the one the suite left behind.
 *
 * So a file that removed shared rows gets the only faithful repair there is.
 * `populate_mock_data` recreates the E2E users itself; the global settings it
 * wipes are put back through the same helper `globalSetup` uses.
 */
async function repopulate(): Promise<boolean> {
    try {
        const {execSync} = await import('node:child_process');
        const path = await import('node:path');
        const root = path.resolve(import.meta.dirname, '..', '..', '..');
        execSync('pipenv run python -m backend.test_scripts.test_db.populate_mock_data --force --with-reports', {
            cwd: root,
            stdio: 'pipe',
            timeout: 120_000,
        });
        const {initGlobalSettings} = await import('../global-setup');
        await initGlobalSettings();
        return true;
    } catch (e) {
        console.warn('[tx-hygiene] repopulate failed, continuing with the database as it is:', e);
        return false;
    }
}

/** Roll the database back to what the spec file found. Returns true if it had
 *  to repopulate, which the caller pays for out of the test's time budget. */
async function restore(api: APIRequestContext, baseline: Set<number>): Promise<boolean> {
    let destroyed = false;
    try {
        const now = await txIds(api);
        destroyed = [...baseline].some((id) => !now.has(id));
    } catch {
        // Unreadable state: treat it as intact rather than repopulating blindly.
    }
    if (!destroyed) {
        await dropSince(api, baseline);
        return false;
    }
    return await repopulate();
}

type HygieneState = {api: APIRequestContext | null; file: string | null; baseline: Set<number>; baseURL: string};

/** The collector of Content-Security-Policy violations (H-43, `./csp.ts`): on, unless `E2E_CSP_COLLECTOR=0`. */
const CSP_COLLECTOR_ON = cspCollectorEnabled(process.env);
const CSP_BASELINE = loadBaseline();

/** What a test reads of the collector: every violation of its pages, and those the baseline does not know. */
type CspRecorder = {list(): CspViolation[]; unknown(): CspViolation[]};

function describeCspViolation(v: CspViolation): string {
    return `${v.directive} blocked ${v.blockedURI || '(nothing)'} at ${v.sourceFile || v.documentURI}:${v.lineNumber} (page ${v.page ?? v.documentURI}, ${v.disposition})`;
}

const test = testBase.extend<
    {pageErrorReport: void; coverageTime: void; jsCoverage: void; txHygiene: void; cspFailOnUnknown: boolean; cspViolations: CspRecorder; updateCheckBlocked: boolean; updateCheckGuard: void},
    {hygieneApi: HygieneState; jsCoverageSink: WorkerCoverageSink | null; jsCoverageFullSink: WorkerCoverageSink | null}
>({
    /**
     * What the pages threw, in the output of a test that does not end as expected (`pageErrors.ts`). Print only. The first
     * fixture, so that it is torn down after the others and reads the verdict they leave.
     */
    pageErrorReport: [
        async ({context}, use, testInfo) => {
            const collected = collectPageErrors(context);
            await use(undefined);
            const lines = collected();
            if (lines.length > 0 && testInfo.status !== testInfo.expectedStatus) console.log(lines.join('\n'));
        },
        {scope: 'test', auto: true},
    ],

    /**
     * More time for a test under JS coverage (`COVERAGE_EXTRA_TIME_MS`). Not a part of `jsCoverage`: that fixture has a
     * `timeout`, so what it sets is its own time, not the test's. Without COVERAGE_JS it is not automatic, so it never runs.
     */
    coverageTime: [
        async ({}, use, testInfo) => {
            giveMoreTime(testInfo, COVERAGE_EXTRA_TIME_MS);
            await use();
        },
        {scope: 'test', auto: COVERAGE_ON},
    ],

    hygieneApi: [
        async ({}, use) => {
            if (HYGIENE_REQUESTED && !HYGIENE_ON) {
                console.warn('[tx-hygiene] disabled: tests interleave across files at E2E_WORKERS>1, so "created since I opened this file" would include other workers\' rows.');
            }
            // Built from TEST_PORT rather than the project's baseURL: `use.baseURL`
            // is set at config top level, not per project, so it is not visible here.
            const baseURL = `http://localhost:${process.env.TEST_PORT || '6041'}`;
            const state: HygieneState = {
                api: HYGIENE_ON ? await loggedInApi(baseURL) : null,
                file: null,
                baseline: new Set(),
                baseURL,
            };
            await use(state);
            // The last file of the worker has no successor to trigger its cleanup.
            if (state.api && state.file) await restore(state.api, state.baseline);
            await state.api?.dispose();
        },
        {scope: 'worker'},
    ],

    txHygiene: [
        async ({hygieneApi}, use, testInfo) => {
            const state = hygieneApi;
            if (!state.api) {
                await use();
                return;
            }
            if (state.file !== testInfo.file) {
                if (state.file) {
                    const repopulated = await restore(state.api, state.baseline);
                    if (repopulated) {
                        // Paid for out of this test's budget, so give it back. Only
                        // when the cost was actually incurred: a blanket increase
                        // would hide the very slowness these timeouts exist to catch.
                        testInfo.setTimeout(testInfo.timeout + REPOPULATE_BUDGET_MS);
                        // The users are recreated with fresh ids, so the worker's
                        // session cookie no longer refers to anything.
                        await state.api.dispose();
                        state.api = await loggedInApi(state.baseURL);
                        if (!state.api) {
                            await use();
                            return;
                        }
                    }
                }
                state.file = testInfo.file;
                state.baseline = await txIds(state.api);
            }
            await use();
        },
        {scope: 'test', auto: true},
    ],

    /**
     * The worker's running sum of JS coverage (`./js-coverage-sink.ts`): set up on the first test, written
     * every few tests and once more at teardown, after the worker's last test. `jsCoverage` depends on it,
     * so Playwright keeps it alive until every test teardown has handed in its slice.
     */
    jsCoverageSink: [
        async ({}, use, workerInfo) => {
            if (!COVERAGE_ON) {
                await use(null);
                return;
            }
            const sink = new WorkerCoverageSink(E2E_COVERAGE_DIR, workerInfo.parallelIndex);
            try {
                await sink.absorbDeadPredecessors();
            } catch (e) {
                // A failed setup would fail every test of the worker: collecting must never turn a test red.
                // The predecessors' files stay on disk, and the report reads them as they are.
                console.warn('[coverage-js] could not absorb the files of earlier workers:', e);
            }
            await use(sink);
            try {
                await sink.flush();
            } catch (e) {
                console.warn('[coverage-js] could not write the worker file:', e);
            }
        },
        {scope: 'worker', timeout: JS_COVERAGE_TIMEOUT_MS},
    ],

    /** Compare mode only (`LF_COV_COMPARE=1`): the full sum of the same reads, in `coverage-js/e2e-raw-full/`. */
    jsCoverageFullSink: [
        async ({}, use, workerInfo) => {
            if (!COMPARE_ON) {
                await use(null);
                return;
            }
            const sink = new WorkerCoverageSink(E2E_FULL_DIR, workerInfo.parallelIndex);
            try {
                await sink.absorbDeadPredecessors();
            } catch (e) {
                console.warn('[coverage-js] compare: could not absorb the files of earlier workers:', e);
            }
            await use(sink);
            try {
                await sink.flush();
            } catch (e) {
                console.warn('[coverage-js] compare: could not write the worker file:', e);
            }
        },
        {scope: 'worker', timeout: JS_COVERAGE_TIMEOUT_MS},
    ],

    jsCoverage: [
        async ({context, jsCoverageSink, jsCoverageFullSink}, use, testInfo) => {
            if (!COVERAGE_ON || !jsCoverageSink) {
                await use();
                return;
            }

            // What the test's collections cost and brought, summed into its one timing line.
            const spent = {evaluateMs: 0, bytes: 0, merge_ms: 0, flush_ms: 0, read: false};

            /**
             * Read `pages` and add what they hold to the worker's sum (and, in compare mode, to the full one). `reset`
             * zeroes what was read, in the page: the read before a page leaves its document. One snapshot of `known`
             * for every page of one read: a file two pages bring for the first time comes in full twice, and is merged
             * twice, as before.
             */
            const collect = async (pages: Page[], reset: boolean): Promise<void> => {
                const known = jsCoverageSink.knownHashes();
                const evaluateStart = TIMING_ON ? performance.now() : 0;
                const reads = (
                    await Promise.all(
                        pages.map(async (page) => {
                            let text: string | null;
                            try {
                                text = await page.evaluate(readCoverageInPage, {known, compare: COMPARE_ON, reset});
                            } catch {
                                // Page already closed, or a document that is not the app's: not an error of the test.
                                return null;
                            }
                            // Parsed page by page, as each answers: no text outlives its own parse.
                            return parsePageRead(text);
                        }),
                    )
                ).filter((read): read is PageRead => read !== null);
                if (TIMING_ON) spent.evaluateMs += performance.now() - evaluateStart;
                await addReads(reads);
            };
            const addReads = async (reads: PageRead[]): Promise<void> => {
                const entries = reads.map((read) => read.light);
                if (entries.length === 0) return;
                spent.read = true;

                // Into the worker's sum, no file of its own: the sink merges with
                // istanbul-lib-coverage, as the report does, and writes one file
                // per worker every few tests. Every page is summed: a module two
                // pages loaded counts the hits of both. One addition at a time,
                // whatever the reads: the sink writes its file from a single caller.
                const adding = additions.then(async () => {
                    const added = await jsCoverageSink.addLight(...(entries as CoveragePayload[]));
                    if (jsCoverageFullSink) await jsCoverageFullSink.add(...reads.map((read) => read.full as CoveragePayload));
                    spent.merge_ms += added.merge_ms;
                    spent.flush_ms += added.flush_ms;
                });
                additions = adding.catch((e) => console.warn('[coverage-js] collection failed:', e));
                // The size is measured only with the stopwatches on: a first read is ~33 MB, and stringifying it again
                // is a cost the collection must not pay for a number nobody asked for.
                if (TIMING_ON) spent.bytes += payloadBytes(entries);
                await adding;
            };
            let additions: Promise<void> = Promise.resolve();

            // A page that leaves its document takes its counters with it (sink module, «A page that leaves its
            // document»): each page of the context is read, and its counters zeroed, before every call that leaves.
            // The read is the collection's time: what the call waited is added to the test's timeout, and a read
            // that outlasts LEAVING_READ_BUDGET_MS is left to finish while the call goes on.
            const pendingReads: Promise<void>[] = [];
            let guarding = true;
            const beforeLeaving = (page: Page): Promise<void> => {
                if (!guarding) return Promise.resolve();
                const read = collect([page], true).catch((e) => console.warn('[coverage-js] collection before a navigation failed:', e));
                pendingReads.push(read);
                return read;
            };
            const leaving = {
                budgetMs: LEAVING_READ_BUDGET_MS,
                spent: (ms: number) => addToTimeout(testInfo, Math.ceil(ms)),
            };
            const undo = context.pages().map((page) => collectBeforeLeaving(page, beforeLeaving, leaving));
            // A navigation the app starts itself is no call of this side: the document hands its counters over as it goes.
            // Added after the reads already asked: they are what made the page's files known to the sink.
            await installHandOver(context, {
                known: () => jsCoverageSink.knownHashes(),
                take: (text) => {
                    if (!guarding) return;
                    const earlier = Promise.all(pendingReads);
                    pendingReads.push(earlier.then(() => addReads([parsePageRead(text)!])).catch((e) => console.warn('[coverage-js] collection from a page that left failed:', e)));
                },
                compare: COMPARE_ON,
            });
            const onPage = (page: Page) => undo.push(collectBeforeLeaving(page, beforeLeaving, leaving));
            context.on('page', onPage);

            await use();

            // Every read that answered within its budget has been added; one that did not is waited for no longer
            // than the collection's own slot allows.
            let waitTimer: ReturnType<typeof setTimeout> | undefined;
            await Promise.race([Promise.all(pendingReads), new Promise((resolve) => (waitTimer = setTimeout(resolve, LEAVING_READ_BUDGET_MS)))]);
            clearTimeout(waitTimer);
            guarding = false;
            context.off('page', onPage);
            undo.forEach((step) => step());

            // The build carries its own istanbul counters, so collecting is a
            // read of `window.__coverage__`, keyed by source file, with a
            // branch map for every `{#if}` of every template. Nothing is
            // mapped back through the bundle here: `vite-plugin-istanbul`
            // instruments after the transform, so each entry counts positions
            // in the transformed code and carries its own map back to the
            // source, which `js-coverage-report.js` follows when it merges.
            // That is also why there is no monocart here any more: resolving
            // V8 ranges to sources was its entire job, and instrumenting the
            // build removed the job.
            //
            // The page sends in full only what the worker does not hold yet
            // (step 3.8, `readCoverageInPage`): for the files of `known`, its
            // counters alone. One snapshot of `known` for every page of the
            // test: a file two pages bring for the first time comes in full
            // twice, and is merged twice, as before.
            try {
                await collect(context.pages(), false);
                await additions;
            } catch (e) {
                console.warn('[coverage-js] collection failed:', e);
            }
            if (!spent.read) {
                if (!INSTRUMENTED_BUILD) warnUninstrumentedOnce();
                return;
            }
            // One line per test, every read of it summed: the stopwatches count tests, not documents.
            if (TIMING_ON) {
                try {
                    await new TimingLog(E2E_TIMING_DIR, testInfo.parallelIndex).append(timingRecord(spent.evaluateMs, spent.bytes, {merge_ms: spent.merge_ms, flush_ms: spent.flush_ms}));
                } catch (e) {
                    console.warn('[coverage-js] could not write the timing line:', e);
                }
            }
        },
        {scope: 'test', auto: true, timeout: JS_COVERAGE_TIMEOUT_MS},
    ],

    /**
     * Whether the context keeps GitHub out of the test. The update check goes through the server
     * (`GET /system/latest-release`), which in test mode answers `none` without asking anyone, so no release published by a
     * third party can open `update-available-modal` over an admin spec; a spec that wants the modal mocks that route or
     * seeds the check's cache. The user guide's pages still ask `api.github.com` from the browser: those requests are
     * aborted.
     */
    updateCheckBlocked: [true, {option: true}],

    updateCheckGuard: [
        async ({browser, context, updateCheckBlocked}, use) => {
            if (!updateCheckBlocked) {
                await use();
                return;
            }
            const block = (target: BrowserContext) => target.route('https://api.github.com/**', (route) => route.abort());
            await block(context);
            // The specs that sign in as a second user open contexts of their own (`browser.newContext()`, and `newPage()`,
            // which goes through it): the worker runs one test at a time, so patching the worker's browser for this test
            // reaches them all, and the own property is deleted again at its end.
            const original = browser.newContext.bind(browser);
            browser.newContext = async (...args: Parameters<Browser['newContext']>) => {
                const created = await original(...args);
                await block(created);
                return created;
            };
            try {
                await use();
            } finally {
                delete (browser as {newContext?: unknown}).newContext;
            }
        },
        {scope: 'test', auto: true},
    ],

    /** Whether a violation the baseline does not know fails the test (H-43): a spec may turn it off for itself. */
    cspFailOnUnknown: [true, {option: true}],

    cspViolations: [
        async ({context, cspFailOnUnknown}, use, testInfo) => {
            if (!CSP_COLLECTOR_ON) {
                await use({list: () => [], unknown: () => []});
                return;
            }
            const seen: CspViolation[] = [];
            // Every page of the test's context, before its first script runs, and after every navigation: the binding
            // and the init script are the context's.
            await context.exposeBinding('__lfCspViolation', ({page}, violation: Omit<CspViolation, 'page'>) => {
                seen.push({...violation, page: page ? page.url() : null});
            });
            await context.addInitScript(() => {
                document.addEventListener(
                    'securitypolicyviolation',
                    (e) => {
                        const report = (window as unknown as {__lfCspViolation?: (v: unknown) => unknown}).__lfCspViolation;
                        void report?.({
                            directive: e.effectiveDirective,
                            violatedDirective: e.violatedDirective,
                            blockedURI: e.blockedURI,
                            sourceFile: e.sourceFile,
                            lineNumber: e.lineNumber,
                            columnNumber: e.columnNumber,
                            sample: e.sample,
                            disposition: e.disposition,
                            documentURI: e.documentURI,
                        });
                    },
                    true,
                );
            });
            const unknownOf = () => seen.filter((v) => !isKnown(v, CSP_BASELINE));

            await use({list: () => [...seen], unknown: unknownOf});

            // A report sent just before the test ended is still on its way: one round trip per open page lets it land.
            await Promise.all(context.pages().map((page) => page.evaluate(() => 0).catch(() => undefined)));
            if (seen.length > 0) {
                await testInfo.attach('csp-violations', {body: JSON.stringify(seen, null, 2), contentType: 'application/json'});
            }
            const unknown = unknownOf();
            if (cspFailOnUnknown && unknown.length > 0) {
                expect(unknown.map(describeCspViolation), 'Content-Security-Policy violations e2e/csp-baseline.json does not know (H-43)').toEqual([]);
            }
        },
        {scope: 'test', auto: true},
    ],
});

export {test, expect};
export type {APIRequestContext, Browser, BrowserContext, Locator, Page, Request, Response};
