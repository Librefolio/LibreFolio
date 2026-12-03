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

export function defaultPolicy(profile: PlannerProfile = PAC_PLANNER_PROFILE): string {
    const policies = contractPolicies(profile);
    return policies.length === 1 ? policies[0] : '';
}

export const OBJECTIVE_FALLBACKS: Readonly<Record<string, string>> = {
    fixed_l2: 'Closeness to the targets (L2 distance)',
    shortfall: 'Uninvested money',
    turnover: 'Turnover',
    explicit_cost: 'Explicit costs (fees, spread, margin)',
    incremental_cost: 'Incremental costs',
    split_asset_count: 'Assets split across Brokers',
    active_order_rows: 'Number of orders',
    incremental_order_rows: 'Additional orders',
    route_priority: 'Broker and source priority',
    plan_score: 'Score',
    target_distance: 'Distance from the targets',
    wealth_loss: 'Costs and fees',
    operation_count: 'Fewer operations',
};

/**
 * The tie-breaks of the common cascade (B2 and D4 of project 67; the PAC's too since A2b, SLIP-0 §5.2): the stages after
 * the objective, which only choose among plans no worse on the objectives above, then a fixed order of Assets and Brokers.
 * The engine publishes them as stages like the objective, without a flag, so the codes are named here.
 */
export const TIE_BREAKS: readonly string[] = ['operation_count', 'route_priority'];

export function isTieBreak(code: string): boolean {
    return TIE_BREAKS.includes(code);
}

/** The Rebalancer's names that differ from the PAC's: it has no cash sources, so its priority is the routes' alone. */
const REBALANCER_OBJECTIVE_NAMES: Readonly<Record<string, string>> = {route_priority: 'Route priority'};

/** An objective's name: its catalogue key, and its English default. */
export function objectiveNameKey(code: string, text: 'pac' | 'rebalancer'): {key: string; fallback: string} {
    if (text === 'rebalancer' && code in REBALANCER_OBJECTIVE_NAMES) return {key: `tools.portfolioRebalancer.planner.objectives.${code}`, fallback: REBALANCER_OBJECTIVE_NAMES[code]};
    return {key: `tools.pacAllocator.planner.objectives.${code}`, fallback: OBJECTIVE_FALLBACKS[code] ?? code};
}
