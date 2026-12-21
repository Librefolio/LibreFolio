<!--
  TxFormHeader — the title bar of the transaction form (1.5, FS-E7, moved out of `TransactionFormModal` unchanged): the
  title (the pair's sign, the mode, the ids), «Edit» from the view, and the ✕.
-->
<script lang="ts">
    import {Pencil} from 'lucide-svelte';
    import {_ as t} from '$lib/i18n';
    import Button from '$lib/components/ui/button/Button.svelte';
    import CloseButton from '$lib/components/ui/button/CloseButton.svelte';
    import type {PairFormLayout} from '$lib/features/transactions/transactionTypeStore';
    import type {TXReadItem} from '../types';

    interface Props {
        pairLayout: PairFormLayout | null;
        mode: 'create' | 'edit' | 'view';
        dualTitle: string;
        mainRow: TXReadItem | null;
        isReadonly: boolean;
        onSwitchToEdit?: () => void;
        canEdit: boolean;
        requestClose: () => void;
    }

    let {pairLayout, mode, dualTitle, mainRow, isReadonly, onSwitchToEdit, canEdit, requestClose}: Props = $props();
</script>

<div class="flex items-center justify-between gap-2 p-5 pb-4 border-b border-lf-subtle shrink-0">
    <h2 class="min-w-0 break-words text-lg font-semibold text-lf-primary" data-testid="tx-form-title">
        {#if pairLayout}
            {#if pairLayout === 'fx'}💱{:else if pairLayout === 'transfer_asset'}📦{:else}🏦{/if}
            {#if mode === 'edit'}
                ✎ {dualTitle}
                {#if mainRow?.id != null && mainRow?.related_transaction_id != null && mainRow.related_transaction_id > 0}
                    #{mainRow.id} ↔ #{mainRow.related_transaction_id}
                {:else if mainRow?.id != null}
                    #{mainRow.id}
                {:else}
                    {$t('transactions.form.newPair')}
                {/if}
            {:else if mode === 'view'}
                👁 {dualTitle}
                {#if mainRow?.id != null && mainRow?.related_transaction_id != null && mainRow.related_transaction_id > 0}
                    #{mainRow.id} ↔ #{mainRow.related_transaction_id}
                {:else if mainRow?.id != null}
                    #{mainRow.id}
                {/if}
            {:else}{dualTitle}{/if}
        {:else if mode === 'create'}
            ➕ {$t('transactions.form.titleCreate')}
        {:else if mode === 'edit'}
            ✎ {$t('transactions.form.titleEdit')} #{mainRow?.id}
        {:else}
            👁 {$t('transactions.form.titleView')} #{mainRow?.id}
        {/if}
    </h2>
    <div class="flex shrink-0 items-center gap-1">
        {#if isReadonly && onSwitchToEdit && canEdit}
            <Button label={$t('transactions.form.titleEdit') || 'Edit'} icon={Pencil} display="icon" variant="ghost" onclick={onSwitchToEdit} data-testid="tx-form-switch-edit" />
        {/if}
        <CloseButton onclick={requestClose} data-testid="tx-form-close" />
    </div>
</div>
