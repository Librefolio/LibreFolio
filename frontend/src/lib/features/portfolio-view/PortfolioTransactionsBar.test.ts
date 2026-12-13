// @vitest-environment jsdom
/**
 * PortfolioTransactionsBar — the bar above a portfolio view's Transactions tab (lot 66 TL-13a). Component test
 * (Vitest + jsdom).
 *
 * Moved out of the broker page's `transactionsBar` snippet so the Dashboard can reuse it (TL-13b), with no change of
 * behaviour except that its commands become the standard `Button`:
 *
 *   props: table, transactionsUrl, canWrite, showReports, onShowReports, onImport, onNew, testIdPrefix = 'broker'
 *
 *   - root `<prefix>-transactions-actions`;
 *   - always: `<prefix>-view-in-transactions` (an `<a>` to `transactionsUrl`) and `column-visibility-toggle`;
 *   - `<prefix>-show-import-history` only with `showReports` (click → `onShowReports`);
 *   - `<prefix>-import-transactions` and `<prefix>-new-transaction` only with `canWrite` (clicks → `onImport` / `onNew`);
 *   - every command has an accessible name (its `aria-label`, or its word when the word is the label).
 *
 * RED until `./PortfolioTransactionsBar.svelte` exists: the import below fails and the whole file with it.
 *
 * No catalogue string is asserted. Every absence sits behind a presence barrier in the same mount (the root and the
 * view link are drawn).
 */
import {afterEach, beforeAll, describe, expect, it, vi} from 'vitest';
import {cleanup, fireEvent, render, screen, setupI18n} from '$test/component';
import PortfolioTransactionsBar from './PortfolioTransactionsBar.svelte';

const URL_UNDER_TEST = '/transactions?broker_id=950001&date_start=2026-01-01';

beforeAll(async () => {
    await setupI18n();
});

afterEach(() => {
    cleanup();
    vi.restoreAllMocks();
});

function mount(opts: {canWrite?: boolean; showReports?: boolean; testIdPrefix?: string} = {}) {
    const onShowReports = vi.fn();
    const onImport = vi.fn();
    const onNew = vi.fn();
    render(PortfolioTransactionsBar, {
        table: undefined,
        transactionsUrl: URL_UNDER_TEST,
        canWrite: opts.canWrite ?? true,
        showReports: opts.showReports ?? true,
        onShowReports,
        onImport,
        onNew,
        ...(opts.testIdPrefix !== undefined ? {testIdPrefix: opts.testIdPrefix} : {}),
    });
    return {onShowReports, onImport, onNew};
}

/** Presence barrier: the root and the view link are drawn, so the bar is live in this mount. */
async function ready(prefix = 'broker'): Promise<{root: HTMLElement; link: HTMLElement}> {
    const root = await screen.findByTestId(`${prefix}-transactions-actions`);
    const link = screen.getByTestId(`${prefix}-view-in-transactions`);
    expect(root.contains(link), 'the view link sits in the bar').toBe(true);
    return {root, link};
}

/** The accessible name: the `aria-label`, or the visible word when the word is the label. Only its presence is asserted. */
function accessibleName(el: HTMLElement): string {
    return (el.getAttribute('aria-label') ?? el.textContent ?? '').trim();
}

describe('PortfolioTransactionsBar — what is always there', () => {
    it('the root, the view link to transactionsUrl and the columns toggle, inside the root', async () => {
        mount({canWrite: false, showReports: false});
        const {root, link} = await ready();

        expect(link.tagName).toBe('A');
        expect(link.getAttribute('href')).toBe(URL_UNDER_TEST);
        expect(accessibleName(link), 'the view link has a name').not.toBe('');

        const columns = screen.getByTestId('column-visibility-toggle');
        expect(root.contains(columns), 'the columns toggle sits in the bar').toBe(true);
    });

    it('the default prefix is "broker"', async () => {
        mount();
        await ready('broker');
        expect(screen.getByTestId('broker-new-transaction')).toBeInTheDocument();
    });
});

describe('PortfolioTransactionsBar — the import history', () => {
    it('shown with showReports; a click calls onShowReports and nothing else', async () => {
        const {onShowReports, onImport, onNew} = mount({showReports: true});
        const {root} = await ready();

        const history = screen.getByTestId('broker-show-import-history');
        expect(root.contains(history)).toBe(true);
        expect(accessibleName(history), 'the history command has a name').not.toBe('');

        await fireEvent.click(history);

        expect(onShowReports).toHaveBeenCalledTimes(1);
        expect(onImport).not.toHaveBeenCalled();
        expect(onNew).not.toHaveBeenCalled();
    });

    it('absent without showReports', async () => {
        mount({showReports: false, canWrite: true});
        await ready();
        // A sibling command is drawn in the same mount: the bar's commands are live, only this one is left out.
        expect(screen.getByTestId('broker-new-transaction')).toBeInTheDocument();
        expect(screen.queryByTestId('broker-show-import-history')).toBeNull();
    });
});

describe('PortfolioTransactionsBar — what writes', () => {
    it('with canWrite: Import and New, each with a name; their clicks call onImport and onNew', async () => {
        const {onShowReports, onImport, onNew} = mount({canWrite: true});
        const {root} = await ready();

        const importBtn = screen.getByTestId('broker-import-transactions');
        const newBtn = screen.getByTestId('broker-new-transaction');
        expect(root.contains(importBtn)).toBe(true);
        expect(root.contains(newBtn)).toBe(true);
        expect(accessibleName(importBtn), 'Import has a name').not.toBe('');
        expect(accessibleName(newBtn), 'New has a name').not.toBe('');

        await fireEvent.click(importBtn);
        expect(onImport).toHaveBeenCalledTimes(1);
        expect(onNew).not.toHaveBeenCalled();

        await fireEvent.click(newBtn);
        expect(onNew).toHaveBeenCalledTimes(1);
        expect(onImport).toHaveBeenCalledTimes(1);
        expect(onShowReports).not.toHaveBeenCalled();
    });

    it('without canWrite: neither Import nor New', async () => {
        mount({canWrite: false, showReports: true});
        await ready();
        // Presence in the same mount: the history command is drawn, so the absence below is not a slow render.
        expect(screen.getByTestId('broker-show-import-history')).toBeInTheDocument();
        expect(screen.queryByTestId('broker-import-transactions')).toBeNull();
        expect(screen.queryByTestId('broker-new-transaction')).toBeNull();
    });
});

describe('PortfolioTransactionsBar — testIdPrefix="dashboard"', () => {
    it('every id carries the prefix, the link keeps transactionsUrl, and no broker-* id is left', async () => {
        const {onShowReports, onImport, onNew} = mount({testIdPrefix: 'dashboard', canWrite: true, showReports: true});
        const {root, link} = await ready('dashboard');

        expect(link.tagName).toBe('A');
        expect(link.getAttribute('href')).toBe(URL_UNDER_TEST);
        expect(screen.getByTestId('column-visibility-toggle')).toBeInTheDocument();

        await fireEvent.click(screen.getByTestId('dashboard-show-import-history'));
        await fireEvent.click(screen.getByTestId('dashboard-import-transactions'));
        await fireEvent.click(screen.getByTestId('dashboard-new-transaction'));
        expect(onShowReports).toHaveBeenCalledTimes(1);
        expect(onImport).toHaveBeenCalledTimes(1);
        expect(onNew).toHaveBeenCalledTimes(1);

        expect(root.querySelector('[data-testid^="broker-"]'), 'no broker-* id under the dashboard prefix').toBeNull();
        expect(screen.queryByTestId('broker-transactions-actions')).toBeNull();
    });

    it('without canWrite and showReports: only the link and the columns toggle', async () => {
        mount({testIdPrefix: 'dashboard', canWrite: false, showReports: false});
        await ready('dashboard');
        expect(screen.getByTestId('column-visibility-toggle')).toBeInTheDocument();
        expect(screen.queryByTestId('dashboard-show-import-history')).toBeNull();
        expect(screen.queryByTestId('dashboard-import-transactions')).toBeNull();
        expect(screen.queryByTestId('dashboard-new-transaction')).toBeNull();
    });
});
