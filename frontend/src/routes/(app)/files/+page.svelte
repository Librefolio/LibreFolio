<script lang="ts">
    /**
     * Files Page - Manage static uploads and broker reports
     *
     * Two tabs, and a third for administrators:
     * 1. Static Resources - User uploaded files (/api/v1/uploads)
     * 2. Broker Reports - BRIM files (/api/v1/brokers/import/files)
     * 3. Backups (administrators only) - the backups the instance keeps (/api/v1/backup/instance/jobs)
     *
     * URL Deep-Linking:
     * - ?tab=static|brim|backup - Active tab (backup: administrators only, anyone else gets the static tab)
     * - ?filename=... - Text filter on filename
     * - ?uploader=... - Uploader filter
     * - ?broker=1,2,3 - Filter by broker IDs (BRIM only)
     * - ?status=uploaded,parsed - Filter by status (BRIM only)
     * - ?size=min-max - Size range filter
     * - ?date=from,to - Date range filter
     */
    import {onMount, onDestroy} from 'svelte';
    import {page} from '$app/stores';
    import {goto} from '$app/navigation';
    import {browser} from '$app/environment';
    import {t} from '$lib/i18n';
    import {axiosInstance, zodiosApi} from '$lib/api';
    import {generateUUID} from '$lib/utils/core/uuid';
    import {extractErrorMessage} from '$lib/utils/trySave';
    import {pageBusy} from '$lib/stores/app/pageBusy.svelte';
    import {auth} from '$lib/stores/app/auth';
    import BackupsSection from '$lib/features/backup/BackupsSection.svelte';
    import StorageBar from '$lib/features/files/StorageBar.svelte';
    import {notifyBackupListChanged} from '$lib/features/backup/backupList.svelte';
    import {storageLimitNumbersOfError, type StorageLimitNumbers} from '$lib/utils/files/storageLimit';
    import StorageLimitRefusal from '$lib/components/ui/feedback/StorageLimitRefusal.svelte';
    import {setUploadScope, uploadFile} from '$lib/utils/files/upload';
    import {getUserStorage, setUserStorage} from '$lib/utils/storage';
    import {globalSettings} from '$lib/stores/app/globalSettings';
    import {notify} from '$lib/stores/app/notify.svelte';
    import {getEditableBrokers, brokerStoreVersion, type BrokerInfo as StoreBrokerInfo} from '$lib/stores/reference/brokerStore';
    import {createBrokerListRead} from '$lib/features/brokers/brokerListRead.svelte';
    import BrokerListNotice from '$lib/features/brokers/BrokerListNotice.svelte';
    import {ensurePluginIconsLoaded} from '$lib/utils/broker/brokerHelpers';
    import FileUploader from '$lib/components/ui/media/FileUploader.svelte';
    import {FileEditModal, ImageEditModal} from '$lib/components/ui/media';
    import ConfirmModal from '$lib/components/ui/modals/ConfirmModal.svelte';
    import InfoBanner from '$lib/components/ui/feedback/InfoBanner.svelte';
    import BrokerModal from '$lib/features/brokers/BrokerModal.svelte';
    import {File as FileIcon, FileText, RefreshCw, Trash2} from 'lucide-svelte';
    import FilesTable from '$lib/features/files/FilesTable.svelte';
    import FilePreviewModal from '$lib/features/files/FilePreviewModal.svelte';
    import ColumnVisibilityToggle from '$lib/components/table/ColumnVisibilityToggle.svelte';
    import {matchesColumnFilter} from '$lib/components/table/dataTableLogic';
    import FileGrid from '$lib/features/files/FileGrid.svelte';
    import TabBar from '$lib/components/ui/tabs/TabBar.svelte';
    import {buildUrlFilters, parseUrlFilters, type UrlFilterConfig} from '$lib/features/files/urlFilters';
    import {createFilePreview} from '$lib/features/files/filePreview.svelte';
    import BrimUploadModal from '$lib/features/files/BrimUploadModal.svelte';
    import {allReportsAssigned, initialBrokerAssignments, withoutSentReports, type BrokerAssignments} from '$lib/features/files/brimAssignments';
    import {createImageEdit} from '$lib/features/files/imageEdit.svelte';
    import type {BrimFile, BrokerInfo, FileData, UploadedFile, UploadScope} from '$lib/types';
    import type {BulkAction} from '$lib/components/table/types';
    import type {ColumnDef, FilterValue} from '$lib/components/table/types';
    import Button from '$lib/components/ui/button/Button.svelte';
    import ViewModeToggle from '$lib/components/ui/ViewModeToggle.svelte';
    import DocsLink from '$lib/components/ui/DocsLink.svelte';

    type Tab = 'static' | 'brim' | 'backup';

    // URL filter configuration - defines which columns can be filtered via URL
    const urlFilterColumns: UrlFilterConfig[] = [
        {urlKey: 'filename', type: 'text'},
        {urlKey: 'uploader', type: 'enum'},
        {urlKey: 'scope', type: 'enum'},
        {urlKey: 'broker', type: 'enum'},
        {urlKey: 'status', type: 'enum'},
        {urlKey: 'size', type: 'size'},
        {urlKey: 'date', type: 'date'},
    ];

    // LocalStorage keys (user-scoped via storage utils)
    const STORAGE_KEY_VIEW_MODE = 'filesPage_viewMode';
    const STORAGE_KEY_ACTIVE_TAB = 'filesPage_activeTab';

    // Load view mode from user-scoped localStorage (default: list/table)
    function loadViewMode(): 'grid' | 'list' {
        const stored = getUserStorage(STORAGE_KEY_VIEW_MODE, 'list');
        return stored === 'grid' ? 'grid' : 'list';
    }

    function saveViewMode(mode: 'grid' | 'list'): void {
        setUserStorage(STORAGE_KEY_VIEW_MODE, mode);
    }

    // Load active tab from user-scoped localStorage (default: static). The backup tab is the administrators' only.
    function loadActiveTab(): Tab {
        const stored = getUserStorage(STORAGE_KEY_ACTIVE_TAB, 'static');
        if (stored === 'backup' && isAdmin) return 'backup';
        return stored === 'brim' ? 'brim' : 'static';
    }

    function saveActiveTab(tab: Tab): void {
        setUserStorage(STORAGE_KEY_ACTIVE_TAB, tab);
    }

    // Load broker filter from user-scoped localStorage

    let activeTab = $state<Tab>('static');
    // The tab of the backups the instance keeps is for administrators (FB-24); the server refuses everyone else anyway.
    const isAdmin = $derived($auth.user?.is_superuser ?? false);
    const tabs = $derived([{id: 'static', label: $t('uploads.staticResources'), testId: 'files-tab-static'}, {id: 'brim', label: $t('uploads.brokerReports'), testId: 'files-tab-brim'}, ...(isAdmin ? [{id: 'backup', label: $t('uploads.backups'), testId: 'files-tab-backup'}] : [])]);
    let staticFiles = $state.raw<UploadedFile[]>([]);
    let brimFiles = $state.raw<BrimFile[]>([]);
    let loading = $state(true);
    let error = $state<string | null>(null);
    let showUploader = $state(false);
    /** C9-1: the space limit refused an upload: said inside the uploader, or the report dialog, where the user is. */
    let uploadRefusal = $state.raw<StorageLimitNumbers | null>(null);
    let brimRefusal = $state.raw<StorageLimitNumbers | null>(null);
    /** Any other failure of the report upload: said in its dialog too, never behind it. */
    let brimError = $state<string | null>(null);
    // C9-1: `?storage=limit` (an «Open the settings» link) opens the «Advanced» panel of the space bar.
    const storageLimitOpen = $derived($page.url.searchParams.get('storage') === 'limit');
    let pendingStaticFiles = $state.raw<globalThis.File[]>([]); // Track files in static uploader

    // View mode with localStorage persistence (default: list/table)
    let viewMode = $state<'grid' | 'list'>('list');

    // Max upload size from global settings (default: 10MB)
    let maxUploadSizeMB = $state(10);

    // Broker state for BRIM multi-user
    let brokers = $state.raw<StoreBrokerInfo[]>([]);
    let brokerMap = $state.raw<Map<number, BrokerInfo>>(new Map());

    // Broker IDs where user is VIEWER (cannot upload — greyed out in selector)
    const viewerBrokerIds = $derived(new Set(brokers.filter((b) => b.user_role === 'VIEWER').map((b) => b.id)));

    // URL filter state
    let initialFilters: Record<string, FilterValue> = {};
    let currentFilters = $state.raw<Record<string, FilterValue>>({});
    let urlInitialized = false; // Prevent URL update on initial load

    // FilesTable refs for column visibility toggle
    let staticTableRef = $state.raw<FilesTable>();
    let brimTableRef = $state.raw<FilesTable>();
    const activeTableRef = $derived(activeTab === 'static' ? staticTableRef : brimTableRef);

    // The rows the user selected in the active list (the shared selection panel acts on its own part of them)
    let selectedFileIds = $state.raw<string[]>([]);

    // BRIM upload with broker selection
    let showBrimUploader = $state(false);
    let showBrimUploadModal = $state(false); // New modal for broker assignment
    let pendingBrimFiles = $state.raw<globalThis.File[]>([]);
    // Map of file index -> broker_id for per-file assignment
    let fileBrokerAssignments = $state.raw<BrokerAssignments>(new Map());
    /** One selection is one report set, a retry included. */
    let brimBatchId: string | null = null;
    let sendingReports = $state(false);

    // The image of the static uploader being edited
    const imageEdit = createImageEdit((index, file) => fileUploaderRef?.replaceFile(index, file));
    // Reference to FileUploader for replacing files
    let fileUploaderRef = $state.raw<ReturnType<typeof FileUploader>>();
    /** The static files are on their way: the area is out of reach meanwhile, or those it still lists would be sent twice. */
    let uploadingStatic = $state(false);
    // Whatever closes the upload area (another tab, «Close») also drops the picked files: the next one opens empty.
    $effect(() => {
        if (!fileUploaderRef) pendingStaticFiles = [];
    });

    // Grid search & copy — now handled internally by FileGrid component

    // Filter static files for grid search — now handled internally by FileGrid component

    // Clipboard helper — now handled internally by FileGrid component

    // File edit modal state (for non-image files)
    let showFileEditModal = $state(false);
    let fileEditFile = $state.raw<globalThis.File | null>(null);
    let fileEditFileIndex = $state<number | null>(null);
    let createBrokerOpen = $state(false);

    // Confirm modal for closing uploader with pending files
    let showCloseUploaderConfirm = $state(false);
    let closeUploaderCallback: (() => void) | null = null;

    const preview = createFilePreview({t: (key, options) => $t(key, options)});

    onMount(async () => {
        // Load localStorage preferences as fallback
        viewMode = loadViewMode();

        // Parse URL params (takes priority over localStorage)
        if (browser) {
            const params = $page.url.searchParams;

            // Tab from URL or localStorage
            const tabParam = params.get('tab');
            if (tabParam === 'static' || tabParam === 'brim' || (tabParam === 'backup' && isAdmin)) {
                activeTab = tabParam;
            } else {
                activeTab = loadActiveTab();
            }

            // Parse column filters from URL
            const urlFilters = parseUrlFilters(params, urlFilterColumns);
            if (urlFilters.size > 0) {
                initialFilters = Object.fromEntries(urlFilters);
            }
            currentFilters = initialFilters;
        } else {
            activeTab = loadActiveTab();
        }

        // The first load holds the page's Refresh button (Y11), the whole chain.
        await pageBusy.track('files-first-load', async () => {
            await loadGlobalSettings();
            await ensurePluginIconsLoaded();
            await loadBrokers();
            await loadFiles();
        });

        // Mark URL as initialized (allow updates now)
        urlInitialized = true;
    });

    /**
     * Handle filter changes from FilesTable - update URL
     */
    function handleFiltersChange(filters: Record<string, FilterValue>) {
        currentFilters = filters;
        if (!browser || !urlInitialized) return;

        // Build URL params from filters
        const filterMap = new Map(Object.entries(filters));
        const params = buildUrlFilters(filterMap, urlFilterColumns);

        // Always include tab in URL for copy/paste sharing
        params.set('tab', activeTab);

        // Update URL without navigation (preserves focus on input fields)
        const newUrl = `/files?${params.toString()}`;
        history.replaceState(history.state, '', newUrl);
    }

    function getStaticUploaderKey(file: UploadedFile): string {
        const rawUploader = file.uploaded_by_user_id;
        return rawUploader == null ? '__none__' : String(rawUploader);
    }

    const staticGridColumns: ColumnDef<UploadedFile>[] = [
        {
            id: 'filename',
            header: '',
            cell: (row) => row.original_name,
            type: 'text',
            getValue: (row) => row.original_name,
        },
        {
            id: 'uploader',
            header: '',
            cell: (row) => getStaticUploaderKey(row),
            type: 'enum',
            getValue: (row) => getStaticUploaderKey(row),
        },
        {
            id: 'scope',
            header: '',
            cell: (row) => row.scope,
            type: 'enum',
            getValue: (row) => row.scope,
        },
        {
            id: 'size',
            header: '',
            cell: (row) => row.size_bytes,
            type: 'size',
            getValue: (row) => row.size_bytes,
        },
        {
            id: 'date',
            header: '',
            cell: (row) => row.uploaded_at,
            type: 'date',
            getValue: (row) => row.uploaded_at,
        },
    ];

    function applyStaticGridFilters(files: UploadedFile[], filters: Record<string, FilterValue>): UploadedFile[] {
        const activeFilters = Object.entries(filters).filter(([, filter]) => filter != null);
        if (activeFilters.length === 0) return files;

        return files.filter((file) => {
            for (const [columnId, filterValue] of activeFilters) {
                const column = staticGridColumns.find((candidate) => candidate.id === columnId);
                if (!column) continue;
                if (!matchesColumnFilter(column, file, filterValue)) return false;
            }
            return true;
        });
    }

    /**
     * Handle tab change - update URL and reload files
     */
    function setActiveTab(tab: Tab) {
        activeTab = tab;
        saveActiveTab(tab);
        preview.closePreviewModal();
        void reloadFiles('files-tab');

        // Update URL with new tab (keep other filters - user can clear manually)
        if (browser && urlInitialized) {
            const params = new URLSearchParams($page.url.searchParams);
            params.set('tab', tab);

            const newUrl = `/files?${params.toString()}`;
            goto(newUrl, {replaceState: true, noScroll: true});
        }
    }

    async function loadGlobalSettings() {
        // Use globalSettings store (already loaded by app layout)
        // Subscribe reactively or get current value
        const settings = globalSettings.get();
        maxUploadSizeMB = settings.max_file_upload_mb || 10;
    }

    /** BRK-2: whether the Broker list arrived; without it there is no «Upload» and no Broker column on the reports. */
    const brokerList = createBrokerListRead();

    /** `brokers` and `brokerMap` follow through the store's version (below). */
    async function loadBrokers() {
        await brokerList.read();
    }

    /** Keep `brokers` + `brokerMap` reactive on the shared store: any cache
     *  mutation (broker edit/delete/create from elsewhere in the app) bumps
     *  $brokerStoreVersion → we rebuild the local snapshots so icon/name
     *  changes propagate without a manual reload. */
    const _brokerStoreUnsub = brokerStoreVersion.subscribe(() => {
        const list = getEditableBrokers();
        brokers = list;
        brokerMap = new Map(list.map((b) => [b.id, {id: b.id, name: b.name, icon_url: b.icon_url ?? null, portal_url: b.portal_url ?? null, portal_icon_url: b.portal_icon_url ?? null, default_import_plugin: (b as any).default_import_plugin ?? null}]));
    });
    onDestroy(() => _brokerStoreUnsub());

    /** A reload the page decides on (Refresh, tab, after an upload or a delete): it holds the Refresh button (Y11). */
    function reloadFiles(label: string, opts?: {soft?: boolean}): Promise<void> {
        return pageBusy.track(label, () => loadFiles(opts));
    }

    /** `soft` (N-1): the same tab after a Refresh, an upload or a delete keeps its table on screen. A tab change is not soft. */
    async function loadFiles(opts?: {soft?: boolean}) {
        if (!opts?.soft) loading = true;
        error = null;

        try {
            // The table of kept backups and the space bar read their own data; the page's Refresh asks them to read again.
            notifyBackupListChanged();
            if (activeTab === 'static') {
                const data = await zodiosApi.list_files_api_v1_uploads_get();
                staticFiles = (data.items || []) as UploadedFile[];
            } else if (activeTab === 'brim') {
                // Fetch ALL accessible files — broker filter is applied client-side
                brimFiles = (await zodiosApi.list_files_api_v1_brokers_import_files_get()) as BrimFile[];
            }
        } catch (e) {
            error = extractErrorMessage(e, $t('common.errorOccurred'));
        } finally {
            loading = false;
        }
    }

    async function handleUpload({files}: {files: globalThis.File[]}) {
        if (uploadingStatic) return;
        uploadingStatic = true;
        uploadRefusal = null;

        try {
            // Upload ALL files directly (user should use Edit button to crop before upload)
            for (const file of files) {
                // A file uploaded here is personal: its owner shares it from the list (decision 36)
                await uploadFile(file, undefined, 'personal');
                // It has arrived: it leaves the uploader, so «Upload» after a failure sends only the others.
                fileUploaderRef?.removeSent(file);
            }

            // Close uploader and refresh
            showUploader = false;
            pendingStaticFiles = [];
            await reloadFiles('files-reload', {soft: true});
            // No toast: the new rows appear in the list, which is the confirmation.
            notify({name: 'file.uploaded', detail: {count: files.length}});
        } catch (e) {
            // The files sent before this one are in the list now.
            await reloadFiles('files-reload', {soft: true});
            uploadRefusal = storageLimitNumbersOfError(e);
            const reason = extractErrorMessage(e, $t('uploads.uploadFailed'));
            // No toast: a refusal of the space limit is said in the uploader; any other error in the page.
            if (uploadRefusal === null) error = reason;
            notify({name: 'file.upload.failed', detail: {reason}});
        } finally {
            uploadingStatic = false;
        }
    }

    // Handle edit file (non-image) button click from FileUploader
    function handleEditFile({file, index}: {file: globalThis.File; index: number}) {
        fileEditFile = file;
        fileEditFileIndex = index;
        showFileEditModal = true;
    }

    // Handle completion of file editing (rename)
    function handleFileEditComplete({file: renamedFile}: {url: string | null; file: File}) {
        if (fileEditFileIndex !== null) {
            if (activeTab === 'brim' && fileEditFileIndex < pendingBrimFiles.length) {
                // BRIM context: replace in pendingBrimFiles
                pendingBrimFiles[fileEditFileIndex] = renamedFile;
                pendingBrimFiles = [...pendingBrimFiles]; // Trigger reactivity
            } else {
                // Static context: replace in FileUploader
                fileUploaderRef?.replaceFile(fileEditFileIndex, renamedFile);
            }
        }

        showFileEditModal = false;
        fileEditFile = null;
        fileEditFileIndex = null;
    }

    // Handle cancel of file editing
    function handleFileEditCancel() {
        showFileEditModal = false;
        fileEditFile = null;
        fileEditFileIndex = null;
    }

    // BRIM Upload handlers
    function handleBrimFileSelect({files}: {files: globalThis.File[]}) {
        pendingBrimFiles = files;
        brimBatchId = null;

        // If no files, close the modal
        if (files.length === 0) {
            showBrimUploadModal = false;
            return;
        }

        // Initialize broker assignments - null means not assigned yet
        fileBrokerAssignments = initialBrokerAssignments(files.length, brokers, viewerBrokerIds);

        // Show the upload modal
        showBrimUploadModal = true;
    }

    async function confirmBrimUpload() {
        if (sendingReports || !allReportsAssigned(pendingBrimFiles.length, fileBrokerAssignments)) return;
        sendingReports = true;
        brimRefusal = null;
        brimError = null;
        const sent = new Set<globalThis.File>();

        try {
            // Collect broker IDs used in upload
            const usedBrokerIds = new Set<number>();
            // Files uploaded together form one report set: they share a batch id.
            const batchId = (brimBatchId ??= generateUUID());

            for (let i = 0; i < pendingBrimFiles.length; i++) {
                const file = pendingBrimFiles[i];
                const brokerId = fileBrokerAssignments.get(i);
                if (!brokerId) continue;

                usedBrokerIds.add(brokerId);
                const formData = new FormData();
                formData.append('file', file);
                formData.append('broker_id', String(brokerId));
                formData.append('batch_id', batchId);
                // Use axios directly - Zodios doesn't handle FormData correctly
                await axiosInstance.post(`/api/v1/brokers/import/upload`, formData);
                sent.add(file);
            }
        } catch (e) {
            // The list shows the reports that arrived; then they leave the dialog, so «Upload» again sends only the others.
            await reloadFiles('files-reload', {soft: true});
            ({files: pendingBrimFiles, assignments: fileBrokerAssignments} = withoutSentReports(pendingBrimFiles, fileBrokerAssignments, sent));
            // Said in the dialog: the space limit with what to do (C9-1), any other error in the server's words.
            brimRefusal = storageLimitNumbersOfError(e);
            if (brimRefusal === null) brimError = extractErrorMessage(e, $t('uploads.uploadFailed'));
            return;
        } finally {
            sendingReports = false;
        }

        // All sent: the dialog closes, free before the list is read, so the next selection is not born locked.
        closeBrimUploadModal();
        await reloadFiles('files-reload', {soft: true});
    }

    function closeBrimUploadModal() {
        brimRefusal = null;
        brimError = null;
        showBrimUploadModal = false;
        showBrimUploader = false;
        pendingBrimFiles = [];
        fileBrokerAssignments = new Map();
    }

    function cancelBrimUpload() {
        closeBrimUploadModal();
    }

    /** The ✕, the backdrop and Escape of the assignment dialog: with reports selected, they ask first. */
    function requestCloseBrimModal() {
        // The backdrop and Escape still arrive while the reports are on their way.
        if (sendingReports) return;
        if (pendingBrimFiles.length > 0) {
            showCloseUploaderConfirm = true;
            closeUploaderCallback = () => {
                cancelBrimUpload();
                showCloseUploaderConfirm = false;
                closeUploaderCallback = null;
            };
        } else {
            closeBrimUploadModal();
        }
    }

    function renameBrimFile(index: number, file: globalThis.File) {
        fileEditFileIndex = index;
        fileEditFile = file;
        showFileEditModal = true;
    }

    // Handle static file selection change
    function handleStaticFileChange({files}: {files: globalThis.File[]}) {
        pendingStaticFiles = files;
    }

    // Toggle uploader visibility with confirmation if files are pending
    function toggleStaticUploader() {
        if (showUploader) {
            // Closing - check if there are pending files
            if (pendingStaticFiles.length > 0) {
                showCloseUploaderConfirm = true;
                closeUploaderCallback = () => {
                    showUploader = false;
                    pendingStaticFiles = [];
                    showCloseUploaderConfirm = false;
                    closeUploaderCallback = null;
                };
            } else {
                showUploader = false;
            }
        } else {
            showUploader = true;
        }
    }

    function toggleBrimUploader() {
        if (showBrimUploader || showBrimUploadModal) {
            // Closing - check if there are pending files
            if (pendingBrimFiles.length > 0) {
                // Show confirmation
                showCloseUploaderConfirm = true;
                closeUploaderCallback = () => {
                    cancelBrimUpload();
                    showCloseUploaderConfirm = false;
                    closeUploaderCallback = null;
                };
            } else {
                showBrimUploader = false;
                showBrimUploadModal = false;
            }
        } else {
            showBrimUploader = true;
        }
    }

    function confirmCloseUploader() {
        if (closeUploaderCallback) {
            closeUploaderCallback();
        }
    }

    function cancelCloseUploader() {
        showCloseUploaderConfirm = false;
        closeUploaderCallback = null;
    }

    async function deleteFile(fileId: string, isBrim: boolean = false) {
        try {
            if (isBrim) {
                await zodiosApi.delete_file_api_v1_brokers_import_files__file_id__delete(undefined, {params: {file_id: fileId}});
            } else {
                await zodiosApi.delete_file_api_v1_uploads__file_id__delete(undefined, {params: {file_id: fileId}});
            }
            await reloadFiles('files-reload', {soft: true});
            notify({name: 'file.deleted', detail: {fileId, isBrim}});
        } catch (e) {
            error = extractErrorMessage(e, $t('uploads.deleteFailed'));
            notify({name: 'file.delete.failed', detail: {fileId, isBrim, reason: error}});
        }
    }

    /** The selected files the user may delete; the others (uploaded by someone else) stay, with a notice. */
    function deletableSelection(isBrim: boolean): string[] {
        const files: Array<UploadedFile | BrimFile> = isBrim ? brimFiles : staticFiles;
        const blocked = new Set(files.filter((file) => (file as {can_delete?: boolean}).can_delete === false).map((file) => ('file_id' in file ? file.file_id : file.id)));
        return selectedFileIds.filter((fileId) => !blocked.has(fileId));
    }

    /** Delete the selected files the user may delete: `deletable` when the shared panel hands its own rows (77 SEL-A). */
    async function handleBulkDeleteFiles(deletableIds?: string[]) {
        const isBrim = activeTab === 'brim';
        const deletable = deletableIds ?? deletableSelection(isBrim);
        const kept = selectedFileIds.length - deletable.length;
        if (kept > 0) {
            notify({name: 'file.delete.skipped', detail: {count: kept, isBrim}, toast: {variant: 'warning', message: $t('uploads.deleteSkipped')}});
        }
        if (deletable.length === 0) return;
        try {
            for (const fileId of deletable) {
                if (isBrim) {
                    await zodiosApi.delete_file_api_v1_brokers_import_files__file_id__delete(undefined, {params: {file_id: fileId}});
                } else {
                    await zodiosApi.delete_file_api_v1_uploads__file_id__delete(undefined, {params: {file_id: fileId}});
                }
            }
            const deletedCount = deletable.length;
            selectedFileIds = [];
            activeTableRef?.getTableRef()?.clearSelection();
            await reloadFiles('files-reload', {soft: true});
            notify({name: 'file.deleted.bulk', detail: {count: deletedCount, isBrim}});
        } catch (e) {
            error = extractErrorMessage(e, $t('uploads.deleteFailed'));
            notify({name: 'file.delete.failed', detail: {isBrim, reason: error}});
        }
    }

    /**
     * 77 SEL-A/B: both lists draw the shared selection panel. «Delete» takes the files the user may delete (the others stay
     * out of its number) and acts on those only; the table puts its own «Download» before it.
     */
    // Rebuilt on a language change, so the table draws the labels again
    const fileSelectionActions = $derived.by<BulkAction<FileData>[]>(() => {
        void $t;
        return [
            {
                id: 'delete',
                icon: Trash2,
                label: () => $t('common.delete') || 'Delete',
                variant: 'danger',
                // 81 U21: a file is gone for good, so the table asks first (the modal lists the files that will go).
                requireConfirm: true,
                confirmMessage: (count) => $t('uploads.confirmBulkDelete.message', {values: {n: count}}),
                confirmText: () => $t('common.delete'),
                appliesTo: (file) => (file as {can_delete?: boolean}).can_delete !== false,
                onClick: (files) => handleBulkDeleteFiles(files.map((file) => ('file_id' in file ? file.file_id : file.id))),
            },
        ];
    });

    // Scope (decision 36): sharing is immediate; making a file personal asks first, since the others lose it
    let scopeConfirmFile = $state.raw<UploadedFile | null>(null);

    function requestScopeChange(file: UploadedFile, scope: UploadScope) {
        if (scope === 'personal') {
            scopeConfirmFile = file;
            return;
        }
        void applyScopeChange(file, scope);
    }

    function confirmMakePersonal() {
        const file = scopeConfirmFile;
        scopeConfirmFile = null;
        if (file) void applyScopeChange(file, 'personal');
    }

    async function applyScopeChange(file: UploadedFile, scope: UploadScope) {
        try {
            const updated = await setUploadScope(file.id, scope);
            staticFiles = staticFiles.map((candidate) => (candidate.id === updated.id ? updated : candidate));
            const message = scope === 'common' ? $t('uploads.scope.nowShared', {values: {name: file.original_name}}) : $t('uploads.scope.nowPersonal', {values: {name: file.original_name}});
            notify({name: 'file.scope.changed', detail: {fileId: file.id, scope}, toast: {variant: 'success', message}});
        } catch (e) {
            notify({name: 'file.scope.change.failed', detail: {fileId: file.id, scope, reason: e instanceof Error ? e.message : String(e)}, toast: {variant: 'error', message: $t('uploads.scope.changeFailed')}});
        }
    }

    // A file is gone for good, so the bin of a card asks first, in the words of the list (81 U21).
    let deleteConfirmFile = $state.raw<UploadedFile | null>(null);

    function confirmDelete() {
        const file = deleteConfirmFile;
        deleteConfirmFile = null;
        if (file) void deleteFile(file.id, false);
    }

    function openStaticPreview(file: UploadedFile) {
        return preview.openPreview(file.id, {source: 'static'});
    }

    function openBrimPreview(file: BrimFile) {
        return preview.openPreview(file.file_id);
    }

    // isImage and getFileIcon — now handled internally by FileGrid component

    function setViewMode(mode: 'grid' | 'list') {
        viewMode = mode;
        saveViewMode(mode);
    }
</script>

<div class="files-page" aria-busy={loading} data-busy={loading ? 'true' : 'false'} data-testid="files-page">
    <header class="page-header" data-testid="files-page-header">
        <h1 data-testid="files-page-title">{$t('uploads.title')}</h1>

        <div class="header-actions">
            <!-- View mode toggle (only for static tab) -->
            {#if activeTab === 'static' && staticFiles.length > 0}
                <!-- The app's grid/list toggle (85 BTN): pressed Buttons in a group, each naming itself; the page persists the mode. -->
                <ViewModeToggle mode={viewMode} onchange={(mode) => setViewMode(mode === 'grid' ? 'grid' : 'list')} testId="view-mode-toggle" />
            {/if}

            {#if activeTab === 'static'}
                <Button label={showUploader ? $t('common.close') : $t('uploads.upload')} variant={showUploader ? 'secondary' : 'primary'} disabled={uploadingStatic} onclick={toggleStaticUploader} data-testid="upload-button" />
            {:else if activeTab === 'brim' && brokers.length > 0}
                <Button label={showBrimUploader ? $t('common.close') : $t('uploads.upload')} variant={showBrimUploader ? 'secondary' : 'primary'} disabled={sendingReports} onclick={toggleBrimUploader} data-testid="upload-button" />
            {/if}
            <Button label={$t('common.refresh')} icon={RefreshCw} display="icon" busy={pageBusy.busy} onclick={() => reloadFiles('files-refresh', {soft: true})} data-testid="files-refresh-button" data-busy={pageBusy.busy ? 'true' : 'false'} />
            <DocsLink path="user/files/" label={$t('uploads.docsHelp')} icon="book" size={16} testId="files-docs" />
        </div>
    </header>

    <!-- The space the instance takes (administrators), whatever the tab -->
    {#if isAdmin}
        <StorageBar openAdvanced={storageLimitOpen} />
    {/if}

    <!-- Tabs -->
    <div class="mb-6 flex items-center gap-2">
        <TabBar {tabs} bind:activeTab onchange={(tabId) => setActiveTab(tabId as Tab)} class="flex-1" />
        {#if viewMode === 'list' && activeTab !== 'backup'}
            <ColumnVisibilityToggle tableRef={activeTableRef?.getTableRef()} />
        {/if}
    </div>

    <!-- Upload area (static only) -->
    {#if showUploader && activeTab === 'static'}
        <div class="upload-area" hidden={uploadingStatic}>
            {#if uploadRefusal}
                <StorageLimitRefusal numbers={uploadRefusal} />
            {/if}
            <FileUploader bind:this={fileUploaderRef} onupload={handleUpload} onchange={handleStaticFileChange} oneditImage={imageEdit.open} oneditFile={handleEditFile} onerror={(e) => (error = e.message)} multiple={true} maxSizeMB={maxUploadSizeMB} keepOnUpload={true} />
        </div>
    {/if}
    {#if uploadingStatic && activeTab === 'static'}
        <div class="upload-area">
            <div class="flex items-center justify-center gap-2 py-8 text-lf-muted">
                <RefreshCw size={20} class="animate-spin" />
                <span>{$t('common.uploading')}</span>
            </div>
        </div>
    {/if}

    <!-- Upload area (BRIM) - just the file selector -->
    {#if showBrimUploader && activeTab === 'brim' && !showBrimUploadModal}
        <div class="upload-area brim-upload-area">
            <FileUploader onchange={handleBrimFileSelect} oneditFile={handleEditFile} onerror={(e) => (error = e.message)} multiple={true} maxSizeMB={maxUploadSizeMB} accept=".csv,.xlsx,.xls" />
        </div>
    {/if}

    <!-- BRK-2: the Broker list matters to the broker reports only. -->
    {#if activeTab === 'brim' && brokerList.failed}
        <BrokerListNotice incomplete={!loading && brimFiles.length > 0} onretry={loadBrokers} class="mb-4" />
    {/if}

    <!-- Error message -->
    <InfoBanner dismissible message={error} ondismiss={() => (error = null)} variant="error" />

    <!-- Content -->
    <div class="content">
        {#if loading}
            <div class="loading" data-testid="files-loading">{$t('common.loading')}</div>
        {:else if activeTab === 'static'}
            <!-- Static Files -->
            {#if staticFiles.length === 0}
                <div class="empty-state">
                    <FileIcon size={48} />
                    <p>{$t('uploads.noFiles')}</p>
                </div>
            {:else if viewMode === 'grid'}
                <FileGrid
                    files={applyStaticGridFilters(staticFiles, currentFilters)}
                    mode="browse"
                    cardSize="full"
                    showSearch={true}
                    showActions={true}
                    ondelete={(e) => (deleteConfirmFile = staticFiles.find((file) => file.id === e.id) ?? null)}
                    onpreview={(e) => openStaticPreview(e.file)}
                    onscopechange={(e) => requestScopeChange(e.file, e.scope)}
                />
            {:else}
                <!-- List View with New DataTable -->
                <FilesTable
                    bind:this={staticTableRef}
                    files={staticFiles}
                    type="static"
                    onDelete={(id) => deleteFile(id, false)}
                    onPreview={(file) => openStaticPreview(file as UploadedFile)}
                    initialFilters={currentFilters}
                    onFiltersChange={handleFiltersChange}
                    onSelectionChange={(ids) => (selectedFileIds = ids)}
                    onScopeChange={requestScopeChange}
                    selectionActions={fileSelectionActions}
                />
            {/if}
        {:else if activeTab === 'backup'}
            <!-- The backups the instance keeps (administrators) -->
            <div data-testid="files-backup-panel">
                <BackupsSection collapsible={false} />
            </div>
        {:else}
            <!-- BRIM Files -->
            {#if brimFiles.length === 0}
                <div class="empty-state" data-testid="brim-empty-state">
                    <FileText size={48} />
                    <p>{$t('uploads.noFiles')}</p>
                </div>
            {:else}
                <!-- BRIM Table with New DataTable — broker filter applied client-side -->
                <FilesTable
                    bind:this={brimTableRef}
                    files={brimFiles}
                    type="brim"
                    onDelete={(id) => deleteFile(id, true)}
                    onPreview={(file) => openBrimPreview(file as BrimFile)}
                    brokers={brokerMap}
                    initialFilters={currentFilters}
                    onFiltersChange={handleFiltersChange}
                    onSelectionChange={(ids) => (selectedFileIds = ids)}
                    selectionActions={fileSelectionActions}
                />
            {/if}
        {/if}
    </div>
</div>

<FilePreviewModal open={preview.show} preview={preview.data} loading={preview.loading} error={preview.error} onRequestClose={preview.closePreviewModal} onSheetChange={preview.changeSheet} />

<!-- BRIM Upload Modal with per-file broker assignment -->
<BrimUploadModal
    open={showBrimUploadModal}
    files={pendingBrimFiles}
    {brokers}
    {viewerBrokerIds}
    bind:assignments={fileBrokerAssignments}
    refusal={brimRefusal}
    error={brimError}
    busy={sendingReports}
    onRequestClose={requestCloseBrimModal}
    onCancel={cancelBrimUpload}
    onConfirm={confirmBrimUpload}
    onRename={renameBrimFile}
    onCreateBroker={() => (createBrokerOpen = true)}
/>

<!-- Confirm making a file personal: the other users lose it, also where it shows as an icon or a photo -->
<ConfirmModal open={scopeConfirmFile !== null} testId="files-scope-confirm" warning title={$t('uploads.scope.makePersonal')} message={$t('uploads.scope.makePersonalConfirm')} confirmText={$t('uploads.scope.makePersonal')} onConfirm={confirmMakePersonal} onCancel={() => (scopeConfirmFile = null)} />

<!-- Confirm the deletion of one file from its card -->
<ConfirmModal open={deleteConfirmFile !== null} testId="files-delete-confirm" danger title={$t('common.confirm')} message={$t('uploads.deleteConfirm')} items={deleteConfirmFile ? [deleteConfirmFile.original_name] : []} onConfirm={confirmDelete} onCancel={() => (deleteConfirmFile = null)} />

<!-- Confirm close uploader modal -->
<ConfirmModal
    open={showCloseUploaderConfirm}
    testId="files-close-uploader-confirm"
    danger
    title={$t('common.confirm')}
    message={$t('uploads.confirmCloseWithPendingFiles') || 'You have files selected for upload. Are you sure you want to cancel?'}
    onConfirm={confirmCloseUploader}
    onCancel={cancelCloseUploader}
>
    {#snippet details()}
        <p class="pending-count">{pendingBrimFiles.length + pendingStaticFiles.length} {$t('uploads.files')}</p>
    {/snippet}
</ConfirmModal>

<!-- Image Edit Modal -->
<ImageEditModal
    file={imageEdit.file}
    oncancel={imageEdit.cancel}
    oncomplete={imageEdit.complete}
    onerror={(e) => {
        error = e.message;
    }}
    open={imageEdit.show}
    preset="custom"
    uploadOnComplete={imageEdit.index === null}
    scope="personal"
/>

<!-- File Edit Modal (non-image files) -->
<FileEditModal
    file={fileEditFile}
    oncancel={handleFileEditCancel}
    oncomplete={handleFileEditComplete}
    onerror={(e) => {
        error = e.message;
    }}
    open={showFileEditModal}
    uploadOnComplete={fileEditFileIndex === null}
    scope="personal"
/>

<BrokerModal isOpen={createBrokerOpen} mode="create" onclose={() => (createBrokerOpen = false)} />

<style>
    /* `clip`, not `hidden`: a wide table stays inside the page, but neither box becomes a scroll container, so the
       table's sticky pager and its selection dock (77 SEL-A) stick to the bottom of the window. */
    .files-page {
        padding: 1.5rem;
        max-width: 1200px;
        margin: 0 auto;
        min-width: 0;
        overflow-x: clip;
        color: var(--lf-text-primary);
    }

    .files-page .content {
        min-width: 0;
        overflow-x: clip;
    }

    /* On a narrow screen the actions go under the title instead of past the page's edge, where they were cut off. */
    .page-header {
        display: flex;
        flex-wrap: wrap;
        gap: 1rem;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 1.5rem;
    }

    .page-header h1 {
        font-size: 1.5rem;
        font-weight: 600;
        color: var(--lf-text-primary);
        margin: 0;
    }

    .header-actions {
        display: flex;
        align-items: center;
        gap: 1rem;
    }

    .upload-area {
        margin-bottom: 1.5rem;
        padding: 1rem;
        background: var(--lf-surface-panel);
        border-radius: 0.5rem;
    }

    .loading {
        text-align: center;
        padding: 3rem;
        color: var(--lf-text-muted);
    }

    .empty-state {
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        padding: 4rem 2rem;
        color: var(--lf-text-muted);
    }

    .empty-state p {
        margin-top: 1rem;
    }

    /* File Grid (Static) — styles now in FileGrid.svelte component */

    /* The count of the reports and files a confirmed close would drop, under ConfirmModal's message. */
    .pending-count {
        margin: 0.5rem 0 0;
        font-weight: 500;
        color: var(--lf-text-primary);
    }
</style>
