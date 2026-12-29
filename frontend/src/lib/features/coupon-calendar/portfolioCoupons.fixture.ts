/**
 * An invented `coupon_calendar` section for the tests of the holder's coupon calendar (plan PF, PF-C6). No real figure:
 * two bonds, «a» = «today» = 2026-12-15, «da» = 2026-01-01.
 *
 * - Alpha (id 7, EUR, held since its interest start, 2025-06-28): coupons paid, one past day with nothing recorded, the
 *   next-but-one day (2026-12-28), and the maturity day (2027-02-28) with a coupon and a loyalty bonus. Kept without a break,
 *   its whole nominal has the right to the bonus: the bonus part's `nominal` is the day's (plan PF-C8).
 * - Beta (id 9, USD, held 2026-03-10 … 2026-09-01 and again from 2026-10-01): one day it did not hold (2026-02-28), the
 *   next payment (2026-12-20), a floating coupon with only its date (2027-03-31) and the maturity.
 * - December 2026 holds two coupons (Beta on the 20th, Alpha on the 28th): the month of two rows.
 * - November 2026 holds two rows too (Alpha not recorded: in the month's `not_recorded`, not in its `expected`; Beta collected
 *   with its net).
 * - Every month writes its `total` by hand, as the route does (GR-D19): a month changed by a test takes a `total` of its own.
 * - `filler` adds that many monthly collected days to Alpha, from 2025-08-10, and moves «da» to 2025-08-01 (the table starts at
 *   «da»), so «next» falls on the second page of the table.
 */
import type {PortfolioCouponBond, PortfolioCouponCalendar, PortfolioCouponPaymentDay} from './portfolioCoupons';

export const ALPHA = 7;
export const BETA = 9;
export const TODAY = '2026-12-15';

type DayInput = Partial<PortfolioCouponPaymentDay> & Pick<PortfolioCouponPaymentDay, 'pay_date'>;

/** A payment day with the fields the route always writes; the case overrides what it is about. */
export function day(input: DayInput): PortfolioCouponPaymentDay {
    const days = Math.round((Date.parse(`${input.pay_date}T00:00:00Z`) - Date.parse(`${TODAY}T00:00:00Z`)) / 86_400_000);
    return {
        status: 'expected',
        certainty: 'certain',
        is_past: input.pay_date < TODAY,
        is_next: false,
        days_from_reference: days,
        nominal: '1000.00',
        expected: '20.00',
        expected_report: '20.00',
        collected: null,
        collected_net: null,
        collected_report: null,
        collected_net_report: null,
        parts: [{kind: 'coupon', certainty: 'certain', amount_per_100: '2.0000', expected: '20.00', expected_report: '20.00'}],
        ...input,
    } as PortfolioCouponPaymentDay;
}

/**
 * `calendar` as the route answers it for another «a»: the days counted from it again, each bond's «next» its first held day on
 * or after it. The states stay: they are of the real day (PF-D40).
 */
export function seenFrom(calendar: PortfolioCouponCalendar, to: string): PortfolioCouponCalendar {
    const daysTo = (payDate: string) => Math.round((Date.parse(`${payDate}T00:00:00Z`) - Date.parse(`${to}T00:00:00Z`)) / 86_400_000);
    return {
        ...calendar,
        period_to: to,
        bonds: (calendar.bonds ?? []).map((bond) => {
            const days = bond.payment_days ?? [];
            const next = days.find((entry) => entry.status !== 'not_held' && entry.pay_date >= to);
            return {...bond, payment_days: days.map((entry) => ({...entry, days_from_reference: daysTo(entry.pay_date), is_next: entry === next}))};
        }),
    };
}

function month(year: number, monthNumber: number, extra: Partial<NonNullable<PortfolioCouponCalendar['months']>[number]> = {}): NonNullable<PortfolioCouponCalendar['months']>[number] {
    return {year, month: monthNumber, collected: '0.00', expected: '0.00', not_recorded: '0.00', unknown: 0, not_recorded_unknown: 0, total: '0.00', other_currencies_collected: '0.00', other_currencies_expected: '0.00', other_currencies_not_recorded: '0.00', ...extra};
}

export function invented(options: {filler?: number} = {}): PortfolioCouponCalendar {
    const filler = Array.from({length: options.filler ?? 0}, (_, index) => {
        const slot = 7 + index;
        const payDate = `${2025 + Math.floor(slot / 12)}-${String((slot % 12) + 1).padStart(2, '0')}-10`;
        return day({pay_date: payDate, status: 'collected', collected: '20.00', collected_report: '20.00'});
    });
    const alpha = {
        asset_id: ALPHA,
        name: 'Alpha Bond',
        currency: 'EUR',
        interest_start_date: '2025-06-28',
        maturity_date: '2027-02-28',
        coupon_frequency: 'semiannual',
        coupon_type: 'fixed',
        past_known: true,
        amounts_missing: [],
        rate_periods: [],
        held: [{start: '2025-06-28', through: null, nominal: '1000.00'}],
        payment_days: [
            ...filler,
            day({pay_date: '2026-06-28', status: 'collected', collected: '20.00', collected_net: '14.80', collected_report: '20.00', collected_net_report: '14.80'}),
            day({pay_date: '2026-11-28', status: 'not_recorded'}),
            day({pay_date: '2026-12-28'}),
            day({
                pay_date: '2027-02-28',
                expected: '30.00',
                expected_report: '30.00',
                parts: [
                    {kind: 'coupon', certainty: 'certain', amount_per_100: '2.0000', expected: '20.00', expected_report: '20.00'},
                    {kind: 'loyalty_bonus', certainty: 'certain', amount_per_100: '1.0000', nominal: '1000.00', expected: '10.00', expected_report: '10.00'},
                ],
            }),
        ],
        redemption: {pay_date: '2027-02-28', amount_per_100: '100.0000', expected: '1000.00', expected_report: '1000.00', is_past: false},
    } as unknown as PortfolioCouponBond;
    const beta = {
        asset_id: BETA,
        name: 'Beta Bond',
        currency: 'USD',
        interest_start_date: '2026-02-01',
        maturity_date: '2027-06-30',
        coupon_frequency: 'semiannual',
        coupon_type: 'floating',
        past_known: true,
        amounts_missing: [],
        rate_periods: [],
        held: [
            {start: '2026-03-10', through: '2026-09-01', nominal: '500.00'},
            {start: '2026-10-01', through: null, nominal: '800.00'},
        ],
        payment_days: [
            day({pay_date: '2026-02-28', status: 'not_held', nominal: null, expected: null, expected_report: null, parts: []}),
            day({pay_date: '2026-06-28', status: 'collected', nominal: '500.00', collected: '10.00', collected_report: '9.00', expected: '10.00'}),
            day({pay_date: '2026-11-28', status: 'collected', nominal: '800.00', expected: '16.00', collected: '16.00', collected_net: '11.84', collected_report: '14.50', collected_net_report: '10.70'}),
            day({pay_date: '2026-12-20', status: 'expected', is_next: true, nominal: '800.00', expected: '16.00', expected_report: '14.50'}),
            day({pay_date: '2027-03-31', status: 'expected', certainty: 'date_only', nominal: '800.00', expected: null, expected_report: null, parts: [{kind: 'coupon', certainty: 'date_only', amount_per_100: null, expected: null, expected_report: null}]}),
            day({pay_date: '2027-06-30', status: 'expected', nominal: '800.00', expected: '16.00', expected_report: '14.50'}),
        ],
        redemption: null,
    } as unknown as PortfolioCouponBond;
    return {
        // The table lists the coupons from «da» (plan PF-C6): with the filler, «da» comes before its first day.
        period_from: options.filler ? '2025-08-01' : '2026-01-01',
        period_to: TODAY,
        today: TODAY,
        currency: 'EUR',
        bonds: [alpha, beta],
        months: [
            month(2026, 1),
            month(2026, 6, {collected: '29.00', total: '29.00', other_currencies_collected: '9.00'}),
            month(2026, 11, {collected: '14.50', not_recorded: '20.00', total: '34.50', other_currencies_collected: '14.50'}),
            month(2026, 12, {expected: '34.50', total: '34.50', other_currencies_expected: '14.50'}),
            month(2027, 1),
            month(2027, 2, {expected: '30.00', total: '30.00'}),
            month(2027, 3, {unknown: 1}),
            month(2027, 6, {expected: '14.50', total: '14.50', other_currencies_expected: '14.50'}),
        ],
        period_collected: {gross: '297.00', net: '250.00'},
        next_12_months: {expected: '120.00', collected: '10.00', unknown: 1},
        without_calendar: [],
        unmatched_income: 0,
        missing_fx_pairs: [],
    } as PortfolioCouponCalendar;
}
