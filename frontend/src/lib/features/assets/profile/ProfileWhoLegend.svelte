<!--
  ProfileWhoLegend — who wrote the versions of a profile's timeline (GR-D46): one entry per sign, in the shapes and colours of
  the drawing, with the names of the sources in a row: ● justETF, Borsa Italiana · ◆ written by hand · ◇ before the profile.
  Only the signs that are in the drawing. Under «Versioni nel tempo» (`ProfileClassification`) and in «Storia del dato»
  (`ProfileHistoryModal`).

  Pattern: Svelte 5 Runes, colour roles only.
-->
<script lang="ts">
    import type {MarkWho} from '$lib/components/charts/timelineLanes';
    import {whoOf} from './profileHistory';

    interface Props {
        /** The codes of who wrote what is drawn, once each (`shownSources`). */
        sources: readonly string[];
        /** A code by name (`versionAuthorName`). */
        name: (source: string) => string;
        testId: string;
        /** A note after the entries. */
        note?: string;
    }

    let {sources, name, testId, note}: Props = $props();

    const SIGNS: Record<MarkWho, string> = {
        source: 'rounded-full bg-lf-series-nav',
        hand: 'rotate-45 bg-lf-info',
        before: 'rotate-45 border-2 border-current bg-lf-card',
    };

    const entries = $derived((['source', 'hand', 'before'] as const).map((who) => ({who, codes: sources.filter((source) => whoOf(source) === who)})).filter((entry) => entry.codes.length > 0));
</script>

<div class="mt-2 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-lf-muted" data-testid={testId}>
    {#each entries as { who, codes } (who)}
        <span class="inline-flex items-center gap-1.5" data-who={who}>
            <span class="inline-block h-2 w-2 shrink-0 {SIGNS[who]}" aria-hidden="true"></span>
            <span
                >{#each codes as code, index (code)}{index > 0 ? ', ' : ''}<span data-source={code}>{name(code)}</span>{/each}</span
            >
        </span>
    {/each}
    {#if note}<span>{note}</span>{/if}
</div>
