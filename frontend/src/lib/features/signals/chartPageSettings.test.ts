// @vitest-environment jsdom
/**
 * The settings handlers the Asset and FX detail pages share: each one writes the chart's own key, `asset-<id>` for an
 * asset and the canonical slug for an FX pair, keeps the page's signals, and touches no other chart. Invented data.
 */
import {describe, expect, it, vi} from 'vitest';
import {getGlobalLineShape, getSettingsForPair, type ChartSettings} from '$lib/stores/chartSettingsStore.svelte';
import type {LineShape} from '$lib/components/charts/lineShape';
import type {SignalConfig} from './ChartSignal';
import {createChartPageSettings, trackWhenAsked} from './chartPageSettings';

const SIGNAL: SignalConfig = {id: 'sig-1', signalType: 'linear', params: {slope: 2}, style: {color: '#3b82f6', lineWidth: 2, lineType: 'solid', markerStart: null, markerEnd: null}};

/** A page's view of one chart, as the detail pages hold it: settings and signals read from the store at each call. */
function page(key: string, scope: 'assets' | 'fx') {
    const settings = () => getSettingsForPair(key, scope);
    return createChartPageSettings({key: () => key, settings, signals: () => [...settings().signals]});
}

const CASES = [
    {chart: 'an asset', key: 'asset-41', scope: 'assets', other: 'asset-42'},
    {chart: 'an FX pair', key: 'CHF-NOK', scope: 'fx', other: 'NOK-SEK'},
] as const;

describe.each(CASES)('the shared handlers on $chart', ({key, scope, other}) => {
    it('write the aesthetics to the chart’s own key and keep its signals', () => {
        const handlers = page(key, scope);
        handlers.saveSignals([SIGNAL]);
        const untouched: ChartSettings = getSettingsForPair(other, scope);

        handlers.setAesthetics({colorByBaseline: false, areaFill: false, gridLines: false, staleGradient: false});

        const saved = getSettingsForPair(key, scope);
        expect(saved).toMatchObject({colorByBaseline: false, areaFill: false, gridLines: false, staleGradient: false});
        expect(saved.signals).toEqual([SIGNAL]);
        expect(getSettingsForPair(other, scope)).toEqual(untouched);
    });

    it('keep a line shape of the chart’s own, and drop it when it is the global one', () => {
        const handlers = page(key, scope);
        const global = getGlobalLineShape();
        const own: LineShape = global === 'steps' ? 'segments' : 'steps';

        handlers.setLineShape(own);
        expect(getSettingsForPair(key, scope).lineShape).toBe(own);

        handlers.setLineShape(global);
        expect(getSettingsForPair(key, scope).lineShape).toBeUndefined();
        expect(getSettingsForPair(other, scope).lineShape).toBeUndefined();
    });

    it('write each axis scale where its key says, normalised', () => {
        const handlers = page(key, scope);

        handlers.setAxisScale('primary:absolute', {mode: 'custom', min: 1, max: 9});
        handlers.setAxisScale('primary:percentage', {mode: 'auto'});
        handlers.setAxisScale('signal:rsi', {mode: 'include0'});

        const {axisScales} = getSettingsForPair(key, scope);
        expect(axisScales.absolute).toMatchObject({mode: 'custom', min: 1, max: 9});
        expect(axisScales.percentage).toMatchObject({mode: 'auto'});
        expect(axisScales.secondary['signal:rsi']).toMatchObject({mode: 'include0'});
        expect(getSettingsForPair(other, scope).axisScales.secondary['signal:rsi']).toBeUndefined();
    });

    it('save a new list of signals as a copy the caller can no longer change', () => {
        const handlers = page(key, scope);
        const next: SignalConfig[] = [{...SIGNAL, params: {slope: 3}}];

        handlers.saveSignals(next);
        next[0].params.slope = 99;

        expect(getSettingsForPair(key, scope).signals[0].params).toEqual({slope: 3});
    });
});

describe('trackWhenAsked', () => {
    it('opens a busy token only for a load that asked the server', async () => {
        const track = vi.fn((_label: string, work: () => Promise<void>) => work());

        await trackWhenAsked('detail-period', Promise.resolve(), () => false, track);
        expect(track).not.toHaveBeenCalled();

        await trackWhenAsked('detail-period', Promise.resolve(), () => true, track);
        expect(track).toHaveBeenCalledTimes(1);
        expect(track.mock.calls[0][0]).toBe('detail-period');
    });

    it('reads whether the load asked only after the load has started', async () => {
        let asked = false;
        const track = vi.fn((_label: string, work: () => Promise<void>) => work());
        const start = () => {
            asked = true;
            return Promise.resolve();
        };

        await trackWhenAsked('detail-signals', start(), () => asked, track);

        expect(track).toHaveBeenCalledTimes(1);
    });
});
