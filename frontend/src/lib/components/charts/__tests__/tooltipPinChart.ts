/**
 * A real ECharts chart in jsdom, for the tooltip-pin tests: SVG renderer, a fixed size, and pointer events fired on
 * zrender's own root, where a browser's would arrive. jsdom has no layout, so every rect is zero and `clientX`/`clientY`
 * are the chart's pixels.
 *
 * With the default option the four days sit at x = 50, 150, 250 and 350, and their box reads `a1`, `b2`, `c3`, `d4`.
 */
import {echarts} from '../echarts';

export const DAY_X = {a: 50, b: 150, c: 250, d: 350} as const;
/** A y inside the plot. */
export const PLOT_Y = 150;

/** A tooltip that follows the axis (a date chart) over four days. */
export function dayOption(extra: Record<string, unknown> = {}, values: number[] = [1, 2, 3, 4]): Record<string, unknown> {
    return {
        animation: false,
        grid: {left: 0, right: 0, top: 0, bottom: 0},
        tooltip: {trigger: 'axis', formatter: (params: Array<{name: string; value: number}>) => `${params[0].name}${params[0].value}`},
        xAxis: {type: 'category', data: ['a', 'b', 'c', 'd']},
        yAxis: {show: false, max: 10},
        series: [{type: 'bar', data: values}],
        ...extra,
    };
}

export interface PinChart {
    chart: ReturnType<typeof echarts.init>;
    element: HTMLElement;
    /** zrender's root, a child of `element`: an event stopped on `element` never reaches it. */
    root: HTMLElement;
    mouse(type: string, x: number, y?: number): void;
    /** A press and a release on the same pixel: what zrender reads as a click. */
    click(x: number, y?: number): Promise<void>;
    move(x: number, y?: number): Promise<void>;
    /** The tooltip's element, wherever it hangs; `null` before the first one. */
    box(): HTMLElement | null;
    /** What the box says, or `''` when no box is on screen. */
    shown(): string;
}

/** Lets ECharts' own timers run (the re-show after a redraw, the delayed hide). */
export function settle(ms = 30): Promise<void> {
    return new Promise((resolve) => setTimeout(resolve, ms));
}

export function pinChart(element: HTMLElement = document.body.appendChild(document.createElement('div'))): PinChart {
    const chart = echarts.init(element, null, {renderer: 'svg', width: 400, height: 300});
    const root = chart.getZr().painter.getViewportRoot() as HTMLElement;
    const mouse = (type: string, x: number, y: number = PLOT_Y): void => {
        root.dispatchEvent(new MouseEvent(type, {clientX: x, clientY: y, bubbles: true, cancelable: true}));
    };
    const box = (): HTMLElement | null => {
        const internal = chart as unknown as {getViewOfComponentModel(model: unknown): {_tooltipContent?: {el?: HTMLElement}}; getModel(): {getComponent(type: string): unknown}};
        const model = internal.getModel()?.getComponent('tooltip');
        return model ? (internal.getViewOfComponentModel(model)?._tooltipContent?.el ?? null) : null;
    };
    return {
        chart,
        element,
        root,
        mouse,
        box,
        async click(x, y) {
            mouse('mousemove', x, y);
            mouse('mousedown', x, y);
            mouse('mouseup', x, y);
            mouse('click', x, y);
            await settle();
        },
        async move(x, y) {
            mouse('mousemove', x, y);
            await settle();
        },
        shown() {
            const el = box();
            if (!el || el.style.display === 'none' || el.style.visibility === 'hidden' || el.style.opacity === '0') return '';
            return el.textContent ?? '';
        },
    };
}
