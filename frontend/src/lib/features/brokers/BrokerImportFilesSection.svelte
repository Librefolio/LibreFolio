<!--
  BrokerImportFilesSection — the import files (BRIM) of one broker: the list, the upload, the preview, the deletes. Split
  out of `BrokerImportFilesModal` (lot 66 TL-13b), which shows one of them (a broker's page) or one per broker (the
  Dashboard's «Uploaded reports»).

  - `embedded`: the modal's own header and footer drive it (one broker): the section draws only its body, and the modal
    reads `loading`, `uploading`, `showUploader` and calls `loadFiles()`, `getTableRef()`.
  - otherwise (several brokers) the section draws its own head: the broker's title, the link to its files, the columns,
    Refresh and Upload (`import-files-upload-toggle-<brokerId>`), as the modal's head and footer do for one.
  - The files waiting for upload are the section's (`pendingFiles`): the modal asks before closing while any section
    holds some, and `discardPending()` drops them.
  - The root publishes its load (`data-busy`, `aria-busy`): `false` once the list of its broker is in.
-->
<script lang="ts">
    import {_} from '$lib/i18n';
    import {axiosInstance, zodiosApi} from '$lib/api';
    import {trySave} from '$lib/utils/trySave';
    import {generateUUID} from '$lib/utils/core/uuid';
    import {toasts} from '$lib/stores/app/toastStore.svelte';
    import {notify} from '$lib/stores/app/notify.svelte';
    import {ExternalLink, FileUp, RefreshCw, Trash2} from 'lucide-svelte';
    import {fade} from 'svelte/transition';
    import Button from '$lib/components/ui/button/Button.svelte';
    import InfoBanner from '$lib/components/ui/feedback/InfoBanner.svelte';
    import StorageLimitRefusal from '$lib/components/ui/feedback/StorageLimitRefusal.svelte';
    import {storageLimitNumbersOfError, type StorageLimitNumbers} from '$lib/utils/files/storageLimit';
    import FilesTable from '$lib/features/files/FilesTable.svelte';
    import FilePreviewModal from '$lib/features/files/FilePreviewModal.svelte';
    import FileUploader from '$lib/components/ui/media/FileUploader.svelte';
    import {FileEditModal} from '$lib/components/ui/media';
    import ConfirmModal from '$lib/components/ui/modals/ConfirmModal.svelte';
    import ColumnVisibilityToggle from '$lib/components/table/ColumnVisibilityToggle.svelte';
    import type {BulkAction} from '$lib/components/table/types';
    import type {BrimFile, FileData, FilePreviewResponse} from '$lib/types';
    import {fetchFilePreview} from '$lib/utils/files/filePreview';
    import {resolveParseFailureMessage} from '$lib/features/transactions/import/parseFailure';

    interface Props {
        /** Whether the window that holds the section is open: it loads on opening and resets. */
        active: boolean;
        brokerId: number;
        brokerName: string;
        /** One broker: the modal's head and footer drive the section, which draws only its body. */
        embedded?: boolean;
        loading?: boolean;
        uploading?: boolean;
        showUploader?: boolean;
        /** The files chosen and not uploaded yet: the modal asks before closing while any section holds some. */
        pendingFiles?: globalThis.File[];
    }

    let {active, brokerId, brokerName, embedded = false, loading = $bindable(true), uploading = $bindable(false), showUploader = $bindable(false), pendingFiles = $bindable([])}: Props = $props();

    // State
    let files: BrimFile[] = $state([]);
    let error: string | null = $state(null);
    /** C9-1: the space limit refused a report: said here, with what to do, in place of the error line. */
    let refusal = $state<StorageLimitNumbers | null>(null);

    // #R6-7 (Batch 4.d-part3) — Bulk delete confirmation gating.
    let confirmBulkDeleteOpen = $state(false);
    let pendingBulkDeleteIds: string[] = $state([]);

    // File edit (rename) state
    let editingFile: File | null = $state(null);
    let editingFileIndex: number = $state(-1);
    let showFileEdit = $state(false);

    // FilesTable ref + selection tracking
    let filesTableRef: FilesTable | undefined = $state(undefined);

    // BRIM preview modal state
    let showPreviewModal = $state(false);
    let previewLoading = $state(false);
    let previewError: string | null = $state(null);
    let previewData: FilePreviewResponse | null = $state(null);
    let previewFileId: string | null = $state(null);
    let previewRequestToken = 0;

    // Load files when the window opens or brokerId changes
    $effect(() => {
        if (active && brokerId) {
            loadFiles();
            // Reset state when opening
            showUploader = false;
            pendingFiles = [];
            error = null;
        } else if (!active) {
            closePreviewModal();
        }
    });

    export function getTableRef() {
        return filesTableRef?.getTableRef();
    }

    /** Drop the files chosen and not uploaded (the user discarded them on closing). */
    export function discardPending() {
        pendingFiles = [];
        showUploader = false;
    }

    export async function loadFiles() {
        loading = true;
        error = null;
        try {
            const response = await zodiosApi.list_files_api_v1_brokers_import_files_get({
                queries: {broker_ids: [brokerId]},
            });
            files = response as BrimFile[];
        } catch {
            error = $_('brokers.loadFailed');
        } finally {
            loading = false;
        }
    }

    function handleFileChange(event: CustomEvent<{files: globalThis.File[]}>) {
        pendingFiles = event.detail.files;
    }

    async function handleUpload(event: CustomEvent<{files: globalThis.File[]}>) {
        const uploadFiles = event.detail.files;
        if (!uploadFiles.length) return;

        uploading = true;
        error = null;
        refusal = null;

        // I-bis #22 (Batch 4.d-part2) — break-at-first-error preserves the
        // existing UX (user sees the offending file name, can remove it and
        // retry). ``toast: false`` because the error is rendered inline in
        // the banner above the file list.
        // Files uploaded together form one report set: they share a batch id.
        const batchId = generateUUID();
        for (const file of uploadFiles) {
            const formData = new FormData();
            formData.append('file', file);
            formData.append('broker_id', String(brokerId));
            formData.append('batch_id', batchId);
            const result = await trySave(
                // Use axios directly - Zodios doesn't handle FormData correctly
                () => axiosInstance.post(`/api/v1/brokers/import/upload`, formData),
                {
                    toast: false,
                    fallback: $_('uploads.uploadFailed'),
                    prefix: file.name,
                    onError: (failure) => {
                        refusal = storageLimitNumbersOfError(failure);
                    },
                },
            );
            if (result.status === 'error') {
                if (refusal === null) error = result.message;
                uploading = false;
                return;
            }
        }

        showUploader = false;
        pendingFiles = [];
        await loadFiles();
        uploading = false;
        // #R6-6 (Batch 4.d-part3) — success toast for batch uploads (aligned
        // with the evolved app-wide save pattern). Errors remain inline in the
        // banner (persistent, dismissible).
        toasts.success($_('uploads.uploadBatchSucceeded', {values: {n: uploadFiles.length}}));
    }

    async function handleDelete(fileId: string) {
        // I-bis #22 (Batch 4.d-part2) — unified error path.
        const result = await trySave(
            () =>
                zodiosApi.delete_file_api_v1_brokers_import_files__file_id__delete(undefined, {
                    params: {file_id: fileId},
                }),
            {toast: false, fallback: $_('uploads.deleteFailed')},
        );
        if (result.status === 'error') {
            error = result.message;
            return;
        }
        await loadFiles();
        // #R6-6 (Batch 4.d-part3) — success toast for single-file delete.
        toasts.success($_('uploads.deleteSucceeded'));
    }

    async function handleDeleteMultiple(fileIds: string[]) {
        // W-B37: the files the user may not delete stay, with the Files page's notice (can_delete, decision 36).
        const blocked = new Set(files.filter((file) => (file as {can_delete?: boolean}).can_delete === false).map((file) => file.file_id));
        const deletable = fileIds.filter((fileId) => !blocked.has(fileId));
        const kept = fileIds.length - deletable.length;
        if (kept > 0) {
            notify({name: 'file.delete.skipped', detail: {count: kept, isBrim: true}, toast: {variant: 'warning', message: $_('uploads.deleteSkipped')}});
        }
        if (deletable.length === 0) return;
        // I-bis #22 (Batch 4.d-part2) — collect-all error policy: continue
        // the loop even after a failure, reload the list on completion, and
        // report a summary count. More informative than break-at-first when
        // the user selected multiple files.
        let failedCount = 0;
        let lastMessage = '';
        for (const fileId of deletable) {
            const result = await trySave(
                () =>
                    zodiosApi.delete_file_api_v1_brokers_import_files__file_id__delete(undefined, {
                        params: {file_id: fileId},
                    }),
                {toast: false, fallback: $_('uploads.deleteFailed')},
            );
            if (result.status === 'error') {
                failedCount++;
                lastMessage = result.message;
            }
        }
        await loadFiles();
        if (failedCount > 0) {
            // Prefer the summary key when more than one failed; for a single
            // failure in a multi-selection the concrete message is clearer.
            error = failedCount === 1 ? lastMessage : $_('uploads.deleteFailedSome', {values: {n: failedCount}});
        } else {
            // #R6-6 (Batch 4.d-part3) — success toast for bulk delete.
            toasts.success($_('uploads.deleteBatchSucceeded', {values: {n: deletable.length}}));
        }
    }

    // File rename handlers
    function handleEditFile(event: CustomEvent<{file: File; index: number}>) {
        editingFile = event.detail.file;
        editingFileIndex = event.detail.index;
        showFileEdit = true;
    }

    function handleFileEditComplete(event: CustomEvent<{url: string | null; file: File}>) {
        const {file: renamedFile} = event.detail;
        // Replace file in pending list with renamed version
        if (editingFileIndex >= 0 && editingFileIndex < pendingFiles.length) {
            pendingFiles[editingFileIndex] = renamedFile;
            pendingFiles = [...pendingFiles]; // Trigger reactivity
        }
        showFileEdit = false;
        editingFile = null;
    }

    // #R6-7 (Batch 4.d-part3) — Bulk delete confirmation gating.
    // Centralised entry point used by both the table's «Delete» (77 SEL-D: the selection panel) and the
    // FilesTable internal ``onDeleteMultiple`` callback, so a single
    // destructive ConfirmModal protects every bulk-delete path.
    /** The table's selection panel (77 SEL-D): «Delete» on the selected files the user may delete, as on the Files page. */
    const fileSelectionActions: BulkAction<FileData>[] = [
        {
            id: 'delete',
            icon: Trash2,
            label: () => $_('common.delete'),
            variant: 'danger',
            appliesTo: (file) => (file as {can_delete?: boolean}).can_delete !== false,
            onClick: (rows) => requestBulkDelete(rows.map((file) => (file as BrimFile).file_id)),
        },
    ];

    function requestBulkDelete(ids: string[]) {
        if (ids.length === 0) return;
        pendingBulkDeleteIds = [...ids];
        confirmBulkDeleteOpen = true;
    }

    async function confirmBulkDelete() {
        const ids = pendingBulkDeleteIds;
        confirmBulkDeleteOpen = false;
        pendingBulkDeleteIds = [];
        await handleDeleteMultiple(ids);
        filesTableRef?.clearSelection();
    }

    function cancelBulkDelete() {
        confirmBulkDeleteOpen = false;
        pendingBulkDeleteIds = [];
    }

    async function openPreview(file: BrimFile) {
        previewFileId = file.file_id;
        showPreviewModal = true;
        previewData = null;
        previewError = null;
        await loadPreview();
    }

    async function loadPreview(sheetName?: string) {
        if (!previewFileId) return;

        const token = ++previewRequestToken;
        previewLoading = true;
        previewError = null;

        try {
            const response = await fetchFilePreview({source: 'brim', fileId: previewFileId}, sheetName);
            if (token === previewRequestToken) {
                previewData = response;
            }
        } catch (error) {
            if (token === previewRequestToken) {
                previewData = null;
                previewError = resolveParseFailureMessage(error, $_, 'Preview failed');
            }
        } finally {
            if (token === previewRequestToken) {
                previewLoading = false;
            }
        }
    }

    async function handlePreviewSheetChange(sheetName: string) {
        if (!sheetName) return;
        await loadPreview(sheetName);
    }

    function closePreviewModal() {
        previewRequestToken += 1;
        showPreviewModal = false;
        previewLoading = false;
        previewError = null;
        previewData = null;
        previewFileId = null;
    }
</script>

<section class={embedded ? 'contents' : 'section'} data-testid={embedded ? undefined : `import-files-section-${brokerId}`} data-broker-id={brokerId} data-busy={loading ? 'true' : 'false'} aria-busy={loading}>
    {#if !embedded}
        <!-- Several brokers: the section's own head, what the modal's head and footer are for one broker. -->
        <div class="section-head">
            <h3 class="min-w-0 truncate text-base font-semibold text-lf-primary">{$_('brokers.importFiles')} - {brokerName}</h3>
            <div class="section-toolbar">
                <a class="manage-link" href="/files?tab=brim&broker={brokerId}">
                    <ExternalLink size={14} />
                    {$_('brokers.manageFiles')}
                </a>
                <ColumnVisibilityToggle tableRef={filesTableRef?.getTableRef()} />
                <Button variant="ghost" size="sm" display="auto" hideWordBelow="sm" icon={RefreshCw} busy={loading} disabled={loading} label={$_('common.refresh')} onclick={loadFiles} />
                <Button variant={showUploader ? 'secondary' : 'primary'} size="sm" icon={FileUp} disabled={uploading} label={showUploader ? $_('common.close') : $_('uploads.upload')} onclick={() => (showUploader = !showUploader)} data-testid={`import-files-upload-toggle-${brokerId}`} />
            </div>
        </div>
    {/if}

    <!-- Upload Area (collapsible) -->
    {#if showUploader && !uploading}
        <div class="upload-area" transition:fade={{duration: 150}}>
            <FileUploader on:upload={handleUpload} on:change={handleFileChange} on:editFile={handleEditFile} on:error={(e) => (error = e.detail.message)} multiple={true} accept=".csv,.xlsx,.xls" />
        </div>
    {:else if uploading}
        <div class="upload-area" transition:fade={{duration: 150}}>
            <div class="flex items-center justify-center gap-2 py-8 text-lf-muted">
                <RefreshCw size={20} class="animate-spin" />
                <span>{$_('common.uploading')}...</span>
            </div>
        </div>
    {/if}

    <!-- Error Message -->
    {#if refusal}
        <StorageLimitRefusal numbers={refusal} />
    {/if}
    <InfoBanner dismissible message={error} ondismiss={() => (error = '')} variant="error" />

    <!-- Content -->
    <div class={embedded ? 'modal-body' : 'section-body'}>
        {#if loading && files.length === 0}
            <div class="loading-state">
                <RefreshCw size={32} class="animate-spin text-lf-muted" />
                <p class="text-lf-muted mt-2">{$_('common.loading')}</p>
            </div>
        {:else if files.length === 0}
            <div class="empty-state">
                <FileUp size={48} class="text-lf-muted" />
                <p class="text-lf-muted mt-2">{$_('brokers.noImportFiles')}</p>
                <p class="text-lf-muted text-sm mt-1">{$_('brokers.uploadHint')}</p>
            </div>
        {:else}
            <FilesTable bind:this={filesTableRef} {files} type="brim" onDelete={handleDelete} onDeleteMultiple={requestBulkDelete} onPreview={(file) => openPreview(file as BrimFile)} showBrokerColumn={false} selectionActions={fileSelectionActions} />
        {/if}
    </div>
</section>

<FilePreviewModal open={showPreviewModal} preview={previewData} loading={previewLoading} error={previewError} onRequestClose={closePreviewModal} onSheetChange={handlePreviewSheetChange} zIndex={60} />

<!-- File Rename Modal (for BRIM files) -->
{#if editingFile}
    <FileEditModal
        file={editingFile}
        open={showFileEdit}
        uploadOnComplete={false}
        on:complete={handleFileEditComplete}
        on:cancel={() => {
            showFileEdit = false;
            editingFile = null;
        }}
    />
{/if}

<!-- #R6-7 (Batch 4.d-part3) — Bulk delete destructive confirm. -->
<ConfirmModal confirmText={$_('common.delete')} danger={true} message={$_('uploads.confirmBulkDelete.message', {values: {n: pendingBulkDeleteIds.length}})} onCancel={cancelBulkDelete} onConfirm={confirmBulkDelete} open={confirmBulkDeleteOpen} title={$_('uploads.confirmBulkDelete.title')} />

<style>
    .section {
        border-bottom: 1px solid var(--lf-border-subtle);
    }

    .section:last-child {
        border-bottom: none;
    }

    .section-head {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        justify-content: space-between;
        gap: 0.5rem;
        padding: 0.75rem 1.5rem;
        background-color: var(--lf-surface-panel);
        border-bottom: 1px solid var(--lf-border-subtle);
    }

    .section-toolbar {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        justify-content: flex-end;
        gap: 0.5rem;
    }

    .section-body {
        padding: 1rem 1.5rem;
    }

    .upload-area {
        padding: 1rem 1.5rem;
        border-bottom: 1px solid var(--lf-border-subtle);
        background-color: var(--lf-surface-panel);
        flex-shrink: 0;
        max-height: 250px;
        overflow-y: auto;
    }

    .modal-body {
        flex: 1;
        overflow-y: auto;
        padding: 1rem 1.5rem;
        min-height: 0; /* Required for flex child to scroll properly */
    }

    .loading-state,
    .empty-state {
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        padding: 3rem;
        text-align: center;
    }

    .manage-link {
        display: inline-flex;
        align-items: center;
        gap: 0.375rem;
        font-size: 0.875rem;
        color: var(--lf-link);
        text-decoration: none;
        transition: all 0.15s;
    }

    .manage-link:hover {
        text-decoration: underline;
    }
</style>
