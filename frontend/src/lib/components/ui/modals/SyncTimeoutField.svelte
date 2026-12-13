<!--
  SyncTimeoutField — the «Timeout: 20 sec» row of a window that starts a long read (the «Sincronizza» windows, «Riallinea»
  of the Profile tab). It only holds the seconds typed: the caller turns them into its request limit
  (`syncRequestTimeoutMs`) and nothing is sent to the server.

  Pattern: Svelte 5 Runes, Tailwind CSS 4, colour roles only.
-->
<script lang="ts">
    import {Timer} from 'lucide-svelte';
    import {_ as t} from '$lib/i18n';
    import {numericArrows} from '$lib/actions/numericArrows';

    interface Props {
        /** Seconds, from 10 to 600. */
        value?: number;
        disabled?: boolean;
        testId: string;
    }

    let {value = $bindable(20), disabled = false, testId}: Props = $props();
</script>

<div class="flex items-center gap-2 text-xs text-lf-muted">
    <Timer size={13} class="shrink-0" />
    <span>{$t('fx.sync.timeout')}:</span>
    <input type="number" use:numericArrows min="10" max="600" step="10" bind:value {disabled} data-testid={testId} class="w-16 px-1.5 py-0.5 text-xs text-center rounded border border-lf-input hover:border-lf-input-hover focus:border-lf-focus bg-lf-field text-lf-primary disabled:opacity-50" />
    <span>sec</span>
</div>
