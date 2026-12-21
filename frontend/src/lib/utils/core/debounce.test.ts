import {afterEach, beforeEach, describe, expect, it, vi} from 'vitest';
import {debounce} from './debounce';

beforeEach(() => vi.useFakeTimers());
afterEach(() => vi.useRealTimers());

describe('debounce', () => {
    it('runs once, delayMs after the last call of a burst, with that call’s arguments', () => {
        const fn = vi.fn();
        const run = debounce(fn, 300);

        run('a');
        vi.advanceTimersByTime(200);
        run('b');
        vi.advanceTimersByTime(299);
        expect(fn).not.toHaveBeenCalled();

        vi.advanceTimersByTime(1);
        expect(fn).toHaveBeenCalledTimes(1);
        expect(fn).toHaveBeenCalledWith('b');
    });

    it('can be used again after it has run', () => {
        const fn = vi.fn();
        const run = debounce(fn, 100);

        run(1);
        vi.advanceTimersByTime(100);
        run(2);
        vi.advanceTimersByTime(100);

        expect(fn.mock.calls).toEqual([[1], [2]]);
    });

    it('after() waits its own delay in the same pending slot, and replaces the pending call', () => {
        const fn = vi.fn();
        const run = debounce(fn, 300);

        run('typed');
        run.after(100, 'toggled');
        vi.advanceTimersByTime(99);
        expect(fn).not.toHaveBeenCalled();
        vi.advanceTimersByTime(1);
        expect(fn.mock.calls).toEqual([['toggled']]);

        vi.advanceTimersByTime(1000);
        expect(fn).toHaveBeenCalledTimes(1);
    });

    it('cancel() drops the pending call, and is a no-op with none', () => {
        const fn = vi.fn();
        const run = debounce(fn, 100);

        run.cancel();
        run('x');
        run.cancel();
        vi.advanceTimersByTime(1000);

        expect(fn).not.toHaveBeenCalled();
    });

    it('flush() runs the pending call at once, only once', () => {
        const fn = vi.fn();
        const run = debounce(fn, 100);

        run('x', 2);
        run.flush();
        expect(fn.mock.calls).toEqual([['x', 2]]);

        vi.advanceTimersByTime(1000);
        run.flush();
        expect(fn).toHaveBeenCalledTimes(1);
    });

    it('flush() without a pending call does nothing', () => {
        const fn = vi.fn();
        const run = debounce(fn, 100);

        run.flush();
        run('y');
        vi.advanceTimersByTime(100);
        run.flush();

        expect(fn.mock.calls).toEqual([['y']]);
    });

    it('lets the callback schedule the next run', () => {
        const seen: number[] = [];
        const run = debounce((n: number) => {
            seen.push(n);
            if (n < 3) run(n + 1);
        }, 50);

        run(1);
        vi.advanceTimersByTime(150);

        expect(seen).toEqual([1, 2, 3]);
    });
});
