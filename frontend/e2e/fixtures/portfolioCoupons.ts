/**
 * Portfolio, the «Calendario delle cedole» card of the Dashboard (PF-C6, plan PF) — a coupon calendar served over the real read.
 *
 * ## Why it is served
 *
 * The seeded bonds hold no coupon voices, and writing some would move what the Dashboard and other suites read of them.
 * {@link serveDashboardCoupons} lets the Dashboard's own report request reach the server and replaces only the report's
 * `coupon_calendar` section, so every other card of the page stays the real one. A request that does not ask the section
 * (`include_coupon_calendar` absent or false: the contribution, the candles) is let through untouched.
 *
 * ## The invented section ({@link inventedCouponSection})
 *
 * Two bonds, days counted from today (offsets in days, so the table always holds paid and future days):
 *
 * | bond | offset | day |
 * |---|---|---|
 * | Alpha | -200 | collected, with its net |
 * | Alpha | -45 | not recorded (past, no income found) |
 * | Alpha | +40 | expected |
 * | Alpha | +220 | maturity: coupon and loyalty bonus |
 * | Beta | -300 | not held (no row) |
 * | Beta | -120 | collected |
 * | Beta | +40 | expected (the same day as Alpha: a month with two coupons) |
 * | Beta | +160 | date only (a floating coupon still to be fixed) |
 * | Beta | +400 | maturity |
 *
 * Plus one bond without a calendar. «a» is today, or `periodToDaysAgo` days ago. As the backend answers: each bond has its own
 * «next», its first payment day on or after «a» (two on the same day here), and `months` holds every month from the period's
 * start to the last maturity, the empty ones too. All figures invented.
 */
import type {Page} from '@playwright/test';
import {schemas} from '../../src/lib/api/generated';

export const ALPHA_ID = 9001;
export const BETA_ID = 9002;
export const WITHOUT_ID = 9003;

const DAY_MS = 86_400_000;

function iso(day: Date): string {
    return `${day.getFullYear()}-${String(day.getMonth() + 1).padStart(2, '0')}-${String(day.getDate()).padStart(2, '0')}`;
}

/** Today (the browser's day, as the page reads it) plus `offset` days. */
export function dayFromToday(offset: number): string {
    const now = new Date();
    return iso(new Date(now.getFullYear(), now.getMonth(), now.getDate() + offset));
}

function dayNumber(text: string): number {
    const [year, month, day] = text.split('-').map(Number);
    return Math.round(Date.UTC(year, month - 1, day) / DAY_MS);
}

/** The id of a table row: the bond and the day. */
export function couponRowKey(assetId: number, payDate: string): string {
    return `${assetId}:${payDate}`;
}

export interface InventedCouponOptions {
    /** «a» this many days before today (the page's period ends in the past); today by default. */
    periodToDaysAgo?: number;
}

type Day = {offset: number; status: 'collected' | 'not_recorded' | 'expected' | 'not_held'; dateOnly?: boolean; net?: boolean; bonus?: boolean};

const ALPHA_DAYS: Day[] = [
    {offset: -200, status: 'collected', net: true},
    {offset: -45, status: 'not_recorded'},
    {offset: 40, status: 'expected'},
    {offset: 220, status: 'expected', bonus: true},
];
const BETA_DAYS: Day[] = [
    {offset: -300, status: 'not_held'},
    {offset: -120, status: 'collected'},
    {offset: 40, status: 'expected'},
    {offset: 160, status: 'expected', dateOnly: true},
    {offset: 400, status: 'expected'},
];

function money(value: number): string {
    return value.toFixed(2);
}

function paymentDay(spec: Day, reference: string, isNext: boolean) {
    const payDate = dayFromToday(spec.offset);
    const held = spec.status !== 'not_held';
    const known = held && !spec.dateOnly;
    const per100 = spec.bonus ? 3 : 2;
    const parts = !held
        ? []
        : [
              {kind: 'coupon', certainty: known ? 'certain' : 'date_only', amount_per_100: known ? '2.0000' : null, expected: known ? money(20) : null, expected_report: known ? money(20) : null},
              ...(spec.bonus ? [{kind: 'loyalty_bonus', certainty: 'certain', amount_per_100: '1.0000', expected: money(10), expected_report: money(10)}] : []),
          ];
    const expected = known ? money(per100 * 10) : null;
    const collected = spec.status === 'collected' ? money(20) : null;
    return {
        pay_date: payDate,
        status: spec.status,
        certainty: known || !held ? 'certain' : 'date_only',
        is_past: payDate < dayFromToday(0),
        is_next: isNext,
        days_from_reference: dayNumber(payDate) - dayNumber(reference),
        nominal: held ? money(1000) : null,
        expected,
        expected_report: expected,
        collected,
        collected_net: spec.net ? money(14.8) : null,
        collected_report: collected,
        collected_net_report: spec.net ? money(14.8) : null,
        parts,
    };
}

/** The invented `coupon_calendar` section, checked against the API's own schema. */
export function inventedCouponSection(options: InventedCouponOptions = {}) {
    const today = dayFromToday(0);
    const reference = dayFromToday(-(options.periodToDaysAgo ?? 0));
    const days = (specs: Day[]) => {
        const next = specs.find((spec) => dayFromToday(spec.offset) >= reference);
        return specs.map((spec) => paymentDay(spec, reference, spec === next));
    };

    const alphaMaturity = dayFromToday(220);
    const betaMaturity = dayFromToday(400);
    const bonds = [
        {
            asset_id: ALPHA_ID,
            name: 'Alpha Bond',
            currency: 'EUR',
            interest_start_date: dayFromToday(-380),
            maturity_date: alphaMaturity,
            coupon_frequency: 'semiannual',
            coupon_type: 'fixed',
            past_known: true,
            amounts_missing: [],
            rate_periods: [],
            held: [{start: dayFromToday(-350), through: null, nominal: money(1000)}],
            payment_days: days(ALPHA_DAYS),
            redemption: {pay_date: alphaMaturity, amount_per_100: '100.0000', expected: money(1000), expected_report: money(1000), is_past: false},
        },
        {
            asset_id: BETA_ID,
            name: 'Beta Bond',
            currency: 'EUR',
            interest_start_date: dayFromToday(-310),
            maturity_date: betaMaturity,
            coupon_frequency: 'semiannual',
            coupon_type: 'floating',
            past_known: true,
            amounts_missing: [],
            rate_periods: [],
            held: [{start: dayFromToday(-200), through: null, nominal: money(1000)}],
            payment_days: days(BETA_DAYS),
            redemption: null,
        },
    ];

    // The bars: every month from the period's start to the last maturity, the empty ones too
    const periodFrom = dayFromToday(-365);
    const byMonth = new Map<string, {year: number; month: number; collected: number; expected: number; notRecorded: number; unknown: number; notRecordedUnknown: number}>();
    let [year, month] = periodFrom.split('-').map(Number);
    for (let key = periodFrom.slice(0, 7); key <= betaMaturity.slice(0, 7); key = `${year}-${String(month).padStart(2, '0')}`) {
        byMonth.set(key, {year, month, collected: 0, expected: 0, notRecorded: 0, unknown: 0, notRecordedUnknown: 0});
        [year, month] = month === 12 ? [year + 1, 1] : [year, month + 1];
    }
    for (const bond of bonds) {
        for (const entry of bond.payment_days) {
            if (entry.status === 'not_held') continue;
            const key = entry.pay_date.slice(0, 7);
            const total = byMonth.get(key);
            if (!total) continue;
            // A day not collected goes by its state: past is not recorded, today or later is expected
            const past = entry.status === 'not_recorded';
            if (entry.collected) total.collected += Number(entry.collected);
            else if (entry.expected) total[past ? 'notRecorded' : 'expected'] += Number(entry.expected);
            else total[past ? 'notRecordedUnknown' : 'unknown'] += 1;
        }
    }
    const months = [...byMonth.values()].map((total) => ({
        year: total.year,
        month: total.month,
        collected: money(total.collected),
        expected: money(total.expected),
        not_recorded: money(total.notRecorded),
        unknown: total.unknown,
        not_recorded_unknown: total.notRecordedUnknown,
        total: money(total.collected + total.notRecorded + total.expected),
        other_currencies_collected: money(0),
        other_currencies_expected: money(0),
        other_currencies_not_recorded: money(0),
    }));

    const section = {
        period_from: periodFrom,
        period_to: reference,
        today,
        currency: 'EUR',
        bonds,
        months,
        period_collected: {gross: money(40), net: money(34.8)},
        next_12_months: {expected: money(70), collected: money(0), unknown: 1},
        without_calendar: [{asset_id: WITHOUT_ID, name: 'Gamma Bond', missing: ['coupon_type', 'coupon_rate']}],
        unmatched_income: 0,
        missing_fx_pairs: [],
    };
    schemas.PortfolioCouponCalendar.parse(section);
    return section;
}

/** A section with no bond and none without a calendar: the page shows no card. */
export function emptyCouponSection() {
    const section = {...inventedCouponSection(), bonds: [], months: [], without_calendar: []};
    schemas.PortfolioCouponCalendar.parse(section);
    return section;
}

export interface ServeDashboardCouponsOptions extends InventedCouponOptions {
    /** `'empty'`: a section with no bond; `'absent'`: `coupon_calendar` is null. */
    section?: 'invented' | 'empty' | 'absent';
}

/**
 * Lets the Dashboard's report request reach the server and replaces `coupon_calendar` in the answer when the request asked for
 * it. Any other report request (contribution, candles) passes untouched.
 */
export async function serveDashboardCoupons(page: Page, options: ServeDashboardCouponsOptions = {}): Promise<void> {
    await page.route('**/api/v1/portfolio/report', async (route) => {
        const request = (route.request().postDataJSON() ?? {}) as {include_coupon_calendar?: boolean};
        if (request.include_coupon_calendar !== true) return route.fallback();
        const response = await route.fetch();
        const body = (await response.json()) as Record<string, unknown>;
        const kind = options.section ?? 'invented';
        body.coupon_calendar = kind === 'invented' ? inventedCouponSection(options) : kind === 'empty' ? emptyCouponSection() : null;
        return route.fulfill({response, json: body});
    });
}
