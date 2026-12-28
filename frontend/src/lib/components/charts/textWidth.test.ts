// @vitest-environment jsdom
/**
 * textWidth — how wide a text is on a canvas, for the charts that decide what to write before they draw it (the totals above
 * the months, the words under the coupons' lanes).
 *
 * - The canvas measures it, in the font it is given: two charts with two fonts never read each other's.
 * - Where there is no 2D canvas it is a generous estimate: a text left out for a little is better than two texts on each other.
 *
 * jsdom has no 2D context: a recorder stands in for it. The ruler may be kept between two calls, so each test takes the
 * module anew.
 */
import {afterEach, beforeEach, describe, expect, it, vi} from 'vitest';

const FONT = '600 11px sans-serif';

/** A canvas that measures a text as its letters times the size of the font it is set to. */
function measuringCanvas() {
    const context = {font: '10px sans-serif', measureText: (text: string) => ({width: text.length * parseFloat(/(\d+(?:\.\d+)?)px/.exec(context.font)![1])})};
    return vi.spyOn(HTMLCanvasElement.prototype, 'getContext').mockReturnValue(context as never);
}

let textWidth: (text: string, font: string) => number;

beforeEach(async () => {
    vi.resetModules();
    ({textWidth} = await import('./textWidth'));
});

afterEach(() => {
    vi.restoreAllMocks();
});

describe('textWidth', () => {
    it('is what the canvas measures, in the font it is given', () => {
        measuringCanvas();
        expect(textWidth('abcd', FONT)).toBe(44);
        expect(textWidth('ab', FONT)).toBe(22);
    });

    it('takes the font of each call, not the one of the call before', () => {
        measuringCanvas();
        expect(textWidth('abcd', FONT)).toBe(44);
        expect(textWidth('abcd', '800 20px sans-serif')).toBe(80);
        expect(textWidth('abcd', FONT)).toBe(44);
    });

    it('is a generous estimate where there is no 2D canvas', () => {
        vi.spyOn(HTMLCanvasElement.prototype, 'getContext').mockReturnValue(null);
        // A digit of a sans-serif font is about 0.56 of its size wide
        for (const text of ['1.234 €', '15,469 EUR', '99']) expect(textWidth(text, FONT), text).toBeGreaterThanOrEqual(text.length * 11 * 0.56);
        expect(textWidth('abcdefgh', FONT)).toBeGreaterThan(textWidth('abcd', FONT));
        expect(textWidth('', FONT)).toBe(0);
    });
});
