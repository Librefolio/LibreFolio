// @vitest-environment jsdom
/**
 * oneSyncPerAsset — one sync at a time for each compared asset: a second press while one runs does nothing, the ids name
 * the assets whose sync runs, and an id is freed however its sync ends.
 */
import {flushSync} from 'svelte';
import {describe, expect, it, vi} from 'vitest';
import {createOneSyncPerAsset} from './oneSyncPerAsset.svelte';

function deferred() {
    let resolve!: () => void;
    let reject!: (reason: unknown) => void;
    const promise = new Promise<void>((done, fail) => {
        resolve = done;
        reject = fail;
    });
    return {promise, resolve, reject};
}

describe('createOneSyncPerAsset', () => {
    it('names an asset from the press until its sync ends, and ignores a second press meanwhile', async () => {
        const syncs = createOneSyncPerAsset();
        const running = deferred();
        const first = vi.fn(() => running.promise);
        const second = vi.fn(async () => {});

        const pending = syncs.run(7, first);
        expect([...syncs.ids]).toEqual([7]);
        await syncs.run(7, second);

        expect(first).toHaveBeenCalledTimes(1);
        expect(second).not.toHaveBeenCalled();
        expect([...syncs.ids], 'the ignored press frees nothing').toEqual([7]);

        running.resolve();
        await pending;
        expect([...syncs.ids]).toEqual([]);

        await syncs.run(7, second);
        expect(second).toHaveBeenCalledTimes(1);
    });

    it('runs two assets at once, each freed by its own sync', async () => {
        const syncs = createOneSyncPerAsset();
        const one = deferred();
        const other = deferred();

        const first = syncs.run(7, () => one.promise);
        const second = syncs.run(8, () => other.promise);
        expect([...syncs.ids]).toEqual([7, 8]);

        one.resolve();
        await first;
        expect([...syncs.ids]).toEqual([8]);

        other.resolve();
        await second;
        expect([...syncs.ids]).toEqual([]);
    });

    it('frees an asset whose sync failed, and lets the failure through', async () => {
        const syncs = createOneSyncPerAsset();
        const failure = new Error('provider down');
        const running = deferred();

        const pending = syncs.run(7, () => running.promise);
        running.reject(failure);

        await expect(pending).rejects.toBe(failure);
        expect([...syncs.ids]).toEqual([]);
        const again = vi.fn(async () => {});
        await syncs.run(7, again);
        expect(again).toHaveBeenCalledTimes(1);
    });

    it('tells a reader of the ids each time they change', async () => {
        const syncs = createOneSyncPerAsset();
        const seen: number[][] = [];
        const stop = $effect.root(() => {
            $effect(() => {
                seen.push([...syncs.ids]);
            });
        });
        flushSync();
        const running = deferred();

        const pending = syncs.run(7, () => running.promise);
        flushSync();
        running.resolve();
        await pending;
        flushSync();
        stop();

        expect(seen).toEqual([[], [7], []]);
    });
});
