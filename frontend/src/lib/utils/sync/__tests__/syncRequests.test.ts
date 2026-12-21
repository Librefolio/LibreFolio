// @vitest-environment jsdom
/**
 * syncRequests — unit tests (Vitest, jsdom for the i18n harness).
 *
 * `PageSyncModal`, `AssetSyncModal` and `FxSyncModal` each send their sync request and reshape the answer on their own;
 * this module is the one place for both halves, and for the two derivations the three dialogs hand to SyncModalBase.
 *
 * Contract:
 * - `requestAssetSync(targetIds, {start, end}, {timeoutMs})` sends one `{asset_id, date_range}` item per id and answers
 *   `SyncResult[]`: the id as a string, absent counters 0, absent errors [], the other asset fields as they are, never
 *   `detail`; a body without `results` is an empty list;
 * - `requestFxSync(targetIds, range, options)` sends `{pairs, start, end}` through `guardedFxSync`: the id is the pair,
 *   `detail` is carried; a busy pair (this tab's registry, or the server's 409) rejects with a plain Error that says
 *   `fxSyncBusyText`; any other error is rethrown as it is;
 * - `fxSyncBusyReason(pairs, tr)` is null when none of the pairs is syncing, else `fxSyncBusyText` naming the busy ones;
 * - `storedPriceWarning(counts)` gives the ids that hold stored prices and the number of those entered by hand.
 *
 * The fx guard is the real one. No assertion reads a catalogue phrase: the busy message is compared with what
 * `fxSyncBusyText` itself answers, and `fxSyncBusyReason` is given a translator of this file's own.
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';
import {get} from 'svelte/store';

import {setupI18n} from '$test/component';
import {_} from '$lib/i18n';
import {FxSyncBusyError, fxSyncBusyText, guardedFxSync, isFxPairSyncing, resetFxSyncGuard} from '$lib/features/fx/fxSyncGuard.svelte';

const mocks = vi.hoisted(() => ({prices: vi.fn(), rates: vi.fn()}));
vi.mock('$lib/api', () => ({
    zodiosApi: {
        sync_prices_bulk_api_v1_assets_prices_sync_post: mocks.prices,
        sync_rates_api_v1_fx_currencies_sync_post: mocks.rates,
    },
}));

import {fxSyncBusyReason, requestAssetSync, requestFxSync, storedPriceWarning} from '../syncRequests';

const range = {start: '2024-03-01', end: '2024-03-31'};
const options = {timeoutMs: 305_000};

/** A call that ends when the test says so. */
function pending<T>() {
    let resolve!: (value: T) => void;
    const promise = new Promise<T>((ok) => {
        resolve = ok;
    });
    return {promise, resolve};
}

/** The shape axios gives a 409 of the FX sync route. */
function conflict(pair: string) {
    return Object.assign(new Error('Request failed with status code 409'), {response: {status: 409, data: {detail: {code: 'fx_sync_in_progress', pairs: [{pair, started_at: '2024-03-31T10:00:00Z'}]}}}});
}

/** What the request rejected with; fails the test when it did not reject. */
async function rejectionOf(request: Promise<unknown>): Promise<unknown> {
    try {
        await request;
    } catch (error) {
        return error;
    }
    throw new Error('the request did not reject');
}

/** The busy message of these pairs, from the guard's own wording, in the reader's language. */
function busyMessage(...pairs: string[]): string {
    return fxSyncBusyText(get(_), new FxSyncBusyError(pairs, null));
}

beforeAll(async () => {
    await setupI18n('en');
});

beforeEach(() => {
    mocks.prices.mockReset();
    mocks.rates.mockReset();
});

afterEach(() => {
    resetFxSyncGuard();
});

describe('requestAssetSync', () => {
    it('sends one item per id over the range, with the request limit', async () => {
        mocks.prices.mockResolvedValue({results: []});

        await requestAssetSync(['7', '12'], range, options);

        expect(mocks.prices).toHaveBeenCalledTimes(1);
        expect(mocks.prices).toHaveBeenCalledWith(
            [
                {asset_id: 7, date_range: {start: '2024-03-01', end: '2024-03-31'}},
                {asset_id: 12, date_range: {start: '2024-03-01', end: '2024-03-31'}},
            ],
            {timeout: 305_000},
        );
    });

    it('carries the asset fields of each answer, the id as a string, and nothing else', async () => {
        const fields = {
            status: 'partial',
            points_fetched: 12,
            points_changed: 3,
            provider_used: 'justetf',
            message: 'some days missing',
            errors: ['first', 'second'],
            elapsed_ms: 450,
            inserted_count: 2,
            updated_count: 1,
            events_fetched: 4,
            events_changed: 2,
            history_starts: '2025-11-18',
        };
        // `detail` belongs to FX answers, `extra` to nobody: neither may reach a row.
        mocks.prices.mockResolvedValue({results: [{asset_id: 7, ...fields, detail: [{provider: 'ecb', leg: 'EUR-USD', dates_available: 1}], extra: 'x'}]});

        await expect(requestAssetSync(['7'], range, options)).resolves.toStrictEqual([{id: '7', ...fields}]);
    });

    it('reads absent counters as 0 and absent errors as an empty list', async () => {
        mocks.prices.mockResolvedValue({results: [{asset_id: 7, status: 'ok'}]});

        await expect(requestAssetSync(['7'], range, options)).resolves.toEqual([{id: '7', status: 'ok', points_fetched: 0, points_changed: 0, errors: []}]);
    });

    it('answers an empty list for a body without results', async () => {
        mocks.prices.mockResolvedValue({});

        await expect(requestAssetSync(['7'], range, options)).resolves.toEqual([]);
    });

    it('rethrows a failed request as it is', async () => {
        const failure = new Error('network down');
        mocks.prices.mockRejectedValue(failure);

        await expect(requestAssetSync(['7'], range, options)).rejects.toBe(failure);
    });
});

describe('requestFxSync', () => {
    it('sends the pairs and the range, with the request limit', async () => {
        mocks.rates.mockResolvedValue({results: []});

        await requestFxSync(['EUR-USD', 'EUR-GBP'], range, options);

        expect(mocks.rates).toHaveBeenCalledTimes(1);
        expect(mocks.rates).toHaveBeenCalledWith({pairs: ['EUR-USD', 'EUR-GBP'], start: '2024-03-01', end: '2024-03-31'}, {timeout: 305_000});
    });

    it('carries the FX fields of each answer, keyed by the pair, detail included', async () => {
        const fields = {
            status: 'partial',
            points_fetched: 21,
            points_changed: 4,
            provider_used: 'CHAIN:ecb+fed',
            message: 'one leg short',
            errors: ['leg error'],
            elapsed_ms: 1350,
            detail: [{provider: 'ecb', leg: 'EUR-USD', dates_available: 21}],
        };
        // Asset-only fields would draw an events line and a history note on a pair's row.
        mocks.rates.mockResolvedValue({results: [{pair: 'EUR-USD', ...fields, inserted_count: 2, updated_count: 1, events_fetched: 4, events_changed: 2, history_starts: '2025-11-18', extra: 'x'}]});

        await expect(requestFxSync(['EUR-USD'], range, options)).resolves.toStrictEqual([{id: 'EUR-USD', ...fields}]);
    });

    it('reads absent counters as 0 and absent errors as an empty list', async () => {
        mocks.rates.mockResolvedValue({results: [{pair: 'EUR-USD', status: 'ok'}]});

        await expect(requestFxSync(['EUR-USD'], range, options)).resolves.toEqual([{id: 'EUR-USD', status: 'ok', points_fetched: 0, points_changed: 0, errors: []}]);
    });

    it('answers an empty list for a body without results', async () => {
        mocks.rates.mockResolvedValue({});

        await expect(requestFxSync(['EUR-USD'], range, options)).resolves.toEqual([]);
    });

    it('holds its pairs while the request runs and lets them go when it ends', async () => {
        const call = pending<unknown>();
        mocks.rates.mockReturnValue(call.promise);

        const request = requestFxSync(['EUR-USD', 'EUR-GBP'], range, options);
        // Claimed at once: a second press in the same tick must already be refused.
        expect(isFxPairSyncing('EUR-USD')).toBe(true);
        expect(isFxPairSyncing('EUR-GBP')).toBe(true);
        call.resolve({results: []});
        await request;

        expect(isFxPairSyncing('EUR-USD')).toBe(false);
        expect(isFxPairSyncing('EUR-GBP')).toBe(false);
    });

    it('refuses a pair this tab is already syncing, saying so, without calling the API', async () => {
        const running = pending<void>();
        const first = guardedFxSync(['EUR-USD'], () => running.promise);

        const error = await rejectionOf(requestFxSync(['EUR-GBP', 'EUR-USD'], range, options));

        expect(mocks.rates).not.toHaveBeenCalled();
        expect((error as Error).constructor).toBe(Error);
        expect((error as Error).message).toBe(busyMessage('EUR-USD'));
        running.resolve();
        await first;
    });

    it('says the server’s 409 the same way, and lets its pairs go', async () => {
        mocks.rates.mockRejectedValue(conflict('EUR-USD'));

        const error = await rejectionOf(requestFxSync(['EUR-USD'], range, options));

        expect((error as Error).constructor).toBe(Error);
        expect((error as Error).message).toBe(busyMessage('EUR-USD'));
        expect(isFxPairSyncing('EUR-USD')).toBe(false);
    });

    it('rethrows any other error as the same object, and lets its pairs go', async () => {
        const failure = {response: {status: 500, data: {detail: 'fx service unavailable'}}};
        mocks.rates.mockRejectedValue(failure);

        await expect(requestFxSync(['EUR-USD'], range, options)).rejects.toBe(failure);
        expect(isFxPairSyncing('EUR-USD')).toBe(false);
    });
});

describe('fxSyncBusyReason', () => {
    /** Unlike any catalogue text: it shows the key and the pairs it was asked to say. */
    const fakeTranslator = () => vi.fn((key: string, opts?: {values?: Record<string, string>}) => `[[${key}|${opts?.values?.pairs}]]`);

    it('is null when none of the pairs is syncing', async () => {
        const running = pending<void>();
        const other = guardedFxSync(['CHF-USD'], () => running.promise);
        const tr = fakeTranslator();

        expect(fxSyncBusyReason(['EUR-USD', 'EUR-GBP'], tr)).toBeNull();
        expect(fxSyncBusyReason([], tr)).toBeNull();
        expect(tr).not.toHaveBeenCalled();

        running.resolve();
        await other;
    });

    it('names only the busy pairs, whichever way round they are asked', async () => {
        const running = pending<void>();
        const sync = guardedFxSync(['EUR-USD', 'CHF-EUR'], () => running.promise);
        const tr = fakeTranslator();

        expect(fxSyncBusyReason(['usd-eur', 'EUR-GBP', 'EUR-CHF'], tr)).toBe('[[fx.sync.alreadyRunning|EUR/USD, CHF/EUR]]');

        running.resolve();
        await sync;
        expect(fxSyncBusyReason(['EUR-USD'], tr)).toBeNull();
    });
});

describe('storedPriceWarning', () => {
    it('warns about nothing when nothing was counted', () => {
        expect(storedPriceWarning(new Map())).toEqual({existingIds: [], manualCount: 0});
    });

    it('lists the ids that hold stored prices, as strings, and sums the manual ones of every entry', () => {
        const counts = new Map([
            [3, {stored: 4, manual: 1}],
            [5, {stored: 0, manual: 0}],
            [8, {stored: 2, manual: 2}],
            // Not a shape the server gives; it separates «every entry» from «the warned ones».
            [9, {stored: 0, manual: 5}],
        ]);

        expect(storedPriceWarning(counts)).toEqual({existingIds: ['3', '8'], manualCount: 8});
    });
});
