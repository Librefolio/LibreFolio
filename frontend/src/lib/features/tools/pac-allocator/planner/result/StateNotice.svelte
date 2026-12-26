<script lang="ts">
    import {t} from '$lib/i18n';
    import Button from '$lib/components/ui/button/Button.svelte';
    import {formatExactMoneyPlain, formatPlannerMoneyPlain, formatPlannerPercent, type CurrencyDigits} from '../format';
    import type {PlannerReadyResult, PlannerRoundingTopUp, PlannerStep} from '../types';
    import {HINT, NOTICE} from '../ui';
    import {exactSign, fixedOrderNotApplied, NO_PLAN_COMPLETED, type LimitedEntry, type PlannerResolvedLimit, type ResultNames} from './model';
    import {getPlannerProfile, testId} from '../profile';
    import {isTieBreak} from '../policies';

    /** Read once, while the component is created: the Tool's profile (F1 of project 67), the PAC's when none is set. */
    const profile = getPlannerProfile();
    const PLANNER_KEY = 'tools.pacAllocator.planner';

    interface Props {
        result: PlannerReadyResult;
        names: ResultNames;
        digits: CurrencyDigits;
        /** The request's entries with a limit (F2 of project 67): with `ready_infeasible`, the limits are the cause (M20). */
        limits?: readonly LimitedEntry[];
        ongoto: (step: PlannerStep) => void;
        onedit: () => void;
    }

    let {result, names, digits, limits = [], ongoto, onedit}: Props = $props();

    const KEY = 'tools.pacAllocator.planner.result.states';
    const limited = $derived(result.result_state === 'ready_incumbent' && result.stop_reason !== 'completed');
    // The objectives only: the tie-breaks are counted apart (F4a of project 67, step 7; the PAC's too since A2b, SLIP-D3).
    const stages = $derived(result.solver_evidence.stages.filter((stage) => !isTieBreak(stage.objective_code)));
    const finished = $derived(stages.filter((stage) => stage.status === 'finished').length);
    /** What the limit stopped: the search for the objective, or, every objective closed and proven, a tie-break only. A
     * closed objective whose proof no second run confirmed (lot SEEDS) is not proven: the search scope. */
    const scope = $derived(result.proof.kind === 'optimal_proven' && stages.length > 0 && finished === stages.length ? 'tie_break' : 'search');
    /** A proven plan whose fixed order could not be applied (SLIP-P): nothing stopped the search, so a note, not a warning. */
    const tieBreakOpen = $derived(result.result_state === 'ready_incumbent' && result.stop_reason === 'completed' && fixedOrderNotApplied(result) && result.proof.kind === 'optimal_proven');
    /** Why the search stopped: a numerical error inside SCIP (lot SE) names itself; otherwise the limit reached. */
    // Read as a list that may be absent: the notice's own tests build minimal results without notes.
    const cause = $derived((result.issues ?? []).some((issue) => issue.code === 'allocation.solver_numerical_error') ? 'solver_error' : result.stop_reason);
    /** PN-R2B: a search the time limit stopped needs no notice: the header says how good the plan is, the pause asks what
     * to do, and «Proof and solver» lists the stages. */
    const limitNotice = $derived(limited && !(cause === 'time_limit' && scope === 'search'));
    // Cash the plan still needs per pool because every posting rounds against the plan (QX1-b): computed by the backend.
    const topUps: PlannerRoundingTopUp[] = $derived('primary_solution' in result ? result.primary_solution.rounding_top_ups : []);
    /** An amount limit is wealth (masked with privacy on); a share is a percentage, public. */
    const limitValue = (limit: PlannerResolvedLimit) => (limit.kind === 'amount' ? formatPlannerMoneyPlain(limit.amount.amount, limit.amount.currency, {digits}) : formatPlannerPercent(limit.share));
    /**
     * The chosen cash the plan cannot reach, said under a «no solution» (§9.67, release 1.5): the PAC's only. The
     * Rebalancer's figure can be above zero with all the cash inside the plan, where the sentence would be false.
     */
    const trappedCash = $derived(profile.text === 'pac' && result.result_state === 'ready_infeasible' && exactSign(result.scenario_basis.trapped_funding.value) === 1 ? result.scenario_basis.trapped_funding : null);
    const entryName = (entry: LimitedEntry) => {
        if (entry.kind === 'asset') return names.asset(entry.id);
        if (entry.kind === 'other_cash') return entry.rest ? $t('tools.portfolioRebalancer.planner.targets.otherCashRest') : $t('tools.portfolioRebalancer.planner.targets.otherCash');
        return `${names.broker(entry.brokerId ?? '')} · ${entry.currency ?? ''}`;
    };
    const goToLabel = (step: PlannerStep, fallback: string) => $t(`${PLANNER_KEY}.actions.goTo`, {default: 'Go to {step}', values: {step: $t(`${PLANNER_KEY}.steps.${step}`, {default: fallback})}});
</script>

{#if result.result_state === 'ready_no_op'}
    <div class="{NOTICE.info} space-y-2" role="status" data-testid={testId('state', profile)} data-state="no_op">
        <p class="font-semibold">{$t(`${KEY}.noOp.title`, {default: 'No operation'})}</p>
        <p>
            {$t(`${KEY}.noOp.body`, {
                default: 'With {amount} no purchase meets the constraints: the plan is to do nothing.',
                values: {amount: formatExactMoneyPlain(result.primary_solution.accounting.selected_funding, {digits})},
            })}
        </p>
        <p>{$t(`${KEY}.noOp.empty`, {default: 'No order, no FX, no funding.'})}</p>
        <Button label={$t(`${PLANNER_KEY}.actions.editConfiguration`, {default: 'Edit configuration'})} data-testid={testId('state-edit', profile)} onclick={onedit} />
    </div>
{:else if limitNotice}
    <div class="{NOTICE.warning} space-y-2" role="status" data-testid={testId('state', profile)} data-state="limit" data-stop={result.stop_reason} data-scope={scope} data-cause={cause}>
        <p>
            {#if cause === 'solver_error'}
                {$t(`${KEY}.limit.solverError`, {default: 'The solver stopped on a numerical error with a valid plan. A better one may exist.'})}
            {:else if scope === 'tie_break'}
                {$t(`tools.portfolioRebalancer.planner.result.states.limit.tieBreak`, {default: 'The plan is proven the best on its objective; the limit stopped a tie-break, so an equally good plan may exist.'})}
            {:else}
                {$t(`${KEY}.limit.node`, {default: 'The solver stopped at the node limit with a valid plan. A better one may exist.'})}
            {/if}
        </p>
        {#if scope === 'search'}
            <p class="tabular-nums" data-finished={finished} data-unfinished={stages.length - finished}>
                {$t(`${KEY}.limit.stages`, {
                    default: 'Stages: {finished} finished · {unfinished} unfinished · no certified gap.',
                    values: {finished, unfinished: stages.length - finished},
                })}
            </p>
        {/if}
        <div class="flex flex-wrap items-center gap-3">
            <Button label={$t(`${PLANNER_KEY}.actions.editConfiguration`, {default: 'Edit configuration'})} data-testid={testId('state-edit', profile)} onclick={onedit} />
            <span class={HINT}>{$t(`${KEY}.limit.complete`, {default: 'The result below stays complete and can be consulted.'})}</span>
        </div>
    </div>
{:else if tieBreakOpen}
    <div class={NOTICE.info} role="status" data-testid={testId('state', profile)} data-state="tie_break">
        <p>{$t(`tools.portfolioRebalancer.planner.result.states.tieBreakNotApplied`, {default: 'The plan is proven the best on its objective; the last tie-break could not be applied, so an equally good plan may exist.'})}</p>
    </div>
{:else if result.result_state === 'ready_infeasible'}
    <div class="{NOTICE.danger} space-y-3" role="alert" data-testid={testId('state', profile)} data-state="infeasible" data-proof-source={result.proof.proof_source} data-limits={limits.length > 0 ? 'true' : 'false'}>
        {#if limits.length > 0}
            <p class="font-semibold">{$t(`${KEY}.infeasible.limitsTitle`, {default: 'No solution with these limits'})}</p>
            <p>{$t(`${KEY}.infeasible.limitsBody`, {default: 'Without the limits a plan exists: they are what rule it out. Review them:'})}</p>
            <ul class="space-y-1" data-testid={testId('state-limits', profile)}>
                {#each limits as entry (`${entry.kind}:${entry.id}`)}
                    <li class="flex flex-wrap items-center justify-between gap-2" data-testid={testId('state-limit', profile)} data-kind={entry.kind} data-entity={entry.id}>
                        <span>
                            <span class="font-medium">{entryName(entry)}</span>
                            {#if entry.minimum}
                                <span data-side="minimum"> · {$t(`${KEY}.infeasible.limitMinimum`, {default: 'minimum {value}', values: {value: limitValue(entry.minimum)}})}</span>
                            {/if}
                            {#if entry.maximum}
                                <span data-side="maximum"> · {$t(`${KEY}.infeasible.limitMaximum`, {default: 'maximum {value}', values: {value: limitValue(entry.maximum)}})}</span>
                            {/if}
                        </span>
                        <Button variant="link" label={goToLabel('targets', 'Targets')} data-testid={testId('state-limit-goto', profile)} onclick={() => ongoto('targets')} />
                    </li>
                {/each}
            </ul>
        {:else}
            <p class="font-semibold">{$t(`${KEY}.infeasible.title`, {default: 'Infeasible with these constraints'})}</p>
            <p>{$t(`${KEY}.infeasible.body`, {default: 'Proven: no combination meets every hard constraint together.'})}</p>
            <div class="space-y-1">
                <p class="font-medium">{$t(`${KEY}.infeasible.constraints`, {default: 'Hard constraints involved (from the request; caps and minimums masked with privacy on):'})}</p>
                <ul class="space-y-1" data-testid={testId('state-constraints', profile)}>
                    <li class="flex flex-wrap items-center justify-between gap-2" data-testid={testId('state-constraint', profile)} data-kind="reachable_funding">
                        <span>{$t(`${KEY}.infeasible.funding`, {default: 'Reachable cash: {amount}', values: {amount: formatExactMoneyPlain(result.scenario_basis.reachable_funding, {digits})}})}</span>
                        <Button variant="link" label={goToLabel('liquidity', 'Cash')} data-testid={testId('state-goto', profile)} onclick={() => ongoto('liquidity')} />
                    </li>
                </ul>
            </div>
            <p class={HINT}>{$t(`${KEY}.infeasible.note`, {default: 'The interface does not choose which constraint to relax: it lists them. No partial plan is shown as valid.'})}</p>
        {/if}
        {#if trappedCash}
            <p data-testid={testId('state-trapped', profile)}>
                {$t(`${KEY}.infeasible.trappedCash`, {
                    default: '{amount} of the selected cash cannot be reached by the plan: no route takes it to an Asset or to a cash with a target above 0 %. To use it, choose in the Brokers step who may use that cash, or in the Routing step let the Broker that holds it buy one of those Assets.',
                    values: {amount: formatExactMoneyPlain(trappedCash, {digits})},
                })}
            </p>
        {/if}
        <Button label={$t(`${PLANNER_KEY}.actions.editConfiguration`, {default: 'Edit configuration'})} data-testid={testId('state-edit', profile)} onclick={onedit} />
    </div>
{:else if result.result_state === 'ready_no_incumbent'}
    <div class="{NOTICE.warning} space-y-2" role="alert" data-testid={testId('state', profile)} data-state="no_incumbent" data-stop={result.stop_reason}>
        <p class="font-semibold">{$t(`${KEY}.noIncumbent.title`, {default: 'No plan within the limits'})}</p>
        {#if result.stop_reason === 'completed'}
            <!-- Lot ZB: the search ended with no plan the exact check accepts; no limit stopped it, so «before the limit» would be false. -->
            <p>{$t(`${KEY}.noIncumbent.completedBody`, {default: NO_PLAN_COMPLETED})}</p>
        {:else}
            <p>{$t(`${KEY}.noIncumbent.body`, {default: 'The solver found no plan before the limit. This is not a proof that no plan exists.'})}</p>
            <p>{$t(`${KEY}.noIncumbent.tips`, {default: 'To reduce the search: fewer Assets or routes, tighter caps, larger steps.'})}</p>
        {/if}
        <Button label={$t(`${PLANNER_KEY}.actions.editConfiguration`, {default: 'Edit configuration'})} data-testid={testId('state-edit', profile)} onclick={onedit} />
    </div>
{/if}

{#if topUps.length > 0}
    <div class="{NOTICE.warning} space-y-1" role="status" data-testid={testId('top-up', profile)}>
        {#each topUps as row (`${row.broker_id}:${row.currency}`)}
            <p data-testid={testId('top-up-row', profile)} data-broker={row.broker_id} data-currency={row.currency}>
                {$t(`${KEY}.topUp.row`, {
                    default: 'To execute the plan you need {amount} more on {broker} ({currency}), because of rounding to the minimum unit.',
                    values: {amount: formatPlannerMoneyPlain(row.amount, row.currency, {digits}), broker: names.broker(row.broker_id), currency: row.currency},
                })}
            </p>
        {/each}
    </div>
{/if}
