<!--
  AllocationResults — what the base looks like (lane 80, F3): the dimension selector, Now / History, the chart and the table.

  - **Area**: the world map (`GeographyMap`) coloured on the selection, with the line that says what the colours mean.
  - **Sector, Type, Asset**: the pie (`AllocationPieChart`) with the base in its middle.
  - **History**: the selection's history in steps (`AllocationHistoryChart`), from the same answer asked with `include_history`.
  - The table under it (`AllocationTable`): the slices, what they hold, what is excluded.
  - **Side by side** (86 SPLIT, developer 02/12/2026): when the tab measures a results column wide enough (`split`,
    `splitResults`), «Now» (the pie or the map) and «History» are drawn next to each other and the Now / History buttons go;
    the tab then asks every question with the history. A narrow column keeps one chart and the buttons; the view chosen there
    (`mode`) comes back when the column narrows again.

  The chart, the history and the table follow the dimension of the ANSWER on screen (`view.dimension`), the selector the one asked:
  while the next answer is on its way they differ for a moment, and the old slices are never drawn under the new name.

  A request on its way never empties the screen (developer, 04/12): what the last answer drew stays, with no skeleton, and moves
  to the new answer — the figures by their tweens, the pie and the history by ECharts' own update, as on the Dashboard; the map
  repaints in place. Only a history nobody has answered yet says it is on its way (`-history-loading`).

  The chart «Now» and the table point at each other: two presses on a country or a slice (a double click, a double tap) open
  its row, and with the mouse on a row its country or slice is drawn as under the mouse (the slice with its tooltip).

  Everything is the backend's. Amounts are personal money (masked with the privacy toggle, percentages stay), the one in the middle
  of the pie included; the history chart masks its own.

  Test ids: `{testId}` (root: `data-dimension`, `data-view`, `data-layout` `split|single`), `-chart` (the pie or the map), `-center` (the base in the pie's
  middle), `-no-shares`, `-negative-cash`, `-shorts`, `-map-caption`, `-history` (the history chart), `-history-loading`, `-history-empty`, `-dimension` and `-view-now` / `-view-history`.
-->
<script lang="ts">
    import {AreaChart, PieChart} from 'lucide-svelte';
    import {_} from '$lib/i18n';
    import ViewModeToggle from '$lib/components/ui/ViewModeToggle.svelte';
    import {currentLanguage} from '$lib/stores/app/language';
    import AllocationPieChart from '$lib/components/charts/AllocationPieChart.svelte';
    import GeographyMap from '$lib/components/charts/GeographyMap.svelte';
    import AllocationHistoryChart from '$lib/features/dashboard/AllocationHistoryChart.svelte';
    import CurrencyAmount from '$lib/components/ui/display/CurrencyAmount.svelte';
    import TweenedValue from '$lib/components/ui/TweenedValue.svelte';
    import {formatPercent} from '$lib/utils/core/formatPercent';
    import {formatCurrencyAmountPlain} from '$lib/utils/currency/currencyFormat';
    import AllocationDimensionSelect from './AllocationDimensionSelect.svelte';
    import AllocationMatrix from './AllocationMatrix.svelte';
    import ShortPositionsNote from '$lib/features/dashboard/ShortPositionsNote.svelte';
    import AllocationTable from './AllocationTable.svelte';
    import type {AllocationFilters} from './allocationFilters';
    import type {AllocationDimension, AllocationResponse} from './allocationQuery';
    import {colorRanksOf, geoData, pieEntries, pieFamilies} from './allocationView';
    import {COMPACT_MONEY} from './allocationLabels';

    interface Props {
        view: AllocationResponse;
        dimension: AllocationDimension;
        onDimension: (next: AllocationDimension) => void;
        mode: 'now' | 'history';
        onMode: (next: 'now' | 'history') => void;
        /** The results column is wide enough for «Now» and «History» side by side (measured by the tab, `splitResults`). */
        split?: boolean;
        /** The user's choices, for the matrix (it frames what they keep and a click on it changes them). */
        filters: AllocationFilters;
        onFilters: (next: AllocationFilters) => void;
        testId: string;
    }

    let {view, dimension, onDimension, mode, onMode, split = false, filters, onFilters, testId}: Props = $props();

    const PERSONAL = {sensitivity: 'personal', minFraction: 0, maxFraction: 0} as const;

    const geo = $derived(geoData(view));
    const entries = $derived(pieEntries(view));
    const ranks = $derived(colorRanksOf(view));
    const families = $derived(pieFamilies(view));
    let table: AllocationTable | undefined = $state();
    /** The row under the mouse, with the dimension it was read in: its bucket means nothing under another one. */
    let pointedRow = $state<{dimension: AllocationDimension; bucket: string} | null>(null);
    const pointedBucket = $derived(pointedRow?.dimension === view.dimension ? pointedRow.bucket : null);
    /** The pie's entry of that bucket: `entries` follows the order of the slices. */
    const pointedEntry = $derived(entries[view.slices.findIndex((slice) => slice.key === pointedBucket)] ?? null);
    /** The pie names an entry (an asset by its id, its row by the slice's bucket): open that slice's row. */
    function revealEntry(pressed: {name: string; id?: number | null}): void {
        const index = entries.findIndex((entry) => entry.name === pressed.name && (entry.id ?? null) === (pressed.id ?? null));
        if (index >= 0) void table?.reveal(view.slices[index].key);
    }

    /** The base's share of the portfolio under the map; it moves to a new value instead of jumping (ANIM). */
    const sharePercent = (value: number) => formatPercent(value, {digits: 0, signed: false});
    /** The history chart reads `geo` where the answer says `geography`. */
    const historyDimension = $derived(view.dimension === 'geography' ? 'geo' : view.dimension);
    /** The pie's middle: 50 % in the asset pie (no legend), 40 % where the legend goes below. */
    const centerTop = $derived(view.dimension === 'asset' ? '50%' : '40%');
    const pieMode = $derived(view.dimension === 'geography' ? 'sector' : view.dimension);
    // The history of the answer on screen, whichever dimension was just asked: like the pie, it stays until the new answer lands.
    const historyReady = $derived(view.history !== null);
    const historyEmpty = $derived(historyReady && (view.history?.length ?? 0) === 0);

    /** The slices add up to zero or less: every share is `null` and the pie would draw equal slices of nothing (MF-C2). */
    const noShares = $derived(view.slices.length > 0 && view.slices.every((slice) => slice.share_of_selection == null));
    /** The cash below zero: an overdraft the pie cannot draw (decision 49). The amount stays in the table. */
    const negativeCash = $derived.by(() => {
        const amount = parseFloat(view.slices.find((slice) => slice.key === 'Liquidity')?.amount ?? '');
        return Number.isFinite(amount) && amount < 0 ? amount : null;
    });

    /** «Now» and «History», the icon toggle of the results (a narrow column only). */
    const viewModes = $derived([
        {value: 'now', icon: PieChart, label: $_('allocation.view.now'), testId: `${testId}-view-now`},
        {value: 'history', icon: AreaChart, label: $_('allocation.view.history'), testId: `${testId}-view-history`},
    ]);
</script>

{#snippet nowChart()}
    {#if noShares}
        <p class="py-8 text-center text-sm text-lf-muted" data-testid="{testId}-no-shares">{$_('dashboard.allocationNoShares')}</p>
    {:else if view.dimension === 'geography'}
        <div data-testid="{testId}-chart">
            <GeographyMap data={geo.data} amounts={geo.amounts} currency={view.currency} height="320px" language={$currentLanguage} pointed={pointedBucket} onCountryDoubleClick={(iso3) => void table?.reveal(iso3)} />
            <p class="mt-1 text-center text-sm text-lf-secondary tabular-nums {COMPACT_MONEY}" data-testid="{testId}-map-caption">
                {$_('allocation.map.captionBefore')}
                <CurrencyAmount amount={parseFloat(view.base)} code={view.currency} options={PERSONAL} tweened />{#if view.base_share_of_portfolio != null}, <TweenedValue value={parseFloat(view.base_share_of_portfolio)} format={sharePercent} /> {$_('allocation.map.captionAfter')}{/if}
            </p>
        </div>
    {:else}
        <div class="relative" data-testid="{testId}-chart">
            <AllocationPieChart data={entries} {families} mode={pieMode} colorRanks={ranks} legendPosition="bottom" currency={view.currency} height="320px" pointed={pointedEntry} onSliceDoubleClick={revealEntry} />
            <div class="pointer-events-none absolute left-1/2 -translate-x-1/2 -translate-y-1/2 text-center text-lf-primary tabular-nums [&_.emoji-flag]:hidden [&:has(.currency-symbol)_.currency-code]:hidden" style="top: {centerTop}" data-testid="{testId}-center">
                <div class="text-xs font-semibold"><CurrencyAmount amount={parseFloat(view.base)} code={view.currency} options={PERSONAL} tweened /></div>
            </div>
        </div>
    {/if}
{/snippet}

{#snippet historyChart()}
    <div class="h-80" data-testid="{testId}-history">
        {#if historyEmpty}
            <p class="py-12 text-center text-sm italic text-lf-muted" data-testid="{testId}-history-empty">{$_('allocation.history.empty')}</p>
        {:else if !historyReady}
            <p class="py-12 text-center text-sm italic text-lf-muted" data-testid="{testId}-history-loading">{$_('allocation.history.loading')}</p>
        {:else}
            <!-- No `loading`: a request on its way never covers the history on screen, which moves to the new one. -->
            <AllocationHistoryChart data={view.history ?? []} dimension={historyDimension} colorRanks={ranks} height="100%" />
        {/if}
    </div>
{/snippet}

<div class="space-y-3" data-testid={testId} data-dimension={view.dimension} data-view={mode} data-layout={split ? 'split' : 'single'}>
    <div class="flex items-center gap-2">
        <!-- The dimensions take the room the view buttons leave: their names fold to icons only when they do not fit (86 ICONE). -->
        <div class="min-w-0 flex-1">
            <AllocationDimensionSelect value={dimension} onchange={onDimension} testId="{testId}-dimension" />
        </div>
        <!-- Side by side, both views are on screen: no buttons to choose one (86 SPLIT). -->
        {#if !split}
            <div class="shrink-0">
                <ViewModeToggle compact bind:mode={() => mode, (next) => onMode(next as 'now' | 'history')} options={viewModes} groupLabel={$_('allocation.view.label')} />
            </div>
        {/if}
    </div>

    {#if split}
        <div class="grid grid-cols-2 items-start gap-4">
            <div class="min-w-0">{@render nowChart()}</div>
            <div class="min-w-0">{@render historyChart()}</div>
        </div>
    {:else if mode === 'history'}
        {@render historyChart()}
    {:else}
        {@render nowChart()}
    {/if}

    {#if (split || mode === 'now') && negativeCash !== null}
        <p class="text-center text-xs text-lf-muted" data-testid="{testId}-negative-cash">{$_('dashboard.allocationNegativeCash', {values: {amount: formatCurrencyAmountPlain(negativeCash, view.currency)}})}</p>
    {/if}

    {#if split || mode === 'now'}
        <ShortPositionsNote shorts={view.shorts} currency={view.currency} testId="{testId}-shorts" />
    {/if}

    <AllocationTable bind:this={table} {view} testId="{testId}-table" onPoint={(bucket) => (pointedRow = bucket === null ? null : {dimension: view.dimension, bucket})} />

    <AllocationMatrix {view} {filters} onchange={onFilters} testId="{testId}-matrix" />
</div>
