// @vitest-environment jsdom
/**
 * The rates and signals of the cards of the FX list, without the page: the one bulk read for the list, one pair's read, and
 * what a failed read leaves on screen (the rates a card shows, the message, the 404 that is an answer). Invented data;
 * every test uses pairs of its own, because the FX stores and the chart settings are shared by the whole file.
 */
import {beforeEach, describe, expect, it, vi} from 'vitest';
import {MIN_START} from '$lib/api/bulkBatches';
import type {FxDataPoint} from '$lib/features/fx/fxStoreRegistry';
import {createFxListRates, type FxListRatesDeps, type FxPairState} from './fxListRates.svelte';

const {bulk, notified} = vi.hoisted(() => ({bulk: vi.fn(), notified: vi.fn()}));

vi.mock('$lib/features/fx/fxStoreRegistry', async (importOriginal) => ({...(await importOriginal<typeof import('$lib/features/fx/fxStoreRegistry')>()), loadFxRatesAndSignalsBulk: bulk}));
vi.mock('$lib/stores/app/notify.svelte', () => ({notify: notified}));

let counter = 0;

const point = (date: string, rate: number): FxDataPoint => ({date, rate, backwardFillInfo: null}) as FxDataPoint;

/** A list of two pairs of its own, with the rates their cards show, and the getters the module reads. */
function mount(maxPending = false) {
    const id = ++counter;
    const shown = [point('2030-01-05', 1.5)];
    const pairs: FxPairState[] = [`R${id}A`, `R${id}C`].map((base, index) => ({config: {slug: `${base}-R${id}${index ? 'D' : 'B'}`, base, quote: `R${id}${index ? 'D' : 'B'}`, providers: []} as never, data: shown, loading: false}));
    const page = {alive: true, pairs, period: {start: '2030-01-01', end: '2030-03-31', maxPending}};
    const calls = {adopt: 0, resolve: 0, pairChanges: [] as number[]};
    const deps: FxListRatesDeps = {
        pairs: () => page.pairs,
        setPairs: (next) => (page.pairs = next),
        period: () => page.period,
        alive: () => page.alive,
        t: () => ((key: string) => key) as never,
        definitions: () => [],
        adoptKnownFirstDays: () => void calls.adopt++,
        resolveMaxStart: () => void calls.resolve++,
        loadPairPeriodChanges: async (index) => void calls.pairChanges.push(index),
    };
    return {page, calls, shown, rates: createFxListRates(deps)};
}

/** The answer of the bulk read: the rates of each asked pair. */
const answerFor = (rate: number) => async (requests: Array<{slug: string}>) => ({dataBySlug: new Map(requests.map((request) => [request.slug, [point('2030-01-06', rate)]])), signalsBySlug: new Map()});

const failure = (status: number) => Object.assign(new Error('failed'), {response: {status, data: {}}});

beforeEach(() => {
    bulk.mockReset();
    notified.mockReset();
    vi.spyOn(console, 'error').mockImplementation(() => undefined);
});

describe('the read of the whole list', () => {
    it('asks every pair in one request and gives each card its rates', async () => {
        const {rates, page, calls} = mount();
        bulk.mockImplementation(answerFor(2));
        await rates.fetchAllPairSeries();
        expect(bulk).toHaveBeenCalledTimes(1);
        expect(bulk.mock.calls[0][0].map((request: {slug: string}) => request.slug)).toEqual(page.pairs.map((pair) => pair.config.slug));
        expect(page.pairs.every((pair) => pair.data[0].rate === 2 && !pair.loading)).toBe(true);
        expect(calls.resolve).toBe(1);
        expect(rates.requestFailed).toBe(false);
    });

    it('asks from the first day «All» finds when «All» is still pending', async () => {
        const {rates, calls} = mount(true);
        bulk.mockImplementation(answerFor(2));
        await rates.fetchAllPairSeries();
        expect(bulk.mock.calls[0][0].every((request: {start: string}) => request.start === MIN_START)).toBe(true);
        expect(calls.adopt).toBe(1);
    });

    it('asks nothing when the page is not on screen or has no pair', async () => {
        const {rates, page} = mount();
        page.alive = false;
        await rates.fetchAllPairSeries();
        page.alive = true;
        page.pairs = [];
        await rates.fetchAllPairSeries();
        expect(bulk).not.toHaveBeenCalled();
    });

    it('drops an answer that arrives after the page has gone', async () => {
        const {rates, page} = mount();
        let release: (value: unknown) => void = () => undefined;
        bulk.mockReturnValue(new Promise((resolve) => (release = resolve)));
        const load = rates.fetchAllPairSeries();
        page.alive = false;
        release(await answerFor(5)(page.pairs.map((pair) => ({slug: pair.config.slug}))));
        await load;
        expect(page.pairs.every((pair) => pair.data[0].rate === 1.5)).toBe(true);
    });
});

describe('a read that fails', () => {
    it('leaves each card the rates it showed, ends its loading, and tells the caller once', async () => {
        const {rates, page, shown} = mount();
        const unread = vi.fn();
        bulk.mockRejectedValue(failure(500));
        await rates.fetchAllPairSeries(false, false, unread);
        expect(page.pairs.every((pair) => pair.data[0] === shown[0] && !pair.loading)).toBe(true);
        expect(unread).toHaveBeenCalledTimes(1);
    });

    it('throws it back when the caller asked for it', async () => {
        const {rates} = mount();
        bulk.mockRejectedValue(failure(500));
        await expect(rates.fetchAllPairSeries(true)).rejects.toThrow('failed');
    });

    it('takes a 404 for an answer: no rates here, and nobody is told', async () => {
        const {rates, page} = mount();
        const unread = vi.fn();
        bulk.mockRejectedValue(failure(404));
        await rates.fetchAllPairSeries(false, false, unread);
        expect(page.pairs.every((pair) => pair.data.length === 0 && !pair.loading)).toBe(true);
        expect(unread).not.toHaveBeenCalled();
    });

    it('settles «All» on the other pairs when the request from the first day is answered 404', async () => {
        const {rates, calls, page} = mount(true);
        bulk.mockRejectedValue(failure(404));
        await rates.fetchAllPairSeries(true);
        expect(calls.resolve).toBe(1);
        expect(page.pairs.every((pair) => !pair.loading)).toBe(true);
    });
});

describe('one pair', () => {
    it('is read with its Δ columns, and only that pair’s rates change', async () => {
        const {rates, page} = mount();
        bulk.mockImplementation(answerFor(7));
        await rates.fetchPairData(1);
        expect(bulk.mock.calls[0][0].map((request: {slug: string}) => request.slug)).toEqual([page.pairs[1].config.slug]);
        expect(page.pairs[1].data[0].rate).toBe(7);
        expect(page.pairs[0].data[0].rate).toBe(1.5);
    });

    it('asks the Δ columns of that pair even when its rates fail', async () => {
        const {rates, calls} = mount();
        bulk.mockRejectedValue(failure(500));
        await rates.fetchPairData(0, vi.fn());
        expect(calls.pairChanges).toEqual([0]);
    });

    it('does nothing for an index that is not a pair', async () => {
        const {rates} = mount();
        await rates.fetchPairData(9);
        expect(bulk).not.toHaveBeenCalled();
    });
});

describe('the message of a read the user asked for', () => {
    it('is one notification, named for the machine, while the page is on screen', () => {
        const {rates} = mount();
        rates.sayRatesNotReloaded(failure(500));
        expect(notified).toHaveBeenCalledTimes(1);
        expect(notified.mock.calls[0][0].name).toBe('fx.rates.reload-failed');
    });

    it('is not said once the page has gone', () => {
        const {rates, page} = mount();
        page.alive = false;
        rates.sayRatesNotReloaded(failure(500));
        expect(notified).not.toHaveBeenCalled();
    });
});
