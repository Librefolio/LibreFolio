<!--
  TxFormFooter — the bottom bar of the transaction form (1.5, FS-E7, moved out of `TransactionFormModal` unchanged):
  «Validate now» and the state of the checks on the left, «Cancel» (or «Close») and «Save» (or «Apply») on the right.
  «Save» is handed back (`saveButtonEl`): the create guide's last step points at it.
-->
<script lang="ts">
    import {X, Check, Save} from 'lucide-svelte';
    import {_ as t} from '$lib/i18n';
    import Button from '$lib/components/ui/button/Button.svelte';

    interface Props {
        isReadonly: boolean;
        validateNow: () => void;
        markedCount: number;
        scheduler: {state: {isValidating: boolean; isPending: boolean}};
        isFreshlyValid: boolean;
        requestClose: () => void;
        commitOnSave: boolean;
        committing: boolean;
        canCommit: boolean;
        commit: () => Promise<boolean>;
        saveButtonEl?: HTMLElement;
    }

    let {isReadonly, validateNow, markedCount, scheduler, isFreshlyValid, requestClose, commitOnSave, committing, canCommit, commit, saveButtonEl = $bindable()}: Props = $props();
</script>

<div class="flex items-center justify-between gap-2 px-5 py-3 border-t border-lf-subtle shrink-0 text-xs">
    <div class="flex items-center gap-2 flex-wrap">
        {#if !isReadonly}
            <Button label={$t('transactions.validate.now')} display="auto" hideWordBelow="sm" variant="ghost-strong" size="sm" onclick={validateNow} data-testid="tx-form-validate-now">
                {#snippet leading()}⚡{/snippet}
            </Button>
        {/if}
        {#if markedCount > 0}
            <span class="text-[11px] text-lf-danger" data-testid="tx-form-check-summary" data-check-count={markedCount}>{$t('transactions.validate.checkSummary', {values: {n: markedCount}})}</span>
        {:else if scheduler.state.isValidating || scheduler.state.isPending}
            <span class="text-[11px] text-lf-muted">{$t('transactions.validate.validating')}</span>
        {:else if isFreshlyValid}
            <span class="text-lf-success text-xs flex items-center gap-1" data-testid="tx-form-valid-inline">
                <Check size={14} />
                {$t('transactions.validate.ok')}
            </span>
        {/if}
    </div>
    <div class="flex items-center gap-2">
        <Button label={isReadonly ? $t('common.close') || 'Close' : $t('common.cancel')} icon={X} display="auto" hideWordBelow="sm" onclick={requestClose} data-testid="tx-form-cancel" />
        {#if !isReadonly}
            <!-- D2 (85 BTN-4): while saving, the spinner takes the icon's place and «Saving…» the word, so the button never
                 goes blank; below `sm` the icon (or the spinner) stays alone. -->
            <Button
                label={commitOnSave ? $t('common.save') : $t('common.apply')}
                icon={commitOnSave ? Save : Check}
                display="auto"
                hideWordBelow="sm"
                variant="primary"
                busy={committing}
                busyLabel={$t('common.saving')}
                disabled={!canCommit}
                onclick={commit}
                bind:element={saveButtonEl}
                data-testid="tx-form-save"
            />
        {/if}
    </div>
</div>
