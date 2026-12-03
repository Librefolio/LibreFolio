<!--
  BrokerImportFilesModal - Modal for managing BRIM files of a broker, or of several (66 TL-13b)

  Features:
  - One broker (a broker's page): its BRIM files in a DataTable, the upload (auto-assigned to the broker), the deletes,
    the link to the Files page with the broker filter — the head and the footer drive one `BrokerImportFilesSection`
  - Several brokers (the Dashboard's «Uploaded reports», `brokers`): one section per broker, each with its own head
    (title, link, columns, Refresh, Upload)
  - Confirmation when closing with pending uploads, in any section
-->
<script lang="ts">
    import {_} from '$lib/i18n';
    import {ExternalLink, FileUp, RefreshCw} from 'lucide-svelte';
    import Button from '$lib/components/ui/button/Button.svelte';
    import CloseButton from '$lib/components/ui/button/CloseButton.svelte';
    import ConfirmModal from '$lib/components/ui/modals/ConfirmModal.svelte';
    import ModalBase from '$lib/components/ui/modals/ModalBase.svelte';
    import ColumnVisibilityToggle from '$lib/components/table/ColumnVisibilityToggle.svelte';
    import BrokerImportFilesSection from './BrokerImportFilesSection.svelte';

    interface Props {
        /** Whether the modal is open */
        open: boolean;
        /** Broker ID to show files for (one broker) */
        brokerId?: number;
        /** Broker name for display (one broker) */
        brokerName?: string;
        /** 66 TL-13b: several brokers, one section each, in this order (the Dashboard's filter). */
        brokers?: {id: number; name: string}[];
        /** Called when modal is closed */
        onClose: () => void;
    }

    let {open, brokerId, brokerName = '', brokers, onClose}: Props = $props();

    /** The brokers shown: `brokers`, or the one of `brokerId`. */
    let shown = $derived(brokers && brokers.length > 0 ? brokers : brokerId != null ? [{id: brokerId, name: brokerName}] : []);
    let multi = $derived(shown.length > 1);

    // One broker: the head and the footer drive its section.
    let single = $state<BrokerImportFilesSection | undefined>(undefined);
    let loading = $state(true);
    let uploading = $state(false);
    let showUploader = $state(false);

    /** The files waiting for upload, per broker. */
    let pendingByBroker = $state<Record<number, globalThis.File[]>>({});
    let sections = $state<Record<number, BrokerImportFilesSection | undefined>>({});
    let pendingFiles = $derived(shown.flatMap((broker) => pendingByBroker[broker.id] ?? []));
    let showCloseConfirm = $state(false);

    function tryClose() {
        if (pendingFiles.length > 0) {
            showCloseConfirm = true;
        } else {
            onClose();
        }
    }

    function confirmClose() {
        showCloseConfirm = false;
        for (const broker of shown) (multi ? sections[broker.id] : single)?.discardPending();
        onClose();
    }

    function cancelClose() {
        showCloseConfirm = false;
    }
</script>

<ModalBase maxWidth="900px" onRequestClose={tryClose} {open} testId="import-files-modal" zIndex={50}>
    <!-- Header with title and link -->
    <div class="modal-header flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
        <div class="modal-header-row">
            <div class="flex items-center gap-2 min-w-0">
                <FileUp class="text-lf-link shrink-0" size={20} />
                <h2 class="text-lg font-semibold text-lf-primary truncate">
                    {#if multi}{$_('brokers.importFiles')}{:else}{$_('brokers.importFiles')} - {shown[0]?.name ?? ''}{/if}
                </h2>
            </div>
            <span class="shrink-0 sm:hidden">
                <CloseButton onclick={tryClose} />
            </span>
        </div>
        <div class="modal-header-toolbar">
            {#if !multi && shown[0]}
                <a class="manage-link" href="/files?tab=brim&broker={shown[0].id}">
                    <ExternalLink size={14} />
                    {$_('brokers.manageFiles')}
                </a>
                <ColumnVisibilityToggle tableRef={single?.getTableRef()} />
            {/if}
            <span class="hidden shrink-0 sm:inline-flex">
                <CloseButton onclick={tryClose} />
            </span>
        </div>
    </div>

    {#if multi}
        <div class="modal-body-multi">
            {#each shown as broker (broker.id)}
                <BrokerImportFilesSection bind:this={sections[broker.id]} active={open} brokerId={broker.id} brokerName={broker.name} bind:pendingFiles={() => pendingByBroker[broker.id] ?? [], (files) => (pendingByBroker[broker.id] = files)} />
            {/each}
        </div>
    {:else if shown[0]}
        <BrokerImportFilesSection bind:this={single} active={open} brokerId={shown[0].id} brokerName={shown[0].name} embedded bind:loading bind:uploading bind:showUploader bind:pendingFiles={() => pendingByBroker[shown[0].id] ?? [], (files) => (pendingByBroker[shown[0].id] = files)} />
    {/if}

    <!-- Footer with actions (one broker; several have theirs in each section's head) -->
    {#if !multi}
        <div class="modal-footer">
            <div class="footer-actions">
                <Button label={$_('common.refresh')} icon={RefreshCw} variant="ghost" busy={loading} onclick={() => single?.loadFiles()} />
                <Button label={showUploader ? $_('common.close') : $_('uploads.upload')} icon={FileUp} variant={showUploader ? 'secondary' : 'primary'} disabled={uploading} onclick={() => (showUploader = !showUploader)} data-testid="import-files-upload-toggle" />
            </div>
        </div>
    {/if}
</ModalBase>

<!-- Close Confirmation Modal (warning style, not danger) -->
<ConfirmModal
    confirmText={$_('common.discard')}
    danger={false}
    items={pendingFiles.map((f) => f.name)}
    itemsLabel={$_('uploads.filesToUpload')}
    message={$_('uploads.pendingUploadsMessage')}
    onCancel={cancelClose}
    onConfirm={confirmClose}
    open={showCloseConfirm}
    title={$_('uploads.pendingUploads')}
/>

<style>
    /* Backdrop and modal-content styles handled by ModalBase */

    .modal-header {
        padding: 1rem 1.5rem;
        border-bottom: 1px solid var(--lf-border-subtle);
        flex-shrink: 0;
    }

    .modal-header-row {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 0.75rem;
        min-width: 0;
    }

    .modal-header-toolbar {
        display: flex;
        align-items: center;
        justify-content: flex-end;
        gap: 0.5rem;
        flex-wrap: wrap;
    }

    .modal-body-multi {
        flex: 1;
        overflow-y: auto;
        min-height: 0; /* Required for flex child to scroll properly */
    }

    .modal-footer {
        display: flex;
        justify-content: flex-end;
        padding: 0.75rem 1.5rem;
        border-top: 1px solid var(--lf-border-subtle);
        background-color: var(--lf-surface-panel);
        flex-shrink: 0;
    }

    .footer-actions {
        display: flex;
        align-items: center;
        gap: 0.5rem;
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
