// @vitest-environment jsdom
/**
 * The shared period and the choice behind it: «1Y» is a year back from today, whatever day it is, while dates picked
 * by hand are those dates for good.
 *
 * The store reads the address and the tab's storage once, when its module loads. A reload of the page is therefore a
 * fresh import here (`reload`), over the address and the storage the page before it left.
 */
import {afterEach, beforeEach, describe, expect, it, vi} from 'vitest';

const KEY = 'librefolio_dateRange';
const YEAR = {preset: '1Y'} as const;

type Store = typeof import('./dateRangeStore.svelte');

/** The store of a page just loaded: the address as it stands, and then the layout's reading of it. */
async function reload(): Promise<Store> {
    vi.resetModules();
    const store: Store = await import('./dateRangeStore.svelte');
    if (store.seedFromUrl(new URL(window.location.href).searchParams)) address(store.getStart(), store.getEnd());
    return store;
}

const address = (start?: string, end?: string) => history.replaceState(null, '', start ? `/assets?start=${start}&end=${end}` : '/assets');
const days = (store: Store) => [store.getStart(), store.getEnd()];
const at = (day: string) => vi.setSystemTime(new Date(`${day}T10:00:00`));

beforeEach(() => {
    vi.useFakeTimers({toFake: ['Date']});
    at('2026-12-29');
    sessionStorage.clear();
    address();
});
afterEach(() => vi.useRealTimers());

describe('the period of a page just loaded', () => {
    it('nobody chose one: the last three months, a badge like any other', async () => {
        const store = await reload();
        expect(days(store)).toEqual(['2026-09-29', '2026-12-29']);
        expect(store.getPeriodChoice()).toEqual({preset: '3M'});
    });

    it.each([
        {name: 'a badge', choice: YEAR, before: ['2025-12-29', '2026-12-29'], after: ['2025-12-30', '2026-12-30']},
        {name: 'a period of one’s own', choice: {amount: 45, granularity: 'days'}, before: ['2026-11-14', '2026-12-29'], after: ['2026-11-15', '2026-12-30']},
    ] as const)('$name, the day after: it ends today again', async ({choice, before, after}) => {
        (await reload()).setDateRange(before[0], before[1], choice);
        at('2026-12-30');
        const store = await reload();
        expect(days(store)).toEqual(after);
        expect(store.getPeriodChoice()).toEqual(choice);
    });

    it('a badge whose dates are in the address too moves on, at the first reload and at the next', async () => {
        (await reload()).setDateRange('2025-12-29', '2026-12-29', YEAR);
        address('2025-12-29', '2026-12-29');
        at('2026-12-30');
        await reload();
        expect(window.location.search).toBe('?start=2025-12-30&end=2026-12-30');
        const again = await reload();
        expect(days(again)).toEqual(['2025-12-30', '2026-12-30']);
        expect(again.getPeriodChoice()).toEqual(YEAR);
        at('2026-12-31');
        expect(days(await reload())).toEqual(['2025-12-31', '2026-12-31']);
    });

    it('a link with other dates stays on them, today and the day after', async () => {
        (await reload()).setDateRange('2025-12-29', '2026-12-29', YEAR);
        address('2026-03-01', '2026-05-01');
        expect(days(await reload())).toEqual(['2026-03-01', '2026-05-01']);
        at('2026-12-30');
        const store = await reload();
        expect(days(store)).toEqual(['2026-03-01', '2026-05-01']);
        expect(store.getPeriodChoice()).toBeNull();
    });

    it('dates picked by hand stay, though they ended on the day they were picked', async () => {
        (await reload()).setDateRange('2026-06-10', '2026-12-29');
        at('2026-12-30');
        expect(days(await reload())).toEqual(['2026-06-10', '2026-12-29']);
    });

    it('«All» in the address is «All»', async () => {
        address('min', 'max');
        const store = await reload();
        expect(days(store)).toEqual(['min', 'max']);
        expect(store.getPeriodChoice()).toEqual({preset: 'MAX'});
    });

    it('one date alone in the address moves that end, and the period is no longer a badge', async () => {
        (await reload()).setDateRange('2025-12-29', '2026-12-29', YEAR);
        history.replaceState(null, '', '/assets?start=2026-02-01');
        const store = await reload();
        expect(days(store)).toEqual(['2026-02-01', '2026-12-29']);
        expect(store.getPeriodChoice()).toBeNull();
    });
});

describe('what the tab kept', () => {
    it('two dates alone, as an earlier version wrote them, are read as dates', async () => {
        sessionStorage.setItem(KEY, JSON.stringify({start: '2026-01-05', end: '2026-02-05'}));
        const store = await reload();
        expect(days(store)).toEqual(['2026-01-05', '2026-02-05']);
        expect(store.getPeriodChoice()).toBeNull();
    });

    it.each([{preset: '7Y'}, {preset: 3}, {amount: 0, granularity: 'days'}, {amount: 2.5, granularity: 'days'}, {amount: 5000, granularity: 'years'}, {amount: 3, granularity: 'eras'}, 'x', []])('a choice nobody can make, %j, leaves the dates', async (choice) => {
        sessionStorage.setItem(KEY, JSON.stringify({start: '2026-01-05', end: '2026-02-05', choice}));
        const store = await reload();
        expect(days(store)).toEqual(['2026-01-05', '2026-02-05']);
        expect(store.getPeriodChoice()).toBeNull();
    });
});

// The links between the pages carry the dates: an asset opened from the list has them in its address, nobody having touched the picker.
describe('the period nobody chose, in the address of a page opened from another', () => {
    it.each([
        {name: 'a tab just opened', before: () => {}},
        {name: 'another account in the same tab', before: (store: Store) => store.resetDateRange()},
    ])('$name: loaded again the next day, it is still the last three months', async ({before}) => {
        const store = await reload();
        before(store);
        const [start, end] = days(store);

        address(start, end);
        at('2026-12-30');
        const again = await reload();

        expect(again.getPeriodChoice()).toEqual({preset: '3M'});
        expect(days(again)).toEqual(['2026-09-30', '2026-12-30']);
    });
});

describe('while the page is open', () => {
    it('a badge moves to the new day, once', async () => {
        const store = await reload();
        store.setDateRange('2025-12-29', '2026-12-29', YEAR);
        expect(store.rollDateRange()).toBe(false);
        at('2026-12-30');
        expect(store.rollDateRange()).toBe(true);
        expect(days(store)).toEqual(['2025-12-30', '2026-12-30']);
        expect(store.rollDateRange()).toBe(false);
    });

    it('dates picked by hand do not move', async () => {
        const store = await reload();
        store.setDateRange('2025-12-29', '2026-12-29');
        at('2026-12-30');
        expect(store.rollDateRange()).toBe(false);
        expect(days(store)).toEqual(['2025-12-29', '2026-12-29']);
    });

    it('another account starts from the last three months, not from the choice of the one before', async () => {
        const store = await reload();
        store.setDateRange('2025-12-29', '2026-12-29', YEAR);
        store.resetDateRange();
        expect(days(store)).toEqual(['2026-09-29', '2026-12-29']);
        expect(store.getPeriodChoice()).toEqual({preset: '3M'});
        expect(sessionStorage.getItem(KEY)).not.toContain('1Y');
    });
});
