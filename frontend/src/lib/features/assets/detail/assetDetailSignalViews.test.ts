// @vitest-environment node
/**
 * What the asset detail page derives from its signals, without the page: the configs the signals panel edits, the rows of
 * the axes, the main line's label and what a sync asks. Invented data; the translator returns the key it is given.
 */
import {describe, expect, it} from 'vitest';
import type {SignalConfig} from '$lib/features/signals';
import {DEFAULT_AXIS_SCALE, getSettingsForPair} from '$lib/stores/chartSettingsStore.svelte';
import {assetDetailAxisRows, assetDetailSyncAssets, mainLineInfo, panelSignalConfigs, primaryAxisKind} from './assetDetailSignalViews';

const comparison = (id: string, assetId: number): SignalConfig => ({id, signalType: 'asset-comparison', params: {assetId}}) as unknown as SignalConfig;

describe('the configs of the signals panel', () => {
    it('are copies: an edit of their params never reaches the saved config', () => {
        const saved = comparison('c1', 7);
        const [copy] = panelSignalConfigs([saved]);

        copy.params.assetId = 8;

        expect(saved.params.assetId).toBe(7);
    });
});

describe('the axes', () => {
    it('are percentages in the rolling return and in the % view, prices otherwise', () => {
        expect([primaryAxisKind('calendar-return', 'absolute'), primaryAxisKind('price', 'percentage'), primaryAxisKind('price', 'absolute')]).toEqual(['percentage', 'percentage', 'absolute']);
    });

    it('list the main axis with the currency, then each secondary axis with its saved scale or the default', () => {
        const settings = getSettingsForPair('asset-41', 'assets');
        const rows = assetDetailAxisRows({
            kind: 'absolute',
            settings: {axisScales: {...settings.axisScales, secondary: {rsi: {mode: 'custom', min: 0, max: 100}}}},
            secondaryAxes: [
                {key: 'rsi', label: 'RSI'},
                {key: 'macd', label: 'MACD'},
            ],
            currency: 'CHF',
            translate: (key, values) => `${key}${values ? JSON.stringify(values) : ''}`,
        });

        expect(rows.map((row) => row.key)).toEqual(['primary:absolute', 'rsi', 'macd']);
        expect(rows[0].label).toContain('CHF');
        expect(rows[0].settings).toBe(settings.axisScales.absolute);
        expect(rows[1].settings).toEqual({mode: 'custom', min: 0, max: 100});
        expect(rows[2].settings).toBe(DEFAULT_AXIS_SCALE);
    });
});

describe('the main line', () => {
    it('carries the asset’s icon and the crown, under the label given', () => {
        expect(mainLineInfo({icon_url: '/icon.png', asset_type: 'ETF'}, 'Rolling return')).toMatchObject({label: 'Rolling return', iconUrl: '/icon.png', assetType: 'ETF', isCrown: true});
        expect(mainLineInfo(null, '')).toMatchObject({label: '', iconUrl: undefined, isCrown: true});
    });
});

describe('what a sync of the page asks', () => {
    const assets = [
        {id: 41, display_name: 'Page asset'},
        {id: 7, display_name: 'Compared', asset_type: 'STOCK'},
    ];

    it('the asset with its provider first, then the compared assets it knows — never itself', () => {
        const asset = {display_name: 'Page asset', provider_code: 'yfinance'};
        const items = assetDetailSyncAssets(asset, 41, [comparison('c1', 7), comparison('c2', 41), comparison('c3', 99)], assets);

        expect(items.map((item) => [item.id, item.provider_code])).toEqual([
            [41, 'yfinance'],
            [7, 'unknown'],
        ]);
    });

    it('leaves out the asset itself when it has no provider', () => {
        expect(assetDetailSyncAssets({display_name: 'Typed by hand', provider_code: null}, 41, [comparison('c1', 7)], assets).map((item) => item.id)).toEqual([7]);
    });
});
