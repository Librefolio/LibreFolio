<!--
  SettingActions — one inline save / undo / reset cluster for settings rows.

  There were nine copies of this cluster: five in the reusable row controls and
  four in `GlobalSettingsTab`'s string/select rows. They started as the same UI
  and drifted in ways that changed behaviour:

    · only `SettingNumber`, `SettingToggle` and the four global-tab inline rows
      disabled Save while `isSaving` was true. Currency, select and theme rows
      kept accepting double-clicks during an open write, so a second save could
      leave the browser before the first one settled;
    · `SettingTheme` used `createEventDispatcher`, while the other row controls
      used Svelte 5 callback props. The cluster now has one callback API, so the
      calling control decides only what save/undo/reset means;
    · the five reusable controls hid Reset while a value had unsaved edits
      (`isNonDefault && !isModified`), but the four inline global rows showed it
      even during edits. That lets two destructive-looking choices compete for
      the same dirty value, so the shared rule is the safer majority rule.

  Test ids are preserved exactly because the component tests and E2E selectors
  address these buttons by that public contract. Since project 85 they are the
  standard `Button`: the old `title` is now the name (`aria-label`, the tooltip),
  and Save shows `busy` while a write runs.
-->
<script lang="ts">
    import {_} from '$lib/i18n';
    import {RotateCcw, Save, Undo} from 'lucide-svelte';
    import Button from '$lib/components/ui/button/Button.svelte';

    interface Props {
        isModified?: boolean;
        isNonDefault?: boolean;
        isLocked?: boolean;
        isSaving?: boolean;
        onsave?: () => void;
        onundo?: () => void;
        onreset?: () => void;
    }

    let {isModified = false, isNonDefault = false, isLocked = false, isSaving = false, onsave, onundo, onreset}: Props = $props();
</script>

{#if !isLocked}
    <div class="flex items-center space-x-1 text-lf-primary">
        {#if isModified}
            <Button label={$_('common.save')} icon={Save} display="icon" variant="primary" size="sm" busy={isSaving} onclick={() => onsave?.()} data-testid="setting-save" />
            <Button label={$_('common.undo')} icon={Undo} display="icon" size="sm" onclick={() => onundo?.()} data-testid="setting-undo" />
        {/if}
        {#if isNonDefault && !isModified}
            <Button label={$_('common.reset')} icon={RotateCcw} display="icon" variant="ghost" tone="warning" size="sm" onclick={() => onreset?.()} data-testid="setting-reset" />
        {/if}
    </div>
{/if}
