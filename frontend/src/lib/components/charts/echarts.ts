/**
 * ECharts, as the app reads it: the one module that imports the library's values. A chart takes `echarts` from here,
 * never from `'echarts'` (type-only imports from `'echarts'` stay legal).
 *
 * - **What it registers**: `echarts/core` plus only the series, the components, the feature and the renderer the charts
 *   use (the list below), never the whole library: the build carries only what is drawn. A chart that starts using a
 *   new series type or option component adds it here; a forgotten one draws an empty chart, which Vitest cannot see
 *   (its tests run on the whole library, `src/__mocks__/echartsCore.ts`), so the gallery and the E2E are the check.
 *   The gate `src/echartsImport.gate.test.ts` refuses a value import from `'echarts'` anywhere else.
 * - **The language** of what ECharts writes by itself — the month and day names of a time axis, the texts of the
 *   dataZoom, the aria description — is the interface language: {@link chartLocale}, which `chartInitOptions` passes to
 *   every `echarts.init`. The locale is handed over as ECharts' own object, not registered by name: a locale object
 *   works on any instance without a global `registerLocale` at load time, so the tests that stand a fake ECharts in for
 *   the library (`vi.mock('echarts', …)` with `init` alone) keep working. Without a locale, ECharts picks one from the
 *   browser: Chinese for a browser in Chinese, English for the rest.
 *
 * The locale is read when a chart is created: a chart already on screen keeps it until it is created again (a new
 * page, a new tab). The texts the app writes itself — axis labels through `Intl`, tooltips, legends — follow a
 * language switch at once, as before.
 *
 * @module lib/components/charts/echarts
 */
import {BarChart, CandlestickChart, CustomChart, HeatmapChart, LineChart, MapChart, PieChart, ScatterChart, TreemapChart} from 'echarts/charts';
import {AriaComponent, AxisPointerComponent, DataZoomComponent, DatasetComponent, GeoComponent, GraphicComponent, GridComponent, LegendComponent, MarkAreaComponent, MarkLineComponent, MarkPointComponent, TooltipComponent, VisualMapComponent} from 'echarts/components';
import {use} from 'echarts/core';
import {LegacyGridContainLabel} from 'echarts/features';
import {CanvasRenderer} from 'echarts/renderers';
import langEN from 'echarts/lib/i18n/langEN.js';
import langES from 'echarts/lib/i18n/langES.js';
import langFR from 'echarts/lib/i18n/langFR.js';
import langIT from 'echarts/lib/i18n/langIT.js';
import {uiLocale} from '$lib/stores/app/uiLocale';

use([
    // The series types the charts draw.
    LineChart,
    BarChart,
    ScatterChart,
    CandlestickChart,
    PieChart,
    HeatmapChart,
    TreemapChart,
    MapChart,
    CustomChart,
    // The option components; `DataZoomComponent` holds the inside and the slider zoom, `LegendComponent` the plain and
    // the scrolling legend, `VisualMapComponent` the continuous and the piecewise scale.
    GridComponent,
    TooltipComponent,
    AxisPointerComponent,
    DataZoomComponent,
    LegendComponent,
    MarkLineComponent,
    MarkAreaComponent,
    MarkPointComponent,
    VisualMapComponent,
    GraphicComponent,
    DatasetComponent,
    GeoComponent,
    AriaComponent,
    // `grid.containLabel`, which ECharts 6 keeps outside its core: without it a grid no longer makes room for its
    // axis labels, silently.
    LegacyGridContainLabel,
    // Without a renderer nothing is drawn at all.
    CanvasRenderer,
]);

// Written as one re-export, not `import * as echarts` and `export {echarts}`: under Vitest's coverage that form leaves `echarts`
// undefined in every test that reads it.
export * as echarts from 'echarts/core';
export type {ECharts, EChartsOption} from 'echarts';

/** ECharts' locale object for each interface language. */
const CHART_LOCALES = {en: langEN, it: langIT, fr: langFR, es: langES} as const;

/** ECharts' own locale object: the `locale` of `echarts.init`. */
export type ChartLocale = (typeof CHART_LOCALES)[keyof typeof CHART_LOCALES];

/** The locale of a language tag (`it`, `en-GB`, `it-CH`): by its language, English for one the app does not speak. */
export function chartLocaleFor(tag: string): ChartLocale {
    const language = tag.trim().toLowerCase().split('-')[0];
    return CHART_LOCALES[language as keyof typeof CHART_LOCALES] ?? CHART_LOCALES.en;
}

/** The locale of the interface language at this moment: what a chart created now writes its own texts in. */
export function chartLocale(): ChartLocale {
    return chartLocaleFor(uiLocale());
}
