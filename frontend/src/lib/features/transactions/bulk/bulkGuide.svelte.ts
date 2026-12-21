/**
 * bulkGuide.svelte.ts — the onboarding guides inside the Bulk editor (1.5, FS-E10b, moved out of `TransactionBulkModal`
 * unchanged): the anchors the guides point at (the Save button, the selection bar wherever it is drawn), the Import
 * guide's «bulk» step handed over from the import wizard, and the Bulk guide's own steps (workspace, validation,
 * selection, save), each offered once per opening when what it explains is on screen.
 *
 * The editor's state is read through `ctx`; what the guides have already seen in this opening is this module's. The
 * module's effects and its clean-up belong to the editor that creates it.
 */
import {onDestroy, untrack} from 'svelte';
import {guideAnchors} from '$lib/features/onboarding/guideAnchors.svelte';
import {onboardingGuide} from '$lib/features/onboarding/onboardingGuide.svelte';
import {TRANSACTION_BULK_STEP_IDS, type TransactionBulkStepId} from '$lib/features/onboarding/onboardingGuideCatalog';
import type {PendingOp} from './txBulkTypes';
import type {WorkspaceIntent} from './TransactionBulkModal.svelte';

/** What the guides read and write of the editor. */
export interface BulkGuideContext {
    importGuideBulkReady: boolean;
    importGuideBulkProgress: {current: number; total: number} | undefined;
    readonly open: boolean;
    readonly intent: WorkspaceIntent | undefined;
    readonly formOpen: boolean;
    readonly importWizardOpen: boolean;
    readonly pickerOpen: boolean;
    readonly suggestPickerOpen: boolean;
    readonly promoteMergeOpen: boolean;
    readonly scheduler: {state: {validateRuns: number; isPending: boolean; isValidating: boolean}};
    readonly bulkTableSelectedRows: PendingOp[];
    readonly visibleOps: PendingOp[];
    readonly commitDisabled: boolean;
    readonly commitButtonEl: HTMLElement | undefined;
    readonly bulkBodyEl: HTMLElement | undefined;
}

export function createBulkGuide(ctx: BulkGuideContext) {
    let guideBulkObservedOpen = false;
    let nestedGuideHostObserved = false;
    let bulkGuideAttemptedForOpen = new Set<TransactionBulkStepId>();
    let bulkValidationObserved = false;
    let bulkSelectionObserved = false;
    let bulkSaveObserved = false;

    onDestroy(() => {
        if (onboardingGuide.active?.flow === 'transaction_bulk_guide') {
            onboardingGuide.dismissHost({restartAtFirst: true});
        }
        onboardingGuide.clearQueued('transaction_bulk_guide');
    });

    $effect(() => {
        const el = ctx.commitButtonEl;
        if (!el) return;
        const releases = ['import.bulk.save-all', 'transaction.bulk.save'].map((id) => guideAnchors.register(id, el));
        return () => releases.forEach((release) => release());
    });

    // The Bulk guide's «selection» step points at the selection bar (77 SEL-E). The table's panel draws it, at the top of
    // the table or, once scrolled away, in the balloon at the bottom — another element: the anchor follows whichever is on
    // screen while rows are ticked.
    $effect(() => {
        const body = ctx.bulkBodyEl;
        if (!body || ctx.bulkTableSelectedRows.length === 0) return;
        let current: HTMLElement | null = null;
        let unregister: (() => void) | null = null;
        const follow = () => {
            const bar = body.querySelector<HTMLElement>('[data-testid="selection-toolbar"]');
            if (bar === current) return;
            unregister?.();
            current = bar;
            unregister = bar ? guideAnchors.register('transaction.bulk.selection', bar) : null;
        };
        // The registry is reactive: registering inside the effect would make the effect depend on it
        untrack(follow);
        const observer = new MutationObserver(follow);
        observer.observe(body, {childList: true, subtree: true});
        return () => {
            observer.disconnect();
            unregister?.();
        };
    });

    $effect(() => {
        if (!ctx.importWizardOpen) return;
        ctx.importGuideBulkReady = false;
        ctx.importGuideBulkProgress = undefined;
    });

    $effect(() => {
        const isOpen = ctx.open;
        if (isOpen && onboardingGuide.active?.flow === 'import_guide' && onboardingGuide.active.stepId === 'import.bulk') {
            guideBulkObservedOpen = true;
            return;
        }
        if (!isOpen && guideBulkObservedOpen && onboardingGuide.active?.flow === 'import_guide' && onboardingGuide.active.stepId === 'import.bulk') {
            onboardingGuide.dismissHost({restartAtFirst: true});
        }
        if (!isOpen) guideBulkObservedOpen = false;
    });

    $effect(() => {
        const isOpen = ctx.open;
        const nestedOpen = ctx.formOpen || ctx.importWizardOpen || ctx.pickerOpen || ctx.suggestPickerOpen || ctx.promoteMergeOpen;
        const validationReady = ctx.scheduler.state.validateRuns > 0 && !ctx.scheduler.state.isPending && !ctx.scheduler.state.isValidating;
        const selectionReady = ctx.bulkTableSelectedRows.length > 0;
        const saveReady = ctx.visibleOps.length > 0 && !ctx.commitDisabled;
        if (!isOpen) {
            if (onboardingGuide.active?.flow === 'transaction_bulk_guide') {
                onboardingGuide.dismissHost({restartAtFirst: true});
            }
            onboardingGuide.clearQueued('transaction_bulk_guide');
            nestedGuideHostObserved = false;
            bulkGuideAttemptedForOpen = new Set();
            bulkValidationObserved = false;
            bulkSelectionObserved = false;
            bulkSaveObserved = false;
            ctx.importGuideBulkReady = false;
            ctx.importGuideBulkProgress = undefined;
            return;
        }
        if (validationReady) bulkValidationObserved = true;
        if (selectionReady) bulkSelectionObserved = true;
        if (saveReady) bulkSaveObserved = true;
        if (nestedOpen) {
            nestedGuideHostObserved = true;
            return;
        }
        const bridgeIntent = ctx.intent?.action === 'create' || ctx.intent?.action === 'import';
        const overviewReady = !bridgeIntent || nestedGuideHostObserved;
        if (!onboardingGuide.active && ctx.importGuideBulkReady) {
            const started = onboardingGuide.startImportAt('import.bulk', ctx.importGuideBulkProgress);
            ctx.importGuideBulkReady = false;
            ctx.importGuideBulkProgress = undefined;
            if (started) return;
        }
        const availability: Record<TransactionBulkStepId, boolean> = {
            'transaction.bulk.workspace': overviewReady,
            'transaction.bulk.validation': bulkValidationObserved && validationReady,
            'transaction.bulk.selection': bulkSelectionObserved && selectionReady,
            'transaction.bulk.save': bulkSaveObserved && saveReady,
        };
        for (const stepId of TRANSACTION_BULK_STEP_IDS) {
            if (availability[stepId] && !bulkGuideAttemptedForOpen.has(stepId)) {
                onboardingGuide.queueContextual('transaction_bulk_guide', stepId);
            } else if (!availability[stepId] && !(onboardingGuide.active?.flow === 'transaction_bulk_guide' && onboardingGuide.active.stepId === stepId)) {
                onboardingGuide.clearQueued('transaction_bulk_guide', stepId);
            }
        }
        const activeFlow = onboardingGuide.active?.flow;
        const activeStep = onboardingGuide.active?.stepId;
        if (activeFlow === 'transaction_bulk_guide' && activeStep === 'transaction.bulk.selection' && !selectionReady) {
            onboardingGuide.dismissHost({restartAtFirst: true});
            bulkGuideAttemptedForOpen.delete('transaction.bulk.selection');
            return;
        }
        if (activeFlow === 'transaction_bulk_guide' && activeStep === 'transaction.bulk.save' && !saveReady) {
            onboardingGuide.dismissHost({restartAtFirst: true});
            bulkGuideAttemptedForOpen.delete('transaction.bulk.save');
            return;
        }
        if (onboardingGuide.active) return;
        for (const stepId of TRANSACTION_BULK_STEP_IDS) {
            if (!availability[stepId] || !onboardingGuide.queuedGuides.some((queued) => queued.flow === 'transaction_bulk_guide' && queued.stepId === stepId)) continue;
            onboardingGuide.maybeStartQueued('transaction_bulk_guide', stepId);
            bulkGuideAttemptedForOpen.add(stepId);
            break;
        }
    });
}
