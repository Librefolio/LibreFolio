// @vitest-environment jsdom
/**
 * The pause of a search and the line that says why it closed (lot PN-P3 of release 1.5).
 *
 * The strip: the plan found so far with its margin when the backend publishes one, how long the page waits for an answer,
 * and two buttons. The line after it: one text per reason. Both are read in the four languages of the app, since the
 * margin is set apart inside a translated sentence and the minutes are inflected: what is asserted is what must hold in
 * every language (the figures, the test ids, no leftover of the composition), never a sentence.
 *
 * The plans are the engine's answers `pac-top-up-noroad.json` and `rebalancer-y-top-up.json`, both not proven, with an
 * invented margin set here (the files untouched).
 */
import {flushSync} from 'svelte';
import {afterEach, beforeEach, describe, expect, it, vi} from 'vitest';

vi.mock('$lib/api', () => ({
    zodiosApi: new Proxy({}, {get: () => vi.fn(async () => undefined)}),
    axiosInstance: {get: vi.fn(), post: vi.fn()},
}));

import {cleanup, fireEvent, render, screen, setupI18n} from '$test/component';
import {setPrivacyEnabled} from '$lib/stores/app/privacyStore.svelte';
import {PRIVACY_PLACEHOLDER} from '$lib/utils/privacy/maskable';
import ProfileHarness from '../../__tests__/ProfileHarness.svelte';
import {catalogCurrencyDigits, formatPlannerMoneyPlain} from '../format';
import {PAC_PLANNER_PROFILE, REBALANCER_PLANNER_PROFILE, type PlannerProfile} from '../profile';
import type {RunClosed} from '../run.svelte';
import type {PlannerReadyResult} from '../types';
import pacTopUp from './__fixtures__/pac-top-up-noroad.json';
import rebalancerTopUp from './__fixtures__/rebalancer-y-top-up.json';
import SearchClosed from './SearchClosed.svelte';
import SearchPause from './SearchPause.svelte';

type Json = Record<string, any>; // eslint-disable-line @typescript-eslint/no-explicit-any

const LOCALES = ['en', 'it', 'fr', 'es'];
const TOOLS = [
    ['pac', PAC_PLANNER_PROFILE, pacTopUp.result],
    ['rebalancer', REBALANCER_PLANNER_PROFILE, rebalancerTopUp.result],
] as const;
const MARGIN = {amount: '4.25', currency: 'EUR'};

function plan(source: unknown, {margin = MARGIN as typeof MARGIN | null, budget = '19.9763' as string | null} = {}): PlannerReadyResult {
    const result = structuredClone(source) as Json;
    result.proof.margin = margin;
    for (const stage of result.solver_evidence.stages) {
        stage.settings = stage.settings.filter((setting: Json) => setting.name !== 'time_budget');
        if (budget !== null) stage.settings.push({name: 'time_budget', value: budget});
    }
    return result as unknown as PlannerReadyResult;
}

function strip(profile: PlannerProfile, result: PlannerReadyResult, {answering = false, minutes = 7} = {}) {
    const handlers = {oncontinue: vi.fn(), onaccept: vi.fn()};
    const digits = catalogCurrencyDigits(result.catalogs.currencies);
    render(ProfileHarness, {props: {profile, child: SearchPause, childProps: {pause: {answerWithinMs: minutes * 60_000}, result, digits, answering, ...handlers}}});
    flushSync();
    const get = (id: string) => screen.getByTestId(`${profile.testIdPrefix}-${id}`);
    return {handlers, digits, root: get('pause'), proceed: get('pause-continue'), accept: get('pause-accept'), margin: screen.queryByTestId(`${profile.testIdPrefix}-pause-margin`)};
}

const words = (element: Element) => element.textContent?.replace(/\s+/g, ' ').trim() ?? '';
const numbers = (text: string) => text.match(/\d+/g)?.map(Number) ?? [];

/** What a sentence badly composed leaves behind: the slot of the margin, a placeholder, a value that is not there. */
function expectWhole(text: string): void {
    expect(text).not.toBe('');
    expect(text).not.toMatch(/\u0000|[{}]|undefined|null|NaN|tools\.pacAllocator/);
}

beforeEach(async () => {
    await setupI18n('en');
});

afterEach(() => {
    cleanup();
    setPrivacyEnabled(false);
});

describe('the strip of a paused search', () => {
    it.each(TOOLS)('%s: its own test ids, a named region, the margin as the planner prints it', (_name, profile, source) => {
        const {root, margin, digits} = strip(profile, plan(source));
        expect(root.getAttribute('role')).toBe('region');
        expect(root.getAttribute('aria-label')).toBeTruthy();
        expect(margin?.textContent).toBe(formatPlannerMoneyPlain(MARGIN.amount, MARGIN.currency, {digits}));
    });

    it.each(LOCALES)('%s: whole sentences, with the margin, the seconds of a search and the minutes to answer', async (locale) => {
        await setupI18n(locale);
        const {root, margin} = strip(PAC_PLANNER_PROFILE, plan(pacTopUp.result));
        expectWhole(words(root));
        const status = root.querySelector('[role="status"]') as HTMLElement;
        const sentence = margin?.parentElement as HTMLElement;
        // The margin is inside its sentence: words on both sides of it.
        const [before, after] = words(sentence).split(margin?.textContent?.replace(/\s+/g, ' ') as string);
        expect([before.trim(), after.trim()].every((side) => side.length > 1)).toBe(true);
        // The solver's budget, 19.9763 s, reads 20; the pause, 7 minutes.
        expect(numbers(words(status).replace(words(margin as Element), ''))).toEqual([20, 7]);
    });

    it('PREMISE: the four languages are really read, each with its own words', async () => {
        const texts: string[] = [];
        for (const locale of LOCALES) {
            await setupI18n(locale);
            texts.push(words(strip(PAC_PLANNER_PROFILE, plan(pacTopUp.result)).root));
            cleanup();
        }
        expect(new Set(texts).size).toBe(LOCALES.length);
    });

    it.each(LOCALES)('%s: with no margin and no budget published, no figure is made up', async (locale) => {
        await setupI18n(locale);
        const {root, margin} = strip(PAC_PLANNER_PROFILE, plan(pacTopUp.result, {margin: null, budget: null}));
        expect(margin).toBeNull();
        expectWhole(words(root));
        expect(numbers(words(root)), 'the minutes to answer, nothing else').toEqual([7]);
    });

    it.each([
        [0.2, 1],
        [1.4, 1],
        [5, 5],
    ])('%f minutes to answer read as %i, never zero', (minutes, shown) => {
        const {root} = strip(PAC_PLANNER_PROFILE, plan(pacTopUp.result, {margin: null, budget: null}), {minutes});
        expect(numbers(words(root))).toEqual([shown]);
    });

    it.each(TOOLS)('%s: the margin is personal money, masked in privacy mode', (_name, profile, source) => {
        setPrivacyEnabled(true);
        const {root, margin} = strip(profile, plan(source));
        expect(margin?.textContent).toContain(PRIVACY_PLACEHOLDER);
        expect(words(root)).not.toMatch(/4[.,]25/);
    });

    it('each button gives its own answer', async () => {
        const {handlers, proceed, accept} = strip(PAC_PLANNER_PROFILE, plan(pacTopUp.result));
        await fireEvent.click(proceed);
        expect([handlers.oncontinue.mock.calls.length, handlers.onaccept.mock.calls.length]).toEqual([1, 0]);
        await fireEvent.click(accept);
        expect([handlers.oncontinue.mock.calls.length, handlers.onaccept.mock.calls.length]).toEqual([1, 1]);
    });

    it('while the answer travels neither button acts, and «keep searching» keeps the focus', () => {
        const {handlers, proceed, accept} = strip(PAC_PLANNER_PROFILE, plan(pacTopUp.result), {answering: true});
        expect(proceed).toHaveAttribute('aria-busy', 'true');
        expect(proceed, 'reachable: the native attribute would drop the focus').not.toHaveAttribute('disabled');
        expect(accept).toBeDisabled();
        // `click()`, as a user's: the browser drops it on a disabled control, a dispatched event would go through.
        proceed.click();
        accept.click();
        expect([handlers.oncontinue, handlers.onaccept].map((handler) => handler.mock.calls.length)).toEqual([0, 0]);
    });
});

describe('the line that says why a search closed', () => {
    /** Every reason, `configuration` in its two cases: the draft changed, or only opened again. */
    const CASES: readonly (readonly [RunClosed['reason'], boolean])[] = [
        ['unanswered', false],
        ['yielded', false],
        ['replaced', false],
        ['memory', false],
        ['failed', false],
        ['server_stopping', false],
        ['connection_lost', false],
        ['configuration', true],
        ['configuration', false],
    ];

    function line(profile: PlannerProfile, closed: RunClosed, stale = false): HTMLElement {
        render(ProfileHarness, {props: {profile, child: SearchClosed, childProps: {closed, stale}}});
        flushSync();
        return screen.getByTestId(`${profile.testIdPrefix}-pause-closed`);
    }

    it.each(LOCALES)('%s: every reason has a text of its own', async (locale) => {
        await setupI18n(locale);
        const texts = CASES.map(([reason, stale]) => {
            const shown = line(PAC_PLANNER_PROFILE, {reason, answerWithinMs: 7 * 60_000}, stale);
            expect(shown.dataset.reason).toBe(reason);
            const text = words(shown);
            expectWhole(text);
            expect(numbers(text), reason).toEqual(reason === 'unanswered' ? [7] : []);
            cleanup();
            return text;
        });
        expect(new Set(texts).size).toBe(CASES.length);
    });

    it('is announced, with the Rebalancer’s own test id', () => {
        expect(line(REBALANCER_PLANNER_PROFILE, {reason: 'memory', answerWithinMs: null}).getAttribute('role')).toBe('status');
    });
});
