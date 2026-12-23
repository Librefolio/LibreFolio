// @vitest-environment jsdom
/**
 * The state of L3 over time (TJ-F3): which question it asks, when it asks again, and the window it opens with.
 * The memory is a stand-in that records every question; what it keeps is `trajectoryStore.test.ts`'s. Invented figures.
 */
import {beforeEach, describe, expect, it, onTestFinished, vi} from 'vitest';
import {flushSync} from 'svelte';

const memory = vi.hoisted(() => ({query: vi.fn(), snapshot: vi.fn()}));
vi.mock('../trajectoryStore.svelte', () => ({queryTrajectory: memory.query, getTrajectorySnapshot: memory.snapshot}));

import {assertEffectsRun, effectRoot} from '$test/runes.svelte';
import type {RiskCatalogResponse} from '$lib/features/risk/riskStore.svelte';
import type {TrajectoryQuestion, TrajectoryTracks} from '$lib/features/risk/trajectoryLayers';

import {createL3TrajectoryState, type L3TrajectoryInputs, type L3TrajectoryState} from './l3TrajectoryState.svelte';

const SCOPES = ['asset_set', 'portfolio'];
const CATALOG = {items: ['trajectory_positions', 'trajectory_portfolio'].map((analytic_code) => ({analytic_code, supported_scopes: SCOPES, supported_modes: ['historical']}))} as unknown as RiskCatalogResponse;

/** Tracks of `windowDays`, with a portfolio whose longest window is `longest`. */
function tracks(windowDays: number, longest: number | null): TrajectoryTracks {
    const portfolio = {firstDay: null, appearsOn: null, longestWindowDays: longest, points: {}, absent: [], holdings: {}, cash: {}, sold: {}};
    return {windowDays, stepWeeks: 1, calendarId: 'calendar-1', instants: ['2026-03-20'], subjects: {}, portfolio};
}

const snapshot = (answer: TrajectoryTracks | null) => ({tracks: answer, results: {}, stale: false, missing: []});
/** What the memory answers to a question: the window it asks, or the period's length, with a portfolio `longest` days long. */
const answering = (longest: number | null) => (question: TrajectoryQuestion) => Promise.resolve(snapshot(tracks(question.windowDays ?? 400, longest)));

const asked = () => memory.query.mock.calls.map(([question]) => question as TrajectoryQuestion);
const windows = () => asked().map((question) => question.windowDays);

async function settle(): Promise<void> {
    for (let turn = 0; turn < 6; turn += 1) {
        await Promise.resolve();
        flushSync();
    }
}

function page(changes: Partial<L3TrajectoryInputs> = {}, options: Parameters<typeof createL3TrajectoryState>[1] = {}) {
    let inputs = $state.raw<L3TrajectoryInputs>({
        scope: {kind: 'portfolio', broker_ids: null},
        dateStart: '2025-01-01',
        dateEnd: '2026-03-20',
        targetCurrency: 'EUR',
        riskFreePercent: 0,
        benchmarkId: null,
        catalog: CATALOG,
        reloadMark: 0,
        ...changes,
    } as L3TrajectoryInputs);
    let state!: L3TrajectoryState;
    const {stop} = effectRoot(() => {
        state = createL3TrajectoryState(() => inputs, options);
    });
    onTestFinished(stop);
    flushSync();
    return {
        state,
        change: (next: Partial<L3TrajectoryInputs>) => {
            inputs = {...inputs, ...next};
            flushSync();
        },
    };
}

beforeEach(() => {
    assertEffectsRun();
    memory.query.mockReset().mockImplementation(answering(null));
    memory.snapshot.mockReset().mockReturnValue(snapshot(null));
});

describe('what it asks', () => {
    it('asks nothing, and leaves L3 as it was, without the positions layer', async () => {
        const {state} = page({catalog: {items: []} as unknown as RiskCatalogResponse});
        await settle();

        expect(state.available).toBe(false);
        expect(state.drawn).toBe(false);
        expect(memory.query).not.toHaveBeenCalled();
    });

    it('asks nothing on a single asset, even with the layers published for it: its Risk tab has no L3 over time', async () => {
        const everywhere = {items: CATALOG.items?.map((definition) => ({...definition, supported_scopes: ['asset', ...SCOPES]}))} as unknown as RiskCatalogResponse;
        const {state} = page({scope: {kind: 'asset', asset_id: 7}, catalog: everywhere});
        await settle();

        expect(state.available).toBe(false);
        expect(state.drawn).toBe(false);
        expect(memory.query).not.toHaveBeenCalled();
    });

    it('waits for the benchmark to be confirmed, then asks once, with it', async () => {
        const {state, change} = page({benchmarkId: undefined});
        await settle();
        expect(memory.query).not.toHaveBeenCalled();
        expect(state.drawn).toBe(true);
        expect(state.busy).toBe(true);

        change({benchmarkId: null});
        await settle();

        expect(asked()).toHaveLength(1);
        expect(asked()[0]).toMatchObject({benchmarkId: null, layers: ['positions', 'portfolio']});
        expect(state.busy).toBe(false);
    });

    it('asks again when the page reloads its figures: the memory decides whether the server is called', async () => {
        const {change} = page();
        await settle();

        change({reloadMark: 1});
        await settle();

        expect(asked()).toHaveLength(2);
        expect(asked()[1]).toEqual(asked()[0]);
    });

    it('asks a reload of the same question in silence', async () => {
        const {state, change} = page();
        await settle();
        memory.query.mockImplementationOnce(() => new Promise(() => {}));

        change({reloadMark: 1});
        await settle();

        expect(asked()).toHaveLength(2);
        expect(state.busy).toBe(false);
        expect(state.loading).toBe(false);
    });

    it('asks the narrowed window alone when the memory already knows the portfolio is young', async () => {
        memory.snapshot.mockImplementation((question: TrajectoryQuestion) => snapshot(tracks(question.windowDays ?? 400, 200)));
        memory.query.mockImplementation(answering(200));

        page();
        await settle();

        expect(windows()).toEqual([182]);
    });

    it('stands aside when the first answer fails', async () => {
        memory.query.mockRejectedValueOnce(new Error('unreachable'));
        const {state} = page();
        await settle();

        expect(state.available).toBe(true);
        expect(state.drawn).toBe(false);
    });

    it('keeps the tracks on screen while another window is answered', async () => {
        const {state} = page();
        await settle();
        memory.query.mockImplementationOnce(() => new Promise(() => {}));

        state.choose({kind: 'preset', preset: '3m'});
        await settle();

        expect(state.tracks?.windowDays).toBe(365);
        expect(state.busy).toBe(true);
    });

    // D-24: what the memory holds for a new rate lacks the layers that read it, so it must not replace what is on screen
    it('keeps the tracks on screen, beta included, while a new risk-free rate is answered', async () => {
        const point = {x: 0.2, y: 0.1, x_err: 0.01, y_err: 0.1, window_return: 0, beta: 0.8, sharpe: 1};
        const whole: TrajectoryTracks = {...tracks(365, null), subjects: {'asset:7': {assetId: 7, label: 'Invented', role: 'asset', points: {'2026-03-20': point}, absent: []}}};
        memory.query.mockResolvedValueOnce(snapshot(whole));
        const {state, change} = page({benchmarkId: 9});
        await settle();
        memory.snapshot.mockReturnValue({...snapshot({...whole, subjects: {}}), missing: ['ratios', 'portfolio']});
        memory.query.mockImplementationOnce(() => new Promise(() => {}));

        change({riskFreePercent: 2.5});
        await settle();

        expect(asked()[1]).toMatchObject({benchmarkId: 9, riskFreePercent: 2.5});
        expect(state.tracks).toBe(whole);
        expect(state.busy).toBe(true);
    });
});

describe('the window it opens with', () => {
    it.each<[string, string, number | null]>([
        ['the period, up to a year of it', '2026-02-09', null],
        ['a year, beyond', '2024-01-01', 365],
    ])('opens on %s', async (_case, dateStart, windowDays) => {
        page({dateStart});
        await settle();

        expect(windows()).toEqual([windowDays]);
    });

    it('narrows to what a young portfolio fills, once', async () => {
        memory.query.mockImplementation(answering(200));
        const {state} = page();
        await settle();

        expect(windows()).toEqual([365, 182]);
        expect(state.window).toEqual({kind: 'preset', preset: '6m'});

        state.choose({kind: 'preset', preset: '1y'});
        await settle();
        expect(windows()).toEqual([365, 182, 365]);
    });

    it('narrows once: a later answer does not narrow again', async () => {
        memory.query.mockImplementation(answering(200));
        const {change} = page();
        await settle();
        memory.query.mockImplementation(answering(100));

        change({reloadMark: 1});
        await settle();

        expect(windows()).toEqual([365, 182, 182]);
    });

    it('never narrows over the reader’s choice', async () => {
        memory.query.mockImplementation(answering(120));
        const {state, change} = page({benchmarkId: undefined});
        state.choose({kind: 'preset', preset: '1y'});
        change({benchmarkId: null});
        await settle();

        expect(windows()).toEqual([365]);
    });
});

/** The next question is answered when the case says so. */
function holdNext(): () => void {
    let land: () => void = () => {};
    memory.query.mockImplementationOnce((question: TrajectoryQuestion) => new Promise((resolve) => (land = () => resolve(answering(null)(question)))));
    return () => land();
}

describe('whose benchmark the answer on screen was asked with (B29)', () => {
    it.each<[string, number | null, number | null]>([
        ['none → one', null, 9],
        ['one → none', 9, null],
        ['one → another', 9, 11],
    ])('%s: the old one until the new answer lands', async (_move, from, to) => {
        const {state, change} = page({benchmarkId: from});
        await settle();
        expect(state.benchmarkId).toBe(from);
        const land = holdNext();

        // The picker confirms first, then the new question leaves
        for (const picked of [undefined, to]) {
            change({benchmarkId: picked});
            await settle();
            expect(state.benchmarkId, `picked ${picked}, not answered yet`).toBe(from);
        }

        land();
        await settle();
        expect(state.benchmarkId).toBe(to);
    });

    it('takes the one of an answer the memory holds whole, at once', async () => {
        const {state, change} = page({benchmarkId: null});
        await settle();
        memory.snapshot.mockReturnValue(snapshot(tracks(365, null)));
        holdNext();

        change({benchmarkId: 9});
        await settle();

        expect(state.benchmarkId).toBe(9);
    });
});

describe('a question that fails (B30)', () => {
    const refuseNext = () => memory.query.mockImplementationOnce(() => Promise.reject(new Error('invented: the request was refused')));

    it.each<[string, (view: ReturnType<typeof page>) => void]>([
        ['another benchmark', ({change}) => change({benchmarkId: 9})],
        ['another period', ({change}) => change({dateStart: '2024-01-01'})],
        ['another currency', ({change}) => change({targetCurrency: 'USD'})],
        ['another rate', ({change}) => change({riskFreePercent: 2.5})],
        ['another window', ({state}) => state.choose({kind: 'preset', preset: '6m'})],
    ])('%s: the tracks of the question before leave the screen', async (_what, ask) => {
        const onrefreshfailed = vi.fn();
        const view = page({}, {onrefreshfailed});
        await settle();
        expect(view.state.tracks).not.toBeNull();

        refuseNext();
        ask(view);
        await settle();

        expect(view.state.tracks).toBeNull();
        expect(view.state.benchmarkId).toBeNull();
        expect(view.state.drawn).toBe(false);
        expect(view.state.busy).toBe(false);
        expect(onrefreshfailed, 'the still view and its line say it').not.toHaveBeenCalled();
    });

    it('the same question asked again after a write: the tracks stay, and the page is told once', async () => {
        const onrefreshfailed = vi.fn();
        const {state, change} = page({}, {onrefreshfailed});
        await settle();
        const before = state.tracks;

        refuseNext();
        change({reloadMark: 1});
        await settle();

        expect(state.tracks).toBe(before);
        expect(state.drawn).toBe(true);
        expect(state.busy).toBe(false);
        expect(onrefreshfailed).toHaveBeenCalledTimes(1);
    });

    it('a question the memory holds whole stays on screen when its refresh fails', async () => {
        const onrefreshfailed = vi.fn();
        const {state, change} = page({}, {onrefreshfailed});
        await settle();
        const held = tracks(365, null);
        memory.snapshot.mockReturnValue(snapshot(held));

        refuseNext();
        change({benchmarkId: 9});
        await settle();

        expect(state.tracks).toBe(held);
        expect(state.benchmarkId).toBe(9);
        expect(onrefreshfailed).toHaveBeenCalledTimes(1);
    });

    it('a reload after the failure keeps the whole period on screen until its answer lands', async () => {
        const {state, change} = page();
        await settle();
        refuseNext();
        change({benchmarkId: 9});
        await settle();

        const land = holdNext();
        change({reloadMark: 1});
        await settle();
        expect(state.drawn, 'not a skeleton over the still view').toBe(false);

        land();
        await settle();
        expect(state.drawn).toBe(true);
        expect(state.benchmarkId).toBe(9);
    });

    it('another question after the failure is waited for as the first one was', async () => {
        const {state, change} = page();
        await settle();
        refuseNext();
        change({benchmarkId: 9});
        await settle();

        const land = holdNext();
        change({benchmarkId: 11});
        await settle();
        expect(state.drawn).toBe(true);
        expect(state.busy).toBe(true);
        expect(state.tracks).toBeNull();

        land();
        await settle();
        expect(state.benchmarkId).toBe(11);
    });
});
