// @vitest-environment jsdom
/**
 * The Rebalancer's proof (F4a of project 67, step 6). Its cascade has one objective, the score `J` (or, under «Target
 * first», two: the distance, then the money lost); the stages after it are tie-breaks, which only choose among plans no
 * worse on the objectives above (B2, D4: «fewer operations», «route priority», then a fixed order).
 *
 * - **«Balanced»** (the engine's G5 answer, `rebalancer-browser.json`): one objective card, the score, with its three
 *   parts (λ, the distance, money lost: the published `score` fields); the tie-breaks named in order, then the fixed order;
 *   the witness counts the objective, not the tie-breaks.
 * - **«Target first»** (`rebalancer-t4-target-first.json`): two cards, the distance then the money lost.
 * - **A reason of its own** for a plan not proven (`rebalancer-y-top-up.json`, the wide model's plan): the reason is
 *   written on the panel, and every reason the Rebalancer publishes has its text in the catalogue.
 * - **The PAC's path** (the same answer under the PAC's profile): every stage is a card, no tie-break is named.
 *
 * The fixtures are engine answers, untouched. Figures are compared with the planner's own formatters; no translated
 * sentence is read. One tie-break that only some plans have, «reserve outside sales», is in none of them: it is set by
 * hand on a clone.
 */
import {flushSync, tick} from 'svelte';
import {get} from 'svelte/store';
import {afterEach, beforeAll, describe, expect, it, vi} from 'vitest';

vi.mock('$lib/api', () => ({
    zodiosApi: new Proxy({}, {get: () => vi.fn(async () => undefined)}),
    axiosInstance: {get: vi.fn(), post: vi.fn()},
}));

import {cleanup, render, setupI18n} from '$test/component';
import {t} from '$lib/i18n';
import {setPrivacyEnabled} from '$lib/stores/app/privacyStore.svelte';
import {PRIVACY_PLACEHOLDER} from '$lib/utils/privacy/maskable';
import en from '$lib/i18n/en.json';
import ProfileHarness from '../../__tests__/ProfileHarness.svelte';
import {catalogCurrencyDigits, exactDisplay, formatExactMoneyPlain, formatPlannerFxRate, formatPlannerPlainDecimal} from '../format';
import {PAC_PLANNER_PROFILE, REBALANCER_PLANNER_PROFILE, type PlannerProfile} from '../profile';
import {objectiveNameKey} from '../policies';
import type {PlannerReadyResult} from '../types';
import browser from './__fixtures__/rebalancer-browser.json';
import targetFirst from './__fixtures__/rebalancer-t4-target-first.json';
import yTopUp from './__fixtures__/rebalancer-y-top-up.json';
import pacNoroad from './__fixtures__/pac-noroad-100.json';
import pacTargetFirst from './__fixtures__/pac-target-first.json';
import ProofPanel from './ProofPanel.svelte';

/** A help's text, as a screen reader gets it: the description its `aria-describedby` points at (R3/R1: the help is
 *  never the name, 67 BTN-1). */
function descriptionOf(element: Element | null | undefined): string | null {
    const ids = element?.getAttribute('aria-describedby');
    if (!ids) return null;
    return ids
        .split(/\s+/)
        .map((id) => document.getElementById(id)?.textContent ?? '')
        .join(' ');
}

beforeAll(async () => {
    await setupI18n();
});

afterEach(() => {
    cleanup();
    setPrivacyEnabled(false);
});

const METRICS = {
    queue_wait_ms: 1,
    startup_ms: 240,
    input_validation_ms: 2,
    compute_ms: 51,
    output_validation_ms: 0,
    serialization_ms: 1,
    execution_ms: 850,
    cleanup_ms: 70,
    total_ms: 920,
};

type Json = Record<string, any>; // eslint-disable-line @typescript-eslint/no-explicit-any

function mounted(result: Json, profile: PlannerProfile = REBALANCER_PLANNER_PROFILE, batch: {server_processing_ms: number} | null = {server_processing_ms: 925}): void {
    const digits = catalogCurrencyDigits(result.catalogs.currencies);
    render(ProfileHarness, {props: {profile, child: ProofPanel, childProps: {result: result as unknown as PlannerReadyResult, metrics: METRICS, batch, digits}}});
    flushSync();
}

const ids = (selector: string, attribute = 'data-objective') => [...document.querySelectorAll(selector)].map((element) => element.getAttribute(attribute));

describe('the Rebalancer proof (F4a step 6)', () => {
    const P = 'rebalancer-planner';
    const cards = () => ids(`[data-testid="${P}-objective"]`);
    const tieBreaks = () => ids(`[data-testid="${P}-proof-tie-break"] [data-objective]`);
    const message = (key: string) => key.split('.').reduce((node: Json | undefined, part) => node?.[part], en as Json);
    const RESERVE = 'reserve_outside_sales';
    /** The answer with the tie-break some plans have (declared tax that more than one cell can set aside), in its place. */
    function withReserveStage(answer: object): Json {
        const result = structuredClone(answer) as Json;
        const stages = result.primary_solution.objectives.stages as Json[];
        const at = stages.findIndex((stage) => stage.objective_code === 'route_priority');
        expect(stages[at - 1]?.objective_code, 'PREMISE: it goes between the two tie-breaks').toBe('operation_count');
        stages.splice(at, 0, {objective_code: RESERVE, ordinal: 0, sense: 'min', unit: {kind: 'minor_units'}, value: {kind: 'finite_decimal', value: '1'}});
        stages.forEach((stage, index) => (stage.ordinal = index + 1));
        return result;
    }

    it('the reserve outside the sales is counted in minor units in the stages table, explained, and masked as money (PN §9.37)', async () => {
        const result = withReserveStage(browser.result);
        const stages = result.solver_evidence.stages as Json[];
        const template = stages.find((stage) => stage.objective_code === 'operation_count');
        stages.push({...structuredClone(template), objective_code: RESERVE, ordinal: stages.length + 1, unit: {kind: 'minor_units'}, primal: '19760', dual: '19759.996', absolute_gap: '1.000001', relative_gap: '0'});
        mounted(result);
        const row = () => document.querySelector(`[data-testid="${P}-solver-stage"][data-objective="${RESERVE}"]`)?.closest('tr');
        const counted = (count: number, value: string) => get(t)('tools.portfolioRebalancer.planner.result.proof.minorUnits', {values: {count, value}});

        const copies = () => [...(row()?.querySelectorAll('[data-copy-text]') ?? [])].map((element) => element.getAttribute('data-copy-text'));
        const cells = () => [...(row()?.querySelectorAll('td') ?? [])].map((element) => element.textContent?.trim() ?? '');
        const shown = () => {
            expect(cells()).toContain(counted(19760, formatPlannerFxRate('19760')));
            expect(cells()).toContain(counted(1, formatPlannerFxRate('1', {approx: true})));
            // The rounded bound and gap keep their whole value for the clipboard.
            expect(copies()).toEqual([formatPlannerFxRate('19759.996'), formatPlannerFxRate('1.000001')]);
        };

        shown();
        expect(descriptionOf(row()?.querySelector(`[data-testid="${P}-solver-stage-help"]`))).toBe(get(t)('tools.portfolioRebalancer.planner.result.proof.reserveOutsideSalesHelp'));
        // The other stages keep their own units and get no help from this one.
        expect(document.querySelectorAll(`[data-testid="${P}-solver-stage-help"]`)).toHaveLength(1);

        setPrivacyEnabled(true);
        await tick();
        // Wealth: the figure, its noun's number and the clipboard's whole value are all masked.
        expect(row()?.textContent).not.toContain(formatPlannerFxRate('19760'));
        // Primal, bound and gap alike: the gap of 1 reads in the plural too, or the singular would give it away.
        expect(cells().filter((cell) => cell.includes(PRIVACY_PLACEHOLDER))).toEqual(Array(3).fill(counted(NaN, PRIVACY_PLACEHOLDER)));
        expect(copies()).toEqual([]);

        setPrivacyEnabled(false);
        await tick();
        shown();
    });

    it('single-objective proof names the score parts and the tie-breaks', () => {
        const result = structuredClone(browser.result) as Json;
        mounted(result);
        expect(cards()).toEqual(['plan_score']);
        const score = result.primary_solution.score;
        const digits = catalogCurrencyDigits(result.catalogs.currencies);
        const card = document.querySelector(`[data-testid="${P}-objective"][data-objective="plan_score"]`) as HTMLElement;
        const part = (id: string) => card.querySelector(`[data-part="${id}"]`)?.textContent ?? null;
        expect(ids(`[data-testid="${P}-objective"] [data-part]`, 'data-part')).toEqual(['distance_weight', 'distance_per_wealth', 'wealth_loss']);
        expect(part('distance_weight')).toContain(formatPlannerPlainDecimal(exactDisplay(score.distance_weight).text));
        expect(part('distance_per_wealth')).toContain(formatExactMoneyPlain(score.distance_per_wealth, {digits}));
        expect(part('wealth_loss')).toContain(formatExactMoneyPlain(score.wealth_loss, {digits}));
        expect(tieBreaks()).toEqual(['operation_count', 'route_priority', 'fixed_order']);
        // PREMISE: on this answer the score closed and the two tie-breaks stopped; the witness names the objective only.
        expect(result.proof.witness.objective_codes).toEqual(['plan_score']);
        expect(document.querySelector(`[data-testid="${P}-proof-witness"]`)?.getAttribute('data-closed')).toBe('1');
    });

    it('target_first shows two objective cards', () => {
        const result = structuredClone(targetFirst.result) as Json;
        mounted(result);
        expect(cards()).toEqual(['target_distance', 'wealth_loss']);
        expect(tieBreaks()).toEqual(['operation_count', 'route_priority', 'fixed_order']);
        // Every stage closed: the witness lists four codes, two of them objectives.
        expect(result.proof.witness.objective_codes).toHaveLength(4);
        expect(document.querySelector(`[data-testid="${P}-proof-witness"]`)?.getAttribute('data-closed')).toBe('2');
    });

    it('the tie-break only some plans have is named in its place, never an objective card', () => {
        mounted(withReserveStage(browser.result));
        expect(cards()).toEqual(['plan_score']);
        expect(tieBreaks()).toEqual(['operation_count', RESERVE, 'route_priority', 'fixed_order']);
        const name = message(objectiveNameKey(RESERVE, 'rebalancer').key);
        expect(typeof name, 'its name is in the catalogue').toBe('string');
        expect(document.querySelector(`[data-testid="${P}-proof-tie-break"] [data-objective="${RESERVE}"]`)?.textContent).toBe(name);
    });

    it('and the witness of a proven plan does not count it among the objectives closed', () => {
        const result = withReserveStage(targetFirst.result);
        result.proof.witness.objective_codes.splice(3, 0, RESERVE);
        expect(result.proof.witness.objective_codes, 'PREMISE').toEqual(['target_distance', 'wealth_loss', 'operation_count', RESERVE, 'route_priority']);
        mounted(result);
        expect(document.querySelector(`[data-testid="${P}-proof-witness"]`)?.getAttribute('data-closed')).toBe('2');
    });

    it('the same data promise the same plan only when the fixed order was applied (SLIP-P)', () => {
        const line = () => ids(`[data-testid="${P}-proof-tie-break"] [data-fixed-order]`, 'data-fixed-order');
        const result = structuredClone(targetFirst.result) as Json;
        const canonical = result.primary_solution.score.tie_breaks.find((stage: Json) => stage.objective_code === 'canonical');
        expect(canonical.status, 'PREMISE: this answer closed its fixed order').toBe('closed');
        mounted(result);
        expect(line()).toEqual(['applied']);
        cleanup();
        canonical.status = 'not_applied';
        mounted(result);
        expect(line()).toEqual(['not_applied']);
    });

    it('the money lost carries the help of its tile, taxes and rounding included (D-5, TL-5c)', () => {
        // The help is compared with the catalogue's own entry, not with a sentence written here.
        const help = (en as Json).tools.portfolioRebalancer.planner.result.kpi.moneyLostHelp as string;
        const labelOf = (scope: Element | null) => descriptionOf(scope?.querySelector('button[aria-describedby]'));
        mounted(structuredClone(browser.result) as Json);
        expect(labelOf(document.querySelector(`[data-testid="${P}-objective"] [data-part="wealth_loss"]`))).toContain(help);
        cleanup();
        mounted(structuredClone(targetFirst.result) as Json);
        const card = document.querySelector(`[data-testid="${P}-objective"][data-objective="wealth_loss"]`);
        expect(descriptionOf(card?.querySelector(`[data-testid="${P}-objective-help"]`))).toContain(help);
    });

    it('a plan not proven says its own reason', () => {
        mounted(structuredClone(yTopUp.result) as Json);
        expect(document.querySelector(`[data-testid="${P}-proof-reason"]`)?.getAttribute('data-reason')).toBe('allocation.limits_leave_no_rounding_room');
    });

    it("the Rebalancer's objectives and tie-breaks have their names, the route priority its own", () => {
        for (const code of ['plan_score', 'target_distance', 'wealth_loss', 'operation_count', RESERVE, 'route_priority']) expect(typeof message(objectiveNameKey(code, 'rebalancer').key), code).toBe('string');
        // It has no cash sources: its priority is the routes', not the PAC's «Broker and source priority».
        expect(objectiveNameKey('route_priority', 'rebalancer').key).not.toBe(objectiveNameKey('route_priority', 'pac').key);
    });

    it('every reason a plan may be not proven for has its text in the catalogue', () => {
        const reasons = (en as Json).tools.pacAllocator.planner.result.proof.reasons;
        const text = (code: string) => code.split('.').reduce((node: Json | undefined, part) => node?.[part], reasons);
        for (const code of ['allocation.exact_proof_not_established', 'allocation.limits_leave_no_rounding_room', 'allocation.proof_not_confirmed']) expect(typeof text(code), code).toBe('string');
    });
});

/**
 * SLIP-D3 of project 67: since A2b the PAC runs the Rebalancer's cascade (SLIP-0 §5.2: the score, then «fewer operations»
 * and the priority, then the fixed order; «the proof: as in the Rebalancer»). Its proof names the same tie-breaks under the
 * objective, never as objective cards. SLIP-D3b: the score's card names its parts as the Rebalancer's (the distance's
 * words name no base). On the engine's answer `pac-noroad-100.json` every stage closed: the witness lists three codes,
 * one of them an objective.
 */
describe("the PAC proof names its tie-breaks, as the Rebalancer's (SLIP-D3)", () => {
    const P = 'pac-planner';

    it('the score is the objective card; the tie-breaks and the fixed order are named below it', () => {
        const result = structuredClone(pacNoroad.result) as Json;
        expect(result.proof.witness.objective_codes, 'PREMISE').toEqual(['plan_score', 'operation_count', 'route_priority']);
        mounted(result, PAC_PLANNER_PROFILE);
        expect(ids(`[data-testid="${P}-objective"]`)).toEqual(['plan_score']);
        expect(ids(`[data-testid="${P}-objective"] [data-part]`, 'data-part')).toEqual(['distance_weight', 'distance_per_wealth', 'wealth_loss']);
        // The money lost part carries the PAC's costs help, not the Rebalancer's (one text per Tool, SLIP-D3b).
        const partHelp = descriptionOf(document.querySelector(`[data-testid="${P}-objective"] [data-part="wealth_loss"] button[aria-describedby]`)) ?? '';
        expect(partHelp).toContain((en as Json).tools.pacAllocator.planner.result.kpi.help.explicitCost);
        expect(partHelp).not.toContain((en as Json).tools.portfolioRebalancer.planner.result.kpi.moneyLostHelp);
        expect(ids(`[data-testid="${P}-proof-tie-break"] [data-objective]`)).toEqual(['operation_count', 'route_priority', 'fixed_order']);
        expect(document.querySelector(`[data-testid="${P}-proof-witness"]`)?.getAttribute('data-closed')).toBe('1');
    });

    it('the same data promise the same plan only when the fixed order was applied (SLIP-P)', () => {
        const line = () => ids(`[data-testid="${P}-proof-tie-break"] [data-fixed-order]`, 'data-fixed-order');
        const result = structuredClone(pacNoroad.result) as Json;
        const canonical = result.primary_solution.score.tie_breaks.find((stage: Json) => stage.objective_code === 'canonical');
        expect(canonical.status, 'PREMISE: this answer closed its fixed order').toBe('closed');
        mounted(result, PAC_PLANNER_PROFILE);
        expect(line()).toEqual(['applied']);
        cleanup();
        canonical.status = 'not_applied';
        mounted(result, PAC_PLANNER_PROFILE);
        expect(line()).toEqual(['not_applied']);
    });
});

/**
 * SLIP-D3b: under «Target first» (the engine's PAC answer `pac-target-first.json`) the money lost card carries the help of
 * the PAC's «Costs and fees» tile: one text for the PAC wherever it shows that figure (the Rebalancer's second sentence
 * names tiles the PAC has not).
 */
describe('the PAC proof: the money lost help (SLIP-D3b)', () => {
    it("under «Target first» the money lost card carries the help of the PAC's costs tile", () => {
        const help = (en as Json).tools.pacAllocator.planner.result.kpi.help.explicitCost as string;
        const rebalancerHelp = (en as Json).tools.portfolioRebalancer.planner.result.kpi.moneyLostHelp as string;
        expect(rebalancerHelp, "PREMISE: the Rebalancer's help says more than the PAC's").not.toBe(help);
        const result = structuredClone(pacTargetFirst.result) as Json;
        expect(
            result.primary_solution.objectives.stages.map((stage: Json) => stage.objective_code),
            'PREMISE',
        ).toEqual(['target_distance', 'wealth_loss', 'operation_count', 'route_priority']);
        mounted(result, PAC_PLANNER_PROFILE);
        const card = document.querySelector('[data-testid="pac-planner-objective"][data-objective="wealth_loss"]');
        expect(descriptionOf(card?.querySelector('[data-testid="pac-planner-objective-help"]'))).toContain(help);
        expect(descriptionOf(card?.querySelector('[data-testid="pac-planner-objective-help"]'))).not.toContain(rebalancerHelp);
    });
});

/**
 * A plan that came with a pause (lot PN-P3 of release 1.5): the time of the whole request also counts the wait for the
 * user's answer, so the run gives none. The calculation's own times stay.
 */
describe('the timings of a search that paused', () => {
    const figure = (name: string) => document.querySelector(`[data-testid="tool-metrics-${name}"]`)?.textContent?.trim();

    it('the request’s own time is missing, never a zero; the calculation’s times stay', () => {
        mounted(structuredClone(pacNoroad.result) as Json, PAC_PLANNER_PROFILE);
        const [request, compute] = [figure('server_processing_ms'), figure('compute_ms')];
        expect(request, 'PREMISE: without a pause it is a figure').toMatch(/\d/);
        cleanup();
        mounted(structuredClone(pacNoroad.result) as Json, PAC_PLANNER_PROFILE, null);
        expect(figure('server_processing_ms')).toBeTruthy();
        expect(figure('server_processing_ms')).not.toMatch(/\d/);
        expect(figure('compute_ms')).toBe(compute);
    });
});
