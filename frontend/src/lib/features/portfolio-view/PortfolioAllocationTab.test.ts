// @vitest-environment jsdom
/**
 * PortfolioAllocationTab — the Allocazione tab (Vitest + jsdom, the API mocked at its edge): what it asks, when, and what it
 * shows. The panels have their own specs (`features/allocation`); here the page-level contract:
 *
 * - nothing is asked before the page can (`scope` null), and the same scope asks once;
 * - the body is the report's scope plus the tab's choices; a broker's page counts the broker whole;
 * - a filter is a new question, remembered under the page's own key; a bump of `refreshVersion` asks again;
 * - a question the session already answered is not asked again, even by a tab opened again; after a write it is shown at once
 *   and asked once (ALLOC-2);
 * - `data-busy` follows the request; a failure keeps the last answer and offers a retry;
 * - a request on its way never covers the history on screen (ALLOC-2b, with the real results);
 * - the filter panel is mounted once: a column on a wide screen, behind the «Filters» button on a narrow one.
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';
import {cleanup, fireEvent, render, screen, setupI18n, waitFor, within} from '$test/component';

const mocks = vi.hoisted(() => ({fetch: vi.fn(), results: vi.fn(), pie: vi.fn(), map: vi.fn(), history: vi.fn(), table: vi.fn(), matrix: vi.fn()}));
// The chart, the map and the table have their own specs; here they would need a canvas.
vi.mock('$lib/features/allocation/AllocationResults.svelte', () => ({default: mocks.results}));
// What the results draw: stubbed for the one block that puts the real results back.
vi.mock('$lib/components/charts/AllocationPieChart.svelte', () => ({default: mocks.pie}));
vi.mock('$lib/components/charts/GeographyMap.svelte', () => ({default: mocks.map}));
vi.mock('$lib/features/dashboard/AllocationHistoryChart.svelte', () => ({default: mocks.history}));
vi.mock('$lib/features/allocation/AllocationTable.svelte', () => ({default: mocks.table}));
vi.mock('$lib/features/allocation/AllocationMatrix.svelte', () => ({default: mocks.matrix}));
vi.mock('$lib/api', async (importOriginal) => ({...(await importOriginal<typeof import('$lib/api')>()), zodiosApi: {get_portfolio_allocation_api_v1_portfolio_allocation_post: mocks.fetch}}));

import PortfolioAllocationTab from './PortfolioAllocationTab.svelte';
import AllocationBaseTiles from '$lib/features/allocation/AllocationBaseTiles.svelte';
import {TWEEN_HYDRATION_CONTEXT} from '$lib/components/ui/TweenedValue.svelte';
import {makeView} from '$lib/features/allocation/allocation.fixture';
import {resetAllocationCache} from '$lib/features/allocation/allocationCache';
import {DEFAULT_ALLOCATION_DIMENSION} from '$lib/features/allocation/allocationQuery';
import {notifyPortfolioMutation} from '$lib/stores/portfolio/portfolioMutation';
import type {PortfolioScope} from './portfolioDataScope';

beforeAll(async () => {
    await setupI18n();
});

const scope: PortfolioScope = {brokerIds: [1, 2], start: '2025-11-23', end: '2026-11-23', currency: 'EUR', fullShare: false};
const props = (overrides: Record<string, unknown> = {}) => ({
    testId: 'alloc',
    page: {kind: 'portfolio'} as const,
    scope: scope as PortfolioScope | null,
    refreshVersion: 0,
    busyKey: 'dashboard-allocation',
    brokers: {kind: 'all'} as const,
    ...overrides,
});

function viewport(wide: boolean) {
    window.matchMedia = ((query: string) => ({matches: wide, media: query, addEventListener: () => {}, removeEventListener: () => {}, addListener: () => {}, removeListener: () => {}, onchange: null, dispatchEvent: () => false})) as unknown as typeof window.matchMedia;
}

/** jsdom under Node has no usable `localStorage` here: a Map-backed one, the same interface the user-scoped helpers call. */
function memoryStorage(): Storage {
    const map = new Map<string, string>();
    return {
        get length() {
            return map.size;
        },
        clear: () => map.clear(),
        getItem: (key: string) => map.get(key) ?? null,
        key: (index: number) => [...map.keys()][index] ?? null,
        removeItem: (key: string) => void map.delete(key),
        setItem: (key: string, value: string) => void map.set(key, String(value)),
    } as Storage;
}

beforeEach(() => {
    // The cache of the answers is module state: every test starts from an empty one.
    resetAllocationCache();
    vi.stubGlobal('localStorage', memoryStorage());
    mocks.fetch.mockReset();
    mocks.results.mockReset();
    mocks.fetch.mockImplementation(async () => makeView());
    viewport(true);
});
afterEach(() => {
    cleanup();
    vi.unstubAllGlobals();
});

const calls = () => mocks.fetch.mock.calls.map((call) => call[0] as Record<string, unknown>);
const loaded = () => waitFor(() => expect(screen.getByTestId('alloc')).toHaveAttribute('data-busy', 'false'));

/** The figures of the base tile, as text. */
const read = () => ['tiles-base-amount', 'tiles-base-share'].map((id) => (screen.getByTestId(`alloc-${id}`).textContent ?? '').replace(/\s+/g, ' ').trim());
/** The text of the tiles for `view` at rest: a hydrated mount of the tiles alone. Call it with the tab not mounted. */
function atRest(view: ReturnType<typeof makeView>): string[] {
    render(AllocationBaseTiles, {props: {view, testId: 'alloc-tiles'}, context: new Map([[TWEEN_HYDRATION_CONTEXT, () => true]])});
    const text = read();
    cleanup();
    return text;
}

describe('asking', () => {
    it('asks nothing while the page cannot, and says it is loading', async () => {
        render(PortfolioAllocationTab, props({scope: null}));
        await Promise.resolve();
        expect(mocks.fetch).not.toHaveBeenCalled();
        expect(screen.getByTestId('alloc-loading')).toBeInTheDocument();
    });

    it('the first load turns the wheel of the other tabs, beside its sentence (developer, 02/12)', async () => {
        render(PortfolioAllocationTab, props({scope: null}));
        await Promise.resolve();
        const loading = screen.getByTestId('alloc-loading');
        expect(within(loading).getByTestId('alloc-loading-spinner')).toBeInTheDocument();
        expect(loading.textContent?.trim(), 'the sentence stays').not.toBe('');
    });

    it('declares itself busy while the page waits for the first day of «All» (ALF-4)', async () => {
        const {rerender} = render(PortfolioAllocationTab, props({scope: null, waiting: true}));
        await Promise.resolve();
        expect(mocks.fetch).not.toHaveBeenCalled();
        expect(screen.getByTestId('alloc')).toHaveAttribute('data-busy', 'true');
        expect(screen.getByTestId('alloc')).toHaveAttribute('aria-busy', 'true');

        await rerender(props({waiting: false}));
        await loaded();
        expect(mocks.fetch).toHaveBeenCalledTimes(1);
    });

    it('asks once with the report’s scope and the first-opening filters, busy until the answer lands', async () => {
        let answer!: (value: ReturnType<typeof makeView>) => void;
        mocks.fetch.mockImplementationOnce(() => new Promise((resolve) => (answer = resolve)));
        render(PortfolioAllocationTab, props());
        await waitFor(() => expect(mocks.fetch).toHaveBeenCalledTimes(1));
        expect(calls()[0]).toEqual({dimension: 'sector', broker_ids: [1, 2], date_range: {start: '2025-11-23', end: '2026-11-23'}, target_currency: 'EUR'});
        expect(screen.getByTestId('alloc')).toHaveAttribute('data-busy', 'true');
        expect(screen.getByTestId('alloc')).toHaveAttribute('aria-busy', 'true');
        answer(makeView());
        await loaded();
        expect(screen.getByTestId('alloc-tiles')).toBeInTheDocument();
        expect(mocks.fetch).toHaveBeenCalledTimes(1);
    });

    it('a broker’s page counts the broker whole and remembers its filters under its own key', async () => {
        render(PortfolioAllocationTab, props({page: {kind: 'broker', brokerId: 7}, scope: {...scope, brokerIds: [7], fullShare: true}, brokers: {kind: 'this'}}));
        await loaded();
        expect(calls()[0]).toMatchObject({broker_ids: [7], apply_ownership_share: false});

        await fireEvent.click(screen.getByTestId('alloc-filters-class-BOND-switch'));
        await loaded();
        const stored = (suffix: string) => Array.from({length: localStorage.length}, (_, index) => localStorage.key(index) ?? '').filter((key) => key.endsWith(suffix));
        const keys = stored('allocation-filters:broker:7');
        expect(keys).toHaveLength(1);
        expect(stored('allocation-filters:dashboard')).toHaveLength(0);
    });

    it('asks again when the page bumps its refresh version, not when the same scope is passed again', async () => {
        const {rerender} = render(PortfolioAllocationTab, props());
        await loaded();
        await rerender(props({scope: {...scope}}));
        await Promise.resolve();
        expect(mocks.fetch).toHaveBeenCalledTimes(1);
        await rerender(props({refreshVersion: 1}));
        await waitFor(() => expect(mocks.fetch).toHaveBeenCalledTimes(2));
    });

    it('asks again when the scope changes (another currency)', async () => {
        const {rerender} = render(PortfolioAllocationTab, props());
        await loaded();
        await rerender(props({scope: {...scope, currency: 'USD'}}));
        await waitFor(() => expect(mocks.fetch).toHaveBeenCalledTimes(2));
        expect(calls()[1]).toMatchObject({target_currency: 'USD'});
    });
});

describe('filters', () => {
    it('a choice is a new question with the filters in it, and the subtitle says the selection', async () => {
        render(PortfolioAllocationTab, props());
        await loaded();
        expect(screen.getByTestId('alloc-subtitle').textContent).toContain(' · ');

        await fireEvent.click(screen.getByTestId('alloc-filters-class-BOND-switch'));
        await waitFor(() => expect(mocks.fetch).toHaveBeenCalledTimes(2));
        expect(calls()[1]).toMatchObject({classes: ['STOCK', 'Liquidity']});
        await loaded();

        await fireEvent.click(screen.getByTestId('alloc-filters-bucket-Unknown-switch'));
        await waitFor(() => expect(mocks.fetch).toHaveBeenCalledTimes(3));
        expect(calls()[2]).toMatchObject({classes: ['STOCK', 'Liquidity'], exclude_buckets: ['Unknown']});
    });

    it('opens on what the page remembered', async () => {
        const probe = render(PortfolioAllocationTab, props());
        await loaded();
        await fireEvent.click(screen.getByTestId('alloc-filters-asset-2-switch'));
        await loaded();
        probe.unmount();
        mocks.fetch.mockClear();
        // A later visit of the app: the filters are stored, the answers of this session are not.
        resetAllocationCache();

        render(PortfolioAllocationTab, props());
        await waitFor(() => expect(mocks.fetch).toHaveBeenCalledTimes(1));
        expect(calls()[0]).toMatchObject({exclude_asset_ids: [2]});
    });

    it('«Remove filters» goes back to the whole portfolio, whose answer the session holds', async () => {
        const part = makeView({base: '50000.00', base_share_of_portfolio: '62.50'});
        const whole = atRest(makeView());
        const filtered = atRest(part);
        const {rerender} = render(PortfolioAllocationTab, props());
        await loaded();
        mocks.fetch.mockImplementationOnce(async () => part);
        await fireEvent.click(screen.getByTestId('alloc-filters-class-BOND-switch'));
        await waitFor(() => expect(read()).toEqual(filtered));
        await loaded();

        await fireEvent.click(screen.getByTestId('alloc-filters-clear'));
        await waitFor(() => expect(read()).toEqual(whole));
        expect(screen.queryByTestId('alloc-filters-clear'), 'no choice left to remove').toBeNull();
        await loaded();
        expect(mocks.fetch, 'asked at the opening: not asked again').toHaveBeenCalledTimes(2);
        // Once the answers are stale, what the tab asks is the whole portfolio.
        await rerender(props({refreshVersion: 1}));
        await waitFor(() => expect(mocks.fetch).toHaveBeenCalledTimes(3));
        expect(calls()[2]).not.toHaveProperty('classes');
    });
});

describe('states', () => {
    it('a first failure offers a retry, which asks again', async () => {
        mocks.fetch.mockRejectedValueOnce(new Error('boom'));
        render(PortfolioAllocationTab, props());
        await waitFor(() => expect(screen.getByTestId('alloc-failed')).toBeInTheDocument());
        await fireEvent.click(screen.getByTestId('alloc-retry'));
        await waitFor(() => expect(screen.getByTestId('alloc-tiles')).toBeInTheDocument());
        expect(mocks.fetch).toHaveBeenCalledTimes(2);
    });

    it('a later failure keeps the last answer on screen, with a notice', async () => {
        const {rerender} = render(PortfolioAllocationTab, props());
        await loaded();
        mocks.fetch.mockRejectedValueOnce(new Error('boom'));
        await rerender(props({refreshVersion: 1}));
        await waitFor(() => expect(screen.getByTestId('alloc-failed')).toBeInTheDocument());
        expect(screen.getByTestId('alloc-tiles'), 'the screen does not blank').toBeInTheDocument();
    });

    it('says so when the scope holds nothing', async () => {
        mocks.fetch.mockImplementation(async () => makeView({classes: [], assets: [], as_of: null}));
        render(PortfolioAllocationTab, props());
        await waitFor(() => expect(screen.getByTestId('alloc-empty')).toBeInTheDocument());
        expect(screen.queryByTestId('alloc-tiles')).toBeNull();
    });
});

describe('the filter panel is mounted once', () => {
    it('in a column on a wide screen', async () => {
        viewport(true);
        render(PortfolioAllocationTab, props());
        await loaded();
        expect(screen.getByTestId('alloc-filters-column')).toBeInTheDocument();
        expect(screen.getAllByTestId('alloc-filters')).toHaveLength(1);
        expect(screen.queryByTestId('alloc-filters-button')).toBeNull();
    });

    it('behind the «Filters» button on a narrow one, with the choices as chips and their count on the button', async () => {
        viewport(false);
        render(PortfolioAllocationTab, props());
        await loaded();
        expect(screen.queryByTestId('alloc-filters-column')).toBeNull();
        expect(screen.queryByTestId('alloc-filters'), 'closed: not mounted').toBeNull();
        await fireEvent.click(screen.getByTestId('alloc-filters-button'));
        expect(screen.getAllByTestId('alloc-filters')).toHaveLength(1);

        await fireEvent.click(screen.getByTestId('alloc-filters-class-STOCK-switch'));
        await waitFor(() => expect(mocks.fetch).toHaveBeenCalledTimes(2));
        await loaded();
        expect(screen.getAllByTestId('alloc-chips-chip').length, 'the other two classes are kept').toBe(2);
        expect(screen.getByTestId('alloc-filters-button')).toHaveTextContent('2');
    });
});

describe('the results', () => {
    /** The props the (mocked) results component was last mounted or updated with. */
    const resultsProps = () => mocks.results.mock.calls.at(-1)?.[1] as {view: {dimension: string}; dimension: string; mode: string; onDimension: (next: string) => void; onMode: (next: string) => void};

    it('are given the answer, the dimension and the mode of the first opening', async () => {
        render(PortfolioAllocationTab, props());
        await loaded();
        await waitFor(() => expect(mocks.results).toHaveBeenCalled());
        expect(resultsProps().dimension).toBe('sector');
        expect(resultsProps().mode).toBe('now');
    });

    it('choosing another dimension is a new question for that dimension', async () => {
        render(PortfolioAllocationTab, props());
        await loaded();
        await waitFor(() => expect(mocks.results).toHaveBeenCalled());
        resultsProps().onDimension('geography');
        await waitFor(() => expect(mocks.fetch).toHaveBeenCalledTimes(2));
        expect(calls()[1]).toMatchObject({dimension: 'geography'});
        expect(calls()[1]).not.toHaveProperty('include_history');
    });

    it('«History» asks the same question with the history; «Now» goes back to the question without it, already answered', async () => {
        const {rerender} = render(PortfolioAllocationTab, props());
        await loaded();
        await waitFor(() => expect(mocks.results).toHaveBeenCalled());
        resultsProps().onMode('history');
        await waitFor(() => expect(mocks.fetch).toHaveBeenCalledTimes(2));
        expect(calls()[1]).toMatchObject({dimension: 'sector', include_history: true});
        await loaded();
        resultsProps().onMode('now');
        await waitFor(() => expect(resultsProps().mode).toBe('now'));
        await loaded();
        expect(mocks.fetch, 'the session holds that answer').toHaveBeenCalledTimes(2);
        // Once the answers are stale, what «Now» asks is the question without the history.
        await rerender(props({refreshVersion: 1}));
        await waitFor(() => expect(mocks.fetch).toHaveBeenCalledTimes(3));
        expect(calls()[2]).toMatchObject({dimension: 'sector'});
        expect(calls()[2]).not.toHaveProperty('include_history');
    });
});

/**
 * 86 SPLIT (developer, 02/12/2026): a results column of 672 px or more draws «Now» and «History» side by side, so every
 * question it asks carries the history. jsdom lays nothing out: the width the column reports is set here, on that column only.
 */
describe('the results side by side (86 SPLIT)', () => {
    const resultsProps = () => mocks.results.mock.calls.at(-1)?.[1] as {split: boolean; onDimension: (next: string) => void};
    const original = Object.getOwnPropertyDescriptor(HTMLElement.prototype, 'clientWidth');
    function columnWidth(width: number) {
        Object.defineProperty(HTMLElement.prototype, 'clientWidth', {
            configurable: true,
            get(this: HTMLElement) {
                return this.dataset.testid === 'alloc-results-column' ? width : 0;
            },
        });
    }
    afterEach(() => {
        // jsdom defines `clientWidth` on `Element.prototype`: the override on `HTMLElement.prototype` goes, and the original shows again.
        if (original) Object.defineProperty(HTMLElement.prototype, 'clientWidth', original);
        else delete (HTMLElement.prototype as unknown as Record<string, unknown>).clientWidth;
    });

    it('a wide column: the first answer draws the pie, then the same question is asked with the history', async () => {
        columnWidth(785);
        render(PortfolioAllocationTab, props());
        await waitFor(() => expect(mocks.fetch).toHaveBeenCalledTimes(2));
        // The column exists once the first answer is on screen: that first question could not know its width.
        expect(calls()[0]).not.toHaveProperty('include_history');
        expect(calls()[1]).toMatchObject({dimension: 'sector', include_history: true});
        await loaded();
        expect(resultsProps().split).toBe(true);
        expect(screen.getByTestId('alloc-results-column')).toHaveAttribute('data-split', 'true');
    });

    it('a wide column: every later question carries the history, without a click on «History»', async () => {
        columnWidth(785);
        render(PortfolioAllocationTab, props());
        await waitFor(() => expect(mocks.fetch).toHaveBeenCalledTimes(2));
        await loaded();
        resultsProps().onDimension('geography');
        await waitFor(() => expect(mocks.fetch).toHaveBeenCalledTimes(3));
        expect(calls()[2]).toMatchObject({dimension: 'geography', include_history: true});
    });

    it('a wide column opened again asks nothing: both its questions, without and with the history, are already answered', async () => {
        columnWidth(785);
        const first = render(PortfolioAllocationTab, props());
        await waitFor(() => expect(mocks.fetch).toHaveBeenCalledTimes(2));
        await loaded();
        first.unmount();

        render(PortfolioAllocationTab, props());
        await waitFor(() => expect(screen.getByTestId('alloc-results-column')).toHaveAttribute('data-split', 'true'));
        await loaded();
        expect(mocks.fetch).toHaveBeenCalledTimes(2);
    });

    it('a narrow column asks once, without the history, as before', async () => {
        columnWidth(671);
        render(PortfolioAllocationTab, props());
        await loaded();
        await waitFor(() => expect(mocks.results).toHaveBeenCalled());
        expect(resultsProps().split).toBe(false);
        expect(mocks.fetch).toHaveBeenCalledTimes(1);
        expect(calls()[0]).not.toHaveProperty('include_history');
    });
});

describe('PortfolioAllocationTab — the dimension it opens on (86, C1)', () => {
    it('opens on the dimension it is given, for this mount only: the first question asks for it', async () => {
        viewport(true);
        mocks.fetch.mockImplementation(async () => makeView({dimension: 'asset'}));
        render(PortfolioAllocationTab, props({initialDimension: 'asset'}));
        await loaded();
        expect(calls()[0]).toMatchObject({dimension: 'asset'});
    });

    it('keeps nothing of it: the next mount, without it, opens on the default dimension', async () => {
        viewport(true);
        mocks.fetch.mockImplementation(async () => makeView({dimension: 'asset'}));
        render(PortfolioAllocationTab, props({initialDimension: 'asset'}));
        await loaded();
        const stored = JSON.stringify(Array.from({length: localStorage.length}, (_, i) => localStorage.getItem(localStorage.key(i)!)));
        cleanup();

        mocks.fetch.mockReset();
        mocks.fetch.mockImplementation(async () => makeView());
        render(PortfolioAllocationTab, props());
        await loaded();
        expect(calls()[0]).toMatchObject({dimension: DEFAULT_ALLOCATION_DIMENSION});
        expect(stored, 'the Asset entry writes nothing to remember').not.toContain('"asset"');
    });
});

/**
 * ANIM 1b (01/12/2026): the figures of the tiles move to a new answer instead of jumping, and the tab's first answer shows
 * them at once — a tab opened, or opened again, never counts its figures up from zero. The expected text is a hydrated
 * mount of the same answer; the tab is mounted without any context, and its first frame with tiles must read it.
 */
describe('the figures of the first answer (ANIM)', () => {
    beforeEach(() => {
        // `viewport(true)` answers yes to every query, «reduce motion» too, and then nothing would move: ask for motion.
        const wide = window.matchMedia;
        window.matchMedia = ((query: string) => ({...wide(query), matches: !query.includes('prefers-reduced-motion')})) as typeof window.matchMedia;
    });

    it('are on screen at once, never counted up from zero', async () => {
        const expected = atRest(makeView());

        render(PortfolioAllocationTab, props());
        await waitFor(() => expect(screen.getByTestId('alloc-tiles')).toBeInTheDocument());

        expect(read(), 'the first answer counted up from zero').toEqual(expected);
    });

    it('move to a later answer: the tiles stay mounted while it loads', async () => {
        const later = makeView({base: '50000.00', base_share_of_portfolio: '62.50'});
        const before = atRest(makeView());
        const after = atRest(later);
        const {rerender} = render(PortfolioAllocationTab, props());
        await waitFor(() => expect(read()).toEqual(before));

        mocks.fetch.mockImplementation(async () => later);
        await rerender(props({refreshVersion: 1}));
        await waitFor(() => expect(mocks.fetch).toHaveBeenCalledTimes(2));
        expect(screen.queryByTestId('alloc-loading-spinner'), 'a reload keeps the figures, never the wheel').toBeNull();
        await waitFor(() => expect(screen.getByTestId('alloc')).toHaveAttribute('data-busy', 'false'));

        expect(read(), 'the later answer jumped').not.toEqual(after);
        await waitFor(() => expect(read()).toEqual(after), {timeout: 3000});
    });
});

/**
 * ALLOC-2: the answers outlive the tab (`allocationCache`, whose rules have their own file). Here what the page sees: a tab
 * opened again, a move of `refreshVersion`, a write made while the tab was closed.
 */
describe('the answers of the session (ALLOC-2)', () => {
    const resultsProps = () => mocks.results.mock.calls.at(-1)?.[1] as {onDimension: (next: string) => void};
    const later = () => makeView({base: '50000.00', base_share_of_portfolio: '62.50'});

    it('opened again, the tab asks nothing and has its figures on screen', async () => {
        const figures = atRest(later());
        mocks.fetch.mockImplementationOnce(async () => later());
        const first = render(PortfolioAllocationTab, props());
        await loaded();
        first.unmount();

        // Were it asked again, the backend would now answer other figures.
        render(PortfolioAllocationTab, props());
        await waitFor(() => expect(screen.getByTestId('alloc-tiles')).toBeInTheDocument());
        expect(screen.getByTestId('alloc')).toHaveAttribute('data-busy', 'false');
        expect(read()).toEqual(figures);
        expect(mocks.fetch).toHaveBeenCalledTimes(1);
    });

    it('a version that moved while the tab was closed marks nothing by itself: opening it is not a bump', async () => {
        const first = render(PortfolioAllocationTab, props({refreshVersion: 1}));
        await loaded();
        first.unmount();

        render(PortfolioAllocationTab, props({refreshVersion: 2}));
        await waitFor(() => expect(screen.getByTestId('alloc-tiles')).toBeInTheDocument());
        await loaded();
        expect(mocks.fetch).toHaveBeenCalledTimes(1);
    });

    it('a bump of `refreshVersion` asks the question on screen once, and the others when they are next shown', async () => {
        const {rerender} = render(PortfolioAllocationTab, props());
        await loaded();
        await waitFor(() => expect(mocks.results).toHaveBeenCalled());
        resultsProps().onDimension('geography');
        await waitFor(() => expect(mocks.fetch).toHaveBeenCalledTimes(2));
        await loaded();

        await rerender(props({refreshVersion: 1}));
        await waitFor(() => expect(mocks.fetch).toHaveBeenCalledTimes(3));
        await loaded();
        expect(mocks.fetch, 'one request for one bump').toHaveBeenCalledTimes(3);
        expect(calls()[2]).toMatchObject({dimension: 'geography'});

        resultsProps().onDimension('sector');
        await waitFor(() => expect(mocks.fetch).toHaveBeenCalledTimes(4));
        expect(calls()[3]).toMatchObject({dimension: 'sector'});
    });

    it('opened again after a write, shows the earlier figures at once and asks once for the new ones', async () => {
        const before = atRest(makeView());
        const after = atRest(later());
        const first = render(PortfolioAllocationTab, props());
        await loaded();
        first.unmount();

        notifyPortfolioMutation('POST', '/api/v1/transactions/commit');
        let answer!: (value: ReturnType<typeof makeView>) => void;
        mocks.fetch.mockImplementationOnce(() => new Promise((resolve) => (answer = resolve)));
        render(PortfolioAllocationTab, props());
        await waitFor(() => expect(mocks.fetch).toHaveBeenCalledTimes(2));
        await waitFor(() => expect(screen.getByTestId('alloc-tiles')).toBeInTheDocument());
        expect(screen.getByTestId('alloc'), 'the new answer is on its way').toHaveAttribute('data-busy', 'true');
        expect(screen.queryByTestId('alloc-loading-spinner'), 'never the first-load wheel').toBeNull();
        expect(read()).toEqual(before);

        answer(later());
        await loaded();
        await waitFor(() => expect(read()).toEqual(after), {timeout: 3000});
        expect(mocks.fetch).toHaveBeenCalledTimes(2);
    });
});

/**
 * ALLOC-2b (developer, 04/12/2026): a request on its way never empties the screen: what the last answer drew stays, with no
 * skeleton, and moves to the new answer. Here the results are the real ones, down to what the history chart is given; the
 * chart itself, the pie, the map, the table and the matrix are stubs.
 */
describe('a request on its way never covers the history on screen (ALLOC-2b)', () => {
    type Body = {dimension: 'sector' | 'geography'; include_history?: boolean};
    type Chart = {data: {components: {name: string}[]}[]; dimension: string; loading?: boolean};
    /** The answer to `body`: when it asked for the history, one step holding `name`. */
    const answerTo = (body: Body, name: string) => makeView({dimension: body.dimension, history: body.include_history ? [{date: '2026-01-01', through: '2026-06-30', base: '100.00', components: [{name, value: '100.00', amount: '100.00', emoji: null, id: null}]}] : null});
    /** The props of the (mocked) history chart, read live. */
    const chart = () => mocks.history.mock.calls.at(-1)?.[1] as Chart;
    const drawn = () => chart().data.flatMap((step) => step.components.map((component) => component.name));

    beforeEach(async () => {
        for (const mock of [mocks.pie, mocks.map, mocks.history, mocks.table, mocks.matrix]) mock.mockReset();
        const real = await vi.importActual<{default: (...args: unknown[]) => unknown}>('$lib/features/allocation/AllocationResults.svelte');
        mocks.results.mockImplementation(real.default);
    });

    it.each([
        {when: 'the page asks again (a bump of `refreshVersion`)', next: 'sector', trigger: (rerender: (next: ReturnType<typeof props>) => Promise<void>) => rerender(props({refreshVersion: 1}))},
        {when: 'another dimension is chosen', next: 'geo', trigger: () => fireEvent.click(screen.getByTestId('alloc-results-dimension-geography'))},
    ])('when $when: the same chart keeps the last history, with no skeleton, then gets the new one', async ({next, trigger}) => {
        mocks.fetch.mockImplementation(async (body: Body) => answerTo(body, 'Held'));
        const {rerender} = render(PortfolioAllocationTab, props());
        await loaded();
        await fireEvent.click(screen.getByTestId('alloc-results-view-history'));
        await waitFor(() => expect(mocks.history).toHaveBeenCalled());
        await loaded();
        expect(drawn(), 'precondition: the history is on screen').toEqual(['Held']);
        const asked = mocks.fetch.mock.calls.length;
        const mounted = mocks.history.mock.calls.length;

        let land!: () => void;
        mocks.fetch.mockImplementationOnce((body: Body) => new Promise((resolve) => (land = () => resolve(answerTo(body, 'Later')))));
        await trigger(rerender);
        await waitFor(() => expect(mocks.fetch).toHaveBeenCalledTimes(asked + 1));
        expect(screen.getByTestId('alloc'), 'precondition: the new answer is on its way').toHaveAttribute('data-busy', 'true');

        expect(screen.queryByTestId('alloc-results-history-loading'), 'the history is not taken off the screen').toBeNull();
        expect(chart().loading ?? false, 'no skeleton over the chart').toBe(false);
        expect(drawn()).toEqual(['Held']);
        expect(mocks.history, 'not mounted again').toHaveBeenCalledTimes(mounted);

        land();
        await loaded();
        expect(drawn()).toEqual(['Later']);
        expect(chart().dimension).toBe(next);
        expect(mocks.history, 'the same chart gets the new answer').toHaveBeenCalledTimes(mounted);
    });
});
