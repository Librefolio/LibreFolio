/**
 * Step 1 of the import wizard: the files picked, the broker of each, their upload, and the question asked when a file's
 * broker cannot read it with its default import plugin. The wizard keeps what happens after: the report sets and the
 * move to the next step.
 */
import {axiosInstance, zodiosApi} from '$lib/api';
import type FileUploader from '$lib/components/ui/media/FileUploader.svelte';
import {findDefaultPluginMismatch, resolveParseRefusalMessage, type ParseRefusal} from '$lib/features/transactions/import/defaultPluginCheck';
import type {BrokerMismatchBroker, BrokerMismatchPlugin, BrokerMismatchTarget} from '$lib/features/transactions/import/ImportBrokerMismatchModal.svelte';
import {mapWithConcurrency} from '$lib/features/transactions/import/requestConcurrency';
import type {BrokerInfo} from '$lib/stores/reference/brokerStore';
import type {BrimFile, BrimPlugin} from '$lib/types';
import {isFallbackPlugin} from '$lib/utils/brim/pluginKind';
import {brimPluginName} from '$lib/utils/brim/pluginText';
import {generateUUID} from '$lib/utils/core/uuid';
import {storageLimitNumbersOfError, type StorageLimitNumbers} from '$lib/utils/files/storageLimit';
import {trySave} from '$lib/utils/trySave';
import type {PendingFileEntry} from './wizardTypes';

const ALLOWED_EXTENSIONS = ['.csv', '.xlsx', '.xls'];

export interface UploadFlowDeps {
    /** The component's translator, read at every call so a language change is picked up. */
    t: (key: string, options?: {values?: Record<string, any>}) => string;
    brokers: () => BrokerInfo[];
    open: () => boolean;
    ensureImportPlugins: () => Promise<BrimPlugin[]>;
}

export function createUploadFlow({t, brokers, open, ensureImportPlugins}: UploadFlowDeps) {
    let pendingFiles = $state<PendingFileEntry[]>([]);
    let globalBrokerId = $state<number | null>(null);
    let uploading = $state(false);
    let uploadError = $state<string | null>(null);
    /** C9-1: the space limit refused an upload of step 1: said on that step, which the wizard does not leave. */
    let uploadRefusal = $state<StorageLimitNumbers | null>(null);
    let fileUploaderRef: FileUploader | undefined = $state(undefined);
    let dropZoneExpanded = $state(true); // T2: collapsible drop zone

    /**
     * One upload batch per wizard session: the files uploaded together form a report set
     * (design D-S22), and an export dropped after the "missing export" warning joins that set.
     */
    let uploadBatchId = $state(generateUUID());

    // --- Files picked, stored locally, uploaded on Next --------------------------------------------

    function validateExtension(filename: string): boolean {
        const ext = '.' + (filename.split('.').pop()?.toLowerCase() ?? '');
        return ALLOWED_EXTENSIONS.includes(ext);
    }

    function handleFilesChanged({files}: {files: globalThis.File[]}) {
        if (!files?.length) return;

        const existingNames = new Set(pendingFiles.map((f) => f.fileName));
        for (const file of files) {
            if (existingNames.has(file.name)) continue;

            if (!validateExtension(file.name)) {
                const ext = '.' + (file.name.split('.').pop() ?? '');
                pendingFiles = [
                    ...pendingFiles,
                    {
                        id: generateUUID(),
                        file,
                        fileName: file.name,
                        brokerId: globalBrokerId,
                        status: 'error',
                        errorMessage: t('importWizard.extensionError', {values: {ext}}),
                    },
                ];
            } else {
                pendingFiles = [
                    ...pendingFiles,
                    {
                        id: generateUUID(),
                        file,
                        fileName: file.name,
                        brokerId: globalBrokerId,
                        status: 'pending',
                    },
                ];
            }
        }

        fileUploaderRef?.clearFiles();
        // T2: collapse drop zone after adding files
        dropZoneExpanded = false;
    }

    // Uploads run in parallel, bounded: the browser will not open unlimited connections and
    // the rest of the app still needs some. Each file writes its own row by id, so completion
    // order is irrelevant — see requestConcurrency.ts.
    async function uploadAllPendingFiles() {
        const toUpload = pendingFiles.filter((f) => f.status === 'pending' && f.brokerId !== null);
        if (toUpload.length === 0) return;

        uploading = true;
        uploadError = null;
        uploadRefusal = null;
        // The files of one wizard session form one report set: they share the session's batch id.
        const batchId = uploadBatchId;

        await mapWithConcurrency(toUpload, async (entry) => {
            pendingFiles = pendingFiles.map((f) => (f.id === entry.id ? {...f, status: 'uploading'} : f));

            const formData = new FormData();
            formData.append('file', entry.file);
            formData.append('broker_id', String(entry.brokerId));
            formData.append('batch_id', batchId);
            if (entry.fileName !== entry.file.name) {
                formData.append('custom_filename', entry.fileName);
            }
            const result = await trySave(() => axiosInstance.post(`/api/v1/brokers/import/upload`, formData), {
                toast: false,
                fallback: t('uploads.uploadFailed'),
                prefix: entry.fileName,
                onError: (error) => {
                    uploadRefusal = storageLimitNumbersOfError(error) ?? uploadRefusal;
                },
            });

            if (result.status === 'error') {
                pendingFiles = pendingFiles.map((f) => (f.id === entry.id ? {...f, status: 'error', errorMessage: result.message, uploadFailed: true} : f));
            } else {
                const serverInfo = result.data?.data as BrimFile | undefined;
                const serverFileId = serverInfo?.file_id ?? generateUUID();
                pendingFiles = pendingFiles.map((f) => (f.id === entry.id ? {...f, status: 'uploaded', serverFileId, serverInfo} : f));
            }
        });

        uploading = false;
    }

    // --- A file its broker's default import plugin cannot read ------------------------------------

    type MismatchChoice = {action: 'move'; brokerId: number} | {action: 'keep'} | {action: 'remove'};

    interface MismatchPrompt {
        entryId: string;
        fileName: string;
        broker: BrokerMismatchBroker;
        defaultPlugin: BrokerMismatchPlugin;
        reason: string | null;
        targets: BrokerMismatchTarget[];
        readerNames: string[];
        current: number;
        total: number;
    }

    let mismatchPrompt = $state<MismatchPrompt | null>(null);
    let mismatchBusy = $state(false);
    let mismatchAnswer: ((choice: MismatchChoice) => void) | null = null;

    function askMismatch(prompt: MismatchPrompt): Promise<MismatchChoice> {
        return new Promise((resolve) => {
            mismatchAnswer = resolve;
            mismatchPrompt = prompt;
        });
    }

    function answerMismatch(choice: MismatchChoice) {
        const answer = mismatchAnswer;
        mismatchAnswer = null;
        answer?.(choice);
    }

    /** The default plugin's reason in the UI language; a reason that cannot be fetched is left out, the prompt still says where the file belongs. */
    async function fetchRefusalReason(fileId: string, pluginCode: string): Promise<string | null> {
        try {
            const check = await zodiosApi.check_file_plugin_api_v1_brokers_import_files__file_id__plugin_check_get({params: {file_id: fileId}, queries: {plugin_code: pluginCode}});
            // The generated TS type adds an impossible array branch to an optional object (anyOf + null); the zod schema has validated the real shape.
            const refusal = check.refusal as ParseRefusal | null | undefined;
            return refusal ? resolveParseRefusalMessage(refusal, t) : null;
        } catch {
            return null;
        }
    }

    /**
     * Right after an upload, a file that its broker's default import plugin cannot read was
     * probably assigned to the wrong broker: without this, `pickBestPlugin` would quietly import it
     * there with another plugin. One prompt per such file, in upload order: move it to a broker
     * whose default plugin reads it, keep it, or remove it. A broker without a default plugin is
     * never questioned.
     */
    async function reviewDefaultPluginMismatches(entryIds: Set<string>): Promise<void> {
        const plugins = await ensureImportPlugins();
        const pluginName = (code: string) => brimPluginName({code, name: plugins.find((p) => p.code === code)?.name}, t);
        const pluginView = (code: string): BrokerMismatchPlugin => ({code, name: pluginName(code), iconUrl: (plugins.find((p) => p.code === code)?.icon_url as string | null | undefined) ?? null});
        const brokerView = (id: number): BrokerMismatchBroker => {
            const broker = brokers().find((b) => b.id === id);
            return {id, name: broker?.name ?? String(id), iconUrl: broker?.icon_url ?? null, portalIconUrl: broker?.portal_icon_url ?? null, pluginCode: broker?.default_import_plugin ?? null};
        };
        const options = {
            reportSetPlugins: new Set(plugins.filter((p) => (p.report_roles ?? []).length > 0).map((p) => p.code)),
            fallbackPlugins: new Set(plugins.filter(isFallbackPlugin).map((p) => p.code)),
        };
        const found = pendingFiles.flatMap((entry) => {
            if (!entryIds.has(entry.id) || entry.status !== 'uploaded' || !entry.serverFileId || entry.brokerId === null) return [];
            const mismatch = findDefaultPluginMismatch(entry.serverInfo?.compatible_plugins as string[] | undefined, entry.brokerId, brokers(), options);
            return mismatch ? [{entryId: entry.id, fileId: entry.serverFileId, fileName: entry.fileName, mismatch}] : [];
        });
        for (const [position, {entryId, fileId, fileName, mismatch}] of found.entries()) {
            if (!open()) break;
            const reason = await fetchRefusalReason(fileId, mismatch.defaultPlugin);
            const choice = await askMismatch({
                entryId,
                fileName,
                broker: brokerView(mismatch.brokerId),
                defaultPlugin: pluginView(mismatch.defaultPlugin),
                reason,
                targets: mismatch.targets.map((target) => ({...brokerView(target.id), name: target.name, plugin: pluginView(target.pluginCode)})),
                readerNames: mismatch.readers.map(pluginName),
                current: position + 1,
                total: found.length,
            });
            mismatchBusy = true;
            if (choice.action === 'move') await moveUploadedFile(entryId, choice.brokerId);
            else if (choice.action === 'remove') await removeUploadedFile(entryId);
            mismatchBusy = false;
            mismatchPrompt = null;
        }
    }

    /** Upload the same file to `brokerId`, in this session's batch, then delete the copy in the wrong broker. */
    async function moveUploadedFile(entryId: string, brokerId: number): Promise<void> {
        const entry = pendingFiles.find((f) => f.id === entryId);
        if (!entry?.serverFileId) return;
        const formData = new FormData();
        formData.append('file', entry.file);
        formData.append('broker_id', String(brokerId));
        formData.append('batch_id', uploadBatchId);
        if (entry.fileName !== entry.file.name) {
            formData.append('custom_filename', entry.fileName);
        }
        const uploaded = await trySave(() => axiosInstance.post(`/api/v1/brokers/import/upload`, formData), {fallback: t('importWizard.brokerMismatch.moveFailed'), prefix: entry.fileName});
        const serverInfo = uploaded.status === 'success' ? (uploaded.data?.data as BrimFile | undefined) : undefined;
        if (!serverInfo?.file_id) return;
        const oldFileId = entry.serverFileId;
        // The entry follows the moved file even when the old copy cannot be deleted: the error says so, and Files can remove it.
        pendingFiles = pendingFiles.map((f) => (f.id === entryId ? {...f, brokerId, serverFileId: serverInfo.file_id, serverInfo} : f));
        await trySave(() => zodiosApi.delete_file_api_v1_brokers_import_files__file_id__delete(undefined, {params: {file_id: oldFileId}}), {fallback: t('importWizard.brokerMismatch.removeFailed'), prefix: entry.fileName});
    }

    async function removeUploadedFile(entryId: string): Promise<void> {
        const entry = pendingFiles.find((f) => f.id === entryId);
        if (!entry?.serverFileId) return;
        const fileId = entry.serverFileId;
        const removed = await trySave(() => zodiosApi.delete_file_api_v1_brokers_import_files__file_id__delete(undefined, {params: {file_id: fileId}}), {fallback: t('importWizard.brokerMismatch.removeFailed'), prefix: entry.fileName});
        if (removed.status === 'success') removePendingFileById(entryId);
    }

    function clearAllPendingFiles() {
        pendingFiles = [];
        dropZoneExpanded = true;
    }

    function onGlobalBrokerChange(brokerId: number | null) {
        globalBrokerId = brokerId;
        if (brokerId) {
            pendingFiles = pendingFiles.map((f) => (f.brokerId === null ? {...f, brokerId} : f));
        }
    }

    function onFileBrokerChange(fileId: string, brokerId: number | null) {
        pendingFiles = pendingFiles.map((f) => (f.id === fileId ? {...f, brokerId} : f));
    }

    function renamePendingFile(fileId: string, newName: string) {
        if (!newName.trim()) return;
        pendingFiles = pendingFiles.map((f) => (f.id === fileId ? {...f, fileName: newName} : f));
    }

    function removePendingFileById(fileId: string) {
        pendingFiles = pendingFiles.filter((f) => f.id !== fileId);
        if (pendingFiles.length === 0) dropZoneExpanded = true;
    }

    function removePendingFilesByIds(ids: string[]) {
        const idSet = new Set(ids);
        pendingFiles = pendingFiles.filter((f) => !idSet.has(f.id));
        if (pendingFiles.length === 0) dropZoneExpanded = true;
    }

    /** A file a refusal left behind is sent again with the next Continue. */
    function retryRefusedUploads() {
        pendingFiles = pendingFiles.map((f) => (f.status === 'error' && f.uploadFailed === true ? {...f, status: 'pending', errorMessage: undefined, uploadFailed: false} : f));
    }

    function reset() {
        pendingFiles = [];
        globalBrokerId = null;
        uploading = false;
        uploadError = null;
        uploadRefusal = null;
        dropZoneExpanded = true;
        // A prompt left open by a closed wizard answers "keep": nothing is moved or removed behind the user's back.
        answerMismatch({action: 'keep'});
        mismatchPrompt = null;
        mismatchBusy = false;
        uploadBatchId = generateUUID();
    }

    return {
        get pendingFiles() {
            return pendingFiles;
        },
        get globalBrokerId() {
            return globalBrokerId;
        },
        set globalBrokerId(value: number | null) {
            globalBrokerId = value;
        },
        get uploading() {
            return uploading;
        },
        get uploadError() {
            return uploadError;
        },
        set uploadError(value: string | null) {
            uploadError = value;
        },
        get uploadRefusal() {
            return uploadRefusal;
        },
        get fileUploaderRef() {
            return fileUploaderRef;
        },
        set fileUploaderRef(value: FileUploader | undefined) {
            fileUploaderRef = value;
        },
        get dropZoneExpanded() {
            return dropZoneExpanded;
        },
        set dropZoneExpanded(value: boolean) {
            dropZoneExpanded = value;
        },
        get mismatchPrompt() {
            return mismatchPrompt;
        },
        get mismatchBusy() {
            return mismatchBusy;
        },
        handleFilesChanged,
        uploadAllPendingFiles,
        retryRefusedUploads,
        reviewDefaultPluginMismatches,
        answerMismatch,
        clearAllPendingFiles,
        onGlobalBrokerChange,
        onFileBrokerChange,
        renamePendingFile,
        removePendingFileById,
        removePendingFilesByIds,
        reset,
    };
}
