<!--
  ProfileMapPanel — one breakdown (the countries, the sectors) of the profile window, folded (87 B2, B-2): its head says
  which voice, how many entries, where the values come from and, when they changed here, how; a click on the voice opens
  the editor under it. A breakdown opens by itself when it changes, and the host opens one that already changed.

  It publishes `data-open`, `data-entries` and `data-changed` (`none`, or the change's origin).
-->
<script lang="ts">
    import type {Snippet} from 'svelte';
    import {_ as t} from '$lib/i18n';
    import Button from '$lib/components/ui/button/Button.svelte';
    import ProfileVoiceIcon from './ProfileVoiceIcon.svelte';

    interface Props {
        voiceKey: string;
        label: string;
        /** Where the values come from («Adesso · justETF», «scritta da te»…). */
        caption: string;
        /** How many entries the breakdown has now. */
        entries: number;
        /** The change waiting here: its badge's word and class, or none. */
        changed?: {origin: string; label: string; class: string} | null;
        open?: boolean;
        children: Snippet;
    }

    let {voiceKey, label, caption, entries, changed = null, open = $bindable(false), children}: Props = $props();

    // A breakdown that changes (a source's answer, a file) opens by itself: the change is never hidden
    let lastChange: string | null = null;
    $effect(() => {
        const origin = changed?.origin ?? null;
        if (origin !== null && origin !== lastChange) open = true;
        lastChange = origin;
    });
</script>

<section class="rounded-lg border border-lf-subtle bg-lf-card text-lf-primary" data-testid="profile-panel-{voiceKey}" data-open={open ? 'true' : 'false'} data-entries={entries} data-changed={changed?.origin ?? 'none'}>
    <div class="flex flex-wrap items-center gap-x-3 gap-y-1 px-3 py-2">
        <Button {label} variant="ghost" size="sm" expanded={open} data-testid="profile-panel-toggle-{voiceKey}" onclick={() => (open = !open)}>
            {#snippet leading()}<ProfileVoiceIcon {voiceKey} />{/snippet}
        </Button>
        <span class="text-xs text-lf-muted" data-testid="profile-panel-entries-{voiceKey}">{$t('assets.profile.edit.panelEntries', {values: {count: entries}})}</span>
        <span class="min-w-0 truncate text-[11px] text-lf-muted" data-testid="profile-panel-caption-{voiceKey}">{caption}</span>
        {#if changed}
            <span class="inline-flex rounded px-1.5 py-0.5 text-[11px] font-medium whitespace-nowrap {changed.class}" data-testid="profile-panel-changed-{voiceKey}">{changed.label}</span>
        {/if}
    </div>
    {#if open}
        <div class="border-t border-lf-subtle p-3">
            {@render children()}
        </div>
    {/if}
</section>
