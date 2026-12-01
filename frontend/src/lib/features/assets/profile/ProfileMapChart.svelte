<!--
  ProfileMapChart — the chart of one change of a distribution (the countries, the sectors; 87 B3, B-3): «Barre», what that
  change did (`ProfileMapBars`), or «Area», the whole history of the distribution stacked, drawn by the Dashboard's
  allocation history (`AllocationHistoryChart`). It opens on «Barre», and the choice is remembered in the browser, per
  user (`ViewModeToggle` with a storage key).

  «Area» shades the stretch of the change shown. The history is read only when «Area» is asked (`steps`, a loader: the window of one voice already holds it, «Ultime
  variazioni» reads it then).

  It publishes `data-mode` (`bars`, `area`) and `data-steps` (`idle`, `loading`, `ready`, `failed`).

  Pattern: Svelte 5 Runes, colour roles only.
-->
<script lang="ts" module>
    /** The browser's memory of the choice (B-3), per user. */
    export const MAP_CHART_MODE_KEY = 'profileMapChartMode';
</script>

<script lang="ts">
    import {ChartArea, ChartColumn} from 'lucide-svelte';
    import {_ as t} from '$lib/i18n';
    import ViewModeToggle from '$lib/components/ui/ViewModeToggle.svelte';
    import AllocationHistoryChart from '$lib/features/dashboard/AllocationHistoryChart.svelte';
    import {uiLocale} from '$lib/stores/app/uiLocale';
    import ProfileMapBars from './ProfileMapBars.svelte';
    import {mapAllocationPoints, stepHolding, type MapAllocationPoint} from './profileMapDiff';
    import type {ProfileStep, ProfileVoice} from './profileStore';
    import {formatProfileDay} from './profileTabState';

    interface Props {
        voice: Pick<ProfileVoice, 'key' | 'map_keys'>;
        /** The change: its value before (null: the first) and after, and its day. */
        previous: unknown;
        value: unknown;
        day: string;
        /** The steps of the distribution from its first day, read when «Area» is asked. */
        steps: () => Promise<ProfileStep[]>;
        testId?: string;
    }

    let {voice, previous, value, day, steps, testId = 'profile-map-chart'}: Props = $props();

    let mode = $state('bars');
    type StepsState = 'idle' | 'loading' | 'ready' | 'failed';
    let stepsState = $state<StepsState>('idle');
    let points = $state<MapAllocationPoint[]>([]);
    /** The stretch of the change shown, shaded over the areas. */
    const highlight = $derived.by(() => {
        const held = stepHolding(points, day);
        return held ? {from: held.date, through: held.through} : null;
    });

    const options = $derived([
        {value: 'bars', icon: ChartColumn, label: $t('assets.profile.history.map.modeBars'), testId: `${testId}-mode-bars`},
        {value: 'area', icon: ChartArea, label: $t('assets.profile.history.map.modeArea'), testId: `${testId}-mode-area`},
    ]);

    // «Area» reads the history once, the first time it is asked
    $effect(() => {
        if (mode !== 'area' || stepsState !== 'idle') return;
        stepsState = 'loading';
        steps().then(
            (read) => {
                points = mapAllocationPoints(read);
                stepsState = 'ready';
            },
            () => (stepsState = 'failed'),
        );
    });
</script>

<section class="rounded-xl border border-lf-subtle bg-lf-card p-3 text-lf-primary" data-testid={testId} data-voice={voice.key} data-mode={mode} data-steps={stepsState}>
    <div class="mb-3 flex flex-wrap items-center justify-between gap-2">
        <h3 class="text-sm font-semibold" data-testid="{testId}-title">
            {mode === 'bars' ? $t('assets.profile.history.map.barsTitle', {values: {date: formatProfileDay(day, uiLocale())}}) : $t('assets.profile.history.map.areaTitle')}
        </h3>
        <ViewModeToggle bind:mode {options} storageKey={MAP_CHART_MODE_KEY} showLabels compact groupLabel={$t('assets.profile.history.map.modeLabel')} testId="{testId}-mode" />
    </div>
    {#if mode === 'bars'}
        <ProfileMapBars {voice} {previous} {value} testId="{testId}-bars" />
    {:else if stepsState === 'failed'}
        <p class="text-sm text-lf-warning-on-soft" role="status" data-testid="{testId}-failed">{$t('assets.profile.history.loadFailed')}</p>
    {:else}
        <div data-testid="{testId}-area" aria-busy={stepsState !== 'ready'}>
            <AllocationHistoryChart data={points} loading={stepsState !== 'ready'} dimension={voice.map_keys === 'country' ? 'geo' : 'sector'} height="240px" {highlight} />
        </div>
    {/if}
</section>
