/**
 * timelineLanes.versions — how the lane timeline draws the versions of a profile (GR-8, the designer's T-A).
 *
 * Two views feed it: «Versions over time» (a rail for the countries, one for the sectors) and the history of a datum (a band
 * for each value, or a rail when the value does not fit in one). Here a chart shaped like each is built
 * (`buildTimelineLanesOption`) and drawn (`$test/customSeries`, which asks `renderItem` as ECharts does):
 *
 * - **the rail** runs over the whole axis, even with no version on it (GR-D43); a version by a source or by hand colours its
 *   stretch;
 * - **the cursor** is a column behind the rails, and on bands the chosen band itself, with an edge (GR-D44); a pill above says
 *   the words the caller wrote, whole inside the chart at both edges (GR-D42);
 * - **a band** has the tint of who wrote it, a line at its top, or a dashed edge for a value from before the profile;
 * - **a figure in a band is whole or absent**, never cut: «0,1…» reads as another figure (GR-D45). Only a free text is
 *   shortened, when 40 px are left to it. The name of the source is the first to go;
 * - **a mark** says who by its shape as well: a disc, a diamond, a hollow diamond. It stands inside its band, and being chosen
 *   does not change it.
 *
 * One pixel is one day on a card 900 px wide, and a letter is 6 px, so a position can be read off the test. Every colour
 * answers its own name. What GR-8 leaves alone: `timelineLanes.unchanged.test.ts`; the model: `timelineLanes.test.ts`.
 *
 * Node env, no DOM.
 */
import {describe, expect, it} from 'vitest';

import {drawCustomSeries, type DrawnElement} from '$test/customSeries';
import {mixOklab} from '$lib/theme/chartShades';
import {PROFILE_TIMELINE_COLORS} from '$lib/theme/chartTheme';
import {chartRoles} from '$lib/theme/roleColors';
import {themed} from '$lib/theme/themePair';
import {DAY_MS, dayMs, dayPixel, laneLayout, markGroupsOf, msDay, type LaneSegment, type MarkWho, type TimelineLane, type ZoomWindow} from './timelineLanes';
import {buildTimelineLanesOption, resolveTimelineColors, type TimelineColors, type TimelineOptionInput} from './timelineLanesOption';

const WHO = ['source', 'hand', 'before'] as const satisfies readonly MarkWho[];

/** The fields that are a group: the tooltip's, and one set of colours for each author of a version. */
const GROUPS: Record<string, unknown> = {
    tooltip: {background: 'tooltip.background', border: 'tooltip.border', text: 'tooltip.text', muted: 'tooltip.muted'},
    who: Object.fromEntries(WHO.map((who) => [who, {mark: `who.${who}.mark`, tint: `who.${who}.tint`, text: `who.${who}.text`}])),
};
/** Every colour answers its own name: `colors.rail` is `'rail'`. */
const COLORS = new Proxy({} as TimelineColors, {get: (_target, field) => GROUPS[String(field)] ?? String(field)});

const START = '2026-01-01';
/** As many days as the plot of a 900 px card is wide. */
const DAYS = 780;
/** The day `n` days after the start of the axis: on a 900 px card, `n` pixels from the left of the plot. */
const day = (n: number) => msDay(dayMs(START) + n * DAY_MS);
const WHOLE: ZoomWindow = {start: 0, end: 100};

const LETTER = 6;
const widthOf = (text: string) => text.length * LETTER;

interface Options extends Partial<TimelineOptionInput> {
    width?: number;
}

function build(lanes: TimelineLane[], {width = 900, window = WHOLE, ...extra}: Options = {}) {
    const layout = laneLayout(width, lanes.length);
    const plot = {left: layout.gridLeft, right: width - layout.gridRight};
    const pixel = dayPixel(dayMs(START), dayMs(day(DAYS)), window, plot.right - plot.left);
    /** Every text the chart asked the width of, with the font it named. */
    const measured: string[] = [];
    const option: any = buildTimelineLanesOption({
        lanes,
        start: START,
        end: day(DAYS),
        today: day(DAYS),
        todayWord: 'today',
        selected: [],
        window,
        layout,
        colors: COLORS,
        monthNames: ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'],
        formatDay: (iso) => `d:${iso}`,
        minSpanDays: 7,
        markGroups: markGroupsOf(lanes, pixel),
        measure: (text, font) => {
            measured.push(`${font}|${text}`);
            return widthOf(text);
        },
        ...extra,
    });
    return {
        option,
        width,
        layout,
        plot,
        measured,
        /** Where a day falls on the chart. */
        x: (iso: string) => plot.left + pixel(iso),
        /** The middle of the drawing in a lane. */
        y: (lane: number) => layout.gridTop + (lane + 0.5) * layout.laneHeight + layout.laneOffset,
        ids: option.series.map((series: {id: string}) => series.id) as string[],
        series: (id: string) => option.series.find((series: {id: string}) => series.id === id),
        /** Every element of a series, each datum's in a list; none when the chart has no such series. */
        draw: (id: string): DrawnElement[][] => drawCustomSeries(option, id, width, layout.laneHeight).map(({elements}) => elements),
    };
}
type Built = ReturnType<typeof build>;

const rail = (id: string, extra: Partial<TimelineLane> = {}): TimelineLane => ({id, label: id, rail: true, ...extra});
const stretch = (from: number, to: number, who: MarkWho): LaneSegment => ({from: day(from), to: day(to), kind: 'thin', who});
const band = (from: number, to: number, who: MarkWho, extra: Partial<LaneSegment> = {}): LaneSegment => ({from: day(from), to: day(to), kind: 'text', who, ...extra});
/** A lane of bands, each with its mark on its first day. */
const datum = (...segments: LaneSegment[]): TimelineLane => ({id: 'datum', label: 'datum', segments, marks: segments.map(({from, who}) => ({day: from, who: who!, pickable: true}))});

/** Like «Versions over time»: the countries by hand, then a source; the sectors with no version at all. */
const VERSIONS = [
    rail('geography', {
        segments: [stretch(100, 300, 'hand'), stretch(300, DAYS, 'source')],
        marks: [
            {day: day(100), who: 'hand', pickable: true},
            {day: day(300), who: 'source', pickable: true},
        ],
    }),
    rail('sector'),
];
/** Like the history of a figure. */
const HISTORY = [datum(band(0, 100, 'before', {text: '0.3 %'}), band(100, 400, 'source', {text: '0.2 %'}), band(400, DAYS, 'hand', {text: '0.1 %'}))];

/** The one element a filter keeps. */
function only(elements: readonly DrawnElement[], what: string, keep: (element: DrawnElement) => boolean): DrawnElement {
    const found = elements.filter(keep);
    if (found.length !== 1) throw new Error(`${found.length} of «${what}» drawn, not one: ${JSON.stringify(elements)}`);
    return found[0];
}
const px = (value: number) => expect.closeTo(value, 4);

// ─── the series ──────────────────────────────────────────────────────────────────────────────────────────────────────

describe('the series of a chart of versions', () => {
    const CHOSEN = {cursor: day(300), cursorLabel: 'from day 300'};

    it('puts the column and the rails under the stretches, and the pill over all', () => {
        const built = build(VERSIONS, CHOSEN);
        expect(built.ids).toEqual(['cursor', 'rails', 'segs', 'ticks', 'marks', 'pill']);
        // ECharts paints by `z`, then in the order of the series
        const painted = ['cursor', 'rails', 'segs', 'marks'].map((id) => built.series(id)?.z ?? 2);
        expect(painted).toEqual([...painted].sort((a, b) => a - b));
    });

    it('keeps the order around the series of the coupons', () => {
        const built = build([...VERSIONS, {id: 'bond', label: 'bond', ticks: [{id: null, day: day(700), tone: 'end'}]}], {...CHOSEN, capsules: VERSIONS.concat(VERSIONS[0]).map(() => ({width: 20, reach: 24})), periodLabel: {text: 'period', left: 10}});
        expect(built.ids).toEqual(['cursor', 'rails', 'segs', 'ticks', 'flags', 'period', 'marks', 'pill']);
    });

    it('takes no click with what it adds, and does not cut it at the plot: the pill is above it', () => {
        const built = build(VERSIONS, CHOSEN);
        for (const id of ['cursor', 'rails', 'pill']) expect(built.series(id), id).toMatchObject({type: 'custom', silent: true});
        for (const id of ['cursor', 'pill']) expect(built.series(id).clip ?? false, id).toBe(false);
    });

    it('has neither a column nor a rail where the values stand in bands (GR-D44)', () => {
        expect(build(HISTORY, {cursor: day(100), cursorLabel: 'from day 100'}).ids).toEqual(['segs', 'ticks', 'marks', 'pill']);
    });

    it('has no pill without a day chosen, nor without its words', () => {
        expect(build(VERSIONS, {cursorLabel: 'from day 300'}).ids).not.toContain('pill');
        expect(build(VERSIONS, {cursor: day(300)}).ids).not.toContain('pill');
        expect(build(HISTORY, {cursor: day(100)}).ids).toEqual(['segs', 'ticks', 'marks']);
    });

    it.each([
        ['rails', VERSIONS],
        ['bands', HISTORY],
    ])('has no line on the day chosen any more, only the one on the last day: %s', (_name, lanes) => {
        const lines = build(lanes, CHOSEN).series('segs').markLine.data;
        expect(lines.map((line: {xAxis: number}) => line.xAxis)).toEqual([dayMs(day(DAYS))]);
    });
});

// ─── rails ───────────────────────────────────────────────────────────────────────────────────────────────────────────

/** What a horizontal line covers, cut to the plot when its series is. */
function lineSpan(built: Built, id: string, element: DrawnElement) {
    const {x1, x2, y1, y2} = element.shape;
    const cut = built.series(id).clip === true;
    return {left: cut ? Math.max(x1, built.plot.left) : x1, right: cut ? Math.min(x2, built.plot.right) : x2, y: [y1, y2]};
}

describe('the rail', () => {
    it.each([{width: 900}, {width: 375}])('is a grey line 3 px wide over the whole axis, with or without a version, $width px', ({width}) => {
        const built = build(VERSIONS, {width});
        const rails = built.draw('rails').flat();
        expect(rails).toHaveLength(2);
        rails.forEach((element, lane) => {
            expect(element).toMatchObject({type: 'line', style: {stroke: 'rail', lineWidth: 3}});
            expect(lineSpan(built, 'rails', element)).toEqual({left: px(built.plot.left), right: px(built.plot.right), y: [px(built.y(lane)), px(built.y(lane))]});
        });
    });

    it('is under a lane that asks for it, and only there', () => {
        const built = build([VERSIONS[1], {id: 'plain', label: 'plain', marks: [{day: day(100), who: 'hand'}]}]);
        const rails = built.draw('rails').flat();
        expect(rails).toHaveLength(1);
        expect(rails[0].shape.y1).toEqual(px(built.y(0)));
    });

    it('does not leave the plot when the window is narrower than the axis', () => {
        const built = build(VERSIONS, {window: {start: 25, end: 50}});
        const rails = built.draw('rails').flat();
        expect(rails).toHaveLength(2);
        for (const element of rails) expect(lineSpan(built, 'rails', element)).toMatchObject({left: px(built.plot.left), right: px(built.plot.right)});
    });
});

describe('the coloured stretch of a rail', () => {
    it('is a line 3.5 px wide in the colour of who wrote the version, from its day to the next one', () => {
        const built = build(VERSIONS);
        const stretches = built.draw('segs').map((elements) => only(elements, 'line', ({type}) => type === 'line'));
        expect(stretches.map(({style}) => [style.stroke, style.lineWidth])).toEqual([
            ['who.hand.mark', 3.5],
            ['who.source.mark', 3.5],
        ]);
        expect(stretches.map((element) => lineSpan(built, 'segs', element))).toEqual([
            {left: px(built.x(day(100))), right: px(built.x(day(300))), y: [px(built.y(0)), px(built.y(0))]},
            {left: px(built.x(day(300))), right: px(built.plot.right), y: [px(built.y(0)), px(built.y(0))]},
        ]);
    });

    it('is nothing else: no band, no text', () => {
        expect(
            build(VERSIONS)
                .draw('segs')
                .map((elements) => elements.map(({type}) => type)),
        ).toEqual([['line'], ['line']]);
    });

    it('is cut at the edges of the window', () => {
        const built = build([rail('geography', {segments: [stretch(0, DAYS, 'hand')]})], {window: {start: 25, end: 50}});
        expect(lineSpan(built, 'segs', built.draw('segs')[0][0])).toMatchObject({left: px(built.plot.left), right: px(built.plot.right)});
    });
});

// ─── the cursor ──────────────────────────────────────────────────────────────────────────────────────────────────────

/** The window over days 195 to 390, and two days out of it, one on each side. */
const QUARTER: ZoomWindow = {start: 25, end: 50};
const OUTSIDE = [
    {side: 'before', at: 100},
    {side: 'after', at: 600},
];

describe('the column of the cursor', () => {
    it('is 22 px wide on the day chosen, from the pill to 16 px under the last rail', () => {
        const built = build(VERSIONS, {cursor: day(300)});
        const [column, ...others] = built.draw('cursor').flat();
        expect(others).toEqual([]);
        expect(column).toMatchObject({type: 'rect', style: {fill: 'cursorFill', stroke: 'cursor', lineWidth: 1.2}});
        const top = built.layout.gridTop - 2;
        expect(column.shape).toMatchObject({x: px(built.x(day(300)) - 11), width: px(22), y: px(top), height: px(built.y(1) + 16 - top), r: 11});
    });

    it('goes over every rail on a phone too, and stays in the chart', () => {
        const built = build(VERSIONS, {width: 375, cursor: day(300)});
        const [{shape}] = built.draw('cursor').flat();
        expect(shape.x + shape.width / 2).toEqual(px(built.x(day(300))));
        expect(shape.y).toBeLessThan(built.y(0) - 8);
        expect(shape.y + shape.height).toBeGreaterThan(built.y(1) + 8);
        expect(shape.y + shape.height).toBeLessThanOrEqual(built.layout.height);
    });

    it.each(OUTSIDE)('is not drawn, nor the pill, when the day is out of the window: $side', ({at}) => {
        const drawn = (window: ZoomWindow) => {
            const built = build(VERSIONS, {window, cursor: day(at), cursorLabel: 'words'});
            return ['cursor', 'pill'].map((id) => built.draw(id).flat().length > 0);
        };
        expect(drawn(WHOLE), 'precondition: they are on the whole axis').toEqual([true, true]);
        expect(drawn(QUARTER)).toEqual([false, false]);
    });

    it('stands on the day chosen inside a group too, with its pill, not in the middle of the group', () => {
        const marks = [300, 305, 310].map((n) => ({day: day(n), who: 'source' as const, pickable: true}));
        const built = build([rail('geography', {marks})], {cursor: day(300), cursorLabel: 'words'});
        expect(built.series('marks').data, 'precondition: they are one group').toHaveLength(1);
        const [column] = built.draw('cursor').flat();
        expect(column.shape.x + 11).toEqual(px(built.x(day(300))));
        expect(pillOf(built).centre).toEqual(px(built.x(day(300))));
    });
});

/** The pill and its words. */
function pillOf(built: Built) {
    const elements = built.draw('pill').flat();
    const box = only(elements, 'pill', ({type}) => type === 'rect');
    const words = only(elements, 'words', ({type}) => type === 'text');
    const {x, width} = box.shape as {x: number; width: number};
    return {box, words, left: x, right: x + width, centre: x + width / 2, text: spanOf(words)};
}

/** Where a text starts and ends, and whether it is written whole. */
function spanOf({style}: DrawnElement) {
    const full = widthOf(String(style.text));
    const narrowed = style.overflow === 'truncate' && style.width < full;
    const length = narrowed ? style.width : full;
    const align = style.align ?? style.textAlign ?? 'left';
    const left = align === 'right' ? style.x - length : align === 'center' ? style.x - length / 2 : style.x;
    return {left, right: left + length, whole: !narrowed && !String(style.text).endsWith('…')};
}

describe('the pill of the cursor', () => {
    it('is 16 px high over the plot, 8 px of air beside the words the caller wrote', () => {
        const built = build(VERSIONS, {cursor: day(300), cursorLabel: 'from 18/10/2026'});
        const {box, words, text} = pillOf(built);
        expect(box).toMatchObject({style: {fill: 'cursor'}});
        expect(box.shape).toMatchObject({y: px(built.layout.gridTop - 2 - 16), height: 16, width: px(widthOf('from 18/10/2026') + 16), r: 8});
        expect(words.style).toMatchObject({text: 'from 18/10/2026', fill: 'todayPillText'});
        expect(text.left).toEqual(px(box.shape.x + 8));
        expect(words.style.y, 'the words in the middle of its height').toBeCloseTo(box.shape.y + 8, 0);
        expect(built.measured, 'measured in the font it is written in').toContain(`${words.style.font}|from 18/10/2026`);
    });

    it('is centred on the mark as it is drawn: on its day on a rail, inside the band on a band', () => {
        expect(pillOf(build(VERSIONS, {cursor: day(300), cursorLabel: 'words'})).centre).toEqual(px(96 + 300));
        expect(pillOf(build(HISTORY, {cursor: day(400), cursorLabel: 'words'})).centre).toEqual(px(96 + 400 + 12));
        // Ten days: 10 px on the whole axis, 40 on a quarter of it, which starts on day 195
        const narrow = [datum(band(100, 300, 'source'), band(300, 310, 'hand'))];
        expect(pillOf(build(narrow, {cursor: day(300), cursorLabel: 'words'})).centre).toEqual(px(96 + 300 + 5));
        expect(pillOf(build(narrow, {window: QUARTER, cursor: day(300), cursorLabel: 'words'})).centre).toEqual(px(96 + (300 - 195) * 4 + 12));
    });

    it.each([
        {width: 900, at: 0},
        {width: 900, at: DAYS},
        {width: 375, at: 0},
        {width: 375, at: DAYS},
    ])('is whole inside the chart at its edges: $width px, day $at', ({width, at}) => {
        const cursorLabel = 'a value from before the profile was there';
        const built = build(VERSIONS, {width, cursor: day(at), cursorLabel});
        const half = (widthOf(cursorLabel) + 16) / 2;
        const centre = built.x(day(at));
        expect(centre - half < 0 || centre + half > width, 'precondition: centred, it would leave the chart').toBe(true);

        const {left, right, words, text} = pillOf(built);
        expect(right - left, 'as wide as its words ask').toEqual(px(2 * half));
        expect(left).toBeGreaterThanOrEqual(0);
        expect(right).toBeLessThanOrEqual(width);
        expect(words.style.text).toBe(cursorLabel);
        expect(text.whole).toBe(true);
        expect(text.left, 'its words go with it').toEqual(px(left + 8));
    });

    it.each([
        {name: 'on a date of the axis', cursor: 243, window: WHOLE},
        {name: 'between two dates', cursor: 258, window: WHOLE},
        {name: 'with the axis zoomed', cursor: 243, window: QUARTER},
        {name: 'held inside the chart', cursor: 0, window: WHOLE},
    ])('leaves out the dates of the axis it would cut, and only those: $name', ({cursor, window}) => {
        const cursorLabel = 'before the profile';
        const built = build(VERSIONS, {window, cursor: day(cursor), cursorLabel, plotWidth: 780});
        const {left, right} = pillOf(built);
        const plain = build(VERSIONS, {window}).option.xAxis.axisLabel.formatter as (at: number) => string;
        const firsts = Array.from({length: 26}, (_, month) => Date.UTC(2026, month, 1)).filter((at) => at <= dayMs(day(DAYS)));
        let hidden = 0;
        for (const at of firsts) {
            const words = plain(at);
            const centre = built.x(msDay(at));
            const half = widthOf(words) / 2;
            const written = built.option.xAxis.axisLabel.formatter(at);
            if (centre + half > left && centre - half < right) {
                expect(written, msDay(at)).toBe('');
                hidden++;
            } else if (centre + half < left - 5 || centre - half > right + 5) expect(written, msDay(at)).toBe(words);
        }
        expect(hidden, 'precondition: the pill meets a date').toBeGreaterThan(0);
    });

    it('leaves every date where it is while its own day is out of the window', () => {
        const built = build(VERSIONS, {window: QUARTER, cursor: day(500), cursorLabel: 'words', plotWidth: 780});
        const at = Date.UTC(2026, 9, 1);
        expect(built.option.xAxis.axisLabel.formatter(at)).toBe(build(VERSIONS, {window: QUARTER}).option.xAxis.axisLabel.formatter(at));
    });
});

// ─── bands ───────────────────────────────────────────────────────────────────────────────────────────────────────────

/** The band: the rectangle filled with the tint. */
const tintOf = (elements: DrawnElement[], who: MarkWho) => only(elements, `tint of ${who}`, ({type, style}) => type === 'rect' && style.fill === `who.${who}.tint`);
/** A line along the top, drawn as a line or as a low rectangle: the room it takes. */
function topLines(elements: DrawnElement[], who: MarkWho) {
    return elements.flatMap(({type, shape, style}) => {
        if (type === 'line' && style.stroke === `who.${who}.mark`) return [{left: shape.x1, right: shape.x2, top: shape.y1 - style.lineWidth / 2, bottom: shape.y1 + style.lineWidth / 2}];
        if (type === 'rect' && style.fill === `who.${who}.mark`) return [{left: shape.x, right: shape.x + shape.width, top: shape.y, bottom: shape.y + shape.height}];
        return [];
    });
}
/** The edges drawn around a band. */
const edgesOf = (elements: DrawnElement[]) => elements.filter(({type, style}) => type === 'rect' && style.stroke && style.lineWidth !== 0).map(({style}) => ({stroke: style.stroke, lineWidth: style.lineWidth, dash: style.lineDash || null}));

describe('a band says who wrote its value', () => {
    /** One band from day 100 to day 300. */
    const drawBand = (who: MarkWho, extra: Partial<LaneSegment> = {}, options: Options = {}) => {
        const built = build([datum(band(100, 300, who, extra))], options);
        return {built, elements: built.draw('segs')[0]};
    };

    it.each(WHO)('is 24 px high in the tint of its author, corners of 4: %s', (who) => {
        const {built, elements} = drawBand(who);
        const {shape} = tintOf(elements, who);
        // An edge may be drawn inside the band: half a pixel on each side
        expect(shape.x).toBeGreaterThanOrEqual(built.x(day(100)) - 1e-6);
        expect(shape.x + shape.width).toBeLessThanOrEqual(built.x(day(300)) + 1e-6);
        expect(shape.width).toBeGreaterThanOrEqual(199);
        expect(shape.y + shape.height / 2).toEqual(px(built.y(0)));
        expect(shape.height).toBeGreaterThanOrEqual(23);
        expect(shape.height).toBeLessThanOrEqual(24);
        expect(shape.r).toBe(4);
    });

    it.each(['source', 'hand'] as const)('has a line 2.5 px high along its top in the colour of its author, and no edge: %s', (who) => {
        const {built, elements} = drawBand(who);
        const lines = topLines(elements, who);
        expect(lines).toHaveLength(1);
        expect(lines[0]).toMatchObject({top: px(built.y(0) - 12), bottom: px(built.y(0) - 12 + 2.5)});
        // It may stop where the corners start
        expect(lines[0].left - built.x(day(100))).toBeGreaterThanOrEqual(-1e-6);
        expect(lines[0].left - built.x(day(100))).toBeLessThanOrEqual(4);
        expect(built.x(day(300)) - lines[0].right).toBeGreaterThanOrEqual(-1e-6);
        expect(built.x(day(300)) - lines[0].right).toBeLessThanOrEqual(4);
        expect(edgesOf(elements)).toEqual([]);
    });

    it('has a dashed edge and no line when its value is from before the profile', () => {
        const {elements} = drawBand('before');
        expect(topLines(elements, 'before')).toEqual([]);
        expect(edgesOf(elements)).toEqual([{stroke: 'who.before.mark', lineWidth: 1, dash: [3, 2]}]);
    });

    it.each([
        ['source', null],
        ['hand', null],
        ['before', [3, 2]],
    ] as const)('has an edge 1.5 px wide in its own colour when it holds the day chosen, dashed for before the profile: %s', (who, dash) => {
        const {elements} = drawBand(who, {on: true});
        expect(edgesOf(elements)).toEqual([{stroke: `who.${who}.mark`, lineWidth: 1.5, dash}]);
        expect(tintOf(elements, who), 'the same tint').toBeDefined();
        expect(topLines(elements, who)).toHaveLength(who === 'before' ? 0 : 1);
    });

    it('is cut at the edge of the plot when it starts before the window', () => {
        const {built, elements} = drawBand('source', {}, {window: QUARTER});
        const {shape} = tintOf(elements, 'source');
        expect(shape.x).toEqual(px(built.plot.left));
        expect(shape.x + shape.width).toEqual(px(built.x(day(300))));
        for (const line of topLines(elements, 'source')) expect(line.left).toBeGreaterThanOrEqual(built.plot.left - 1e-6);
    });
});

/** Every width of a band, in pixels, from nothing to 300. */
const WIDTHS = Array.from({length: 301}, (_, width) => width);

/** The texts of the bands `segments`, one band a chart: on the axis a pixel is a day. */
function textsOf(segment: LaneSegment) {
    const built = build([datum(segment)]);
    return {built, texts: (built.draw('segs')[0] ?? []).filter(({type}) => type === 'text')};
}

/** The three ways a band meets the window, `width` pixels of it in sight; `air` before its text. */
const PLACES = [
    {place: 'whole in the window', from: () => 100, to: (width: number) => 100 + width, left: () => 100, air: 23},
    {place: 'started before the window', from: () => -50, to: (width: number) => width, left: () => 0, air: 8},
    {place: 'ending after the window', from: (width: number) => DAYS - width, to: () => DAYS + 50, left: (width: number) => DAYS - width, air: 23},
];

describe.each(PLACES)('the value of a band $place', ({from, to, left, air}) => {
    const FIGURE = '0.12 %';
    const NAME = 'justETF';
    const AFTER = 6;
    const at = (width: number, extra: Partial<LaneSegment>, who: MarkWho = 'source') => ({...textsOf(band(from(width), to(width), who, extra)), start: 96 + left(width), end: 96 + left(width) + width});

    // The second is wider than the 40 px a free text needs to be shortened: that rule is not for figures
    it.each([FIGURE, '123 456 789.12 EUR'])('is a figure written whole or not at all, at every width from 0 to 300 px: %s', (figure) => {
        const wrong = WIDTHS.flatMap((width) => {
            const {texts, start, end} = at(width, {text: figure});
            const problems: string[] = [];
            const needed = air + widthOf(figure) + AFTER;
            // A width that is just enough is left out: it is a matter of rounding
            if (width !== needed && texts.length !== (width > needed ? 1 : 0)) problems.push(`${texts.length} texts`);
            for (const text of texts) {
                const span = spanOf(text);
                if (text.style.text !== figure || !span.whole) problems.push(`cut: «${text.style.text}»`);
                if (text.style.overflow === 'truncate') problems.push('left to the canvas to cut');
                if (Math.abs(span.left - (start + air)) > 1e-4) problems.push(`starts ${span.left - start} px in`);
                if (span.right > end - AFTER + 1e-4) problems.push(`ends ${end - span.right} px before the end`);
            }
            return problems.map((problem) => `${width} px: ${problem}`);
        });
        expect(wrong).toEqual([]);
    });

    it('is a free text shortened only when 40 px are left to it, and whole when it fits', () => {
        const wrong = ['ACWI', 'A world fund', 'A fund that follows a world index and says so at length'].flatMap((text) =>
            WIDTHS.flatMap((width) => {
                const {texts, end} = at(width, {text, shorten: true});
                const room = width - air - AFTER;
                const full = widthOf(text);
                if (room === full || room === 40) return [];
                const expected = room > full ? 'whole' : room > 40 ? 'short' : 'none';
                const [written] = texts;
                const got = !written ? 'none' : spanOf(written).whole ? 'whole' : 'short';
                const problems = [];
                if (got !== expected) problems.push(`${got}, not ${expected}`);
                if (written && spanOf(written).right > end - AFTER + 1e-4) problems.push('past the end');
                return problems.map((problem) => `«${text}» in ${width} px: ${problem}`);
            }),
        );
        expect(wrong).toEqual([]);
    });

    it('drops the name of the source first: the name needs the whole value and 8 px on each side', () => {
        const wrong = WIDTHS.flatMap((width) => {
            const {texts, end} = at(width, {text: FIGURE, whoName: NAME});
            const needed = air + widthOf(FIGURE) + 8 + widthOf(NAME) + 8;
            const value = texts.find(({style}) => style.text === FIGURE);
            const name = texts.find(({style}) => style.text !== FIGURE);
            const problems: string[] = [];
            if (width !== needed && !!name !== width > needed) problems.push(name ? 'a name with no room' : 'no name');
            if (name) {
                if (!value) problems.push('a name with no value');
                else if (spanOf(name).left - spanOf(value).right < 8 - 1e-4) problems.push('the name touches the value');
                if (name.style.text !== NAME || !spanOf(name).whole) problems.push(`a name cut: «${name.style.text}»`);
                if (Math.abs(spanOf(name).right - (end - 8)) > 1e-4) problems.push(`the name ends ${end - spanOf(name).right} px before the end`);
            }
            return problems.map((problem) => `${width} px: ${problem}`);
        });
        expect(wrong).toEqual([]);
    });
});

describe('the words of a band', () => {
    const wide = (who: MarkWho, extra: Partial<LaneSegment> = {}) => textsOf(band(100, 400, who, {text: '0.12 %', whoName: 'someone', ...extra}));

    it.each([
        ['source', 'segmentText'],
        ['hand', 'segmentText'],
        ['before', 'who.before.text'],
    ] as const)('are the value in the text colour, muted before the profile, and the author in his own: %s', (who, colour) => {
        const {texts} = wide(who);
        expect(texts.map(({style}) => [style.text, style.fill])).toEqual([
            ['0.12 %', colour],
            ['someone', `who.${who}.text`],
        ]);
    });

    it('are measured in the font they are written in', () => {
        for (const extra of [{}, {text: 'A world fund', shorten: true}]) {
            const {built, texts} = wide('source', extra);
            expect(texts).toHaveLength(2);
            for (const {style} of texts) expect(built.measured).toContain(`${style.font}|${style.text}`);
        }
    });

    it('stand in the middle of the band, and leave the click to it', () => {
        const {built, texts} = wide('hand');
        for (const text of texts) expect(text).toMatchObject({silent: true, style: {y: px(built.y(0)), verticalAlign: 'middle'}});
        expect(texts).toHaveLength(2);
    });

    it('have no name beside a text that was shortened', () => {
        const {texts} = wide('source', {text: 'A fund that follows a world index and says so at length', shorten: true});
        expect(texts).toHaveLength(1);
        expect(spanOf(texts[0]).whole).toBe(false);
    });

    it('have no name when the caller gives none', () => {
        expect(wide('source', {whoName: undefined}).texts).toHaveLength(1);
    });
});

// ─── marks ───────────────────────────────────────────────────────────────────────────────────────────────────────────

/** The marks of a chart as they are drawn: where, in pixels, with what shape and colours. */
function marksOf(built: Built) {
    const series = built.series('marks');
    return series.data.map((entry: any) => {
        const [right, down] = entry.symbolOffset ?? series.symbolOffset;
        return {x: built.x(msDay(entry.value[0])) + right, down, lane: entry.value[1], symbol: entry.symbol, size: Math.max(...[entry.symbolSize].flat()), fill: entry.itemStyle.color, edge: entry.itemStyle.borderColor, edgeWidth: entry.itemStyle.borderWidth};
    });
}

describe('the mark of a version', () => {
    it('is opaque: neither the rail nor a band shows through', () => {
        const {option} = build(VERSIONS);
        const marks = option.series.find(({id}: {id: string}) => id === 'marks');
        for (const datum of marks.data) expect({...marks.itemStyle, ...datum.itemStyle}.opacity).toBe(1);
    });

    const threeOn = (kind: 'rail' | 'band') => (kind === 'rail' ? [rail('geography', {marks: WHO.map((who, index) => ({day: day(100 + 200 * index), who, pickable: true}))})] : [datum(...WHO.map((who, index) => band(100 + 200 * index, 300 + 200 * index, who)))]);

    it('on a rail is a disc of 13 for a source, a diamond of 16 for a hand, a hollow diamond of 12 for before the profile', () => {
        const built = build(threeOn('rail'));
        const ring = {down: 0, lane: 0, edge: 'markRing', edgeWidth: 2};
        expect(marksOf(built)).toEqual([
            {...ring, x: px(96 + 100), symbol: 'circle', size: 13, fill: 'who.source.mark'},
            {...ring, x: px(96 + 300), symbol: 'diamond', size: 16, fill: 'who.hand.mark'},
            {...ring, x: px(96 + 500), symbol: 'diamond', size: 12, fill: 'markRing', edge: 'who.before.mark'},
        ]);
    });

    it('in a band is smaller and stands 12 px in: 10, 12 and the hollow one of 12', () => {
        const marks = marksOf(build(threeOn('band')));
        expect(marks.map(({x, symbol, size}: {x: number; symbol: string; size: number}) => [x, symbol, size])).toEqual([
            [px(96 + 112), 'circle', 10],
            [px(96 + 312), 'diamond', 12],
            [px(96 + 512), 'diamond', 12],
        ]);
        expect(marks.map(({fill}: {fill: string}) => fill)).toEqual(['who.source.mark', 'who.hand.mark', 'markRing']);
        expect(marks[2]).toMatchObject({edge: 'who.before.mark', edgeWidth: 2});
    });

    it('stands in the middle of a band narrower than 24 px, and on its day in one of no width', () => {
        const at = (width: number) => marksOf(build([datum(band(100, 100 + width, 'hand'))]))[0].x;
        expect(at(14)).toEqual(px(96 + 107));
        expect(at(0)).toEqual(px(96 + 100));
    });

    it('is lowered under the name of the lane on a phone, in a band too', () => {
        for (const kind of ['rail', 'band'] as const) {
            const built = build(threeOn(kind), {width: 375});
            expect(built.layout.laneOffset, 'precondition').toBeGreaterThan(0);
            expect(marksOf(built).map(({down}: {down: number}) => down)).toEqual(WHO.map(() => built.layout.laneOffset));
        }
    });

    it.each(['rail', 'band'] as const)('does not change when its day is the one chosen, on a %s', (kind) => {
        const plain = marksOf(build(threeOn(kind)));
        for (const n of [100, 300, 500]) expect(marksOf(build(threeOn(kind), {cursor: day(n), cursorLabel: 'words'})), `day ${n}`).toEqual(plain);
    });
});

describe('the tooltip of a group of versions', () => {
    it('names each one by its day and its author, as its own tooltip does: none for a value from before the profile (GR-D42)', () => {
        const mark = (n: number, who: MarkWho, title: string, author: string) => ({day: day(n), who, pickable: true, tip: {title, rows: [['Who', author]] as [string, string][]}});
        const lane = rail('close', {marks: [mark(100, 'before', 'before the profile', 'nobody'), mark(102, 'hand', 'day 102', 'a hand')]});
        const [group] = build([lane]).option.series.find(({id}: {id: string}) => id === 'marks')!.data;
        expect(group.tip).toEqual({
            title: 'before the profile – day 102',
            rows: [
                ['before the profile', 'nobody'],
                ['day 102', 'a hand'],
            ],
        });
    });
});

// ─── colours ─────────────────────────────────────────────────────────────────────────────────────────────────────────

describe('the colours of a draw', () => {
    it.each([
        {name: 'light', dark: false, share: {source: 0.16, hand: 0.15, before: 0.14}},
        {name: 'dark', dark: true, share: {source: 0.24, hand: 0.24, before: 0.2}},
    ])('hold a mark, a tint on the card and a text for each author, $name theme', ({dark, share}) => {
        const {who} = resolveTimelineColors(dark);
        const card = chartRoles(dark).color('--lf-surface-card');
        const text = {source: PROFILE_TIMELINE_COLORS.sourceText, hand: PROFILE_TIMELINE_COLORS.handText, before: PROFILE_TIMELINE_COLORS.beforeText};
        for (const author of WHO) {
            const mark = themed(PROFILE_TIMELINE_COLORS[author], dark);
            expect(who[author], author).toEqual({mark, tint: mixOklab(card, mark, share[author]), text: themed(text[author], dark)});
        }
    });

    it.each([{dark: false}, {dark: true}])('draw the column in the tint of a source with the edge of the price line, dark: $dark', ({dark}) => {
        const colors = resolveTimelineColors(dark);
        expect(colors.cursor).toBe(themed(PROFILE_TIMELINE_COLORS.source, dark));
        expect(colors.cursorFill).toBe(colors.who.source.tint);
        expect(colors.rail).toBe(chartRoles(dark).color('--lf-chart-grid'));
    });
});
