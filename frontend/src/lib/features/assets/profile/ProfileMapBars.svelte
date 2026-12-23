<!--
  ProfileMapBars — what one change of a distribution (the countries, the sectors) did, as bars (87 B3, B-3, B-4; the
  mockup's «Barre»): for each entry that moved, the weight before in grey over the weight after in the entry's colour, and
  the difference in points beside them. The largest moves first, ten at first, then «mostra altre N»; the entries that did
  not move are only counted, under the legend.

  A sector wears its own colour; a country, which has none, the colour of its place in `colorOrder` (`countryColors`):
  the whole history's order, the one «Area» is handed too, so a country is one colour in both charts (87 B3b). An entry
  the order lacks comes after it. Both are read on the component's own element, again at a theme switch or a colour edit.

  It publishes `data-shown`, `data-hidden`, `data-unchanged`; each bar `data-before`, `data-after`, `data-delta` (percent
  text, '' where the entry is not in the map) and `data-color` (the colour of its bar after), so no test reads a
  translated text.

  Pattern: Svelte 5 Runes, colour roles only (the entries' colours are the charts' category colours).
-->
<script lang="ts">
    import {onMount} from 'svelte';
    import {ArrowDown, ArrowUp, ChevronDown} from 'lucide-svelte';
    import {_ as t} from '$lib/i18n';
    import Button from '$lib/components/ui/button/Button.svelte';
    import {uiLocale} from '$lib/stores/app/uiLocale';
    import {roundPercent} from '$lib/utils/core/formatPercent';
    import {categoryColor, countryColors} from '$lib/theme/chartCategories';
    import {shadePoles} from '$lib/theme/chartShades';
    import {chartRoles} from '$lib/theme/roleColors';
    import {isDarkTheme, onChartColorsChange, onThemeClassChange} from '$lib/theme/themeMode';
    import {BARS_SHOWN, mapDiff, shownPart} from './profileMapDiff';
    import TrendFigure from '$lib/components/ui/display/TrendFigure.svelte';
    import {mapEntryDelta, mapEntryName, mapEntryWeight} from './profileMapEntry';
    import type {ProfileVoice} from './profileStore';

    interface Props {
        voice: Pick<ProfileVoice, 'key' | 'map_keys'>;
        /** The stored value before the change (null: the first value) and after it. */
        previous: unknown;
        value: unknown;
        /** The order the countries take their colours in: the whole history's (`mapColorOrder`), as «Area» takes it. */
        colorOrder: readonly string[];
        testId?: string;
    }

    let {voice, previous, value, colorOrder, testId = 'profile-map-bars'}: Props = $props();

    let root = $state<HTMLElement | null>(null);
    /** Bumped at a theme switch or a colour edit: the colours are read again. */
    let paint = $state(0);
    let all = $state(false);

    const diff = $derived(mapDiff(previous, value));
    const part = $derived(all ? {shown: diff.changed, hidden: 0} : shownPart(diff.changed, BARS_SHOWN));
    /** The scale of the bars: the largest weight drawn, on either side. */
    const scale = $derived(Math.max(0, ...diff.changed.flatMap((entry) => [Number(entry.before ?? 0), Number(entry.after ?? 0)])));

    const colors = $derived.by(() => {
        void paint;
        if (!root) return new Map<string, string>();
        const dark = isDarkTheme();
        if (voice.map_keys !== 'country') return new Map(diff.changed.map((entry) => [entry.key, categoryColor('sector', entry.key, dark, root)]));
        const poles = shadePoles(dark, chartRoles(dark, root).color('--lf-surface-card'));
        // An entry gone before the history was read is not in the order: it takes its colour after the others.
        const missing = diff.changed.map((entry) => entry.key).filter((key) => !colorOrder.includes(key));
        return countryColors([...colorOrder, ...missing], dark, poles, root);
    });

    onMount(() => {
        const theme = onThemeClassChange(() => (paint += 1));
        const edits = onChartColorsChange(() => (paint += 1));
        return () => {
            theme.disconnect();
            edits.disconnect();
        };
    });

    const width = (percent: string | null) => (percent === null || scale <= 0 ? 0 : (Number(percent) / scale) * 100);
</script>

<div bind:this={root} class="text-lf-primary" data-testid={testId} data-voice={voice.key} data-shown={part.shown.length} data-hidden={part.hidden} data-unchanged={diff.unchanged}>
    <ul class="grid grid-cols-[minmax(6rem,11rem)_1fr_auto] items-center gap-x-3 gap-y-2">
        {#each part.shown as entry (entry.key)}
            {@const name = mapEntryName(voice, entry.key, (key) => $t(key))}
            {@const shownDelta = roundPercent(Number(entry.delta))}
            <li class="contents" data-testid="{testId}-bar-{entry.key}" data-before={entry.before ?? ''} data-after={entry.after ?? ''} data-delta={entry.delta} data-color={colors.get(entry.key) ?? ''}>
                <span class="min-w-0 truncate text-sm">{name.emoji ? `${name.emoji} ` : ''}{name.name}</span>
                <span class="flex min-w-0 flex-col gap-0.5">
                    <span class="flex items-center gap-1.5">
                        <span class="h-2 rounded-sm bg-lf-input" style="width: {width(entry.before)}%"></span>
                        <span class="text-[11px] whitespace-nowrap text-lf-muted">{mapEntryWeight(entry.before, uiLocale())}</span>
                    </span>
                    <span class="flex items-center gap-1.5">
                        <span class="h-3 rounded-sm" style="width: {width(entry.after)}%; background: {colors.get(entry.key) ?? 'var(--lf-border-input)'}"></span>
                        <span class="text-xs font-semibold whitespace-nowrap">{mapEntryWeight(entry.after, uiLocale())}</span>
                    </span>
                </span>
                <span class="inline-flex">
                    <TrendFigure value={shownDelta} text={mapEntryDelta(String(shownDelta), uiLocale())} icons={{up: ArrowUp, down: ArrowDown}} class="inline-flex items-center gap-0.5 font-mono text-xs whitespace-nowrap text-lf-secondary" />
                </span>
            </li>
        {/each}
    </ul>
    {#if part.hidden > 0}
        <div class="mt-2">
            <Button label={$t('assets.profile.history.map.showMore', {values: {count: part.hidden}})} variant="ghost" size="sm" data-testid="{testId}-more" onclick={() => (all = true)}>
                {#snippet leading()}<ChevronDown size={14} />{/snippet}
            </Button>
        </div>
    {/if}
    <p class="mt-3 flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-lf-muted" data-testid="{testId}-legend">
        <span class="inline-flex items-center gap-1"><span class="inline-block h-2 w-3 rounded-sm bg-lf-input" aria-hidden="true"></span>{$t('assets.profile.history.map.legendBefore')}</span>
        <span class="inline-flex items-center gap-1"><span class="inline-block h-3 w-3 rounded-sm bg-lf-neutral" aria-hidden="true"></span>{$t('assets.profile.history.map.legendAfter')}</span>
        <span>{$t('assets.profile.history.map.legendDelta')}</span>
        {#if diff.unchanged > 0}<span data-testid="{testId}-unchanged">{$t('assets.profile.history.map.unchanged', {values: {count: diff.unchanged}})}</span>{/if}
    </p>
</div>
