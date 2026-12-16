/**
 * allPeriod.ts — the «All» (MAX) period of the asset and FX pages, their lists and their details.
 *
 * «All» starts on the first day of what the page shows, which nobody knows before asking. Until then the page is *pending*: it
 * asks from the sentinel `min`, and the first day the answers hold settles the period. The page keeps the state (the date picker
 * is bound to it) and hands it over as an `AllPeriodPage`; here are the steps the pages share, over the first days the session
 * remembers (`firstSeriesDates.ts`).
 *
 * @module stores/allPeriod
 */

import {resolveDateSentinel} from './dateRangeStore.svelte';
import {firstDateOf, forgetFirstDate, isFirstDateKnown, rememberFirstDate, rememberNoSeries, type SeriesKind} from './firstSeriesDates';

/** The «All» period of a page, as the shared steps see it. */
export interface AllPeriodPage {
    /** «All» is the chosen preset. */
    readonly selected: boolean;
    /** «All» is waiting for its first day. */
    readonly pending: boolean;
    /** «All» starts on `day`. */
    settle(day: string): void;
    /** «All» waits for its first day again. */
    wait(): void;
}

/**
 * The page's state as an `AllPeriodPage`. `write` sets the three things the date picker reads: whether «All» is pending, the
 * first day of the period and the one the picker shows (`min` while pending).
 */
export function createAllPeriod(deps: {selected: () => boolean; pending: () => boolean; write: (pending: boolean, start: string, shown: string) => void}): AllPeriodPage {
    return {
        get selected() {
            return deps.selected();
        },
        get pending() {
            return deps.pending();
        },
        settle: (day) => deps.write(false, day, day),
        wait: () => deps.write(true, resolveDateSentinel('min'), 'min'),
    };
}

/** A series a list shows: its first day, if any answer gave one. */
export interface ListedSeries {
    id: number | string;
    firstDay: string | undefined;
    /** Still being read: that it has no day yet says nothing about it. */
    loading?: boolean;
}

function oldestDay(days: ReadonlyArray<string | undefined>): string | undefined {
    return days.filter((day): day is string => !!day).reduce<string | undefined>((oldest, day) => (oldest === undefined || day < oldest ? day : oldest), undefined);
}

/**
 * Before a reload that may have moved a first day (a sync, a save, Refresh): with «All», forget the days of `ids` and wait
 * again, or the period would stay on the day found before and never ask what now comes before it.
 */
export function rearmAllPeriod(page: AllPeriodPage, kind: SeriesKind, ids: () => ReadonlyArray<number | string>): void {
    if (!page.selected) return;
    for (const id of ids()) forgetFirstDate(kind, id);
    page.wait();
}

/** A pending «All» starts on `day`; `false`: nothing to settle. */
export function settleOnDay(page: AllPeriodPage, day: string | undefined): boolean {
    if (!page.pending || day === undefined) return false;
    page.settle(day);
    return true;
}

/**
 * FB-7b: «All» pending and the first day of every series of `ids` already known this session: it starts on the oldest, a real
 * day, and the series come from the caches, never asked from `min` again.
 */
export function settleOnKnownDays(page: AllPeriodPage, kind: SeriesKind, ids: () => ReadonlyArray<number | string>): boolean {
    if (!page.pending) return false;
    const listed = ids();
    if (listed.some((id) => !isFirstDateKnown(kind, id))) return false;
    return settleOnDay(page, oldestDay(listed.map((id) => firstDateOf(kind, id))));
}

/**
 * The answers of a list are in: a pending «All» starts on the oldest first day of its series, and each day is kept for the
 * session (FB-7b). `null`: nothing was settled.
 */
export function settleOnListedDays(page: AllPeriodPage, kind: SeriesKind, series: () => readonly ListedSeries[]): {oldest: string; series: readonly ListedSeries[]} | null {
    if (!page.pending) return null;
    const listed = series();
    const oldest = oldestDay(listed.map((item) => item.firstDay));
    if (oldest === undefined) return null;
    for (const item of listed) {
        if (item.firstDay) rememberFirstDate(kind, item.id, item.firstDay);
        else if (!item.loading) rememberNoSeries(kind, item.id);
    }
    page.settle(oldest);
    return {oldest, series: listed};
}
