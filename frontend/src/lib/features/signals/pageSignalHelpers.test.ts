import {beforeEach, describe, expect, it, vi} from 'vitest';
import {DEFAULT_CALENDAR_RETURN_WINDOW, type CalendarReturnWindowSelection} from '$lib/components/charts/calendarReturnWindow';
import type {LineDataPoint} from '$lib/components/charts/LineChart.svelte';
import {backendSignalSchemas} from './backendTypes';
import type {SignalConfig, SignalDefinition} from './ChartSignal';
import {renderBackendResults} from './chartSignalRendering';
import {customWindowSelection, presetWindowSelection, previewBackendSignals, problemTranslator} from './pageSignalHelpers';
import {buildBackendSignalRequestPlan} from './requestBuilder';
import {mapSignalInstanceResults} from './resultMapper';

const {preview} = vi.hoisted(() => ({preview: vi.fn()}));

vi.mock('$lib/api', async (importOriginal) => ({...(await importOriginal<typeof import('$lib/api')>()), zodiosApi: {compute_signal_preview_api_v1_signals_preview_post: preview}}));

const preset = (key: CalendarReturnWindowSelection['preset']): CalendarReturnWindowSelection => ({...DEFAULT_CALENDAR_RETURN_WINDOW, kind: 'preset', preset: key});

describe('problemTranslator', () => {
    it('passes values only when there are some', () => {
        const translate = vi.fn((key: string) => key);
        const translator = problemTranslator(translate);
        translator('a.plain');
        translator('a.with.values', {count: 3});
        expect(translate.mock.calls).toEqual([['a.plain'], ['a.with.values', {values: {count: 3}}]]);
    });
});

describe('presetWindowSelection', () => {
    it('is null for the preset already on', () => {
        expect(presetWindowSelection(preset('1m'), '1m')).toBeNull();
    });

    it('is null for an unknown preset', () => {
        expect(presetWindowSelection(preset('1m'), 'nope' as CalendarReturnWindowSelection['preset'])).toBeNull();
    });

    it('keeps the custom fields and turns the window into the picked preset', () => {
        const custom: CalendarReturnWindowSelection = {...preset('1m'), kind: 'custom', customAmount: 45};
        expect(presetWindowSelection(custom, '1m')).toEqual({...custom, kind: 'preset', preset: '1m'});
    });
});

describe('customWindowSelection', () => {
    it('is null for a length that is not usable', () => {
        expect(customWindowSelection(preset('1m'), 0, 'weeks')).toBeNull();
    });

    it('says the window changed when it was a preset', () => {
        expect(customWindowSelection(preset('1m'), 10, 'weeks')).toEqual({selection: {...preset('1m'), kind: 'custom', customAmount: 10, customUnit: 'weeks'}, changed: true});
    });

    it('says nothing changed when the same custom length is typed again', () => {
        const custom: CalendarReturnWindowSelection = {...preset('1m'), kind: 'custom', customAmount: 10, customUnit: 'weeks'};
        expect(customWindowSelection(custom, 10, 'weeks')?.changed).toBe(false);
    });
});

/** The settings window's preview of the backend signals, over the curve the window draws (no real asset or pair). */
describe('previewBackendSignals', () => {
    const style = {color: '#3b82f6', lineWidth: 2, lineType: 'solid' as const, markerStart: null, markerEnd: null};
    const sma: SignalConfig = {id: 'sma-preview', signalType: 'sma', params: {period: 3, _private: 'kept here'}, style};
    const linear: SignalConfig = {id: 'lin-preview', signalType: 'linear', params: {annualRate: 2, offset: 0}, style};
    const definition: SignalDefinition = {
        type: 'sma',
        displayName: 'SMA',
        icon: 'activity',
        category: 'indicator',
        paramDescriptors: [],
        source: 'backend',
        backendSignalCode: 'SMA',
        visualComponents: [{key: 'sma', labelKey: 'signals.sma', kind: 'line', aggregationProfile: 'last_with_range', style: {colorRole: 'primary', lineWidthDelta: 0, opacity: 1, fillOpacity: 0.2}, fullyPartitioned: false}],
    };
    const definitions = [definition];
    const definitionsByType = new Map([[definition.type, definition]]);
    // More than a date and a value per point: only those two are sent.
    const points: LineDataPoint[] = [
        {date: '2030-01-02', value: 100, staleDays: 0},
        {date: '2030-01-03', value: 104, staleDays: 1},
        {date: '2030-01-04', value: 108},
    ];
    const signals = [
        backendSignalSchemas.result.parse({
            instance_id: 'sma-preview',
            signal_code: 'SMA',
            status: 'ok',
            series: [
                {
                    key: 'sma',
                    label_key: 'signals.sma',
                    semantic_id: 'test.sma',
                    semantic_description: 'Canonical test output for sma.',
                    unit: 'price',
                    axis: {key: 'price', role: 'price'},
                    view_transform: 'base_percentage',
                    kind: 'line',
                    points: points.map((point, index) => ({date: point.date, value: 101 + index})),
                },
            ],
        }),
    ];
    const translate = (key: string) => `translated ${key}`;
    const input = (over: Partial<Parameters<typeof previewBackendSignals>[0]> = {}): Parameters<typeof previewBackendSignals>[0] => ({domain: 'asset', configs: [linear, sma], definitions, definitionsByType, points, viewMode: 'absolute', translate, ...over});

    beforeEach(() => {
        preview.mockReset();
        preview.mockResolvedValue({signals});
    });

    it.each([
        {label: 'no signal the backend computes', over: {configs: [linear]}},
        {label: 'no signal at all', over: {configs: []}},
        {label: 'no definition of the saved signal', over: {definitions: []}},
        {label: 'no points', over: {points: []}},
    ])('draws nothing and asks nothing with $label', async ({over}) => {
        await expect(previewBackendSignals(input(over))).resolves.toEqual([]);
        expect(preview).not.toHaveBeenCalled();
    });

    it.each(['asset', 'fx'] as const)('posts the curve and the backend signals, in the %s domain', async (domain) => {
        await previewBackendSignals(input({domain}));

        expect(preview.mock.calls).toEqual([
            [
                {
                    domain,
                    points: [
                        {date: '2030-01-02', value: 100},
                        {date: '2030-01-03', value: 104},
                        {date: '2030-01-04', value: 108},
                    ],
                    signals: [{instance_id: 'sma-preview', signal_code: 'SMA', params: {period: 3}}],
                },
            ],
        ]);
    });

    it.each(['absolute', 'percentage'] as const)('draws the answer as the saved results are drawn, in the %s view', async (viewMode) => {
        const configs = [linear, sma];
        const expected = renderBackendResults(configs, mapSignalInstanceResults(configs, buildBackendSignalRequestPlan(configs, definitions), signals), definitionsByType, points, viewMode, translate);

        const rendered = await previewBackendSignals(input({configs, viewMode}));

        expect(rendered).toEqual(expected);
        expect(rendered.map((signal) => signal.label)).toEqual(['translated signals.sma']);
        expect(rendered[0].data.map((point) => Number(point.value.toFixed(9)))).toEqual(viewMode === 'absolute' ? [101, 102, 103] : [1, 2, 3]);
    });

    it('draws nothing from an answer that carries no signals', async () => {
        preview.mockResolvedValue({});

        await expect(previewBackendSignals(input())).resolves.toEqual([]);
        expect(preview).toHaveBeenCalledTimes(1);
    });

    it('lets a refusal of the server reach the caller', async () => {
        const failure = new Error('synthetic preview failure');
        preview.mockRejectedValue(failure);

        await expect(previewBackendSignals(input())).rejects.toBe(failure);
    });
});
