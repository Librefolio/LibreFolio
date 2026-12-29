/**
 * What a hatch tile was drawn with, for the charts that fill a shape with one (`theme/missingHatch`). jsdom has no 2D
 * canvas, so a chart under test gets a plain colour in its place: `recordHatchTiles()` gives every canvas a context that
 * keeps its colours, and `tileColours(fill)` reads them back from the pattern the chart was handed.
 *
 * It returns what undoes it, and undoes nothing else: a chart's test file may hold other spies for its whole run.
 */
import {vi} from 'vitest';

interface Tile {
    grounds: string[];
    lines: string[];
}

const tiles = new WeakMap<object, Tile>();

export function recordHatchTiles(): () => void {
    const spy = vi.spyOn(HTMLCanvasElement.prototype, 'getContext').mockImplementation(function (this: HTMLCanvasElement) {
        const tile: Tile = {grounds: [], lines: []};
        tiles.set(this, tile);
        const context = {
            fillStyle: '',
            strokeStyle: '',
            lineWidth: 1,
            scale: () => {},
            beginPath: () => {},
            moveTo: () => {},
            lineTo: () => {},
            fillRect: () => void tile.grounds.push(context.fillStyle),
            stroke: () => void tile.lines.push(context.strokeStyle),
        };
        return context as never;
    });
    return () => spy.mockRestore();
}

/** The two colours of a repeated tile; null for a plain colour, or for no fill at all. */
export function tileColours(fill: unknown): {line: string; ground: string} | null {
    const pattern = fill as {image?: object; repeat?: string} | null | undefined;
    const tile = pattern && typeof pattern === 'object' && pattern.repeat === 'repeat' && pattern.image ? tiles.get(pattern.image) : undefined;
    if (!tile) return null;
    if (tile.grounds.length !== 1 || tile.lines.length !== 1) throw new Error(`a tile drawn with ${tile.grounds.length} grounds and ${tile.lines.length} sets of lines`);
    return {line: tile.lines[0], ground: tile.grounds[0]};
}
