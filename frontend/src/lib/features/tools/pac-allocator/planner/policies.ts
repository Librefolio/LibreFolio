/**
 * Strategies offered by Step 8 (Q-C0-4): read from the compiled contract,
 * never a hand-written list. The objective order of each strategy is the
 * backend cascade (objectives.py `build_objective_cascade`), shown before the
 * calculation; the result publishes the stages that were actually used.
 */
import type {z} from 'zod';
import {toolContractMap} from '$lib/api/tool-contract-map.generated';
import {PAC_PLANNER_PROFILE, type PlannerProfile} from './profile';

/** The strategies the profile's Tool accepts, read from its compiled contract; the PAC's when no profile is given. */
export function contractPolicies(profile: PlannerProfile = PAC_PLANNER_PROFILE): string[] {
    const field = toolContractMap[profile.toolCode][profile.contractVersion].input.shape.policy as z.ZodTypeAny;
    const def = field._def as {typeName?: string; value?: unknown; values?: unknown};
    if (def.typeName === 'ZodLiteral' && typeof def.value === 'string') return [def.value];
    if (def.typeName === 'ZodEnum' && Array.isArray(def.values)) return def.values.filter((value): value is string => typeof value === 'string');
    return [];
}

/** The strategy a new draft starts with. The Rebalancer's contract names two since 2.1.0: it starts from «Invest only». */
export function defaultPolicy(profile: PlannerProfile = PAC_PLANNER_PROFILE): string {
    if (profile.positions) return 'invest_only';
    const policies = contractPolicies(profile);
    return policies.length === 1 ? policies[0] : '';
}

export const OBJECTIVE_FALLBACKS: Readonly<Record<string, string>> = {
    turnover: 'Turnover',
    incremental_cost: 'Incremental costs',
    split_asset_count: 'Assets split across Brokers',
    incremental_order_rows: 'Additional orders',
    route_priority: 'Broker and source priority',
    plan_score: 'Score',
    target_distance: 'Distance from the targets',
    wealth_loss: 'Costs and fees',
    operation_count: 'Fewer operations',
    reserve_outside_sales: 'Tax to set aside where you sell',
};

/**
 * The tie-breaks of the common cascade (B2 and D4 of project 67; the PAC's too since A2b, SLIP-0 §5.2): the stages after
 * the objective, which only choose among plans no worse on the objectives above, then a fixed order of Assets and Brokers.
 * The engine publishes them as stages like the objective, without a flag, so the codes are named here, in its order.
 */
export const TIE_BREAKS: readonly string[] = ['operation_count', 'reserve_outside_sales', 'route_priority'];

/** The tie-breaks only some plans have: `reserve_outside_sales`, when a declared tax can be set aside in several places. */
const OPTIONAL_TIE_BREAKS = 1;

export function isTieBreak(code: string): boolean {
    return TIE_BREAKS.includes(code);
}

/**
 * The turn the searches are in, when the server has fewer CPUs than searches and they take turns; `null` when they run all
 * at once, or when the steps say nothing certain. The engine counts its steps over every turn, `turn × stages + stage` of
 * `turns × stages`, and every search has the same named stages: the score, or «Target first»'s two, then the tie-breaks,
 * with or without the optional one. The total tells which, since with two or three turns no total fits both counts: 6 and 9
 * against 8 and 12 for the score, 8 and 12 against 10 and 15 for «Target first».
 */
export function searchTurn({step, total}: {step: number; total: number}, targetFirst: boolean): {turn: number; turns: number} | null {
    const most = (targetFirst ? 2 : 1) + TIE_BREAKS.length;
    for (const stages of [most - OPTIONAL_TIE_BREAKS, most]) {
        const turns = total / stages;
        if (turns === 2 || turns === 3) return {turn: Math.ceil(step / stages), turns};
    }
    return null;
}

/** The Rebalancer's names that differ from the PAC's: it has no cash sources, so its priority is the routes' alone. */
const REBALANCER_OBJECTIVE_NAMES: Readonly<Record<string, string>> = {route_priority: 'Route priority'};

/** An objective's name: its catalogue key, and its English default. */
export function objectiveNameKey(code: string, text: 'pac' | 'rebalancer'): {key: string; fallback: string} {
    if (text === 'rebalancer' && code in REBALANCER_OBJECTIVE_NAMES) return {key: `tools.portfolioRebalancer.planner.objectives.${code}`, fallback: REBALANCER_OBJECTIVE_NAMES[code]};
    return {key: `tools.pacAllocator.planner.objectives.${code}`, fallback: OBJECTIVE_FALLBACKS[code] ?? code};
}
