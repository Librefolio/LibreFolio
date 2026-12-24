// @vitest-environment jsdom
/**
 * AllocationResults — the chart and the toggles over the table (Vitest + jsdom, the charts and the table stubbed: they need a canvas
 * and have their own specs): which chart each dimension draws, what it is given, the base in the pie's middle (masked, both ways),
 * the History view's three states, the last answer's history staying while another dimension is on its way, and the wiring between
 * the chart and the table: the row the table points at reaches the map or the pie, a double press on either reveals the row.
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';
import {cleanup, fireEvent, render, screen, setupI18n, waitFor} from '$test/component';
import {flushSync} from 'svelte';
import {TWEEN_HYDRATION_CONTEXT} from '$lib/components/ui/TweenedValue.svelte';

const mocks = vi.hoisted(() => ({pie: vi.fn(), map: vi.fn(), history: vi.fn(), table: vi.fn(), matrix: vi.fn()}));
vi.mock('$lib/components/charts/AllocationPieChart.svelte', () => ({default: mocks.pie}));
vi.mock('$lib/components/charts/GeographyMap.svelte', () => ({default: mocks.map}));
vi.mock('$lib/features/dashboard/AllocationHistoryChart.svelte', () => ({default: mocks.history}));
vi.mock('./AllocationTable.svelte', () => ({default: mocks.table}));
vi.mock('./AllocationMatrix.svelte', () => ({default: mocks.matrix}));

import {setPrivacyEnabled} from '$lib/stores/app/privacyStore.svelte';
import {PRIVACY_PLACEHOLDER} from '$lib/utils/privacy/maskable';
import AllocationResults from './AllocationResults.svelte';
import {makeView} from './allocation.fixture';
import {emptyFilters} from './allocationFilters';
import type {AllocationDimension, AllocationResponse} from './allocationQuery';

beforeAll(async () => {
    await setupI18n();
});
beforeEach(() => {
    for (const mock of Object.values(mocks)) mock.mockReset();
    setPrivacyEnabled(false);
    window.matchMedia = ((query: string) => ({matches: true, media: query, addEventListener: () => {}, removeEventListener: () => {}, addListener: () => {}, removeListener: () => {}, onchange: null, dispatchEvent: () => false})) as unknown as typeof window.matchMedia;
});
afterEach(() => {
    cleanup();
    setPrivacyEnabled(false);
});

const lastProps = (mock: ReturnType<typeof vi.fn>) => mock.mock.calls.at(-1)?.[1] as Record<string, unknown>;

function mount(overrides: {view?: Partial<AllocationResponse>; dimension?: AllocationDimension; mode?: 'now' | 'history'; split?: boolean} = {}) {
    const dimension = overrides.dimension ?? overrides.view?.dimension ?? 'sector';
    const onDimension = vi.fn();
    const onMode = vi.fn();
    const onFilters = vi.fn();
    /** `view` is the answer on screen (by default of the dimension the mount asked), `asked` the dimension the selector asks. */
    const props = (view: Partial<AllocationResponse> | undefined, asked: AllocationDimension = dimension) => ({
        view: makeView({dimension, ...view}),
        dimension: asked,
        onDimension,
        mode: overrides.mode ?? 'now',
        onMode,
        split: overrides.split ?? false,
        filters: emptyFilters(),
        onFilters,
        testId: 'r',
    });
    // Under the context the page sets once it holds a report: the base and its share are tweened (ANIM 1b) and start at their value.
    const {rerender} = render(AllocationResults, {props: props(overrides.view), context: new Map([[TWEEN_HYDRATION_CONTEXT, () => true]])});
    return {onDimension, onMode, update: (view: Partial<AllocationResponse>, asked?: AllocationDimension) => rerender(props(view, asked))};
}

describe('Area', () => {
    it('draws the map on the selection, with the line that says what the colours are, and no pie', () => {
        mount({
            dimension: 'geography',
            view: {
                slices: [
                    {key: 'USA', asset_id: null, amount: '23600.00', share_of_selection: '64.00', share_of_portfolio: '29.50', assets: []},
                    {key: 'Unknown', asset_id: null, amount: '4120.00', share_of_selection: '1.00', share_of_portfolio: '5.00', assets: []},
                ],
            },
        });
        expect(mocks.pie).not.toHaveBeenCalled();
        expect(lastProps(mocks.map)).toMatchObject({data: {USA: 0.64}, amounts: {USA: 23600}, currency: 'EUR'});
        expect(screen.getByTestId('r-map-caption').textContent).toContain('46');
        expect(screen.queryByTestId('r-center')).toBeNull();
    });
});

describe('Sector, Type, Asset', () => {
    it.each([['sector'], ['type'], ['asset']] as const)('%s: the pie with the entries of the slices, the legend below, and the base in its middle', (dimension) => {
        mount({dimension});
        expect(mocks.map).not.toHaveBeenCalled();
        const pie = lastProps(mocks.pie);
        expect(pie).toMatchObject({mode: dimension, legendPosition: 'bottom', currency: 'EUR'});
        expect((pie.data as Array<{name: string}>).map((entry) => entry.name)).toEqual(['USA', 'Unknown']);
        expect(screen.getByTestId('r-center').textContent).toContain('36');
        expect(screen.getByTestId('r-center')).toHaveStyle({top: dimension === 'asset' ? '50%' : '40%'});
    });

    it('hands the type pie the family figures of the answer, read as numbers', () => {
        mount({
            dimension: 'type',
            view: {
                typeFamilies: [
                    {name: 'ETF', value: '62.50', amount: '25.00'},
                    {name: 'Liquidity', value: null, amount: '15.00'},
                ],
            },
        });
        expect(lastProps(mocks.pie).families).toEqual([
            {name: 'ETF', value: 62.5, amount: 25},
            {name: 'Liquidity', value: null, amount: 15},
        ]);
    });

    it('the middle of the pie holds the amount and nothing else (86, A5)', () => {
        mount();
        expect(screen.getByTestId('r-center').children).toHaveLength(1);
        expect(screen.getByTestId('r-center').firstElementChild).toHaveClass('font-semibold');
    });

    it('masks the base in the middle and shows it again, in place', async () => {
        mount();
        expect(screen.getByTestId('r-center').textContent).not.toContain(PRIVACY_PLACEHOLDER);
        setPrivacyEnabled(true);
        await Promise.resolve();
        await vi.waitFor(() => expect(screen.getByTestId('r-center').textContent).toContain(PRIVACY_PLACEHOLDER));
        expect(screen.getByTestId('r-center').textContent).not.toContain('36');
        setPrivacyEnabled(false);
        await Promise.resolve();
        await vi.waitFor(() => expect(screen.getByTestId('r-center').textContent).not.toContain(PRIVACY_PLACEHOLDER));
    });
});

describe('a selection with no shares, or with the cash below zero', () => {
    const noShareSlices = [
        {key: 'Liquidity', asset_id: null, amount: '-500.00', share_of_selection: null, share_of_portfolio: null, assets: []},
        {key: 'STOCK', asset_id: null, amount: '300.00', share_of_selection: null, share_of_portfolio: null, assets: []},
    ];

    it('says so instead of drawing equal slices of nothing: no pie, no map, the table stays', () => {
        mount({dimension: 'type', view: {slices: noShareSlices}});
        expect(screen.getByTestId('r-no-shares')).toBeInTheDocument();
        expect(mocks.pie).not.toHaveBeenCalled();
        expect(screen.queryByTestId('r-center')).toBeNull();
        expect(lastProps(mocks.table)).toMatchObject({testId: 'r-table'});
        cleanup();
        mocks.map.mockClear();
        mount({dimension: 'geography', view: {slices: noShareSlices}});
        expect(mocks.map).not.toHaveBeenCalled();
    });

    it('notes the cash below zero, masked under privacy and shown again, and draws the pie as usual when shares exist', async () => {
        mount({
            dimension: 'type',
            view: {
                slices: [
                    {key: 'Liquidity', asset_id: null, amount: '-500.00', share_of_selection: '-10.00', share_of_portfolio: '-5.00', assets: []},
                    {key: 'STOCK', asset_id: null, amount: '5500.00', share_of_selection: '110.00', share_of_portfolio: '55.00', assets: []},
                ],
            },
        });
        expect(mocks.pie).toHaveBeenCalled();
        expect(screen.getByTestId('r-negative-cash').textContent).toContain('500');
        setPrivacyEnabled(true);
        await Promise.resolve();
        await vi.waitFor(() => expect(screen.getByTestId('r-negative-cash').textContent).toContain(PRIVACY_PLACEHOLDER));
        expect(screen.getByTestId('r-negative-cash').textContent).not.toContain('500');
        setPrivacyEnabled(false);
        await Promise.resolve();
        await vi.waitFor(() => expect(screen.getByTestId('r-negative-cash').textContent).toContain('500'));
    });

    it('says under the pie what the selection sold short, only in the Now view', async () => {
        const shorts = {total: '-500.00', items: [{asset_id: 7, name: 'Short X', value: '-500.00'}]};
        mount({view: {shorts}});
        const note = screen.getByTestId('r-shorts');
        expect(note.textContent).toContain('500');
        expect(note.querySelector('[data-asset-id="7"]')?.textContent).toContain('Short X');
        // What is owed is personal money: privacy hides the figure in place, and keeps the name.
        setPrivacyEnabled(true);
        await vi.waitFor(() => expect(screen.getByTestId('r-shorts').textContent).toContain(PRIVACY_PLACEHOLDER));
        expect(screen.getByTestId('r-shorts').textContent).not.toContain('500');
        expect(screen.getByTestId('r-shorts').textContent).toContain('Short X');
        setPrivacyEnabled(false);
        await vi.waitFor(() => expect(screen.getByTestId('r-shorts').textContent).toContain('500'));
        cleanup();
        mount({mode: 'history', view: {shorts, history: []}});
        expect(screen.queryByTestId('r-shorts')).toBeNull();
    });

    it('has no note with the cash at zero or above, and none in the History view', () => {
        mount();
        expect(screen.queryByTestId('r-negative-cash')).toBeNull();
        cleanup();
        mount({mode: 'history', dimension: 'type', view: {slices: [{key: 'Liquidity', asset_id: null, amount: '-500.00', share_of_selection: '-10.00', share_of_portfolio: null, assets: []}], history: []}});
        expect(screen.queryByTestId('r-negative-cash')).toBeNull();
    });
});

describe('the table and the matrix', () => {
    it('are always under the chart, given the answer; the matrix also gets the filters and a way to change them', () => {
        mount();
        expect(lastProps(mocks.table)).toMatchObject({testId: 'r-table'});
        expect(lastProps(mocks.matrix)).toMatchObject({testId: 'r-matrix', filters: emptyFilters()});
        expect(typeof lastProps(mocks.matrix).onchange).toBe('function');
    });

    it('stay in the History view too (the matrix is the whole portfolio, whatever the view)', () => {
        mount({mode: 'history', view: {history: []}});
        expect(mocks.matrix).toHaveBeenCalled();
    });
});

describe('toggles', () => {
    it('ask for the other dimension and for the other view', async () => {
        const {onDimension, onMode} = mount();
        await fireEvent.click(screen.getByTestId('r-dimension-asset'));
        expect(onDimension).toHaveBeenCalledWith('asset');
        await fireEvent.click(screen.getByTestId('r-view-history'));
        expect(onMode).toHaveBeenCalledWith('history');
        expect(screen.getByTestId('r-view-now')).toHaveAttribute('aria-pressed', 'true');
    });
});

describe('History', () => {
    const step = {date: '2026-01-01', through: '2026-06-30', base: '100.00', components: [{name: 'USA', value: '100.00', amount: '100.00', emoji: null, id: null}]};

    it('waits for the history while the answer has none, and says so', () => {
        mount({mode: 'history', view: {history: null}});
        expect(screen.getByTestId('r-history-loading')).toBeInTheDocument();
        expect(mocks.history).not.toHaveBeenCalled();
        expect(mocks.pie).not.toHaveBeenCalled();
    });

    it('says there is none for a selection with no step', () => {
        mount({mode: 'history', view: {history: []}});
        expect(screen.getByTestId('r-history-empty')).toBeInTheDocument();
    });

    it('draws the chart with the steps; the Area dimension is «geo» for it', () => {
        mount({mode: 'history', dimension: 'geography', view: {history: [step]}});
        expect(lastProps(mocks.history)).toMatchObject({data: [step], dimension: 'geo'});
        expect(screen.getByTestId('r-history')).toBeInTheDocument();
    });

    it('keeps the answer’s history, under its dimension, while another one is on its way, then moves the same chart to the new answer', async () => {
        const later = {...step, components: [{...step.components[0], name: 'STOCK'}]};
        const {update} = mount({mode: 'history', dimension: 'sector', view: {history: [step]}});
        expect(mocks.history).toHaveBeenCalledTimes(1);

        // «Type» is chosen: the selector asks it, the answer on screen is still the sector one.
        await update({history: [step]}, 'type');
        expect(screen.queryByTestId('r-history-loading')).toBeNull();
        expect(screen.getByTestId('r')).toHaveAttribute('data-dimension', 'sector');
        expect(lastProps(mocks.history)).toMatchObject({data: [step], dimension: 'sector'});
        expect(mocks.history, 'not mounted again').toHaveBeenCalledTimes(1);

        await update({dimension: 'type', history: [later]}, 'type');
        expect(screen.getByTestId('r')).toHaveAttribute('data-dimension', 'type');
        expect(lastProps(mocks.history)).toMatchObject({data: [later], dimension: 'type'});
        expect(mocks.history, 'the same chart gets the new answer').toHaveBeenCalledTimes(1);
    });
});

/**
 * 86 SPLIT (developer, 02/12/2026): a results column wide enough (`split`, measured by the tab) draws «Now» and «History» side by
 * side, and the Now / History buttons go; a narrow one keeps one chart and the buttons, as before.
 */
describe('side by side (86 SPLIT)', () => {
    const step = {date: '2026-01-01', through: '2026-06-30', base: '100.00', components: [{name: 'Technology', value: '100.00', amount: '100.00', emoji: null, id: null}]};

    it('draws the pie and the history together, without the Now / History buttons, and says so on the root', () => {
        mount({split: true, view: {history: [step]}});
        expect(screen.getByTestId('r')).toHaveAttribute('data-layout', 'split');
        expect(screen.getByTestId('r-chart')).toBeInTheDocument();
        expect(screen.getByTestId('r-history')).toBeInTheDocument();
        expect(mocks.pie).toHaveBeenCalled();
        expect(lastProps(mocks.history)).toMatchObject({data: [step], dimension: 'sector'});
        expect(screen.queryByTestId('r-view-now')).toBeNull();
        expect(screen.queryByTestId('r-view-history')).toBeNull();
    });

    it('whatever view was chosen on a narrow screen: both charts', () => {
        mount({split: true, mode: 'history', view: {history: [step]}});
        expect(mocks.pie).toHaveBeenCalled();
        expect(mocks.history).toHaveBeenCalled();
    });

    it('the pie is drawn at once while the history is on its way, which says so', () => {
        mount({split: true, view: {history: null}});
        expect(mocks.pie).toHaveBeenCalled();
        expect(screen.getByTestId('r-history-loading')).toBeInTheDocument();
        expect(mocks.history).not.toHaveBeenCalled();
    });

    it('Area: the map and its line beside the history', () => {
        mount({split: true, dimension: 'geography', view: {history: [step]}});
        expect(mocks.map).toHaveBeenCalled();
        expect(screen.getByTestId('r-map-caption')).toBeInTheDocument();
        expect(lastProps(mocks.history)).toMatchObject({dimension: 'geo'});
    });

    it('no shares: the line takes the place of the pie only, the history stays; the cash below zero is noted', () => {
        mount({
            split: true,
            mode: 'history',
            dimension: 'type',
            view: {
                slices: [
                    {key: 'Liquidity', asset_id: null, amount: '-500.00', share_of_selection: null, share_of_portfolio: null, assets: []},
                    {key: 'STOCK', asset_id: null, amount: '300.00', share_of_selection: null, share_of_portfolio: null, assets: []},
                ],
                history: [step],
            },
        });
        expect(screen.getByTestId('r-no-shares')).toBeInTheDocument();
        expect(mocks.pie).not.toHaveBeenCalled();
        expect(mocks.history).toHaveBeenCalled();
        expect(screen.getByTestId('r-negative-cash')).toBeInTheDocument();
    });

    it('a narrow column keeps one chart and the buttons', () => {
        mount();
        expect(screen.getByTestId('r')).toHaveAttribute('data-layout', 'single');
        expect(screen.getByTestId('r-view-now')).toBeInTheDocument();
        expect(screen.queryByTestId('r-history')).toBeNull();
    });
});

/**
 * ANIM 1b (01/12/2026): after a new answer the base in the middle of the pie, and the base with its share under the map,
 * move from the value on screen to the new one instead of jumping. Right after the change no animation frame has run.
 */
describe('after a new answer the base and its share move, none jumps (ANIM)', () => {
    const AFTER = {portfolio_total: '90000.00', base: '50000.00', base_share_of_portfolio: '55.55'};

    beforeEach(() => {
        // The file's `matchMedia` answers yes to every query, «reduce motion» too, and then nothing would move: ask for motion.
        const wide = window.matchMedia;
        window.matchMedia = ((query: string) => ({...wide(query), matches: !query.includes('prefers-reduced-motion')})) as typeof window.matchMedia;
    });

    it.each([
        ['sector', 'r-center'],
        ['geography', 'r-map-caption'],
    ] as const)('%s: %s moves to the new base', async (dimension, id) => {
        const read = () => (screen.getByTestId(id).textContent ?? '').replace(/\s+/g, ' ').trim();
        mount({dimension, view: {dimension, ...AFTER}});
        const after = read();
        cleanup();

        const {update} = mount({dimension});
        const before = read();
        expect(before, 'control: the two answers read differently').not.toBe(after);

        await update(AFTER);

        expect(read(), 'the base jumped to its new value: no animation').toBe(before);
        await waitFor(() => expect(read()).toBe(after), {timeout: 3000});
    });
});

/**
 * ANIM 1c (02/12/2026): the base in the middle of the pie and the caption under the map move, so their digits keep one width
 * (`tabular-nums`): the figure does not shake and the caption's words do not slide.
 */
describe('the moving figures keep their width (ANIM)', () => {
    it.each([
        ['sector', 'r-center'],
        ['geography', 'r-map-caption'],
    ] as const)('%s: %s has tabular digits', (dimension, id) => {
        mount({dimension});
        expect(screen.getByTestId(id)).toHaveClass('tabular-nums');
    });
});

/** The chart «Now» and the table point at each other: the table's bucket to the chart, the chart's double press to the table. */
describe('the chart and the table point at each other', () => {
    const slice = (key: string, assetId: number | null) => ({key, asset_id: assetId, amount: '100.00', share_of_selection: '50.00', share_of_portfolio: '10.00', assets: []});
    /** The asset dimension: a slice is keyed by the asset's id, the pie names it by the asset's name. */
    const ASSETS = {slices: [slice('Liquidity', null), slice('1', 1)]};

    /** The table points at `bucket` (`null`: at nothing). */
    function point(bucket: string | null): void {
        (lastProps(mocks.table).onPoint as (bucket: string | null) => void)(bucket);
        flushSync();
    }

    /** The table stub answers `reveal`, as `bind:this` hands the component its exports. */
    function revealingTable() {
        const reveal = vi.fn(async () => {});
        mocks.table.mockImplementation(() => ({reveal}));
        return reveal;
    }

    const press = (pressed: {name: string; id: number | null}) => (lastProps(mocks.pie).onSliceDoubleClick as (slice: {name: string; id: number | null}) => void)(pressed);

    it('Area: the bucket the table points at reaches the map, until the table points nowhere', () => {
        mount({dimension: 'geography'});
        const map = lastProps(mocks.map);
        expect(map.pointed).toBeNull();

        point('USA');
        expect(map.pointed).toBe('USA');
        point(null);
        expect(map.pointed).toBeNull();
    });

    it('the pie is pointed at the entry of that bucket; a bucket with no slice points at none', () => {
        mount({dimension: 'sector'});
        const pie = lastProps(mocks.pie);
        expect(pie.pointed).toBeNull();

        point('Unknown');
        expect(pie.pointed).toMatchObject({name: 'Unknown', id: null});
        point('USA');
        expect(pie.pointed).toMatchObject({name: 'USA', id: null});
        point('Left out of the base');
        expect(pie.pointed).toBeNull();
    });

    it('Asset: the bucket is the asset’s id, the entry the pie is pointed at is the asset', () => {
        mount({dimension: 'asset', view: ASSETS});

        point('1');

        expect(lastProps(mocks.pie).pointed).toMatchObject({name: 'World ETF', id: 1});
    });

    it('a pointed bucket survives a new answer of its dimension, not a change of dimension', async () => {
        const {update} = mount({dimension: 'sector'});
        point('USA');

        await update({base: '40000.00'});
        expect(lastProps(mocks.pie).pointed).toMatchObject({name: 'USA'});

        await update({dimension: 'type'}, 'type');
        const pie = lastProps(mocks.pie);
        expect(
            (pie.data as Array<{name: string}>).map((entry) => entry.name),
            'control: the new dimension has a slice of the same key',
        ).toContain('USA');
        expect(pie.pointed).toBeNull();
    });

    it('Area: two presses on a country reveal its row', () => {
        const reveal = revealingTable();
        mount({dimension: 'geography'});

        (lastProps(mocks.map).onCountryDoubleClick as (iso3: string) => void)('USA');

        expect(reveal.mock.calls).toEqual([['USA']]);
    });

    it('two presses on a slice of the pie reveal its row; an entry the pie does not hold reveals nothing', () => {
        const reveal = revealingTable();
        mount({dimension: 'sector'});

        press({name: 'Not a slice', id: null});
        expect(reveal).not.toHaveBeenCalled();
        press({name: 'Unknown', id: null});

        expect(reveal.mock.calls).toEqual([['Unknown']]);
    });

    it('Asset: the pie names an asset, the row revealed is keyed by its id; the cash by its own key', () => {
        const reveal = revealingTable();
        mount({dimension: 'asset', view: ASSETS});

        press({name: 'World ETF', id: 1});
        press({name: 'Liquidity', id: null});

        expect(reveal.mock.calls).toEqual([['1'], ['Liquidity']]);
    });
});
