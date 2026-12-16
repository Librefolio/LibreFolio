/**
 * Assets, the «Cedole» card of a bond's profile (PF-C4, plan PF) — a coupon calendar served over the real read.
 *
 * ## Why it is served
 *
 * The seeded bonds hold no coupon voices, and writing some would move what the Dashboard and other suites read of them.
 * {@link serveGalleryCoupons} answers `POST /assets/coupons/query` with an invented calendar for the asked bond: a
 * semiannual fixed 4 % (`fixed`), or a floating one whose rate is known up to the next coupon and «to be fixed» after it,
 * with a loyalty bonus at maturity (`floating`).
 *
 * Invented figures. Days are counted from today, so the page's period («1 anno» and wider) always holds some paid coupons
 * and the next one is about forty days ahead. «a» is the end of the asked period, as the route reads it.
 */
import type {Page} from '@playwright/test';
import {schemas} from '../../src/lib/api/generated';

export type GalleryCouponKind = 'fixed' | 'floating';

const DAY_MS = 86_400_000;

function iso(day: Date): string {
    return `${day.getFullYear()}-${String(day.getMonth() + 1).padStart(2, '0')}-${String(day.getDate()).padStart(2, '0')}`;
}

function dayNumber(text: string): number {
    const [year, month, day] = text.split('-').map(Number);
    return Math.round(Date.UTC(year, month - 1, day) / DAY_MS);
}

function plusMonths(day: Date, months: number): Date {
    return new Date(day.getFullYear(), day.getMonth() + months, day.getDate());
}

function plusDays(text: string, days: number): string {
    const [year, month, day] = text.split('-').map(Number);
    return iso(new Date(year, month - 1, day + days));
}

/** The floating rates, from the first coupon: known up to the next one, `null` after it. */
const FLOATING_RATES = ['0.031', '0.033', '0.034', '0.036', '0.038'];

function calendar(kind: GalleryCouponKind, today: string, reference: string) {
    const now = new Date();
    const anchor = new Date(now.getFullYear(), now.getMonth(), now.getDate() + 40);
    const pays = Array.from({length: 11}, (_, index) => iso(plusMonths(anchor, 6 * (index - 4))));
    const interestStart = iso(plusMonths(anchor, -30));
    const maturity = pays[pays.length - 1];
    const daysFrom = (day: string) => dayNumber(day) - dayNumber(reference);
    const next = pays.find((day) => day >= reference) ?? null;
    const occurrences: Record<string, unknown>[] = pays.map((pay, index) => {
        const rate = kind === 'fixed' ? '0.04' : (FLOATING_RATES[index] ?? null);
        const known = rate !== null;
        return {
            pay_date: pay,
            period_start: index === 0 ? interestStart : plusDays(pays[index - 1], 1),
            period_end: pay,
            amount_per_100: known ? (Number(rate) * 50).toFixed(4) : null,
            annual_rate: rate,
            certainty: known ? 'certain' : 'date_only',
            kind: 'coupon',
            is_past: pay < today,
            days_from_reference: daysFrom(pay),
        };
    });
    if (kind === 'floating') occurrences.push({pay_date: maturity, amount_per_100: '0.8000', certainty: 'certain', kind: 'loyalty_bonus', is_past: false, days_from_reference: daysFrom(maturity)});
    occurrences.push({pay_date: maturity, amount_per_100: '100.0000', certainty: 'certain', kind: 'redemption', is_past: false, days_from_reference: daysFrom(maturity)});
    return {
        occurrences,
        next_payment: next,
        remaining: pays.filter((day) => day >= today).length,
        past_known: true,
        amounts_missing: [],
        rule: {maturity_date: maturity, coupon_frequency: 'semiannual', coupon_type: kind === 'fixed' ? 'fixed' : 'floating', interest_start_date: interestStart, day_count: 'act_act_icma'},
    };
}

/** Answers the coupon read of the page with an invented calendar of `kind`, for whatever bond it asks. */
export async function serveGalleryCoupons(page: Page, kind: GalleryCouponKind): Promise<void> {
    await page.route('**/api/v1/assets/coupons/query', async (route) => {
        const request = (route.request().postDataJSON() ?? {}) as {asset_ids?: number[]; date_range?: {end?: string}};
        const today = iso(new Date());
        const reference = request.date_range?.end ?? today;
        const body = {today, reference, items: (request.asset_ids ?? []).map((assetId) => ({asset_id: assetId, calendar: calendar(kind, today, reference), missing: [], error: null}))};
        // Checked against the API's own schema: a field the answer lacks fails here, not as a card that «failed»
        schemas.FACouponQueryResponse.parse(body);
        return route.fulfill({status: 200, contentType: 'application/json', body: JSON.stringify(body)});
    });
}
