/**
 * The step machine of the import wizard: which steps exist, which one is shown, Next, Back and a click on the bar, and the
 * protected close. The wizard keeps the data (files, parse results, rows, resolutions); this module only moves between the
 * steps and asks the wizard, through its dependencies, to build or drop what a step needs.
 *
 * `fix` and `duplicates` only appear when they have something to do. A wizard that always shows every step, half of them
 * empty, teaches the user to click through without reading — which is exactly the habit that makes a review step useless.
 *
 * Order matters and encodes the invariant that motivated the split: nothing is compared against the database until the data
 * is complete. Understand → unify → correct → compare → review. A report set adds, after the review, the alignment with the
 * bank (`gapFix`): what the bank states at its truth points against what LibreFolio will know.
 *
 * `assets` sits before `fix` deliberately. The correction step asks the user to attach an asset to a flagged row, and its
 * list is derived from the resolutions: unify afterwards and the same security would appear twice there, indistinguishable,
 * so half the rows would land on half the instrument. Unifying first makes that choice unambiguous and asks it once.
 */
import type {createUploadFlow} from './uploadFlow.svelte';
import type {Step1SetWarning, StepId} from './wizardTypes';

export const STEP_DEFS: ReadonlyArray<{id: StepId; titleKey: string}> = [
    {id: 'upload', titleKey: 'importWizard.step1Title'},
    {id: 'select', titleKey: 'importWizard.step2Title'},
    {id: 'analyze', titleKey: 'importWizard.step3Title'},
    {id: 'assets', titleKey: 'importWizard.stepAssetsTitle'},
    {id: 'fix', titleKey: 'importWizard.stepFixTitle'},
    {id: 'duplicates', titleKey: 'importWizard.stepDuplicatesTitle'},
    {id: 'review', titleKey: 'importWizard.step4Title'},
    {id: 'gapFix', titleKey: 'importWizard.reportSet.gapFix.stepTitle'},
];

const STEP_ORDER: ReadonlyArray<StepId> = STEP_DEFS.map((s) => s.id);

export interface WizardStepsDeps {
    /** Whether the wizard is open: a walk that outlives it is dropped. */
    open: () => boolean;
    /** Whether a conditional step has something to do; the other steps always do. */
    hasContent: {assets: () => boolean; fix: () => boolean; duplicates: () => boolean; gapFix: () => boolean};
    /** A candidate refresh or a duplicate recheck is running: Next waits. */
    busy: () => boolean;
    /** Every request in flight is stale after this, the walk of `enterNextActiveStep` included (`invalidate`). */
    invalidateRequests: () => void;

    /** Step 1: the upload flow, the broker list and the report sets the uploads left incomplete. */
    upload: Pick<ReturnType<typeof createUploadFlow>, 'pendingFiles' | 'uploadRefusal' | 'uploadError' | 'dropZoneExpanded' | 'retryRefusedUploads' | 'uploadAllPendingFiles' | 'reviewDefaultPluginMismatches'>;
    brokersLoading: () => boolean;
    collectSetWarnings: () => Promise<Step1SetWarning[]>;
    showSetWarnings: (warnings: Step1SetWarning[]) => void;
    loadBrokerFiles: () => void;

    /** Steps 2 and 3: the parse. */
    startParse: () => void;
    parseNoticeCount: () => number;
    parsing: () => boolean;
    abortParse: () => void;
    mergeAllTransactions: () => void;

    /** What a walk forward checks on its way. */
    refreshCandidates: () => Promise<boolean>;
    duplicateRecheckDone: () => boolean;
    refreshDuplicateReport: () => Promise<unknown>;

    /** What going back drops. */
    clearSelection: () => void;
    resetDownstreamState: () => void;
    dropAlignment: () => void;

    /** The protected close. */
    hasUnsavedWork: () => boolean;
    resetState: () => void;
    onClose: () => void;
}

export function createWizardSteps(deps: WizardStepsDeps) {
    let currentStepId = $state<StepId>('upload');
    /** Continue on step 1 is running — uploads, the default-plugin check, the report-set check: a second click waits, or it would skip them. */
    let step1Continuing = $state(false);
    /** The parser's notices wait for the user's acknowledgement before the analysis is left. */
    let showWarningConfirm = $state(false);
    let confirmCloseOpen = $state(false);
    /** A walk forward in flight: a newer one, or `invalidate()`, stops it. */
    let navigationEpoch = 0;

    function stepIsActive(id: StepId): boolean {
        // Nothing to unify means nothing to ask: a single-file import where every security is
        // distinct never sees this step. It opens when two extractions were merged, or when the
        // engine found a resemblance it is not confident enough to act on alone.
        if (id === 'assets') return deps.hasContent.assets();
        if (id === 'fix') return deps.hasContent.fix();
        // Database collisions do NOT open this step: there is nothing to arbitrate about
        // them here — they simply arrive at the review deselected. The step exists for the
        // one decision only the user can make: which copy to keep when the same movement
        // appears in two of the files being imported.
        if (id === 'duplicates') return deps.hasContent.duplicates();
        // Reached only from the review's Import, and only with something to show.
        if (id === 'gapFix') return deps.hasContent.gapFix();
        return true;
    }

    /**
     * The step currently shown always stays in the bar even if its reason to exist just
     * disappeared — fixing the last flagged row must not make the step vanish from under
     * the user mid-click.
     */
    let visibleSteps = $derived(STEP_DEFS.filter((s) => s.id === currentStepId || stepIsActive(s.id)));

    let currentStepIndex = $derived(
        Math.max(
            0,
            visibleSteps.findIndex((s) => s.id === currentStepId),
        ),
    );

    function isStepBeforeCurrent(id: StepId): boolean {
        const idx = visibleSteps.findIndex((s) => s.id === id);
        return idx >= 0 && idx < currentStepIndex;
    }

    function goToStep(target: StepId) {
        if (!isStepBeforeCurrent(target)) return;
        deps.invalidateRequests();
        // Leaving the alignment drops it: the next Import recomputes it on the current selection.
        deps.dropAlignment();
        if (target === 'upload') deps.clearSelection();
        if (target === 'upload' || target === 'select') deps.resetDownstreamState();
        currentStepId = target;
    }

    /**
     * Walks forward from `from` and lands on the first step that has something to do.
     * The duplicate report is refreshed just before its step is evaluated: it must be
     * computed on the corrected transactions, otherwise the step would either be skipped
     * on a stale "nothing to arbitrate" or shown with the plugin's original verdict.
     */
    async function enterNextActiveStep(from: StepId) {
        const navigation = ++navigationEpoch;
        const current = () => deps.open() && navigation === navigationEpoch && currentStepId === from;
        if (!(await deps.refreshCandidates())) return;
        if (!current()) return;
        if (from === 'duplicates' && !deps.duplicateRecheckDone()) {
            await deps.refreshDuplicateReport();
            if (!current()) return;
            if (stepIsActive('duplicates')) return;
        }
        for (let i = STEP_ORDER.indexOf(from) + 1; i < STEP_ORDER.length; i++) {
            const id = STEP_ORDER[i];
            if (id === 'duplicates') await deps.refreshDuplicateReport();
            if (!current()) return;
            if (stepIsActive(id)) {
                currentStepId = id;
                return;
            }
        }
        currentStepId = 'review';
    }

    /** Next on step 1: send the files, check what arrived, and only then move to the selection. */
    function leaveUpload() {
        // Next is disabled while the broker list loads; a click that lands anyway waits for it too.
        if (step1Continuing || deps.brokersLoading()) return;
        const upload = deps.upload;
        // A file a refusal left behind (the space limit, say) is sent again with the next Continue.
        upload.retryRefusedUploads();
        const uploadIds = new Set(upload.pendingFiles.filter((f) => f.status === 'pending' && f.brokerId !== null).map((f) => f.id));
        const uploadsNow = uploadIds.size > 0;
        step1Continuing = true;
        void upload
            .uploadAllPendingFiles()
            .then(async () => {
                // A file outside its broker's format is moved, kept or removed before anything reads it as a set.
                // A file the server refused is not there: the wizard stays here, where the refusal is said and the
                // file can be sent again or removed, instead of going on without it (C9-1).
                const refused = upload.pendingFiles.filter((f) => uploadIds.has(f.id) && f.status === 'error');
                if (refused.length > 0) {
                    if (upload.uploadRefusal === null) upload.uploadError = refused[0].errorMessage ?? null;
                    return;
                }
                if (uploadsNow) await upload.reviewDefaultPluginMismatches(uploadIds);
                if (!deps.open() || currentStepId !== 'upload') return;
                // Every file just uploaded was removed: stay here, where new files can be dropped.
                if (uploadsNow && upload.pendingFiles.length === 0) return;
                // A set this upload left incomplete is announced here, where its missing export can
                // still be dropped into the same set; a second Continue goes on regardless (§4.2).
                const warnings = uploadsNow ? await deps.collectSetWarnings() : [];
                if (!deps.open() || currentStepId !== 'upload') return;
                deps.showSetWarnings(warnings);
                if (warnings.length > 0) {
                    upload.dropZoneExpanded = true;
                    return;
                }
                currentStepId = 'select';
                deps.loadBrokerFiles();
            })
            .finally(() => {
                step1Continuing = false;
            });
    }

    function goNext() {
        if (deps.busy()) return;
        if (currentStepId === 'upload') {
            leaveUpload();
        } else if (currentStepId === 'select') {
            currentStepId = 'analyze';
            deps.startParse();
        } else if (currentStepId === 'analyze') {
            if (deps.parseNoticeCount() > 0 && !showWarningConfirm) {
                showWarningConfirm = true;
                return;
            }
            showWarningConfirm = false;
            deps.mergeAllTransactions();
            enterNextActiveStep('analyze');
        } else if (currentStepId === 'assets') {
            enterNextActiveStep('assets');
        } else if (currentStepId === 'fix') {
            enterNextActiveStep('fix');
        } else if (currentStepId === 'duplicates') {
            void enterNextActiveStep('duplicates');
        }
    }

    function goBack() {
        deps.invalidateRequests();
        if (currentStepId === 'analyze' && deps.parsing()) {
            deps.abortParse();
        }
        if (currentStepIndex > 0) {
            currentStepId = visibleSteps[currentStepIndex - 1].id;
        }
        if (currentStepId !== 'gapFix') deps.dropAlignment();
    }

    function handleClose() {
        if (deps.hasUnsavedWork()) {
            confirmCloseOpen = true;
        } else {
            deps.onClose();
        }
    }

    function confirmDiscard() {
        confirmCloseOpen = false;
        deps.resetState();
        deps.onClose();
    }

    function cancelDiscard() {
        confirmCloseOpen = false;
    }

    function invalidate() {
        navigationEpoch += 1;
    }

    function reset() {
        currentStepId = 'upload';
        step1Continuing = false;
        confirmCloseOpen = false;
    }

    return {
        get currentStepId() {
            return currentStepId;
        },
        set currentStepId(value: StepId) {
            currentStepId = value;
        },
        get visibleSteps() {
            return visibleSteps;
        },
        get currentStepIndex() {
            return currentStepIndex;
        },
        get step1Continuing() {
            return step1Continuing;
        },
        get showWarningConfirm() {
            return showWarningConfirm;
        },
        set showWarningConfirm(value: boolean) {
            showWarningConfirm = value;
        },
        get confirmCloseOpen() {
            return confirmCloseOpen;
        },
        goToStep,
        goNext,
        goBack,
        handleClose,
        confirmDiscard,
        cancelDiscard,
        invalidate,
        reset,
    };
}
