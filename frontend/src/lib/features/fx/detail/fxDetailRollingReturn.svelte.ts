/**
 * fxDetailRollingReturn.svelte.ts — the rolling return of the FX pair page (X5-F1): the second primary mode of its chart.
 *
 * Saved with the pair's chart settings (`primaryView: 'calendar-return'`), asked of `POST /fx/currencies/convert` only when
 * the page is in it. Prices stay in the FX store, so going back to them asks nothing. The page draws; this module holds the
 * mode, the views the server answered and the window of the return.
 *
 * @module features/fx/detail/fxDetailRollingReturn
 */

import {zodiosApi} from '$lib/api';
import {logLocalError} from '$lib/api/apiErrorConsole';
import {DEFAULT_CALENDAR_RETURN_WINDOW, calendarReturnRangeDays, calendarReturnWindowDays, type CalendarReturnPresetKey, type CalendarReturnWindowSelection, type CalendarReturnWindowUnit} from '$lib/components/charts/calendarReturnWindow';
import type {AssetChartPrimaryMode} from '$lib/features/assets/detail/AssetChartModeToggle.svelte';
import type {SignalConfig} from '$lib/features/signals';
import {emptyCalendarReturnView, extractCalendarReturnViewsByAsset, type CalendarReturnView} from '$lib/features/signals/calendarReturn';
import {comparisonAssetIds} from '$lib/features/signals/chartPageSignals';
import {buildAssetComparisonQuery} from '$lib/features/signals/crossTypeCalendar';
import {buildFxDetailCalendarQuery, fxDetailCalendarViews} from '$lib/features/signals/fxDetailCalendar';
import {customWindowSelection, presetWindowSelection} from '$lib/features/signals/pageSignalHelpers';
import {getClientSessionGeneration, isClientSessionCurrent} from '$lib/stores/app/clientSession';
import {effectiveCalendarReturnWindow, getSettingsForPair, setPairSettings, type ChartPrimaryView, type ChartSettings} from '$lib/stores/chartSettingsStore.svelte';
import {fxAssetViewStates, fxPairTargets, fxPairViewStates} from './fxDetailCalendarStates';

/** What the page holds and the rolling return reads: getters, so that each read sees the page as it is now. */
export interface FxDetailRollingReturnDeps {
    /** The pair on the page and the direction it is shown in. */
    pair: () => {canonicalSlug: string; urlBase: string; urlQuote: string};
    settings: () => ChartSettings;
    signals: () => SignalConfig[];
    period: () => {start: string; end: string};
    /** Whether the page is still on screen. */
    mounted: () => boolean;
    /** Run a load under the page's busy token. */
    track: (label: string, load: () => Promise<void>) => Promise<void>;
    /** Leave the measure mode, which belongs to the panel of the mode the page is leaving. */
    stopMeasure: () => void;
}

export function createFxDetailRollingReturn(deps: FxDetailRollingReturnDeps) {
    let primaryMode: AssetChartPrimaryMode = $state('price');
    let returnView: CalendarReturnView = $state(emptyCalendarReturnView());
    let targetViews: Map<string, CalendarReturnView> = $state(new Map());
    // FB-11: the rolling return of the assets its `asset-comparison` signals compare, by asset id
    let assetViews: Map<number, CalendarReturnView> = $state(new Map());
    let customAmount = $state(DEFAULT_CALENDAR_RETURN_WINDOW.customAmount);
    let customUnit: CalendarReturnWindowUnit = $state(DEFAULT_CALENDAR_RETURN_WINDOW.customUnit);
    let customEditing = $state(false);
    let requestGeneration = 0;
    let windowHydratedFor: string | null = null;
    /** The price view the pair had before the rolling return (what the list card shows again when the user comes back to prices). */
    let priceViewBeforeCalendar: ChartPrimaryView = 'absolute';

    let rangeDays = $derived(calendarReturnRangeDays(deps.period().start, deps.period().end));
    let windowSelection: CalendarReturnWindowSelection = $derived(effectiveCalendarReturnWindow(deps.settings(), rangeDays));
    let windowDays = $derived(calendarReturnWindowDays(windowSelection) ?? 30);
    /** The state of the rolling return as the page shows it: before the first answer it is loading, not idle. */
    let chartState = $derived(returnView.state === 'idle' ? 'loading' : returnView.state);
    let assetComparisonState = $derived(fxAssetViewStates(assetViews));
    let comparisonState = $derived(fxPairViewStates(fxPairTargets(deps.signals()), targetViews, deps.pair().canonicalSlug));

    function clearViews(): void {
        returnView = emptyCalendarReturnView();
        targetViews = new Map();
        assetViews = new Map();
    }

    /**
     * Ask the rolling return of the pair, and of the pairs its `fx-pair` signals compare, over the period on screen
     * (`buildFxDetailCalendarQuery`: the daily return, one signal each); the view is `loading` (a spinner) until the answer lands. A request the page has moved past is dropped. Never throws: a failure is the `error` state of the view.
     */
    async function loadCalendarReturn(requestedSignalConfigs: SignalConfig[] = deps.signals()): Promise<void> {
        if (!deps.mounted() || primaryMode !== 'calendar-return') return;
        const {canonicalSlug: slug, urlBase: base, urlQuote: quote} = deps.pair();
        const sessionGeneration = getClientSessionGeneration();
        const requestVersion = ++requestGeneration;
        const current = () => deps.mounted() && primaryMode === 'calendar-return' && requestVersion === requestGeneration && isClientSessionCurrent(sessionGeneration) && deps.pair().canonicalSlug === slug && deps.pair().urlBase === base && deps.pair().urlQuote === quote;
        const {start, end} = deps.period();
        const entries = buildFxDetailCalendarQuery({ownSlug: slug, base, quote, start, end, windowDays, pairTargets: fxPairTargets(requestedSignalConfigs)});
        returnView = {...returnView, state: 'loading'};
        try {
            const response = await zodiosApi.convert_currency_bulk_api_v1_fx_currencies_convert_post(entries.map((entry) => entry.request));
            if (!current()) return;
            const views = fxDetailCalendarViews(response, entries);
            returnView = views.own;
            targetViews = views.targets;
        } catch (error) {
            if (!current()) return;
            logLocalError('Failed to load the FX rolling return:', error);
            returnView = emptyCalendarReturnView('error');
            targetViews = new Map();
        }
        await loadCalendarAssetComparisons(requestedSignalConfigs, current);
    }

    /**
     * FB-11: the rolling return of the assets the `asset-comparison` signals compare, each asked of `POST /assets/prices/query`
     * (no prices, no events, the asset's own currency). A failure marks each asset `error`; it never touches the pair's own view.
     */
    async function loadCalendarAssetComparisons(requestedSignalConfigs: SignalConfig[], current: () => boolean): Promise<void> {
        const assetIds = comparisonAssetIds(requestedSignalConfigs);
        if (assetIds.length === 0) {
            assetViews = new Map();
            return;
        }
        try {
            const {start, end} = deps.period();
            const response = await zodiosApi.query_prices_bulk_api_v1_assets_prices_query_post(buildAssetComparisonQuery({start, end, windowDays, assetIds}));
            if (!current()) return;
            assetViews = extractCalendarReturnViewsByAsset((response as {items?: unknown}).items, assetIds);
        } catch (error) {
            if (!current()) return;
            logLocalError('Failed to load the rolling return of the compared assets:', error);
            assetViews = new Map(assetIds.map((assetId) => [assetId, emptyCalendarReturnView('error')]));
        }
    }

    /** The rolling return under the page's busy token: it always asks the server. */
    function trackCalendarLoad(label: string, requestedSignalConfigs: SignalConfig[] = deps.signals()): Promise<void> {
        return deps.track(label, () => loadCalendarReturn(requestedSignalConfigs));
    }

    /** The mode the pair opens in: the rolling return when its saved view is that one (from the list card too), else prices. */
    function openingMode(): AssetChartPrimaryMode {
        const view = getSettingsForPair(deps.pair().canonicalSlug, 'fx').primaryView;
        if (view !== 'calendar-return') priceViewBeforeCalendar = view;
        return view === 'calendar-return' ? 'calendar-return' : 'price';
    }

    /** The view the page saves with the pair's settings: the rolling return, or the price view the pair had. */
    function persistPrimaryView(): void {
        const view: ChartPrimaryView = primaryMode === 'calendar-return' ? 'calendar-return' : priceViewBeforeCalendar;
        const settings = deps.settings();
        if (settings.primaryView === view) return;
        setPairSettings(deps.pair().canonicalSlug, {...settings, primaryView: view, signals: [...deps.signals()]});
    }

    function setPrimaryMode(mode: AssetChartPrimaryMode): void {
        if (mode === primaryMode) return;
        deps.stopMeasure();
        primaryMode = mode;
        persistPrimaryView();
        if (mode === 'calendar-return') {
            void trackCalendarLoad('fx-detail-mode');
        } else {
            customEditing = false;
            requestGeneration += 1; // an answer still on its way is no longer wanted
        }
    }

    function persistCalendarWindow(selection: CalendarReturnWindowSelection): void {
        setPairSettings(deps.pair().canonicalSlug, {
            ...deps.settings(),
            calendarReturnWindow: {...selection},
            // Y-40: a window picked here is chosen, no longer the automatic one — also when it equals the window saved before.
            calendarReturnWindowAuto: false,
            signals: [...deps.signals()],
        });
    }

    function setCalendarPreset(preset: CalendarReturnPresetKey): void {
        const selection = presetWindowSelection(windowSelection, preset);
        if (selection === null) return;
        customEditing = false;
        persistCalendarWindow(selection);
        if (primaryMode === 'calendar-return') void trackCalendarLoad('fx-detail-calendar-window');
    }

    function setCalendarCustom(amount: number, unit: CalendarReturnWindowUnit): void {
        const custom = customWindowSelection(windowSelection, amount, unit);
        if (custom === null) return;
        persistCalendarWindow(custom.selection);
        if (custom.changed && primaryMode === 'calendar-return') void trackCalendarLoad('fx-detail-calendar-window');
    }

    return {
        get primaryMode() {
            return primaryMode;
        },
        get returnView() {
            return returnView;
        },
        get targetViews() {
            return targetViews;
        },
        get assetViews() {
            return assetViews;
        },
        get windowSelection() {
            return windowSelection;
        },
        get windowDays() {
            return windowDays;
        },
        get chartState() {
            return chartState;
        },
        get comparisonState() {
            return comparisonState;
        },
        get assetComparisonState() {
            return assetComparisonState;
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

        /** The page opens a pair: its saved mode, with no view of an earlier answer. */
        open(): void {
            primaryMode = openingMode();
            clearViews();
        },

        /** The page shows another pair: what belonged to the pair before is dropped, then the new one opens in its saved mode. */
        resetForPair(): void {
            priceViewBeforeCalendar = 'absolute';
            requestGeneration += 1;
            clearViews();
            customEditing = false;
            primaryMode = openingMode();
        },

        /** The window fields take the pair's saved window once per pair and session. */
        hydrateCalendarWindow(): void {
            const scope = `${getClientSessionGeneration()}:${deps.pair().canonicalSlug}`;
            if (windowHydratedFor === scope) return;
            const {calendarReturnWindow} = deps.settings();
            customAmount = calendarReturnWindow.customAmount;
            customUnit = calendarReturnWindow.customUnit;
            windowHydratedFor = scope;
        },

        loadCalendarReturn,
        trackCalendarLoad,
        setPrimaryMode,
        setCalendarPreset,
        setCalendarCustom,
    };
}
