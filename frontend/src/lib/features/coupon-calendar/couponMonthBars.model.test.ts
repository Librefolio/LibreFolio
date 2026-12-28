/**
 * couponMonthBars — the bars «per mese» as numbers (plan PF, PF-C6, PF-D37): the route's decimal strings become the numbers a
 * bar is drawn with, the window the bars open on (the period's, cut to the months that stay readable at the chart's width,
 * starting on last month or on the period’s first), and the click on a month. Pure; invented figures.
 */
import {beforeEach, describe, expect, it} from 'vitest';
import {invented} from './portfolioCoupons.fixture';
import {barsWindow, isLabelledMonth, monthLabelStep, MONTH_LABEL_PX, MIN_MONTHS, MONTH_SLOT_PX, monthBars, monthsThatFit, nextMonthPick, OPENING_ANCHOR, openingWindow, PLOT_MARGIN_PX} from './couponMonthBars';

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

    it('draws the coupons not recorded with the expected ones, as before the route told them apart', () => {
        expect(bars.find((bar) => bar.key === '2026-11')!.expected, 'Alpha’s past coupon keeps its bar').toBe(20);

        const calendar = invented();
        const split = {...calendar.months![0], expected: '10.00', not_recorded: '20.50', unknown: 1, not_recorded_unknown: 2, other_currencies_expected: '3.00', other_currencies_not_recorded: '4.25'};
        const [bar] = monthBars({...calendar, months: [split]});
        expect(bar).toMatchObject({expected: 30.5, unknown: 3, otherExpected: 7.25, collected: 0, otherCollected: 0});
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

/** The width at which exactly `months` months are readable. */
const widthFor = (months: number) => PLOT_MARGIN_PX + months * MONTH_SLOT_PX;

describe('monthsThatFit', () => {
    it('counts the month slots left by the value axis and the margins', () => {
        expect(monthsThatFit(widthFor(10))).toBe(10);
        expect(monthsThatFit(widthFor(10) - 1)).toBe(9);
    });

    it('never goes under the minimum, however narrow the chart', () => {
        expect(monthsThatFit(10)).toBe(MIN_MONTHS);
    });

    it('cuts nothing while the width is not measured', () => {
        expect(monthsThatFit(0)).toBe(Number.POSITIVE_INFINITY);
    });
});

describe('openingWindow', () => {
    // Eight bars: 2026-01, -06, -11, -12, 2027-01, -02, -03, -06 (indices 0 to 7); «a» is 2026-12-15.
    const bars = monthBars(invented());
    const all = {from: '2026-01', to: '2027-06'};
    const reference = '2026-12-15';

    it('starts on last month when not every month fits', () => {
        expect(OPENING_ANCHOR).toBe('reference');
        expect(openingWindow(bars, all, widthFor(4), reference)).toEqual({first: 2, last: 5});
    });

    it('shows the whole period when every month of it fits, whatever the anchor', () => {
        expect(openingWindow(bars, all, widthFor(8), reference)).toEqual({first: 0, last: 7});
        expect(openingWindow(bars, all, widthFor(30), reference, 'period')).toEqual({first: 0, last: 7});
        expect(openingWindow(bars, {from: '2026-01', to: '2026-12'}, widthFor(4), reference)).toEqual({first: 0, last: 3});
    });

    it('shows the whole opening window while the width is not measured', () => {
        expect(openingWindow(bars, all, 0, reference)).toEqual({first: 0, last: 7});
        expect(openingWindow(bars, {from: '2026-11', to: '2027-02'}, 0, reference)).toEqual({first: 2, last: 5});
    });

    it('shows only the months that fit, from the month of «da» (anchor «period»)', () => {
        expect(openingWindow(bars, all, widthFor(4), reference, 'period')).toEqual({first: 0, last: 3});
        expect(openingWindow(bars, {from: '2026-11', to: '2027-06'}, widthFor(3), reference, 'period')).toEqual({first: 2, last: 4});
    });

    it('never shows more months than the opening window holds, however wide the chart', () => {
        expect(openingWindow(bars, {from: '2026-11', to: '2027-02'}, widthFor(30), reference, 'period')).toEqual({first: 2, last: 5});
    });

    it('starts on the month before «a» with the anchor «reference»', () => {
        expect(openingWindow(bars, all, widthFor(4), reference, 'reference')).toEqual({first: 2, last: 5});
    });

    it('moves back to fill the window when the start is too close to the last bar', () => {
        // The month before «a» (2027-05) holds no bar: the next one is the last, and three more are taken before it
        expect(openingWindow(bars, all, widthFor(4), '2027-06-15', 'reference')).toEqual({first: 4, last: 7});
    });

    it('never opens past the end of the period’s window, however wide the chart', () => {
        // Six months fit, the window ends on 2027-02 (index 5): from 2026-11 it would reach 2027-06, so it moves back to 0
        expect(openingWindow(bars, {from: '2026-01', to: '2027-02'}, widthFor(4), '2027-02-15', 'reference')).toEqual({first: 2, last: 5});
    });

    it('cuts a long calendar to a phone’s width', () => {
        const base = bars[0];
        const long = Array.from({length: 36}, (_, index) => {
            const year = 2026 + Math.floor(index / 12);
            const month = (index % 12) + 1;
            return {...base, key: `${year}-${String(month).padStart(2, '0')}`, year, month};
        });
        const shown = openingWindow(long, {from: '2026-01', to: '2028-12'}, 375, reference);
        // Last month before «a» (2026-11) is the eleventh of the 36
        expect(shown.first).toBe(10);
        expect(shown.last - shown.first + 1).toBe(monthsThatFit(375));
        expect(monthsThatFit(375)).toBeLessThan(long.length);
    });

    it('has a harmless window for no bar at all', () => {
        expect(openingWindow([], all, widthFor(4), reference)).toEqual({first: 0, last: 0});
    });
});

describe('the axis labels of the months', () => {
    it('writes every month when a month is as wide as its label, fewer as it narrows', () => {
        expect(monthLabelStep(MONTH_LABEL_PX)).toBe(1);
        expect(monthLabelStep(MONTH_SLOT_PX)).toBe(2);
        expect(monthLabelStep(15)).toBe(3);
        expect(monthLabelStep(1)).toBe(12);
    });

    it('always writes January, whatever the step: the year is on it', () => {
        for (const step of [1, 2, 3, 4, 6, 12]) expect(isLabelledMonth('2027-01', step)).toBe(true);
        expect(isLabelledMonth('2027-02', 2)).toBe(false);
        expect(isLabelledMonth('2027-03', 2)).toBe(true);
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
