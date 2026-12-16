// @vitest-environment jsdom
/**
 * The Δ columns and the Δ over the range of the FX list, without the page: what is kept while several requests are in
 * flight (the ledgers), what a failed request leaves, the columns the range shows, and the busy flag. Invented data.
 */
import {beforeEach, describe, expect, it, vi} from 'vitest';
import {createFxListPeriodChanges, type FxListPeriodChangesDeps} from './fxListPeriodChanges.svelte';

const {fetchChanges} = vi.hoisted(() => ({fetchChanges: vi.fn()}));

vi.mock('$lib/utils/periodChanges', async (importOriginal) => ({...(await importOriginal<typeof import('$lib/utils/periodChanges')>()), fetchFxPeriodChanges: fetchChanges}));

const PAIRS = [{config: {slug: 'AAA-BBB', base: 'AAA', quote: 'BBB'}}, {config: {slug: 'CCC-DDD', base: 'CCC', quote: 'DDD'}}];

/** The answer of the backend for some pairs: a 1D and a 1M Δ, both ways, and the Δ over the range. */
function answer(pairs: ReadonlyArray<{base: string; quote: string}>, value = 1) {
    return {
        periods: [
            {key: '1D', days: 1},
            {key: '1M', days: 30},
            {key: '5Y', days: 1826},
        ],
        deltasByPair: new Map(pairs.map(({base, quote}) => [`${base}/${quote}`, {direct: {'1D': value, '1M': value}, inverse: {'1D': -value, '1M': -value}}])),
        rangeDeltasByPair: new Map(pairs.map(({base, quote}) => [`${base}/${quote}`, {direct: {abs: value, pct: value}, inverse: {abs: -value, pct: -value}}])),
    };
}

function mount(range = {start: '2030-01-01', end: '2030-06-30'}) {
    const page = {alive: true, range, pairs: PAIRS};
    const deps: FxListPeriodChangesDeps = {pairs: () => page.pairs, period: () => page.range, alive: () => page.alive};
    return {page, changes: createFxListPeriodChanges(deps)};
}

beforeEach(() => {
    fetchChanges.mockReset();
});

describe('the Δ of the whole list', () => {
    it('asks every pair up to the end of the range, from its first day, and keeps the answer by pair', async () => {
        const {changes} = mount();
        fetchChanges.mockImplementation(async (pairs) => answer(pairs, 2));
        await changes.loadPeriodChanges();
        expect(fetchChanges).toHaveBeenCalledWith(
            [
                {base: 'AAA', quote: 'BBB'},
                {base: 'CCC', quote: 'DDD'},
            ],
            '2030-06-30',
            '2030-01-01',
        );
        expect(changes.deltasOf('AAA', 'BBB')?.direct['1D']).toBe(2);
        expect(changes.deltasOf('AAA', 'BBB')?.inverse['1D']).toBe(-2);
        expect(changes.rangeDeltasOf('CCC', 'DDD')?.direct.pct).toBe(2);
        expect(changes.deltasOf('XXX', 'YYY')).toBeUndefined();
    });

    it('shows only the periods the range is long enough for, and never the fixed 1D', async () => {
        const {changes} = mount();
        fetchChanges.mockImplementation(async (pairs) => answer(pairs));
        await changes.loadPeriodChanges();
        expect(changes.visiblePeriods.map((period) => period.key)).toEqual(['1M']);
    });

    it('says busy while a request is on its way, unless the load is silent', async () => {
        const {changes} = mount();
        let release: (value: ReturnType<typeof answer>) => void = () => undefined;
        fetchChanges.mockReturnValue(new Promise((resolve) => (release = resolve)));
        const load = changes.loadPeriodChanges();
        expect(changes.loading).toBe(true);
        release(answer(PAIRS.map((pair) => pair.config)));
        await load;
        expect(changes.loading).toBe(false);

        fetchChanges.mockReturnValue(new Promise((resolve) => (release = resolve)));
        const silent = changes.loadPeriodChanges(true);
        expect(changes.loading).toBe(false);
        release(answer(PAIRS.map((pair) => pair.config)));
        await silent;
    });

    it('keeps the values it has when a request for the same day fails', async () => {
        const {changes} = mount();
        fetchChanges.mockImplementation(async (pairs) => answer(pairs, 3));
        await changes.loadPeriodChanges();
        fetchChanges.mockRejectedValue(new Error('down'));
        vi.spyOn(console, 'error').mockImplementation(() => undefined);
        await changes.loadPeriodChanges();
        expect(changes.deltasOf('AAA', 'BBB')?.direct['1D']).toBe(3);
        expect(changes.loading).toBe(false);
    });

    it('drops the values of another day when a request for a new one fails', async () => {
        const {changes, page} = mount();
        fetchChanges.mockImplementation(async (pairs) => answer(pairs, 3));
        await changes.loadPeriodChanges();
        page.range = {start: '2030-01-01', end: '2030-07-31'};
        fetchChanges.mockRejectedValue(new Error('down'));
        vi.spyOn(console, 'error').mockImplementation(() => undefined);
        await changes.loadPeriodChanges();
        expect(changes.deltasOf('AAA', 'BBB')).toBeUndefined();
        expect(changes.rangeDeltasOf('AAA', 'BBB')).toBeUndefined();
    });

    it('asks nothing when there are no pairs, or when the page is not on screen', async () => {
        const {changes, page} = mount();
        page.alive = false;
        await changes.loadPeriodChanges();
        page.alive = true;
        page.pairs = [];
        await changes.loadPeriodChanges();
        expect(fetchChanges).not.toHaveBeenCalled();
    });

    it('drops an answer that arrives after the page has gone', async () => {
        const {changes, page} = mount();
        let release: (value: ReturnType<typeof answer>) => void = () => undefined;
        fetchChanges.mockReturnValue(new Promise((resolve) => (release = resolve)));
        const load = changes.loadPeriodChanges();
        page.alive = false;
        release(answer(PAIRS.map((pair) => pair.config)));
        await load;
        expect(changes.deltasOf('AAA', 'BBB')).toBeUndefined();
    });
});

describe('the Δ of one pair', () => {
    it('is merged into the others’, and asks only that pair', async () => {
        const {changes} = mount();
        fetchChanges.mockImplementation(async (pairs) => answer(pairs, 1));
        await changes.loadPeriodChanges();
        fetchChanges.mockImplementation(async (pairs) => answer(pairs, 9));
        await changes.loadPairPeriodChanges(1);
        expect(fetchChanges).toHaveBeenLastCalledWith([{base: 'CCC', quote: 'DDD'}], '2030-06-30', '2030-01-01');
        expect(changes.deltasOf('CCC', 'DDD')?.direct['1D']).toBe(9);
        expect(changes.deltasOf('AAA', 'BBB')?.direct['1D']).toBe(1);
    });

    it('does nothing for an index that is not a pair', async () => {
        const {changes} = mount();
        await changes.loadPairPeriodChanges(7);
        expect(fetchChanges).not.toHaveBeenCalled();
    });

    it('says busy while it is on its way, and ends even when it fails', async () => {
        const {changes} = mount();
        let fail: (reason: Error) => void = () => undefined;
        fetchChanges.mockReturnValue(new Promise((_resolve, reject) => (fail = reject)));
        vi.spyOn(console, 'error').mockImplementation(() => undefined);
        const load = changes.loadPairPeriodChanges(0);
        expect(changes.loading).toBe(true);
        fail(new Error('down'));
        await load;
        expect(changes.loading).toBe(false);
    });
});
