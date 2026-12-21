// @vitest-environment jsdom
/**
 * The chart load of the FX pair page, without the page: what it asks for, what it keeps, what it says when there is
 * nothing or the server fails, how «All» finds its first day, and what it drops when the user has moved on. Invented
 * data; every test uses a pair of its own, because the rate stores are shared by the whole file.
 */
import {beforeEach, describe, expect, it, vi} from 'vitest';
import {firstDateOf, forgetFirstDate} from '$lib/stores/firstSeriesDates';
import {signalCatalogStore} from '$lib/features/signals/signalCatalogStore.svelte';
import {createFxDetailChartLoad, type FxDetailChartLoadDeps} from './fxDetailChartLoad.svelte';

const {post} = vi.hoisted(() => ({post: vi.fn()}));

vi.mock('$lib/api', async (importOriginal) => ({...(await importOriginal<typeof import('$lib/api')>()), axiosInstance: {post}}));

const rateOn = (date: string, rate: string) => ({from_amount: {code: 'AAA', amount: '1'}, to_amount: {code: 'BBB', amount: rate}, conversion_date: date, rate});
const answer = () => ({results: [rateOn('2030-02-05', '1.10'), rateOn('2030-02-06', '1.20'), rateOn('2030-02-07', '1.30')], success_count: 3});

let counter = 0;

/** A page on a pair of its own, with a period the test moves as the user would. */
function mount(overrides: Partial<{maxPending: boolean; mounted: boolean}> = {}) {
    const id = ++counter;
    const base = `P${id}A`;
    const quote = `P${id}B`;
    const page = {base, quote, start: '2030-02-05', end: '2030-02-07', maxPending: overrides.maxPending ?? false, mounted: overrides.mounted ?? true, inverted: false};
    const adoptFirstDay = vi.fn((day: string) => {
        page.start = day;
        page.maxPending = false;
    });
    const resolveMaxStart = vi.fn();
    const deps: FxDetailChartLoadDeps = {
        pair: () => ({canonicalSlug: `${page.base}-${page.quote}`, urlBase: page.base, urlQuote: page.quote, inverted: page.inverted, canonicalBase: page.base, canonicalQuote: page.quote}),
        signals: () => [],
        period: () => ({start: page.start, end: page.end, maxPending: page.maxPending}),
        mounted: () => page.mounted,
        adoptFirstDay,
        resolveMaxStart,
    };
    return {page, slug: `${base}-${quote}`, adoptFirstDay, resolveMaxStart, chartLoad: createFxDetailChartLoad(deps)};
}

beforeEach(() => {
    post.mockReset();
});

describe('loadChartData', () => {
    it('asks the rates of the pair over the period, keeps them, and stops showing the loading state', async () => {
        const {chartLoad, resolveMaxStart} = mount();
        post.mockResolvedValueOnce({data: answer()});
        const loading = chartLoad.loadChartData();
        expect(chartLoad.lastLoadAskedServer).toBe(true);
        await loading;
        expect(post).toHaveBeenCalledTimes(1);
        expect(chartLoad.chartData.map((point) => point.date)).toEqual(['2030-02-05', '2030-02-06', '2030-02-07']);
        expect(chartLoad.loading).toBe(false);
        expect(chartLoad.error).toBeNull();
        expect(resolveMaxStart).toHaveBeenCalled();
    });

    it('asks nothing for a range the store already holds, and says so (no busy token)', async () => {
        const {chartLoad} = mount();
        post.mockResolvedValue({data: answer()});
        await chartLoad.loadChartData();
        await chartLoad.loadChartData();
        expect(post).toHaveBeenCalledTimes(1);
        expect(chartLoad.lastLoadAskedServer).toBe(false);
        expect(chartLoad.chartData).toHaveLength(3);
        expect(chartLoad.loading).toBe(false);
    });

    it('says «no data» when the server has no rate for the period (404), and does not ask that range again', async () => {
        const {chartLoad} = mount();
        post.mockRejectedValueOnce({response: {status: 404}});
        await chartLoad.loadChartData();
        expect(chartLoad.chartData).toHaveLength(0);
        expect(chartLoad.error).toBe('_i18n:fxDetail.noData');
        await chartLoad.loadChartData();
        expect(post).toHaveBeenCalledTimes(1);
    });

    it('says the failure of any other error, empties the chart, and rethrows it when asked to', async () => {
        const {chartLoad} = mount();
        const logged = vi.spyOn(console, 'error').mockImplementation(() => {});
        post.mockRejectedValueOnce(new Error('no answer'));
        await chartLoad.loadChartData([], true).then(
            () => expect.unreachable('the error is rethrown'),
            (failure: Error) => expect(failure.message).toBe('no answer'),
        );
        expect(chartLoad.loading).toBe(false);
        expect(logged).toHaveBeenCalled();
        logged.mockRestore();
    });

    it('does not ask when the page is not on screen', async () => {
        const {chartLoad} = mount({mounted: false});
        await chartLoad.loadChartData();
        expect(post).not.toHaveBeenCalled();
        expect(chartLoad.lastLoadAskedServer).toBe(false);
    });

    it('drops an answer that comes after the user chose another pair, and counts it', async () => {
        const {chartLoad, page} = mount();
        let settle!: (value: unknown) => void;
        post.mockReturnValueOnce(new Promise((resolve) => (settle = resolve)));
        const loading = chartLoad.loadChartData();
        page.base = 'OTHERA';
        settle({data: answer()});
        await loading;
        expect(chartLoad.chartData).toHaveLength(0);
        expect(chartLoad.discardedChartLoads).toBe(1);
    });

    it('drops an answer after a newer load started, or after the page asked it to forget what is on its way', async () => {
        const {chartLoad} = mount();
        let settle!: (value: unknown) => void;
        post.mockReturnValueOnce(new Promise((resolve) => (settle = resolve)));
        const before = chartLoad.version;
        const loading = chartLoad.loadChartData();
        chartLoad.invalidate();
        expect(chartLoad.version).toBe(before + 2);
        settle({data: answer()});
        await loading;
        expect(chartLoad.chartData).toHaveLength(0);
    });
});

describe('«All» and the first day of the pair', () => {
    it('asks from the sentinel `min` while the first day is unknown, and remembers the first day the server held', async () => {
        const {chartLoad, slug} = mount({maxPending: true});
        forgetFirstDate('fx', slug);
        post.mockResolvedValueOnce({data: answer()});
        await chartLoad.loadChartData();
        expect(post.mock.calls[0][1][0].date_range.start).toBe('min');
        expect(firstDateOf('fx', slug)).toBe('2030-02-05');
    });

    it('starts from the first day when this session already knows it, and tells the page to stop waiting', async () => {
        const {chartLoad, slug, adoptFirstDay, page} = mount({maxPending: true});
        const {rememberFirstDate} = await import('$lib/stores/firstSeriesDates');
        rememberFirstDate('fx', slug, '2030-02-06');
        post.mockResolvedValueOnce({data: {results: [rateOn('2030-02-06', '1.20'), rateOn('2030-02-07', '1.30')], success_count: 2}});
        await chartLoad.loadChartData();
        expect(adoptFirstDay).toHaveBeenCalledWith('2030-02-06');
        expect(page.maxPending).toBe(false);
        expect(post.mock.calls[0][1][0].date_range.start).toBe('2030-02-06');
    });
});

describe('what the page tells the module', () => {
    it('keeps the first failure of the page and clears what belongs to the pair before', async () => {
        const {chartLoad} = mount();
        post.mockResolvedValueOnce({data: answer()});
        await chartLoad.loadChartData();
        chartLoad.clearForPair();
        expect(chartLoad.chartData).toHaveLength(0);
        expect(chartLoad.signalInstanceResults).toHaveLength(0);
        chartLoad.failInitialization('boom');
        expect(chartLoad.error).toBe('boom');
        expect(chartLoad.loading).toBe(false);
        expect(chartLoad.signalsLoading).toBe(false);
        chartLoad.dismissError();
        expect(chartLoad.error).toBeNull();
    });
});

describe('the signal catalogue', () => {
    it('keeps the catalogue it was given', async () => {
        const {chartLoad} = mount();
        const definitions = [{code: 'SMA'}] as never;
        vi.spyOn(signalCatalogStore, 'load').mockResolvedValueOnce(definitions);
        await chartLoad.catalogue.load();
        expect(chartLoad.signalDefinitions).toEqual(definitions);
        expect(chartLoad.signalDefinitionsByType).toBeInstanceOf(Map);
        expect(chartLoad.signalCatalogFailed).toBe(false);
    });

    it('falls back to the local signals and says the catalogue failed', async () => {
        const {chartLoad} = mount();
        const logged = vi.spyOn(console, 'error').mockImplementation(() => {});
        vi.spyOn(signalCatalogStore, 'load').mockRejectedValueOnce(new Error('no answer'));
        await chartLoad.catalogue.load(true);
        expect(chartLoad.signalCatalogFailed).toBe(true);
        expect(chartLoad.signalDefinitions.length).toBeGreaterThan(0);
        logged.mockRestore();
    });
});
