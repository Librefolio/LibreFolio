/**
 * The candle-width ladder's rules (`growthCandleLadder.ts`): which rungs a plot offers, the rung nearest to a target, and how the
 * pressed rung is kept honest when the geometry moves. The chart's own behaviour with them is pinned in `GrowthChart.test.ts`.
 */
import {describe, expect, it} from 'vitest';
import type {CandleWidth} from './growthChartData';
import {CANDLE_WIDTH_ORDER, INCOME_MIN_WIDTH, INCOME_OPENING_WIDTH, nearestOfferedWidth, offeredCandleWidths, reconcileCandleWidth, type LadderState} from './growthCandleLadder';

const state = (over: Partial<LadderState> = {}): LadderState => ({candleWidth: '1W', candleWidthPending: false, incomeOpeningPending: false, incomeView: false, offered: CANDLE_WIDTH_ORDER, ...over});

describe('offeredCandleWidths', () => {
    const year = {start: '2026-01-01', end: '2026-12-31'};

    it('offers every rung before the plot is measured, or while nothing is known of the report', () => {
        expect(offeredCandleWidths({dayCount: 365, covered: year, plotPx: 0, income: false})).toEqual([...CANDLE_WIDTH_ORDER]);
        expect(offeredCandleWidths({dayCount: 0, covered: year, plotPx: 800, income: false})).toEqual([...CANDLE_WIDTH_ORDER]);
        expect(offeredCandleWidths({dayCount: 365, covered: null, plotPx: 800, income: false})).toEqual([...CANDLE_WIDTH_ORDER]);
    });

    it('starts Income one rung up, whatever the geometry', () => {
        const income = offeredCandleWidths({dayCount: 365, covered: null, plotPx: 800, income: true});
        expect(income[0]).toBe(INCOME_MIN_WIDTH);
        expect(income).not.toContain('1D');
        expect(income).not.toContain('3D');
    });

    it('drops the finest rungs first when the plot is narrow, and keeps what a body can still be drawn on', () => {
        const wide = offeredCandleWidths({dayCount: 365, covered: year, plotPx: 1_200, income: false});
        const narrow = offeredCandleWidths({dayCount: 365, covered: year, plotPx: 200, income: false});
        expect(narrow.length).toBeLessThan(wide.length);
        // The offer is contiguous from some rung up: dropping a rung never leaves a finer one behind.
        const first = CANDLE_WIDTH_ORDER.indexOf(narrow[0]);
        expect(narrow).toEqual(CANDLE_WIDTH_ORDER.slice(first, first + narrow.length));
    });

    it('never offers a rung with fewer than a handful of bodies, except 1D', () => {
        // Two months: 1Y is one body, 6M two, 3M three.
        const offered = offeredCandleWidths({dayCount: 60, covered: {start: '2026-01-01', end: '2026-03-01'}, plotPx: 1_200, income: false});
        expect(offered).toContain('1D');
        expect(offered).not.toContain('1Y');
        expect(offered).not.toContain('6M');
    });

    it('keeps the floor rung when nothing fits', () => {
        expect(offeredCandleWidths({dayCount: 3_650, covered: {start: '2016-01-01', end: '2025-12-31'}, plotPx: 20, income: false})).toEqual(['1D']);
        expect(offeredCandleWidths({dayCount: 3_650, covered: {start: '2016-01-01', end: '2025-12-31'}, plotPx: 20, income: true})).toEqual([INCOME_MIN_WIDTH]);
    });
});

describe('nearestOfferedWidth', () => {
    const offered: CandleWidth[] = ['1W', '2W', '1M', '3M'];

    it('answers the target itself when it is offered', () => {
        expect(nearestOfferedWidth(offered, '1M')).toBe('1M');
    });

    it('clamps to the closest rung either way', () => {
        expect(nearestOfferedWidth(offered, '1D')).toBe('1W');
        expect(nearestOfferedWidth(offered, '1Y')).toBe('3M');
        expect(nearestOfferedWidth(['1W', '1M'], '2W')).toBe('1W');
    });
});

describe('reconcileCandleWidth', () => {
    it('opens Income on its own rung, once, and clears both pending flags', () => {
        const next = reconcileCandleWidth(state({incomeView: true, incomeOpeningPending: true, candleWidthPending: true, candleWidth: '1W'}));
        expect(next).toMatchObject({candleWidth: INCOME_OPENING_WIDTH, incomeOpeningPending: false, candleWidthPending: false});
    });

    it('opens Income on the offered rung nearest to its own when the geometry cannot draw it', () => {
        const next = reconcileCandleWidth(state({incomeView: true, incomeOpeningPending: true, offered: ['1W', '2W']}));
        expect(next.candleWidth).toBe('2W');
    });

    it('does not open Income outside Income', () => {
        const next = reconcileCandleWidth(state({incomeView: false, incomeOpeningPending: true, candleWidth: '1W'}));
        expect(next.candleWidth).toBe('1W');
        expect(next.incomeOpeningPending).toBe(true);
    });

    it('opens Candles on the finest rung offered, once', () => {
        const next = reconcileCandleWidth(state({candleWidthPending: true, candleWidth: '1Y', offered: ['3D', '1W']}));
        expect(next).toMatchObject({candleWidth: '3D', candleWidthPending: false});
    });

    it("keeps the user's rung while it is offered, and hands back the same state", () => {
        const before = state({candleWidth: '2W'});
        expect(reconcileCandleWidth(before)).toBe(before);
    });

    it('climbs ONE offered rung when the pressed one is no longer drawable, and ends on the last when none is above', () => {
        expect(reconcileCandleWidth(state({candleWidth: '1D', offered: ['1W', '2W', '1M']})).candleWidth).toBe('1W');
        expect(reconcileCandleWidth(state({candleWidth: '1Y', offered: ['1D', '3D', '1W']})).candleWidth).toBe('1W');
    });

    it('does nothing when no rung is offered', () => {
        const before = state({offered: [], candleWidthPending: true});
        expect(reconcileCandleWidth(before)).toBe(before);
    });
});
