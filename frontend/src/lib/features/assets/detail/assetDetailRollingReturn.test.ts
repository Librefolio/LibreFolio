// @vitest-environment jsdom
/**
 * The rolling return of the asset detail page, without the page: the mode it saves and the loads it asks the page for,
 * the window and when a change of it is asked again, the card's state, and the window fields. Invented data.
 */
import {describe, expect, it, vi} from 'vitest';
import {DEFAULT_CALENDAR_RETURN_WINDOW} from '$lib/components/charts/calendarReturnWindow';
import type {ViewMode} from '$lib/components/charts/ChartToolbar.svelte';
import {emptyCalendarReturnView, type CalendarReturnView} from '$lib/features/signals/calendarReturn';
import {getSettingsForPair, type ChartSettings} from '$lib/stores/chartSettingsStore.svelte';
import {createAssetDetailRollingReturn} from './assetDetailRollingReturn.svelte';

function mount(over: {settings?: ChartSettings; viewMode?: ViewMode; returnView?: CalendarReturnView; snapshotIsCurrent?: boolean; hasFactualPeerData?: boolean} = {}) {
    const page = {settings: over.settings ?? getSettingsForPair('asset-41', 'assets'), assetId: 41, ...over};
    const save = vi.fn((patch: Partial<ChartSettings>) => {
        page.settings = {...page.settings, ...patch};
    });
    const calls = {save, stopMeasure: vi.fn(), onModeChange: vi.fn(), onWindowChange: vi.fn()};
    const rollingReturn = createAssetDetailRollingReturn({
        assetId: () => page.assetId,
        settings: () => page.settings,
        period: () => ({start: '2030-01-01', end: '2030-12-31'}),
        viewMode: () => over.viewMode ?? 'absolute',
        returnView: () => over.returnView ?? emptyCalendarReturnView(),
        snapshotIsCurrent: () => over.snapshotIsCurrent ?? true,
        hasFactualPeerData: () => over.hasFactualPeerData ?? false,
        ...calls,
    });
    return {rollingReturn, page, ...calls};
}

describe('the mode of the chart', () => {
    it('stops the measure of the mode it leaves, saves the view and asks the page to load what the new mode draws', () => {
        const {rollingReturn, save, stopMeasure, onModeChange} = mount();

        rollingReturn.setPrimaryMode('calendar-return');

        expect(rollingReturn.primaryMode).toBe('calendar-return');
        expect(stopMeasure).toHaveBeenCalledWith('price');
        expect(save).toHaveBeenCalledWith({primaryView: 'calendar-return'});
        expect(onModeChange).toHaveBeenCalledWith('calendar-return');
    });

    it('does nothing for the mode already on screen', () => {
        const {rollingReturn, save, stopMeasure, onModeChange} = mount();

        rollingReturn.setPrimaryMode('price');

        expect([save, stopMeasure, onModeChange].map((call) => call.mock.calls.length)).toEqual([0, 0, 0]);
    });

    it('closes the custom window field when it goes back to prices, and saves the price view with Abs or %', () => {
        const {rollingReturn, save, stopMeasure} = mount({viewMode: 'percentage'});
        rollingReturn.setPrimaryMode('calendar-return');
        rollingReturn.customEditing = true;

        rollingReturn.setPrimaryMode('price');

        expect(rollingReturn.customEditing).toBe(false);
        expect(stopMeasure).toHaveBeenLastCalledWith('calendar-return');
        expect(save).toHaveBeenLastCalledWith({primaryView: 'percentage'});
    });

    it('opens an asset in its mode without saving or loading', () => {
        const {rollingReturn, save, onModeChange} = mount();

        rollingReturn.openIn('calendar-return');

        expect(rollingReturn.primaryMode).toBe('calendar-return');
        expect(save).not.toHaveBeenCalled();
        expect(onModeChange).not.toHaveBeenCalled();
    });
});

describe('the window', () => {
    it('saves a preset as chosen, and asks the return again only while it is on screen', () => {
        const {rollingReturn, save, onWindowChange} = mount();

        rollingReturn.setCalendarPreset('1w');
        expect(save).toHaveBeenLastCalledWith(expect.objectContaining({calendarReturnWindowAuto: false}));
        expect(onWindowChange).not.toHaveBeenCalled();

        rollingReturn.openIn('calendar-return');
        rollingReturn.setCalendarPreset('1m');
        expect(onWindowChange).toHaveBeenCalledTimes(1);
    });

    it('takes the saved window fields once per asset and session', () => {
        const settings = {...getSettingsForPair('asset-41', 'assets'), calendarReturnWindow: {...DEFAULT_CALENDAR_RETURN_WINDOW, customAmount: 7, customUnit: 'weeks' as const}};
        const {rollingReturn} = mount({settings});

        rollingReturn.hydrateCalendarWindow();
        expect([rollingReturn.customAmount, rollingReturn.customUnit]).toEqual([7, 'weeks']);

        rollingReturn.customAmount = 3;
        rollingReturn.hydrateCalendarWindow();
        expect(rollingReturn.customAmount).toBe(3);
    });
});

describe('the state of the card', () => {
    it('is loading while the answer on screen was asked over other data', () => {
        const {rollingReturn} = mount({returnView: {...emptyCalendarReturnView(), state: 'ready'}, snapshotIsCurrent: false});
        rollingReturn.openIn('calendar-return');

        expect(rollingReturn.chartState).toBe('loading');
    });

    it('is partial when the asset has no return of its own and a compared asset has one', () => {
        expect(mount({returnView: emptyCalendarReturnView('unavailable'), hasFactualPeerData: true}).rollingReturn.chartState).toBe('partial');
        expect(mount({returnView: emptyCalendarReturnView('unavailable')}).rollingReturn.chartState).toBe('unavailable');
    });
});
