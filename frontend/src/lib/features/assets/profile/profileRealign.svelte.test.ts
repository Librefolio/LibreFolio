/**
 * profileRealign — the run of «Riallinea» on one asset (87 B4, D-19, D-20): the header's button reads the asset's
 * enrichers again and saves (`refreshProfile`, which tells the user how it went), then the page reads the tab again.
 *
 *   - running for that asset until both are done, and never for the next asset;
 *   - a second click while it runs for that asset starts nothing;
 *   - the page's follow-up (`after`) runs after the refresh, even when the refresh failed;
 *   - one run for the whole app (87 B7): the list starts it after a save, the asset page hears its end (`onRealigned`)
 *     and sees it running.
 */
import {describe, expect, it, vi} from 'vitest';

const {refreshProfile} = vi.hoisted(() => ({refreshProfile: vi.fn()}));
vi.mock('./profileRefresh', () => ({refreshProfile}));

import {createProfileRealign, onRealigned, profileRealign} from './profileRealign.svelte';

const translate = (key: string) => key;

function deferred<T>() {
    let resolve!: (value: T) => void;
    const promise = new Promise<T>((done) => (resolve = done));
    return {promise, resolve};
}

describe('profileRealign', () => {
    it('runs for that asset until the refresh and the page are done, and tells the page after', async () => {
        const refresh = deferred<string>();
        refreshProfile.mockReturnValueOnce(refresh.promise);
        const after = vi.fn(async () => undefined);
        const realign = createProfileRealign(after);
        const run = realign.run(7, translate);
        expect(realign.running(7)).toBe(true);
        expect(realign.running(8), 'never for the next asset').toBe(false);
        expect(after).not.toHaveBeenCalled();
        refresh.resolve('written');
        await expect(run).resolves.toBe('written');
        expect(refreshProfile).toHaveBeenCalledWith(7, translate, {afterSave: false});
        expect(after).toHaveBeenCalledWith(7);
        expect(realign.running(7)).toBe(false);
    });

    it('a second click while it runs for that asset starts nothing', async () => {
        refreshProfile.mockReset();
        const refresh = deferred<string>();
        refreshProfile.mockReturnValueOnce(refresh.promise);
        const realign = createProfileRealign(async () => undefined);
        const first = realign.run(7, translate);
        await expect(realign.run(7, translate)).resolves.toBeNull();
        expect(refreshProfile).toHaveBeenCalledTimes(1);
        refresh.resolve('unchanged');
        await first;
    });

    it('the page reads again after a failed refresh too, and the button is free', async () => {
        refreshProfile.mockReset();
        refreshProfile.mockResolvedValueOnce('failed');
        const after = vi.fn(async () => undefined);
        const realign = createProfileRealign(after);
        await expect(realign.run(3, translate)).resolves.toBe('failed');
        expect(after).toHaveBeenCalledWith(3);
        expect(realign.running(3)).toBe(false);
    });

    it('another asset started meanwhile keeps its own run', async () => {
        refreshProfile.mockReset();
        const first = deferred<string>();
        const second = deferred<string>();
        refreshProfile.mockReturnValueOnce(first.promise).mockReturnValueOnce(second.promise);
        const realign = createProfileRealign(async () => undefined);
        const one = realign.run(1, translate);
        const two = realign.run(2, translate);
        first.resolve('unchanged');
        await one;
        expect(realign.running(2), 'the end of the first run leaves the second running').toBe(true);
        second.resolve('unchanged');
        await two;
        expect(realign.running(2)).toBe(false);
    });

    it('after a save of the enrichers, the refresh says it read the profile, never how many voices changed (87 B5)', async () => {
        refreshProfile.mockReset();
        refreshProfile.mockResolvedValueOnce('written');
        const realign = createProfileRealign(async () => undefined);
        await realign.run(5, translate, {afterSave: true});
        expect(refreshProfile).toHaveBeenCalledWith(5, translate, {afterSave: true});
    });
});

describe('the one «Riallinea» of the app (87 B7)', () => {
    it('tells every page listening which asset it read, and a page that left hears nothing', async () => {
        refreshProfile.mockReset();
        refreshProfile.mockResolvedValueOnce('written');
        const page = vi.fn(async () => undefined);
        const gone = vi.fn(async () => undefined);
        const stopPage = onRealigned(page);
        const stopGone = onRealigned(gone);
        stopGone();
        await profileRealign.run(4, translate, {afterSave: true});
        stopPage();
        expect(refreshProfile).toHaveBeenCalledWith(4, translate, {afterSave: true});
        expect(page).toHaveBeenCalledWith(4);
        expect(gone).not.toHaveBeenCalled();
    });

    it('two assets saved one after the other each keep their own run', async () => {
        refreshProfile.mockReset();
        const first = deferred<string>();
        const second = deferred<string>();
        refreshProfile.mockReturnValueOnce(first.promise).mockReturnValueOnce(second.promise);
        const one = profileRealign.run(11, translate, {afterSave: true});
        const two = profileRealign.run(12, translate, {afterSave: true});
        expect(profileRealign.running(11), 'the second run leaves the first running').toBe(true);
        await expect(profileRealign.run(11, translate), 'a repeat for the first starts nothing').resolves.toBeNull();
        second.resolve('unchanged');
        await two;
        expect(profileRealign.running(11), 'the end of the second leaves the first running').toBe(true);
        first.resolve('unchanged');
        await one;
        expect(profileRealign.running(11)).toBe(false);
        expect(refreshProfile).toHaveBeenCalledTimes(2);
    });

    it('is seen running from any page while it reads', async () => {
        refreshProfile.mockReset();
        const refresh = deferred<string>();
        refreshProfile.mockReturnValueOnce(refresh.promise);
        const run = profileRealign.run(9, translate, {afterSave: true});
        expect(profileRealign.running(9)).toBe(true);
        refresh.resolve('unchanged');
        await run;
        expect(profileRealign.running(9)).toBe(false);
    });
});
