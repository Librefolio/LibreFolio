<!--
  SettingBulkActions — one header save-all / undo-all / reset-all cluster.

  The settings shell and the global-settings tab carried the same three header
  actions, but only the global tab disabled Save All while a write was already
  running. The shared component keeps that guard and preserves the public
  `data-testid` handles (`settings-save-all`, `settings-undo-all`,
  `settings-reset-all`) used by the tests.
-->
<script lang="ts">
    import {_} from '$lib/i18n';
    import {RotateCcw, Save, Undo} from 'lucide-svelte';
    import Button from '$lib/components/ui/button/Button.svelte';

    interface Props {
        hasChanges?: boolean;
        hasNonDefaults?: boolean;
        isLocked?: boolean;
        isSaving?: boolean;
        onsaveAll?: () => void;
        onundoAll?: () => void;
        onresetAll?: () => void;
    }

    let {hasChanges = false, hasNonDefaults = false, isLocked = false, isSaving = false, onsaveAll, onundoAll, onresetAll}: Props = $props();
</script>

{#if !isLocked}
    {#if hasChanges}
        <Button label={$_('common.saveAll')} icon={Save} display="icon" variant="primary" busy={isSaving} onclick={() => onsaveAll?.()} data-testid="settings-save-all" />
        <Button label={$_('common.undoAll')} icon={Undo} display="icon" onclick={() => onundoAll?.()} data-testid="settings-undo-all" />
    {/if}
    {#if hasNonDefaults}
        <Button label={$_('common.resetAll')} icon={RotateCcw} display="icon" variant="ghost" tone="warning" onclick={() => onresetAll?.()} data-testid="settings-reset-all" />
    {/if}
{/if}
