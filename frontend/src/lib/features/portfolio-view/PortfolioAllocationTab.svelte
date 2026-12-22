<!--
  PortfolioAllocationTab — the «Allocazione» tab of the portfolio view (lane 80, issue #89, F2: the skeleton).

  Where am I exposed, looking at only a part? The user keeps some classes, takes buckets or assets out of the 100 %, and the
  backend (`POST /portfolio/allocation`) answers with the base, what the filter leaves out and what is excluded. This file
  holds the page-level pieces: the question, the three boxes, the filters (a column on a wide screen, behind the «Filters»
  button below `lg`, with the choices as chips) and the states (loading, failed, empty). The results (the dimension, the chart or
  the map, the table, the history and the class × dimension matrix) are `AllocationResults`, beside the filters.

  The question is the page's own scope (its brokers, `historyStart`, `end`, currency, `fullShare`: the report's), so the
  backend reads the report's engine run and a filter replays nothing. The tab asks nothing while the page cannot
  (`scope` null: the owned brokers are not known yet). Under «All» it also waits for the report to bring the first day
  (ALF-4): the page passes `waiting`, so the tab asks once, with the real day, instead of with `"min"` and then again.

  Filters are remembered per page (`allocation-filters:dashboard`, `allocation-filters:broker:<id>`).

  An answer is asked once (`allocationCache`, ALLOC-2): a question already answered, even by an earlier opening of the tab,
  is drawn from the cache. A portfolio write or «Aggiorna» marks the answers stale; a move of `refreshVersion` does too.

  Side by side (86 SPLIT, developer 02/12/2026): the results column measures its own width; from `SPLIT_MIN_WIDTH` (672 px)
  «Now» and «History» are drawn next to each other (`splitResults`), so every question then asks with the history. One
  measure decides both, the layout and the question. The column exists once the first answer is on screen: on a wide screen
  the first question goes without the history (the pie is drawn at once) and the same question follows with it. Narrowing the
  column below the threshold in «Now» goes back to the question without the history, which the cache serves from the
  answer with it.

  Published state: `data-busy` (`true|false`: an answer, or the first day it waits for, is on its way) and `aria-busy` on
  the root, which carries `testId`.
-->
<script lang="ts">
    import {onDestroy, untrack} from 'svelte';
    import {Filter, RefreshCw} from 'lucide-svelte';
    import {_} from '$lib/i18n';
    import {Button} from '$lib/components/ui/button';
    import {pageBusy} from '$lib/stores/app/pageBusy.svelte';
    import FilterButton from '$lib/components/ui/select/FilterButton.svelte';
    import SelectPopover from '$lib/components/ui/select/SelectPopover.svelte';
    import {createAllocationController} from '$lib/features/allocation/allocationController.svelte';
    import {invalidateAllocationCache} from '$lib/features/allocation/allocationCache';
    import {allocationAskKey, type AllocationAsk, type AllocationDimension} from '$lib/features/allocation/allocationQuery';
    import {splitResults} from '$lib/features/allocation/allocationView';
    import {filterChips, filtersStorageKey} from '$lib/features/allocation/allocationFilters';
    import {chipText, type Translate} from '$lib/features/allocation/allocationLabels';
    import {MediaQuery} from 'svelte/reactivity';
    import AllocationBaseTiles from '$lib/features/allocation/AllocationBaseTiles.svelte';
    import AllocationFilterPanel from '$lib/features/allocation/AllocationFilterPanel.svelte';
    import AllocationChips from '$lib/features/allocation/AllocationChips.svelte';
    import AllocationResults from '$lib/features/allocation/AllocationResults.svelte';
    import {setTweenHydration} from '$lib/components/ui/TweenedValue.svelte';
    import type {PortfolioScope} from './portfolioDataScope';

    interface Props {
        testId: string;
        /** Which page this is: its filters are remembered under their own key. */
        page: {kind: 'portfolio'} | {kind: 'broker'; brokerId: number};
        /** The report's scope, or `null` while the page cannot ask yet (the owned brokers are not known, or «All» has no first day yet). */
        scope: PortfolioScope | null;
        /** The page holds the question back for what is on its way (ALF-4): the tab is busy although it asks nothing. */
        waiting?: boolean;
        /** Bumped by «Aggiorna» and when the page changed its data: the tab asks again. */
        refreshVersion: number;
        /** The `pageBusy` key of this tab's request (the page's Refresh button waits for it). */
        busyKey: string;
        /** The dimension the tab opens on, for this mount only (from the Positions card: «Asset»). Never remembered. */
        initialDimension?: AllocationDimension;
        /** What the subtitle says about the brokers. */
        brokers: {kind: 'all'} | {kind: 'some'; n: number} | {kind: 'this'};
    }

    let {testId, page, scope, waiting = false, refreshVersion, busyKey, brokers, initialDimension}: Props = $props();

    // One controller for the life of the tab: the page does not change under it (a broker's page is mounted per broker).
    const controller = createAllocationController(untrack(() => filtersStorageKey(page)));
    // The tab's own answer, not the page's report, decides: its figures appear at their value when they first mount (the tab
    // opened, or opened again) and move to every later answer, since the tiles stay mounted while a new answer loads.
    setTweenHydration(() => true);
    onDestroy(() => controller.dispose());
    untrack(() => {
        if (initialDimension) controller.setDimension(initialDimension);
    });

    /** A popover below `lg`, a column from `lg` up: the filter panel is mounted once, so its test ids exist once. */
    const wide = new MediaQuery('(min-width: 1024px)');

    /** The results column's width, measured (0 until it is on screen): it decides the side-by-side charts (86 SPLIT). */
    let resultsWidth = $state(0);
    const split = $derived(splitResults(resultsWidth));

    let lastKey = '';
    let lastAsk: AllocationAsk | null = null;
    /** The version at the mount: opening the tab again makes nothing stale. */
    let seenVersion = untrack(() => refreshVersion);

    $effect(() => {
        const current = scope;
        const version = refreshVersion;
        if (version !== seenVersion) {
            seenVersion = version;
            invalidateAllocationCache();
        }
        const ask: AllocationAsk | null = current ? {scope: current, dimension: controller.dimension, filters: controller.filters, includeHistory: controller.mode === 'history' || split} : null;
        if (!ask) return;
        const key = `${allocationAskKey(ask)}|v${version}`;
        untrack(() => {
            if (key === lastKey) return;
            lastKey = key;
            lastAsk = ask;
            // On the trigger, as `pageBusy` asks: a change of scope, period, filter or Refresh is a big request.
            void pageBusy.track(busyKey, () => controller.load(ask));
        });
    });

    function retry(): void {
        const ask = lastAsk;
        if (ask) void pageBusy.track(busyKey, () => controller.load(ask));
    }

    const view = $derived(controller.response);
    const t = (key: string, options?: Parameters<Translate>[1]) => $_(key, options as never);
    const assetNames = $derived(new Map((view?.assets ?? []).map((asset) => [asset.asset_id, asset.name])));
    const chipCount = $derived(filterChips(controller.filters).length);
    const nothingHeld = $derived(view !== null && view.classes.length === 0 && view.assets.length === 0);

    /** «Stocks · without Unclassified · all brokers»: the selection, then the brokers. */
    const subtitle = $derived.by(() => {
        const chips = filterChips(controller.filters);
        const selection = chips.length === 0 ? [$_('allocation.subtitle.all')] : chips.map((chip) => chipText(t, chip, assetNames));
        const where = brokers.kind === 'all' ? $_('allocation.subtitle.scopeAll') : brokers.kind === 'some' ? $_('allocation.subtitle.scopeBrokers', {values: {n: brokers.n}}) : $_('allocation.subtitle.scopeBroker');
        return [...selection, where].join(' · ');
    });
</script>

<div class="space-y-4" data-testid={testId} data-busy={controller.loading || waiting ? 'true' : 'false'} aria-busy={controller.loading || waiting ? 'true' : 'false'}>
    <header>
        <h2 class="text-lg font-semibold text-lf-primary">{$_('allocation.heading')}</h2>
        <p class="text-sm text-lf-secondary" data-testid="{testId}-subtitle">{subtitle}</p>
    </header>

    {#if view === null}
        {#if controller.failed}
            <div class="rounded-xl border border-lf-subtle bg-lf-card p-6 text-center" data-testid="{testId}-failed">
                <p class="text-sm text-lf-danger">{$_('allocation.failed')}</p>
                <Button class="mt-3" compact label={$_('common.tryAgain')} onclick={retry} data-testid="{testId}-retry" />
            </div>
        {:else}
            <!-- First load: the wheel of the other tabs (Risk, Transactions), and the sentence under it (developer, 02/12). A reload
                 keeps the last answer on screen, whose figures move to the new one. -->
            <div class="rounded-xl border border-lf-subtle bg-lf-card p-12 text-center text-sm text-lf-muted shadow-sm shadow-lf-shadow-card" data-testid="{testId}-loading">
                <RefreshCw class="mx-auto animate-spin text-lf-link" size={28} aria-hidden="true" data-testid="{testId}-loading-spinner" />
                <p class="mt-3">{$_('allocation.loading')}</p>
            </div>
        {/if}
    {:else if nothingHeld}
        <div class="rounded-xl border border-lf-subtle bg-lf-card p-6 text-center text-sm italic text-lf-muted" data-testid="{testId}-empty">{$_('allocation.empty')}</div>
    {:else}
        {#if controller.failed}
            <div class="flex items-center justify-between gap-3 rounded-lg border border-lf-danger-line bg-lf-danger-soft px-3 py-2 text-sm text-lf-danger-on-soft" role="alert" data-testid="{testId}-failed">
                <span>{$_('allocation.failed')}</span>
                <Button variant="chip" tone="danger" size="sm" compact label={$_('common.tryAgain')} onclick={retry} data-testid="{testId}-retry" />
            </div>
        {/if}

        <AllocationBaseTiles {view} testId="{testId}-tiles" />

        <div class="grid gap-4 lg:grid-cols-[minmax(0,20rem)_minmax(0,1fr)]">
            {#if wide.current}
                <aside class="self-start lg:sticky lg:top-4" data-testid="{testId}-filters-column">
                    <AllocationFilterPanel {view} filters={controller.filters} onchange={(next) => controller.setFilters(next)} testId="{testId}-filters" />
                </aside>
            {/if}

            <div class="min-w-0 space-y-3" bind:clientWidth={resultsWidth} data-split={split ? 'true' : 'false'} data-testid="{testId}-results-column">
                {#if !wide.current}
                    <div class="flex flex-wrap items-center gap-2">
                        <SelectPopover testId="{testId}-filters-popover" panelClass="w-[min(92vw,24rem)]" rootClass="relative inline-flex">
                            {#snippet trigger({open, toggle})}
                                <FilterButton label={$_('allocation.filters.button')} icon={Filter} count={chipCount} expanded={open} onclick={toggle} testId="{testId}-filters-button" />
                            {/snippet}
                            {#snippet children()}
                                <div class="max-h-[70vh] overflow-y-auto p-2">
                                    <AllocationFilterPanel {view} filters={controller.filters} onchange={(next) => controller.setFilters(next)} testId="{testId}-filters" />
                                </div>
                            {/snippet}
                        </SelectPopover>
                    </div>
                    <AllocationChips filters={controller.filters} {view} onchange={(next) => controller.setFilters(next)} testId="{testId}-chips" />
                {/if}
                <AllocationResults
                    {view}
                    dimension={controller.dimension}
                    onDimension={(next) => controller.setDimension(next)}
                    mode={controller.mode}
                    onMode={(next) => controller.setMode(next)}
                    {split}
                    filters={controller.filters}
                    onFilters={(next) => controller.setFilters(next)}
                    testId="{testId}-results"
                />
            </div>
        </div>
    {/if}
</div>
