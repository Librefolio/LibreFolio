/**
 * timelineLanes.test.ts — the pure model of the lane timeline (PF-T1, plan PF).
 *
 * The component draws; what it decides lives in `timelineLanes.ts` and is proved here, with no ECharts and no DOM:
 * which marks fuse into a «3», where a click on a group zooms to, how a window follows a chosen tick, what the second
 * click on a tick means, what the vertical mark on «to» says when «to» is not today (PF-D40, PF-D41), how a lane is laid
 * out on a phone, and what the axis calls a day.
 *
 * Of a chart with coupons (GR-7c): when it draws capsules at all, how wide each lane's are, by its own coupons alone
 * (GR-D23), and how far their click reaches (`capsuleSizes`), the taller lanes they need, and whether the period's words have room beside the pill of its last day.
 *
 * Of the versions of a profile (GR-8): how far a mark goes into its own band (`markShift`), that marks group where they are
 * drawn (`markGroupsOf`), and that a rail is no reason for capsules.
 *
 * Days are `YYYY-MM-DD` strings and are read as UTC midnights, so a test never depends on the machine's time zone.
 */
import {describe, expect, it} from 'vitest';

import {
    axisLabelText,
    capsuleSizes,
    DAY_MS,
    dayMs,
    dayPixel,
    drawsCapsules,
    groupMarks,
    groupZoomRange,
    laneLayout,
    markerLabel,
    markGroupsOf,
    markShift,
    msDay,
    nextPick,
    openWindow,
    periodLabelLeft,
    windowContaining,
    windowDays,
    zoomedWindow,
    type MarkWho,
    type TickTone,
    type TimelineLane,
} from './timelineLanes';

const D = (day: string) => dayMs(day);
/** One pixel per day: a group is two marks fewer than `gap` days apart. */
const onePerDay = (day: string) => (D(day) - D('2026-01-01')) / DAY_MS;

describe('days', () => {
    it('reads a day as a UTC midnight and writes it back', () => {
        expect(msDay(D('2026-03-05'))).toBe('2026-03-05');
        expect(D('2026-03-06') - D('2026-03-05')).toBe(DAY_MS);
    });
});

describe('groupMarks — marks closer than 18 px become one group', () => {
    const marks = [{day: '2026-01-01'}, {day: '2026-01-10'}, {day: '2026-01-20'}, {day: '2026-03-01'}];

    it('fuses two marks less than 18 px apart, and the chain that follows', () => {
        const groups = groupMarks(marks, onePerDay);
        // 1 → 10 is 9 px, 10 → 20 is 10 px: all three are one group; 20 Jan → 1 Mar is far.
        expect(groups.map((group) => group.length)).toEqual([3, 1]);
    });

    it('gives the two back when the zoom widens the gap (test 1, second half)', () => {
        const widened = (day: string) => onePerDay(day) * 5; // 9 px → 45 px
        expect(groupMarks(marks, widened).map((group) => group.length)).toEqual([1, 1, 1, 1]);
    });

    it('keeps the order of the marks and never loses one', () => {
        const groups = groupMarks(marks, onePerDay);
        expect(groups.flat().map((mark) => mark.day)).toEqual(marks.map((mark) => mark.day));
    });

    it('takes the gap as a parameter, 18 px by default', () => {
        const two = [{day: '2026-01-01'}, {day: '2026-01-18'}]; // 17 px
        expect(groupMarks(two, onePerDay)).toHaveLength(1);
        expect(groupMarks([{day: '2026-01-01'}, {day: '2026-01-19'}], onePerDay)).toHaveLength(2); // 18 px: apart
        expect(groupMarks(two, onePerDay, 10)).toHaveLength(2);
    });

    it('is empty for no marks', () => {
        expect(groupMarks([], onePerDay)).toEqual([]);
    });
});

/** The day at a pixel, one pixel a day from 1 January 2026. */
const dayAt = (pixel: number) => msDay(D('2026-01-01') + pixel * DAY_MS);
type Written = {from: number; to: number; who?: MarkWho};
/** A lane of bands with a value inside, each from a pixel to another, with a mark on the first day of each. */
function bandLane(...bands: Written[]): TimelineLane {
    return {
        id: 'datum',
        label: 'datum',
        segments: bands.map(({from, to, who}) => ({from: dayAt(from), to: dayAt(to), kind: 'text' as const, text: 'value', who})),
        marks: bands.map(({from, who}) => ({day: dayAt(from), who: who ?? 'source'})),
    };
}

describe('markShift — a mark stands inside the band it opens (GR-D45)', () => {
    /** How far the mark of the first band goes, for a band this wide. */
    const shiftIn = (width: number, who: MarkWho = 'source') => markShift(bandLane({from: 10, to: 10 + width, who}), dayAt(10), onePerDay);

    it.each(['source', 'hand', 'before'] as const)('goes 12 px in, whoever wrote it: %s', (who) => {
        expect(shiftIn(200, who)).toBeCloseTo(12, 6);
        expect(shiftIn(24, who)).toBeCloseTo(12, 6);
    });

    it('stands in the middle of a band narrower than 24 px', () => {
        expect(shiftIn(20)).toBeCloseTo(10, 6);
        expect(shiftIn(3)).toBeCloseTo(1.5, 6);
    });

    it('stays on its day in a band of no width: a value written today', () => {
        expect(shiftIn(0)).toBe(0);
    });

    it('follows the zoom: the same band, wider on screen, takes the whole 12 px', () => {
        const lane = bandLane({from: 0, to: 10, who: 'hand'});
        expect(markShift(lane, dayAt(0), onePerDay)).toBeCloseTo(5, 6);
        expect(markShift(lane, dayAt(0), (day) => onePerDay(day) * 5)).toBeCloseTo(12, 6);
    });

    it('is the shift of the band that starts that day, not of the one that ends there', () => {
        const lane = bandLane({from: 0, to: 100, who: 'source'}, {from: 100, to: 110, who: 'hand'});
        expect(markShift(lane, dayAt(100), onePerDay)).toBeCloseTo(5, 6);
        expect(markShift(lane, dayAt(50), onePerDay), 'no band starts there').toBe(0);
    });

    it('is nothing on a rail, on a band with no author and on a lane with no band: the mark stands on its day', () => {
        const rail: TimelineLane = {id: 'geography', label: 'geography', rail: true, segments: [{from: dayAt(10), to: dayAt(200), kind: 'thin', who: 'source'}], marks: [{day: dayAt(10), who: 'source'}]};
        expect(markShift(rail, dayAt(10), onePerDay)).toBe(0);
        expect(markShift(bandLane({from: 10, to: 200}), dayAt(10), onePerDay)).toBe(0);
        expect(markShift({id: 'bare', label: 'bare', marks: [{day: dayAt(10), who: 'hand'}]}, dayAt(10), onePerDay)).toBe(0);
    });
});

describe('markGroupsOf — marks group where they are drawn', () => {
    const sizes = (lane: TimelineLane) => markGroupsOf([lane], onePerDay).map((group) => group.marks.length);

    it('keeps apart two marks whose days are close, when the shift takes them 18 px from each other', () => {
        // Days 12 px apart; drawn at 6 (the middle of 12 px) and at 24
        const lane = bandLane({from: 0, to: 12, who: 'source'}, {from: 12, to: 200, who: 'hand'});
        expect(groupMarks(lane.marks!, onePerDay), 'precondition: on their days they would be one').toHaveLength(1);
        expect(sizes(lane)).toEqual([1, 1]);
    });

    it('fuses two marks whose days are 20 px apart, when the shift brings them under 18', () => {
        // Drawn at 10 (the middle of 20 px) and at 22 (the middle of 4 px)
        const lane = bandLane({from: 0, to: 20, who: 'source'}, {from: 20, to: 24, who: 'hand'});
        expect(groupMarks(lane.marks!, onePerDay), 'precondition: on their days they would be two').toHaveLength(2);
        expect(sizes(lane)).toEqual([2]);
    });

    it('says how far a single mark goes, and nothing for a group', () => {
        const lane = bandLane({from: 0, to: 200, who: 'source'}, {from: 200, to: 205, who: 'hand'}, {from: 205, to: 210, who: 'source'});
        const groups = markGroupsOf([lane], onePerDay);
        expect(groups.map(({marks, shift}) => [marks.length, shift])).toEqual([
            [1, 12],
            [2, 0],
        ]);
    });

    it('groups on the days themselves where nothing is shifted: a rail, and each lane alone', () => {
        const rail = (id: string): TimelineLane => ({
            id,
            label: id,
            rail: true,
            marks: [
                {day: dayAt(0), who: 'source'},
                {day: dayAt(17), who: 'hand'},
                {day: dayAt(35), who: 'hand'},
            ],
        });
        expect(markGroupsOf([rail('a'), rail('b')], onePerDay).map(({lane, marks, shift}) => [lane, marks.length, shift])).toEqual([
            [0, 2, 0],
            [0, 1, 0],
            [1, 2, 0],
            [1, 1, 0],
        ]);
    });
});

describe('groupZoomRange — a click on a group narrows the zoom to it (test 2)', () => {
    it('spans the group with a margin of one and a half times its width', () => {
        const range = groupZoomRange([{day: '2026-01-01'}, {day: '2026-01-31'}]);
        expect(range.startMs).toBe(D('2026-01-01') - 45 * DAY_MS);
        expect(range.endMs).toBe(D('2026-01-31') + 45 * DAY_MS);
    });

    it('never narrows below ten days of margin: a group of one day still opens', () => {
        const range = groupZoomRange([{day: '2026-02-01'}, {day: '2026-02-02'}]);
        expect(range.startMs).toBe(D('2026-02-01') - 10 * DAY_MS);
        expect(range.endMs).toBe(D('2026-02-02') + 10 * DAY_MS);
    });
});

describe('nextPick — what a click on a tick reports (test 3)', () => {
    it('reports the id of the tick clicked', () => {
        expect(nextPick([], 'c1')).toBe('c1');
        expect(nextPick(['c2'], 'c1')).toBe('c1');
    });

    it('reports nothing on the second click on the one chosen tick', () => {
        expect(nextPick(['c1'], 'c1')).toBeNull();
    });

    it('a tick among several chosen (a whole month) is chosen alone, not cleared', () => {
        expect(nextPick(['c1', 'c2'], 'c1')).toBe('c1');
    });

    it('a click on nothing, or on a tick with no id, reports nothing', () => {
        expect(nextPick(['c1'], null)).toBeNull();
        expect(nextPick([], null)).toBeNull();
    });
});

describe('windowContaining — a chosen tick outside the window moves it (test 4)', () => {
    const start = D('2026-01-01');
    const end = D('2027-01-01');

    it('leaves the window alone while the tick is inside', () => {
        const win = {start: 20, end: 40};
        expect(windowContaining(win, D('2026-04-01'), start, end)).toEqual(win);
    });

    it('slides it, keeping its width, when the tick is to the right', () => {
        const moved = windowContaining({start: 0, end: 20}, D('2026-10-01'), start, end);
        expect(moved.end - moved.start).toBeCloseTo(20, 6);
        const [from, to] = windowDays(moved, start, end);
        expect(D(from)).toBeLessThanOrEqual(D('2026-10-01'));
        expect(D(to)).toBeGreaterThanOrEqual(D('2026-10-01'));
    });

    it('slides it to the left too, and never leaves 0–100', () => {
        const moved = windowContaining({start: 80, end: 100}, D('2026-01-05'), start, end);
        expect(moved.start).toBeGreaterThanOrEqual(0);
        expect(moved.end).toBeLessThanOrEqual(100);
        expect(moved.end - moved.start).toBeCloseTo(20, 6);
        expect(windowDays(moved, start, end)[0] <= '2026-01-05').toBe(true);
    });
});

describe('dayPixel — where a day falls on the plot, from the window alone', () => {
    const start = D('2026-01-01');
    const end = D('2027-01-01'); // 365 days

    it('maps the window onto the plot width', () => {
        const px = dayPixel(start, end, {start: 0, end: 100}, 365);
        expect(px('2026-01-01')).toBeCloseTo(0, 6);
        expect(px('2026-01-11')).toBeCloseTo(10, 6);
        expect(px('2027-01-01')).toBeCloseTo(365, 6);
    });

    it('stretches when the window narrows, so zooming in gives grouped marks back', () => {
        const wide = dayPixel(start, end, {start: 0, end: 100}, 365);
        const zoomed = dayPixel(start, end, {start: 0, end: 10}, 365);
        expect(zoomed('2026-01-11') - zoomed('2026-01-01')).toBeCloseTo((wide('2026-01-11') - wide('2026-01-01')) * 10, 4);
    });
});

describe('openWindow and zoomedWindow', () => {
    const start = D('2026-01-01');
    const end = D('2028-01-01');

    it('opens on the whole axis when no opening is asked', () => {
        expect(openWindow(start, end)).toEqual({start: 0, end: 100});
    });

    it('opens on the days asked, as percentages of the axis, clamped to the axis', () => {
        const win = openWindow(start, end, {from: '2025-06-01', to: '2027-01-01'});
        expect(win.start).toBe(0);
        expect(win.end).toBeCloseTo(50, 0);
    });

    it('zoomedWindow: factor 2 widens, 0.5 narrows, 0 shows all', () => {
        expect(zoomedWindow({start: 40, end: 60}, 2)).toEqual({start: 30, end: 70});
        expect(zoomedWindow({start: 40, end: 60}, 0.5)).toEqual({start: 45, end: 55});
        expect(zoomedWindow({start: 40, end: 60}, 0)).toEqual({start: 0, end: 100});
    });

    it('zoomedWindow: widening past the axis shows all, and a window at an edge stays inside', () => {
        expect(zoomedWindow({start: 10, end: 90}, 2)).toEqual({start: 0, end: 100});
        const edge = zoomedWindow({start: 0, end: 10}, 2);
        expect(edge.start).toBe(0);
        expect(edge.end).toBeCloseTo(20, 6);
    });
});

describe('windowDays — the window as published on the element', () => {
    it('turns percentages into the two days they show', () => {
        expect(windowDays({start: 0, end: 100}, D('2026-01-01'), D('2026-01-11'))).toEqual(['2026-01-01', '2026-01-11']);
        expect(windowDays({start: 50, end: 100}, D('2026-01-01'), D('2026-01-11'))).toEqual(['2026-01-06', '2026-01-11']);
    });
});

describe('markerLabel — the vertical mark on «to» (PF-D40, PF-D41)', () => {
    const fmt = (day: string) => `d:${day}`;

    it('says the word when «to» is today', () => {
        expect(markerLabel('2026-12-15', '2026-12-15', 'today', fmt)).toBe('today');
    });

    it('says the date, never the word, when «to» is not today', () => {
        expect(markerLabel('2026-06-15', '2026-12-15', 'today', fmt)).toBe('d:2026-06-15');
    });
});

describe('laneLayout — a lane on a phone (test 6)', () => {
    it('puts the lane name above the lane at 375 px and gives the axis the whole width', () => {
        const layout = laneLayout(375, 2);
        expect(layout.narrow).toBe(true);
        expect(layout.nameAbove).toBe(true);
        expect(layout.gridLeft).toBeLessThan(24);
        expect(layout.laneHeight).toBeGreaterThanOrEqual(48);
        // nothing leaves the box: the plot has room left of its right edge
        expect(layout.gridLeft + layout.gridRight).toBeLessThan(375 / 4);
    });

    it('keeps the name at the left on a wide card', () => {
        const layout = laneLayout(1000, 2);
        expect(layout.narrow).toBe(false);
        expect(layout.nameAbove).toBe(false);
        expect(layout.gridLeft).toBeGreaterThanOrEqual(80);
    });

    it('takes a wider name column when the caller asks (twenty bonds)', () => {
        expect(laneLayout(1000, 2, 222).gridLeft).toBe(222);
    });

    it('grows with the lanes', () => {
        expect(laneLayout(1000, 3).height).toBeGreaterThan(laneLayout(1000, 2).height);
    });
});

describe('laneLayout with capsules', () => {
    it('makes a lane 44 px high, 56 on a phone where its name is above, and leaves room for the words under the plot', () => {
        expect(laneLayout(900, 2, undefined, true)).toMatchObject({laneHeight: 44, laneOffset: 0, gridBottom: 24, gridTop: 24, height: 24 + 2 * 44 + 24});
        expect(laneLayout(375, 2, undefined, true)).toMatchObject({laneHeight: 56, laneOffset: 10, gridBottom: 24, gridTop: 24, height: 24 + 2 * 56 + 24});
    });

    it('changes nothing across: the name’s column and the width of the plot', () => {
        for (const width of [375, 900]) {
            const {gridLeft, gridRight, nameAbove} = laneLayout(width, 2, 140);
            expect(laneLayout(width, 2, 140, true)).toMatchObject({gridLeft, gridRight, nameAbove});
        }
    });
});

/** A lane of ticks at these pixels: day N of the axis stands at pixel N times the scale of {@link at}. */
type Placed = number | [number, TickTone];
const pixelDay = (pixel: number) => msDay(D('2020-01-01') + pixel * DAY_MS);
const at = (scale: number) => (day: string) => ((D(day) - D('2020-01-01')) / DAY_MS) * scale;
function lane(...placed: Placed[]): TimelineLane {
    return {
        id: 'lane',
        label: 'lane',
        ticks: placed.map((entry) => {
            const [pixel, tone] = typeof entry === 'number' ? [entry, 'collected' as const] : entry;
            return {id: tone === 'pre' || tone === 'end' ? null : String(pixel), day: pixelDay(pixel), tone};
        }),
    };
}
/** The sizes of one lane whose coupons are `distance` px apart. */
const apart = (distance: number) => capsuleSizes([lane(0, 10, 20)], at(distance / 10))[0];

describe('drawsCapsules — which charts have them', () => {
    const only = (extra: Partial<TimelineLane>): TimelineLane[] => [
        {id: 'plain', label: 'plain', segments: [{from: '2026-01-01', to: '2026-02-01', kind: 'text'}]},
        {id: 'x', label: 'x', ...extra},
    ];

    it('a chart where one lane has a tick, a stretch that is yours or a life', () => {
        expect(drawsCapsules(only({ticks: [{id: null, day: '2026-01-01', tone: 'end'}]}))).toBe(true);
        expect(drawsCapsules(only({segments: [{from: '2026-01-01', to: '2026-02-01', kind: 'held'}]}))).toBe(true);
        expect(drawsCapsules(only({segments: [{from: '2026-01-01', to: '2026-02-01', kind: 'life'}]}))).toBe(true);
    });

    it('not the classification card nor the history of a datum: bands, thin spans and marks', () => {
        expect(drawsCapsules(only({segments: [{from: '2026-01-01', to: '2026-02-01', kind: 'thin'}], marks: [{day: '2026-01-01', who: 'hand'}]}))).toBe(false);
        expect(drawsCapsules(only({segments: [], ticks: [], marks: []}))).toBe(false);
        expect(drawsCapsules(only({rail: true, segments: [{from: '2026-01-01', to: '2026-02-01', kind: 'thin', who: 'source'}], marks: [{day: '2026-01-01', who: 'source'}]})), 'nor a rail').toBe(false);
        expect(drawsCapsules([])).toBe(false);
    });
});

describe('capsuleSizes — wide with its sign, or narrow', () => {
    it('is 20 px wide while the closest two are 22 px apart, narrow under it', () => {
        expect(apart(22).width).toBe(20);
        expect(apart(40).width).toBe(20);
        expect(apart(21.9).width).toBe(6);
    });

    it('thins down with the distance, from 6 px to 2', () => {
        expect(apart(12).width).toBe(6);
        expect(apart(5).width).toBeCloseTo(3, 6);
        expect(apart(3).width).toBe(2);
        expect(apart(1).width).toBe(2);
    });

    it('leaves 2 px between two capsules from 4 px of distance up', () => {
        for (let distance = 4; distance <= 60; distance += 0.5) expect(distance - apart(distance).width, `${distance} px apart`).toBeGreaterThanOrEqual(2 - 1e-9);
    });

    it('looks at the closest two, whatever the order of the ticks', () => {
        const [ordered] = capsuleSizes([lane(0, 100, 112, 300)], at(1));
        expect(ordered).toEqual({width: 6, reach: 12});
        expect(capsuleSizes([lane(300, 0, 112, 100)], at(1))).toEqual([ordered]);
    });

    it('is wide for a coupon alone, and for a lane that has none', () => {
        expect(capsuleSizes([lane(50)], at(1))).toEqual([{width: 20, reach: 24}]);
        expect(capsuleSizes([lane([50, 'end'])], at(1))).toEqual([{width: 20, reach: 24}]);
        expect(capsuleSizes([{id: 'plan', label: 'plan'}], at(1))).toHaveLength(1);
    });

    it('does not count the days the bond was not yours, nor the maturity: they are no capsule', () => {
        expect(capsuleSizes([lane(0, [10, 'pre'], 40)], at(1))[0].width).toBe(20);
        expect(capsuleSizes([lane(0, 40, [45, 'end'])], at(1))[0].width).toBe(20);
    });

    it('counts every capsule, whatever its tone', () => {
        const tones: TickTone[] = ['collected', 'expected', 'unknown', 'notRecorded', 'past'];
        for (const tone of tones) expect(capsuleSizes([lane(0, [12, tone])], at(1))[0].width, tone).toBe(6);
    });

    it('decides lane by lane: a crowded one is narrow, the others keep the width of their sign (GR-D23)', () => {
        expect(capsuleSizes([lane(0, 40), lane(0, 12), lane(5)], at(1)).map(({width}) => width)).toEqual([20, 6, 20]);
    });

    it('thins each crowded lane by its own distance', () => {
        const widths = capsuleSizes([lane(0, 12), lane(0, 5), lane(0, 21), lane(0, 22)], at(1)).map(({width}) => width);
        expect(widths).toEqual([6, expect.closeTo(3, 6), 6, 20]);
    });

    it('gives a lane the size it has alone, whatever stands beside it', () => {
        const lanes = [lane(0, 12), lane(0, [23, 'pre'], 60), {id: 'plan', label: 'plan'}, lane([7, 'pre'], [9, 'end']), lane(0, 200), lane(0, 3)];
        expect(capsuleSizes(lanes, at(1))).toEqual(lanes.flatMap((alone) => capsuleSizes([alone], at(1))));
    });
});

describe('capsuleSizes — how far the click reaches', () => {
    it('is 24 px, never more than the distance to the neighbour, never less than the capsule', () => {
        expect(apart(40).reach).toBe(24);
        expect(apart(23).reach).toBeCloseTo(23, 6);
        expect(apart(12).reach).toBeCloseTo(12, 6);
        expect(apart(1)).toEqual({width: 2, reach: 2});
    });

    it('is its own lane’s too', () => {
        expect(capsuleSizes([lane(0, 40), lane(0, 12)], at(1)).map(({reach}) => reach)).toEqual([24, 12]);
    });

    it('stops at a day the bond was not yours, which has its own tooltip; the maturity does not count', () => {
        expect(capsuleSizes([lane(0, [23, 'pre'], 60)], at(1))).toEqual([{width: 20, reach: 23}]);
        expect(capsuleSizes([lane(0, [10, 'pre'], 60)], at(1)), 'not under its own width').toEqual([{width: 20, reach: 20}]);
        expect(capsuleSizes([lane(0, 60, [65, 'end'])], at(1))).toEqual([{width: 20, reach: 24}]);
    });

    it('a monthly bond on a phone, three years on screen: no capsule on another, no click on another’s', () => {
        const days = Array.from({length: 37}, (_, month) => msDay(Date.UTC(2026, month, 28)));
        const layout = laneLayout(375, 1, undefined, true);
        const pixel = dayPixel(D(days[0]), D(days[36]), {start: 0, end: 100}, 375 - layout.gridLeft - layout.gridRight);
        const [{width, reach}] = capsuleSizes([{id: 'monthly', label: 'monthly', ticks: days.map((day) => ({id: day, day, tone: 'collected' as const}))}], pixel);
        expect(width, 'precondition: they are narrow').toBeLessThan(20);
        for (let month = 1; month < days.length; month += 1) {
            const distance = pixel(days[month]) - pixel(days[month - 1]);
            expect(distance - width, days[month]).toBeGreaterThanOrEqual(2 - 1e-9);
            expect(reach, days[month]).toBeLessThanOrEqual(distance + 1e-9);
        }
    });
});

describe('periodLabelLeft — the period’s words under the plot, beside the pill of its last day', () => {
    // The plot is 500 px, the words 80, the pill 40: it stands on `to`, 20 px on each side
    const left = (from: number, to: number, labelWidth = 80) => periodLabelLeft({from, to, plotWidth: 500, labelWidth, markerWidth: 40});

    it('starts 2 px inside the period', () => {
        expect(left(100, 300)).toBe(102);
    });

    it('is not written when less than 6 px are left before the pill', () => {
        expect(left(100, 208), 'the words end at 182, the pill starts at 188').toBe(102);
        expect(left(100, 207)).toBeNull();
        expect(left(100, 130)).toBeNull();
    });

    it('starts at the edge of the plot when the period begins before it', () => {
        expect(left(-900, 300)).toBe(2);
        expect(left(-900, 100)).toBeNull();
    });

    it('is not written for a period out of sight, on either side', () => {
        expect(left(-900, -100)).toBeNull();
        expect(left(600, 900)).toBeNull();
    });

    it('has the whole of what is seen when the pill is out of the plot', () => {
        expect(left(400, 900)).toBe(402);
        expect(left(400, 900, 120), 'longer than the 100 px seen').toBeNull();
    });
});

describe('axisLabelText — what the axis calls a day', () => {
    const months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];

    it('names January by its year, the first of other months by the month, any other day by day and month', () => {
        expect(axisLabelText(D('2026-01-01'), months, false)).toBe('2026');
        expect(axisLabelText(D('2026-03-01'), months, false)).toBe('Mar');
        expect(axisLabelText(D('2026-03-14'), months, false)).toBe('14 Mar');
    });

    it('adds the short year to a month when the axis spans years', () => {
        expect(axisLabelText(D('2026-03-01'), months, true)).toBe('Mar 26');
    });
});
