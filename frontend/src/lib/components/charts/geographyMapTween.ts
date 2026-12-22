/**
 * The world map's values, moving from what is drawn to what is new.
 *
 * ECharts cannot animate the colours of a map: every `setOption` throws its regions away and makes them again. So the
 * change is drawn frame by frame — each frame hands `paint` the values in between, and the end of the colour scale with
 * them.
 *
 * @module components/charts/geographyMapTween
 */
import type {ChoroplethPoint} from './geographyMapHelpers';

/** What one drawing of the map shows. */
export interface MapFrame {
    points: ChoroplethPoint[];
    /** The end of the colour scale. */
    max: number;
}

interface MapTween {
    /**
     * Draws `target`: at once when it is the first one or `animate` is false, over the duration otherwise, starting from
     * what is drawn. The same target again redraws what is on screen (a theme, a language), and a movement goes on.
     */
    show(target: MapFrame, animate: boolean): void;
    /** No frame is drawn any more. */
    stop(): void;
}

function sameFrame(a: MapFrame, b: MapFrame): boolean {
    if (a.max !== b.max || a.points.length !== b.points.length) return false;
    const values = new Map(a.points.map((point) => [point.name, point.value]));
    return b.points.every((point) => values.get(point.name) === point.value);
}

/** The frame `share` (0–1) of the way. A country on one side only comes from nothing, or goes to it. */
function between(from: MapFrame, to: MapFrame, share: number): MapFrame {
    const before = new Map(from.points.map((point) => [point.name, point.value]));
    const after = new Map(to.points.map((point) => [point.name, point.value]));
    const points: ChoroplethPoint[] = [];
    for (const name of new Set([...after.keys(), ...before.keys()])) {
        const start = before.get(name) ?? 0;
        const value = start + ((after.get(name) ?? 0) - start) * share;
        if (value > 0) points.push({name, value});
    }
    return {points, max: from.max + (to.max - from.max) * share};
}

/** The curve of the other charts' updates (`cubicOut`). */
const easeOut = (progress: number): number => 1 - (1 - progress) ** 3;

export function createMapTween(paint: (frame: MapFrame) => void, durationMs: number): MapTween {
    let goal: MapFrame | null = null;
    let painted: MapFrame | null = null;
    let handle: number | null = null;
    let stopped = false;

    function draw(frame: MapFrame): void {
        painted = frame;
        paint(frame);
    }

    function cancel(): void {
        if (handle !== null) cancelAnimationFrame(handle);
        handle = null;
    }

    return {
        show(target, animate) {
            if (stopped) return;
            if (goal && painted && sameFrame(goal, target)) {
                paint(painted);
                return;
            }
            goal = target;
            cancel();
            const from = painted;
            if (!from || !animate) {
                draw(target);
                return;
            }
            // The clock is the frames' own: it starts at the first one.
            let start: number | null = null;
            const step = (now: number) => {
                start ??= now;
                const progress = Math.min(1, (now - start) / durationMs);
                handle = progress < 1 ? requestAnimationFrame(step) : null;
                draw(progress < 1 ? between(from, target, easeOut(progress)) : target);
            };
            handle = requestAnimationFrame(step);
        },
        stop() {
            stopped = true;
            cancel();
        },
    };
}
