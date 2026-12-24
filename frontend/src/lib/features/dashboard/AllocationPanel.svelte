<!--
  AllocationPanel — Dashboard allocation block.

  Extracted from dashboard/+page.svelte as behavior-preserving refactor.
  Keep markup/data-testid/i18n/classes/colors identical for safe reuse.

  The selected view (now/history) and dimension tab persist per user; Dashboard and
  Broker detail share the same keys, like PositionsPanel.
-->
<script lang="ts">
    import {translateOr} from '$lib/utils/core/translateOr';
    import LinkBadge from '$lib/components/ui/display/LinkBadge.svelte';
    import TweenedValue from '$lib/components/ui/TweenedValue.svelte';
    import {onMount, untrack} from 'svelte';
    import {_} from '$lib/i18n';
    import {PieChart, AreaChart} from 'lucide-svelte';

    import type {AllocationHistoryDimensions, PortfolioSummary} from '$lib/stores/portfolio/portfolioStore.svelte';
    import AllocationPieChart, {type SliceIdentity} from '$lib/components/charts/AllocationPieChart.svelte';
    import GeographyMap from '$lib/components/charts/GeographyMap.svelte';
    import AllocationHistoryChart from '$lib/features/dashboard/AllocationHistoryChart.svelte';
    import {formatCurrencyAmountPlain} from '$lib/utils/currency/currencyFormat';
    import {getUserStorage, setUserStorage} from '$lib/utils/storage';
    import {assetColorRanks as rankAssets} from './positionsSeries';
    import {sectorI18nKey} from '$lib/utils/assetTypes';
    import {safeDecimal} from '$lib/types';
    import DocsLink from '$lib/components/ui/DocsLink.svelte';
    import ViewModeToggle from '$lib/components/ui/ViewModeToggle.svelte';
    import {DIMENSION_FACE, type DimensionFace} from '$lib/features/allocation/dimensionFace';
    import {shortsOf} from '$lib/features/allocation/allocationQuery';
    import ShortPositionsNote from './ShortPositionsNote.svelte';

    type AllocationTab = 'type' | 'sector' | 'geo' | 'asset';
    type AllocationView = 'now' | 'history';
    /** `id` is the asset id of a slice of the asset dimension (its colour key); null for the Liquidity slice. */
    type AllocEntry = {name: string; value: number; amount: number; id?: number | null; iconUrl?: string | null; assetType?: string | null};

    interface Props {
        summary: PortfolioSummary | null;
        loading: boolean;
        displayCurrency: string;
        brokerIds: number[] | undefined;
        currentLanguage: string;
        allocationHistory: AllocationHistoryDimensions | null;
        onRequestAllocationHistory?: (dimension: AllocationTab, brokerIds: number[] | undefined) => void | Promise<void>;
        /** One dimension only, with no tabs to change it (the positions panel shows the allocation by asset, FB-12). The tab is not stored. */
        lockedTab?: AllocationTab;
        /** The key under which the pie / history choice is kept (per user); the default is the Dashboard's own, so a second panel keeps a choice of its own. */
        viewStorageKey?: string;
        /** Opens the Allocation tab of the portfolio view («Analyze →» beside the title). Only the Overview passes it: another panel shows no link. */
        onAnalyze?: () => void;
        /** The asset pointed at elsewhere on the page: the pie by asset lights its slice. An asset with no slice changes nothing. */
        pointed?: SliceIdentity | null;
    }

    let {summary, loading, displayCurrency, brokerIds, currentLanguage, allocationHistory, onRequestAllocationHistory, lockedTab, viewStorageKey, onAnalyze, pointed = null}: Props = $props();

    /** The dimension tabs, each with the face of the same dimension in the Allocation tab (86 ICONE): its icon and its name. */
    const allocationTabs = [
        ['type', DIMENSION_FACE.type],
        ['sector', DIMENSION_FACE.sector],
        ['geo', DIMENSION_FACE.geography],
        ['asset', DIMENSION_FACE.asset],
    ] as const satisfies readonly [AllocationTab, DimensionFace][];
    const dimensionOptions = $derived(allocationTabs.map(([tab, face]) => ({value: tab, icon: face.icon, label: $_(face.labelKey), testId: `allocation-tab-${tab}`})));

    const viewOptions = $derived([
        {value: 'now', icon: PieChart, label: $_('dashboard.now'), testId: 'allocation-view-now'},
        {value: 'history', icon: AreaChart, label: $_('dashboard.history'), testId: 'allocation-view-history'},
    ]);

    const VIEW_STORAGE_KEY = untrack(() => viewStorageKey) ?? 'dashboard-allocation-view';
    const TAB_STORAGE_KEY = 'dashboard-allocation-tab';

    // A stored value this version does not know (garbage, or a renamed option) falls
    // back to the default instead of leaving the panel without a selected button.
    function readStoredView(): AllocationView {
        return getUserStorage(VIEW_STORAGE_KEY, 'now') === 'history' ? 'history' : 'now';
    }

    function readStoredTab(): AllocationTab {
        const stored = getUserStorage(TAB_STORAGE_KEY, 'type');
        return allocationTabs.find(([tab]) => tab === stored)?.[0] ?? 'type';
    }

    let allocationTab = $state<AllocationTab>(untrack(() => lockedTab) ?? readStoredTab());
    let allocationView = $state<AllocationView>(readStoredView());

    function toAllocEntries(items: any[] | null | undefined): AllocEntry[] {
        if (!items) return [];
        return (items as any[]).flatMap((i) => {
            // A slice without a percentage (MF-C2) has nothing to draw: `null` is not 0.
            if (i?.value == null) return [];
            const v = parseFloat(i.value);
            if (!(v > 0)) return [];
            return [{name: i.name ?? '', value: v, amount: parseFloat(i?.amount ?? '0'), id: i?.id ?? null, iconUrl: i?.icon_url ?? null, assetType: i?.asset_type ?? null}];
        });
    }

    /** The slices add up to zero or less: every slice has a `null` percentage and keeps its amount (MF-C2). */
    function hasNoShares(items: any[] | null | undefined): boolean {
        return !!items && items.length > 0 && items.every((i) => i?.value == null);
    }

    /** A slice's name as its pie says it: an asset type or a sector translated, an asset as sent. */
    function sliceName(name: string, tab: AllocationTab): string {
        if (tab === 'asset') return name;
        if (tab === 'sector') {
            const key = `sectors.${sectorI18nKey(name)}`;
            return translateOr($_, key, name.replace(/_/g, ' '));
        }
        const key = `assets.types.${name.toUpperCase()}`;
        return translateOr($_, key, name);
    }

    /** The cash the backend reports in a list when it is below zero: an overdraft the pie cannot draw (decision 49). */
    function negativeCash(items: any[] | null | undefined): number | null {
        const amount = parseFloat((items ?? []).find((i) => i?.name === 'Liquidity')?.amount ?? '');
        return Number.isFinite(amount) && amount < 0 ? amount : null;
    }

    async function loadAllocationHistory(dimension: AllocationTab) {
        await onRequestAllocationHistory?.(dimension, brokerIds);
    }

    function selectView(view: AllocationView) {
        allocationView = view;
        setUserStorage(VIEW_STORAGE_KEY, view);
        if (view === 'history') loadAllocationHistory(allocationTab);
    }

    function selectTab(tab: AllocationTab) {
        if (lockedTab) return;
        allocationTab = tab;
        setUserStorage(TAB_STORAGE_KEY, tab);
        if (allocationView === 'history') loadAllocationHistory(tab);
    }

    // A restored History view must request its data exactly as the click does.
    onMount(() => {
        if (allocationView === 'history') loadAllocationHistory(allocationTab);
    });

    const allocationHistoryLoading = $derived(loading && !allocationHistory);
    const allocationByType = $derived(toAllocEntries(summary?.allocation_by_type as any));
    // The families' figures are the backend's (M2-7). A cached answer without the list leaves them unsaid, never summed here.
    const allocationFamilies = $derived((summary?.allocation_by_type_family ?? []).map((family) => ({name: family.name, value: safeDecimal(family.value), amount: safeDecimal(family.amount)})));
    const allocationBySector = $derived(toAllocEntries(summary?.allocation_by_sector as any));
    const allocationByGeo = $derived(toAllocEntries(summary?.allocation_by_geography as any));
    // The asset dimension (Y5-2, #48): today's weight per asset, and its history with the assets that left the portfolio.
    const allocationByAssetItems = $derived((summary?.allocation_by_asset ?? []) as any[]);
    const allocationByAsset = $derived(toAllocEntries(allocationByAssetItems));
    const allocationHistoryAsset = $derived((allocationHistory?.asset ?? []) as Array<{date: string; through: string; components: any[]}>);
    /** One colour rank per asset, shared by the pie and the history: the heaviest today first, then the closed ones, the latest closed first. */
    const assetColorRanks = $derived(rankAssets(allocationByAssetItems, allocationHistoryAsset));
    /** The list of the tab on screen, as the backend sent it. */
    const shownItems = $derived(allocationTab === 'type' ? summary?.allocation_by_type : allocationTab === 'sector' ? summary?.allocation_by_sector : allocationTab === 'geo' ? summary?.allocation_by_geography : allocationByAssetItems) as any[] | null | undefined;
    const shownHasNoShares = $derived(allocationView === 'now' && hasNoShares(shownItems));
    // Type and sector carry the cash; geography never does. The history chart draws it below zero by itself.
    const shownNegativeCash = $derived(
        allocationView !== 'now' || shownHasNoShares ? null : allocationTab === 'type' ? negativeCash(summary?.allocation_by_type as any) : allocationTab === 'sector' ? negativeCash(summary?.allocation_by_sector as any) : allocationTab === 'asset' ? negativeCash(allocationByAssetItems) : null,
    );
    // What is sold short, in no slice of any dimension: the history draws it as a series of its own.
    const shownShorts = $derived(allocationView === 'now' ? shortsOf(summary?.short_positions) : null);
    const allocationByGeoMap = $derived(Object.fromEntries(allocationByGeo.map((e) => [e.name, e.value / 100])));
    const allocationByGeoAmounts = $derived(Object.fromEntries(allocationByGeo.filter((e) => e.amount > 0).map((e) => [e.name, e.amount])));
    const allocationHistoryData = $derived.by(() => {
        if (!allocationHistory) return [];
        if (allocationTab === 'asset') return allocationHistoryAsset;
        const dimMap: Record<Exclude<AllocationTab, 'asset'>, keyof AllocationHistoryDimensions> = {type: 'type', sector: 'sector', geo: 'geography'};
        const dim = dimMap[allocationTab] ?? 'type';
        return allocationHistory[dim] ?? [];
    });
</script>

<div class="lg:col-span-2 bg-lf-card text-lf-primary rounded-xl border border-lf-subtle shadow-sm shadow-lf-shadow-card p-4 flex flex-col gap-3 min-h-[380px] lg:min-h-0" data-testid="allocation-panel">
    <!-- C4: «Analyze» stays at the right. When the card leaves the dimensions room, it ends their row; otherwise (and on a card
         without dimensions) it sits in the header right before the view buttons; on a phone, in a row of its own under the
         header. The layout is the CSS's alone (see the style block). -->
    <div class="alloc-head-box">
        <div class="alloc-head" class:alloc-head-locked={!!lockedTab}>
            <h2 class="alloc-title min-w-0 text-sm font-semibold text-lf-secondary">{$_('dashboard.allocation')}</h2>
            {#if onAnalyze}
                <div class="alloc-analyze">
                    <LinkBadge onclick={onAnalyze} testId="allocation-analyze">
                        <PieChart size={12} aria-hidden="true" />
                        {$_('dashboard.analyzeAllocation')}
                    </LinkBadge>
                </div>
            {/if}
            <div class="alloc-views flex shrink-0">
                <ViewModeToggle mode={allocationView} options={viewOptions} compact groupLabel={$_('allocation.view.label')} onchange={(view) => selectView(view as AllocationView)} />
            </div>
            <div class="alloc-docs"><DocsLink path="user/dashboard/charts/allocation-panel/" label={$_('dashboard.docsHelp.allocation')} icon="book" size={16} testId="allocation-docs" /></div>

            {#if !lockedTab}
                <!-- The names stay beside the icons while the four fit in the row the card gives them, measured (86 ICONE). -->
                <div class="alloc-dims">
                    <ViewModeToggle mode={allocationTab} options={dimensionOptions} compact fitLabels groupLabel={$_('allocation.dimension.label')} testId="allocation-tabs" onchange={(tab) => selectTab(tab as AllocationTab)} />
                </div>
            {/if}
        </div>
    </div>

    <div class="flex-1 min-h-0 relative">
        {#if loading || allocationHistoryLoading}
            <div class="absolute inset-0 z-10 bg-lf-neutral rounded animate-pulse"></div>
        {/if}
        <div class="w-full h-full" class:invisible={allocationView !== 'history' || loading || allocationHistoryLoading}>
            <AllocationHistoryChart data={allocationHistoryData} dimension={allocationTab} colorRanks={assetColorRanks} height="100%" loading={false} />
        </div>
        {#if allocationView === 'now'}
            {#if !summary}
                <div class="absolute inset-0 flex items-center justify-center text-sm text-lf-muted">
                    {$_('common.noData')}
                </div>
            {:else if shownHasNoShares}
                <div class="absolute inset-0 overflow-y-auto flex flex-col items-center gap-3 px-2 py-3" data-testid="allocation-no-shares">
                    <p class="text-sm text-lf-muted text-center">{$_('dashboard.allocationNoShares')}</p>
                    <ul class="w-full max-w-sm text-sm">
                        {#each shownItems ?? [] as slice (slice?.id ?? slice?.name)}
                            <li class="flex items-center justify-between gap-3 border-b border-lf-subtle py-1" data-testid="allocation-no-shares-row" data-slice={slice?.name}>
                                <span class="min-w-0 truncate text-lf-secondary">{sliceName(slice?.name ?? '', allocationTab)}</span>
                                <span class="shrink-0 tabular-nums">
                                    <span class="text-lf-muted" data-testid="allocation-no-shares-percent">—</span>
                                    <span class="ml-2" data-testid="allocation-no-shares-amount"><TweenedValue value={parseFloat(slice?.amount ?? '0')} format={(v) => formatCurrencyAmountPlain(v, displayCurrency, {sensitivity: 'personal'})} /></span>
                                </span>
                            </li>
                        {/each}
                    </ul>
                </div>
            {:else if allocationTab === 'type'}
                <div class="absolute inset-0" data-testid="allocation-now-chart">
                    <AllocationPieChart data={allocationByType} families={allocationFamilies} height="100%" mode="type" legendPosition="bottom" currency={displayCurrency} />
                </div>
            {:else if allocationTab === 'sector'}
                <div class="absolute inset-0" data-testid="allocation-now-chart">
                    <AllocationPieChart data={allocationBySector} height="100%" legendPosition="bottom" currency={displayCurrency} />
                </div>
            {:else if allocationTab === 'asset'}
                <div class="absolute inset-0" data-testid="allocation-now-chart">
                    <AllocationPieChart data={allocationByAsset} height="100%" mode="asset" colorRanks={assetColorRanks} legendPosition="bottom" currency={displayCurrency} {pointed} />
                </div>
            {:else}
                <div class="absolute inset-0" data-testid="allocation-now-chart">
                    <GeographyMap data={allocationByGeoMap} amounts={allocationByGeoAmounts} currency={displayCurrency} height="100%" language={currentLanguage} />
                </div>
            {/if}
        {/if}
    </div>
    {#if shownNegativeCash !== null}
        <p class="text-xs text-lf-muted text-center" data-testid="allocation-negative-cash-note">
            {$_('dashboard.allocationNegativeCash', {values: {amount: formatCurrencyAmountPlain(shownNegativeCash, displayCurrency)}})}
        </p>
    {/if}
    <ShortPositionsNote shorts={shownShorts} currency={displayCurrency} testId="allocation-shorts-note" />
</div>

<style>
    /* C4 (86, 01/12/2026): where «Analyze» goes, decided by the width of the card's content, never measured by script.
       Narrow, or a card without dimensions (Positions): the header holds title, badge, view buttons and guide; the
       dimensions take the row below. Wide: the badge ends the row of the dimensions, its right edge on the guide's.
       The threshold, 28.5rem = 456 px, was the widest row of dimensions (French, 346 px), the gap (8 px), the view
       buttons and the guide with their gaps (102 px, the tracks the badge shares in that row), a few px to spare.
       Since 86 ICONE the names fold to icons when they do not fit, so no row can overflow; the widest row with icons
       and names is 282 px (French, measured 02/12/2026 in the four languages), which would allow 25rem. Kept at
       28.5rem so the card's layout does not change with the icons: the names have 352 px or more in the wide layout. */
    .alloc-head-box {
        container: alloc-head / inline-size;
    }
    .alloc-head {
        display: grid;
        grid-template-columns: minmax(0, 1fr) auto auto auto;
        grid-template-areas:
            'title analyze views docs'
            'dims dims dims dims';
        align-items: center;
        column-gap: 0.5rem;
        row-gap: 0.75rem;
    }
    .alloc-head-locked {
        grid-template-areas: 'title analyze views docs';
    }
    @container alloc-head (min-width: 28.5rem) {
        .alloc-head:not(.alloc-head-locked) {
            grid-template-areas:
                'title title views docs'
                'dims dims analyze analyze';
        }
    }
    /* C4-375 (developer, 22/12/2026): on a phone the title had about 100 px beside the badge and needs up to 169 (Italian),
       so it took two lines. There the badge takes a row of its own, at the right, under the title and the buttons. Only
       below `sm`: a card under 23rem on a wider window (1024–1280 px) keeps the layout above. */
    @media (width < 40rem) {
        @container alloc-head (max-width: 23rem) {
            .alloc-head:has(.alloc-analyze) {
                grid-template-areas:
                    'title title views docs'
                    'analyze analyze analyze analyze'
                    'dims dims dims dims';
            }
            .alloc-head-locked:has(.alloc-analyze) {
                grid-template-areas:
                    'title title views docs'
                    'analyze analyze analyze analyze';
            }
            /* Closer to the header than the dimensions are to it: 6 px instead of the row gap. */
            .alloc-analyze {
                margin-top: -0.375rem;
            }
        }
    }
    .alloc-title {
        grid-area: title;
    }
    .alloc-analyze {
        grid-area: analyze;
        justify-self: end;
        display: flex;
    }
    .alloc-views {
        grid-area: views;
    }
    .alloc-docs {
        grid-area: docs;
        display: flex;
    }
    /* Stretched over its area: the room `fitLabels` measures must not depend on the names it decides about (86 ICONE). */
    .alloc-dims {
        grid-area: dims;
        min-width: 0;
    }
</style>
