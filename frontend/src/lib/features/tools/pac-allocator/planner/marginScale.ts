/**
 * PN-R2B of release 1.5: how good a plan not proven the best is, on a scale read off its published margin. The scale ends
 * at the plan's base × `MARGIN_SCALE_FRACTION` (10 € on a base of 40 000 €, 0.25 € on 1 000 €): a fixed amount would mean
 * little across currencies and plan sizes. It draws only: the colour of the badge and of the tile, the mark on the bar
 * and the figure at the bar's end. The margin written is the backend's, and the fraction is never written as a figure.
 *
 * @financial-math-exception PN-R2B of release 1.5 (the developer approved the mockup on 24/12/2026), the planner's result header: where the plan's margin sits on a colour scale that ends at the base of its targets × 0.00025, drawing only
 */
import {canonicalDecimal} from '$lib/utils/core/exactDecimal';

export const MARGIN_SCALE_FRACTION = 0.00025;

/** Where a margin sits on the scale, 0 (green) to 1 (full yellow); 1 when the base cannot compare. */
export function marginScaleLevel(margin: number, base: number): number {
    if (!(base > 0) || !Number.isFinite(margin)) return 1;
    return Math.min(1, Math.max(0, margin / (base * MARGIN_SCALE_FRACTION)));
}

/** The margin at which the scale ends, as decimal text; null when the base cannot give one. */
export function marginScaleEnd(base: number): string | null {
    return base > 0 ? canonicalDecimal((base * MARGIN_SCALE_FRACTION).toFixed(8)) : null;
}
