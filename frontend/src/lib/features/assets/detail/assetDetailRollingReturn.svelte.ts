/**
 * assetDetailRollingReturn.svelte.ts — the rolling return of the asset detail page: the second primary mode of its chart,
 * the window it is computed over, and the card's state.
 *
 * The mode and the window are saved with the asset's chart settings (Y-40). The views the server answered belong to the
 * chart load (`assetDetailChartLoad.svelte.ts`): this module reads them, holds the mode and the window, and calls the page
 * back when one of them changes, so that the page asks what the new mode or window draws. The FX page's twin is
 * `features/fx/detail/fxDetailRollingReturn.svelte.ts`.
 *
 * @module features/assets/detail/assetDetailRollingReturn
 */

import {DEFAULT_CALENDAR_RETURN_WINDOW, calendarReturnRangeDays, calendarReturnWindowDays, type CalendarReturnPresetKey, type CalendarReturnWindowSelection, type CalendarReturnWindowUnit} from '$lib/components/charts/calendarReturnWindow';
import type {ViewMode} from '$lib/components/charts/ChartToolbar.svelte';
import type {AssetChartPrimaryMode} from '$lib/features/assets/detail/AssetChartModeToggle.svelte';
import type {DetailRollingReturn} from '$lib/features/detail-chart/DetailChartSection.svelte';
import type {CalendarReturnView, CalendarReturnViewState} from '$lib/features/signals/calendarReturn';
import {customWindowSelection, presetWindowSelection} from '$lib/features/signals/pageSignalHelpers';
import {getClientSessionGeneration} from '$lib/stores/app/clientSession';
import {effectiveCalendarReturnWindow, primaryViewForDetailModes, type ChartSettings} from '$lib/stores/chartSettingsStore.svelte';

/** What the page holds and the rolling return reads: functions, so that each read sees the page as it is now. */
export interface AssetDetailRollingReturnDeps {
    assetId: () => number;
    settings: () => ChartSettings;
    /** The period on screen, resolved. */
    period: () => {start: string; end: string};
    /** Abs or % under prices: saved with the mode, as one view. */
    viewMode: () => ViewMode;
    /** The rolling return the chart load answered. */
    returnView: () => CalendarReturnView;
    /** Whether that answer was asked over the data on screen now. */
    snapshotIsCurrent: () => boolean;
    /** A compared asset has a rolling return of its own: the card is `partial` rather than empty. */
    hasFactualPeerData: () => boolean;
    /** Save a change of the asset's chart settings. */
    save: (patch: Partial<ChartSettings>) => void;
    /** Leave the measure mode of the panel of the mode the page is leaving. */
    stopMeasure: (leaving: AssetChartPrimaryMode) => void;
    /** The mode changed and is saved: the page loads what the new mode draws. */
    onModeChange: (mode: AssetChartPrimaryMode) => void;
    /** The window changed while the rolling return is on screen: the page asks it again. */
    onWindowChange: () => void;
}

export function createAssetDetailRollingReturn(deps: AssetDetailRollingReturnDeps) {
    let primaryMode = $state<AssetChartPrimaryMode>('price');
    let customAmount = $state(DEFAULT_CALENDAR_RETURN_WINDOW.customAmount);
    let customUnit: CalendarReturnWindowUnit = $state(DEFAULT_CALENDAR_RETURN_WINDOW.customUnit);
    let customEditing = $state(false);
    let windowHydratedScope: string | null = null;
    let rangeDays = $derived(calendarReturnRangeDays(deps.period().start, deps.period().end));
    /**
     * Y-40: the rolling-return window in force, the one the asset's card shows too: the window chosen for this asset, else
     * the largest preset that fits the period on screen. Derived, so a change of period reads the new window at once.
     */
    let windowSelection: CalendarReturnWindowSelection = $derived(effectiveCalendarReturnWindow(deps.settings(), rangeDays));
    let windowDays = $derived(calendarReturnWindowDays(windowSelection) ?? 30);
    let chartState = $derived.by((): CalendarReturnViewState => {
        if (primaryMode === 'calendar-return' && !deps.snapshotIsCurrent()) return 'loading';
        if (deps.returnView().state === 'loading') return 'loading';
        if (deps.hasFactualPeerData() && ['idle', 'unavailable', 'error'].includes(deps.returnView().state)) return 'partial';
        return deps.returnView().state;
    });

    function setPrimaryMode(mode: AssetChartPrimaryMode) {
        if (mode === primaryMode) return;
        deps.stopMeasure(primaryMode);
        primaryMode = mode;
        persistPrimaryView();
        if (mode !== 'calendar-return') customEditing = false;
        deps.onModeChange(mode);
    }

    /**
     * Y-40 (V-2 a): the view the detail shows — its mode, and Abs or % under prices — is this asset's view: its card and its
     * next visit open in it. Saved like the page's other settings, with its configs as they are: a save rebuilt from the
     * stored override (`setItemPrimaryView`) would drop the comparison data the page wrote into them, and an Abs/% switch
     * would lose the comparison lines.
     */
    function persistPrimaryView(): void {
        const view = primaryViewForDetailModes(primaryMode, deps.viewMode());
        if (deps.settings().primaryView === view) return;
        deps.save({primaryView: view});
    }

    function persistCalendarWindow(selection: CalendarReturnWindowSelection): void {
        deps.save({
            calendarReturnWindow: {...selection},
            // Y-40: a window picked here is chosen, no longer the automatic one — also when it equals the window saved before.
            calendarReturnWindowAuto: false,
        });
    }

    function setCalendarPreset(preset: CalendarReturnPresetKey) {
        const selection = presetWindowSelection(windowSelection, preset);
        if (!selection) return;
        customEditing = false;
        persistCalendarWindow(selection);
        if (primaryMode === 'calendar-return') deps.onWindowChange();
    }

    function setCalendarCustom(amount: number, unit: CalendarReturnWindowUnit): void {
        const next = customWindowSelection(windowSelection, amount, unit);
        if (!next) return;
        persistCalendarWindow(next.selection);
        if (next.changed && primaryMode === 'calendar-return') deps.onWindowChange();
    }

    const rollingReturn = {
        get primaryMode() {
            return primaryMode;
        },
        get returnView() {
            return deps.returnView();
        },
        get windowSelection() {
            return windowSelection;
        },
        get windowDays() {
            return windowDays;
        },
        /** The days of the period on screen. */
        get rangeDays() {
            return rangeDays;
        },
        get chartState() {
            return chartState;
        },
        get customAmount() {
            return customAmount;
        },
        set customAmount(value: number) {
            customAmount = value;
        },
        get customUnit() {
            return customUnit;
        },
        set customUnit(value: CalendarReturnWindowUnit) {
            customUnit = value;
        },
        get customEditing() {
            return customEditing;
        },
        set customEditing(value: boolean) {
            customEditing = value;
        },
        /** The page opens an asset in the mode chosen for it (Y-40, V-1 a): nothing is saved, nothing is loaded. */
        openIn(mode: AssetChartPrimaryMode): void {
            primaryMode = mode;
        },
        /** The window fields take the asset's saved window once per asset and session. */
        hydrateCalendarWindow(): void {
            const scope = `${getClientSessionGeneration()}:${deps.assetId()}`;
            if (windowHydratedScope === scope) return;
            customAmount = deps.settings().calendarReturnWindow.customAmount;
            customUnit = deps.settings().calendarReturnWindow.customUnit;
            windowHydratedScope = scope;
        },
        persistPrimaryView,
        setPrimaryMode,
        setCalendarPreset,
        setCalendarCustom,
    };
    return rollingReturn satisfies DetailRollingReturn;
}
