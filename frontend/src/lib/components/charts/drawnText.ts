/**
 * Text drawn by hand on a chart: what a custom series' `renderItem` or a `graphic` element hands to the drawing library
 * (zrender) as a `text`.
 *
 * ECharts' own labels (`axisLabel`, `label`, `legend`…) name a text's colour `color` and take the chart's font on their own. A
 * drawn text does neither: zrender reads `fill` and ignores `color`, so the text comes out black in both themes, and it knows
 * nothing of the chart's font. The pieces of a rich text (`rich`) do not inherit from the text around them either.
 *
 * @module lib/components/charts/drawnText
 */
import {CHART_FONT_FAMILY} from './chartFont';

/** A rich style as ECharts' labels write it. */
export type LabelRich = Record<string, {color: string} & Record<string, unknown>>;

/** The same rich styles for a drawn text: each piece with its colour as `fill`, in the font of the charts. */
export function drawnRich(rich: LabelRich): Record<string, {fill: string; fontFamily: string} & Record<string, unknown>> {
    return Object.fromEntries(Object.entries(rich).map(([name, {color, ...style}]) => [name, {fontFamily: CHART_FONT_FAMILY, ...style, fill: color}]));
}
