/**
 * textWidth — how wide a text is as a canvas writes it, in pixels: a chart asks before it decides whether a text fits beside
 * another one.
 *
 * @module lib/components/charts/textWidth
 */

/** The width taken for a letter where there is no canvas to measure with: generous, so a text is left out rather than overlapped. */
const LETTER_PX = 6.5;

let ruler: CanvasRenderingContext2D | null = null;

/** The width of `text` written in `font` (a CSS font: `600 11px sans-serif`). */
export function textWidth(text: string, font: string): number {
    ruler ??= document.createElement('canvas').getContext('2d');
    if (!ruler) return text.length * LETTER_PX;
    ruler.font = font;
    return ruler.measureText(text).width;
}
