/**
 * couponCalendar — the pure model of the coupon calendar (plan PF, PF-C4): occurrences to rows, to the axis and to the two
 * lanes of the profile chart, and the one selection both table and chart read (study §11.3).
 *
 * Pinned:
 * - a row is a payment day: coupon and loyalty bonus of the maturity are one row of two parts, the redemption is never a row;
 * - the rows start at «da» (every one with «Tutti»); the state stays on the real day (paid / expected / dateOnly);
 * - «next» is the route's `next_payment`, never counted here; it can be «paid» at the same time (a past «a»);
 * - `daysWords` counts from «a»: zero is «today» only when «a» is today;
 * - `inPeriod`: a payment day is in the page's period when it is not after «a», whatever has been paid since (GR-D36), and
 *   `periodRowClass` is the state of its row, `row-in-period`, that `DataTableRow` paints (GR-D37);
 * - `togglePick`: the same ids again choose nothing;
 * - the axis runs from the first known day to the maturity and opens on «da» … «a» + 24 months, clamped;
 * - the rate bands merge equal neighbours and an unknown rate opens none;
 * - the profile's lanes: «Piano» (bands, the one holding «a» on) and «Cedole» (a tick per payment day, the maturity `end`, on a
 *   track as long as the bond's life).
 *
 * Invented figures only. No translated text: the lanes' texts are the test's own stand-ins.
 */
import {describe, expect, it} from 'vitest';

import type {CouponCalendarData, CouponOccurrence} from './couponCalendarApi';
import {couponAxis, couponRowId, couponRows, daysWords, inPeriod, nextRow, periodRowClass, profileLanes, rateBands, togglePick} from './couponCalendar';
import type {CouponLaneTexts, CouponRow, CouponView} from './couponCalendar';

const ASSET = 7;

/** One occurrence; every field the route always writes has a default, so a test names only what it is about. */
function occ(payDate: string, extra: Partial<CouponOccurrence> = {}): CouponOccurrence {
    return {pay_date: payDate, certainty: 'certain', kind: 'coupon', is_past: false, days_from_reference: 0, amount_per_100: '2.0000', annual_rate: '0.04', ...extra} as CouponOccurrence;
}

/** A semiannual fixed 4 % bond of invented dates, seen on 2026-12-15: the first coupon is paid, four are to come. */
function fixedOccurrences(): CouponOccurrence[] {
    return [
        occ('2026-06-30', {period_start: '2026-01-01', period_end: '2026-06-30', is_past: true, days_from_reference: -168}),
        occ('2026-12-31', {period_start: '2026-07-01', period_end: '2026-12-31', days_from_reference: 16}),
        occ('2027-06-30', {period_start: '2027-01-01', period_end: '2027-06-30', days_from_reference: 197}),
        occ('2027-12-31', {period_start: '2027-07-01', period_end: '2027-12-31', days_from_reference: 381}),
        occ('2028-06-30', {period_start: '2028-01-01', period_end: '2028-06-30', days_from_reference: 563}),
        occ('2028-06-30', {kind: 'loyalty_bonus', amount_per_100: '1.0000', annual_rate: null, period_start: null, period_end: null, days_from_reference: 563}),
        occ('2028-06-30', {kind: 'redemption', amount_per_100: '100.0000', annual_rate: null, period_start: null, period_end: null, days_from_reference: 563}),
    ];
}

function calendar(occurrences: CouponOccurrence[], extra: Partial<CouponCalendarData> = {}, rule: Partial<CouponCalendarData['rule']> = {}): CouponCalendarData {
    return {
        occurrences,
        next_payment: '2026-12-31',
        remaining: 4,
        past_known: true,
        amounts_missing: [],
        rule: {maturity_date: '2028-06-30', coupon_frequency: 'semiannual', coupon_type: 'fixed', interest_start_date: '2026-01-01', day_count: null, ...rule},
        ...extra,
    } as CouponCalendarData;
}

const ALL: CouponView = {from: null, to: '2026-12-15'};
const days = (rows: readonly CouponRow[]) => rows.map((row) => row.payDate);

/** A row written out, for the functions that read rows (not the ones that make them). */
function row(payDate: string, extra: Partial<CouponRow> = {}): CouponRow {
    return {
        id: couponRowId(ASSET, payDate),
        assetId: ASSET,
        payDate,
        daysFromReference: 0,
        periodStart: null,
        periodEnd: null,
        annualRate: '0.04',
        parts: [{kind: 'coupon', per100: '2.0000'}],
        known: true,
        state: 'expected',
        isNext: false,
        ...extra,
    };
}

describe('couponRowId', () => {
    it('is the asset and the day', () => {
        expect(couponRowId(7, '2026-12-31')).toBe('7:2026-12-31');
    });
});

describe('couponRows', () => {
    it('makes one row per payment day: the maturity’s coupon and loyalty bonus are one row of two parts', () => {
        const rows = couponRows(ASSET, calendar(fixedOccurrences()), ALL);
        expect(days(rows)).toEqual(['2026-06-30', '2026-12-31', '2027-06-30', '2027-12-31', '2028-06-30']);
        const maturity = rows.find((entry) => entry.payDate === '2028-06-30')!;
        expect(maturity.id).toBe('7:2028-06-30');
        expect(maturity.parts).toEqual([
            {kind: 'coupon', per100: '2.0000'},
            {kind: 'loyalty_bonus', per100: '1.0000'},
        ]);
        expect(maturity.known).toBe(true);
    });

    it('never makes a row of the redemption, nor a part of it', () => {
        const rows = couponRows(ASSET, calendar(fixedOccurrences()), ALL);
        for (const entry of rows) expect(entry.parts.map((part) => part.kind)).not.toContain('redemption');
        expect(rows).toHaveLength(5);
    });

    it('a bonus alone on a day is a row with no period and no rate', () => {
        const only = calendar([occ('2028-06-30', {kind: 'loyalty_bonus', amount_per_100: '1.0000', annual_rate: null})], {next_payment: '2028-06-30'});
        const [entry] = couponRows(ASSET, only, ALL);
        expect(entry.parts).toEqual([{kind: 'loyalty_bonus', per100: '1.0000'}]);
        expect(entry.periodStart).toBeNull();
        expect(entry.annualRate).toBeNull();
    });

    it('is not known when one part of the day is not: the bonus without an amount', () => {
        const unknownBonus = fixedOccurrences().map((entry) => (entry.kind === 'loyalty_bonus' ? {...entry, amount_per_100: null, certainty: 'date_only' as const} : entry));
        const maturity = couponRows(ASSET, calendar(unknownBonus), ALL).find((entry) => entry.payDate === '2028-06-30')!;
        expect(maturity.known).toBe(false);
        expect(maturity.parts.map((part) => part.per100)).toEqual(['2.0000', null]);
    });

    it('carries what the route counted: the days from «a», the period and the rate', () => {
        const rows = couponRows(ASSET, calendar(fixedOccurrences()), ALL);
        const second = rows[1];
        expect(second.daysFromReference).toBe(16);
        expect(second.periodStart).toBe('2026-07-01');
        expect(second.periodEnd).toBe('2026-12-31');
        expect(second.annualRate).toBe('0.04');
        expect(rows[0].daysFromReference).toBe(-168);
    });

    it('starts at «da» (that day included) and with «Tutti» lists every payment day', () => {
        const from = couponRows(ASSET, calendar(fixedOccurrences()), {from: '2026-12-31', to: '2026-12-15'});
        expect(days(from)).toEqual(['2026-12-31', '2027-06-30', '2027-12-31', '2028-06-30']);
        const late = couponRows(ASSET, calendar(fixedOccurrences()), {from: '2027-01-01', to: '2026-12-15'});
        expect(days(late)).toEqual(['2027-06-30', '2027-12-31', '2028-06-30']);
        expect(couponRows(ASSET, calendar(fixedOccurrences()), ALL)).toHaveLength(5);
    });

    it('states stay on the real day: paid when it has passed, expected with its amount, dateOnly with the date alone', () => {
        const floating = calendar([
            occ('2026-06-30', {period_start: '2026-01-01', period_end: '2026-06-30', is_past: true}),
            occ('2026-12-31', {period_start: '2026-07-01', period_end: '2026-12-31'}),
            occ('2027-06-30', {period_start: '2027-01-01', period_end: '2027-06-30', certainty: 'date_only', amount_per_100: null, annual_rate: null}),
        ]);
        const rows = couponRows(ASSET, floating, ALL);
        expect(rows.map((entry) => entry.state)).toEqual(['paid', 'expected', 'dateOnly']);
        expect(rows.map((entry) => entry.known)).toEqual([true, true, false]);
    });

    it('marks «next» where the route says (next_payment), and only there', () => {
        const rows = couponRows(ASSET, calendar(fixedOccurrences()), ALL);
        expect(rows.filter((entry) => entry.isNext).map((entry) => entry.payDate)).toEqual(['2026-12-31']);
    });

    it('marks no «next» when the calendar has none left', () => {
        const done = calendar(fixedOccurrences(), {next_payment: null, remaining: 0});
        expect(couponRows(ASSET, done, ALL).some((entry) => entry.isNext)).toBe(false);
    });

    it('a coupon can be «next» and «paid» together: «a» six months ago', () => {
        const past = calendar([occ('2026-06-30', {period_start: '2026-01-01', period_end: '2026-06-30', is_past: true, days_from_reference: 15}), occ('2026-12-31', {period_start: '2026-07-01', period_end: '2026-12-31', days_from_reference: 199})], {next_payment: '2026-06-30', remaining: 2});
        const [first, second] = couponRows(ASSET, past, {from: '2026-06-01', to: '2026-06-15'});
        expect(first.isNext).toBe(true);
        expect(first.state).toBe('paid');
        expect(first.daysFromReference).toBe(15);
        expect(second.isNext).toBe(false);
    });
});

describe('nextRow', () => {
    it('is the row marked next', () => {
        const rows = [row('2026-06-30', {state: 'paid'}), row('2026-12-31', {isNext: true}), row('2027-06-30')];
        expect(nextRow(rows)?.id).toBe('7:2026-12-31');
    });

    it('is null when no row is marked', () => {
        expect(nextRow([row('2026-06-30', {state: 'paid'})])).toBeNull();
        expect(nextRow([])).toBeNull();
    });
});

describe('daysWords', () => {
    it('says «in 6 days» for a future day', () => {
        expect(daysWords(6, true)).toEqual({key: 'couponCalendar.days.future', count: 6});
    });

    it('says «84 days ago» for a past day, counting the days without the sign', () => {
        expect(daysWords(-84, true)).toEqual({key: 'couponCalendar.days.past', count: 84});
    });

    it('zero days is «today» when «a» is today', () => {
        expect(daysWords(0, true)).toEqual({key: 'couponCalendar.days.today', count: 0});
    });

    it('zero days is «that day» when «a» is not today', () => {
        expect(daysWords(0, false)).toEqual({key: 'couponCalendar.days.thatDay', count: 0});
    });

    it('counts from «a» whatever «a» is: a day after a past «a» is still «in N days»', () => {
        expect(daysWords(15, false)).toEqual({key: 'couponCalendar.days.future', count: 15});
    });
});

describe('inPeriod and periodRowClass (GR-D36, GR-D37)', () => {
    it.each([
        {name: 'the day before «a»', daysFromReference: -1, inside: true},
        {name: 'the day of «a»', daysFromReference: 0, inside: true},
        {name: 'the day after «a»', daysFromReference: 1, inside: false},
        {name: 'long before', daysFromReference: -400, inside: true},
        {name: 'long after', daysFromReference: 400, inside: false},
    ])('$name: $inside', ({daysFromReference, inside}) => {
        expect(inPeriod({daysFromReference})).toBe(inside);
        expect(periodRowClass({daysFromReference})).toBe(inside ? 'row-in-period' : '');
    });

    it('is not «already paid»: a coupon paid after «a» and before today is out, one on «a» is in and is «next» too', () => {
        // «a» is 2026-06-30 and today 2026-07-20: the three coupons are all paid
        const paid = (payDate: string, daysFromReference: number) => occ(payDate, {is_past: true, days_from_reference: daysFromReference});
        const seen = calendar([paid('2026-06-15', -15), paid('2026-06-30', 0), paid('2026-07-15', 15)], {next_payment: '2026-06-30'});
        const rows = couponRows(ASSET, seen, {from: '2026-01-01', to: '2026-06-30'});

        expect(
            rows.map((entry) => entry.state),
            'precondition: every one is paid',
        ).toEqual(['paid', 'paid', 'paid']);
        expect(rows.map((entry) => [entry.payDate, inPeriod(entry), entry.isNext])).toEqual([
            ['2026-06-15', true, false],
            ['2026-06-30', true, true],
            ['2026-07-15', false, false],
        ]);
    });
});

describe('togglePick', () => {
    it('chooses the ids asked', () => {
        expect(togglePick([], ['a'])).toEqual(['a']);
    });

    it('chooses another row instead of the chosen one', () => {
        expect(togglePick(['a'], ['b'])).toEqual(['b']);
        expect(togglePick(['a', 'b'], ['a'])).toEqual(['a']);
    });

    it('the same ids again choose nothing', () => {
        expect(togglePick(['a'], ['a'])).toEqual([]);
        expect(togglePick(['a', 'b'], ['b', 'a'])).toEqual([]);
    });

    it('does not change what it is given', () => {
        const selected = ['a'];
        togglePick(selected, ['b']);
        expect(selected).toEqual(['a']);
    });
});

describe('couponAxis', () => {
    const view: CouponView = {from: '2026-06-15', to: '2026-12-15'};

    it('runs from the interest start to the maturity', () => {
        const axis = couponAxis(calendar(fixedOccurrences()), view);
        expect(axis.start).toBe('2026-01-01');
        expect(axis.end).toBe('2028-06-30');
    });

    it('starts at the first coupon’s period when there is no interest start', () => {
        const axis = couponAxis(calendar(fixedOccurrences(), {}, {interest_start_date: null}), view);
        expect(axis.start).toBe('2026-01-01');
    });

    it('starts at the first payment when only the dates are known', () => {
        const dates = fixedOccurrences().map((entry) => ({...entry, period_start: null, period_end: null}));
        const axis = couponAxis(calendar(dates, {}, {interest_start_date: null}), view);
        expect(axis.start).toBe('2026-06-30');
    });

    it('opens on «da» … «a» + 24 months, clamped to the maturity', () => {
        const axis = couponAxis(calendar(fixedOccurrences()), view);
        expect(axis.open).toEqual({from: '2026-06-15', to: '2028-06-30'});
    });

    it('opens exactly «a» + 24 months when the maturity is further', () => {
        const axis = couponAxis(calendar(fixedOccurrences(), {}, {maturity_date: '2035-06-30'}), view);
        expect(axis.open).toEqual({from: '2026-06-15', to: '2028-12-15'});
    });

    it('opens on the start of the axis when «da» is before it', () => {
        const axis = couponAxis(calendar(fixedOccurrences()), {from: '2025-01-01', to: '2026-12-15'});
        expect(axis.open.from).toBe('2026-01-01');
    });

    it('with «Tutti» opens from the start of the axis', () => {
        const axis = couponAxis(calendar(fixedOccurrences()), ALL);
        expect(axis.open.from).toBe('2026-01-01');
        expect(axis.period).toEqual({from: '2026-01-01', to: '2026-12-15'});
    });

    it('the period is «da» … «a»', () => {
        expect(couponAxis(calendar(fixedOccurrences()), view).period).toEqual({from: '2026-06-15', to: '2026-12-15'});
    });
});

describe('rateBands', () => {
    /** Four coupons, three a year apart in a row: a period is the six months to its payment day. */
    const coupon = (payDate: string, start: string, rate: string | null) => occ(payDate, {period_start: start, period_end: payDate, annual_rate: rate, amount_per_100: rate === null ? null : '2.0000'});

    it('merges neighbouring coupons at the same rate into one band, from the first period to the last', () => {
        const fixed = calendar(fixedOccurrences());
        expect(rateBands(fixed)).toEqual([{from: '2026-01-01', to: '2028-06-30', rate: '0.04'}]);
    });

    it('a step up opens a new band at its first period', () => {
        const stepUp = calendar([coupon('2026-06-30', '2026-01-01', '0.02'), coupon('2026-12-31', '2026-07-01', '0.02'), coupon('2027-06-30', '2027-01-01', '0.03'), coupon('2027-12-31', '2027-07-01', '0.03')]);
        expect(rateBands(stepUp)).toEqual([
            {from: '2026-01-01', to: '2026-12-31', rate: '0.02'},
            {from: '2027-01-01', to: '2027-12-31', rate: '0.03'},
        ]);
    });

    it('an unknown rate ends a band and opens none; the next known rate opens its own', () => {
        const floating = calendar([coupon('2026-06-30', '2026-01-01', '0.04'), coupon('2026-12-31', '2026-07-01', '0.04'), coupon('2027-06-30', '2027-01-01', null), coupon('2027-12-31', '2027-07-01', '0.04')]);
        expect(rateBands(floating)).toEqual([
            {from: '2026-01-01', to: '2026-12-31', rate: '0.04'},
            {from: '2027-07-01', to: '2027-12-31', rate: '0.04'},
        ]);
    });

    it('reads coupons only: the bonus and the redemption draw no band', () => {
        const bands = rateBands(calendar(fixedOccurrences()));
        expect(bands).toHaveLength(1);
        expect(bands[0].to).toBe('2028-06-30');
    });

    it('has none without a coupon (a zero coupon)', () => {
        const zero = calendar([occ('2028-06-30', {kind: 'redemption', amount_per_100: '100.0000', annual_rate: null})], {next_payment: '2028-06-30', remaining: 1}, {coupon_type: 'zero_coupon'});
        expect(rateBands(zero)).toEqual([]);
    });
});

describe('profileLanes', () => {
    const texts: CouponLaneTexts = {
        planLabel: 'PLAN',
        couponsLabel: 'COUPONS',
        rateBand: (band) => `rate ${band.rate}`,
        rateTip: (band) => ({title: `band ${band.from}`}),
        rowTip: (entry) => ({title: `row ${entry.id}`}),
        maturityTip: (day, redemption) => ({title: `maturity ${day}`, note: `redeems ${redemption}`}),
    };
    const view: CouponView = {from: '2026-06-15', to: '2026-12-15'};
    const all = [row('2026-06-30', {state: 'paid', isNext: false}), row('2026-12-31', {state: 'expected', isNext: true}), row('2027-06-30', {state: 'dateOnly'}), row('2027-12-31', {state: 'expected'})];

    function lanes(ids?: string[]) {
        const rowIds = new Set(ids ?? all.map((entry) => entry.id));
        return profileLanes(calendar(fixedOccurrences()), all, rowIds, view, texts);
    }

    it('has two lanes: the plan and the coupons, named by the caller', () => {
        const result = lanes();
        expect(result).toHaveLength(2);
        expect(result.map((lane) => lane.label)).toEqual(['PLAN', 'COUPONS']);
    });

    it('draws the rate bands in the plan lane, with their text and tip', () => {
        const [plan] = lanes();
        expect(plan.segments).toHaveLength(1);
        expect(plan.segments![0]).toMatchObject({from: '2026-01-01', to: '2028-06-30', kind: 'text', text: 'rate 0.04'});
        expect(plan.segments![0].tip).toEqual({title: 'band 2026-01-01'});
    });

    it('puts «on» on the band holding «a», and on that band only', () => {
        const stepUp = calendar([
            occ('2026-06-30', {period_start: '2026-01-01', period_end: '2026-06-30', annual_rate: '0.02'}),
            occ('2026-12-31', {period_start: '2026-07-01', period_end: '2026-12-31', annual_rate: '0.02'}),
            occ('2027-06-30', {period_start: '2027-01-01', period_end: '2027-06-30', annual_rate: '0.03'}),
        ]);
        const [plan] = profileLanes(stepUp, all, new Set(), {from: null, to: '2027-02-01'}, texts);
        expect(plan.segments!.map((segment) => Boolean(segment.on))).toEqual([false, true]);
    });

    it('draws a tick per payment day with its tone: paid past, expected expected, the date alone unknown', () => {
        const [, coupons] = lanes();
        const byDay = (day: string) => coupons.ticks!.find((tick) => tick.day === day && tick.tone !== 'end')!;
        expect(byDay('2026-06-30').tone).toBe('past');
        expect(byDay('2026-12-31').tone).toBe('expected');
        expect(byDay('2027-06-30').tone).toBe('unknown');
        expect(byDay('2027-12-31').tone).toBe('expected');
    });

    it('draws «next» as any other expected day', () => {
        const [, coupons] = lanes();
        for (const tick of coupons.ticks!) expect(tick, tick.day).not.toHaveProperty('big');
    });

    describe('the track of the coupons', () => {
        /** The stretches of the «Cedole» lane, for a bond with this rule and these occurrences. */
        function track(occurrences: CouponOccurrence[], rule: Partial<CouponCalendarData['rule']> = {}) {
            const [, coupons] = profileLanes(calendar(occurrences, {}, rule), all, new Set(), view, texts);
            return (coupons.segments ?? []).map(({kind, from, to}) => ({kind, from, to}));
        }

        it('is one stretch, from the interest start to the maturity', () => {
            expect(track(fixedOccurrences(), {interest_start_date: '2025-12-20'})).toEqual([{kind: 'held', from: '2025-12-20', to: '2028-06-30'}]);
        });

        it('starts on the first day that is known when there is no interest start', () => {
            const rule = {interest_start_date: null};
            expect(track(fixedOccurrences(), rule), 'the first coupon’s period').toEqual([{kind: 'held', from: '2026-01-01', to: '2028-06-30'}]);
            const datesOnly = [occ('2026-06-30'), occ('2026-12-31'), occ('2028-06-30', {kind: 'redemption', amount_per_100: '100.0000', annual_rate: null})];
            expect(track(datesOnly, rule), 'the first payment').toEqual([{kind: 'held', from: '2026-06-30', to: '2028-06-30'}]);
        });
    });

    it('gives a tick the id of its row and the tip of the caller', () => {
        const [, coupons] = lanes();
        const tick = coupons.ticks!.find((entry) => entry.day === '2026-12-31' && entry.tone !== 'end')!;
        expect(tick.id).toBe('7:2026-12-31');
        expect(tick.tip).toEqual({title: 'row 7:2026-12-31'});
    });

    it('a tick whose row is not in the table has no id: it cannot be chosen', () => {
        const [, coupons] = lanes(['7:2026-12-31']);
        const paid = coupons.ticks!.find((tick) => tick.day === '2026-06-30' && tick.tone !== 'end')!;
        expect(paid.id).toBeNull();
        expect(paid.tone).toBe('past');
        const chosen = coupons.ticks!.find((tick) => tick.day === '2026-12-31' && tick.tone !== 'end')!;
        expect(chosen.id).toBe('7:2026-12-31');
    });

    it('ends with the maturity: tone end, no id, the caller’s tip with the redemption per 100', () => {
        const [, coupons] = lanes();
        const ends = coupons.ticks!.filter((tick) => tick.tone === 'end');
        expect(ends).toHaveLength(1);
        expect(ends[0]).toMatchObject({id: null, day: '2028-06-30'});
        expect(ends[0].tip).toEqual({title: 'maturity 2028-06-30', note: 'redeems 100.0000'});
    });

    it('a zero coupon has the maturity tick alone', () => {
        const zero = calendar([occ('2028-06-30', {kind: 'redemption', amount_per_100: '100.0000', annual_rate: null})], {next_payment: '2028-06-30', remaining: 1}, {coupon_type: 'zero_coupon'});
        const [plan, coupons] = profileLanes(zero, [], new Set(), view, texts);
        expect(plan.segments ?? []).toEqual([]);
        expect(coupons.ticks!.map((tick) => tick.tone)).toEqual(['end']);
    });
});
