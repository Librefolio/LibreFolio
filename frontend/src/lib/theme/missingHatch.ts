/**
 * The diagonal hatch of what is missing (design system, «What is missing is not a category»): one drawing in two forms, a
 * pattern for a canvas and a CSS background for the HTML beside it (a legend, a bar), so the two read as the same thing.
 *
 * - The same tile and the same lean in both: lines like «/», one per tile, on a ground.
 * - The colours come from the caller, resolved for a canvas ({@link missingHatchOf}) or as roles for CSS
 *   ({@link missingHatchOfRole}); the shares of the colour are the same. No colour is written here.
 * - Where there is no 2D canvas (a unit test) the pattern is its ground alone.
 * - What has no data in a chart of categories or on a map — «No data» among the sectors, a country nobody holds — is one
 *   hatch with two roles of its own (the designer's round 5, D11 and D12): {@link noDataFill} on a canvas,
 *   {@link NO_DATA_BACKGROUND} in HTML. Its line reaches 3:1 on the card. «Other» is a category, never hatched.
 *
 * @module lib/theme/missingHatch
 */
import {mixOklab} from './chartShades';
import {chartRoles} from './roleColors';

export interface HatchColours {
    line: string;
    ground: string;
}

/** What a canvas fill takes: ECharts repeats the image, drawn at twice its size so that it stays sharp. */
export interface HatchPattern {
    image: HTMLCanvasElement;
    repeat: 'repeat';
    scaleX: number;
    scaleY: number;
}

/** The side of the square that repeats. */
const HATCH_TILE_PX = 8;
/** The thickness of a line, when the caller asks for none. */
const HATCH_LINE_PX = 1.5;

/** How much of the colour is in the line and in the ground; the rest is the card. */
const LINE_SHARE = 0.45;
const GROUND_SHARE = 0.08;
/** The tile is drawn at this many times its size. */
const SHARPNESS = 2;

/** The hatch of a thing drawn in `colour` on `card`, both resolved: for a canvas. */
export function missingHatchOf(colour: string, card: string): HatchColours {
    return {line: mixOklab(card, colour, LINE_SHARE), ground: mixOklab(card, colour, GROUND_SHARE)};
}

/** The same hatch for CSS, from the role of the colour (`--lf-cat-stock`). */
export function missingHatchOfRole(role: `--lf-${string}`): HatchColours {
    const share = (amount: number) => `color-mix(in oklab, var(${role}) ${amount * 100}%, var(--lf-surface-card))`;
    return {line: share(LINE_SHARE), ground: share(GROUND_SHARE)};
}

/** The hatch as the fill of a canvas shape; the ground alone where there is no 2D canvas. */
export function hatchPattern({line, ground}: HatchColours, thickness: number = HATCH_LINE_PX): HatchPattern | string {
    if (typeof document === 'undefined') return ground;
    const image = document.createElement('canvas');
    const context = image.getContext('2d');
    if (!context) return ground;
    image.width = image.height = HATCH_TILE_PX * SHARPNESS;
    context.scale(SHARPNESS, SHARPNESS);
    context.fillStyle = ground;
    context.fillRect(0, 0, HATCH_TILE_PX, HATCH_TILE_PX);
    context.strokeStyle = line;
    context.lineWidth = thickness;
    context.beginPath();
    // The line of the tile and the corners its two neighbours leave in it.
    for (const start of [-HATCH_TILE_PX, 0, HATCH_TILE_PX]) {
        context.moveTo(start, HATCH_TILE_PX);
        context.lineTo(start + HATCH_TILE_PX, 0);
    }
    context.stroke();
    return {image, repeat: 'repeat', scaleX: 1 / SHARPNESS, scaleY: 1 / SHARPNESS};
}

/** The hatch as a CSS `background`: the lines are as far apart as the tile's, measured across them. */
export function hatchBackground({line, ground}: HatchColours, thickness: number = HATCH_LINE_PX): string {
    const period = Number((HATCH_TILE_PX / Math.SQRT2).toFixed(3));
    return `repeating-linear-gradient(135deg, ${line} 0 ${thickness}px, ${ground} ${thickness}px ${period}px)`;
}

/**
 * The fill of what has no data in a chart or a map, read on the chart's own element: the neutral of «unclassified» over the
 * empty land. Where there is no 2D canvas it is the neutral alone, the colour the thing is known by.
 */
export function noDataFill(dark: boolean, scope?: Element | null): HatchPattern | string {
    const roles = chartRoles(dark, scope);
    const line = roles.color('--lf-cat-unclassified');
    const fill = hatchPattern({line, ground: roles.color('--lf-map-empty')});
    return typeof fill === 'string' ? line : fill;
}

/** The same hatch as a CSS `background`: a legend, the dot of a tooltip. */
export const NO_DATA_BACKGROUND = hatchBackground({line: 'var(--lf-cat-unclassified)', ground: 'var(--lf-map-empty)'});
