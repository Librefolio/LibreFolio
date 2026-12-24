/**
 * The names of the strategy and target fidelity (F3a of project 67, step 13; both Tools since SLIP-C), as the Review and
 * the side panel show them; the Strategy step (10b) shows the same. A name only: «Custom» never shows its euros or λ here (N1).
 * The translate function is the caller's `$t`, so the keys stay literal for the i18n audit.
 */
import type {DraftFidelity} from './draft.svelte';

type Translate = (key: string, options?: {default?: string; values?: Record<string, string | number>}) => string;

/** The Rebalancer's strategy by the draft's policy: «Invest only» or «Invest and sell». The PAC names its policies itself. */
export function rebalancerStrategyName(t: Translate, policy: string): string {
    if (policy === 'invest_only') return t('tools.portfolioRebalancer.planner.strategy.investOnly');
    if (policy === 'invest_and_sell') return t('tools.portfolioRebalancer.planner.strategy.investAndSell');
    return policy || '—';
}

/**
 * The strategy by its Tool's name: the Rebalancer's (a Tool with positions) by `rebalancerStrategyName`, the PAC's
 * «Proportional». Both Tools show it next to the target fidelity (SLIP-C of project 67).
 */
export function strategyName(t: Translate, policy: string, positions: boolean): string {
    if (positions) return rebalancerStrategyName(t, policy);
    return policy === 'proportional' ? t('tools.pacAllocator.planner.policies.proportional', {default: 'Proportional'}) : policy || '—';
}

/** The target fidelity's choice, by name. */
export function fidelityName(t: Translate, fidelity: DraftFidelity): string {
    if (fidelity.kind === 'custom') return t('tools.portfolioRebalancer.planner.strategy.fidelity.custom');
    if (fidelity.kind === 'target_first') return t('tools.portfolioRebalancer.planner.strategy.fidelity.targetFirst');
    switch (fidelity.level) {
        case 'cost_aware':
            return t('tools.portfolioRebalancer.planner.strategy.fidelity.costAware');
        case 'faithful':
            return t('tools.portfolioRebalancer.planner.strategy.fidelity.faithful');
        default:
            return t('tools.portfolioRebalancer.planner.strategy.fidelity.balanced');
    }
}
