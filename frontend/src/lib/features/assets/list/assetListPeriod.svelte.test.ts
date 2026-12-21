// @vitest-environment jsdom
/**
 * The figures of the Assets list's period, without the page: the Δ columns and the Δ over the range from the backend, the Δ a
 * live quote brings, and the risk columns, which only the table asks. Invented data.
 */
import {flushSync} from 'svelte';
import {afterEach, beforeEach, describe, expect, it, vi} from 'vitest';
import {createAssetListPeriod} from './assetListPeriod.svelte';

const {fetchChanges, fetchCatalog, markStale, loadRisk} = vi.hoisted(() => ({fetchChanges: vi.fn(), fetchCatalog: vi.fn(), markStale: vi.fn(), loadRisk: vi.fn()}));

vi.mock('$lib/utils/periodChanges', async (importOriginal) => ({...(await importOriginal<typeof import('$lib/utils/periodChanges')>()), fetchAssetPeriodChanges: fetchChanges}));
vi.mock('$lib/features/risk/riskStore.svelte', () => ({fetchRiskCatalog: fetchCatalog, markRiskStale: markStale}));
vi.mock('$lib/features/risk/assetListRisk', async (importOriginal) => ({...(await importOriginal<typeof import('$lib/features/risk/assetListRisk')>()), loadAssetListRisk: loadRisk}));

const answer = (value: number) => ({
    periods: [
        {key: '1M', days: 30},
        {key: '5Y', days: 1826},
    ],
    deltasByAssetId: new Map([[1, {'1M': value}]]),
    rangeDeltaByAssetId: new Map([[1, {abs: value, pct: value}]]),
});

const destroy: Array<() => void> = [];

function mount(initial: {viewMode?: 'grid' | 'list'} = {}) {
    const page = $state({range: {start: '2030-01-01', end: '2030-06-30'}, viewMode: initial.viewMode ?? ('grid' as 'grid' | 'list'), ids: [1]});
    let period!: ReturnType<typeof createAssetListPeriod>;
    destroy.push(
        $effect.root(() => {
            period = createAssetListPeriod({
                assets: () => page.ids.map((id) => ({id})),
                period: () => page.range,
                isMaxPending: () => false,
                viewMode: () => page.viewMode,
                currency: () => 'EUR',
            });
        }),
    );
    flushSync();
    return {page, period};
}

beforeEach(() => {
    vi.clearAllMocks();
    fetchCatalog.mockResolvedValue(null);
    loadRisk.mockResolvedValue(undefined);
});

afterEach(() => {
    while (destroy.length) destroy.pop()?.();
});

describe('the Δ of the period', () => {
    it('asks every asset up to the end of the range, from its first day, and shows the columns the range is long enough for', async () => {
        const {period} = mount();
        fetchChanges.mockResolvedValue(answer(2));
        await period.loadPeriodChanges();
        expect(fetchChanges).toHaveBeenCalledWith([1], '2030-06-30', '2030-01-01');
        expect(period.deltasOf(1)).toEqual({'1M': 2});
        expect(period.rangeDeltaOf(1)).toEqual({abs: 2, pct: 2});
        expect(period.visiblePeriods.map((column) => column.key)).toEqual(['1M']);
        expect(period.loading).toBe(false);
    });

    it('keeps the values of the same range when a request fails, and takes the Δ a live quote brings', async () => {
        const {period} = mount();
        fetchChanges.mockResolvedValue(answer(3));
        await period.loadPeriodChanges();
        fetchChanges.mockRejectedValue(new Error('down'));
        vi.spyOn(console, 'error').mockImplementation(() => undefined);
        await period.loadPeriodChanges();
        expect(period.rangeDeltaOf(1)).toEqual({abs: 3, pct: 3});

        period.applyLiveRangeDeltas([{assetId: 1, rangeChange: {change_abs: '5', change_ratio: '0.5', reference_date: '2030-01-02'}}], '2030-01-01', '2030-06-30');
        expect(period.rangeDeltaOf(1)?.abs).toBe(5);
        expect(period.rangeDeltaOf(1)?.referenceDate).toBe('2030-01-02');
    });
});

describe('the risk columns', () => {
    it('asks nothing in the grid, asks in the table, and asks again after a refresh', async () => {
        const {page, period} = mount();
        expect(period.riskColumnsState).toBe('idle');
        expect(fetchCatalog).not.toHaveBeenCalled();

        loadRisk.mockImplementation(async (_ids, _query, _catalog, sink) => sink.onRow(1, {values: {}, reasons: {}}));
        page.viewMode = 'list';
        flushSync();
        await vi.waitFor(() => expect(period.riskColumnsState).toBe('ready'));
        expect(loadRisk.mock.calls[0]?.[1]).toMatchObject({start: '2030-01-01', end: '2030-06-30', currency: 'EUR'});
        expect(period.riskFigures.has(1)).toBe(true);

        period.refreshRiskColumns();
        flushSync();
        expect(markStale).toHaveBeenCalledTimes(1);
        await vi.waitFor(() => expect(loadRisk).toHaveBeenCalledTimes(2));

        page.viewMode = 'grid';
        flushSync();
        expect(period.riskColumnsState).toBe('idle');
    });
});
