// @vitest-environment jsdom
//
// The docblock above is load-bearing: under `node` a `.svelte.ts` effect never runs and «forgets nothing» would pass
// vacuously (`$test/runes.svelte`). `assertEffectsRun()` in `beforeAll` fails the file if it is ever lost.
/**
 * profileVisit (87 B6): the asset page forgets its asset's profile reads when the page enters that asset, so a profile
 * written while the user was elsewhere (the weekly read, the read after a save, another browser tab) is read again.
 *
 * Pinned:
 * - entering the page forgets the reads remembered for its asset: the next read asks the server again;
 * - within the visit the reads stay shared: reading twice asks once (the tab, the changes panel and the history window
 *   read together);
 * - moving to another asset forgets that asset's reads; another asset's reads are left alone;
 * - after the visit ends (the page is gone) nothing is forgotten any more.
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';
import {flushSync} from 'svelte';
import {assertEffectsRun, effectRoot, reactiveBox} from '$test/runes.svelte';

const mocks = vi.hoisted(() => ({
    api: {
        query_profile_api_v1_assets_profile_query_post: vi.fn(),
    },
}));
vi.mock('$lib/api', () => ({zodiosApi: mocks.api}));

import {clearProfileMemory, readAssetProfile} from './profileStore';
import {forgetProfileOnVisit} from './profileVisit.svelte';

const queryCall = mocks.api.query_profile_api_v1_assets_profile_query_post;
const RANGE = {start: '2026-01-01', end: '2026-12-02'};

function answer(assetId: number) {
    return {as_of: '2026-12-02T08:00:00Z', items: [{asset_id: assetId, voices: {}, changes: null, error: null}]};
}

/** How many times the server was asked for `assetId`. */
function asked(assetId: number): number {
    return queryCall.mock.calls.filter(([items]) => (items as Array<{asset_id: number}>)[0]?.asset_id === assetId).length;
}

/** The page: a reactive asset id read through a getter, inside an effect root torn down when the case ends. */
function visit(firstId: number) {
    const page = reactiveBox({assetId: firstId});
    const {stop} = effectRoot(() => forgetProfileOnVisit(() => page.assetId));
    flushSync();
    return {
        moveTo(id: number) {
            page.assetId = id;
            flushSync();
        },
        stop,
    };
}

let stops: Array<() => void> = [];

beforeAll(() => assertEffectsRun());

beforeEach(() => {
    clearProfileMemory();
    vi.clearAllMocks();
    queryCall.mockImplementation(async (items: Array<{asset_id: number}>) => answer(items[0].asset_id));
});

afterEach(() => {
    for (const stop of stops) stop();
    stops = [];
    clearProfileMemory();
});

describe('entering the asset page', () => {
    it('forgets the reads remembered for its asset', async () => {
        await readAssetProfile(7, RANGE);
        expect(asked(7)).toBe(1);

        const page = visit(7);
        stops.push(page.stop);
        await readAssetProfile(7, RANGE);

        expect(asked(7)).toBe(2);
    });

    it('keeps the reads shared within the visit', async () => {
        const page = visit(7);
        stops.push(page.stop);
        await readAssetProfile(7, RANGE);
        await readAssetProfile(7, RANGE);

        expect(asked(7)).toBe(1);
    });

    it('forgets the next asset on a move, and leaves the other assets alone', async () => {
        await readAssetProfile(8, RANGE);
        await readAssetProfile(9, RANGE);
        const page = visit(7);
        stops.push(page.stop);

        page.moveTo(8);
        await readAssetProfile(8, RANGE);
        await readAssetProfile(9, RANGE);

        expect(asked(8)).toBe(2);
        expect(asked(9)).toBe(1);
    });

    it('forgets nothing once the page is gone', async () => {
        const page = visit(7);
        page.stop();
        await readAssetProfile(8, RANGE);
        page.moveTo(8);
        await readAssetProfile(8, RANGE);

        expect(asked(8)).toBe(1);
    });
});
