/**
 * timelineLanes.unchanged — the two timelines that have no coupons stay as they are (GR-7c, until GR-8).
 *
 * The same chart draws the coupons and two other views: the profile's classification card and the history of a datum. The
 * capsules, the track and the period's new background are only for a chart with ticks, or with a `held` or `life` stretch.
 * Here a chart shaped like each of the other two is measured (`laneLayout`) and built (`buildTimelineLanesOption`): the same
 * figures, the same series, the same shapes, written out field by field.
 *
 * - **Colours by name**: every field of `TimelineColors` answers its own name, so an expectation says which field is read, and
 *   a field added or removed for the coupons changes nothing here.
 * - **`renderItem`** is called as ECharts calls it, over a plain linear scale. The clipping is ECharts' own.
 *
 * Node env, no DOM.
 */
import {describe, expect, it} from 'vitest';

import {DAY_MS, dayMs, dayPixel, laneLayout, markGroupsOf, type TimelineLane} from './timelineLanes';
import {buildTimelineLanesOption, type TimelineColors} from './timelineLanesOption';

type Input = Parameters<typeof buildTimelineLanesOption>[0];

/** Every colour answers its own name: `colors.axisLine` is `'axisLine'`. The tooltip's are a group. */
const COLORS = new Proxy({} as TimelineColors, {
    get: (_target, field) => (field === 'tooltip' ? {background: 'tooltip.background', border: 'tooltip.border', text: 'tooltip.text', muted: 'tooltip.muted'} : String(field)),
});

// A hundred days, so a day is a hundredth of the plot
const START = '2026-01-01';
const END = '2026-04-11';

/** Like the classification card: bands with a text, one of them on. */
const CLASSIFICATION: TimelineLane[] = [
    {
        id: 'type',
        label: 'Type',
        segments: [
            {from: '2026-01-11', to: '2026-02-10', kind: 'text', text: 'before'},
            {from: '2026-02-10', to: '2026-04-11', kind: 'text', text: 'after', on: true},
        ],
    },
    {id: 'sector', label: 'Sector', segments: [{from: '2025-12-02', to: '2026-01-31', kind: 'text', text: 'cut'}]},
];

/** Like the history of a datum: the thin spans of its versions, and their marks. */
const HISTORY: TimelineLane[] = [
    {
        id: 'datum',
        label: 'Datum',
        segments: [
            {from: '2026-01-11', to: '2026-02-10', kind: 'thin'},
            {from: '2026-02-10', to: '2026-04-11', kind: 'thin', on: true},
        ],
        marks: [
            {day: '2026-01-11', who: 'before', tip: {title: 'first'}},
            {day: '2026-02-10', who: 'source', pickable: true, tip: {title: 'second'}},
            {day: '2026-02-11', who: 'hand', pickable: true, tip: {title: 'third'}},
            {day: '2026-03-22', who: 'hand', pickable: true, tip: {title: 'fourth'}},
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
    it('has the same figures', () => {
        expect(laneLayout(width, 1)).toEqual(layoutFigures(width, 1));
        expect(laneLayout(width, 2)).toEqual(layoutFigures(width, 2));
        expect(laneLayout(width, 2, 140)).toEqual({...layoutFigures(width, 2), gridLeft: narrow ? 14 : 140});
    });

    describe('like the classification card', () => {
        // The card's axis is the period itself: no band over it
        const classification = () => build(CLASSIFICATION, width, {period: {from: START, to: END}, periodBand: false});

        it('has the three series of before, no tick and no mark in them', () => {
            const {option} = classification();
            expect(option.series.map((series) => [series.id, series.type, series.data.length])).toEqual([
                ['segs', 'custom', 3],
                ['ticks', 'custom', 0],
                ['marks', 'scatter', 0],
            ]);
            expect(seriesOf(option, 'segs').clip).toBe(true);
        });

        it('has the same axes, plot, zoom and tooltip box', () => {
            const {option, layout} = classification();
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
            expect(option.yAxis).toMatchObject({type: 'category', inverse: true, z: 3, data: ['Type', 'Sector'], axisLine: {show: false}, axisTick: {show: false}});
            expect(option.yAxis.axisLabel).toEqual(
                narrow ? {inside: true, align: 'left', verticalAlign: 'bottom', margin: 0, padding: [1, 5, 1, 0], lineHeight: 14, backgroundColor: 'laneLabelBackground', color: 'laneLabel', fontSize: 11} : {color: 'laneLabel', fontSize: 12, width: 82, overflow: 'truncate'},
            );
            expect(option.dataZoom).toHaveLength(1);
            expect(option.dataZoom[0]).toMatchObject({type: 'inside', xAxisIndex: [0], filterMode: 'none', start: 0, end: 100, minValueSpan: 7 * DAY_MS});
            expect(option.tooltip).toMatchObject({trigger: 'item', confine: true, backgroundColor: 'tooltip.background', borderColor: 'tooltip.border', borderWidth: 1, padding: [8, 10]});
        });

        it('marks the last day of the period with a dashed line and its date, plain text, and has no band', () => {
            const {option} = classification();
            expect(seriesOf(option, 'segs').markArea).toBeUndefined();
            expect(seriesOf(option, 'segs').markLine).toEqual({
                silent: true,
                symbol: 'none',
                animation: false,
                data: [{xAxis: dayMs(END), lineStyle: {type: 'dashed', color: 'todayLine', width: 2}, label: {show: true, formatter: `d:${END}`, position: 'end', color: 'todayLabel', fontSize: 11, fontWeight: 600}}],
            });
        });

        it('draws a band 24 px high with its text, the one that is on with its own colours', () => {
            const built = classification();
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
                expect(text).toMatchObject({silent: true, style: {text: on ? 'after' : 'before', x: expect.closeTo(left + 14, 6), y: built.y(0), verticalAlign: 'middle', fill: 'segmentText', width: expect.closeTo(length - 22, 6), overflow: 'truncate', ellipsis: '…'}});
            }
        });

        it('cuts a band that starts before the window at the edge of the plot, its text a little closer to it', () => {
            const built = classification();
            const [band, text] = drawSegment(built, 2).children;
            expect(band.shape).toEqual({x: built.plot.x, y: built.y(1) - 12, width: expect.closeTo(built.x('2026-01-31') - built.plot.x, 6), height: 24, r: 6});
            expect(text.style).toMatchObject({text: 'cut', x: built.plot.x + 8});
        });
    });

    describe('like the history of a datum', () => {
        const history = () => build(HISTORY, width, {period: {from: '2026-02-01', to: '2026-04-01'}, cursor: '2026-02-10'});

        it('has the same series, the band of the period, and the lines of today and of the cursor', () => {
            const {option} = history();
            expect(option.series.map((series) => [series.id, series.type])).toEqual([
                ['segs', 'custom'],
                ['ticks', 'custom'],
                ['marks', 'scatter'],
            ]);
            expect(seriesOf(option, 'segs').markArea).toEqual({silent: true, animation: false, itemStyle: {color: 'periodBand'}, data: [[{xAxis: dayMs('2026-02-01')}, {xAxis: dayMs('2026-04-01')}]]});
            expect(seriesOf(option, 'segs').markLine.data).toEqual([
                {xAxis: dayMs('2026-04-01'), lineStyle: {type: 'dashed', color: 'todayLine', width: 2}, label: {show: true, formatter: 'today', position: 'end', color: 'todayLabel', fontSize: 11, fontWeight: 600}},
                {xAxis: dayMs('2026-02-10'), lineStyle: {type: 'solid', color: 'cursor', width: 1.5}, label: {show: false}},
            ]);
        });

        it('draws a version’s span 6 px high, the one that is on with an edge', () => {
            const built = history();
            for (const [index, from, to, on] of [
                [0, '2026-01-11', '2026-02-10', false],
                [1, '2026-02-10', '2026-04-11', true],
            ] as const) {
                expect(drawSegment(built, index)).toEqual({
                    type: 'group',
                    children: [
                        {
                            type: 'rect',
                            shape: {x: expect.closeTo(built.x(from), 6), y: built.y(0) - 3, width: expect.closeTo(built.x(to) - built.x(from), 6), height: 6, r: 3},
                            style: {fill: on ? 'textSegmentOn' : 'thinSegment', stroke: on ? 'selectedStroke' : null, lineWidth: 1},
                        },
                    ],
                });
            }
        });

        it('draws its marks: one symbol a version, one box with a count for two that are close', () => {
            const {option, layout} = history();
            const marks = seriesOf(option, 'marks');
            expect(marks).toMatchObject({z: 5, cursor: 'pointer', emphasis: {scale: 1.3}, symbolOffset: [0, layout.laneOffset]});
            expect(marks.data).toHaveLength(3);
            expect(marks.data[0]).toMatchObject({value: [dayMs('2026-01-11'), 0], symbol: 'diamond', symbolSize: 15, itemStyle: {color: 'before', borderColor: 'markRing', borderWidth: 2}, tip: {title: 'first'}});
            // 10 and 11 February, one of them the cursor's day
            expect(marks.data[1]).toMatchObject({value: [(dayMs('2026-02-10') + dayMs('2026-02-11')) / 2, 0], symbol: 'roundRect', symbolSize: [24, 18], itemStyle: {color: 'groupFill', borderColor: 'selectedStroke', borderWidth: 2}, label: {show: true, formatter: '2', color: 'groupText'}});
            expect(marks.data[2]).toMatchObject({value: [dayMs('2026-03-22'), 0], symbol: 'diamond', symbolSize: 15, itemStyle: {color: 'hand', borderColor: 'markRing', borderWidth: 2}, tip: {title: 'fourth'}});
        });
    });
});
