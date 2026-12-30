/**
 * Global Date Range Store — shared source of truth for date range across all pages.
 *
 * Pages (assets list/detail, fx list/detail) read from this store on mount.
 * Changing the date range on ANY page updates the store, so navigating back
 * always shows the latest user-chosen range.
 *
 * It holds two dates and the choice behind them (`PeriodChoice`). A badge («1Y», «45 days») is a period up to today, so
 * its dates are worked out again when the day changes; two dates picked by hand have no choice, and never move. The
 * period nobody touched is a badge like any other: the last three months.
 *
 * Persistence: sessionStorage (survives refresh, not new tabs).
 * URL priority: on full page load, URL params override sessionStorage — unless they are the dates of the stored badge,
 *               which the page itself wrote there: then the badge holds, and moves on.
 *               On SPA navigation, the store (in-memory $state) is the source of truth.
 *
 * @module stores/dateRangeStore
 */

import {periodOf, readPeriodChoice, type PeriodChoice} from '$lib/components/ui/date/datePresets';
import {registerClientSessionReset} from '$lib/stores/app/clientSession';
import {todayIso} from '$lib/utils/dateOnly';

const STORAGE_KEY = 'librefolio_dateRange';

interface Period {
    start: string;
    end: string;
    /** The badge the dates come from; null for dates picked by hand. */
    choice: PeriodChoice | null;
}

const chosen = (choice: PeriodChoice): Period => ({...periodOf(choice), choice});

/** Two dates and the badge they come from. «All» needs no badge to be known: its sentinels say it. */
function periodFrom(start: string, end: string, choice: PeriodChoice | null): Period {
    return {start, end, choice: start === 'min' && end === 'max' ? {preset: 'MAX'} : choice};
}

function loadFromStorage(): Period | null {
    if (typeof sessionStorage === 'undefined') return null;
    try {
        const {start, end, choice} = JSON.parse(sessionStorage.getItem(STORAGE_KEY) ?? '{}');
        // An earlier version wrote the two dates alone
        if (start && end) return periodFrom(start, end, readPeriodChoice(choice));
    } catch {
        // Corrupted — fall back
    }
    return null;
}

function saveToStorage({start, end, choice}: Period) {
    if (typeof sessionStorage === 'undefined') return;
    try {
        sessionStorage.setItem(STORAGE_KEY, JSON.stringify({start, end, choice}));
    } catch {
        // Quota exceeded or private mode — ignore
    }
}

/**
 * The period nobody chose, kept like a chosen one: the links between the pages write its dates in the address, and a
 * reload the next day must know them for its own, not for a link somebody sent.
 */
function defaultPeriod(): Period {
    const period = chosen({preset: '3M'});
    saveToStorage(period);
    return period;
}

/** The dates the address held when the module loaded: `seedFromUrl` reads the same address again. */
let addressRead: {start: string; end: string} | null = null;

/**
 * Determine initial range. Priority:
 * 1. URL params (full page load = user pasted/bookmarked a URL), when they are not the stored badge's own dates
 * 2. sessionStorage (returning from refresh within same tab session), a badge up to today
 * 3. Default 3M range
 *
 * This runs once at module load (before any page component mounts).
 * On SPA navigation the module is already loaded → this doesn't re-run.
 */
function resolveInitialPeriod(): Period {
    const stored = loadFromStorage();
    // URL params are only meaningful on full page load
    if (typeof window !== 'undefined') {
        const params = new URL(window.location.href).searchParams;
        const start = params.get('start');
        const end = params.get('end');
        if (start && end) {
            addressRead = {start, end};
            if (!stored?.choice || start !== stored.start || end !== stored.end) {
                // Persist to sessionStorage so subsequent navigations keep this range
                const linked = periodFrom(start, end, null);
                saveToStorage(linked);
                return linked;
            }
        }
    }
    if (!stored) return defaultPeriod();
    if (!stored.choice) return stored;
    const today = chosen(stored.choice);
    saveToStorage(today);
    return today;
}

let _period = $state.raw(resolveInitialPeriod());

/**
 * Current global start date (reactive).
 */
export function getStart(): string {
    return _period.start;
}

/**
 * Current global end date (reactive).
 */
export function getEnd(): string {
    return _period.end;
}

/** The badge the period comes from (reactive); null for dates picked by hand. */
export function getPeriodChoice(): PeriodChoice | null {
    return _period.choice;
}

/**
 * Update the global date range. Persists to sessionStorage. Without a `choice` the dates are picked by hand: they never
 * move by themselves.
 */
export function setDateRange(start: string, end: string, choice: PeriodChoice | null = null) {
    _period = periodFrom(start, end, choice);
    saveToStorage(_period);
}

/**
 * The day may have changed: a badge's dates are worked out again from today. `false`: nothing moved.
 *
 * Never in the static demo: its day is the recording's, and past midnight there is no answer to a question about the next.
 * (A demo loaded again starts from the recording's day, so what the tab kept is still read above.)
 */
export function rollDateRange(): boolean {
    if (__LF_DEMO__ || !_period.choice) return false;
    const today = chosen(_period.choice);
    if (today.start === _period.start && today.end === _period.end) return false;
    _period = today;
    saveToStorage(today);
    return true;
}

/** Reset account-local navigation state when the authenticated user changes. */
export function resetDateRange(): void {
    _period = defaultPeriod();
}

registerClientSessionReset('dateRangeStore', resetDateRange);

/**
 * Seed the store from URL params (call on `enter` navigation only).
 * If URL has start/end, use them; otherwise keep current store values.
 *
 * `true`: the address holds the dates a badge had on an earlier day, and the caller writes the ones of today there — left
 * as they are, the next reload would take them for a link somebody sent.
 */
export function seedFromUrl(searchParams: URLSearchParams): boolean {
    const urlStart = searchParams.get('start');
    const urlEnd = searchParams.get('end');
    if (urlStart && urlEnd) {
        if (addressRead?.start === urlStart && addressRead.end === urlEnd) return urlStart !== _period.start || urlEnd !== _period.end;
        setDateRange(urlStart, urlEnd);
    } else if (urlStart) {
        setDateRange(urlStart, _period.end);
    } else if (urlEnd) {
        setDateRange(_period.start, urlEnd);
    }
    return false;
}

/**
 * Resolve sentinel values ("min"/"max") to concrete ISO dates for endpoints
 * that don't support the sentinel protocol (DateRangeModel-based APIs).
 *
 * - "min" → "2000-01-01", a PLACEHOLDER and nothing more. It is NOT the start of "All": a history can
 *   begin in 1850. A request that asks for the history (the portfolio report, the positions series)
 *   must send `historyStart()` instead, which keeps the "min" sentinel for the backend to resolve to the
 *   first real movement (FB-7). Only endpoints that insist on a real date, and cannot resolve "min"
 *   (asset prices, FX rates, risk), still take this placeholder until the page has seen the real first day.
 * - "max" → today's date
 * - Any other value → pass through unchanged
 */
export function resolveDateSentinel(value: string): string {
    if (value === 'min') return '2000-01-01';
    if (value === 'max') return todayIso();
    return value;
}

/**
 * The start a history request carries (portfolio report, positions series, transactions list).
 *
 * While "All" is pending it is the `"min"` sentinel: the backend resolves it to the user's first
 * movement, whatever its year. Once the page has seen the real first day, or for any other period,
 * it is the concrete start.
 */
export function historyStart(isMaxPending: boolean, start: string): string {
    return isMaxPending ? 'min' : start;
}

/**
 * True when `value` is the "min" sentinel (i.e. the "All" / MAX preset is
 * the active semantic choice, regardless of whether it has been resolved to
 * a concrete date yet).
 */
export function isMaxSentinel(value: string): boolean {
    return value === 'min';
}
