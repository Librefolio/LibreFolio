/**
 * What the asset detail page and the FX pair page both derive from their signals: the compared views by state, the event
 * markers of the compared assets and each signal's summary in the signals panel. Invented data.
 */
import {describe, expect, it, vi} from 'vitest';
import type {EventMarker} from '$lib/components/charts/PriceChartFull.svelte';
import {getSignalProblem, type RenderedSignal, type SignalConfig, type SignalInstanceResult} from '$lib/features/signals';
import type {SignalDataSummary} from '$lib/features/signals/components/ChartSignalsSection.svelte';
import {assetViewStates, byViewState, comparisonEventMarkers, conversionFields, signalSummaries} from './detailSignalViews';

// A flag per code: the real table is loaded from the server, and unloaded it answers the same flag for every currency.
vi.mock('$lib/stores/reference/currencyStore', async (original) => ({
    ...(await original<typeof import('$lib/stores/reference/currencyStore')>()),
    getCurrencyInfo: (code: string) => ({code, flag_emoji: `flag-${code}`}),
}));

type MarkerSource = Parameters<typeof comparisonEventMarkers>[0];
type SummarySource = Parameters<typeof signalSummaries>[0];

const config = (id: string, signalType: string, params: Record<string, unknown> = {}) => ({id, signalType, params}) as unknown as SignalConfig;
const line = (id: string, label: string, color: string, dates: string[] = []) => ({id, label, color, data: dates.map((date) => ({date, value: 1}))}) as unknown as RenderedSignal;

describe('byViewState', () => {
    it('groups the keys under the four drawable states, in the order they came', () => {
        const byState = byViewState<string>([
            ['z', 'ready'],
            ['b', 'error'],
            ['a', 'ready'],
            ['y', 'partial'],
            ['c', 'unavailable'],
            ['d', 'partial'],
        ]);

        expect(byState).toEqual({ready: ['z', 'a'], partial: ['y', 'd'], unavailable: ['c'], error: ['b']});
        expect(Object.keys(byState).sort()).toEqual(['error', 'partial', 'ready', 'unavailable']);
    });

    it('puts a view still idle, loading or not there in no group, from any iterable', () => {
        function* entries() {
            yield [1, 'idle'] as const;
            yield [2, 'loading'] as const;
            yield [3, undefined] as const;
        }

        expect(byViewState<number>(entries())).toEqual({ready: [], partial: [], unavailable: [], error: []});
    });
});

describe('assetViewStates', () => {
    it('groups the asset ids by the state of their view, ascending as numbers in every group', () => {
        const views = new Map([
            [100, {state: 'ready' as const}],
            [12, {state: 'ready' as const}],
            [40, {state: 'error' as const}],
            [3, {state: 'ready' as const}],
            [5, {state: 'error' as const}],
            [7, {state: 'loading' as const}],
            [8, {state: 'idle' as const}],
            [21, {state: 'partial' as const}],
            [9, {state: 'partial' as const}],
            [30, {state: 'unavailable' as const}],
            [4, {state: 'unavailable' as const}],
        ]);

        expect(assetViewStates(views)).toEqual({ready: [3, 12, 100], partial: [9, 21], unavailable: [4, 30], error: [5, 40]});
    });
});

describe('conversionFields', () => {
    const converted = {original_value: {code: 'USD', amount: '2'}, fx_info: {fx_rate_date: '2030-01-01', fx_days_back: 3}};
    const nothing = {currencyFlag: undefined, originalValue: undefined, originalCurrency: undefined, originalCurrencyFlag: undefined, fxRateDate: undefined, fxDaysBack: undefined};

    it('says the flag of the currency shown, what the amount was before and the rate used', () => {
        expect(conversionFields(converted, 'EUR')).toStrictEqual({currencyFlag: 'flag-EUR', originalValue: 2, originalCurrency: 'USD', originalCurrencyFlag: 'flag-USD', fxRateDate: '2030-01-01', fxDaysBack: 3});
    });

    it('leaves undefined what the event does not say, and writes no flag without a currency', () => {
        expect(conversionFields({}, '')).toStrictEqual(nothing);
        expect(conversionFields({original_value: null, fx_info: null}, undefined)).toStrictEqual(nothing);
        expect(conversionFields({original_value: {amount: null, code: null}, fx_info: {fx_rate_date: null, fx_days_back: null}}, undefined)).toStrictEqual(nothing);
    });

    it('keeps an original amount and a rate age of zero', () => {
        expect(conversionFields({original_value: {code: 'USD', amount: '0'}, fx_info: {fx_days_back: 0}}, 'EUR')).toMatchObject({originalValue: 0, fxDaysBack: 0});
    });
});

describe('comparisonEventMarkers', () => {
    const source = (over: Partial<Record<keyof MarkerSource, unknown>> = {}) =>
        ({
            comparisonEvents: new Map(),
            assets: [],
            overlaySignals: [],
            assetFallbackLabel: (assetId: number) => `fallback ${assetId}`,
            eventTypeEmoji: (type: string) => `<${type}>`,
            ...over,
        }) as MarkerSource;

    it('gives each event what its own asset and the line of that name say', () => {
        const comparisonEvents = new Map([[7, [{date: '2030-01-02', type: 'DIVIDEND', value: {amount: '1.5', code: 'EUR'}, notes: 'first'}]]]);
        const assets = [{id: 7, display_name: 'Alpha Bond', quote_base_quantity: 100}];
        const overlaySignals = [line('x', 'Other', '#000000'), line('a', 'Alpha Bond', '#111111'), line('b', 'Alpha Bond', '#222222')];

        expect(comparisonEventMarkers(source({comparisonEvents, assets, overlaySignals}))).toEqual([{date: '2030-01-02', type: 'DIVIDEND', emoji: '<DIVIDEND>', quoteBase: 100, value: 1.5, currency: 'EUR', currencyFlag: 'flag-EUR', notes: 'first', assetLabel: 'Alpha Bond', signalColor: '#111111'}]);
    });

    it('fills what an event leaves out, and names through the caller an asset the page does not know', () => {
        const comparisonEvents = new Map([[99, [{date: '2030-01-03'}, {date: '2030-01-04', value: {code: 'USD'}, notes: null}]]]);
        const assetFallbackLabel = vi.fn((assetId: number) => `fallback ${assetId}`);

        const markers = comparisonEventMarkers(source({comparisonEvents, assetFallbackLabel}));

        expect(markers).toEqual([
            {date: '2030-01-03', type: 'OTHER', emoji: '<OTHER>', currency: '', assetLabel: 'fallback 99'},
            {date: '2030-01-04', type: 'OTHER', emoji: '<OTHER>', currency: 'USD', currencyFlag: 'flag-USD', assetLabel: 'fallback 99'},
        ]);
        for (const marker of markers) {
            expect(marker.value).toBeUndefined();
            expect(marker.notes).toBeUndefined();
            expect(marker.quoteBase).toBeUndefined();
            expect(marker.signalColor).toBeUndefined();
        }
        expect(markers[0].currencyFlag, 'no currency, no flag').toBeUndefined();
        expect(assetFallbackLabel).toHaveBeenCalledWith(99);
    });

    it('keeps an amount of zero as a value, and has no quote base for an asset without one', () => {
        const comparisonEvents = new Map([
            [7, [{date: '2030-01-02', value: {amount: '0', code: 'EUR'}}]],
            [8, [{date: '2030-01-02', value: {amount: '2', code: 'EUR'}}]],
        ]);
        const assets = [
            {id: 7, display_name: 'Alpha Fund'},
            {id: 8, display_name: 'Beta Fund', quote_base_quantity: null},
        ];

        const markers = comparisonEventMarkers(source({comparisonEvents, assets}));

        expect(markers.map((marker) => [marker.assetLabel, marker.value])).toEqual([
            ['Alpha Fund', 0],
            ['Beta Fund', 2],
        ]);
        expect(markers[0].quoteBase).toBeUndefined();
        expect(markers[1].quoteBase).toBeUndefined();
    });

    it('marks every event of every compared asset, whatever its currency', () => {
        const comparisonEvents = new Map([
            [
                8,
                [
                    {date: '2030-01-05', value: {amount: '1', code: 'USD'}},
                    {date: '2030-01-06', value: {amount: '1', code: 'GBP'}},
                ],
            ],
            [7, [{date: '2030-01-02', value: {amount: '1', code: 'EUR'}}]],
        ]);

        const markers = comparisonEventMarkers(source({comparisonEvents}));

        expect(markers.map((marker) => [marker.assetLabel, marker.date])).toEqual([
            ['fallback 8', '2030-01-05'],
            ['fallback 8', '2030-01-06'],
            ['fallback 7', '2030-01-02'],
        ]);
    });

    it('carries on each marker what a conversion of its event came from', () => {
        const comparisonEvents = new Map([[7, [{date: '2030-01-02', value: {amount: '1', code: 'EUR'}, original_value: {amount: '2', code: 'USD'}, fx_info: {fx_rate_date: '2030-01-01', fx_days_back: 1}}]]]);

        const [marker] = comparisonEventMarkers(source({comparisonEvents}));

        expect(marker).toMatchObject({currency: 'EUR', currencyFlag: 'flag-EUR', originalValue: 2, originalCurrency: 'USD', originalCurrencyFlag: 'flag-USD', fxRateDate: '2030-01-01', fxDaysBack: 1});
    });

    it('writes no emoji when the page has no table of them', () => {
        const comparisonEvents = new Map([[7, [{date: '2030-01-02', type: 'SPLIT'}]]]);

        const [marker] = comparisonEventMarkers(source({comparisonEvents, eventTypeEmoji: undefined}));

        expect(marker.type).toBe('SPLIT');
        expect(marker.emoji).toBeUndefined();
    });

    it('lets the caller drop a marker, judging it with the event as it came', () => {
        const kept = {date: '2030-01-02', type: 'DIVIDEND', value: {amount: '1', code: 'EUR'}, original_value: {amount: '2', code: 'USD'}};
        const dropped = {date: '2030-01-03', type: 'DIVIDEND', value: {amount: '1', code: 'GBP'}};
        const comparisonEvents = new Map([[7, [kept, dropped]]]);
        const keep = vi.fn((event: any, _marker: EventMarker): boolean => Boolean(event.original_value));

        const markers = comparisonEventMarkers(source({comparisonEvents}), keep);

        const base = {type: 'DIVIDEND', emoji: '<DIVIDEND>', value: 1, assetLabel: 'fallback 7'};
        expect(keep).toHaveBeenCalledTimes(2);
        expect(keep.mock.calls[0][0]).toBe(kept);
        expect(keep.mock.calls[0][1]).toMatchObject({...base, date: '2030-01-02', currency: 'EUR'});
        expect(keep.mock.calls[1][0]).toBe(dropped);
        expect(keep.mock.calls[1][1]).toMatchObject({...base, date: '2030-01-03', currency: 'GBP'});
        expect(markers).toEqual([{...base, date: '2030-01-02', currency: 'EUR', currencyFlag: 'flag-EUR', originalValue: 2, originalCurrency: 'USD', originalCurrencyFlag: 'flag-USD'}]);
    });

    it('reads nothing else of the page while there is no compared event', () => {
        // The page hands in an object of getters: what is read is what a `$derived` comes to depend on.
        function spied(comparisonEvents: Map<number, any[]>) {
            const spies = {
                comparisonEvents: vi.fn(() => comparisonEvents),
                assets: vi.fn(() => []),
                overlaySignals: vi.fn(() => []),
                assetFallbackLabel: vi.fn((assetId: number) => `fallback ${assetId}`),
                eventTypeEmoji: vi.fn((type: string) => `<${type}>`),
            };
            const page: MarkerSource = {
                get comparisonEvents() {
                    return spies.comparisonEvents();
                },
                get assets() {
                    return spies.assets();
                },
                get overlaySignals() {
                    return spies.overlaySignals();
                },
                assetFallbackLabel: spies.assetFallbackLabel,
                eventTypeEmoji: spies.eventTypeEmoji,
            };
            return {page, spies};
        }
        const empty = spied(new Map());
        const keep = vi.fn((_event: any, _marker: EventMarker) => true);

        expect(comparisonEventMarkers(empty.page, keep)).toEqual([]);
        expect(empty.spies.comparisonEvents).toHaveBeenCalled();
        expect(empty.spies.assets).not.toHaveBeenCalled();
        expect(empty.spies.overlaySignals).not.toHaveBeenCalled();
        expect(empty.spies.assetFallbackLabel).not.toHaveBeenCalled();
        expect(empty.spies.eventTypeEmoji).not.toHaveBeenCalled();
        expect(keep).not.toHaveBeenCalled();

        // The same spies do see the reads once there is an event, so the silence above means something.
        const marked = spied(new Map([[7, [{date: '2030-01-02'}]]]));

        expect(comparisonEventMarkers(marked.page)).toHaveLength(1);
        expect(marked.spies.assets).toHaveBeenCalled();
        expect(marked.spies.overlaySignals).toHaveBeenCalled();
        expect(marked.spies.assetFallbackLabel).toHaveBeenCalled();
        expect(marked.spies.eventTypeEmoji).toHaveBeenCalled();
    });
});

describe('signalSummaries', () => {
    const source = (over: Partial<Record<keyof SummarySource, unknown>> = {}) =>
        ({
            signals: [],
            signalDefinitionsByType: new Map([['ema', {source: 'backend'}]]),
            signalInstanceResults: [],
            backendOverlaySignals: [],
            comparisonEvents: new Map(),
            ...over,
        }) as SummarySource;
    const noPairPoints = () => [];
    const comparison = (id: string, assetId: unknown, params: Record<string, unknown> = {}) => config(id, 'asset-comparison', {assetId, ...params});
    const series = [
        {date: '2030-01-02', value: 1},
        {date: '2030-01-03', value: 2},
    ];

    it('summarises a backend signal from the lines drawn for it, its own and its bands, and from its result', () => {
        const ema = config('a', 'ema');
        const instance = {config: ema, source: 'backend', status: 'partial', result: {availability: {input_coverage: {first_available_date: '2029-12-30'}}}, error: null} as unknown as SignalInstanceResult;
        const backendOverlaySignals = [line('a', 'EMA', '#111111', ['2030-01-03', '2030-01-04']), line('a:upper', 'EMA', '#111111', ['2030-01-02', '2030-01-03']), line('ab', 'other', '#222222', ['2029-01-01'])];

        const summary = signalSummaries(source({signals: [ema], signalInstanceResults: [instance], backendOverlaySignals}), noPairPoints).get('a');

        expect(getSignalProblem(instance), 'the fixture must carry a problem').not.toBeNull();
        expect(summary).toEqual({pointCount: 3, eventCounts: {}, firstDate: '2030-01-02', inputFirstDate: '2029-12-30', problem: getSignalProblem(instance)});
    });

    it('says a backend signal with no line and no result has no data', () => {
        const summary = signalSummaries(source({signals: [config('a', 'ema')]}), noPairPoints).get('a');

        expect(summary).toEqual({pointCount: 0, eventCounts: {}, firstDate: null, inputFirstDate: null});
    });

    it('counts a compared asset’s points and its events by type', () => {
        const signals = [comparison('b', '7', {_resolvedData: series}), comparison('unresolved', 8)];
        const comparisonEvents = new Map([[7, [{type: 'DIVIDEND'}, {type: 'DIVIDEND'}, {}]]]);

        const summaries = signalSummaries(source({signals, comparisonEvents}), noPairPoints);

        expect(summaries.get('b')).toEqual({pointCount: 2, eventCounts: {DIVIDEND: 2, OTHER: 1}, firstDate: '2030-01-02'});
        expect(summaries.get('unresolved')).toEqual({pointCount: 0, eventCounts: {}, firstDate: null});
    });

    it('counts a compared pair’s rates, and says none when there are none or they cannot be read', () => {
        const signals = [config('c', 'fx-pair', {pairSlug: 'GBP-USD'}), config('d', 'fx-pair', {pairSlug: 'XXX-USD'}), config('e', 'fx-pair', {pairSlug: 'CHF-USD'})];
        const pairPoints = vi.fn((slug: string) => {
            if (slug === 'XXX-USD') throw new Error('unknown pair');
            return slug === 'GBP-USD' ? series : [];
        });

        const summaries = signalSummaries(source({signals}), pairPoints);

        expect(summaries.get('c')).toEqual({pointCount: 2, eventCounts: {}, firstDate: '2030-01-02'});
        expect(summaries.get('d')).toEqual({pointCount: 0, eventCounts: {}, firstDate: null});
        expect(summaries.get('e')).toEqual({pointCount: 0, eventCounts: {}, firstDate: null});
        expect(pairPoints.mock.calls.map(([slug]) => slug)).toEqual(['GBP-USD', 'XXX-USD', 'CHF-USD']);
    });

    it('leaves out a comparison with no asset, a pair with no name and a local signal', () => {
        const signals = [config('e', 'asset-comparison'), comparison('zero', 0), config('f', 'fx-pair'), config('empty', 'fx-pair', {pairSlug: ''}), config('g', 'sma')];
        const pairPoints = vi.fn(noPairPoints);

        expect(signalSummaries(source({signals}), pairPoints).size).toBe(0);
        expect(pairPoints).not.toHaveBeenCalled();
    });

    it('takes the page’s own summary of a compared asset in place of the one from its prices', () => {
        const own: SignalDataSummary = {pointCount: 9, eventCounts: {}, firstDate: null, comparisonStatusAuthoritative: true};
        const comparisonSummary = vi.fn((_assetId: number): SignalDataSummary | undefined => own);
        const comparisonEvents = new Map([[7, [{type: 'DIVIDEND'}]]]);

        const summaries = signalSummaries(source({signals: [comparison('b', '7', {_resolvedData: series})], comparisonEvents}), noPairPoints, comparisonSummary);

        expect(summaries.get('b')).toEqual(own);
        expect(comparisonSummary).toHaveBeenCalledWith(7);
    });

    it('falls back to the prices for a compared asset the page has no summary of', () => {
        const own: SignalDataSummary = {pointCount: 9, eventCounts: {}, firstDate: null};
        const comparisonSummary = (assetId: number): SignalDataSummary | undefined => (assetId === 8 ? own : undefined);
        const comparisonEvents = new Map([[7, [{type: 'DIVIDEND'}]]]);
        const signals = [comparison('b', 7, {_resolvedData: series}), comparison('h', 8, {_resolvedData: series})];

        const summaries = signalSummaries(source({signals, comparisonEvents}), noPairPoints, comparisonSummary);

        expect(summaries.get('b')).toEqual({pointCount: 2, eventCounts: {DIVIDEND: 1}, firstDate: '2030-01-02'});
        expect(summaries.get('h')).toEqual(own);
    });

    it('asks the page’s own summary only of a comparison that names an asset', () => {
        const signals = [config('a', 'ema', {assetId: 7}), config('c', 'fx-pair', {pairSlug: 'GBP-USD', assetId: 7}), config('e', 'asset-comparison'), comparison('zero', 0), config('g', 'sma', {assetId: 7})];
        const comparisonSummary = vi.fn((_assetId: number): SignalDataSummary | undefined => ({pointCount: 9, eventCounts: {}, firstDate: null}));

        const summaries = signalSummaries(source({signals}), () => series, comparisonSummary);

        expect(comparisonSummary).not.toHaveBeenCalled();
        expect([...summaries.keys()].sort()).toEqual(['a', 'c']);
        expect(summaries.get('c')).toEqual({pointCount: 2, eventCounts: {}, firstDate: '2030-01-02'});
    });
});
