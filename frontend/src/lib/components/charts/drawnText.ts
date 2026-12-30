/**
 * Text drawn by hand on a chart: what a custom series' `renderItem` or a `graphic` element hands to the drawing library
 * (zrender) as a `text`. Every such text is written with `drawnText` (gate `src/drawnChartText.gate.test.ts`).
 *
 * ECharts' own labels (`axisLabel`, `label`, `legend`…) name a text's colour `color` and take the chart's font on their own. A
 * drawn text does neither: zrender reads `fill` and ignores `color`, so the text comes out black in both themes, and it knows
 * nothing of the chart's font. The pieces of a rich text (`rich`) do not inherit the font of the text around them either.
 *
 * @module lib/components/charts/drawnText
 */
import {CHART_FONT_FAMILY} from './chartFont';

/** A rich style as ECharts' labels write it, so one table serves a label and a drawn text. */
export type LabelRich = Record<string, {color: string} & Record<string, unknown>>;

/** A drawn text's style: the colour is asked for, the font is the charts' unless `font` (a whole CSS font) says it. */
export type DrawnTextStyle = {text: string; fill: string; rich?: LabelRich; font?: string; color?: never; fontFamily?: never} & Record<string, unknown>;

/** The rich styles of a label for a drawn text: each piece with its colour as `fill`, in the font of the charts. */
export function drawnRich(rich: LabelRich): Record<string, {fill: string; fontFamily: string} & Record<string, unknown>> {
    return Object.fromEntries(Object.entries(rich).map(([name, {color, ...style}]) => [name, {fontFamily: CHART_FONT_FAMILY, ...style, fill: color}]));
}

/** A text drawn by hand; `element` holds what is not its style: its place, `silent`, the cursor… */
export function drawnText({rich, ...style}: DrawnTextStyle, element: Record<string, unknown> = {}) {
    // zrender builds the font from its parts as soon as one of them is there, and forgets `font`: never both.
    const font = style.font === undefined ? {fontFamily: CHART_FONT_FAMILY} : {};
    return {type: 'text' as const, ...element, style: {...font, ...style, ...(rich ? {rich: drawnRich(rich)} : {})}};
}
