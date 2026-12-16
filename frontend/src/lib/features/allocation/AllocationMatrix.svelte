<!--
  AllocationMatrix — Class × dimension of the WHOLE portfolio (lane 80, F4): one row per class, one column per bucket of the
  dimension chosen above (Area, Sector), each cell the share of the portfolio the backend gave it. It does not move with the
  filters: the framed cells are what the filters keep (the class is on, whole or in part, and the column is not taken out of the 100 %), so the user sees
  where the selection sits in the whole.

  - A click on a cell keeps only its class (and a click on that class again goes back to every class); a click on the class's name
    does the same. A column that is a bucket the dimension lets the user take out (Unknown, Other) toggles that exclusion.
  - Tinted with the checked role, in proportion to the heaviest cell: a drawing, not a number. The shares are the backend's,
    percentages: shown whatever the privacy toggle says, and they move to their new value after a new answer (86 ANIM step 2).
    The amount is in the tooltip (a long press, a mouse rest or the keyboard) and masked with it.
  - What has no column (the cash in the geography, the securities in transit) is listed under the table with its reason, so the
    table and that line add up to the net worth.
  - Wider than its card, the table scrolls sideways and the class column stays: one solid strip, the cells passing under it.
    The table has no spacing between cells (each cell's padding makes it), so the strip has no gap; scrolled, it draws a line on
    its edge. The scroller keeps the strip's width as its scroll padding, so a cell reached with the keyboard is not left under it.
  - Nothing is drawn in the type and asset dimensions (the answer has no matrix there: a type or an asset sits in one class only) and when no class is held.

  Test ids: `{testId}` (root), `-scroller` (`data-scrolled`), `-class-{CLASS}` (the class's name), `-col-{bucket}` (a column header),
  `-cell-{CLASS}-{bucket}` (`data-selected`, `data-share`), `-unattributed`.
-->
<script lang="ts">
    import {_} from '$lib/i18n';
    import {Button, pressable} from '$lib/components/ui/button';
    // DF-8h-5: the cell's help and the paragraph are details: every digit of the amount.
    import {formatExactCurrencyAmountPlainOf} from '$lib/utils/currency/currencyFormat';
    import {formatPercent} from '$lib/utils/core/formatPercent';
    import {ensureCountriesLoaded, getCountryInfo} from '$lib/stores/reference/countryStore';
    import {ensureSectorsLoaded, getSectorEmoji, sectorEmojiVersion} from '$lib/stores/reference/sectorStore';
    import {classState, focusClass, setBucketExcluded, type AllocationFilters, type ExcludableBucket} from './allocationFilters';
    import type {AllocationResponse} from './allocationQuery';
    import {assetNamesOf, matrixModel} from './allocationView';
    import {classLabel, sliceLabel, type RowLabel, type Translate} from './allocationLabels';
    import {getAssetTypeIconUrl} from '$lib/utils/assetTypes';
    import TweenedCell from '$lib/components/table/TweenedCell.svelte';

    interface Props {
        view: AllocationResponse;
        filters: AllocationFilters;
        onchange: (next: AllocationFilters) => void;
        testId: string;
    }

    let {view, filters, onchange, testId}: Props = $props();

    $effect(() => {
        void ensureCountriesLoaded();
        void ensureSectorsLoaded();
    });
    const sectorVersion = $derived(sectorEmojiVersion());

    const t = (key: string, options?: Parameters<Translate>[1]) => $_(key, options as never);
    const model = $derived(matrixModel(view, (assetClass) => classState(filters, view.classes.find((item) => item.asset_class === assetClass) ?? {asset_class: assetClass, types: []}) !== 'off', new Set(filters.excludeBuckets)));
    const excludable = $derived(new Set<string>(view.applicable_buckets));
    const names = $derived(assetNamesOf(view));

    function columnLabel(key: string): RowLabel {
        void sectorVersion;
        return sliceLabel({t, assetNames: names, country: getCountryInfo, sectorEmoji: getSectorEmoji}, view.dimension, key);
    }

    const share = (value: string | null): string => (value == null ? '—' : formatPercent(parseFloat(value), {digits: 1, signed: false}));
    /** The share drawn in a cell: it moves to its new value after a new answer (86 ANIM step 2). */
    const sharePercent = (value: number): string => formatPercent(value, {digits: 1, signed: false});

    /** The table is scrolled sideways: the class column then draws the edge the cells pass under. */
    let scrolled = $state(false);
    function watchSideScroll(node: HTMLElement) {
        const read = () => (scrolled = node.scrollLeft > 0);
        read();
        node.addEventListener('scroll', read, {passive: true});
        return {destroy: () => node.removeEventListener('scroll', read)};
    }
    /** The class column's width, which follows its names: what a focused cell has to clear (`scroll-padding-left`). */
    let classColumnWidth = $state(0);
    /** The class column's cells: opaque, and above the data cells, which are positioned too (their finger target). */
    const classColumn = $derived(`sticky left-0 z-1 border-r bg-lf-card py-0.5 pl-2 pr-1.5 text-left font-medium ${scrolled ? 'border-lf-subtle' : 'border-transparent'}`);

    /** The tint of a cell: the checked role, from nothing to about a third of it (the text keeps its contrast on it). */
    const tint = (intensity: number): string => (intensity > 0 ? `background-color: color-mix(in srgb, var(--lf-checked) ${Math.round(intensity * 32)}%, transparent)` : '');
</script>

{#if model && model.rows.length > 0 && model.columns.length > 0}
    <section class="rounded-xl border border-lf-subtle bg-lf-card p-4 shadow-sm shadow-lf-shadow-card" data-testid={testId} data-dimension={view.dimension}>
        <h3 class="text-sm font-semibold text-lf-primary">{$_('allocation.matrix.title', {values: {dimension: $_(`allocation.dimension.${view.dimension}`)}})}</h3>
        <p class="mt-0.5 text-xs text-lf-muted">{$_('allocation.matrix.hint')}</p>

        <div class="mt-3 overflow-x-auto py-0.5" style:scroll-padding-left="{classColumnWidth}px" use:watchSideScroll data-testid="{testId}-scroller" data-scrolled={scrolled ? 'true' : 'false'}>
            <table class="w-full border-separate border-spacing-0 text-xs">
                <thead>
                    <tr>
                        <th class="{classColumn} text-lf-muted" scope="col" bind:offsetWidth={classColumnWidth}>{$_('allocation.matrix.classHeader')}</th>
                        {#each model.columns as key (key)}
                            {@const label = columnLabel(key)}
                            {@const canExclude = excludable.has(key)}
                            <!-- A bucket's header is a button that names itself; the others keep the cell's native tooltip. -->
                            <th class="px-1 py-0.5 font-normal" scope="col" title={canExclude ? undefined : label.text}>
                                {#if canExclude}
                                    <Button
                                        variant="ghost-strong"
                                        inline
                                        display="icon"
                                        class="w-full"
                                        label={label.text}
                                        onclick={() => onchange(setBucketExcluded(filters, key as ExcludableBucket, !filters.excludeBuckets.includes(key as ExcludableBucket)))}
                                        data-testid="{testId}-col-{key}"
                                        data-excluded={filters.excludeBuckets.includes(key as ExcludableBucket) ? 'true' : 'false'}
                                    >
                                        {#snippet leading()}{@render header(label)}{/snippet}
                                    </Button>
                                {:else}
                                    <span class="block px-1 py-0.5" data-testid="{testId}-col-{key}" aria-label={label.text}>{@render header(label)}</span>
                                {/if}
                            </th>
                        {/each}
                    </tr>
                </thead>
                <tbody>
                    {#each model.rows as assetClass, rowIndex (assetClass)}
                        <tr>
                            <th class="{classColumn} text-lf-secondary" scope="row">
                                <Button variant="ghost-strong" inline label={classLabel(t, assetClass)} onclick={() => onchange(focusClass(filters, assetClass))} data-testid="{testId}-class-{assetClass}">
                                    {#snippet leading()}<img src={getAssetTypeIconUrl(assetClass)} alt="" class="h-4 w-4 shrink-0 object-contain" />{/snippet}
                                </Button>
                            </th>
                            {#each model.cells[rowIndex] as cell (cell.key)}
                                {@const cellName = columnLabel(cell.key).text}
                                {@const cellLabel = cell.present
                                    ? $_('allocation.matrix.cell', {values: {class: classLabel(t, cell.assetClass), bucket: cellName, share: share(cell.shareOfPortfolio)}})
                                    : $_('allocation.matrix.cellEmpty', {values: {class: classLabel(t, cell.assetClass), bucket: cellName}})}
                                <td class="p-0.5 last:pr-1">
                                    <!-- Hand-written (an exception of the button gate): the fill is the data, an inline style. -->
                                    <button
                                        type="button"
                                        class="lf-btn lf-btn-dense relative block w-full min-w-10 rounded px-1 py-1.5 text-center tabular-nums hover:brightness-95 {cell.present ? 'text-lf-primary' : 'text-lf-muted'} {cell.selected ? 'outline outline-2 -outline-offset-1 outline-lf-checked' : ''}"
                                        style={tint(cell.intensity)}
                                        onclick={() => onchange(focusClass(filters, cell.assetClass))}
                                        aria-label={cellLabel}
                                        use:pressable={{label: cellLabel, help: cell.present ? formatExactCurrencyAmountPlainOf(cell.amount, view.currency, {sensitivity: 'personal'}) : undefined, wordVisible: () => true}}
                                        data-testid="{testId}-cell-{cell.assetClass}-{cell.key}"
                                        data-selected={cell.selected ? 'true' : 'false'}
                                        data-share={cell.shareOfPortfolio ?? ''}
                                    >
                                        {#if cell.present && cell.shareOfPortfolio != null}<TweenedCell value={parseFloat(cell.shareOfPortfolio)} format={sharePercent} />{:else}{cell.present ? share(cell.shareOfPortfolio) : '·'}{/if}
                                    </button>
                                </td>
                            {/each}
                        </tr>
                    {/each}
                </tbody>
            </table>
        </div>

        {#if model.unattributed.some((row) => row.amount !== 0)}
            <p class="mt-2 text-xs text-lf-muted" data-testid="{testId}-unattributed">
                {$_('allocation.matrix.unattributed')}
                {#each model.unattributed.filter((row) => row.amount !== 0) as row, index (row.reason)}{#if index > 0};
                    {/if}{$_(`allocation.unattributable.${row.reason}`)}
                    {formatExactCurrencyAmountPlainOf(row.amount, view.currency, {sensitivity: 'personal'})}{/each}
            </p>
        {/if}
    </section>
{/if}

{#snippet header(label: RowLabel)}
    {#if label.iconUrl}
        <img src={label.iconUrl} alt="" class="mx-auto h-4 w-4 object-contain" />
    {:else if label.glyph}
        <span class="emoji-flag text-sm leading-none" aria-hidden="true">{label.glyph}</span>
    {:else}
        <span class="block max-w-24 truncate">{label.text}</span>
    {/if}
{/snippet}
