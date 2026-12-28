// @vitest-environment jsdom
/**
 * CouponHeader — the two boxes above the holder's coupon calendar (plan PF, GR-7b): what was collected in the period and is
 * expected in the next 12 months, with one bar for both, and the next coupon.
 *
 * Pinned (through test ids and `data-*`; a text only against its own message of the catalogue):
 * - the bar has a piece for each figure above zero, and what of the expected is already collected stands inside its piece,
 *   never beside it (PF-D64 c); with every figure at zero there is no bar;
 * - the pills count what is not recorded in the period, the rows the table shows as such (`inPeriod`), and what is still to
 *   be fixed, and are there only for something to count;
 * - the next coupon says its own amount, or in words that it has none yet, and how many other bonds pay on that day (GR-D21);
 * - who cannot see the bar hears the same figures, in its accessible name;
 * - privacy: no amount is written anywhere, the accessible name included; the counts are no amount and stay.
 */
import {afterEach, beforeAll, describe, expect, it} from 'vitest';
import {get} from 'svelte/store';
import {_} from '$lib/i18n';
import {cleanup, render, screen, setupI18n, waitFor} from '$test/component';
import {setPrivacyEnabled} from '$lib/stores/app/privacyStore.svelte';
import {PRIVACY_PLACEHOLDER} from '$lib/utils/privacy/maskable';
import {ALPHA, BETA, day, invented, seenFrom} from './portfolioCoupons.fixture';
import {mineRows, type PortfolioCouponCalendar, type PortfolioCouponPaymentDay} from './portfolioCoupons';
import CouponHeader from './CouponHeader.svelte';

const WAIT = {timeout: 2_000};

/** GR-D31: what an expected coupon wears in the HTML, 28 % of its colour on the card, as `expectedBackground` writes it (`expectedTint.test.ts`). */
const EXPECTED_BACKGROUND = 'color-mix(in oklab, var(--lf-cat-stock) 28%, var(--lf-surface-card))';

function mount(calendar: PortfolioCouponCalendar) {
    return render(CouponHeader, {calendar, rows: mineRows(calendar)});
}

const byId = (name: string) => screen.getByTestId(`portfolio-coupons-${name}`);
const maybe = (name: string) => screen.queryByTestId(`portfolio-coupons-${name}`);
const digitsOf = (text: string | null) => (text ?? '').replace(/\D/g, '');

/** A message in the language of the test; a key the catalogue lacks is a failure, not a text. */
function message(key: string, values?: Record<string, number>): string {
    const text = get(_)(key, values ? {values} : undefined);
    expect(text, 'not in the catalogue').not.toContain('couponCalendar.');
    return text;
}

type Figures = {gross?: string; expected?: string; already?: string; unknown?: number};

/** The invented section with these figures in its header: 297 collected; 120 expected, 30 of them already collected; one to be fixed. */
function withFigures({gross = '297.00', expected = '120.00', already = '30.00', unknown = 1}: Figures = {}): PortfolioCouponCalendar {
    return {...invented(), period_collected: {gross, net: gross}, next_12_months: {expected, collected: already, unknown}};
}

/** `calendar` where the next day of a bond is `next`, in place of the day it had on that date, and of no other. */
function withNext(calendar: PortfolioCouponCalendar, assetId: number, next: Partial<PortfolioCouponPaymentDay> & {pay_date: string}): PortfolioCouponCalendar {
    return {
        ...calendar,
        bonds: calendar.bonds!.map((bond) => {
            if (bond.asset_id !== assetId) return bond;
            const others = bond.payment_days!.filter((entry) => entry.pay_date !== next.pay_date).map((entry) => ({...entry, is_next: false}));
            return {...bond, payment_days: [...others, day({...next, is_next: true})].sort((a, b) => (a.pay_date < b.pay_date ? -1 : 1))};
        }),
    };
}

/** `calendar` where no bond has a next day. */
function withoutNext(calendar: PortfolioCouponCalendar): PortfolioCouponCalendar {
    return {...calendar, bonds: calendar.bonds!.map((bond) => ({...bond, payment_days: bond.payment_days!.map((entry) => ({...entry, is_next: false}))}))};
}

/** `calendar` where every past day with no income is collected: nothing is left not recorded. */
function allRecorded(calendar: PortfolioCouponCalendar): PortfolioCouponCalendar {
    return {...calendar, bonds: calendar.bonds!.map((bond) => ({...bond, payment_days: bond.payment_days!.map((entry) => (entry.status === 'not_recorded' ? {...entry, status: 'collected' as const, collected: '20.00'} : entry))}))};
}

beforeAll(async () => {
    await setupI18n();
});

afterEach(() => {
    cleanup();
    setPrivacyEnabled(false);
});

describe('CouponHeader — the bar', () => {
    const PIECES = ['collected', 'expected', 'already', 'unknown'];
    const drawn = () => PIECES.filter((piece) => maybe(`bar-${piece}`) !== null);

    it('has a piece for each figure, what is already collected inside the expected one', () => {
        mount(withFigures());
        expect(byId('bar')).toHaveAttribute('role', 'img');
        expect(drawn()).toEqual(PIECES);
        for (const piece of ['collected', 'expected', 'unknown']) expect(byId('bar'), piece).toContainElement(byId(`bar-${piece}`));
        expect(byId('bar-expected')).toContainElement(byId('bar-already'));
        expect(byId('bar-already')).toHaveAttribute('data-share', '0.250');
    });

    it('never fills more than the expected piece', () => {
        mount(withFigures({already: '150.00'}));
        expect(byId('bar-already')).toHaveAttribute('data-share', '1.000');
    });

    for (const [name, figures, pieces] of [
        ['nothing collected in the period', {gross: '0.00'}, ['expected', 'already', 'unknown']],
        ['nothing of the expected collected yet', {already: '0.00'}, ['collected', 'expected', 'unknown']],
        ['nothing expected', {expected: '0.00', already: '0.00'}, ['collected', 'unknown']],
        ['nothing to be fixed', {unknown: 0}, ['collected', 'expected', 'already']],
    ] as const) {
        it(`has no piece for a figure at zero: ${name}`, () => {
            mount(withFigures(figures));
            expect(drawn()).toEqual(pieces);
        });
    }

    it('is not there when every figure is zero; the figures are', () => {
        mount(withFigures({gross: '0.00', expected: '0.00', already: '0.00', unknown: 0}));
        expect(byId('collected')).toBeInTheDocument();
        expect(byId('next12')).toHaveAttribute('data-unknown', '0');
        expect(maybe('bar')).toBeNull();
        expect(drawn()).toEqual([]);
    });
});

describe('CouponHeader — the bar’s accessible name', () => {
    const label = () => byId('bar').getAttribute('aria-label') ?? '';
    /** The amounts a text writes, each as its digits: «7,345.65 EUR, 2 not recorded» → ['734565']. */
    const amountsIn = (text: string) => (text.match(/\d[\d.,\u00a0\u202f]*[.,]\d{2}(?!\d)/g) ?? []).map(digitsOf);
    const FIGURES = {gross: '7345.65', expected: '8123.40', already: '6543.21', unknown: 3};

    it('says collected, expected and already collected, then the counts', () => {
        mount(withFigures(FIGURES));
        expect(amountsIn(label())).toEqual(['734565', '812340', '654321']);
        const counts = [message('couponCalendar.mine.notRecordedCount', {count: 1}), message('couponCalendar.mine.toBeFixedCount', {count: 3})];
        const places = ['6,543.21', ...counts].map((text) => label().indexOf(text));
        expect(places, label()).not.toContain(-1);
        expect(places).toEqual([...places].sort((a, b) => a - b));
    });

    it('leaves out what is at zero', () => {
        mount(allRecorded(withFigures({...FIGURES, already: '0.00', unknown: 0})));
        expect(amountsIn(label())).toEqual(['734565', '812340']);
        expect(label()).not.toContain(message('couponCalendar.mine.toBeFixedCount', {count: 0}));
        expect(label()).not.toContain(message('couponCalendar.mine.notRecordedCount', {count: 0}));
    });

    it('says no amount while privacy is on, and still counts', async () => {
        mount(withFigures(FIGURES));
        expect(amountsIn(label()), 'precondition').toHaveLength(3);

        setPrivacyEnabled(true);

        await waitFor(() => expect(amountsIn(label())).toEqual([]), WAIT);
        for (const figure of ['7345', '8123', '6543']) expect(digitsOf(label())).not.toContain(figure);
        expect(label()).toContain(message('couponCalendar.mine.toBeFixedCount', {count: 3}));
        expect(label()).toContain(message('couponCalendar.mine.notRecordedCount', {count: 1}));
    });
});

describe('CouponHeader — the pills', () => {
    it('counts the coupons not recorded and those to be fixed', () => {
        mount(withFigures({unknown: 3}));
        expect(byId('not-recorded')).toHaveAttribute('data-count', '1');
        expect(byId('not-recorded')).toHaveTextContent(message('couponCalendar.mine.notRecordedCount', {count: 1}));
        expect(byId('to-be-fixed')).toHaveAttribute('data-count', '3');
        expect(byId('to-be-fixed')).toHaveTextContent(message('couponCalendar.mine.toBeFixedCount', {count: 3}));
    });

    it('has no pill with nothing to count', () => {
        mount(allRecorded(withFigures({unknown: 0})));
        expect(byId('bar'), 'the header is drawn').toBeInTheDocument();
        expect(maybe('not-recorded')).toBeNull();
        expect(maybe('to-be-fixed')).toBeNull();
    });

    // Alpha's day without an income is 2026-11-28, before today whatever «a» is
    it.each([
        {name: 'the day before it', to: '2026-11-27', count: null},
        {name: 'that same day', to: '2026-11-28', count: '1'},
        {name: 'the day after it', to: '2026-11-29', count: '1'},
    ])('counts as not recorded only the days up to «a», the period it speaks of: «a» is $name', ({to, count}) => {
        mount(seenFrom(withFigures(), to));
        expect(byId('to-be-fixed')).toHaveAttribute('data-count', '1');
        if (count === null) expect(maybe('not-recorded')).toBeNull();
        else expect(byId('not-recorded')).toHaveAttribute('data-count', count);
    });

    it('asks the rows whether they are in the period, as the table does: by their days, not by a rule of its own on the dates', () => {
        // Rows the route never writes, on purpose: their dates say one thing and their days the other
        const calendar = withFigures();
        const rows = mineRows(calendar).map((row) => ({...row, daysFromReference: 1}));
        expect(
            rows.some((row) => row.state === 'notRecorded' && row.payDate <= calendar.period_to),
            'precondition: a day not recorded, by its date in the period',
        ).toBe(true);
        render(CouponHeader, {calendar, rows});
        expect(byId('to-be-fixed')).toBeInTheDocument();
        expect(maybe('not-recorded')).toBeNull();
    });
});

describe('CouponHeader — the next coupon', () => {
    it('names its day and its bond, with its own amount', () => {
        mount(withNext(withFigures(), BETA, {pay_date: '2026-12-20', expected: '5432.10'}));
        expect(byId('next')).toHaveAttribute('data-day', '2026-12-20');
        expect(byId('next')).toHaveAttribute('data-asset', String(BETA));
        expect(byId('next')).toHaveTextContent('Beta Bond');
        expect(byId('next-amount')).toHaveAttribute('data-amount', 'known');
        expect(digitsOf(byId('next-amount').textContent)).toBe('543210');
        expect(maybe('next-others'), 'nobody else pays on that day').toBeNull();
    });

    it('takes the earliest when each bond has its own next day', () => {
        mount(withNext(withFigures(), ALPHA, {pay_date: '2026-12-28'}));
        expect(byId('next')).toHaveAttribute('data-day', '2026-12-20');
        expect(byId('next')).toHaveAttribute('data-asset', String(BETA));
        expect(byId('next-amount')).toHaveAttribute('data-amount', 'known');
        expect(maybe('next-others')).toBeNull();
    });

    it('says how many other bonds pay on the same day, and only its own amount', () => {
        const calendar = withNext(withNext(withFigures(), BETA, {pay_date: '2026-12-20', expected: '16.00'}), ALPHA, {pay_date: '2026-12-20', expected: '31.50'});
        mount(calendar);
        expect(byId('next')).toHaveAttribute('data-asset', String(ALPHA));
        expect(digitsOf(byId('next-amount').textContent)).toBe('3150');
        expect(byId('next-others')).toHaveAttribute('data-count', '1');
        expect(byId('next-others')).toHaveTextContent(message('couponCalendar.mine.moreBonds', {count: 1}));
    });

    it('says that its amount is still to be fixed', () => {
        mount(withNext(withFigures(), BETA, {pay_date: '2026-12-20', certainty: 'date_only', expected: null, parts: []}));
        expect(byId('next-amount')).toHaveAttribute('data-amount', 'toBeFixed');
        expect(byId('next-amount')).toHaveTextContent(message('couponCalendar.toBeFixed'));
        expect(byId('next-amount').textContent, 'no figure').not.toMatch(/\d/);
    });

    it('says that the amount of a day gone by is not known', () => {
        const calendar = withNext(withoutNext({...withFigures(), period_to: '2026-11-20'}), ALPHA, {pay_date: '2026-11-28', status: 'not_recorded', certainty: 'date_only', expected: null, parts: []});
        mount(calendar);
        expect(byId('next')).toHaveAttribute('data-day', '2026-11-28');
        expect(byId('next-amount')).toHaveAttribute('data-amount', 'notKnown');
        expect(byId('next-amount')).toHaveTextContent(message('couponCalendar.mine.amountNotKnown'));
        expect(byId('next-amount').textContent, 'no figure').not.toMatch(/\d/);
    });

    it('has no box when no coupon is to come', () => {
        mount(withoutNext(withFigures()));
        expect(byId('bar')).toBeInTheDocument();
        expect(maybe('next')).toBeNull();
    });
});

describe('CouponHeader — privacy', () => {
    it('masks every amount, on a header already drawn too, and shows them again', async () => {
        mount(withNext(withFigures({gross: '7345.65', expected: '8123.40', already: '6543.21'}), BETA, {pay_date: '2026-12-20', expected: '5432.10'}));
        const text = () => digitsOf(['collected', 'next12', 'next-amount'].map((name) => byId(name).textContent).join(' | '));
        const FIGURES = ['7345', '8123', '6543', '5432'];
        await waitFor(() => expect(FIGURES.filter((figure) => text().includes(figure))).toEqual(FIGURES), WAIT);

        setPrivacyEnabled(true);

        await waitFor(() => expect(FIGURES.filter((figure) => text().includes(figure))).toEqual([]), WAIT);
        for (const name of ['collected', 'next12', 'next-amount']) expect(byId(name), name).toHaveTextContent(PRIVACY_PLACEHOLDER);
        expect(byId('next-amount'), 'known, only hidden').toHaveAttribute('data-amount', 'known');

        setPrivacyEnabled(false);

        await waitFor(() => expect(FIGURES.filter((figure) => text().includes(figure))).toEqual(FIGURES), WAIT);
    });
});

describe('GR-D31 — the tint of what is expected, in the header', () => {
    it('is the drawing’s own on the bar’s expected piece', () => {
        mount(withFigures());
        expect(byId('bar-expected').style.background).toBe(EXPECTED_BACKGROUND);
    });

    it('is not the pill’s: what is to be fixed keeps its soft role, whose text can be read on it', () => {
        mount(withFigures());
        // The role is the subject here, and a pill says it by its utility alone
        expect(byId('to-be-fixed')).toHaveClass('bg-lf-cat-stock-soft', 'text-lf-cat-stock-on-soft');
        expect(byId('to-be-fixed').style.background).toBe('');
        expect(byId('bar-expected')).not.toHaveClass('bg-lf-cat-stock-soft');
    });
});
