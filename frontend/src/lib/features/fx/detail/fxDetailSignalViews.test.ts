/**
 * What the FX pair page derives from its saved signals: the pairs and assets a sync asks, the event markers of the
 * compared assets and each signal's summary. Invented data.
 */
import {describe, expect, it, vi} from 'vitest';
import type {RenderedSignal, SignalConfig, SignalDefinition} from '$lib/features/signals';
import {fxDetailEventMarkers, fxDetailSignalSummaries, fxDetailSyncAssets, fxDetailSyncPairs} from './fxDetailSignalViews';

// A flag per code: the real table is loaded from the server, and unloaded it answers the same flag for every currency.
vi.mock('$lib/stores/reference/currencyStore', async (original) => ({
    ...(await original<typeof import('$lib/stores/reference/currencyStore')>()),
    getCurrencyInfo: (code: string) => ({code, flag_emoji: `flag-${code}`}),
}));

const config = (id: string, signalType: string, params: Record<string, unknown> = {}) => ({id, signalType, params}) as unknown as SignalConfig;
const line = (id: string, label: string, color: string, dates: string[]) => ({id, label, color, data: dates.map((date) => ({date, value: 1}))}) as unknown as RenderedSignal;
const ASSETS = [{id: 7, display_name: 'Alpha Fund', icon_url: null, asset_type: 'ETF'}];

describe('fxDetailSyncPairs', () => {
    it('asks the page’s own pair first, then each compared pair once', () => {
        const signals = [config('a', 'fx-pair', {pairSlug: 'GBP-USD'}), config('b', 'fx-pair', {pairSlug: 'EUR-USD'}), config('c', 'fx-pair', {pairSlug: 'GBP-USD'}), config('d', 'fx-pair', {}), config('e', 'ema', {pairSlug: 'CHF-USD'})];

        expect(fxDetailSyncPairs('EUR-USD', signals)).toEqual(['EUR-USD', 'GBP-USD']);
    });
});

describe('fxDetailSyncAssets', () => {
    it('asks each compared asset the page knows, once', () => {
        const signals = [config('a', 'asset-comparison', {assetId: 7}), config('b', 'asset-comparison', {assetId: '7'}), config('c', 'asset-comparison', {assetId: 99}), config('d', 'fx-pair', {assetId: 7})];

        expect(fxDetailSyncAssets(signals, ASSETS)).toEqual([{id: 7, display_name: 'Alpha Fund', icon_url: undefined, asset_type: 'ETF', provider_code: 'unknown'}]);
    });
});

describe('fxDetailEventMarkers', () => {
    it('marks each event with its asset’s name and the colour of the line of that name', () => {
        const events = new Map([[7, [{date: '2030-01-02', type: 'DIVIDEND', value: {amount: '1.5', code: 'EUR'}, notes: 'first'}]]]);

        expect(fxDetailEventMarkers(events, ASSETS, [line('a', 'Alpha Fund', '#111', [])], () => 'unused')).toEqual([{date: '2030-01-02', type: 'DIVIDEND', value: 1.5, currency: 'EUR', currencyFlag: 'flag-EUR', notes: 'first', assetLabel: 'Alpha Fund', signalColor: '#111'}]);
    });

    it('names an asset the page does not know through the caller, and fills what an event leaves out', () => {
        const events = new Map([[99, [{date: '2030-01-03'}]]]);

        expect(fxDetailEventMarkers(events, ASSETS, [], (id) => `unknown ${id}`)).toEqual([{date: '2030-01-03', type: 'OTHER', value: undefined, currency: '', currencyFlag: undefined, notes: undefined, assetLabel: 'unknown 99', signalColor: undefined}]);
    });

    it('says of a converted event what it was before and the rate used, as the asset page does', () => {
        const events = new Map([[7, [{date: '2030-01-02', type: 'DIVIDEND', value: {amount: '1.5', code: 'EUR'}, original_value: {amount: '1.8', code: 'USD'}, fx_info: {fx_rate_date: '2030-01-01', fx_days_back: 1}}]]]);

        expect(fxDetailEventMarkers(events, ASSETS, [], () => 'unused')).toEqual([
            {date: '2030-01-02', type: 'DIVIDEND', value: 1.5, currency: 'EUR', currencyFlag: 'flag-EUR', originalValue: 1.8, originalCurrency: 'USD', originalCurrencyFlag: 'flag-USD', fxRateDate: '2030-01-01', fxDaysBack: 1, assetLabel: 'Alpha Fund'},
        ]);
    });
});

describe('fxDetailEventMarkers — what the event tooltip reads (L10)', () => {
    it('gives each marker the emoji of its type, and the quote base of its asset when the page knows it', () => {
        const events = new Map([
            [7, [{date: '2030-01-02', type: 'DIVIDEND', value: {amount: '1.5', code: 'EUR'}}]],
            [8, [{date: '2030-01-02', type: 'SPLIT', value: {amount: '2', code: 'EUR'}}]],
        ]);
        const assets = [
            {id: 7, display_name: 'Alpha Bond', quote_base_quantity: 100},
            {id: 8, display_name: 'Beta Fund'},
        ];
        const markers = fxDetailEventMarkers(
            events,
            assets,
            [],
            () => 'unused',
            (type) => `<${type}>`,
        );
        expect(markers.map((marker) => [marker.type, marker.emoji, marker.quoteBase])).toEqual([
            ['DIVIDEND', '<DIVIDEND>', 100],
            ['SPLIT', '<SPLIT>', undefined],
        ]);
    });
});

describe('fxDetailSignalSummaries', () => {
    const definitions = new Map([['ema', {type: 'ema', source: 'backend'} as unknown as SignalDefinition]]);
    const base = {definitionsByType: definitions, instanceResults: [], backendSignals: [], comparisonEvents: new Map<number, any[]>(), pairPoints: () => []};

    it('summarises a backend signal from the lines drawn for it, its own and its bands', () => {
        const backendSignals = [line('a', 'EMA', '#111', ['2030-01-03']), line('a:upper', 'EMA', '#111', ['2030-01-02']), line('ab', 'other', '#222', ['2029-01-01'])];

        const summary = fxDetailSignalSummaries({...base, signals: [config('a', 'ema')], backendSignals}).get('a');

        expect(summary?.firstDate).toBe('2030-01-02');
    });

    it('counts a compared asset’s points and its events by type', () => {
        const signals = [config('b', 'asset-comparison', {assetId: 7, _resolvedData: [{date: '2030-01-02', value: 1}]})];
        const comparisonEvents = new Map([[7, [{type: 'DIVIDEND'}, {type: 'DIVIDEND'}, {}]]]);

        expect(fxDetailSignalSummaries({...base, signals, comparisonEvents}).get('b')).toEqual({pointCount: 1, eventCounts: {DIVIDEND: 2, OTHER: 1}, firstDate: '2030-01-02'});
    });

    it('counts a compared pair’s rates, and says none when they cannot be read', () => {
        const signals = [config('c', 'fx-pair', {pairSlug: 'GBP-USD'}), config('d', 'fx-pair', {pairSlug: 'XXX-USD'})];
        const pairPoints = (slug: string) => {
            if (slug === 'XXX-USD') throw new Error('unknown pair');
            return [{date: '2030-01-02'}, {date: '2030-01-03'}];
        };

        const summaries = fxDetailSignalSummaries({...base, signals, pairPoints});

        expect(summaries.get('c')).toEqual({pointCount: 2, eventCounts: {}, firstDate: '2030-01-02'});
        expect(summaries.get('d')).toEqual({pointCount: 0, eventCounts: {}, firstDate: null});
    });

    it('leaves out a comparison with no target, and a local signal', () => {
        const signals = [config('e', 'asset-comparison', {}), config('f', 'fx-pair', {}), config('g', 'sma')];

        expect(fxDetailSignalSummaries({...base, signals}).size).toBe(0);
    });
});
