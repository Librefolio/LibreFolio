// @vitest-environment jsdom
/**
 * The Rebalancer's result header (F4a of project 67, step 4; contract §6.6): the score the plan minimizes, read from the
 * published `score`.
 *   - A weighted fidelity («Balanced» on G5, `rebalancer-browser.json`): one badge, the score `J`.
 *   - «Target first» (`rebalancer-t4-target-first.json`, the engine's answer to T4 with that fidelity): two badges, the
 *     distance over the whole portfolio, then the money lost; no score, which the result does not publish.
 * The notes badge is there in both. The PAC's badges (`fixed_l2`, `shortfall`) are not. Figures are compared with the
 * planner's formatter; no translated sentence is read.
 */
import {flushSync, tick} from 'svelte';
import {afterEach, beforeAll, describe, expect, it, vi} from 'vitest';

vi.mock('$lib/api', () => ({
    zodiosApi: new Proxy({}, {get: () => vi.fn(async () => undefined)}),
    axiosInstance: {get: vi.fn(), post: vi.fn()},
}));

import {cleanup, fireEvent, render, screen, setupI18n} from '$test/component';
import {get} from 'svelte/store';
import {waitLocale} from 'svelte-i18n';
import {locale, t} from '$lib/i18n';
import {setPrivacyEnabled} from '$lib/stores/app/privacyStore.svelte';
import {PRIVACY_PLACEHOLDER} from '$lib/utils/privacy/maskable';
import {toolContractMap} from '$lib/api/tool-contract-map.generated';
import ProfileHarness from '../../__tests__/ProfileHarness.svelte';
import {catalogCurrencyDigits, formatExactMoneyPlain, formatPlannerMoneyPlain, formatPlannerPlainDecimal} from '../format';
import {PAC_PLANNER_PROFILE, REBALANCER_PLANNER_PROFILE} from '../profile';
import type {PlannerReadyResult, RebalancerSolution} from '../types';
import browser from './__fixtures__/rebalancer-browser.json';
import targetFirst from './__fixtures__/rebalancer-t4-target-first.json';
import pacNoroad from './__fixtures__/pac-noroad-100.json';
import pacTargetFirst from './__fixtures__/pac-target-first.json';
import en from '$lib/i18n/en.json';
import OutcomeHeader from './OutcomeHeader.svelte';

beforeAll(async () => {
    await setupI18n();
});

afterEach(() => {
    cleanup();
    setPrivacyEnabled(false);
    vi.useRealTimers();
});

const contract = toolContractMap.portfolio_rebalancer['2.1.0'];
const P = 'rebalancer-planner';

function mounted(fixture: {result: unknown}, parse = true): RebalancerSolution['score'] {
    const result = (parse ? contract.output.parse(fixture.result) : fixture.result) as unknown as PlannerReadyResult;
    render(ProfileHarness, {
        props: {
            profile: REBALANCER_PLANNER_PROFILE,
            child: OutcomeHeader,
            childProps: {result, revision: 1, apiVersion: '2.1.0', digits: catalogCurrencyDigits(result.catalogs.currencies), disabled: false, onedit: vi.fn(), oncalculate: vi.fn(), ongotoproof: vi.fn()},
        },
    });
    flushSync();
    return (result as unknown as {primary_solution: RebalancerSolution}).primary_solution.score;
}

const objectives = () => [...document.querySelectorAll(`[data-testid="${P}-outcome-objective"]`)].map((item) => item.getAttribute('data-objective'));
const objective = (code: string) => document.querySelector(`[data-testid="${P}-outcome-objective"][data-objective="${code}"]`)?.textContent?.trim() ?? '';

describe('the Rebalancer result header', () => {
    it('a weighted fidelity shows the score it minimizes', () => {
        const score = mounted(browser);
        expect(objectives()).toEqual(['plan_score']);
        expect(objective('plan_score')).toContain(formatExactMoneyPlain(score.plan_score!));
        expect(screen.getByTestId(`${P}-outcome-notes`)).toBeTruthy();
    });

    it('«Target first» shows the distance, then the money lost, and no score', () => {
        document.body.innerHTML = '';
        const score = mounted(targetFirst);
        expect(score.plan_score).toBeNull();
        expect(objectives()).toEqual(['target_distance', 'wealth_loss']);
        expect(objective('target_distance')).toContain(formatExactMoneyPlain(score.distance_per_wealth));
        expect(objective('wealth_loss')).toContain(formatExactMoneyPlain(score.wealth_loss));
        expect(screen.getByTestId(`${P}-outcome-notes`)).toBeTruthy();
    });

    it('the score badge names its three parts: λ, the distance and money lost', async () => {
        vi.useFakeTimers();
        const result = structuredClone(browser.result) as Record<string, any>; // eslint-disable-line @typescript-eslint/no-explicit-any
        // λ that is not 1, so the tip shows it (the variant goes to the component directly, not through the codec).
        result.primary_solution.score.distance_weight = {kind: 'finite_decimal', value: '0.25'};
        const score = mounted({result}, false);
        const badge = document.querySelector(`[data-testid="${P}-outcome-objective"][data-objective="plan_score"] span`) as HTMLElement;
        // mouseenter does not bubble: aimed at the tooltip's wrapper, the badge's parent.
        await fireEvent.mouseEnter(badge.parentElement as HTMLElement);
        vi.advanceTimersByTime(600);
        flushSync();
        await tick();
        const tip = screen.getByTestId('tooltip-content').textContent ?? '';
        expect(tip).toContain(formatPlannerPlainDecimal('0.25'));
        expect(tip).toContain(formatExactMoneyPlain(score.distance_per_wealth));
        expect(tip).toContain(formatExactMoneyPlain(score.wealth_loss));
    });

    it('a plan not proven shows its margin in the proof badge, masked and unmasked in place (lot MG)', async () => {
        // The G5 answer made not proven, with the margin the backend publishes (the fixture file untouched).
        const variant = structuredClone(browser) as {result: Record<string, unknown>};
        variant.result.proof = {kind: 'not_proven', reason_code: 'allocation.proof_not_confirmed', margin: {amount: '0.14', scale_end: '14.85', currency: 'EUR'}};
        mounted(variant);
        const badge = () => document.querySelector('[data-badge="proof"]')?.textContent ?? '';
        const digits = catalogCurrencyDigits((browser.result as {catalogs: {currencies: Parameters<typeof catalogCurrencyDigits>[0]}}).catalogs.currencies);
        expect(badge()).toContain(formatPlannerMoneyPlain('0.14', 'EUR', {digits}));
        setPrivacyEnabled(true);
        flushSync();
        await tick();
        expect(badge()).toContain(PRIVACY_PLACEHOLDER);
        setPrivacyEnabled(false);
        flushSync();
        await tick();
        expect(badge()).toContain(formatPlannerMoneyPlain('0.14', 'EUR', {digits}));
    });

    it('in privacy mode the money of the header is masked and unmasked in place', async () => {
        const score = mounted(browser);
        setPrivacyEnabled(true);
        flushSync();
        await tick();
        expect(objective('plan_score')).toContain(PRIVACY_PLACEHOLDER);
        setPrivacyEnabled(false);
        flushSync();
        await tick();
        expect(objective('plan_score')).toContain(formatExactMoneyPlain(score.plan_score!));
        expect(objective('plan_score')).not.toContain(PRIVACY_PLACEHOLDER);
    });
});

/**
 * SLIP-D3 of project 67: the objectives and the notes sit beside a plan. A result with no plan (here the G5 answer
 * stripped of its plan, as a «no plan found» reads) shows neither, in both Tools: the list is drawn only with a plan.
 */
describe('the header of a result with no plan', () => {
    it.each([
        ['PAC', PAC_PLANNER_PROFILE, 'pac-planner'],
        ['Rebalancer', REBALANCER_PLANNER_PROFILE, 'rebalancer-planner'],
    ])('%s: no objectives list, no notes badge', (_name, profile, prefix) => {
        const result = structuredClone(browser.result) as Record<string, unknown>;
        delete result.primary_solution;
        result.result_state = 'ready_no_incumbent';
        result.outcome = 'no_incumbent';
        render(ProfileHarness, {
            props: {
                profile,
                child: OutcomeHeader,
                childProps: {result: result as unknown as PlannerReadyResult, revision: 1, apiVersion: '2.1.0', digits: catalogCurrencyDigits(browser.result.catalogs.currencies), disabled: false, onedit: vi.fn(), oncalculate: vi.fn(), ongotoproof: vi.fn()},
            },
        });
        flushSync();
        expect(screen.getByTestId(`${prefix}-outcome`)).toBeTruthy();
        expect(screen.queryByTestId(`${prefix}-outcome-objectives`)).toBeNull();
        expect(screen.queryByTestId(`${prefix}-outcome-notes`)).toBeNull();
    });
});

/** SLIP-D3b of project 67: the PAC's header shows its score too, as the Rebalancer's (the developer's principle, 03/12). */
describe('the PAC result header shows the score (SLIP-D3b)', () => {
    it('one badge, the score J, then the notes', () => {
        const pacContract = toolContractMap.pac_allocator['2.1.0'];
        const result = pacContract.output.parse(pacNoroad.result) as unknown as PlannerReadyResult;
        render(ProfileHarness, {
            props: {
                profile: PAC_PLANNER_PROFILE,
                child: OutcomeHeader,
                childProps: {result, revision: 1, apiVersion: '2.1.0', digits: catalogCurrencyDigits(result.catalogs.currencies), disabled: false, onedit: vi.fn(), oncalculate: vi.fn(), ongotoproof: vi.fn()},
            },
        });
        flushSync();
        const score = (result as unknown as {primary_solution: RebalancerSolution}).primary_solution.score;
        const badges = [...document.querySelectorAll('[data-testid="pac-planner-outcome-objective"]')];
        expect(badges.map((item) => item.getAttribute('data-objective'))).toEqual(['plan_score']);
        expect(badges[0].textContent).toContain(formatExactMoneyPlain(score.plan_score!));
        expect(screen.getByTestId('pac-planner-outcome-notes')).toBeTruthy();
    });
});

/**
 * SLIP-D3b: the PAC's «Target first» header (the engine's PAC answer): the distance in money and the money lost, the money
 * lost with the PAC's own help, the one of its «Costs and fees» tile.
 */
describe('the PAC «Target first» header (SLIP-D3b)', () => {
    it("the distance, then the money lost with the PAC's costs help", async () => {
        vi.useFakeTimers();
        const pacContract = toolContractMap.pac_allocator['2.1.0'];
        const result = pacContract.output.parse(pacTargetFirst.result) as unknown as PlannerReadyResult;
        render(ProfileHarness, {
            props: {
                profile: PAC_PLANNER_PROFILE,
                child: OutcomeHeader,
                childProps: {result, revision: 1, apiVersion: '2.1.0', digits: catalogCurrencyDigits(result.catalogs.currencies), disabled: false, onedit: vi.fn(), oncalculate: vi.fn(), ongotoproof: vi.fn()},
            },
        });
        flushSync();
        const badges = () => [...document.querySelectorAll('[data-testid="pac-planner-outcome-objective"]')];
        expect(badges().map((item) => item.getAttribute('data-objective'))).toEqual(['target_distance', 'wealth_loss']);
        const help = (en as Record<string, any>).tools.pacAllocator.planner.result.kpi.help.explicitCost as string; // eslint-disable-line @typescript-eslint/no-explicit-any
        const lost = badges()[1].querySelector('span') as HTMLElement;
        // mouseenter does not bubble: aimed at the tooltip's wrapper, the badge's parent.
        await fireEvent.mouseEnter(lost.parentElement as HTMLElement);
        vi.advanceTimersByTime(600);
        flushSync();
        await tick();
        const tip = screen.getByTestId('tooltip-content').textContent ?? '';
        expect(tip).toContain(help);
        expect(tip, "the Rebalancer's help names tiles the PAC has not").not.toContain((en as Record<string, any>).tools.portfolioRebalancer.planner.result.kpi.moneyLostHelp); // eslint-disable-line @typescript-eslint/no-explicit-any
    });
});

/**
 * SLIP-D3b2 of project 67 (the coordinator, 03/12): the distance's help, one text per Tool, as the costs'. The PAC's says
 * the distance is measured on the base of the targets (R), which leaves out the cash that cannot reach a buy; the
 * Rebalancer's, on the whole portfolio.
 */
describe('the PAC distance help (SLIP-D3b2)', () => {
    it("the distance badge of the PAC carries the PAC's help", async () => {
        vi.useFakeTimers();
        const pacContract = toolContractMap.pac_allocator['2.1.0'];
        const result = pacContract.output.parse(pacTargetFirst.result) as unknown as PlannerReadyResult;
        render(ProfileHarness, {
            props: {
                profile: PAC_PLANNER_PROFILE,
                child: OutcomeHeader,
                childProps: {result, revision: 1, apiVersion: '2.1.0', digits: catalogCurrencyDigits(result.catalogs.currencies), disabled: false, onedit: vi.fn(), oncalculate: vi.fn(), ongotoproof: vi.fn()},
            },
        });
        flushSync();
        const badge = document.querySelector('[data-testid="pac-planner-outcome-objective"][data-objective="target_distance"] span') as HTMLElement;
        // mouseenter does not bubble: aimed at the tooltip's wrapper, the badge's parent.
        await fireEvent.mouseEnter(badge.parentElement as HTMLElement);
        vi.advanceTimersByTime(600);
        flushSync();
        await tick();
        const tip = screen.getByTestId('tooltip-content').textContent ?? '';
        const catalogue = en as Record<string, any>; // eslint-disable-line @typescript-eslint/no-explicit-any
        expect(tip).toContain(catalogue.tools.pacAllocator.planner.result.header.distanceHelp);
        expect(tip).not.toContain(catalogue.tools.portfolioRebalancer.planner.result.header.distanceHelp);
    });
});

/**
 * PN-R2B of release 1.5 (points 1–3 and 7, approved by the developer on 24/12/2026): above the badges two tiles,
 * «How good it is» and «Score». The first says what the proof says and, with a published margin, by how much the plan
 * could be bettered, on a green-to-yellow colour (`planMarginScale`); the badge of the proof takes the same colour.
 * The second has the score and what it is; under «Target first» the distance and the money lost. Every figure shown is
 * a published one, the end of the scale apart (the plan's base × 0,00025). The score's tooltip opens from the tile's
 * title and from the badge, with the same text, three paragraphs, in the four languages.
 */
const BASE = 'tools.pacAllocator.planner.result.quality';

type Json = Record<string, any>; // eslint-disable-line @typescript-eslint/no-explicit-any

function show(result: Json, profile = REBALANCER_PLANNER_PROFILE): PlannerReadyResult {
    render(ProfileHarness, {
        props: {
            profile,
            child: OutcomeHeader,
            childProps: {result: result as unknown as PlannerReadyResult, revision: 1, apiVersion: '2.1.0', digits: catalogCurrencyDigits(result.catalogs.currencies), disabled: false, onedit: vi.fn(), oncalculate: vi.fn(), ongotoproof: vi.fn()},
        },
    });
    flushSync();
    return result as unknown as PlannerReadyResult;
}

function variant(proof: Json): Json {
    const result = structuredClone(browser.result) as Json;
    result.proof = proof;
    return result;
}

const notProven = (amount: string | null) => ({kind: 'not_proven', reason_code: 'allocation.proof_not_confirmed', margin: amount === null ? null : {amount, currency: 'EUR'}});
/** The base of the fixture, 59391.47 EUR: the colour is full yellow at base × 0,00025 ≈ 14.85 EUR. */
const BASE_VALUE = Number((browser.result as Json).primary_solution.accounting.fixed_reference.value.display_decimal);

const tile = () => screen.queryByTestId(`${P}-outcome-quality`);
const badge = () => document.querySelector<HTMLElement>('[data-badge="proof"] span');
const money = (amount: string) => formatPlannerMoneyPlain(amount, 'EUR', {digits: catalogCurrencyDigits((browser.result as Json).catalogs.currencies)});

describe('the header says how good the plan is (PN-R2B)', () => {
    it('proven: the tile says so, with no colour scale, and the badge keeps its green', () => {
        show(structuredClone(browser.result) as Json);
        expect(tile()?.getAttribute('data-state')).toBe('proven');
        expect(tile()?.textContent).toContain(get(t)(`${BASE}.provenText`));
        expect(tile()?.hasAttribute('data-margin-level')).toBe(false);
        expect(screen.queryByTestId(`${P}-outcome-quality-scale`)).toBeNull();
        expect(badge()?.hasAttribute('data-margin-level')).toBe(false);
    });

    it('with a margin: the tile says it, and tile and badge share the colour and the scale', () => {
        show(variant(notProven('0.14')));
        const level = ((0.14 / (BASE_VALUE * 0.00025)) * 100).toFixed(1);
        expect(tile()?.getAttribute('data-state')).toBe('within');
        expect(tile()?.textContent).toContain(money('0.14'));
        expect(tile()?.textContent).toContain(get(t)(`${BASE}.within`, {values: {margin: money('0.14')}}));
        expect(tile()?.getAttribute('data-margin-level')).toBe(level);
        expect(badge()?.getAttribute('data-margin-level')).toBe(level);
        const scale = screen.getByTestId(`${P}-outcome-quality-scale`);
        expect(scale.textContent).toContain(money('0'));
        expect(scale.textContent).toContain(get(t)(`${BASE}.scaleEnd`, {values: {amount: money((BASE_VALUE * 0.00025).toFixed(2))}}));
    });

    it('a margin past the end of the scale is full yellow', () => {
        show(variant(notProven('500')));
        expect(tile()?.getAttribute('data-margin-level')).toBe('100.0');
    });

    it('not proven with no margin: yellow, and it does not know by how much', () => {
        show(variant(notProven(null)));
        expect(tile()?.getAttribute('data-state')).toBe('unknown');
        expect(tile()?.textContent).toContain(get(t)(`${BASE}.unknownText`));
        expect(screen.queryByTestId(`${P}-outcome-quality-scale`)).toBeNull();
        expect(badge()?.hasAttribute('data-margin-level')).toBe(false);
        expect(badge()?.textContent?.trim()).toBeTruthy();
    });

    it('the margin and the end of the scale are personal money: masked in privacy mode, both ways', async () => {
        show(variant(notProven('0.14')));
        const end = money((BASE_VALUE * 0.00025).toFixed(2));
        setPrivacyEnabled(true);
        flushSync();
        await tick();
        expect(tile()?.textContent).toContain(PRIVACY_PLACEHOLDER);
        expect(tile()?.textContent).not.toContain(end);
        expect(screen.getByTestId(`${P}-outcome-score`).textContent).toContain(PRIVACY_PLACEHOLDER);
        setPrivacyEnabled(false);
        flushSync();
        await tick();
        expect(tile()?.textContent).toContain(end);
    });

    it('a result with no plan has no tiles', () => {
        const result = structuredClone(browser.result) as Json;
        delete result.primary_solution;
        result.result_state = 'ready_no_incumbent';
        result.outcome = 'no_incumbent';
        show(result);
        expect(tile()).toBeNull();
        expect(screen.queryByTestId(`${P}-outcome-score`)).toBeNull();
    });
});

describe('the score tile (PN-R2B)', () => {
    it('a weighted fidelity: the score, and the costs inside it', () => {
        const result = show(structuredClone(browser.result) as Json);
        const score = (result as unknown as {primary_solution: RebalancerSolution}).primary_solution.score;
        const box = screen.getByTestId(`${P}-outcome-score`);
        expect(box.getAttribute('data-kind')).toBe('score');
        expect(box.textContent).toContain(formatExactMoneyPlain(score.plan_score!));
        expect(box.textContent).toContain(formatExactMoneyPlain(score.wealth_loss));
        expect(screen.getByTestId(`${P}-outcome-score-title`)).toBeTruthy();
    });

    it('«Target first»: the distance and the money lost, no score and no score title', () => {
        const result = show(contract.output.parse(targetFirst.result) as unknown as Json);
        const score = (result as unknown as {primary_solution: RebalancerSolution}).primary_solution.score;
        const box = screen.getByTestId(`${P}-outcome-score`);
        expect(box.getAttribute('data-kind')).toBe('target_first');
        expect(box.textContent).toContain(formatExactMoneyPlain(score.distance_per_wealth));
        expect(box.textContent).toContain(formatExactMoneyPlain(score.wealth_loss));
        expect(screen.queryByTestId(`${P}-outcome-score-title`)).toBeNull();
    });
});

describe('the «Score» tooltip (PN-R2B, point 7)', () => {
    afterEach(async () => {
        locale.set('en');
        await waitLocale('en');
    });

    async function tooltip(open: () => Promise<void>): Promise<string> {
        await open();
        vi.advanceTimersByTime(700);
        flushSync();
        await tick();
        return screen.getByTestId('tooltip-content').textContent ?? '';
    }

    it.each(['en', 'it', 'fr', 'es'])('%s: the badge and the title of the tile open the same three paragraphs', async (language) => {
        locale.set(language);
        await waitLocale(language);
        vi.useFakeTimers();
        const open = async (from: 'badge' | 'title') => {
            const result = show(variant({kind: 'optimal_proven', proof_source: 'solver_status', witness: {kind: 'solver_status', objective_codes: ['plan_score']}}));
            const score = (result as unknown as {primary_solution: RebalancerSolution}).primary_solution.score;
            const tip = await tooltip(async () => {
                if (from === 'badge') {
                    const element = document.querySelector(`[data-testid="${P}-outcome-objective"][data-objective="plan_score"] span`) as HTMLElement;
                    await fireEvent.mouseEnter(element.parentElement as HTMLElement);
                } else await fireEvent.click(screen.getByTestId(`${P}-outcome-score-title`));
            });
            cleanup();
            return {tip, score};
        };
        const fromBadge = await open('badge');
        const fromTitle = await open('title');
        expect(fromTitle.tip).toBe(fromBadge.tip);
        const paragraphs = fromBadge.tip.split('\n\n');
        expect(paragraphs, 'three paragraphs, a blank line between them').toHaveLength(3);
        expect(paragraphs[1]).toContain('EUR');
        expect(paragraphs[2]).toContain(formatExactMoneyPlain(fromBadge.score.distance_per_wealth));
        expect(paragraphs[2]).toContain(formatExactMoneyPlain(fromBadge.score.wealth_loss));
        expect(paragraphs[2]).toContain('1');
        expect(fromBadge.tip).not.toMatch(/[{}]/);
    });
});
