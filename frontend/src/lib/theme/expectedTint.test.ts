/**
 * expectedTint — the tint of an expected coupon, for a canvas and for the HTML beside it.
 *
 * One share for both, so a legend shows what the chart draws. Every colour here is worked out from the roles of tokens.css,
 * as the browser would (`resolveColour` of the theme gate), never written by hand.
 *
 * Node env, no DOM: the roles answer their stand-ins, which tokens.css keeps equal through the parity gate.
 */
import {describe, expect, it} from 'vitest';

import {readTokens, resolveColour, toHex} from '../../../scripts/theme/theme-roles.mjs';

import {mixOklab} from './chartShades';
import {parseRgb} from './colorAlpha';
import {contrastRatio} from './contrast';
import {expectedBackground, expectedFill} from './expectedTint';
import {chartRoles} from './roleColors';

const THEMES = [
    {name: 'light', dark: false},
    {name: 'dark', dark: true},
] as const;

const coloursOf = (dark: boolean) => {
    const roles = chartRoles(dark);
    return {coupon: roles.color('--lf-cat-stock'), card: roles.color('--lf-surface-card')};
};

describe('expectedFill — the tint on a canvas', () => {
    it.each(THEMES)('is the colour it is given, let down with the card, $name theme', ({dark}) => {
        const {coupon, card} = coloursOf(dark);
        const fill = expectedFill(coupon, card);
        expect(fill).toMatch(/^#[0-9a-f]{6}$/);
        expect([coupon, card]).not.toContain(fill);
        expect(expectedFill(card, card), 'nothing to tint with').toBe(card);
    });
});

describe('GR-D31 — 28 % in both themes, on a canvas and in the HTML', () => {
    it.each(THEMES)('is 28 % of the colour and the rest of the card, $name theme', ({dark}) => {
        const {coupon, card} = coloursOf(dark);
        expect(expectedFill(coupon, card)).toBe(mixOklab(card, coupon, 0.28));
    });

    it('is a mix of the role and of the card for the browser, which follows the theme by itself', () => {
        expect(expectedBackground('--lf-cat-stock')).toBe('color-mix(in oklab, var(--lf-cat-stock) 28%, var(--lf-surface-card))');
        expect(expectedBackground('--lf-warning')).toBe('color-mix(in oklab, var(--lf-warning) 28%, var(--lf-surface-card))');
    });

    it.each(THEMES)('is the same colour on both, $name theme', ({name, dark}) => {
        const {coupon, card} = coloursOf(dark);
        const canvas = parseRgb(expectedFill(coupon, card))!;
        const html = parseRgb(toHex(resolveColour(readTokens(), expectedBackground('--lf-cat-stock'), name)))!;
        // One step of a channel: the two mixes round apart
        for (const channel of ['r', 'g', 'b'] as const) expect(Math.abs(canvas[channel] - html[channel]), channel).toBeLessThanOrEqual(1);
    });

    it.each(THEMES)('leaves the edge and the disc of the capsule at 3:1 on it, $name theme', ({dark}) => {
        const {coupon, card} = coloursOf(dark);
        expect(contrastRatio(coupon, expectedFill(coupon, card))).toBeGreaterThanOrEqual(3);
    });
});
