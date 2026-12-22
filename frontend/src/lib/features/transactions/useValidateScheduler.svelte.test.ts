/**
 * useValidateScheduler — when a validation runs, and what the state says meanwhile.
 *
 * The three triggers of the transaction form and of the bulk window: a change waits for a pause (500 ms unless told
 * otherwise), the button runs at once and takes the place of a waiting change, 60 s without a change run it by
 * themselves. `isPending` is what the toolbar and `data-busy` read: it is true only while a change is waiting.
 */
import {afterEach, beforeEach, describe, expect, it, vi} from 'vitest';
import {createValidateScheduler, type ValidateReason, type ValidateScheduler, type ValidateSchedulerOptions} from './useValidateScheduler.svelte';

const WAIT = 500;
const IDLE = 60_000;

let scheduler: ValidateScheduler | null = null;

function start(options: Partial<ValidateSchedulerOptions> = {}) {
    const validateFn = vi.fn(async (_reason: ValidateReason) => ({issuesCount: 2}));
    scheduler = createValidateScheduler({enabled: () => true, validateFn, ...options});
    return {scheduler, reasons: () => validateFn.mock.calls.map(([reason]) => reason)};
}

beforeEach(() => {
    vi.useFakeTimers();
});

afterEach(() => {
    scheduler?.dispose();
    scheduler = null;
    vi.useRealTimers();
});

describe('a change', () => {
    it('waits 500 ms from the last one, then runs once', async () => {
        const {scheduler, reasons} = start();
        scheduler.trigger('change');
        await vi.advanceTimersByTimeAsync(WAIT - 1);
        scheduler.trigger('change');
        await vi.advanceTimersByTimeAsync(WAIT - 1);
        expect(reasons()).toEqual([]);
        expect(scheduler.state.isPending).toBe(true);
        await vi.advanceTimersByTimeAsync(1);
        expect(reasons()).toEqual(['change']);
        expect(scheduler.state).toMatchObject({isPending: false, isValidating: false, validateRuns: 1, issuesCount: 2});
    });

    it('waits the pause it is given', async () => {
        const {scheduler, reasons} = start({debounceMs: 50});
        scheduler.trigger('change');
        await vi.advanceTimersByTimeAsync(50);
        expect(reasons()).toEqual(['change']);
    });

    it('is no longer waiting once its validation has started', async () => {
        let answer!: (value: {issuesCount: number}) => void;
        const {scheduler} = start({validateFn: () => new Promise((resolve) => (answer = resolve))});
        scheduler.trigger('change');
        expect(scheduler.state).toMatchObject({isPending: true, isValidating: false});
        await vi.advanceTimersByTimeAsync(WAIT);
        expect(scheduler.state).toMatchObject({isPending: false, isValidating: true});
        answer({issuesCount: 0});
        await vi.advanceTimersByTimeAsync(0);
        expect(scheduler.state).toMatchObject({isPending: false, isValidating: false, issuesCount: 0});
    });

    it('drops the waiting one when automatic validation is off', async () => {
        let enabled = true;
        const {scheduler, reasons} = start({enabled: () => enabled});
        scheduler.trigger('change');
        enabled = false;
        scheduler.trigger('change');
        expect(scheduler.state).toMatchObject({isPending: false, autoDisabled: true});
        await vi.advanceTimersByTimeAsync(IDLE * 2);
        expect(reasons()).toEqual([]);
    });

    it('runs nothing when automatic validation goes off during the wait, and waits no longer', async () => {
        let enabled = true;
        const {scheduler, reasons} = start({enabled: () => enabled});
        scheduler.trigger('change');
        enabled = false;
        await vi.advanceTimersByTimeAsync(WAIT);
        expect(reasons()).toEqual([]);
        expect(scheduler.state.isPending).toBe(false);
    });
});

describe('the button', () => {
    it('runs at once and takes the place of a waiting change', async () => {
        const {scheduler, reasons} = start();
        scheduler.trigger('change');
        scheduler.trigger('manual');
        expect(scheduler.state.isPending).toBe(false);
        expect(reasons()).toEqual(['manual']);
        await vi.advanceTimersByTimeAsync(WAIT * 4);
        expect(reasons()).toEqual(['manual']);
    });

    it('works with automatic validation off', () => {
        const {scheduler, reasons} = start({enabled: () => false});
        scheduler.trigger('manual');
        expect(reasons()).toEqual(['manual']);
    });
});

describe('no change for a while', () => {
    it('runs 60 s after the last change, and the button does not move that moment', async () => {
        const {scheduler, reasons} = start();
        await vi.advanceTimersByTimeAsync(IDLE / 2);
        scheduler.trigger('change');
        await vi.advanceTimersByTimeAsync(IDLE / 2);
        scheduler.trigger('manual');
        await vi.advanceTimersByTimeAsync(IDLE / 2 - 1);
        expect(reasons()).toEqual(['change', 'manual']);
        await vi.advanceTimersByTimeAsync(1);
        expect(reasons()).toEqual(['change', 'manual', 'idle']);
    });
});

describe('the window closes', () => {
    it('drops what was waiting, and nothing runs afterwards', async () => {
        const {scheduler, reasons} = start();
        scheduler.trigger('change');
        scheduler.dispose();
        expect(scheduler.state.isPending).toBe(false);
        scheduler.trigger('change');
        scheduler.trigger('manual');
        await vi.advanceTimersByTimeAsync(IDLE * 2);
        expect(reasons()).toEqual([]);
    });
});
