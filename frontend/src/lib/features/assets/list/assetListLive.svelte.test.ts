// @vitest-environment jsdom
/**
 * The live quotes of the Assets list, without the page: when the poll runs, what a run keeps, and what an answer for a period
 * no longer on screen leaves alone. The poller is mocked: each case runs a poll itself. Invented data.
 */
import {flushSync} from 'svelte';
import {afterEach, beforeEach, describe, expect, it, vi} from 'vitest';
import type {ActivePollingOptions} from '$lib/features/live-updates/activePolling';
import {createAssetListLive} from './assetListLive.svelte';
import type {AssetState} from './assetListPrices';

const {startActivePolling, fetchCurrentPrices, poller} = vi.hoisted(() => ({
    startActivePolling: vi.fn(),
    fetchCurrentPrices: vi.fn(),
    poller: {pollNow: vi.fn(), stop: vi.fn()},
}));

vi.mock('$lib/features/live-updates/activePolling', () => ({startActivePolling}));
vi.mock('$lib/services/livePriceService', async (importOriginal) => ({...(await importOriginal<typeof import('$lib/services/livePriceService')>()), fetchCurrentPrices}));

// Periods in the past: a period that starts after today has no Δ to ask of a quote.
const quote = (value: number) => ({assetId: 1, value, currency: 'EUR', source: null, error: null, errorCode: null, retryAfter: null, asOfDate: null, rangeChange: null});

const destroy: Array<() => void> = [];

function mount() {
    const page = $state({range: {start: '2020-01-01', end: '2020-06-30'}, headToday: false, assets: [{id: 1}] as unknown as AssetState[]});
    const applyRangeDeltas = vi.fn();
    let live!: ReturnType<typeof createAssetListLive>;
    destroy.push(
        $effect.root(() => {
            live = createAssetListLive({
                assets: () => page.assets,
                setAssets: (next) => (page.assets = next),
                period: () => page.range,
                isMaxPending: () => false,
                isHeadToday: () => page.headToday,
                plotWidthOf: () => undefined,
                assetWithEntry: (asset) => asset,
                applyRangeDeltas,
            });
        }),
    );
    flushSync();
    const run = () => (startActivePolling.mock.lastCall?.[0] as ActivePollingOptions).run();
    return {page, live, applyRangeDeltas, run};
}

beforeEach(() => {
    vi.clearAllMocks();
    startActivePolling.mockReturnValue(poller);
});

afterEach(() => {
    while (destroy.length) destroy.pop()?.();
});

describe('the live poll', () => {
    it('runs only while the period ends today, and is not restarted by a reload of the same assets', () => {
        const {page, live} = mount();
        expect(startActivePolling).not.toHaveBeenCalled();

        page.headToday = true;
        flushSync();
        expect(startActivePolling).toHaveBeenCalledTimes(1);
        page.assets = [...page.assets];
        flushSync();
        expect(startActivePolling).toHaveBeenCalledTimes(1);
        live.pollNow();
        expect(poller.pollNow).toHaveBeenCalledTimes(1);

        page.headToday = false;
        flushSync();
        expect(poller.stop).toHaveBeenCalledTimes(1);
        live.pollNow();
        expect(poller.pollNow).toHaveBeenCalledTimes(1);
    });

    it('keeps each quote with its direction and hands on the Δ over the period', async () => {
        const {page, live, applyRangeDeltas, run} = mount();
        page.headToday = true;
        flushSync();
        fetchCurrentPrices.mockResolvedValue([quote(10)]);
        await run();
        expect(live.prices.get(1)?.value).toBe(10);
        fetchCurrentPrices.mockResolvedValue([quote(11)]);
        await run();
        expect(live.prices.get(1)).toEqual({value: 11, direction: 'up'});
        expect(applyRangeDeltas).toHaveBeenLastCalledWith([quote(11)], '2020-01-01', '2020-06-30');
    });

    it('does not apply to the new period an answer asked for the old one', async () => {
        const {page, applyRangeDeltas, run} = mount();
        page.headToday = true;
        flushSync();
        let release: (value: unknown) => void = () => undefined;
        fetchCurrentPrices.mockReturnValue(new Promise((resolve) => (release = resolve)));
        const running = run();
        page.range = {start: '2020-02-01', end: '2020-06-30'};
        release([quote(10)]);
        await running;
        expect(applyRangeDeltas).not.toHaveBeenCalled();
    });
});
