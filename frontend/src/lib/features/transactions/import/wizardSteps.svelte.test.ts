// @vitest-environment jsdom
/**
 * wizardSteps — the step machine of the import wizard: which steps are in the bar, Next, Back, a click on the bar and the
 * protected close (Vitest). The wizard's data is faked: each fact the machine asks about is a rune the test sets, and each
 * thing it asks the wizard to do is a spy. The wizard itself is walked in ImportWizardModal.test.ts.
 */
import {describe, expect, it, vi} from 'vitest';
import type {PendingFileEntry} from './wizardTypes';
import {createWizardSteps, type WizardStepsDeps} from './wizardSteps.svelte';

function setup() {
    const facts = $state({
        open: true,
        content: {assets: false, fix: false, duplicates: false, gapFix: false},
        busy: false,
        notices: 0,
        parsing: false,
        unsavedWork: false,
        files: [] as PendingFileEntry[],
    });
    const upload = {
        get pendingFiles() {
            return facts.files;
        },
        uploadRefusal: null,
        uploadError: null as string | null,
        dropZoneExpanded: false,
        retryRefusedUploads: vi.fn(),
        uploadAllPendingFiles: vi.fn(async () => {}),
        reviewDefaultPluginMismatches: vi.fn(async () => {}),
    };
    const deps = {
        open: () => facts.open,
        hasContent: {assets: () => facts.content.assets, fix: () => facts.content.fix, duplicates: () => facts.content.duplicates, gapFix: () => facts.content.gapFix},
        busy: () => facts.busy,
        invalidateRequests: vi.fn(),
        upload: upload as unknown as WizardStepsDeps['upload'],
        brokersLoading: () => false,
        collectSetWarnings: vi.fn(async () => [] as Awaited<ReturnType<WizardStepsDeps['collectSetWarnings']>>),
        showSetWarnings: vi.fn(),
        loadBrokerFiles: vi.fn(),
        startParse: vi.fn(),
        parseNoticeCount: () => facts.notices,
        parsing: () => facts.parsing,
        abortParse: vi.fn(),
        mergeAllTransactions: vi.fn(),
        refreshCandidates: vi.fn(async () => true),
        duplicateRecheckDone: () => true,
        refreshDuplicateReport: vi.fn(async () => {}),
        clearSelection: vi.fn(),
        resetDownstreamState: vi.fn(),
        dropAlignment: vi.fn(),
        hasUnsavedWork: () => facts.unsavedWork,
        resetState: vi.fn(),
        onClose: vi.fn(),
    };
    const steps = createWizardSteps(deps);
    const bar = () => steps.visibleSteps.map((step) => step.id);
    return {steps, facts, deps, upload, bar};
}

/** A file waiting for its upload, with its broker. */
function pendingFile(over: Partial<PendingFileEntry> = {}): PendingFileEntry {
    return {id: 'f1', brokerId: 7, status: 'pending', ...over} as PendingFileEntry;
}

async function settled(): Promise<void> {
    await new Promise((resolve) => setTimeout(resolve, 0));
}

describe('createWizardSteps — the walk forward', () => {
    it('shows the steps that have something to do, and always the current one', () => {
        const {steps, facts, bar} = setup();
        expect(bar()).toEqual(['upload', 'select', 'analyze', 'review']);

        facts.content.fix = true;
        expect(bar()).toEqual(['upload', 'select', 'analyze', 'fix', 'review']);

        steps.currentStepId = 'fix';
        facts.content.fix = false;
        expect(bar()).toContain('fix');
    });

    it('from the selection it opens the analysis and asks for the parse', () => {
        const {steps, deps} = setup();
        steps.currentStepId = 'select';

        steps.goNext();

        expect(steps.currentStepId).toBe('analyze');
        expect(deps.startParse).toHaveBeenCalledTimes(1);
    });

    it('asks to acknowledge the parser notices once, then merges and lands on the first step with work', async () => {
        const {steps, facts, deps} = setup();
        steps.currentStepId = 'analyze';
        facts.notices = 2;
        facts.content.fix = true;

        steps.goNext();
        expect(steps.showWarningConfirm).toBe(true);
        expect(deps.mergeAllTransactions).not.toHaveBeenCalled();

        steps.goNext();
        await settled();

        expect(steps.showWarningConfirm).toBe(false);
        expect(deps.mergeAllTransactions).toHaveBeenCalledTimes(1);
        expect(steps.currentStepId).toBe('fix');
        expect(deps.refreshDuplicateReport).not.toHaveBeenCalled();
    });

    it('skips the empty steps, refreshing the duplicate report before it looks at its step', async () => {
        const {steps, deps} = setup();
        steps.currentStepId = 'analyze';

        steps.goNext();
        await settled();

        expect(deps.refreshDuplicateReport).toHaveBeenCalledTimes(1);
        expect(steps.currentStepId).toBe('review');
    });

    it('does not move while something is running, nor when a newer request overtakes the walk', async () => {
        const {steps, facts} = setup();
        steps.currentStepId = 'analyze';
        facts.busy = true;
        steps.goNext();
        await settled();
        expect(steps.currentStepId).toBe('analyze');

        facts.busy = false;
        steps.goNext();
        steps.invalidate();
        await settled();
        expect(steps.currentStepId).toBe('analyze');
    });
});

describe('createWizardSteps — the first step', () => {
    it('uploads, then opens the selection and loads the broker files', async () => {
        const {steps, facts, deps, upload} = setup();
        facts.files = [pendingFile()];

        steps.goNext();
        expect(steps.step1Continuing).toBe(true);
        await settled();

        expect(upload.uploadAllPendingFiles).toHaveBeenCalledTimes(1);
        expect(upload.reviewDefaultPluginMismatches).toHaveBeenCalledWith(new Set(['f1']));
        expect(steps.currentStepId).toBe('select');
        expect(deps.loadBrokerFiles).toHaveBeenCalledTimes(1);
        expect(steps.step1Continuing).toBe(false);
    });

    it('stays when the server refused a file, and says why', async () => {
        const {steps, facts, upload} = setup();
        facts.files = [pendingFile()];
        upload.uploadAllPendingFiles.mockImplementation(async () => {
            facts.files = [pendingFile({status: 'error', errorMessage: 'no space left'})];
        });

        steps.goNext();
        await settled();

        expect(steps.currentStepId).toBe('upload');
        expect(upload.uploadError).toBe('no space left');
    });

    it('stays on an incomplete report set, with the drop zone open for the missing export', async () => {
        const {steps, facts, deps, upload} = setup();
        facts.files = [pendingFile()];
        const warning = {} as Awaited<ReturnType<WizardStepsDeps['collectSetWarnings']>>[number];
        deps.collectSetWarnings.mockResolvedValue([warning]);

        steps.goNext();
        await settled();

        expect(steps.currentStepId).toBe('upload');
        expect(deps.showSetWarnings).toHaveBeenCalledWith([warning]);
        expect(upload.dropZoneExpanded).toBe(true);
    });
});

describe('createWizardSteps — back', () => {
    it('Back walks the visible steps, stops an analysis in flight and drops the alignment it leaves', () => {
        const {steps, facts, deps} = setup();
        facts.content.fix = true;
        steps.currentStepId = 'review';

        steps.goBack();
        expect(steps.currentStepId).toBe('fix');
        expect(deps.invalidateRequests).toHaveBeenCalledTimes(1);
        expect(deps.dropAlignment).toHaveBeenCalledTimes(1);

        steps.goBack();
        expect(steps.currentStepId).toBe('analyze');
        expect(deps.abortParse).not.toHaveBeenCalled();

        facts.parsing = true;
        steps.goBack();
        expect(steps.currentStepId).toBe('select');
        expect(deps.abortParse).toHaveBeenCalledTimes(1);

        steps.goBack();
        steps.goBack();
        expect(steps.currentStepId).toBe('upload');
    });

    it('a click on the bar only goes back; the selection drops what was built, the upload also the selection', () => {
        const {steps, deps} = setup();
        steps.currentStepId = 'analyze';

        steps.goToStep('review');
        expect(steps.currentStepId).toBe('analyze');
        expect(deps.invalidateRequests).not.toHaveBeenCalled();

        steps.goToStep('select');
        expect(steps.currentStepId).toBe('select');
        expect(deps.resetDownstreamState).toHaveBeenCalledTimes(1);
        expect(deps.clearSelection).not.toHaveBeenCalled();

        steps.goToStep('upload');
        expect(steps.currentStepId).toBe('upload');
        expect(deps.resetDownstreamState).toHaveBeenCalledTimes(2);
        expect(deps.clearSelection).toHaveBeenCalledTimes(1);
    });
});

describe('createWizardSteps — the protected close', () => {
    it('closes at once when there is nothing to lose', () => {
        const {steps, deps} = setup();

        steps.handleClose();

        expect(steps.confirmCloseOpen).toBe(false);
        expect(deps.onClose).toHaveBeenCalledTimes(1);
    });

    it('asks first with work in progress; Cancel changes nothing, Discard resets before closing', () => {
        const {steps, facts, deps} = setup();
        facts.unsavedWork = true;

        steps.handleClose();
        expect(steps.confirmCloseOpen).toBe(true);
        expect(deps.onClose).not.toHaveBeenCalled();

        steps.cancelDiscard();
        expect(steps.confirmCloseOpen).toBe(false);
        expect(deps.resetState).not.toHaveBeenCalled();

        steps.handleClose();
        steps.confirmDiscard();
        expect(steps.confirmCloseOpen).toBe(false);
        expect(deps.resetState).toHaveBeenCalledTimes(1);
        expect(deps.onClose).toHaveBeenCalledTimes(1);
        expect(deps.resetState.mock.invocationCallOrder[0]).toBeLessThan(deps.onClose.mock.invocationCallOrder[0]);
    });

    it('a reset goes back to the upload', () => {
        const {steps, facts} = setup();
        facts.unsavedWork = true;
        steps.currentStepId = 'review';
        steps.handleClose();

        steps.reset();

        expect(steps.currentStepId).toBe('upload');
        expect(steps.confirmCloseOpen).toBe(false);
    });
});
