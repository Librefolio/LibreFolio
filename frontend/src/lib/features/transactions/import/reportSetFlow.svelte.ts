/**
 * Step 2 of the import wizard: the files of each broker, which of them are ticked and with which plugin, and the report
 * sets they form. A set is selected, analysed and imported as a whole.
 */
import {axiosInstance, zodiosApi} from '$lib/api';
import {logLocalError} from '$lib/api/apiErrorConsole';
import {
    buildParseUnits,
    combinedFileForSet,
    groupBrokerFiles,
    isReportSetPlugin,
    readAlonePlugins,
    rememberedChoices,
    setBlocksAnalysis,
    formatIsoDay,
    setPluginFor,
    setRequest,
    setSelectionState,
    ungroupedSetFiles,
    type ReportSetGroup,
    type SetPluginInfo,
} from '$lib/features/transactions/import/importReportSets';
import {mapWithConcurrency} from '$lib/features/transactions/import/requestConcurrency';
import {notify} from '$lib/stores/app/notify.svelte';
import {toasts} from '$lib/stores/app/toastStore.svelte';
import {importPluginCatalogue} from '$lib/stores/reference/pluginCatalogues';
import type {BrimFile, BrimPlugin, BrimSetPreview} from '$lib/types';
import {brimPluginName} from '$lib/utils/brim/pluginText';
import {translateOr} from '$lib/utils/core/translateOr';
import {extractErrorMessage, trySave} from '$lib/utils/trySave';
import type {FileSelection, PendingFileEntry, SetPreviewEntry, Step1SetWarning} from './wizardTypes';
import type {BrokerInfo} from '$lib/stores/reference/brokerStore';

export interface ReportSetFlowDeps {
    /** The component's translator, read at every call so a language change is picked up. */
    t: (key: string, options?: {values?: Record<string, any>}) => string;
    brokers: () => BrokerInfo[];
    /** The files of step 1: the ones just uploaded come already ticked. */
    pendingFiles: () => PendingFileEntry[];
}

export function createReportSetFlow({t, brokers, pendingFiles}: ReportSetFlowDeps) {
    let selectedFiles = $state<FileSelection[]>([]);
    let brokerFilesMap = $state<Map<number, BrimFile[]>>(new Map());
    let brokerFilesLoading = $state(false);

    // Step 2: delete-report (broker import file) confirmation
    let showDeleteFileConfirm = $state(false);
    let pendingDeleteFile = $state<{fileId: string; brokerId: number; fileName: string} | null>(null);
    let expandedBrokers = $state<Set<number>>(new Set());
    let filePluginOverrides = $state<Map<string, string>>(new Map());

    // Report sets (design §4.3): the plugin catalogue, the files grouped into sets, each set's
    // preview, and which cards are open. A set is selected, analysed and imported as a whole.
    let importPlugins = $state<BrimPlugin[]>([]);
    let setPreviews = $state<Map<string, SetPreviewEntry>>(new Map());
    let expandedSets = $state<Set<string>>(new Set());
    let setUploadingRole = $state<Map<string, string>>(new Map());
    let setPreviewEpoch = 0;
    let setPluginInfos = $derived(importPlugins as unknown as SetPluginInfo[]);
    /**
     * How each file is read, as last analysed (phase G): files only uploaded have no memory, an
     * analysed set remembers its members and plugin, a file analysed alone its plugin.
     */
    let rememberedByBroker = $derived(new Map([...brokerFilesMap].map(([brokerId, files]) => [brokerId, rememberedChoices(files, setPluginInfos)] as const)));
    /** The choices in force: this session's (`filePluginOverrides`) over the memory of the last analysis. */
    function choicesFor(brokerId: number): Map<string, string> {
        return new Map([...(rememberedByBroker.get(brokerId) ?? new Map<string, string>()), ...filePluginOverrides]);
    }
    let brokerSetGroups = $derived.by(() => {
        const groups = new Map<number, {sets: ReportSetGroup[]; singles: BrimFile[]}>();
        for (const [brokerId, files] of brokerFilesMap) groups.set(brokerId, groupBrokerFiles(brokerId, files, setPluginInfos, choicesFor(brokerId)));
        return groups;
    });
    let allReportSets = $derived([...brokerSetGroups.values()].flatMap((group) => group.sets));
    let selectedFileIdSet = $derived(new Set(selectedFiles.map((f) => f.fileId)));
    let blockingSets = $derived(allReportSets.filter((set) => setBlocksAnalysis(set, selectedFileIdSet, setPreviews.get(set.key))));
    /** R6: a set ticked only in part blocks until it is ticked whole or unticked; its hint comes first. */
    let partlySelectedSets = $derived(allReportSets.filter((set) => setSelectionState(set, selectedFileIdSet) === 'some'));
    let parseUnits = $derived(buildParseUnits(selectedFiles, allReportSets));
    /** #26: selected files read alone with a report-set plugin — in no set (no batch, or failed), so the server would refuse them. */
    let ungroupedFiles = $derived(ungroupedSetFiles(parseUnits, setPluginInfos));
    /** Why Continue waits on the sets, in order of precedence: a set ticked in part (R6), a set file in no set (#26), an incomplete set. */
    let setBlockReason = $derived<'partly-selected' | 'ungrouped' | 'incomplete' | null>(partlySelectedSets.length > 0 ? 'partly-selected' : ungroupedFiles.length > 0 ? 'ungrouped' : blockingSets.length > 0 ? 'incomplete' : null);
    let selectedSetCount = $derived(parseUnits.filter((unit) => unit.kind === 'set').length);
    let setPreviewsLoading = $derived([...setPreviews.values()].some((entry) => entry.status === 'loading'));

    // T9: Parse validation — all selected files must have a plugin
    let step2CanParse = $derived(selectedFiles.length > 0 && selectedFiles.every((f) => f.pluginCode !== '') && blockingSets.length === 0 && ungroupedFiles.length === 0);

    // --- Step 2: Load Broker Files -----------------------------------------------------------------

    async function loadBrokerFiles() {
        brokerFilesLoading = true;
        const allBrokerIds = brokers().map((b) => b.id);
        try {
            const res = await zodiosApi.list_files_api_v1_brokers_import_files_get({
                queries: {broker_ids: allBrokerIds},
            });
            const files = res as BrimFile[];
            const map = new Map<number, BrimFile[]>();
            for (const f of files) {
                const rawBid = f.target_broker_id;
                const bid = typeof rawBid === 'number' ? rawBid : null;
                if (bid == null) continue;
                if (!map.has(bid)) map.set(bid, []);
                map.get(bid)!.push(f);
            }
            brokerFilesMap = map;
            await ensureImportPlugins();

            const step1FileIds = new Set(
                pendingFiles()
                    .filter((f) => f.status === 'uploaded' && f.serverFileId)
                    .map((f) => f.serverFileId!),
            );
            expandedBrokers = new Set(
                allBrokerIds.filter((id) => {
                    const files = map.get(id) ?? [];
                    return step1FileIds.size > 0 ? files.some((file) => step1FileIds.has(file.file_id)) : files.length > 0;
                }),
            );

            // T7: Pre-select files uploaded in Step 1 + auto-pick plugin
            for (const [brokerId, brokerFiles] of brokerFilesMap) {
                for (const bf of brokerFiles) {
                    if (step1FileIds.has(bf.file_id) && !selectedFiles.some((s) => s.fileId === bf.file_id)) {
                        const pluginCode = pickBestPlugin(bf, brokerId);
                        selectedFiles = [...selectedFiles, {fileId: bf.file_id, fileName: bf.filename, brokerId, pluginCode}];
                    }
                }
            }

            // The sets of this session open on their card; every set's preview runs in the background.
            const sessionSets = allReportSets.filter((set) => set.files.some((file) => step1FileIds.has(file.file_id)));
            expandedSets = new Set([...expandedSets, ...sessionSets.map((set) => set.key)]);
            void refreshSetPreviews(allReportSets);
        } catch (e) {
            logLocalError('Failed to load broker files:', e);
        } finally {
            brokerFilesLoading = false;
        }
    }

    // T6: Smart plugin auto-selection
    function pickBestPlugin(file: BrimFile, brokerId: number): string {
        // A choice in force (this session's, or the last analysis'): its set, its plugin, or '' (none).
        const choice = choicesFor(brokerId).get(file.file_id);
        if (choice !== undefined) {
            const chosenSet = setPluginFor(file, setPluginInfos, choice);
            if (chosenSet) return chosenSet;
            if (!isReportSetPlugin(setPluginInfos.find((plugin) => plugin.code === choice))) return choice;
        }
        // A file a report-set plugin recognises is read through its set (A18).
        const setPlugin = setPluginFor(file, setPluginInfos);
        if (setPlugin) return setPlugin;
        const broker = brokers().find((b) => b.id === brokerId);
        const defaultPlugin = broker?.default_import_plugin ?? '';
        const compatible = (file.compatible_plugins as string[] | undefined) ?? [];

        if (compatible.length === 0) return defaultPlugin;

        // If broker default is in compatible list, use it
        if (defaultPlugin && compatible.includes(defaultPlugin)) return defaultPlugin;

        // Use highest priority (first in sorted list), skip if it's the only one and it's generic
        if (compatible.length === 1) return compatible[0];

        // Multiple: first is highest priority (sorted by backend)
        return compatible[0];
    }

    function toggleBrokerExpand(brokerId: number) {
        const next = new Set(expandedBrokers);
        if (next.has(brokerId)) next.delete(brokerId);
        else next.add(brokerId);
        expandedBrokers = next;
    }

    function handleSelectionChange(brokerId: number, selectedIds: string[]) {
        // Remove the single files this table deselected. A set's files are not in the table: they
        // keep their selection, which the set's card owns.
        const singleIds = new Set((brokerSetGroups.get(brokerId)?.singles ?? []).map((file) => file.file_id));
        selectedFiles = selectedFiles.filter((f) => f.brokerId !== brokerId || !singleIds.has(f.fileId) || selectedIds.includes(f.fileId));

        // Add newly selected files with auto-picked plugin
        const existing = new Set(selectedFiles.map((f) => f.fileId));
        const brokerFiles = brokerFilesMap.get(brokerId) ?? [];
        for (const id of selectedIds) {
            if (!existing.has(id)) {
                const bf = brokerFiles.find((f) => f.file_id === id);
                if (bf) {
                    const pluginCode = pickBestPlugin(bf, brokerId);
                    selectedFiles = [...selectedFiles, {fileId: id, fileName: bf.filename, brokerId, pluginCode}];
                }
            }
        }
    }

    function updateFilePlugin(fileId: string, pluginCode: string) {
        filePluginOverrides = new Map(filePluginOverrides).set(fileId, pluginCode);
        selectedFiles = selectedFiles.map((f) => (f.fileId === fileId ? {...f, pluginCode} : f));
        // Choosing a report-set plugin for a single file puts it back in its set.
        void refreshChangedSetPreviews();
    }

    /**
     * «Read as» on a set's card (phase G, A): another report-set plugin for every member, or each
     * member alone with its best single-file plugin, or none. Only how the files are read changes:
     * every member keeps its tick (step H, R2), and one no single-file plugin reads stays ticked with
     * no plugin — Parse waits for a choice, and the set's plugin is still offered to bring it back.
     */
    function readSetAs(set: ReportSetGroup, code: string | null) {
        const brokerDefault = brokers().find((b) => b.id === set.brokerId)?.default_import_plugin ?? null;
        const next = new Map(filePluginOverrides);
        const chosen = new Map<string, string>();
        for (const file of set.files) {
            const choice = code ?? readAlonePlugins(file, setPluginInfos, brokerDefault)[0]?.code ?? '';
            next.set(file.file_id, choice);
            chosen.set(file.file_id, choice);
        }
        filePluginOverrides = next;
        selectedFiles = selectedFiles.map((f) => {
            const choice = chosen.get(f.fileId);
            return choice === undefined ? f : {...f, pluginCode: choice};
        });
        void refreshChangedSetPreviews();
    }

    /** «Read alone with» a single-file plugin (phase G, B): the file leaves its set, and keeps its selection. */
    function readFileAlone(fileId: string, code: string) {
        filePluginOverrides = new Map(filePluginOverrides).set(fileId, code);
        selectedFiles = selectedFiles.map((f) => (f.fileId === fileId ? {...f, pluginCode: code} : f));
        void refreshChangedSetPreviews();
    }

    /**
     * «Remove from the set» (phase G, B; R5): the file leaves its set with no plugin, waiting for a new
     * choice, and keeps its tick — taking a file out of a set says «not with this plugin», not «not at
     * all». Like «Read as» and «Read alone with», it changes how the file is read, never its tick;
     * choosing the set's plugin again puts it back.
     */
    function removeFileFromSet(fileId: string) {
        filePluginOverrides = new Map(filePluginOverrides).set(fileId, '');
        selectedFiles = selectedFiles.map((f) => (f.fileId === fileId ? {...f, pluginCode: ''} : f));
        void refreshChangedSetPreviews();
    }

    function getFileStatus(file: BrimFile): string {
        if (file.parse_is_stale) return 'stale';
        if (file.status === 'parsed') return 'parsed';
        if (file.status === 'failed') return 'error';
        return 'uploaded';
    }

    /** Ask for confirmation before deleting a broker import file (report) from Step 2. */
    function requestDeleteFile(file: BrimFile, brokerId: number) {
        pendingDeleteFile = {fileId: file.file_id, brokerId, fileName: file.filename};
        showDeleteFileConfirm = true;
    }

    /** Delete the pending report server-side, then drop it from local selection + broker map. */
    async function confirmDeleteFile() {
        const target = pendingDeleteFile;
        if (!target) return;
        const affectedSet = allReportSets.find((set) => set.files.some((file) => file.file_id === target.fileId)) ?? null;
        try {
            await zodiosApi.delete_file_api_v1_brokers_import_files__file_id__delete(undefined, {
                params: {file_id: target.fileId},
            });
            selectedFiles = selectedFiles.filter((f) => f.fileId !== target.fileId);
            const map = new Map(brokerFilesMap);
            map.set(
                target.brokerId,
                (map.get(target.brokerId) ?? []).filter((f) => f.file_id !== target.fileId),
            );
            brokerFilesMap = map;
            if (affectedSet) void refreshChangedSetPreviews();
        } catch (e) {
            logLocalError('Delete report failed:', e);
            toasts.error(t('files.deleteFailed'));
        } finally {
            showDeleteFileConfirm = false;
            pendingDeleteFile = null;
        }
    }

    function cancelDeleteFile() {
        showDeleteFileConfirm = false;
        pendingDeleteFile = null;
    }

    // --- Report sets (design §4.1–§4.4) ------------------------------------------------------------

    /**
     * The plugin catalogue, with each plugin's report roles; shared with ImportPluginSelect's cache.
     *
     * Memoised in a plain variable, never read from `$state`: `loadBrokers()` runs inside the
     * open effect, and a reactive read here would make the effect depend on the list it writes
     * after the request — an endless reload whenever the catalogue comes back empty.
     */
    let importPluginsRequest: Promise<BrimPlugin[]> | null = null;

    function ensureImportPlugins(): Promise<BrimPlugin[]> {
        importPluginsRequest ??= loadImportPlugins();
        return importPluginsRequest;
    }

    async function loadImportPlugins(): Promise<BrimPlugin[]> {
        try {
            const plugins = ((await importPluginCatalogue.load()) as BrimPlugin[] | undefined) ?? [];
            importPlugins = plugins;
            return plugins;
        } catch (e) {
            logLocalError('Failed to load import plugins:', e);
            importPluginsRequest = null;
            return [];
        }
    }

    function setRowLabel(set: ReportSetGroup, fileCount: number): string {
        return t('importWizard.reportSet.analyzeRowLabel', {values: {date: formatIsoDay(set.uploadedAt), n: fileCount}});
    }

    /** A combined file of the set was already parsed: the set was analysed before (design §4.3, case C). */
    function isSetAnalysed(set: ReportSetGroup): boolean {
        return combinedFileForSet(set, brokerFilesMap.get(set.brokerId) ?? [])?.status === 'parsed';
    }

    function toggleSetExpanded(key: string) {
        const next = new Set(expandedSets);
        if (next.has(key)) next.delete(key);
        else next.add(key);
        expandedSets = next;
    }

    /** A set is selected or deselected as a whole: its files are read together, through the set's plugin. */
    function toggleSetSelection(set: ReportSetGroup) {
        const ids = new Set(set.files.map((file) => file.file_id));
        const others = selectedFiles.filter((f) => !ids.has(f.fileId));
        if (setSelectionState(set, selectedFileIdSet) !== 'none') {
            selectedFiles = others;
            return;
        }
        selectedFiles = [...others, ...set.files.map((file) => ({fileId: file.file_id, fileName: file.filename, brokerId: set.brokerId, pluginCode: set.pluginCode}))];
        if (setPreviews.get(set.key)?.members !== memberSignature(set)) void previewSet(set);
    }

    /** The members a set preview is asked for: the cache key beside the set's own. */
    function memberSignature(set: ReportSetGroup): string {
        return set.files
            .map((file) => file.file_id)
            .sort()
            .join(',');
    }

    async function previewSet(set: ReportSetGroup): Promise<SetPreviewEntry> {
        const epoch = setPreviewEpoch;
        const members = memberSignature(set);
        setPreviews = new Map(setPreviews).set(set.key, {status: 'loading', preview: setPreviews.get(set.key)?.preview ?? null, members});
        let entry: SetPreviewEntry;
        try {
            // The originals left out of the set (read alone, removed) are named, so the server reads the same set.
            const preview = (await zodiosApi.preview_report_set_api_v1_brokers_import_sets_preview_post(setRequest(set, brokerFilesMap.get(set.brokerId) ?? []))) as BrimSetPreview;
            entry = {status: 'ready', preview, members};
        } catch (e) {
            entry = {status: 'error', preview: null, error: extractErrorMessage(e), members};
        }
        if (epoch === setPreviewEpoch) setPreviews = new Map(setPreviews).set(set.key, entry);
        return entry;
    }

    async function refreshSetPreviews(sets: ReportSetGroup[]) {
        await mapWithConcurrency(sets, async (set) => {
            await previewSet(set);
        });
    }

    /** After a choice changed a set (its plugin, or its members), read again the previews that no longer match. */
    async function refreshChangedSetPreviews() {
        await refreshSetPreviews(allReportSets.filter((set) => setPreviews.get(set.key)?.members !== memberSignature(set)));
    }

    /** Re-read one broker's files; the list also returns files with no broker, which are left out. */
    async function refreshBrokerFiles(brokerId: number) {
        try {
            const files = (await zodiosApi.list_files_api_v1_brokers_import_files_get({queries: {broker_ids: [brokerId]}})) as BrimFile[];
            brokerFilesMap = new Map(brokerFilesMap).set(
                brokerId,
                files.filter((file) => file.target_broker_id === brokerId),
            );
        } catch (e) {
            logLocalError('Failed to reload broker files:', e);
        }
    }

    /**
     * "Upload the missing file": the export joins the same set (same broker, same upload batch)
     * and the card updates; if the set was selected, so is its new file (design §4.1, rule 4).
     */
    async function uploadMissingIntoSet(set: ReportSetGroup, roleCode: string, file: globalThis.File) {
        if (setUploadingRole.has(set.key)) return;
        setUploadingRole = new Map(setUploadingRole).set(set.key, roleCode);
        const wasSelected = setSelectionState(set, selectedFileIdSet) !== 'none';
        try {
            const formData = new FormData();
            formData.append('file', file);
            formData.append('broker_id', String(set.brokerId));
            formData.append('batch_id', set.batchId);
            const result = await trySave(() => axiosInstance.post(`/api/v1/brokers/import/upload`, formData), {toast: false, fallback: t('uploads.uploadFailed'), prefix: file.name});
            if (result.status === 'error') {
                notify({name: 'tx.import.set.upload_failed', detail: {set: set.key, role: roleCode}, toast: {variant: 'error', message: result.message}});
                return;
            }
            const uploaded = result.data?.data as BrimFile | undefined;
            await refreshBrokerFiles(set.brokerId);
            if (wasSelected && uploaded?.file_id && !selectedFileIdSet.has(uploaded.file_id) && setPluginFor(uploaded, setPluginInfos) === set.pluginCode) {
                selectedFiles = [...selectedFiles, {fileId: uploaded.file_id, fileName: uploaded.filename, brokerId: set.brokerId, pluginCode: set.pluginCode}];
            }
            // The set as it is now, with its new file: the one before the upload would name that file as left out.
            await previewSet(allReportSets.find((current) => current.key === set.key) ?? set);
            notify({name: 'tx.import.set.file_added', detail: {set: set.key, role: roleCode, fileId: uploaded?.file_id ?? null}});
        } finally {
            const next = new Map(setUploadingRole);
            next.delete(set.key);
            setUploadingRole = next;
        }
    }

    /** The missing exports of the sets this session uploaded, from their previews. */
    async function collectStep1SetWarnings(): Promise<Step1SetWarning[]> {
        const plugins = (await ensureImportPlugins()) as unknown as SetPluginInfo[];
        const byBroker = new Map<number, BrimFile[]>();
        for (const entry of pendingFiles()) {
            if (entry.status !== 'uploaded' || !entry.serverInfo || entry.brokerId === null) continue;
            byBroker.set(entry.brokerId, [...(byBroker.get(entry.brokerId) ?? []), entry.serverInfo]);
        }
        const sets = [...byBroker].flatMap(([brokerId, files]) => groupBrokerFiles(brokerId, files, plugins).sets);
        const warnings: Step1SetWarning[] = [];
        await mapWithConcurrency(sets, async (set) => {
            const entry = await previewSet(set);
            if (entry.status !== 'ready' || !entry.preview || entry.preview.complete) return;
            const plugin = plugins.find((p) => p.code === set.pluginCode);
            for (const missing of entry.preview.missing ?? []) {
                const role = plugin?.report_roles?.find((r) => r.code === missing.role);
                warnings.push({
                    key: `${set.key}:${missing.role}`,
                    pluginCode: set.pluginCode,
                    pluginName: plugin ? brimPluginName(plugin, t) : set.pluginCode,
                    docsUrl: plugin?.docs_url ?? null,
                    roleCode: missing.role,
                    roleLabel: translateOr(t, `importWizard.reportSet.roleName.${missing.role}`, role?.description ?? missing.role),
                    extensions: (role?.extensions ?? []).map((ext) => ext.replace(/^\./, '').toUpperCase()).join(', '),
                    start: missing.start ? String(missing.start) : null,
                    end: missing.end ? String(missing.end) : null,
                });
            }
        });
        warnings.sort((a, b) => a.key.localeCompare(b.key));
        return warnings;
    }

    /** Back to step 1: what was ticked in step 2 is chosen again. */
    function clearSelection() {
        selectedFiles = [];
    }

    function reset() {
        selectedFiles = [];
        brokerFilesMap = new Map();
        brokerFilesLoading = false;
        expandedBrokers = new Set();
        filePluginOverrides = new Map();
        setPreviewEpoch += 1;
        setPreviews = new Map();
        expandedSets = new Set();
        setUploadingRole = new Map();
    }

    return {
        get selectedFiles() {
            return selectedFiles;
        },
        get brokerFilesMap() {
            return brokerFilesMap;
        },
        get brokerFilesLoading() {
            return brokerFilesLoading;
        },
        get showDeleteFileConfirm() {
            return showDeleteFileConfirm;
        },
        get pendingDeleteFile() {
            return pendingDeleteFile;
        },
        get expandedBrokers() {
            return expandedBrokers;
        },
        get setPreviews() {
            return setPreviews;
        },
        get expandedSets() {
            return expandedSets;
        },
        get setUploadingRole() {
            return setUploadingRole;
        },
        get setPluginInfos() {
            return setPluginInfos;
        },
        get brokerSetGroups() {
            return brokerSetGroups;
        },
        get allReportSets() {
            return allReportSets;
        },
        get selectedFileIdSet() {
            return selectedFileIdSet;
        },
        get parseUnits() {
            return parseUnits;
        },
        get ungroupedFiles() {
            return ungroupedFiles;
        },
        get setBlockReason() {
            return setBlockReason;
        },
        get selectedSetCount() {
            return selectedSetCount;
        },
        get setPreviewsLoading() {
            return setPreviewsLoading;
        },
        get step2CanParse() {
            return step2CanParse;
        },
        loadBrokerFiles,
        toggleBrokerExpand,
        handleSelectionChange,
        updateFilePlugin,
        readSetAs,
        readFileAlone,
        removeFileFromSet,
        getFileStatus,
        requestDeleteFile,
        confirmDeleteFile,
        cancelDeleteFile,
        ensureImportPlugins,
        setRowLabel,
        isSetAnalysed,
        toggleSetExpanded,
        toggleSetSelection,
        uploadMissingIntoSet,
        collectStep1SetWarnings,
        clearSelection,
        reset,
    };
}
