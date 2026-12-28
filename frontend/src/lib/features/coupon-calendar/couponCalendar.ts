/**
 * The coupon calendar's model (plan PF, PF-C4): from the route's occurrences to the rows of the table and the lanes of the
 * chart, and the one selection both read. Pure: no fetch, no translation (the caller passes its texts), no money.
 *
 * - **A row is a payment day** (PF-D55): a coupon and the loyalty bonus of the same day are one row, its parts listed
 *   with their own amounts, never summed here; the redemption is never a row, it is the maturity tick of the chart. A row's id is the asset and the day
 *   (`couponRowId`): the selection's key, shared by the table and the chart (study §11.3).
 * - **What the page shows starts at «da»** (PF-D40): the rows from the first day of the page's period (every one with
 *   «Tutti»). The state stays on the real day: `paid` when the day has passed, `expected` when its amount is known,
 *   `dateOnly` when only its date is.
 * - **«Next» and the days come from the route** (`next_payment`, `days_from_reference`): the page never counts them.
 * - **One selection** (§11.3): a set of row ids. A click on what is already chosen chooses nothing (`togglePick`).
 * - **The axis** opens on «da» … «a» + 24 months (PF-D35), the band of the period and the mark on «a» (PF-D41).
 */
import type {LaneTick, TimelineLane, TimelinePeriod, TimelineTip} from '$lib/components/charts/timelineLanes';
import {addMonths} from '$lib/utils/dateOnly';
import type {CouponCalendarData, CouponOccurrence} from './couponCalendarApi';
import {one} from './widened';

/** The kinds of a payment day's parts (the redemption is never a part). */
export type CouponPartKind = 'coupon' | 'loyalty_bonus';

/** A row's state, on the real day: paid (the day has passed), expected with its amount, or only its date known. */
export type CouponRowState = 'paid' | 'expected' | 'dateOnly';

export interface CouponRowPart {
    kind: CouponPartKind;
    /** The part's amount per 100 of nominal, as the route writes it; `null` when not known. */
    per100: string | null;
}

export interface CouponRow {
    /** `couponRowId(assetId, payDate)`: the selection's key. */
    id: string;
    assetId: number;
    payDate: string;
    /** Days from «a» to the payment day (negative before it), as the route counts them. */
    daysFromReference: number;
    /** The coupon's period; `null` on a day with no coupon (a bonus alone). */
    periodStart: string | null;
    periodEnd: string | null;
    /** The coupon's annual rate, as a fraction; `null` when not known or no coupon. */
    annualRate: string | null;
    /**
     * The day's parts, coupon first, each with its amount per 100 as the route writes it. The page never sums them (no
     * financial sum in the frontend): a day with a coupon and a bonus shows both amounts.
     */
    parts: CouponRowPart[];
    /** Every part's amount is known. */
    known: boolean;
    state: CouponRowState;
    /** The first payment on or after «a» (`next_payment` of the route). */
    isNext: boolean;
}

/** The page's view: its first day («da», `null` for «Tutti»: every row) and its last («a»). */
export interface CouponView {
    from: string | null;
    to: string;
}

/** The selection's key of a payment day: the asset and the day. */
export function couponRowId(assetId: number, payDate: string): string {
    return `${assetId}:${payDate}`;
}

/**
 * The table's rows of one asset: its payment days from `view.from` (every one when `null`), in date order. Coupon and
 * loyalty bonus of one day are one row; the redemption is no row.
 */
export function couponRows(assetId: number, calendar: CouponCalendarData, view: CouponView): CouponRow[] {
    const byDay = new Map<string, CouponOccurrence[]>();
    for (const occurrence of calendar.occurrences) {
        if (occurrence.kind === 'redemption') continue;
        if (view.from !== null && occurrence.pay_date < view.from) continue;
        const day = byDay.get(occurrence.pay_date);
        if (day) day.push(occurrence);
        else byDay.set(occurrence.pay_date, [occurrence]);
    }
    return [...byDay.entries()]
        .sort(([a], [b]) => (a < b ? -1 : a > b ? 1 : 0))
        .map(([payDate, occurrences]) => {
            const coupon = occurrences.find((occurrence) => occurrence.kind === 'coupon') ?? null;
            const parts = occurrences.map((occurrence) => ({kind: occurrence.kind as CouponPartKind, per100: one(occurrence.amount_per_100)}));
            const known = parts.every((part) => part.per100 !== null);
            const first = occurrences[0];
            return {
                id: couponRowId(assetId, payDate),
                assetId,
                payDate,
                daysFromReference: first.days_from_reference,
                periodStart: one(coupon?.period_start),
                periodEnd: one(coupon?.period_end),
                annualRate: one(coupon?.annual_rate),
                parts,
                known,
                state: first.is_past ? 'paid' : known ? 'expected' : 'dateOnly',
                isNext: payDate === calendar.next_payment,
            };
        });
}

/** The row marked «next» (the route's `next_payment`), or `null` when the calendar has none left. */
export function nextRow(rows: readonly CouponRow[]): CouponRow | null {
    return rows.find((row) => row.isNext) ?? null;
}

/**
 * A row lies in the page's period: its day is not after «a» (GR-D36). The days are the route's, counted from «a»; a row before
 * «da» is not in the tables. Not «before today»: with «a» in the past, a coupon collected after it is out of the period.
 */
export function inPeriod(row: {daysFromReference: number}): boolean {
    return row.daysFromReference <= 0;
}

/** The class of a row of the coupon tables: the period's background (`DataTableRow`, `row-in-period`), or none. */
export function periodRowClass(row: {daysFromReference: number}): string {
    return inPeriod(row) ? 'row-in-period' : '';
}

/** The words of a count of days from «a»: an i18n key under `couponCalendar.days` and its count. */
export interface DaysWords {
    key: 'couponCalendar.days.future' | 'couponCalendar.days.past' | 'couponCalendar.days.today' | 'couponCalendar.days.thatDay';
    count: number;
}

/**
 * «in 6 days», «84 days ago» (PF-D31, PF-D40): always counted from «a». Zero days is «today» when «a» is today and
 * «that day» when it is not.
 */
export function daysWords(days: number, referenceIsToday: boolean): DaysWords {
    if (days > 0) return {key: 'couponCalendar.days.future', count: days};
    if (days < 0) return {key: 'couponCalendar.days.past', count: -days};
    return {key: referenceIsToday ? 'couponCalendar.days.today' : 'couponCalendar.days.thatDay', count: 0};
}

/** The selection after a click on `ids`: those ids, or nothing when exactly they were already chosen (§11.3). */
export function togglePick(selected: readonly string[], ids: readonly string[]): string[] {
    const same = selected.length === ids.length && ids.every((id) => selected.includes(id));
    return same ? [] : [...ids];
}

/** The axis of the chart: its first and last day, the window it opens on, and the page's period. */
export interface CouponAxis {
    start: string;
    end: string;
    open: {from: string; to: string};
    period: TimelinePeriod;
}

/**
 * The axis of one calendar: from its first known day (the interest start, else the first coupon period, else the
 * first payment) to its maturity; it opens on «da» … «a» + 24 months, clamped to the axis (PF-D35); with «Tutti»
 * («da» `null`) it opens from the axis' start.
 */
export function couponAxis(calendar: CouponCalendarData, view: CouponView): CouponAxis {
    const occurrences = calendar.occurrences;
    const firstPeriod = occurrences.map((occurrence) => one(occurrence.period_start)).find((day) => day !== null) ?? null;
    const start = one(calendar.rule.interest_start_date) ?? firstPeriod ?? occurrences[0]?.pay_date ?? view.to;
    const end = one(calendar.rule.maturity_date) ?? occurrences[occurrences.length - 1]?.pay_date ?? view.to;
    const clamp = (day: string) => (day < start ? start : day > end ? end : day);
    const from = view.from === null ? start : clamp(view.from);
    return {start, end, open: {from, to: clamp(addMonths(view.to, 24))}, period: {from: view.from ?? start, to: view.to}};
}

/** One stretch of the same annual rate: the «Piano» lane's band (the rate written inside). */
export interface RateBand {
    from: string;
    to: string;
    /** The annual rate, as a fraction (text, as the route writes it). */
    rate: string;
}

/**
 * The stretches of the same annual rate, from the coupons' periods: neighbouring coupons at the same rate merge; a
 * coupon with an unknown rate ends a stretch and opens none.
 */
export function rateBands(calendar: CouponCalendarData): RateBand[] {
    const bands: RateBand[] = [];
    let current = null as RateBand | null;
    for (const occurrence of calendar.occurrences) {
        if (occurrence.kind !== 'coupon') continue;
        const rate = one(occurrence.annual_rate);
        const from = one(occurrence.period_start);
        if (rate === null || from === null) {
            if (current) bands.push(current);
            current = null;
        } else if (current && Number(current.rate) === Number(rate)) {
            current = {...current, to: occurrence.pay_date};
        } else {
            if (current) bands.push(current);
            current = {from, to: occurrence.pay_date, rate};
        }
    }
    if (current) bands.push(current);
    return bands;
}

/** The texts the lanes carry, already translated and formatted by the caller. */
export interface CouponLaneTexts {
    planLabel: string;
    couponsLabel: string;
    /** The text inside a rate band. */
    rateBand: (band: RateBand) => string;
    /** The tooltip of a rate band. */
    rateTip: (band: RateBand) => TimelineTip;
    /** The tooltip of a payment day's tick. */
    rowTip: (row: CouponRow) => TimelineTip;
    /** The tooltip of the maturity tick. */
    maturityTip: (day: string, redemptionPer100: string | null) => TimelineTip;
}

/**
 * The profile's two lanes (PF-C4, «larga»): «Piano», the rate bands, the one holding «a» `on`; «Cedole», a tick per
 * payment day — paid `past`, expected `expected`, only the date `unknown` — and the maturity `end`, on the track of the
 * bond's whole life (`held`). A tick can be chosen only when its day has a row (`rowIds`); the maturity never.
 */
export function profileLanes(calendar: CouponCalendarData, allRows: readonly CouponRow[], rowIds: ReadonlySet<string>, view: CouponView, texts: CouponLaneTexts): TimelineLane[] {
    const bands = rateBands(calendar);
    const plan: TimelineLane = {
        id: 'plan',
        label: texts.planLabel,
        segments: bands.map((band) => ({from: band.from, to: band.to, kind: 'text' as const, text: texts.rateBand(band), on: band.from <= view.to && view.to <= band.to, tip: texts.rateTip(band)})),
    };
    const ticks: LaneTick[] = allRows.map((row) => ({
        id: rowIds.has(row.id) ? row.id : null,
        day: row.payDate,
        tone: row.state === 'paid' ? 'past' : row.state === 'expected' ? 'expected' : 'unknown',
        tip: texts.rowTip(row),
    }));
    const redemption = calendar.occurrences.find((occurrence) => occurrence.kind === 'redemption');
    if (redemption) ticks.push({id: null, day: redemption.pay_date, tone: 'end', tip: texts.maturityTip(redemption.pay_date, one(redemption.amount_per_100))});
    const life = couponAxis(calendar, view);
    return [plan, {id: 'coupons', label: texts.couponsLabel, segments: [{from: life.start, to: life.end, kind: 'held'}], ticks}];
}
