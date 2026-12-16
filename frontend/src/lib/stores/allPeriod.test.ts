/**
 * allPeriod — unit tests (Vitest, node).
 *
 * The «All» (MAX) period of the asset and FX pages: until the first day is known the page is «pending» and asks from `min`. The module
 * settles it on a day, or re-arms it, using the session memory of the series' first days (`firstSeriesDates`, the real one here).
 *
 * Contract:
 * - `rearmAllPeriod(page, kind, ids)`: a page that is not on «All» is left alone and `ids` is not read; otherwise the first day of
 *   each id of that kind is forgotten and `page.wait()` is called (with no id, that call alone);
 * - `settleOnDay(page, day)`: a pending page is settled on a defined day (`true`); otherwise it is not touched (`false`);
 * - `settleOnKnownDays(page, kind, ids)`: a page that is not pending gives `false` without reading `ids`; one id nothing is known
 *   about gives `false`; else the page is settled on the oldest known day (`true`). A series known to have no point does not count;
 *   with no day at all, or no id, `false`;
 * - `settleOnListedDays(page, kind, series)`: a page that is not pending gives `null` without reading `series`; with no `firstDay` at
 *   all, `null`, nothing remembered and nothing settled; else each first day is remembered, a series with none that is not `loading`
 *   is remembered as having no point, the page is settled on the oldest day, and `{oldest, series}` is returned;
 * - `createAllPeriod({selected, pending, write})`: the `AllPeriodPage` over a page's own state. `selected` and `pending` are read
 *   from the getters every time, never at creation; `settle(day)` writes `(false, day, day)`; `wait()` writes `(true, the start
 *   «min» stands for, 'min')`.
 */
import {beforeEach, describe, expect, it, vi} from 'vitest';
import {createAllPeriod, rearmAllPeriod, settleOnDay, settleOnKnownDays, settleOnListedDays} from './allPeriod';
import {resolveDateSentinel} from './dateRangeStore.svelte';
import {firstDateOf, forgetAllFirstDates, isFirstDateKnown, rememberFirstDate, rememberNoSeries, type SeriesKind} from './firstSeriesDates';

/** A page as the module sees it; `settle` and `wait` only record the call. */
function fakePage(over: {selected?: boolean; pending?: boolean} = {}) {
    return {selected: true, pending: true, ...over, settle: vi.fn<(day: string) => void>(), wait: vi.fn<() => void>()};
}

/** An entry of the list a page reads: its first day, when the answer holds a point. */
type Listed = {id: number | string; firstDay: string | undefined; loading?: boolean};

const KINDS: {kind: SeriesKind; other: SeriesKind; first: number | string; second: number | string; unlisted: number | string}[] = [
    {kind: 'asset', other: 'fx', first: 7, second: 8, unlisted: 9},
    {kind: 'fx', other: 'asset', first: 'EUR-USD', second: 'EUR-GBP', unlisted: 'EUR-CHF'},
];

beforeEach(() => {
    forgetAllFirstDates();
});

describe('rearmAllPeriod', () => {
    it('a page that is not on «All» is left alone: the ids are not read and nothing is forgotten', () => {
        rememberFirstDate('asset', 7, '1985-03-01');
        const page = fakePage({selected: false, pending: false});
        const ids = vi.fn(() => [7]);

        rearmAllPeriod(page, 'asset', ids);

        expect(ids).not.toHaveBeenCalled();
        expect(page.wait).not.toHaveBeenCalled();
        expect(page.settle).not.toHaveBeenCalled();
        expect(firstDateOf('asset', 7)).toBe('1985-03-01');
    });

    it.each(KINDS)('on «All», forgets what is known of each $kind id, and of those alone, then waits', ({kind, other, first, second, unlisted}) => {
        rememberFirstDate(kind, first, '1985-03-01');
        rememberNoSeries(kind, second);
        rememberFirstDate(kind, unlisted, '1990-01-02');
        rememberFirstDate(other, first, '1999-01-04');
        const page = fakePage({pending: false});

        rearmAllPeriod(page, kind, () => [first, second]);

        expect(isFirstDateKnown(kind, first), 'a first day is forgotten').toBe(false);
        expect(isFirstDateKnown(kind, second), 'so is a series known to have no point').toBe(false);
        expect(firstDateOf(kind, unlisted), 'an id that is not listed is kept').toBe('1990-01-02');
        expect(firstDateOf(other, first), 'the same id of the other kind is kept').toBe('1999-01-04');
        expect(page.wait).toHaveBeenCalledTimes(1);
        expect(page.settle).not.toHaveBeenCalled();
    });

    it('with no id it only waits', () => {
        rememberFirstDate('asset', 7, '1985-03-01');
        const page = fakePage({pending: false});

        rearmAllPeriod(page, 'asset', () => []);

        expect(page.wait).toHaveBeenCalledTimes(1);
        expect(page.settle).not.toHaveBeenCalled();
        expect(firstDateOf('asset', 7)).toBe('1985-03-01');
    });
});

describe('settleOnDay', () => {
    it('a pending page is settled on the day', () => {
        const page = fakePage();

        expect(settleOnDay(page, '1985-03-01')).toBe(true);

        expect(page.settle).toHaveBeenCalledTimes(1);
        expect(page.settle).toHaveBeenCalledWith('1985-03-01');
        expect(page.wait).not.toHaveBeenCalled();
    });

    it.each([
        {when: 'there is no day', pending: true, day: undefined},
        {when: 'the page is not pending', pending: false, day: '1985-03-01'},
    ])('when $when, the page is not touched', ({pending, day}) => {
        const page = fakePage({pending});

        expect(settleOnDay(page, day)).toBe(false);

        expect(page.settle).not.toHaveBeenCalled();
        expect(page.wait).not.toHaveBeenCalled();
    });
});

describe('settleOnKnownDays', () => {
    it('a page that is not pending: the ids are not read', () => {
        rememberFirstDate('asset', 7, '1985-03-01');
        const page = fakePage({pending: false});
        const ids = vi.fn(() => [7]);

        expect(settleOnKnownDays(page, 'asset', ids)).toBe(false);

        expect(ids).not.toHaveBeenCalled();
        expect(page.settle).not.toHaveBeenCalled();
    });

    it('one series nothing is known about keeps the page pending', () => {
        rememberFirstDate('asset', 7, '1985-03-01');
        rememberFirstDate('fx', '8', '1970-01-02');
        const page = fakePage();

        expect(
            settleOnKnownDays(page, 'asset', () => [7, 8]),
            'what is known of the same id of the other kind says nothing',
        ).toBe(false);

        expect(page.settle).not.toHaveBeenCalled();
    });

    it.each(KINDS)('every $kind series known: settled on the oldest day, those with no point not counting', ({kind, first, second, unlisted}) => {
        rememberFirstDate(kind, first, '1999-01-04');
        rememberNoSeries(kind, second);
        rememberFirstDate(kind, unlisted, '1985-03-01');
        const page = fakePage();

        expect(settleOnKnownDays(page, kind, () => [first, second, unlisted])).toBe(true);

        expect(page.settle).toHaveBeenCalledTimes(1);
        expect(page.settle).toHaveBeenCalledWith('1985-03-01');
        expect(page.wait).not.toHaveBeenCalled();
    });

    it.each([
        {when: 'no series has a point', ids: [7, 8]},
        {when: 'the list is empty', ids: []},
    ])('when $when, there is no day to settle on', ({ids}) => {
        rememberNoSeries('asset', 7);
        rememberNoSeries('asset', 8);
        const page = fakePage();

        expect(settleOnKnownDays(page, 'asset', () => ids)).toBe(false);

        expect(page.settle).not.toHaveBeenCalled();
    });
});

describe('settleOnListedDays', () => {
    it('a page that is not pending: the series are not read and nothing is remembered', () => {
        const page = fakePage({pending: false});
        const series = vi.fn((): Listed[] => [{id: 7, firstDay: '1985-03-01'}]);

        expect(settleOnListedDays(page, 'asset', series)).toBeNull();

        expect(series).not.toHaveBeenCalled();
        expect(page.settle).not.toHaveBeenCalled();
        expect(isFirstDateKnown('asset', 7)).toBe(false);
    });

    it.each([
        {
            when: 'no series has a first day',
            listed: [
                {id: 7, firstDay: undefined},
                {id: 8, firstDay: undefined, loading: false},
                {id: 9, firstDay: undefined, loading: true},
            ],
        },
        {when: 'the list is empty', listed: []},
    ])('when $when: nothing is remembered and the page stays pending', ({listed}) => {
        const page = fakePage();

        expect(settleOnListedDays(page, 'asset', () => listed)).toBeNull();

        expect(page.settle).not.toHaveBeenCalled();
        for (const {id} of listed) expect(isFirstDateKnown('asset', id), `series ${id}`).toBe(false);
    });

    it.each(KINDS)('remembers each $kind first day and settles on the oldest', ({kind, other, first, second, unlisted}) => {
        const listed: Listed[] = [
            {id: first, firstDay: '1999-01-04'},
            {id: second, firstDay: '1985-03-01', loading: true},
            {id: unlisted, firstDay: '2001-05-05', loading: false},
        ];
        const page = fakePage();

        const settled = settleOnListedDays(page, kind, () => listed);

        expect(settled).toEqual({oldest: '1985-03-01', series: listed});
        expect(page.settle).toHaveBeenCalledTimes(1);
        expect(page.settle).toHaveBeenCalledWith('1985-03-01');
        expect(page.wait).not.toHaveBeenCalled();
        for (const {id, firstDay} of listed) {
            expect(firstDateOf(kind, id), `series ${id}`).toBe(firstDay);
            expect(isFirstDateKnown(other, id), `series ${id} of the other kind`).toBe(false);
        }
    });

    it('a series with no first day is known to have no point, unless it is still loading', () => {
        const page = fakePage();

        const settled = settleOnListedDays(page, 'asset', () => [
            {id: 7, firstDay: '1985-03-01'},
            {id: 8, firstDay: undefined},
            {id: 9, firstDay: undefined, loading: false},
            {id: 10, firstDay: undefined, loading: true},
        ]);

        expect(settled?.oldest).toBe('1985-03-01');
        for (const id of [8, 9]) {
            expect(isFirstDateKnown('asset', id), `series ${id} is known`).toBe(true);
            expect(firstDateOf('asset', id), `series ${id} has no first day`).toBeUndefined();
        }
        expect(isFirstDateKnown('asset', 10), 'a series still loading stays unknown').toBe(false);
    });
});

describe('createAllPeriod', () => {
    /** A page's own state, behind the getters and the writer it hands over. */
    function pageState() {
        const state = {selected: false, pending: false};
        const deps = {selected: vi.fn(() => state.selected), pending: vi.fn(() => state.pending), write: vi.fn<(pending: boolean, start: string, shown: string) => void>()};
        return {state, deps};
    }

    it('reads «selected» and «pending» from the page each time they are asked, and nothing when created', () => {
        const {state, deps} = pageState();

        const page = createAllPeriod(deps);

        expect(deps.selected).not.toHaveBeenCalled();
        expect(deps.pending).not.toHaveBeenCalled();
        expect(deps.write).not.toHaveBeenCalled();
        expect([page.selected, page.pending]).toEqual([false, false]);
        state.selected = true;
        expect([page.selected, page.pending]).toEqual([true, false]);
        state.pending = true;
        expect([page.selected, page.pending]).toEqual([true, true]);
    });

    it('settle(day) writes a period that no longer waits, on that day, shown as it is', () => {
        const {deps} = pageState();

        createAllPeriod(deps).settle('1985-03-01');

        expect(deps.write).toHaveBeenCalledTimes(1);
        expect(deps.write).toHaveBeenCalledWith(false, '1985-03-01', '1985-03-01');
    });

    it('wait() writes a pending period, on the start «min» stands for, shown as «min»', () => {
        const {deps} = pageState();

        createAllPeriod(deps).wait();

        expect(deps.write).toHaveBeenCalledTimes(1);
        expect(deps.write).toHaveBeenCalledWith(true, resolveDateSentinel('min'), 'min');
    });
});
