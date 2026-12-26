<!--
    The dialog of a BRIM upload: one broker per report, chosen one by one or for all at once. The page keeps the selection,
    uploads it and decides what closing does.
-->
<script lang="ts">
    import {t} from '$lib/i18n';
    import Button from '$lib/components/ui/button/Button.svelte';
    import CloseButton from '$lib/components/ui/button/CloseButton.svelte';
    import InfoBanner from '$lib/components/ui/feedback/InfoBanner.svelte';
    import StorageLimitRefusal from '$lib/components/ui/feedback/StorageLimitRefusal.svelte';
    import ModalBase from '$lib/components/ui/modals/ModalBase.svelte';
    import {BrokerSearchSelect} from '$lib/components/ui/select';
    import {uiLocaleStore} from '$lib/stores/app/uiLocale';
    import type {BrokerInfo} from '$lib/stores/reference/brokerStore';
    import type {StorageLimitNumbers} from '$lib/utils/files/storageLimit';
    import {formatBytes} from '$lib/utils/files/upload';
    import {FileSpreadsheet, Pencil} from 'lucide-svelte';
    import {allReportsAssigned, type BrokerAssignments} from './brimAssignments';

    interface Props {
        open: boolean;
        /** The reports selected for upload. */
        files: File[];
        brokers: BrokerInfo[];
        /** Brokers where the user is VIEWER: greyed out. */
        viewerBrokerIds: Set<number>;
        assignments: BrokerAssignments;
        /** The space limit's refusal of this upload, if any. */
        refusal: StorageLimitNumbers | null;
        /** Why the upload failed, when it is not the space limit. */
        error: string | null;
        /** The upload is on its way, or the list is being read after it: nothing here changes the selection or closes. */
        busy: boolean;
        /** The ✕, the backdrop and Escape. */
        onRequestClose: () => void;
        /** The «Cancel» button. */
        onCancel: () => void;
        onConfirm: () => void;
        onRename: (index: number, file: File) => void;
        onCreateBroker: () => void;
    }

    let {open, files, brokers, viewerBrokerIds, assignments = $bindable(), refusal, error, busy, onRequestClose, onCancel, onConfirm, onRename, onCreateBroker}: Props = $props();

    const canConfirm = $derived(allReportsAssigned(files.length, assignments));

    function assignAllBroker(brokerId: number | null) {
        files.forEach((_, index) => {
            assignments.set(index, brokerId);
        });
        assignments = new Map(assignments); // Trigger reactivity
    }

    function assignFileBroker(fileIndex: number, brokerId: number | null) {
        assignments.set(fileIndex, brokerId);
        assignments = new Map(assignments); // Trigger reactivity
    }
</script>

<ModalBase contentClass="upload-modal" maxWidth="600px" testId="brim-assign-modal" {onRequestClose} {open} zIndex={50}>
    <div class="modal-header">
        <h3>{$t('uploads.assignBrokers') || 'Assign Brokers'}</h3>
        <CloseButton onclick={onRequestClose} disabled={busy} />
    </div>

    <div class="modal-body upload-modal-body">
        {#if refusal}
            <StorageLimitRefusal numbers={refusal} />
        {/if}
        <InfoBanner variant="error" message={error} class="mb-4" />
        <!-- Assign All section -->
        <div class="assign-all-section" data-testid="brim-assign-all">
            <span class="assign-all-label">{$t('uploads.assignAll') || 'Assign all to'}:</span>
            <BrokerSearchSelect
                {brokers}
                disabled={busy}
                disabledIds={viewerBrokerIds}
                dropdownPosition="bottom"
                onchange={(brokerId) => {
                    if (brokerId != null) {
                        assignAllBroker(brokerId);
                    }
                }}
                placeholder={$t('uploads.chooseBroker') || '-- Choose broker --'}
                value={null}
                createLabel={$t('common.createNew')}
                onCreateNew={onCreateBroker}
            />
        </div>

        <!-- File list with individual broker selection -->
        <div class="files-list">
            <p class="files-count">
                {files.length}
                {files.length === 1 ? $t('uploads.file') || 'file' : $t('uploads.files') || 'files'}
                {$t('common.selected') || 'selected'}
            </p>

            {#each files as file, index}
                <div class="file-row">
                    <div class="file-info">
                        <FileSpreadsheet size={18} class="file-icon" />
                        <span class="file-name" title={file.name}>{file.name}</span>
                        <Button label={$t('uploads.rename')} icon={Pencil} display="icon" variant="ghost" size="xs" dense disabled={busy} onclick={() => onRename(index, file)} />
                        <span class="file-size">({formatBytes(file.size, $t, $uiLocaleStore)})</span>
                    </div>
                    <BrokerSearchSelect
                        {brokers}
                        value={assignments.get(index) ?? null}
                        disabled={busy}
                        placeholder={$t('uploads.selectBroker') || '-- Select --'}
                        disabledIds={viewerBrokerIds}
                        onchange={(brokerId) => assignFileBroker(index, brokerId)}
                        createLabel={$t('common.createNew')}
                        onCreateNew={onCreateBroker}
                    />
                </div>
            {/each}
        </div>
    </div>

    <div class="modal-footer">
        <Button label={$t('common.cancel')} disabled={busy} onclick={onCancel} />
        <Button label={`${$t('uploads.upload')} (${files.length})`} variant="primary" disabled={!canConfirm} {busy} busyLabel={$t('common.uploading')} onclick={onConfirm} data-testid="brim-upload-confirm" />
    </div>
</ModalBase>

<style>
    /* Backdrop/content are handled by ModalBase. */

    .modal-header {
        display: flex;
        justify-content: space-between;
        align-items: center;
        padding: 1rem 1.25rem;
        border-bottom: 1px solid var(--lf-border-subtle);
    }

    .modal-header h3 {
        margin: 0;
        font-size: 1.125rem;
        font-weight: 600;
        color: var(--lf-text-primary);
    }

    .modal-body {
        padding: 1.25rem;
    }

    .modal-body p {
        margin: 0;
        color: var(--lf-text-secondary);
    }

    .modal-footer {
        display: flex;
        justify-content: flex-end;
        gap: 0.75rem;
        padding: 1rem 1.25rem;
        border-top: 1px solid var(--lf-border-subtle);
    }

    /* The class is applied via ModalBase contentClass */
    :global(.upload-modal) {
        width: 95%;
        max-height: 80vh;
        min-height: 350px;
        display: flex;
        flex-direction: column;
    }

    .upload-modal-body {
        overflow-y: auto;
        max-height: 60vh;
        min-height: 220px;
    }

    .assign-all-section {
        display: flex;
        align-items: center;
        gap: 0.75rem;
        padding: 0.75rem;
        background: var(--lf-surface-panel);
        border-radius: 0.5rem;
        margin-bottom: 1rem;
    }

    .assign-all-label {
        font-weight: 500;
        color: var(--lf-text-secondary);
        white-space: nowrap;
        flex: 1;
    }

    /* BrokerSelect in assign-all-section should match file-row width */
    .assign-all-section :global(.broker-select) {
        min-width: 180px;
        flex-shrink: 0;
    }

    .files-list {
        display: flex;
        flex-direction: column;
        gap: 0.5rem;
    }

    .files-count {
        font-size: 0.875rem;
        color: var(--lf-text-muted);
        margin: 0 0 0.5rem 0;
    }

    .file-row {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 1rem;
        padding: 0.625rem 0.75rem;
        background: var(--lf-surface-card);
        border: 1px solid var(--lf-border-subtle);
        border-radius: 0.5rem;
        position: relative;
    }

    .file-info {
        display: flex;
        align-items: center;
        gap: 0.5rem;
        min-width: 0;
        flex: 1;
    }

    .file-info :global(svg) {
        flex-shrink: 0;
        color: var(--lf-text-muted);
    }

    .file-row .file-name {
        font-size: 0.875rem;
        color: var(--lf-text-secondary);
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
        flex: 1;
        min-width: 0;
    }

    .file-size {
        font-size: 0.75rem;
        color: var(--lf-text-muted);
        flex-shrink: 0;
    }

    @media (max-width: 480px) {
        .file-row {
            flex-direction: column;
            align-items: stretch;
            gap: 0.5rem;
        }

        .assign-all-section {
            flex-direction: column;
            align-items: stretch;
        }
    }
</style>
