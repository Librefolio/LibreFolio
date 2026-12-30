<!--
  RiskReturnLevel — "what did each pay for its risk?", asset by asset: the table first, then
  the chart that draws the same figures, then the notes that say how to read it.

  One component for the portfolio's L3 (Dashboard, a broker's page) and Asset Global's L3°
  (developer's review of 05/10/2026: "rendi il tutto un componente così che nel tempo se
  aggiorniamo uno aggiorniamo entrambi"). It is the lab's section, moved here whole — the
  table, its columns and their tooltips, the linked selection, the chart — and each page keeps
  what belongs to its payload: the rows and the dots, its own states, and anything it says
  under the table (`afterTable`, the lab's period). What still differs between the pages is
  said as capabilities (`riskReturnLevel.ts`), never as a page name.

  **The data first, then its chart** (developer's review of 30/09, on the lab): the table opens
  the level, and only the reader sorts it — a click on a column's title, never the system, and
  no colour or arrow in a cell: a green cell is a grade, and a comparison between assets may
  not give one.

  **The selection is the table's.** A row click toggles its single selection and reports it
  here; the chart marks the same asset's dot, and a click on a dot goes through the table too,
  so a second click clears it, as on a row. The portfolio and a benchmark nobody holds have rows
  of their own (`added`), so their dots select too; a dot without a row selects nothing.

  **Over time** (release 1.5, «Trajectory»): a page may hand rows of one instant of a time bar, with the moving chart's
  `trajectory` in place of the points. A subject absent that day keeps its row, faded, with «–» in every measure; a weight
  says «not held» («—», the name in italics) apart from «held without a value» («–»); the columns sort by `sortBy`, so the
  order holds still while the bar moves; a figure of another instant is a jump, never a movement.

  **The columns are the reader's to size** (developer's review of 06/10/2026). The table is laid
  out `fixed`, DataTable's default, because only there does a dragged width hold: under `auto`
  a table wider than its box keeps every column at its minimum, and a drag moved nothing. A
  figure's column opens as wide as its title in the reader's language (`headerWidth`), which is
  also as narrow as it goes, so no drag cuts a title. The names are not pinned: they scroll with
  the rest of the row.

  ⚠️ **TWO TEST-ID PREFIXES, ON PURPOSE.** The blocks (`-table`, `-risk-return`, `-scatter`,
  `-scatter-note`) take `testIdPrefix`; the cells take `cellTestIdPrefix`, which defaults to it.
  On the portfolio's L3 the page's own blocks are `risk-l3-*` too (`-benchmark`, `-loading`,
  `-empty`), so its cells take a prefix of their own and a column can never collide with a
  block. The lab's cells keep the names its tests read.
-->
<script generics="T extends RiskReturnRow" lang="ts">
    import type {Snippet} from 'svelte';

    import {_ as t} from '$lib/i18n';
    import ScatterChart from '$lib/components/charts/ScatterChart.svelte';
    import type {TrajectoryView} from '$lib/components/charts/scatterTrajectoryOption';
    import {capitalMarketLineAnchor, type RiskReturnPoint} from '$lib/components/charts/scatterChartHelpers';
    import DataTable from '$lib/components/table/DataTable.svelte';
    import TweenedCell from '$lib/components/table/TweenedCell.svelte';
    import {RISK_PAGE_SIZE, RISK_PAGE_SIZES} from './riskTablePaging';
    import type {ColumnDef} from '$lib/components/table/types';
    import DocsLink from '$lib/components/ui/DocsLink.svelte';
    import {attachOverflowMarqueeToDescendants} from '$lib/actions/scrollOnOverflow';
    import {escapeHtml} from '$lib/utils/core/escapeHtml';
    import {overflowScrollTextClass} from '$lib/utils/overflowScroll';

    import RiskBarsBeside from './RiskBarsBeside.svelte';
    import {formatRatio} from './riskAnalysisHelpers';
    import {assetNameColumn, figureCell} from './assetSetTable';
    import {formatPoints, formatShare} from './levels/shareFormat';
    import {headerWidth, measureHeaderTitle, outsideParts, pointIdOf, referenceRowsFirst, returnText, riskReturnNotes, rowIdForPoint, rowIdOf, volatilityText, type RiskReturnCapabilities, type RiskReturnOutside, type RiskReturnRow} from './riskReturnLevel';
    import {headerFontsSettled} from './headerFonts.svelte';
    import {withRateKey} from './riskFreeRate';
    import {assetIconFallbackAttributes} from '$lib/utils/icons/genericIcon';
    import {getAssetInfo} from '$lib/stores/reference/assetStore';

    interface Props {
        /** One per asset, in the order the page opens them in. */
        rows: T[];
        /** The chart's dots, built by the page: it alone knows which one is its benchmark. */
        points: readonly RiskReturnPoint[];
        /** What the payload carries: the columns and the notes that depend on it. */
        capabilities: RiskReturnCapabilities;
        /** Each asset's icon URL, by id. */
        assetIcons: ReadonlyMap<number, string>;
        /** Prefix of the blocks' test ids: `-table`, `-risk-return`, `-scatter`, `-scatter-note`… */
        testIdPrefix: string;
        /** Prefix of the cells' test ids (`-name`, `-icon`, `-<column>`); `testIdPrefix` when absent. */
        cellTestIdPrefix?: string;
        /** The table's own key, for its widths and visible columns. */
        storageKey: string;
        /** The chart's axis titles and the line's name, already translated. */
        labels: {volatility: string; return: string; capitalMarketLine: string};
        /** The rate the answers on screen were charged, as a fraction: the Sharpe and Sortino helps name it. */
        riskFreeRate?: number;
        /** The figures cover less than a year: the annual return is a projection, and its help says so. */
        underAYear?: boolean;
        /** The chart's height. */
        height?: string;
        /** A heading over the table and the chart. */
        title?: string;
        /** What the chart leaves out, as shares of the whole: only a portfolio has a whole. */
        outside?: RiskReturnOutside | null;
        /**
         * The table's instance, for a column menu drawn elsewhere (the lab's levels draw one
         * beside their manual icon). Set only while the table is on screen.
         */
        tableRef?: DataTable<T>;
        /** Whatever the page says under the table, before the chart: the lab's period. */
        afterTable?: Snippet;
        /** The portfolio's yearly bars: beside the chart on a wide section, above it on a narrow one (`RiskBarsBeside`). */
        bars?: Snippet;
        /** The chart's own heading, for a page whose chart stands beside something else. */
        chartTitle?: string;
        /** The chart over time: drawn in place of `points`, which then only say what the notes describe. */
        trajectory?: TrajectoryView;
        /** Between the chart and its notes: the time bar. */
        afterChart?: Snippet;
        /** The page's own note lines, first and last in the list under the chart. */
        notesLead?: Snippet;
        notesTail?: Snippet;
        /** Where the line comes from, in the page's words, when it is not the still chart's. */
        lineNote?: string;
    }

    let {rows, points, capabilities, assetIcons, testIdPrefix, cellTestIdPrefix, storageKey, labels, riskFreeRate, underAYear = false, height, title, outside = null, tableRef = $bindable(), afterTable, bars, chartTitle, trajectory, afterChart, notesLead, notesTail, lineNote}: Props = $props();

    let cellPrefix = $derived(cellTestIdPrefix ?? testIdPrefix);

    // The references open the table — the portfolio, then the benchmark — tinted like their dots
    // (developer's review of 06/10/2026); the reader's sort moves them like any other row.
    let orderedRows = $derived(referenceRowsFirst(rows));
    // One per asset: an added reference row is not an asset, so the page's per-asset counts hold.
    let assetRowCount = $derived(rows.filter((row) => !row.added).length);
    let addedRowCount = $derived(rows.length - assetRowCount);

    // Two dots are the least that can show a relationship; one is a fact without a comparison. Over time, the chart is
    // there as long as the time bar is: an instant with one dot is still on the way of the others.
    let hasScatter = $derived(trajectory !== undefined || points.length >= 2);
    let lineAnchor = $derived(capitalMarketLineAnchor(points));
    let notes = $derived(riskReturnNotes({lineAnchor, capabilities, outside}));
    let outsideShown = $derived(outsideParts(outside));

    const VALUE_CLASS = 'tabular-nums text-lf-secondary';

    type ValueColumn = 'weight' | 'volatility' | 'expectedReturn' | 'sortino' | 'sharpe' | 'beta' | 'correlation' | 'activeReturn' | 'trackingError' | 'informationRatio';

    const TITLE_KEYS: Record<ValueColumn, string> = {
        weight: 'risk.levels.l3.table.weight',
        volatility: 'risk.levels.l3.volatility',
        expectedReturn: 'risk.levels.l3.table.expectedReturnShort',
        sortino: 'risk.levels.l3.sortino',
        sharpe: 'risk.levels.l3.sharpe',
        beta: 'risk.levels.l3.beta',
        correlation: 'risk.assetSet.levels.l3.correlation',
        activeReturn: 'risk.levels.l3.activeReturn',
        trackingError: 'risk.levels.l3.trackingError',
        informationRatio: 'risk.levels.l3.informationRatio',
    };

    /**
     * The full name of a column whose title is short (developer's review of 06/10/2026: «se
     * riusciamo ad accorciare "Rendimento medio annuo" [...] nel tooltip mettiamo il nome
     * completo»). The column menu lists it, and the title's tooltip opens with it.
     */
    const FULL_TITLE_KEYS: Partial<Record<ValueColumn, string>> = {
        expectedReturn: 'risk.assetSet.levels.l3.expectedReturn',
    };

    const HELP_KEYS: Record<ValueColumn, string> = {
        weight: 'risk.levels.l3.table.weightHelp',
        volatility: 'risk.assetSet.levels.l3.columnHelp.volatility',
        expectedReturn: 'risk.assetSet.levels.l3.columnHelp.expectedReturn',
        sortino: 'risk.assetSet.levels.l3.columnHelp.sortino',
        sharpe: 'risk.assetSet.levels.l3.columnHelp.sharpe',
        beta: 'risk.assetSet.levels.l3.columnHelp.beta',
        correlation: 'risk.assetSet.levels.l3.columnHelp.correlation',
        activeReturn: 'risk.assetSet.levels.l3.columnHelp.activeReturn',
        trackingError: 'risk.assetSet.levels.l3.columnHelp.trackingError',
        informationRatio: 'risk.assetSet.levels.l3.columnHelp.informationRatio',
    };

    /** The help of a column: Sharpe and Sortino count from the risk-free rate the answers were charged (RN-21), and say so when there is one. */
    function helpKey(id: ValueColumn): string {
        return id === 'sharpe' || id === 'sortino' ? withRateKey(HELP_KEYS[id], riskFreeRate) : HELP_KEYS[id];
    }

    /**
     * What a column's title says when it is explained. Under a year the return has a help of its own (the developer,
     * 30/12/2026), which names the figure itself and stands in place of the usual one: «describes the past, not a
     * forecast» beside «a projection» would contradict it.
     */
    function headerHelp(id: ValueColumn): string {
        if (id === 'expectedReturn' && underAYear) return $t('risk.assetSet.levels.l3.columnHelp.expectedReturnUnderAYear');
        const fullTitleKey = FULL_TITLE_KEYS[id];
        return fullTitleKey ? $t('risk.levels.l3.table.namedHelp', {values: {name: $t(fullTitleKey), help: $t(helpKey(id))}}) : $t(helpKey(id));
    }

    /** The columns a page may leave `undefined` per row: the ratios, measured by a query of their own. */
    const RATIO_COLUMNS: ReadonlySet<ValueColumn> = new Set<ValueColumn>(['sortino', 'sharpe', 'beta', 'correlation', 'activeReturn', 'trackingError', 'informationRatio']);

    /** Measured against the benchmark: on the benchmark's own row they are inapplicable, not missing. */
    const AGAINST_BENCHMARK: ReadonlySet<ValueColumn> = new Set<ValueColumn>(['beta', 'correlation', 'activeReturn', 'trackingError', 'informationRatio']);

    /**
     * A reference row's background, the tint of its dot's role (`colorForRole`: information for the
     * portfolio, warning for the benchmark), styled at the bottom of this file. The table's own
     * hover and the selection still show over it.
     */
    function rowTint(row: T): string {
        const tint = row.role === 'portfolio' ? 'risk-return-row-portfolio' : row.role === 'benchmark' ? 'risk-return-row-benchmark' : '';
        return [tint, row.blank ? 'risk-return-row-absent' : '', row.notHeld ? 'risk-return-row-unheld' : ''].filter(Boolean).join(' ');
    }

    /**
     * The mark before a reference's name: the shape and colour of its dot — a circle for the
     * portfolio, a diamond for the benchmark (developer's review of 06/10/2026) — so the row and
     * the dot are recognisably the same thing. It has no text, so a name read off the cell is
     * still only the name.
     */
    function roleMarkHtml(role: 'portfolio' | 'benchmark'): string {
        const shape = role === 'portfolio' ? 'rounded-full bg-lf-info' : 'rotate-45 bg-lf-warning';
        return `<span aria-hidden="true" class="inline-block h-2.5 w-2.5 shrink-0 ${shape}" data-role-mark="${role}"></span>`;
    }

    /**
     * A reference row's name cell, its mark first. An added row has no asset behind the
     * portfolio's, so no asset id on it, and takes the `-ref-` test ids; a reference that is one of
     * the assets keeps the asset cell's test ids and asset id, as the lab's tests read them.
     */
    function referenceNameHtml(row: T, role: 'portfolio' | 'benchmark'): string {
        const prefix = row.added ? `${cellPrefix}-ref` : cellPrefix;
        const icon = role === 'benchmark' ? assetIcons.get(row.assetId) : undefined;
        const iconHtml = icon ? `<img src="${escapeHtml(icon)}" alt="" class="h-5 w-5 shrink-0 object-contain" data-testid="${prefix}-icon"${assetIconFallbackAttributes(!!icon, getAssetInfo(row.assetId)?.asset_type)} />` : '';
        const assetId = role === 'benchmark' ? ` data-asset-id="${row.assetId}"` : '';
        const reference = row.added ? ` data-reference="${role}"` : '';
        return `<div class="flex min-w-0 items-center gap-2" data-testid="${prefix}-name"${reference}${assetId}>${roleMarkHtml(role)}${iconHtml}<span class="min-w-0 flex-1 text-lf-secondary ${overflowScrollTextClass}">${escapeHtml(row.name)}</span></div>`;
    }

    /**
     * One value column. It sorts by the figure it shows, sign included, so an ascending
     * return puts the losses first; an unmeasured cell stays `null`, which the table always
     * sorts last, and its dash explains itself in a tooltip (`figureCell`).
     */
    function valueColumn(id: ValueColumn, figure: (row: T) => number | null | undefined, text: (value: number) => string): ColumnDef<T> {
        const fullTitleKey = FULL_TITLE_KEYS[id];
        // Measured again once the page's fonts are in: before, the canvas draws the fallback face (RN-09).
        void headerFontsSettled();
        const width = headerWidth($t(TITLE_KEYS[id]), measureHeaderTitle);
        return {
            id,
            header: () => $t(TITLE_KEYS[id]),
            ...(fullTitleKey ? {displayName: () => $t(fullTitleKey)} : {}),
            headerTooltip: () => headerHelp(id),
            type: 'number',
            align: 'right',
            width,
            minWidth: width,
            filterable: false,
            getValue: (row) => (row.sortBy && id in row.sortBy ? row.sortBy[id] : (figure(row) ?? null)),
            cell: (row) => {
                const testId = `${row.added ? `${cellPrefix}-ref` : cellPrefix}-${id}`;
                // Over time: no point that day, so no measure; the weight is a fact of the portfolio and stays.
                if (row.blank && id !== 'weight') {
                    const why = row.blank;
                    return figureCell(`<span class="${VALUE_CLASS}" data-testid="${testId}" data-measured="false" data-absent="true">\u2013</span>`, false, () => why);
                }
                if (id === 'weight' && (row.notHeld || row.weightUnknown)) {
                    const why = row.notHeld ?? row.weightUnknown ?? '';
                    return figureCell(`<span class="${VALUE_CLASS}" data-testid="${testId}" data-measured="false" data-held="${row.notHeld ? 'false' : 'unknown'}">${row.notHeld ? '\u2014' : '\u2013'}</span>`, false, () => why);
                }
                // The lab's D371, and a benchmark the reader holds: the benchmark's own beta and
                // correlation are not missing figures but inapplicable — measured against itself
                // they would be 1 by construction — so its dash says so, in the developer's words.
                if (row.isReference && AGAINST_BENCHMARK.has(id)) {
                    return figureCell(`<span class="${VALUE_CLASS}" data-testid="${testId}" data-measured="false" data-reference="true">\u2014</span>`, false, () => $t('risk.assetSet.levels.l3.referenceItself'));
                }
                // A benchmark nobody holds has no weight in the portfolio, and its dash says that.
                if (id === 'weight' && row.added && row.role === 'benchmark') {
                    return figureCell(`<span class="${VALUE_CLASS}" data-testid="${testId}" data-measured="false" data-held="false">\u2014</span>`, false, () => $t('risk.levels.l3.table.notHeld'));
                }
                const raw = figure(row);
                // `undefined`: not calculated here at all — a plain dash, with no tooltip to claim a
                // measurement was attempted (developer's review of 06/10/2026: «togli il tooltip»).
                // Since Risk's k6 the backend sends every per-holding ratio, so this is left for an
                // answer that predates those fields; a holding k6 could not measure is `null`.
                if (raw === undefined && RATIO_COLUMNS.has(id)) {
                    return {type: 'html', html: `<span class="${VALUE_CLASS}" data-testid="${testId}" data-measured="false" data-calculated="false">\u2014</span>`};
                }
                const value = raw ?? null;
                // D-24: a measured figure moves from its old value to the new one; a blank stays the dash that explains itself
                if (value !== null) return {type: 'custom', component: TweenedCell, props: {value, format: text, jumpKey: `${rowIdOf(row)}|${id}|${row.stamp ?? ''}`, testId, class: VALUE_CLASS, attributes: {'data-measured': 'true'}}};
                return figureCell(`<span class="${VALUE_CLASS}" data-testid="${testId}" data-measured="${value !== null}">${value === null ? '\u2014' : text(value)}</span>`, value !== null, () => $t('risk.assetSet.levels.blankNote'));
            },
        };
    }

    /**
     * The lab's asset column (`assetSetTable`: not pinned, so the names scroll with their figures —
     * developer's review of 06/10/2026, «non li volevo fissi»), whose cell a reference row replaces
     * with its own.
     */
    let nameColumn = $derived.by<ColumnDef<T>>(() => {
        const base = assetNameColumn<T>(
            () => $t('risk.assetSet.levels.asset'),
            () => assetIcons,
            cellPrefix,
        );
        return {...base, cell: (row: T) => (row.role ? {type: 'html', html: referenceNameHtml(row, row.role)} : base.cell(row))};
    });

    let columns = $derived<ColumnDef<T>[]>([
        nameColumn,
        ...(capabilities.weight
            ? [
                  valueColumn(
                      'weight',
                      (row) => row.weight,
                      (value) => formatShare(value, 1),
                  ),
              ]
            : []),
        valueColumn('volatility', (row) => row.volatility, volatilityText),
        valueColumn('expectedReturn', (row) => row.expectedReturn, returnText),
        ...(capabilities.ratios ? [valueColumn('sortino', (row) => row.sortino, formatRatio), valueColumn('sharpe', (row) => row.sharpe, formatRatio)] : []),
        // Beta and correlation need a benchmark, so their columns exist only where one applies.
        ...(capabilities.benchmark ? [valueColumn('beta', (row) => row.beta, formatRatio), valueColumn('correlation', (row) => row.correlation, formatRatio)] : []),
        // CF-6b: each row against that benchmark — the difference over the period in points, the tracking error and the
        // information ratio, both annualized. The lab's only (`relative`): a portfolio's holdings carry no such figures.
        ...(capabilities.benchmark && capabilities.relative ? [valueColumn('activeReturn', (row) => row.activeReturn, formatPoints), valueColumn('trackingError', (row) => row.trackingError, volatilityText), valueColumn('informationRatio', (row) => row.informationRatio, formatRatio)] : []),
    ]);

    let selectedRowId = $state<string | null>(null);
    /** The selected row's dot (`pointIdOf`), so the chart marks what the table selected. */
    let selectedPointId = $derived.by(() => {
        if (selectedRowId === null) return null;
        const row = rows.find((candidate) => rowIdOf(candidate) === selectedRowId);
        return row ? pointIdOf(row) : null;
    });

    /**
     * A dot selects its row (`rowIdForPoint`); a dot with no row selects nothing. The table pages (B8), so the row may be on
     * another page: the table goes there first, without scrolling (the chart that was clicked sits under the table, and the view
     * must stay on it, D-B8b) and without its own highlight (the selection marks the row). Clicking the selected dot again only
     * deselects it: nothing to go to.
     */
    function selectFromPoint(pointId: string): void {
        const rowId = rowIdForPoint(pointId, rows);
        if (rowId === null) return;
        if (selectedRowId !== rowId) tableRef?.navigateToRowId(rowId, {scroll: false, highlight: false});
        tableRef?.toggleRowSelectionById(rowId);
    }

    let tableWrapper: HTMLDivElement | undefined = $state();

    // The cells are HTML strings, so the name spans are reached through the wrapper; the scan
    // re-attaches whenever the table re-renders its rows.
    $effect(() => {
        if (!tableWrapper) return;
        return attachOverflowMarqueeToDescendants(tableWrapper);
    });
</script>

<div class="space-y-4">
    {#if title}
        <h4 class="text-sm font-medium text-lf-secondary" data-testid="{testIdPrefix}-title">{title}</h4>
    {/if}

    <div bind:this={tableWrapper} class="risk-return-table" data-testid="{testIdPrefix}-table" data-row-count={assetRowCount} data-reference-count={addedRowCount}>
        <!-- Drawn again once the page's fonts are in (RN-09), as L1°'s table: DataTable takes its column widths
             when it is created. Once, at most. -->
        {#key headerFontsSettled()}
            <DataTable
                bind:this={tableRef}
                data={orderedRows}
                {columns}
                getRowId={rowIdOf}
                getRowClass={rowTint}
                {storageKey}
                enableSelection={true}
                selectionMode="single"
                onSelectionChange={(ids) => (selectedRowId = ids.length > 0 ? ids[0] : null)}
                enableActions={false}
                enableColumnFilters={false}
                defaultPageSize={RISK_PAGE_SIZE}
                pageSizeOptions={RISK_PAGE_SIZES}
                enableContextMenu={false}
            />
        {/key}
    </div>

    {#if afterTable}
        {@render afterTable()}
    {/if}

    {#if bars && hasScatter}
        <RiskBarsBeside {bars} {chart} chartHeight={height} />
    {:else if bars}
        <div>{@render bars()}</div>
    {:else if hasScatter}
        {@render chart()}
    {/if}
</div>

{#snippet chart()}
    <div data-testid="{testIdPrefix}-risk-return">
        {#if chartTitle}
            <h4 class="mb-2 text-sm font-semibold text-lf-secondary" data-testid="{testIdPrefix}-chart-title">{chartTitle}</h4>
        {/if}
        <ScatterChart points={trajectory ? undefined : points} {trajectory} {labels} {height} testId="{testIdPrefix}-scatter" emptyLabel={$t('risk.states.unavailable')} selectedId={selectedPointId} onpointclick={selectFromPoint} />
        {@render afterChart?.()}
        <!-- One idea per line, one under the other (developer's review of 05/10/2026: the
             paragraph was right but read as a wall), each said only where it applies
             (`riskReturnNotes`). The axis title alone cannot carry the return's line: on a
             very volatile asset the average return and the one actually lived through differ
             by tens of percentage points, and a reader seeing "-11%" beside a coin that halved
             will not guess that the word "average" was the warning — so the warning is the
             part in bold. -->
        <ul class="mt-1 space-y-0.5 text-xs text-lf-muted" data-testid="{testIdPrefix}-scatter-note">
            {@render notesLead?.()}
            {#each notes as note (note)}
                {#if note === 'outside'}
                    <li data-testid="{testIdPrefix}-scatter-outside">
                        {$t('risk.levels.l3.scatter.notes.outside')}
                        {#if outsideShown.cash}
                            <span data-testid="{testIdPrefix}-scatter-cash"><span aria-hidden="true">💰</span> {$t('risk.levels.l3.scatter.notes.outsideCash', {values: {share: formatShare(outside?.cash, 0)}})}</span>
                        {/if}
                        {#if outsideShown.cash && outsideShown.unpriced}<span aria-hidden="true">·</span>{/if}
                        {#if outsideShown.unpriced}
                            <span data-testid="{testIdPrefix}-scatter-unpriced"><span aria-hidden="true">🏷️</span> {$t('risk.levels.l3.scatter.notes.outsideUnpriced', {values: {share: formatShare(outside?.unpriced, 0)}})}</span>
                        {/if}
                        {#if outsideShown.sold}
                            {#if outsideShown.cash || outsideShown.unpriced}<span aria-hidden="true">·</span>{/if}
                            <span data-testid="{testIdPrefix}-scatter-sold"><span aria-hidden="true">📤</span> {$t('risk.levels.l3.scatter.notes.outsideSold', {values: {share: formatShare(outside?.sold, 0)}})}</span>
                        {/if}
                    </li>
                {:else if note === 'above'}
                    <li>{$t('risk.levels.l3.scatter.notes.above')}</li>
                {:else if note === 'return'}
                    <li>{$t('risk.levels.l3.scatter.notes.expected')} <strong class="font-semibold text-lf-secondary">{$t('risk.levels.l3.scatter.notes.expectedWarning')}</strong></li>
                {:else if note === 'priceOnly'}
                    <li data-testid="{testIdPrefix}-scatter-price-only">{$t('risk.levels.l3.scatter.notes.priceOnly')}</li>
                {:else if note === 'line'}
                    <li class="flex items-start gap-1" data-testid="{testIdPrefix}-scatter-line" data-anchor={lineAnchor}>
                        <span>{lineNote ?? $t(lineAnchor === 'benchmark' ? 'risk.levels.l3.scatter.notes.lineBenchmark' : 'risk.levels.l3.scatter.notes.line')}</span>
                        <DocsLink path="financial-theory/technical-analysis/risk-metrics/benchmark-selection/#the-risk-return-line" label={$t('risk.levels.l3.scatter.notes.lineDocs')} size={12} testId="{testIdPrefix}-scatter-line-docs" />
                    </li>
                {:else if note === 'size'}
                    <li>{$t('risk.levels.l3.scatter.notes.size')}</li>
                {/if}
            {/each}
            {@render notesTail?.()}
        </ul>
    </div>
{/snippet}

<style>
    /*
     * The table paints every row in the card's colour (`DataTableRow`: `tbody tr`, scoped), so a
     * utility class on the row loses and a reference row looked like any other (developer's review
     * of 06/10/2026). These selectors carry 0,2,4, above it. Only `background-color`: the tint is
     * opaque, and the table's own hover, an image layer of the same row (`--dt-row-tint`), stays over
     * it. The tints are of the dots' roles (`colorForRole`): information for the portfolio, warning
     * for the benchmark.
     */
    :global(div.risk-return-table table tbody tr.risk-return-row-portfolio) {
        background-color: var(--lf-info-soft);
    }

    :global(div.risk-return-table table tbody tr.risk-return-row-benchmark) {
        background-color: var(--lf-warning-soft);
    }

    /*
     * The selected row: the table's green, lighter (developer's review of 06/10/2026: «la riga
     * selezionata verde va bene, ma serve sia più trasparente»). 0,3,4 here, above the table's own
     * selection (0,3,2) — for this table only.
     */
    :global(div.risk-return-table table tbody tr.clickable.selected) {
        background: var(--lf-selected);
    }

    /* Over time: a subject absent that day fades to the muted text, which keeps its contrast; not held reads in italics. */
    :global(div.risk-return-table table tbody tr.risk-return-row-absent td span) {
        color: var(--lf-text-muted);
    }

    /* On the selection tint the muted text falls under 4.5:1 (design system, rule 5): there it fades to the secondary. */
    :global(div.risk-return-table table tbody tr.risk-return-row-absent.selected td span) {
        color: var(--lf-text-secondary);
    }

    :global(div.risk-return-table table tbody tr.risk-return-row-unheld [data-asset-id]) {
        font-style: italic;
    }
</style>
