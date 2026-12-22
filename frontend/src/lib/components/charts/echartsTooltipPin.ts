/**
 * J-5: a click or a tap keeps a chart's details box where it is (developer, 22/12/2026).
 *
 * `createEChartHost()` attaches it to every chart. Until a click, nothing changes: the box follows the mouse and leaves
 * with it. After one, it stays, with a green outline:
 *
 * - **let go** at a second click on the same point, a click on an empty spot, a press outside the chart, `Esc` (which
 *   stops there, so a dialog around the chart stays open), a drag, a zoom or a pan, two fingers, a new size of the
 *   chart, and, for a box hung on the page, a scroll. A click on another point moves it there;
 * - **the wheel** lets go only where it zooms the chart; elsewhere the page scrolls and the box stays;
 * - **the app still rules**: when it hides the box, or opens it elsewhere (a pointed table row), the pin is gone;
 * - **hit targets drawn in HTML** (the lot Gantt's bars) send ECharts no click: the chart names their layer
 *   (`hitTargets`, so a press there is its own), hands each click to `hit()`, and reopens a kept box with `keep()`.
 *
 * The chart's option is never touched, so redraws, new data and the theme work as before, and a pinned box shows the new
 * figures. Pointer and finger are held back on the chart's element, in the capture phase, before ECharts hears them; a
 * listener of the chart's own that must still hear a finger while the box is pinned listens in the capture phase too.
 *
 * Proven on a real ECharts (`echartsTooltipPin.test.ts`): how a box opened by the app differs from one opened by the
 * mouse, and where its element is. Both lean on ECharts internals, which the test watches across upgrades.
 *
 * @module lib/components/charts/echartsTooltipPin
 */
import './echartsTooltipPin.css';
import type {ECharts} from 'echarts';

/**
 * A click on another point while pinned moves the box there; `false` makes it only let go, and the next click pins. The
 * developer's answer of 22/12 did not word it: this is our proposal, told to them as open to a veto.
 */
const CLICK_ELSEWHERE_MOVES: boolean = true;
/** Two clicks this close are the same point. */
const SAME_POINT_PX = 8;
/** After a touch, the mouse events a browser makes up for it; zrender ignores them this long too. */
const MADE_UP_MOUSE_MS = 700;

export interface TooltipPinOptions {
    /** `false` while the chart's clicks mean something a pinned box would be in the way of (the measure mode). */
    enabled?: () => boolean;
    /** See {@link CLICK_ELSEWHERE_MOVES}. */
    clickElsewhereMoves?: boolean;
    /** Where the chart draws hit targets of its own in HTML, outside its element: a press there is not one outside. */
    hitTargets?: () => Element | null | undefined;
}

export interface TooltipPin {
    readonly pinned: boolean;
    /**
     * A click on a hit target drawn in HTML, which ECharts never hears: `show` opens its box, kept by the same rule as a
     * click on the chart. The same `target` twice lets go.
     */
    hit(target: string, show: () => void): void;
    /** Runs `show`, the app opening the pinned box again after a redraw, without letting go of it. */
    keep(show: () => void): void;
    /** Lets go and hides the box. */
    release(): void;
    /** Removes everything it attached. */
    dispose(): void;
}

interface Point {
    x: number;
    y: number;
}

interface Pinned {
    at: Point | null;
    /** The hit target that pinned it ({@link TooltipPin.hit}). */
    target?: string;
    box: HTMLElement;
    size: string;
    zoom: string;
    wheelZooms: boolean;
}

/** The parts of the option the pin reads, as `getOption()` returns them: every component in an array. */
interface PinOption {
    dataZoom?: Array<{type?: string; start?: number; end?: number; disabled?: boolean; zoomOnMouseWheel?: unknown}>;
    series?: Array<{roam?: unknown}>;
    geo?: Array<{roam?: unknown}>;
}

/** ECharts keeps the box's element to itself: its tooltip view holds it, wherever it hangs (the chart or the page). */
interface TooltipInternals {
    getModel?: () => {getComponent(type: string): unknown} | undefined;
    getViewOfComponentModel?: (model: unknown) => {_tooltipContent?: {el?: HTMLElement | null}} | undefined;
}

/** Whether the chart on `element` has its box pinned: the 3-second hide after a touch leaves a pinned one alone. */
export function isTooltipPinned(element: Element): boolean {
    return (element as HTMLElement).dataset?.tooltipPinned === 'true';
}

/** Whether the wheel zooms this chart: an inside zoom that takes it, or a map or treemap that roams with it. */
function wheelZoomsIt(option: PinOption): boolean {
    const zoom = (option.dataZoom ?? []).some((entry) => entry.type === 'inside' && entry.zoomOnMouseWheel !== false && !entry.disabled);
    return zoom || [...(option.series ?? []), ...(option.geo ?? [])].some((entry) => entry.roam === true || entry.roam === 'scale' || entry.roam === 'zoom');
}

const zoomOf = (option: PinOption): string => JSON.stringify((option.dataZoom ?? []).map((entry) => [entry.start, entry.end]));

export function attachTooltipPin(chart: ECharts, element: HTMLElement, options: TooltipPinOptions = {}): TooltipPin {
    const enabled = options.enabled ?? (() => true);
    const moves = options.clickElsewhereMoves ?? CLICK_ELSEWHERE_MOVES;
    let pinned: Pinned | null = null;
    /** The pin a press lifted, until the click that follows says what the press meant; a drag makes no click. */
    let pressed: Pinned | null = null;
    /** Whether ECharts last said it shows a box. */
    let shown = false;
    let touchSeen = -Infinity;
    /** The finger down now is kept away from ECharts. */
    let held = false;
    let twoFingers = false;
    let clickTimer: ReturnType<typeof setTimeout> | undefined;
    let hideTimer: ReturnType<typeof setTimeout> | undefined;
    let disposed = false;

    const option = (): PinOption => (chart.getOption?.() ?? {}) as PinOption;
    const size = (): string => `${chart.getWidth?.()}x${chart.getHeight?.()}`;
    const madeUp = (): boolean => performance.now() - touchSeen < MADE_UP_MOUSE_MS;

    // What can move a pinned box's point away from under it. Listened to only while something is pinned.
    const whilePinned: Array<[string, () => void]> = [
        // A redraw restores the zoom it found: only a zoom that moved counts.
        [
            'datazoom',
            () => {
                if (pinned && zoomOf(option()) !== pinned.zoom) close();
            },
        ],
        ['georoam', () => close()],
        ['legendselectchanged', () => close()],
        // Drawn again: a new size moves the point, and a rebuilt tooltip has a new element.
        [
            'finished',
            () => {
                if (!pinned) return;
                if (size() !== pinned.size) return close();
                const box = tooltipBox();
                if (box) mark(box);
            },
        ],
    ];

    function tooltipBox(): HTMLElement | null {
        const internal = chart as unknown as TooltipInternals;
        const model = internal.getModel?.()?.getComponent('tooltip');
        return model ? (internal.getViewOfComponentModel?.(model)?._tooltipContent?.el ?? null) : null;
    }

    /** The mark the outline is drawn from. An attribute: ECharts rewrites the box's style and class at each show. */
    function mark(box: HTMLElement): void {
        if (!pinned) return;
        if (pinned.box !== box) pinned.box.removeAttribute('data-lf-pinned');
        pinned.box = box;
        box.setAttribute('data-lf-pinned', '');
    }

    /** Forgets the pin and leaves the box as it is: it follows the mouse again. */
    function unpin(): void {
        if (!pinned) return;
        pinned.box.removeAttribute('data-lf-pinned');
        pinned = null;
        delete element.dataset.tooltipPinned;
        document.removeEventListener('mousedown', onOutsidePress, true);
        document.removeEventListener('keydown', onKey, true);
        window.removeEventListener('scroll', onScroll, true);
        if (!chart.isDisposed()) for (const [event, listener] of whilePinned) chart.off?.(event, listener);
    }

    /** Lets go and hides the box. */
    function close(): void {
        unpin();
        if (!chart.isDisposed()) chart.dispatchAction({type: 'hideTip'});
    }

    function pin(at: Point | null, target?: string): void {
        const box = shown ? tooltipBox() : null;
        unpin();
        if (!box) return;
        const drawn = option();
        pinned = {at, target, box, size: size(), zoom: zoomOf(drawn), wheelZooms: wheelZoomsIt(drawn)};
        mark(box);
        element.dataset.tooltipPinned = 'true';
        document.addEventListener('mousedown', onOutsidePress, true);
        document.addEventListener('keydown', onKey, true);
        window.addEventListener('scroll', onScroll, {capture: true, passive: true});
        for (const [event, listener] of whilePinned) chart.on?.(event, listener);
    }

    /** Whether the box is pinned and stays so: a chart that now says no lets go. */
    function holding(): boolean {
        if (pinned && !enabled()) unpin();
        return pinned !== null;
    }

    function onOutsidePress(event: Event): void {
        const target = event.target as Node;
        if (element.contains(target) || pinned?.box.contains(target) || options.hitTargets?.()?.contains(target)) return;
        close();
    }

    function onKey(event: KeyboardEvent): void {
        if (event.key !== 'Escape') return;
        event.stopPropagation();
        close();
    }

    /** A box hung on the page stays where it is while the chart scrolls away from under it. */
    function onScroll(): void {
        if (pinned && !element.contains(pinned.box)) close();
    }

    function onPointer(event: Event): void {
        if (holding()) event.stopImmediatePropagation();
    }

    function onTouch(event: Event): void {
        if ((event as TouchEvent).touches.length > 1) {
            twoFingers = true;
            held = false;
            touchSeen = performance.now();
            if (pinned) close();
            return;
        }
        // Decided as the finger lands. A second tap right after the first (a double tap) passes.
        if (event.type === 'touchstart') {
            twoFingers = false;
            held = holding() && !madeUp();
        }
        if (held) event.stopImmediatePropagation();
        else touchSeen = performance.now();
    }

    function onMouseDown(event: Event): void {
        pressed = null;
        if (!pinned || madeUp() || pinned.box.contains(event.target as Node)) return;
        pressed = pinned;
        unpin();
    }

    /** Where the wheel does not zoom the chart, ECharts must not hear it: it would move or drop the box. */
    function onWheel(event: Event): void {
        if (!holding()) return;
        if (pinned!.wheelZooms) close();
        else event.stopImmediatePropagation();
    }

    function onClick(event: {offsetX: number; offsetY: number}): void {
        if (disposed || twoFingers || !enabled()) return;
        const at = {x: event.offsetX, y: event.offsetY};
        const was = pressed ?? pinned;
        pressed = null;
        clearTimeout(clickTimer);
        // After ECharts has shown (or dropped) the box for this click.
        clickTimer = setTimeout(() => {
            if (disposed || chart.isDisposed()) return;
            const same = was?.at != null && Math.hypot(was.at.x - at.x, was.at.y - at.y) <= SAME_POINT_PX;
            if (was && (same || !moves)) close();
            else pin(at);
        }, 0);
    }

    const elementListeners: Array<[string, (event: Event) => void]> = [
        ...['mousemove', 'mouseout', 'pointermove', 'pointerout'].map((type): [string, (event: Event) => void] => [type, onPointer]),
        ...['touchstart', 'touchmove', 'touchend', 'touchcancel'].map((type): [string, (event: Event) => void] => [type, onTouch]),
        ['mousedown', onMouseDown],
        ['wheel', onWheel],
        ['mousewheel', onWheel],
    ];
    for (const [type, listener] of elementListeners) element.addEventListener(type, listener, {capture: true, passive: true});

    chart.getZr?.()?.on?.('click', onClick);
    // An event the box raises itself says who raised it (`from`, or `escapeConnect` for the axis); one the app dispatches
    // does neither.
    chart.on?.('showtip', (event: unknown) => {
        shown = true;
        if (!pinned) return;
        const {from, escapeConnect} = event as {from?: string; escapeConnect?: boolean};
        const box = from || escapeConnect ? tooltipBox() : null;
        if (box) mark(box);
        else unpin();
    });
    // A redraw hides and shows the box in one go: only one that stays hidden is let go.
    chart.on?.('hidetip', () => {
        shown = false;
        clearTimeout(hideTimer);
        hideTimer = setTimeout(() => {
            if (!shown) unpin();
        }, 0);
    });
    return {
        get pinned() {
            return pinned !== null;
        },
        hit(target, show) {
            const was = enabled() ? pinned : null;
            if (was && (was.target === target || !moves)) return close();
            show();
            if (enabled()) pin(null, target);
        },
        keep(show) {
            const was = pinned;
            show();
            if (was) pin(was.at, was.target);
        },
        release() {
            if (pinned) close();
        },
        dispose() {
            disposed = true;
            clearTimeout(clickTimer);
            clearTimeout(hideTimer);
            unpin();
            for (const [type, listener] of elementListeners) element.removeEventListener(type, listener, true);
        },
    };
}
