/**
 * couponMonthBars — the bars «per mese» as numbers (plan PF, PF-C6, PF-D37): the route's decimal strings become the numbers a
 * bar is drawn with, the window the bars open on (the period's, cut to the months that stay readable at the chart's width,
 * starting on last month or on the period’s first), and the click on a month. Pure; invented figures.
 *
 * How a month is drawn (GR-7b): each field of the route is read alone, no sum (GR-D19); the pieces from the axis up, what is
 * too thin to hold its symbol wears it above (`monthStack`); which months have their total written, from the tallest column
 * down (`chosenTotals`, GR-D30), and how it is written (`monthTotalText`); a value axis high enough for all of it (`axisTop`).
 */
import {afterEach, beforeEach, describe, expect, it, vi} from 'vitest';

// The currency catalogue is loaded from the server: here two currencies, one with no symbol of its own.
vi.mock('$lib/stores/reference/currencyStore', async (original) => ({
    ...(await original<Record<string, unknown>>()),
    getCurrencyInfo: (code: string) => ({code, name: code, symbol: code === 'EUR' ? '€' : code, flag_emoji: '🏳️', country_codes: [], country_names: []}),
}));

import {setPrivacyEnabled} from '$lib/stores/app/privacyStore.svelte';
import {uiLocale} from '$lib/stores/app/uiLocale';
import {invented} from './portfolioCoupons.fixture';
import {axisTop, barsWindow, chosenTotals, isLabelledMonth, monthLabelStep, MONTH_LABEL_PX, MIN_MONTHS, MONTH_SLOT_PX, monthBars, monthsThatFit, monthStack, monthTotalText, nextMonthPick, OPENING_ANCHOR, openingWindow, PLOT_MARGIN_PX, type MonthBar} from './couponMonthBars';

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

    it('reads each field alone: the total is the route’s own, never a sum made here', () => {
        const calendar = invented();
        const split = {
            ...calendar.months![0],
            collected: '7.00',
            expected: '10.00',
            unknown: 1,
            not_recorded: '20.50',
            not_recorded_unknown: 2,
            // Not the sum of the three amounts (37.50): a frontend that adds them is found here
            total: '99.75',
            other_currencies_collected: '1.50',
            other_currencies_expected: '3.00',
            other_currencies_not_recorded: '4.25',
        };
        expect(monthBars({...calendar, months: [split]})).toEqual([{key: '2026-01', year: 2026, month: 1, collected: 7, expected: 10, unknown: 1, notRecorded: 20.5, notRecordedUnknown: 2, total: 99.75, otherCollected: 1.5, otherExpected: 3, otherNotRecorded: 4.25}]);
    });

    it('keeps a past coupon with no income apart from the expected ones', () => {
        expect(bars.find((bar) => bar.key === '2026-11')).toMatchObject({collected: 14.5, notRecorded: 20, expected: 0, total: 34.5});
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

/** A month with nothing in it but what the case gives; its total is given too, never added up. */
function monthOf(input: Partial<MonthBar>): MonthBar {
    return {key: '2027-04', year: 2027, month: 4, collected: 0, expected: 0, unknown: 0, notRecorded: 0, notRecordedUnknown: 0, total: 0, otherCollected: 0, otherExpected: 0, otherNotRecorded: 0, ...input};
}

/** One pixel for one unit of money: the heights of the cases are read off their amounts. */
const same = (amount: number) => amount;
const WIDE = 30;

describe('monthStack', () => {
    it('stacks collected, not recorded, expected and to be fixed from the axis up, 3 px apart', () => {
        const stack = monthStack(monthOf({collected: 40, notRecorded: 30, expected: 20, unknown: 2}), same, WIDE);
        expect(stack.pieces).toEqual([
            {kind: 'collected', bottom: 0, height: 37, symbol: null, disc: false},
            {kind: 'notRecorded', bottom: 40, height: 27, symbol: '!', disc: false},
            {kind: 'expected', bottom: 70, height: 17, symbol: null, disc: false},
            {kind: 'unknown', bottom: 90, height: 19, symbol: '?', disc: true},
        ]);
        expect(stack.above).toEqual([]);
        expect(stack.top).toBe(112);
    });

    it('leaves no gap for a piece that is not there', () => {
        const stack = monthStack(monthOf({collected: 40, expected: 20}), same, WIDE);
        expect(stack.pieces.map((piece) => [piece.kind, piece.bottom])).toEqual([
            ['collected', 0],
            ['expected', 40],
        ]);
        expect(stack.top).toBe(60);
        expect(monthStack(monthOf({unknown: 1}), same, WIDE).pieces.map((piece) => [piece.kind, piece.bottom])).toEqual([['unknown', 0]]);
    });

    it('has nothing for an empty month', () => {
        expect(monthStack(monthOf({}), same, WIDE)).toEqual({pieces: [], above: [], top: 0});
    });

    it('gives an amount at least 5 px, however small beside the others', () => {
        const stack = monthStack(monthOf({collected: 0.2, expected: 60}), same, WIDE);
        expect(stack.pieces.map((piece) => [piece.kind, piece.bottom, piece.height])).toEqual([
            ['collected', 0, 2],
            ['expected', 5, 57],
        ]);
        expect(stack.top).toBe(65);
    });

    it('gives what has no amount a height of its own, whatever the scale and however many coupons', () => {
        for (const scale of [0.01, 1, 50]) {
            const {pieces} = monthStack(monthOf({unknown: 7}), (amount) => amount * scale, WIDE);
            expect(pieces, `scale ${scale}`).toEqual([{kind: 'unknown', bottom: 0, height: 19, symbol: '?', disc: true}]);
        }
    });

    it('draws a past coupon with no amount when the month has no other past amount (GR-D20)', () => {
        const stack = monthStack(monthOf({collected: 40, notRecordedUnknown: 2, expected: 20}), same, WIDE);
        expect(stack.pieces.map((piece) => piece.kind)).toEqual(['collected', 'notRecordedUnknown', 'expected']);
        expect(stack.pieces[1]).toEqual({kind: 'notRecordedUnknown', bottom: 40, height: 19, symbol: '!', disc: true});
        expect(stack.pieces[2].bottom).toBe(62);
        expect(stack.top).toBe(82);
    });

    it('keeps only the piece with the amount when the month has both (GR-D20)', () => {
        const stack = monthStack(monthOf({notRecorded: 30, notRecordedUnknown: 2}), same, WIDE);
        expect(stack.pieces.map((piece) => piece.kind)).toEqual(['notRecorded']);
        expect(stack.top).toBe(30);
    });

    // An amount of 19 is drawn 16 px high (3 px go to the gap)
    for (const [name, amount, width, inside] of [
        ['16 px high and 12 wide', 19, 12, true],
        ['under 16 px high', 18.9, 12, false],
        ['under 12 px wide', 19, 11.9, false],
    ] as const) {
        it(`writes the «!» of an amount ${inside ? 'inside' : 'above'} when its piece is ${name}`, () => {
            const stack = monthStack(monthOf({notRecorded: amount}), same, width);
            expect(stack.pieces[0]).toMatchObject({kind: 'notRecorded', symbol: inside ? '!' : null, disc: false});
            expect(stack.above).toEqual(inside ? [] : ['!']);
        });
    }

    for (const [kind, field, symbol] of [
        ['notRecordedUnknown', 'notRecordedUnknown', '!'],
        ['unknown', 'unknown', '?'],
    ] as const) {
        it(`writes the «${symbol}» of a piece with no amount (${kind}) on a disc from 16 px of width, above under it`, () => {
            const wide = monthStack(monthOf({[field]: 1}), same, 16);
            expect(wide.pieces[0]).toMatchObject({kind, symbol, disc: true});
            expect(wide.above).toEqual([]);

            const narrow = monthStack(monthOf({[field]: 1}), same, 15.9);
            expect(narrow.pieces[0]).toMatchObject({kind, symbol: null, disc: false});
            expect(narrow.above).toEqual([symbol]);
        });
    }

    it('loses no symbol when both go above, and `top` stays where the pieces end', () => {
        const stack = monthStack(monthOf({notRecorded: 30, unknown: 1}), same, 8);
        expect([...stack.above].sort()).toEqual(['!', '?']);
        expect(stack.top).toBe(52);
    });
});

describe('GR-D30 — chosenTotals: which months have their total written', () => {
    interface Column {
        top: number;
        width: number | null;
    }
    /** Columns 28 px wide, 40 px from one month to the next: 26 px from a month's middle to its neighbour's column. */
    const SLOT = 40;
    const COLUMN = 28;
    const chosen = (columns: Column[], slot = SLOT, column = COLUMN) => chosenTotals(columns, slot, column);

    /** Invented months, the same at every run: no clock and no chance in them. */
    function invent(count: number, seed: number): Column[] {
        let state = seed;
        const next = (below: number) => (state = (state * 1_103_515_245 + 12_345) % 2_147_483_648) % below;
        return Array.from({length: count}, () => ({top: next(12) * 13.5, width: next(5) === 0 ? null : 18 + next(60)}));
    }
    const CASES = [
        {slot: 24, column: 17.28, seed: 7},
        {slot: 40, column: 28.8, seed: 11},
        {slot: 64, column: 30, seed: 5},
        {slot: 12, column: 8.64, seed: 3},
    ].map((entry) => ({...entry, columns: invent(48, entry.seed)}));

    /** What stops the total of `index`, as the rule says it: a taller column beside it, or another total written near it. */
    function obstacles(columns: Column[], written: boolean[], index: number, slot: number, column: number) {
        const half = columns[index].width! / 2;
        const others = columns.map((other, at) => ({...other, at, away: Math.abs(at - index) * slot})).filter(({at}) => at !== index);
        return {
            columns: others.filter(({top, away}) => top > columns[index].top + 2 && away - column / 2 - half < 3 - 1e-9).map(({at}) => at),
            totals: others.filter(({at, top, width, away}) => written[at] && Math.abs(top - columns[index].top) < 14 && away - (width ?? 0) / 2 - half < 6 - 1e-9).map(({at}) => at),
        };
    }

    it('says it for every month, and nothing for none', () => {
        expect(chosen([])).toEqual([]);
        for (const {columns, slot, column} of CASES) expect(chosen(columns, slot, column)).toHaveLength(columns.length);
    });

    it('the tallest column always has its total, however long it is and however close its neighbours', () => {
        expect(
            chosen([
                {top: 90, width: 60},
                {top: 160, width: 200},
                {top: 150, width: 60},
            ]),
        ).toEqual([false, true, false]);
        for (const {columns, slot, column, seed} of CASES) {
            const tallest = columns.reduce((best, entry, index) => (entry.width !== null && (best < 0 || entry.top > columns[best].top) ? index : best), -1);
            const raised = columns.map((entry, index) => (index === tallest ? {...entry, top: 500} : entry));
            expect(chosen(raised, slot, column)[tallest], `seed ${seed}`).toBe(true);
        }
    });

    it('two neighbours of different heights both have it, though side by side they would not fit', () => {
        // 40 px of text each on 40 px a month: at one height there would be no room at all between them
        expect(
            chosen([
                {top: 100, width: 40},
                {top: 60, width: 40},
            ]),
        ).toEqual([true, true]);
        expect(
            chosen([
                {top: 60, width: 40},
                {top: 100, width: 40},
            ]),
        ).toEqual([true, true]);
        expect(
            chosen([
                {top: 100, width: 40},
                {top: 100, width: 40},
            ]),
        ).toEqual([true, false]);
    });

    it('two totals 14 px one over the other do not touch, 13 px do', () => {
        // Columns 10 px wide: only the texts can be in the way
        const pair = (top: number) =>
            chosen(
                [
                    {top: 100, width: 50},
                    {top, width: 50},
                ],
                SLOT,
                10,
            );
        expect(pair(86)).toEqual([true, true]);
        expect(pair(87)).toEqual([true, false]);
    });

    it('two at one height need 6 px between them', () => {
        const pair = (width: number) =>
            chosen(
                [
                    {top: 80, width: 34},
                    {top: 80, width},
                ],
                SLOT,
                10,
            );
        expect(pair(34)).toEqual([true, true]);
        expect(pair(34.5)).toEqual([true, false]);
    });

    it('a total stays 3 px from a taller column; one taller by 2 px at most is not in its way', () => {
        // 26 px to the column: 23 px of half a text leave exactly 3
        const beside = (top: number, width: number) =>
            chosen([
                {top, width: null},
                {top: 50, width},
            ])[1];
        expect(beside(100, 46)).toBe(true);
        expect(beside(100, 46.5)).toBe(false);
        expect(beside(52, 60)).toBe(true);
        expect(beside(52.5, 60)).toBe(false);
    });

    it('a month without a total is still a column', () => {
        const middle = {top: 50, width: 60};
        expect(chosen([{top: 100, width: null}, middle])).toEqual([false, false]);
        expect(chosen([{top: 30, width: null}, middle])).toEqual([false, true]);
        expect(
            chosen([
                {top: 0, width: null},
                {top: 0, width: null},
            ]),
        ).toEqual([false, false]);
    });

    it('equal months, too narrow for all, are written one yes and one no, from the first', () => {
        const equal = Array.from({length: 7}, () => ({top: 80, width: 36}));
        expect(chosen(equal, 24, 17.28)).toEqual([true, false, true, false, true, false, true]);
    });

    it.each(CASES)('never writes one on a column or on another total, $slot px a month', ({columns, slot, column}) => {
        const written = chosen(columns, slot, column);
        expect(written.filter(Boolean).length, 'barrier: some are written').toBeGreaterThan(0);
        written.forEach((yes, index) => {
            if (yes) expect(obstacles(columns, written, index, slot, column), `month ${index}`).toEqual({columns: [], totals: []});
        });
    });

    it.each(CASES)('leaves one out only for a taller column, or for a total that comes before it, $slot px a month', ({columns, slot, column}) => {
        const written = chosen(columns, slot, column);
        const left = columns.flatMap((entry, index) => (entry.width !== null && !written[index] ? [index] : []));
        expect(left.length, 'barrier: some are left out').toBeGreaterThan(0);
        for (const index of left) {
            const {columns: taller, totals} = obstacles(columns, written, index, slot, column);
            const before = totals.filter((at) => columns[at].top > columns[index].top || (columns[at].top === columns[index].top && at < index));
            expect(taller.length + before.length, `month ${index}`).toBeGreaterThan(0);
        }
    });
});

describe('monthTotalText', () => {
    afterEach(() => setPrivacyEnabled(false));

    /** The number as the interface writes it, with this many decimals. */
    const written = (amount: number, decimals: number) => amount.toLocaleString(uiLocale(), {minimumFractionDigits: decimals, maximumFractionDigits: decimals});
    /** The kind of space between the number, the symbol and the «+» is not what is asked here. */
    const plain = (text: string | null) => text?.replace(/\s/g, ' ');

    it('drops the cents from 1 up and keeps them under 1', () => {
        expect(plain(monthTotalText(monthOf({total: 12500.4}), 'EUR'))).toBe(`${written(12500, 0)} €`);
        expect(plain(monthTotalText(monthOf({total: 1}), 'EUR'))).toBe(`${written(1, 0)} €`);
        expect(plain(monthTotalText(monthOf({total: 0.5}), 'EUR'))).toBe(`${written(0.5, 2)} €`);
    });

    it('writes the route’s total, whatever its parts say', () => {
        expect(plain(monthTotalText(monthOf({collected: 3, expected: 4, notRecorded: 5, total: 640}), 'EUR'))).toBe('640 €');
    });

    it('writes the code of a currency that has no symbol', () => {
        expect(plain(monthTotalText(monthOf({total: 640}), 'QQQ'))).toBe('640 QQQ');
    });

    it('ends with «+» when an amount of the month is not known, to be fixed or past', () => {
        expect(plain(monthTotalText(monthOf({total: 640, unknown: 1}), 'EUR'))).toBe('640 € +');
        expect(plain(monthTotalText(monthOf({total: 640, notRecordedUnknown: 3}), 'EUR'))).toBe('640 € +');
    });

    it('writes nothing for a month with no amount, not even a «+»', () => {
        expect(monthTotalText(monthOf({}), 'EUR')).toBeNull();
        expect(monthTotalText(monthOf({unknown: 1, notRecordedUnknown: 1}), 'EUR')).toBeNull();
    });

    it('writes nothing while privacy is on, and writes again when it goes off', () => {
        const bar = monthOf({total: 640, unknown: 1});
        setPrivacyEnabled(true);
        expect(monthTotalText(bar, 'EUR')).toBeNull();
        setPrivacyEnabled(false);
        expect(plain(monthTotalText(bar, 'EUR'))).toBe('640 € +');
    });
});

describe('axisTop', () => {
    /** The height a symbol written above, or a total, takes. */
    const TEXT_PX = 14;
    const SHAPES: Record<string, MonthBar[]> = {
        'one plain month': [monthOf({collected: 100, total: 100})],
        'every piece in one month': [monthOf({collected: 300, notRecorded: 200, expected: 100, unknown: 1, total: 600})],
        'no amount beside amounts': [monthOf({collected: 300, notRecordedUnknown: 1, expected: 100, unknown: 1, total: 400})],
        'the highest pile is not the highest total': [monthOf({collected: 500, total: 500}), monthOf({collected: 440, notRecordedUnknown: 1, unknown: 1, total: 440})],
        'three amounts too small for the scale': [monthOf({collected: 1, notRecorded: 1, expected: 1, total: 3}), monthOf({collected: 90_000, total: 90_000})],
        'a pile raised by a small amount': [monthOf({collected: 1000, notRecorded: 0.01, expected: 0.01, total: 1000.02})],
        'an empty month and one with no amount': [monthOf({}), monthOf({unknown: 1}), monthOf({expected: 0.4, total: 0.4})],
    };

    for (const [name, bars] of Object.entries(SHAPES)) {
        for (const withTotals of [true, false]) {
            it(`keeps everything inside the plot, ${withTotals ? 'with' : 'without'} the totals: ${name}`, () => {
                for (const plotHeight of [120, 180]) {
                    const top = axisTop(bars, plotHeight, withTotals);
                    const largest = Math.max(...bars.map((bar) => bar.total));
                    if (withTotals) expect(top, 'the total is written above the month').toBeGreaterThan(largest);
                    else expect(top).toBeGreaterThanOrEqual(largest);
                    // A narrow bar wears its symbols above, a wide one inside: the axis does not know which it will be
                    for (const width of [8, WIDE]) {
                        for (const bar of bars) {
                            const stack = monthStack(bar, (amount) => (amount / top) * plotHeight, width);
                            const texts = stack.above.length + (withTotals && bar.total > 0 ? 1 : 0);
                            expect(stack.top + texts * TEXT_PX, `${plotHeight} px, bar ${width} px`).toBeLessThanOrEqual(plotHeight + 1e-6);
                        }
                    }
                }
            });
        }
    }

    it('does not waste the plot: a plain month takes more than half of it', () => {
        const bars = SHAPES['one plain month'];
        expect(monthStack(bars[0], (amount) => (amount / axisTop(bars, 180, true)) * 180, WIDE).top).toBeGreaterThan(90);
    });

    it('is 1 when no month has an amount', () => {
        expect(axisTop([], 180, true)).toBe(1);
        expect(axisTop([monthOf({}), monthOf({unknown: 2}), monthOf({notRecordedUnknown: 1})], 180, true)).toBe(1);
    });
});
