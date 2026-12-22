/**
 * The arithmetic of the time bar (`TimeBar.svelte`): where the head is, how a key or a frame moves it, where a date and
 * a tick sit. A **position** is an index into the list of dates, fractional between two of them.
 */

import {parseDisplayDate} from '$lib/utils/core/formatAxisDate';

/** An event drawn on the bar. */
export interface TimeBarMark {
    id: string;
    /** `YYYY-MM-DD`. A mark outside the list of dates is not drawn. */
    date: string;
    /** The mark's name. */
    label: string;
    /** Its help, plain text. */
    text: string;
}

/** How long ▶ takes to cross the whole list, whatever its length. */
export const TIME_BAR_PLAY_MS = 16_000;

/** A slider answers a hair short of its end: closer than this, the head is on the last instant. */
const END_SNAP = 1e-6;

/** `position` inside a list of `count` dates; a missing one (or not a number) is the last. */
export function clampPosition(position: number | undefined, count: number): number {
    const last = Math.max(0, count - 1);
    if (position === undefined || Number.isNaN(position)) return last;
    if (last - position < END_SNAP) return last;
    return Math.max(0, position);
}

/** One instant further (`1`) or back (`-1`), from an instant or from between two. */
export function stepPosition(position: number, direction: 1 | -1, count: number): number {
    const next = direction === 1 ? Math.floor(position + END_SNAP) + 1 : Math.ceil(position - END_SNAP) - 1;
    return clampPosition(next, count);
}

/** Where the head is `elapsedMs` later while playing: the whole list takes `durationMs`. */
export function playPosition(position: number, elapsedMs: number, count: number, durationMs: number): number {
    return clampPosition(position + (elapsedMs / durationMs) * (count - 1), count);
}

/** The position of a calendar day among the dates (`YYYY-MM-DD`, ascending); `null` outside them. */
export function positionOfDate(dates: readonly string[], date: string): number | null {
    for (let index = 0; index < dates.length; index++) {
        if (dates[index] === date) return index;
        if (dates[index] > date) {
            if (index === 0) return null;
            const before = Date.parse(dates[index - 1]);
            return index - 1 + (Date.parse(date) - before) / (Date.parse(dates[index]) - before);
        }
    }
    return null;
}

export interface TimeTick {
    index: number;
    date: string;
    /** Kept on a narrow bar too. */
    narrow: boolean;
}

/** Month steps a tick may take, each dividing the next, so that the narrow ticks are some of the wide ones. */
const TICK_STEPS = [3, 6, 12, 24, 48, 96];
const MAX_WIDE_TICKS = 10;
const MAX_NARROW_TICKS = 5;

/**
 * The ticks under the slider: the first instant of each quarter — every six months on a narrow bar — and fewer on a long
 * list, so that the labels never write over each other. None within two instants of an end.
 */
export function timeTicks(dates: readonly string[]): TimeTick[] {
    const candidates: {index: number; date: string; month: number}[] = [];
    for (let index = 2; index < dates.length - 2; index++) {
        const date = dates[index];
        if (date.slice(0, 7) === dates[index - 1].slice(0, 7)) continue;
        candidates.push({index, date, month: Number(date.slice(0, 4)) * 12 + Number(date.slice(5, 7)) - 1});
    }
    const every = (step: number) => candidates.filter((candidate) => candidate.month % step === 0);
    const stepFrom = (from: number, max: number) => TICK_STEPS.find((step) => step >= from && every(step).length <= max) ?? TICK_STEPS[TICK_STEPS.length - 1];

    const wide = stepFrom(TICK_STEPS[0], MAX_WIDE_TICKS);
    const narrow = stepFrom(Math.max(wide, TICK_STEPS[1]), MAX_NARROW_TICKS);
    return every(wide).map(({index, date, month}) => ({index, date, narrow: month % narrow === 0}));
}

/** A month as the bar's ticks and the chart's path marks write it: `gen 26`. Anything else comes back unchanged. */
export function timeMonthLabel(date: string, locale: string): string {
    const parsed = parseDisplayDate(date);
    return parsed ? parsed.toLocaleDateString(locale, {month: 'short', year: '2-digit'}) : date;
}
