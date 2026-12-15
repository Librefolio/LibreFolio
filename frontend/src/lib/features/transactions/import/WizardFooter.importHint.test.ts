// @vitest-environment jsdom
/**
 * WizardFooter — the reason written beside «Import» on the last step (Vitest + jsdom).
 *
 * With no row selected the button is off. The text beside it says why: «select at least one transaction» when a row could be
 * selected, but when every row is dated before the broker's opening (a new broker, opened today, and a file of older
 * rows: `step4AllBeforeOpening`) the reason is that, with the number of rows (`step4BeforeOpeningCount`), so the user need not scroll to the
 * warning under the table. The element is `import-wizard-import-hint`, its `data-reason` names the case (`before-opening`,
 * `empty`, `unresolved`, `duplicates`); the words are proved by key and number, never by a translation.
 *
 * Text: `$lib/i18n` is a key echo (`key(name=value)`).
 */
import {afterEach, describe, expect, it, vi} from 'vitest';
import type {ComponentProps} from 'svelte';
import {readable, writable} from 'svelte/store';
import {cleanup, render, screen} from '$test/component';

vi.mock('$lib/i18n', async (importOriginal) => {
    const actual = await importOriginal<typeof import('$lib/i18n')>();
    const shown = (key: string, options?: {values?: Record<string, unknown>}) => {
        const values = options?.values;
        if (!values) return key;
        const listed = Object.keys(values)
            .sort()
            .map((name) => `${name}=${String(values[name])}`);
        return `${key}(${listed.join(', ')})`;
    };
    const translator = readable(shown);
    return {...actual, _: translator, t: translator, locale: writable('en')};
});

import WizardFooter from './WizardFooter.svelte';

type Props = ComponentProps<typeof WizardFooter>;

/** The footer on the review step, with nothing selected and nothing wrong unless a test says so. */
function footer(over: Record<string, unknown> = {}) {
    const props = {
        assetGroups: [],
        brokersLoading: false,
        candidatesRefreshing: false,
        currentStepId: 'review',
        duplicateRecheckRunning: false,
        importPreparing: false,
        pendingFiles: [],
        selectedFiles: [],
        step1Continuing: false,
        uploading: false,
        usingCachedResults: false,
        assetGroupOpenProposals: 0,
        fixStepPendingCount: 0,
        gapFixSelectedTotal: 0,
        parseCompletedCount: 0,
        parseDone: true,
        parseHasErrors: false,
        parseHasSuccess: true,
        parseParsing: false,
        parseTotalCount: 0,
        parseUnits: [],
        resolverPartialCount: 0,
        setBlockReason: null,
        step1CanProceed: false,
        step1HasUnassigned: false,
        step1ValidCount: 0,
        step2CanParse: false,
        step3CanContinue: false,
        step4CanImport: false,
        step4HasUnresolvedSelected: false,
        step4SelectedCount: 0,
        step4SelectedDuplicateCount: 0,
        step4BeforeOpeningCount: 0,
        step4AllBeforeOpening: false,
        step4BeforeHistoryCount: 0,
        step4AllBeforeHistory: false,
        ungroupedFiles: [],
        clearAllPendingFiles: () => {},
        goBack: () => {},
        goNext: () => {},
        handleClose: () => {},
        handleGapFixContinue: () => {},
        handleImport: async () => {},
        ...over,
    } as unknown as Props;
    return render(WizardFooter, {props});
}

const hint = () => screen.getByTestId('import-wizard-import-hint');

describe('WizardFooter — the reason beside «Import»', () => {
    afterEach(() => cleanup());

    it('every row is before the opening and none can be selected: it says so, with how many', () => {
        footer({step4BeforeOpeningCount: 4, step4AllBeforeOpening: true});

        expect(hint().getAttribute('data-reason')).toBe('before-opening');
        expect(hint().textContent).toContain('importWizard.importDisabledBeforeOpening(n=4)');
    });

    it('every row is before the start of the broker’s history (already represented): it says so, with how many', () => {
        footer({step4BeforeHistoryCount: 6, step4AllBeforeHistory: true});

        expect(hint().getAttribute('data-reason')).toBe('before-history');
        expect(hint().textContent).toContain('importWizard.importDisabledBeforeHistory(n=6)');
    });

    it('rows before the opening and before the history, none else: the opening is the reason shown', () => {
        footer({step4BeforeOpeningCount: 2, step4AllBeforeOpening: true, step4BeforeHistoryCount: 4, step4AllBeforeHistory: true});

        expect(hint().getAttribute('data-reason')).toBe('before-opening');
    });

    it('some rows before the opening but others importable, none selected: the old «select at least one», not a false reason', () => {
        footer({step4BeforeOpeningCount: 2, step4AllBeforeOpening: false});

        expect(hint().getAttribute('data-reason')).toBe('empty');
    });

    it('nothing selected, none before the opening: the old «select at least one»', () => {
        footer();

        expect(hint().getAttribute('data-reason')).toBe('empty');
        expect(hint().textContent).toContain('importWizard.importDisabledEmpty');
    });

    it('rows selected: the rows before the opening do not take the hint, the import is possible', () => {
        footer({step4SelectedCount: 3, step4BeforeOpeningCount: 2, step4CanImport: true});

        expect(screen.queryByTestId('import-wizard-import-hint')).toBeNull();
    });

    it('rows selected with duplicates among them: the duplicates hint stays', () => {
        footer({step4SelectedCount: 3, step4SelectedDuplicateCount: 1, step4BeforeOpeningCount: 2, step4CanImport: true});

        expect(hint().getAttribute('data-reason')).toBe('duplicates');
    });

    it('an unresolved selected row: the unresolved hint stays', () => {
        footer({step4SelectedCount: 3, step4HasUnresolvedSelected: true});

        expect(hint().getAttribute('data-reason')).toBe('unresolved');
    });
});
