/**
 * The import wizard's side of the onboarding guide: while the wizard is open the guide follows its current step; a Bulk
 * guide that was running is queued first; closing without handing rows to the editor makes the guide restart at the first
 * step next time. Once rows are handed over, the guide belongs to the editor and the wizard leaves it alone.
 */
import {onboardingGuide, type ImportGuideStepId} from '$lib/features/onboarding/onboardingGuide.svelte';
import type {StepId} from './wizardTypes';

export interface WizardGuideDeps {
    open: () => boolean;
    currentStepId: () => StepId;
    visibleSteps: () => ReadonlyArray<{id: StepId}>;
}

function importGuideStep(id: StepId): ImportGuideStepId {
    return `import.${id}` as ImportGuideStepId;
}

/** Call during component initialisation: it registers the effect that follows the steps. */
export function createWizardGuide({open, currentStepId, visibleSteps}: WizardGuideDeps) {
    let observedOpen = false;
    let handedOff = false;

    $effect(() => {
        const isOpen = open();
        const step = currentStepId();
        const steps = visibleSteps();
        const stepIndex = steps.findIndex((candidate) => candidate.id === step);
        const progress = {
            current: Math.max(stepIndex + 1, 1),
            total: steps.length,
        };
        if (isOpen) {
            if (!observedOpen) {
                observedOpen = true;
                handedOff = false;
                if (onboardingGuide.active?.flow === 'transaction_bulk_guide') {
                    onboardingGuide.queueContextual('transaction_bulk_guide', onboardingGuide.active.stepId);
                    onboardingGuide.dismissHost();
                }
            }
            if (handedOff) return;
            if (onboardingGuide.active?.flow === 'import_guide' && onboardingGuide.active.stepId === importGuideStep(step)) {
                onboardingGuide.setStep(importGuideStep(step), progress);
            } else if (!onboardingGuide.active) {
                onboardingGuide.startImportAt(importGuideStep(step), progress);
            }
            return;
        }
        if (observedOpen && !handedOff && onboardingGuide.active?.flow === 'import_guide') {
            onboardingGuide.dismissHost({restartAtFirst: true});
        }
        observedOpen = false;
        handedOff = false;
    });

    return {
        /** The progress the editor's guide continues from: one past the wizard's last step. */
        handOffProgress() {
            const count = visibleSteps().length;
            return {current: count + 1, total: count + 1};
        },
        /** The rows are in the editor: from now on the guide is theirs. */
        markHandedOff() {
            if (onboardingGuide.active?.flow === 'import_guide') {
                handedOff = true;
            }
        },
    };
}
