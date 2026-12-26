<!--
  ImportWizardModal.svelte — Phase 07 Part 5 v5 M3

  Wide 4-step wizard for importing broker report files into BulkModal.
  Step 1: Upload files (broker-independent) & assign broker per-file
  Step 2: Select existing broker files to parse (DataTable per broker, per-file plugin)
  Step 3: Parse engine — sequential parse with progress, results DataTable, detail modal
  Step 4: Review & Import — asset resolution + TX selection + handoff to BulkModal
-->
<script lang="ts">
    import {onDestroy} from 'svelte';
    import {_ as t} from '$lib/i18n';
    import {Trash2} from 'lucide-svelte';
    import {isOutsideClick} from '$lib/utils/core/clickOutside';
    import {getAssetInfo} from '$lib/stores/reference/assetStore';
    import {isFakeAssetId} from '$lib/features/transactions/import/isFakeAssetId';
    import AssetModal from '$lib/features/assets/AssetModal.svelte';
    import {groupSignature} from '$lib/features/assets/assetGrouping';

    import ModalBase from '$lib/components/ui/modals/ModalBase.svelte';
    import Button from '$lib/components/ui/button/Button.svelte';
    import CloseButton from '$lib/components/ui/button/CloseButton.svelte';
    import ConfirmModal from '$lib/components/ui/modals/ConfirmModal.svelte';
    import BrokerModal from '$lib/features/brokers/BrokerModal.svelte';
    import FilePreviewModal from '$lib/features/files/FilePreviewModal.svelte';
    import ImportAssetCreateModals from '$lib/features/transactions/import/ImportAssetCreateModals.svelte';
    import ParseDetailModal from '$lib/features/transactions/import/ParseDetailModal.svelte';
    import ImportBrokerMismatchModal from '$lib/features/transactions/import/ImportBrokerMismatchModal.svelte';
    import DataTable from '$lib/components/table/DataTable.svelte';
    import type {ColumnDef, RowAction} from '$lib/components/table/types';
    import {noticeCounts, noticeSections} from '$lib/features/transactions/import/importNotices';
    import FixFlaggedStep from '$lib/features/transactions/import/FixFlaggedStep.svelte';
    import AssetGroupStep from '$lib/features/transactions/import/AssetGroupStep.svelte';
    import GapFixStep from '$lib/features/transactions/import/GapFixStep.svelte';
    import AssetMergeModal from '$lib/features/assets/AssetMergeModal.svelte';
    import TransactionCompareModal from '$lib/features/transactions/import/TransactionCompareModal.svelte';
    import type {ImportTodo} from '$lib/features/transactions/txPayloadHelpers';
    import {type DuplicateGroup, type MergedTx, type AssetResolution} from '$lib/features/transactions/import/importTypes';
    import {buildMergedTransactions} from '$lib/features/transactions/import/importMerge';
    import {resolutionLabel as resolutionLabelPure} from '$lib/features/transactions/import/importResolutionHelpers';
    import {formatIsoDay} from '$lib/features/transactions/import/importReportSets';
    import {resolveBrokerName} from '$lib/features/brokers/lots/lotChartShared';

    import type {TransactionCreateItem, BrimFile} from '$lib/types';
    import type {PendingFileEntry, Step1SetWarning} from './wizardTypes';
    import {buildPendingFileColumns} from './uploadColumns';
    import {buildBrokerFileColumns} from './brokerFileColumns';
    import {buildAnalyzeColumns, buildAnalyzeRowActions} from './analyzeColumns';
    import {buildResolverMemberColumns} from './duplicateColumns';
    import {duplicateGroupTitle, duplicateTierBadgeClass, duplicateTierPanels, marqueeDescendants, similarityLabelKey} from './duplicateViews';
    import ImportWarningConfirm from './ImportWarningConfirm.svelte';
    import ImportIdentifierPrompt from './ImportIdentifierPrompt.svelte';
    import {createAssetGroupingState} from './assetGroupingState.svelte';
    import {createAssetInspector} from './assetInspector.svelte';
    import {createAssetResolution} from './assetResolution.svelte';
    import {createCompareFlow} from './compareFlow.svelte';
    import {createGapFixFlow} from './gapFixFlow.svelte';
    import {createDuplicatesState} from './duplicatesState.svelte';
    import {createFixStep} from './fixStep.svelte';
    import {createIdentifierPrompt} from './identifierPrompt.svelte';
    import {createImportHandOver} from './importHandOver.svelte';
    import {createReportSetFlow} from './reportSetFlow.svelte';
    import {createReviewState} from './reviewState.svelte';
    import {createParseEngine} from './parseEngine.svelte';
    import {createUploadFlow} from './uploadFlow.svelte';
    import {createWizardGuide} from './wizardGuide.svelte';
    import {createWizardSteps} from './wizardSteps.svelte';
    import {createFilePreview} from '$lib/features/files/filePreview.svelte';
    import {createFxMarketLookup} from '$lib/features/fx/fxMarketLookup';
    import {createBrokerEditing} from './brokerEditing.svelte';
    import BrokerListNotice from '$lib/features/brokers/BrokerListNotice.svelte';
    import UploadStep from './UploadStep.svelte';
    import SelectFilesStep from './SelectFilesStep.svelte';
    import AnalyzeStep from './AnalyzeStep.svelte';
    import DuplicatesStep from './DuplicatesStep.svelte';
    import ReviewStep from './ReviewStep.svelte';
    import WizardFooter from './WizardFooter.svelte';
    import WizardStepper from './WizardStepper.svelte';

    // =========================================================================
    // Props
    // =========================================================================

    interface Props {
        open: boolean;
        zIndex?: number;
        /** Pre-populates the global broker selector (Step 1) when opened from a
         *  broker-scoped page — still editable, still per-file overridable. */
        defaultBrokerId?: number | null;
        pendingCreateTransactions?: TransactionCreateItem[];
        /** DB transaction ids marked for deletion in the parent bulk editor. DB-duplicate
         *  matches against these ids are dropped, so a re-imported row matching only
         *  to-be-deleted rows is no longer flagged as a duplicate. */
        pendingDeleteTxIds?: number[];
        onClose: () => void;
        onImportBatch: (creates: Array<{tx: TransactionCreateItem; todos: ImportTodo[]}>, guideProgress?: {current: number; total: number}) => void;
    }

    let {open, zIndex = 70, defaultBrokerId = null, pendingCreateTransactions = [], pendingDeleteTxIds = [], onClose, onImportBatch}: Props = $props();

    // =========================================================================
    // Step 1 State — Upload & Assign Broker
    // =========================================================================

    const preview = createFilePreview({zIndex: () => zIndex, t: (key, options) => $t(key, options)});
    const {openPreview, loadPreview, closePreviewModal} = preview;
    const fxRates = createFxMarketLookup();

    const upload = createUploadFlow({t: (key, options) => $t(key, options), brokers: () => brokers, open: () => open, ensureImportPlugins: () => ensureImportPlugins()});
    const {handleFilesChanged, answerMismatch, clearAllPendingFiles, onGlobalBrokerChange, onFileBrokerChange, renamePendingFile, removePendingFileById, removePendingFilesByIds} = upload;
    const pendingFiles = $derived(upload.pendingFiles);
    const uploading = $derived(upload.uploading);
    const uploadRefusal = $derived(upload.uploadRefusal);
    const mismatchPrompt = $derived(upload.mismatchPrompt);
    const mismatchBusy = $derived(upload.mismatchBusy);
    let dropZoneContainerRef: HTMLDivElement | undefined = $state(undefined);

    let step1SetWarnings = $state<Step1SetWarning[]>([]);

    // T1/R3: click outside drop zone → collapse if files exist. Not while a set warning asks
    // for its missing export: collapsing on the mousedown of Next resized the modal under the
    // pointer, and the click that should have moved on was lost.
    $effect(() => {
        if (!upload.dropZoneExpanded || pendingFiles.length === 0 || step1SetWarnings.length > 0) return;
        function handleClickOutside(e: MouseEvent) {
            if (isOutsideClick(e.target, (el) => !dropZoneContainerRef || dropZoneContainerRef.contains(el))) {
                upload.dropZoneExpanded = false;
            }
        }
        // Delay listener to avoid collapsing from the same click that opened it
        const timer = setTimeout(() => document.addEventListener('mousedown', handleClickOutside), 0);
        return () => {
            clearTimeout(timer);
            document.removeEventListener('mousedown', handleClickOutside);
        };
    });

    // Step 1 validation: all files must have broker assigned (or no files = ok to proceed)
    // A file whose upload was refused (the space limit, C9-1) is sent again by Continue: it does not stop the step.
    let step1CanProceed = $derived(pendingFiles.length === 0 || pendingFiles.every((f) => f.brokerId !== null && (f.status !== 'error' || f.uploadFailed === true)));
    let step1HasUnassigned = $derived(pendingFiles.some((f) => f.brokerId === null && f.status !== 'error'));
    let step1ValidCount = $derived(pendingFiles.filter((f) => f.status !== 'error' || f.uploadFailed === true).length);
    let step1SelectedIds = $state<string[]>([]);
    let step1TableRef: DataTable<PendingFileEntry> | undefined = $state(undefined);

    // =========================================================================
    // Step 2 State — files per broker, selection, report sets (reportSetFlow.svelte.ts)
    // =========================================================================

    const reportSets = createReportSetFlow({t: (key, options) => $t(key, options), brokers: () => brokers, pendingFiles: () => pendingFiles});
    const {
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
        isSetAnalysed,
        toggleSetExpanded,
        toggleSetSelection,
        uploadMissingIntoSet,
        collectStep1SetWarnings,
    } = reportSets;
    const selectedFiles = $derived(reportSets.selectedFiles);
    const brokerFilesMap = $derived(reportSets.brokerFilesMap);
    const brokerFilesLoading = $derived(reportSets.brokerFilesLoading);
    const showDeleteFileConfirm = $derived(reportSets.showDeleteFileConfirm);
    const pendingDeleteFile = $derived(reportSets.pendingDeleteFile);
    const expandedBrokers = $derived(reportSets.expandedBrokers);
    const setPreviews = $derived(reportSets.setPreviews);
    const expandedSets = $derived(reportSets.expandedSets);
    const setUploadingRole = $derived(reportSets.setUploadingRole);
    const setPluginInfos = $derived(reportSets.setPluginInfos);
    const brokerSetGroups = $derived(reportSets.brokerSetGroups);
    const allReportSets = $derived(reportSets.allReportSets);
    const selectedFileIdSet = $derived(reportSets.selectedFileIdSet);
    const parseUnits = $derived(reportSets.parseUnits);
    const ungroupedFiles = $derived(reportSets.ungroupedFiles);
    const setBlockReason = $derived(reportSets.setBlockReason);
    const selectedSetCount = $derived(reportSets.selectedSetCount);
    const setPreviewsLoading = $derived(reportSets.setPreviewsLoading);
    const step2CanParse = $derived(reportSets.step2CanParse);

    // =========================================================================
    // Step 3 State — parse results and their outcome (parseEngine.svelte.ts)
    // =========================================================================

    const parse = createParseEngine({
        t: (key, options) => $t(key, options),
        brokers: () => brokers,
        brokerName: getBrokerName,
        brokerFilesMap: () => brokerFilesMap,
        selectedFiles: () => selectedFiles,
        parseUnits: () => parseUnits,
        setRowLabel: reportSets.setRowLabel,
        mergedTransactions: () => mergedTransactions,
        assetResolutions: () => assetResolutions,
        clearReview: clearReviewForFreshParse,
        syncDuplicateFilePriority: () => duplicates.syncDuplicateFilePriority(),
        mergeAllTransactions,
    });
    const {initParseResults, doParseAll, handleReparse, openParseDetail, closeParseDetail, reparseSingleFile, heldImportPlugins} = parse;
    const parseResults = $derived(parse.parseResults);
    const usingCachedResults = $derived(parse.usingCachedResults);
    const showParseDetail = $derived(parse.showParseDetail);
    const parseDetailResult = $derived(parse.parseDetailResult);
    const parseCompletedCount = $derived(parse.parseCompletedCount);
    const parseTotalCount = $derived(parse.parseTotalCount);
    const parseDone = $derived(parse.parseDone);
    const parseHasSuccess = $derived(parse.parseHasSuccess);
    const parseHasErrors = $derived(parse.parseHasErrors);
    const parseFailures = $derived(parse.parseFailures);
    const parseParsing = $derived(parse.parseParsing);
    const step3CanContinue = $derived(parse.step3CanContinue);
    const parseState = $derived(parse.parseState);
    const parseAggregateStats = $derived(parse.parseAggregateStats);

    // =========================================================================
    // Merged rows: resolution, duplicates, corrections, review
    // =========================================================================

    let mergedTransactions = $state<MergedTx[]>([]);
    // Asset resolution and the questions about its codes (assetResolution.svelte.ts, identifierPrompt.svelte.ts)
    const resolution = createAssetResolution({
        t: (key, options) => $t(key, options),
        open: () => open,
        wizardDataEpoch: () => wizardDataEpoch,
        onBindingChanged: () => (duplicates.duplicateRecheckDone = false),
        reselectImportableRows: () => review.reselectImportableRows(),
    });
    const {resolveAsset, clearResolution, openMergeFromCard, onCardMerged, closeMerge, refreshCandidates, manualAssetSelections} = resolution;
    const assetResolutions = $derived(resolution.assetResolutions);
    const candidatesRefreshing = $derived(resolution.candidatesRefreshing);
    const candidatesError = $derived(resolution.candidatesError);
    const mergeSourceAsset = $derived(resolution.mergeSourceAsset);
    const identifierPrompt = createIdentifierPrompt({t: (key, options) => $t(key, options), assetResolutions: () => assetResolutions, resolveAsset, clearResolution, refreshCandidates});
    const {startCreateAsset, confirmCreatePrimary, reuseExistingForCreate, resolveAssetManual, checkAndPromptIdentifier, confirmAddIdentifier, cancelAddIdentifier, skipAddIdentifier} = identifierPrompt;
    let wizardDataEpoch = 0;
    /** The per-file remap of the last merge: the gap-fix maps the truth positions through it. */
    let mergeFakeRemapByFile = new Map<string, Map<number, number>>();
    const gapFix = createGapFixFlow({
        t: (key, options) => $t(key, options),
        brokers: () => brokers,
        mergeFakeRemapByFile: () => mergeFakeRemapByFile,
        assetGroups: () => grouping.groups,
        assetResolutions: () => assetResolutions,
        pendingCreateTransactions: () => pendingCreateTransactions,
        pendingDeleteTxIds: () => pendingDeleteTxIds,
        buildFinalTxList: () => review.buildFinalTxList(),
        handOffToEditor: (creates) => handOver.handOffToEditor(creates),
        importPreparing: () => handOver.importPreparing,
    });
    const {clearGapFix, gapFixBrokerName, toggleGapFixProposal, setGapFixProposals, handleGapFixContinue} = gapFix;
    /** "Align with the bank" (report sets): the view of the last gap-fix, and the corrections the user keeps. */
    const gapFixView = $derived(gapFix.gapFixView);
    const gapFixSelected = $derived(gapFix.gapFixSelected);
    const gapFixSelectedTotal = $derived(gapFix.gapFixSelectedTotal);

    function invalidateCandidateRequests() {
        wizardDataEpoch += 1;
        resolution.invalidate();
        steps.invalidate();
        duplicates.invalidate();
    }

    onDestroy(invalidateCandidateRequests);

    /** Step «assets» (assetGroupingState.svelte.ts): one resolution per security, and the user's partition of them. */
    const grouping = createAssetGroupingState({
        parseResults: () => parseResults,
        mergedTransactions: () => mergedTransactions,
        assetResolutions: () => assetResolutions,
        resolutionLabel,
        remerge: mergeAllTransactions,
    });
    /** The duplicates: the groups, the resolver and the recheck against the database (duplicatesState.svelte.ts). */
    const duplicates = createDuplicatesState({
        open: () => open,
        wizardDataEpoch: () => wizardDataEpoch,
        mergedTransactions: () => mergedTransactions,
        setMergedTransactions: (rows) => (mergedTransactions = rows),
        parseResults: () => parseResults,
        assetResolutions: () => assetResolutions,
        brokers: () => brokers,
        pendingCreateTransactions: () => pendingCreateTransactions,
        pendingDeleteTxIds: () => pendingDeleteTxIds,
        isBeforeHistory: (mt) => review.isBeforeHistory(mt),
    });
    const {
        syncDuplicateFilePriority,
        defaultKeeperIndices,
        resolverHasManualChoice,
        resolverSelectionFor,
        applyDuplicateResolverChoice,
        resetDuplicateResolverChoice,
        reapplyResolverGroups,
        rebuildDuplicateGroups,
        refreshDuplicateReport,
        startPriorityResize,
        toggleDuplicateGroup,
        toggleDuplicateTier,
        recalcResolverDefaults,
        resolverGroupMembers,
        applyLotCompareKeep,
    } = duplicates;
    const duplicateGroups = $derived(duplicates.duplicateGroups);
    const duplicatePriorityWidth = $derived(duplicates.duplicatePriorityWidth);
    const expandedDuplicateGroupKeys = $derived(duplicates.expandedDuplicateGroupKeys);
    const expandedDuplicateTiers = $derived(duplicates.expandedDuplicateTiers);
    const duplicateRecheckRunning = $derived(duplicates.duplicateRecheckRunning);
    const duplicateRecheckError = $derived(duplicates.duplicateRecheckError);
    const duplicateRecheckDone = $derived(duplicates.duplicateRecheckDone);

    /** The «fix flagged rows» step: the decisions, the snapshots and the corrections (fixStep.svelte.ts). */
    const fix = createFixStep({
        mergedTransactions: () => mergedTransactions,
        setMergedTransactions: (rows) => (mergedTransactions = rows),
        isBeforeHistory: (mt) => review.isBeforeHistory(mt),
    });
    const {toggleFixRow, applyFixToRow, acceptPluginFallback, reopenFixRow, acceptAllPluginFallbacks, resetFixRow, resetAllFixRows} = fix;
    const fixStepRows = $derived(fix.fixStepRows);
    const fixStepPendingCount = $derived(fix.fixStepPendingCount);
    const fixExpandedIndices = $derived(fix.fixExpandedIndices);
    const fixCreatedAssets = $derived(fix.fixCreatedAssets);
    /** Step «review» (reviewState.svelte.ts): which rows it shows and hands over, its counts, its columns and its ticks. */
    const review = createReviewState({
        t: (key, options) => $t(key, options),
        mergedTransactions: () => mergedTransactions,
        setMergedTransactions: (rows) => (mergedTransactions = rows),
        parseResults: () => parseResults,
        assetResolutions: () => assetResolutions,
        brokers: () => brokers,
        candidatesRefreshing: () => candidatesRefreshing,
        candidatesError: () => candidatesError,
        duplicateRecheckRunning: () => duplicateRecheckRunning,
        importPreparing: () => handOver.importPreparing,
        fxRates,
        getAssetDisplayName: (assetId) => getAssetDisplayName(assetId),
        openBadgeCompare: (mt) => openBadgeCompare(mt),
        openBrokerOpeningEditById: (brokerId) => openBrokerOpeningEditById(brokerId),
    });
    const {confidenceBadgeClass, step4SelectAll, step4DeselectAll, step4SelectVisible} = review;
    const brokerEditing = createBrokerEditing({
        t: (key) => $t(key),
        ensureImportPlugins: () => ensureImportPlugins(),
        onGlobalBrokerChange,
        onFileBrokerChange,
        onOpeningsRefreshed: () => review.reselectImportableRows(),
    });
    const {loadBrokers, openBrokerOpeningEditById, autoFixBrokerOpening, handleBrokerCreated, closeCreateBroker, recheckOpenings, closeEditBroker} = brokerEditing;
    const brokers = $derived(brokerEditing.brokers);
    const brokersLoading = $derived(brokerEditing.brokersLoading);
    const canCreateBroker = $derived(brokerEditing.canCreateBroker);
    const recheckingOpenings = $derived(brokerEditing.recheckingOpenings);
    const autoFixingBrokerId = $derived(brokerEditing.autoFixingBrokerId);
    const compare = createCompareFlow({
        t: (key, options) => $t(key, options),
        getSourceFileName: (fileId) => getSourceFileName(fileId),
        getBrokerIdForTx: (mt) => review.getBrokerIdForTx(mt),
        getBrokerName: (brokerId) => getBrokerName(brokerId),
        getAssetDisplayName: (assetId) => getAssetDisplayName(assetId),
        resolverGroupMembers: (group) => resolverGroupMembers(group),
        resolverSelectionFor: (group, rowIndex) => resolverSelectionFor(group, rowIndex),
        defaultKeeperIndices: (group) => defaultKeeperIndices(group),
        applyLotCompareKeep: (group, keptIds) => applyLotCompareKeep(group, keptIds),
        duplicateGroups: () => duplicateGroups,
    });
    const {openLotCompare, openBadgeCompare} = compare;

    function mergeAllTransactions() {
        invalidateCandidateRequests();
        const {txArr, assetMap, fileIdOfFake, fakeRemapByFile} = buildMergedTransactions(parseResults, brokers, pendingDeleteTxIds);
        mergeFakeRemapByFile = fakeRemapByFile;
        if (gapFixView !== null) clearGapFix();

        // Unification runs *before* anything else looks at assets: the duplicate report, the
        // correction step and the review all read the resulting list, so a partition applied
        // later would mean asking the user to pick an asset twice.
        grouping.applyAssetGrouping(txArr, assetMap, fileIdOfFake);
        for (const resolution of assetMap.values()) {
            const signature = groupSignature({members: resolution.groupMembers});
            if (manualAssetSelections.has(signature)) {
                resolution.resolvedAssetId = manualAssetSelections.get(signature) ?? null;
                resolution.selectionOrigin = 'manual';
            }
        }

        syncDuplicateFilePriority();
        rebuildDuplicateGroups(txArr, assetMap);

        // Compute txCount and sourceFiles per asset resolution
        for (const [fakeId, res] of assetMap) {
            const relTx = txArr.filter((t) => t.tx.asset_id === fakeId);
            res.txCount = relTx.length;
            res.sourceFiles = [...new Set(relTx.map((t) => parseResults.find((r) => r.fileId === t.sourceFileId)?.fileName ?? t.sourceFileId))];
        }

        mergedTransactions = txArr;
        resolution.assetResolutions = [...assetMap.values()];
        review.step4ShowResolveSection = assetMap.size > 0;
    }

    /**
     * The one name a unified group answers to, everywhere it is shown.
     *
     * Order matters and is not arbitrary: the archive's own name wins once the group is bound,
     * because that is the name the user will see forever after; then the name elected (or typed)
     * on the unification step; only last the raw extraction of whichever file happened to be
     * first. Labelling by the raw extraction is what made the corrections step look like it was
     * still offering the pre-unification assets.
     */
    function resolutionLabel(res: AssetResolution): string {
        // Pure label logic lives in importResolutionHelpers; inject the store's display-name lookup.
        return resolutionLabelPure(res, (id) => getAssetInfo(id)?.display_name);
    }

    function getAssetDisplayName(assetId: number | null | undefined): string {
        if (assetId == null) return '—';
        if (isFakeAssetId(assetId)) {
            const res = assetResolutions.find((r) => r.fakeAssetId === assetId);
            return res ? resolutionLabel(res) : `#${assetId}`;
        }
        return getAssetInfo(assetId)?.display_name ?? `#${assetId}`;
    }

    function getSourceFileName(fileId: string): string {
        return parseResults.find((r) => r.fileId === fileId)?.fileName ?? fileId;
    }

    /**
     * Transaction-style columns for the in-group member table (DataTable), mirroring the main
     * transactions page (type icon, cash formatting) plus a keeper checkbox and a File column.
     * A function (not a derived) so the keeper column can close over the specific group.
     */
    function resolverMemberColumns(group: DuplicateGroup): ColumnDef<MergedTx>[] {
        return buildResolverMemberColumns((key) => $t(key), {applyDuplicateResolverChoice, defaultKeeperIndices, getSourceFileName, resolverGroupMembers, resolverSelectionFor}, group);
    }

    // =========================================================================
    // Derived
    // =========================================================================

    let hasUnsavedWork = $derived(pendingFiles.length > 0 || selectedFiles.length > 0 || parseResults.length > 0 || mergedTransactions.length > 0);
    let selectedBrokerCount = $derived(new Set(selectedFiles.map((f) => f.brokerId)).size);
    let step3Warnings = $derived(parseResults.flatMap((r) => r.response?.warnings ?? []));
    let step3NoticeSections = $derived(noticeSections(parseResults));
    /** The step's warnings and notes counted apart (B-51): the confirmation's intro counts only what it names. */
    let step3NoticeTally = $derived(noticeCounts(step3Warnings));
    let step3HasWarningSeverity = $derived(step3NoticeTally.warnings > 0);

    let resolverTierPanels = $derived(duplicateTierPanels(duplicateGroups));
    let resolverPartialCount = $derived(duplicateGroups.filter((g) => g.tier === 'probable').length);

    // =========================================================================
    // Steps (wizardSteps.svelte.ts) and the onboarding guide that follows them (wizardGuide.svelte.ts)
    // =========================================================================

    const steps = createWizardSteps({
        open: () => open,
        hasContent: {
            assets: () => grouping.groups.some((g) => g.members.length > 1 || g.state === 'proposed'),
            fix: () => fixStepRows.length > 0,
            duplicates: () => duplicateGroups.length > 0,
            gapFix: () => gapFixView !== null,
        },
        busy: () => candidatesRefreshing || duplicateRecheckRunning,
        invalidateRequests: invalidateCandidateRequests,
        upload,
        brokersLoading: () => brokersLoading,
        collectSetWarnings: () => collectStep1SetWarnings(),
        showSetWarnings: (warnings) => (step1SetWarnings = warnings),
        loadBrokerFiles: () => loadBrokerFiles(),
        startParse: () => {
            // Init parse results and auto-start parsing
            initParseResults();
            if (!usingCachedResults) doParseAll();
            else mergeAllTransactions();
        },
        parseNoticeCount: () => step3Warnings.length,
        parsing: () => parseParsing,
        abortParse: () => parse.abort(),
        mergeAllTransactions,
        refreshCandidates: () => refreshCandidates(),
        duplicateRecheckDone: () => duplicateRecheckDone,
        refreshDuplicateReport: () => refreshDuplicateReport(),
        clearSelection: () => reportSets.clearSelection(),
        resetDownstreamState,
        dropAlignment: () => {
            if (gapFixView !== null) clearGapFix();
        },
        hasUnsavedWork: () => hasUnsavedWork,
        resetState,
        onClose: () => onClose(),
    });
    const {goNext, goBack, handleClose} = steps;
    const guide = createWizardGuide({open: () => open, currentStepId: () => steps.currentStepId, visibleSteps: () => steps.visibleSteps});
    /** The review's «Import» (importHandOver.svelte.ts): the last checks, then the alignment with the bank or the editor. */
    const handOver = createImportHandOver({
        t: (key) => $t(key),
        open: () => open,
        wizardDataEpoch: () => wizardDataEpoch,
        refreshCandidates: () => refreshCandidates(),
        mergedTransactions: () => mergedTransactions,
        parseResults: () => parseResults,
        review,
        duplicates,
        gapFix,
        goTo: (step) => (steps.currentStepId = step),
        guide,
        onImportBatch: (creates, progress) => onImportBatch(creates, progress),
    });

    // =========================================================================
    // Lifecycle
    // =========================================================================

    $effect(() => {
        if (open) {
            loadBrokers();
            upload.globalBrokerId = defaultBrokerId ?? null;
        } else {
            resetState();
        }
    });

    function resetState() {
        invalidateCandidateRequests();
        manualAssetSelections.clear();
        handOver.reset();
        inspector.reset();
        steps.reset();
        upload.reset();
        reportSets.reset();
        step1SetWarnings = [];
        step1SelectedIds = [];
        // Step 3 reset
        parse.reset();
        // Step 4 reset
        mergedTransactions = [];
        resolution.assetResolutions = [];
        grouping.reset();
        clearGapFix();
        mergeFakeRemapByFile = new Map();
        duplicates.clearReview();
        fxRates.clear();
        fix.reset();
        duplicates.clearRecheck({running: true});
        review.reset();
        identifierPrompt.reset();
        brokerEditing.reset();
    }

    /** An asset opened from the «assets» or «review» step (assetInspector.svelte.ts). */
    const inspector = createAssetInspector({
        t: (key) => $t(key),
        open: () => open,
        wizardDataEpoch: () => wizardDataEpoch,
        refreshCandidates: () => refreshCandidates(),
        recheckReview: async () => {
            if (steps.currentStepId === 'review' && !duplicateRecheckDone) await refreshDuplicateReport(true);
        },
    });
    const {openAssetInspector, refreshAssetCatalog} = inspector;

    /** The review of an earlier parse says nothing about a new one. */
    function clearReviewForFreshParse() {
        mergedTransactions = [];
        resolution.assetResolutions = [];
        grouping.clearGroups();
        duplicates.clearReview();
    }

    function resetDownstreamState() {
        invalidateCandidateRequests();
        mergedTransactions = [];
        resolution.assetResolutions = [];
        grouping.clearGroups();
        duplicates.clearReview();
        fix.reset();
        duplicates.clearRecheck();
        clearGapFix();
    }

    // =========================================================================
    // Step 1: DataTable columns + actions
    // =========================================================================

    const pendingFileColumns = buildPendingFileColumns({
        t: (key) => $t(key),
        brokers: () => brokers,
        renamePendingFile,
        onFileBrokerChange,
        canCreateBroker: () => canCreateBroker,
        requestCreateBroker: (rowId) => {
            brokerEditing.createBrokerContext = rowId;
            brokerEditing.createBrokerOpen = true;
        },
    });

    const pendingFileActions: RowAction<PendingFileEntry>[] = [
        {
            id: 'delete',
            icon: Trash2,
            label: () => $t('common.remove'),
            onClick: (row) => removePendingFileById(row.id),
            variant: 'danger',
        },
    ];

    // =========================================================================
    // Step 2: DataTable columns (shared across all broker tables)
    // =========================================================================

    // T5: per-file plugin column added
    const fileTableColumns = buildBrokerFileColumns({
        t: (key) => $t(key),
        selectedFiles: () => selectedFiles,
        updateFilePlugin,
        getFileStatus,
    });

    // Per-broker DataTable refs for shared ColumnVisibilityToggle + resize sync
    let tableRefs: (DataTable<BrimFile> | undefined)[] = $state([]);

    /** Sync column resize across all broker tables */
    function handleColumnResize(sourceIdx: number, columnId: string, width: number) {
        for (let i = 0; i < tableRefs.length; i++) {
            if (i !== sourceIdx) tableRefs[i]?.setColumnWidth(columnId, width);
        }
    }

    // =========================================================================
    // Step 3: analysis table (the parse itself: parseEngine.svelte.ts)
    // =========================================================================

    function getBrokerName(brokerId: number): string {
        return resolveBrokerName(brokerId, brokers, {unknown: (id) => `Broker #${id}`});
    }

    // Step 3 DataTable columns
    const step3Columns = buildAnalyzeColumns({t: (key) => $t(key), heldImportPlugins});

    const step3RowActions = buildAnalyzeRowActions({
        t: (key) => $t(key),
        openParseDetail,
        reparseSingleFile,
        openPreview,
    });

    /**
     * Opens the file a flagged row came from, scrolled to that row. A charge line often
     * cannot be judged on its own — what it was charged on is written on a neighbouring
     * row — and the one-row evidence table has no neighbours to show.
     */
    async function openSourceRow(index: number, rowNumbers: number[]) {
        const fileId = mergedTransactions.find((m) => m.index === index)?.sourceFileId;
        if (!fileId) return;
        await openPreview(fileId, {highlightRows: rowNumbers});
    }
</script>

<ModalBase {open} {zIndex} maxWidth="6xl" onRequestClose={handleClose} testId="import-wizard-modal" closeOnBackdropClick={true}>
    <!-- ================================================================== -->
    <!-- Header -->
    <!-- ================================================================== -->
    <div class="flex items-center justify-between p-4 border-b border-lf-subtle">
        <h2 class="text-lg font-semibold text-lf-primary">{$t('importWizard.title')}</h2>
        <CloseButton onclick={handleClose} data-testid="import-wizard-close" />
    </div>

    <WizardStepper steps={steps.visibleSteps} currentIndex={steps.currentStepIndex} onSelect={steps.goToStep} />

    <!-- ================================================================== -->
    <!-- Content -->
    <!-- ================================================================== -->
    <div class="p-5 space-y-4 max-h-[65vh] overflow-y-auto" data-testid="import-wizard-content" data-guide-scroll-root aria-busy={candidatesRefreshing || duplicateRecheckRunning || handOver.importPreparing} data-busy={candidatesRefreshing || duplicateRecheckRunning || handOver.importPreparing}>
        {#if brokerEditing.brokersUnread}
            <BrokerListNotice onretry={loadBrokers} />
        {/if}
        {#if candidatesError}
            <div role="alert" class="rounded-lg border border-lf-danger-line bg-lf-danger-soft p-3 text-sm text-lf-danger" data-testid="import-wizard-candidates-error">
                <p>{candidatesError}</p>
                <Button label={$t('common.retry')} variant="chip" tone="danger" size="sm" class="mt-2" busy={candidatesRefreshing} onclick={() => void refreshCandidates()} data-testid="import-wizard-candidates-retry" />
            </div>
        {/if}
        <!-- ============================================================ -->
        <!-- Step 1: Upload & Assign Broker -->
        <!-- ============================================================ -->
        {#if steps.currentStepId === 'upload'}
            <UploadStep
                {brokers}
                {brokersLoading}
                {canCreateBroker}
                bind:createBrokerContext={brokerEditing.createBrokerContext}
                bind:createBrokerOpen={brokerEditing.createBrokerOpen}
                bind:dropZoneContainerRef
                bind:dropZoneExpanded={upload.dropZoneExpanded}
                bind:fileUploaderRef={upload.fileUploaderRef}
                globalBrokerId={upload.globalBrokerId}
                {pendingFiles}
                bind:step1SelectedIds
                {step1SetWarnings}
                bind:step1TableRef
                bind:uploadError={upload.uploadError}
                {uploadRefusal}
                {uploading}
                {pendingFileActions}
                {pendingFileColumns}
                formatSetDay={formatIsoDay}
                {handleFilesChanged}
                {onGlobalBrokerChange}
                {removePendingFilesByIds}
            />

            <!-- ============================================================ -->
            <!-- Step 2: Select Files from Broker Panels (DataTable) -->
            <!-- ============================================================ -->
        {:else if steps.currentStepId === 'select'}
            <SelectFilesStep
                {brokerFilesLoading}
                {brokerFilesMap}
                {brokers}
                {expandedBrokers}
                {expandedSets}
                {pendingFiles}
                {selectedFiles}
                {setPreviews}
                {setUploadingRole}
                bind:tableRefs
                {uploading}
                {allReportSets}
                {brokerSetGroups}
                {parseUnits}
                {selectedBrokerCount}
                {selectedFileIdSet}
                {selectedSetCount}
                {setPluginInfos}
                {setPreviewsLoading}
                {fileTableColumns}
                {handleColumnResize}
                {handleSelectionChange}
                {isSetAnalysed}
                {openPreview}
                {readFileAlone}
                {readSetAs}
                {removeFileFromSet}
                {requestDeleteFile}
                {toggleBrokerExpand}
                {toggleSetExpanded}
                {toggleSetSelection}
                {uploadMissingIntoSet}
            />

            <!-- ============================================================ -->
            <!-- Step 3: Parse Engine -->
            <!-- ============================================================ -->
        {:else if steps.currentStepId === 'analyze'}
            <AnalyzeStep
                {candidatesRefreshing}
                {duplicateRecheckRunning}
                {parseResults}
                bind:showAggregateDetail={parse.showAggregateDetail}
                {usingCachedResults}
                {parseAggregateStats}
                {parseCompletedCount}
                {parseDone}
                {parseFailures}
                {parseHasErrors}
                {parseHasSuccess}
                {parseState}
                {parseTotalCount}
                {step3Columns}
                {step3RowActions}
                {handleReparse}
                {openParseDetail}
            />

            <!-- ============================================================ -->
            <!-- Step ASSETS: how many distinct securities are really here -->
            <!-- ============================================================ -->
        {:else if steps.currentStepId === 'assets'}
            <div class="space-y-4" data-testid="import-wizard-step-assets">
                <AssetGroupStep
                    groups={grouping.groups}
                    txCounts={grouping.txCounts}
                    resolvedIds={grouping.resolvedIds}
                    resolvedNames={grouping.resolvedNames}
                    primaries={grouping.primaries}
                    touched={grouping.touched}
                    onpartition={grouping.applyGroupPartition}
                    onconfirm={grouping.confirmGroupProposal}
                    onconfirmall={grouping.confirmAllGroupProposals}
                    onprimary={grouping.electGroupPrimary}
                    onreset={grouping.resetGrouping}
                    oninspect={openAssetInspector}
                />
            </div>

            <!-- ============================================================ -->
            <!-- Step FIX: correct the rows the plugin flagged -->
            <!-- ============================================================ -->
        {:else if steps.currentStepId === 'fix'}
            <div class="space-y-4" data-testid="import-wizard-step-fix">
                <FixFlaggedStep
                    rows={fixStepRows}
                    analysisAssets={grouping.analysisAssets}
                    expanded={fixExpandedIndices}
                    createdAssets={fixCreatedAssets}
                    ontoggle={toggleFixRow}
                    onapply={applyFixToRow}
                    onaccept={acceptPluginFallback}
                    onacceptall={acceptAllPluginFallbacks}
                    onreset={resetFixRow}
                    onresetall={resetAllFixRows}
                    onreopen={reopenFixRow}
                    oncreateasset={(index, query) => {
                        fix.fixCreateAssetQuery = query;
                        fix.fixCreateAssetIndex = index;
                    }}
                    ongotosource={openSourceRow}
                />
            </div>

            <!-- ============================================================ -->
            <!-- Step DUPLICATES: arbitrate against the database -->
            <!-- ============================================================ -->
        {:else if steps.currentStepId === 'duplicates'}
            <DuplicatesStep
                bind:duplicateFilePriorityIds={duplicates.duplicateFilePriorityIds}
                {duplicateGroups}
                {duplicatePriorityWidth}
                {duplicateRecheckError}
                bind:duplicateResolverCollapsed={duplicates.duplicateResolverCollapsed}
                {expandedDuplicateGroupKeys}
                {expandedDuplicateTiers}
                {resolverPartialCount}
                {resolverTierPanels}
                duplicateSimilarityLabel={(tier) => $t(similarityLabelKey(tier))}
                {duplicateTierBadgeClass}
                getDuplicateGroupTitle={(group) => duplicateGroupTitle(group, mergedTransactions, getAssetDisplayName)}
                {getSourceFileName}
                {marqueeDescendants}
                {openLotCompare}
                {reapplyResolverGroups}
                {recalcResolverDefaults}
                {resetDuplicateResolverChoice}
                {resolverGroupMembers}
                {resolverHasManualChoice}
                {resolverMemberColumns}
                {startPriorityResize}
                {toggleDuplicateGroup}
                {toggleDuplicateTier}
            />

            <!-- ============================================================ -->
            <!-- Step 4: Review & Import -->
            <!-- ============================================================ -->
        {:else if steps.currentStepId === 'review'}
            <ReviewStep
                {assetResolutions}
                {autoFixingBrokerId}
                {candidatesRefreshing}
                {duplicateRecheckError}
                {duplicateRecheckRunning}
                importPreparing={handOver.importPreparing}
                inspectAssetLoading={inspector.loading}
                {recheckingOpenings}
                bind:showBeforeHistory={review.showBeforeHistory}
                bind:step4ShowResolveSection={review.step4ShowResolveSection}
                bind:step4TableRef={review.step4TableRef}
                brokerOpeningIssues={review.brokerOpeningIssues}
                step4BeforeHistoryCount={review.step4BeforeHistoryCount}
                step4RepresentedNoAccountCount={review.step4RepresentedNoAccountCount}
                step4BeforeOpeningCount={review.step4BeforeOpeningCount}
                step4Columns={review.step4Columns}
                step4DeselectDbDup={review.step4DeselectDbDup}
                step4DeselectPendingDup={review.step4DeselectPendingDup}
                step4HasDeselectReasons={review.step4HasDeselectReasons}
                step4MissingAssetCount={review.step4MissingAssetCount}
                step4Rows={review.step4Rows}
                step4SelectedCount={review.step4SelectedCount}
                step4SelectedDuplicateCount={review.step4SelectedDuplicateCount}
                step4TotalCount={review.step4TotalCount}
                step4UnresolvedCount={review.step4UnresolvedCount}
                {autoFixBrokerOpening}
                {confidenceBadgeClass}
                {openAssetInspector}
                {openBrokerOpeningEditById}
                {openMergeFromCard}
                {recheckOpenings}
                {resolveAssetManual}
                {startCreateAsset}
                {step4DeselectAll}
                {step4SelectAll}
                {step4SelectVisible}
            />
        {:else if steps.currentStepId === 'gapFix' && gapFixView}
            <!-- ============================================================ -->
            <!-- Align with the bank (report sets) -->
            <!-- ============================================================ -->
            <GapFixStep view={gapFixView} selected={gapFixSelected} onToggle={toggleGapFixProposal} onSetSelected={setGapFixProposals} assetName={getAssetDisplayName} brokerName={gapFixBrokerName} />
        {/if}
    </div>

    <!-- ================================================================== -->
    <!-- Footer -->
    <!-- ================================================================== -->
    <WizardFooter
        assetGroups={grouping.groups}
        {brokersLoading}
        {candidatesRefreshing}
        currentStepId={steps.currentStepId}
        {duplicateRecheckRunning}
        importPreparing={handOver.importPreparing}
        {pendingFiles}
        {selectedFiles}
        step1Continuing={steps.step1Continuing}
        {uploading}
        {usingCachedResults}
        assetGroupOpenProposals={grouping.openProposals}
        {fixStepPendingCount}
        {gapFixSelectedTotal}
        {parseCompletedCount}
        {parseDone}
        {parseHasErrors}
        {parseHasSuccess}
        {parseParsing}
        {parseTotalCount}
        {parseUnits}
        {resolverPartialCount}
        {setBlockReason}
        {step1CanProceed}
        {step1HasUnassigned}
        {step1ValidCount}
        {step2CanParse}
        {step3CanContinue}
        step4CanImport={review.step4CanImport}
        step4HasUnresolvedSelected={review.step4HasUnresolvedSelected}
        step4SelectedCount={review.step4SelectedCount}
        step4SelectedDuplicateCount={review.step4SelectedDuplicateCount}
        step4BeforeOpeningCount={review.step4BeforeOpeningCount}
        step4AllBeforeOpening={review.step4AllBeforeOpening}
        step4BeforeHistoryCount={review.step4BeforeHistoryCount}
        step4AllBeforeHistory={review.step4AllBeforeHistory}
        {ungroupedFiles}
        {clearAllPendingFiles}
        {goBack}
        {goNext}
        {handleClose}
        {handleGapFixContinue}
        handleImport={handOver.handleImport}
    />
</ModalBase>

<!-- Unsaved guard -->
<ConfirmModal open={steps.confirmCloseOpen} title={$t('common.discardImport')} message={$t('common.discardChangesMessage')} confirmText={$t('common.discard')} warning zIndex={80} onConfirm={steps.confirmDiscard} onCancel={steps.cancelDiscard} />

{#if mismatchPrompt}
    <ImportBrokerMismatchModal
        open={true}
        fileKey={mismatchPrompt.entryId}
        fileName={mismatchPrompt.fileName}
        broker={mismatchPrompt.broker}
        defaultPlugin={mismatchPrompt.defaultPlugin}
        reason={mismatchPrompt.reason}
        targets={mismatchPrompt.targets}
        readerNames={mismatchPrompt.readerNames}
        current={mismatchPrompt.current}
        total={mismatchPrompt.total}
        busy={mismatchBusy}
        zIndex={70}
        onMove={(brokerId) => answerMismatch({action: 'move', brokerId})}
        onKeep={() => answerMismatch({action: 'keep'})}
        onRemove={() => answerMismatch({action: 'remove'})}
    />
{/if}

<!-- Step 2: delete-report (broker import file) confirmation -->
<ConfirmModal
    open={showDeleteFileConfirm}
    title={$t('common.confirmDelete')}
    message={$t('uploads.deleteConfirm')}
    items={pendingDeleteFile ? [pendingDeleteFile.fileName] : undefined}
    itemsLabel={$t('uploads.filesToDelete')}
    confirmText={$t('common.delete')}
    danger
    zIndex={85}
    onConfirm={confirmDeleteFile}
    onCancel={cancelDeleteFile}
/>

<!-- Step 3 → 4: parser notice acknowledgement. -->
<ImportWarningConfirm
    open={steps.showWarningConfirm}
    hasWarningSeverity={step3HasWarningSeverity}
    tally={step3NoticeTally}
    sections={step3NoticeSections}
    openPreview={(fileId, callerZIndex, highlightRows) => openPreview(fileId, {callerZIndex, highlightRows})}
    onClose={() => (steps.showWarningConfirm = false)}
    onConfirm={goNext}
/>

<!-- File preview modal -->
<FilePreviewModal
    open={preview.show}
    preview={preview.data}
    loading={preview.loading}
    error={preview.error}
    onRequestClose={closePreviewModal}
    onSheetChange={(name) => {
        // The line numbers belong to the sheet they came from; on another sheet they point
        // at unrelated rows, which is worse than pointing at nothing.
        preview.highlightRows = [];
        loadPreview(name);
    }}
    highlightRows={preview.highlightRows}
    zIndex={preview.zIndex}
/>

<!-- Parse detail modal (single file) -->
<ParseDetailModal open={showParseDetail} parseResult={parseDetailResult} zIndex={80} onClose={closeParseDetail} onPreview={parseDetailResult ? () => openPreview(parseDetailResult!.fileId, {callerZIndex: 80}) : undefined} />

<!-- Parse detail modal (aggregate) -->
<ParseDetailModal
    open={parse.showAggregateDetail}
    parseResult={null}
    allResults={parseResults}
    zIndex={80}
    onClose={() => {
        parse.showAggregateDetail = false;
    }}
/>

<!-- Asset creation dialogs: from the resolution step, the primary-code question, from a flagged row -->
<ImportAssetCreateModals {zIndex} {assetResolutions} {identifierPrompt} {fix} {resolveAsset} {checkAndPromptIdentifier} {reuseExistingForCreate} {confirmCreatePrimary} {refreshAssetCatalog} />

<!-- Duplicate assets, merged from the resolution card where the two are visible side by side -->
{#if mergeSourceAsset !== null}
    <AssetMergeModal open={true} sourceAsset={mergeSourceAsset} zIndex={zIndex + 30} onmerged={(targetId) => void onCardMerged(targetId)} onclose={closeMerge} />
{/if}

<!-- Asset inspection from the resolution step — the picked instrument, in full -->
{#if inspector.data !== null}
    <AssetModal open={true} editMode={true} editData={inspector.data} zIndex={90} onupdated={inspector.handleInspectedAssetUpdated} onclose={inspector.close} />
{/if}

<!-- N-way duplicate compare modal — side-by-side field×transaction grid -->
<TransactionCompareModal
    open={compare.nwCompareOpen}
    title={compare.nwCompareTitle}
    hint={compare.nwCompareHint}
    fields={compare.nwCompareFields}
    columns={compare.nwCompareColumns}
    defaultKept={compare.nwCompareDefaultKept}
    resetKept={compare.nwCompareResetKept}
    onKeep={compare.nwCompareOnKeep
        ? (choice) => {
              compare.nwCompareOnKeep?.(choice);
              compare.close();
          }
        : undefined}
    zIndex={zIndex + 25}
    onClose={compare.close}
/>

<ImportIdentifierPrompt
    open={identifierPrompt.identifierPromptOpen}
    isConflict={identifierPrompt.identifierPromptIsConflict}
    existingValue={identifierPrompt.identifierPromptExistingValue}
    values={identifierPrompt.identifierPromptValues}
    assetName={identifierPrompt.identifierPromptAssetName}
    field={identifierPrompt.identifierPromptField}
    extraOther={identifierPrompt.identifierPromptExtraOther}
    labels={identifierPrompt.identifierPromptLabels}
    saving={identifierPrompt.identifierPromptSaving}
    bind:primary={identifierPrompt.identifierPromptPrimary}
    zIndex={zIndex + 30}
    onCancel={cancelAddIdentifier}
    onSkip={skipAddIdentifier}
    onConfirm={confirmAddIdentifier}
/>

<BrokerModal isOpen={brokerEditing.createBrokerOpen} mode="create" zIndex={zIndex + 10} oncreated={(d) => handleBrokerCreated(d.id)} onclose={closeCreateBroker} />

<BrokerModal isOpen={brokerEditing.editBrokerOpen} mode="edit" brokerId={brokerEditing.editBrokerId} initialData={brokerEditing.editBrokerInitialData} zIndex={zIndex + 20} onupdated={() => void recheckOpenings()} onclose={closeEditBroker} />
