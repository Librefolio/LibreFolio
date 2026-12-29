// @vitest-environment node
/**
 * What the drawing library paints of a text written with `drawnText`, on the real ECharts: a custom series' text reads `fill` and
 * the font of its own style, and nothing of what the chart sets for its labels. The control writes the same text by hand, the
 * way that came out black.
 */
import * as echarts from 'echarts';
import {describe, expect, it} from 'vitest';
import {CHART_FONT_FAMILY, CHART_INIT_THEME} from './chartFont';
import {drawnText} from './drawnText';

/** The pieces of text a chart paints: a custom series drawing `item`, on an axis with `axisLabel`. */
function painted(item: object, axisLabel: object = {show: false}) {
    const chart = echarts.init(null as never, CHART_INIT_THEME, {renderer: 'svg', ssr: true, width: 300, height: 200});
    chart.setOption({
        animation: false,
        xAxis: {type: 'category', data: ['day'], axisLabel},
        yAxis: {type: 'value', axisLabel: {show: false}},
        series: [{type: 'custom', data: [[0, 1]], renderItem: () => item}],
    } as unknown as echarts.EChartsCoreOption);
    chart.renderToSVGString();
    interface Piece {
        type: string;
        style: {text?: string; fill?: string; font?: string};
    }
    const pieces = (chart.getZr() as unknown as {storage: {getDisplayList(update: boolean): Piece[]}}).storage.getDisplayList(true).filter((piece) => piece.type === 'tspan');
    const read = Object.fromEntries(pieces.map(({style}) => [style.text ?? '', {fill: style.fill, font: style.font}])) as Record<string, {fill?: string; font?: string}>;
    chart.dispose();
    return read;
}

describe('a text drawn by hand on a chart', () => {
    it('is painted in its fill, in the font of the charts', () => {
        const {word} = painted(drawnText({text: 'word', fill: 'teal', fontSize: 11, fontWeight: 700}, {x: 10, y: 10}));
        expect(word).toEqual({fill: 'teal', font: `700 11px ${CHART_FONT_FAMILY}`});
    });

    it('keeps a font given whole', () => {
        const {word} = painted(drawnText({text: 'word', fill: 'teal', font: `800 12px ${CHART_FONT_FAMILY}`}, {x: 10, y: 10}));
        expect(word).toEqual({fill: 'teal', font: `800 12px ${CHART_FONT_FAMILY}`});
    });

    it('paints each piece of a rich text in the colour its label style names', () => {
        const pieces = painted(drawnText({text: '{name|Alpha}{pill|open}', fill: 'teal', rich: {name: {color: 'navy', fontSize: 11}, pill: {color: 'white', fontSize: 9, fontWeight: 700}}}, {x: 10, y: 10}));
        expect(pieces.Alpha.fill).toBe('navy');
        expect(pieces.open.fill).toBe('white');
        for (const {font} of Object.values(pieces)) expect(font).toContain(CHART_FONT_FAMILY);
    });

    it('control: written by hand with a label’s style, the same text is black and in a font of its own', () => {
        const pieces = painted({type: 'text', x: 10, y: 10, style: {text: '{name|Alpha}', rich: {name: {color: 'navy', fontSize: 11}}}});
        expect(pieces.Alpha.fill).toMatch(/^#0{3}(0{3})?$/);
        expect(pieces.Alpha.font).not.toContain('LF Flags');
    });

    it('ECharts’ own labels are the other way round: a rich piece with no colour takes the label’s, and the chart’s font', () => {
        // What the Growth chart's edge labels rely on: a piece that only pads (`growthLadderAxis.ts`).
        const pieces = painted({type: 'group', children: []}, {color: 'navy', formatter: '{shift|day}', rich: {shift: {padding: [0, 4, 0, 0]}}});
        expect(pieces.day.fill).toBe('navy');
        expect(pieces.day.font).toContain(CHART_FONT_FAMILY);
    });
});
