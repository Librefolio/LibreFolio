<!--
  The questions the Bulk editor asks before it acts: the three gates of «Save all», «Merge all» of the banner, closing
  with unsaved changes and restoring a row marked for deletion. The editor owns the state: the dialogs close and mark
  through the bound props.
-->
<script lang="ts">
    import ConfirmModal from '$lib/components/ui/modals/ConfirmModal.svelte';
    import type {PreFloorEntry} from '$lib/features/transactions/preFloorDate';
    import {_ as t} from '$lib/i18n';
    import PromoteAllModal, {type PromoteAllStrategy} from './PromoteAllModal.svelte';
    import type {PendingOp} from './txBulkTypes';

    interface Props {
        confirmWarningsOpen: boolean;
        confirmPreFloorOpen: boolean;
        confirmSuggestionsOpen: boolean;
        suggestPickerSeen: boolean;
        promoteBannerSeen: boolean;
        promoteAllOpen: boolean;
        confirmCloseOpen: boolean;
        confirmEditDeleteOpen: boolean;
        confirmEditDeleteRow: PendingOp | null;
        todoWarningRowCountAll: number;
        todoWarningItems: string[];
        requestCommitPastWarnings: () => void;
        preFloorEntries: PreFloorEntry[];
        commit: () => Promise<void>;
        unseenSuggestionCount: number;
        requestCommitPastSuggestions: () => void;
        reviewSuggestions: () => void;
        mergeAllPairs: readonly unknown[];
        mergeAllSuggestions: (strategy: PromoteAllStrategy) => void;
        confirmDiscardAndClose: () => void;
        confirmRestoreAndEdit: () => void;
    }

    let {
        confirmWarningsOpen = $bindable(),
        confirmPreFloorOpen = $bindable(),
        confirmSuggestionsOpen = $bindable(),
        suggestPickerSeen = $bindable(),
        promoteBannerSeen = $bindable(),
        promoteAllOpen = $bindable(),
        confirmCloseOpen = $bindable(),
        confirmEditDeleteOpen = $bindable(),
        confirmEditDeleteRow = $bindable(),
        todoWarningRowCountAll,
        todoWarningItems,
        requestCommitPastWarnings,
        preFloorEntries,
        commit,
        unseenSuggestionCount,
        requestCommitPastSuggestions,
        reviewSuggestions,
        mergeAllPairs,
        mergeAllSuggestions,
        confirmDiscardAndClose,
        confirmRestoreAndEdit,
    }: Props = $props();
</script>

<!-- Save-gate: force the user to review auto-derived "fields to verify" (warning todos)
     before committing. Non-destructive — "Save anyway" proceeds, "Review" returns to the grid. -->
<ConfirmModal
    open={confirmWarningsOpen}
    title={$t('importWizard.todoWarningConfirmTitle')}
    message={$t('importWizard.todoWarningConfirmMessage', {values: {n: todoWarningRowCountAll}})}
    items={todoWarningItems}
    itemsLabel={$t('importWizard.todoWarningConfirmItemsLabel', {values: {n: todoWarningItems.length}})}
    confirmText={$t('importWizard.todoWarningConfirmProceed')}
    cancelText={$t('importWizard.todoWarningConfirmReview')}
    warning
    onConfirm={() => {
        confirmWarningsOpen = false;
        requestCommitPastWarnings();
    }}
    onCancel={() => (confirmWarningsOpen = false)}
    zIndex={70}
/>

<!-- Save gate: rows dated before 1900 (D-P4). One question for all of them; «Review» returns to the grid. -->
<ConfirmModal
    open={confirmPreFloorOpen}
    title={$t('transactions.bulk.preFloorDate.confirmTitle')}
    message={$t('transactions.bulk.preFloorDate.confirmMessage', {values: {n: preFloorEntries.length}})}
    items={preFloorEntries.map((entry) => $t('transactions.bulk.preFloorDate.row', {values: {row: entry.rowNumber, date: entry.date}}))}
    confirmText={$t('transactions.bulk.preFloorDate.confirmProceed')}
    cancelText={$t('importWizard.todoWarningConfirmReview')}
    warning
    onConfirm={() => {
        confirmPreFloorOpen = false;
        void commit();
    }}
    onCancel={() => (confirmPreFloorOpen = false)}
    zIndex={70}
/>

<!-- Save gate: merge suggestions nobody looked at (the lightbulb never opened, the banner never
     touched). «Save anyway» goes on to the fields to verify; the other answer shows them. -->
<ConfirmModal
    open={confirmSuggestionsOpen}
    title={$t('transactions.bulk.unseenSuggestionsTitle')}
    message={$t('transactions.bulk.unseenSuggestionsMessage', {values: {n: unseenSuggestionCount}})}
    confirmText={$t('importWizard.todoWarningConfirmProceed')}
    cancelText={$t('transactions.bulk.unseenSuggestionsReview')}
    warning
    testId="tx-bulk-unseen-suggestions"
    onConfirm={() => {
        confirmSuggestionsOpen = false;
        suggestPickerSeen = true;
        promoteBannerSeen = true;
        requestCommitPastSuggestions();
    }}
    onCancel={reviewSuggestions}
    zIndex={70}
/>

<!-- «Merge all» of the banner: one answer for every suggested pair. -->
<PromoteAllModal open={promoteAllOpen} count={mergeAllPairs.length} onConfirm={mergeAllSuggestions} onCancel={() => (promoteAllOpen = false)} />

<!-- Bugfix-3 §C11: confirm dialog when closing with unsaved changes. -->
<ConfirmModal
    open={confirmCloseOpen}
    title={$t('common.discardChanges') || 'Discard changes?'}
    message={$t('common.discardChangesMessage')}
    confirmText={$t('common.discard') || $t('common.confirm')}
    cancelText={$t('common.cancel')}
    warning
    onConfirm={confirmDiscardAndClose}
    onCancel={() => (confirmCloseOpen = false)}
    zIndex={70}
/>

<!-- B23 Step 4: confirm restore-and-edit on a row marked for deletion. -->
<ConfirmModal
    open={confirmEditDeleteOpen}
    title={$t('transactions.bulk.confirmEditDelete') || 'Transaction marked for deletion'}
    message={$t('transactions.bulk.confirmEditDeleteMessage') || 'This transaction is marked for deletion. Do you want to restore it and edit it instead?'}
    confirmText={$t('transactions.bulk.restoreAndEdit') || 'Restore & Edit'}
    cancelText={$t('common.cancel')}
    warning
    onConfirm={confirmRestoreAndEdit}
    onCancel={() => {
        confirmEditDeleteOpen = false;
        confirmEditDeleteRow = null;
    }}
    zIndex={70}
/>
