<!--
  The two confirmations of a DataTable: a bulk action on its rows, a row action on its row. The table asks with
  `askBulk` / `askRow`; the action runs only on «confirm».
-->
<script generics="T" lang="ts">
    import {t} from '$lib/i18n';
    import ConfirmModal from '$lib/components/ui/modals/ConfirmModal.svelte';
    import type {BulkAction, RowAction} from './types';

    interface Props {
        getRowId: (row: T) => string;
        getRowDisplayName?: (row: T) => string;
        /** A bulk action was confirmed and run: the table drops its selection. */
        onBulkDone: () => void;
    }

    let {getRowId, getRowDisplayName, onBulkDone}: Props = $props();

    // Delete confirmation modal
    let showDeleteModal = $state(false);
    let pendingBulkAction = $state<BulkAction<T> | null>(null);
    /** The rows the pending bulk action acts on: its own part of the selection (77 SEL-A), listed and counted by the confirm. */
    let pendingBulkRows = $state<T[]>([]);

    // Row action confirmation modal
    let showRowActionModal = $state(false);
    let pendingRowAction = $state<{action: RowAction<T>; row: T} | null>(null);

    export function askBulk(action: BulkAction<T>, rows: T[]) {
        pendingBulkAction = action;
        pendingBulkRows = rows;
        showDeleteModal = true;
    }

    export function askRow(action: RowAction<T>, row: T) {
        pendingRowAction = {action, row};
        showRowActionModal = true;
    }

    function confirmBulkAction() {
        if (pendingBulkAction) {
            pendingBulkAction.onClick(pendingBulkRows);
            onBulkDone();
        }
        showDeleteModal = false;
        pendingBulkAction = null;
        pendingBulkRows = [];
    }

    function cancelBulkAction() {
        showDeleteModal = false;
        pendingBulkAction = null;
        pendingBulkRows = [];
    }

    function confirmRowAction() {
        if (pendingRowAction) {
            pendingRowAction.action.onClick(pendingRowAction.row);
        }
        showRowActionModal = false;
        pendingRowAction = null;
    }

    function cancelRowAction() {
        showRowActionModal = false;
        pendingRowAction = null;
    }

    const rowName = (row: T) => (getRowDisplayName ? getRowDisplayName(row) : String(getRowId(row)));
</script>

<!-- Confirm modal for bulk actions -->
<ConfirmModal
    danger={pendingBulkAction?.variant === 'danger'}
    items={pendingBulkRows.map(rowName)}
    itemsLabel={`${pendingBulkRows.length} ${$t('table.items', {values: {count: pendingBulkRows.length}})}`}
    message={pendingBulkAction?.confirmMessage
        ? typeof pendingBulkAction.confirmMessage === 'function'
            ? pendingBulkAction.confirmMessage(pendingBulkRows.length)
            : pendingBulkAction.confirmMessage
        : `${$t('table.confirmBulkAction')} ${pendingBulkRows.length} ${$t('table.items', {values: {count: pendingBulkRows.length}})}?`}
    confirmText={pendingBulkAction?.confirmText ? (typeof pendingBulkAction.confirmText === 'function' ? pendingBulkAction.confirmText() : pendingBulkAction.confirmText) : undefined}
    onCancel={cancelBulkAction}
    onConfirm={confirmBulkAction}
    open={showDeleteModal}
    title={$t('common.confirm')}
/>

<!-- Confirm modal for single row actions -->
<ConfirmModal
    danger={pendingRowAction?.action.variant === 'danger'}
    items={pendingRowAction ? [rowName(pendingRowAction.row)] : []}
    message={pendingRowAction?.action.confirmMessage ? (typeof pendingRowAction.action.confirmMessage === 'function' ? pendingRowAction.action.confirmMessage(pendingRowAction.row) : pendingRowAction.action.confirmMessage) : $t('common.confirmDelete')}
    onCancel={cancelRowAction}
    onConfirm={confirmRowAction}
    open={showRowActionModal}
    title={$t('common.confirm')}
/>
