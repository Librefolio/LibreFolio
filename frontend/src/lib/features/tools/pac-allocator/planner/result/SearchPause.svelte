<script lang="ts">
    /**
     * «Keep searching» or «this is fine» (lot PN-P3 of release 1.5): the search stopped at its time limit with a plan not
     * proven the best, and waits for an answer. A sentence says how long; no countdown. The plan below is already the answer.
     */
    import {t} from '$lib/i18n';
    import Button from '$lib/components/ui/button/Button.svelte';
    import type {CurrencyDigits} from '../format';
    import {getPlannerProfile, testId} from '../profile';
    import type {RunPause} from '../run.svelte';
    import type {PlannerReadyResult} from '../types';
    import {NOTICE} from '../ui';
    import {pauseMinutes, planMargin, solverSetting} from './model';

    /** Read once, while the component is created: the Tool's profile (F1 of project 67), the PAC's when none is set. */
    const profile = getPlannerProfile();

    interface Props {
        pause: RunPause;
        result: PlannerReadyResult;
        digits: CurrencyDigits;
        /** «Keep searching» is on its way to the server. */
        answering: boolean;
        oncontinue: () => void;
        onaccept: () => void;
    }

    let {pause, result, digits, answering, oncontinue, onaccept}: Props = $props();

    const KEY = 'tools.pacAllocator.planner.pause';
    /** Stands for the margin while the sentence is composed, so that the figure can be set apart in every language. */
    const SLOT = '\u0000';

    const margin = $derived(planMargin(result, digits));
    const found = $derived($t(`${KEY}.foundWithin`, {default: 'This is the best plan found so far: at most {margin} from the best possible.', values: {margin: SLOT}}).split(SLOT));
    const seconds = $derived(Math.round(Number(solverSetting(result, 'time_budget'))) || 0);
</script>

<div class="{NOTICE.info} space-y-2" role="region" aria-label={$t(`${KEY}.label`, {default: 'Search paused'})} data-testid={testId('pause', profile)}>
    <div class="space-y-2" role="status">
        <p class="font-semibold">{$t(`${KEY}.title`, {default: 'The search stopped at its time limit'})}</p>
        <p>
            {#if margin === null}
                {$t(`${KEY}.found`, {default: 'This is the best plan found so far.'})}
            {:else}
                {found[0]}<strong class="tabular-nums" data-testid={testId('pause-margin', profile)}>{margin}</strong>{found[1]}
            {/if}
            {$t(`${KEY}.choice`, {default: 'You can keep it, or let the search go on for one more round{seconds, plural, =0 {} other { (up to # s per search)}}.', values: {seconds}})}
        </p>
        <p>{$t(`${KEY}.deadline`, {default: 'If you do not answer within {minutes, plural, one {# minute} other {# minutes}}, this plan stays.', values: {minutes: pauseMinutes(pause.answerWithinMs)}})}</p>
    </div>
    <div class="flex flex-wrap gap-2">
        <Button variant="primary" label={$t(`${KEY}.continue`, {default: 'Keep searching'})} busy={answering} data-testid={testId('pause-continue', profile)} onclick={oncontinue} />
        <Button label={$t(`${KEY}.accept`, {default: 'This is fine'})} disabled={answering} data-testid={testId('pause-accept', profile)} onclick={onaccept} />
    </div>
</div>
