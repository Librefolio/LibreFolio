/**
 * couponMonthBars — the bars «per mese» as numbers (plan PF, PF-C6, PF-D37): the route's decimal strings become the numbers a
 * bar is drawn with, the window the bars open on, and the click on a month. Pure; invented figures.
 */
import {beforeEach, describe, expect, it} from 'vitest';
import {invented} from './portfolioCoupons.fixture';
import {barsWindow, monthBars, nextMonthPick} from './couponMonthBars';

describe('monthBars', () => {
    let bars: ReturnType<typeof monthBars>;
    beforeEach(() => {
        bars = monthBars(invented());
    });

    it('has one bar per month of the section, in its order', () => {
        expect(bars.map((bar) => bar.key)).toEqual(['2026-01', '2026-06', '2026-11', '2026-12', '2027-01', '2027-02', '2027-03', '2027-06']);
        expect(bars[0]).toMatchObject({year: 2026, month: 1});
    });

    it('turns the amounts into numbers', () => {
        const june = bars.find((bar) => bar.key === '2026-06')!;
        expect(june.collected).toBe(29);
        expect(june.expected).toBe(0);
        expect(bars.find((bar) => bar.key === '2026-12')!.expected).toBe(34.5);
    });

    it('carries the coupons still to be fixed', () => {
        expect(bars.find((bar) => bar.key === '2027-03')!.unknown).toBe(1);
        expect(bars.find((bar) => bar.key === '2026-12')!.unknown).toBe(0);
    });

    it('carries the part from other currencies, for the tooltip', () => {
        const june = bars.find((bar) => bar.key === '2026-06')!;
        expect(june.otherCollected).toBe(9);
        expect(bars.find((bar) => bar.key === '2026-12')!.otherExpected).toBe(14.5);
    });

    it('has no bar for a section with no month', () => {
        expect(monthBars({...invented(), months: []})).toEqual([]);
    });
});

describe('barsWindow', () => {
    let calendar: ReturnType<typeof invented>;
    let bars: ReturnType<typeof monthBars>;
    beforeEach(() => {
        calendar = invented();
        bars = monthBars(calendar);
    });

    it('opens on the month of «da» and closes on the month of «a» + 24 months, clamped to the last bar', () => {
        expect(barsWindow(bars, calendar)).toEqual({from: '2026-01', to: '2027-06'});
    });

    it('opens on the first bar when «da» is not set (whole history)', () => {
        expect(barsWindow(bars, {...calendar, period_from: null}).from).toBe('2026-01');
    });

    it('opens on the month of «da» even when it is not the first bar', () => {
        expect(barsWindow(bars, {...calendar, period_from: '2026-11-20'}).from).toBe('2026-11');
    });

    it('closes on «a» + 24 months when the bars go further', () => {
        const far = [...bars, ...monthBars({...calendar, months: [{...calendar.months![0], year: 2030, month: 5}]})];
        expect(barsWindow(far, calendar).to).toBe('2028-12');
    });
});

describe('nextMonthPick', () => {
    it('chooses a month when nothing is chosen', () => {
        expect(nextMonthPick(null, '2026-12')).toBe('2026-12');
    });

    it('moves the choice to another month', () => {
        expect(nextMonthPick('2026-11', '2026-12')).toBe('2026-12');
    });

    it('chooses nothing on a second click on the chosen month', () => {
        expect(nextMonthPick('2026-12', '2026-12')).toBeNull();
    });
});
