<!--
  The head of the result: title, the two tiles of PN-R2B (how good the plan is, and its score), the badges, the figures
  the plan publishes beside it, and the actions. The tiles show published figures only, the end of the colour scale
  apart (`planMarginScale`); the colour is the margin's, the badge of the proof takes the same.
-->
<script lang="ts">
    import {ArrowDown, CircleCheck} from 'lucide-svelte';
    import {t} from '$lib/i18n';
    import Button from '$lib/components/ui/button/Button.svelte';
    import ExplainLabel from '$lib/components/ui/feedback/ExplainLabel.svelte';
    import Tooltip from '$lib/components/ui/feedback/Tooltip.svelte';
    import {marginShadeStyle} from '$lib/theme/chartColorScales';
    import {roundDecimal} from '$lib/utils/core/exactDecimal';
    import {exactDisplay, formatExactMoneyPlain, formatPlannerDate, formatPlannerMoneyPlain, formatPlannerPlainDecimal, type CurrencyDigits} from '../format';
    import type {PlannerReadyResult, RebalancerSolution} from '../types';
    import {BADGE, CARD, HINT, TILE, TILE_LABEL} from '../ui';
    import {distanceHelpKey, moneyLostHelpKey, planMargin, planMarginScale, resultBadges, type BadgeTone} from './model';
    import ResultBadgeTip from './ResultBadgeTip.svelte';
    import {getPlannerProfile, domId, testId} from '../profile';

    /** Read once, while the component is created: the Tool's profile (F1 of project 67), the PAC's when none is set. */
    const profile = getPlannerProfile();
    const PLANNER_KEY = 'tools.pacAllocator.planner';

    interface Props {
        result: PlannerReadyResult;
        revision: number;
        apiVersion: string;
        digits: CurrencyDigits;
        disabled: boolean;
        /** The search waits for an answer: both actions close it, and say so. */
        paused?: boolean;
        onedit: () => void;
        oncalculate: () => void;
        /** R10.7: opens «Proof and solver», with the backend timings, and scrolls to it. */
        ongotoproof: () => void;
    }

    let {result, revision, apiVersion, digits, disabled, paused = false, onedit, oncalculate, ongotoproof}: Props = $props();

    const KEY = 'tools.pacAllocator.planner.result.header';
    const basis = $derived(result.scenario_basis);
    const badges = $derived(resultBadges(result, digits));
    /** A ready result never carries an error: a warning colours the badge, an information only marks it. */
    const notesTone = $derived<BadgeTone>(result.issues.some((issue) => issue.severity === 'warning') ? 'warning' : result.issues.length > 0 ? 'info' : 'neutral');
    const TIP_WIDTH = '320px';
    /** The score (F4a of project 67, step 4; contract §6.6): `J` and its parts, or under «Target first» the distance and
     * the money lost, all published in `score`. The PAC's too since A2b (SLIP-D3b). */
    const R = 'tools.portfolioRebalancer.planner.result.header';
    const score = $derived('primary_solution' in result ? (result.primary_solution as unknown as RebalancerSolution).score : null);
    const scoreMoney = (value: Parameters<typeof formatExactMoneyPlain>[0]) => formatExactMoneyPlain(value, {digits});
    const scoreHelp = $derived(
        score?.plan_score && score.distance_weight ? $t(`${R}.scoreHelp`, {values: {lambda: formatPlannerPlainDecimal(exactDisplay(score.distance_weight).text), distance: scoreMoney(score.distance_per_wealth), lost: scoreMoney(score.wealth_loss), currency: basis.valuation_currency}}) : '',
    );

    // PN-R2B: how good the plan is, from what the proof says and its margin; beside a plan only.
    const QUALITY = 'tools.pacAllocator.planner.result.quality';
    const BADGES = 'tools.pacAllocator.planner.result.badges';
    const margin = $derived(planMargin(result, digits));
    const quality = $derived.by((): 'proven' | 'within' | 'unknown' | null => {
        if (!('primary_solution' in result)) return null;
        if (result.proof.kind === 'optimal_proven') return 'proven';
        if (result.proof.kind !== 'not_proven') return null;
        return margin === null ? 'unknown' : 'within';
    });
    const scale = $derived(quality === 'within' ? planMarginScale(result) : null);
    const level = $derived(scale === null ? null : scale.level);
    /** The end of the scale, at the currency's minor unit: a point to read the bar by, not a figure of the plan. */
    const scaleEnd = $derived(scale?.end ? formatPlannerMoneyPlain(roundDecimal(scale.end.amount, digits(scale.end.currency)) ?? scale.end.amount, scale.end.currency, {digits}) : '');
    const QUALITY_CLASS = {proven: 'border-lf-success-line bg-lf-success-soft text-lf-success-on-soft', unknown: 'border-lf-warning-line bg-lf-warning-soft text-lf-warning-on-soft', within: 'border-lf-subtle'} as const;
</script>

<section class="{CARD} space-y-3" aria-labelledby={domId('result-title', profile)} data-testid={testId('outcome', profile)} data-state={result.result_state}>
    <div class="flex flex-wrap items-start justify-between gap-2">
        <div>
            <h2 id={domId('result-title', profile)} tabindex="-1" class="text-lg font-semibold text-lf-primary focus:outline-none">
                {$t(`${KEY}.title`, {default: 'Calculated plan'})}
            </h2>
            <p class={HINT} data-testid={testId('outcome-basis', profile)}>
                {$t(`${KEY}.basis`, {
                    default: 'Scenario {date} · Currency {currency} · draft rev. {revision} · Backend/API {version}',
                    values: {date: formatPlannerDate(basis.as_of), currency: basis.valuation_currency, revision, version: apiVersion},
                })}
            </p>
        </div>
        <Button variant="link" label={$t('tools.pacAllocator.planner.result.gotoProof', {default: 'Proof and timings'})} data-testid={testId('goto-proof', profile)} onclick={ongotoproof}>
            <!-- The arrow after the word: Button draws an icon only before it. -->
            {#snippet children()}<span class="inline-flex items-center gap-1">{$t('tools.pacAllocator.planner.result.gotoProof', {default: 'Proof and timings'})}<ArrowDown size={16} aria-hidden="true" /></span>{/snippet}
        </Button>
    </div>
    {#if quality !== null}
        <div class="@container">
            <div class="grid gap-3 @min-[40rem]:grid-cols-[minmax(0,3fr)_minmax(0,2fr)]">
                <div class="{TILE} {QUALITY_CLASS[quality]} space-y-1" style={level === null ? undefined : marginShadeStyle(level)} data-testid={testId('outcome-quality', profile)} data-state={quality} data-margin-level={level === null ? undefined : (level * 100).toFixed(1)}>
                    <p class="text-xs font-medium uppercase tracking-wide">{$t(`${QUALITY}.title`, {default: 'How good it is'})}</p>
                    {#if quality === 'proven'}
                        <p class="flex items-center gap-2 text-xl font-bold"><CircleCheck size={22} aria-hidden="true" />{$t(`${BADGES}.optimalProven`, {default: 'Proven optimal'})}</p>
                        <p class="text-sm">{$t(`${QUALITY}.provenText`, {default: 'No other plan does better than this one.'})}</p>
                    {:else if quality === 'unknown'}
                        <p class="text-xl font-bold">{$t(`${BADGES}.notProven`, {default: 'Local optimum'})}</p>
                        <p class="text-sm">{$t(`${QUALITY}.unknownText`, {default: 'This is the best plan found. A better one may exist, and we do not know by how much.'})}</p>
                    {:else}
                        <p class="text-xl font-bold tabular-nums">{$t(`${QUALITY}.within`, {default: 'Local optimum within {margin}', values: {margin: margin ?? ''}})}</p>
                        <p class="text-sm">{$t(`${QUALITY}.withinText`, {default: 'The best possible plan should do at most {margin} better than this one.', values: {margin: margin ?? ''}})}</p>
                        {#if scale?.end}
                            <div class="pt-2 text-xs tabular-nums" data-testid={testId('outcome-quality-scale', profile)}>
                                <div class="quality-bar" aria-hidden="true"><i style="left: clamp(0px, calc({(scale.level * 100).toFixed(1)}% - 2px), calc(100% - 4px))"></i></div>
                                <div class="flex justify-between gap-2">
                                    <span>{formatPlannerMoneyPlain('0', scale.end.currency, {digits})}</span>
                                    <span>{$t(`${QUALITY}.scaleEnd`, {default: '{amount} and more', values: {amount: scaleEnd}})}</span>
                                </div>
                            </div>
                        {/if}
                    {/if}
                </div>
                {#if score}
                    <div class="{TILE} space-y-1" data-testid={testId('outcome-score', profile)} data-kind={score.plan_score && score.distance_weight ? 'score' : 'target_first'}>
                        {#if score.plan_score && score.distance_weight}
                            <p><ExplainLabel text={$t(`${QUALITY}.scoreTitle`, {default: 'Score'})} help={scoreHelp} class={TILE_LABEL} testId={testId('outcome-score-title', profile)} /></p>
                            <p class="text-xl font-bold tabular-nums text-lf-primary">{scoreMoney(score.plan_score)}</p>
                            <p class="text-sm text-lf-secondary">{$t(`${QUALITY}.scoreText`, {default: 'Lower is better. It includes {costs} of costs and fees; the rest is the distance from your targets.', values: {costs: scoreMoney(score.wealth_loss)}})}</p>
                        {:else}
                            <p class="text-xl font-bold tabular-nums"><ExplainLabel text={$t(`${R}.distance`, {values: {value: scoreMoney(score.distance_per_wealth)}})} help={$t(distanceHelpKey(profile.text))} class="text-lf-primary" /></p>
                            <p class="text-xl font-bold tabular-nums"><ExplainLabel text={$t(`${R}.moneyLost`, {values: {value: scoreMoney(score.wealth_loss)}})} help={$t(moneyLostHelpKey(profile.text))} class="text-lf-primary" /></p>
                        {/if}
                    </div>
                {/if}
            </div>
        </div>
    {/if}
    <!-- R11.4: every badge opens its explanation on hover, tap or focus. -->
    <ul class="flex flex-wrap gap-2" data-testid={testId('outcome-badges', profile)}>
        {#each badges as badge (badge.id)}
            <li data-testid={testId('outcome-badge', profile)} data-badge={badge.id} data-tone={badge.tone}>
                <ResultBadgeTip {badge} />
            </li>
        {/each}
    </ul>
    <!-- Beside a plan only: the score (both Tools, SLIP-D3b of project 67), then the notes. -->
    {#if 'primary_solution' in result}
        <ul class="flex flex-wrap gap-2 tabular-nums" data-testid={testId('outcome-objectives', profile)}>
            {#if score}
                {#if score.plan_score && score.distance_weight}
                    <li data-testid={testId('outcome-objective', profile)} data-objective="plan_score">
                        <Tooltip text={scoreHelp} maxWidth={TIP_WIDTH}>
                            <span class={BADGE.neutral}>{$t(`${R}.score`, {values: {value: scoreMoney(score.plan_score)}})}</span>
                        </Tooltip>
                    </li>
                {:else}
                    <li data-testid={testId('outcome-objective', profile)} data-objective="target_distance">
                        <Tooltip text={$t(distanceHelpKey(profile.text))} maxWidth={TIP_WIDTH}>
                            <span class={BADGE.neutral}>{$t(`${R}.distance`, {values: {value: scoreMoney(score.distance_per_wealth)}})}</span>
                        </Tooltip>
                    </li>
                    <li data-testid={testId('outcome-objective', profile)} data-objective="wealth_loss">
                        <Tooltip text={$t(moneyLostHelpKey(profile.text))} maxWidth={TIP_WIDTH}>
                            <span class={BADGE.neutral}>{$t(`${R}.moneyLost`, {values: {value: scoreMoney(score.wealth_loss)}})}</span>
                        </Tooltip>
                    </li>
                {/if}
            {/if}
            <li data-testid={testId('outcome-notes', profile)} data-tone={notesTone}>
                <Tooltip text={$t(`${KEY}.notesHelp`, {default: 'The messages the calculation left about this plan, warnings or information. When there are any, they are listed just below.'})} maxWidth={TIP_WIDTH}>
                    <span class={BADGE[notesTone]}>{$t(`${KEY}.notes`, {default: '{count, plural, =0 {no notes} one {# note} other {# notes}}', values: {count: result.issues.length}})}</span>
                </Tooltip>
            </li>
        </ul>
    {/if}
    <div class="flex flex-wrap items-center justify-between gap-2">
        <Button label={$t(`${PLANNER_KEY}.actions.editConfiguration`, {default: 'Edit configuration'})} help={paused ? $t(`${PLANNER_KEY}.pause.closesHelp`, {default: 'It closes the paused search. The plan stays.'}) : undefined} data-testid={testId('edit', profile)} {disabled} onclick={onedit} />
        <Button
            variant="primary"
            label={$t(`${KEY}.calculateNew`, {default: 'Calculate new plan'})}
            help={paused ? $t(`${PLANNER_KEY}.pause.restartsHelp`, {default: 'It closes the paused search and starts again from the beginning.'}) : undefined}
            data-testid={testId('recalculate', profile)}
            {disabled}
            onclick={oncalculate}
        />
    </div>
</section>

<style>
    /* PN-R2B: the scale of the margin, from nothing to the end of the colour; a true yellow in both themes. */
    .quality-bar {
        position: relative;
        height: 8px;
        margin: 0 0 4px;
        border: 1px solid color-mix(in oklab, var(--lf-text-primary) 25%, transparent);
        border-radius: 99px;
        background: linear-gradient(in oklab to right, var(--lf-success), var(--lf-warning-line));
    }

    :global(.dark) .quality-bar {
        background: linear-gradient(in oklab to right, var(--lf-success), var(--lf-warning));
    }

    .quality-bar i {
        position: absolute;
        top: -5px;
        width: 4px;
        height: 16px;
        border-radius: 2px;
        background: var(--lf-text-primary);
    }
</style>
