/**
 * The period algebra of the scheduled investment editor: dates and fields only, no interest is computed here.
 *
 * `periods` are the schedule's normal rows (never the late-interest one), in order and contiguous. Every operation takes
 * them and returns new rows: none changes what it is given.
 *
 * Calendar days are `$lib/utils/dateOnly`'s, in UTC end to end: the local helpers the editor once had moved every result a
 * day back east of Greenwich, so «add period» started on the day the previous one ended and a split shared its seam.
 */
import {addDays, addMonths, daysBetween, midpointDate} from '$lib/utils/dateOnly';
import {generateUUID} from '$lib/utils/core/uuid';
import {serializeSchedule, type AssetEventRow, type ScheduleRow} from './scheduleSerialization';

/** Minimum period duration (in days) for each maturation frequency. */
const MATURATION_MIN_DAYS: Record<string, number> = {
    DAILY: 0,
    WEEKLY: 7,
    MONTHLY: 28,
    QUARTERLY: 90,
    SEMIANNUAL: 180,
    ANNUAL: 365,
};

/** Check if a maturation frequency is valid for a given period length. */
export function isMaturationFrequencyValid(frequency: string, periodDays: number): boolean {
    return periodDays >= (MATURATION_MIN_DAYS[frequency] ?? 0);
}

/** A period too short for its maturation frequency loses it: the user chooses again. */
export function withValidFrequency(row: ScheduleRow): ScheduleRow {
    if (!row.maturation_frequency || isMaturationFrequencyValid(row.maturation_frequency, daysBetween(row.start_date, row.end_date))) return row;
    return {...row, maturation_frequency: ''};
}

// ── Contiguity ────────────────────────────────────────────────────────────────

/** The periods up to `index` now end the day before `newStartOfNext`; those left with no day are removed. */
function endBefore(periods: ScheduleRow[], index: number, newStartOfNext: string): void {
    const newEnd = addDays(newStartOfNext, -1);
    for (let i = index; i >= 0; i--) {
        if (newEnd >= periods[i].start_date) {
            periods[i].end_date = newEnd;
            return;
        }
        periods.splice(i, 1);
    }
}

/** The periods from `index` now start the day after `newEndOfPrevious`; those left with no day are removed. */
function startAfter(periods: ScheduleRow[], index: number, newEndOfPrevious: string): void {
    const newStart = addDays(newEndOfPrevious, 1);
    while (index < periods.length) {
        if (newStart <= periods[index].end_date) {
            periods[index].start_date = newStart;
            return;
        }
        periods.splice(index, 1);
    }
}

/** A period gets new dates and its neighbours follow. `null`: refused (no such period, or an end before the start). */
export function changePeriodRange(periods: ScheduleRow[], index: number, newStart: string, newEnd: string): ScheduleRow[] | null {
    if (!periods[index] || newEnd < newStart) return null;
    const next = periods.map((p) => ({...p}));
    const row = next[index];
    const {start_date: oldStart, end_date: oldEnd} = row;

    if (newStart !== oldStart) {
        endBefore(next, index - 1, newStart);
        row.start_date = newStart;
    }
    if (newEnd !== oldEnd) {
        // The left side may have removed rows: the position is read again.
        startAfter(next, next.indexOf(row) + 1, newEnd);
        row.end_date = newEnd;
    }
    return next.map(withValidFrequency);
}

// ── Add, delete, split, merge ─────────────────────────────────────────────────

/** The question of the boundary dialog: where the seam goes, between two dates, with the one proposed. */
export interface BoundaryAsk {
    minDate: string;
    maxDate: string;
    defaultDate: string;
}

/** A month after the last period, with its terms; with no period, a month from `today` with the defaults. */
export function addPeriod(periods: ScheduleRow[], today: string): ScheduleRow[] {
    const last = periods.at(-1);
    const start = last ? addDays(last.end_date, 1) : today;
    return [
        ...periods,
        {
            id: generateUUID(),
            start_date: start,
            end_date: addMonths(start, 1),
            annual_rate: last?.annual_rate ?? 5.0,
            maturation_frequency: last?.maturation_frequency ?? 'MONTHLY',
            generate_interest: last?.generate_interest ?? false,
            isLate: false,
            grace_period_days: 0,
            enabled: true,
            lateInterestType: 'COMPOUND',
        },
    ];
}

/** Where the days of a deleted period go. `null`: it is the only one, nothing to ask. */
export function deletionBoundary(periods: ScheduleRow[], index: number): BoundaryAsk | null {
    if (periods.length === 1) return null;
    const {start_date: minDate, end_date: maxDate} = periods[index];
    // The first period proposes its end, the last its start, one in the middle its midpoint.
    const defaultDate = index === 0 ? maxDate : index === periods.length - 1 ? minDate : midpointDate(minDate, maxDate);
    return {minDate, maxDate, defaultDate};
}

/** The period goes; the one before ends at `boundary`, the one after starts the day after. `null`: no such period. */
export function deletePeriod(periods: ScheduleRow[], index: number, boundary: string): ScheduleRow[] | null {
    if (index < 0 || index >= periods.length) return null;
    const next = periods.map((p) => ({...p}));
    if (index > 0) next[index - 1].end_date = boundary;
    if (index < next.length - 1) next[index + 1].start_date = addDays(boundary, 1);
    next.splice(index, 1);
    return next;
}

/** The last day of the first half. `null`: fewer than 3 calendar days, no interior day to split at. */
export function splitBoundary(period: ScheduleRow): BoundaryAsk | null {
    if (daysBetween(period.start_date, period.end_date) < 2) return null;
    return {
        minDate: addDays(period.start_date, 1),
        maxDate: addDays(period.end_date, -1),
        defaultDate: midpointDate(period.start_date, period.end_date),
    };
}

/** Two periods with the same terms, the first ending at `boundary`. `null`: no such period. */
export function splitPeriod(periods: ScheduleRow[], index: number, boundary: string): ScheduleRow[] | null {
    const original = periods[index];
    if (!original) return null;
    const first = withValidFrequency({...original, id: generateUUID(), end_date: boundary});
    const second = withValidFrequency({...original, id: generateUUID(), start_date: addDays(boundary, 1)});
    const next = [...periods];
    next.splice(index, 1, first, second);
    return next;
}

/** Whether the sorted positions follow one another, with none left out between them. */
export function areConsecutive(indices: number[]): boolean {
    return indices.every((index, k) => k === 0 || index === indices[k - 1] + 1);
}

/** One period over the consecutive positions `indices`, with the terms of the first. */
export function mergePeriods(periods: ScheduleRow[], indices: number[]): ScheduleRow[] {
    const first = periods[indices[0]];
    const last = periods[indices[indices.length - 1]];
    const next = [...periods];
    next.splice(indices[0], indices.length, {...first, id: generateUUID(), end_date: last.end_date});
    return next;
}

// ── Deleting several periods ──────────────────────────────────────────────────

export interface BulkDeletePlan {
    indices: number[];
    /** The block that starts the schedule: the next survivor takes its days. */
    headIndices: number[];
    /** The block that ends it: the previous survivor takes its days. */
    tailIndices: number[];
    /** The blocks with a survivor on both sides: each asks where its seam goes. */
    gaps: (BoundaryAsk & {prevIdx: number; nextIdx: number})[];
}

/** Group sorted indices into contiguous blocks. */
function contiguousBlocks(indices: number[]): number[][] {
    const blocks: number[][] = [];
    for (const index of indices) {
        const block = blocks.at(-1);
        if (block && index === block[block.length - 1] + 1) block.push(index);
        else blocks.push([index]);
    }
    return blocks;
}

/** What deleting the sorted positions `indices` takes. Deleting every period is the caller's case: nothing survives. */
export function planBulkDelete(periods: ScheduleRow[], indices: number[]): BulkDeletePlan {
    const plan: BulkDeletePlan = {indices, headIndices: [], tailIndices: [], gaps: []};
    for (const block of contiguousBlocks(indices)) {
        const first = block[0];
        const last = block[block.length - 1];
        if (first === 0) plan.headIndices.push(...block);
        else if (last === periods.length - 1) plan.tailIndices.push(...block);
        else {
            const minDate = periods[first].start_date;
            const maxDate = periods[last].end_date;
            plan.gaps.push({prevIdx: first - 1, nextIdx: last + 1, minDate, maxDate, defaultDate: midpointDate(minDate, maxDate)});
        }
    }
    return plan;
}

/** The planned deletion, with one seam date per gap, in the plan's order. */
export function deletePeriods(periods: ScheduleRow[], {indices, headIndices, tailIndices, gaps}: BulkDeletePlan, boundaries: string[]): ScheduleRow[] {
    const next = periods.map((p) => ({...p}));
    if (headIndices.length > 0) {
        const survivor = headIndices[headIndices.length - 1] + 1;
        if (survivor < next.length && !indices.includes(survivor)) next[survivor].start_date = next[headIndices[0]].start_date;
    }
    if (tailIndices.length > 0) {
        const survivor = tailIndices[0] - 1;
        if (survivor >= 0 && !indices.includes(survivor)) next[survivor].end_date = next[tailIndices[tailIndices.length - 1]].end_date;
    }
    gaps.forEach((gap, i) => {
        next[gap.prevIdx].end_date = boundaries[i];
        next[gap.nextIdx].start_date = addDays(boundaries[i], 1);
    });
    return next.filter((_, index) => !indices.includes(index));
}

// ── Payload ───────────────────────────────────────────────────────────────────

export interface ScheduleSettings {
    initialValue: number;
    currency: string;
    interestType: string;
    dayCount: string;
}

/** The whole `provider_params` payload the editor hands to its parent. */
export function schedulePayload(rows: ScheduleRow[], settings: ScheduleSettings, events: AssetEventRow[]): Record<string, any> {
    const {schedule, late_interest} = serializeSchedule(rows);

    const asset_events = events.map((e) => ({
        date: e.date,
        type: e.type,
        value: {code: settings.currency, amount: e.value === '' ? '0' : e.value},
        notes: e.notes || undefined,
    }));

    return {
        initial_value: {code: settings.currency, amount: settings.initialValue.toString()},
        interest_type: settings.interestType,
        day_count: settings.dayCount,
        schedule,
        late_interest,
        asset_events,
    };
}
