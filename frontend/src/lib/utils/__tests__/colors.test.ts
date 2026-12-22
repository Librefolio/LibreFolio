/**
 * colors.test.ts — `hslToHex()` (`$lib/utils/colors`), which draws the colours of the measure tool's lines
 * (`MeasurePanel.svelte`): a hue that walks round the circle, at a fixed saturation and lightness.
 *
 * Every expected colour is worked out by hand from the HSL definition, never by converting back: the chroma is
 * (1 − |2L − 1|) × S, and each channel is the chroma's share plus L − chroma / 2, rounded on 0-255.
 *
 * No runes, no DOM: this stays in the default `node` environment.
 *
 * @module utils/__tests__/colors.test
 */
import {describe, expect, it} from 'vitest';

import {hslToHex} from '../colors';

describe('hslToHex', () => {
    it.each([
        [0, '#ff0000'],
        [120, '#00ff00'],
        [240, '#0000ff'],
        [300, '#ff00ff'],
    ])('places the hue %i on its primary or secondary, two digits per channel', (hue, hex) => {
        expect(hslToHex(hue, 100, 50)).toBe(hex);
    });

    it.each([
        [0, '#000000'],
        [50, '#808080'],
        [100, '#ffffff'],
    ])('gives a grey with no saturation, at lightness %i', (lightness, hex) => {
        expect(hslToHex(0, 0, lightness)).toBe(hex);
    });

    it.each([
        // The first two measure lines: hue (30 + n × 137.5) % 360, saturation 70, lightness 55.
        [30, '#dd8c3c'],
        [167.5, '#3cddbb'],
    ])('draws the measure line of hue %f as %s', (hue, hex) => {
        expect(hslToHex(hue, 70, 55)).toBe(hex);
    });
});
