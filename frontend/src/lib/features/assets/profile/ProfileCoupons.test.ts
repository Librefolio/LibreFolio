// @vitest-environment jsdom
/**
 * ProfileCoupons — the «Cedole» card of a bond's profile (plan PF, PF-C4).
 *
 * Pinned:
 * - the card reads `queryCouponCalendars` for the page's period (`profileReadRange`: start `min` for «Tutti»), again on a new
 *   period or a new `refreshKey`, and an older answer that arrives late is dropped;
 * - it publishes `data-status` (loading, ready, missing, failed) and `data-busy`;
 * - without a calendar it says which voices are missing (`data-missing`, the voices joined by a comma) and offers «Modifica i
 *   dati» (`onedit`); with a calendar whose amounts lack a voice, one line says so with the same button;
 * - with a calendar whose past is not known (`past_known` false, PF-C7), one line says so: `data-from` is the day of the first
 *   stored price the list starts from, empty when it starts from none; one button in all, whichever of the two lines are there;
 * - with «a» six months ago (not today) a note says the days are counted from it: «next» is the first coupon after «a», it is
 *   «paid» (it has passed) and its days from «a» are positive; with «a» today there is no note.
 *
 * How it is tested: the real card, real table and real i18n; the route's call is a mock and the chart is stood in by a
 * recorder (`TimelineLanesChart` has its own spec). Invented figures; no translated text is asserted.
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';

const stand = vi.hoisted(() => ({
    query: vi.fn(),
    /** The timeline chart, stood in by an element: the card's wiring is what is under test. */
    chart: (anchor: ChildNode): void => {
        const element = document.createElement('div');
        element.setAttribute('data-testid', 'stand-in-timeline');
        anchor.before(element);
    },
}));
vi.mock('$lib/features/coupon-calendar/couponCalendarApi', () => ({queryCouponCalendars: stand.query}));
vi.mock('$lib/components/charts/TimelineLanesChart.svelte', () => ({default: stand.chart}));

import {cleanup, fireEvent, render, screen, setupI18n, waitFor} from '$test/component';
import type {CouponCalendarData, CouponOccurrence, CouponQueryResponse} from '$lib/features/coupon-calendar/couponCalendarApi';
import type {PagePeriod} from './profileTabState';
import ProfileCoupons from './ProfileCoupons.svelte';

const WAIT = {timeout: 2_000};
const ASSET = 7;

function occ(payDate: string, extra: Partial<CouponOccurrence> = {}): CouponOccurrence {
    return {pay_date: payDate, certainty: 'certain', kind: 'coupon', is_past: false, days_from_reference: 0, amount_per_100: '2.0000', annual_rate: '0.04', ...extra} as CouponOccurrence;
}

type CalendarExtra = Partial<CouponCalendarData> & {listed_from_first_price?: string | null};

function calendarOf(occurrences: CouponOccurrence[], nextPayment: string | null, extra: CalendarExtra = {}): CouponCalendarData {
    return {
        occurrences,
        next_payment: nextPayment,
        remaining: occurrences.length,
        past_known: true,
        listed_from_first_price: null,
        amounts_missing: [],
        rule: {maturity_date: '2028-06-30', coupon_frequency: 'semiannual', coupon_type: 'fixed', interest_start_date: '2025-01-01', day_count: null},
        ...extra,
    } as CouponCalendarData;
}

/** The semiannual bond of invented dates, counted from «a» = 2026-12-15 (today). */
const FROM_TODAY = calendarOf(
    [
        occ('2026-06-30', {period_start: '2026-01-01', period_end: '2026-06-30', is_past: true, days_from_reference: -168}),
        occ('2026-12-31', {period_start: '2026-07-01', period_end: '2026-12-31', days_from_reference: 16}),
        occ('2027-06-30', {period_start: '2027-01-01', period_end: '2027-06-30', days_from_reference: 197}),
    ],
    '2026-12-31',
);

/** The same bond counted from «a» = 2026-06-15, six months before today: the coupon of 2026-06-30 is «next» and already paid. */
const FROM_SIX_MONTHS_AGO = calendarOf(
    [
        occ('2025-12-31', {period_start: '2025-07-01', period_end: '2025-12-31', is_past: true, days_from_reference: -166}),
        occ('2026-06-30', {period_start: '2026-01-01', period_end: '2026-06-30', is_past: true, days_from_reference: 15}),
        occ('2026-12-31', {period_start: '2026-07-01', period_end: '2026-12-31', days_from_reference: 199}),
    ],
    '2026-06-30',
);

function answer(calendar: CouponCalendarData | null, reference: string, extra: Partial<CouponQueryResponse['items'][number]> = {}): CouponQueryResponse {
    return {today: '2026-12-15', reference, items: [{asset_id: ASSET, calendar, missing: [], error: null, ...extra}]} as CouponQueryResponse;
}

const TODAY_PERIOD: PagePeriod = {start: '2025-12-15', end: '2026-12-15', all: false};
const OLD_PERIOD: PagePeriod = {start: '2025-06-15', end: '2026-06-15', all: false};
const ALL_PERIOD: PagePeriod = {start: '2020-01-01', end: '2026-12-15', all: true};

const card = () => screen.getByTestId('asset-profile-coupons');
const rowId = (day: string) => `${ASSET}:${day}`;

beforeAll(async () => {
    await setupI18n();
});

beforeEach(() => {
    stand.query.mockReset();
    Element.prototype.scrollIntoView = vi.fn() as unknown as Element['scrollIntoView'];
});

afterEach(() => {
    cleanup();
});

describe('ProfileCoupons — what it reads', () => {
    it('asks the route for its asset and the page’s period', async () => {
        stand.query.mockResolvedValue(answer(FROM_TODAY, '2026-12-15'));
        render(ProfileCoupons, {assetId: ASSET, period: TODAY_PERIOD});
        await waitFor(() => expect(card()).toHaveAttribute('data-status', 'ready'), WAIT);

        expect(stand.query).toHaveBeenCalledWith([ASSET], {start: '2025-12-15', end: '2026-12-15'});
    });

    it('asks from `min` for «Tutti»', async () => {
        stand.query.mockResolvedValue(answer(FROM_TODAY, '2026-12-15'));
        render(ProfileCoupons, {assetId: ASSET, period: ALL_PERIOD});
        await waitFor(() => expect(card()).toHaveAttribute('data-status', 'ready'), WAIT);

        expect(stand.query).toHaveBeenCalledWith([ASSET], {start: 'min', end: '2026-12-15'});
    });

    it('reads again on a new refreshKey, and on a new period', async () => {
        stand.query.mockResolvedValue(answer(FROM_TODAY, '2026-12-15'));
        const view = render(ProfileCoupons, {assetId: ASSET, period: TODAY_PERIOD, refreshKey: 0});
        await waitFor(() => expect(stand.query).toHaveBeenCalledTimes(1), WAIT);

        await view.rerender({assetId: ASSET, period: TODAY_PERIOD, refreshKey: 1});
        await waitFor(() => expect(stand.query).toHaveBeenCalledTimes(2), WAIT);

        await view.rerender({assetId: ASSET, period: OLD_PERIOD, refreshKey: 1});
        await waitFor(() => expect(stand.query).toHaveBeenCalledTimes(3), WAIT);
        expect(stand.query).toHaveBeenLastCalledWith([ASSET], {start: '2025-06-15', end: '2026-06-15'});
    });

    it('is loading and busy until the answer comes, then ready and not busy', async () => {
        let resolve!: (value: CouponQueryResponse) => void;
        stand.query.mockReturnValue(new Promise<CouponQueryResponse>((done) => (resolve = done)));
        render(ProfileCoupons, {assetId: ASSET, period: TODAY_PERIOD});
        expect(card()).toHaveAttribute('data-status', 'loading');
        expect(card()).toHaveAttribute('data-busy', 'true');

        resolve(answer(FROM_TODAY, '2026-12-15'));

        await waitFor(() => expect(card()).toHaveAttribute('data-status', 'ready'), WAIT);
        expect(card()).toHaveAttribute('data-busy', 'false');
        expect(screen.getByTestId('coupon-calendar')).toBeInTheDocument();
    });

    it('is failed when the read fails, and says nothing of coupons', async () => {
        stand.query.mockRejectedValue(new Error('network down'));
        render(ProfileCoupons, {assetId: ASSET, period: TODAY_PERIOD});

        await waitFor(() => expect(card()).toHaveAttribute('data-status', 'failed'), WAIT);
        expect(card()).toHaveAttribute('data-busy', 'false');
        expect(screen.queryByTestId('coupon-calendar')).toBeNull();
    });

    it('drops an older answer that arrives after a newer one', async () => {
        const resolvers: Array<(value: CouponQueryResponse) => void> = [];
        stand.query.mockImplementation(() => new Promise<CouponQueryResponse>((done) => resolvers.push(done)));
        const view = render(ProfileCoupons, {assetId: ASSET, period: OLD_PERIOD});
        await waitFor(() => expect(resolvers).toHaveLength(1), WAIT);
        await view.rerender({assetId: ASSET, period: TODAY_PERIOD});
        await waitFor(() => expect(resolvers).toHaveLength(2), WAIT);

        // The new period answers first (next: 2026-12-31), the old one arrives late (next: 2026-06-30)
        resolvers[1](answer(FROM_TODAY, '2026-12-15'));
        await waitFor(() => expect(screen.getByTestId('coupon-calendar-next')).toHaveAttribute('data-day', '2026-12-31'), WAIT);
        resolvers[0](answer(FROM_SIX_MONTHS_AGO, '2026-06-15'));
        await Promise.resolve();
        await Promise.resolve();

        expect(screen.getByTestId('coupon-calendar-next')).toHaveAttribute('data-day', '2026-12-31');
        expect(card()).toHaveAttribute('data-status', 'ready');
        expect(screen.queryByTestId('asset-profile-coupons-ref-note')).toBeNull();
    });
});

describe('ProfileCoupons — without a calendar', () => {
    it('says which voice is missing and offers «Modifica i dati»', async () => {
        stand.query.mockResolvedValue(answer(null, '2026-12-15', {missing: ['coupon_frequency']}));
        const onedit = vi.fn();
        render(ProfileCoupons, {assetId: ASSET, period: TODAY_PERIOD, onedit});

        await waitFor(() => expect(card()).toHaveAttribute('data-status', 'missing'), WAIT);
        expect(card()).toHaveAttribute('data-busy', 'false');
        expect(screen.getByTestId('asset-profile-coupons-missing').getAttribute('data-missing')).toContain('coupon_frequency');
        expect(screen.queryByTestId('coupon-calendar')).toBeNull();

        await fireEvent.click(screen.getByTestId('asset-profile-coupons-edit'));
        expect(onedit).toHaveBeenCalledTimes(1);
    });

    it('joins several missing voices with a comma', async () => {
        stand.query.mockResolvedValue(answer(null, '2026-12-15', {missing: ['maturity_date', 'coupon_frequency']}));
        render(ProfileCoupons, {assetId: ASSET, period: TODAY_PERIOD, onedit: vi.fn()});

        await waitFor(() => expect(screen.getByTestId('asset-profile-coupons-missing')).toHaveAttribute('data-missing', 'maturity_date,coupon_frequency'), WAIT);
    });

    it('offers no button when the page cannot edit', async () => {
        stand.query.mockResolvedValue(answer(null, '2026-12-15', {missing: ['coupon_frequency']}));
        render(ProfileCoupons, {assetId: ASSET, period: TODAY_PERIOD});

        await waitFor(() => expect(card()).toHaveAttribute('data-status', 'missing'), WAIT);
        expect(screen.queryByTestId('asset-profile-coupons-edit')).toBeNull();
    });
});

describe('ProfileCoupons — a calendar whose amounts lack a voice', () => {
    it('shows the calendar, a line naming the voice, and the button', async () => {
        const onlyDates = calendarOf([occ('2026-12-31', {period_start: '2026-07-01', period_end: '2026-12-31', certainty: 'date_only', amount_per_100: null, annual_rate: null, days_from_reference: 16})], '2026-12-31', {amounts_missing: ['coupon_type']});
        stand.query.mockResolvedValue(answer(onlyDates, '2026-12-15'));
        const onedit = vi.fn();
        render(ProfileCoupons, {assetId: ASSET, period: TODAY_PERIOD, onedit});

        await waitFor(() => expect(card()).toHaveAttribute('data-status', 'ready'), WAIT);
        expect(screen.getByTestId('coupon-calendar')).toBeInTheDocument();
        expect(screen.getByTestId('asset-profile-coupons-amounts-missing')).toHaveAttribute('data-missing', 'coupon_type');
        expect(screen.queryByTestId('asset-profile-coupons-missing')).toBeNull();

        await fireEvent.click(screen.getByTestId('asset-profile-coupons-edit'));
        expect(onedit).toHaveBeenCalledTimes(1);
    });

    it('has no such line when the amounts are known', async () => {
        stand.query.mockResolvedValue(answer(FROM_TODAY, '2026-12-15'));
        render(ProfileCoupons, {assetId: ASSET, period: TODAY_PERIOD, onedit: vi.fn()});

        await waitFor(() => expect(card()).toHaveAttribute('data-status', 'ready'), WAIT);
        expect(screen.queryByTestId('asset-profile-coupons-amounts-missing')).toBeNull();
        expect(screen.queryByTestId('asset-profile-coupons-edit')).toBeNull();
    });
});

describe('ProfileCoupons — a calendar whose past is not known', () => {
    /** The bond of `FROM_TODAY` without its interest start date, listed from `from` (the first stored price, or none). */
    function pastUnknown(from: string | null, extra: CalendarExtra = {}): CouponCalendarData {
        return {
            ...FROM_TODAY,
            past_known: false,
            listed_from_first_price: from,
            rule: {maturity_date: '2028-06-30', coupon_frequency: 'semiannual', coupon_type: 'fixed', interest_start_date: null, day_count: null},
            ...extra,
        } as CouponCalendarData;
    }

    async function shown(calendar: CouponCalendarData, onedit?: () => void): Promise<void> {
        stand.query.mockResolvedValue(answer(calendar, '2026-12-15'));
        render(ProfileCoupons, {assetId: ASSET, period: TODAY_PERIOD, onedit});
        await waitFor(() => expect(card()).toHaveAttribute('data-status', 'ready'), WAIT);
        expect(screen.getByTestId('coupon-calendar')).toBeInTheDocument();
    }

    it('says from which day the coupons are listed, and offers «Modifica i dati»', async () => {
        const onedit = vi.fn();
        await shown(pastUnknown('2022-06-10'), onedit);

        expect(screen.getByTestId('asset-profile-coupons-past-unknown')).toHaveAttribute('data-from', '2022-06-10');
        expect(screen.queryByTestId('asset-profile-coupons-amounts-missing')).toBeNull();
        await fireEvent.click(screen.getByTestId('asset-profile-coupons-edit'));
        expect(onedit).toHaveBeenCalledTimes(1);
    });

    it('says it with an empty day when the list starts from no price', async () => {
        await shown(pastUnknown(null), vi.fn());

        expect(screen.getByTestId('asset-profile-coupons-past-unknown')).toHaveAttribute('data-from', '');
        expect(screen.getAllByTestId('asset-profile-coupons-edit')).toHaveLength(1);
    });

    it('shows both lines and one button when the amounts lack a voice too', async () => {
        const onedit = vi.fn();
        await shown(pastUnknown('2022-06-10', {amounts_missing: ['coupon_rate']}), onedit);

        expect(screen.getByTestId('asset-profile-coupons-past-unknown')).toHaveAttribute('data-from', '2022-06-10');
        expect(screen.getByTestId('asset-profile-coupons-amounts-missing')).toHaveAttribute('data-missing', 'coupon_rate');
        const buttons = screen.getAllByTestId('asset-profile-coupons-edit');
        expect(buttons).toHaveLength(1);
        await fireEvent.click(buttons[0]);
        expect(onedit).toHaveBeenCalledTimes(1);
    });

    it('has the line and no button when the page cannot edit', async () => {
        await shown(pastUnknown('2022-06-10'));

        expect(screen.getByTestId('asset-profile-coupons-past-unknown')).toBeInTheDocument();
        expect(screen.queryByTestId('asset-profile-coupons-edit')).toBeNull();
    });

    it('has no such line, and no button, when the past is known', async () => {
        await shown(FROM_TODAY, vi.fn());

        expect(screen.queryByTestId('asset-profile-coupons-past-unknown')).toBeNull();
        expect(screen.queryByTestId('asset-profile-coupons-edit')).toBeNull();
    });
});

describe('ProfileCoupons — «a» is not today', () => {
    it('says the days are counted from «a»; «next» is the first coupon after «a», with positive days', async () => {
        stand.query.mockResolvedValue(answer(FROM_SIX_MONTHS_AGO, '2026-06-15'));
        render(ProfileCoupons, {assetId: ASSET, period: OLD_PERIOD});

        await waitFor(() => expect(card()).toHaveAttribute('data-status', 'ready'), WAIT);
        expect(screen.getByTestId('asset-profile-coupons-ref-note')).toBeInTheDocument();

        const next = rowId('2026-06-30');
        expect(screen.getByTestId('coupon-calendar-next')).toHaveAttribute('data-day', '2026-06-30');
        expect(screen.getByTestId('coupon-calendar-next-days')).toHaveAttribute('data-days', '15');
        expect(screen.getByTestId(`coupon-calendar-next-pill-${next}`)).toBeInTheDocument();
        expect(screen.getByTestId(`coupon-calendar-days-${next}`)).toHaveAttribute('data-days', '15');
    });

    it('the table starts at «da»: a coupon before it is not listed', async () => {
        stand.query.mockResolvedValue(answer(FROM_SIX_MONTHS_AGO, '2026-06-15'));
        render(ProfileCoupons, {assetId: ASSET, period: {start: '2026-06-01', end: '2026-06-15', all: false}});

        await waitFor(() => expect(card()).toHaveAttribute('data-status', 'ready'), WAIT);
        await waitFor(() => expect(document.querySelector(`tr[data-row-id="${rowId('2026-06-30')}"]`)).not.toBeNull(), WAIT);
        expect(document.querySelector(`tr[data-row-id="${rowId('2025-12-31')}"]`)).toBeNull();
    });

    it('has no such note when «a» is today', async () => {
        stand.query.mockResolvedValue(answer(FROM_TODAY, '2026-12-15'));
        render(ProfileCoupons, {assetId: ASSET, period: TODAY_PERIOD});

        await waitFor(() => expect(card()).toHaveAttribute('data-status', 'ready'), WAIT);
        expect(screen.queryByTestId('asset-profile-coupons-ref-note')).toBeNull();
    });
});
