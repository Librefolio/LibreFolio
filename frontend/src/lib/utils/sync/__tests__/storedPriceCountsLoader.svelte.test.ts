// @vitest-environment jsdom
/**
 * `createStoredPriceCountsLoader`: when a sync dialog counts the stored prices again, what it shows meanwhile, and which
 * answers it drops (X-R29).
 */
import {flushSync} from 'svelte';
import {afterEach, beforeEach, describe, expect, it, vi} from 'vitest';
import {loadStoredPriceCounts, type StoredPriceCount} from '../storedPriceCounts';
import {createStoredPriceCountsLoader} from '../storedPriceCountsLoader.svelte';

vi.mock('../storedPriceCounts', () => ({loadStoredPriceCounts: vi.fn()}));

const ask = vi.mocked(loadStoredPriceCounts);

type Counts = Map<number, StoredPriceCount>;

const FIRST_RANGE = {start: '2025-01-01', end: '2025-01-31'};
const SECOND_RANGE = {start: '2025-02-01', end: '2025-02-28'};
const FIRST: Counts = new Map([[7, {stored: 20, manual: 2}]]);
const SECOND: Counts = new Map([[12, {stored: 5, manual: 0}]]);

/** The questions asked so far, each answered by hand so a case decides the order of the answers. */
let questions: {resolve: (answer: Counts) => void; reject: (error: unknown) => void}[] = [];
let stop: (() => void) | undefined;

beforeEach(() => {
    questions = [];
    ask.mockReset();
    ask.mockImplementation(
        () =>
            new Promise<Counts>((resolve, reject) => {
                questions.push({resolve, reject});
            }),
    );
});

afterEach(() => {
    stop?.();
    stop = undefined;
    vi.restoreAllMocks();
});

/** Lets the loader's promise chain run to its end. */
const settle = () => new Promise<void>((resolve) => setTimeout(resolve, 0));

/** A dialog whose three sources a case can change; the loader lives until the case ends. */
function mountDialog(initial: {open?: boolean; ids?: string[]} = {}) {
    let open = $state(initial.open ?? true);
    let ids = $state.raw<string[]>(initial.ids ?? ['7', '12']);
    let range = $state.raw(FIRST_RANGE);
    let loader!: ReturnType<typeof createStoredPriceCountsLoader>;
    stop = $effect.root(() => {
        loader = createStoredPriceCountsLoader({open: () => open, targetIds: () => ids, range: () => range});
    });
    flushSync();

    return {
        get counts() {
            return loader.counts;
        },
        set(change: {open?: boolean; ids?: string[]; range?: typeof FIRST_RANGE}) {
            if (change.open !== undefined) open = change.open;
            if (change.ids !== undefined) ids = change.ids;
            if (change.range !== undefined) range = change.range;
            flushSync();
        },
    };
}

async function answer(question: number, counts: Counts) {
    questions[question].resolve(counts);
    await settle();
}

describe('createStoredPriceCountsLoader', () => {
    it('asks once on open, with the ids as numbers and the range, and holds the answer', async () => {
        const dialog = mountDialog();

        expect(ask).toHaveBeenCalledTimes(1);
        expect(ask).toHaveBeenCalledWith([7, 12], FIRST_RANGE);
        expect(dialog.counts.size).toBe(0);

        await answer(0, FIRST);
        expect(dialog.counts).toEqual(FIRST);
        expect(ask).toHaveBeenCalledTimes(1);
    });

    it('asks nothing while closed, then asks when it opens', () => {
        const dialog = mountDialog({open: false});

        expect(ask).not.toHaveBeenCalled();
        expect(dialog.counts.size).toBe(0);

        dialog.set({open: true});
        expect(ask).toHaveBeenCalledTimes(1);
    });

    it('asks nothing without target ids, then asks when some arrive', () => {
        const dialog = mountDialog({ids: []});

        expect(ask).not.toHaveBeenCalled();
        expect(dialog.counts.size).toBe(0);

        dialog.set({ids: ['12']});
        expect(ask).toHaveBeenCalledTimes(1);
        expect(ask).toHaveBeenCalledWith([12], FIRST_RANGE);
    });

    it('asks again when the range changes, keeping the previous counts while the answer is pending', async () => {
        const dialog = mountDialog();
        await answer(0, FIRST);

        dialog.set({range: SECOND_RANGE});
        expect(ask).toHaveBeenCalledTimes(2);
        expect(ask).toHaveBeenLastCalledWith([7, 12], SECOND_RANGE);
        expect(dialog.counts).toEqual(FIRST);

        await answer(1, SECOND);
        expect(dialog.counts).toEqual(SECOND);
    });

    it('asks again when the ids change, keeping the previous counts while the answer is pending', async () => {
        const dialog = mountDialog();
        await answer(0, FIRST);

        dialog.set({ids: ['12']});
        expect(ask).toHaveBeenCalledTimes(2);
        expect(ask).toHaveBeenLastCalledWith([12], FIRST_RANGE);
        expect(dialog.counts).toEqual(FIRST);

        await answer(1, SECOND);
        expect(dialog.counts).toEqual(SECOND);
    });

    it('drops a late answer to an earlier question', async () => {
        const dialog = mountDialog();
        dialog.set({range: SECOND_RANGE});

        await answer(1, SECOND);
        expect(dialog.counts).toEqual(SECOND);

        await answer(0, FIRST);
        expect(dialog.counts).toEqual(SECOND);
    });

    it('empties the counts on close, and ignores the answer still on its way', async () => {
        const dialog = mountDialog();
        await answer(0, FIRST);
        dialog.set({range: SECOND_RANGE});
        expect(dialog.counts).toEqual(FIRST);

        dialog.set({open: false});
        expect(dialog.counts.size).toBe(0);

        await answer(1, SECOND);
        expect(dialog.counts.size).toBe(0);
        expect(ask).toHaveBeenCalledTimes(2);
    });

    it('empties the counts and logs the error when a count is rejected', async () => {
        const logged = vi.spyOn(console, 'error').mockImplementation(() => {});
        const dialog = mountDialog();
        await answer(0, FIRST);
        dialog.set({range: SECOND_RANGE});
        const failure = new Error('count unavailable');

        questions[1].reject(failure);
        await settle();

        expect(dialog.counts.size).toBe(0);
        expect(logged).toHaveBeenCalledTimes(1);
        expect(logged).toHaveBeenCalledWith(expect.any(String), failure);
    });
});
