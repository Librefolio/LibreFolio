// @vitest-environment jsdom
/**
 * The memory of the trajectory as a page reads it (TJ-F0): from a `$derived`. What lands is drawn; a mark by itself redraws
 * nothing, because the live prices mark every minute. What the memory asks and keeps is in `trajectoryStore.test.ts`.
 */
import {beforeEach, describe, expect, it, onTestFinished, vi} from 'vitest';
import {flushSync} from 'svelte';

const queryApi = vi.hoisted(() => vi.fn());

vi.mock('$lib/api', async (importOriginal) => {
    const actual = await importOriginal<typeof import('$lib/api')>();
    return {...actual, zodiosApi: {...(actual.zodiosApi as unknown as Record<string, unknown>), query_risk_api_v1_risk_query_post: queryApi}};
});

import {assertEffectsRun, effectRoot} from '$test/runes.svelte';
import type {TrajectoryQuestion} from '$lib/features/risk/trajectoryLayers';
import {getTrajectorySnapshot, invalidateTrajectory, markTrajectoryStale, queryTrajectory} from '$lib/features/risk/trajectoryStore.svelte';

const DAY = '2026-03-20';
const QUESTION: TrajectoryQuestion = {scope: {kind: 'asset', asset_id: 1}, dateStart: '2026-01-01', dateEnd: DAY, targetCurrency: 'EUR', windowDays: 91, benchmarkId: null, riskFreePercent: 0, layers: ['positions']};

/** The positions of one asset, with `volatility` as its x. */
function answer(volatility: number) {
    const subject = {asset_id: 1, label: 'One', role: 'asset', points: {[DAY]: {x: volatility, y: 0.1, x_err: 0.01, y_err: 0.1, window_return: 0}}, absent: []};
    const output = {kind: 'trajectory_positions', window_days: 91, step_weeks: 1, calendar_id: 'calendar-1', instants: [DAY], subjects: {'asset:1': subject}};
    return {items: [{instance_id: 'positions', analytic_code: 'trajectory_positions', status: 'ok', output, metadata: null, warnings: []}]};
}

/** A page that draws the snapshot: every volatility it drew, one entry a run of its effect; null when there was none. */
function drawn(): (number | null)[] {
    const runs: (number | null)[] = [];
    const {stop} = effectRoot(() => {
        const snapshot = $derived(getTrajectorySnapshot(QUESTION));
        $effect(() => {
            runs.push(snapshot.tracks?.subjects['asset:1'].points[DAY].x ?? null);
        });
    });
    onTestFinished(stop);
    flushSync();
    return runs;
}

beforeEach(() => {
    assertEffectsRun();
    queryApi.mockReset();
    invalidateTrajectory();
});

describe('a page that reads the snapshot in a $derived', () => {
    it('draws the tracks when the answer lands', async () => {
        const runs = drawn();
        expect(runs).toEqual([null]);

        queryApi.mockResolvedValueOnce(answer(0.2));
        await queryTrajectory(QUESTION);
        flushSync();

        expect(runs).toEqual([null, 0.2]);
    });

    it('is not drawn again by a mark, only by the answer to the next question', async () => {
        queryApi.mockResolvedValueOnce(answer(0.2)).mockResolvedValueOnce(answer(0.3));
        await queryTrajectory(QUESTION);
        const runs = drawn();

        markTrajectoryStale('prices');
        markTrajectoryStale('holdings');
        flushSync();
        expect(getTrajectorySnapshot(QUESTION).stale, 'premise: the mark reached what is held').toBe(true);
        expect(runs).toEqual([0.2]);

        await queryTrajectory(QUESTION);
        flushSync();
        expect(runs).toEqual([0.2, 0.3]);
    });
});
