// @vitest-environment jsdom
/**
 * echartHost.test.ts — FS-C1: the life of an ECharts chart, written once in `createEChartHost()`.
 *
 * ## What it protects
 *
 * Every chart wired the same ~25–30 lines by hand: init, the resize watcher, the observers of the theme and of the
 * chart colours, the chart-ready signal, the first-render stability pass, and their undoing. A chart that forgets one
 * of them is not broken in a way a reader sees: it keeps the old size, keeps its light colours in the dark theme, or
 * outlives its component and goes on redrawing. These cases pin, on a fake ECharts:
 *
 * - **one creation**: a chart is created at the first drawing and reused after it, with the K-13 theme and
 *   `chartInitOptions` (canvas, density, the interface language); `data-chart-ready` is published; `setup` runs once;
 *   the stability pass runs once, after the first drawing, never before it;
 * - **size**: the watcher points at the element; a resize calls `chart.resize()`, or `onResize` in its place; before
 *   any chart, `watch()` lets the first size reach `onResizeBeforeChart`;
 * - **theme and colours**: `dark` and `colorsRevision` follow the class of `<html>` and the Designer Lab's signal, and
 *   their callbacks run;
 * - **the end**: unmounting disposes the chart, runs what `setup` gave back, stops the watcher and both observers;
 *   `dispose()` drops the chart alone, and a new element gets a new chart;
 * - **the language**: `chartLocaleFor` picks ECharts' own locale object of the interface language.
 *
 * ## What is not asserted
 *
 * Pixels and ECharts' own drawing: the fake records calls. The gallery and the E2E of each chart see the drawing.
 */
import {afterEach, beforeEach, describe, expect, it, vi} from 'vitest';

type Listener = (params?: unknown) => void;

interface FakeChart {
    dom: HTMLElement;
    initOpts: Record<string, unknown>;
    initTheme: unknown;
    listeners: Map<string, Listener[]>;
    resize: ReturnType<typeof vi.fn>;
    dispose: ReturnType<typeof vi.fn>;
    on(event: string, listener: Listener): void;
    isDisposed(): boolean;
    getDom(): HTMLElement;
    getWidth(): number;
    getHeight(): number;
}

const {charts, echartsModule, stabilityFix, pins, attachPin} = vi.hoisted(() => {
    const charts: FakeChart[] = [];
    const pins: Array<{chart: unknown; element: unknown; enabled?: unknown; dispose: ReturnType<typeof vi.fn>}> = [];
    function createFakeChart(dom: HTMLElement, theme: unknown, opts: Record<string, unknown>): FakeChart {
        let disposed = false;
        const chart: FakeChart = {
            dom,
            initOpts: opts,
            initTheme: theme,
            listeners: new Map(),
            resize: vi.fn(),
            dispose: vi.fn(() => {
                disposed = true;
            }),
            on(event, listener) {
                chart.listeners.set(event, [...(chart.listeners.get(event) ?? []), listener]);
            },
            isDisposed: () => disposed,
            getDom: () => dom,
            getWidth: () => 400,
            getHeight: () => 200,
        };
        charts.push(chart);
        return chart;
    }
    return {
        charts,
        echartsModule: {init: (dom: HTMLElement, theme: unknown, opts: Record<string, unknown>) => createFakeChart(dom, theme, opts)},
        stabilityFix: vi.fn(),
        pins,
        attachPin: vi.fn((chart: unknown, element: unknown, options: Record<string, unknown>) => {
            const pin = {chart, element, ...options, dispose: vi.fn()};
            pins.push(pin);
            return pin;
        }),
    };
});

vi.mock('echarts', () => echartsModule);
// What the pin does is its own test, on a real chart (echartsTooltipPin.test.ts); here, only the host's part.
vi.mock('./echartsTooltipPin', async (importOriginal) => ({...(await importOriginal<object>()), attachTooltipPin: attachPin}));
vi.mock('./echartsTooltipHelpers', async (importOriginal) => ({...(await importOriginal<object>()), scheduleFirstRenderStabilityFix: stabilityFix}));

import {flushSync} from 'svelte';
import {cleanup, render, screen} from '$test/component';
import {notifyChartColorsChange} from '$lib/theme/themeMode';
import langEN from 'echarts/lib/i18n/langEN.js';
import langES from 'echarts/lib/i18n/langES.js';
import langFR from 'echarts/lib/i18n/langFR.js';
import langIT from 'echarts/lib/i18n/langIT.js';
import {CHART_INIT_THEME} from './chartFont';
import {chartLocale, chartLocaleFor} from './echarts';
import type {EChartHost, EChartHostOptions} from './echartHost.svelte';
import EChartHostHarness from './__tests__/EChartHostHarness.svelte';

/** A ResizeObserver that records what it watches and lets the test fire it: jsdom has no layout. */
class FakeResizeObserver {
    static all: FakeResizeObserver[] = [];
    readonly targets: Element[] = [];
    disconnected = false;
    constructor(readonly callback: ResizeObserverCallback) {
        FakeResizeObserver.all.push(this);
    }
    observe(target: Element): void {
        this.targets.push(target);
    }
    unobserve(): void {}
    disconnect(): void {
        this.disconnected = true;
    }
    fire(): void {
        this.callback([{target: this.targets[0]} as ResizeObserverEntry], this as unknown as ResizeObserver);
    }
}

/** The observers still live. */
const liveObservers = (): FakeResizeObserver[] => FakeResizeObserver.all.filter((observer) => !observer.disconnected);

function mount(options: Partial<EChartHostOptions> = {}): {host: EChartHost; root: HTMLElement; unmount: () => void} {
    let host!: EChartHost;
    const {unmount} = render(EChartHostHarness, {props: {options: {name: 'test-chart', ...options}, onhost: (made: EChartHost) => (host = made)}});
    return {host, root: screen.getByTestId('echart-host'), unmount};
}

function chartElement(): HTMLElement {
    const element = document.createElement('div');
    document.body.appendChild(element);
    return element;
}

/** Flips the class of `<html>`, as the theme store does, and lets the MutationObserver and Svelte answer. */
async function setThemeClass(dark: boolean): Promise<void> {
    document.documentElement.classList.toggle('dark', dark);
    await Promise.resolve();
    flushSync();
}

beforeEach(() => {
    charts.length = 0;
    FakeResizeObserver.all = [];
    stabilityFix.mockClear();
    attachPin.mockClear();
    pins.length = 0;
    vi.stubGlobal('ResizeObserver', FakeResizeObserver);
    document.documentElement.classList.remove('dark');
});

afterEach(() => {
    cleanup();
    vi.unstubAllGlobals();
    document.documentElement.classList.remove('dark');
    document.body.innerHTML = '';
});

describe('createEChartHost() — one creation', () => {
    it('creates the chart at the first drawing, with the K-13 theme and chartInitOptions, and reuses it after', () => {
        const {host} = mount();
        const element = chartElement();
        const firsts: boolean[] = [];

        const first = host.draw(element, (_chart, isFirst) => {
            firsts.push(isFirst);
        });
        const second = host.draw(element, (_chart, isFirst) => {
            firsts.push(isFirst);
        });

        expect(charts).toHaveLength(1);
        expect(first).toBe(charts[0]);
        expect(second).toBe(charts[0]);
        expect(host.chart).toBe(charts[0]);
        expect(firsts).toEqual([true, false]);
        expect(charts[0].dom).toBe(element);
        expect(charts[0].initTheme).toBe(CHART_INIT_THEME);
        expect(charts[0].initOpts).toMatchObject({renderer: 'canvas', locale: chartLocale()});
        expect(typeof charts[0].initOpts.devicePixelRatio).toBe('number');
    });

    it('publishes the chart-ready signal and keeps the instance on the element', () => {
        const {host} = mount({name: () => 'named-later'});
        const element = chartElement();

        host.draw(element, () => {});

        expect(element.dataset.chartReady).toBe('false');
        expect((element as unknown as Record<string, unknown>).__lfChart).toBe(charts[0]);
        expect(charts[0].listeners.get('finished')).toHaveLength(1);
    });

    it('runs setup once per instance, and the stability pass once, after the first drawing', () => {
        const setup = vi.fn();
        const {host} = mount({setup});
        const element = chartElement();
        const order: string[] = [];
        stabilityFix.mockImplementation(() => order.push('stability'));

        host.draw(element, () => {
            order.push('draw');
        });
        host.draw(element, () => {
            order.push('draw');
        });

        expect(setup).toHaveBeenCalledTimes(1);
        expect(setup).toHaveBeenCalledWith(charts[0], element);
        expect(order).toEqual(['draw', 'stability', 'draw']);
        expect(stabilityFix).toHaveBeenCalledWith(charts[0], element, undefined);
    });

    it('a drawing that says it drew nothing (an empty state) keeps the stability pass for the first real one', () => {
        // The lot and treemap charts open empty (`chart.clear()`) and draw later: the pass belongs to the first full option.
        const {host} = mount();
        const element = chartElement();
        const order: string[] = [];
        stabilityFix.mockImplementation(() => order.push('stability'));

        host.draw(element, () => {
            order.push('empty');
            return false;
        });
        host.draw(element, () => {
            order.push('empty');
            return false;
        });
        host.draw(element, (_chart, isFirst) => {
            order.push(`draw first=${isFirst}`);
        });
        host.draw(element, () => {
            order.push('draw');
        });

        expect(charts).toHaveLength(1);
        expect(order).toEqual(['empty', 'empty', 'draw first=false', 'stability', 'draw']);
        expect(stabilityFix).toHaveBeenCalledTimes(1);
    });

    it('a new chart owes its own stability pass, even after an empty drawing of the old one', () => {
        const {host} = mount();
        const element = chartElement();
        host.draw(element, () => false);
        host.dispose();
        host.draw(element, () => {});

        expect(charts).toHaveLength(2);
        expect(stabilityFix).toHaveBeenCalledTimes(1);
        expect(stabilityFix).toHaveBeenCalledWith(charts[1], element, undefined);
    });

    it('hands afterStabilityResize to the stability pass', () => {
        const afterStabilityResize = vi.fn();
        const {host} = mount({afterStabilityResize});
        const element = chartElement();

        host.draw(element, () => {});

        expect(stabilityFix).toHaveBeenCalledWith(charts[0], element, afterStabilityResize);
    });

    it('without an element: nothing is created', () => {
        const {host} = mount();

        expect(host.draw(null, () => {})).toBeNull();
        expect(host.draw(undefined, () => {})).toBeNull();
        expect(charts).toHaveLength(0);
    });
});

describe('createEChartHost() — the details box (J-5)', () => {
    it('gives every chart its pin once, after setup, with the chart’s own say', () => {
        const order: string[] = [];
        attachPin.mockImplementationOnce((chart, element, options) => {
            order.push('pin');
            const pin = {chart, element, ...options, dispose: vi.fn()};
            pins.push(pin);
            return pin;
        });
        const tooltipPin = () => false;
        const tooltipHitTargets = () => null;
        const {host} = mount({setup: () => void order.push('setup'), tooltipPin, tooltipHitTargets});
        const element = chartElement();

        host.draw(element, () => {});
        host.draw(element, () => {});

        expect(order).toEqual(['setup', 'pin']);
        expect(pins).toHaveLength(1);
        expect(pins[0]).toMatchObject({chart: charts[0], element, enabled: tooltipPin, hitTargets: tooltipHitTargets});
        expect(host.tooltipPin).toBe(pins[0]);
    });

    it('takes the pin away with its chart, and pins the next one anew', () => {
        const {host, unmount} = mount();
        const element = chartElement();
        host.draw(element, () => {});

        host.dispose();
        expect(pins[0].dispose).toHaveBeenCalledTimes(1);
        expect(host.tooltipPin).toBeNull();

        host.draw(element, () => {});
        unmount();
        expect(pins).toHaveLength(2);
        expect(pins[1].dispose).toHaveBeenCalledTimes(1);
    });
});

describe('createEChartHost() — size', () => {
    it('watches the element of the drawing and resizes the chart', () => {
        const {host} = mount();
        const element = chartElement();
        host.draw(element, () => {});

        const [observer] = liveObservers();
        expect(observer.targets).toEqual([element]);
        observer.fire();

        expect(charts[0].resize).toHaveBeenCalledTimes(1);
    });

    it('watch(): a size before any chart reaches onResizeBeforeChart, which may draw; after it, the chart resizes', () => {
        const element = chartElement();
        let host!: EChartHost;
        const onResizeBeforeChart = vi.fn(() => host.draw(element, () => {}));
        host = mount({onResizeBeforeChart}).host;

        host.watch(element);
        const [observer] = liveObservers();
        expect(observer.targets).toEqual([element]);
        expect(charts).toHaveLength(0);

        observer.fire();
        expect(onResizeBeforeChart).toHaveBeenCalledTimes(1);
        expect(charts).toHaveLength(1);
        expect(liveObservers()).toEqual([observer]);

        observer.fire();
        expect(onResizeBeforeChart).toHaveBeenCalledTimes(1);
        expect(charts[0].resize).toHaveBeenCalledTimes(1);
    });

    it('onResize replaces the default resize, with the chart and the entry', () => {
        const onResize = vi.fn();
        const {host} = mount({onResize});
        const element = chartElement();
        host.draw(element, () => {});

        liveObservers()[0].fire();

        expect(onResize).toHaveBeenCalledWith(charts[0], expect.objectContaining({target: element}));
        expect(charts[0].resize).not.toHaveBeenCalled();
    });
});

describe('createEChartHost() — theme and colours', () => {
    it('dark follows the class of <html>, and onThemeChange runs after it', async () => {
        const seen: boolean[] = [];
        const {host, root} = mount({onThemeChange: () => seen.push(host.dark)});
        expect(root.dataset.dark).toBe('false');

        await setThemeClass(true);

        expect(host.dark).toBe(true);
        expect(root.dataset.dark).toBe('true');
        expect(seen).toEqual([true]);
    });

    it('colorsRevision moves at each colour edit of the Designer Lab, and onColorsChange runs', () => {
        const onColorsChange = vi.fn();
        const {host, root} = mount({onColorsChange});

        notifyChartColorsChange();
        flushSync();

        expect(host.colorsRevision).toBe(1);
        expect(root.dataset.colorsRevision).toBe('1');
        expect(onColorsChange).toHaveBeenCalledTimes(1);
    });
});

describe('createEChartHost() — the end', () => {
    it('unmounting disposes the chart, undoes setup, stops the watcher and both observers', async () => {
        const undo = vi.fn();
        const onThemeChange = vi.fn();
        const onColorsChange = vi.fn();
        const {host, unmount} = mount({setup: () => undo, onThemeChange, onColorsChange});
        host.draw(chartElement(), () => {});

        unmount();

        expect(charts[0].dispose).toHaveBeenCalledTimes(1);
        expect(undo).toHaveBeenCalledTimes(1);
        expect(liveObservers()).toEqual([]);
        expect(host.chart).toBeNull();
        expect('__lfChart' in charts[0].dom, 'the element still holds the disposed chart').toBe(false);
        await setThemeClass(true);
        notifyChartColorsChange();
        expect(onThemeChange).not.toHaveBeenCalled();
        expect(onColorsChange).not.toHaveBeenCalled();
    });

    it('dispose() drops the chart alone: the next drawing creates a new one, the observers stay', async () => {
        const undo = vi.fn();
        const onThemeChange = vi.fn();
        const {host} = mount({setup: () => undo, onThemeChange});
        const element = chartElement();
        host.draw(element, () => {});

        host.dispose();
        expect(charts[0].dispose).toHaveBeenCalledTimes(1);
        expect(undo).toHaveBeenCalledTimes(1);
        expect(host.chart).toBeNull();

        const firsts: boolean[] = [];
        host.draw(element, (_chart, isFirst) => {
            firsts.push(isFirst);
        });
        expect(charts).toHaveLength(2);
        expect(firsts).toEqual([true]);
        await setThemeClass(true);
        expect(onThemeChange).toHaveBeenCalledTimes(1);
    });

    it('a new element gets a new chart: the one on the old element is disposed', () => {
        const {host} = mount();
        const before = chartElement();
        const after = chartElement();

        host.draw(before, () => {});
        host.draw(after, () => {});

        expect(charts).toHaveLength(2);
        expect(charts[0].dispose).toHaveBeenCalledTimes(1);
        expect(charts[1].dom).toBe(after);
        expect(liveObservers().flatMap((observer) => observer.targets)).toEqual([after]);
    });

    it('watch() on a new element lets the chart on the old one go: its first size draws there, never resizes a chart off the page', () => {
        // A chart re-rendered on a new element that has no size yet (a tab hidden, the line/candle switch) watches it and
        // waits. The chart on the old element must not answer that size: resized there, it would leave the new one blank.
        const before = chartElement();
        const after = chartElement();
        let host!: EChartHost;
        const onResize = vi.fn();
        const onResizeBeforeChart = vi.fn(() => host.draw(after, () => {}));
        host = mount({onResize, onResizeBeforeChart}).host;
        host.draw(before, () => {});

        host.watch(after);
        expect(charts[0].dispose, 'the chart on the old element is disposed').toHaveBeenCalledTimes(1);
        expect(host.chart).toBeNull();

        const [observer] = liveObservers();
        expect(observer.targets).toEqual([after]);
        observer.fire();
        expect(onResize, 'the size of the new element reaches no chart of the old one').not.toHaveBeenCalled();
        expect(onResizeBeforeChart).toHaveBeenCalledTimes(1);
        expect(charts).toHaveLength(2);
        expect(charts[1].dom).toBe(after);
    });

    it('watch() on the element of the chart keeps the chart', () => {
        const {host} = mount();
        const element = chartElement();
        host.draw(element, () => {});

        host.watch(element);

        expect(charts[0].dispose).not.toHaveBeenCalled();
        expect(host.chart).toBe(charts[0]);
    });
});

describe('chartLocaleFor() — ECharts writes its own texts in the interface language', () => {
    it.each([
        ['en', langEN],
        ['en-GB', langEN],
        ['it', langIT],
        ['it-CH', langIT],
        ['fr', langFR],
        ['es', langES],
        ['de', langEN],
        ['zh-CN', langEN],
    ])('%s → its locale object', (tag, expected) => {
        expect(chartLocaleFor(tag)).toBe(expected);
    });
});
