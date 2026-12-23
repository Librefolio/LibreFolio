<!--
  FailedStatusReason.svelte — the «Failed» badge of one BRIM file in FilesTable, which says why it failed (CF-1).

  The reason is the plugin's refusal as the import wizard shows it (`resolveParseRefusalMessage`): translated by its code
  and context, else the plugin's own sentence. The badge looks as the DataTable's error badge and is an `ExplainLabel`,
  so the reason opens on a tap and from the keyboard too.
-->
<script lang="ts">
    import ExplainLabel from '$lib/components/ui/feedback/ExplainLabel.svelte';
    import {_ as t} from '$lib/i18n';
    import {resolveParseRefusalMessage} from '$lib/features/transactions/import/defaultPluginCheck';

    interface Props {
        /** The badge's text: the status, in the UI language. */
        label: string;
        code?: string | null;
        /** The plugin's English sentence, shown when there is no code or no translation. */
        message: string;
        context?: Record<string, unknown> | null;
    }

    let {label, code = null, message, context = null}: Props = $props();

    let reason = $derived(resolveParseRefusalMessage({code, message, context}, $t));
</script>

<span class="inline-block rounded-full bg-lf-danger-soft px-2 py-0.5 text-xs font-medium text-lf-danger-on-soft" data-badge-variant="error">
    <ExplainLabel text={label} help={reason} testId="file-status-reason" />
</span>
