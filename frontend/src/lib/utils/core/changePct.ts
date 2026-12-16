/**
 * The change from a base, in percent: `(end − start) ÷ start × 100`. `null` when the start is zero — the move is
 * then unknown, not 0 % and not the raw value (night decision N65), so the caller draws no point (a gap, «—»).
 *
 * The one rule of the charts' «change from a base», read by the ruler (`MeasureSignal`), the main tooltip's delta,
 * the percentage view of the price chart and of the candles, and the percentage view of every overlay signal.
 *
 * **Why it lives in the frontend.** The % view of a chart is an adapter of the chart: it re-reads the series
 * already on screen, in real time, each time the user switches view, zooms or moves the ruler, with no new data from
 * the server (project rule 1: a small calculation that cannot wait for a round trip may sit in the frontend, in
 * one helper). A figure of the user's holdings — a return, a gain — is never computed here: those come from the
 * backend (`financial_math/returns.py`).
 *
 * **Why the sign is `(v − base) ÷ base` and not `change_ratio`.** The backend's `change_ratio(change, base)` divides
 * by `|base|` and returns a fraction: for a base below zero (a P&L that opens in loss) it reads the move in the
 * direction of the value, +50 % from −100 to −50. A chart in % view shows the ratio of the point to its base, so
 * it keeps the signed base: −100 → −50 reads −50 %. The two agree for every base above zero, which is every price.
 *
 * @financial-math-exception The charts' change from a base, re-read from the series on screen each time the user
 * switches view, zooms or moves the ruler.
 */
export function changePct(startValue: number, endValue: number): number | null {
    return startValue !== 0 ? ((endValue - startValue) / startValue) * 100 : null;
}

/**
 * A chart point re-read against a base, in percent: `value` becomes `changePct(base, value)`. When the base is zero
 * the move is unknown (N65): the point keeps its date and is flagged `missing` with value 0 — a gap, never the raw
 * value on a % axis. Every other field of the point is kept.
 */
export function rebasePoint<T extends {value: number; missing?: boolean}>(point: T, base: number): T {
    const change = changePct(base, point.value);
    return change === null ? {...point, value: 0, missing: true} : {...point, value: change};
}
