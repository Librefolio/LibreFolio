/**
 * expectedTint — the fill of an amount expected and not received yet: the colour of what it is, as a tint on the card, with that
 * colour as its edge. One share for every drawing of an expected coupon: the monthly bars, the header's bar,
 * the capsules and the legends (GR-D31).
 *
 * @module lib/theme/expectedTint
 */
import {mixOklab} from './chartShades';

/** How much of the colour is in the tint, the rest the card. */
const EXPECTED_TINT = 0.28;

/** The tint of `color` on `card`, for a canvas. */
export function expectedFill(color: string, card: string): string {
    return mixOklab(card, color, EXPECTED_TINT);
}

/** The same tint as a CSS colour, for a drawing in HTML: `role` on the card, in the same mix as {@link expectedFill}. */
export function expectedBackground(role: `--lf-${string}`): string {
    return `color-mix(in oklab, var(${role}) ${Math.round(EXPECTED_TINT * 100)}%, var(--lf-surface-card))`;
}
