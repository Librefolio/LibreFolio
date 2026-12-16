<!--
  TxFormLinkDialogs — the windows of the form's links (project 66): «Unlink a saved transaction?» (TL-12, DLG-5), the
  change of type that takes a new row out of its role (TL-15, DLG-4) and the picker of charges or of a parent (F4).
  `TransactionFormModal` owns every value and every decision.
-->
<script lang="ts">
    import {Unlink} from 'lucide-svelte';
    import ConfirmModal from '$lib/components/ui/modals/ConfirmModal.svelte';
    import {_ as t} from '$lib/i18n';
    import {getBrokerInfo} from '$lib/stores/reference/brokerStore';
    import TransactionPickerModal from '../bulk/TransactionPickerModal.svelte';
    import TxChangeBlock from '../links/TxChangeBlock.svelte';
    import TxGroupTree from '../links/TxGroupTree.svelte';
    import type {GroupRow} from '../links/txGroupRows';
    import type {TXReadItem} from '../types';
    import type {PendingChange, PendingRoleBreak, RoleBreakView, SavedLinksView} from './txFormTypes';

    interface Props {
        /** The form's z-index: its windows sit above it. */
        zIndex: number;
        pendingChange: PendingChange | null;
        savedLinksView: SavedLinksView | null;
        onConfirmChange: () => void;
        onCancelChange: () => void;
        pendingRoleBreak: PendingRoleBreak | null;
        roleBreakView: RoleBreakView | null;
        onConfirmRoleBreak: () => void;
        onCancelRoleBreak: () => void;
        onDeleteRoleBreak: () => void;
        /** This row's name in the Bulk; `null` for a row that has none. */
        selfRowRef: string | null;
        pickerMode: 'charges' | 'parent' | null;
        pickerRows: TXReadItem[];
        brokerId: number;
        /** The asset as the picker's filter label names it; read when the label is drawn. */
        assetLabel: () => string;
        onPicked: (rows: TXReadItem[]) => void;
        onPickerClose: () => void;
    }

    let {zIndex, pendingChange, savedLinksView, onConfirmChange, onCancelChange, pendingRoleBreak, roleBreakView, onConfirmRoleBreak, onCancelRoleBreak, onDeleteRoleBreak, selfRowRef, pickerMode, pickerRows, brokerId, assetLabel, onPicked, onPickerClose}: Props = $props();
</script>

<!-- «The group» of the two link windows (DLG-4, DLG-5): the tree, and a line when a saved parent's charges were not read. -->
{#snippet linkGroup(rows: GroupRow[], loadFailed: boolean)}
    <div class="flex flex-col gap-1.5" data-testid="tx-link-group">
        <div class="text-xs font-semibold text-lf-muted uppercase tracking-wide">{$t('transactions.links.group')}</div>
        <TxGroupTree {rows} />
        {#if loadFailed}
            <p class="text-xs text-lf-warning" data-testid="tx-link-load-failed">{$t('transactions.links.loadFailed')}</p>
        {/if}
    </div>
{/snippet}

<!-- 66 TL-12, DLG-5: a change of broker or asset that would unlink transactions already saved. «The change», one sentence,
     «The group» (what stays behind `data-affected`), «After» (who leaves, who follows), and the way to keep them together. -->
<ConfirmModal
    open={pendingChange !== null}
    title={$t('transactions.form.savedLinks.title', {values: {n: pendingChange ? pendingChange.chargeKeys.length + pendingChange.siblings.length + (pendingChange.parent ? 1 : 0) : 0}})}
    message={$t('transactions.form.savedLinks.keep')}
    confirmText={$t('transactions.form.charges.unlink')}
    confirmIcon={Unlink}
    cancelText={$t('common.cancel')}
    warning
    onConfirm={onConfirmChange}
    onCancel={onCancelChange}
    zIndex={zIndex + 10}
    testId="tx-form-unlink-saved"
    headerData={{'data-shape': savedLinksView?.shape}}
>
    {#snippet lead()}
        {#if pendingChange}
            <TxChangeBlock change={pendingChange.change} rowRef={selfRowRef ?? undefined} />
        {/if}
    {/snippet}
    {#snippet details()}
        {#if savedLinksView}
            <div class="mt-3 flex flex-col gap-3 text-sm">
                {@render linkGroup(savedLinksView.rows, savedLinksView.loadFailed)}
                <div class="flex flex-col gap-1.5">
                    <div class="text-xs font-semibold text-lf-muted uppercase tracking-wide">{$t('common.after')}</div>
                    <ul class="flex flex-col gap-1 leading-normal text-lf-secondary" data-testid="tx-link-after">
                        <li data-testid="tx-link-after-unlink">
                            <b class="font-medium text-lf-primary">{$t('transactions.form.charges.unlink')}</b>:
                            {#if savedLinksView.selfLeaves}
                                <span data-testid="tx-link-after-selfLeaves">{savedLinksView.selfLeaves}</span>
                            {:else}
                                <span data-testid="tx-link-after-leave">{savedLinksView.leave}</span>
                                {#if savedLinksView.follow}
                                    <span data-testid="tx-link-after-follow">{savedLinksView.follow}</span>
                                {/if}
                            {/if}
                        </li>
                    </ul>
                </div>
                <p class="leading-normal text-lf-muted" data-testid="tx-form-unlink-saved-way-out">{$t('transactions.form.savedLinks.wayOut')}</p>
            </div>
        {/if}
    {/snippet}
</ConfirmModal>

<!-- 66 TL-15, DLG-4: a change of type (or an asset) that takes this new row out of its role in a link. «The change», the
     sentence, «The group» (the other end of the link `data-affected`), «After» one line per button, and why «Delete…» is
     missing when it is. -->
<ConfirmModal
    open={pendingRoleBreak !== null}
    title={$t('transactions.form.roleBreak.title')}
    message={roleBreakView?.message ?? ''}
    confirmText={$t('transactions.form.charges.unlink')}
    confirmIcon={Unlink}
    cancelText={$t('common.cancel')}
    warning
    onConfirm={onConfirmRoleBreak}
    onCancel={onCancelRoleBreak}
    extraAction={pendingRoleBreak?.deleteLabel ? {label: pendingRoleBreak.deleteLabel, onclick: onDeleteRoleBreak, testId: 'tx-form-role-break-delete'} : undefined}
    zIndex={zIndex + 10}
    testId="tx-form-role-break"
    headerData={{'data-case': pendingRoleBreak?.found.case, 'data-reason': pendingRoleBreak?.reason}}
>
    {#snippet lead()}
        {#if pendingRoleBreak}
            <TxChangeBlock change={pendingRoleBreak.change} rowRef={selfRowRef ?? undefined} />
        {/if}
    {/snippet}
    {#snippet details()}
        {#if roleBreakView}
            <div class="mt-3 flex flex-col gap-3 text-sm">
                {@render linkGroup(roleBreakView.rows, roleBreakView.loadFailed)}
                <div class="flex flex-col gap-1.5">
                    <div class="text-xs font-semibold text-lf-muted uppercase tracking-wide">{$t('common.after')}</div>
                    <ul class="flex flex-col gap-1 leading-normal text-lf-secondary" data-testid="tx-link-after">
                        {#each roleBreakView.after as line (line.action)}
                            <li data-testid="tx-link-after-{line.action}"><b class="font-medium text-lf-primary">{line.label}</b>: {line.text}</li>
                        {/each}
                    </ul>
                </div>
                {#if roleBreakView.why}
                    <p class="leading-normal text-lf-muted" data-testid="tx-link-why">{roleBreakView.why}</p>
                {/if}
            </div>
        {/if}
    {/snippet}
</ConfirmModal>

<!-- F4: the picker of the charges of this parent, or of the parent of this charge -->
<TransactionPickerModal
    open={pickerMode !== null}
    excludeIds={new Set()}
    rows={pickerRows}
    title={pickerMode === 'parent' ? $t('transactions.picker.parentTitle') : $t('transactions.picker.chargesTitle')}
    filterLabel={pickerMode === 'parent'
        ? {short: $t('transactions.picker.parentFilterShort'), long: $t('transactions.picker.parentFilterLong', {values: {broker: getBrokerInfo(brokerId)?.name ?? `#${brokerId}`, asset: assetLabel()}})}
        : {short: $t('transactions.picker.chargesFilterShort'), long: $t('transactions.picker.chargesFilterLong', {values: {broker: getBrokerInfo(brokerId)?.name ?? `#${brokerId}`, asset: assetLabel()}})}}
    addLabel={(n) => (pickerMode === 'parent' ? $t('transactions.picker.link') : $t('transactions.picker.linkN', {values: {n}}))}
    maxSelect={pickerMode === 'parent' ? 1 : undefined}
    zIndex={zIndex + 10}
    onAdd={onPicked}
    onClose={onPickerClose}
/>
