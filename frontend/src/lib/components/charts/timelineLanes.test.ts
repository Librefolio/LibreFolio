/**
 * timelineLanes.test.ts — the pure model of the lane timeline (PF-T1, plan PF).
 *
 * The component draws; what it decides lives in `timelineLanes.ts` and is proved here, with no ECharts and no DOM:
 * which marks fuse into a «3», where a click on a group zooms to, how a window follows a chosen tick, what the second
 * click on a tick means, what the vertical mark on «to» says when «to» is not today (PF-D40, PF-D41), how a lane is laid
 * out on a phone, and what the axis calls a day.
 *
 * Days are `YYYY-MM-DD` strings and are read as UTC midnights, so a test never depends on the machine's time zone.
 */
import {describe, expect, it} from 'vitest';

import {axisLabelText, DAY_MS, dayMs, dayPixel, groupMarks, groupZoomRange, laneLayout, markerLabel, msDay, nextPick, openWindow, windowContaining, windowDays, zoomedWindow} from './timelineLanes';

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
