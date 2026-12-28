// @vitest-environment jsdom
/**
 * SyncModalBase — component test (Vitest + jsdom).
 *
 * This is the engine behind FxSyncModal, AssetSyncModal and PageSyncModal. It owns
 * everything those three do not: which sections are active, running them in
 * parallel, keeping their results apart, the aggregated tally, the retry paths
 * (one row, all failures, the footer button that changes job) and the reset on
 * reopen. Every one of those decisions hangs off a single injected function —
 * `section.doSyncFn(ids) => Promise<SyncResult[]>` — so a component test can hand
 * it a resolved value, a rejection, or a promise that never settles, and read the
 * consequence. Through Playwright the same ground needs a real provider that fails
 * on demand, which is not a thing that exists.
 *
 * The sections come from `$test/harness/SyncModalBaseHarness.svelte`: a section
 * carries a `resultRow` snippet, and a snippet written with `createRawSnippet`
 * renders once and needs a hand-written effect to follow updates — exactly the
 * updates (failed → ok on retry) these tests watch for. The harness publishes the
 * same row handles as the three production wrappers.
 *
 * What it deliberately does NOT assert:
 *   - translated text. The footer button says Close or Cancel depending on
 *     `isTimeout`, the summary says "Synced 3/4" around a translated verb, the
 *     section titles come from the catalogue. Everything is read from
 *     `data-testid`/`data-*` or from values the test itself injected. Wording is
 *     read twice, and never pinned: in Italian, the sentences the base writes
 *     itself must not come out in English ("its own sentences", at the end), and
 *     the overwrite warning must read as the catalogue's own sentence, resolved
 *     through the same formatter ("the warning before a sync…").
 *   - CSS classes. `allFailuresPartial` only softens the retry button's accent from
 *     red to amber; both of its arms are executed here, neither is asserted, because
 *     a colour is not a contract.
 *   - the elapsed/remaining *rendering*. `formatTime` lives in syncHelpers and has
 *     its own unit test; what is asserted here is `data-remaining`, the number.
 *
 * A few tests below pin behaviour that is deliberate rather than obvious: the
 * countdown is a display and the base never cuts a request itself (the cut is the
 * request limit it hands each section, which the wrappers give to axios),
 * `onsynced` fires even when every item failed, and closing the modal does not
 * cancel the request — it only makes the modal stop listening. They are written as
 * descriptions of a decision, so that changing the decision shows up here first.
 */
import {beforeAll, describe, expect, it, vi} from 'vitest';
import type {Mock} from 'vitest';
import {tick} from 'svelte';
import {get} from 'svelte/store';
import {fireEvent, render, screen, setupI18n, waitFor, within} from '$test/component';
import {_} from '$lib/i18n';
import type {SyncResult, SyncStatus} from '$lib/utils/sync/syncHelpers';
import enCatalogue from '$lib/i18n/en.json';
import esCatalogue from '$lib/i18n/es.json';
import frCatalogue from '$lib/i18n/fr.json';
import itCatalogue from '$lib/i18n/it.json';
import Harness from '$test/harness/SyncModalBaseHarness.svelte';

// =========================================================================
// Fixtures
// =========================================================================

/** A result with the two point counters filled in — the ordinary case. */
function result(id: string, status: SyncStatus, fetched = 0, changed = 0): SyncResult {
    return {id, status, points_fetched: fetched, points_changed: changed};
}

/** A `doSyncFn` that answers every requested id with the same status. */
function answersWith(status: SyncStatus, fetched = 0, changed = 0): Mock {
    return vi.fn(async (ids: string[]) => ids.map((id) => result(id, status, fetched, changed)));
}

/** A `doSyncFn` that answers from a fixed id → status table, per call. */
function answersFrom(...tables: Record<string, SyncStatus>[]): Mock {
    let call = 0;
    return vi.fn(async (ids: string[]) => {
        const table = tables[Math.min(call++, tables.length - 1)];
        return ids.filter((id) => id in table).map((id) => result(id, table[id], 1, 1));
    });
}

/** A promise the test decides when — and whether — to settle. */
function deferred<T>() {
    let resolve!: (v: T) => void;
    let reject!: (e: unknown) => void;
    const promise = new Promise<T>((res, rej) => {
        resolve = res;
        reject = rej;
    });
    return {promise, resolve, reject};
}

interface Spec {
    id: string;
    targetIds: string[];
    doSyncFn: (ids: string[]) => Promise<SyncResult[]>;
    /** The targets that already hold stored data in the range; left out, the section has none. */
    existingIds?: string[];
    /** Of the stored data, how many were entered by hand (an asset section's); left out, the warning names none. */
    manualCount?: number;
}

function mount(specs: Spec[], props: Record<string, unknown> = {}) {
    const onsynced = vi.fn();
    const onclose = vi.fn();
    return {onsynced, onclose, ...render(Harness, {specs, onsynced, onclose, ...props})};
}

// =========================================================================
// Readers — everything addressed by id, never by position
// =========================================================================

function rowOf(id: string): HTMLElement {
    const el = document.querySelector<HTMLElement>(`[data-testid="sync-result-row"][data-row-id="${id}"]`);
    if (!el) throw new Error(`no result row for id ${id}; present: ${rowIds().join(', ') || '(none)'}`);
    return el;
}

function rowIds(scope: ParentNode = document): string[] {
    return [...scope.querySelectorAll<HTMLElement>('[data-testid="sync-result-row"]')].map((r) => r.getAttribute('data-row-id') ?? '');
}

function statusOf(id: string): string | null {
    return rowOf(id).getAttribute('data-status');
}

function sectionOf(id: string): HTMLElement {
    const el = document.querySelector<HTMLElement>(`[data-testid="sync-section"][data-section-id="${id}"]`);
    if (!el) throw new Error(`no rendered section ${id}`);
    return el;
}

function num(el: Element | null, attr: string): number {
    return Number(el?.getAttribute(attr));
}

/** The five tallies of the summary banner, as numbers. */
function summary() {
    const el = screen.getByTestId('sync-modal-results');
    return {success: num(el, 'data-success'), total: num(el, 'data-total'), failed: num(el, 'data-failed'), fetched: num(el, 'data-fetched'), changed: num(el, 'data-changed')};
}

/** The summary banner's variant, which InfoBanner publishes in its own testid. */
function summaryVariant(): string {
    const banner = within(screen.getByTestId('sync-modal-results')).getByRole(/* success/warning render as status, error as alert */ 'status', {hidden: true});
    return banner.getAttribute('data-testid') ?? '';
}

/** The standalone error banner — the one outside the summary block. */
function errorBanner(): HTMLElement | null {
    return [...document.querySelectorAll<HTMLElement>('[data-testid="info-banner-error"]')].find((el) => !el.closest('[data-testid="sync-modal-results"]')) ?? null;
}

const startButton = () => screen.getByTestId('sync-modal-start');
const bodyState = (attr: string) => screen.getByTestId('sync-modal-body').getAttribute(attr);

/** Results land through two awaits and an effect flush; wait for the summary. */
async function settled() {
    await waitFor(() => expect(screen.queryByTestId('sync-modal-results')).not.toBeNull());
}

/**
 * Waits for the run to be *over*, which is not the same as the first result
 * being on screen: a retry that changes nothing visible still has a beginning
 * and an end, and `data-busy` is the only thing that says so.
 */
async function idle() {
    await waitFor(() => expect(bodyState('data-busy')).toBe('false'));
}

/**
 * Drains the microtask queue and flushes effects, without touching the clock.
 * Used where the thing under test is an *absence* — a stale answer that must not
 * land — so there is nothing to wait *for*, only a queue to exhaust.
 */
async function flush(times = 5) {
    for (let i = 0; i < times; i++) await tick();
}

/** The arguments of a section's n-th call (1-based), or a failure that says how many calls there were. */
function callOf(fn: {mock: {calls: unknown[][]}}, call: number): unknown[] {
    const args = fn.mock.calls[call - 1];
    if (!args) throw new Error(`doSyncFn has no call #${call}: it was called ${fn.mock.calls.length} time(s)`);
    return args;
}

/**
 * The ids a section was asked about on its n-th call.
 *
 * Only the first argument: the second is the request limit, which has tests of
 * its own ("the request limit"). An id assertion that matched the whole argument
 * list would turn red on any change to the limit and say nothing about the ids.
 */
function idsAsked(fn: {mock: {calls: unknown[][]}}, call = 1): unknown {
    return callOf(fn, call)[0];
}

/** What the base told a section about its n-th request: the second argument of `doSyncFn`. */
function requestOf(fn: {mock: {calls: unknown[][]}}, call = 1): unknown {
    return callOf(fn, call)[1];
}

/** Types a value into the Timeout field the way a user does. */
async function setTimeoutField(seconds: number) {
    const field = screen.getByTestId('sync-modal-timeout');
    await fireEvent.input(field, {target: {value: String(seconds)}});
    expect(field).toHaveValue(seconds);
}

/** The leaf behind a dotted key, read from the catalogue file itself. */
function leaf(catalogue: unknown, key: string): string {
    const value = key.split('.').reduce<unknown>((node, part) => (node !== null && typeof node === 'object' ? (node as Record<string, unknown>)[part] : undefined), catalogue);
    if (typeof value !== 'string') throw new Error(`${key} is not a sentence in the catalogue`);
    return value;
}

beforeAll(async () => {
    // Before any fake timer is installed: register() resolves the catalogues
    // through dynamic import, and a faked clock is not the place to await one.
    await setupI18n();
});

// =========================================================================
// Which sections exist at all
// =========================================================================

describe('SyncModalBase — active sections', () => {
    it('hides a section with no targets and leaves it out of the aggregate count', async () => {
        const alpha = answersWith('ok');
        const beta = answersWith('ok');
        mount([
            {id: 'alpha', targetIds: ['a1', 'a2'], doSyncFn: alpha},
            {id: 'beta', targetIds: [], doSyncFn: beta},
        ]);

        // Two sections in, one active: the count bar reports the survivor only.
        expect(num(screen.getByTestId('sync-modal-count'), 'data-section-count')).toBe(1);
        expect(num(screen.getByTestId('sync-modal-count'), 'data-item-count')).toBe(2);

        await fireEvent.click(startButton());
        await settled();

        // The empty section is never asked to sync, and never rendered.
        expect(alpha).toHaveBeenCalledTimes(1);
        expect(beta).not.toHaveBeenCalled();
        expect(sectionOf('alpha')).toBeInTheDocument();
        expect(document.querySelector('[data-testid="sync-section"][data-section-id="beta"]')).toBeNull();
    });

    it('disables the start button when every section is empty', async () => {
        const never = answersWith('ok');
        mount([{id: 'alpha', targetIds: [], doSyncFn: never}]);

        expect(num(screen.getByTestId('sync-modal-count'), 'data-item-count')).toBe(0);
        expect(startButton()).toBeDisabled();
        // Nothing to report yet, so the modal is still in its pre-sync shape.
        expect(screen.queryByTestId('sync-modal-results')).toBeNull();
    });

    it('floors the timeout at 20s and raises it to the item count when there are more items', async () => {
        const many = Array.from({length: 45}, (_, i) => `id${i}`);
        const {unmount} = mount([{id: 'alpha', targetIds: many, doSyncFn: answersWith('ok')}]);

        // timeoutSec = Math.max(20, itemCount)
        expect(screen.getByTestId('sync-modal-timeout')).toHaveValue(45);
        unmount();

        mount([{id: 'alpha', targetIds: ['a1', 'a2'], doSyncFn: answersWith('ok')}]);
        expect(screen.getByTestId('sync-modal-timeout')).toHaveValue(20);
    });
});

// =========================================================================
// Parallelism and result ownership
// =========================================================================

describe('SyncModalBase — a section of the caller under the sync (87 B7)', () => {
    it('turns Start on when only the section below has work, and starts it', async () => {
        const alpha = answersWith('ok');
        const onstart = vi.fn();
        mount([{id: 'alpha', targetIds: [], doSyncFn: alpha}], {belowCount: 2, onstart});

        expect(screen.getByTestId('harness-below')).toBeInTheDocument();
        expect(startButton()).toBeEnabled();
        await fireEvent.click(startButton());
        expect(onstart).toHaveBeenCalledTimes(1);
        expect(alpha).not.toHaveBeenCalled();
    });

    it('starts the sync and the section below with one click', async () => {
        const alpha = answersWith('ok');
        const onstart = vi.fn();
        mount([{id: 'alpha', targetIds: ['a1'], doSyncFn: alpha}], {belowCount: 1, onstart});

        await fireEvent.click(startButton());
        await waitFor(() => expect(alpha).toHaveBeenCalledTimes(1));
        expect(onstart).toHaveBeenCalledTimes(1);
    });

    it('a retry of the failed rows does not start the section below again', async () => {
        const alpha = answersFrom({a1: 'failed'}, {a1: 'ok'});
        const onstart = vi.fn();
        mount([{id: 'alpha', targetIds: ['a1'], doSyncFn: alpha}], {belowCount: 1, onstart});

        await fireEvent.click(startButton());
        await waitFor(() => expect(rowOf('a1')).toHaveAttribute('data-status', 'failed'));
        await fireEvent.click(startButton());
        await waitFor(() => expect(rowOf('a1')).toHaveAttribute('data-status', 'ok'));
        expect(onstart).toHaveBeenCalledTimes(1);
    });

    it('with nothing below and no targets, Start stays off', () => {
        mount([{id: 'alpha', targetIds: [], doSyncFn: answersWith('ok')}], {belowCount: 0, onstart: vi.fn()});
        expect(startButton()).toBeDisabled();
    });
});

describe('SyncModalBase — a start that is blocked (81 U35)', () => {
    it('turns Start off and says why while a reason is given, and starts nothing on its own', () => {
        const alpha = answersWith('ok');
        mount([{id: 'alpha', targetIds: ['a1'], doSyncFn: alpha}], {startBlockedReason: 'A sync of EUR/USD is already running'});

        // A real browser sends no click to a disabled button: the `disabled` attribute is the contract.
        expect(startButton()).toBeDisabled();
        expect(screen.getByTestId('sync-modal-blocked')).toHaveTextContent('EUR/USD');
        expect(alpha).not.toHaveBeenCalled();
    });

    it('offers Start as usual with no reason', () => {
        mount([{id: 'alpha', targetIds: ['a1'], doSyncFn: answersWith('ok')}]);

        expect(startButton()).toBeEnabled();
        expect(screen.queryByTestId('sync-modal-blocked')).toBeNull();
    });
});

describe('SyncModalBase — several sections at once', () => {
    it('runs every active section and files each result under the section that produced it', async () => {
        const alpha = answersWith('ok', 3, 1);
        const beta = answersWith('ok', 5, 2);
        mount([
            {id: 'alpha', targetIds: ['a1', 'a2'], doSyncFn: alpha},
            {id: 'beta', targetIds: ['b1'], doSyncFn: beta},
        ]);

        await fireEvent.click(startButton());
        await settled();

        expect(idsAsked(alpha)).toEqual(['a1', 'a2']);
        expect(idsAsked(beta)).toEqual(['b1']);
        // Each section shows its own rows and only its own.
        expect(rowIds(sectionOf('alpha')).sort()).toEqual(['a1', 'a2']);
        expect(rowIds(sectionOf('beta'))).toEqual(['b1']);
        // …and the tally is the sum across both: 3+3+5 fetched, 1+1+2 changed.
        expect(summary()).toMatchObject({success: 3, total: 3, fetched: 11, changed: 4});
    });

    it('shows a pending marker in the section that has not reported yet', async () => {
        const slow = deferred<SyncResult[]>();
        mount([
            {id: 'alpha', targetIds: ['a1'], doSyncFn: answersWith('ok')},
            {id: 'beta', targetIds: ['b1'], doSyncFn: () => slow.promise},
        ]);

        await fireEvent.click(startButton());
        // alpha resolves first, which is what makes the result area visible at all;
        // beta is still in flight, so its group stands in for itself.
        await waitFor(() => expect(document.querySelector('[data-testid="sync-section"][data-section-id="beta"]')).not.toBeNull());
        const pending = within(sectionOf('beta')).getByTestId('sync-section-pending');
        // The message ends with its own dots: the line adds none.
        expect(pending.textContent!.trim()).toBe(enCatalogue.common.syncing);
        expect(within(sectionOf('alpha')).queryByTestId('sync-section-pending')).toBeNull();
        // The row snippet is told the modal is busy — that is what hides the
        // per-row retry control in the production wrappers.
        expect(rowOf('a1')).toHaveAttribute('data-syncing', 'true');

        slow.resolve([result('b1', 'ok')]);
        await settled();
        await waitFor(() => expect(bodyState('data-busy')).toBe('false'));
        expect(within(sectionOf('beta')).queryByTestId('sync-section-pending')).toBeNull();
        expect(rowOf('a1')).toHaveAttribute('data-syncing', 'false');
    });
});

// =========================================================================
// The four per-row outcomes and the aggregate they produce
// =========================================================================

describe('SyncModalBase — outcomes', () => {
    it('renders one row per result carrying its own status', async () => {
        const mixed = vi.fn(async () => [result('ok1', 'ok', 4, 2), result('part1', 'partial', 1, 0), result('fail1', 'failed'), result('skip1', 'skipped')]);
        mount([{id: 'alpha', targetIds: ['ok1', 'part1', 'fail1', 'skip1'], doSyncFn: mixed}]);

        await fireEvent.click(startButton());
        await settled();

        expect(statusOf('ok1')).toBe('ok');
        expect(statusOf('part1')).toBe('partial');
        expect(statusOf('fail1')).toBe('failed');
        expect(statusOf('skip1')).toBe('skipped');
        // `failedItems` counts partial as a failure (it is retryable); skipped is not.
        expect(summary()).toMatchObject({success: 1, total: 4, failed: 2, fetched: 5, changed: 2});
    });

    it('reports success only when every result is ok', async () => {
        mount([{id: 'alpha', targetIds: ['a1', 'a2'], doSyncFn: answersWith('ok', 2, 1)}]);
        await fireEvent.click(startButton());
        await settled();

        expect(summaryVariant()).toBe('info-banner-success');
        expect(summary()).toMatchObject({success: 2, total: 2, failed: 0});
        // Nothing left to do: the start/retry control is gone entirely.
        expect(screen.queryByTestId('sync-modal-start')).toBeNull();
    });

    it('reports a warning when some succeeded and an error when none did', async () => {
        const {unmount} = mount([{id: 'alpha', targetIds: ['a1', 'a2'], doSyncFn: answersFrom({a1: 'ok', a2: 'failed'})}]);
        await fireEvent.click(startButton());
        await settled();
        expect(summaryVariant()).toBe('info-banner-warning');
        unmount();

        mount([{id: 'alpha', targetIds: ['a1', 'a2'], doSyncFn: answersWith('failed')}]);
        await fireEvent.click(startButton());
        await settled();
        // Zero successes: the summary itself is the error banner.
        expect(within(screen.getByTestId('sync-modal-results')).getByRole('alert')).toHaveAttribute('data-testid', 'info-banner-error');
    });

    it('treats absent point counters as zero rather than NaN', async () => {
        // The three wrappers normalise with `?? 0` before handing results over, so
        // this arm of the base is defensive — but `doSyncFn` is an injected
        // interface, and a section that omits the counters must not poison the sum.
        const sparse = vi.fn(async () => [{id: 'a1', status: 'ok'} as unknown as SyncResult, result('a2', 'ok', 7, 3)]);
        mount([{id: 'alpha', targetIds: ['a1', 'a2'], doSyncFn: sparse}]);

        await fireEvent.click(startButton());
        await settled();

        expect(summary()).toMatchObject({fetched: 7, changed: 3, success: 2, total: 2});
    });
});

// =========================================================================
// Failure of the call itself, as opposed to a failed result
// =========================================================================

describe('SyncModalBase — a rejected doSyncFn', () => {
    it('turns the rejection into a failed row per requested id and shows the detail from the response', async () => {
        const boom = vi.fn(async () => {
            throw {response: {data: {detail: 'provider refused the request'}}};
        });
        mount([{id: 'alpha', targetIds: ['a1', 'a2'], doSyncFn: boom}]);

        await fireEvent.click(startButton());
        await settled();

        // Every id the call was made for comes back failed — none are lost.
        expect(rowIds().sort()).toEqual(['a1', 'a2']);
        expect(statusOf('a1')).toBe('failed');
        // The banner text is the string this test injected, not a catalogue entry.
        expect(errorBanner()).toHaveTextContent('provider refused the request');
        expect(bodyState('data-timeout')).toBe('false');
    });

    it('falls back to the error message, then to a generic one, when there is no response detail', async () => {
        const {unmount} = mount([{id: 'alpha', targetIds: ['a1'], doSyncFn: vi.fn().mockRejectedValue(new Error('socket hang up'))}]);
        await fireEvent.click(startButton());
        await settled();
        expect(errorBanner()).toHaveTextContent('socket hang up');
        unmount();

        // A rejection with neither detail nor message still has to say something.
        mount([{id: 'alpha', targetIds: ['a1'], doSyncFn: vi.fn().mockRejectedValue({})}]);
        await fireEvent.click(startButton());
        await settled();
        expect(errorBanner()).not.toBeNull();
        expect(statusOf('a1')).toBe('failed');
        expect(bodyState('data-timeout')).toBe('false');
    });

    it('recognises an aborted request as a timeout, by code or by message', async () => {
        const {unmount} = mount([{id: 'alpha', targetIds: ['a1'], doSyncFn: vi.fn().mockRejectedValue({code: 'ECONNABORTED', message: 'aborted'})}]);
        await fireEvent.click(startButton());
        await settled();
        expect(bodyState('data-timeout')).toBe('true');
        // The timeout field stays reachable so the user can raise it and retry.
        expect(screen.getByTestId('sync-modal-timeout')).toBeEnabled();
        unmount();

        // Same branch reached the other way: no axios code, "timeout" in the text.
        mount([{id: 'alpha', targetIds: ['a1'], doSyncFn: vi.fn().mockRejectedValue(new Error('read timeout after 120000ms'))}]);
        await fireEvent.click(startButton());
        await settled();
        expect(bodyState('data-timeout')).toBe('true');
    });
});

// =========================================================================
// Retry
// =========================================================================

describe('SyncModalBase — retry', () => {
    it('retries a single row with only that id and replaces just that result', async () => {
        const fn = answersFrom({a1: 'failed', a2: 'ok'}, {a1: 'ok'});
        const {onsynced} = mount([{id: 'alpha', targetIds: ['a1', 'a2'], doSyncFn: fn}]);

        await fireEvent.click(startButton());
        await settled();
        expect(statusOf('a1')).toBe('failed');

        await fireEvent.click(within(rowOf('a1')).getByTestId('sync-retry-row'));
        await waitFor(() => expect(statusOf('a1')).toBe('ok'));

        expect(idsAsked(fn, 2)).toEqual(['a1']);
        // The untouched row keeps its result rather than being re-fetched.
        expect(statusOf('a2')).toBe('ok');
        expect(summary()).toMatchObject({success: 2, total: 2, failed: 0});
        expect(onsynced).toHaveBeenCalledTimes(2);
    });

    it('ignores a retry for a row no active section owns any more', async () => {
        // `targetIds` is `$derived` in all three wrappers, so the set can shrink
        // under an open modal — unassign a provider and the asset leaves the list
        // while its result row stays on screen. `findSectionForId` then finds
        // nothing and the retry has to be a no-op rather than a crash.
        const fn = answersWith('failed');
        const {rerender} = mount([{id: 'alpha', targetIds: ['a1'], doSyncFn: fn}]);
        await fireEvent.click(startButton());
        await settled();

        await rerender({specs: [{id: 'alpha', targetIds: ['other'], doSyncFn: fn}]});
        await tick();
        expect(rowOf('a1')).toBeInTheDocument();

        await fireEvent.click(within(rowOf('a1')).getByTestId('sync-retry-row'));
        await tick();
        expect(fn).toHaveBeenCalledTimes(1); // no second request
        expect(statusOf('a1')).toBe('failed');
    });

    it('skips an orphaned failure when retrying all of them', async () => {
        // Same shrinking set, bulk path: a2 is no longer owned by any section, so
        // it is dropped from the grouping instead of being sent to the wrong one.
        const fn = answersFrom({a1: 'failed', a2: 'failed'}, {a1: 'ok'});
        const {rerender} = mount([{id: 'alpha', targetIds: ['a1', 'a2'], doSyncFn: fn}]);
        await fireEvent.click(startButton());
        await settled();
        expect(summary().failed).toBe(2);

        await rerender({specs: [{id: 'alpha', targetIds: ['a1'], doSyncFn: fn}]});
        await tick();
        await fireEvent.click(screen.getByTestId('sync-modal-retry-failed'));
        await waitFor(() => expect(statusOf('a1')).toBe('ok'));

        expect(idsAsked(fn, 2)).toEqual(['a1']);
        expect(statusOf('a2')).toBe('failed');
    });

    /**
     * The three production rows hide their retry control while a run is in
     * flight, and for a finger that is enough: two presses are ~100 ms apart and
     * the second lands on nothing. It is not enough within one tick, before the
     * DOM has flushed — and the server would be asked twice for the same id. So
     * the refusal lives in the handler, not in the markup, and it is tested here
     * on the base's own terms: the harness offers the control throughout, which
     * is exactly what makes the same-tick case expressible.
     */
    it('refuses a second request for a row while one is already in flight', async () => {
        const held = deferred<SyncResult[]>();
        let call = 0;
        const fn = vi.fn((ids: string[]) => {
            call += 1;
            return call === 1 ? Promise.resolve(ids.map((id) => result(id, 'failed'))) : held.promise;
        });
        mount([{id: 'alpha', targetIds: ['a1'], doSyncFn: fn}]);

        await fireEvent.click(startButton());
        await waitFor(() => expect(statusOf('a1')).toBe('failed'));

        // The retry is pressed and held open, so the modal is busy…
        const retry = within(rowOf('a1')).getByTestId('sync-retry-row');
        await fireEvent.click(retry);
        await tick();
        expect(bodyState('data-busy')).toBe('true');

        // …and pressing it again asks nobody anything.
        await fireEvent.click(retry);
        await flush();
        expect(fn).toHaveBeenCalledTimes(2);

        held.resolve([result('a1', 'ok')]);
        await held.promise;
        await idle();
        expect(statusOf('a1')).toBe('ok');
    });

    it('retries every failure across sections, each with only its own ids', async () => {
        const alpha = answersFrom({a1: 'failed', a2: 'partial', a3: 'ok'}, {a1: 'ok', a2: 'ok'});
        const beta = answersFrom({b1: 'failed'}, {b1: 'ok'});
        mount([
            {id: 'alpha', targetIds: ['a1', 'a2', 'a3'], doSyncFn: alpha},
            {id: 'beta', targetIds: ['b1'], doSyncFn: beta},
        ]);

        await fireEvent.click(startButton());
        await settled();
        // Three retryable rows (a failed, a partial, a failed in the other section)
        // is what makes the bulk control appear.
        expect(summary().failed).toBe(3);

        await fireEvent.click(screen.getByTestId('sync-modal-retry-failed'));
        await waitFor(() => expect(summary().failed).toBe(0));

        expect(idsAsked(alpha, 2)).toEqual(['a1', 'a2']);
        expect(idsAsked(beta, 2)).toEqual(['b1']);
        expect(summary()).toMatchObject({success: 4, total: 4});
    });

    it('offers the bulk control only above one failure', async () => {
        const {unmount} = mount([{id: 'alpha', targetIds: ['a1', 'a2'], doSyncFn: answersFrom({a1: 'failed', a2: 'ok'})}]);
        await fireEvent.click(startButton());
        await settled();
        // One failure: the footer button already covers it, the banner-level one
        // would be a duplicate.
        expect(screen.queryByTestId('sync-modal-retry-failed')).toBeNull();
        expect(startButton()).toBeEnabled();
        unmount();

        mount([{id: 'alpha', targetIds: ['a1', 'a2'], doSyncFn: answersWith('partial')}]);
        await fireEvent.click(startButton());
        await settled();
        expect(screen.getByTestId('sync-modal-retry-failed')).toBeInTheDocument();
    });

    it('changes the footer button from "sync everything" to "retry the failures"', async () => {
        const fn = answersFrom({a1: 'failed', a2: 'ok'}, {a1: 'ok'});
        mount([{id: 'alpha', targetIds: ['a1', 'a2'], doSyncFn: fn}]);

        await fireEvent.click(startButton());
        await settled();

        // Second press of the same control: it now carries handleRetryFailed, so it
        // asks for the one failure rather than the whole set again.
        await fireEvent.click(startButton());
        await waitFor(() => expect(statusOf('a1')).toBe('ok'));
        expect(idsAsked(fn, 2)).toEqual(['a1']);
    });

    it('hides the retry controls while a retry is in flight', async () => {
        const slow = deferred<SyncResult[]>();
        let call = 0;
        const fn = vi.fn(async (ids: string[]) => {
            if (call++ === 0) return ids.map((id) => result(id, 'failed'));
            return slow.promise;
        });
        mount([{id: 'alpha', targetIds: ['a1', 'a2'], doSyncFn: fn}]);

        await fireEvent.click(startButton());
        await settled();
        await fireEvent.click(screen.getByTestId('sync-modal-retry-failed'));

        await waitFor(() => expect(bodyState('data-busy')).toBe('true'));
        // The bulk control is gone and the footer one is disabled: no second
        // request can be started on top of the first.
        expect(screen.queryByTestId('sync-modal-retry-failed')).toBeNull();
        expect(startButton()).toBeDisabled();
        expect(screen.getByTestId('sync-modal-timeout')).toBeDisabled();

        slow.resolve([result('a1', 'ok'), result('a2', 'ok')]);
        await waitFor(() => expect(bodyState('data-busy')).toBe('false'));
    });
});

// =========================================================================
// Reopening
// =========================================================================

describe('SyncModalBase — reopening', () => {
    it('drops the previous run when the modal is closed and opened again', async () => {
        const fn = answersWith('failed');
        const {rerender} = mount([{id: 'alpha', targetIds: ['a1', 'a2'], doSyncFn: fn}]);

        await fireEvent.click(startButton());
        await settled();
        expect(summary().failed).toBe(2);
        expect(errorBanner()).toBeNull(); // failed results, but the call itself succeeded

        await rerender({open: false});
        await rerender({open: true});
        await tick();

        // A fresh open is a fresh sheet: no rows, no summary, no timeout flag, and
        // the footer offers a full sync again rather than a retry.
        expect(screen.queryByTestId('sync-modal-results')).toBeNull();
        expect(rowIds()).toEqual([]);
        expect(bodyState('data-timeout')).toBe('false');
        await fireEvent.click(startButton());
        await settled();
        expect(idsAsked(fn, 2)).toEqual(['a1', 'a2']);
    });

    it('recomputes the timeout floor from the item count of the new run', async () => {
        const {rerender} = mount([{id: 'alpha', targetIds: ['a1'], doSyncFn: answersWith('ok')}]);
        expect(screen.getByTestId('sync-modal-timeout')).toHaveValue(20);

        await rerender({open: false});
        await rerender({open: true, specs: [{id: 'alpha', targetIds: Array.from({length: 30}, (_, i) => `id${i}`), doSyncFn: answersWith('ok')}]});
        await tick();

        expect(screen.getByTestId('sync-modal-timeout')).toHaveValue(30);
    });
});

// =========================================================================
// The countdown
// =========================================================================

describe('SyncModalBase — countdown', () => {
    it('runs down while the request is in flight and disappears when it settles', async () => {
        vi.useFakeTimers();
        try {
            const slow = deferred<SyncResult[]>();
            mount([{id: 'alpha', targetIds: ['a1'], doSyncFn: () => slow.promise}]);

            await fireEvent.click(startButton());
            expect(screen.getByTestId('sync-modal-progress')).toHaveAttribute('data-remaining', '20');

            await vi.advanceTimersByTimeAsync(3_000);
            await tick();
            expect(screen.getByTestId('sync-modal-progress')).toHaveAttribute('data-remaining', '17');

            slow.resolve([result('a1', 'ok')]);
            await vi.advanceTimersByTimeAsync(150);
            await tick();

            // The bar is gone and the interval with it: further time changes nothing.
            expect(screen.queryByTestId('sync-modal-progress')).toBeNull();
            expect(bodyState('data-busy')).toBe('false');
        } finally {
            vi.useRealTimers();
        }
    });

    /**
     * Deliberate, and pinned so that changing it has to be a decision.
     *
     * The base has no timer that aborts. What cuts a request is the limit it hands
     * each section (`{timeoutMs}`, see "the request limit" below), which the
     * wrappers give to axios: never under 120 s, and 5 s past the field above that,
     * so the countdown always reaches 0 before the cut — at the default 20 s, a long
     * way before. Past the deadline the counter sits at 0, the bar is full, and the
     * modal stays busy until the section answers or gives up.
     */
    it('keeps waiting after the countdown reaches zero: the base never cuts a request itself', async () => {
        vi.useFakeTimers();
        try {
            const never = deferred<SyncResult[]>();
            const {onsynced} = mount([{id: 'alpha', targetIds: ['a1'], doSyncFn: () => never.promise}]);

            await fireEvent.click(startButton());
            await vi.advanceTimersByTimeAsync(60_000); // three times the 20s deadline
            await tick();

            expect(screen.getByTestId('sync-modal-progress')).toHaveAttribute('data-remaining', '0');
            expect(bodyState('data-busy')).toBe('true');
            expect(bodyState('data-timeout')).toBe('false'); // never flagged
            expect(onsynced).not.toHaveBeenCalled();

            never.resolve([result('a1', 'ok')]);
            await vi.advanceTimersByTimeAsync(150);
            await tick();
            // …and it is still accepted, a minute past the stated timeout.
            expect(statusOf('a1')).toBe('ok');
        } finally {
            vi.useRealTimers();
        }
    });
});

// =========================================================================
// What the ticker must not outlive
// =========================================================================

/**
 * Repeating timers still alive, once every one-shot has had its chance to fire.
 *
 * A `setTimeout` that has not fired yet is a pending timer too, and opening the
 * modal schedules a few, so a raw count says nothing. Advance the clock far
 * enough and only a *repeating* timer can still be there — and the component has
 * exactly one, the 100 ms countdown ticker.
 *
 * Counting timers is a strange thing for a component test to do, and it is the
 * right thing here: an orphaned ticker writes to a `$state` that nothing renders
 * any more, so it has no shape in the DOM at all. There is nothing else to look
 * at. It simply keeps waking the machine ten times a second.
 */
async function tickersAlive(): Promise<number> {
    await vi.advanceTimersByTimeAsync(2_000);
    await flush();
    return vi.getTimerCount();
}

/**
 * A third test used to live here: that starting a second run over a first does
 * not lose the first ticker — the reference is a single variable, so overwriting
 * it puts the old interval beyond the reach of any later `stopCountdown()`. It
 * was a real condition, reachable through `handleRetrySingle`, which did not
 * gate on `syncing` and so let two runs overlap. It is gone because the path is:
 * `handleRetrySingle` now returns early while a run is in flight, and it was the
 * only door — `handleSyncAll` and `handleRetryFailed` are not exported, the
 * footer button is disabled while syncing, and a reopened modal has no rows to
 * retry from. The `stopCountdown()` that now opens `startCountdown()` is what
 * remains: a net under a condition nobody can create today, kept for the day the
 * guard moves. It has no test because it can no longer be provoked, and this
 * paragraph is the reason rather than an oversight.
 */
describe('SyncModalBase — the ticker outlives neither the modal nor the run', () => {
    /**
     * The abandoned run cannot stop its own ticker: its `finally` only cleans up
     * while its epoch is still on screen, and by then it is not — that is the
     * whole point of the session guard. So the close has to do it, and the close
     * is the moment to do it: the countdown is a display, and nobody is looking.
     */
    it('stops ticking the moment the user walks away, without waiting for the answer', async () => {
        vi.useFakeTimers();
        try {
            const inflight = deferred<SyncResult[]>();
            const {rerender} = mount([{id: 'alpha', targetIds: ['a1'], doSyncFn: () => inflight.promise}]);

            await fireEvent.click(startButton());
            await vi.advanceTimersByTimeAsync(3_000);
            await tick();
            // Precondition, verified rather than assumed: it really is ticking —
            // the number on screen moved…
            expect(screen.getByTestId('sync-modal-progress')).toHaveAttribute('data-remaining', '17');
            // …and there is exactly one repeating timer behind it.
            expect(await tickersAlive()).toBe(1);

            await rerender({open: false});
            expect(await tickersAlive()).toBe(0);

            // The request is still out there — closing does not cancel it, which
            // is deliberate — so its answer lands on a session nobody is watching.
            // That must not bring anything back to life either.
            inflight.resolve([result('a1', 'ok')]);
            await inflight.promise;
            expect(await tickersAlive()).toBe(0);
        } finally {
            vi.useRealTimers();
        }
    });

    /**
     * `open` is never set to false here. That is the `{#if}` case —
     * TransactionFormModal drops the whole component rather than closing it — so
     * the effect's close branch never runs, and the destroy hook is the only
     * thing left between a ticker and the life of the page.
     */
    it('stops ticking when the modal is destroyed, which is a close the effect never sees', async () => {
        vi.useFakeTimers();
        try {
            const inflight = deferred<SyncResult[]>();
            const {unmount} = mount([{id: 'alpha', targetIds: ['a1'], doSyncFn: () => inflight.promise}]);

            await fireEvent.click(startButton());
            await tick();
            expect(screen.getByTestId('sync-modal-progress')).toBeInTheDocument();
            expect(await tickersAlive()).toBe(1);

            unmount();
            expect(await tickersAlive()).toBe(0);
        } finally {
            vi.useRealTimers();
        }
    });
});

// =========================================================================
// Callbacks out
// =========================================================================

describe('SyncModalBase — callbacks', () => {
    it('reaches onclose from both the header dismiss and the footer button', async () => {
        const {onclose, onsynced} = mount([{id: 'alpha', targetIds: ['a1'], doSyncFn: answersWith('ok')}]);

        await fireEvent.click(screen.getByTestId('sync-modal-dismiss'));
        await fireEvent.click(screen.getByTestId('sync-modal-close'));

        expect(onclose).toHaveBeenCalledTimes(2);
        expect(onsynced).not.toHaveBeenCalled();
    });

    it('announces the sync even when every single item failed', async () => {
        // Deliberate: `doSyncSection` swallows the error into failed rows, so the
        // parent is still told to refresh. Pinned because a caller that assumes
        // "onsynced ⇒ something changed" would be wrong.
        const {onsynced} = mount([{id: 'alpha', targetIds: ['a1'], doSyncFn: vi.fn().mockRejectedValue(new Error('down'))}]);

        await fireEvent.click(startButton());
        await settled();
        expect(onsynced).toHaveBeenCalledTimes(1);
    });
});

// =========================================================================
// Silence is an outcome — an item asked about never leaves without one
// =========================================================================

describe('SyncModalBase — items the answer does not cover', () => {
    /**
     * The rule: an id that was requested and never reported on gets a row of its
     * own, marked failed. It used to get nothing — no row, and a summary whose
     * denominator was "results received", so a backend answering about one of two
     * ids produced a green "1/1".
     */
    it('gives an id the section never reported on a failed row of its own', async () => {
        const partialAnswer = vi.fn(async () => [result('a1', 'ok', 5, 5)]);
        mount([{id: 'alpha', targetIds: ['a1', 'a2'], doSyncFn: partialAnswer}]);

        await fireEvent.click(startButton());
        await idle();

        expect(idsAsked(partialAnswer)).toEqual(['a1', 'a2']);
        // Both ids are on screen, and the one nobody spoke about is a failure.
        expect(rowIds().sort()).toEqual(['a1', 'a2']);
        expect(statusOf('a1')).toBe('ok');
        expect(statusOf('a2')).toBe('failed');
        // The section's own counters now agree, which is the point.
        expect(num(sectionOf('alpha'), 'data-result-count')).toBe(2);
        expect(num(sectionOf('alpha'), 'data-target-count')).toBe(2);
        // And the run cannot be read as a clean success any more.
        expect(summary()).toMatchObject({success: 1, total: 2, failed: 1});
        expect(summaryVariant()).toBe('info-banner-warning');
    });

    /**
     * The synthetic row is a failure like any other, so it is retryable: the
     * footer button switches to the retry job and asks about the silent id alone.
     */
    it('lets the user retry the id that was never reported on', async () => {
        let call = 0;
        const fn = vi.fn(async (ids: string[]) => (call++ === 0 ? [result('a1', 'ok', 5, 5)] : ids.map((id) => result(id, 'ok', 2, 2))));
        mount([{id: 'alpha', targetIds: ['a1', 'a2'], doSyncFn: fn}]);

        await fireEvent.click(startButton());
        await idle();
        expect(statusOf('a2')).toBe('failed');

        // One failure only, so the bulk control stays away and the footer does it.
        expect(screen.queryByTestId('sync-modal-retry-failed')).toBeNull();
        await fireEvent.click(startButton());
        await waitFor(() => expect(statusOf('a2')).toBe('ok'));

        expect(idsAsked(fn, 2)).toEqual(['a2']);
        expect(summary()).toMatchObject({success: 2, total: 2, failed: 0});
    });

    /**
     * The other half of the same rule: an answer that covers nothing replaces
     * nothing. The failures — and the controls that repair them — survive.
     */
    it('keeps the failed rows, and their retry control, when the retry answers with nothing', async () => {
        let call = 0;
        const fn = vi.fn(async (ids: string[]) => (call++ === 0 ? ids.map((id) => result(id, 'failed')) : []));
        mount([{id: 'alpha', targetIds: ['a1', 'a2'], doSyncFn: fn}]);

        await fireEvent.click(startButton());
        await settled();
        expect(summary().failed).toBe(2);

        await fireEvent.click(screen.getByTestId('sync-modal-retry-failed'));
        await waitFor(() => expect(fn).toHaveBeenCalledTimes(2));
        await idle();

        expect(idsAsked(fn, 2)).toEqual(['a1', 'a2']);
        // Nothing was erased, nothing was invented, and the way out is still there.
        expect(rowIds().sort()).toEqual(['a1', 'a2']);
        expect(statusOf('a1')).toBe('failed');
        expect(statusOf('a2')).toBe('failed');
        expect(summary()).toMatchObject({success: 0, total: 2, failed: 2});
        expect(screen.getByTestId('sync-modal-retry-failed')).toBeInTheDocument();
    });

    /**
     * A row that already has an outcome is not overwritten by silence either:
     * the successful half of a first run survives a retry aimed at the failures.
     */
    it('leaves untouched the rows the retry did not ask about', async () => {
        const fn = answersFrom({a1: 'ok', a2: 'failed'}, {a2: 'ok'});
        mount([{id: 'alpha', targetIds: ['a1', 'a2'], doSyncFn: fn}]);

        await fireEvent.click(startButton());
        await idle();
        expect(statusOf('a1')).toBe('ok');

        await fireEvent.click(startButton());
        await waitFor(() => expect(statusOf('a2')).toBe('ok'));

        expect(idsAsked(fn, 2)).toEqual(['a2']);
        expect(statusOf('a1')).toBe('ok');
        expect(rowIds().sort()).toEqual(['a1', 'a2']);
        expect(summary()).toMatchObject({success: 2, total: 2, failed: 0});
    });
});

// =========================================================================
// One session at a time
// =========================================================================

describe('SyncModalBase — sessions', () => {
    /**
     * `handleRetrySingle` was the only one of the three entry points that did not
     * clear `isTimeout`, so a successful per-row retry left the modal claiming the
     * previous attempt had timed out — and that flag is what picks the footer's
     * label.
     */
    it('clears the timeout flag after a successful single-row retry', async () => {
        let call = 0;
        const fn = vi.fn(async (ids: string[]) => {
            if (call++ === 0) throw {code: 'ECONNABORTED', message: 'aborted'};
            return ids.map((id) => result(id, 'ok'));
        });
        mount([{id: 'alpha', targetIds: ['a1'], doSyncFn: fn}]);

        await fireEvent.click(startButton());
        await settled();
        expect(bodyState('data-timeout')).toBe('true');

        await fireEvent.click(within(rowOf('a1')).getByTestId('sync-retry-row'));
        await waitFor(() => expect(statusOf('a1')).toBe('ok'));
        await idle();

        expect(errorBanner()).toBeNull();
        expect(bodyState('data-timeout')).toBe('false');
    });

    /**
     * Closing does not cancel: the backend keeps working, deliberately. What
     * changed is that the abandoned run's signals are ignored — reopening gives a
     * clean, idle modal, and the late answer lands nowhere.
     *
     * The absence is only worth asserting next to a presence, so the last act
     * starts a fresh sync in the new session and watches it render: the modal was
     * perfectly able to show a result, it just would not show *that* one.
     */
    it('ignores the answer to a run the user has walked away from', async () => {
        const stale = deferred<SyncResult[]>();
        let answer: () => Promise<SyncResult[]> = () => stale.promise;
        const fn = vi.fn(() => answer());
        const {onsynced, rerender} = mount([{id: 'alpha', targetIds: ['a1'], doSyncFn: fn}]);

        await fireEvent.click(startButton());
        await waitFor(() => expect(bodyState('data-busy')).toBe('true'));

        await rerender({open: false});
        expect(screen.queryByTestId('sync-modal-body')).toBeNull();

        await rerender({open: true});
        await tick();
        // A new session: idle, empty, and ready — not stuck on the old progress bar.
        expect(bodyState('data-busy')).toBe('false');
        expect(startButton()).toBeEnabled();
        expect(rowIds()).toEqual([]);
        expect(screen.queryByTestId('sync-modal-results')).toBeNull();

        stale.resolve([result('a1', 'ok', 9, 9)]);
        await stale.promise;
        await flush();

        // The late answer is dropped, and the parent is not told to reload.
        expect(rowIds()).toEqual([]);
        expect(screen.queryByTestId('sync-modal-results')).toBeNull();
        expect(bodyState('data-busy')).toBe('false');
        expect(onsynced).not.toHaveBeenCalled();

        // Presence barrier: the same modal renders a result asked for here.
        answer = async () => [result('a1', 'partial', 3, 3)];
        await fireEvent.click(startButton());
        await idle();
        expect(statusOf('a1')).toBe('partial');
        expect(onsynced).toHaveBeenCalledTimes(1);
    });
});

// =========================================================================
// The request limit: what the user agreed to wait is what a request may take
// =========================================================================

/**
 * The Timeout field is the user's patience, and the requests used to ignore it:
 * the wrappers capped every call at 120 s whatever was typed, so a field raised to
 * 300 s bought a countdown that kept running after the request had been cut.
 *
 * The base now hands each section the limit its request may take, as the second
 * argument of `doSyncFn` — `{timeoutMs}`: never under the old 120 s floor, and 5 s
 * past the field above it, so the countdown reaches 0 before the cut and never
 * after. The wrappers give it to axios; their own tests check that leg.
 */
describe('SyncModalBase — the request limit it hands each section', () => {
    it('gives every section 120 s while the field sits at its default', async () => {
        const alpha = answersWith('ok');
        const beta = answersWith('ok');
        mount([
            {id: 'alpha', targetIds: ['a1'], doSyncFn: alpha},
            {id: 'beta', targetIds: ['b1'], doSyncFn: beta},
        ]);
        // Precondition, read rather than assumed: the default is far under the floor.
        expect(screen.getByTestId('sync-modal-timeout')).toHaveValue(20);

        await fireEvent.click(startButton());
        await settled();

        expect(idsAsked(alpha)).toEqual(['a1']);
        expect.soft(requestOf(alpha), 'section alpha').toEqual(expect.objectContaining({timeoutMs: 120_000}));
        expect.soft(requestOf(beta), 'section beta').toEqual(expect.objectContaining({timeoutMs: 120_000}));
    });

    it.each([
        // The floor still wins up to 115 s: 115 s and its 5 s of grace are exactly 120 s.
        [110, 120_000],
        [115, 120_000],
        // Past it the field leads, 5 s ahead of the countdown.
        [116, 121_000],
        [300, 305_000],
    ])('turns a field of %i s into a %i ms limit', async (seconds, limitMs) => {
        const fn = answersWith('ok');
        mount([{id: 'alpha', targetIds: ['a1'], doSyncFn: fn}]);

        await setTimeoutField(seconds);
        await fireEvent.click(startButton());
        await settled();

        expect(requestOf(fn)).toEqual(expect.objectContaining({timeoutMs: limitMs}));
    });

    /**
     * The field stays editable after a failure precisely so the user can raise it
     * and retry. The limit must therefore be read when each request leaves — by all
     * three doors: the first run, the bulk retry and a single row's retry.
     */
    it('reads the field each time a request leaves, retries included', async () => {
        const fn = answersFrom({a1: 'failed', a2: 'failed'}, {a1: 'failed', a2: 'failed'}, {a1: 'ok'});
        mount([{id: 'alpha', targetIds: ['a1', 'a2'], doSyncFn: fn}]);

        await fireEvent.click(startButton());
        await settled();
        expect.soft(requestOf(fn, 1), 'first run').toEqual(expect.objectContaining({timeoutMs: 120_000}));

        // Raised after the failure, then everything failed is retried…
        await setTimeoutField(300);
        await fireEvent.click(screen.getByTestId('sync-modal-retry-failed'));
        await waitFor(() => expect(fn).toHaveBeenCalledTimes(2));
        await idle();
        expect(idsAsked(fn, 2)).toEqual(['a1', 'a2']);
        expect.soft(requestOf(fn, 2), 'bulk retry').toEqual(expect.objectContaining({timeoutMs: 305_000}));

        // …raised again, then one row is retried on its own.
        await setTimeoutField(400);
        await fireEvent.click(within(rowOf('a1')).getByTestId('sync-retry-row'));
        await waitFor(() => expect(statusOf('a1')).toBe('ok'));
        expect(idsAsked(fn, 3)).toEqual(['a1']);
        expect.soft(requestOf(fn, 3), 'single-row retry').toEqual(expect.objectContaining({timeoutMs: 405_000}));
    });

    /**
     * "Timed out after 20 s" over a request that was given 120 s is a false
     * statement, and it points the user at the wrong fix. The banner names the
     * limit that was applied. Asserted as numbers — the sentence is the
     * catalogue's, the figure is not.
     */
    it.each([
        [20, 120],
        [300, 305],
    ])('names the applied limit, not the field, when the request times out (field %i s, limit %i s)', async (fieldSec, appliedSec) => {
        mount([{id: 'alpha', targetIds: ['a1'], doSyncFn: vi.fn().mockRejectedValue({code: 'ECONNABORTED', message: 'aborted'})}]);
        await setTimeoutField(fieldSec);

        await fireEvent.click(startButton());
        await settled();
        expect(bodyState('data-timeout')).toBe('true');

        const said = errorBanner()?.textContent ?? '';
        // Digit boundaries, not word boundaries: "120s" must count as citing 120,
        // and the 20 inside "120" must not count as citing the field.
        expect.soft(said, 'the applied limit is named').toMatch(new RegExp(`(?<!\\d)${appliedSec}(?!\\d)`));
        expect.soft(said, 'the field is not').not.toMatch(new RegExp(`(?<!\\d)${fieldSec}(?!\\d)`));
    });
});

// =========================================================================
// The warning before a sync that replaces stored data (C-66, F-094)
// =========================================================================

/**
 * A sync writes every date the data provider returns and replaces what is stored,
 * manual edits included: the provider wins. The dialog says so before Start, once
 * per active section whose targets already hold stored rows in the range — which
 * only the wrappers know, and hand over as `section.existingIds`.
 *
 * A warning is addressed by `{testId}-overwrite-warning` (the harness's testId is
 * `harness-sync-modal`) and read through its three attributes: `data-section`,
 * `data-existing` (the targets that are also in `existingIds`) and `data-total`
 * (the section's targets). Its sentence is the catalogue's `fx.sync.overwriteWarning`,
 * resolved here through the formatter the component uses — never pinned — and only
 * after checking that the key exists: a missing key resolves to itself, and a dialog
 * printing the key would then match.
 *
 * Absences are always asserted beside a presence (a warned section in the same
 * dialog, or the same dialog before Start): "no warning" is also what a dialog that
 * never warns renders.
 *
 * Red today: `SyncSection` has no `existingIds`, the base renders no warning, and the
 * catalogues have no `fx.sync.overwriteWarning`.
 */
describe('SyncModalBase — the warning before a sync that replaces stored data', () => {
    const OVERWRITE_KEY = 'fx.sync.overwriteWarning';
    const WARNING = 'harness-sync-modal-overwrite-warning';

    /** Whitespace between template nodes comes from the markup, not from the sentence. */
    function normalize(text: string | null | undefined): string {
        return (text ?? '').replace(/\s+/g, ' ').trim();
    }

    function warnings(): HTMLElement[] {
        return [...document.querySelectorAll<HTMLElement>(`[data-testid="${WARNING}"]`)];
    }

    /** Every warning on screen as its three attributes, by section: duplicates stay visible. */
    function warned(): {section: string; existing: number; total: number}[] {
        return warnings()
            .map((el) => ({section: el.getAttribute('data-section') ?? '', existing: num(el, 'data-existing'), total: num(el, 'data-total')}))
            .sort((a, b) => a.section.localeCompare(b.section));
    }

    /** The text of the one warning about `section`, whitespace normalised. */
    function warningText(section: string): string {
        const matches = warnings().filter((el) => el.getAttribute('data-section') === section);
        if (matches.length !== 1) throw new Error(`expected one overwrite warning for section ${section}, found ${matches.length}; warned: ${JSON.stringify(warned())}`);
        return normalize(matches[0].textContent);
    }

    /** The catalogue's sentence for these counts, formatted as the component formats it. */
    function sentence(existing: number, total: number): string {
        leaf(enCatalogue, OVERWRITE_KEY); // throws while the key is missing: it would resolve to itself
        return normalize(get(_)(OVERWRITE_KEY, {values: {existing, total}}));
    }

    it('warns once for a single section, with how many of its targets hold stored data, in the sentence alone', async () => {
        mount([{id: 'alpha', targetIds: ['a1', 'a2', 'a3'], existingIds: ['a1', 'a3'], doSyncFn: answersWith('ok')}]);

        expect(warned()).toEqual([{section: 'alpha', existing: 2, total: 3}]);
        // One active section: nothing to tell apart, so no title in front of the sentence.
        expect(warningText('alpha')).toBe(sentence(2, 3));
    });

    it('warns once per section when two are active, each led by its own title and worded with its own counts', async () => {
        mount([
            {id: 'alpha', targetIds: ['a1', 'a2'], existingIds: ['a2'], doSyncFn: answersWith('ok')},
            {id: 'beta', targetIds: ['b1', 'b2', 'b3'], existingIds: ['b1', 'b2', 'b3'], doSyncFn: answersWith('ok')},
        ]);

        expect(warned()).toEqual([
            {section: 'alpha', existing: 1, total: 2},
            {section: 'beta', existing: 3, total: 3},
        ]);
        // The harness titles a section `title:<id>`, a marker no catalogue holds.
        expect(warningText('alpha')).toMatch(/^title:alpha/);
        expect(warningText('alpha')).toContain(sentence(1, 2));
        expect(warningText('beta')).toMatch(/^title:beta/);
        expect(warningText('beta')).toContain(sentence(3, 3));
    });

    it('leads with the title whenever two sections are active, even when only one of them is warned', async () => {
        mount([
            {id: 'alpha', targetIds: ['a1', 'a2'], doSyncFn: answersWith('ok')},
            {id: 'beta', targetIds: ['b1', 'b2'], existingIds: ['b2'], doSyncFn: answersWith('ok')},
        ]);

        expect(warned()).toEqual([{section: 'beta', existing: 1, total: 2}]);
        expect(warningText('beta')).toMatch(/^title:beta/);
        expect(warningText('beta')).toContain(sentence(1, 2));
    });

    it('ignores a section with no targets: it is not warned, and it does not bring the title in', async () => {
        mount([
            {id: 'alpha', targetIds: ['a1', 'a2'], existingIds: ['a1'], doSyncFn: answersWith('ok')},
            {id: 'beta', targetIds: [], existingIds: ['b1'], doSyncFn: answersWith('ok')},
        ]);

        expect(warned()).toEqual([{section: 'alpha', existing: 1, total: 2}]);
        expect(warningText('alpha')).toBe(sentence(1, 2));
    });

    it('says nothing for a section whose existing ids are absent, empty or none of its targets', async () => {
        mount([
            {id: 'absent', targetIds: ['n1'], doSyncFn: answersWith('ok')},
            {id: 'empty', targetIds: ['e1'], existingIds: [], doSyncFn: answersWith('ok')},
            {id: 'elsewhere', targetIds: ['x1', 'x2'], existingIds: ['y1', 'y2'], doSyncFn: answersWith('ok')},
            // The control: the one section with an overlap is warned, so the silence of
            // the other three is the rule and not a dialog that warns about nothing.
            {id: 'control', targetIds: ['c1'], existingIds: ['c1'], doSyncFn: answersWith('ok')},
        ]);

        expect(warned()).toEqual([{section: 'control', existing: 1, total: 1}]);
    });

    it('counts only the targets: an existing id the section does not sync is ignored, and one listed twice counts once', async () => {
        // zz and b1 are not synced here; a2 is, listed twice. The count is taken over the
        // targets, so it can never exceed the total.
        mount([{id: 'alpha', targetIds: ['a1', 'a2', 'a3'], existingIds: ['zz', 'a2', 'b1', 'a2'], doSyncFn: answersWith('ok')}]);

        expect(warned()).toEqual([{section: 'alpha', existing: 1, total: 3}]);
        expect(warningText('alpha')).toBe(sentence(1, 3));
    });

    it('names the stored prices entered by hand when the section counts them (manualCount): once, in the same warning', async () => {
        mount([
            {id: 'alpha', targetIds: ['a1', 'a2'], existingIds: ['a1', 'a2'], manualCount: 3, doSyncFn: answersWith('ok')},
            {id: 'beta', targetIds: ['b1'], existingIds: ['b1'], doSyncFn: answersWith('ok')},
        ]);

        const manualOf = (section: string): string | null =>
            warnings()
                .find((el) => el.getAttribute('data-section') === section)
                ?.getAttribute('data-manual') ?? null;
        expect(manualOf('alpha'), 'the count is republished as a number').toBe('3');
        expect(manualOf('beta'), 'a section with no manual count says nothing of it').toBeNull();
        const manualSentence = normalize(get(_)('assets.sync.overwriteManual', {values: {manual: 3}}));
        expect(manualSentence, 'the key exists: a missing one resolves to itself').not.toBe('assets.sync.overwriteManual');
        expect(warningText('alpha')).toContain(manualSentence);
        expect(warningText('beta')).not.toContain(manualSentence);
    });

    it('a manual count of 0 says nothing, and never warns by itself: no stored data in the targets, no warning', async () => {
        mount([
            {id: 'alpha', targetIds: ['a1'], existingIds: ['a1'], manualCount: 0, doSyncFn: answersWith('ok')},
            {id: 'beta', targetIds: ['b1'], existingIds: [], manualCount: 5, doSyncFn: answersWith('ok')},
        ]);

        expect(warned()).toEqual([{section: 'alpha', existing: 1, total: 1}]);
        expect(
            warnings()
                .find((el) => el.getAttribute('data-section') === 'alpha')
                ?.hasAttribute('data-manual'),
        ).toBe(false);
    });

    it('withdraws the warning when the sync starts, and the results do not bring it back, a failure included', async () => {
        const held = deferred<SyncResult[]>();
        mount([{id: 'alpha', targetIds: ['a1', 'a2'], existingIds: ['a1'], doSyncFn: () => held.promise}]);
        // The barrier: on screen before Start, so its absence below is the run's doing.
        expect(warned()).toEqual([{section: 'alpha', existing: 1, total: 2}]);

        await fireEvent.click(startButton());
        await waitFor(() => expect(bodyState('data-busy')).toBe('true'));
        expect(warned()).toEqual([]);

        // A failed row leaves the footer offering a retry: that is still this run, not a new one.
        held.resolve([result('a1', 'ok'), result('a2', 'failed')]);
        await settled();
        await idle();
        expect(summary().failed).toBe(1);
        expect(warned()).toEqual([]);
    });

    it('warns again when the dialog is opened afresh', async () => {
        const {rerender} = mount([{id: 'alpha', targetIds: ['a1', 'a2'], existingIds: ['a2'], doSyncFn: answersWith('ok')}]);
        await fireEvent.click(startButton());
        await settled();
        expect(warned()).toEqual([]);

        await rerender({open: false});
        await rerender({open: true});
        await tick();

        // A fresh open is a run that has not started: it is about to replace the same rows.
        expect(screen.queryByTestId('sync-modal-results')).toBeNull();
        expect(warned()).toEqual([{section: 'alpha', existing: 1, total: 2}]);
    });

    it('ships the sentence in all four catalogues, each in its own language', () => {
        const english = leaf(enCatalogue, OVERWRITE_KEY);
        for (const [locale, catalogue] of Object.entries({it: itCatalogue, fr: frCatalogue, es: esCatalogue})) {
            // Positive control: a sibling key the same reader finds, so a red below is the key, not the reader.
            expect(leaf(catalogue, 'fx.sync.start'), `fx.sync.start in ${locale}.json`).not.toBe('');
            // The catalogue build fills a missing translation from English, so presence alone proves nothing.
            expect(leaf(catalogue, OVERWRITE_KEY), `${OVERWRITE_KEY} in ${locale}.json is the English sentence: not translated`).not.toBe(english);
        }
    });
});

// =========================================================================
// The sentences the base writes itself
// =========================================================================

/**
 * Most of what the modal says is the catalogue's already. A handful of sentences
 * were written straight into the component in English — the bulk retry button, the
 * "{n} failed" half of the footer button, the timeout banner and the row message
 * beside it, the last-resort error — and they stay English in Italian.
 *
 * Read in Italian and asserted as the *absence* of the English: the keys that will
 * carry these sentences do not exist yet, so there is no translation to compare
 * against, only a leak to rule out. The positive control is a sentence the base
 * already takes from the catalogue, read in the same tree: it proves Italian is
 * really on screen, so an English word found next to it is a hard-coded one.
 */
describe('SyncModalBase — its own sentences come from the catalogue', () => {
    async function inItalian(body: () => Promise<void>): Promise<void> {
        await setupI18n('it');
        try {
            await body();
        } finally {
            await setupI18n('en');
        }
    }

    function expectItalianOnScreen() {
        // The control only discriminates if the two catalogues disagree on it.
        expect(leaf(itCatalogue, 'fx.sync.start')).not.toBe(leaf(enCatalogue, 'fx.sync.start'));
        expect(startButton()).toHaveTextContent(leaf(itCatalogue, 'fx.sync.start'));
    }

    it('counts the failures on both retry controls without an English "failed"', async () => {
        await inItalian(async () => {
            mount([{id: 'alpha', targetIds: ['a1', 'a2'], doSyncFn: answersWith('failed')}]);
            expectItalianOnScreen();

            await fireEvent.click(startButton());
            await settled();
            expect(summary().failed).toBe(2);

            // The count survives the rewording: it is the one part this test created.
            const bulk = screen.getByTestId('sync-modal-retry-failed').textContent ?? '';
            expect(bulk).toMatch(/(?<!\d)2(?!\d)/);
            expect.soft(bulk, 'bulk retry button').not.toMatch(/\bRetry\b/);
            expect.soft(bulk, 'bulk retry button').not.toMatch(/\bfailed\b/i);

            const footer = startButton().textContent ?? '';
            expect(footer).toMatch(/(?<!\d)2(?!\d)/);
            expect.soft(footer, 'footer button in retry mode').not.toMatch(/\bfailed\b/i);
        });
    });

    it('words the timeout banner and the timed-out row from the catalogue', async () => {
        await inItalian(async () => {
            mount([{id: 'alpha', targetIds: ['a1'], doSyncFn: vi.fn().mockRejectedValue({code: 'ECONNABORTED', message: 'aborted'})}]);
            expectItalianOnScreen();

            await fireEvent.click(startButton());
            await settled();
            expect(bodyState('data-timeout')).toBe('true');

            const banner = errorBanner()?.textContent ?? '';
            expect(banner.trim()).not.toBe('');
            expect.soft(banner, 'timeout banner').not.toMatch(/Request timed out|Increase the timeout/);
            expect.soft(rowOf('a1').getAttribute('data-message') ?? '', 'timed-out row').not.toMatch(/Timeout after/);
        });
    });

    it('falls back to a catalogue sentence when a failure carries no message at all', async () => {
        await inItalian(async () => {
            mount([{id: 'alpha', targetIds: ['a1'], doSyncFn: vi.fn().mockRejectedValue({})}]);
            expectItalianOnScreen();

            await fireEvent.click(startButton());
            await settled();
            expect(statusOf('a1')).toBe('failed');

            const banner = errorBanner()?.textContent ?? '';
            expect(banner.trim()).not.toBe('');
            expect.soft(banner, 'error banner').not.toMatch(/Sync failed/);
            expect.soft(rowOf('a1').getAttribute('data-message') ?? '', 'failed row').not.toMatch(/Sync failed/);
        });
    });
});

/** 85 BTN-9 R1: the tallies «N↓» and «NΔ» explain themselves, named by the word (fx.sync.fetchedName / changedName). */
describe('SyncModalBase — the tallies are named by their word (85 BTN-9)', () => {
    it('«5↓» is «Downloaded: 5» and «2Δ» «Changed: 2», each described by its tooltip', async () => {
        mount([{id: 'alpha', targetIds: ['a1'], doSyncFn: vi.fn(async () => [result('a1', 'ok', 5, 2)])}]);
        await fireEvent.click(startButton());
        await settled();
        const results = screen.getByTestId('sync-modal-results');
        const fetched = within(results).getByRole('button', {name: get(_)('fx.sync.fetchedName', {values: {n: 5}})});
        expect(fetched).toHaveAccessibleDescription(get(_)('fx.sync.tooltipFetched'));
        expect(fetched.textContent?.trim(), 'the screen shows the symbol').toBe('5↓');
        const changed = within(results).getByRole('button', {name: get(_)('fx.sync.changedName', {values: {n: 2}})});
        expect(changed).toHaveAccessibleDescription(get(_)('fx.sync.tooltipChanged'));
        expect(get(_)('fx.sync.fetchedName', {values: {n: 5}}), 'control: the key is in the catalogue').not.toBe('fx.sync.fetchedName');
    });
});
