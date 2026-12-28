// @vitest-environment jsdom
/**
 * missingHatch — the hatch of what is missing (GR-7b), in its two forms: a repeated tile for a canvas and a CSS background
 * for a legend. Pinned:
 * - the colours and the line's thickness are the caller's, in both forms; the CSS one takes a `var(--lf-…)` as it is;
 * - both forms share the tile (8 px) and the lean (like «/»), so the legend shows what the chart draws;
 * - with no 2D canvas the pattern is the ground colour alone;
 * - the hatch of what has no data in a chart (GR-5) is the same tile in two roles, in both forms;
 * - the empty land of a map is a lighter hatch of its own: 10 px, a thinner line, two roles of the map.
 *
 * jsdom has no 2D context: a recorder stands in for it. It follows `scale`, so a tile drawn larger than 8 px and shrunk by
 * `scaleX` / `scaleY` is measured as it shows on screen. The colours are invented, none is the app's.
 */
import {afterEach, describe, expect, it, vi} from 'vitest';
import {recordHatchTiles, tileColours} from '$test/hatchCanvas';
import {contrastRatio} from './contrast';
import {emptyLandFill, hatchBackground, hatchPattern, NO_DATA_BACKGROUND, noDataFill} from './missingHatch';
import {chartRoles, setRoleReader} from './roleColors';

const COLOURS = {line: '#a1b2c3', ground: '#0f1e2d'};
const TILE_PX = 8;

interface Segment {
    dx: number;
    dy: number;
    width: number;
    colour: string;
}

/** What was drawn on the last canvas asked for a 2D context: the filled colours, and every stroked segment, in canvas pixels. */
interface Drawn {
    fills: string[];
    segments: Segment[];
}

function recordCanvas(): Drawn {
    const drawn: Drawn = {fills: [], segments: []};
    let scale = 1;
    let from: [number, number] | null = null;
    let path: {dx: number; dy: number}[] = [];
    const context = {
        fillStyle: '',
        strokeStyle: '',
        lineWidth: 1,
        lineCap: 'butt',
        scale: (x: number) => void (scale *= x),
        save: () => {},
        restore: () => {},
        clearRect: () => {},
        fillRect: () => void drawn.fills.push(context.fillStyle),
        beginPath: () => void (path = []),
        moveTo: (x: number, y: number) => void (from = [x, y]),
        lineTo: (x: number, y: number) => {
            if (from) path.push({dx: (x - from[0]) * scale, dy: (y - from[1]) * scale});
            from = [x, y];
        },
        stroke: () => void drawn.segments.push(...path.map((segment) => ({...segment, width: context.lineWidth * scale, colour: context.strokeStyle}))),
    };
    vi.spyOn(HTMLCanvasElement.prototype, 'getContext').mockReturnValue(context as never);
    return drawn;
}

/** The pattern, drawn: a caller that got the ground colour instead has no tile to look at. */
function drawnPattern(...args: Parameters<typeof hatchPattern>) {
    const drawn = recordCanvas();
    const pattern = hatchPattern(...args);
    if (typeof pattern === 'string') throw new Error(`no tile was drawn, only the colour ${pattern}`);
    if (drawn.segments.length === 0) throw new Error('the tile has no line');
    return {pattern, drawn};
}

/** The angle of the first gradient, in degrees; a corner is read as the angle it has on a square tile. */
function leanOf(css: string): number {
    const corners: Record<string, number> = {'to bottom right': 135, 'to right bottom': 135, 'to top left': 315, 'to left top': 315};
    const corner = Object.keys(corners).find((name) => css.includes(name));
    if (corner) return corners[corner];
    const angle = css.match(/(-?\d+(?:\.\d+)?)deg/);
    if (!angle) throw new Error(`no gradient angle in «${css}»`);
    return (Number(angle[1]) + 360) % 360;
}

afterEach(() => {
    vi.restoreAllMocks();
});

describe('hatchPattern', () => {
    it('is a repeated tile that shows 8 px wide and high', () => {
        const {pattern} = drawnPattern(COLOURS);
        expect(pattern.repeat).toBe('repeat');
        expect(pattern.image).toBeInstanceOf(HTMLCanvasElement);
        expect(pattern.image.width * pattern.scaleX).toBeCloseTo(TILE_PX, 6);
        expect(pattern.image.height * pattern.scaleY).toBeCloseTo(TILE_PX, 6);
    });

    it('draws with the colours it is given: the ground filled, the lines over it', () => {
        const {drawn} = drawnPattern(COLOURS);
        expect(drawn.fills).toEqual([COLOURS.ground]);
        expect(new Set(drawn.segments.map((segment) => segment.colour))).toEqual(new Set([COLOURS.line]));

        const other = drawnPattern({line: '#112233', ground: '#445566'}).drawn;
        expect(other.fills).toEqual(['#445566']);
        expect(other.segments[0].colour).toBe('#112233');
    });

    it('draws its lines as thick as it is told, 1.5 px when it is not', () => {
        const thicknessOf = ({pattern, drawn}: ReturnType<typeof drawnPattern>) => drawn.segments.map((segment) => segment.width * pattern.scaleX);
        for (const width of thicknessOf(drawnPattern(COLOURS))) expect(width).toBeCloseTo(1.5, 6);
        for (const width of thicknessOf(drawnPattern(COLOURS, 3))) expect(width).toBeCloseTo(3, 6);
    });

    it('leans its lines like «/», at 45°', () => {
        // The canvas counts y downwards: a line going up to the right has dx and dy of opposite sign
        for (const {dx, dy} of drawnPattern(COLOURS).drawn.segments) expect(dy / dx).toBeCloseTo(-1, 6);
    });

    it('is the ground colour where there is no 2D canvas', () => {
        vi.spyOn(HTMLCanvasElement.prototype, 'getContext').mockReturnValue(null);
        expect(hatchPattern(COLOURS)).toBe(COLOURS.ground);
    });
});

describe('hatchBackground', () => {
    it('writes the colours as they are given, a role of the theme included', () => {
        for (const colours of [COLOURS, {line: 'var(--lf-invented-line)', ground: 'var(--lf-invented-ground)'}]) {
            const css = hatchBackground(colours);
            expect(css).toContain('gradient(');
            expect(css).toContain(colours.line);
            expect(css).toContain(colours.ground);
        }
    });

    it('changes with the thickness, 1.5 px when it is not told', () => {
        expect(hatchBackground(COLOURS)).toBe(hatchBackground(COLOURS, 1.5));
        expect(hatchBackground(COLOURS, 3)).not.toBe(hatchBackground(COLOURS));
    });

    it('leans like «/», as the canvas tile does', () => {
        // A gradient's lines stand across its direction: towards a bottom right corner (or back from it) they are «/»
        expect([135, 315]).toContain(leanOf(hatchBackground(COLOURS)));
    });

    it('repeats every 8 px, as the canvas tile does', () => {
        const css = hatchBackground(COLOURS);
        const lengths = [...css.matchAll(/(\d+(?:\.\d+)?)px/g)].map((match) => Number(match[1]));
        // Either a tile 8 px wide, or a repeating gradient, whose step is measured across the lines (8 px seen at 45°)
        const step = css.includes('repeating-') ? Math.max(...lengths) * Math.SQRT2 : lengths.find((length) => length === TILE_PX);
        expect(step, css).toBeCloseTo(TILE_PX, 1);
    });
});

describe('the hatch of what has no data (GR-5)', () => {
    const LINE = '--lf-cat-unclassified';
    const GROUND = '--lf-map-empty';

    afterEach(() => {
        setRoleReader(null);
    });

    it.each([false, true])('dark %s: the canvas tile is the «unclassified» neutral on the empty land', (dark) => {
        recordHatchTiles();
        const roles = chartRoles(dark);
        expect(tileColours(noDataFill(dark))).toEqual({line: roles.color(LINE), ground: roles.color(GROUND)});
    });

    it('reads its two roles on the chart’s own element', () => {
        recordHatchTiles();
        const element = document.createElement('div');
        setRoleReader((role, scope) => (scope !== element ? '' : role === LINE ? '#123456' : role === GROUND ? '#abcdef' : ''));
        expect(tileColours(noDataFill(false, element))).toEqual({line: '#123456', ground: '#abcdef'});
    });

    it('is the plain «unclassified» neutral, never the pale ground, where there is no 2D canvas', () => {
        vi.spyOn(HTMLCanvasElement.prototype, 'getContext').mockReturnValue(null);
        for (const dark of [false, true]) expect(noDataFill(dark)).toBe(chartRoles(dark).color(LINE));
    });

    it('is the same hatch in CSS, on the same two roles', () => {
        expect(NO_DATA_BACKGROUND).toBe(hatchBackground({line: `var(${LINE})`, ground: `var(${GROUND})`}));
    });

    it.each([false, true])('dark %s: its lines stand out on the card at 3:1 or more', (dark) => {
        const roles = chartRoles(dark);
        expect(contrastRatio(roles.color(LINE), roles.color('--lf-surface-card'))).toBeGreaterThanOrEqual(3);
    });
});

describe('the hatch of the empty land on a map (the designer’s sheet 12)', () => {
    const LINE = '--lf-map-hatch';
    const GROUND = '--lf-map-empty';

    afterEach(() => {
        setRoleReader(null);
    });

    it.each([false, true])('dark %s: a 10 px tile with lines of 1.1 px, in the two roles of the map', (dark) => {
        const drawn = recordCanvas();
        const fill = emptyLandFill(dark);
        if (typeof fill === 'string') throw new Error(`no tile was drawn, only the colour ${fill}`);
        const roles = chartRoles(dark);
        expect(drawn.fills).toEqual([roles.color(GROUND)]);
        expect(drawn.segments.length).toBeGreaterThan(0);
        expect(fill.image.width * fill.scaleX).toBeCloseTo(10, 6);
        expect(fill.image.height * fill.scaleY).toBeCloseTo(10, 6);
        for (const {dx, dy, width, colour} of drawn.segments) {
            expect(colour).toBe(roles.color(LINE));
            expect(width * fill.scaleX).toBeCloseTo(1.1, 6);
            expect(dy / dx).toBeCloseTo(-1, 6);
        }
    });

    it('reads its two roles on the chart’s own element', () => {
        recordHatchTiles();
        const element = document.createElement('div');
        setRoleReader((role, scope) => (scope !== element ? '' : role === LINE ? '#123456' : role === GROUND ? '#abcdef' : ''));
        expect(tileColours(emptyLandFill(false, element))).toEqual({line: '#123456', ground: '#abcdef'});
    });

    it('is the plain land where there is no 2D canvas', () => {
        vi.spyOn(HTMLCanvasElement.prototype, 'getContext').mockReturnValue(null);
        for (const dark of [false, true]) expect(emptyLandFill(dark)).toBe(chartRoles(dark).color(GROUND));
    });
});
