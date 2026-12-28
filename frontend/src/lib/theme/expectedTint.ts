/**
 * expectedTint — the fill of an amount expected and not received yet: the colour of what it is, as a tint on the card, with that
 * colour as its edge. One share for every drawing of an expected coupon: the monthly bars, the capsules, and their legends.
 *
 * @module lib/theme/expectedTint
 */
import {mixOklab} from './chartShades';

/** How much of the colour is in the tint, the rest the card. */
const EXPECTED_TINT = 0.14;

/** The tint of `color` on `card`, for a canvas. */
export function expectedFill(color: string, card: string): string {
    return mixOklab(card, color, EXPECTED_TINT);
}
