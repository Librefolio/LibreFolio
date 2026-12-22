// @vitest-environment jsdom
/**
 * FixFlaggedStep — component test (Vitest + jsdom).
 *
 * Subject: the F11 report-an-issue note. The wizard's fix step asks the user to
 * repair rows the broker plugin could not read; when the plugin itself is at
 * fault, the user needs a visible path to report it, so the step renders a
 * warning InfoBanner with a link to open a GitHub issue. The contract under
 * test: the banner is the *warning* variant, the link lives inside it, points
 * at the repo's new-issue page, and opens in a new tab with noopener.
 *
 * The step's interactive row editing (pickers, split editors, type select) is
 * out of scope here — those controls mount inside expanded rows, and the rows
 * below stay collapsed.
 *
 * Nothing here asserts translated text: the banner copy comes from the
 * four-language catalogue; the anchors are `info-banner-warning` (the
 * InfoBanner variant contract) and `fix-step-report-issue-link`.
 */
import {beforeAll, describe, expect, it, vi} from 'vitest';

vi.mock('$lib/api', () => ({
    zodiosApi: new Proxy(
        {},
        {
            get() {
                return vi.fn(async () => undefined);
            },
        },
    ),
}));

import {render, screen, setupI18n, waitFor} from '$test/component';
import {addMessages} from 'svelte-i18n';
import FixFlaggedStep from './FixFlaggedStep.svelte';

/** One flagged row with an unreadable-quantity blocker, left pending. */
function flaggedRow(index: number) {
    return {
        index,
        tx: {type: 'BUY', date: '2026-01-10', asset_id: null, quantity: null, cash: {code: 'EUR', amount: '-100'}},
        todos: [{field: 'quantity', severity: 'blocker' as const, reasonCode: 'missing_quantity', message: 'NEEDLE-QUANTITY-UNREADABLE'}],
        decision: null,
    };
}

function mountStep(rows: ReturnType<typeof flaggedRow>[], expanded: number[] = []) {
    return render(FixFlaggedStep, {
        rows,
        analysisAssets: [],
        expanded: new Set<number>(expanded),
        ontoggle: vi.fn(),
        onapply: vi.fn(),
        onaccept: vi.fn(),
        onacceptall: vi.fn(),
        oncreateasset: vi.fn(),
        onreset: vi.fn(),
        onresetall: vi.fn(),
        onreopen: vi.fn(),
    });
}

beforeAll(async () => {
    await setupI18n();
});

describe('FixFlaggedStep — report-issue note (F11)', () => {
    it('renders a warning banner containing the GitHub new-issue link when rows are present', async () => {
        mountStep([flaggedRow(0), flaggedRow(1)]);

        // Barrier: the step rendered its rows before the banner is read.
        await waitFor(() => expect(screen.getByTestId('fix-step-rows')).toBeInTheDocument());

        const banner = screen.getByTestId('info-banner-warning');
        const link = screen.getByTestId('fix-step-report-issue-link');
        expect(banner.contains(link)).toBe(true);
        expect(link).toHaveAttribute('href', 'https://github.com/Librefolio/LibreFolio/issues/new');
        expect(link).toHaveAttribute('target', '_blank');
        expect(link.getAttribute('rel')).toContain('noopener');
    });

    it('keeps the note visible in the nothing-flagged state too', async () => {
        // The hint is about the *step*, not about the rows: an all-clean import
        // can still be the sign of a plugin that read nothing at all.
        mountStep([]);

        await waitFor(() => expect(screen.getByTestId('fix-step-empty')).toBeInTheDocument());

        expect(screen.getByTestId('info-banner-warning')).toBeInTheDocument();
        expect(screen.getByTestId('fix-step-report-issue-link')).toBeInTheDocument();
    });
});

describe('FixFlaggedStep — the todo wording keeps its values (O-5)', () => {
    it('writes the ticker and the quantity of a possible split, never the raw {placeholders}', async () => {
        const row = {
            ...flaggedRow(0),
            todos: [{field: 'type', severity: 'blocker' as const, reasonCode: 'possible_split', message: 'plugin wording', context: {ticker: 'ZZTOP', added_quantity: '37'}}],
        };
        const {container} = mountStep([row]);

        await waitFor(() => expect(screen.getByTestId('fix-step-rows')).toBeInTheDocument());

        const text = container.textContent ?? '';
        expect(text).toContain('ZZTOP');
        expect(text).toContain('37');
        expect(text).not.toContain('{ticker}');
        expect(text).not.toContain('{added_quantity}');
    });
});

describe('FixFlaggedStep — the evidence comment of a todo is worded by its reason code', () => {
    it('shows importWizard.brimEvidence.<reasonCode> with the context, not the plugin comment', async () => {
        addMessages('en', {importWizard: {brimEvidence: {probe_fix_evidence: 'PROBE-CATALOGUE-COMMENT row {row}'}}});
        const row = {
            ...flaggedRow(0),
            todos: [
                {
                    field: 'quantity',
                    severity: 'blocker' as const,
                    reasonCode: 'probe_fix_evidence',
                    message: 'plugin wording',
                    context: {row: 58},
                    evidence: [{title: 'Probe table', headers: ['A'], rows: [['a1']], row_numbers: [58], comment: 'PROBE-PLUGIN-COMMENT'}],
                },
            ],
        };
        mountStep([row], [0]);

        await waitFor(() => expect(screen.getByTestId('brim-evidence-comment')).toBeInTheDocument());

        expect(screen.getByTestId('brim-evidence-comment').textContent?.trim()).toBe('PROBE-CATALOGUE-COMMENT row 58');
    });
});

describe('FixFlaggedStep — the split hints are worded by their codes', () => {
    it('shows importWizard.brimSuggestion.<code> where the key exists, the plugin sentence where it does not', async () => {
        addMessages('en', {importWizard: {brimSuggestion: {probe_hint_a: 'PROBE-CATALOGUE-HINT A'}}});
        const row = {
            ...flaggedRow(0),
            todos: [
                {
                    field: 'cash',
                    severity: 'blocker' as const,
                    reasonCode: 'probe_split_hints',
                    message: 'plugin wording',
                    context: {
                        row: 58,
                        split_hint: 'trade_charges',
                        split_suggestions: ['PROBE-PLUGIN-HINT A', 'PROBE-PLUGIN-HINT B', ''],
                        split_suggestion_codes: ['probe_hint_a', 'probe_hint_unworded', 'probe_hint_a'],
                    },
                },
            ],
        };
        mountStep([row], [0]);

        const hints = await screen.findByTestId('fix-step-split-hints');

        expect(Array.from(hints.querySelectorAll('li')).map((li) => li.textContent?.trim())).toEqual(['PROBE-CATALOGUE-HINT A', 'PROBE-PLUGIN-HINT B']);
    });
});

describe('FixFlaggedStep — the split panel writes amounts with the currency’s decimals (FMT-1)', () => {
    it('a JPY purchase and its nominal carry no decimals', async () => {
        const base = flaggedRow(0);
        const row = {
            ...base,
            tx: {...base.tx, cash: {code: 'JPY', amount: '-46000'}},
            todos: [{field: 'cash', severity: 'blocker' as const, reasonCode: 'probe_split_nominal', message: 'plugin wording', context: {row: 58, split_hint: 'trade_charges', compare_nominal: true, nominale: '50000'}}],
        };
        mountStep([row], [0]);

        const panel = await screen.findByTestId('fix-step-split');

        expect(panel.textContent).toMatch(/46,000 JPY/);
        expect(panel.textContent).toMatch(/50,000 JPY/);
        expect(panel.textContent).not.toMatch(/\.00/);
    });
});
