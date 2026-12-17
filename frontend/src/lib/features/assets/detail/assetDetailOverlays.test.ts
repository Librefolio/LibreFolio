import {describe, expect, it} from 'vitest';
import {buildCalendarChartData, buildCalendarComparisonSignals, buildChartEventMarkers, buildSignalSummaries, groupCalendarComparisonStates, groupCalendarPairStates, hasFactualPeerData, toLineData, type AssetDetailOverlaysInput} from './assetDetailOverlays';

const view = (state: string, points: Array<{date: string; value: number; missing?: boolean}> = []) => ({state, points}) as any;
const comparison = (id: string, assetId: number) => ({id, signalType: 'asset-comparison', params: {assetId}, style: {color: '#000', lineWidth: 2, lineType: 'solid', markerStart: null, markerEnd: null}}) as any;

/** A page with nothing on it; each case fills what it is about. */
function page(over: Partial<Record<keyof AssetDetailOverlaysInput, unknown>> = {}): AssetDetailOverlaysInput {
    return {
        signals: [],
        assets: [],
        events: [],
        comparisonEvents: new Map(),
        displayCurrency: 'EUR',
        assetCurrency: 'EUR',
        primaryMode: 'price',
        calendarSnapshotIsCurrent: true,
        calendarReturnView: view('ready'),
        calendarComparisonViews: new Map(),
        calendarComparisonProblems: new Map(),
        calendarPairViews: new Map(),
        signalDefinitionsByType: new Map(),
        signalInstanceResults: [],
        backendOverlaySignals: [],
        overlaySignals: [],
        comparisonAssetIds: (configs: any[]) => configs.filter((config) => config.signalType === 'asset-comparison').map((config) => Number(config.params.assetId)),
        assetFallbackLabel: (assetId: number) => `fallback ${assetId}`,
        ...over,
    } as AssetDetailOverlaysInput;
}

describe('toLineData', () => {
    it('takes the older of the price and rate staleness, and keeps what a conversion came from', () => {
        const [converted, plain] = toLineData([
            {date: '2026-03-02', close: '11', original_close: '12', original_currency: 'USD', open: '10', backward_fill_info: {days_back: 1, fx_days_back: 3}},
            {date: '2026-03-03', close: null},
        ]);

        expect(converted).toMatchObject({value: 11, staleDays: 3, fxStaleDays: 3, originalCurrency: 'USD', originalValue: 12, open: 10, high: null});
        expect(plain).toMatchObject({value: 0, staleDays: 0, originalCurrency: undefined, originalValue: undefined});
    });
});

describe('the rolling return of the compared assets', () => {
    const signals = [comparison('cmp', 2)];
    const calendarReturnView = view('ready', [{date: '2026-03-03', value: 1}]);
    const calendarComparisonViews = new Map([[2, view('partial', [{date: '2026-03-02', value: 2}])]]);

    it('draws the union of days, marking the ones the asset itself lacks', () => {
        expect(buildCalendarChartData(page({signals, calendarReturnView, calendarComparisonViews}))).toEqual([
            {date: '2026-03-02', value: 0, missing: true},
            {date: '2026-03-03', value: 1},
        ]);
        expect(hasFactualPeerData(page({signals, calendarComparisonViews}))).toBe(true);
    });

    it('draws nothing while the snapshot on screen is of another context', () => {
        const stale = page({signals, calendarReturnView, calendarComparisonViews, calendarSnapshotIsCurrent: false});

        expect(buildCalendarChartData(stale)).toEqual([]);
        expect(hasFactualPeerData(stale)).toBe(false);
        expect(buildCalendarComparisonSignals(stale)).toEqual([]);
        expect(groupCalendarComparisonStates(stale)).toMatchObject({partial: []});
    });

    it('names a compared asset the page does not know with the fallback label', () => {
        const unknown = buildCalendarComparisonSignals(page({signals, calendarComparisonViews}));
        const known = buildCalendarComparisonSignals(page({signals, calendarComparisonViews, assets: [{id: 2, display_name: 'Beta'}]}));

        expect(unknown.map((line) => [line.id, line.label])).toEqual([['cmp:calendar-return', 'fallback 2']]);
        expect(known.map((line) => line.label)).toEqual(['Beta']);
    });

    it('names a compared asset the page does not know with the name saved with the comparison, before the fallback label', () => {
        const saved = [{...comparison('cmp', 2), params: {assetId: 2, _assetDisplayName: 'Saved Beta'}}];

        const unknown = buildCalendarComparisonSignals(page({signals: saved, calendarComparisonViews}));
        const known = buildCalendarComparisonSignals(page({signals: saved, calendarComparisonViews, assets: [{id: 2, display_name: 'Beta'}]}));

        expect(unknown.map((line) => line.label)).toEqual(['Saved Beta']);
        expect(
            known.map((line) => line.label),
            'the page’s own name wins',
        ).toEqual(['Beta']);
    });

    it('groups the compared pairs and assets by the state of their view', () => {
        expect(
            groupCalendarPairStates(
                page({
                    calendarPairViews: new Map([
                        ['b', view('error')],
                        ['a', view('ready')],
                        ['idle', view('idle')],
                    ]),
                }),
            ),
        ).toEqual({ready: ['a'], partial: [], unavailable: [], error: ['b']});
        expect(
            groupCalendarComparisonStates(
                page({
                    calendarComparisonViews: new Map([
                        [5, view('ready')],
                        [3, view('ready')],
                    ]),
                }),
            ).ready,
        ).toEqual([3, 5]);
    });
});

describe('buildChartEventMarkers', () => {
    const event = (date: string, code: string, original?: string) => ({date, type: 'DIVIDEND', value: {code, amount: '1'}, ...(original ? {original_value: {code: original, amount: '2'}} : {})});

    it('hides an event the requested conversion did not reach, and keeps the converted and the native ones', () => {
        const events = [event('2026-03-02', 'USD'), event('2026-03-03', 'EUR', 'USD'), event('2026-03-04', 'EUR')];
        const markers = buildChartEventMarkers(page({events, assetCurrency: 'USD', displayCurrency: 'EUR'}));

        expect(markers.map((marker) => marker.date)).toEqual(['2026-03-03', '2026-03-04']);
        expect(markers[0]).toMatchObject({currency: 'EUR', originalCurrency: 'USD', originalValue: 2});
        expect(buildChartEventMarkers(page({events, assetCurrency: 'USD', displayCurrency: 'USD'}))).toHaveLength(3);
    });

    it('labels a compared asset’s events and takes the colour of its line', () => {
        const comparisonEvents = new Map([[2, [event('2026-03-02', 'EUR')]]]);

        expect(buildChartEventMarkers(page({comparisonEvents, assets: [{id: 2, display_name: 'Beta'}], overlaySignals: [{label: 'Beta', color: '#123456'}]}))).toMatchObject([{assetLabel: 'Beta', signalColor: '#123456'}]);
        expect(buildChartEventMarkers(page({comparisonEvents}))).toMatchObject([{assetLabel: 'fallback 2', signalColor: undefined}]);
    });
});

describe('buildChartEventMarkers — what the event tooltip reads (L10)', () => {
    const event = (type: string) => ({date: '2026-03-02', type, value: {code: 'EUR', amount: '1'}});

    it('gives each marker the emoji of its type and the quote base of its own asset', () => {
        const markers = buildChartEventMarkers(page({events: [event('DIVIDEND'), event('SPLIT')], assetQuoteBase: 100, eventTypeEmoji: (type: string) => `<${type}>`}));

        expect(markers.map((marker) => [marker.type, marker.emoji, marker.quoteBase])).toEqual([
            ['DIVIDEND', '<DIVIDEND>', 100],
            ['SPLIT', '<SPLIT>', 100],
        ]);
    });

    it("takes a compared asset's quote base from that asset, not from the page's", () => {
        const comparisonEvents = new Map([[2, [event('INTEREST')]]]);
        const markers = buildChartEventMarkers(page({comparisonEvents, assetQuoteBase: 100, assets: [{id: 2, display_name: 'Beta', quote_base_quantity: 1}], eventTypeEmoji: () => '📈'}));

        expect(markers).toMatchObject([{assetLabel: 'Beta', quoteBase: 1, emoji: '📈'}]);
        expect(buildChartEventMarkers(page({comparisonEvents, assets: [{id: 2, display_name: 'Beta'}]}))[0].quoteBase, 'an asset without a base has none').toBeUndefined();
    });
});

describe('buildSignalSummaries', () => {
    const resolved = {id: 'cmp', signalType: 'asset-comparison', params: {assetId: 2, _resolvedData: [{date: '2026-03-02', value: 1}]}};

    it('counts a comparison’s points and events under prices', () => {
        const summaries = buildSignalSummaries(page({signals: [resolved], comparisonEvents: new Map([[2, [{type: 'DIVIDEND'}, {type: 'DIVIDEND'}, {}]]])}));

        expect(summaries.get('cmp')).toEqual({pointCount: 1, eventCounts: {DIVIDEND: 2, OTHER: 1}, firstDate: '2026-03-02'});
    });

    it('counts only real points under rolling return, and lets that answer decide the status', () => {
        const calendarComparisonViews = new Map([
            [
                2,
                view('partial', [
                    {date: '2026-03-02', value: 1},
                    {date: '2026-03-03', value: 0, missing: true},
                ]),
            ],
        ]);

        expect(buildSignalSummaries(page({signals: [resolved], primaryMode: 'calendar-return', calendarComparisonViews})).get('cmp')).toMatchObject({pointCount: 1, firstDate: null, comparisonStatusAuthoritative: true});
    });

    it('takes a backend signal’s points from the lines it drew, and skips a comparison with no asset', () => {
        const summaries = buildSignalSummaries(
            page({
                signals: [{id: 'ema', signalType: 'ema', params: {}}, comparison('empty', 0)],
                signalDefinitionsByType: new Map([['ema', {source: 'backend'}]]),
                backendOverlaySignals: [
                    {id: 'ema:fast', data: [{date: '2026-03-03', value: 1}]},
                    {id: 'emax', data: [{date: '2026-01-01', value: 1}]},
                ],
            }),
        );

        expect(summaries.get('ema')).toMatchObject({firstDate: '2026-03-03'});
        expect(summaries.has('empty')).toBe(false);
    });
});
