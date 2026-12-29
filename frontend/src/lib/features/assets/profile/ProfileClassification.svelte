<!--
  ProfileClassification — the countries and the sectors of the «Profilo» tab (plan 68, E4), with today's two components
  (`GeographyMap`, `AllocationPieChart`, as the old metadata panel drew them).

  «dati al» chooses the day: the days a composition changed in the period, newest first (`compositionDays`); the
  composition drawn is the one of that day (`compositionAt`). The label of the day shown is always there
  (`compositionLabel`, PROF 17/11): the source's date, else the day of the read, and no date for a value from before the
  profile; it publishes `data-kind` and `data-day`. The day drawn is `data-chosen-day` on the root (the label's day is the source's, not
  always the day chosen: a value emptied by hand has no label of its own). With two days or more the label sits between two buttons, «‹ dati al … ›»
  (`profile-classification-stepper`, PF-D24: the keyboard's and the finger's way through the versions, older to the left),
  and a panel «Versioni nel tempo» (PF-T2, plan PF) holds the timeline of the versions: two rails, a mark for each version
  in the tone of who wrote it, the cursor on the day shown; a click on a version chooses its day. The panel is **closed at
  opening** (PF-D20) and its chart is mounted only once it is open — a closed card costs no chart. One version alone has
  neither stepper nor panel. A part with no composition that day
  says so and draws no chart; each part publishes `data-state` (`value`, `unavailable`). Beside each part's title, the
  clock of the cards opens that voice's history (`onhistory`, E6b2), when the voice has rows in the period.

  Pattern: Svelte 5 Runes, Tailwind CSS 4, colour roles only.
-->
<script lang="ts">
    import {ChevronLeft, ChevronRight} from 'lucide-svelte';
    import {_ as t} from '$lib/i18n';
    import DocsLink from '$lib/components/ui/DocsLink.svelte';
    import Button from '$lib/components/ui/button/Button.svelte';
    import FoldPanel from '$lib/components/ui/display/FoldPanel.svelte';
    import TimelineLanesChart from '$lib/components/charts/TimelineLanesChart.svelte';
    import AllocationPieChart from '$lib/components/charts/AllocationPieChart.svelte';
    import GeographyMap from '$lib/components/charts/GeographyMap.svelte';
    import {currentLanguage} from '$lib/stores/app/language';
    import {uiLocale} from '$lib/stores/app/uiLocale';
    import {todayIso} from '$lib/utils/dateOnly';
    import ProfileHistoryClock from './ProfileHistoryClock.svelte';
    import {compositionAxis, compositionLanes, shownSources} from './profileHistory';
    import {loadProfileSources, versionAuthorName, type ProfileSource} from './profileSources';
    import type {ProfileVoices} from './profileStore';
    import {compositionAt, compositionDays, compositionLabel, formatProfileDay, type CompositionLabel, type PagePeriod} from './profileTabState';
    import ProfileVoiceLabel from './ProfileVoiceLabel.svelte';
    import ProfileWhoLegend from './ProfileWhoLegend.svelte';

    interface Props {
        voices: ProfileVoices;
        /** The page's period: the timeline's axis (PF-D41). Without it the axis stands on the versions alone. */
        period?: PagePeriod;
        /** Opens a voice's history (E6b2); without it, no clock. */
        onhistory?: (key: string) => void;
    }

    let {voices, period, onhistory}: Props = $props();

    const days = $derived(compositionDays(voices));
    let chosen = $state<string | null>(null);
    /** The day drawn: the one chosen while the period still has it, else the newest. */
    const day = $derived(chosen !== null && days.includes(chosen) ? chosen : (days[0] ?? null));
    const composition = $derived(day === null ? {geography: null, sector: null} : compositionAt(voices, day));
    const label = $derived(day === null ? null : compositionLabel(voices, day));
    const geography = $derived(composition.geography && Object.keys(composition.geography).length ? composition.geography : null);
    const sectors = $derived(composition.sector && Object.keys(composition.sector).length ? Object.entries(composition.sector).map(([name, weight]) => ({name, value: weight * 100, amount: 0})) : null);

    /** Where the day shown stands among the days offered (newest first): the stepper's two neighbours. */
    const position = $derived(day === null ? -1 : days.indexOf(day));
    const older = $derived(position >= 0 && position < days.length - 1 ? days[position + 1] : null);
    const newer = $derived(position > 0 ? days[position - 1] : null);

    // The timeline (PF-T2): its panel is closed at opening, and the chart is not mounted until it is open (PF-D20)
    let timelineOpen = $state(false);
    /** The enrichers' declared names, read when the panel first opens: a source shows its code until they arrive. */
    let sources = $state<Record<string, ProfileSource>>({});
    $effect(() => {
        if (timelineOpen) void loadProfileSources().then((known) => (sources = known));
    });
    const axis = $derived(compositionAxis(days, period));
    const lanes = $derived(
        compositionLanes(voices, days, axis.end, {
            geography: $t('assets.profile.voices.geography'),
            sector: $t('assets.profile.voices.sector'),
            whoLabel: $t('assets.profile.timeline.who'),
            day: (iso) => formatProfileDay(iso, uiLocale()),
            who: authorName,
            before: $t('assets.profile.tab.beforeProfile'),
        }),
    );
    /** Who wrote what the two rails show: their legend. */
    const authors = $derived([...new Set([...shownSources(voices.geography ?? [], days), ...shownSources(voices.sector ?? [], days)])]);

    function authorName(source: string): string {
        return versionAuthorName(source, (key) => $t(key), sources);
    }

    /** What «dati al» says, in words. */
    function labelText(shown: CompositionLabel): string {
        if (shown.kind === 'legacy') return $t('assets.profile.tab.beforeProfile');
        const date = formatProfileDay(shown.day, uiLocale());
        return shown.kind === 'source_date' ? $t('assets.profile.tab.dataAsOf', {values: {date}}) : $t('assets.profile.tab.dataSince', {values: {date}});
    }
</script>

<div class="flex flex-col gap-3" data-testid="profile-classification" data-chosen-day={day ?? undefined}>
    <div class="flex flex-wrap items-center justify-between gap-2">
        <h3 class="mr-auto text-xs font-semibold uppercase tracking-wide text-lf-muted">{$t('assets.profile.groups.classification')}</h3>
        {#if label && days.length < 2}
            <span class="text-xs text-lf-muted" data-testid="profile-classification-as-of" data-kind={label.kind} data-day={label.kind === 'legacy' ? undefined : label.day}>{labelText(label)}</span>
        {:else if label}
            <div class="inline-flex items-center gap-1" role="group" aria-label={$t('assets.profile.groups.classification')} data-testid="profile-classification-stepper">
                <Button label={$t('assets.profile.timeline.older')} icon={ChevronLeft} display="icon" size="xs" disabled={older === null} data-testid="profile-classification-prev" onclick={() => older !== null && (chosen = older)} />
                <span class="min-w-[8ch] text-center text-xs text-lf-secondary" data-testid="profile-classification-as-of" data-kind={label.kind} data-day={label.kind === 'legacy' ? undefined : label.day}>{labelText(label)}</span>
                <Button label={$t('assets.profile.timeline.newer')} icon={ChevronRight} display="icon" size="xs" disabled={newer === null} data-testid="profile-classification-next" onclick={() => newer !== null && (chosen = newer)} />
            </div>
        {/if}
        <DocsLink path="user/assets/detail/profile/" label={$t('assetDetail.docsHelp.profile')} icon="book" size={16} testId="asset-profile-docs" />
    </div>
    {#if days.length >= 2}
        <FoldPanel title={$t('assets.profile.timeline.title')} count={$t('assets.profile.timeline.count', {values: {count: days.length}})} testId="profile-classification-timeline" bind:open={timelineOpen}>
            {#if timelineOpen && day !== null}
                <TimelineLanesChart
                    {lanes}
                    start={axis.start}
                    end={axis.end}
                    today={todayIso()}
                    period={period ? {from: axis.start, to: period.end} : undefined}
                    periodBand={false}
                    cursor={day}
                    cursorLabel={label ? labelText(label) : undefined}
                    oncursor={(picked) => (chosen = picked)}
                    testId="profile-classification-timeline-chart"
                />
                <ProfileWhoLegend sources={authors} name={authorName} testId="profile-classification-timeline-legend" />
            {/if}
        </FoldPanel>
    {/if}
    <div class="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <div class="rounded-lg bg-lf-panel p-3" data-testid="profile-classification-geography" data-state={geography ? 'value' : 'unavailable'}>
            <div class="mb-2 flex items-start justify-between gap-2">
                <h4 class="text-xs font-medium text-lf-muted"><ProfileVoiceLabel voiceKey="geography" label={$t('assets.profile.voices.geography')} /></h4>
                {#if onhistory && voices.geography?.length}<ProfileHistoryClock voiceKey="geography" testId="profile-classification-geography-history" {onhistory} />{/if}
            </div>
            {#if geography}
                <GeographyMap data={geography} height="280px" language={$currentLanguage} />
            {:else}
                <p class="text-sm italic text-lf-muted">{$t('assets.profile.tab.notAvailable')}</p>
            {/if}
        </div>
        <div class="rounded-lg bg-lf-panel p-3" data-testid="profile-classification-sector" data-state={sectors ? 'value' : 'unavailable'}>
            <div class="mb-2 flex items-start justify-between gap-2">
                <h4 class="text-xs font-medium text-lf-muted"><ProfileVoiceLabel voiceKey="sector" label={$t('assets.profile.voices.sector')} /></h4>
                {#if onhistory && voices.sector?.length}<ProfileHistoryClock voiceKey="sector" testId="profile-classification-sector-history" {onhistory} />{/if}
            </div>
            {#if sectors}
                <AllocationPieChart data={sectors} height="280px" />
            {:else}
                <p class="text-sm italic text-lf-muted">{$t('assets.profile.tab.notAvailable')}</p>
            {/if}
        </div>
    </div>
</div>
