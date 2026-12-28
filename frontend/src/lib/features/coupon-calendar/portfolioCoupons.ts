/**
 * The holder's coupon calendar (plan PF, PF-C6): from the report's `coupon_calendar` section to the rows of the card's table,
 * the lanes «per obbligazione» and the one selection the bars, the lanes and the table share. Pure: no fetch, no translation
 * (the caller passes its texts), and no financial sum: every amount is the route's, the page only arranges them.
 *
 * - **A row is a payment day of one bond the holder held** (PF-D55): the days `not_held` are no row; on the lanes they are a
 *   tick that cannot be chosen (`pre`). A row's id is the bond and the day (`couponRowId`), as in the profile's card.
 * - **The state stays on the real day** (PF-D33, PF-D40): collected, not recorded (past, no income found), expected (its
 *   amount known), date only. «Next» and the days come from the route (`is_next`, `days_from_reference`).
 * - **One selection** (study §11.3): a set of row ids. A month chosen on the bars chooses all its rows; a row chosen in the table
 *   chooses its month on the bars and its tick on the lanes.
 * - **The section absent, or no bond in it, means no card** (PF-D19): a report without `coupon_calendar` is still valid.
 */
import type {z} from 'zod';
import type {LaneSegment, LaneTick, TimelineLane, TimelinePeriod, TimelineTip} from '$lib/components/charts/timelineLanes';
import {schemas} from '$lib/api';
import {addMonths} from '$lib/utils/dateOnly';
import {couponRowId, type CouponPartKind, type CouponRowPart} from './couponCalendar';
import {one} from './widened';

export type PortfolioCouponCalendar = z.infer<typeof schemas.PortfolioCouponCalendar>;
export type PortfolioCouponBond = z.infer<typeof schemas.PortfolioCouponBond>;
export type PortfolioCouponPaymentDay = z.infer<typeof schemas.PortfolioCouponPaymentDay>;

/** A row's state, on the real day (PF-D33). */
export type MineRowState = 'collected' | 'notRecorded' | 'expected' | 'dateOnly';

export interface MineRow {
    /** `couponRowId(assetId, payDate)`: the selection's key. */
    id: string;
    assetId: number;
    bondName: string;
    /** The bond's currency: the amounts of the row are in it. */
    currency: string;
    payDate: string;
    /** `YYYY-MM` of the payment day: the bar it belongs to. */
    monthKey: string;
    /** Days from «a» to the payment day (negative before it), as the route counts them. */
    daysFromReference: number;
    /** The day's parts per 100 of nominal, coupon first; never summed here. */
    parts: CouponRowPart[];
    /** Every part's amount per 100 is known. */
    per100Known: boolean;
    /** The nominal held for the day, as the route writes it; `null` when the quantity is not a nominal. */
    nominal: string | null;
    /**
     * The nominal the loyalty bonus is counted on (held without a break from the issue, PF-C8), as the route writes it, when
     * it is not the day's nominal; `null` when it is, on a day with no bonus, and when the route cannot tell it.
     */
    loyaltyNominal: string | null;
    /** Expected for the holder, gross, in the bond's currency (the route's sum of the parts); `null` when not known. */
    expected: string | null;
    /** Collected, gross, in the bond's currency; `null` when nothing was collected. */
    collected: string | null;
    /** Collected net of the linked taxes; `null` when no tax is linked. */
    collectedNet: string | null;
    state: MineRowState;
    /** The first payment day on or after «a» (`is_next` of the route). */
    isNext: boolean;
}

/** The card shows: the section is there and holds a bond, with or without its calendar (PF-D19). */
export function hasCouponCard(calendar: PortfolioCouponCalendar | null | undefined): calendar is PortfolioCouponCalendar {
    return !!calendar && ((calendar.bonds ?? []).length > 0 || (calendar.without_calendar ?? []).length > 0);
}

/** `YYYY-MM` of a year and a month (1–12). */
export function monthKey(year: number, month: number): string {
    return `${year}-${String(month).padStart(2, '0')}`;
}

/** The state of a held payment day, on the real day (PF-D33); `null` for a day not held. */
function rowState(day: PortfolioCouponPaymentDay): MineRowState | null {
    switch (day.status) {
        case 'collected':
            return 'collected';
        case 'not_recorded':
            return 'notRecorded';
        case 'expected':
            return day.certainty === 'date_only' ? 'dateOnly' : 'expected';
        default:
            return null;
    }
}

/** The bonus's own nominal, only when it differs from the day's: compared as numbers, the route may write one with decimals. */
function loyaltyNominalOf(day: PortfolioCouponPaymentDay): string | null {
    const nominal = one((day.parts ?? []).find((part) => part.kind === 'loyalty_bonus')?.nominal);
    const dayNominal = one(day.nominal);
    return nominal === null || (dayNominal !== null && Number(nominal) === Number(dayNominal)) ? null : nominal;
}

function rowOf(bond: PortfolioCouponBond, day: PortfolioCouponPaymentDay, state: MineRowState): MineRow {
    const parts = (day.parts ?? []).map((part) => ({kind: part.kind as CouponPartKind, per100: one(part.amount_per_100)}));
    return {
        id: couponRowId(bond.asset_id, day.pay_date),
        assetId: bond.asset_id,
        bondName: bond.name,
        currency: bond.currency,
        payDate: day.pay_date,
        monthKey: day.pay_date.slice(0, 7),
        daysFromReference: day.days_from_reference,
        parts,
        per100Known: parts.length > 0 && parts.every((part) => part.per100 !== null),
        nominal: one(day.nominal),
        loyaltyNominal: loyaltyNominalOf(day),
        expected: one(day.expected),
        collected: one(day.collected),
        collectedNet: one(day.collected_net),
        state,
        isNext: day.is_next,
    };
}

/** The first day of a bond's life on the lanes: its interest start, or its first payment. */
function lifeStart(bond: PortfolioCouponBond): string | null {
    return one(bond.interest_start_date) ?? bond.payment_days?.[0]?.pay_date ?? null;
}

/** The table's rows: every held payment day of every bond, by date, then by the bond's name. */
export function mineRows(calendar: PortfolioCouponCalendar): MineRow[] {
    const from = one(calendar.period_from);
    const rows: MineRow[] = [];
    for (const bond of calendar.bonds ?? []) {
        for (const day of bond.payment_days ?? []) {
            const state = rowState(day);
            if (state === null || (from !== null && day.pay_date < from)) continue;
            rows.push(rowOf(bond, day, state));
        }
    }
    return rows.sort((a, b) => (a.payDate === b.payDate ? a.bondName.localeCompare(b.bondName) : a.payDate < b.payDate ? -1 : 1));
}

/** The ids of the rows of a month, in table order. */
export function rowsOfMonth(rows: readonly MineRow[], key: string): string[] {
    return rows.filter((row) => row.monthKey === key).map((row) => row.id);
}

/** The month the chosen rows belong to, when they all belong to one; `null` otherwise. */
export function monthOfRows(rows: readonly MineRow[], ids: readonly string[]): string | null {
    const months = new Set(rows.filter((row) => ids.includes(row.id)).map((row) => row.monthKey));
    return months.size === 1 ? [...months][0] : null;
}

/** The lanes' axis: from the first interest start (or first payment) to the last maturity; open on «da» … «a» + 24 months. */
export interface MineAxis {
    start: string;
    end: string;
    open: {from: string; to: string};
    period: TimelinePeriod;
}

export function mineAxis(calendar: PortfolioCouponCalendar): MineAxis {
    const to = calendar.period_to;
    const starts = (calendar.bonds ?? []).map(lifeStart).filter((day): day is string => day !== null);
    const ends = (calendar.bonds ?? []).map((bond) => bond.maturity_date);
    const start = starts.length > 0 ? starts.reduce((a, b) => (b < a ? b : a)) : to;
    const end = ends.length > 0 ? ends.reduce((a, b) => (b > a ? b : a)) : to;
    const clamp = (day: string) => (day < start ? start : day > end ? end : day);
    const from = one(calendar.period_from);
    return {start, end, open: {from: from === null ? start : clamp(from), to: clamp(addMonths(to, 24))}, period: {from: from ?? start, to}};
}

export interface MineLaneTexts {
    /** The tooltip of a held span: the nominal (already masked by the caller when privacy is on). */
    heldTip: (bond: PortfolioCouponBond, span: NonNullable<PortfolioCouponBond['held']>[number]) => TimelineTip;
    /** The tooltip of a payment day's tick. */
    dayTip: (bond: PortfolioCouponBond, day: PortfolioCouponPaymentDay) => TimelineTip;
    /** The tooltip of the maturity tick. */
    maturityTip: (bond: PortfolioCouponBond) => TimelineTip;
}

/**
 * One lane per bond, named after it: its life from the interest start (or its first payment) to maturity (`life`), the
 * stretches it is the holder's (`held`), a tick per payment day (tone by state; `pre` and no id on a day not held), the
 * maturity tick (`end`, no id). A tick's id is its row's only when the row is in `rowIds`. A day to come whose amount is not
 * known is `unknown` even when its date is certain, as the month counts it (PF-D64).
 */
export function mineLanes(calendar: PortfolioCouponCalendar, rowIds: ReadonlySet<string>, texts: MineLaneTexts): TimelineLane[] {
    return (calendar.bonds ?? []).map((bond) => {
        const segments: LaneSegment[] = [];
        const first = lifeStart(bond);
        if (first !== null) segments.push({from: first, to: bond.maturity_date, kind: 'life'});
        for (const span of bond.held ?? []) segments.push({from: span.start, to: one(span.through) ?? bond.maturity_date, kind: 'held', tip: texts.heldTip(bond, span)});
        const ticks: LaneTick[] = (bond.payment_days ?? []).map((day) => {
            const state = rowState(day);
            if (state === null) return {id: null, day: day.pay_date, tone: 'pre', tip: texts.dayTip(bond, day)};
            const id = couponRowId(bond.asset_id, day.pay_date);
            return {id: rowIds.has(id) ? id : null, day: day.pay_date, tone: state === 'expected' && one(day.expected) === null ? 'unknown' : tickToneOf(state), tip: texts.dayTip(bond, day)};
        });
        ticks.push({id: null, day: bond.maturity_date, tone: 'end', tip: texts.maturityTip(bond)});
        return {id: `bond-${bond.asset_id}`, label: bond.name, segments, ticks};
    });
}

/** The tick tone of a row's state. */
export function tickToneOf(state: MineRowState): LaneTick['tone'] {
    return state === 'dateOnly' ? 'unknown' : state;
}
