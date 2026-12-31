/**
 * Date Range Controller — generalizes the per-page boilerplate around the
 * global dateRangeStore (see dateRangeStore.svelte.ts).
 *
 * Every page (dashboard, assets list/detail, fx list/detail, broker detail)
 * repeated the same ~15 lines: a local mirror of start/end (always concrete,
 * used for API calls), a "display" start that shows the literal "min"
 * sentinel while pending, an `isMaxPending` flag, and an onchange handler that
 * resolves sentinels + writes back to the global store.
 *
 * The lists' «All» also goes through the shared steps of `stores/allPeriod.ts`, over the first days the session
 * remembers: `allPeriod` is the controller seen by them, `rearm` and `adoptKnown` the two steps every list takes.
 *
 * A badge («1Y», «45 days», «All») is a period up to today: `followToday` keeps it so while the page is open, past
 * midnight and after a night in a tab nobody looked at. Dates picked by hand never move.
 *
 * IMPORTANT — what this controller does NOT do: resolve the "MAX" ("All")
 * sentinel into a real earliest date. That resolution is inherently
 * page-specific (it depends on whatever data that page loads — portfolio
 * history, asset price history, fx rate history, broker transactions — there
 * is no single generic "earliest date" endpoint). Call `markMaxResolved(...)`
 * from your own load function once your data reveals the real start date
 * (e.g. `history[0].date`), same as the pattern this replaces.
 *
 * @module features/dashboard/dateRangeController
 */

import type {QuickPreset} from '$lib/components/ui/date/DateRangePicker.svelte';
import {periodOf, type CustomWindow, type PeriodChoice} from '$lib/components/ui/date/datePresets';
import {todayIso} from '$lib/utils/dateOnly';
import {onDayCheck} from '$lib/utils/dayWatch';
import {createAllPeriod, rearmAllPeriod, settleOnKnownDays, type AllPeriodPage} from '../../stores/allPeriod';
import type {SeriesKind} from '../../stores/firstSeriesDates';
import {getEnd, getPeriodChoice, getStart, historyStart, isMaxSentinel, resolveDateSentinel, rollDateRange, setDateRange} from '../../stores/dateRangeStore.svelte';

export type DateRangeActivePreset = QuickPreset | 'custom' | null;

export interface DateRangeController {
    /**
     * Concrete start date for endpoints that insist on a real date (risk, asset prices). While "All" is
     * pending it is only a placeholder (`resolveDateSentinel`): never use it to ask for the history.
     */
    readonly start: string;
    /**
     * The start of a HISTORY request (portfolio report, positions series, transactions): the `"min"`
     * sentinel while "All" is pending, so the backend starts from the first real movement (FB-7), the
     * concrete start otherwise.
     */
    readonly historyStart: string;
    /**
     * Concrete, resolved end date — safe to use in API calls. Also bindable:
     * DateRangePicker writes its bindable `end` prop directly on preset click
     * (before `onchange` fires), same double-write pattern as the original
     * per-page code — the subsequent `onDateRangeChange` write is authoritative.
     */
    end: string;
    /** Bind to DateRangePicker's `start` prop — shows "min" while MAX is pending resolution. Bindable for the same reason as `end` above. */
    displayStart: string;
    /** True while "All" (MAX) is selected but not yet resolved to a concrete date. */
    readonly isMaxPending: boolean;
    /** Bind to DateRangePicker's `activePreset` prop. */
    activePreset: DateRangeActivePreset;
    /** Bind to DateRangePicker's `customWindow` prop: the length the «Custom» badge stands for. */
    customWindow: CustomWindow;
    /** Bind to DateRangePicker's `drafting` prop: while a date is being picked by hand, the period does not move. */
    drafting: boolean;
    /** Pass as DateRangePicker's `onchange` handler. */
    onDateRangeChange: (newStart: string, newEnd: string) => void;
    /**
     * Call once your own loaded data reveals the real earliest date (e.g.
     * `history[0].date`). No-op if not currently pending, or if called with
     * no data yet (empty/undefined/null).
     */
    markMaxResolved: (realEarliestDate: string | undefined | null) => void;
    /**
     * A period the page widened itself (a save of the data editor that added older or newer days): the page's own
     * dates only, local. Not the global store, not the URL, no `onchange`; a pending «All» stays pending (the picker
     * keeps «min») and the preset is left as it is. The load is the page's.
     */
    widen: (start: string, end: string) => void;
    /**
     * A badge's dates, worked out again when the day has changed: the store, the page and `onchange`, as if the badge
     * had just been pressed. «All» only moves its end: its first day is not asked again. `false`: nothing moved. The
     * page's Refresh calls it first, so what it asks again ends today.
     */
    rollToToday: () => boolean;
    /** Calls `rollToToday` whenever the day may have changed; returns the function that stops it. The page's `onMount`. */
    followToday: () => () => void;
    /** The controller as the shared «All» steps see it (`settleOnDay`, `settleOnListedDays`…). */
    readonly allPeriod: AllPeriodPage;
    /** Before a reload that may have moved a first day (a sync, Refresh): with «All», forgets the days of `ids` and waits again. */
    rearm: (kind: SeriesKind, ids: () => ReadonlyArray<number | string>) => void;
    /** A pending «All» whose series all have a first day known this session starts on the oldest, a real day. */
    adoptKnown: (kind: SeriesKind, ids: () => ReadonlyArray<number | string>) => void;
}

/**
 * Create a page-local date range controller, seeded from the global store.
 *
 * @param onchange Called after internal state + the global store are updated,
 *   with the RAW start/end (sentinels preserved, e.g. for URL sync via
 *   `replaceHistoryDateRange`/`gotoDateRange`). Use the controller's own
 *   `.start`/`.end` getters (already resolved) to trigger a data reload.
 */
export function createDateRangeController(onchange?: (rawStart: string, rawEnd: string) => void): DateRangeController {
    // The page before this one may have been left on another day.
    rollDateRange();
    const initialStart = getStart();
    const initialChoice = getPeriodChoice();
    const initialIsMaxPending = isMaxSentinel(initialStart);

    let start = $state(resolveDateSentinel(initialStart));
    let end = $state(resolveDateSentinel(getEnd()));
    let isMaxPending = $state(initialIsMaxPending);
    // Seeded from the plain `initialIsMaxPending`/`initialStart` (not from the
    // start/isMaxPending $state above) to avoid a state_referenced_locally warning —
    // displayStart is manually resynced elsewhere and bound bidirectionally to
    // DateRangePicker, so it's intentionally NOT a pure $derived of start/isMaxPending.
    let displayStart = $state(initialIsMaxPending ? 'min' : resolveDateSentinel(initialStart));
    let activePreset: DateRangeActivePreset = $state(initialIsMaxPending ? 'MAX' : initialChoice === null ? null : 'preset' in initialChoice ? initialChoice.preset : 'custom');
    let customWindow = $state.raw<CustomWindow>(initialChoice !== null && !('preset' in initialChoice) ? initialChoice : {amount: 3, granularity: 'years'});
    let drafting = $state(false);

    /** The badge these dates come from: the one lit, when they are its dates. The picker lights it before it calls `onchange`. */
    function choiceBehind(newStart: string, newEnd: string): PeriodChoice | null {
        if (activePreset === null) return null;
        const choice = activePreset === 'custom' ? customWindow : {preset: activePreset};
        const today = periodOf(choice);
        return today.start === newStart && today.end === newEnd ? choice : null;
    }

    function onDateRangeChange(newStart: string, newEnd: string) {
        isMaxPending = isMaxSentinel(newStart);
        start = resolveDateSentinel(newStart);
        end = resolveDateSentinel(newEnd);
        displayStart = isMaxPending ? 'min' : start;
        setDateRange(newStart, newEnd, choiceBehind(newStart, newEnd));
        onchange?.(newStart, newEnd);
    }

    function rollToToday(): boolean {
        // A page that set its own dates (`widen`) has switched the badge off, and the store still holds it for the next page.
        if (__LF_DEMO__ || drafting || activePreset === null || getPeriodChoice() === null) return false;
        rollDateRange();
        const [rawStart, rawEnd] = [getStart(), getEnd()];
        const all = isMaxSentinel(rawStart);
        if (all ? end === todayIso() : start === rawStart && end === rawEnd) return false;
        end = resolveDateSentinel(rawEnd);
        if (!all) {
            start = rawStart;
            displayStart = rawStart;
        }
        onchange?.(rawStart, rawEnd);
        return true;
    }

    function markMaxResolved(realEarliestDate: string | undefined | null) {
        if (!isMaxPending || !realEarliestDate) return;
        start = realEarliestDate;
        displayStart = start;
        isMaxPending = false;
    }

    function widen(newStart: string, newEnd: string) {
        start = newStart;
        end = newEnd;
        displayStart = isMaxPending ? 'min' : start;
    }

    const allPeriod = createAllPeriod({
        selected: () => activePreset === 'MAX',
        pending: () => isMaxPending,
        write: (pending, firstDay, shown) => {
            isMaxPending = pending;
            start = firstDay;
            displayStart = shown;
        },
    });

    return {
        allPeriod,
        rearm: (kind, ids) => rearmAllPeriod(allPeriod, kind, ids),
        adoptKnown: (kind, ids) => void settleOnKnownDays(allPeriod, kind, ids),
        get start() {
            return start;
        },
        get historyStart() {
            return historyStart(isMaxPending, start);
        },
        get end() {
            return end;
        },
        set end(v: string) {
            end = v;
        },
        get displayStart() {
            return displayStart;
        },
        set displayStart(v: string) {
            displayStart = v;
        },
        get isMaxPending() {
            return isMaxPending;
        },
        get activePreset() {
            return activePreset;
        },
        set activePreset(v: DateRangeActivePreset) {
            activePreset = v;
        },
        get customWindow() {
            return customWindow;
        },
        set customWindow(v: CustomWindow) {
            customWindow = v;
        },
        get drafting() {
            return drafting;
        },
        set drafting(v: boolean) {
            drafting = v;
        },
        onDateRangeChange,
        markMaxResolved,
        widen,
        rollToToday,
        followToday: () => onDayCheck(() => void rollToToday()),
    };
}
