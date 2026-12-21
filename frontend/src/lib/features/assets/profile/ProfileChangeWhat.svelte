<!--
  ProfileChangeWhat — the «Dopo» cell of a change of the asset profile (plan 68, E6a; 87, A3): the value after and, in
  small, the note the two values do not say. The kind is on `data-kind` (`profileChanges.changeKind`), the handle the
  tests read instead of the translated text. The text wraps: it is the row's content.

  On a phone (`compact`, the mock's shot 14) the table has this one column: the value before over the value after, each
  with its name, then in small the day, the voice (the panel only) and who wrote it.

  A change of a distribution in «Ultime variazioni» ends with «Mostra il grafico» (`chart`, 87 B3): the table draws the
  chart under the row. A button, never a gesture on the row (a long touch opens the row's menu).
-->
<script lang="ts">
    import {ChartColumn} from 'lucide-svelte';
    import {_ as t} from '$lib/i18n';
    import Button from '$lib/components/ui/button/Button.svelte';
    import type {ChangeKind} from './profileChanges';
    import ProfileChangeBefore from './ProfileChangeBefore.svelte';
    import ProfileChangeWho from './ProfileChangeWho.svelte';
    import ProfileVoiceLabel from './ProfileVoiceLabel.svelte';
    import type {ProfileSource} from './profileSources';

    interface Props {
        kind: ChangeKind;
        before: string;
        after: string;
        note: string;
        /** «Scritto a mano il …»: a value written by hand whose day is not the one it was written on (PF-D13). */
        written?: string;
        changeId: number;
        /** The phone's second line: the day, the voice when the host shows it, and who wrote it. */
        compact?: {when: string; voice?: string; voiceKey?: string; source: string; name: string; avatarUrl?: string | null; icon?: ProfileSource['icon']} | null;
        /** «Mostra il grafico» of a distribution's change: whether its chart is open, and the toggle. */
        chart?: {open: boolean; toggle: () => void} | null;
        /** DF-8h-2: the whole values, when the table shows them compact; what «Copy» takes. */
        beforeCopy?: string | null;
        afterCopy?: string | null;
    }

    let {kind, before, after, note, written = '', changeId, compact = null, chart = null, beforeCopy = null, afterCopy = null}: Props = $props();
</script>

{#snippet afterValue()}
    <span class="block whitespace-normal" data-testid="profile-change-what-{changeId}" data-kind={kind}>
        <span class="block whitespace-pre-line break-words text-sm {after === '' ? 'text-lf-muted' : 'text-lf-primary'}" data-testid="profile-change-after-{changeId}" data-copy-text={afterCopy ?? undefined}>{after || '—'}</span>
        {#if note}<span class="mt-0.5 block break-words text-xs text-lf-secondary" data-testid="profile-change-note-{changeId}">{note}</span>{/if}
        {#if written}<span class="mt-0.5 block break-words text-xs text-lf-muted" data-testid="profile-change-written-{changeId}">{written}</span>{/if}
        {#if chart}
            <span class="mt-1.5 block">
                <Button
                    label={chart.open ? $t('assets.profile.history.map.hideChart') : $t('assets.profile.history.map.showChart')}
                    icon={ChartColumn}
                    variant="secondary"
                    size="sm"
                    expanded={chart.open}
                    data-testid="profile-change-chart-{changeId}"
                    onclick={(event) => {
                        event.stopPropagation();
                        chart?.toggle();
                    }}
                />
            </span>
        {/if}
    </span>
{/snippet}

{#if compact}
    {#if before !== ''}
        <span class="block text-[11px] font-medium text-lf-muted">{$t('assets.profile.changes.columns.before')}</span>
        <ProfileChangeBefore {before} {changeId} copyText={beforeCopy} />
        <span class="mt-1 block text-[11px] font-medium text-lf-muted">{$t('assets.profile.changes.columns.after')}</span>
    {/if}
    {@render afterValue()}
    <span class="mt-1 flex flex-wrap items-center gap-x-1.5 gap-y-0.5 whitespace-normal text-xs text-lf-muted" data-testid="profile-change-detail-{changeId}">
        <span class="font-mono">{compact.when}</span>
        {#if compact.voice}<span aria-hidden="true">·</span>{#if compact.voiceKey}<ProfileVoiceLabel voiceKey={compact.voiceKey} label={compact.voice} size={12} />{:else}<span>{compact.voice}</span>{/if}{/if}
        <span aria-hidden="true">·</span>
        <ProfileChangeWho {changeId} source={compact.source} name={compact.name} avatarUrl={compact.avatarUrl ?? null} icon={compact.icon ?? null} />
    </span>
{:else}
    {@render afterValue()}
{/if}
