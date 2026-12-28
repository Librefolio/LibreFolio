// @vitest-environment jsdom
/**
 * The table «Maximum acceptable cost» (F3a of project 67, step 10a; M30–M33, N1).
 *
 * The figures are the page's (`acceptableCost.ts`, R1-F (b) of project 67), on the preview's total and the λ of its levels:
 * the component shows what the helper counts (its own figures are tested there). Four rows of money in the wrong place,
 * the reference row marked; one column per level; the «Custom» column, highlighted while that choice is active with a λ
 * (M32), kept plain on the λ remembered under another choice (TL-1);
 * «Target first» has no column, a line under the table says so (M33). While the preview waits
 * the figures stay, muted; after a failure the table goes and a line says why. Every figure is the user's money (derived
 * from the total): masked in privacy mode. Nothing reads translated text: figures are compared with the planner's own
 * formatter.
 *
 * Each column's minimum width is derived from the texts it shows (G6d, the developer's call): our `DataTable` cuts a cell
 * that is wider than its column, so the minimum must fit the widest figure (a header never wraps and widens its column by
 * itself). A phone scrolls sideways.
 * The test reads the minimum the column hands the table (`min-width` on its header cell), never a pixel literal: it grows
 * when the figures do.
 */
import {flushSync, tick} from 'svelte';
import {get} from 'svelte/store';
import {afterEach, beforeAll, describe, expect, it, vi} from 'vitest';

vi.mock('$lib/api', () => ({
    zodiosApi: new Proxy({}, {get: () => vi.fn(async () => undefined)}),
    axiosInstance: {get: vi.fn(), post: vi.fn()},
}));

import {cleanup, fireEvent, render, screen, setupI18n, within} from '$test/component';
import {hasTint, mutedOnTint} from '$test/mutedOnTint';
import {setPrivacyEnabled} from '$lib/stores/app/privacyStore.svelte';
import {PRIVACY_PLACEHOLDER} from '$lib/utils/privacy/maskable';
import {t} from '$lib/i18n';
import ProfileHarness from '../../__tests__/ProfileHarness.svelte';
import type {DraftFidelity} from '../draft.svelte';
import {formatExactMoneyCompact, formatExactMoneyPlain, formatPlannerMoneyPlain} from '../format';
import {PlannerPreview, type PreviewReady} from '../preview.svelte';
import {PAC_PLANNER_PROFILE, REBALANCER_PLANNER_PROFILE} from '../profile';
import en from '$lib/i18n/en.json';
import FidelityTable from './FidelityTable.svelte';

beforeAll(async () => {
    await setupI18n();
});

afterEach(() => {
    cleanup();
    setPrivacyEnabled(false);
});

const money = (value: string) => ({value: {kind: 'finite_decimal' as const, value}, currency: 'EUR'});
const number = (value: string) => ({kind: 'finite_decimal' as const, value});
/** The table shows two significant digits and the symbol alone (G6-1), as the mockup («up to 4 €», «2,4 €»). */
const whole = (value: string) => formatExactMoneyCompact(money(value));

/** The mockup's preview on 20 000 €: the table counts 200 / 500 / 1 000 / 2 000, and at λ 0.6 the column 2.4 / 15 / 60 / 240. */
function ready(total = '20000'): PreviewReady {
    return {
        operation: 'preview',
        result_state: 'preview_ready',
        availability: 'ready',
        valuation_currency: 'EUR',
        total: money(total),
        issues: [],
        limit_problems: [],
        items: [],
        fidelity_level_weights: {cost_aware: number('0.25'), balanced: number('1'), faithful: number('4')},
    };
}

function previewWith(state: PlannerPreview['state'], numbers: PreviewReady | null, reason: string | null = null): PlannerPreview {
    const preview = new PlannerPreview({call: vi.fn(), blocked: () => false});
    preview.state = state;
    preview.numbers = numbers;
    preview.reason = reason;
    return preview;
}

const BALANCED: DraftFidelity = {kind: 'level', level: 'balanced'};

function mount(preview: PlannerPreview | null, fidelity: DraftFidelity = BALANCED, rememberedLambda = '', profile = REBALANCER_PLANNER_PROFILE): void {
    render(ProfileHarness, {props: {profile, child: FidelityTable, childProps: {preview, fidelity, rememberedLambda}}});
    flushSync();
}

function cells(level: string): string[] {
    return screen
        .getAllByTestId('rebalancer-planner-fidelity-cell')
        .filter((cell) => cell.getAttribute('data-level') === level)
        .map((cell) => cell.textContent?.trim() ?? '');
}

describe('the table «Maximum acceptable cost»', () => {
    it('shows the rows counted on the preview total, the reference row marked; no «Custom» column for a level', () => {
        mount(previewWith('ready', ready()));
        expect(cells('misplaced').map((text, index) => text.includes(whole(['200', '500', '1000', '2000'][index])))).toEqual([true, true, true, true]);
        expect(cells('balanced').map((text, index) => text.includes(whole(['4', '25', '100', '400'][index])))).toEqual([true, true, true, true]);
        expect(cells('faithful')[3]).toContain(whole('1600'));
        expect(cells('cost_aware')[1]).toContain(whole('6.25'));
        const reference = screen.getAllByTestId('rebalancer-planner-fidelity-cell').filter((cell) => cell.getAttribute('data-reference') === 'true' && cell.getAttribute('data-level') === 'misplaced');
        expect(reference.map((cell) => cell.textContent)).toHaveLength(1);
        expect(reference[0].textContent).toContain(whole('1000'));
        expect(cells('custom')).toEqual([]);
        expect(screen.getByTestId('rebalancer-planner-fidelity-target-first')).toBeTruthy();
        expect(screen.getByTestId('rebalancer-planner-fidelity-total').textContent).toContain(formatExactMoneyPlain(money('20000')));
    });

    it('the «Custom» column is there while that choice is active with a λ', () => {
        mount(previewWith('ready', ready()), {kind: 'custom', lambda: '0.6'});
        expect(cells('custom').map((text, index) => text.includes(whole(['2.4', '15', '60', '240'][index])))).toEqual([true, true, true, true]);
        // G6-2: the «Custom» column stands out; the levels do not.
        const highlighted = (level: string) =>
            screen
                .getAllByTestId('rebalancer-planner-fidelity-cell')
                .filter((cell) => cell.getAttribute('data-level') === level)
                .map((cell) => cell.getAttribute('data-highlight'));
        expect(highlighted('custom')).toEqual(['true', 'true', 'true', 'true']);
        expect(highlighted('balanced')).toEqual(['false', 'false', 'false', 'false']);
        cleanup();

        // Another choice: the column goes; «Custom» without a λ yet has none either.
        mount(previewWith('ready', ready()), BALANCED);
        expect(cells('custom')).toEqual([]);
        cleanup();
        mount(previewWith('ready', ready()), {kind: 'custom', lambda: ''});
        expect(cells('custom')).toEqual([]);
    });

    it('a figure remembered keeps the «Custom» column under another choice, not highlighted (TL-1)', () => {
        const highlighted = (): (string | null)[] =>
            screen
                .getAllByTestId('rebalancer-planner-fidelity-cell')
                .filter((cell) => cell.getAttribute('data-level') === 'custom')
                .map((cell) => cell.getAttribute('data-highlight'));
        mount(previewWith('ready', ready()), BALANCED, '0.6');
        expect(cells('custom').map((text, index) => text.includes(whole(['2.4', '15', '60', '240'][index])))).toEqual([true, true, true, true]);
        expect(highlighted()).toEqual(['false', 'false', 'false', 'false']);
        cleanup();
        // «Target first» too: the column is a comparison, whatever the choice.
        mount(previewWith('ready', ready()), {kind: 'target_first'}, '0.6');
        expect(highlighted()).toEqual(['false', 'false', 'false', 'false']);
        cleanup();
        // «Custom» chosen reads its own λ, never the one remembered: a new figure still converting has no column.
        mount(previewWith('ready', ready()), {kind: 'custom', lambda: ''}, '0.6');
        expect(cells('custom')).toEqual([]);
    });

    it('stale figures go quiet, the ones on the tint of the «Custom» column no further than the secondary text', () => {
        mount(previewWith('waiting', ready()), {kind: 'custom', lambda: '0.6'});
        const table = screen.getByTestId('rebalancer-planner-fidelity');
        expect(table.getAttribute('data-stale'), 'premise').toBe('true');
        expect(hasTint(table), 'premise: the chosen column is tinted').toBe(true);
        expect(mutedOnTint(table)).toEqual([]);
    });

    it('stale figures stay, marked; a failed preview removes the table and says why', () => {
        mount(previewWith('waiting', ready()));
        expect(screen.getByTestId('rebalancer-planner-fidelity').getAttribute('data-stale')).toBe('true');
        expect(cells('balanced')).toHaveLength(4);
        cleanup();

        mount(previewWith('error', null, 'allocation.price_missing'));
        expect(screen.queryAllByTestId('rebalancer-planner-fidelity-cell')).toHaveLength(0);
        expect(screen.getByTestId('rebalancer-planner-fidelity-reason').getAttribute('data-reason')).toBe('allocation.price_missing');
    });

    it.each([
        ['PAC', PAC_PLANNER_PROFILE, 'pac-planner'],
        ['Rebalancer', REBALANCER_PLANNER_PROFILE, 'rebalancer-planner'],
    ] as const)('%s: a scenario past the size limit is told in the words of the calculation (PN §9.30)', (_tool, profile, prefix) => {
        mount(previewWith('error', null, 'input_limit_exceeded'), BALANCED, '', profile);

        const line = screen.getByTestId(`${prefix}-fidelity-reason`).textContent?.trim();
        expect(line).toBe(get(t)('tools.pacAllocator.planner.toolErrors.input_limit_exceeded'));
        expect(line).not.toBe(get(t)('tools.portfolioRebalancer.planner.strategy.fidelityTable.unavailable'));
    });

    it('every figure is masked in privacy mode, both ways', async () => {
        mount(previewWith('ready', ready()));
        const shown = whole('400');

        setPrivacyEnabled(true);
        flushSync();
        await tick();
        expect(cells('balanced').every((text) => text.includes(PRIVACY_PLACEHOLDER))).toBe(true);
        expect(cells('misplaced').every((text) => text.includes(PRIVACY_PLACEHOLDER))).toBe(true);
        expect(screen.getByTestId('rebalancer-planner-fidelity-total').textContent).toContain(PRIVACY_PLACEHOLDER);

        setPrivacyEnabled(false);
        flushSync();
        await tick();
        expect(cells('balanced')[3]).toContain(shown);
    });

    it('each column is at least as wide as its widest figure: larger money, wider columns (G6d)', () => {
        const minWidths = (): Record<string, number> => Object.fromEntries(['misplaced', 'cost_aware', 'balanced', 'faithful', 'custom'].map((id) => [id, parseFloat((screen.getByTestId(`dt-header-${id}`) as HTMLElement).style.minWidth)]));
        mount(previewWith('ready', ready()), {kind: 'custom', lambda: '0.6'});
        const small = minWidths();
        cleanup();

        // A total a billion times larger: every figure a billion times larger.
        mount(previewWith('ready', ready('20000000000000')), {kind: 'custom', lambda: '0.6'});
        const large = minWidths();
        for (const id of Object.keys(small)) expect(large[id], id).toBeGreaterThan(small[id]);
    });

    it('a columns button moves and hides the columns of this table (G6d)', async () => {
        mount(previewWith('ready', ready()));
        const button = within(screen.getByTestId('rebalancer-planner-fidelity-columns')).getByTestId('column-visibility-toggle');
        await fireEvent.click(button);
        await fireEvent.click(screen.getByTestId('column-visibility-item-faithful'));
        expect(screen.queryByTestId('dt-header-faithful')).toBeNull();
        // Shown again: the choice is saved per user, and the next test must find the table whole.
        await fireEvent.click(screen.getByTestId('column-visibility-item-faithful'));
        expect(screen.getByTestId('dt-header-faithful')).toBeTruthy();
    });
});

/**
 * TL-7c of project 67: the PAC's total is R, the base of the targets, not the Rebalancer's total wealth; the line under
 * the title names it so. One text per Tool where the figure differs; the rest of the table stays common.
 */
describe('the PAC’s total line (TL-7c)', () => {
    const catalogue = en as Record<string, any>; // eslint-disable-line @typescript-eslint/no-explicit-any
    const lineOf = (profile: typeof PAC_PLANNER_PROFILE, testid: string) => {
        render(ProfileHarness, {props: {profile, child: FidelityTable, childProps: {preview: previewWith('ready', ready()), fidelity: BALANCED, rememberedLambda: ''}}});
        flushSync();
        const text = screen.getByTestId(testid).textContent ?? '';
        cleanup();
        return text;
    };

    it('names the base of the targets in the PAC, the total in the Rebalancer', () => {
        const total = formatExactMoneyPlain(money('20000'));
        const pacLine = String(catalogue.tools.pacAllocator.planner.strategy?.table?.leadTotal ?? '');
        // PREMISE: the two Tools have different texts, both with the amount.
        expect(pacLine).toContain('{total}');
        expect(pacLine).not.toBe(catalogue.tools.portfolioRebalancer.planner.strategy.table.leadTotal);
        expect(lineOf(PAC_PLANNER_PROFILE, 'pac-planner-fidelity-total')).toBe(pacLine.replace('{total}', total));
        expect(lineOf(REBALANCER_PLANNER_PROFILE, 'rebalancer-planner-fidelity-total')).toBe(catalogue.tools.portfolioRebalancer.planner.strategy.table.leadTotal.replace('{total}', total));
    });
});

/**
 * DF-8h-0: a figure shown at two significant digits (G6-1) carries its whole value in `data-copy-text`, on the figure's own
 * span, so «Copy cell» keeps the words around it («up to …») and copies the amount whole; nothing when the two digits
 * dropped none, nothing while privacy masks it.
 */
describe('the table «Maximum acceptable cost» — the whole value to copy (DF-8h-0)', () => {
    const figures = (level: string) =>
        screen
            .getAllByTestId('rebalancer-planner-fidelity-cell')
            .filter((cell) => cell.getAttribute('data-level') === level)
            .map((cell) => cell.querySelector('[data-copy-text]')?.getAttribute('data-copy-text') ?? null);

    it('6.25 € shown as 6.3 € copies 6.25 €; 400 € drops nothing and carries no copy text', () => {
        mount(previewWith('ready', ready()));
        expect(figures('cost_aware')[1]).toBe(formatPlannerMoneyPlain('6.25', 'EUR'));
        expect(figures('balanced')[3]).toBeNull();
    });

    it('privacy on: no copy text', async () => {
        mount(previewWith('ready', ready()));
        setPrivacyEnabled(true);
        flushSync();
        await tick();
        expect(figures('cost_aware').every((copy) => copy === null)).toBe(true);
    });
});
