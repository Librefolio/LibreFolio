<!--
  WizardFooter — the footer of the import wizard: each step's Back, Continue and Import buttons, with what blocks them.

  Cut from ImportWizardModal.svelte (FE8a): the modal owns the state and the handlers; this
  section reads them as props, writes the bound ones back, and calls the handlers.
-->
<script lang="ts">
    import {_ as t} from '$lib/i18n';
    import {AlertTriangle, CheckCircle} from 'lucide-svelte';
    import LoadingSpinner from '$lib/components/ui/feedback/LoadingSpinner.svelte';
    import Button from '$lib/components/ui/button/Button.svelte';
    import {guideAnchors} from '$lib/features/onboarding/guideAnchors.svelte';
    import type {AssetGroup} from '$lib/features/assets/assetGrouping';
    import type {FileSelection, PendingFileEntry, StepId} from './wizardTypes';
    import type {ParseUnit, SelectedFileLike} from '$lib/features/transactions/import/importReportSets';

    interface Props {
        assetGroups: AssetGroup[];
        brokersLoading: boolean;
        candidatesRefreshing: boolean;
        currentStepId: StepId;
        duplicateRecheckRunning: boolean;
        importPreparing: boolean;
        pendingFiles: PendingFileEntry[];
        selectedFiles: FileSelection[];
        step1Continuing: boolean;
        uploading: boolean;
        usingCachedResults: boolean;
        assetGroupOpenProposals: number;
        fixStepPendingCount: number;
        gapFixSelectedTotal: number;
        parseCompletedCount: number;
        parseDone: boolean;
        parseHasErrors: boolean;
        parseHasSuccess: boolean;
        parseParsing: boolean;
        parseTotalCount: number;
        parseUnits: ParseUnit[];
        resolverPartialCount: number;
        setBlockReason: 'partly-selected' | 'ungrouped' | 'incomplete' | null;
        step1CanProceed: boolean;
        step1HasUnassigned: boolean;
        step1ValidCount: number;
        step2CanParse: boolean;
        step3CanContinue: boolean;
        step4CanImport: boolean;
        step4HasUnresolvedSelected: boolean;
        step4SelectedCount: number;
        step4SelectedDuplicateCount: number;
        /** The rows left out because they are dated before their broker's opening: the reason beside «Import» when none is selected. */
        step4BeforeOpeningCount: number;
        /** Every row of the step is dated before its broker's opening: none can be selected, and that is the reason. */
        step4AllBeforeOpening: boolean;
        /** The rows before the start of their broker's history (already represented): shown, and the reason when every row is one. */
        step4BeforeHistoryCount: number;
        step4AllBeforeHistory: boolean;
        ungroupedFiles: SelectedFileLike[];
        clearAllPendingFiles: () => void;
        goBack: () => void;
        goNext: () => void;
        handleClose: () => void;
        handleGapFixContinue: () => void;
        handleImport: () => Promise<void>;
    }

    let {
        assetGroups,
        brokersLoading,
        candidatesRefreshing,
        currentStepId,
        duplicateRecheckRunning,
        importPreparing,
        pendingFiles,
        selectedFiles,
        step1Continuing,
        uploading,
        usingCachedResults,
        assetGroupOpenProposals,
        fixStepPendingCount,
        gapFixSelectedTotal,
        parseCompletedCount,
        parseDone,
        parseHasErrors,
        parseHasSuccess,
        parseParsing,
        parseTotalCount,
        parseUnits,
        resolverPartialCount,
        setBlockReason,
        step1CanProceed,
        step1HasUnassigned,
        step1ValidCount,
        step2CanParse,
        step3CanContinue,
        step4CanImport,
        step4HasUnresolvedSelected,
        step4SelectedCount,
        step4SelectedDuplicateCount,
        step4BeforeOpeningCount,
        step4AllBeforeOpening,
        step4BeforeHistoryCount,
        step4AllBeforeHistory,
        ungroupedFiles,
        clearAllPendingFiles,
        goBack,
        goNext,
        handleClose,
        handleGapFixContinue,
        handleImport,
    }: Props = $props();

    /** Each step's forward button, anchored for the Import guide (one element per anchor: the branches are exclusive). */
    let uploadNextEl = $state<HTMLElement>();
    let selectParseEl = $state<HTMLElement>();
    let analyzeContinueEl = $state<HTMLElement>();
    let assetsContinueEl = $state<HTMLElement>();
    let fixContinueEl = $state<HTMLElement>();
    let duplicatesContinueEl = $state<HTMLElement>();
    let gapFixContinueEl = $state<HTMLElement>();
    let reviewImportEl = $state<HTMLElement>();
    $effect(() => {
        if (uploadNextEl) return guideAnchors.register('import.action.upload', uploadNextEl);
    });
    $effect(() => {
        if (selectParseEl) return guideAnchors.register('import.action.select', selectParseEl);
    });
    $effect(() => {
        if (analyzeContinueEl) return guideAnchors.register('import.action.analyze', analyzeContinueEl);
    });
    $effect(() => {
        if (assetsContinueEl) return guideAnchors.register('import.action.assets', assetsContinueEl);
    });
    $effect(() => {
        if (fixContinueEl) return guideAnchors.register('import.action.fix', fixContinueEl);
    });
    $effect(() => {
        if (duplicatesContinueEl) return guideAnchors.register('import.action.duplicates', duplicatesContinueEl);
    });
    $effect(() => {
        if (gapFixContinueEl) return guideAnchors.register('import.action.gapFix', gapFixContinueEl);
    });
    $effect(() => {
        if (reviewImportEl) return guideAnchors.register('import.action.review', reviewImportEl);
    });
</script>

<!-- «◀ Back» and «Continue ▶»: the arrow is part of the word in view (`children`); the name is the plain action. -->
{#snippet backButton()}
    <Button label={$t('common.back')} onclick={goBack} data-testid="import-wizard-back">◀ {$t('common.back')}</Button>
{/snippet}

<div class="flex flex-wrap items-center justify-between gap-2 p-4 border-t border-lf-subtle">
    {#if currentStepId === 'upload'}
        <div class="flex min-w-0 items-center gap-1">
            <Button label={$t('common.cancel')} onclick={handleClose} />
            {#if pendingFiles.length > 0 && step1HasUnassigned}
                <span class="flex items-center gap-1 text-xs text-lf-warning">
                    <AlertTriangle size={14} />
                    {$t('importWizard.brokerRequired')}
                </span>
            {:else if pendingFiles.length > 0 && step1ValidCount > 0}
                <span class="flex items-center gap-1 text-xs text-lf-success">
                    <CheckCircle size={14} />
                    {$t('importWizard.allConfigured')}
                </span>
            {/if}
        </div>
        <div class="ml-auto flex items-center gap-2">
            {#if pendingFiles.length > 0}
                <Button label={$t('common.clear')} onclick={clearAllPendingFiles} data-testid="import-wizard-clear" />
            {/if}
            <Button
                bind:element={uploadNextEl}
                label={step1ValidCount > 0 ? `${$t('importWizard.next')} (${step1ValidCount})` : $t('importWizard.next')}
                variant="primary"
                onclick={goNext}
                disabled={!step1CanProceed}
                busy={uploading || step1Continuing || brokersLoading}
                data-testid="import-wizard-next"
            >
                {#if step1ValidCount > 0}
                    {$t('importWizard.next')} ({step1ValidCount}) ▶
                {:else}
                    {$t('importWizard.next')} ▶
                {/if}
            </Button>
        </div>
    {:else if currentStepId === 'select'}
        <div class="flex min-w-0 items-center gap-1">
            {@render backButton()}
            {#if setBlockReason !== null}
                <span class="flex items-center gap-1 text-xs text-lf-warning" data-testid="import-wizard-set-blocks" data-reason={setBlockReason} data-file-ids={setBlockReason === 'ungrouped' ? ungroupedFiles.map((file) => file.fileId).join(',') : undefined}>
                    <AlertTriangle size={14} />
                    {#if setBlockReason === 'partly-selected'}
                        {$t('importWizard.reportSet.partlySelectedBlocks')}
                    {:else if setBlockReason === 'ungrouped'}
                        {$t('importWizard.reportSet.ungroupedBlocks', {values: {files: ungroupedFiles.map((file) => file.fileName).join(', ')}})}
                    {:else}
                        {$t('importWizard.reportSet.incompleteBlocks')}
                    {/if}
                </span>
            {:else if selectedFiles.length > 0 && !step2CanParse}
                <span class="flex items-center gap-1 text-xs text-lf-warning">
                    <AlertTriangle size={14} />
                    {$t('importWizard.pluginRequired')}
                </span>
            {:else if step2CanParse}
                <span class="flex items-center gap-1 text-xs text-lf-success">
                    <CheckCircle size={14} />
                    {$t('importWizard.allConfigured')}
                </span>
            {/if}
        </div>
        <Button bind:element={selectParseEl} label={$t('importWizard.parse', {values: {n: parseUnits.length}})} variant="primary" class="ml-auto" onclick={goNext} disabled={!step2CanParse} data-testid="import-wizard-parse">
            {$t('importWizard.parse', {values: {n: parseUnits.length}})} ▶
        </Button>
    {:else if currentStepId === 'analyze'}
        <div class="flex min-w-0 items-center gap-1">
            {@render backButton()}
            {#if parseParsing}
                <span class="flex items-center gap-1 text-xs text-lf-warning">
                    <LoadingSpinner size="sm" />
                    {$t('importWizard.parsingProgress', {values: {done: parseCompletedCount, total: parseTotalCount}})}
                </span>
            {:else if parseDone && parseHasErrors && !parseHasSuccess}
                <span class="flex items-center gap-1 text-xs text-lf-danger">
                    <AlertTriangle size={14} />
                    {$t('importWizard.parseCompleteWithErrors')}
                </span>
            {:else if parseDone && parseHasErrors}
                <span class="flex items-center gap-1 text-xs text-lf-warning">
                    <AlertTriangle size={14} />
                    {$t('importWizard.parseCompleteWithErrors')}
                </span>
            {:else if parseDone && parseHasSuccess}
                <span class="flex items-center gap-1 text-xs text-lf-success">
                    <CheckCircle size={14} />
                    {$t('importWizard.parseComplete')}
                </span>
            {:else if usingCachedResults}
                <span class="flex items-center gap-1 text-xs text-lf-success">
                    <CheckCircle size={14} />
                    {$t('importWizard.cachedResults')}
                </span>
            {/if}
        </div>
        <Button bind:element={analyzeContinueEl} label={$t('common.continue')} variant="primary" class="ml-auto" onclick={goNext} disabled={!step3CanContinue || candidatesRefreshing || duplicateRecheckRunning} data-testid="import-wizard-continue">
            {$t('common.continue')} ▶
        </Button>
        <!--
          The unification step had no footer branch of its own and fell through to the review
          one, which judges *transactions*: it announced "select at least one transaction" on a
          step that has none and disabled the only way forward.
        -->
    {:else if currentStepId === 'assets'}
        <div class="flex min-w-0 items-center gap-1">
            {@render backButton()}
            {#if assetGroupOpenProposals > 0}
                <span class="flex items-center gap-1 text-xs text-lf-warning">
                    <AlertTriangle size={14} />
                    {$t('importWizard.assetUnify.openProposals', {values: {n: assetGroupOpenProposals}})}
                </span>
            {:else}
                <span class="flex items-center gap-1 text-xs text-lf-success">
                    <CheckCircle size={14} />
                    {$t('importWizard.assetUnify.allSettled', {values: {n: assetGroups.length}})}
                </span>
            {/if}
        </div>
        <Button bind:element={assetsContinueEl} label={$t('common.continue')} variant="primary" class="ml-auto" onclick={goNext} disabled={assetGroupOpenProposals > 0 || candidatesRefreshing || duplicateRecheckRunning} data-testid="import-wizard-assets-continue">
            {$t('common.continue')} ▶
        </Button>
    {:else if currentStepId === 'fix'}
        <div class="flex min-w-0 items-center gap-1">
            {@render backButton()}
            {#if fixStepPendingCount > 0}
                <span class="flex items-center gap-1 text-xs text-lf-danger">
                    <AlertTriangle size={14} />
                    {$t('importWizard.fixStep.pending', {values: {n: fixStepPendingCount}})}
                </span>
            {:else}
                <span class="flex items-center gap-1 text-xs text-lf-success">
                    <CheckCircle size={14} />
                    {$t('importWizard.fixStep.allDone')}
                </span>
            {/if}
        </div>
        <Button bind:element={fixContinueEl} label={$t('common.continue')} variant="primary" class="ml-auto" onclick={goNext} disabled={fixStepPendingCount > 0 || candidatesRefreshing} busy={duplicateRecheckRunning} data-testid="import-wizard-fix-continue">
            {$t('common.continue')} ▶
        </Button>
    {:else if currentStepId === 'duplicates'}
        <div class="flex min-w-0 items-center gap-1">
            {@render backButton()}
            {#if resolverPartialCount > 0}
                <span class="flex items-center gap-1 text-xs text-lf-warning">
                    <AlertTriangle size={14} />
                    {$t('importWizard.resolver.statusToVerify', {values: {n: resolverPartialCount}})}
                </span>
            {:else}
                <span class="flex items-center gap-1 text-xs text-lf-success">
                    <CheckCircle size={14} />
                    {$t('importWizard.resolver.statusAllAuto')}
                </span>
            {/if}
        </div>
        <Button bind:element={duplicatesContinueEl} label={$t('common.continue')} variant="primary" class="ml-auto" onclick={goNext} disabled={candidatesRefreshing || duplicateRecheckRunning} data-testid="import-wizard-duplicates-continue">
            {$t('common.continue')} ▶
        </Button>
    {:else if currentStepId === 'gapFix'}
        <div class="flex min-w-0 items-center gap-2">
            {@render backButton()}
            <span class="text-xs text-lf-secondary" data-testid="import-wizard-gapfix-count" data-count={gapFixSelectedTotal}>
                {$t('importWizard.reportSet.gapFix.selectedCount', {values: {n: gapFixSelectedTotal}})}
            </span>
        </div>
        <Button bind:element={gapFixContinueEl} label={$t('common.continue')} variant="primary" class="ml-auto" onclick={handleGapFixContinue} busy={importPreparing} data-testid="import-wizard-gapfix-continue">
            {$t('common.continue')} ▶
        </Button>
    {:else}
        <div class="flex min-w-0 items-center gap-1">
            {@render backButton()}
            {#if step4HasUnresolvedSelected}
                <span class="flex items-center gap-1 text-xs text-lf-warning" data-testid="import-wizard-import-hint" data-reason="unresolved">
                    <AlertTriangle size={14} />
                    {$t('importWizard.importDisabledUnresolved') || 'Resolve all assets to import'}
                </span>
            {:else if step4SelectedCount === 0 && step4AllBeforeOpening}
                <span class="flex items-center gap-1 text-xs text-lf-warning" data-testid="import-wizard-import-hint" data-reason="before-opening">
                    <AlertTriangle size={14} />
                    {$t('importWizard.importDisabledBeforeOpening', {values: {n: step4BeforeOpeningCount}})}
                </span>
            {:else if step4SelectedCount === 0 && step4AllBeforeHistory}
                <span class="flex items-center gap-1 text-xs text-lf-muted" data-testid="import-wizard-import-hint" data-reason="before-history">
                    {$t('importWizard.importDisabledBeforeHistory', {values: {n: step4BeforeHistoryCount}})}
                </span>
            {:else if step4SelectedCount === 0}
                <span class="flex items-center gap-1 text-xs text-lf-muted" data-testid="import-wizard-import-hint" data-reason="empty">
                    {$t('importWizard.importDisabledEmpty') || 'Select at least one transaction'}
                </span>
            {:else if step4SelectedDuplicateCount > 0}
                <span class="flex items-center gap-1 text-xs text-lf-warning" data-testid="import-wizard-import-hint" data-reason="duplicates">
                    <AlertTriangle size={14} />
                    {$t('importWizard.duplicatesSelected', {values: {n: step4SelectedDuplicateCount}})}
                </span>
            {/if}
        </div>
        <Button bind:element={reviewImportEl} label={$t('importWizard.importToEditor', {values: {n: step4SelectedCount}})} variant="primary" class="ml-auto" onclick={handleImport} disabled={!step4CanImport} data-testid="import-wizard-import">
            {$t('importWizard.importToEditor', {values: {n: step4SelectedCount}})} ▶
        </Button>
    {/if}
</div>
