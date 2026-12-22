/**
 * echartsDataZoomTouchPan.ts — manual two-finger drag-to-pan bridge for "inside"
 * dataZoom charts (line/candlestick/scatter) on touch devices.
 *
 * WHY TWO FINGERS, NOT ONE (same rationale as echartsTreemapZoomGuard.ts's touch-pan
 * bridge — see that file's handleTouchPanStart doc comment for the full zrender-verified
 * background): touch-sourced pointer movement is unreliable for RoamController-driven
 * pan (`moveOnMouseMove`) on modern mobile browsers, and a browser locks in its
 * native-scroll-vs-JS-gesture decision at the START of a touch sequence, never handing
 * it back mid-gesture even once nothing is left to pan. Reserving ONE finger exclusively
 * for native page scroll (zero exceptions, zero JS involvement — this file never attaches
 * any single-finger handling) and TWO fingers for chart pan sidesteps both problems
 * identically to the treemap's own bridge. Two-finger pinch-to-zoom (already working via
 * ECharts' own dedicated pinch path) is untouched by this — this only ever shifts the
 * dataZoom window, never its width, so a real 2-finger gesture that both translates and
 * pinches at once still composes naturally.
 */
import type {ECharts} from 'echarts';
import {getChartZoomWindow, readZoomPercent} from './chartCoreHelpers';

export interface DataZoomTouchPanHandle {
    /** Detach the bridge's touch listeners. Call on chart disposal. */
    dispose: () => void;
}

/**
 * Which axes two fingers move: `x` (the default, one dataZoom over time) or `xy`, a value chart zoomed on both axes by
 * `buildXYDataZoom` — the x component first, then the y one.
 */
export interface DataZoomTouchPanOptions {
    axes?: 'x' | 'xy';
}

interface Window {
    start: number;
    end: number;
}

/** A window moved by `delta` percent, stopped at the ends of its axis without changing width. */
function shifted(zoom: Window, delta: number): Window {
    let start = zoom.start + delta;
    let end = zoom.end + delta;
    if (start < 0) {
        end -= start;
        start = 0;
    }
    if (end > 100) {
        start -= end - 100;
        end = 100;
    }
    return {start: Math.max(0, start), end: Math.min(100, end)};
}

/**
 * Attach the two-finger touch-pan bridge to a chart using "inside" dataZoom.
 *
 * @param chart The ECharts instance hosting the dataZoom.
 * @param container The DOM element to listen for touch gestures on (typically the same
 *   element passed to `echarts.init()`).
 */
export function attachDataZoomTouchPan(chart: ECharts, container: HTMLElement, options: DataZoomTouchPanOptions = {}): DataZoomTouchPanHandle {
    const both = options.axes === 'xy';
    let panState: {x: number; y: number} | null = null;

    function centroid(touches: TouchList): {x: number; y: number} {
        let x = 0;
        let y = 0;
        for (let i = 0; i < touches.length; i++) {
            x += touches[i].clientX;
            y += touches[i].clientY;
        }
        return {x: x / touches.length, y: y / touches.length};
    }

    function handleStart(e: TouchEvent) {
        panState = e.touches.length === 2 ? centroid(e.touches) : null;
    }

    /** The one dataZoom of a time chart, moved by the fingers' horizontal travel. */
    function panTime(dx: number, e: TouchEvent) {
        if (dx === 0) return;
        const zoom = getChartZoomWindow(chart);
        if (!zoom) return;
        const width = zoom.end - zoom.start;
        if (width <= 0) return;
        // Content follows the finger: dragging right reveals earlier data, i.e. the
        // visible window shifts backward (start/end decrease) — same convention as
        // ECharts' own built-in inside-dataZoom drag-pan.
        const next = shifted(zoom, -(dx / (container.clientWidth || 1)) * width);
        // Two-finger gestures never compete with native single-finger scroll, so this
        // preventDefault only ever suppresses the browser's own pinch-zoom-the-page
        // gesture — it can't block page scroll, which is exactly the point.
        e.preventDefault();
        chart.dispatchAction({type: 'dataZoom', ...next});
    }

    /** Both windows of a value chart. The y axis grows upwards: fingers going down bring higher values into view. */
    function panBoth(dx: number, dy: number, e: TouchEvent) {
        if (dx === 0 && dy === 0) return;
        const zooms = (chart.getOption()?.dataZoom ?? []) as {start?: unknown; end?: unknown}[];
        if (zooms.length < 2) return;
        const [x, y] = [readZoomPercent(zooms[0]), readZoomPercent(zooms[1])];
        e.preventDefault();
        chart.dispatchAction({
            type: 'dataZoom',
            batch: [
                {dataZoomIndex: 0, ...shifted(x, -(dx / (container.clientWidth || 1)) * (x.end - x.start))},
                {dataZoomIndex: 1, ...shifted(y, (dy / (container.clientHeight || 1)) * (y.end - y.start))},
            ],
        });
    }

    function handleMove(e: TouchEvent) {
        if (e.touches.length !== 2) {
            // Finger count changed mid-gesture (e.g. one lifted) — stop tracking rather
            // than computing a bogus delta against a stale reference point.
            panState = null;
            return;
        }
        if (!panState) return;
        const now = centroid(e.touches);
        const dx = now.x - panState.x;
        const dy = now.y - panState.y;
        panState = now;
        if (both) panBoth(dx, dy, e);
        else panTime(dx, e);
    }

    function handleEnd(e: TouchEvent) {
        // Re-arm if exactly 2 touches remain (e.g. a 3rd finger lifted back to 2);
        // otherwise stop — a drop to 0 or 1 remaining touch ends the pan gesture.
        panState = e.touches.length === 2 ? centroid(e.touches) : null;
    }

    container.addEventListener('touchstart', handleStart, {passive: true});
    container.addEventListener('touchmove', handleMove, {passive: false});
    container.addEventListener('touchend', handleEnd, {passive: true});
    container.addEventListener('touchcancel', handleEnd, {passive: true});

    return {
        dispose: () => {
            container.removeEventListener('touchstart', handleStart);
            container.removeEventListener('touchmove', handleMove);
            container.removeEventListener('touchend', handleEnd);
            container.removeEventListener('touchcancel', handleEnd);
        },
    };
}
