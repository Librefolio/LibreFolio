/**
 * The life of one ECharts chart in a component, written once: what every chart wired by hand, ~25–30 lines each.
 *
 * - **Creation**, at the first {@link EChartHost.draw}: `echarts.init(element, CHART_INIT_THEME,
 *   chartInitOptions(element))` — the theme of K-13, the density and the interface language of `chartPixelRatio.ts` —
 *   then the `data-chart-ready` signal (`attachChartReady`) and the component's own handlers (`setup`, once per
 *   instance). After the first drawing, the first-render stability pass (`scheduleFirstRenderStabilityFix`), as its
 *   doc asks: once, right after the first full `setOption`.
 * - **Size**: one resize watcher (`createResizeWatcher`), pointed at the element of each drawing; by default it calls
 *   `chart.resize()`.
 * - **Theme and colours**: `dark` follows the class of `<html>` (`onThemeClassChange`) and `colorsRevision` counts the
 *   Designer Lab's colour edits (`onChartColorsChange`, contract C4). Both are runes: a `$derived` or an `$effect` that
 *   reads them redraws. `onThemeChange` and `onColorsChange` are for a chart that redraws by hand instead.
 * - **The end**: when the component goes away, the observers are disconnected, the watcher too, and the chart is
 *   disposed with whatever `setup` gave back to undo. {@link EChartHost.dispose} drops the chart alone, for a component
 *   that removes its element (an empty state): the next drawing creates a new one.
 *
 * Call {@link createEChartHost} while the component initialises (its `<script>`): it registers its own `onMount`.
 *
 * @module lib/components/charts/echartHost
 */
import {onMount} from 'svelte';
import {attachChartReady} from '$lib/utils/chartReady';
import {createResizeWatcher} from '$lib/utils/core/resizeWatcher';
import {isDarkTheme, onChartColorsChange, onThemeClassChange} from '$lib/theme/themeMode';
import {CHART_INIT_THEME} from './chartFont';
import {chartInitOptions} from './chartPixelRatio';
import {echarts, type ECharts} from './echarts';
import {scheduleFirstRenderStabilityFix} from './echartsTooltipHelpers';

export interface EChartHostOptions {
    /** The chart's name in the `chart.rendered` event of `attachChartReady`; a function when it follows a prop. */
    name: string | (() => string);
    /**
     * Once per instance, right after its creation: the chart's handlers (`chart.on`, touch helpers). What it returns
     * runs when that instance is disposed.
     */
    setup?: (chart: ECharts, element: HTMLElement) => void | (() => void);
    /** The element changed size. Without it, `chart.resize()`. */
    onResize?: (chart: ECharts, entry?: ResizeObserverEntry) => void;
    /** The class of `<html>` changed, after `dark` was read again: for a chart that redraws by hand. */
    onThemeChange?: () => void;
    /** The chart colours changed without a theme switch, after `colorsRevision` moved: for a chart that redraws by hand. */
    onColorsChange?: () => void;
}

export interface EChartHost {
    /** Whether the page shows the dark theme. Reactive. */
    readonly dark: boolean;
    /** Moves at each colour edit of the Designer Lab (C4): read it where the option is built. Reactive. */
    readonly colorsRevision: number;
    /** The chart, once drawn; `null` before and after {@link dispose}. Not reactive. */
    readonly chart: ECharts | null;
    /**
     * Draws on `element`: creates the chart there if there is none (or if the element is a new one), points the resize
     * watcher at it, and hands the chart to `apply` — `first` is true for a new chart. Returns the chart, or `null`
     * without an element.
     */
    draw(element: HTMLElement | null | undefined, apply: (chart: ECharts, first: boolean) => void): ECharts | null;
    /** Disposes the chart (and what its `setup` gave back) and keeps the rest: the next {@link draw} creates a new one. */
    dispose(): void;
}

export function createEChartHost(options: EChartHostOptions): EChartHost {
    let dark = $state(isDarkTheme());
    let colorsRevision = $state(0);
    let chart: ECharts | null = null;
    let element: HTMLElement | null = null;
    let undoSetup: (() => void) | null = null;

    const resizeWatcher = createResizeWatcher((entry) => {
        if (!chart || chart.isDisposed()) return;
        if (options.onResize) options.onResize(chart, entry);
        else chart.resize();
    });

    const nameOf = (): string => (typeof options.name === 'function' ? options.name() : options.name);

    function dispose(): void {
        const undo = undoSetup;
        undoSetup = null;
        undo?.();
        chart?.dispose();
        chart = null;
        element = null;
    }

    onMount(() => {
        dark = isDarkTheme();
        const themeObserver = onThemeClassChange(() => {
            dark = isDarkTheme();
            options.onThemeChange?.();
        });
        const chartColors = onChartColorsChange(() => {
            colorsRevision += 1;
            options.onColorsChange?.();
        });
        return () => {
            themeObserver.disconnect();
            chartColors.disconnect();
            resizeWatcher.disconnect();
            dispose();
        };
    });

    return {
        get dark() {
            return dark;
        },
        get colorsRevision() {
            return colorsRevision;
        },
        get chart() {
            return chart;
        },
        draw(target, apply) {
            if (!target) return null;
            // Svelte may replace the element (a keyed block, an empty state in between): a chart left on the old one
            // would draw into a node no longer in the page, blank and without an error.
            if (chart && element !== target) dispose();
            const first = !chart;
            if (!chart) {
                chart = echarts.init(target, CHART_INIT_THEME, chartInitOptions(target));
                element = target;
                attachChartReady(chart, target, nameOf());
                undoSetup = options.setup?.(chart, target) ?? null;
            }
            resizeWatcher.observe(target);
            const drawn = chart;
            apply(drawn, first);
            if (first && chart === drawn) scheduleFirstRenderStabilityFix(drawn, target);
            return drawn;
        },
        dispose,
    };
}
