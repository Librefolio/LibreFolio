/**
 * profileMapDiff — what changed in a distribution (87 B3, B-4): the entries that moved, each with its weight before and
 * after in percent and the difference in points, the largest move first; how many stayed the same; and whether the
 * change earns a chart at all (a share's single country does not).
 */
import {describe, expect, it} from 'vitest';
import {BARS_SHOWN, LINES_SHOWN, mapAllocationPoints, mapColorOrder, mapDiff, mapHasChart, shownPart, stepHolding} from './profileMapDiff';

describe('mapDiff — the entries that moved', () => {
    it('keeps only the entries that moved, the largest move first, in percent and points', () => {
        const before = {CHN: '0.312', IND: '0.244', TWN: '0.236', KOR: '0.141', THA: '0.027', IDN: '0.02', MYS: '0.015', PHL: '0.005'};
        const after = {CHN: '0.304', IND: '0.231', TWN: '0.252', KOR: '0.146', THA: '0.027', IDN: '0.02', MYS: '0.015', PHL: '0.005'};
        const diff = mapDiff(before, after);
        expect(diff.changed.map((entry) => entry.key)).toEqual(['TWN', 'IND', 'CHN', 'KOR']);
        expect(diff.changed[0]).toEqual({key: 'TWN', before: '23.6', after: '25.2', delta: '1.6'});
        expect(diff.changed[1]).toEqual({key: 'IND', before: '24.4', after: '23.1', delta: '-1.3'});
        expect(diff.unchanged).toBe(4);
    });

    it('an entry that comes in or goes out has no weight on that side; on a tie, the one weighing more after first', () => {
        const diff = mapDiff({CHN: '0.6', IND: '0.4'}, {CHN: '0.6', TWN: '0.4'});
        expect(diff.changed).toEqual([
            {key: 'TWN', before: null, after: '40', delta: '40'},
            {key: 'IND', before: '40', after: null, delta: '-40'},
        ]);
        expect(diff.unchanged).toBe(1);
    });

    it('the first value of a distribution: every entry comes in', () => {
        const diff = mapDiff(null, {CHN: '0.7', IND: '0.3'});
        expect(diff.changed.map((entry) => [entry.key, entry.before, entry.after])).toEqual([
            ['CHN', null, '70'],
            ['IND', null, '30'],
        ]);
    });

    it('a distribution emptied: every entry goes out', () => {
        expect(mapDiff({CHN: '0.7', IND: '0.3'}, null).changed.map((entry) => entry.after)).toEqual([null, null]);
    });

    it('the same weights written differently are not a move', () => {
        expect(mapDiff({CHN: '0.50', IND: '0.5'}, {CHN: '0.5', IND: '0.500'})).toEqual({changed: [], unchanged: 2});
    });

    it('two moves of the same size: the larger weight after first, then the key', () => {
        const diff = mapDiff({A: '0.1', B: '0.2', C: '0.3'}, {A: '0.2', B: '0.1', C: '0.4'});
        expect(diff.changed.map((entry) => entry.key)).toEqual(['C', 'A', 'B']);
    });

    it('reads nothing that is not a map of weights', () => {
        expect(mapDiff('text', ['a'])).toEqual({changed: [], unchanged: 0});
        expect(mapDiff({CHN: 'not a number'}, {CHN: '1'}).changed).toEqual([{key: 'CHN', before: null, after: '100', delta: '100'}]);
    });
});

describe('mapHasChart — a chart only where there is something to compare', () => {
    it('a single country on both sides (a share): no chart, the table says it', () => {
        expect(mapHasChart({USA: '1'}, {USA: '1'})).toBe(false);
        expect(mapHasChart(null, {USA: '1'})).toBe(false);
        expect(mapHasChart({USA: '1'}, {DEU: '1'})).toBe(false);
    });

    it('several entries on either side: a chart', () => {
        expect(mapHasChart({USA: '1'}, {USA: '0.6', DEU: '0.4'})).toBe(true);
        expect(mapHasChart({USA: '0.6', DEU: '0.4'}, null)).toBe(true);
    });
});

describe('shownPart — the first ones, and how many are left', () => {
    it('ten bars, three lines', () => {
        expect(BARS_SHOWN).toBe(10);
        expect(LINES_SHOWN).toBe(3);
    });

    it('cuts after the limit and counts the rest', () => {
        expect(shownPart([1, 2, 3, 4, 5], 3)).toEqual({shown: [1, 2, 3], hidden: 2});
        expect(shownPart([1, 2], 3)).toEqual({shown: [1, 2], hidden: 0});
    });
});

describe('mapAllocationPoints — the steps as the Dashboard chart reads them', () => {
    it('one point per step, its shares in percent; an emptied step has none', () => {
        const points = mapAllocationPoints([
            {date: '2026-03-31', through: '2026-06-29', value: {CHN: '0.34', IND: '0.66'}},
            {date: '2026-06-30', through: '2026-07-31', value: null},
        ]);
        expect(points).toEqual([
            {
                date: '2026-03-31',
                through: '2026-06-29',
                components: [
                    {name: 'CHN', value: '34', amount: ''},
                    {name: 'IND', value: '66', amount: ''},
                ],
            },
            {date: '2026-06-30', through: '2026-07-31', components: []},
        ]);
    });

    it('finds the step that holds a day', () => {
        const steps = [
            {date: '2026-03-31', through: '2026-06-29'},
            {date: '2026-06-30', through: '2026-09-30'},
        ];
        expect(stepHolding(steps, '2026-06-30')).toBe(steps[1]);
        expect(stepHolding(steps, '2026-06-29')).toBe(steps[0]);
        expect(stepHolding(steps, '2026-01-01')).toBeNull();
    });
});

describe('mapColorOrder — the order the entries take their colours in, over the whole history (87 B3b)', () => {
    it('ranks by the average weight over the steps, as the Dashboard history ranks its rows — not by the last value', () => {
        // IND leads on average (57.5 against 42.5), CHN leads in the last value: the history decides.
        const steps = [{value: {IND: '0.7', CHN: '0.3'}}, {value: {IND: '0.45', CHN: '0.55'}}];
        expect(mapColorOrder(steps)).toEqual(['IND', 'CHN']);
    });

    it('an entry missing from a step weighs 0 there; an emptied step still counts', () => {
        const steps = [{value: {USA: '1'}}, {value: null}, {value: {USA: '0.2', DEU: '0.8'}}];
        // USA (1 + 0 + 0.2) / 3 = 0.4, DEU 0.8 / 3 ≈ 0.27
        expect(mapColorOrder(steps)).toEqual(['USA', 'DEU']);
    });

    it('no history, no order', () => {
        expect(mapColorOrder([])).toEqual([]);
    });
});
