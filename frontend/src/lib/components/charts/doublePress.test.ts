/**
 * doublePress — two presses on the same thing, close in time, make a double click or a double tap (Vitest, node env).
 * The clock is faked and moved by hand: no test depends on how fast the machine is.
 *
 * @module components/charts/doublePress.test
 */
import {afterEach, beforeEach, describe, expect, it, vi} from 'vitest';
import {createDoublePress, DOUBLE_PRESS_MS} from './doublePress';

beforeEach(() => {
    vi.useFakeTimers();
    vi.setSystemTime(new Date('2026-01-01T00:00:00Z'));
});
afterEach(() => vi.useRealTimers());

const later = (ms: number) => vi.advanceTimersByTime(ms);

describe('createDoublePress', () => {
    it('says yes on the second press of the same thing, no on the first', () => {
        const press = createDoublePress();
        expect(press('USA')).toBe(false);
        later(100);
        expect(press('USA')).toBe(true);
    });

    it('counts a second press at the longest wait, not one millisecond after it', () => {
        const inTime = createDoublePress();
        inTime('USA');
        later(DOUBLE_PRESS_MS);
        expect(inTime('USA')).toBe(true);

        const tooLate = createDoublePress();
        tooLate('USA');
        later(DOUBLE_PRESS_MS + 1);
        expect(tooLate('USA')).toBe(false);
    });

    it('a press that came too late is the first of the next pair', () => {
        const press = createDoublePress();
        press('USA');
        later(DOUBLE_PRESS_MS * 3);
        expect(press('USA')).toBe(false);
        later(50);
        expect(press('USA')).toBe(true);
    });

    it('two different things are no double press; the second one starts its own pair', () => {
        const press = createDoublePress();
        expect(press('USA')).toBe(false);
        later(50);
        expect(press('ITA')).toBe(false);
        later(50);
        expect(press('USA')).toBe(false);
        later(50);
        expect(press('USA')).toBe(true);
    });

    it('a third press starts over: four quick presses make two double presses, never three', () => {
        const press = createDoublePress();
        const answers = [0, 1, 2, 3].map(() => {
            later(50);
            return press('USA');
        });
        expect(answers).toEqual([false, true, false, true]);
    });

    it('each detector keeps its own presses', () => {
        const first = createDoublePress();
        const second = createDoublePress();
        first('USA');
        expect(second('USA')).toBe(false);
        expect(first('USA')).toBe(true);
    });
});
