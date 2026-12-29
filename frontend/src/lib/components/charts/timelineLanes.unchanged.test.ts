/**
 * timelineLanes.unchanged — what the lane timeline keeps while its versions change (GR-8; the guard of GR-7c, narrowed).
 *
 * GR-7c drew the coupons again and left two views alone; GR-8 draws those two: the bands and the rails of a version, its
 * marks, the cursor. Their new look is in `timelineLanes.versions.test.ts`. Here is what neither lot may move, green before
 * and after:
 *
 * - **a band whose author nobody says** (no `who`): the «Plan» lane of a bond's coupons. 24 px high, corners of 6, its own
 *   colours, its text cut with «…», and none in a band of 40 px or less;
 * - the axes, the plot, the zoom, the box of the tooltip, the figures of the layout;
 * - the band of the period and the line on its last day;
 * - the box with a count that several close marks become (its tooltip is a version's, in the other file).
 *
 * - **Colours by name**: every field of `TimelineColors` answers its own name, so an expectation says which field is read, and
 *   a field added or removed changes nothing here.
 * - **`renderItem`** is called as ECharts calls it, over a plain linear scale. The clipping is ECharts' own.
 *
 * Node env, no DOM.
 */
import {describe, expect, it} from 'vitest';

import {CHART_FONT_FAMILY} from './chartFont';
import {DAY_MS, dayMs, dayPixel, laneLayout, markGroupsOf, msDay, type TimelineLane} from './timelineLanes';
import {buildTimelineLanesOption, type TimelineColors} from './timelineLanesOption';

type Input = Parameters<typeof buildTimelineLanesOption>[0];

/** The fields that are a group: the tooltip's, and one set of colours for each author of a version. */
const GROUPS: Record<string, unknown> = {
    tooltip: {background: 'tooltip.background', border: 'tooltip.border', text: 'tooltip.text', muted: 'tooltip.muted'},
    who: Object.fromEntries(['source', 'hand', 'before'].map((who) => [who, {mark: `who.${who}.mark`, tint: `who.${who}.tint`, text: `who.${who}.text`}])),
};
/** Every colour answers its own name: `colors.axisLine` is `'axisLine'`. */
const COLORS = new Proxy({} as TimelineColors, {get: (_target, field) => GROUPS[String(field)] ?? String(field)});

// A hundred days, so a day is a hundredth of the plot
const START = '2026-01-01';
const END = '2026-04-11';

/** The «Plan» lane of the coupons: bands with a text and no author, one of them on; and one that starts before the axis. */
const PLAN: TimelineLane[] = [
    {
        id: 'plan',
        label: 'Plan',
        segments: [
            {from: '2026-01-11', to: '2026-02-10', kind: 'text', text: 'before'},
            {from: '2026-02-10', to: '2026-04-11', kind: 'text', text: 'after', on: true},
        ],
    },
    {id: 'cut', label: 'Cut', segments: [{from: '2025-12-02', to: '2026-01-31', kind: 'text', text: 'cut'}]},
];

/** Two versions a day apart: one box with their count at both widths. */
const CLOSE: TimelineLane[] = [
    {
        id: 'datum',
        label: 'Datum',
        marks: [
            {day: '2026-02-10', who: 'source', pickable: true},
            {day: '2026-02-11', who: 'hand', pickable: true},
        ],
    },
];

const WIDTHS = [
    {width: 900, narrow: false},
    {width: 375, narrow: true},
] as const;

/** What `laneLayout` says at the two widths, for a chart of `lanes` lanes. */
function layoutFigures(width: 900 | 375, lanes: number) {
    return width === 900
        ? {narrow: false, nameAbove: false, laneHeight: 36, gridLeft: 96, gridRight: 24, gridTop: 24, gridBottom: 20, laneOffset: 0, height: 24 + 36 * lanes + 20}
        : {narrow: true, nameAbove: true, laneHeight: 54, gridLeft: 14, gridRight: 24, gridTop: 24, gridBottom: 20, laneOffset: 9, height: 24 + 54 * lanes + 20};
}

function build(lanes: TimelineLane[], width: number, extra: Partial<Input> = {}) {
    const layout = laneLayout(width, lanes.length);
    const plotWidth = width - layout.gridLeft - layout.gridRight;
    const window = {start: 0, end: 100};
    const option = buildTimelineLanesOption({
        lanes,
        start: START,
        end: END,
        today: '2026-04-01',
        todayWord: 'today',
        selected: [],
        window,
        layout,
        colors: COLORS,
        monthNames: ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'],
        formatDay: (day: string) => `d:${day}`,
        minSpanDays: 7,
        measure: (text: string) => text.length * 6,
        markGroups: markGroupsOf(lanes, dayPixel(dayMs(START), dayMs(END), window, plotWidth)),
        ...extra,
    } as Input) as unknown as Option;
    const plot = {x: layout.gridLeft, y: layout.gridTop, width: plotWidth, height: layout.laneHeight * lanes.length};
    /** Where a day falls on the chart. */
    const x = (day: string) => plot.x + ((dayMs(day) - dayMs(START)) / (100 * DAY_MS)) * plotWidth;
    /** The middle of the drawing in a lane. */
    const y = (lane: number) => plot.y + (lane + 0.5) * layout.laneHeight + layout.laneOffset;
    return {option, layout, plot, x, y};
}

type Built = ReturnType<typeof build>;

interface Series {
    id: string;
    type: string;
    data: any[];
    [key: string]: any;
}
interface Option {
    series: Series[];
    [key: string]: any;
}

const seriesOf = (option: Option, id: string): Series => {
    const found = option.series.find((entry) => entry.id === id);
    if (!found) throw new Error(`no series «${id}»`);
    return found;
};

/** What `renderItem` of `segs` returns for the segment `index`, as ECharts asks for it. */
function drawSegment({option, plot, layout}: Built, index: number) {
    const series = seriesOf(option, 'segs');
    const value: number[] = series.data[index].value;
    return series.renderItem({dataIndex: index, coordSys: {type: 'cartesian2d', ...plot}}, {value: (dimension: number) => value[dimension], coord: ([ms, lane]: [number, number]) => [plot.x + ((ms - dayMs(START)) / (100 * DAY_MS)) * plot.width, plot.y + (lane + 0.5) * layout.laneHeight]});
}

describe.each(WIDTHS)('a timeline without coupons, $width px wide', ({width, narrow}) => {
    // The axis is the period itself, as in the classification card: no band over it
    const plan = () => build(PLAN, width, {period: {from: START, to: END}, periodBand: false});

    it('has the same figures', () => {
        expect(laneLayout(width, 1)).toEqual(layoutFigures(width, 1));
        expect(laneLayout(width, 2)).toEqual(layoutFigures(width, 2));
        expect(laneLayout(width, 2, 140)).toEqual({...layoutFigures(width, 2), gridLeft: narrow ? 14 : 140});
    });

    it('has the same three series: no rail, no column and no pill where nothing asks for them', () => {
        const {option} = plan();
        expect(option.series.map((series) => [series.id, series.type, series.data.length])).toEqual([
            ['segs', 'custom', 3],
            ['ticks', 'custom', 0],
            ['marks', 'scatter', 0],
        ]);
        expect(seriesOf(option, 'segs').clip).toBe(true);
    });

    it('has the same axes, plot, zoom and tooltip box', () => {
        const {option, layout} = plan();
        expect(option.grid).toEqual({left: layout.gridLeft, right: 24, top: 24, bottom: 20});
        expect(option.xAxis).toMatchObject({
            type: 'time',
            position: 'top',
            min: dayMs(START),
            max: dayMs(END),
            minInterval: DAY_MS,
            axisLine: {lineStyle: {color: 'axisLine'}},
            axisTick: {lineStyle: {color: 'axisLine'}},
            splitLine: {show: false},
            axisLabel: {color: 'axisLabel', fontSize: 11, hideOverlap: true},
        });
        expect(option.xAxis.axisLabel.formatter(dayMs('2026-03-01'))).toBe('Mar');
        expect(option.yAxis).toMatchObject({type: 'category', inverse: true, z: narrow ? 6 : 3, data: ['Plan', 'Cut'], axisLine: {show: false}, axisTick: {show: false}});
        expect(option.yAxis.axisLabel).toEqual(
            narrow ? {inside: true, align: 'left', verticalAlign: 'bottom', margin: 0, padding: [1, 5, 1, 0], lineHeight: 14, backgroundColor: 'laneLabelBackground', color: 'laneLabel', fontSize: 11} : {color: 'laneLabel', fontSize: 12, width: 82, overflow: 'truncate'},
        );
        expect(option.dataZoom).toHaveLength(1);
        expect(option.dataZoom[0]).toMatchObject({type: 'inside', xAxisIndex: [0], filterMode: 'none', start: 0, end: 100, minValueSpan: 7 * DAY_MS});
        expect(option.tooltip).toMatchObject({trigger: 'item', confine: true, backgroundColor: 'tooltip.background', borderColor: 'tooltip.border', borderWidth: 1, padding: [8, 10]});
    });

    describe('the period', () => {
        /** The line on the last day of the period, the only one when no day is chosen. */
        const lastDay = (day: string, words: string) => ({
            silent: true,
            symbol: 'none',
            animation: false,
            data: [{xAxis: dayMs(day), lineStyle: {type: 'dashed', color: 'todayLine', width: 2}, label: {show: true, formatter: words, position: 'end', color: 'todayLabel', fontSize: 11, fontWeight: 600}}],
        });

        it('has a dashed line and its date, plain text, on its last day, and no band when none is asked', () => {
            const {option} = plan();
            expect(seriesOf(option, 'segs').markArea).toBeUndefined();
            expect(seriesOf(option, 'segs').markLine).toEqual(lastDay(END, `d:${END}`));
        });

        it('has a band over its days, and the word on its last one when it is today', () => {
            const {option} = build(PLAN, width, {period: {from: '2026-02-01', to: '2026-04-01'}});
            expect(seriesOf(option, 'segs').markArea).toEqual({silent: true, animation: false, itemStyle: {color: 'periodBand'}, data: [[{xAxis: dayMs('2026-02-01')}, {xAxis: dayMs('2026-04-01')}]]});
            expect(seriesOf(option, 'segs').markLine).toEqual(lastDay('2026-04-01', 'today'));
        });
    });

    describe('a band with a text and no author', () => {
        it('is 24 px high with its text, the one that is on with its own colours', () => {
            const built = plan();
            for (const [index, from, to, on] of [
                [0, '2026-01-11', '2026-02-10', false],
                [1, '2026-02-10', '2026-04-11', true],
            ] as const) {
                const {type, children} = drawSegment(built, index);
                expect(type).toBe('group');
                expect(children.map((child: {type: string}) => child.type)).toEqual(['rect', 'text']);
                const [band, text] = children;
                const left = built.x(from);
                const length = built.x(to) - left;
                expect(band.shape).toEqual({x: expect.closeTo(left, 6), y: built.y(0) - 12, width: expect.closeTo(length, 6), height: 24, r: 6});
                expect(band.style).toEqual({fill: on ? 'textSegmentOn' : 'textSegment', stroke: on ? 'selectedStroke' : 'textSegmentBorder', lineWidth: 1});
                expect(text).toMatchObject({
                    silent: true,
                    style: {text: on ? 'after' : 'before', x: expect.closeTo(left + 14, 6), y: built.y(0), verticalAlign: 'middle', fill: 'segmentText', font: `11px ${CHART_FONT_FAMILY}`, width: expect.closeTo(length - 22, 6), overflow: 'truncate', ellipsis: '…'},
                });
            }
        });

        it('starts its text after the line of «today» when the line would cut it, and only where it fits whole', () => {
            // The line falls three days into the band: under its first letters
            const built = build(PLAN, 900, {today: '2026-02-13'});
            const text = drawSegment(built, 1).children[1];
            expect(text.style.x).toBeGreaterThan(built.x('2026-02-13'));
            expect(text.style.x + text.style.width).toBeCloseTo(drawSegment(build(PLAN, 900), 1).children[1].style.x + drawSegment(build(PLAN, 900), 1).children[1].style.width, 6);
            // Too long for what is left of the band: where it always was
            const long = build([{...PLAN[0], segments: [{...PLAN[0].segments![1], text: 'x'.repeat(90)}]}], 900, {today: '2026-02-13'});
            expect(drawSegment(long, 0).children[1].style.x).toBeCloseTo(long.x('2026-02-10') + 14, 6);
        });

        it('has the name of its lane over the line of «today» where the names are inside the plot', () => {
            const lineZ = 5; // ECharts' own for a mark line
            expect(build(PLAN, 375).option.yAxis.z).toBeGreaterThan(lineZ);
        });

        it('is cut at the edge of the plot when it starts before the window, its text a little closer to it', () => {
            const built = plan();
            const [band, text] = drawSegment(built, 2).children;
            expect(band.shape).toEqual({x: built.plot.x, y: built.y(1) - 12, width: expect.closeTo(built.x('2026-01-31') - built.plot.x, 6), height: 24, r: 6});
            expect(text.style).toMatchObject({text: 'cut', x: built.plot.x + 8});
        });

        it('writes nothing when it is 40 px wide or less', () => {
            // From one day to twenty: under and over 40 px at both widths
            const segments = Array.from({length: 20}, (_, index) => ({from: '2026-02-01', to: msDay(dayMs('2026-02-02') + index * DAY_MS), kind: 'text' as const, text: 'a long text, cut as it has to be'}));
            const built = build([{id: 'plan', label: 'Plan', segments}], width);
            const written = segments.map((_, index) => {
                const children: {type: string; shape?: {width: number}}[] = drawSegment(built, index).children;
                return [children[0].shape!.width > 40, children.some((child) => child.type === 'text')];
            });
            expect(new Set(written.map(([wide]) => wide)), 'precondition: some are wide, some are not').toEqual(new Set([false, true]));
            expect(written.filter(([wide, text]) => wide !== text)).toEqual([]);
        });
    });

    it('draws one box with a count for two marks that are close, with an edge of its own when it holds the day chosen', () => {
        const groupOf = (cursor?: string) => {
            const {option, layout} = build(CLOSE, width, {cursor});
            const marks = seriesOf(option, 'marks');
            expect(marks).toMatchObject({z: 5, cursor: 'pointer', emphasis: {scale: 1.3}});
            expect(marks.data).toHaveLength(1);
            expect(marks.data[0].symbolOffset ?? marks.symbolOffset).toEqual([0, layout.laneOffset]);
            return marks.data[0];
        };
        const box = {value: [(dayMs('2026-02-10') + dayMs('2026-02-11')) / 2, 0], symbol: 'roundRect', symbolSize: [24, 18], label: {show: true, formatter: '2', color: 'groupText'}};
        expect(groupOf()).toMatchObject({...box, itemStyle: {color: 'groupFill', borderColor: 'groupBorder', borderWidth: 1}});
        expect(groupOf('2026-02-11')).toMatchObject({...box, itemStyle: {color: 'groupFill', borderColor: 'selectedStroke', borderWidth: 2}});
    });
});
