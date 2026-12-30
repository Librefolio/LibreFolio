<script lang="ts">
    /**
     * Assets List Page — Dual View (Grid / Table)
     *
     * Features:
     * - Search filter (debounced)
     * - Type filter (CheckMenu)
     * - Currency filter (CurrencySearchSelect)
     * - Active toggle
     * - DateRangePicker for Δ columns (default 3M)
     * - ViewModeToggle (grid/list, per-user localStorage)
     * - Add Asset button (placeholder for Step 3)
     *
     * Svelte 5 runes throughout.
     */
    import {onDestroy, onMount, untrack} from 'svelte';
    import {onPricesCaughtUp} from '$lib/features/price-refresh/onPricesCaughtUp';
    import {afterNavigate, goto} from '$app/navigation';
    import {page} from '$app/stores';
    import {_ as t} from '$lib/i18n';
    import {BarChart3, CalendarSync, ChartLine, Network, Plus, RefreshCw, RotateCw, Settings} from 'lucide-svelte';
    import PageBackButton from '$lib/components/layout/PageBackButton.svelte';
    import AssetCard from '$lib/features/assets/AssetCard.svelte';
    import type {AssetRow} from '$lib/features/assets/AssetTable.svelte';
    import AssetTable from '$lib/features/assets/AssetTable.svelte';
    import type DataTable from '$lib/components/table/DataTable.svelte';
    import AssetBrowseOrder from '$lib/features/assets/AssetBrowseOrder.svelte';
    import LiveUpdatesStatus from '$lib/features/live-updates/LiveUpdatesStatus.svelte';
    import {getClientSessionGeneration} from '$lib/stores/app/clientSession';
    import {loadAssetCatalogue, markAssetCatalogueStale} from '$lib/stores/reference/assetStore';
    import ViewModeToggle from '$lib/components/ui/ViewModeToggle.svelte';
    import ColumnVisibilityToggle from '$lib/components/table/ColumnVisibilityToggle.svelte';
    import DataTableToolbar from '$lib/components/table/DataTableToolbar.svelte';
    import DateRangePicker from '$lib/components/ui/date/DateRangePicker.svelte';
    import ChartSettingsModal from '$lib/features/signals/components/ChartSettingsModal.svelte';
    import {pageBusy} from '$lib/stores/app/pageBusy.svelte';
    import type {ChartPrimaryView, ChartSettings} from '$lib/stores/chartSettingsStore.svelte';
    import {getGlobalSettings, getSettingsForPair, getSettingsVersion, setGlobalSettings, setPairSettings} from '$lib/stores/chartSettingsStore.svelte';
    import {type CalendarReturnView} from '$lib/features/signals/calendarReturn';
    import {calendarReturnRangeDays} from '$lib/components/charts/calendarReturnWindow';
    import {guideAnchor, guideAnchors} from '$lib/features/onboarding/guideAnchors.svelte';
    import {Button, ButtonGroup, CloseButton} from '$lib/components/ui/button';
    import {onboardingGuide} from '$lib/features/onboarding/onboardingGuide.svelte';
    import {currencyFlag} from '$lib/utils/currency/currencyFlag.svelte';
    import PageToolbar from '$lib/components/ui/toolbar/PageToolbar.svelte';
    import AssetSetRiskPanel from '$lib/features/risk/AssetSetRiskPanel.svelte';
    import {riskFreeRate} from '$lib/features/risk/riskFreeRateStore.svelte';
    import {gotoDateRange} from '$lib/utils/url/dateRangeUrl';
    import {todayIso} from '$lib/utils/dateOnly';
    import {debounce} from '$lib/utils/core/debounce';
    import {readsRiskFreeRate, SignalResultState, type SignalConfig, type SignalInstanceResult} from '$lib/features/signals';
    import {invalidateAssetPriceStore} from '$lib/stores/assetPriceStoreRegistry';
    import {reducedPrices, type ReducedEntry} from '$lib/features/assets/reducedPriceCache';
    import {cardsOfAnotherStep, comparisonTargetIds} from '$lib/utils/reducedPriceQuery';
    import {backendRequestFingerprint} from '$lib/features/signals/pageSignalHelpers';
    import {forgetCalendarConversions} from '$lib/features/signals/calendarReturnAnswers';
    import {settleOnListedDays} from '$lib/stores/allPeriod';
    import {createDateRangeController} from '$lib/features/dashboard/dateRangeController.svelte';
    import {invalidateFxRoutes} from '$lib/stores/reference/fxRoutesStore';
    import {createSignalCatalogueLoader} from '$lib/features/signals/signalCatalogueLoader.svelte';
    import {createCardViews} from '$lib/features/signals/cardViews';
    import {defaultDisplayCurrency} from '$lib/stores/app/settings';
    import {matchesAssetLifecycle, orderAssetsByLifecycle} from '$lib/features/assets/assetLifecycle';
    import {buildTabUrlFromLocation, getResolvedTabParam} from '$lib/utils/url/tabUrl';
    import {readAssetListFilters, withAssetListFilters} from '$lib/features/assets/list/assetListFilters';
    import {createAssetListSignals, type AssetListSignalsInput} from '$lib/features/assets/list/assetListSignals';
    import {createAssetListPrices, type AssetListPricesInput, type AssetState} from '$lib/features/assets/list/assetListPrices';
    import DocsLink from '$lib/components/ui/DocsLink.svelte';
    import AssetListFilters from '$lib/features/assets/list/AssetListFilters.svelte';
    import AssetListDialogs from '$lib/features/assets/list/AssetListDialogs.svelte';
    import {createAssetListPeriod} from '$lib/features/assets/list/assetListPeriod.svelte';
    import {createAssetListLive} from '$lib/features/assets/list/assetListLive.svelte';
    import {createAssetListActions} from '$lib/features/assets/list/assetListActions.svelte';
    import {logLocalError} from '$lib/api/apiErrorConsole';

    // =========================================================================
    // Types
    // =========================================================================

    // =========================================================================
    // State
    // =========================================================================

    let assets = $state<AssetState[]>([]);
    let loading = $state(true);
    let refreshing = $state(false);
    let error = $state<string | null>(null);
    // F15 round-2 — one AssetTable per usage panel (own / others / watched).
    // Column layout is mirrored live across the three; pagination stays independent.
    // The DataTable of each panel, registered by the tables themselves (`registerTable`): one entry per table instance, taken away by that
    // instance alone. The entries live in a plain Map, not in `$state`: a panel that re-mounts registers its new table while the old one is
    // still being torn down, and a read-modify-write of reactive state in those phases lost entries. `tablesVersion` only says «it changed».
    type PanelTable = {panelId: string; table: DataTable<AssetRow>};
    const panelTables = new Map<symbol, PanelTable>();
    let tablesCounter = 0;
    let tablesVersion = $state(0);
    function registerPanelTable(panelId: string, table: DataTable<AssetRow>): () => void {
        const key = Symbol(panelId);
        panelTables.set(key, {panelId, table});
        tablesVersion = ++tablesCounter;
        return () => {
            panelTables.delete(key);
            tablesVersion = ++tablesCounter;
        };
    }
    /** The tables that exist now, in the order of the panels: the first one drives the column menu, the others follow it. */
    let liveTableRefs = $derived.by(() => {
        void tablesVersion;
        const entries = [...panelTables.values()];
        return (['own', 'others', 'analysis'] as const).flatMap((id) => entries.filter((entry) => entry.panelId === id).map((entry) => entry.table));
    });
    let panelSelections: Record<string, AssetRow[]> = $state({});
    let selectedAssetRows = $derived(Object.values(panelSelections).flat());

    /** Mirror a live column resize onto the sibling tables. */
    function mirrorColumnResize(sourcePanel: string, columnId: string, width: number) {
        for (const pid of ['own', 'others', 'analysis']) {
            if (pid !== sourcePanel) for (const entry of panelTables.values()) if (entry.panelId === pid) entry.table.setColumnWidth(columnId, width);
        }
    }

    /** Bumped to tell every AssetTable to drop its selection: a table does not depend on a ref the page holds. */
    let clearSelectionToken = $state(0);

    function clearAllTableSelections() {
        clearSelectionToken++;
        panelSelections = {};
    }

    // Filters. The address holds them too (K-19): the page is mounted anew on the way back from a detail page, and reads
    // them there.
    const restoredFilters = readAssetListFilters($page.url.searchParams);
    let searchText = $state(restoredFilters.search);
    /** What is typed in the search box. The address takes it at once, so an asset opened right after typing finds it on
     * the way back; the list filters on `searchText`, after a pause in typing. */
    let searchDraft = $state(restoredFilters.search);
    let filterTypes = $state<Set<string>>(new Set(restoredFilters.types));
    let filterCurrencies = $state<Set<string>>(new Set(restoredFilters.currencies));
    // Tri-state active filter: two independent toggles for Active / Inactive.
    // Intuitive semantics (both selected OR both deselected = no filter):
    //   - [✓Active ✗Inactive] → only active
    //   - [✗Active ✓Inactive] → only inactive
    //   - [✓Active ✓Inactive] → show all (both)
    //   - [✗Active ✗Inactive] → show all (both)
    // Default: only active (legacy behaviour).
    let filterShowActive = $state(restoredFilters.showActive);
    let filterShowInactive = $state(restoredFilters.showInactive);

    /** Writes the filters into the address bar, without a new history entry and without a navigation. */
    function writeFiltersInAddress(): void {
        const filters = {search: searchDraft, types: [...filterTypes], currencies: [...filterCurrencies], showActive: filterShowActive, showInactive: filterShowInactive};
        const url = withAssetListFilters(window.location.href, filters);
        if (url.href !== window.location.href) history.replaceState(history.state, '', url);
    }

    $effect(writeFiltersInAddress);
    // A navigation that stays on this page (the sidebar, a change of period) keeps the filters: the address gets them back.
    afterNavigate(writeFiltersInAddress);

    // Date range — the shared controller holds it over the global store (the URL seeds it only on a fresh page load).
    // dateStart/dateEnd are ALWAYS a concrete, resolved date (sentinels resolved at once): used everywhere inside
    // (queries, cache, URLs). Only the picker is bound to the controller's `displayStart`, which shows "min" until the
    // real earliest date of «All» is read from a backend answer.
    const dateRange = createDateRangeController((rawStart, rawEnd) => {
        // Sync the URL for shareability + navigationStore tracking, with the generic "min"/"max" sentinel when «All» is
        // picked, not the resolved date: the address stays meaningful across reloads and shares.
        gotoDateRange(rawStart, rawEnd);
        void pageBusy.track('assets-period', () => fetchAllPriceData());
        // The compared pairs' rates over the new period (the stores gap-detect: a period already seen asks nothing).
        if (fxPairSlugs.length > 0) void loadFxRateData();
    });
    // A chosen badge stays true when the day changes with the page open.
    onMount(() => dateRange.followToday());
    let dateStart = $derived(dateRange.start);
    let dateEnd = $derived(dateRange.end);
    let isMaxPending = $derived(dateRange.isMaxPending);
    let activePreset = $derived(dateRange.activePreset);

    /** Mirrors the DateRangePicker's own effective 2-row max-width, so the Center filters block
     *  below it can be capped to the SAME pixel value when filtersStacked (matches the
     *  established dashboard/brokerDetail/fxList "giustificata" pattern). MUST start
     *  non-undefined (390 = DateRangePicker's own maxWidthTwoRow default) — Svelte forbids
     *  bind:key={undefined} when the child prop has a declared fallback. */
    let pickerMaxWidth = $state<number>(390);

    /**
     * Sentinel-aware values for building URLs (own history + cross-page nav
     * links). While "All" is the active selection, these stay "min"/"max"
     * (generic) instead of a concrete resolved date, for the lifetime of the
     * selection — not just until the real date is resolved.
     */
    let urlDateStart = $derived(activePreset === 'MAX' ? 'min' : dateStart);
    let urlDateEnd = $derived(activePreset === 'MAX' ? 'max' : dateEnd);
    let syncDateStart = $derived(activePreset === 'MAX' ? 'min' : dateStart);

    /** True when the date range ends today (or later) → show live prices from providers. Today on the user's calendar,
     *  like `dateEnd`: the UTC date is already tomorrow in the evening west of Greenwich (Z-3). */
    let isHeadToday = $derived(dateEnd >= todayIso());

    // View mode
    let viewMode = $state<'grid' | 'list'>('grid');

    const ASSET_TAB_IDS = ['assets', 'correlation'] as const;
    type AssetTabId = (typeof ASSET_TAB_IDS)[number];
    let activeTab = $state<AssetTabId>('assets');
    /**
     * The lab, when the correlation tab mounts it. The toolbar's sync and reload act
     * on its selection there (`openSync`, `reload`), and `labCanSync` keeps the sync
     * off while the selection has nothing to sync.
     */
    let labPanel = $state<ReturnType<typeof AssetSetRiskPanel>>();
    let labCanSync = $state(false);
    let assetTabs = $derived([
        {id: 'assets', label: $t('risk.assetSet.assetsTab'), icon: BarChart3, testId: 'assets-tab-list'},
        {id: 'correlation', label: $t('risk.assetSet.correlationTab'), icon: Network, testId: 'assets-tab-correlation'},
    ]);

    $effect(() => {
        activeTab = getResolvedTabParam($page.url.searchParams, ASSET_TAB_IDS, 'assets');
    });

    function handleAssetTabChange(tabId: string): void {
        if (!ASSET_TAB_IDS.includes(tabId as AssetTabId)) return;
        activeTab = tabId as AssetTabId;
        // From the address bar, which has the filters and the period: `$page.url` does not (K-20).
        void goto(buildTabUrlFromLocation(window.location.href, tabId), {replaceState: true, noScroll: true});
    }

    // The view of the grid's cards (Y-40): the list's, saved with the chart settings, which the top bar sets for every card;
    // a card's button keeps its own (V-1 a, V-3 a).
    let globalPrimaryView = $derived.by((): ChartPrimaryView => {
        void getSettingsVersion();
        return getGlobalSettings('assets').primaryView;
    });
    /** The rolling return of the FX pairs each card in the rolling-return view compares (FB-11), by card and `fx-pair` signal id. */
    let calendarPairsByCard: Map<number, Map<string, CalendarReturnView>> = $state(new Map());
    /** The rolling return of each card in the rolling-return view, and its comparisons' (Y-40), by card. */
    let calendarByCard = $state(new Map<number, {own: CalendarReturnView; targets: Map<number, CalendarReturnView>}>());

    // Asset type → icon: getAssetTypeIconUrl() is the single source. The local
    // TYPE_ICON_MAP that used to live here knew nine types, so every value added to
    // ALL_ASSET_TYPES below would have been drawn as other.png in this very dropdown.
    const ALL_ASSET_TYPES = ['STOCK', 'ETF', 'BOND', 'CRYPTO', 'FUND', 'CROWDFUND', 'HOLD', 'COMMODITY', 'REAL_ESTATE', 'INDEX', 'OTHER', 'ETF_STOCK', 'ETF_BOND', 'ETF_COMMODITY', 'ETF_REAL_ESTATE', 'ETF_CRYPTO', 'ETF_MONETARY', 'CROWDFUND_REAL_ESTATE'] as const;

    // Count assets per type (for E5b badge in type filter dropdown)
    let typeCounts = $derived(
        assets.reduce(
            (acc, a) => {
                const t = a.asset_type ?? 'OTHER';
                acc[t] = (acc[t] ?? 0) + 1;
                return acc;
            },
            {} as Record<string, number>,
        ),
    );
    // Only show types that have at least 1 asset
    let availableTypes = $derived(ALL_ASSET_TYPES.filter((t) => (typeCounts[t] ?? 0) > 0));

    // The search applies once the typing settles
    const commitSearch = debounce((value: string) => {
        searchText = value;
    }, 300);

    // Filter bar adaptive layout is now owned by PageToolbar (shared with dashboard/broker-detail)
    // — see the {#snippet filters}/{#snippet actions} below for layoutMode/filtersStacked/
    // showActionLabels usage. Tune live via window.__lfLayouts.assetsList.thresholds.<field>.

    // The guide's anchors on standard buttons (`Button` takes no action: its element is bound and registered here).
    let addButtonEl = $state<HTMLElement>();
    let emptyAddButtonEl = $state<HTMLElement>();
    let syncAllButtonEl = $state<HTMLElement>();
    let labSyncButtonEl = $state<HTMLElement>();
    $effect(() => {
        if (addButtonEl) return guideAnchors.register('asset.page.add', addButtonEl);
    });
    $effect(() => {
        if (emptyAddButtonEl) return guideAnchors.register('assets.add', emptyAddButtonEl);
    });
    $effect(() => {
        if (syncAllButtonEl) return guideAnchors.register('asset.page.sync', syncAllButtonEl);
    });
    $effect(() => {
        if (labSyncButtonEl) return guideAnchors.register('asset.page.sync', labSyncButtonEl);
    });

    // Chart settings modal (D4)
    let settingsModalOpen = $state(false);
    let settingsTargetId = $state<string | null>(null);
    let settingsForModal = $derived(settingsTargetId ? getSettingsForPair(`asset-${settingsTargetId}`, 'assets') : getGlobalSettings('assets'));
    const catalogue = createSignalCatalogueLoader('asset');
    let signalDefinitions = $derived(catalogue.definitions);
    let signalResultsByAsset = $state(new Map<number, SignalInstanceResult[]>());
    let signalRequestFailed = $state(false);
    const signalResultStates = new Map<number, SignalResultState>();
    /**
     * The comparison targets of each card, sampled like the card (Z-29b), by `<card>|<target>`: what its comparison
     * signals draw, with the target's own point on the day the comparison starts as the percentage base.
     */
    let targetSamples = $state(new Map<string, ReducedEntry>());
    /** The plot width each card reported (`AssetCard`'s `onplotwidth`), in pixels; what its `max_points` is sized by. */
    const plotWidths = new Map<number, number>();
    let signalBackendError = $derived(catalogue.failed ? $t('chartSettings.signalCatalogUnavailable') : signalRequestFailed ? $t('chartSettings.signalResultsUnavailable') : null);

    // FX pair slugs for cross-domain signal selection (loaded lazily)
    let fxPairSlugs = $state<string[]>([]);
    /** Bumped when the FX stores are filled: they are not reactive, and the cards' compared pairs read them (Y-41). */
    let fxRatesVersion = $state(0);

    // =========================================================================
    // Derived
    // =========================================================================

    let signalDefinitionsByType = $derived(catalogue.definitionsByType);

    // Extract unique currencies from all assets
    let configuredCurrencies = $derived([...new Set(assets.map((a) => a.currency))].sort());

    let filteredAssets = $derived(
        orderAssetsByLifecycle(
            assets.filter((a) => {
                if (!matchesAssetLifecycle(a.active, filterShowActive, filterShowInactive)) return false;
                if (filterTypes.size > 0 && !filterTypes.has(a.asset_type ?? '')) return false;
                if (filterCurrencies.size > 0 && !filterCurrencies.has(a.currency)) return false;
                if (searchText) {
                    const q = searchText.toLowerCase();
                    if (!a.display_name.toLowerCase().includes(q)) return false;
                }
                return true;
            }),
        ),
    );

    // The figures of the period: the Δ columns, the cards' Δ over the range and the table's risk columns.
    const period = createAssetListPeriod({
        assets: () => assets,
        period: () => ({start: dateStart, end: dateEnd}),
        isMaxPending: () => isMaxPending,
        viewMode: () => viewMode,
        currency: () => $defaultDisplayCurrency,
    });

    // Map to AssetRow for table
    let tableRows = $derived<AssetRow[]>(
        filteredAssets.map((a) => ({
            id: a.id,
            display_name: a.display_name,
            currency: a.currency,
            icon_url: a.icon_url,
            asset_type: a.asset_type,
            provider_code: a.provider_code,
            active: a.active,
            quote_base_quantity: a.quote_base_quantity,
            lastPrice: a.lastPrice,
            deltas: period.deltasOf(a.id) ?? {},
            // The Δ over the range the cards show: the backend's (X-R59), for the Δ Abs and Δ % columns (FS-B9).
            rangeDelta: period.rangeDeltaOf(a.id) ?? null,
            txCount: a.tx_count_visible ?? 0,
            txScope: assetScope(a),
        })),
    );

    // =========================================================================
    // F15 — usage panels: "yours", "other users'", "watched". This grouping is
    // unrelated to the active/inactive lifecycle flags above.
    //
    // Since the developer's decision of 24/09 (Risk, time ②) the panels read what
    // is held **now**, not who ever traded: `tx_count_own > 0` kept a position sold
    // years ago among "yours". An asset you no longer hold moves to "other users'"
    // when someone else holds it now, and to "watched" otherwise. The flags come
    // from the asset list (`held_by_me`, `held_by_others`).
    // =========================================================================
    type AssetScope = 'own' | 'others' | 'analysis';

    function assetScope(a: {held_by_me?: boolean; held_by_others?: boolean}): AssetScope {
        if (a.held_by_me) return 'own';
        if (a.held_by_others) return 'others';
        return 'analysis';
    }

    let ownAssets = $derived(filteredAssets.filter((a) => assetScope(a) === 'own'));
    let otherAssets = $derived(filteredAssets.filter((a) => assetScope(a) === 'others'));
    let analysisAssets = $derived(filteredAssets.filter((a) => assetScope(a) === 'analysis'));
    let assetPanels = $derived([
        {id: 'own' as const, items: ownAssets},
        {id: 'others' as const, items: otherAssets},
        {id: 'analysis' as const, items: analysisAssets},
    ]);

    // =========================================================================
    // Lifecycle
    // =========================================================================

    function resultStateForAsset(assetId: number): SignalResultState {
        let state = signalResultStates.get(assetId);
        if (!state) {
            state = new SignalResultState();
            signalResultStates.set(assetId, state);
        }
        return state;
    }

    async function retryBackendSignals() {
        // The prices and the signals only: the Δ columns do not depend on the signals (X-R60).
        await catalogue.retry('assets-signals-retry', () => fetchPriceSeries());
    }

    onMount(async () => {
        // The first load holds the page's Refresh button (Y11); the live poll never does (P3).
        await pageBusy.track('assets-first-load', async () => {
            await catalogue.load();
            await loadAssets();
        });
        // Load FX pair slugs for cross-domain signal selection in settings modal
        loadFxPairSlugs();
        onboardingGuide.maybeStartContextual('asset_page_guide');
    });

    // The live quotes, while the range ends today: their poll and the cards' heads.
    const live = createAssetListLive({
        assets: () => assets,
        setAssets: (next) => (assets = next),
        period: () => ({start: dateStart, end: dateEnd}),
        isMaxPending: () => isMaxPending,
        isHeadToday: () => isHeadToday,
        plotWidthOf: (assetId) => plotWidths.get(assetId),
        assetWithEntry: (asset, entry) => assetWithEntry(asset, entry),
        applyRangeDeltas: period.applyLiveRangeDeltas,
    });

    // Debounced search
    function handleSearchInput(e: Event) {
        const val = (e.target as HTMLInputElement).value;
        searchDraft = val;
        commitSearch(val);
    }

    // =========================================================================
    // Helpers
    // =========================================================================

    // =========================================================================
    // Data Loading
    // =========================================================================

    /** A catalogue row as the list holds it: the asset's own fields, without its prices. */
    function catalogueFields(item: any) {
        return {
            id: item.id,
            display_name: item.display_name,
            currency: item.currency,
            icon_url: item.icon_url ?? null,
            asset_type: item.asset_type ?? null,
            is_benchmark: item.is_benchmark === true,
            quote_base_quantity: item.quote_base_quantity ?? 1,
            user_url: item.user_url ?? null,
            provider_code: item.provider_code ?? null,
            active: item.active ?? true,
            tx_count: item.tx_count ?? 0,
            tx_count_visible: item.tx_count_visible ?? 0,
            held_by_me: item.held_by_me ?? false,
            held_by_others: item.held_by_others ?? false,
        };
    }

    /**
     * «Aggiorna»: the rows' own fields asked again (the catalogue has no time limit); each row keeps what it shows until
     * its prices replace it. A failed read keeps the list as it is.
     */
    async function rereadCatalogueRows() {
        markAssetCatalogueStale();
        try {
            const items = (await loadAssetCatalogue()) as any[];
            const shown = new Map(assets.map((a) => [a.id, a]));
            assets = items.map((item: any) => ({...(shown.get(item.id) ?? {lastPrice: null, chartData: [], loadingPrices: true}), ...catalogueFields(item)}));
        } catch {
            // The API client has already written the failure; the prices are asked anyway.
        }
    }

    /**
     * `soft`: a reload after the user's own write (create, edit, merge). The list stays on screen and the rows
     * keep their last price until the second wave replaces it, so the page does not blank to a spinner (N-1).
     */
    async function loadAssets(opts?: {soft?: boolean}) {
        const previousRows = opts?.soft ? new Map(assets.map((a) => [a.id, a])) : null;
        if (!opts?.soft) loading = true;
        error = null;
        try {
            const items = (await loadAssetCatalogue()) as any[];

            assets = items.map((item: any) => {
                const kept = previousRows?.get(item.id);
                return {
                    ...catalogueFields(item),
                    lastPrice: kept?.lastPrice ?? null,
                    chartData: kept?.chartData ?? [],
                    // Born already waiting for wave 2, so the row draws its own
                    // skeleton the instant it appears instead of a bare empty cell.
                    // A soft reload keeps the row's last price on screen instead.
                    loadingPrices: kept ? false : true,
                };
            });
        } catch (e: any) {
            logLocalError('Failed to load assets:', e);
            error = e?.message || 'Failed to load assets';
        } finally {
            loading = false;
        }

        // Wave 2 — prices, signals, "All" resolution — deliberately OUTSIDE the
        // `loading` window. The list and the prices are two separate calls, so
        // there is no reason to hold the whole page behind a spinner until both
        // are back: rows render at once and fill in per-row (loading=
        // {asset.loadingPrices}). fetchAllPriceData() owns its own errors and
        // clears loadingPrices on every path, so nothing here can strand a row.
        // `data-busy` (loading, any loadingPrices, the period changes in flight)
        // stays the single signal for "both waves finished".
        if (!error) await fetchAllPriceData();
    }

    /**
     * An asset's prices changed (a sync, a refresh, a merge): the daily cache and the cards' sampled one forget it, and the risk columns
     * ask again (RN-23; one load per batch of calls, the effect runs once).
     */
    function invalidateAssetPrices(assetId: number) {
        invalidateAssetPriceStore(assetId);
        reducedPrices.invalidateAsset(assetId);
        // A refresh or a sync asks the rolling returns of the compared pairs again too.
        forgetCalendarConversions();
        targetSampleLoader.reset();
        period.refreshRiskColumns();
    }

    /** The first day of a card's series on screen: its fill's first day, else its first point. */
    function firstDayOf(asset: AssetState): string | undefined {
        return asset.base?.date ?? asset.chartData?.[0]?.date;
    }

    /**
     * When "All" (MAX) is pending resolution, extract the real earliest date
     * across ALL loaded assets (global minimum) and settle "All" on it (the
     * range's start and the one the picker shows, `dateRange`). The URL is left
     * untouched — it keeps showing the generic "min"/"max" sentinel (set by the
     * date range controller) so the "All" selection survives reloads/shares
     * instead of freezing to a specific historical date. No-op once already
     * resolved or if no asset has any price data yet. The earliest date of an
     * asset is the first day of its fill (`base`): on a sampled series its first
     * point is the end of the first bucket (Z-29b).
     */
    function resolveMaxStartFromAssets() {
        // No store is marked here, unlike the FX list: the prices read from `min` are already filed under the range «All» settles
        // on (`filedStart`, `assetListPrices.ts`), so an asset that starts later is not asked again
        settleOnListedDays(dateRange.allPeriod, 'asset', () => assets.map((asset) => ({id: asset.id, firstDay: firstDayOf(asset), loading: asset.loadingPrices})));
    }

    /**
     * FB-7b: «All» still pending and every listed asset's first day already known this session: «All» starts at the oldest of
     * them, as a real day, and the cards are asked (and cached) from it, never from the `min` sentinel again.
     */
    function adoptKnownFirstDays() {
        dateRange.adoptKnown('asset', () => assets.map((asset) => asset.id));
    }

    /**
     * Counterpart to resolveMaxStartFromAssets(): re-arm "All" resolution
     * before a forced full reload. Once isMaxPending resolves, dateStart
     * freezes at whatever the earliest stored date was AT THAT TIME — a sync
     * "Tutti" that later reaches further into the past would silently not
     * show, because fetchAllPriceData() keeps querying the frozen, narrower
     * dateStart. Widening dateStart back to the anchor and re-arming
     * isMaxPending lets resolveMaxStartFromAssets() pick up the new true
     * earliest date once the fresh (wide) query returns.
     */
    function rearmMaxPendingBeforeReload() {
        // FB-7b: a sync, a refresh or a merge may have moved an asset's first day: the listed ones are asked again
        dateRange.rearm('asset', () => assets.map((asset) => asset.id));
    }

    /**
     * Prices and signals (the price query, the cache) and the Δ columns (the backend's period changes), together. The
     * signals' retry and a settings change ask only the prices and signals (`fetchPriceSeries`): the Δ columns depend
     * on neither (X-R60).
     */
    async function fetchAllPriceData(silent = false) {
        if (assets.length === 0) return;
        adoptKnownFirstDays();
        // FB-7b: «All» still to be settled: the Δ over the range needs its first day, which the cards' answers give; asked together,
        // it would be valued from a day nobody knows
        if (isMaxPending) {
            await fetchPriceSeries(undefined, silent);
            await period.loadPeriodChanges(silent);
            return;
        }
        await Promise.all([fetchPriceSeries(undefined, silent), period.loadPeriodChanges(silent)]);
    }

    // A price catch-up (the bus's `{kind: 'prices'}`, Y5-1, Z-14b): the cards' prices, signals and Δ, and the compared pairs' rates, are asked again
    // in silence — the cards keep their lines, nothing says the page is busy — and outside `pageBusy`: it is not the user's Refresh.
    onMount(() =>
        onPricesCaughtUp(async () => {
            if (fxPairSlugs.length > 0) void loadFxRateData();
            await fetchAllPriceData(true);
            period.refreshRiskColumns();
        }),
    );

    /**
     * RN-21 «A2»: a card's signal bound to the reader's risk-free rate (`x-control: "risk_free_rate"`) is asked with the rate
     * when the card's request is built. The lab, on this page's correlation tab, has the rate field: when the reader changes
     * the rate there, the cards whose signals read it ask again (those in the rolling-return view ask no such signal), so
     * none keeps a line at the old rate. A rate set on another page is read at the next load. A session change (logout,
     * another account) also changes the value read, but it is not the reader's choice and the page is leaving: it asks
     * nothing then. The risk columns follow the rate on their own (it is part of their question).
     */
    let cardsRiskFreePercent = untrack(() => riskFreeRate.percent);
    let cardsRiskFreeSession = getClientSessionGeneration();
    $effect(() => {
        const percent = riskFreeRate.percent;
        if (percent === cardsRiskFreePercent) return;
        cardsRiskFreePercent = percent;
        const session = getClientSessionGeneration();
        if (session !== cardsRiskFreeSession) {
            cardsRiskFreeSession = session;
            return;
        }
        untrack(() => {
            const only = new Set(assets.filter((asset) => cardPrimaryView(asset.id) !== 'calendar-return' && readsRiskFreeRate(getSettingsForPair(`asset-${asset.id}`, 'assets').signals, signalDefinitions)).map((asset) => asset.id));
            if (only.size > 0) void pageBusy.track('assets-risk-free-rate', () => fetchPriceSeries(only));
        });
    });

    const listPricesInput: AssetListPricesInput = {
        get assets() {
            return assets;
        },
        set assets(next) {
            assets = next;
        },
        get refreshing() {
            return refreshing;
        },
        set refreshing(next) {
            refreshing = next;
        },
        get calendarByCard() {
            return calendarByCard;
        },
        set calendarByCard(next) {
            calendarByCard = next;
        },
        get calendarPairsByCard() {
            return calendarPairsByCard;
        },
        set calendarPairsByCard(next) {
            calendarPairsByCard = next;
        },
        get signalRequestFailed() {
            return signalRequestFailed;
        },
        set signalRequestFailed(next) {
            signalRequestFailed = next;
        },
        get signalResultsByAsset() {
            return signalResultsByAsset;
        },
        set signalResultsByAsset(next) {
            signalResultsByAsset = next;
        },
        get targetSamples() {
            return targetSamples;
        },
        set targetSamples(next) {
            targetSamples = next;
        },
        get dateStart() {
            return dateStart;
        },
        get dateEnd() {
            return dateEnd;
        },
        get isMaxPending() {
            return isMaxPending;
        },
        get plotWidths() {
            return plotWidths;
        },
        get signalDefinitions() {
            return signalDefinitions;
        },
        adoptKnownFirstDays,
        firstDayOf,
        resolveMaxStartFromAssets,
        resultStateForAsset,
        scheduleWidthReload,
    };
    const {assetWithEntry, cardCalendarReturn, cardCalendarOverlays, fetchPriceSeries} = createAssetListPrices(listPricesInput);

    const {cardPrimaryView, handleListPrimaryView, handleCardPrimaryView} = createCardViews<number>({
        scope: 'assets',
        settingsKey: (assetId) => `asset-${assetId}`,
        ids: () => assets.map((asset) => asset.id),
        reload: (assetIds) => void pageBusy.track('assets-view', () => fetchPriceSeries(assetIds)),
    });

    // =========================================================================
    // The cards' widths (Z-29b)
    // =========================================================================

    const reloadByWidth = debounce(reloadCardsOfAnotherStep, 250);
    const widthReloadIds = new Set<number>();
    /** The width and range each card was last reloaded for: a card is read again once for a width, however its answer reads. */
    const widthReloaded = new Map<number, string>();

    /** A card's plot was measured or changed width: remember it, and look at whether its series still fits. */
    function handlePlotWidth(assetId: number, plotWidthPx: number) {
        if (plotWidths.get(assetId) === plotWidthPx) return;
        plotWidths.set(assetId, plotWidthPx);
        scheduleWidthReload([assetId]);
    }

    /** Debounced: a resize drag fires many measures, and only the width it settles on matters (MF n2). */
    function scheduleWidthReload(assetIds: Iterable<number>) {
        for (const id of assetIds) widthReloadIds.add(id);
        reloadByWidth();
    }

    /**
     * The cards whose width now asks another step than the series they hold are read again, each from the backend: a
     * weekly sample is never re-aggregated into months, nor turned back into days (MF n2). A width that keeps the step reads
     * nothing, and a card still loading is left to the read in flight (it looks again when it ends).
     */
    function reloadCardsOfAnotherStep() {
        const candidates = [...widthReloadIds];
        widthReloadIds.clear();
        if (loading || refreshing) {
            for (const id of candidates) widthReloadIds.add(id);
            return;
        }
        const changed = cardsOfAnotherStep(candidates, (id) => {
            const asset = assets.find((item) => item.id === id);
            const width = plotWidths.get(id);
            return {
                settled: asset !== undefined && !asset.loadingPrices && asset.chartData.length > 0,
                plotWidthPx: width,
                holds: (maxPoints) => reducedPrices.getCard(id, dateStart, dateEnd, maxPoints) !== null,
                reloadedForWidth: widthReloaded.get(id) === `${width}|${dateStart}|${dateEnd}`,
            };
        });
        for (const id of changed) widthReloaded.set(id, `${plotWidths.get(id)}|${dateStart}|${dateEnd}`);
        if (changed.length > 0) void fetchPriceSeries(new Set(changed));
    }

    // =========================================================================
    // Actions
    // =========================================================================

    // What the page does to its assets (add, edit, sync, reload, merge, delete, bulk edit), and the windows these open.
    // Not `actions`: inside the toolbar's `{#snippet actions}` that name is the snippet itself.
    const listActions = createAssetListActions({
        assets: () => assets,
        removeAssets: (ids) => {
            assets = assets.filter((a) => !ids.includes(a.id));
        },
        selectedRows: () => selectedAssetRows,
        clearSelection: clearAllTableSelections,
        syncRange: () => ({start: syncDateStart, end: dateEnd}),
        loadAssets,
        fetchAllPriceData: () => fetchAllPriceData(),
        invalidateAssetPrices,
        rearmFirstDays: rearmMaxPendingBeforeReload,
        refreshLivePrices: () => live.pollNow(),
        t: () => $t,
    });
    onDestroy(() => {
        listActions.dispose();
        commitSearch.cancel();
        reloadByWidth.cancel();
    });

    function handleGlobalSettings() {
        settingsTargetId = null;
        settingsModalOpen = true;
    }

    /** The assets the comparison signals of `configs` draw: a card asks the backend for each, sampled like itself (Z-29b). */
    function comparisonFingerprint(configs: SignalConfig[], selfAssetId: number): string {
        return comparisonTargetIds(configs, selfAssetId).join(',');
    }

    function handleSettingsSave(s: ChartSettings) {
        const targetCardId = settingsTargetId ? Number(settingsTargetId) : null;
        const shouldReloadBackend = backendRequestFingerprint(settingsForModal.signals, signalDefinitions) !== backendRequestFingerprint(s.signals, signalDefinitions);
        // A saved comparison with another asset asks for that asset's sample on the card's buckets.
        const shouldReloadTargets =
            targetCardId !== null
                ? comparisonFingerprint(settingsForModal.signals, targetCardId) !== comparisonFingerprint(s.signals, targetCardId)
                : assets.some((asset) => comparisonFingerprint(getSettingsForPair(`asset-${asset.id}`, 'assets').signals, asset.id) !== comparisonFingerprint(s.signals, asset.id));
        const calendarBefore = targetCardId !== null ? cardPrimaryView(targetCardId) === 'calendar-return' : assets.some((asset) => cardPrimaryView(asset.id) === 'calendar-return');
        if (settingsTargetId) {
            setPairSettings(`asset-${settingsTargetId}`, s);
        } else {
            setGlobalSettings(s, 'assets');
        }
        // The rolling-return view asks its own data (Y-40): entering it, leaving it, or a window changed in it reloads.
        const shouldReloadCalendar = calendarBefore || s.primaryView === 'calendar-return';
        if (shouldReloadBackend || shouldReloadTargets || shouldReloadCalendar) {
            // A card's own settings reload that card; only the global ones reload them all (Q-Z29-2).
            const only = targetCardId !== null ? new Set([targetCardId]) : undefined;
            void pageBusy.track('assets-settings', () => fetchPriceSeries(only));
        }
    }

    const listSignalsInput: AssetListSignalsInput = {
        get assets() {
            return assets;
        },
        get dateStart() {
            return dateStart;
        },
        get dateEnd() {
            return dateEnd;
        },
        get settingsTargetId() {
            return settingsTargetId;
        },
        get signalDefinitions() {
            return signalDefinitions;
        },
        get signalDefinitionsByType() {
            return signalDefinitionsByType;
        },
        get signalResultsByAsset() {
            return signalResultsByAsset;
        },
        get plotWidths() {
            return plotWidths;
        },
        get targetSamples() {
            return targetSamples;
        },
        set targetSamples(next) {
            targetSamples = next;
        },
        get fxRatesVersion() {
            return fxRatesVersion;
        },
        set fxRatesVersion(next) {
            fxRatesVersion = next;
        },
        get fxPairSlugs() {
            return fxPairSlugs;
        },
        set fxPairSlugs(next) {
            fxPairSlugs = next;
        },
    };
    const {resolveCalendarPreview, loadFxPairSlugs, loadFxRateData, targetSampleLoader, signalSourcesFor, resolveGlobalBackendPreview, resolveSettingsBackendPreview, getRenderedSignals} = createAssetListSignals(listSignalsInput);

    function handleCardSettings(asset: {id: number}) {
        settingsTargetId = String(asset.id);
        settingsModalOpen = true;
    }

    /** The settings preview reads the series as the cards do: in a card's settings, with that card's own sources. */
    let settingsSignalSources = $derived(signalSourcesFor(settingsTargetId ? Number(settingsTargetId) : null, true));

    function clearFilters() {
        commitSearch.cancel();
        searchText = '';
        searchDraft = '';
        filterTypes = new Set();
        filterCurrencies = new Set();
    }

    let hasActiveFilters = $derived(!!searchText || filterTypes.size > 0 || filterCurrencies.size > 0);

    /**
     * The page renders in two waves: the asset list arrives first, then each row fetches its
     * own prices. Until both are done the numbers on screen are placeholders, and nothing in
     * the DOM said so — the only way to know was to wait and hope. Exposed here so the state
     * is readable by assistive tech (`aria-busy`) and by anything else that needs to know
     * whether what it is looking at is final.
     */
    // The cards' rolling returns are a load wave too (Y-40): `data-busy` holds until they are in.
    let busy = $derived(loading || listActions.assetEditLoading || period.loading || period.riskColumnsState === 'loading' || assets.some((a) => a.loadingPrices) || [...calendarByCard.values()].some((entry) => entry.own.state === 'loading'));
</script>

<div class="space-y-6 text-lf-primary" aria-busy={busy} data-busy={busy ? 'true' : 'false'} data-live-updates={live.state} data-risk-columns={period.riskColumnsState} data-testid="assets-page">
    <!-- Header: Title left, ViewModeToggle + Add Asset right. Round 14.1 bugfix: `lg:` is a
         VIEWPORT breakpoint (1024px) — wraps unconditionally below that width regardless of
         whether the actual header row has room. Plain `flex-wrap` reacts to the row's OWN
         available width instead (see fx/+page.svelte's equivalent header for the full note). -->
    <div class="flex flex-wrap items-start justify-between gap-4">
        <div class="flex items-center gap-3">
            <PageBackButton fallback="/dashboard" testId="assets-back-btn" />
            <div use:guideAnchor={'asset.page.overview'} data-testid="asset-page-overview-guide-target">
                <!-- The pill sits beside the heading, not inside it: a status is not part of the title. -->
                <div class="flex flex-wrap items-center gap-2">
                    <h2 class="text-lg font-semibold text-lf-secondary flex items-center gap-2">
                        {$t('common.assets')}
                        {#if assets.length > 0}
                            <span data-testid="assets-count-badge" class="text-xs font-mono px-1.5 py-0.5 rounded-full bg-lf-selected text-lf-link">{assets.length}</span>
                        {/if}
                    </h2>
                    <LiveUpdatesStatus state={live.state} />
                </div>
                <p class="text-lf-muted text-sm">{$t('assets.subtitle')}</p>
            </div>
        </div>
        <div class="flex flex-wrap items-center gap-2 justify-end ml-auto">
            {#if viewMode === 'list' && selectedAssetRows.length > 0}
                <DataTableToolbar
                    variant="floating"
                    selectedCount={selectedAssetRows.length}
                    bulkActions={listActions.toolbarActions}
                    onClearSelection={() => {
                        clearAllTableSelections();
                    }}
                />
            {/if}
            <!-- Currency filter badges — Opzione γ (D10+D11) -->
            {#if filterCurrencies.size > 0 && selectedAssetRows.length === 0}
                <div class="flex items-center gap-1.5 flex-wrap">
                    {#each [...filterCurrencies] as currency}
                        <span
                            class="inline-flex items-center gap-1 px-2 py-0.5 text-xs font-medium
                                     bg-lf-warning-soft text-lf-warning-on-soft
                                     border border-lf-warning-line rounded-full"
                            data-testid="assets-currency-badge-{currency}"
                        >
                            {currencyFlag(currency)}
                            {currency}
                            <CloseButton
                                label={$t('common.removeTag', {values: {tag: currency}})}
                                size="xs"
                                tint="warning"
                                onclick={(e) => {
                                    e.stopPropagation();
                                    filterCurrencies = new Set([...filterCurrencies].filter((c) => c !== currency));
                                }}
                            />
                        </span>
                    {/each}
                </div>
            {/if}
            <ViewModeToggle bind:mode={viewMode} storageKey="assetsViewMode" />
            <Button label={$t('assets.modal.title')} icon={Plus} variant="primary" bind:element={addButtonEl} data-testid="assets-add-button" onclick={listActions.handleAddAsset} />
            <DocsLink path="user/assets/" label={$t('assets.docsHelp.list')} icon="book" size={16} testId="assets-docs" />
        </div>
    </div>

    <!-- Filter Bar — shared PageToolbar (same component as dashboard/broker-detail), so
         responsive/wrap fixes made there (jolly badge shedding, currency/broker no-wrap, ...)
         auto-propagate here instead of being hand-copied per page.
         oneRow:       [ datepicker | search active currency type × | 2×2 ]
         denseRow:     [ datepicker                     | 2×2 ]
                      [ search active currency type ×  |     ]
         stackFilters: [ datepicker                     | col  ]
                      [ search active currency type ×  | btns ]
         oneColumn:    [ datepicker ] [ search active × ] [ currency type ] [ 2×2 btns, now BELOW ] -->
    <PageToolbar thresholds={{oneRow: 1340, denseRow: 1020, stackFilters: 520, oneColumn: 400, labelHideActions: 250, labelHideTabs: 370}} tabs={assetTabs} {activeTab} ontabchange={handleAssetTabChange} testId="assets-controls" filterRowTestId="assets-filter-bar" layoutDebugName="assetsList">
        {#snippet filters({layoutMode, filtersStacked})}
            <!-- DateRangePicker. Round 14 bugfix: this wrapper is `contents` (exits the box
                 model — data-testid stays queryable, it's just a DOM attribute) rather than
                 `flex flex-1 ...` — DateRangePicker's own root ALREADY self-applies
                 `grow`+`self-stretch`+`max-width:{effectiveMaxWidth}px` when `align="start"`
                 (see DateRangePicker.svelte). An extra `flex-1` wrapper with NO cap of its own
                 grows past the picker's actual (capped) rendered width, leaving an invisible
                 gap that pushed the Center content sibling further right than intended
                 (denseRow bug report — most visible there since the picker's own 2-row content
                 doesn't grow to fill space the way oneRow's jolly-badge-fill does). -->
            <div class="contents" data-testid="assets-date-range">
                <DateRangePicker
                    bind:activePreset={dateRange.activePreset}
                    bind:customWindow={dateRange.customWindow}
                    bind:drafting={dateRange.drafting}
                    bind:end={dateRange.end}
                    bind:start={dateRange.displayStart}
                    compact={true}
                    align="start"
                    maxWidthTwoRow={410}
                    {layoutMode}
                    debugName="assetsList"
                    onchange={dateRange.onDateRangeChange}
                    bind:effectiveMaxWidth={pickerMaxWidth}
                />
            </div>

            <!-- Filters 2×2 block, BESIDE the picker (denseRow only) / inline (oneRow) /
                 stacked+justified BELOW the picker (stackFilters+oneColumn — start-aligned,
                 capped to the picker's own width via pickerMaxWidth, matching the
                 dashboard/brokerDetail/fxList "giustificata" pattern). Round 13: each ROW
                 individually needs its own w-full+justify-around too — the OUTER wrapper's cap
                 alone doesn't distribute space to children that don't ALSO stretch to it.
                 Hidden on the correlation tab (F-3b): every filter here narrows
                 `filteredAssets`, which only the grid reads — the lab gets the whole list
                 and keeps its own filters inside its "+". Shown there, they did nothing. -->
            {#if activeTab !== 'correlation'}
                <AssetListFilters
                    {layoutMode}
                    {filtersStacked}
                    maxWidth={pickerMaxWidth}
                    search={searchDraft}
                    onsearchinput={handleSearchInput}
                    bind:showActive={filterShowActive}
                    bind:showInactive={filterShowInactive}
                    {configuredCurrencies}
                    bind:currencies={filterCurrencies}
                    {availableTypes}
                    {typeCounts}
                    bind:types={filterTypes}
                    canReset={hasActiveFilters}
                    onreset={clearFilters}
                />
            {/if}
        {/snippet}

        {#snippet actions({showActionLabels})}
            {#if activeTab === 'correlation'}
                <!-- F-3b (V1) — on the correlation tab the toolbar serves the lab. Abs/% and the
                     chart settings drive the grid's cards, which this tab does not show, so they
                     leave; the sync and the reload act on the lab's selection. The sync is the
                     lab's own modal (prices and the rates that convert them), opened from here so
                     the page has one sync button instead of two side by side. The hints are the
                     buttons' own `help` (rule 13, R2): a rest of the mouse, a long press or Tab. -->
                <Button
                    label={$t('sharedResource.syncSelection')}
                    help={$t('risk.assetSet.syncSelectionHint')}
                    icon={RotateCw}
                    display="auto"
                    hideWord={!showActionLabels}
                    size="sm"
                    tipPosition="bottom"
                    disabled={!labPanel || !labCanSync}
                    bind:element={labSyncButtonEl}
                    data-testid="risk-sync-button"
                    onclick={(event) => {
                        event.stopPropagation();
                        labPanel?.openSync();
                    }}
                />
                <Button
                    label={$t('sharedResource.refreshAll')}
                    help={$t('risk.assetSet.reloadHint')}
                    icon={RefreshCw}
                    display="auto"
                    hideWord={!showActionLabels}
                    size="sm"
                    tipPosition="bottom"
                    disabled={!labPanel}
                    busy={pageBusy.busy}
                    data-busy={pageBusy.busy ? 'true' : 'false'}
                    data-testid="risk-reload-button"
                    onclick={(event) => {
                        event.stopPropagation();
                        dateRange.rollToToday();
                        labPanel?.reload();
                    }}
                />
            {:else}
                <!-- Top-left: ColumnVisibility in table mode, Abs/% toggle in grid mode -->
                {#if viewMode === 'list'}
                    <ColumnVisibilityToggle tableRef={liveTableRefs[0]} additionalTableRefs={liveTableRefs.slice(1)} showLabel={showActionLabels} />
                {:else}
                    <!-- The cards' view (Y-40): absolute, percent, rolling return -->
                    <!-- Each segment names itself (a rest of the mouse, a long press, Tab); the % is its short word. -->
                    <ButtonGroup label={$t('assets.chartView')} class="w-full" data-testid="assets-global-view" data-view={globalPrimaryView}>
                        <Button
                            label={$t('chart.showAbsolute')}
                            icon={ChartLine}
                            display="icon"
                            size="sm"
                            class="flex-1"
                            tipPosition="bottom"
                            pressed={globalPrimaryView === 'absolute'}
                            data-testid="assets-global-view-absolute"
                            onclick={(event) => {
                                event.stopPropagation();
                                handleListPrimaryView('absolute');
                            }}
                        />
                        <Button
                            label={$t('chart.showPercentage')}
                            shortLabel="%"
                            size="sm"
                            class="flex-1"
                            tipPosition="bottom"
                            pressed={globalPrimaryView === 'percentage'}
                            data-testid="assets-global-view-percentage"
                            onclick={(event) => {
                                event.stopPropagation();
                                handleListPrimaryView('percentage');
                            }}
                        />
                        <Button
                            label={$t('signals.riskRollingReturn.name')}
                            icon={CalendarSync}
                            display="icon"
                            size="sm"
                            class="flex-1"
                            tipPosition="bottom"
                            pressed={globalPrimaryView === 'calendar-return'}
                            data-testid="assets-global-view-calendar-return"
                            onclick={(event) => {
                                event.stopPropagation();
                                handleListPrimaryView('calendar-return');
                            }}
                        />
                    </ButtonGroup>
                {/if}
                <!-- Settings, Sync All, Refresh All. Each says what it does in its own `help` (Y5-F1; rule 13, R2): a
                     rest of the mouse, a long press or Tab; the name joins it while the word is hidden. -->
                <Button
                    label={$t('sharedResource.settings')}
                    help={$t('sharedResource.settingsHint')}
                    icon={Settings}
                    display="auto"
                    hideWord={!showActionLabels}
                    size="sm"
                    class="w-full"
                    tipPosition="bottom"
                    data-testid="assets-chart-settings-button"
                    onclick={(event) => {
                        event.stopPropagation();
                        handleGlobalSettings();
                    }}
                />
                <Button
                    label={$t('sharedResource.syncAll')}
                    help={$t('sharedResource.syncAllHint')}
                    icon={RotateCw}
                    display="auto"
                    hideWord={!showActionLabels}
                    size="sm"
                    class="w-full"
                    tipPosition="bottom"
                    bind:element={syncAllButtonEl}
                    data-testid="assets-sync-all-button"
                    onclick={(event) => {
                        event.stopPropagation();
                        listActions.handleSyncAllAssets();
                    }}
                />
                <Button
                    label={$t('sharedResource.refreshAll')}
                    help={$t('sharedResource.refreshAllHint')}
                    icon={RefreshCw}
                    display="auto"
                    hideWord={!showActionLabels}
                    size="sm"
                    class="w-full"
                    tipPosition="bottom"
                    busy={pageBusy.busy}
                    data-busy={pageBusy.busy ? 'true' : 'false'}
                    data-testid="assets-refresh-button"
                    onclick={(event) => {
                        event.stopPropagation();
                        dateRange.rollToToday();
                        for (const a of assets) invalidateAssetPrices(a.id);
                        rearmMaxPendingBeforeReload();
                        void pageBusy.track('assets-refresh', async () => {
                            await rereadCatalogueRows();
                            await fetchAllPriceData();
                        });
                        invalidateFxRoutes();
                        void loadFxPairSlugs();
                        live.pollNow();
                    }}
                />
            {/if}
        {/snippet}
    </PageToolbar>

    <!-- Content -->
    {#if activeTab === 'correlation'}
        {#if loading}
            <div class="bg-lf-card rounded-xl shadow-sm shadow-lf-shadow-card p-12 text-center border border-lf-subtle">
                <RefreshCw class="text-lf-link animate-spin mx-auto" size={32} />
            </div>
        {:else if error}
            <div class="bg-lf-danger-soft border border-lf-danger-line rounded-xl p-6 text-center">
                <p class="text-lf-danger-on-soft">{error}</p>
            </div>
        {:else}
            <AssetSetRiskPanel
                bind:this={labPanel}
                bind:canSync={labCanSync}
                onfitperiod={(range) => {
                    // A period set by code must switch the preset of the picker off by hand:
                    // activePreset is bound to it, and would keep the old badge lit.
                    dateRange.activePreset = null;
                    dateRange.onDateRangeChange(range.start, range.end);
                }}
                {assets}
                {dateStart}
                {dateEnd}
                targetCurrency={$defaultDisplayCurrency}
                onsynced={async () => {
                    for (const asset of assets) invalidateAssetPrices(asset.id);
                    rearmMaxPendingBeforeReload();
                    await fetchAllPriceData();
                }}
            />
        {/if}
    {:else if loading}
        <div class="bg-lf-card rounded-xl shadow-sm shadow-lf-shadow-card p-12 text-center border border-lf-subtle">
            <div class="inline-flex items-center justify-center w-16 h-16 bg-lf-selected rounded-full mb-4">
                <RefreshCw class="text-lf-link animate-spin" size={32} />
            </div>
            <p class="text-lf-muted">{$t('common.loading')}</p>
        </div>
    {:else if error}
        <div class="bg-lf-danger-soft border border-lf-danger-line rounded-xl p-6 text-center">
            <p class="text-lf-danger-on-soft">{error}</p>
            <Button label={$t('common.retry')} variant="danger-solid" class="mt-3" onclick={() => loadAssets()} />
        </div>
    {:else if filteredAssets.length === 0}
        <!-- Empty state -->
        <div class="bg-lf-card rounded-xl shadow-sm shadow-lf-shadow-card p-12 text-center border border-lf-subtle">
            <div class="inline-flex items-center justify-center w-16 h-16 bg-lf-selected rounded-full mb-4">
                <BarChart3 class="text-lf-link" size={32} />
            </div>
            {#if assets.length === 0}
                <h3 class="text-lg font-semibold text-lf-secondary mb-2">{$t('assets.empty.noAssets')}</h3>
                <p class="text-lf-muted mb-4">{$t('assets.empty.noAssetsDesc')}</p>
                <Button label={$t('assets.modal.title')} icon={Plus} variant="primary" bind:element={emptyAddButtonEl} onclick={listActions.handleAddAsset} />
            {:else}
                <h3 class="text-lg font-semibold text-lf-secondary mb-2">{$t('common.noMatchesTitle')}</h3>
                <p class="text-lf-muted">{$t('assets.empty.noMatchesDesc')}</p>
            {/if}
        </div>
    {:else if viewMode === 'grid'}
        <!-- Grid View — F15: three usage panels (yours / other users' / under analysis) -->
        <div class="space-y-6">
            {#each assetPanels as panel (panel.id)}
                {#if panel.items.length > 0}
                    <section data-testid="assets-panel-{panel.id}">
                        <header class="mb-2 px-1">
                            <h2 class="text-sm font-semibold text-lf-secondary">
                                {$t(`assets.panels.${panel.id}`)} <span class="text-lf-muted font-normal">({panel.items.length})</span>
                            </h2>
                            <p class="text-[11px] text-lf-muted">{$t(`assets.panels.${panel.id}Hint`)}</p>
                        </header>
                        <div class="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
                            {#each panel.items as asset (asset.id)}
                                <AssetCard
                                    asset={{
                                        id: asset.id,
                                        display_name: asset.display_name,
                                        currency: asset.currency,
                                        icon_url: asset.icon_url,
                                        asset_type: asset.asset_type,
                                        provider_code: asset.provider_code,
                                        active: asset.active,
                                    }}
                                    txCount={asset.tx_count_visible ?? 0}
                                    livePrice={live.prices.get(asset.id)?.value ?? asset.lastPrice ?? null}
                                    livePriceDirection={live.prices.get(asset.id)?.direction ?? 'neutral'}
                                    deltaPercent={period.rangeDeltaOf(asset.id)?.pct ?? null}
                                    deltaAbs={period.rangeDeltaOf(asset.id)?.abs ?? null}
                                    deltaSince={period.rangeDeltaOf(asset.id)?.referenceDate ?? null}
                                    dateStart={urlDateStart}
                                    dateEnd={urlDateEnd}
                                    primaryView={cardPrimaryView(asset.id)}
                                    onprimaryviewchange={handleCardPrimaryView}
                                    calendarReturn={cardPrimaryView(asset.id) === 'calendar-return' ? cardCalendarReturn(asset.id) : undefined}
                                    calendarOverlaySignals={cardPrimaryView(asset.id) === 'calendar-return' ? cardCalendarOverlays(asset.id) : []}
                                    chartSettings={getSettingsForPair(`asset-${asset.id}`, 'assets')}
                                    renderSignals={(chartData, vm) => getRenderedSignals(asset.id, chartData, vm)}
                                    chartData={asset.chartData}
                                    baseValue={asset.base?.value ?? null}
                                    resolution={asset.resolution}
                                    onplotwidth={handlePlotWidth}
                                    loading={asset.loadingPrices}
                                    syncing={listActions.syncingAssetIds.has(asset.id)}
                                    onsync={listActions.handleSyncAsset}
                                    onrefresh={listActions.handleRefreshAsset}
                                    ondelete={listActions.handleDeleteAsset}
                                    onmerge={listActions.handleMergeAsset}
                                    onsettings={handleCardSettings}
                                />
                            {/each}
                        </div>
                    </section>
                {/if}
            {/each}
        </div>
    {:else}
        <!-- Table View — F15 round-2: three stacked tables (yours / other users' /
             watched). Column widths, order and visibility stay in sync across the
             three (width via mirrorColumnResize, order/visibility via the toggle's
             additionalTableRefs); pagination is independent per table. Their pagers rise above the page's fixed selection
             panel while it shows (Q-SEL-7, `--lf-pager-lift`); a dialog is not in here. -->
        <div class="space-y-6" style="--lf-pager-lift: var(--lf-selbar-space, 0px)">
            {#each assetPanels as panel (panel.id)}
                {#if panel.items.length > 0}
                    <section data-testid="assets-table-panel-{panel.id}">
                        <header class="mb-2 px-1">
                            <h2 class="text-sm font-semibold text-lf-secondary">
                                {$t(`assets.panels.${panel.id}`)} <span class="text-lf-muted font-normal">({panel.items.length})</span>
                            </h2>
                            <p class="text-[11px] text-lf-muted">{$t(`assets.panels.${panel.id}Hint`)}</p>
                        </header>
                        <AssetTable
                            registerTable={registerPanelTable}
                            data={tableRows.filter((r) => r.txScope === panel.id)}
                            loading={false}
                            visiblePeriods={period.visiblePeriods}
                            livePriceMap={live.prices}
                            riskFigures={period.riskFigures}
                            dateStart={urlDateStart}
                            dateEnd={urlDateEnd}
                            storageKey="assetsTable-{panel.id}"
                            browseSegment={panel.id}
                            onedit={listActions.handleEditAsset}
                            onsync={listActions.handleSyncAsset}
                            onrefresh={listActions.handleRefreshAsset}
                            ondelete={listActions.handleDeleteAsset}
                            onmerge={listActions.handleMergeAsset}
                            onColumnResize={(colId, w) => mirrorColumnResize(panel.id, colId, w)}
                            {clearSelectionToken}
                            onselectionchange={(rows) => {
                                panelSelections = {...panelSelections, [panel.id]: rows};
                            }}
                        />
                    </section>
                {/if}
            {/each}
        </div>
    {/if}
</div>

<AssetBrowseOrder view={viewMode} panels={assetPanels} />
<!-- Chart Settings Modal (D4) -->
<ChartSettingsModal
    axisContext={settingsTargetId ? (assets.find((asset) => asset.id === Number(settingsTargetId))?.currency ?? '—') : $t('common.preview')}
    axisDomain="asset"
    open={settingsModalOpen}
    mode={settingsTargetId ? 'pair' : 'global'}
    {signalDefinitions}
    {signalBackendError}
    onretrySignalBackend={retryBackendSignals}
    backendPreviewSignalResolver={settingsTargetId ? resolveSettingsBackendPreview : undefined}
    backendPreviewLiveResolver={resolveGlobalBackendPreview}
    onclose={() => {
        settingsModalOpen = false;
        settingsTargetId = null;
    }}
    onsave={handleSettingsSave}
    settings={settingsForModal}
    pairData={settingsTargetId ? assets.find((a) => a.id === Number(settingsTargetId))?.chartData : undefined}
    availablePairs={fxPairSlugs}
    availableAssets={assets.map((a) => ({id: a.id, display_name: a.display_name, icon_url: a.icon_url, asset_type: a.asset_type, currency: a.currency, is_benchmark: a.is_benchmark}))}
    signalSources={settingsSignalSources}
    calendarRangeDays={calendarReturnRangeDays(dateStart, dateEnd)}
    calendarPreviewResolver={resolveCalendarPreview}
/>

<!-- The windows of the actions: delete, sync, create and edit, merge, bulk edit -->
<AssetListDialogs actions={listActions} dateStart={syncDateStart} {dateEnd} />
