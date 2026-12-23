<!--
  AssetPickerModal - Modal for selecting an image asset

  Three modes:
  1. URL - Enter a URL directly
  2. Existing - Browse existing uploaded files (grid/table): the common ones and the user's own personal ones. A personal
     file picked here becomes common, with a notice: the picked image is shown to other users (decision 36)
  3. Upload - Upload a new file (opens ImageEditModal for images)

  Returns the selected URL or uploaded file URL.

  The standard buttons (85 BTN-2b): the ✕ is `CloseButton`; «Existing» and «URL» are tabs (`role="tab"` in a
  `tablist`, as `TabBar` draws them, without arrow keys either), with `use:pressable` for the standard press (85 BTN-2d;
  their word is always in view, so they never need to show a name); «Upload» is an action beside them (it opens the file dialog, it is never selected), a `Button`; the grid/list
  toggles are `pressed` buttons; the confirm is `busy` while a personal file is made common.
-->
<script lang="ts">
    import {untrack} from 'svelte';
    import {get} from 'svelte/store';
    import {_} from '$lib/i18n';
    import {zodiosApi} from '$lib/api';
    import {logLocalError} from '$lib/api/apiErrorConsole';
    import {currentUser} from '$lib/stores/app/auth';
    import {notify} from '$lib/stores/app/notify.svelte';
    import {setUploadScope} from '$lib/utils/files/upload';
    import {imagePreviewUrl, isImageMime} from '$lib/utils/files/filePreview';
    import {originalIconUrl} from '$lib/utils/icons/servedIcon';
    import {File as FileIcon, FolderOpen, Image as ImageIcon, LayoutGrid, Link, List, Search, Upload, X} from 'lucide-svelte';
    import LazyImage from './LazyImage.svelte';
    import FileGrid from '$lib/features/files/FileGrid.svelte';
    import ModalBase from '$lib/components/ui/modals/ModalBase.svelte';
    import Button from '$lib/components/ui/button/Button.svelte';
    import CloseButton from '$lib/components/ui/button/CloseButton.svelte';
    import {pressable} from '$lib/components/ui/button/pressable.svelte';
    import type {ColumnDef} from '$lib/components/table';
    import {DataTable} from '$lib/components/table';
    import type {UploadedFile} from '$lib/types';

    interface Props {
        open?: boolean;
        zIndex?: number;
        title?: string;
        /** Filter to only show images in the existing tab */
        filterImages?: boolean;
        /** Pre-populate URL input with existing value */
        initialUrl?: string;
        /** Show circular preview overlay (for avatars/icons) */
        circularPreview?: boolean;
        /** A URL was chosen; an empty string removes the image. */
        onselect?: (detail: {url: string}) => void;
        oncancel?: () => void;
        /** A new file was picked; the parent opens the editor. */
        onupload?: (detail: {file: File}) => void;
    }

    let {open = false, zIndex = 50, title = '', filterImages = true, initialUrl = '', circularPreview = false, onselect, oncancel, onupload}: Props = $props();

    type TabType = 'url' | 'existing' | 'upload';

    // State
    let activeTab = $state<TabType>('existing');
    let urlInput = $state('');

    // PV-I4: `initialUrl` is the address the instance serves the icon at; the box shows the one the user wrote. While the
    // box still holds it, the preview and the confirm keep the value received, so opening a form asks no other site and
    // confirming it unchanged changes nothing. A typed address goes to the browser as it is, before it is saved.
    const originalUrl = $derived(originalIconUrl(initialUrl));
    const unchanged = $derived(!!initialUrl && urlInput.trim() === originalUrl.trim());
    const chosenUrl = $derived(unchanged ? initialUrl : urlInput);

    // Existing files state
    let existingFiles = $state.raw<UploadedFile[]>([]);
    let loadingFiles = $state(false);
    let selectedFile = $state.raw<UploadedFile | null>(null);
    let existingViewMode = $state<'grid' | 'list'>('grid');
    let searchQuery = $state('');

    // Upload state
    let uploadInput = $state<HTMLInputElement>();
    let lastTabBeforeUpload: TabType = 'existing';

    // Computed
    const filteredFiles = $derived(searchQuery ? existingFiles.filter((f) => f.original_name.toLowerCase().includes(searchQuery.toLowerCase())) : existingFiles);

    const modalTitle = $derived(title || $_('uploads.selectAsset'));

    // Validate URL - accept absolute URLs, relative paths, and any non-empty trimmed input
    const urlValid = $derived.by(() => {
        const trimmed = urlInput.trim();
        if (trimmed.length === 0) return false;
        if (trimmed.startsWith('/') || trimmed.startsWith('http://') || trimmed.startsWith('https://')) return true;
        try {
            new URL(trimmed);
            return true;
        } catch {
            // Accept any non-empty string as a potential path/URL
            return trimmed.length > 0;
        }
    });

    // Load files when tab is 'existing' and modal is open: once per opening. An empty list must not load again
    // and again.
    let existingLoaded = $state(false);

    // Reset on open. Declared before the load below, which reads what this sets.
    $effect.pre(() => {
        if (open) {
            selectedFile = null;
            searchQuery = '';
            existingLoaded = false;
            // Set URL input and tab based on initialUrl: an existing URL goes to the URL tab, else to the existing files
            urlInput = originalIconUrl(initialUrl || '');
            activeTab = initialUrl ? 'url' : 'existing';
        }
    });

    $effect.pre(() => {
        if (open && activeTab === 'existing' && !existingLoaded) {
            existingLoaded = true;
            untrack(loadExistingFiles);
        }
    });

    async function loadExistingFiles() {
        loadingFiles = true;
        try {
            const data = await zodiosApi.list_files_api_v1_uploads_get();
            let files = (data.items || []) as UploadedFile[];
            // Common files and the user's own: an admin is listed every file, but picks only what others see already or his own
            const userId = get(currentUser)?.id;
            files = files.filter((f) => f.scope === 'common' || f.uploaded_by_user_id === userId);
            // Filter to images if required
            if (filterImages) {
                files = files.filter((f) => isImageMime(f.mime_type));
            }
            existingFiles = files;
        } catch (e) {
            logLocalError('Failed to load files:', e);
        } finally {
            loadingFiles = false;
        }
    }

    function selectExistingFile(file: UploadedFile) {
        selectedFile = file;
    }

    /** True while a personal file picked here is being made common */
    let confirming = $state(false);

    async function confirmSelection() {
        if (activeTab === 'url') {
            if (urlValid) {
                onselect?.({url: chosenUrl});
                close();
            } else if (!urlInput && initialUrl) {
                // User cleared the URL → dispatch empty to remove image
                onselect?.({url: ''});
                close();
            }
        } else if (activeTab === 'existing' && selectedFile) {
            const picked = selectedFile;
            if (picked.scope === 'personal') {
                // The picked image is shown to other users (an icon, a logo, a photo): it becomes common first
                if (confirming) return;
                confirming = true;
                try {
                    await setUploadScope(picked.id, 'common');
                } catch {
                    notify({name: 'file.scope.change.failed', detail: {fileId: picked.id, scope: 'common'}, toast: {variant: 'error', message: $_('uploads.scope.changeFailed')}});
                    return;
                } finally {
                    confirming = false;
                }
                notify({name: 'file.scope.shared-on-pick', detail: {fileId: picked.id}, toast: {variant: 'info', message: $_('uploads.scope.sharedOnPick', {values: {name: picked.original_name}})}});
            }
            onselect?.({url: picked.url});
            close();
        }
    }

    function handleUploadClick() {
        uploadInput?.click();
    }

    async function handleFileSelected(event: Event) {
        const input = event.target as HTMLInputElement;
        if (!input.files || input.files.length === 0) return;

        const file = input.files[0];
        input.value = ''; // Reset input

        // Remember which tab was active before upload
        lastTabBeforeUpload = activeTab;

        // Hand the file to the parent, which opens ImageEditModal
        // Do NOT report it through onselect with '__upload__' - that contaminates the URL
        // Do NOT close the picker - parent will hide it temporarily
        onupload?.({file});
    }

    function close() {
        open = false;
        oncancel?.();
    }

    // DataTable columns for list view
    const listColumns: ColumnDef<UploadedFile>[] = [
        {
            id: 'filename',
            header: () => $_('uploads.fileName'),
            cell: (row) => {
                if (isImageMime(row.mime_type)) {
                    return {
                        type: 'image' as const,
                        src: imagePreviewUrl(row, '48x48'),
                        alt: row.original_name,
                        text: row.original_name,
                        fallbackIcon: ImageIcon,
                        size: 32,
                    };
                }
                return {
                    type: 'icon-text' as const,
                    icon: FileIcon,
                    text: row.original_name,
                };
            },
            type: 'text',
            width: 250,
            getValue: (row) => row.original_name,
        },
        {
            id: 'size',
            header: () => $_('uploads.fileSize'),
            cell: (row) => ({type: 'size' as const, bytes: row.size_bytes}),
            type: 'size',
            width: 90,
            getValue: (row) => row.size_bytes,
        },
        {
            id: 'type',
            header: () => $_('common.type'),
            cell: (row) => row.mime_type || '-',
            type: 'text',
            width: 120,
            getValue: (row) => row.mime_type || '',
        },
    ];

    function handleRowClick(row: UploadedFile) {
        selectedFile = row;
    }

    function handleRowDoubleClick(row: UploadedFile) {
        selectedFile = row;
        void confirmSelection();
    }
</script>

<ModalBase maxWidth="600px" onRequestClose={close} {open} {zIndex}>
    <div aria-modal="true" class="picker-modal-inner" data-testid="asset-picker-modal" role="dialog" tabindex="-1">
        <!-- Header -->
        <div class="picker-header">
            <h2 class="picker-title">{modalTitle}</h2>
            <CloseButton onclick={close} data-testid="asset-picker-close" />
        </div>

        <!-- Tabs -->
        <div class="picker-tabs">
            <div class="picker-tablist" role="tablist" aria-label={modalTitle}>
                <button
                    class="tab-btn"
                    class:active={activeTab === 'existing'}
                    role="tab"
                    aria-selected={activeTab === 'existing'}
                    data-testid="asset-picker-existing-tab"
                    use:pressable={{label: $_('uploads.existingFiles'), wordVisible: () => true}}
                    onclick={() => (activeTab = 'existing')}
                    type="button"
                >
                    <FolderOpen size={14} />
                    {$_('uploads.existingFiles')}
                </button>
                <button class="tab-btn" class:active={activeTab === 'url'} role="tab" aria-selected={activeTab === 'url'} data-testid="asset-picker-url-tab" use:pressable={{label: $_('uploads.fromUrl'), wordVisible: () => true}} onclick={() => (activeTab = 'url')} type="button">
                    <Link size={14} />
                    {$_('uploads.fromUrl')}
                </button>
            </div>
            <div class="picker-tabs-action">
                <Button label={$_('uploads.upload')} icon={Upload} variant="ghost" size="sm" onclick={handleUploadClick} data-testid="asset-picker-upload-tab" />
            </div>
            <input accept="image/*" bind:this={uploadInput} class="hidden-input" onchange={handleFileSelected} type="file" />
        </div>

        <!-- Body -->
        <div class="picker-body">
            {#if activeTab === 'url'}
                <!-- URL Input -->
                <div class="url-section">
                    <label class="url-label" for="asset-url-input">{$_('uploads.imageUrl')}</label>
                    <div style="display:flex; gap:0.5rem; align-items:center;">
                        <input type="url" id="asset-url-input" data-testid="asset-picker-url-input" class="url-input" style="flex:1;" bind:value={urlInput} placeholder="https://example.com/image.png" />
                        {#if urlInput}
                            <Button
                                label={$_('common.clear')}
                                icon={X}
                                display="icon"
                                variant="secondary"
                                onclick={() => {
                                    urlInput = '';
                                }}
                                data-testid="asset-picker-url-clear"
                            />
                        {/if}
                    </div>
                    <p class="url-hint">{$_('uploads.urlHint')}</p>
                    {#if urlInput && urlValid}
                        <div class="url-preview" class:circular={circularPreview}>
                            <div class="url-preview-img-wrapper">
                                <LazyImage src={chosenUrl} alt={$_('common.preview')} placeholder="generic" width="100%" height="auto" referrerpolicy="no-referrer" />
                                {#if circularPreview}
                                    <div class="url-preview-circle-overlay"></div>
                                {/if}
                            </div>
                        </div>
                    {/if}
                </div>
            {:else if activeTab === 'existing'}
                <!-- Existing files browser -->
                <div class="existing-section">
                    <!-- Toolbar: search + view toggle -->
                    <div class="existing-toolbar">
                        <div class="search-box">
                            <Search size={14} />
                            <input type="text" class="search-input" bind:value={searchQuery} placeholder={$_('common.search')} data-testid="asset-picker-search" />
                            {#if searchQuery}
                                <Button label={$_('common.clear')} icon={X} display="icon" variant="ghost" size="xs" dense onclick={() => (searchQuery = '')} data-testid="asset-picker-search-clear" />
                            {/if}
                        </div>
                        <div class="view-toggle">
                            <Button label={$_('sharedResource.viewGrid')} icon={LayoutGrid} display="icon" size="sm" dense pressed={existingViewMode === 'grid'} onclick={() => (existingViewMode = 'grid')} data-testid="asset-picker-view-grid" />
                            <Button label={$_('sharedResource.viewTable')} icon={List} display="icon" size="sm" dense pressed={existingViewMode === 'list'} onclick={() => (existingViewMode = 'list')} data-testid="asset-picker-view-list" />
                        </div>
                    </div>

                    <!-- File browser -->
                    {#if loadingFiles}
                        <div class="empty-state">{$_('common.loading')}</div>
                    {:else if filteredFiles.length === 0}
                        <div class="empty-state">
                            {searchQuery ? $_('common.noResults') : $_('uploads.noFiles')}
                        </div>
                    {:else if existingViewMode === 'grid'}
                        <FileGrid files={filteredFiles} mode="select" cardSize="compact" showSearch={false} showActions={false} selectedFileId={selectedFile?.id || null} previewSize="120x120" onselect={(e) => selectExistingFile(e.file)} ondblselect={() => confirmSelection()} />
                    {:else}
                        <!-- List/table view using DataTable -->
                        <div class="list-table-wrapper">
                            <DataTable
                                data={filteredFiles}
                                columns={listColumns}
                                getRowId={(row) => row.id}
                                storageKey="asset-picker-list"
                                enableSelection={true}
                                selectionMode="single"
                                selectedRowId={selectedFile?.id || null}
                                onRowClick={handleRowClick}
                                onRowDoubleClick={handleRowDoubleClick}
                                enableActions={false}
                                enableSorting={true}
                                enableColumnFilters={false}
                                enableColumnResize={false}
                                enablePagination={false}
                                enableColumnVisibility={false}
                                emptyMessage={searchQuery ? $_('common.noResults') : $_('uploads.noFiles')}
                                isLoading={loadingFiles}
                            />
                        </div>
                    {/if}
                </div>
            {/if}
        </div>

        <!-- Footer -->
        <div class="picker-footer">
            <Button label={$_('common.cancel')} variant="secondary" onclick={close} data-testid="asset-picker-cancel" />
            <Button label={$_('uploads.useSelected')} variant="primary" disabled={(activeTab === 'url' && !urlValid && !(initialUrl && !urlInput)) || (activeTab === 'existing' && !selectedFile)} busy={confirming} onclick={confirmSelection} data-testid="asset-picker-confirm" />
        </div>
    </div>
</ModalBase>

<style>
    /* Backdrop handled by ModalBase */
    .picker-modal-inner {
        display: flex;
        flex-direction: column;
        max-height: 80vh;
        overflow: hidden;
    }

    /* Header */
    .picker-header {
        display: flex;
        align-items: center;
        justify-content: space-between;
        padding: 0.75rem 1rem;
        border-bottom: 1px solid var(--lf-border-subtle);
    }

    .picker-title {
        font-size: 1rem;
        font-weight: 600;
        margin: 0;
        color: var(--lf-text-primary);
    }

    /* Tabs */
    .picker-tabs {
        display: flex;
        align-items: center;
        gap: 0;
        border-bottom: 1px solid var(--lf-border-subtle);
        padding: 0 0.5rem;
    }

    .picker-tablist {
        display: flex;
        align-self: stretch;
    }

    /* The upload action sits beside the tabs; it is never a selected tab */
    .picker-tabs-action {
        display: flex;
        align-items: center;
    }

    .tab-btn {
        display: flex;
        align-items: center;
        gap: 0.375rem;
        padding: 0.5rem 0.75rem;
        font-size: 0.8125rem;
        font-weight: 500;
        border: none;
        border-bottom: 2px solid transparent;
        background: transparent;
        color: var(--lf-text-muted);
        cursor: pointer;
        transition: all 0.15s;
    }

    .tab-btn:hover {
        color: var(--lf-text-primary);
    }

    .tab-btn.active {
        color: var(--lf-link);
        border-bottom-color: var(--lf-focus);
    }

    .hidden-input {
        display: none;
    }

    /* Body */
    .picker-body {
        flex: 1;
        overflow-y: auto;
        padding: 0.75rem;
        min-height: 300px;
    }

    /* URL tab */
    .url-section {
        display: flex;
        flex-direction: column;
        gap: 0.5rem;
    }

    .url-label {
        font-size: 0.75rem;
        font-weight: 500;
        color: var(--lf-text-muted);
    }

    .url-input {
        padding: 0.5rem 0.75rem;
        border: 1px solid var(--lf-border-input);
        border-radius: 0.375rem;
        font-size: 0.8125rem;
        outline: none;
        background: var(--lf-surface-field);
        color: var(--lf-text-primary);
    }

    .url-input::placeholder {
        color: var(--lf-text-placeholder);
    }

    .url-input:focus {
        border-color: var(--lf-focus);
    }

    .url-preview {
        border: 1px solid var(--lf-border-subtle);
        border-radius: 0.5rem;
        overflow: hidden;
        max-height: 250px;
        display: flex;
        align-items: center;
        justify-content: center;
        background: var(--lf-surface-panel);
    }

    .url-preview-img-wrapper {
        position: relative;
        width: 100%;
        max-height: 250px;
        display: flex;
        align-items: center;
        justify-content: center;
        overflow: hidden;
    }

    /* Force the LazyImage container to center and respect max-height */
    .url-preview-img-wrapper :global(.lazy-image-container) {
        max-height: 250px;
        width: auto !important;
        display: flex;
        align-items: center;
        justify-content: center;
    }

    .url-preview-img-wrapper :global(img) {
        max-height: 250px;
        width: auto;
        max-width: 100%;
        object-fit: contain;
        display: block;
    }

    .url-preview-circle-overlay {
        position: absolute;
        inset: 0;
        display: flex;
        align-items: center;
        justify-content: center;
        pointer-events: none;
    }

    /* Circle cutout: shows original image inside, dark overlay outside.
       Uses a percentage of the container so it scales with image size. */
    .url-preview-circle-overlay::before {
        content: '';
        width: min(100%, 200px);
        aspect-ratio: 1;
        border-radius: 50%;
        box-shadow: 0 0 0 9999px var(--lf-surface-overlay);
        border: 2px solid color-mix(in oklab, var(--lf-on-overlay) 60%, transparent);
        flex-shrink: 0;
    }

    .url-hint {
        font-size: 0.6875rem;
        color: var(--lf-text-muted);
        margin-top: 0.25rem;
        font-style: italic;
    }

    /* Existing tab */
    .existing-section {
        display: flex;
        flex-direction: column;
        gap: 0.5rem;
    }

    .existing-toolbar {
        display: flex;
        align-items: center;
        gap: 0.5rem;
    }

    .search-box {
        flex: 1;
        display: flex;
        align-items: center;
        gap: 0.375rem;
        padding: 0.375rem 0.5rem;
        border: 1px solid var(--lf-border-input);
        border-radius: 0.375rem;
        background: var(--lf-surface-field);
        color: var(--lf-text-muted);
    }

    /* A field's edge (as FileGrid's search): the input border, darker under the pointer (D-T18), the focus
       colour while its input has the focus — the input itself draws no outline. */
    .search-box:hover {
        border-color: var(--lf-border-input-hover);
    }

    .search-box:focus-within {
        border-color: var(--lf-focus);
    }

    .search-input {
        flex: 1;
        border: none;
        outline: none;
        background: transparent;
        font-size: 0.8125rem;
        color: var(--lf-text-primary);
    }

    .search-input::placeholder {
        color: var(--lf-text-placeholder);
    }

    .view-toggle {
        display: flex;
        gap: 0.125rem;
    }

    .empty-state {
        display: flex;
        align-items: center;
        justify-content: center;
        padding: 2rem;
        color: var(--lf-text-muted);
        font-size: 0.875rem;
    }

    /* Grid view — now handled by FileGrid component */

    /* List view (DataTable) */
    .list-table-wrapper {
        max-height: 320px;
        overflow-y: auto;
        border: 1px solid var(--lf-border-subtle);
        border-radius: 0.375rem;
    }

    /* Make DataTable compact inside picker */
    .list-table-wrapper :global(.table-container) {
        max-height: none !important;
    }

    .list-table-wrapper :global(.table-header) {
        display: none;
    }

    /* Footer */
    .picker-footer {
        display: flex;
        justify-content: flex-end;
        gap: 0.5rem;
        padding: 0.75rem 1rem;
        border-top: 1px solid var(--lf-border-subtle);
    }
</style>
