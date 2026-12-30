/**
 * The quick periods of DateRangePicker: which ones exist, and where each one starts. Pure calendar
 * arithmetic, "from today backwards"; the labels are the component's, because they are translated.
 */
import {addDays, addMonths, todayIso} from '$lib/utils/dateOnly';
import type {Granularity, QuickPreset} from './DateRangePicker.svelte';

/**
 * Every preset the picker can draw, in the order a range is matched against them: the fixed row first,
 * then the two "jolly" pools that only appear where there is room (duration, then period).
 */
const PRESET_ORDER: readonly QuickPreset[] = ['1W', '1M', '3M', '6M', '1Y', '2Y', 'YTD', 'MAX', '3Y', '5Y', '10Y', 'MTD', 'QTD', 'WTD'];

// Shared by YTD/WTD/MTD/QTD: a "start of period" that's very recent (e.g. YTD on Jan 2nd,
// WTD on a Monday) would otherwise produce a near-empty 1-2 day chart — enforce a minimum
// window by falling back to "N days ago" whenever the period start is more recent than
// that. Default 14 days for YTD/MTD/QTD; WTD uses its own smaller 6-day floor (see call
// site below) since a week-to-date range is by definition never more than 6 days old — a
// 14-day floor would ALWAYS override it, making WTD collapse into a fixed "last 14 days"
// preset that can never show its real (shorter) range.
function withMinWindow(periodStart: string, minDays = 14): string {
    const floor = addDays(todayIso(), -minDays);
    return periodStart < floor ? periodStart : floor;
}

export function computeStartDate(preset: QuickPreset): string {
    // Calendar arithmetic through $lib/utils/dateOnly. These used to build a local
    // Date, shift it, and read it back with toISOString() — which is UTC, so east of
    // Greenwich every preset started a day early. MTD/QTD/YTD right below already did
    // it correctly from local fields, so the two styles sat side by side in the same
    // switch and disagreed by a day.
    const today = todayIso();
    switch (preset) {
        case '1W':
            return addDays(today, -7);
        case '1M':
            return addMonths(today, -1);
        case '3M':
            return addMonths(today, -3);
        case '6M':
            return addMonths(today, -6);
        case 'WTD': {
            const day = new Date().getDay(); // 0=Sun..6=Sat, in the user's own week
            const diffToMonday = day === 0 ? 6 : day - 1;
            // 6-day floor (not the shared 14-day one) — WTD spans at most 6 days by
            // definition, so the default floor would always win and hide the real range.
            return withMinWindow(addDays(today, -diffToMonday), 6);
        }
        case 'MTD': {
            const now = new Date();
            const monthStart = `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}-01`;
            return withMinWindow(monthStart);
        }
        case 'QTD': {
            const now = new Date();
            const quarterStartMonth = Math.floor(now.getMonth() / 3) * 3;
            const quarterStart = `${now.getFullYear()}-${String(quarterStartMonth + 1).padStart(2, '0')}-01`;
            return withMinWindow(quarterStart);
        }
        case 'YTD': {
            const jan1 = `${new Date().getFullYear()}-01-01`;
            return withMinWindow(jan1);
        }
        case '1Y':
            return addMonths(today, -12);
        case '2Y':
            return addMonths(today, -24);
        case '3Y':
            return addMonths(today, -36);
        case '5Y':
            return addMonths(today, -60);
        case '10Y':
            return addMonths(today, -120);
        case 'MAX':
            return 'min';
    }
    return today;
}

export function computeCustomStart(amount: number, granularity: Granularity): string {
    const today = todayIso();
    switch (granularity) {
        case 'days':
            return addDays(today, -amount);
        case 'weeks':
            return addDays(today, -amount * 7);
        case 'months':
            return addMonths(today, -amount);
        case 'years':
            return addMonths(today, -amount * 12);
    }
    return today;
}

/** The longest period of one's own, in any unit: the picker takes no larger number. */
export const MAX_CUSTOM_AMOUNT = 999;
const GRANULARITIES: readonly Granularity[] = ['days', 'weeks', 'months', 'years'];

/** A length of one's own, back from today: «45 days». */
export interface CustomWindow {
    amount: number;
    granularity: Granularity;
}

/** A period chosen by its badge: it always ends today, whatever day it is. Two dates picked by hand are not one. */
export type PeriodChoice = {preset: QuickPreset} | CustomWindow;

/** The dates a badge stands for today; «All» stays the `min`/`max` sentinels. */
export function periodOf(choice: PeriodChoice): {start: string; end: string} {
    if (!('preset' in choice)) return {start: computeCustomStart(choice.amount, choice.granularity), end: todayIso()};
    if (choice.preset === 'MAX') return {start: 'min', end: 'max'};
    return {start: computeStartDate(choice.preset), end: todayIso()};
}

/** A stored value as a choice; null for anything the picker cannot make. */
export function readPeriodChoice(value: unknown): PeriodChoice | null {
    if (value === null || typeof value !== 'object') return null;
    const {preset, amount, granularity} = value as Record<string, unknown>;
    const known = PRESET_ORDER.find((one) => one === preset);
    if (known) return {preset: known};
    const unit = GRANULARITIES.find((one) => one === granularity);
    if (unit && Number.isInteger(amount) && (amount as number) >= 1 && (amount as number) <= MAX_CUSTOM_AMOUNT) return {amount: amount as number, granularity: unit};
    return null;
}

/**
 * The preset a range stands for (± 1 day tolerance), so that a badge lights up even when the dates come
 * from URL params. `min` is the MAX/"All" sentinel, still pending or not; every other preset ends today.
 */
export function matchPreset(start: string, end: string): QuickPreset | null {
    // "min" is the MAX/"All" sentinel — may still be pending resolution to a
    // concrete date by the controller, but the badge should highlight regardless.
    if (start === 'min') return 'MAX';
    if (!start || !end) return null;
    // End must be today (presets always go "backwards from today")
    if (end !== todayIso()) return null;
    for (const preset of PRESET_ORDER) {
        const expectedStart = computeStartDate(preset);
        // Allow ±1 day tolerance (timezone edge cases)
        const diff = Math.abs(new Date(start).getTime() - new Date(expectedStart).getTime());
        if (diff <= 86400000) return preset;
    }
    return null;
}
