<script lang="ts">
    import {LoaderCircle} from 'lucide-svelte';
    import {t} from '$lib/i18n';
    import Button from '$lib/components/ui/button/Button.svelte';
    import {catalogCurrencyDigits} from '../format';
    import {searchTurn} from '../policies';
    import type {BuiltRequest} from '../request';
    import type {PlannerResult} from '../types';
    import {CARD, HINT, SECTION_TITLE} from '../ui';
    import {getPlannerProfile, domId, testId} from '../profile';
    import {isReady, planMargin} from './model';
    import ProgressBar from '$lib/components/ui/feedback/ProgressBar.svelte';

    /** Read once, while the component is created: the Tool's profile (F1 of project 67), the PAC's when none is set. */
    const profile = getPlannerProfile();

    interface Props {
        /** `refresh`: the copied data is being read again; `compute`: the request is with the solver. */
        phase?: 'refresh' | 'compute';
        built?: BuiltRequest | null;
        /**
         * How long the search may run: the engine's limit of the plan operation (`engine_timeout_ms`), longer when the searches
         * take turns. PN-R2B: while the search phase runs the bar fills against it, from the moment the phase begins; before and
         * after, without it, or while the copied data is read again, the bar only moves. It measures the wait, never the work
         * done: the solver reports no progress (P4a). The client's own limit (`client_timeout_ms`) is not shown.
         */
        engineTimeoutMs?: number | null;
        /** The phases the calculation reports, in the order the service declares them (V3 of project 67); none for a Tool without phases. */
        progressPhases?: readonly string[];
        /** The phase the calculation last reported, as the service names it. */
        progressPhase?: string | null;
        /** Where the search is, over every turn of the searches, as last reported. */
        progressSteps?: {step: number; total: number} | null;
        /** The round being searched (lot PN-P3 of release 1.5); from the second, `kept` is the plan it can only improve. */
        round?: number;
        kept?: PlannerResult | null;
        onstop: () => void;
    }

    let {phase = 'compute', built = null, engineTimeoutMs = null, progressPhases = [], progressPhase = null, progressSteps = null, round = 1, kept = null, onstop}: Props = $props();

    // The phase labels are the Tool's own keys (created by V2 in the plugin's fragment), written whole: a key composed with the
    // phase's name at run time is one the i18n audit cannot prove (plan §3 n. 2).
    const PHASE_KEYS: Record<'pac' | 'rebalancer', Readonly<Record<string, string>>> = {
        pac: {
            validate: 'tools.pacAllocator.progress.validate',
            model: 'tools.pacAllocator.progress.model',
            search: 'tools.pacAllocator.progress.search',
            verify: 'tools.pacAllocator.progress.verify',
            report: 'tools.pacAllocator.progress.report',
        },
        rebalancer: {
            validate: 'tools.portfolioRebalancer.progress.validate',
            model: 'tools.portfolioRebalancer.progress.model',
            search: 'tools.portfolioRebalancer.progress.search',
            verify: 'tools.portfolioRebalancer.progress.verify',
            report: 'tools.portfolioRebalancer.progress.report',
        },
    };
    const PHASE_FALLBACKS: Readonly<Record<string, string>> = {
        validate: 'Checking the data',
        model: 'Building the model',
        search: 'Searching for the plan',
        verify: 'Verifying the figures',
        report: 'Preparing the result',
    };

    /** The last phase that is on the declared list: an unknown one leaves the label as it was (M11: no percentage, a position). */
    let shownPhase = $state<string | null>(null);
    $effect.pre(() => {
        if (progressPhase !== null && progressPhases.includes(progressPhase)) shownPhase = progressPhase;
    });
    const shownIndex = $derived(shownPhase === null ? -1 : progressPhases.indexOf(shownPhase));

    const further = $derived(kept !== null && round > 1);
    const margin = $derived(kept !== null && isReady(kept) ? planMargin(kept, catalogCurrencyDigits(kept.catalogs.currencies)) : null);
    const turn = $derived(built && progressSteps && shownPhase === 'search' ? searchTurn(progressSteps, built.resolved.target_fidelity.kind === 'target_first') : null);

    /** The search's own clock (PN-R2B): from the moment its phase begins, again on a further round. */
    let searchStartedAt = $state<number | null>(null);
    $effect.pre(() => {
        void round;
        searchStartedAt = shownPhase === 'search' ? Date.now() : null;
    });

    let now = $state(Date.now());
    const TICK_MS = 250;

    // A timer, not an animation frame: a tab in the background keeps counting the wait.
    $effect(() => {
        const timer = setInterval(() => (now = Date.now()), TICK_MS);
        return () => clearInterval(timer);
    });

    const limited = $derived(phase === 'compute' && searchStartedAt !== null && engineTimeoutMs !== null && engineTimeoutMs > 0);
    /** The search is behind: the checks still run, for a few seconds, and no figure is given for them. */
    const searchOver = $derived(phase === 'compute' && progressPhases.includes('search') && shownIndex > progressPhases.indexOf('search'));
    const limitSeconds = $derived(limited && engineTimeoutMs !== null ? Math.round(engineTimeoutMs / 1000) : 0);
    const elapsedMs = $derived(searchStartedAt === null ? 0 : Math.max(0, now - searchStartedAt));
    const elapsedSeconds = $derived(Math.min(Math.floor(elapsedMs / 1000), limitSeconds));
    const percent = $derived(limited && engineTimeoutMs !== null ? Math.min(100, (elapsedMs / engineTimeoutMs) * 100) : 0);
</script>

<section class={CARD} aria-labelledby={domId('busy-title', profile)} data-testid={testId('busy', profile)} data-phase={phase} data-round={round} aria-busy="true">
    <h2 id={domId('busy-title', profile)} tabindex="-1" class="{SECTION_TITLE} focus:outline-none">{$t('tools.pacAllocator.planner.busy.title', {default: 'Calculation in progress'})}</h2>
    <p class="mt-3 flex items-center gap-2 text-sm" role="status">
        <LoaderCircle class="h-5 w-5 motion-safe:animate-spin" aria-hidden="true" />
        {#if further}<span data-testid={testId('busy-round', profile)}>{$t('tools.pacAllocator.planner.busy.round', {default: 'Round {round} ·', values: {round}})}</span>{/if}
        {#if phase === 'refresh'}
            {$t('tools.pacAllocator.planner.busy.refreshing', {default: 'Reading the copied data again from LibreFolio…'})}
        {:else if shownPhase !== null && shownIndex >= 0}
            <span data-testid={testId('busy-phase', profile)} data-progress-phase={shownPhase} data-progress-index={shownIndex + 1} data-progress-total={progressPhases.length}>
                {$t('tools.pacAllocator.planner.busy.phase', {
                    default: '{phase} ({index} of {total})',
                    values: {phase: $t(PHASE_KEYS[profile.text][shownPhase] ?? shownPhase, {default: PHASE_FALLBACKS[shownPhase] ?? shownPhase}), index: shownIndex + 1, total: progressPhases.length},
                })}
            </span>
        {:else}
            {$t('tools.pacAllocator.planner.busy.searching', {default: 'Validating and searching for the operational plan…'})}
        {/if}
    </p>
    {#if turn}
        <p class="mt-1 {HINT}" data-testid={testId('busy-turn', profile)} data-turn={turn.turn} data-turns={turn.turns}>
            {turn.turns === 3
                ? $t('tools.pacAllocator.planner.busy.turnOfThree', {default: 'Search {turn} of 3 · on this computer the three searches take turns', values: {turn: turn.turn}})
                : $t('tools.pacAllocator.planner.busy.turnOfTwo', {default: 'Turn {turn} of 2 · on this computer the searches take turns', values: {turn: turn.turn}})}
        </p>
    {/if}
    <div class="mt-3" data-testid={testId('busy-wait', profile)}>
        <ProgressBar
            label={$t('tools.pacAllocator.planner.busy.barLabel', {default: 'Time waited'})}
            value={limited ? percent : null}
            aria-valuemax={limited ? limitSeconds : undefined}
            aria-valuenow={limited ? elapsedSeconds : undefined}
            data-testid={testId('busy-bar', profile)}
            data-mode={limited ? 'elapsed' : 'indeterminate'}
        />
        {#if limited}
            <p class="mt-1 {HINT} tabular-nums" data-testid={testId('busy-elapsed', profile)} data-stage="search">
                {$t('tools.pacAllocator.planner.busy.searchElapsed', {default: 'Search: {elapsed} s of at most {limit}', values: {elapsed: elapsedSeconds, limit: limitSeconds}})}
            </p>
        {:else if searchOver}
            <p class="mt-1 {HINT}" data-testid={testId('busy-elapsed', profile)} data-stage="done">
                {$t('tools.pacAllocator.planner.busy.searchDone', {default: 'Search finished: a few more seconds for the checks'})}
            </p>
        {/if}
    </div>
    {#if further}
        <p class="mt-3 text-sm" data-testid={testId('busy-kept', profile)}>
            {margin === null
                ? $t('tools.pacAllocator.planner.busy.kept', {default: 'The plan already found stays. This round can only improve it.'})
                : $t('tools.pacAllocator.planner.busy.keptWithin', {default: 'The plan already found stays: at most {margin} from the best. This round can only improve it.', values: {margin}})}
        </p>
    {/if}
    {#if built}
        <p class="mt-3 text-sm" data-testid={testId('busy-snapshot', profile)}>
            {#if built.counts.sellRoutes > 0}
                {$t('tools.portfolioRebalancer.planner.busy.snapshotSelling', {
                    values: {revision: built.revision, assets: built.counts.assets, brokers: built.counts.operativeBrokers, routes: built.counts.buyRoutes, sellRoutes: built.counts.sellRoutes, pairs: built.counts.fxPairs},
                })}
            {:else}
                {$t('tools.pacAllocator.planner.busy.snapshot', {
                    default: 'Snapshot rev. {revision} · {assets, plural, one {# Asset} other {# Assets}} · {brokers, plural, one {# operative Broker} other {# operative Brokers}} · {routes, plural, one {# BUY route} other {# BUY routes}} · {pairs, plural, one {# FX pair} other {# FX pairs}}',
                    values: {revision: built.revision, assets: built.counts.assets, brokers: built.counts.operativeBrokers, routes: built.counts.buyRoutes, pairs: built.counts.fxPairs},
                })}
            {/if}
        </p>
    {/if}
    <p class="mt-1 {HINT}">{$t('tools.pacAllocator.planner.busy.locked', {default: 'The configuration is locked while this request is active.'})}</p>
    <Button label={further ? $t('tools.pacAllocator.planner.pause.accept', {default: 'This is fine'}) : $t('tools.pacAllocator.planner.busy.stop', {default: 'Stop the calculation'})} class="mt-4" data-testid={testId('busy-stop', profile)} onclick={onstop} />
    <p class="mt-1 {HINT}">
        {further ? $t('tools.pacAllocator.planner.busy.acceptHint', {default: 'It closes the search and keeps the plan of round {round}.', values: {round: round - 1}}) : $t('tools.pacAllocator.planner.busy.stopHint', {default: 'Stopping ends the calculation; the configuration stays as it is.'})}
    </p>
</section>
