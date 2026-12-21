<!--
  The windows of the Assets list's actions: bulk edit, the single and bulk delete confirmations, the confirmation of a
  card's or row's sync, the sync of several assets, the asset create/edit window and the merge. Their state and what each
  answer does are `assetListActions`; this only draws them.
-->
<script lang="ts">
    import {_ as t} from '$lib/i18n';
    import AssetModal from '$lib/features/assets/AssetModal.svelte';
    import AssetMergeModal from '$lib/features/assets/AssetMergeModal.svelte';
    import AssetSyncModal from '$lib/features/assets/AssetSyncModal.svelte';
    import AssetBulkEditModal from '$lib/features/assets/bulk/AssetBulkEditModal.svelte';
    import ConfirmModal from '$lib/components/ui/modals/ConfirmModal.svelte';
    import type {createAssetListActions} from '$lib/features/assets/list/assetListActions.svelte';

    interface Props {
        actions: ReturnType<typeof createAssetListActions>;
        /** The period the sync window offers: its first day is «min» under «All». */
        dateStart: string;
        dateEnd: string;
    }

    let {actions, dateStart, dateEnd}: Props = $props();
</script>

<AssetBulkEditModal open={actions.bulkEditOpen} assets={actions.bulkEditAssets} onclose={actions.closeBulkEdit} onsaved={actions.handleBulkEditSaved} />

<!-- Delete Asset Confirm Dialog (single) -->
<ConfirmModal
    confirmText={$t('common.delete')}
    danger={true}
    description={$t('assets.delete.confirmWarning')}
    message={$t('assets.delete.confirmQuestion', {values: {name: actions.deletingAsset?.display_name ?? ''}})}
    onCancel={actions.cancelDeleteAsset}
    onConfirm={actions.confirmDeleteAsset}
    open={actions.deleteDialogOpen}
    results={actions.singleDeleteResults}
    testId="asset-delete-confirm"
    title={$t('common.confirmDelete')}
/>

<!-- Bulk Delete Confirm Dialog -->
<ConfirmModal
    confirmText={$t('common.delete')}
    danger={true}
    items={actions.deletingAssets.map((a) => a.display_name)}
    itemsLabel={$t('assets.delete.itemsLabel', {values: {count: actions.deletingAssets.length}})}
    message={$t('assets.delete.bulkConfirmMessage', {values: {n: actions.deletingAssets.length}})}
    onCancel={actions.closeBulkDeleteDialog}
    onConfirm={actions.confirmBulkDeleteAssets}
    open={actions.bulkDeleteDialogOpen}
    results={actions.bulkDeleteResults}
    testId="asset-bulk-delete-confirm"
    title={$t('common.confirmDelete')}
/>

<!-- Card / row Sync: asks first when the range holds stored prices (X-R61) -->
<ConfirmModal
    confirmText={$t('common.sync')}
    description={actions.syncConfirm && actions.syncConfirm.manual > 0 ? $t('assets.sync.confirmManual', {values: {manual: actions.syncConfirm.manual}}) : undefined}
    message={actions.syncConfirm ? $t('assets.sync.confirmMessage', {values: {stored: actions.syncConfirm.stored}}) : ''}
    onCancel={actions.cancelSyncAsset}
    onConfirm={actions.confirmSyncAsset}
    open={actions.syncConfirm !== null}
    testId="asset-sync-confirm"
    title={$t('assets.sync.confirmTitle', {values: {name: actions.syncConfirm?.asset?.display_name ?? ''}})}
    warning={true}
/>

<!-- Asset Sync Modal -->
<AssetSyncModal
    assets={actions.syncModalAssets}
    profileAssets={actions.syncModalProfileAssets}
    bind:open={actions.syncModalOpen}
    {dateEnd}
    {dateStart}
    onclose={() => {
        actions.syncModalOpen = false;
    }}
    onsynced={actions.handleSynced}
/>

<!-- Asset Create/Edit Modal -->
<AssetModal
    bind:open={actions.assetModalOpen}
    tourPreview={actions.assetTourPreview}
    editMode={actions.assetModalEditMode}
    editData={actions.assetModalEditData}
    linkCreatedAsset
    oncreated={actions.handleAssetCreated}
    onsynced={actions.handleCreatedAssetSynced}
    onupdated={actions.handleAssetUpdated}
    onclose={actions.closeAssetModal}
/>

<!-- Asset Merge Modal (P3 · WS-E) -->
<AssetMergeModal bind:open={actions.mergeModalOpen} sourceAsset={actions.mergingAsset ? {id: actions.mergingAsset.id, display_name: actions.mergingAsset.display_name} : null} onmerged={actions.handleMerged} onclose={actions.closeMergeModal} />
