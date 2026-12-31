<script lang="ts">
    /**
     * Asset Detail Page — Phase 06 Step 4 Part A
     *
     * Layout:
     * - Header: asset info + back button
     * - Filter bar: DateRangePicker | CurrencySelect | price summary | 2×2 button matrix
     * - Chart: PriceChartFull with overlay signals + event markers
     * - Foldable panels: Aesthetics, Data Editor (placeholder), Measures, Signals
     * - Metadata section (accordion, readonly)
     * - AssetModal for edit
     *
     * Uses Svelte 5 runes. Reference: fx/[pair]/+page.svelte
     */
    import {onDestroy, onMount, tick, untrack} from 'svelte';
    import {onPricesCaughtUp} from '$lib/features/price-refresh/onPricesCaughtUp';
    import {page} from '$app/stores';
    import {goto} from '$app/navigation';
    import {_ as t} from '$lib/i18n';
    import {get} from 'svelte/store';
    import {zodiosApi} from '$lib/api';
    import {logLocalError} from '$lib/api/apiErrorConsole';
    import {ChartLine, IdCard, Pencil, RefreshCw, Shield} from 'lucide-svelte';
    import {CloseButton} from '$lib/components/ui/button';
    import AssetDataEditorSection from '$lib/features/assets/AssetDataEditorSection.svelte';
    import {ensureTypesLoaded, getEventTypeEmoji, typesVersion} from '$lib/features/transactions/transactionTypeStore';
    import {toasts} from '$lib/stores/app/toastStore.svelte';
    import AssetDetailChartSection from '$lib/features/assets/detail/AssetDetailChartSection.svelte';
    import type {EventMarker} from '$lib/components/charts/PriceChartFull.svelte';
    import ChartSignalsSection from '$lib/features/signals/components/ChartSignalsSection.svelte';
    import type {SignalDataSummary} from '$lib/features/signals/components/ChartSignalsSection.svelte';
    import MeasurePanel from '$lib/features/signals/components/MeasurePanel.svelte';
    import AssetModal from '$lib/features/assets/AssetModal.svelte';
    import AssetPriceSummary from '$lib/features/assets/AssetPriceSummary.svelte';
    import {fetchSeriesRangeDelta, summaryRangeDelta} from '$lib/features/assets/detail/assetDetailRangeChange';
    import type {RangeDelta} from '$lib/utils/rangeChange';
    import type {AssetChartPrimaryMode} from '$lib/features/assets/detail/AssetChartModeToggle.svelte';
    import DetailSignalsPanel from '$lib/features/detail-chart/DetailSignalsPanel.svelte';
    import DetailMeasuresSection from '$lib/features/detail-chart/DetailMeasuresSection.svelte';
    import AssetDetailHeader from '$lib/features/assets/detail/AssetDetailHeader.svelte';
    import AssetProfileTab from '$lib/features/assets/detail/AssetProfileTab.svelte';
    import AssetProfileEditor from '$lib/features/assets/detail/AssetProfileEditor.svelte';
    import ProfileHistoryModal from '$lib/features/assets/profile/ProfileHistoryModal.svelte';
    import {invalidateAssetProfile} from '$lib/features/assets/profile/profileStore';
    import {onRealigned, profileRealign} from '$lib/features/assets/profile/profileRealign.svelte';
    import {createProfileBulkRefresh, type ProfileBulkRefresh} from '$lib/features/assets/profile/profileBulkRefresh.svelte';
    import ProfileRealignModal from '$lib/features/assets/profile/ProfileRealignModal.svelte';
    import {forgetProfileOnVisit} from '$lib/features/assets/profile/profileVisit.svelte';
    import {assetLastRead} from '$lib/features/assets/enrichers/enrichersEditState';
    import AssetDetailToolbarActions from '$lib/features/assets/detail/AssetDetailToolbarActions.svelte';
    import {pageBusy} from '$lib/stores/app/pageBusy.svelte';
    import FxPairAddModal from '$lib/features/fx/FxPairAddModal.svelte';
    import {DataQualityBanner} from '$lib/components/ui/feedback';
    import type {DataQualityIssue} from '$lib/components/ui/feedback/DataQualityBanner.svelte';
    import PageSyncModal from '$lib/components/ui/modals/PageSyncModal.svelte';
    import AssetRiskTab from '$lib/features/risk/AssetRiskTab.svelte';
    import {riskFreeRate} from '$lib/features/risk/riskFreeRateStore.svelte';
    import DateRangePicker from '$lib/components/ui/date/DateRangePicker.svelte';
    import type {LineDataPoint} from '$lib/components/charts/LineChart.svelte';
    import {buildCalendarChartData, buildCalendarComparisonSignals, buildChartEventMarkers, buildSignalSummaries, groupCalendarComparisonStates, groupCalendarPairStates, hasFactualPeerData, toLineData, type AssetDetailOverlaysInput} from '$lib/features/assets/detail/assetDetailOverlays';
    import {readsRiskFreeRate, type RenderedSignal, type SignalConfig} from '$lib/features/signals';
    import {detailModesForPrimaryView, getSettingsForPair} from '$lib/stores/chartSettingsStore.svelte';
    import {createChartPageSettings, trackWhenAsked} from '$lib/features/signals/chartPageSettings';
    import {ensureCurrenciesLoaded} from '$lib/stores/reference/currencyStore';
    import {currencyFlag} from '$lib/utils/currency/currencyFlag.svelte';
    import {fetchFxRoutes, invalidateFxRoutes} from '$lib/stores/reference/fxRoutesStore';
    import {loadAssetCatalogue, loadCatalogueAsset, markAssetCatalogueStale} from '$lib/stores/reference/assetStore';
    import {extractErrorMessage} from '$lib/utils/trySave';
    import {currentLanguage} from '$lib/stores/app/language';
    import type {ViewMode, ChartType} from '$lib/components/charts/ChartToolbar.svelte';
    import type {LayoutMode} from '$lib/utils/layout/responsiveLayout.svelte';
    import PageToolbar from '$lib/components/ui/toolbar/PageToolbar.svelte';
    import {ensureFxRangeLoaded, getFxStore} from '$lib/features/fx/fxStoreRegistry';
    import {invalidateAssetPriceStore} from '$lib/stores/assetPriceStoreRegistry';
    import {settleOnDay} from '$lib/stores/allPeriod';
    import {createDateRangeController} from '$lib/features/dashboard/dateRangeController.svelte';
    import {hasStoredPointInRange} from '$lib/utils/sync/syncHelpers';
    import {buildIdentifiersList, softIdentifiers} from '$lib/utils/assetTypes';
    import {ensureAssetProvidersCached, getAssetProviderIconUrl, getAssetProviderName, isParametricProvider, assetProvidersVersion} from '$lib/utils/providerHelpers';
    import {replaceHistoryDateRange} from '$lib/utils/url/dateRangeUrl';
    import {buildTabUrlFromLocation, getResolvedTabParam} from '$lib/utils/url/tabUrl';
    import {todayIso} from '$lib/utils/dateOnly';
    import type {AssetDetail, ProviderAssignmentFlat} from '$lib/types';
    import {buildOverlaySignalInfoMap} from '$lib/components/charts/signalLabel';
    import {fxPairSlugsOf} from '$lib/features/signals/comparisonSeries';
    import {forgetCalendarConversions} from '$lib/features/signals/calendarReturnAnswers';
    import {earliestComparisonDate, type ComparisonAssetsLoadResult} from '$lib/features/signals/loadComparisonData';
    import {createComparisonLoader} from '$lib/features/signals/comparisonLoader.svelte';
    import {
        calendarComparisonFingerprint as chartCalendarComparisonFingerprint,
        calendarDataFingerprint as chartCalendarDataFingerprint,
        fxPairTargetsOf,
        priceComparisonLoadFingerprint as chartPriceComparisonLoadFingerprint,
        priceComparisonRuntimeIsAuthoritative as chartPriceComparisonRuntimeIsAuthoritative,
    } from '$lib/features/assets/detail/assetDetailChartRequest';
    import {comparisonAssetIds as comparisonPeerAssetIds, detailPageSignalSources, signalDataContextFingerprint} from '$lib/features/signals/chartPageSignals';
    import {renderBackendResults, renderCalendarPairComparisons, renderLocalSignals, type SignalDataSources} from '$lib/features/signals/chartSignalRendering';
    import {collectConfigurableSecondaryAxes} from '$lib/components/charts/chartCoreHelpers';
    import {clearAssetPageAnswers} from '$lib/stores/signalResultCache';
    import {AssetDetailLive} from '$lib/features/assets/detail/assetDetailLive.svelte';
    import {catalogueError, createAssetDetailChartLoad} from '$lib/features/assets/detail/assetDetailChartLoad.svelte';
    import {createAssetDetailRollingReturn} from '$lib/features/assets/detail/assetDetailRollingReturn.svelte';
    import {assetDetailAxisRows, assetDetailSyncAssets, mainLineInfo, panelSignalConfigs, primaryAxisKind} from '$lib/features/assets/detail/assetDetailSignalViews';
    import {createAssetDetailSync, type AssetDetailSyncInput} from '$lib/features/assets/detail/assetDetailSync.svelte';
    import {buildAssetDetailIssues, buildRequiredFxPairs, type AssetDetailIssuesInput, type RequiredFxPairInfo, type RequiredFxPairsInput} from '$lib/features/assets/detail/assetDetailFxRequirements';
    import {displayCurrencyAfterFxPairCreated, fxPairCreateDefaults} from '$lib/features/assets/detail/assetDetailFxPair';
    import {backendRequestFingerprint} from '$lib/features/signals/pageSignalHelpers';
    import {prepareAiExport, type AiExportStep, type PreparedAiExport} from '$lib/features/ai-export/aiExportClipboard';
    import type {AiExportOptionsSelection} from '$lib/features/ai-export/aiExportOptions';
    import {aiExportCatalogLoader, emptyAiExportCompatibility, type AiExportCatalogCompatibilityResult} from '$lib/features/ai-export/catalog/compatibility';
    import {buildAiExportMenuLabels, getAiExportSuccessMessages} from '$lib/features/ai-export/ui';
    import {getClientSessionGeneration, isClientSessionCurrent} from '$lib/stores/app/clientSession';
    import type {FxPairCreatedDetail, FxPairSyncCompleteDetail} from '$lib/services/fxCreationSync';
    import {buildTransactionsFiltersUrl} from '$lib/features/transactions/filterState';
    import {guideAnchor} from '$lib/features/onboarding/guideAnchors.svelte';
    import {onboardingGuide} from '$lib/features/onboarding/onboardingGuide.svelte';

    const DISABLED_AI_EXPORT_COMPATIBILITY = emptyAiExportCompatibility();

    // =========================================================================
    // Page data
    // =========================================================================

    interface Props {
        data: {assetId: number};
    }

    let {data}: Props = $props();
    let pageAlive = true;
    onDestroy(() => {
        pageAlive = false;
    });

    const ASSET_DETAIL_TAB_IDS = ['overview', 'profile', 'risk'] as const;
    type AssetDetailTabId = (typeof ASSET_DETAIL_TAB_IDS)[number];
    let activeTab = $state<AssetDetailTabId>('overview');

    $effect(() => {
        activeTab = getResolvedTabParam($page.url.searchParams, ASSET_DETAIL_TAB_IDS, 'overview');
    });

    // =========================================================================
    // State
    // =========================================================================

    let assetInfo = $state<AssetDetail | null>(null);
    let providerAssignment = $state<ProviderAssignmentFlat | null>(null);
    // Unknown is not "manual": until the assignment request settles, Sync is merely disabled.
    let providerAssignmentLoaded = $state(false);
    /** How many enrichers the asset has; null until known (the dot waits for it). */
    let assetEnricherCount = $state<number | null>(null);
    /** The asset's enrichers as `GET /assets` answers them: the asset window edits them (plan 68, E8a). */
    let assetEnrichers = $state<{config: Record<string, any>; state: Record<string, any>; page_urls: Record<string, string>} | null>(null);
    /** The asset's enrichers as the «Profilo» tab and «Riallinea» read them: how many and the last read; `null` not known yet. */
    const profileEnrichers = $derived(assetEnricherCount === null ? null : {count: assetEnricherCount, lastRead: assetEnrichers ? assetLastRead(assetEnrichers.config, assetEnrichers.state) : null});
    /** Bumped after anything that writes the profile: the «Profilo» tab reads again. */
    let profileRefreshKey = $state(0);
    /** «Modifica i dati» of the «Profilo» tab (plan 68, E9b2): the profile window in save mode. */
    let profileEditOpen = $state(false);
    /** The voice whose «Storia del dato» is open (plan 68, E6b); null when closed. */
    let profileHistoryKey = $state<string | null>(null);
    // The dots (plan 68, E3): «Panoramica» without a price provider, «Profilo» without an enricher — both once known.
    let assetDetailTabs = $derived([
        {id: 'overview', label: $t('risk.assetDetail.overviewTab'), icon: ChartLine, testId: 'asset-detail-tab-overview', dot: providerAssignmentLoaded && providerAssignment === null ? {label: $t('risk.assetDetail.overviewNoPriceProvider')} : undefined},
        {id: 'profile', label: $t('risk.assetDetail.profileTab'), icon: IdCard, testId: 'asset-detail-tab-profile', guideAnchor: 'asset.detail.profile', dot: assetEnricherCount === 0 ? {label: $t('risk.assetDetail.profileNoEnrichers')} : undefined},
        {id: 'risk', label: $t('risk.assetDetail.riskScenariosTab'), icon: Shield, testId: 'asset-detail-tab-risk', guideAnchor: 'asset.detail.risk'},
    ]);
    // What the chart asks of the server, and what it answered: the asset's prices and events, the signals over them, the rolling return
    const chartLoad = createAssetDetailChartLoad({
        assetId: () => data.assetId,
        alive: () => pageAlive,
        dateStart: () => dateStart,
        dateEnd: () => dateEnd,
        isMaxPending: () => isMaxPending,
        allPeriod: () => dateRange.allPeriod,
        displayCurrency: () => displayCurrency,
        assetInfo: () => assetInfo,
        primaryMode: () => primaryMode,
        signals: () => signals,
        calendarWindowDays: () => calendarWindowDays,
        allAssets: () => allAssets,
        setComparisonEvents: (value) => (comparisons.events = value),
        resolveMaxStart: () => resolveMaxStartFromChartData(),
        calendarComparisonFingerprint: (configs) => calendarComparisonFingerprint(configs),
        calendarDataFingerprint: (configs, windowDays) => calendarDataFingerprint(configs, windowDays),
    });
    const {catalogue, loadCalendarPairComparisons, loadChartData} = chartLoad;
    let chartData = $derived(chartLoad.chartData);
    let events = $derived(chartLoad.events);
    // What the chart compares the asset with: the loads and the events of the compared assets (the two detail pages' own)
    const comparisons = createComparisonLoader({
        mounted: () => pageAlive,
        drawsComparisons: () => primaryMode === 'price',
        subject: () => String(data.assetId),
        signals: () => signals,
        range: () => ({start: comparisonStart, end: dateEnd}),
        period: () => ({start: dateStart, end: dateEnd, isMax: activePreset === 'MAX'}),
        assets: () => allAssets,
        peerIds: (configs) => comparisonAssetIds(configs),
        fingerprint: (configs) => priceComparisonLoadFingerprint(configs),
        isHeld: (configs) => priceComparisonRuntimeIsAuthoritative(configs),
        hasOwnData: () => lineData.length > 0,
        targetCurrency: () => displayCurrency || undefined,
        showEarliestStart: (loaded) => showEarliestStart(loaded),
        refreshOverlays: () => overlayDataVersion++,
    });
    const {maybeLoadComparison, loadSignalFxPairs} = comparisons;

    let loading = $derived(chartLoad.loading);
    let riskRefreshVersion = $state(0);
    /** A raw message or an i18n key prefixed with `_i18n:` (`catalogueError`), translated below */
    let error = $derived(chartLoad.error);
    let syncing = $state(false);

    /** Reactively resolved error message — translates i18n keys when language changes */
    let errorMessage = $derived.by(() => {
        if (!error) return null;
        return error.startsWith('_i18n:') ? $t(error.slice(6), {values: {id: String(data.assetId)}}) : error;
    });

    // Date range — the global store is the source of truth. The shared controller keeps the page's mirror of it: the
    // resolved dates the requests use, the picker's «min» while «All» waits for its first day, and «All» as the shared
    // steps see it (`dateRange.allPeriod`). The picker is bound to the controller; the page reads these aliases.
    const dateRange = createDateRangeController((rawStart, rawEnd) => void handleDateRangeChange(rawStart, rawEnd));
    // A chosen badge stays true when the day changes with the page open.
    onMount(() => dateRange.followToday());
    let dateStart = $derived(dateRange.start);
    let dateEnd = $derived(dateRange.end);
    let isMaxPending = $derived(dateRange.isMaxPending);
    let activePreset = $derived(dateRange.activePreset);

    /**
     * Sentinel-aware values for building URLs (own history + cross-page nav
     * links). While "All" is the active selection, these stay "min"/"max"
     * (generic) instead of a concrete resolved date, for the lifetime of the
     * selection — not just until the real date is resolved.
     */
    let urlDateStart = $derived(activePreset === 'MAX' ? 'min' : dateStart);
    let urlDateEnd = $derived(activePreset === 'MAX' ? 'max' : dateEnd);
    let syncDateStart = $derived(activePreset === 'MAX' ? 'min' : dateStart);
    /**
     * Where the comparisons are asked from (Y2-CMP). With «All» a comparison starts on its own first price — the server resolves `min` per asset —
     * and not on the day this asset starts: a comparison older than the page's own series is drawn from where it begins.
     */
    let comparisonStart = $derived(activePreset === 'MAX' ? 'min' : dateStart);
    let viewMode: ViewMode = $state('percentage');
    let chartType: ChartType = $state('line');
    let displayCurrency = $state('');
    // The rolling return: the chart's second mode and its window (the card reads it as it is)
    const rollingReturn = createAssetDetailRollingReturn({
        assetId: () => data.assetId,
        settings: () => settings,
        period: () => ({start: dateStart, end: dateEnd}),
        viewMode: () => viewMode,
        returnView: () => chartLoad.calendarReturnView,
        snapshotIsCurrent: () => calendarSnapshotIsCurrent,
        hasFactualPeerData: () => hasFactualPeerData(overlaysState),
        save: (patch) => chartSettings.save(patch),
        stopMeasure: (leaving) => (leaving === 'price' ? measurePanel : calendarMeasurePanel)?.stopMeasureMode(),
        onModeChange: (mode) => loadForPrimaryMode(mode),
        onWindowChange: () => void trackChartLoad('asset-calendar-window'),
    });
    let primaryMode = $derived(rollingReturn.primaryMode);
    let calendarReturnView = $derived(chartLoad.calendarReturnView);
    let calendarComparisonViews = $derived(chartLoad.calendarComparisonViews);
    let calendarPairViews = $derived(chartLoad.calendarPairViews);
    let calendarComparisonProblems = $derived(chartLoad.calendarComparisonProblems);
    let calendarComparisonFxFailures = $derived(chartLoad.calendarComparisonFxFailures);
    let calendarSnapshotFingerprint = $derived(chartLoad.calendarSnapshotFingerprint);
    let refreshRequestGeneration = 0;

    // Foldable panels
    let showAesthetics = $state(false);
    let showMeasures = $state(false);
    let showCalendarMeasures = $state(false);
    let showSignals = $state(false);
    let showDataEditor = $state(false);

    // Filter bar layout is now owned by PageToolbar (shared with dashboard/broker-detail/assets
    // list) — layoutMode is bound out (see bind:layoutMode below) for the one usage elsewhere on
    // this page (editor tip text). Tune live via window.__lfLayouts.assetDetail.thresholds.<field>.
    let pageLayoutMode = $state<LayoutMode>('denseRow');
    /** Mirrors the DateRangePicker's own effective 2-row max-width, passed down into
     *  AssetPriceSummary so its Center content can be capped to the SAME pixel value when
     *  filtersStacked (matches the established dashboard/brokerDetail/fxList "giustificata"
     *  pattern). MUST start non-undefined (390 = DateRangePicker's own maxWidthTwoRow default)
     *  — Svelte forbids bind:key={undefined} when the child prop has a declared fallback. */
    let pickerMaxWidth = $state<number>(390);

    // Chart settings
    let settings = $derived(getSettingsForPair(`asset-${data.assetId}`, 'assets'));
    let signals = $derived<SignalConfig[]>([...settings.signals]);
    const chartSettings = createChartPageSettings({key: () => `asset-${data.assetId}`, settings: () => settings, signals: () => signals});
    let calendarWindowDays = $derived(rollingReturn.windowDays);
    let calendarSnapshotIsCurrent = $derived.by(() => calendarSnapshotFingerprint === calendarDataFingerprint(signals));
    let signalDefinitions = $derived(chartLoad.signalDefinitions);
    let signalInstanceResults = $derived(chartLoad.signalInstanceResults);
    let signalCatalogFailed = $derived(chartLoad.signalCatalogFailed);
    let signalRequestFailed = $derived(chartLoad.signalRequestFailed);
    let signalsLoading = $derived(chartLoad.signalsLoading);
    let signalBackendError = $derived(signalCatalogFailed ? $t('chartSettings.signalCatalogUnavailable') : signalRequestFailed ? $t('chartSettings.signalResultsUnavailable') : null);

    $effect(() => rollingReturn.hydrateCalendarWindow());
    // Measure panel
    let measureMode = $state(false);
    let measureSignals: RenderedSignal[] = $state([]);
    let measurePanel: MeasurePanel | undefined = $state(undefined);
    let calendarMeasureMode = $state(false);
    let calendarMeasureSignals: RenderedSignal[] = $state([]);
    let calendarMeasurePanel: MeasurePanel | undefined = $state(undefined);

    // Editor panel state save/restore
    let savedPanelStates: {aesthetics: boolean; measures: boolean; signals: boolean} | null = $state(null);

    // Data editor state
    let savingEdit = $state(false);
    let editorDirtyCount = $state(0);
    let pendingPreviewSignal: RenderedSignal | null = $state(null);
    let assetDataEditorRef: AssetDataEditorSection | undefined = $state(undefined);

    let overlayDataVersion = $state(0);
    let signalPanelConfigs = $derived.by(() => {
        void overlayDataVersion;
        return panelSignalConfigs(signals);
    });
    let editModalOpen = $state(false);
    /** This opening of the asset window starts with the enrichers' window on top (the «Profilo» tab's «Configura», E6c). */
    let editModalEnrichers = $state(false);

    // Edit data — computed on-demand when modal opens (NOT $derived, to avoid effect loops)
    let editDataForModal = $state<ReturnType<typeof buildEditData>>(null);

    let assetEditOpening = false;

    /**
     * Open the asset window; `withEnrichers` for this opening only, so every other way in opens it plain. Its save sends
     * every field back, so the asset's row is asked to the server first, never taken from the session catalogue.
     */
    async function openAssetEdit(withEnrichers = false): Promise<void> {
        if (assetEditOpening) return;
        assetEditOpening = true;
        const assetId = data.assetId;
        const session = getClientSessionGeneration();
        const current = () => pageAlive && data.assetId === assetId && isClientSessionCurrent(session);
        try {
            markAssetCatalogueStale();
            const found = await applyCatalogueRow();
            if (!current()) return;
            if (!found) {
                toasts.error($t('assetDetail.notFound', {values: {id: String(assetId)}}));
                return;
            }
        } catch (e) {
            if (current()) toasts.error(extractErrorMessage(e, $t('common.errorOccurred')));
            return;
        } finally {
            assetEditOpening = false;
        }
        editDataForModal = buildEditData();
        editModalEnrichers = withEnrichers;
        editModalOpen = true;
    }

    // 87 B6: opening the page on an asset, or moving to another one, forgets that asset's profile reads — a profile
    // written while the user was elsewhere (weekly read, read after a save, merge, another browser tab) is read again
    forgetProfileOnVisit(() => data.assetId);

    /** A read of this asset's enrichers ended: the «Profilo» tab, and the last read, follow (87 B4, B7). */
    async function afterProfileRead(assetIds: number[]) {
        if (!assetIds.includes(data.assetId)) return;
        profileRefreshKey += 1;
        await loadAssetEnrichers();
    }

    // The one «Riallinea» of the app (87 B7): the read after a save, started here or on the Asset page, ends here too
    $effect(() => onRealigned((id) => afterProfileRead([id])));

    /**
     * «Riallinea» of the header on the «Profilo» tab (87 B4, B7, RA-1): its window, with the «Arricchitori» section,
     * reads on «Avvia». One run per asset, kept while the page lives: a read left going on one asset never blocks the next,
     * and a click while it reads opens the window on it again.
     */
    const realignRuns = new Map<number, ProfileBulkRefresh>();
    function realignRunOf(assetId: number): ProfileBulkRefresh {
        let run = realignRuns.get(assetId);
        if (!run) {
            run = createProfileBulkRefresh({after: afterProfileRead});
            realignRuns.set(assetId, run);
        }
        return run;
    }
    const realignRun = $derived(realignRunOf(data.assetId));
    let realignOpen = $state(false);

    // Cross-domain data for signals
    let allConfiguredFxSlugs: string[] = $state([]);
    let allAssets: Array<{id: number; display_name: string; icon_url?: string | null; asset_type?: string | null; currency?: string; is_benchmark?: boolean; quote_base_quantity?: number | null}> = $state([]);

    // The asset's enrichers, read once: the «Profilo» dot and the asset window's list. The description, the sectors and
    // the countries are the profile's (plan 68, E9): the asset window reads them from there
    let enrichersLoaded = $state(false);

    // AI export (page toolbar) — dropdown open/position handled internally by AiExportMenu
    let assetAiExportCompatibility = $state<AiExportCatalogCompatibilityResult>(DISABLED_AI_EXPORT_COMPATIBILITY);
    let assetAiExportCatalogLoading = $state(true);
    let assetAiExportCatalogFailed = $state(false);
    let assetAiExportLabels = $derived(buildAiExportMenuLabels($t, assetAiExportCompatibility, $t('assetDetail.aiExport')));

    // Provider icon for header badge
    let providerIconUrl = $state<string | null>(null);

    // FX pair add modal (opened from FX warning or banner)
    let showFxPairAddModal = $state(false);
    /** Pre-filled slug for FxPairAddModal (e.g. "EUR-RON" from banner) */
    let fxPairCreateSlug = $state('');

    // =========================================================================
    // Derived
    // =========================================================================

    /** True when the chart end date is today (or later) → show live price from provider. Today on the user's calendar,
     *  like `dateEnd`: the UTC date is already tomorrow in the evening west of Greenwich (Z-3). */
    let isHeadToday = $derived(dateEnd >= todayIso());

    /** The page state the chart’s overlay builders read, through getters: the same reads as the former derived blocks. */
    const overlaysState: AssetDetailOverlaysInput = {
        get signals() {
            return signals;
        },
        get assets() {
            return allAssets;
        },
        get events() {
            return events;
        },
        get comparisonEvents() {
            return comparisons.events;
        },
        get displayCurrency() {
            return displayCurrency;
        },
        get assetCurrency() {
            return assetInfo?.currency;
        },
        get assetQuoteBase() {
            return assetInfo?.quote_base_quantity;
        },
        get eventTypeEmoji() {
            void $typesVersion; // the emoji of a type is the backend's table: redraw the markers when it arrives
            return getEventTypeEmoji;
        },
        get primaryMode() {
            return primaryMode;
        },
        get calendarSnapshotIsCurrent() {
            return calendarSnapshotIsCurrent;
        },
        get calendarReturnView() {
            return calendarReturnView;
        },
        get calendarComparisonViews() {
            return calendarComparisonViews;
        },
        get calendarComparisonProblems() {
            return calendarComparisonProblems;
        },
        get calendarPairViews() {
            return calendarPairViews;
        },
        get signalDefinitionsByType() {
            return signalDefinitionsByType;
        },
        get signalInstanceResults() {
            return signalInstanceResults;
        },
        get backendOverlaySignals() {
            return backendOverlaySignals;
        },
        get overlaySignals() {
            return overlaySignals;
        },
        comparisonAssetIds: (configs) => comparisonAssetIds(configs),
        assetFallbackLabel: (assetId) => fxRequirementsState.assetFallbackLabel(assetId),
    };

    let lineData: LineDataPoint[] = $derived(toLineData(chartData));
    let calendarChartData = $derived.by(() => buildCalendarChartData(overlaysState));
    let activeChartData = $derived(primaryMode === 'price' ? lineData : calendarChartData);
    let chartSeriesState = $derived.by(() => {
        if (primaryMode === 'calendar-return') return rollingReturn.chartState;
        if (loading) return 'loading';
        return lineData.length > 0 ? 'ready' : error ? 'error' : 'unavailable';
    });

    /** The chart's mode changed and is saved (`rollingReturn.setPrimaryMode`): what the new mode draws is loaded. */
    function loadForPrimaryMode(mode: AssetChartPrimaryMode) {
        if (mode === 'calendar-return') {
            void trackChartLoad('asset-mode');
        } else {
            void trackComparisonLoad('asset-mode');
            void loadSignalFxPairs();
            const hasBackendSignals = signals.some((config) => signalDefinitionsByType.get(config.signalType)?.source === 'backend');
            if (hasBackendSignals) void trackChartLoad('asset-mode');
        }
    }

    // #R3-4 — derive "parametric" status from provider kind (instead of hardcoded code),
    // so the detail page picks the "Regenerate" label for any parametric_generation provider.
    // Depends on assetProvidersVersion to re-evaluate after the providers cache is loaded.
    let isParametric = $derived.by(() => {
        void $assetProvidersVersion;
        return isParametricProvider(providerAssignment?.provider_code);
    });
    // The providers' names come from the same cache, which may land after the asset (both load in parallel): read in the
    // template alone, a name read before it kept the raw code (`yfinance`) for good.
    let assetProviderName = $derived.by(() => {
        void $assetProvidersVersion;
        return assetInfo?.provider_code ? getAssetProviderName(assetInfo.provider_code) : '';
    });
    let isManualOnly = $derived(providerAssignmentLoaded && !providerAssignment);
    let isInactive = $derived(assetInfo?.active === false);
    let syncDisabledReason = $derived(isManualOnly ? $t('assetDetail.syncDisabledManual') : isInactive ? $t('assetDetail.syncDisabledInactive') : '');
    let syncBlocked = $derived(isManualOnly || isInactive);
    /** True when OHLCV price data is available (enables candlestick chart) */
    let hasOhlcv = $derived(lineData.some((p) => p.open != null));
    // Reset to line chart when OHLCV becomes unavailable (e.g. date range with no data)
    $effect(() => {
        if (!hasOhlcv) chartType = 'line';
    });
    /** Settings that don't apply in candlestick mode — greyed out in aesthetics panel */
    let disabledAesthetics = $derived(primaryMode === 'price' && (chartType as string) === 'candlestick' ? new Set(['colorByBaseline', 'areaFill', 'staleGradient']) : new Set<string>());

    /** First data point date — used for "no data before" banner */
    let firstDataDate = $derived(chartData.length > 0 ? chartData[0].date : null);
    /** True when the selected date range starts before the first available data point */
    let rangeStartsBeforeData = $derived(firstDataDate != null && dateStart < firstDataDate);

    /** First date with FX-converted data (original_close present) — null if no conversion active */
    let fxFirstConvertedDate = $derived.by(() => {
        if (!displayCurrency || !assetInfo || displayCurrency === assetInfo.currency) return null;
        for (const p of chartData) {
            if (p.original_close != null) return p.date as string;
        }
        return null;
    });

    /** True when conversion is active but earliest chart points lack FX rates */
    let hasFxDataGap = $derived.by(() => {
        if (!displayCurrency || !assetInfo || displayCurrency === assetInfo.currency) return false;
        if (fxConversionMissing) return false; // FX pair doesn't exist at all → different warning
        if (chartData.length === 0) return false;
        // Case 1: first chart point has no conversion but later points do (partial gap)
        if (fxFirstConvertedDate && chartData[0].original_close == null && fxFirstConvertedDate > chartData[0].date) return true;
        // Case 2: FX pair exists but NO chart point has original_close at all (0 rates, or all rates after window)
        // (chartData.length > 0 already guaranteed by the guard above)
        return !fxFirstConvertedDate;
    });

    /** The summary shows the live quote: the range ends today and a live price is there. */
    let liveShown = $derived.by(() => isHeadToday && live.currentPrice != null);

    /** Effective last price: live from provider when head = today, otherwise last chart close */
    let lastPrice = $derived.by(() => {
        if (liveShown) return live.currentPrice;
        if (chartData.length === 0) return null;
        const last = chartData[chartData.length - 1];
        return last?.close != null ? Number(last.close) : null;
    });

    /** The currency of `lastPrice`: its own, never the selected one, which the prices on screen may not be in yet. */
    let lastPriceCurrency = $derived.by(() => {
        const own = liveShown ? live.priceCurrency : chartData[chartData.length - 1]?.currency;
        return own || displayCurrency || assetInfo?.currency || '';
    });

    // The Δ over the range is the backend's (X-R59): the live quote's comes with each poll (`live.rangeDelta`), the stored
    // series' is asked here — when the asset, the range or the display currency changes, and after a reload
    // (`seriesRangeDeltaRefresh`). A Δ of another context is cleared at once: never one beside another range's price.
    // It completes what the page is doing, so it joins the page's token (N55): the Refresh button waits for it after the
    // user's request, and stays still through the reload that follows a sync, which `handleRefresh()` runs without one (P3).
    let seriesRangeDelta = $state<RangeDelta | null>(null);
    let seriesRangeDeltaRefresh = $state(0);
    let seriesRangeDeltaVersion = 0;
    let seriesRangeDeltaKey: string | null = null;

    /** The currency the Δ is asked in: the display one only when the chart is really converted (a missing pair shows native prices). */
    let deltaCurrency = $derived.by(() => (fxConversionMissing ? assetInfo?.currency : displayCurrency || assetInfo?.currency));
    /** The Δ and the price beside it speak of one currency and one period: not while the prices on screen are still the ones before. */
    let deltaIsOfThePrice = $derived(lastPriceCurrency === deltaCurrency && (liveShown || chartLoad.pricesAreOfThePeriod));
    let summaryDelta = $derived.by(() => (deltaIsOfThePrice ? summaryRangeDelta(liveShown, live.rangeDelta, seriesRangeDelta) : {abs: null, pct: null}));
    let deltaPercent = $derived(summaryDelta.pct);
    let deltaAbs = $derived(summaryDelta.abs);

    async function loadSeriesRangeDelta(assetId: number, start: string, end: string, targetCurrency: string | null): Promise<void> {
        const version = ++seriesRangeDeltaVersion;
        const sessionGeneration = getClientSessionGeneration();
        const key = `${assetId} ${start}…${end} ${targetCurrency ?? ''}`;
        if (key !== seriesRangeDeltaKey) seriesRangeDelta = null;
        try {
            const delta = await fetchSeriesRangeDelta({assetId, asOf: end, dateStart: start, targetCurrency});
            if (version !== seriesRangeDeltaVersion || !isClientSessionCurrent(sessionGeneration)) return;
            seriesRangeDelta = delta;
            seriesRangeDeltaKey = key;
        } catch (requestError) {
            if (version !== seriesRangeDeltaVersion) return;
            logLocalError('Failed to fetch the change of the asset over the range:', requestError);
        }
    }

    $effect(() => {
        const assetId = assetInfo?.id;
        const nativeCurrency = assetInfo?.currency;
        const [start, end] = [dateStart, dateEnd];
        // In the display currency only when the chart is really converted: with the pair missing the summary shows native prices.
        const targetCurrency = displayCurrency && nativeCurrency && displayCurrency !== nativeCurrency && !fxConversionMissing ? displayCurrency : null;
        void seriesRangeDeltaRefresh;
        if (!assetId) return;
        untrack(() => void pageBusy.join('asset-detail-range-delta', () => loadSeriesRangeDelta(assetId, start, end, targetCurrency)));
    });

    let userUrl = $derived(assetInfo?.user_url || null);
    let providerExternalUrl = $derived(providerAssignment?.provider_url || null);

    /** True when display currency differs from asset currency and FX pair is not configured */
    let fxConversionMissing = $derived.by(() => {
        if (!assetInfo || !displayCurrency || displayCurrency === assetInfo.currency) return false;
        const a = assetInfo.currency < displayCurrency ? assetInfo.currency : displayCurrency;
        const b = assetInfo.currency < displayCurrency ? displayCurrency : assetInfo.currency;
        const slug = `${a}-${b}`;
        return !allConfiguredFxSlugs.includes(slug);
    });

    /** Canonical FX pair slug (alphabetically ordered) for linking */
    let fxPairSlug = $derived.by(() => {
        if (!assetInfo || !displayCurrency || displayCurrency === assetInfo.currency) return '';
        const a = assetInfo.currency < displayCurrency ? assetInfo.currency : displayCurrency;
        const b = assetInfo.currency < displayCurrency ? displayCurrency : assetInfo.currency;
        return `${a}-${b}`;
    });

    /**
     * Quick-access URL to the FX pair detail page.
     * Only populated when the main FX pair is healthy (status === 'ok') — if the pair
     * is missing / no-data / partial-gap, the full-width banner already handles the
     * issue with a dedicated CTA, and a link here would be confusing or dead.
     */
    let mainFxPairUrl = $derived.by(() => {
        if (!fxPairSlug) return undefined;
        const main = requiredFxPairs.find((p) => p.slug === fxPairSlug);
        if (!main || main.status !== 'ok') return undefined;
        return `/fx/${fxPairSlug}?start=${urlDateStart}&end=${urlDateEnd}`;
    });

    /** The page state the required FX pairs and the banner issues read, through getters: the same reads, in the same order, as the former derived blocks. */
    const fxRequirementsState: RequiredFxPairsInput = {
        get displayCurrency() {
            return displayCurrency;
        },
        get asset() {
            return assetInfo;
        },
        get pageAssetId() {
            return data.assetId;
        },
        get configuredFxSlugs() {
            return allConfiguredFxSlugs;
        },
        get fxFirstConvertedDate() {
            return fxFirstConvertedDate;
        },
        get hasChartData() {
            return chartData.length > 0;
        },
        get hasFxDataGap() {
            return hasFxDataGap;
        },
        get signals() {
            return signals;
        },
        get assets() {
            return allAssets;
        },
        get primaryMode() {
            return primaryMode;
        },
        get calendarSnapshotIsCurrent() {
            return calendarSnapshotIsCurrent;
        },
        get calendarComparisonFxFailures() {
            return calendarComparisonFxFailures;
        },
        get calendarComparisonProblems() {
            return calendarComparisonProblems;
        },
        get events() {
            return events;
        },
        get comparisonEvents() {
            return comparisons.events;
        },
        get eventsLabel() {
            return $t('events.fxBannerContext') ?? 'for dividend/cash events';
        },
        assetFallbackLabel: (assetId) => $t('chartSettings.signals.assetFallback', {values: {id: String(assetId)}}),
    };

    let requiredFxPairs: RequiredFxPairInfo[] = $derived(buildRequiredFxPairs(fxRequirementsState));

    const assetDetailIssuesState: AssetDetailIssuesInput = {
        get asset() {
            return assetInfo;
        },
        get rangeStartsBeforeData() {
            return rangeStartsBeforeData;
        },
        get loading() {
            return loading;
        },
        get error() {
            return error;
        },
        get firstDataDate() {
            return firstDataDate;
        },
        get requiredFxPairs() {
            return requiredFxPairs;
        },
    };

    /** Build DataQualityIssue[] from page state for unified banner rendering */
    let assetDetailIssues: DataQualityIssue[] = $derived(buildAssetDetailIssues(assetDetailIssuesState));

    function handleBannerAction(action: string, target: string | null, _issue: DataQualityIssue) {
        if (action === 'add_fx_pair' && target) {
            fxPairCreateSlug = target;
            showFxPairAddModal = true;
        } else if (action === 'navigate_fx' && target) {
            goto(`/fx/${target}?start=${urlDateStart}&end=${urlDateEnd}`);
        } else if (action === 'sync_fx' && target) {
            sync.handleSyncPair(target);
        }
    }

    /** The asset's typed identifiers other than the ISIN and the ticker, which the «Profilo» tab shows on their own rows. */
    let otherIdentifiers = $derived.by((): [string, string][] => {
        if (!assetInfo) return [];
        return buildIdentifiersList({...(assetInfo as Record<string, unknown>), identifier_isin: null, identifier_ticker: null, identifier_other: null});
    });
    /** The free identifiers (type `OTHER`): one row of chips on the «Profilo» tab (81 U26b). */
    let freeIdentifiers = $derived(assetInfo ? softIdentifiers(assetInfo as Record<string, unknown>) : []);

    let signalDefinitionsByType = $derived(catalogue.definitionsByType);

    let backendOverlaySignals: RenderedSignal[] = $derived(renderBackendResults(signals, signalInstanceResults, signalDefinitionsByType, lineData, viewMode, (key) => $t(key)));

    // Overlay signals: the saved local signals, drawn by the one renderer with the page's data (Y-42), then the backend results.
    // A comparison reads the series its load wrote into its config; an asset that is gone is named by the signal's own
    // catalogue fallback; the page's own asset is never compared with itself.
    let signalSources: SignalDataSources = $derived(detailPageSignalSources({configs: signals, assets: allAssets, fxPairPoints: (pairSlug) => (activePreset === 'MAX' ? getFxStore(pairSlug).getAllSorted() : getFxStore(pairSlug).getRange(dateStart, dateEnd).data), selfAssetId: data.assetId}));
    let overlaySignals: RenderedSignal[] = $derived.by(() => {
        void overlayDataVersion;
        return [...renderLocalSignals(signals, signalDefinitionsByType, lineData, viewMode, signalSources, {unionAxis: true}), ...backendOverlaySignals];
    });

    let allOverlaySignals: RenderedSignal[] = $derived([...overlaySignals, ...measureSignals, ...(pendingPreviewSignal ? [pendingPreviewSignal] : [])]);
    let calendarComparisonSignals: RenderedSignal[] = $derived(buildCalendarComparisonSignals(overlaysState));
    let calendarPairSignals: RenderedSignal[] = $derived(renderCalendarPairComparisons(signals, calendarPairViews));
    let calendarOverlaySignals = $derived([...calendarComparisonSignals, ...calendarPairSignals, ...calendarMeasureSignals]);
    /** The `fx-pair` signals compared in the rolling return by the state of their view (signal ids). */
    let calendarPairComparisonState = $derived(groupCalendarPairStates(overlaysState));
    let calendarComparisonState = $derived(groupCalendarComparisonStates(overlaysState));
    let activePrimaryAxisKind = $derived(primaryAxisKind(primaryMode, viewMode));
    let activePrimaryAxisScale = $derived(settings.axisScales[activePrimaryAxisKind]);
    let activeSecondaryAxes = $derived(primaryMode === 'price' ? collectConfigurableSecondaryAxes(allOverlaySignals) : collectConfigurableSecondaryAxes(calendarOverlaySignals));
    let aestheticsAxisRows = $derived(assetDetailAxisRows({kind: activePrimaryAxisKind, settings, secondaryAxes: activeSecondaryAxes, currency: displayCurrency || assetInfo?.currency || '—', translate: (key, values) => $t(key, {values})}));

    // Signal label info for MeasurePanel and PriceChartFull tooltip
    let mainSignalInfo = $derived(mainLineInfo(assetInfo, assetInfo?.display_name ?? ''));
    let calendarMainSignalInfo = $derived(mainLineInfo(assetInfo, $t('signals.riskRollingReturn.name')));

    let overlaySignalInfoMap = $derived(buildOverlaySignalInfoMap(overlaySignals));
    let calendarOverlaySignalInfoMap = $derived(buildOverlaySignalInfoMap(calendarComparisonSignals));

    // Event markers for the chart (own events + comparison asset events)
    // E.8 — events whose FX conversion failed (conversion requested but original_value
    // stays undefined) are HIDDEN from the chart. The FX pair issue is surfaced by
    // the existing `requiredFxPairs` banner (extended below to include event currencies).
    let chartEventMarkers: EventMarker[] = $derived(buildChartEventMarkers(overlaysState));

    // Summary data per signal (point count, event counts, first date) — for ChartSignalsSection
    let signalSummaries: Map<string, SignalDataSummary> = $derived.by(() => {
        void overlayDataVersion; // recompute when overlay data changes (e.g. after sync)
        return buildSignalSummaries(overlaysState);
    });

    // =========================================================================
    // Lifecycle
    // =========================================================================

    function comparisonAssetIds(configs: SignalConfig[]): number[] {
        return comparisonPeerAssetIds(configs, data.assetId);
    }

    function calendarComparisonFingerprint(configs: SignalConfig[]): string {
        return chartCalendarComparisonFingerprint(configs, data.assetId);
    }

    function calendarDataFingerprint(configs: SignalConfig[], windowDays = calendarWindowDays): string {
        return chartCalendarDataFingerprint(configs, {assetId: data.assetId, urlDateStart, urlDateEnd, displayCurrency, nativeCurrency: assetInfo?.currency ?? '', windowDays});
    }

    function priceComparisonLoadFingerprint(configs: SignalConfig[]): string {
        return chartPriceComparisonLoadFingerprint(configs, {assetId: data.assetId, comparisonStart, dateEnd, displayCurrency});
    }

    function priceComparisonRuntimeIsAuthoritative(configs: SignalConfig[]): boolean {
        return chartPriceComparisonRuntimeIsAuthoritative(configs, data.assetId, (peerId) => comparisons.events.has(peerId));
    }

    async function retryBackendSignals() {
        await catalogue.retry('asset-signals-retry', () => loadChartData(false));
    }

    /** Full page reload: fetches all data for the current assetId */
    async function reloadPage() {
        measurePanel?.clearMeasures();
        calendarMeasurePanel?.clearMeasures();
        measureSignals = [];
        calendarMeasureSignals = [];
        measureMode = false;
        calendarMeasureMode = false;
        chartLoad.clearForAsset();
        // Reset state for new asset
        // «All» resolves against the new asset's own history, not the earliest date of the one before.
        rearmMaxPendingBeforeReload(false);
        assetInfo = null;
        providerAssignment = null;
        providerAssignmentLoaded = false;
        // Y-40 (V-1 a): the detail opens in the view chosen for this asset — in the list, or here last time.
        const openingModes = detailModesForPrimaryView(settings.primaryView);
        rollingReturn.openIn(openingModes.primaryMode);
        viewMode = openingModes.viewMode;
        comparisons.cancel();
        comparisons.forgetApplied();
        comparisons.events = new Map();
        live.resetPrice();
        seriesRangeDeltaRefresh++;
        enrichersLoaded = false;
        assetEnricherCount = null;
        assetEnrichers = null;
        providerIconUrl = null;

        await Promise.all([ensureCurrenciesLoaded(get(currentLanguage)), ensureAssetProvidersCached(), loadAssetInfo(), loadProviderAssignment(), catalogue.load(), loadFxPairSlugs(), loadAssetList()]);
        await loadChartData();
        // Resolve provider icon after data loads (use local ref to avoid TS narrowing)
        const info = assetInfo as AssetDetail | null;
        if (info?.provider_code) {
            providerIconUrl = getAssetProviderIconUrl(info.provider_code);
        }
        // Classification and enrichers: always read, the «Profilo» tab's dot needs the enrichers of an asset without
        // classification too (plan 68, E3)
        await loadAssetEnrichers();
        // Load comparison asset data after initial data is ready
        await maybeLoadComparison();
        await loadSignalFxPairs();
    }

    /** Open the data editor with the other panels closed, remembering which were open. */
    function openDataEditor() {
        savedPanelStates = {aesthetics: showAesthetics, measures: showMeasures, signals: showSignals};
        showAesthetics = false;
        showMeasures = false;
        showSignals = false;
        showDataEditor = true;
    }

    /** Leave the data editor without saving: its preview goes, the panels it folded come back. */
    function closeDataEditor() {
        showDataEditor = false;
        pendingPreviewSignal = null;
        if (savedPanelStates) {
            showAesthetics = savedPanelStates.aesthetics;
            showMeasures = savedPanelStates.measures;
            showSignals = savedPanelStates.signals;
            savedPanelStates = null;
        }
    }

    // Track previous asset id for same-route navigation detection (plain var — not $state)
    let _prevAssetId: number | undefined;

    onMount(async () => {
        _prevAssetId = data.assetId;
        // The emoji of an event's type is the backend's: fetched here, so a direct visit does not show the 📌 fallback.
        void ensureTypesLoaded().catch(() => undefined);
        // The first load holds the page's Refresh button (Y11).
        await pageBusy.track('asset-first-load', () => reloadPage());
        void loadAssetAiExportCompatibility();
        if (assetInfo) onboardingGuide.maybeStartContextual('asset_detail_guide');
    });

    // A price catch-up (the bus's `{kind: 'prices'}`, Y5-1, Z-14b): the chart on screen is asked again, in silence — the stale points stay up, nothing
    // says the page is busy — and outside `pageBusy`: it is not the user's Refresh. The compared assets' prices follow the chart (they need its days).
    onMount(() =>
        onPricesCaughtUp(async () => {
            if (!pageAlive || !assetInfo) return;
            await loadChartData(false, signals, false, true);
            if (pageAlive && primaryMode === 'price') await maybeLoadComparison(signals, true);
        }),
    );

    // Re-load everything when navigating to a different asset (same route pattern)
    $effect(() => {
        const newId = data.assetId;
        if (_prevAssetId !== undefined && newId !== _prevAssetId) {
            _prevAssetId = newId;
            // The editor holds the pending rows of the asset before, and saves under the asset on screen.
            untrack(() => {
                if (showDataEditor) closeDataEditor();
            });
            void pageBusy
                .track('asset-change', () => reloadPage())
                .then(() => {
                    if (assetInfo) onboardingGuide.maybeStartContextual('asset_detail_guide');
                });
        }
    });

    // Live current price — one poll feeds the price summary and the chart's last point (F26, decision 31): every 30 s
    // while the chart reaches today, paused while the tab is hidden or nobody uses the page. Created here, during the
    // page's initialisation, so its polling effect keeps its place among the page's effects.
    const live = new AssetDetailLive({
        get assetInfo() {
            return assetInfo;
        },
        get pageAssetId() {
            return data.assetId;
        },
        get displayCurrency() {
            return displayCurrency;
        },
        get fxConversionMissing() {
            return fxConversionMissing;
        },
        get isHeadToday() {
            return isHeadToday;
        },
        get rangeStart() {
            return dateStart;
        },
        get providerAssignment() {
            return providerAssignment;
        },
        get loading() {
            return loading;
        },
        get primaryMode() {
            return primaryMode;
        },
        get calendarReturnView() {
            return calendarReturnView;
        },
        get chartData() {
            return chartLoad.chartData;
        },
        set chartData(points) {
            chartLoad.chartData = points;
        },
        loadChartData: (force) => loadChartData(force),
    });

    // Reload chart data when displayCurrency changes (currency conversion)
    let prevDisplayCurrency = $state('');
    $effect(() => {
        const cur = displayCurrency;
        if (!cur || !prevDisplayCurrency) {
            // First run or not yet initialized — just track, don't reload
            prevDisplayCurrency = cur;
            return;
        }
        if (cur !== prevDisplayCurrency) {
            prevDisplayCurrency = cur;
            void trackChartAndComparison('asset-currency');
        }
    });

    // =========================================================================
    // Data Loading
    // =========================================================================

    /**
     * The asset's row from the session catalogue, put on the page. False when the catalogue has no such asset, or when
     * the page moved on while it was read. Throws when the catalogue cannot be read.
     */
    async function applyCatalogueRow(): Promise<boolean> {
        const assetId = data.assetId;
        const session = getClientSessionGeneration();
        // The whole catalogue, inactive assets included: an expired or delisted instrument is filed as inactive and
        // must still be able to open its own detail page.
        const row = await loadCatalogueAsset(assetId);
        if (!row || data.assetId !== assetId || !isClientSessionCurrent(session)) return false;
        const next = {...row} as unknown as AssetDetail;
        // The same row again is left alone: what reads the asset on screen has nothing to redo.
        if (JSON.stringify(next) !== JSON.stringify(assetInfo)) assetInfo = next;
        if (!displayCurrency) displayCurrency = next.currency;
        return true;
    }

    async function loadAssetInfo() {
        const assetId = data.assetId;
        const session = getClientSessionGeneration();
        try {
            const found = await applyCatalogueRow();
            // «Not found» only for the asset and the account still on the page: a session change empties the catalogue.
            if (!found && data.assetId === assetId && isClientSessionCurrent(session)) chartLoad.error = catalogueError('assetDetail.notFound');
        } catch (e: any) {
            logLocalError('Failed to load asset info:', e);
            chartLoad.error = e?.message || catalogueError('assetDetail.loadFailed');
        }
    }

    async function loadProviderAssignment() {
        try {
            const response = await zodiosApi.get_provider_assignments_api_v1_assets_provider_assignments_get({
                queries: {asset_ids: [data.assetId]},
            });
            const items = response as any[];
            providerAssignment = items.length > 0 ? (items[0] as ProviderAssignmentFlat) : null;
        } catch (e: any) {
            logLocalError('Failed to load provider assignment:', e);
        } finally {
            providerAssignmentLoaded = true;
        }
    }

    /**
     * When "All" (MAX) is pending resolution, extract the real earliest date
     * from just-loaded chart data and update the controller's start and displayed start.
     * The URL is left untouched — it keeps showing the generic "min"/"max"
     * sentinel (set in handleDateRangeChange) so the "All" selection survives
     * reloads/shares instead of freezing to a specific historical date.
     * No-op once already resolved or if there's no data yet.
     */
    function resolveMaxStartFromChartData() {
        if (!settleOnDay(dateRange.allPeriod, chartLoad.chartData[0]?.date)) return;
        const resolvedStart = dateStart;
        if (primaryMode === 'price') {
            queueMicrotask(() => {
                if (pageAlive && primaryMode === 'price' && !isMaxPending && dateStart === resolvedStart) {
                    // «All» asks its comparisons from `min`, which the page's own first day does not change: one already loaded, or on its way, is
                    // not asked again. This is for those that could not load while the page had no price of its own. The FX page has no
                    // twin of this call: its loads ask the comparisons themselves
                    void maybeLoadComparison(signals, activePreset !== 'MAX');
                }
            });
        }
    }

    /**
     * Counterpart to resolveMaxStartFromChartData(): re-arm "All" resolution
     * before a forced full reload. Once isMaxPending resolves, dateStart
     * freezes at whatever the earliest stored date was AT THAT TIME — a sync
     * "Tutti" that later reaches further into the past would silently not
     * show, because the query itself never asks for it again (it keeps using
     * the frozen, narrower dateStart). Widening dateStart back to the anchor
     * and re-arming isMaxPending lets resolveMaxStartFromChartData() pick up
     * the new true earliest date once the fresh (wide) query returns.
     */
    function rearmMaxPendingBeforeReload(dataChanged = true) {
        // FB-7b: a sync, a save or Refresh may have moved the asset's first day: it is asked again. A page that only loads the
        // asset (`reloadPage`) changed no data, and keeps the first day the session already knows
        dateRange.rearm('asset', () => (dataChanged ? [data.assetId] : []));
    }

    async function loadFxPairSlugs(propagateError = false) {
        const requestedAssetId = data.assetId;
        const sessionGeneration = getClientSessionGeneration();
        const current = () => pageAlive && data.assetId === requestedAssetId && isClientSessionCurrent(sessionGeneration);
        if (!current()) return;
        try {
            const response = await fetchFxRoutes();
            if (!current()) return;
            const items = response.items ?? [];
            const slugSet = new Set<string>();
            for (const i of items) {
                const b = i.base < i.quote ? i.base : i.quote;
                const q = i.base < i.quote ? i.quote : i.base;
                slugSet.add(`${b}-${q}`);
            }
            allConfiguredFxSlugs = [...slugSet].sort();
        } catch (e) {
            if (!current()) return;
            logLocalError('Failed to load FX pair slugs:', e);
            if (propagateError) throw e;
        }
    }

    async function loadAssetList() {
        try {
            const rows = await loadAssetCatalogue();
            allAssets = rows.map((a) => ({
                id: a.id,
                display_name: a.display_name,
                icon_url: a.icon_url ?? null,
                asset_type: a.asset_type ?? null,
                currency: a.currency ?? undefined,
                is_benchmark: a.is_benchmark === true,
                quote_base_quantity: a.quote_base_quantity ?? null,
            }));
        } catch (e) {
            logLocalError('Failed to load asset list:', e);
        }
    }

    async function loadAssetEnrichers() {
        try {
            const response = await zodiosApi.read_assets_bulk_api_v1_assets_get({
                queries: {asset_ids: [data.assetId]},
            });
            const items = response as any[];
            // The asset's enrichers (its bindings, plan 68 B3): the «Profilo» tab's dot, and the asset window's list (E8a)
            // 82 ENR-LINK: `page_urls`, the page of each enricher on its source, for the sources' list at the foot of the tab
            assetEnrichers = items.length > 0 && items[0].enrichers ? {config: items[0].enrichers.config ?? {}, state: items[0].enrichers.state ?? {}, page_urls: items[0].enrichers.page_urls ?? {}} : null;
            assetEnricherCount = items.length > 0 ? Object.keys(items[0].enrichers?.config ?? {}).length : null;
        } catch (e) {
            logLocalError('Failed to load the asset enrichers:', e);
        } finally {
            enrichersLoaded = true;
        }
    }

    /**
     * With «All», the From the date picker shows is the older of this series' first day and the oldest comparison's (Y2-CMP): the chart starts
     * there. Only the label moves: the queries of this series keep its own first day. `null`: no comparison is on the chart.
     */
    function showEarliestStart(loaded: ComparisonAssetsLoadResult | null) {
        if (activePreset !== 'MAX' || isMaxPending) return;
        const oldest = loaded === null ? null : earliestComparisonDate(loaded);
        dateRange.displayStart = oldest !== null && oldest < dateStart ? oldest : dateStart;
    }

    /**
     * RN-21 «A» (the consultant, 18/11/2026): a signal bound to the reader's risk-free rate (`x-control: "risk_free_rate"`) is
     * asked with the rate when the request is built, so when the reader changes the rate while the page is open (the Risk
     * tab's field) the chart asks its signals again; a rate set on another page is read at the next mount. The answer cache
     * is keyed on the request, so the new rate misses it and reaches the server; a chart with no such signal asks nothing.
     * A session change (logout, another account) also changes the value read, but it is not the reader's choice and the
     * page is leaving: it asks nothing then.
     */
    let chartRiskFreePercent = untrack(() => riskFreeRate.percent);
    let chartRiskFreeSession = getClientSessionGeneration();
    $effect(() => {
        const percent = riskFreeRate.percent;
        if (percent === chartRiskFreePercent) return;
        chartRiskFreePercent = percent;
        const session = getClientSessionGeneration();
        if (session !== chartRiskFreeSession) {
            chartRiskFreeSession = session;
            return;
        }
        untrack(() => {
            if (pageAlive && readsRiskFreeRate(signals, signalDefinitions)) void trackChartLoad('asset-risk-free-rate');
        });
    });

    /** N64 (Q1): the chart load under the page's busy token only when it asks the server; one the caches answer runs without. */
    function trackChartLoad(label: string, requestedSignalConfigs: SignalConfig[] = signals): Promise<void> {
        return trackWhenAsked(label, loadChartData(false, requestedSignalConfigs), () => chartLoad.lastLoadAskedServer);
    }

    /** N64 (Q1): the price-mode comparisons under the busy token only when they ask the server; their memo answers without. */
    function trackComparisonLoad(label: string, requestedSignalConfigs: SignalConfig[] = signals): Promise<void> {
        return trackWhenAsked(label, maybeLoadComparison(requestedSignalConfigs), () => comparisons.lastLoadAskedServer);
    }

    /**
     * N64 (Q1): the chart, then the comparisons, as a change of period or currency always loaded them, with one busy
     * token if either asks the server: a period and currency already seen change the chart at once, with no token.
     */
    async function trackChartAndComparison(label: string): Promise<void> {
        const chart = loadChartData();
        if (chartLoad.lastLoadAskedServer) {
            await pageBusy.track(label, async () => {
                await chart;
                await maybeLoadComparison();
                await loadSignalFxPairs();
            });
            return;
        }
        await chart;
        await trackComparisonLoad(label);
        await loadSignalFxPairs();
    }

    // =========================================================================
    // Actions
    // =========================================================================

    async function loadAssetAiExportCompatibility() {
        assetAiExportCatalogLoading = true;
        try {
            assetAiExportCompatibility = await aiExportCatalogLoader.load();
            assetAiExportCatalogFailed = false;
        } catch {
            assetAiExportCatalogFailed = true;
            toasts.error($t('aiExport.catalogUnavailable'));
        } finally {
            assetAiExportCatalogLoading = false;
        }
    }

    function handleAssetAiExport(options: AiExportOptionsSelection, onstep: (step: AiExportStep) => void, signal: AbortSignal): Promise<PreparedAiExport> {
        if (!assetInfo) return Promise.reject(new Error('Asset is not loaded'));
        return prepareAiExport(
            {
                context: {
                    domain: 'asset',
                    assetId: data.assetId,
                    snapshotAsOf: dateEnd,
                    targetCurrency: displayCurrency || assetInfo.currency,
                },
                options,
                compatibility: assetAiExportCompatibility,
                translate: (key) => $t(key),
            },
            {onstep, signal},
        );
    }

    function handleAssetAiExportCopied(result: PreparedAiExport) {
        const messages = getAiExportSuccessMessages($t, result);
        toasts.success(messages.copied);
        toasts.info(messages.privacyNotice);
    }

    async function handleRefresh(propagateError = false) {
        const requestedAssetId = data.assetId;
        const sessionGeneration = getClientSessionGeneration();
        const requestGeneration = ++refreshRequestGeneration;
        const resolvingMax = activePreset === 'MAX';
        const requestedMode = primaryMode;
        const requestedCurrency = displayCurrency;
        const requestedSignals = signals;
        const requestedSignalDataFingerprint = signalDataContextFingerprint(requestedSignals);
        invalidateAssetPriceStore(requestedAssetId);
        // B-8 (87 B4): Refresh reads the profile again too — the «Profilo» tab and its panels follow the key
        invalidateAssetProfile(requestedAssetId);
        profileRefreshKey += 1;
        // N64: Refresh asks everything again — the signal answers too, the comparisons' calendar returns included, and the compared pairs'.
        clearAssetPageAnswers();
        forgetCalendarConversions();
        rearmMaxPendingBeforeReload();
        const requestedUrlStart = urlDateStart;
        const requestedUrlEnd = urlDateEnd;
        const current = () =>
            pageAlive &&
            data.assetId === requestedAssetId &&
            isClientSessionCurrent(sessionGeneration) &&
            requestGeneration === refreshRequestGeneration &&
            urlDateStart === requestedUrlStart &&
            urlDateEnd === requestedUrlEnd &&
            primaryMode === requestedMode &&
            displayCurrency === requestedCurrency &&
            signalDataContextFingerprint(signals) === requestedSignalDataFingerprint;
        if (!current()) return;
        seriesRangeDeltaRefresh++;
        await loadChartData(true, requestedSignals, propagateError);
        if (!current()) return;
        // Invalidate FX overlay stores so they refetch updated rates
        for (const pair of requiredFxPairs) {
            if (pair.status === 'missing') continue;
            getFxStore(pair.slug).invalidateAll();
            await ensureFxRangeLoaded(pair.slug, dateStart, dateEnd);
            if (!current()) return;
        }
        overlayDataVersion++;
        // A Refresh asks the comparisons again, with «All» too: they are asked from `min`, which the page's own first day no longer changes, so
        // nothing else would ask them (Y2-CMP)
        await maybeLoadComparison(requestedSignals, true, propagateError);
        if (current()) riskRefreshVersion += 1;
    }

    /**
     * The user's «Aggiorna». The catalogue and the configured FX routes have no time limit, so they are asked again too, in
     * silence: a failed read keeps what the page shows.
     */
    async function handleUserRefresh() {
        dateRange.rollToToday();
        markAssetCatalogueStale();
        invalidateFxRoutes();
        await Promise.all([handleRefresh(), applyCatalogueRow().catch(() => false), loadAssetList(), loadFxPairSlugs()]);
    }

    async function reloadMetadata() {
        // Mark the classification as stale immediately: `buildEditData()` reads it, so the
        // edit button must stay disabled for the whole reload, not just from the moment the
        // classification fetch starts. Otherwise reopening the modal right after a save
        // prefills it with the pre-save values.
        enrichersLoaded = false;
        await Promise.all([loadAssetInfo(), loadProviderAssignment()]);
        // Update provider icon if changed
        if (assetInfo?.provider_code) {
            providerIconUrl = getAssetProviderIconUrl(assetInfo.provider_code);
        }
        // Reload classification data if metadata is available (always refresh after sync)
        // Always read: the enrichers count for the «Profilo» tab's dot (plan 68, E3); no classification resets the three
        await loadAssetEnrichers();
    }

    // Page sync modal state
    let showPageSyncModal = $state(false);

    /** Collect all assets and FX pairs for sync-all modal */
    let syncAllAssets = $derived(assetDetailSyncAssets(assetInfo, data.assetId, signals, allAssets));

    let syncAllFxPairs = $derived(requiredFxPairs.filter((p) => p.status !== 'missing').map((p) => p.slug));

    /** The sync dialog's pairs whose rate store holds a stored row in its range (C-66), for its warning; its assets are counted by the server. */
    let syncFxPairsWithData = $derived(showPageSyncModal ? syncAllFxPairs.filter((slug) => hasStoredPointInRange(getFxStore(slug).getRange(dateStart, dateEnd).data, syncDateStart, dateEnd)) : []);

    function handleSync() {
        showPageSyncModal = true;
    }

    // The default only matters to a caller that forgets the detail, and such a caller must
    // read as a cancel: an omission must never invalidate the comparison as an acceptance.
    async function handlePageSyncComplete({accepted}: {accepted: boolean} = {accepted: false}) {
        if (accepted && primaryMode === 'calendar-return') comparisons.invalidate();
        // No pageBusy token: the sync has its own indicator, and this reload is not one the user asked for (P3, Y11).
        await handleRefresh();
        await reloadMetadata();
        overlayDataVersion++;
    }

    async function handleFxPairCreated({base, quote}: FxPairCreatedDetail, assetIdAtCreation: number, wasForComparison: boolean, assetCurrency: string) {
        const sessionGeneration = getClientSessionGeneration();
        const current = () => pageAlive && data.assetId === assetIdAtCreation && isClientSessionCurrent(sessionGeneration);
        if (!current()) return;
        showFxPairAddModal = false;
        fxPairCreateSlug = '';
        invalidateFxRoutes();
        // Only update display currency when creating the main asset's FX pair
        if (!wasForComparison) {
            const nextDisplayCurrency = displayCurrencyAfterFxPairCreated({base, quote}, assetCurrency);
            if (nextDisplayCurrency !== null) {
                displayCurrency = nextDisplayCurrency;
            }
        }
        await loadFxPairSlugs(true);
        if (current()) await handleRefresh();
    }

    async function handleFxPairCreationSynced(detail: FxPairSyncCompleteDetail, assetIdAtCreation: number) {
        const current = () => pageAlive && data.assetId === assetIdAtCreation && isClientSessionCurrent(detail.sessionGeneration);
        if (!current()) return;
        await loadFxPairSlugs(true);
        // After the new pair's sync: no pageBusy token (P3, Y11).
        if (current()) await handleRefresh(true);
    }

    function createFxPairCallbacks(assetIdAtCreation: number, wasForComparison: boolean, assetCurrency: string) {
        return {
            oncreated: (detail: FxPairCreatedDetail) => pageBusy.track('asset-reload', () => handleFxPairCreated(detail, assetIdAtCreation, wasForComparison, assetCurrency)),
            onsynced: (detail: FxPairSyncCompleteDetail) => handleFxPairCreationSynced(detail, assetIdAtCreation),
            onclose: () => {
                if (!pageAlive || data.assetId !== assetIdAtCreation) return;
                showFxPairAddModal = false;
                fxPairCreateSlug = '';
            },
        };
    }

    /** The picker chose a period: the controller already holds it and wrote the global store (`dateRange.onDateRangeChange`). */
    async function handleDateRangeChange(newStart: string, newEnd: string) {
        // Sync URL for shareability. Keep the generic "min"/"max" sentinel when
        // "All" is selected (instead of a concrete resolved date) so the URL
        // stays meaningful across reloads/shares and the "All" badge doesn't
        // look stuck on a specific historical date.
        replaceHistoryDateRange(newStart, newEnd);
        await trackChartAndComparison('asset-period');
    }

    function handleMeasureClick(date: string, value: number) {
        if (primaryMode === 'price') {
            measurePanel?.addPoint(date, value);
        } else {
            calendarMeasurePanel?.addPoint(date, value);
        }
    }

    function activeMeasurePanel(): MeasurePanel | undefined {
        return primaryMode === 'price' ? measurePanel : calendarMeasurePanel;
    }

    function activeMeasureMode(): boolean {
        return primaryMode === 'price' ? measureMode : calendarMeasureMode;
    }

    function activeMeasuresOpen(): boolean {
        return primaryMode === 'price' ? showMeasures : showCalendarMeasures;
    }

    function setActiveMeasuresOpen(open: boolean): void {
        if (primaryMode === 'price') showMeasures = open;
        else showCalendarMeasures = open;
    }

    /** The ruler: leave the measure mode of the chart's mode, or open its panel and start measuring. */
    async function toggleActiveMeasure() {
        if (activeMeasureMode()) {
            activeMeasurePanel()?.stopMeasureMode();
        } else {
            setActiveMeasuresOpen(true);
            await tick();
            activeMeasurePanel()?.startMeasureMode();
        }
    }

    function handleSignalsChange(newSignals: SignalConfig[]) {
        const shouldReloadBackend = backendRequestFingerprint(signals, signalDefinitions) !== backendRequestFingerprint(newSignals, signalDefinitions);
        const shouldReloadCalendarComparisons = calendarComparisonFingerprint(signals) !== calendarComparisonFingerprint(newSignals);
        const shouldReloadPriceComparisons = priceComparisonLoadFingerprint(signals) !== priceComparisonLoadFingerprint(newSignals);
        const shouldLoadFxPairs = fxPairSlugsOf(signals).join() !== fxPairSlugsOf(newSignals).join();
        // FB-11: read before `chartSettings.saveSignals` (`setPairSettings`), which makes `signals` the new list at once
        const pairTargetsFingerprint = (configs: SignalConfig[]) =>
            fxPairTargetsOf(configs)
                .map((t) => `${t.configId}:${t.pairSlug}:${t.inverted}`)
                .join();
        const shouldReloadCalendarPairs = pairTargetsFingerprint(signals) !== pairTargetsFingerprint(newSignals);
        chartSettings.saveSignals($state.snapshot(newSignals));
        if (shouldLoadFxPairs) void loadSignalFxPairs(newSignals);
        if (primaryMode === 'calendar-return' && shouldReloadCalendarPairs) void loadCalendarPairComparisons(newSignals);
        if (primaryMode === 'price' && shouldReloadPriceComparisons) {
            void trackComparisonLoad('asset-comparison', newSignals);
        }
        if ((primaryMode === 'calendar-return' && shouldReloadCalendarComparisons) || (primaryMode === 'price' && shouldReloadBackend)) {
            void trackChartLoad('asset-signals', newSignals);
        }
    }

    /** The page state the sync actions read and write, through getters and setters. */
    const syncState: AssetDetailSyncInput = {
        get pageAssetId() {
            return data.assetId;
        },
        get pageAlive() {
            return pageAlive;
        },
        get syncDateStart() {
            return syncDateStart;
        },
        get dateStart() {
            return dateStart;
        },
        get dateEnd() {
            return dateEnd;
        },
        get displayCurrency() {
            return displayCurrency;
        },
        get primaryMode() {
            return primaryMode;
        },
        get calendarWindowDays() {
            return calendarWindowDays;
        },
        get signals() {
            return signals;
        },
        get allAssets() {
            return allAssets;
        },
        get comparisonEvents() {
            return comparisons.events;
        },
        get allConfiguredFxSlugs() {
            return allConfiguredFxSlugs;
        },
        get assetInfo() {
            return assetInfo;
        },
        get chartData() {
            return chartLoad.chartData;
        },
        set chartData(value) {
            chartLoad.chartData = value;
        },
        get chartRequestGeneration() {
            return chartLoad.chartRequestGeneration;
        },
        set chartRequestGeneration(value) {
            chartLoad.chartRequestGeneration = value;
        },
        get overlayDataVersion() {
            return overlayDataVersion;
        },
        set overlayDataVersion(value) {
            overlayDataVersion = value;
        },
        loadChartData: (force, requestedSignalConfigs) => loadChartData(force, requestedSignalConfigs),
        maybeLoadComparison: (requestedSignalConfigs, force) => maybeLoadComparison(requestedSignalConfigs, force),
        cancelComparisons: () => comparisons.cancel(),
        forgetComparisons: () => comparisons.forgetApplied(),
        rearmMaxPendingBeforeReload: () => rearmMaxPendingBeforeReload(),
    };
    const sync = createAssetDetailSync(syncState);

    function handleDetailAsset(assetId: number) {
        goto(`/assets/${assetId}?start=${urlDateStart}&end=${urlDateEnd}`);
    }

    function handleDetailPair(slug: string) {
        goto(`/fx/${slug}?start=${urlDateStart}&end=${urlDateEnd}`);
    }

    /**
     * The asset window saved. A save that wrote enrichers starts their read on the server (87 B5, B-7): «Riallinea» runs
     * now, joins that read (the source is read once) and stops spinning when it ends, with its notice and the tab read
     * again. It runs in the background of the reload, never holding it.
     */
    async function handleAssetUpdated(detail?: {assetId: number; enrichersSaved: boolean}) {
        editModalOpen = false;
        if (detail?.enrichersSaved) void profileRealign.run(data.assetId, (key, values) => $t(key, {values}), {afterSave: true});
        const prevCurrency = assetInfo?.currency;
        await reloadMetadata();
        // The asset window writes the profile too (A4): the «Profilo» tab reads again
        invalidateAssetProfile(data.assetId);
        profileRefreshKey += 1;
        // I.6 post-feedback: if the asset currency was changed via the wipe-on-change
        // flow, the previously-selected `displayCurrency` is now stale (still pointing
        // to the OLD asset currency). Reset it to the NEW asset.currency so the chart
        // does not attempt a meaningless self-conversion and the "Display currency"
        // selector visually reflects the new baseline.
        if (prevCurrency && assetInfo?.currency && assetInfo.currency !== prevCurrency) {
            displayCurrency = assetInfo.currency;
        }
        await handleRefresh();
    }

    function buildEditData() {
        if (!assetInfo) return null;
        return {
            id: assetInfo.id,
            display_name: assetInfo.display_name,
            currency: assetInfo.currency,
            asset_type: assetInfo.asset_type ?? '',
            icon_url: assetInfo.icon_url,
            quote_base_quantity: assetInfo.quote_base_quantity ?? 1,
            active: assetInfo.active,
            is_benchmark: assetInfo.is_benchmark,
            identifier_isin: assetInfo.identifier_isin,
            identifier_ticker: assetInfo.identifier_ticker,
            identifier_cusip: assetInfo.identifier_cusip,
            identifier_sedol: assetInfo.identifier_sedol,
            identifier_figi: assetInfo.identifier_figi,
            identifier_uuid: assetInfo.identifier_uuid,
            identifier_other: assetInfo.identifier_other,
            provider_code: providerAssignment?.provider_code ?? null,
            provider_identifier: providerAssignment?.identifier ?? '',
            provider_identifier_type: providerAssignment?.identifier_type ?? '',
            provider_params: providerAssignment?.provider_params ?? null,
            provider_user_url: assetInfo.user_url ?? '',
            provider_url: providerAssignment?.provider_url ?? null,
            provider_last_fetch_at: providerAssignment?.last_fetch_at ?? null,
            enrichers: assetEnrichers,
        };
    }

    function handleAssetDetailTabChange(tabId: string): void {
        if (!ASSET_DETAIL_TAB_IDS.includes(tabId as AssetDetailTabId)) return;
        activeTab = tabId as AssetDetailTabId;
        void goto(buildTabUrlFromLocation(window.location.href, tabId === 'overview' ? null : tabId), {replaceState: true, noScroll: true});
    }
</script>

<div
    class="space-y-4 text-lf-primary"
    data-testid="asset-detail-page"
    data-live-updates={live.updatesState}
    aria-busy={loading || (primaryMode === 'calendar-return' && calendarReturnView.state === 'loading')}
    data-busy={loading || (primaryMode === 'calendar-return' && calendarReturnView.state === 'loading') ? 'true' : 'false'}
>
    <!-- ======================================================================= -->
    <!-- Header: asset info + back button -->
    <!-- ======================================================================= -->
    <AssetDetailHeader
        assetId={data.assetId}
        {assetInfo}
        {loading}
        currencyFlag={assetInfo?.currency ? currencyFlag(assetInfo.currency) : ''}
        {providerIconUrl}
        {assetProviderName}
        {userUrl}
        {providerExternalUrl}
        transactionsHref={assetInfo ? buildTransactionsFiltersUrl({asset_id: assetInfo.id}) : ''}
        liveUpdatesState={live.updatesState}
    />

    <!-- Error banner (not data-quality — dismissible runtime error) -->
    {#if error}
        <div class="bg-lf-warning-soft border border-lf-warning-line rounded-xl p-4 text-sm text-lf-warning-on-soft flex items-center gap-2" data-testid="asset-detail-error-banner">
            <span>⚠️</span> <span>{errorMessage}</span>
            <span class="ml-auto">
                <CloseButton size="xs" tint="warning" onclick={() => (chartLoad.error = null)} />
            </span>
        </div>
    {/if}

    <!-- ======================================================================= -->
    <!-- Page controls — shared PageToolbar (same component as dashboard/broker-detail/assets
         list), including the integrated Overview/Risk tab row. -->
    <!-- oneRow:       [ datepicker  price-summary ─── actions-2×2 ]  1 row, picker 1-row     -->
    <!-- denseRow:     [ datepicker  price-summary ─── actions-2×2 ]  1 row, picker 2-row     -->
    <!-- stackFilters: [ datepicker       ] [ actions ]  filters+summary stacked+justified     -->
    <!--               [ price-summary    ] [ 4×1     ]  (start-aligned, capped to picker's     -->
    <!--                                                  width via pickerMaxWidth), actions    -->
    <!--                                                  stay BESIDE (4×1 column)               -->
    <!-- oneColumn:    [ datepicker       ]  whole bar now ONE column — actions moved BELOW,  -->
    <!--               [ price-summary    ]  still a labeled 2×2 grid (only position changed) -->
    <!--               [ actions ── 2×2   ]  (narrowest tier — Round 12 removed iconOnly)     -->
    <!-- ======================================================================= -->
    <PageToolbar
        thresholds={{oneRow: 1215, denseRow: 890, stackFilters: 510, oneColumn: 360, labelHideActions: 230, labelHideTabs: 370}}
        tabs={assetDetailTabs}
        {activeTab}
        ontabchange={handleAssetDetailTabChange}
        testId="asset-detail-controls"
        filterRowTestId="asset-detail-filter-bar"
        layoutDebugName="assetDetail"
        bind:layoutMode={pageLayoutMode}
    >
        {#snippet filters()}
            <!-- Round 14 bugfix: `contents` (not `flex flex-1 ...`) — see assets/+page.svelte's
                 equivalent wrapper for the full explanation (DateRangePicker self-applies
                 grow+max-width when align="start"; an extra flex-1 wrapper with no cap grows
                 past the picker's own capped width, pushing the summary sibling too far right). -->
            <div class="contents">
                <DateRangePicker
                    bind:activePreset={dateRange.activePreset}
                    bind:customWindow={dateRange.customWindow}
                    bind:drafting={dateRange.drafting}
                    bind:end={dateRange.end}
                    bind:start={dateRange.displayStart}
                    compact={true}
                    align="start"
                    maxWidthTwoRow={445}
                    layoutMode={pageLayoutMode}
                    debugName="assetDetail"
                    onchange={dateRange.onDateRangeChange}
                    bind:effectiveMaxWidth={pickerMaxWidth}
                />
            </div>
        {/snippet}

        {#snippet summary({layoutMode, filtersStacked})}
            {#if assetInfo}
                <AssetPriceSummary
                    {lastPrice}
                    priceCurrency={lastPriceCurrency}
                    {deltaPercent}
                    {deltaAbs}
                    rangeReferenceDate={summaryDelta.referenceDate ?? null}
                    bind:displayCurrency
                    assetCurrency={assetInfo.currency}
                    {layoutMode}
                    {filtersStacked}
                    maxWidth={pickerMaxWidth}
                    livePriceConversionFailed={live.conversionFailed}
                    livePriceDirection={live.direction}
                    livePriceFlashToken={live.flashToken}
                    fxPairUrl={mainFxPairUrl}
                    onCreateForex={() => (showFxPairAddModal = true)}
                />
            {/if}
        {/snippet}

        {#snippet actions({showActionLabels})}
            <AssetDetailToolbarActions
                {showActionLabels}
                assetId={data.assetId}
                aiExportCompatibility={assetAiExportCompatibility}
                aiExportLabels={assetAiExportLabels}
                aiExportDisabled={assetAiExportCatalogLoading || assetAiExportCatalogFailed || !assetInfo}
                onaiexportprepare={handleAssetAiExport}
                onaiexportcopied={handleAssetAiExportCopied}
                editDisabled={!assetInfo || !enrichersLoaded}
                onedit={() => openAssetEdit()}
                {syncBlocked}
                {syncDisabledReason}
                {syncing}
                {isParametric}
                {providerAssignmentLoaded}
                onsync={handleSync}
                busy={pageBusy.busy}
                onrefresh={() => void pageBusy.track('asset-refresh', () => handleUserRefresh())}
                realign={activeTab === 'profile'
                    ? {
                          enrichers: profileEnrichers,
                          // The read after a save; the window's own read shows in the window, which a click opens again
                          running: profileRealign.running(data.assetId),
                          onrun: () => (realignOpen = true),
                      }
                    : null}
            />
        {/snippet}
    </PageToolbar>

    {#if activeTab === 'overview'}
        <!-- Unified data quality banners -->
        <DataQualityBanner issues={assetDetailIssues} mode="flat" onaction={handleBannerAction} />
    {/if}

    {#if activeTab === 'overview'}
        <!-- ======================================================================= -->
        <!-- Foldable Panel: Signals (ABOVE chart, replaces old Aesthetics position) -->
        <!-- ======================================================================= -->
        <DetailSignalsPanel idPrefix="asset" bind:open={showSignals}>
            <ChartSignalsSection
                signals={signalPanelConfigs}
                definitions={signalDefinitions}
                allowedSignalTypes={primaryMode === 'calendar-return' ? ['asset-comparison', 'fx-pair'] : undefined}
                backendError={primaryMode === 'price' ? signalBackendError : null}
                {signalsLoading}
                onretrybackend={retryBackendSignals}
                availablePairs={allConfiguredFxSlugs}
                availableAssets={allAssets.filter((a) => a.id !== data.assetId)}
                mainPairSlug={`asset-${data.assetId}`}
                onchange={handleSignalsChange}
                onsyncpair={sync.handleSyncPair}
                ondetailpair={handleDetailPair}
                onsyncasset={sync.handleSyncAsset}
                syncingAssetIds={sync.syncingComparisonAssetIds}
                ondetailasset={handleDetailAsset}
                {signalSummaries}
                {dateStart}
                {displayCurrency}
                configuredFxSlugs={allConfiguredFxSlugs}
                oncreatefxpair={(slug) => {
                    fxPairCreateSlug = slug;
                    showFxPairAddModal = true;
                }}
                onsyncfxpair={sync.handleSyncPair}
            />
        </DetailSignalsPanel>

        <!-- ======================================================================= -->
        <!-- Chart with left toolbar -->
        <!-- ======================================================================= -->
        <AssetDetailChartSection
            {rollingReturn}
            {settings}
            {viewMode}
            {chartType}
            {loading}
            seriesState={chartSeriesState}
            {lineData}
            {calendarChartData}
            asset={assetInfo}
            {displayCurrency}
            comparisonState={calendarComparisonState}
            pairComparisonState={calendarPairComparisonState}
            {showAesthetics}
            {showDataEditor}
            measureActive={activeMeasureMode()}
            {isManualOnly}
            {isParametric}
            {aestheticsAxisRows}
            disabledFields={disabledAesthetics}
            primaryAxisScale={activePrimaryAxisScale}
            priceOverlaySignals={allOverlaySignals}
            {calendarOverlaySignals}
            priceEventMarkers={chartEventMarkers}
            {overlaySignalInfoMap}
            {calendarOverlaySignalInfoMap}
            ontogglemeasure={toggleActiveMeasure}
            ontoggleeditor={() => (showDataEditor ? closeDataEditor() : openDataEditor())}
            ontoggleaesthetics={() => (showAesthetics = !showAesthetics)}
            oncloseaesthetics={() => (showAesthetics = false)}
            onlineshapechange={chartSettings.setLineShape}
            onaestheticschange={chartSettings.setAesthetics}
            onaxischange={chartSettings.setAxisScale}
            onmeasureclick={handleMeasureClick}
            onmeasurehover={(date, value) => activeMeasurePanel()?.updatePendingEnd(date, value)}
            oncharttypechange={(type) => (chartType = type)}
            onviewmodechange={(mode) => {
                viewMode = mode;
                rollingReturn.persistPrimaryView();
            }}
            oneditordate={(date, tab) => assetDataEditorRef?.scrollToDate(date, tab)}
            oninsertmanually={openDataEditor}
            oneditasset={() => openAssetEdit()}
            onsync={handleSync}
        />

        <!-- ======================================================================= -->
        <!-- Data Editor Placeholder -->
        <!-- ======================================================================= -->
        {#if showDataEditor}
            <div data-testid="asset-detail-editor-panel" class="bg-lf-card rounded-xl shadow-sm shadow-lf-shadow-card border border-lf-warning-line {primaryMode === 'price' ? '' : 'hidden'}" aria-hidden={primaryMode !== 'price'} inert={primaryMode !== 'price'}>
                <div class="flex items-center justify-between px-4 py-3 border-b border-lf-warning-line bg-lf-warning-soft rounded-t-xl">
                    <span class="flex items-center gap-2 text-sm font-medium text-lf-warning-on-soft">
                        <Pencil size={15} />
                        {$t('assetDetail.editData')}
                    </span>
                    <CloseButton label={$t('common.closeEditor')} size="sm" tint="warning" onclick={closeDataEditor} data-testid="asset-detail-editor-close" />
                </div>
                <p class="px-4 pt-2 text-xs text-lf-warning-on-soft/70">
                    💡 {pageLayoutMode === 'oneColumn' ? $t('dataEditor.editorTipMobile') : $t('dataEditor.editorTipDesktop')}
                </p>
                <div class="px-4 py-4">
                    <AssetDataEditorSection
                        bind:this={assetDataEditorRef}
                        assetId={data.assetId}
                        currency={assetInfo?.currency}
                        {chartData}
                        {events}
                        hasProvider={!!providerAssignment?.provider_code}
                        bind:saving={savingEdit}
                        bind:dirtyCount={editorDirtyCount}
                        onsave={async (expandedRange) => {
                            closeDataEditor();
                            if (expandedRange) {
                                // The period shown is no longer the preset chosen: switch it off, as the FX page does.
                                dateRange.widen(expandedRange.start, expandedRange.end);
                                dateRange.activePreset = null;
                            }
                            await pageBusy.track('asset-reload', () => handleRefresh());
                        }}
                        oncancel={closeDataEditor}
                        onpendingchange={(sig) => (pendingPreviewSignal = sig)}
                    />
                </div>
            </div>
        {/if}

        <!-- ======================================================================= -->
        <!-- Foldable Panel: Measures -->
        <!-- ======================================================================= -->
        <DetailMeasuresSection
            idPrefix="asset"
            mode={primaryMode}
            open={activeMeasuresOpen()}
            measureModeActive={activeMeasureMode()}
            canAddMeasure={activeChartData.filter((point) => !point.missing).length >= 2}
            ontoggle={() => setActiveMeasuresOpen(!activeMeasuresOpen())}
            onaddmeasure={() => {
                setActiveMeasuresOpen(true);
                activeMeasurePanel()?.addMeasureFromChartData();
            }}
        >
            <div class={primaryMode === 'price' && showMeasures ? 'px-4 pb-4 border-t border-lf-subtle pt-3' : 'hidden'} data-testid="asset-detail-measures-panel" aria-hidden={primaryMode !== 'price' || !showMeasures} inert={primaryMode !== 'price' || !showMeasures}>
                <MeasurePanel
                    bind:this={measurePanel}
                    chartData={lineData}
                    onmeasuremodechange={(active) => (measureMode = active)}
                    onmeasureschange={(m) => (measureSignals = m)}
                    {overlaySignals}
                    {mainSignalInfo}
                    {viewMode}
                    displayCurrency={displayCurrency !== assetInfo?.currency ? displayCurrency : undefined}
                    displayCurrencyFlag={displayCurrency !== assetInfo?.currency ? currencyFlag(displayCurrency) : undefined}
                    mainCurrency={assetInfo?.currency ?? undefined}
                    mainCurrencyFlag={assetInfo?.currency ? currencyFlag(assetInfo.currency) : undefined}
                    preserveUnavailableMeasures={true}
                />
            </div>
            <div
                class={primaryMode === 'calendar-return' && showCalendarMeasures ? 'px-4 pb-4 border-t border-lf-subtle pt-3' : 'hidden'}
                data-testid="asset-detail-calendar-measures-panel"
                aria-hidden={primaryMode !== 'calendar-return' || !showCalendarMeasures}
                inert={primaryMode !== 'calendar-return' || !showCalendarMeasures}
            >
                <MeasurePanel
                    bind:this={calendarMeasurePanel}
                    chartData={calendarReturnView.points}
                    onmeasuremodechange={(active) => (calendarMeasureMode = active)}
                    onmeasureschange={(measures) => (calendarMeasureSignals = measures)}
                    overlaySignals={calendarComparisonSignals}
                    mainSignalInfo={calendarMainSignalInfo}
                    viewMode="absolute"
                    measurementUnit="percentage-points"
                    preserveUnavailableMeasures={true}
                    storageKeyPrefix="asset-calendar-measure-summary"
                />
            </div>
        </DetailMeasuresSection>
    {:else if activeTab === 'profile'}
        {#if assetInfo}
            <AssetProfileTab
                assetId={data.assetId}
                assetType={assetInfo.asset_type}
                period={{start: dateStart, end: dateEnd, all: activePreset === 'MAX'}}
                isin={assetInfo.identifier_isin ?? null}
                ticker={assetInfo.identifier_ticker ?? null}
                {otherIdentifiers}
                softIdentifiers={freeIdentifiers}
                refreshKey={profileRefreshKey}
                onedit={() => (profileEditOpen = true)}
                onhistory={(key) => (profileHistoryKey = key)}
                enrichers={profileEnrichers}
                sources={assetEnrichers}
                onconfigure={() => openAssetEdit(true)}
            />
            <AssetProfileEditor bind:open={profileEditOpen} assetId={data.assetId} assetName={assetInfo.display_name} assetType={assetInfo.asset_type ?? null} onsaved={() => (profileRefreshKey += 1)} />
            <ProfileHistoryModal
                open={profileHistoryKey !== null}
                assetId={data.assetId}
                assetName={assetInfo.display_name}
                voiceKey={profileHistoryKey}
                period={{start: dateStart, end: dateEnd, all: activePreset === 'MAX'}}
                refreshKey={profileRefreshKey}
                onchanged={() => {
                    invalidateAssetProfile(data.assetId);
                    profileRefreshKey += 1;
                }}
                onclose={() => (profileHistoryKey = null)}
            />
            <ProfileRealignModal open={realignOpen} asset={{id: data.assetId, display_name: assetInfo.display_name, icon_url: assetInfo.icon_url, asset_type: assetInfo.asset_type}} refresh={realignRun} onclose={() => (realignOpen = false)} />
        {:else}
            <div class="flex min-h-48 items-center justify-center" data-testid="asset-detail-profile-loading">
                <RefreshCw size={24} class="animate-spin text-lf-link" />
            </div>
        {/if}
    {:else if assetInfo && displayCurrency}
        <div data-testid="asset-detail-risk-panel">
            <AssetRiskTab assetId={data.assetId} assetType={assetInfo.asset_type} parametricPrices={isParametric} {dateStart} {dateEnd} targetCurrency={displayCurrency} refreshVersion={riskRefreshVersion} onsynced={handlePageSyncComplete} />
        </div>
    {:else}
        <div class="flex min-h-48 items-center justify-center" data-testid="asset-detail-risk-loading">
            <RefreshCw size={24} class="animate-spin text-lf-link" />
        </div>
    {/if}

    <!-- ======================================================================= -->
    <!-- AssetModal for editing -->
    <!-- ======================================================================= -->
    {#if assetInfo}
        <AssetModal bind:open={editModalOpen} editMode={true} editData={editDataForModal} enrichersOnOpen={editModalEnrichers} onupdated={(detail) => void pageBusy.track('asset-reload', () => handleAssetUpdated(detail))} onclose={() => (editModalOpen = false)} />

        <!-- FX Pair Add Modal (opened from FX warning or banner) -->
        {@const fxCreateDefaults = fxPairCreateDefaults(fxPairCreateSlug, assetInfo.currency, displayCurrency)}
        {@const fxCreationCallbacks = createFxPairCallbacks(data.assetId, !!fxPairCreateSlug, assetInfo.currency)}
        <FxPairAddModal bind:open={showFxPairAddModal} readonlyBase={!fxPairCreateSlug} initialBase={fxCreateDefaults.base} initialQuote={fxCreateDefaults.quote} oncreated={fxCreationCallbacks.oncreated} onsynced={fxCreationCallbacks.onsynced} onclose={fxCreationCallbacks.onclose} />
    {/if}

    <!-- Page Sync Modal (sync all assets + FX pairs) -->
    {#if assetInfo}
        <PageSyncModal bind:open={showPageSyncModal} dateStart={syncDateStart} {dateEnd} assets={syncAllAssets} fxPairs={syncAllFxPairs} fxPairsWithDataInRange={syncFxPairsWithData} onsynced={handlePageSyncComplete} onclose={() => (showPageSyncModal = false)} />
    {/if}
</div>
