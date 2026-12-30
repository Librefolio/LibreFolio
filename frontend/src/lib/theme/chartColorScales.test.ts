/** The name on a treemap tile reads on every tile the scale can draw, in both themes (white on the dark theme's light greens was 1.9:1). */
import {describe, expect, it} from 'vitest';
import {treemapPnlColor, treemapTileLabel} from './chartColorScales';
import {contrastRatio} from './contrast';
import {chartRoles} from './roleColors';

describe.each([
    ['light', false],
    ['dark', true],
])('the name on a treemap tile, %s theme', (_name, dark) => {
    const roles = chartRoles(dark, null);

    it.each([null, -0.8, -0.5, -0.25, -0.01, 0, 0.01, 0.1, 0.25, 0.5, 3])('is read on the tile of %s', (pct) => {
        const tile = treemapPnlColor(pct, dark);
        expect(contrastRatio(treemapTileLabel(tile, roles).color, tile)).toBeGreaterThanOrEqual(4.5);
    });

    it('has the shadow only where the text is the lighter of the two', () => {
        expect(treemapTileLabel('#000000', roles).textShadowBlur).toBeGreaterThan(0);
        expect(treemapTileLabel('#ffffff', roles).textShadowBlur).toBe(0);
    });
});
