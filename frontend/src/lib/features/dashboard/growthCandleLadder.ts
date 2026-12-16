/**
 * The candle-width ladder of the P&L view (Candles and Income): the rungs, which of them the plot can draw, where Income opens, and
 * how the pressed rung is kept honest when the geometry moves. Pure: the component holds the state (`candleWidth` and its two
 * pending flags) and the measured plot, and asks these functions what is offered and what the rung becomes.
 */
import {computeDensity} from '$lib/components/charts/timeSeriesAggregation';
import type {CandleWidth} from './growthChartData';
import {INCOME_BAR_SHARE} from './growthChartSeries';
import {countSpannedPeriods} from './growthLadderBuckets';

/**
 * Candle-width ladder — which calendar period one OHLC body, or one group of Income bars,
 * covers.
 *
 * This is NOT a time window: the x axis always shows the whole available history and
 * only the number of bodies changes. It was previously implemented as a visible-range
 * selector and renamed `zoom*` to match, which made the wrong reading look like
 * established vocabulary; the developer's original wording was "non rappresentano il
 * tempo da mostrare, ma la larghezza in giorni, che una candela copre".
 *
 * Each rung is a calendar period (developer's decision of 06/10/2026, replacing D16-ii's
 * plain day counts): `1W` runs Monday to Sunday, `1M` from the 1st, `3M`, `6M` and `1Y` are
 * quarters, halves and years, and `3D` and `2W` are fixed blocks whose edges never move.
 * The periods are `growthLadderBuckets`'s.
 */
export const CANDLE_WIDTH_ORDER: readonly CandleWidth[] = ['1D', '3D', '1W', '2W', '1M', '3M', '6M', '1Y'];
/**
 * Rung captions are localized: the unit letter is NOT part of the key.
 *
 * `1W` is English shorthand — French writes `1S` (semaine), and the project already
 * ships those letters in `datePicker.granularity.*Short`, used by the date picker's
 * own custom-duration editor. Reusing them keeps one vocabulary for "a week" across
 * the app instead of two that agree only in English.
 */
export const CANDLE_WIDTH_UNIT: Record<CandleWidth, 'days' | 'weeks' | 'months' | 'years'> = {
    '1D': 'days',
    '3D': 'days',
    '1W': 'weeks',
    '2W': 'weeks',
    '1M': 'months',
    '3M': 'months',
    '6M': 'months',
    '1Y': 'years',
};
/** Income bars start one rung up: a single day of personal cash flow is almost always empty. */
export const INCOME_MIN_WIDTH: CandleWidth = '1W';
/**
 * The rung Income opens on, on every entry into it (developer, 05/10/2026: «facciamo che
 * il bucket di default è 1M»): a month of personal cash flow reads, a week is mostly
 * empty. When the geometry cannot draw it, Income opens on the offered rung nearest to
 * it. Candles keep their own opening, the finest rung they can draw.
 */
export const INCOME_OPENING_WIDTH: CandleWidth = '1M';
/**
 * Narrowest candle body the ladder will still OFFER.
 *
 * Deliberately NOT `CANDLE_MIN_SLOT_PX`, and the difference is the point. That
 * constant governs *silent* aggregation: there a body too thin to read is a
 * deception, because the chart changed the bucket without saying so, so it is set
 * generously at 8px. Here the user picks the width on a labelled control and can see
 * the result — a dense chart is then a legitimate choice, not a lie, and the rule
 * only has to stop offering what cannot be drawn at all.
 *
 * Calibrated on the developer's expectation that 1D still be available at a 6-month
 * range: 180 days across a ~527px plot is 2.93px per body, so the threshold has to
 * sit below that. 2.5 keeps 1D up to ~210 days and leaves room for narrower plots.
 */
export const LADDER_MIN_BODY_PX = 2.5;
/**
 * Narrowest Income bar the ladder will still offer — a bucket of 20.6 px with the Income gaps
 * (`INCOME_BAR_SHARE`, declared with the series in `growthChartSeries.ts`).
 *
 * Set by the developer's target of 06/10/2026: at nine months on a desktop, 2W is the
 * finest width («a 9 mesi, 2S mi paiono strette ma sono più accettabili»). Measured plots:
 * 484, 573 and 734 px at 1280, 1440 and 1728 px windows, 279 px on a 390 px phone; at nine
 * months 1W makes 40 buckets there (12–18 px each), 2W 21 (23–35 px).
 */
export const INCOME_MIN_BAR_PX = 4.5;
/** Below three bodies a "chart" is a couple of rectangles — except at 1D, which is exempt. */
export const LADDER_MIN_BODIES = 3;

/** What decides which rungs the plot can draw. */
export interface OfferInput {
    /** The dates the series have. */
    dayCount: number;
    /** The days the report covers; null while unknown. */
    covered: {start: string; end: string} | null | undefined;
    /** The measured width of the plot, px; 0 before the first layout. */
    plotPx: number;
    /** Income is on screen: each bucket draws three bars. */
    income: boolean;
}

/** The rung state the component keeps, with what reconciling it reads. */
export interface LadderState {
    candleWidth: CandleWidth;
    /** True until the ladder has picked its own opening rung. */
    candleWidthPending: boolean;
    /** Set on every entry into Income, consumed by the first reconcile. */
    incomeOpeningPending: boolean;
    /** Income is the view on screen. */
    incomeView: boolean;
    offered: readonly CandleWidth[];
}

/**
 * Which rungs the current geometry can actually draw.
 *
 * Two rules, deliberately asymmetric:
 *   (1) DENSITY  — a candle body must be at least LADDER_MIN_BODY_PX wide; in Income,
 *                  each of the bucket's three bars must be at least INCOME_MIN_BAR_PX
 *                  wide. Applies to every rung, 1D included, and 1D is the first to
 *                  fall because it is the densest.
 *   (2) SCARCITY — a rung needs at least LADDER_MIN_BODIES bodies to be a chart rather
 *                  than a couple of rectangles. 1D is EXEMPT: "deve sempre essere
 *                  possibile, anche se ci fosse solo 1 punto".
 *
 * The density half reuses `computeDensity` from the shared module — the same
 * bucket/px arithmetic the line charts have always used. What changed is not the
 * calculation but what is done with its result: it used to silently pick a
 * resolution while the label kept saying something else, and now it decides which
 * labels exist at all. A control that aggregates behind its own caption is a control
 * that lies; one that removes the option it cannot honour does not.
 */
export function offeredCandleWidths({dayCount, covered, plotPx, income}: OfferInput): CandleWidth[] {
    const floor = income ? CANDLE_WIDTH_ORDER.indexOf(INCOME_MIN_WIDTH) : 0;
    if (dayCount === 0 || !covered || plotPx <= 0) return CANDLE_WIDTH_ORDER.slice(floor);

    const offered = CANDLE_WIDTH_ORDER.slice(floor).filter((width) => {
        // The buckets the ladder will actually draw: calendar periods, so the offer and the
        // drawing count the same thing.
        const bodies = countSpannedPeriods(covered.start, covered.end, width);
        const density = computeDensity(bodies, plotPx);
        if (!(density > 0)) return false;
        const slotPx = 1 / density;
        const drawable = income ? slotPx * INCOME_BAR_SHARE >= INCOME_MIN_BAR_PX : slotPx >= LADDER_MIN_BODY_PX;
        if (!drawable) return false;
        return width === '1D' || bodies >= LADDER_MIN_BODIES;
    });

    // The list may never be empty: the floor rung stays offered even when nothing fits.
    return offered.length > 0 ? offered : [CANDLE_WIDTH_ORDER[floor]];
}

/** The offered rung nearest to `target`: `target` itself when offered. The offer is contiguous, so this is a clamp. */
export function nearestOfferedWidth(offered: readonly CandleWidth[], target: CandleWidth): CandleWidth {
    if (offered.includes(target)) return target;
    const at = CANDLE_WIDTH_ORDER.indexOf(target);
    const distance = (width: CandleWidth) => Math.abs(CANDLE_WIDTH_ORDER.indexOf(width) - at);
    return offered.reduce((best, width) => (distance(width) < distance(best) ? width : best));
}

/**
 * Keep the selection honest when the geometry moves.
 *
 * On narrowing the chart, the current rung can stop being drawable. The developer's
 * rule is to climb — and with eight rungs the climb is ONE step, not a jump to the
 * first valid rung: the smallest move that restores a drawable chart is also the one
 * that preserves most of what the user asked for.
 */
export function reconcileCandleWidth(state: LadderState): LadderState {
    const {offered} = state;
    const {candleWidth, candleWidthPending, incomeOpeningPending} = state;
    if (offered.length === 0) return state;

    // Income opens on its own rung on every entry (INCOME_OPENING_WIDTH), or on the
    // offered rung nearest to it. The width is then shared with Candles, as before.
    if (incomeOpeningPending && state.incomeView) {
        return {...state, candleWidth: nearestOfferedWidth(offered, INCOME_OPENING_WIDTH), incomeOpeningPending: false, candleWidthPending: false};
    }

    // Opening pick: the LOWEST drawable rung — the finest detail the geometry can
    // honour. Same convention the line charts already use for their initial
    // resolution, so the two controls do not teach the user two different habits.
    if (candleWidthPending) {
        return {...state, candleWidth: offered[0], candleWidthPending: false};
    }

    if (offered.includes(candleWidth)) return state;
    const current = CANDLE_WIDTH_ORDER.indexOf(candleWidth);
    const next = CANDLE_WIDTH_ORDER.find((w, i) => i > current && offered.includes(w));
    return {...state, candleWidth: next ?? offered[offered.length - 1]};
}
