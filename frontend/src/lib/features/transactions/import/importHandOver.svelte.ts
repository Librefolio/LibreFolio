/**
 * The hand-over of the import wizard to the Bulk editor, from the review's «Import»: the last checks (candidates, the
 * duplicate report, the ticks), then «Align with the bank» when a report set has something to show, or the editor.
 */
import {notify} from '$lib/stores/app/notify.svelte';
import {getClientSessionGeneration, isClientSessionCurrent} from '$lib/stores/app/clientSession';
import {defaultGapFixSelection, gapFixHasSomethingToShow, truthSourcesOf} from '$lib/features/transactions/import/gapFixModel';
import {type MergedTx} from '$lib/features/transactions/import/importTypes';
import type {ImportTodo} from '$lib/features/transactions/txPayloadHelpers';
import type {TransactionCreateItem} from '$lib/types';
import type {createDuplicatesState} from './duplicatesState.svelte';
import type {createGapFixFlow} from './gapFixFlow.svelte';
import type {createReviewState} from './reviewState.svelte';
import type {createWizardGuide} from './wizardGuide.svelte';
import type {ParsedFileResult} from './wizardTypes';

export interface ImportHandOverDeps {
    t: (key: string) => string;
    open: () => boolean;
    /** The wizard's data epoch: what was asked before a reset or a new merge is dropped. */
    wizardDataEpoch: () => number;
    refreshCandidates: () => Promise<boolean>;
    mergedTransactions: () => MergedTx[];
    parseResults: () => ParsedFileResult[];
    review: Pick<ReturnType<typeof createReviewState>, 'step4HasUnresolvedSelected' | 'step4SelectedCount' | 'beforeOpeningIndices' | 'buildFinalTxList'>;
    duplicates: Pick<ReturnType<typeof createDuplicatesState>, 'duplicateRecheckDone' | 'duplicateRecheckError' | 'refreshDuplicateReport'>;
    gapFix: Pick<ReturnType<typeof createGapFixFlow>, 'computeGapFixView' | 'gapFixView' | 'gapFixSelected'>;
    goTo: (step: 'duplicates' | 'gapFix') => void;
    guide: ReturnType<typeof createWizardGuide>;
    onImportBatch: (creates: Array<{tx: TransactionCreateItem; todos: ImportTodo[]}>, guideProgress?: {current: number; total: number}) => void;
}

export function createImportHandOver(deps: ImportHandOverDeps) {
    let importPreparing = $state(false);

    function handOffToEditor(creates: Array<{tx: TransactionCreateItem; todos: ImportTodo[]}>) {
        deps.onImportBatch(creates, deps.guide.handOffProgress());
        deps.guide.markHandedOff();
    }

    async function handleImport() {
        if (importPreparing) return;
        const session = getClientSessionGeneration();
        importPreparing = true;
        try {
            if (!(await deps.refreshCandidates()) || !deps.open() || !isClientSessionCurrent(session)) return;
            if (deps.review.step4HasUnresolvedSelected || deps.review.step4SelectedCount === 0) return;
            if (!deps.duplicates.duplicateRecheckDone) {
                const context = deps.wizardDataEpoch();
                const previousSelection = new Set(
                    deps
                        .mergedTransactions()
                        .filter((row) => row.selected && !deps.review.beforeOpeningIndices.has(row.index))
                        .map((row) => row.index),
                );
                const changedGroups = await deps.duplicates.refreshDuplicateReport(true);
                if (!deps.open() || context !== deps.wizardDataEpoch() || !isClientSessionCurrent(session) || deps.duplicates.duplicateRecheckError || !deps.duplicates.duplicateRecheckDone) return;
                // The groups already arbitrated kept their choices through the recheck: only one the
                // user has not seen in its current form is a reason to go back to that step.
                if (changedGroups.length > 0) {
                    notify({
                        name: 'tx.import.duplicates.changed',
                        detail: {groups: changedGroups.map((group) => ({key: group.key, memberIndices: [...group.memberIndices].sort((a, b) => a - b)}))},
                        toast: {variant: 'warning', message: deps.t('importWizard.duplicatesChangedReview')},
                    });
                    deps.goTo('duplicates');
                    return;
                }
                const currentSelection = deps
                    .mergedTransactions()
                    .filter((row) => row.selected && !deps.review.beforeOpeningIndices.has(row.index))
                    .map((row) => row.index);
                if (currentSelection.length !== previousSelection.size || currentSelection.some((index) => !previousSelection.has(index))) {
                    notify({
                        name: 'tx.import.selection.changed',
                        detail: {previousIndices: [...previousSelection], currentIndices: currentSelection},
                        toast: {variant: 'warning', message: deps.t('importWizard.selectionChangedReview')},
                    });
                    return;
                }
            }
            if (deps.review.step4HasUnresolvedSelected || deps.review.step4SelectedCount === 0) return;
            const finalList = deps.review.buildFinalTxList();
            // A report set brings the bank's truth points: compare them with what LibreFolio will
            // know, and stop on "Align with the bank" only when there is something to show (§4.6).
            const sources = truthSourcesOf(deps.parseResults());
            if (sources.length > 0) {
                const context = deps.wizardDataEpoch();
                const view = await deps.gapFix.computeGapFixView(sources, finalList);
                if (!deps.open() || context !== deps.wizardDataEpoch() || !isClientSessionCurrent(session)) return;
                if (gapFixHasSomethingToShow(view)) {
                    deps.gapFix.gapFixView = view;
                    deps.gapFix.gapFixSelected = new Set(defaultGapFixSelection(view));
                    deps.goTo('gapFix');
                    return;
                }
            }
            handOffToEditor(finalList);
        } finally {
            importPreparing = false;
        }
    }

    function reset() {
        importPreparing = false;
    }

    return {
        get importPreparing() {
            return importPreparing;
        },
        handOffToEditor,
        handleImport,
        reset,
    };
}
