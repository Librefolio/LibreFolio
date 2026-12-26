// @vitest-environment jsdom
/**
 * BusyPanel — the waiting panel of the PAC allocator (P4a, lot P9).
 *
 * While the solver searches the user sees a bar that fills with the time of the search against its limit (PN-R2B); before and
 * after it the bar only moves. It measures the wait, never the work done. The clock is faked: the bar is read through its ARIA
 * values and its `data-mode`.
 */
import {flushSync} from 'svelte';
import {get} from 'svelte/store';
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';
import {cleanup, render, screen, setupI18n} from '$test/component';
import {t} from '$lib/i18n';
import {setPrivacyEnabled} from '$lib/stores/app/privacyStore.svelte';
import {PRIVACY_PLACEHOLDER} from '$lib/utils/privacy/maskable';
import ProfileHarness from '../../__tests__/ProfileHarness.svelte';
import {catalogCurrencyDigits} from '../format';
import {searchTurn} from '../policies';
import {REBALANCER_PLANNER_PROFILE} from '../profile';
import type {BuiltRequest} from '../request';
import type {PlannerReadyResult} from '../types';
import topUp from './__fixtures__/pac-top-up-noroad.json';
import BusyPanel from './BusyPanel.svelte';
import {planMargin} from './model';

beforeAll(async () => {
    await setupI18n();
});

beforeEach(() => {
    vi.useFakeTimers();
    vi.setSystemTime(new Date('2026-11-07T10:00:00Z'));
});

afterEach(() => {
    cleanup();
    vi.useRealTimers();
});

const bar = () => screen.getByTestId('pac-planner-busy-bar');

/**
 * PN-R2B (approved on 24/12/2026): the bar fills only while the search runs, against the engine's limit
 * (`engine_timeout_ms`: 30 s with three CPUs or more, longer when the searches take turns), counted from the moment the
 * search phase begins. Before and after, it moves without numbers. `client_timeout_ms` is the page's own limit and is
 * not shown. The second round counts the same way.
 */
const SEARCH = {engineTimeoutMs: 30_000, onstop: () => {}, progressPhases: ['validate', 'model', 'search', 'verify', 'report']};
const elapsed = () => screen.queryByTestId('pac-planner-busy-elapsed');

describe('BusyPanel bar', () => {
    it('only moves before the search: no figure, no text', () => {
        render(BusyPanel, {...SEARCH, progressPhase: 'model'});
        expect(bar().getAttribute('data-mode')).toBe('indeterminate');
        expect(bar().hasAttribute('aria-valuenow')).toBe(false);
        expect(elapsed()).toBeNull();
    });

    it('counts the search from the moment its phase begins, against the engine limit', async () => {
        const view = render(BusyPanel, {...SEARCH, progressPhase: 'validate'});
        vi.advanceTimersByTime(8_000);
        await view.rerender({...SEARCH, progressPhase: 'search'});
        flushSync();
        expect(bar().getAttribute('data-mode')).toBe('elapsed');
        expect(bar().getAttribute('aria-valuemin')).toBe('0');
        expect(bar().getAttribute('aria-valuemax')).toBe('30');
        expect(bar().getAttribute('aria-valuenow')).toBe('0');
        vi.advanceTimersByTime(15_000);
        flushSync();
        expect(bar().getAttribute('aria-valuenow')).toBe('15');
        expect((bar() as HTMLProgressElement).position).toBe(0.5);
        expect(elapsed()?.getAttribute('data-stage')).toBe('search');
        expect(elapsed()?.textContent).toContain('15');
        expect(elapsed()?.textContent).toContain('30');
    });

    it('stops at the limit and never overflows', () => {
        render(BusyPanel, {...SEARCH, engineTimeoutMs: 10_000, progressPhase: 'search'});
        vi.advanceTimersByTime(40_000);
        flushSync();
        expect(bar().getAttribute('aria-valuenow')).toBe('10');
        expect((bar() as HTMLProgressElement).position).toBe(1);
    });

    it('after the search it moves again, and says the search is over without a number', async () => {
        const view = render(BusyPanel, {...SEARCH, progressPhase: 'search'});
        await view.rerender({...SEARCH, progressPhase: 'verify'});
        flushSync();
        expect(bar().getAttribute('data-mode')).toBe('indeterminate');
        expect(elapsed()?.getAttribute('data-stage')).toBe('done');
        expect(elapsed()?.textContent).not.toMatch(/\d/);
    });

    it('a further round counts its own search from zero', async () => {
        const view = render(BusyPanel, {...SEARCH, progressPhase: 'search', round: 1});
        vi.advanceTimersByTime(20_000);
        flushSync();
        await view.rerender({...SEARCH, progressPhase: 'search', round: 2});
        flushSync();
        expect(bar().getAttribute('aria-valuenow')).toBe('0');
        vi.advanceTimersByTime(6_000);
        flushSync();
        expect(bar().getAttribute('aria-valuenow')).toBe('6');
    });

    it('only moves when the limit is unknown', () => {
        render(BusyPanel, {...SEARCH, engineTimeoutMs: null, progressPhase: 'search'});
        expect(bar().getAttribute('data-mode')).toBe('indeterminate');
        expect(elapsed()).toBeNull();
    });

    it('only moves while the copied data is read again, whatever the limit', () => {
        render(BusyPanel, {...SEARCH, phase: 'refresh', progressPhase: 'search'});
        expect(bar().getAttribute('data-mode')).toBe('indeterminate');
    });

    it('stops its timer when the panel goes away', () => {
        const {unmount} = render(BusyPanel, {...SEARCH, progressPhase: 'search'});
        expect(vi.getTimerCount()).toBeGreaterThan(0);
        unmount();
        expect(vi.getTimerCount()).toBe(0);
    });
});

// V3 of project 67: the phase the calculation reports, by its position in the list the service declares (M11). The label
// is read through its attributes, never through its translated text.
const PHASES = ['validate', 'model', 'search', 'verify', 'report'];
const phase = () => screen.queryByTestId('pac-planner-busy-phase');

describe('BusyPanel phases', () => {
    it('busy panel shows the phase label and its position', () => {
        render(BusyPanel, {engineTimeoutMs: 60_000, onstop: () => {}, progressPhases: PHASES, progressPhase: 'search'});
        const label = phase();
        expect(label).not.toBeNull();
        expect([label?.dataset.progressPhase, label?.dataset.progressIndex, label?.dataset.progressTotal]).toEqual(['search', '3', '5']);
        // The bar fills with the time of the search, never by phase (no percentage, M11).
        expect(bar().getAttribute('data-mode')).toBe('elapsed');
    });

    it("busy panel without phases is today's panel", () => {
        const today = render(BusyPanel, {engineTimeoutMs: 60_000, onstop: () => {}});
        const html = today.container.innerHTML;
        expect(phase()).toBeNull();
        today.unmount();
        const empty = render(BusyPanel, {engineTimeoutMs: 60_000, onstop: () => {}, progressPhases: [], progressPhase: null});
        expect(empty.container.innerHTML).toBe(html);
        empty.unmount();
        // A phase without a declared list (a Tool without phases) changes nothing either.
        const undeclared = render(BusyPanel, {engineTimeoutMs: 60_000, onstop: () => {}, progressPhases: [], progressPhase: 'search'});
        expect(undeclared.container.innerHTML).toBe(html);
    });

    it('an unknown phase is ignored', async () => {
        const view = render(BusyPanel, {engineTimeoutMs: 60_000, onstop: () => {}, progressPhases: PHASES, progressPhase: 'model'});
        expect(phase()?.dataset.progressIndex).toBe('2');
        await view.rerender({engineTimeoutMs: 60_000, onstop: () => {}, progressPhases: PHASES, progressPhase: 'mystery'});
        flushSync();
        expect([phase()?.dataset.progressPhase, phase()?.dataset.progressIndex]).toEqual(['model', '2']);
        await view.rerender({engineTimeoutMs: 60_000, onstop: () => {}, progressPhases: PHASES, progressPhase: 'report'});
        flushSync();
        expect([phase()?.dataset.progressPhase, phase()?.dataset.progressIndex]).toEqual(['report', '5']);
    });
});

/**
 * The rounds (lot PN-P3 of release 1.5). The plan is the engine's answer `pac-top-up-noroad.json`, not proven, with an
 * invented margin set here (the file untouched). The labels are compared with one another, never with a sentence.
 */
type Json = Record<string, any>; // eslint-disable-line @typescript-eslint/no-explicit-any

function keptPlan(margin: {amount: string; currency: string} | null): PlannerReadyResult {
    const result = structuredClone(topUp.result) as Json;
    result.proof.margin = margin;
    return result as unknown as PlannerReadyResult;
}

const BASE = {engineTimeoutMs: 60_000, onstop: () => {}};
const MARGIN = {amount: '4.25', currency: 'EUR'};
const text = (id: string) => screen.queryByTestId(`pac-planner-${id}`)?.textContent?.replace(/\s+/g, ' ').trim() ?? null;

describe('BusyPanel in a further round', () => {
    afterEach(() => setPrivacyEnabled(false));

    it('the first round is today’s panel: no round, no plan kept', () => {
        const today = render(BusyPanel, BASE);
        const html = today.container.innerHTML;
        today.unmount();
        const first = render(BusyPanel, {...BASE, round: 1, kept: null, progressSteps: null});
        expect(first.container.innerHTML).toBe(html);
        expect([text('busy-round'), text('busy-kept'), text('busy-turn')]).toEqual([null, null, null]);
    });

    it('says the round and the plan that stays, with its margin', () => {
        const kept = keptPlan(MARGIN);
        const margin = planMargin(kept, catalogCurrencyDigits(kept.catalogs.currencies));
        expect(margin, 'PREMISE: a margin is published').not.toBeNull();
        render(BusyPanel, {...BASE, round: 2, kept});
        expect(screen.getByTestId('pac-planner-busy').dataset.round).toBe('2');
        expect(text('busy-round')).toContain('2');
        expect(text('busy-kept')).toContain(margin);
    });

    it('without a margin the plan stays all the same, and no figure is made up', () => {
        render(BusyPanel, {...BASE, round: 3, kept: keptPlan(null)});
        expect(text('busy-kept')).toBeTruthy();
        expect(text('busy-kept')).not.toMatch(/\d/);
    });

    it('the margin is personal money: masked in privacy mode', () => {
        setPrivacyEnabled(true);
        render(BusyPanel, {...BASE, round: 2, kept: keptPlan(MARGIN)});
        expect(text('busy-kept')).toContain(PRIVACY_PLACEHOLDER);
        expect(document.body.textContent).not.toMatch(/4[.,]25/);
    });

    it('its button is «this is fine», not «stop waiting», and the hint names the round that is kept', async () => {
        const onstop = vi.fn();
        const button = () => screen.getByTestId('pac-planner-busy-stop');
        const hint = () => button().nextElementSibling?.textContent ?? '';
        const first = render(BusyPanel, {...BASE, onstop});
        const [stop, stopHint] = [button().textContent, hint()];
        first.unmount();
        render(BusyPanel, {...BASE, round: 4, kept: keptPlan(MARGIN), onstop});
        expect(button().textContent).not.toBe(stop);
        expect(hint()).not.toBe(stopHint);
        expect(hint()).toMatch(/3/);
        expect(hint()).not.toMatch(/4/);
        button().click();
        expect(onstop).toHaveBeenCalledTimes(1);
    });
});

describe('BusyPanel turns', () => {
    const built = (kind: 'level' | 'target_first') => ({resolved: {target_fidelity: {kind}}, revision: 1, counts: {assets: 1, operativeBrokers: 1, buyRoutes: 1, fxPairs: 0}}) as unknown as BuiltRequest;
    const turn = () => screen.queryByTestId('pac-planner-busy-turn');

    // The searches have 3 named stages under the score and 4 under «Target first», one more in the plans with the tie-break
    // on the tax set aside; the steps run over every turn. Each row reads the first and the last step of every turn.
    it.each([
        ['the score, 2 turns of 3', false, 6, 2, [1, 3, 4, 6], [1, 1, 2, 2]],
        ['the score, 3 turns of 3', false, 9, 3, [1, 3, 4, 6, 7, 9], [1, 1, 2, 2, 3, 3]],
        ['the score, 2 turns of 4', false, 8, 2, [1, 4, 5, 8], [1, 1, 2, 2]],
        ['the score, 3 turns of 4', false, 12, 3, [1, 4, 5, 8, 9, 12], [1, 1, 2, 2, 3, 3]],
        ['«Target first», 2 turns of 4', true, 8, 2, [1, 4, 5, 8], [1, 1, 2, 2]],
        ['«Target first», 3 turns of 4', true, 12, 3, [1, 4, 5, 8, 9, 12], [1, 1, 2, 2, 3, 3]],
        ['«Target first», 2 turns of 5', true, 10, 2, [1, 5, 6, 10], [1, 1, 2, 2]],
        ['«Target first», 3 turns of 5', true, 15, 3, [1, 5, 6, 10, 11, 15], [1, 1, 2, 2, 3, 3]],
    ])('the turn of a step: %s', (_name, targetFirst, total, turns, steps, expected) => {
        expect(steps.map((step) => searchTurn({step, total}, targetFirst))).toEqual(expected.map((turn) => ({turn, turns})));
    });

    // One turn (every search at once), four turns or more, or a total no count of stages divides.
    it.each([
        ['the score', false, [3, 4, 10, 15, 16]],
        ['«Target first»', true, [4, 5, 6, 9, 16, 20]],
    ])('no turn is told for any other total: %s', (_name, targetFirst, totals) => {
        for (const total of totals) for (const step of [1, total]) expect(searchTurn({step, total}, targetFirst), `${step} of ${total}`).toBeNull();
    });

    it.each([
        ['level', 4, 9, '2', '3'],
        ['target_first', 5, 8, '2', '2'],
        ['target_first', 6, 10, '2', '2'],
    ] as const)('%s, step %i of %i: turn %s of %s', (kind, step, total, expected, turns) => {
        render(BusyPanel, {...BASE, built: built(kind), progressPhases: PHASES, progressPhase: 'search', progressSteps: {step, total}});
        expect([turn()?.dataset.turn, turn()?.dataset.turns]).toEqual([expected, turns]);
        expect(turn()?.textContent).toContain(expected);
    });

    it.each([
        ['every search at once', 'level', 'search', {step: 1, total: 3}],
        ['a count that is no whole number of turns', 'target_first', 'search', {step: 1, total: 9}],
        ['more turns than the searches there are', 'level', 'search', {step: 1, total: 15}],
        ['no step told', 'level', 'search', null],
        ['another phase', 'level', 'verify', {step: 9, total: 9}],
    ] as const)('says nothing for %s', (_name, kind, progressPhase, progressSteps) => {
        render(BusyPanel, {...BASE, built: built(kind), progressPhases: PHASES, progressPhase, progressSteps});
        expect(phase()?.dataset.progressPhase, 'the panel is drawn').toBe(progressPhase);
        expect(turn()).toBeNull();
    });
});

// PN §9.36 (release 1.5): a plan that sells says how many routes it may sell on, after those it may buy on.
describe('BusyPanel snapshot line', () => {
    const counts = {assets: 3, operativeBrokers: 2, buyRoutes: 5, fxPairs: 1};
    const values = {revision: 7, assets: 3, brokers: 2, routes: 5, pairs: 1};

    function lineFor(sellRoutes: number): string | undefined {
        const built = {revision: 7, counts: {...counts, sellRoutes}, resolved: {target_fidelity: {kind: 'level', level: 'balanced'}}} as unknown as BuiltRequest;
        render(ProfileHarness, {props: {profile: REBALANCER_PLANNER_PROFILE, child: BusyPanel, childProps: {built, engineTimeoutMs: null, onstop: () => {}}}});
        return screen.getByTestId('rebalancer-planner-busy-snapshot').textContent?.trim();
    }

    it('counts the SELL routes of a plan that sells', () => {
        expect(lineFor(2)).toBe(get(t)('tools.portfolioRebalancer.planner.busy.snapshotSelling', {values: {...values, sellRoutes: 2}}));
    });

    it('is the line it was when the plan sells nothing', () => {
        expect(lineFor(0)).toBe(get(t)('tools.pacAllocator.planner.busy.snapshot', {values}));
    });
});
