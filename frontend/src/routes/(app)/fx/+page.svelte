<script lang="ts">
    /**
     * FX Rates List Page
     *
     * Displays all configured FX pairs as cards with mini charts.
     * Features: currency filter (SearchSelect), unified date range picker with presets,
     * global abs/% slider toggle, Sync All, Refresh All, Add Pair.
     */
    import {onDestroy, onMount} from 'svelte';
    import {goto} from '$app/navigation';
    import {_} from '$lib/i18n';
    import {get} from 'svelte/store';
    import {zodiosApi} from '$lib/api';
    import {getStart, getEnd, setDateRange, resolveDateSentinel, isMaxSentinel} from '$lib/stores/dateRangeStore.svelte';
    import {ArrowLeftRight, CalendarSync, ChartLine, Coins, Plus, RefreshCw, RotateCw, Settings, Trash2, X} from 'lucide-svelte';
    import Button from '$lib/components/ui/button/Button.svelte';
    import ButtonGroup from '$lib/components/ui/button/ButtonGroup.svelte';
    import PageBackButton from '$lib/components/layout/PageBackButton.svelte';
    import FxCard from '$lib/features/fx/FxCard.svelte';
    import type {FxRow} from '$lib/features/fx/FxTable.svelte';
    import FxTable from '$lib/features/fx/FxTable.svelte';
    import FxPairAddModal from '$lib/features/fx/FxPairAddModal.svelte';
    import FxSyncModal from '$lib/features/fx/FxSyncModal.svelte';
    import ChartSettingsModal from '$lib/features/signals/components/ChartSettingsModal.svelte';
    import {ConfirmModal} from '$lib/components/table';
    import DateRangePicker from '$lib/components/ui/date/DateRangePicker.svelte';
    import ViewModeToggle from '$lib/components/ui/ViewModeToggle.svelte';
    import ColumnVisibilityToggle from '$lib/components/table/ColumnVisibilityToggle.svelte';
    import type {BulkAction} from '$lib/components/table/types';
    import {CurrencySearchSelect} from '$lib/components/ui/select';
    import {type ChartPrimaryView, type ChartSettings, effectiveCalendarReturnWindow, getGlobalSettings, getSettingsForPair, getSettingsVersion, setGlobalSettings, setItemPrimaryView, setPairSettings, setScopePrimaryView} from '$lib/stores/chartSettingsStore.svelte';
    import {CALENDAR_RETURN_INSTANCE_ID, emptyCalendarReturnView, extractCalendarReturnView, type CalendarReturnView} from '$lib/features/signals/calendarReturn';
    import {calendarReturnRangeDays, calendarReturnWindowDays} from '$lib/components/charts/calendarReturnWindow';
    import {formatSignalProblem} from '$lib/features/signals/components/chartSignalsHelpers';
    import {DEFAULT_COMPACT_PLOT_WIDTH_PX} from '$lib/components/charts/timeSeriesAggregation';
    import {buildFxCalendarQuery, estimateFxCalendarDays, fxCalendarRequest, type FxCalendarCardInput, type FxCalendarEntry} from '$lib/utils/reducedFxQuery';
    import {MIN_START, sendBulkBatches} from '$lib/api/bulkBatches';
    import {buildListAssetComparisonQuery, estimateListAssetDays, listAssetComparisonViews, type ListAssetEntry} from '$lib/features/signals/crossTypeCalendar';
    import {askMissing, forgetCalendarConversions, forgetComparedAssetReturns, splitHeldComparedAssets, splitHeldConversions} from '$lib/features/signals/calendarReturnAnswers';
    import {firstDateOf, forgetFirstDate, isFirstDateKnown, rememberFirstDate, rememberNoSeries} from '$lib/stores/firstSeriesDates';
    import {onPricesCaughtUp} from '$lib/features/price-refresh/onPricesCaughtUp';
    import {comparisonTargetFromStore, ensureComparisonSeries} from '$lib/features/signals/comparisonSeries';
    import {countedQueue} from '$lib/features/signals/countedQueue';
    import {comparisonTargetIds} from '$lib/utils/reducedPriceQuery';
    import {todayIso} from '$lib/utils/dateOnly';
    import {buildBackendSignalRequestPlan, getLocalSignalDefinitions, mapSignalInstanceResults, SignalResultState, type RenderedSignal, type SignalConfig, type SignalDefinition, type SignalInstanceResult} from '$lib/features/signals';
    import {fxPointToLineDataPoint, renderBackendResults, renderCalendarComparisons, renderCalendarPairComparisons, renderLocalSignals, type SignalDataSources} from '$lib/features/signals/chartSignalRendering';
    import type {LineDataPoint} from '$lib/components/charts/LineChart.svelte';
    import {asFxSyncBusy, fxSyncBusyFor, fxSyncBusyText, guardedFxSync} from '$lib/features/fx/fxSyncGuard.svelte';
    import {createPairSlug, type FxDataPoint, type FxPairConfig, getFxStore, invalidateAllFxStores, loadFxRatesAndSignalsBulk, removeFxStore} from '$lib/features/fx/fxStoreRegistry';
    import {bulkRefusalMessage} from '$lib/api/bulkRefusal';
    import {hasStoredPointInRange} from '$lib/utils/sync/syncHelpers';
    import {fetchFxPeriodChanges, PeriodChangesLedger, visiblePeriodColumns, type PeriodDeltas, type PeriodSpec} from '$lib/utils/periodChanges';
    import type {RangeDelta} from '$lib/utils/rangeChange';
    import {isCardInverted} from '$lib/features/fx/fxCardInversionStore';
    import {toasts} from '$lib/stores/app/toastStore.svelte';
    import {notify} from '$lib/stores/app/notify.svelte';
    import {withRequestId} from '$lib/api/requestIdMessage';
    import {pageBusy} from '$lib/stores/app/pageBusy.svelte';
    import {getCurrencyGraph} from '$lib/stores/currencyGraphStore';
    import {getCurrencyInfo} from '$lib/stores/reference/currencyStore';
    import {loadAssetCatalogue, markAssetCatalogueStale} from '$lib/stores/reference/assetStore';
    import {formatProviderText, formatSyncDetail} from '$lib/utils/providerHelpers';
    import {buildFxSyncToast} from '$lib/utils/sync/syncToastHelpers';
    import PageToolbar from '$lib/components/ui/toolbar/PageToolbar.svelte';
    import {gotoDateRange} from '$lib/utils/url/dateRangeUrl';
    import {fetchFxRoutes, invalidateFxRoutes} from '$lib/stores/reference/fxRoutesStore';
    import {signalCatalogStore} from '$lib/features/signals/signalCatalogStore.svelte';
    import {guideAnchor, guideAnchors} from '$lib/features/onboarding/guideAnchors.svelte';
    import {onboardingGuide} from '$lib/features/onboarding/onboardingGuide.svelte';
    import {getClientSessionGeneration, isClientSessionCurrent} from '$lib/stores/app/clientSession';
    import type {FxPairSyncCompleteDetail} from '$lib/services/fxCreationSync';
    import DocsLink from '$lib/components/ui/DocsLink.svelte';

    // =========================================================================
    // Types
    // =========================================================================

    interface FxPairState {
        config: FxPairConfig;
        data: FxDataPoint[];
        loading: boolean;
    }

    // =========================================================================
    // State
    // =========================================================================

    let pairs = $state<FxPairState[]>([]);
    let pageAlive = true;
    onDestroy(() => {
        pageAlive = false;
    });
    let loading = $state(true);

    // The add and sync Buttons are the guide's anchors of their steps: a component takes no action, so each registers
    // its own element (the target is the button itself, with its test id).
    let addPairButton = $state<HTMLElement | undefined>(undefined);
    let addFirstPairButton = $state<HTMLElement | undefined>(undefined);
    let syncAllButton = $state<HTMLElement | undefined>(undefined);
    $effect(() => {
        if (addPairButton) return guideAnchors.register('fx.page.add', addPairButton);
    });
    $effect(() => {
        if (addFirstPairButton) return guideAnchors.register('fx.add', addFirstPairButton);
    });
    $effect(() => {
        if (syncAllButton) return guideAnchors.register('fx.page.sync', syncAllButton);
    });
    let error = $state<string | null>(null);

    // Filters
    let filterCurrency1 = $state('');
    let filterCurrency2 = $state('');
    // Date range — global store is source of truth; URL seeds only on fresh page load.
    // dateStart/dateEnd are ALWAYS a concrete, resolved date (sentinels resolved immediately)
    // — used everywhere internally (queries, cache, URLs). displayDateStart is the ONLY
    // thing bound to the picker; it shows the literal "min" sentinel (pending label) until
    // the real earliest date is extracted from a backend response (see fetchAllPairData).
    let dateStart = $state(resolveDateSentinel(getStart()));
    let dateEnd = $state(resolveDateSentinel(getEnd()));
    const initialIsMaxPending = isMaxSentinel(getStart());
    let isMaxPending = $state(initialIsMaxPending);
    // Seeded from the plain `initialIsMaxPending`/`dateStart`'s initial value above (not from
    // the isMaxPending/dateStart $state bindings) to avoid a state_referenced_locally warning —
    // displayDateStart is manually resynced elsewhere and bound bidirectionally to
    // DateRangePicker, so it's intentionally NOT a pure $derived of dateStart/isMaxPending.
    let displayDateStart = $state(initialIsMaxPending ? 'min' : resolveDateSentinel(getStart()));
    let activePreset: any = $state(initialIsMaxPending ? 'MAX' : null);

    /**
     * Sentinel-aware values for building URLs (own history + cross-page nav
     * links). While "All" is the active selection, these stay "min"/"max"
     * (generic) instead of a concrete resolved date, for the lifetime of the
     * selection — not just until the real date is resolved.
     */
    let urlDateStart = $derived(activePreset === 'MAX' ? 'min' : dateStart);
    let urlDateEnd = $derived(activePreset === 'MAX' ? 'max' : dateEnd);
    let syncDateStart = $derived(activePreset === 'MAX' ? 'min' : dateStart);

    // The view of the FX cards (Y-40): the list's, saved with the chart settings, which the top bar sets for every card; a
    // card's button keeps its own (V-1 a, V-3 a). The FX list opens on absolute rates.
    let globalPrimaryView = $derived.by((): ChartPrimaryView => {
        void getSettingsVersion();
        return getGlobalSettings('fx').primaryView;
    });
    /** The rolling return of each card in that view, and its compared pairs' by signal id (Y-40), by pair. */
    let calendarBySlug = $state(new Map<string, {own: CalendarReturnView; targets: Map<string, CalendarReturnView>}>());
    /** The last request of each card's rolling return: an older answer arriving later is dropped. */
    const calendarRequestOfSlug = new Map<string, number>();
    let calendarRequestSeq = 0;
    /** FB-11 follow-up: the rolling return of the assets each card in that view compares, by asset id, by pair. */
    let calendarAssetsBySlug = $state(new Map<string, Map<number, CalendarReturnView>>());
    const calendarAssetRequestOfSlug = new Map<string, number>();
    let calendarAssetSeq = 0;
    let calendarAssetsLoading = $state(0);
    let refreshing = $state(false);

    // View mode (grid/list)
    let viewMode = $state<'grid' | 'list'>('grid');
    let fxTableComponent: FxTable | undefined = $state(undefined);
    let selectedFxRows = $state<FxRow[]>([]);
    let syncModalPairs = $state<string[]>([]);

    // Delete (single)
    let deleteDialogOpen = $state(false);
    let deletingPair = $state<{base: string; quote: string; slug: string} | null>(null);
    let deleteLoading = $state(false);

    // Delete (bulk)
    let bulkDeleteDialogOpen = $state(false);
    let deletingPairs = $state<Array<{base: string; quote: string; slug: string}>>([]);
    let bulkDeleteLoading = $state(false);
    let bulkFxDeleteResults = $state<{label: string; success: boolean; detail?: string}[]>([]);

    // Modals
    let addModalOpen = $state(false);
    let fxTourPreview = $state(false);
    let syncModalOpen = $state(false);
    /** The sync dialog's pairs whose shown rates hold a stored row in its range (C-66): the dialog warns that the sync
     * replaces them. */
    let syncModalWithData = $derived.by(() => {
        if (!syncModalOpen) return [];
        const targets = new Set(syncModalPairs);
        const withData: string[] = [];
        for (const p of pairs) {
            const id = `${p.config.base}-${p.config.quote}`;
            if (targets.has(id) && hasStoredPointInRange(getFxStore(p.config.slug).getRange(dateStart, dateEnd).data, syncDateStart, dateEnd)) withData.push(id);
        }
        return withData;
    });
    let settingsModalOpen = $state(false);
    /** Slug of the pair currently being configured via per-card ⚙️ (null = global) */
    let settingsTargetSlug = $state<string | null>(null);
    /** Settings to pass to the modal (global or pair-specific) */
    let settingsForModal = $derived(settingsTargetSlug ? getSettingsForPair(settingsTargetSlug, 'fx') : getGlobalSettings('fx'));
    let settingsAxisContext = $derived.by(() => {
        if (!settingsTargetSlug) return $_('common.preview');
        const pair = pairs.find((item) => item.config.slug === settingsTargetSlug);
        if (!pair) return settingsTargetSlug.replace('-', '/');
        return isCardInverted(settingsTargetSlug) ? `${pair.config.quote}/${pair.config.base}` : `${pair.config.base}/${pair.config.quote}`;
    });
    let signalDefinitions = $state<SignalDefinition[]>([]);
    let signalResultsByPair = $state(new Map<string, SignalInstanceResult[]>());
    let signalCatalogFailed = $state(false);
    let signalRequestFailed = $state(false);
    const signalResultStates = new Map<string, SignalResultState>();
    let signalBackendError = $derived(signalCatalogFailed ? $_('chartSettings.signalCatalogUnavailable') : signalRequestFailed ? $_('chartSettings.signalResultsUnavailable') : null);

    // Asset list for cross-domain signal selection (loaded lazily)
    let availableAssetsList = $state<Array<{id: number; display_name: string; icon_url?: string | null; asset_type?: string | null; currency?: string | null; is_benchmark?: boolean}>>([]);

    // Filter bar adaptive layout is now owned by PageToolbar (shared with dashboard/broker-detail/
    // assets) — see the {#snippet filters}/{#snippet actions} below. Tune live via
    // window.__lfLayouts.fxList.thresholds.<field>.

    /** Mirrors the DateRangePicker's own effective 2-row max-width, so the Currency Filters row
     *  below it can be capped to the SAME pixel value when filtersStacked. MUST start
     *  non-undefined (matches DateRangePicker's own maxWidthTwoRow default, 390) — Svelte
     *  forbids bind:key={undefined} when the child prop has a declared fallback. */
    let pickerMaxWidth = $state<number>(390);

    // =========================================================================
    // Derived
    // =========================================================================

    let signalDefinitionsByType = $derived(new Map(signalDefinitions.map((definition) => [definition.type, definition])));

    // The Δ columns (1D … 5Y): the backend computes them up to the end of the range, both ways, and lists the
    // periods (X-R53). Kept apart from the rate flow. Which answer is kept while several are in flight, the ledger says
    // (X-R60); `periodChangesLoading` copies its `busy`, one-pair requests included.
    let periodSpecs = $state<PeriodSpec[]>([]);
    let periodDeltas = $state<Map<string, {direct: PeriodDeltas; inverse: PeriodDeltas}>>(new Map());
    let periodChangesLoading = $state(false);
    const periodChangesLedger = new PeriodChangesLedger<string>();
    // The Δ over the whole range (the table's Δ Abs and Δ %, the card's), both ways, comes in the same answer (X-R59),
    // kept by a ledger of its own: it belongs to the range's first day too, so a failed request keeps only the values
    // of the same range (`rangeKey`).
    let rangeDeltas = $state<Map<string, {direct: RangeDelta; inverse: RangeDelta}>>(new Map());
    const rangeDeltaLedger = new PeriodChangesLedger<string>();

    /** The identity of a range for the range-Δ ledger: both its days. */
    function rangeKey(start: string, end: string): string {
        return `${start}…${end}`;
    }

    // Which delta periods are visible for the selected date range
    let visiblePeriods = $derived(visiblePeriodColumns(periodSpecs, dateStart, dateEnd));

    // Extract unique currencies from configured pairs for filter dropdown
    let configuredCurrencies = $derived([...new Set(pairs.flatMap((p) => [p.config.base, p.config.quote]))].sort());

    // Allowed currencies for filter 1: if filter 2 is set, only currencies paired with filter 2
    // Exclude the value currently selected in filter 2
    let allowedForFilter1 = $derived((filterCurrency2 ? [...new Set(pairs.filter((p) => p.config.base === filterCurrency2 || p.config.quote === filterCurrency2).flatMap((p) => [p.config.base, p.config.quote]))] : configuredCurrencies).filter((c) => c !== filterCurrency2).sort());

    // Allowed currencies for filter 2: if filter 1 is set, only currencies paired with filter 1
    // Exclude the value currently selected in filter 1
    let allowedForFilter2 = $derived((filterCurrency1 ? [...new Set(pairs.filter((p) => p.config.base === filterCurrency1 || p.config.quote === filterCurrency1).flatMap((p) => [p.config.base, p.config.quote]))] : configuredCurrencies).filter((c) => c !== filterCurrency1).sort());

    // Filtered pairs
    let filteredPairs = $derived(
        pairs.filter((p) => {
            if (!filterCurrency1) return true;
            const fc1 = filterCurrency1.toUpperCase();
            const matchFirst = p.config.base === fc1 || p.config.quote === fc1;
            if (!matchFirst) return false;
            if (!filterCurrency2) return true;
            const fc2 = filterCurrency2.toUpperCase();
            return p.config.base === fc2 || p.config.quote === fc2;
        }),
    );

    // Map to FxRow for table view
    let fxTableRows = $derived<FxRow[]>(
        filteredPairs.map((p) => {
            const changes = periodDeltas.get(`${p.config.base}/${p.config.quote}`);
            const deltas: PeriodDeltas = (isCardInverted(p.config.slug) ? changes?.inverse : changes?.direct) ?? {};
            return {
                slug: p.config.slug,
                base: p.config.base,
                quote: p.config.quote,
                data: p.data,
                manualOnly: p.config.providers.length === 1 && p.config.providers[0].providerCode === 'MANUAL',
                providers: p.config.providers,
                deltas,
                rangeDeltas: rangeDeltas.get(`${p.config.base}/${p.config.quote}`) ?? null,
            };
        }),
    );

    // =========================================================================
    // Lifecycle
    // =========================================================================

    async function loadFxSignalDefinitions(force = false) {
        try {
            signalDefinitions = await signalCatalogStore.load('fx', force);
            signalCatalogFailed = false;
        } catch (catalogError) {
            console.error('Failed to load FX signal catalog:', catalogError);
            signalDefinitions = getLocalSignalDefinitions();
            signalCatalogFailed = true;
        }
    }

    function resultStateForPair(slug: string): SignalResultState {
        let state = signalResultStates.get(slug);
        if (!state) {
            state = new SignalResultState();
            signalResultStates.set(slug, state);
        }
        return state;
    }

    function backendRequestFingerprint(configs: SignalConfig[]): string {
        return JSON.stringify(
            buildBackendSignalRequestPlan(configs, signalDefinitions)
                .requests.map((request) => `${request.signal_code}:${JSON.stringify(request.params ?? {})}`)
                .sort(),
        );
    }

    async function retryBackendSignals() {
        await pageBusy.track('fx-signals-retry', async () => {
            await loadFxSignalDefinitions(true);
            // The rates and the signals only: the Δ columns do not depend on the signals (X-R60).
            await fetchAllPairSeries();
        });
    }

    onMount(async () => {
        // Preload currency graph so provider icons are cached before FxTable renders (E1c fix)
        getCurrencyGraph();
        // The first load holds the page's Refresh button (Y11): the catalog, the pairs, their rates.
        try {
            await pageBusy.track('fx-first-load', async () => {
                await loadFxSignalDefinitions();
                await loadPairSources();
            });
        } finally {
            // Load asset list for cross-domain signal selection; `data-busy` holds until it is in (FB-7d).
            void loadAssetList();
        }
        onboardingGuide.maybeStartContextual('fx_page_guide');
    });

    // =========================================================================
    // Data Loading
    // =========================================================================

    /** `soft` (N-1): a reload after the user's own write keeps the list on screen instead of a spinner. */
    async function loadPairSources(propagateError = false, opts?: {soft?: boolean}) {
        const sessionGeneration = getClientSessionGeneration();
        const current = () => pageAlive && isClientSessionCurrent(sessionGeneration);
        if (!current()) return;
        if (!opts?.soft) loading = true;
        error = null;
        let routesSaid = false;
        try {
            const response = await fetchFxRoutes();
            if (!current()) return;
            const items = response?.items ?? [];

            // Group by unique pair (base/quote)
            const pairMap = new Map<string, FxPairConfig>();
            for (const item of items) {
                const slug = createPairSlug(item.base, item.quote);
                if (!pairMap.has(slug)) {
                    pairMap.set(slug, {
                        base: item.base < item.quote ? item.base : item.quote,
                        quote: item.base < item.quote ? item.quote : item.base,
                        slug,
                        providers: [],
                    });
                }
                const steps = item.chain_steps ?? [];
                const providerCode = item.is_chain ? 'CHAIN:' + steps.map((s) => s.provider).join('+') : steps[0].provider;
                pairMap.get(slug)!.providers.push({
                    providerCode,
                    priority: item.priority,
                    chainSteps: steps,
                });
            }

            // Sort providers by priority
            for (const config of pairMap.values()) {
                config.providers.sort((a, b) => a.priority - b.priority);
            }

            // Initialize pair states
            const previous = opts?.soft ? new Map(pairs.map((p) => [p.config.slug, p])) : null;
            pairs = Array.from(pairMap.values()).map((config) => {
                const kept = previous?.get(config.slug);
                return {
                    config,
                    data: kept?.data ?? getFxStore(config.slug).getAllSorted(),
                    // Born already waiting for wave 2, so the card/row draws its own
                    // skeleton the instant it appears instead of a bare empty chart.
                    // A soft reload keeps a known pair's card as it is (N-1).
                    loading: kept ? kept.loading : true,
                };
            });
        } catch (e: any) {
            if (!current()) return;
            console.error('Failed to load pair sources:', e);
            // A soft reload throws nothing away: a list on screen stays, and wave 2 below asks the rates of its pairs.
            const keepList = opts?.soft === true && pairs.length > 0;
            if (!keepList) error = e?.message || $_('fx.loadFailed');
            // Whoever asked for the failure reports it.
            if (propagateError) throw e;
            if (keepList) notify({name: 'fx.pairs.reload-failed', detail: {}, toast: {variant: 'error', message: withRequestId($_, $_('fx.loadFailed'), e)}});
            routesSaid = keepList;
        } finally {
            if (current()) loading = false;
        }

        // Wave 2 — rates, signals, "All" resolution — deliberately OUTSIDE the
        // `loading` window: routes and rates are two separate calls, so the page
        // renders as soon as the pairs are known and each card fills in on its
        // own (loading={pair.loading}). fetchAllPairData() owns its own errors
        // and clears `loading` on every path.
        // A soft reload is one the user asked for: its unread rates are said, unless the routes' message has just spoken.
        if (current() && !error) await fetchAllPairData(propagateError, false, opts?.soft && !routesSaid ? sayRatesNotReloaded : undefined);
    }

    /**
     * When "All" (MAX) is pending resolution, extract the real earliest date
     * across ALL loaded pairs (global minimum) and update dateStart/
     * displayDateStart. The URL is left untouched — it keeps showing the
     * generic "min"/"max" sentinel (set in handleDateRangeChange) so the
     * "All" selection survives reloads/shares instead of freezing to a
     * specific historical date. No-op once already resolved or if no pair
     * has any rate data yet.
     */
    function resolveMaxStartFromPairs() {
        if (!isMaxPending) return;
        const firstDates = pairs.map((p) => p.data?.[0]?.date).filter((d): d is string => !!d);
        if (firstDates.length === 0) return;
        const oldest = firstDates.reduce((min, d) => (d < min ? d : min));
        // FB-7b: each pair's first day is kept for the session; a pair that starts after the oldest has nothing between, so its
        // store is marked fetched from the oldest and a later look at that range asks nothing
        for (const pair of pairs) {
            const first = pair.data?.[0]?.date;
            if (!first) {
                if (!pair.loading) rememberNoSeries('fx', pair.config.slug);
                continue;
            }
            rememberFirstDate('fx', pair.config.slug, first);
            if (first > oldest) getFxStore(pair.config.slug).markFetched(oldest, first);
        }
        dateStart = oldest;
        displayDateStart = dateStart;
        isMaxPending = false;
    }

    /**
     * FB-7b: «All» still pending and every listed pair's first day already known this session: «All» starts at the oldest of them,
     * as a real day, and the rates come from the stores, never asked from the `min` sentinel again.
     */
    function adoptKnownFirstDays() {
        if (!isMaxPending || pairs.length === 0) return;
        if (pairs.some((pair) => !isFirstDateKnown('fx', pair.config.slug))) return;
        const days = pairs.map((pair) => firstDateOf('fx', pair.config.slug)).filter((day): day is string => day !== undefined);
        if (days.length === 0) return;
        dateStart = days.reduce((min, day) => (day < min ? day : min));
        displayDateStart = dateStart;
        isMaxPending = false;
    }

    /**
     * Counterpart to resolveMaxStartFromPairs(): re-arm "All" resolution
     * before a forced full reload. Once isMaxPending resolves, dateStart
     * freezes at whatever the earliest stored date was AT THAT TIME — a sync
     * "Tutti" that later reaches further into the past would silently not
     * show, because fetchAllPairData() keeps querying the frozen, narrower
     * dateStart. Widening dateStart back to the anchor and re-arming
     * isMaxPending lets resolveMaxStartFromPairs() pick up the new true
     * earliest date once the fresh (wide) query returns.
     */
    function rearmMaxPendingBeforeReload() {
        if (activePreset !== 'MAX') return;
        // FB-7b: a sync, a refresh or a catch-up may have moved a pair's first day: the listed ones are asked again
        for (const pair of pairs) forgetFirstDate('fx', pair.config.slug);
        isMaxPending = true;
        dateStart = resolveDateSentinel('min');
        displayDateStart = 'min';
    }

    /**
     * Rates and signals (the bulk convert, the cache) and the Δ columns (the backend's period changes), together. The
     * signals' retry, a settings change and an inversion ask only the rates and signals (`fetchAllPairSeries`): the Δ
     * columns come both ways and depend on none of them (X-R60).
     */
    async function fetchAllPairData(propagateError = false, silent = false, unread?: (failure: unknown) => void) {
        adoptKnownFirstDays();
        // FB-7b: «All» still to be settled: the Δ over the range needs its first day, which the rates' answers give; asked together,
        // it would be valued from a day nobody knows
        if (isMaxPending) {
            await Promise.all([fetchAllPairSeries(propagateError, silent, unread), fetchCalendarReturns(undefined, silent), fetchComparisonSeries([], silent)]);
            await loadPeriodChanges(silent);
            return;
        }
        await Promise.all([fetchAllPairSeries(propagateError, silent, unread), loadPeriodChanges(silent), fetchCalendarReturns(undefined, silent), fetchComparisonSeries([], silent)]);
    }

    // A price catch-up (the bus's `{kind: 'prices'}`, Y5-1, Z-14b): the rates, the Δ columns, the rolling returns and the compared assets on
    // screen are asked again, in silence — the cards keep their lines, nothing says the page is busy — and outside `pageBusy`: it is not the
    // user's Refresh.
    onMount(() => onPricesCaughtUp(() => (pageAlive ? fetchAllPairData(false, true) : undefined)));

    /** The view a card shows: its own saved one, else the FX list's (Y-40). */
    function cardPrimaryView(slug: string): ChartPrimaryView {
        void getSettingsVersion();
        return getSettingsForPair(slug, 'fx').primaryView;
    }

    /** The top bar (V-3 a): every card takes the view; the cards entering or leaving the rolling return ask it, or drop it. */
    function handleListPrimaryView(view: ChartPrimaryView) {
        const toCalendar = view === 'calendar-return';
        const changed = new Set(pairs.filter((pair) => (cardPrimaryView(pair.config.slug) === 'calendar-return') !== toCalendar).map((pair) => pair.config.slug));
        setScopePrimaryView(view, 'fx');
        if (changed.size > 0) void pageBusy.track('fx-view', () => fetchCalendarReturns(changed));
    }

    /** A card's button (V-1 a): that card keeps the view; entering or leaving the rolling return, it asks it, or drops it. */
    function handleCardPrimaryView(slug: string, view: ChartPrimaryView) {
        const wasCalendar = cardPrimaryView(slug) === 'calendar-return';
        setItemPrimaryView(slug, view, 'fx');
        if (wasCalendar !== (view === 'calendar-return')) void pageBusy.track('fx-view', () => fetchCalendarReturns(new Set([slug])));
    }

    /** The FX pairs a card's `fx-pair` signals compare, the way each shows its pair. */
    function pairTargetsOf(configs: SignalConfig[]): FxCalendarCardInput['pairTargets'] {
        return configs.filter((config) => config.signalType === 'fx-pair' && config.params.pairSlug).map((config) => ({configId: config.id, pairSlug: String(config.params.pairSlug), inverted: Boolean(config.params._inverted)}));
    }

    /** The cards' rolling returns and their compared pairs', by entry, from the answers of a convert request (Y-40). */
    function calendarViewsOf(answers: ReadonlyArray<{batch: {items: readonly FxCalendarEntry[]}; answer: unknown}>) {
        const own = new Map<string, CalendarReturnView>();
        const targets = new Map<string, Map<string, CalendarReturnView>>();
        for (const {batch, answer} of answers) {
            // A request_index is local to the request that carried it: it points into that batch's entries.
            const groups: unknown[] = (answer as {signal_results?: unknown[]})?.signal_results ?? [];
            for (const group of groups) {
                const {request_index: index, signals} = group as {request_index?: number; signals?: unknown};
                const entry = typeof index === 'number' ? batch.items[index] : undefined;
                if (!entry) continue;
                const view = extractCalendarReturnView(signals, CALENDAR_RETURN_INSTANCE_ID);
                if (entry.role === 'card') own.set(entry.cardSlug, view);
                else if (entry.configId) {
                    if (!targets.has(entry.cardSlug)) targets.set(entry.cardSlug, new Map());
                    targets.get(entry.cardSlug)!.set(entry.configId, view);
                }
            }
        }
        return {own, targets};
    }

    /**
     * The rolling return of the cards in that view (Y-40), with their compared pairs', from the backend's sampled
     * conversions (Z-29fx, `utils/reducedFxQuery.ts`); the cards in another view drop theirs. `only` limits it to some cards.
     * The conversions' rates are not the cards' daily rates: they never reach the FX stores.
     */
    async function fetchCalendarReturns(only?: ReadonlySet<string>, silent = false) {
        await Promise.all([fetchOwnCalendarReturns(only, silent), fetchCalendarAssets(only)]);
    }

    /**
     * FB-11 follow-up: the rolling return of the assets the cards in that view compare, asked of `POST /assets/prices/query` in
     * one request for the whole list (a round per repeat of an asset over another window, and the batches the caps need), as the
     * FX detail asks them: no prices, no events, the asset's own currency, and no filter on the assets the Assets page lists.
     * Never throws: a failure marks each compared asset `error`; an answer the page has moved past, or a session that ended, is dropped.
     */
    async function fetchCalendarAssets(only?: ReadonlySet<string>) {
        void getSettingsVersion();
        const sessionGeneration = getClientSessionGeneration();
        const requestId = ++calendarAssetSeq;
        const rangeDays = calendarReturnRangeDays(dateStart, dateEnd);
        const cards: Array<{cardKey: string; start: string; end: string; windowDays: number; assetIds: number[]}> = [];
        const next = new Map(calendarAssetsBySlug);
        for (const pair of pairs) {
            const slug = pair.config.slug;
            if (only && !only.has(slug)) continue;
            const settings = getSettingsForPair(slug, 'fx');
            const assetIds = settings.primaryView === 'calendar-return' ? comparisonTargetIds(settings.signals, 0) : [];
            if (assetIds.length === 0) {
                next.delete(slug);
                continue;
            }
            calendarAssetRequestOfSlug.set(slug, requestId);
            cards.push({cardKey: slug, start: isMaxPending ? MIN_START : dateStart, end: dateEnd, windowDays: calendarReturnWindowDays(effectiveCalendarReturnWindow(settings, rangeDays)) ?? 30, assetIds});
        }
        calendarAssetsBySlug = next;
        if (cards.length === 0) return;

        // What the session already holds is drawn at once; only the rest is asked.
        const split = splitHeldComparedAssets(buildListAssetComparisonQuery(cards));
        const settle = (byCard: Map<string, Map<number, CalendarReturnView>>) => {
            if (sessionGeneration !== getClientSessionGeneration() || !isClientSessionCurrent(sessionGeneration)) return;
            const settled = new Map(calendarAssetsBySlug);
            for (const card of cards) {
                if (calendarAssetRequestOfSlug.get(card.cardKey) !== requestId) continue;
                const views = new Map(card.assetIds.map((assetId) => [assetId, emptyCalendarReturnView('error')]));
                for (const [assetId, view] of byCard.get(card.cardKey) ?? []) views.set(assetId, view);
                settled.set(card.cardKey, views);
            }
            calendarAssetsBySlug = settled;
        };
        if (split.missing.length === 0) {
            settle(listAssetComparisonViews(split.held));
            return;
        }
        calendarAssetsLoading += 1;
        try {
            const today = todayIso();
            const rounds = new Map<number, ListAssetEntry[]>();
            for (const entry of split.missing) rounds.set(entry.round, [...(rounds.get(entry.round) ?? []), entry]);
            const answers: Array<{entries: readonly ListAssetEntry[]; answer: unknown}> = [];
            for (const roundEntries of rounds.values()) {
                const outcome = await sendBulkBatches(
                    roundEntries,
                    (entry) => estimateListAssetDays(entry, today),
                    (batch) => zodiosApi.query_prices_bulk_api_v1_assets_prices_query_post(batch.map((entry) => entry.item)),
                );
                if (outcome.failed) console.error('Failed to fetch the compared assets of the cards:', outcome.error);
                answers.push(...outcome.answers.map(({batch, answer}) => ({entries: batch.items, answer})));
            }
            if (pageAlive && isClientSessionCurrent(sessionGeneration)) split.keep(answers);
            settle(listAssetComparisonViews([...split.held, ...answers]));
        } catch (requestError) {
            console.error('Failed to fetch the compared assets of the cards:', requestError);
            settle(listAssetComparisonViews(split.held));
        } finally {
            calendarAssetsLoading -= 1;
        }
    }

    async function fetchOwnCalendarReturns(only?: ReadonlySet<string>, silent = false) {
        const sessionGeneration = getClientSessionGeneration();
        const current = () => pageAlive && isClientSessionCurrent(sessionGeneration);
        if (!current()) return;
        const rangeDays = calendarReturnRangeDays(dateStart, dateEnd);
        const next = new Map(calendarBySlug);
        const cards: FxCalendarCardInput[] = [];
        const requestId = ++calendarRequestSeq;
        for (const pair of pairs) {
            const slug = pair.config.slug;
            if (only && !only.has(slug)) continue;
            const settings = getSettingsForPair(slug, 'fx');
            if (settings.primaryView !== 'calendar-return') {
                next.delete(slug);
                continue;
            }
            const windowDays = calendarReturnWindowDays(effectiveCalendarReturnWindow(settings, rangeDays)) ?? 30;
            cards.push({slug, base: pair.config.base, quote: pair.config.quote, inverted: isCardInverted(slug), plotWidthPx: DEFAULT_COMPACT_PLOT_WIDTH_PX, start: isMaxPending ? MIN_START : dateStart, end: dateEnd, windowDays, pairTargets: pairTargetsOf(settings.signals)});
            calendarRequestOfSlug.set(slug, requestId);
        }
        // What the session already holds is drawn at once; only the rest is asked, a card and its compared pairs together.
        const split = splitHeldConversions(
            buildFxCalendarQuery(cards),
            (entry) => entry.request,
            (entry) => entry.group,
        );
        const asked = new Set(split.missing.map((entry) => entry.cardSlug));
        const askedCards = cards.filter((card) => asked.has(card.slug));
        for (const card of cards) {
            // While the new return loads, the old one stays on screen. A silent reload (a catch-up) keeps its state as well: the page does not say busy.
            const previous = next.get(card.slug);
            const state = asked.has(card.slug) && !(silent && previous) ? 'loading' : (previous?.own.state ?? 'idle');
            next.set(card.slug, {own: {...(previous?.own ?? emptyCalendarReturnView()), state}, targets: previous?.targets ?? new Map()});
        }
        calendarBySlug = next;
        if (cards.length === 0) return;

        const settle = (settling: readonly FxCalendarCardInput[], views: ReturnType<typeof calendarViewsOf> | null) => {
            const settled = new Map(calendarBySlug);
            for (const card of settling) {
                const previous = settled.get(card.slug);
                if (!previous || calendarRequestOfSlug.get(card.slug) !== requestId) continue;
                const own = views?.own.get(card.slug);
                settled.set(card.slug, own ? {own, targets: views?.targets.get(card.slug) ?? new Map()} : {own: {...previous.own, state: 'error'}, targets: previous.targets});
            }
            calendarBySlug = settled;
        };
        settle(
            cards.filter((card) => !asked.has(card.slug)),
            calendarViewsOf(split.held.map(({entries, answer}) => ({batch: {items: entries}, answer}))),
        );
        if (askedCards.length === 0) return;
        const today = todayIso();
        try {
            const outcome = await sendBulkBatches(
                split.missing,
                (entry) => estimateFxCalendarDays(entry, today),
                (batch) => zodiosApi.convert_currency_bulk_api_v1_fx_currencies_convert_post(batch.map((entry) => entry.request)),
                {groupOf: (entry) => entry.group},
            );
            if (!current()) return;
            split.keep(outcome.answers.map(({batch, answer}) => ({entries: batch.items, answer})));
            settle(askedCards, calendarViewsOf(outcome.answers));
            if (outcome.failed) {
                console.error('Failed to fetch the FX rolling returns:', outcome.error);
                const refusal = bulkRefusalMessage(outcome.error, $_);
                if (refusal !== null) toasts.error(refusal);
            }
        } catch (requestError) {
            if (!current()) return;
            console.error('Failed to fetch the FX rolling returns:', requestError);
            settle(askedCards, null);
        }
    }

    function translateCalendarProblem(key: string, values?: Record<string, string | number>): string {
        return values ? $_(key, {values}) : $_(key);
    }

    /** A card's rolling return, with the detail's message when the backend has none (V-7 a). */
    function cardCalendarReturn(slug: string) {
        const view = calendarBySlug.get(slug)?.own ?? emptyCalendarReturnView('loading');
        const problemMessage = view.problem ? formatSignalProblem(view.problem, translateCalendarProblem, (field) => $_(`signals.dataFields.${field}`)) : view.state === 'error' ? $_('chartSettings.signalResultsUnavailable') : null;
        return {state: view.state, points: view.points, problemCode: view.problem?.code ?? null, problemMessage};
    }

    /** A card's compared pairs in the rolling-return view (V-5 a): their returns. */
    function cardCalendarOverlays(slug: string): RenderedSignal[] {
        const views = calendarBySlug.get(slug)?.targets;
        const settings = getSettingsForPair(slug, 'fx').signals;
        const assetViews = calendarAssetsBySlug.get(slug);
        return [...(views ? renderCalendarPairComparisons(settings, views) : []), ...(assetViews ? calendarAssetLines(settings, assetViews) : [])];
    }

    /** The compared assets as lines: name and icon from the asset list, a fallback name for an asset it no longer holds (as the FX detail). */
    function calendarAssetLines(configs: SignalConfig[], views: ReadonlyMap<number, CalendarReturnView>): RenderedSignal[] {
        return renderCalendarComparisons(
            configs,
            views,
            (assetId) => {
                const asset = availableAssetsList.find((candidate) => candidate.id === assetId);
                return asset ? {displayName: asset.display_name, iconUrl: asset.icon_url ?? null, assetType: asset.asset_type ?? null} : null;
            },
            (assetId) => $_('chartSettings.signals.assetFallback', {values: {id: String(assetId)}}),
        );
    }

    /** The plot width the settings preview asks its rolling return for (Y-40): about the preview chart's. */
    const CALENDAR_PREVIEW_PLOT_WIDTH_PX = 600;

    /**
     * The rolling return of the settings preview (Y-40). A card's: its pair's over the range on screen, the way the card
     * shows it, with its compared pairs', as the card asks them. The global settings': the synthetic curve the modal hands,
     * through `/signals/preview`, as the other backend signals of that preview.
     */
    async function resolveCalendarPreview(windowDays: number, configs: SignalConfig[], points: LineDataPoint[]): Promise<{points: LineDataPoint[]; overlays: RenderedSignal[]} | null> {
        const slug = settingsTargetSlug;
        if (!slug) {
            if (points.length === 0) return null;
            const response = await zodiosApi.compute_signal_preview_api_v1_signals_preview_post({domain: 'fx', points: points.map((point) => ({date: point.date, value: point.value})), signals: [fxCalendarRequest(windowDays)]});
            const view = extractCalendarReturnView(response.signals ?? [], CALENDAR_RETURN_INSTANCE_ID);
            return view.state === 'ready' || view.state === 'partial' ? {points: view.points, overlays: []} : null;
        }
        const pair = pairs.find((item) => item.config.slug === slug);
        if (!pair) return null;
        const entries = buildFxCalendarQuery([{slug, base: pair.config.base, quote: pair.config.quote, inverted: isCardInverted(slug), plotWidthPx: CALENDAR_PREVIEW_PLOT_WIDTH_PX, start: dateStart, end: dateEnd, windowDays, pairTargets: pairTargetsOf(configs)}]);
        const sessionGeneration = getClientSessionGeneration();
        const split = splitHeldConversions(
            entries,
            (entry) => entry.request,
            (entry) => entry.group,
        );
        const answers = await askMissing(
            split,
            (missing) => zodiosApi.convert_currency_bulk_api_v1_fx_currencies_convert_post(missing.map((entry) => entry.request)),
            () => isClientSessionCurrent(sessionGeneration),
        );
        const views = calendarViewsOf(answers.map(({entries: items, answer}) => ({batch: {items}, answer})));
        const own = views.own.get(slug);
        if (!own || (own.state !== 'ready' && own.state !== 'partial')) return null;
        const assetViews = await previewAssetViews(configs, windowDays);
        return {points: own.points, overlays: [...renderCalendarPairComparisons(configs, views.targets.get(slug) ?? new Map()), ...calendarAssetLines(configs, assetViews)]};
    }

    /** The compared assets of the settings preview, asked as the card asks them; a failure draws none of them. */
    async function previewAssetViews(configs: SignalConfig[], windowDays: number): Promise<Map<number, CalendarReturnView>> {
        const assetIds = comparisonTargetIds(configs, 0);
        if (assetIds.length === 0) return new Map();
        try {
            const sessionGeneration = getClientSessionGeneration();
            const split = splitHeldComparedAssets(buildListAssetComparisonQuery([{cardKey: 'preview', start: dateStart, end: dateEnd, windowDays, assetIds}]));
            const answers = await askMissing(
                split,
                (missing) => zodiosApi.query_prices_bulk_api_v1_assets_prices_query_post(missing.map((entry) => entry.item)),
                () => isClientSessionCurrent(sessionGeneration),
            );
            return listAssetComparisonViews(answers).get('preview') ?? new Map();
        } catch (error) {
            console.error('Failed to fetch the compared assets of the preview:', error);
            return new Map();
        }
    }

    /** The Δ columns of every configured pair up to the end of the range, and each pair's Δ over the range, both ways, from the backend (X-R53, X-R59). */
    async function loadPeriodChanges(silent = false) {
        const sessionGeneration = getClientSessionGeneration();
        const current = () => pageAlive && isClientSessionCurrent(sessionGeneration);
        if (!current() || pairs.length === 0) return;
        const ticket = periodChangesLedger.begin(dateEnd, true);
        const rangeStart = dateStart;
        const rangeTicket = rangeDeltaLedger.begin(rangeKey(rangeStart, ticket.asOf), true);
        if (!silent) periodChangesLoading = periodChangesLedger.busy || rangeDeltaLedger.busy;
        try {
            const result = await fetchFxPeriodChanges(
                pairs.map((pair) => ({base: pair.config.base, quote: pair.config.quote})),
                ticket.asOf,
                rangeStart,
            );
            if (!current()) return;
            const nextRange = rangeDeltaLedger.settle(rangeTicket, rangeDeltas, result.rangeDeltasByPair);
            if (nextRange !== null) rangeDeltas = nextRange;
            const next = periodChangesLedger.settle(ticket, periodDeltas, result.deltasByPair);
            if (next === null) return;
            if (result.periods.length > 0) periodSpecs = result.periods;
            periodDeltas = next;
        } catch (requestError) {
            if (!current()) return;
            // The Δ computed up to the same day stay: only those of another range go (X-R60); the range's Δ, only for the same range.
            const nextRange = rangeDeltaLedger.fail(rangeTicket, rangeDeltas);
            if (nextRange !== null) rangeDeltas = nextRange;
            const next = periodChangesLedger.fail(ticket, periodDeltas);
            if (next === null) return;
            console.error('Failed to fetch FX period changes:', requestError);
            periodDeltas = next;
        } finally {
            periodChangesLedger.end(ticket);
            rangeDeltaLedger.end(rangeTicket);
            periodChangesLoading = periodChangesLedger.busy || rangeDeltaLedger.busy;
        }
    }

    /**
     * One pair's Δ columns and Δ over the range from the backend, merged into the others' (after its sync, or once
     * added). The page stays busy while it is in flight, and a full answer asked before it can no longer overwrite the
     * pair (X-R60).
     */
    async function loadPairPeriodChanges(index: number) {
        const pair = pairs[index];
        if (!pair) return;
        const sessionGeneration = getClientSessionGeneration();
        const current = () => pageAlive && isClientSessionCurrent(sessionGeneration);
        const ticket = periodChangesLedger.begin(dateEnd, false);
        const rangeStart = dateStart;
        const rangeTicket = rangeDeltaLedger.begin(rangeKey(rangeStart, ticket.asOf), false);
        periodChangesLoading = periodChangesLedger.busy || rangeDeltaLedger.busy;
        try {
            const result = await fetchFxPeriodChanges([{base: pair.config.base, quote: pair.config.quote}], ticket.asOf, rangeStart);
            if (!current()) return;
            const nextRange = rangeDeltaLedger.settle(rangeTicket, rangeDeltas, result.rangeDeltasByPair);
            if (nextRange !== null) rangeDeltas = nextRange;
            const next = periodChangesLedger.settle(ticket, periodDeltas, result.deltasByPair);
            if (next === null) return;
            if (result.periods.length > 0) periodSpecs = result.periods;
            periodDeltas = next;
        } catch (requestError) {
            if (current()) console.error(`Failed to fetch the period changes of ${pair.config.slug}:`, requestError);
        } finally {
            periodChangesLedger.end(ticket);
            rangeDeltaLedger.end(rangeTicket);
            periodChangesLoading = periodChangesLedger.busy || rangeDeltaLedger.busy;
        }
    }

    /** `unread` is told a failure of the read that nothing else says: a 404 is an answer, a refusal has its own message. */
    async function fetchAllPairSeries(propagateError = false, silent = false, unread?: (failure: unknown) => void) {
        const sessionGeneration = getClientSessionGeneration();
        const current = () => pageAlive && isClientSessionCurrent(sessionGeneration);
        if (!current() || pairs.length === 0) return;
        void getSettingsVersion();
        adoptKnownFirstDays();
        // FB-7b: «All» pending, the first days unknown: the rates are asked from the sentinel `min` (the server answers each pair's first
        // stored day, whatever its year), never from a made-up start; the stores are marked from the first rate that came
        const askedFromMin = isMaxPending;

        const bulkRequests: Array<{
            slug: string;
            start: string;
            end: string;
            signals: ReturnType<typeof buildBackendSignalRequestPlan>['requests'];
            displayedInverted: boolean;
        }> = [];
        const needFetch: Array<{index: number; slug: string}> = [];
        const requestContexts = new Map<
            string,
            {
                configs: SignalConfig[];
                plan: ReturnType<typeof buildBackendSignalRequestPlan>;
                requestVersion: number;
            }
        >();
        const nextSignalResults = new Map(signalResultsByPair);

        for (let i = 0; i < pairs.length; i++) {
            const pair = pairs[i];
            const store = getFxStore(pair.config.slug);
            const configs = getSettingsForPair(pair.config.slug, 'fx').signals;
            const plan = buildBackendSignalRequestPlan(configs, signalDefinitions);
            const state = resultStateForPair(pair.config.slug);
            const requestVersion = state.beginRequest();
            requestContexts.set(pair.config.slug, {
                configs,
                plan,
                requestVersion,
            });

            // FB-7c: «All» pending, only a pair this session has no first day for is asked from `min` (a pair known to have no rate
            // too: never the 2000 placeholder); a pair with a first day starts from it, and from its store when that holds it. One
            // newcomer (a pair added meanwhile) never sends every pair back
            const knownFirstDay = askedFromMin ? firstDateOf('fx', pair.config.slug) : undefined;
            const pairFromMin = askedFromMin && knownFirstDay === undefined;
            const pairStart = knownFirstDay ?? dateStart;
            const needsRates = pairFromMin || store.getMissingIntervals(pairStart, dateEnd).length > 0;
            if (!needsRates) {
                // Fast path: already cached — nothing to wait for, so clear the
                // per-card skeleton here too (this branch never reaches the bulk
                // call below, which is the only other place that clears it).
                pairs[i] = {...pair, data: store.getRange(pairStart, dateEnd).data, loading: false};
            } else {
                needFetch.push({index: i, slug: pair.config.slug});
                // A store a catch-up marked stale that still holds points for the range (Y5-1, D3): they go on screen at once and the rates
                // are asked in background, with no skeleton. A silent reload of the range already on screen leaves the card as it is.
                const staleHeld = store.isStale ? store.getRange(dateStart, dateEnd).data : [];
                pairs[i] = staleHeld.length > 0 ? {...pair, data: silent && pair.data.length > 0 ? pair.data : staleHeld, loading: false} : silent ? pair : {...pair, loading: true};
            }

            if (needsRates || plan.requests.length > 0) {
                bulkRequests.push({
                    slug: pair.config.slug,
                    start: pairFromMin ? MIN_START : pairStart,
                    end: dateEnd,
                    signals: plan.requests,
                    displayedInverted: isCardInverted(pair.config.slug),
                });
            } else {
                const mapped = mapSignalInstanceResults(configs, plan, []);
                if (state.apply(requestVersion, mapped)) {
                    nextSignalResults.set(pair.config.slug, [...state.values()]);
                }
            }
        }

        if (bulkRequests.length === 0) {
            signalResultsByPair = nextSignalResults;
            signalRequestFailed = false;
            resolveMaxStartFromPairs();
            return;
        }

        // One bulk call for every pair needing rates and/or signals, in batches under the backend's caps (Z-27).
        signalRequestFailed = false;
        try {
            const bulkResult = await loadFxRatesAndSignalsBulk(bulkRequests);
            if (!current()) return;
            for (const [slug, context] of requestContexts) {
                const state = resultStateForPair(slug);
                const mapped = mapSignalInstanceResults(context.configs, context.plan, bulkResult.signalsBySlug.get(slug) ?? []);
                if (state.apply(context.requestVersion, mapped)) {
                    nextSignalResults.set(slug, [...state.values()]);
                }
            }
            signalResultsByPair = nextSignalResults;
            pairs = pairs.map((pair) => ({
                ...pair,
                data: bulkResult.dataBySlug.get(pair.config.slug) ?? getFxStore(pair.config.slug).getRange(dateStart, dateEnd).data,
                loading: false,
            }));
            resolveMaxStartFromPairs();
        } catch (requestError) {
            if (!current()) return;
            console.error('Failed to fetch FX rates/signals bulk:', requestError);
            // FB-7b: asked from `min`, the list goes in more batches than from a made-up start, and a batch whose pairs all have no
            // rate is answered 404, `All conversions failed`: the pairs of the batches that answered are already in their stores. A 404
            // is «no rates here», not a failure: those pairs stay without data, and «All» settles on the others'.
            if (askedFromMin && (requestError as {response?: {status?: number}})?.response?.status === 404) {
                for (const nf of needFetch) {
                    const stored = getFxStore(nf.slug);
                    pairs[nf.index] = {...pairs[nf.index], data: stored.getRange(firstDateOf('fx', nf.slug) ?? dateEnd, dateEnd).data, loading: false};
                }
                resolveMaxStartFromPairs();
                return;
            }
            // X-R58: a request the backend refused as too large is said, not left as cards without rates.
            const refusal = bulkRefusalMessage(requestError, $_);
            if (refusal !== null) toasts.error(refusal);
            signalRequestFailed = [...requestContexts.values()].some((context) => context.plan.requests.length > 0);
            // Fallback: whatever is cached, else what the card shows
            for (const nf of needFetch) {
                pairs[nf.index] = {...pairs[nf.index], data: ratesAfterFailure(nf.slug, pairs[nf.index].data, requestError), loading: false};
            }
            if (propagateError) throw requestError;
            if (refusal === null && !isNoRatesAnswer(requestError)) unread?.(requestError);
        }
    }

    /** The server answers 404 when a call holds no rate at all: an answer, not a failed read. */
    function isNoRatesAnswer(failure: unknown): boolean {
        return (failure as {response?: {status?: number}})?.response?.status === 404;
    }

    /**
     * The rates a card keeps when its read fails: those the store holds for the range asked, else what the card already shows of it.
     * A reload empties the store first, and what is on screen is not thrown away. «All» still pending has no first day yet.
     */
    function ratesAfterFailure(slug: string, shown: FxDataPoint[], failure: unknown): FxDataPoint[] {
        const stored = getFxStore(slug).getRange(dateStart, dateEnd).data;
        if (stored.length > 0 || isNoRatesAnswer(failure)) return stored;
        return shown.filter((point) => (isMaxPending || point.date >= dateStart) && point.date <= dateEnd);
    }

    /** A reload the user asked for could not read the rates: the cards keep theirs, and the page says it. */
    function sayRatesNotReloaded(failure: unknown) {
        if (pageAlive) notify({name: 'fx.rates.reload-failed', detail: {}, toast: {variant: 'error', message: withRequestId($_, $_('fxDetail.loadFailed'), failure)}});
    }

    /** One pair's rates and signals, and its Δ columns, together. */
    async function fetchPairData(index: number, unread?: (failure: unknown) => void) {
        await Promise.all([fetchPairSeries(index, unread), loadPairPeriodChanges(index)]);
    }

    async function fetchPairSeries(index: number, unread?: (failure: unknown) => void) {
        const pair = pairs[index];
        if (!pair) return;
        const store = getFxStore(pair.config.slug);
        const configs = getSettingsForPair(pair.config.slug, 'fx').signals;
        const plan = buildBackendSignalRequestPlan(configs, signalDefinitions);
        const state = resultStateForPair(pair.config.slug);
        const requestVersion = state.beginRequest();
        // FB-7c: as in the bulk read, only a pair with no first day remembered this session is asked from `min`
        const knownFirstDay = isMaxPending ? firstDateOf('fx', pair.config.slug) : undefined;
        const askedFromMin = isMaxPending && knownFirstDay === undefined;
        const pairStart = knownFirstDay ?? dateStart;
        const needsRates = askedFromMin || store.getMissingIntervals(pairStart, dateEnd).length > 0;

        if (!needsRates && plan.requests.length === 0) {
            pairs[index] = {...pair, data: store.getRange(pairStart, dateEnd).data};
            const mapped = mapSignalInstanceResults(configs, plan, []);
            if (state.apply(requestVersion, mapped)) {
                signalResultsByPair = new Map(signalResultsByPair).set(pair.config.slug, [...state.values()]);
            }
            return;
        }

        pairs[index] = {...pair, loading: needsRates};

        try {
            const result = await loadFxRatesAndSignalsBulk([
                {
                    slug: pair.config.slug,
                    start: askedFromMin ? MIN_START : pairStart,
                    end: dateEnd,
                    signals: plan.requests,
                    displayedInverted: isCardInverted(pair.config.slug),
                },
            ]);
            const mapped = mapSignalInstanceResults(configs, plan, result.signalsBySlug.get(pair.config.slug) ?? []);
            if (state.apply(requestVersion, mapped)) {
                signalResultsByPair = new Map(signalResultsByPair).set(pair.config.slug, [...state.values()]);
            }
            pairs[index] = {
                ...pair,
                data: result.dataBySlug.get(pair.config.slug) ?? store.getRange(dateStart, dateEnd).data,
                loading: false,
            };
            signalRequestFailed = false;
        } catch (e: any) {
            signalRequestFailed = plan.requests.length > 0;
            pairs[index] = {...pair, data: ratesAfterFailure(pair.config.slug, pair.data, e), loading: false};
            if (!isNoRatesAnswer(e)) {
                console.error(`Failed to fetch data for ${pair.config.slug}:`, e);
            }
            const refusal = bulkRefusalMessage(e, $_);
            if (refusal !== null) toasts.error(refusal);
            else if (!isNoRatesAnswer(e)) unread?.(e);
        }
    }

    // =========================================================================
    // Chart Settings Helpers
    // =========================================================================

    function handleCardSettings(detail: {slug: string}) {
        settingsTargetSlug = detail.slug;
        settingsModalOpen = true;
    }

    function handleGlobalSettings() {
        settingsTargetSlug = null;
        settingsModalOpen = true;
    }

    function handleSettingsSave(s: ChartSettings) {
        const shouldReloadBackend = backendRequestFingerprint(settingsForModal.signals) !== backendRequestFingerprint(s.signals);
        const target = settingsTargetSlug;
        // The rolling-return view asks its own data (Y-40): entering it, leaving it, or a window or a pair changed in it.
        const calendarBefore = target ? cardPrimaryView(target) === 'calendar-return' : pairs.some((pair) => cardPrimaryView(pair.config.slug) === 'calendar-return');
        if (target) {
            setPairSettings(target, s);
        } else {
            setGlobalSettings(s, 'fx');
        }
        if (shouldReloadBackend) {
            void pageBusy.track('fx-settings', () => fetchAllPairSeries());
        }
        // A comparison with an asset saved in this window: its series, if the cache lacks them (the window asked them while open).
        void fetchComparisonSeries(comparisonTargetIds(s.signals, 0));
        if (calendarBefore || s.primaryView === 'calendar-return') {
            void pageBusy.track('fx-settings', () => fetchCalendarReturns(target ? new Set([target]) : undefined));
        }
    }

    /**
     * The asset list, and the comparison series it lets the cards ask: a load wave of the page (FB-7d). True from the
     * start, so the page never says settled between its first load and this one.
     */
    let assetListLoading = $state(true);

    /** Load asset list for signal settings — lightweight, no chart data needed. `comparisons`: ask their series too. */
    async function loadAssetList({comparisons = true}: {comparisons?: boolean} = {}) {
        try {
            const rows = await loadAssetCatalogue();
            availableAssetsList = rows.map((a) => ({
                id: a.id,
                display_name: a.display_name,
                icon_url: a.icon_url ?? null,
                asset_type: a.asset_type ?? null,
                currency: a.currency ?? null,
                is_benchmark: a.is_benchmark === true,
            }));
            // The cards' comparisons with an asset need its currency (the key of its cached series): ask them now.
            if (comparisons) await fetchComparisonSeries();
        } catch {
            // Non-critical — asset dropdown will just be empty
        } finally {
            assetListLoading = false;
        }
    }

    // =========================================================================
    // The comparisons with an asset (Y-41)
    // =========================================================================

    /**
     * Bumped when asset series reach the cache: the price stores are not reactive, so what reads them (the cards' signals)
     * reads this too, and draws again.
     */
    let comparisonSeriesVersion = $state(0);
    let comparisonSeriesLoading = $state(0);
    /** One load at a time; a load that is not silent counts from its call (FB-7e): queued behind a silent one (a price
     * catch-up), the page says busy for the whole wait — a settings save and its preview start such loads. */
    const comparisonSeriesQueue = countedQueue((delta) => (comparisonSeriesLoading += delta));

    /**
     * The daily series of the assets the cards compare (`comparisonSeries.ts`): one request for all of them, only for the
     * cards that have such a comparison, and only for what the cache does not cover (the asset detail page fills the same
     * cache). `extraIds` adds assets the settings window is about to draw. Never throws.
     */
    function fetchComparisonSeries(extraIds: readonly number[] = [], silent = false): Promise<void> {
        // One at a time: a call that follows another finds what it loaded in the cache, and asks nothing twice.
        return comparisonSeriesQueue.run(() => loadComparisonSeries(extraIds), !silent);
    }

    async function loadComparisonSeries(extraIds: readonly number[]) {
        const sessionGeneration = getClientSessionGeneration();
        const ids = new Set(extraIds);
        for (const pair of pairs) {
            for (const id of comparisonTargetIds(getSettingsForPair(pair.config.slug, 'fx').signals, 0)) ids.add(id);
        }
        const assets = [...ids].flatMap((id) => {
            const asset = availableAssetsList.find((candidate) => candidate.id === id);
            return asset?.currency ? [{id, currency: asset.currency}] : [];
        });
        if (assets.length === 0) return;
        const range = {start: dateStart, end: dateEnd};
        await ensureComparisonSeries(assets, range);
        if (pageAlive && isClientSessionCurrent(sessionGeneration)) comparisonSeriesVersion++;
    }

    /** An asset the settings window draws and the cache lacks is asked once per range, as the list of assets asks a target (Z-29d). */
    const wantedForPreview = new Set<string>();
    function wantComparisonSeries(assetId: number) {
        const key = `${assetId}|${dateStart}|${dateEnd}`;
        if (wantedForPreview.has(key)) return;
        wantedForPreview.add(key);
        // Read from a derived: the load starts after it, never inside it.
        queueMicrotask(() => void fetchComparisonSeries([assetId]));
    }

    /**
     * Where the cards — and their settings preview — get the series their saved comparisons read (Y-39a, Y-41): an FX
     * pair from the FX stores, straight, each signal turning its pair by its own `_inverted`; an asset from the price
     * cache, its daily series in its own currency (`comparisonSeries.ts`, as the FX detail page draws it). With `readMissing`
     * (the settings window) an asset the cache lacks is asked.
     */
    function signalSourcesFor(readMissing: boolean): SignalDataSources {
        return {
            fxPairData: (pairSlug) =>
                getFxStore(pairSlug)
                    .getAllSorted()
                    .map((point) => fxPointToLineDataPoint(point, false)),
            comparisonTarget: (assetId) => {
                void comparisonSeriesVersion;
                const asset = availableAssetsList.find((candidate) => candidate.id === assetId);
                if (!asset?.currency) return null;
                const target = comparisonTargetFromStore({id: asset.id, currency: asset.currency, display_name: asset.display_name, icon_url: asset.icon_url, asset_type: asset.asset_type});
                if (!target && readMissing) wantComparisonSeries(assetId);
                return target;
            },
        };
    }
    const fxListSignalSources = signalSourcesFor(false);
    const settingsSignalSources = signalSourcesFor(true);

    /**
     * Render overlay signals for a pair. Called by FxCard reactively whenever
     * cardViewMode or inverted changes. Receives absolute chart data (post-inversion).
     */
    function getRenderedSignals(slug: string, absoluteData: LineDataPoint[], vm: 'absolute' | 'percentage'): RenderedSignal[] {
        // Access version to trigger reactivity
        void getSettingsVersion();
        const settings = getSettingsForPair(slug, 'fx');
        if (!settings.signals.length) return [];
        return [...renderLocalSignals(settings.signals, signalDefinitionsByType, absoluteData, vm, fxListSignalSources), ...renderBackendResults(settings.signals, signalResultsByPair.get(slug) ?? [], signalDefinitionsByType, absoluteData, vm, (key) => $_(key))];
    }

    /**
     * Global (filter-bar) mode: compute backend overlay signals live on the
     * modal's synthetic preview curve, so indicators like SMA render in the
     * preview without a real pair. Backend indicators can't run in the browser.
     */
    async function resolveGlobalBackendPreview(configs: SignalConfig[], points: LineDataPoint[], viewMode: 'absolute' | 'percentage'): Promise<RenderedSignal[]> {
        const plan = buildBackendSignalRequestPlan(configs, signalDefinitions);
        if (plan.requests.length === 0 || points.length === 0) return [];
        const response = await zodiosApi.compute_signal_preview_api_v1_signals_preview_post({
            domain: 'fx',
            points: points.map((point) => ({date: point.date, value: point.value})),
            signals: plan.requests,
        });
        const mapped = mapSignalInstanceResults(configs, plan, response.signals ?? []);
        return renderBackendResults(configs, mapped, signalDefinitionsByType, points, viewMode, (key) => $_(key));
    }

    function resolveSettingsBackendPreview(viewMode: 'absolute' | 'percentage'): RenderedSignal[] {
        if (!settingsTargetSlug) return [];
        const pair = pairs.find((item) => item.config.slug === settingsTargetSlug);
        if (!pair?.data.length) return [];
        const inverted = isCardInverted(settingsTargetSlug);
        const absoluteData = pair.data.map((point) => fxPointToLineDataPoint(point, inverted));
        return getRenderedSignals(settingsTargetSlug, absoluteData, viewMode);
    }

    // =========================================================================
    // Actions
    // =========================================================================

    async function handleRefreshAll() {
        refreshing = true;
        try {
            invalidateAllFxStores();
            rearmMaxPendingBeforeReload();
            // The charts on screen stay while their rates are asked again (`loading` keeps the page busy).
            pairs = pairs.map((p) => ({...p, loading: true}));
            // The asset catalogue has no time limit: «Aggiorna» asks it again too, and the rolling returns the session holds with it.
            markAssetCatalogueStale();
            forgetComparedAssetReturns();
            forgetCalendarConversions();
            void loadAssetList({comparisons: false});
            // The configured routes neither: read again, the pairs are rebuilt and their rates asked.
            invalidateFxRoutes();
            await pageBusy.track('fx-refresh', () => loadPairSources(false, {soft: true}));
        } finally {
            refreshing = false;
        }
    }

    async function handleRefreshPair(detail: {slug: string}, unread: (failure: unknown) => void = sayRatesNotReloaded) {
        const idx = pairs.findIndex((p) => p.config.slug === detail.slug);
        if (idx < 0) return;
        const store = getFxStore(detail.slug);
        store.invalidateRange(dateStart, dateEnd);
        await fetchPairData(idx, unread);
    }

    function handleDeletePair(detail: {base: string; quote: string; slug: string}) {
        deletingPair = detail;
        deleteDialogOpen = true;
    }

    async function confirmDelete() {
        if (!deletingPair) return;
        deleteLoading = true;
        try {
            // Step 1: Delete all provider sources for this pair (single item, no priority = delete all)
            await zodiosApi.delete_routes_bulk_api_v1_fx_providers_routes_delete([
                {
                    base: deletingPair.base,
                    quote: deletingPair.quote,
                },
            ]);

            // Step 2: Delete all historical rates for this pair
            const deleteResponse = await zodiosApi.delete_rates_endpoint_api_v1_fx_currencies_rate_delete([
                {
                    from: deletingPair.base,
                    to: deletingPair.quote,
                    delete_all: true,
                },
            ]);
            const rateCount = (deleteResponse as any)?.results?.[0]?.deleted_count ?? 0;

            // Step 3: Clean up frontend state
            removeFxStore(deletingPair.slug);
            pairs = pairs.filter((p) => p.config.slug !== deletingPair!.slug);

            // Step 4: Reset currency filters if selected currency no longer exists
            const remaining = new Set(pairs.flatMap((p) => [p.config.base, p.config.quote]));
            if (filterCurrency1 && !remaining.has(filterCurrency1)) filterCurrency1 = '';
            if (filterCurrency2 && !remaining.has(filterCurrency2)) filterCurrency2 = '';

            const pairLabel = deletingPair.slug.replace('-', '/');
            toasts.success($_('fx.delete.toastOk', {values: {pair: pairLabel, count: rateCount}}));

            deleteDialogOpen = false;
            deletingPair = null;
        } catch (e: any) {
            console.error('Failed to delete pair:', e);
            toasts.error($_('fx.delete.toastFailed', {values: {pair: deletingPair?.slug?.replace('-', '/') ?? ''}}));
        } finally {
            deleteLoading = false;
        }
    }

    function handleDateRangeChange(newStart: string, newEnd: string) {
        isMaxPending = isMaxSentinel(newStart);
        dateStart = resolveDateSentinel(newStart);
        dateEnd = resolveDateSentinel(newEnd);
        displayDateStart = isMaxPending ? 'min' : dateStart;
        setDateRange(newStart, newEnd);
        // Sync URL for shareability + navigationStore tracking. Keep the generic
        // "min"/"max" sentinel when "All" is selected (instead of a concrete
        // resolved date) so the URL stays meaningful across reloads/shares and
        // the "All" badge doesn't look stuck on a specific historical date.
        gotoDateRange(newStart, newEnd);
        void pageBusy.track('fx-period', () => fetchAllPairData());
    }

    function handleAddPair() {
        if (onboardingGuide.active?.flow === 'fx_page_guide') {
            onboardingGuide.dismissHost();
        }
        fxTourPreview = false;
        addModalOpen = true;
        onboardingGuide.maybeStartContextual('fx_guide');
    }

    function closeAddPair() {
        addModalOpen = false;
        fxTourPreview = false;
        if (onboardingGuide.active?.flow === 'fx_guide') {
            onboardingGuide.dismissHost({restartAtFirst: true});
        }
    }

    function handleSyncAll() {
        syncModalPairs = pairs.filter((p) => !(p.config.providers.length === 1 && p.config.providers[0].providerCode === 'MANUAL')).map((p) => `${p.config.base}-${p.config.quote}`);
        syncModalOpen = true;
    }

    // =========================================================================
    // Bulk Actions (table selection)
    // =========================================================================

    function handleBulkSyncFx(rows: FxRow[] = selectedFxRows) {
        syncModalPairs = rows.filter((r) => !r.manualOnly).map((r) => `${r.base}-${r.quote}`);
        syncModalOpen = true;
    }

    async function handleBulkRefreshFx(rows: FxRow[] = selectedFxRows) {
        // One gesture, one message, however many rows cannot be read.
        let said = false;
        const unread = (failure: unknown) => {
            if (!said) sayRatesNotReloaded(failure);
            said = true;
        };
        for (const row of rows) {
            await handleRefreshPair({slug: row.slug}, unread);
        }
        fxTableComponent?.getTableRef()?.clearSelection();
        selectedFxRows = [];
    }

    function handleBulkInvertFx(rows: FxRow[] = selectedFxRows) {
        const slugs = rows.map((r) => r.slug);
        fxTableComponent?.bulkToggleInversion(slugs);
        fxTableComponent?.getTableRef()?.clearSelection();
        selectedFxRows = [];
    }

    async function handleBulkDeleteFx(rows: FxRow[] = selectedFxRows) {
        deletingPairs = rows.map((r) => ({base: r.base, quote: r.quote, slug: r.slug}));
        bulkDeleteDialogOpen = true;
    }

    /**
     * 77 SEL-B: the bulk actions of the table's selection panel. «Sync» takes the pairs with a provider only — a manual
     * pair has nothing to sync, and with none selected the action is not there (Q-SEL-17); the others take every pair.
     */
    let fxSelectionActions = $derived<BulkAction<FxRow>[]>([
        {id: 'sync', icon: RotateCw, label: () => $_('common.sync'), appliesTo: (row) => !row.manualOnly, onClick: (rows) => handleBulkSyncFx(rows)},
        {id: 'refresh', icon: RefreshCw, label: () => $_('common.refresh'), onClick: (rows) => handleBulkRefreshFx(rows)},
        {id: 'invert', icon: ArrowLeftRight, label: () => $_('common.swapDirection'), onClick: (rows) => handleBulkInvertFx(rows)},
        {id: 'delete', icon: Trash2, label: () => $_('common.delete'), variant: 'danger', onClick: (rows) => handleBulkDeleteFx(rows)},
    ]);

    async function confirmBulkDelete() {
        if (deletingPairs.length === 0) return;
        bulkDeleteLoading = true;
        const perPairResults: {label: string; success: boolean; detail?: string}[] = [];
        try {
            for (const pair of deletingPairs) {
                try {
                    await zodiosApi.delete_routes_bulk_api_v1_fx_providers_routes_delete([
                        {
                            base: pair.base,
                            quote: pair.quote,
                        },
                    ]);
                    const deleteResponse = await zodiosApi.delete_rates_endpoint_api_v1_fx_currencies_rate_delete([
                        {
                            from: pair.base,
                            to: pair.quote,
                            delete_all: true,
                        },
                    ]);
                    const rateCount = (deleteResponse as any)?.results?.[0]?.deleted_count ?? 0;
                    removeFxStore(pair.slug);
                    perPairResults.push({
                        label: `${pair.base}/${pair.quote}`,
                        success: true,
                        detail: $_('fx.delete.resultDeleted', {values: {n: rateCount}}),
                    });
                } catch (pairErr: any) {
                    perPairResults.push({
                        label: `${pair.base}/${pair.quote}`,
                        success: false,
                        detail: pairErr?.message || $_('common.error'),
                    });
                }
            }

            const deletedSlugs = new Set(perPairResults.filter((r) => r.success).map((_, i) => deletingPairs[i].slug));
            pairs = pairs.filter((p) => !deletedSlugs.has(p.config.slug));

            // Reset currency filters if selected currency no longer exists
            const remaining = new Set(pairs.flatMap((p) => [p.config.base, p.config.quote]));
            if (filterCurrency1 && !remaining.has(filterCurrency1)) filterCurrency1 = '';
            if (filterCurrency2 && !remaining.has(filterCurrency2)) filterCurrency2 = '';

            bulkFxDeleteResults = perPairResults;
        } catch (e: any) {
            console.error('Failed to bulk delete pairs:', e);
        } finally {
            bulkDeleteLoading = false;
        }
    }

    function closeBulkFxDeleteDialog() {
        bulkDeleteDialogOpen = false;
        bulkFxDeleteResults = [];
        deletingPairs = [];
        fxTableComponent?.getTableRef()?.clearSelection();
        selectedFxRows = [];
    }

    async function handleSyncPair(detail: {slug: string; base: string; quote: string}) {
        const {slug} = detail;
        const idx = pairs.findIndex((p) => p.config.slug === slug);
        if (idx < 0) return;
        // One sync per pair at a time (81 U35): asked before the spinner is set, so a refused press leaves the running sync's alone.
        const busyNow = fxSyncBusyFor([slug]);
        if (busyNow) {
            toasts.warning(fxSyncBusyText(get(_), busyNow));
            return;
        }
        pairs[idx] = {...pairs[idx], loading: true};
        try {
            const response = await guardedFxSync([slug], () =>
                zodiosApi.sync_rates_api_v1_fx_currencies_sync_post({
                    pairs: [slug],
                    start: syncDateStart,
                    end: dateEnd,
                }),
            );
            const r = (response as any)?.results?.[0];
            if (r) {
                const t = get(_);
                const toast = buildFxSyncToast(r, slug, t, formatProviderText, formatSyncDetail);
                toasts[toast.variant](toast.message);
            }
            // After sync, refresh the pair
            const store = getFxStore(slug);
            store.invalidateRange(dateStart, dateEnd);
            await fetchPairData(idx, sayRatesNotReloaded);
        } catch (e: any) {
            const busy = asFxSyncBusy(e);
            if (busy) {
                // One sync per pair at a time (81 U35): say it and make the reader wait; nothing failed.
                toasts.warning(fxSyncBusyText(get(_), busy));
                pairs[idx] = {...pairs[idx], loading: false};
                return;
            }
            toasts.error(get(_)('fx.sync.toastFailed', {values: {pair: slug.replace('-', '/')}}));
            console.error('Sync failed for', slug, e);
            pairs[idx] = {...pairs[idx], loading: false};
        }
    }

    async function handlePairCreated() {
        if (!pageAlive) return;
        addModalOpen = false;
        await pageBusy.track('fx-reload', () => loadPairSources(false, {soft: true}));
    }

    async function handlePairCreationSynced(detail: FxPairSyncCompleteDetail) {
        if (!pageAlive || !isClientSessionCurrent(detail.sessionGeneration)) return;
        // Creation refresh has settled; the helper invalidated only the new pairs.
        await loadPairSources(true, {soft: true});
    }

    async function handleSynced() {
        // Don't close modal — let user see the results, they close manually
        // But refresh data in background
        invalidateAllFxStores();
        rearmMaxPendingBeforeReload();
        pairs = pairs.map((p) => ({...p, loading: true}));
        await fetchAllPairData(false, false, sayRatesNotReloaded);
    }

    /**
     * Same two-wave load as the assets page: the pair list first, then rates per pair. See the
     * note there — until this is false, the rates on screen are not the final ones.
     */
    // The cards' rolling returns are a load wave too (Y-40): `data-busy` holds until they are in.
    // The assets the cards compare are one too (Y-41), and the asset list that lets them be asked (FB-7d).
    let busy = $derived(loading || assetListLoading || periodChangesLoading || comparisonSeriesLoading > 0 || pairs.some((p) => p.loading) || calendarAssetsLoading > 0 || [...calendarBySlug.values()].some((entry) => entry.own.state === 'loading'));
</script>

<div class="space-y-6 text-lf-primary" aria-busy={busy} data-busy={busy ? 'true' : 'false'} data-testid="fx-page">
    <!-- Header: Title left, ViewModeToggle + Add Pair right. Round 14.1 bugfix: `lg:` is a
         VIEWPORT breakpoint (1024px) — wraps unconditionally below that width regardless of
         whether the actual header row has room, the opposite of what "wrap only when space is
         short" means. Plain `flex-wrap` reacts to the row's OWN available width instead (same
         philosophy as PageToolbar's own container-driven tiers, just via native CSS here since
         no JS threshold tuning is needed for a simple 2-block header). -->
    <div class="flex flex-wrap items-start justify-between gap-4">
        <div class="flex items-center gap-3">
            <PageBackButton fallback="/dashboard" testId="fx-back-btn" />
            <div use:guideAnchor={'fx.page.overview'} data-testid="fx-page-overview-guide-target">
                <h2 class="text-lg font-semibold text-lf-secondary flex items-center gap-2">
                    {$_('fx.title')}
                    {#if pairs.length > 0}
                        <span data-testid="fx-pair-count-badge" class="text-xs font-mono px-1.5 py-0.5 rounded-full bg-lf-selected text-lf-link">{pairs.length}</span>
                    {/if}
                </h2>
                <p class="text-lf-muted text-sm">{$_('fx.subtitle')}</p>
            </div>
        </div>
        <div class="flex flex-wrap items-center gap-2 justify-end ml-auto">
            <ViewModeToggle bind:mode={viewMode} storageKey="fxViewMode" />
            <Button label={$_('fx.actions.addPair')} icon={Plus} variant="primary" bind:element={addPairButton} onclick={handleAddPair} data-testid="fx-add-pair-button" />
            <DocsLink path="user/fx/" label={$_('fx.docsHelp.list')} icon="book" size={16} testId="fx-docs" />
        </div>
    </div>

    <!-- Filter Bar — shared PageToolbar (same component as dashboard/broker-detail/assets),
         so responsive/wrap fixes made there auto-propagate here too.
         oneRow:       [ datepicker  currency ─── actions-2×2 ]  1 row, picker 1-row
         denseRow:     [ datepicker  currency ─── actions-2×2 ]  1 row, picker 2-row
         stackFilters: [ datepicker                     | 4×1  ]  filters+summary stacked,
                       [ currency-filters               | btns ]  actions stay BESIDE (4×1 column)
         oneColumn:    [ datepicker       ]  whole bar now ONE column — actions moved BELOW,
                       [ currency-filters ]  still a labeled 2×2 grid (only position changed)
                       [ actions ── 2×2   ]  (narrowest tier — Round 12 removed iconOnly) -->
    <PageToolbar thresholds={{oneRow: 1120, denseRow: 1030, stackFilters: 560, oneColumn: 400, labelHideActions: 260, labelHideTabs: 370}} testId="fx-controls" filterRowTestId="fx-filter-bar" layoutDebugName="fxList">
        {#snippet filters({layoutMode, filtersStacked})}
            <!-- DateRangePicker. Round 14 bugfix: `contents` (not `flex flex-1 ...`) — see
                 assets/+page.svelte's equivalent wrapper for the full explanation. -->
            <div class="contents" data-testid="fx-date-range-picker">
                <DateRangePicker bind:activePreset bind:end={dateEnd} bind:start={displayDateStart} compact={true} align="start" maxWidthTwoRow={420} {layoutMode} debugName="fxList" onchange={handleDateRangeChange} bind:effectiveMaxWidth={pickerMaxWidth} />
            </div>

            <!-- Currency Filters — always grouped as a pair. shrink-0: never wrapped/squeezed by
                 CSS — the DateRangePicker (above) is the only zone that gives up space when the
                 row is tight (it sheds jolly badges via its own verify+shed loop). Capped to
                 pickerMaxWidth so this row's right edge lines up with the picker's instead of
                 the wider column. Round 14: when filtersStacked, the 2 selects grow (flex-1)
                 to fill the capped width evenly instead of staying at their fixed w-28/w-40 and
                 leaving the extra space as empty justify-around gaps — wide components read
                 better than empty space between small fixed-width controls. -->
            <div class="flex items-center gap-3 shrink-0 {filtersStacked ? 'w-full justify-around' : ''}" style={filtersStacked && pickerMaxWidth ? `max-width: ${pickerMaxWidth}px` : ''} use:guideAnchor={'fx.page.filters'} data-testid="fx-page-filters">
                <div class={filtersStacked ? 'flex-1 min-w-0' : 'w-28 sm:w-40'} data-testid="fx-currency-filter">
                    <CurrencySearchSelect
                        allowedCurrencies={allowedForFilter1}
                        bind:value={filterCurrency1}
                        includeAll={true}
                        maxVisibleItems={6}
                        onchange={(v) => {
                            if (v === '' && filterCurrency2) {
                                filterCurrency1 = filterCurrency2;
                                filterCurrency2 = '';
                            } else {
                                filterCurrency1 = v;
                                if (filterCurrency2 && !allowedForFilter2.includes(filterCurrency2)) {
                                    filterCurrency2 = '';
                                }
                            }
                        }}
                        placeholder={$_('fx.filter.filterCurrency')}
                    />
                </div>
                <div class="{filtersStacked ? 'flex-1 min-w-0' : 'w-28 sm:w-40'} transition-opacity {filterCurrency1 ? '' : 'opacity-50'}" data-testid="fx-currency-filter">
                    <CurrencySearchSelect allowedCurrencies={allowedForFilter2} bind:value={filterCurrency2} disabled={!filterCurrency1} includeAll={true} maxVisibleItems={6} placeholder={$_('fx.filter.secondCurrency')} />
                </div>
                <!-- Reset filters button -->
                <Button
                    label={$_('fx.filter.resetFilters')}
                    icon={X}
                    display="icon"
                    variant="ghost"
                    size="sm"
                    disabled={!filterCurrency1}
                    onclick={() => {
                        filterCurrency1 = '';
                        filterCurrency2 = '';
                    }}
                    data-testid="fx-reset-filters"
                />
            </div>
        {/snippet}

        {#snippet actions({showActionLabels})}
            <!-- Top-left: Abs/% toggle in grid mode, ColumnVisibility in table mode -->
            {#if viewMode === 'list'}
                <ColumnVisibilityToggle tableRef={fxTableComponent?.getTableRef()} showLabel={showActionLabels} />
            {:else}
                <!-- The cards' view (Y-40): absolute, percent, rolling return -->
                <!-- 85 BTN-7: the cards' view, a group of pressed Buttons; each names itself (rest, long press, Tab). -->
                <ButtonGroup label={$_('chart.viewGroup')} class="w-full" data-testid="fx-global-view" data-view={globalPrimaryView}>
                    <Button
                        label={$_('chart.showAbsolute')}
                        icon={ChartLine}
                        display="icon"
                        size="sm"
                        compact
                        class="flex-1"
                        pressed={globalPrimaryView === 'absolute'}
                        onclick={(event) => {
                            event.stopPropagation();
                            handleListPrimaryView('absolute');
                        }}
                        data-testid="fx-global-view-absolute"
                    />
                    <Button
                        label={$_('chart.showPercentage')}
                        shortLabel={$_('chart.viewPercentageShort')}
                        size="sm"
                        compact
                        class="flex-1"
                        pressed={globalPrimaryView === 'percentage'}
                        onclick={(event) => {
                            event.stopPropagation();
                            handleListPrimaryView('percentage');
                        }}
                        data-testid="fx-global-view-percentage"
                    />
                    <Button
                        label={$_('signals.riskRollingReturn.name')}
                        icon={CalendarSync}
                        display="icon"
                        size="sm"
                        compact
                        class="flex-1"
                        pressed={globalPrimaryView === 'calendar-return'}
                        onclick={(event) => {
                            event.stopPropagation();
                            handleListPrimaryView('calendar-return');
                        }}
                        data-testid="fx-global-view-calendar-return"
                    />
                </ButtonGroup>
            {/if}
            <!-- Settings, Sync All, Refresh All: what each does is its help (85 BTN-7, no Tooltip around them any more). -->
            <Button
                label={$_('sharedResource.settings')}
                help={$_('sharedResource.settingsHint')}
                icon={Settings}
                display="auto"
                hideWord={!showActionLabels}
                size="sm"
                class="w-full"
                onclick={(event) => {
                    event.stopPropagation();
                    handleGlobalSettings();
                }}
                data-testid="fx-chart-settings-button"
            />
            <Button
                label={$_('sharedResource.syncAll')}
                help={$_('sharedResource.syncAllHint')}
                icon={RotateCw}
                display="auto"
                hideWord={!showActionLabels}
                size="sm"
                class="w-full"
                bind:element={syncAllButton}
                onclick={(event) => {
                    event.stopPropagation();
                    handleSyncAll();
                }}
                data-testid="fx-sync-all-button"
            />
            <Button
                label={$_('sharedResource.refreshAll')}
                help={$_('sharedResource.refreshAllHint')}
                icon={RefreshCw}
                display="auto"
                hideWord={!showActionLabels}
                size="sm"
                class="w-full"
                busy={pageBusy.busy}
                onclick={(event) => {
                    event.stopPropagation();
                    handleRefreshAll();
                }}
                data-testid="fx-refresh-all-button"
                data-busy={pageBusy.busy ? 'true' : 'false'}
            />
        {/snippet}
    </PageToolbar>

    <!-- Content -->
    {#if loading}
        <div class="bg-lf-card rounded-xl shadow-sm shadow-lf-shadow-card p-12 text-center border border-lf-subtle">
            <div class="inline-flex items-center justify-center w-16 h-16 bg-lf-selected rounded-full mb-4">
                <RefreshCw class="text-lf-link animate-spin" size={32} />
            </div>
            <p class="text-lf-muted">{$_('common.loading')}</p>
        </div>
    {:else if error}
        <div class="bg-lf-danger-soft border border-lf-danger-line rounded-xl p-6 text-center">
            <p class="text-lf-danger-on-soft">{error}</p>
            <Button label={$_('common.retry')} variant="chip" tone="danger" class="mt-3" onclick={() => loadPairSources()} />
        </div>
    {:else if filteredPairs.length === 0}
        <div class="bg-lf-card rounded-xl shadow-sm shadow-lf-shadow-card p-12 text-center border border-lf-subtle">
            <div class="inline-flex items-center justify-center w-16 h-16 bg-amber-100 dark:bg-amber-900/30 rounded-full mb-4">
                <Coins class="text-amber-600 dark:text-amber-400" size={32} />
            </div>
            {#if pairs.length === 0}
                <h3 class="text-lg font-semibold text-lf-secondary mb-2">{$_('fx.empty.noPairsTitle')}</h3>
                <p class="text-lf-muted mb-4">{$_('fx.empty.noPairsDesc')}</p>
                <Button label={$_('fx.empty.addFirstPair')} icon={Plus} variant="primary" bind:element={addFirstPairButton} onclick={handleAddPair} />
            {:else}
                <h3 class="text-lg font-semibold text-lf-secondary mb-2">{$_('common.noMatchesTitle')}</h3>
                <p class="text-lf-muted">{$_('fx.empty.noMatchesDesc')}</p>
            {/if}
        </div>
    {:else if viewMode === 'grid'}
        <!-- Card Grid -->
        <div class="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
            {#each filteredPairs as pair (pair.config.slug)}
                <FxCard
                    base={pair.config.base}
                    quote={pair.config.quote}
                    slug={pair.config.slug}
                    data={pair.data}
                    rangeDeltas={rangeDeltas.get(`${pair.config.base}/${pair.config.quote}`) ?? null}
                    loading={pair.loading}
                    dateStart={urlDateStart}
                    dateEnd={urlDateEnd}
                    manualOnly={pair.config.providers.length === 1 && pair.config.providers[0].providerCode === 'MANUAL'}
                    primaryView={cardPrimaryView(pair.config.slug)}
                    onprimaryviewchange={handleCardPrimaryView}
                    calendarReturn={cardPrimaryView(pair.config.slug) === 'calendar-return' ? cardCalendarReturn(pair.config.slug) : undefined}
                    calendarOverlaySignals={cardPrimaryView(pair.config.slug) === 'calendar-return' ? cardCalendarOverlays(pair.config.slug) : []}
                    chartSettings={getSettingsForPair(pair.config.slug, 'fx')}
                    renderSignals={(chartData, vm) => getRenderedSignals(pair.config.slug, chartData, vm)}
                    ondelete={handleDeletePair}
                    onrefresh={handleRefreshPair}
                    onsync={handleSyncPair}
                    onsettings={handleCardSettings}
                    oninversionchange={({slug}) => {
                        void fetchAllPairSeries();
                        // The rolling return of a swapped pair is the swapped rate's.
                        if (cardPrimaryView(slug) === 'calendar-return') void fetchCalendarReturns(new Set([slug]));
                    }}
                />
            {/each}
        </div>
    {:else}
        <!-- Table View -->
        <FxTable
            bind:this={fxTableComponent}
            data={fxTableRows}
            loading={false}
            {visiblePeriods}
            dateStart={urlDateStart}
            dateEnd={urlDateEnd}
            onsync={handleSyncPair}
            onrefresh={handleRefreshPair}
            ondelete={handleDeletePair}
            selectionActions={fxSelectionActions}
            oninversionchange={() => {
                void fetchAllPairSeries();
                // A pair swapped in the table: the cards in the rolling-return view read the swapped rate's return.
                void fetchCalendarReturns();
            }}
            onselectionchange={(rows) => {
                selectedFxRows = rows;
            }}
        />
    {/if}
</div>

<!-- Delete Confirm Dialog (single) -->
<ConfirmModal
    confirmText={$_('common.delete')}
    danger={true}
    description={$_('fx.deletePairWarning')}
    message={$_('fx.deletePairQuestion', {values: {pair: `${deletingPair?.base ?? ''}/${deletingPair?.quote ?? ''}`}})}
    onCancel={() => {
        deleteDialogOpen = false;
        deletingPair = null;
    }}
    onConfirm={confirmDelete}
    open={deleteDialogOpen}
    title={$_('fx.deletePairTitle')}
/>

<!-- Delete Confirm Dialog (bulk) -->
<ConfirmModal
    confirmText={$_('common.delete')}
    danger={true}
    description={$_('fx.deletePairWarning')}
    items={deletingPairs.map((p) => `${getCurrencyInfo(p.base).flag_emoji} ${p.base} / ${getCurrencyInfo(p.quote).flag_emoji} ${p.quote}`)}
    itemsLabel={`${deletingPairs.length} pairs`}
    message={$_('fx.deletePairQuestion', {values: {pair: `${deletingPairs.length} pairs`}})}
    onCancel={closeBulkFxDeleteDialog}
    onConfirm={confirmBulkDelete}
    open={bulkDeleteDialogOpen}
    results={bulkFxDeleteResults}
    title={$_('fx.deletePairTitle')}
/>

<!-- Add Pair Modal -->
<FxPairAddModal bind:open={addModalOpen} tourPreview={fxTourPreview} onclose={closeAddPair} oncreated={handlePairCreated} onsynced={handlePairCreationSynced} />

<!-- Sync Modal -->
<FxSyncModal bind:open={syncModalOpen} {dateEnd} dateStart={syncDateStart} onclose={() => (syncModalOpen = false)} onsynced={handleSynced} pairs={syncModalPairs} withDataInRange={syncModalWithData} />

<!-- Chart Settings Modal (global or per-card depending on settingsTargetSlug) -->
<ChartSettingsModal
    axisContext={settingsAxisContext}
    axisDomain="fx"
    availableAssets={availableAssetsList}
    availablePairs={pairs.map((p) => `${p.config.base}-${p.config.quote}`)}
    {signalDefinitions}
    {signalBackendError}
    onretrySignalBackend={retryBackendSignals}
    backendPreviewSignalResolver={settingsTargetSlug ? resolveSettingsBackendPreview : undefined}
    backendPreviewLiveResolver={resolveGlobalBackendPreview}
    open={settingsModalOpen}
    mode={settingsTargetSlug ? 'pair' : 'global'}
    onclose={() => {
        settingsModalOpen = false;
        settingsTargetSlug = null;
    }}
    onsave={handleSettingsSave}
    pairData={settingsTargetSlug
        ? pairs
              .find((p) => p.config.slug === settingsTargetSlug)
              ?.data?.map((d) => {
                  const inv = isCardInverted(settingsTargetSlug ?? '');
                  return fxPointToLineDataPoint(d, inv);
              })
        : undefined}
    signalSources={settingsSignalSources}
    settings={settingsForModal}
    calendarRangeDays={calendarReturnRangeDays(dateStart, dateEnd)}
    calendarPreviewResolver={resolveCalendarPreview}
/>
