<script generics="T" lang="ts">
    /**
     * DataTable — the content of one data-column header (`th.th-data`): the sort button, the header HTML with its help
     * (`pressable`, 85 BTN-9), the column's action (`headerAction`, 66 TL-19), the filter button with its popover, the
     * resize handle.
     *
     * Cut out of `DataTable.svelte` (release 1.3, Y2). The `th` and everything structural stay in the parent, and
     * so do the state, the effects and the handlers: they arrive as props under their parent names, so the markup
     * moved verbatim. `openFilterColumnId` is bound: the parent owns it. The help's gestures are `pressable`'s, which
     * cleans up after itself.
     */
    import {_} from 'svelte-i18n';
    import {ChevronDown, ChevronsUpDown, ChevronUp, Filter} from 'lucide-svelte';
    import {pressable} from '$lib/components/ui/button/pressable.svelte';
    import Button from '$lib/components/ui/button/Button.svelte';
    import DataTableColumnFilter from './DataTableColumnFilter.svelte';
    import type {ColumnDef, FilterValue, HeaderAction, SortState} from './types';
    import {getColumnMinMax, getCurrencyMinMaxByCode, getCurrencyOptions, getEnumOptionsWithCounts, getMultiEnumOptions, getMultiEnumOptionsWithCounts} from './dataTableLogic';

    interface Props {
        column: ColumnDef<T>;
        sortDir: SortState['direction'] | null | undefined;
        hasFilter: boolean;
        enableSorting: boolean;
        enableColumnFilters: boolean;
        enableColumnResize: boolean;
        resizing: {columnId: string} | null;
        columnFilters: Record<string, FilterValue>;
        data: T[];
        boundaryData: T[];
        openFilterColumnId: string | null;
        toggleSort: (columnId: string) => void;
        applyColumnFilter: (columnId: string, filter: FilterValue | null) => void;
        startResize: (columnId: string, event: PointerEvent) => void;
    }

    let {column, sortDir, hasFilter, enableSorting, enableColumnFilters, enableColumnResize, resizing, columnFilters, data, boundaryData, openFilterColumnId = $bindable(), toggleSort, applyColumnFilter, startResize}: Props = $props();

    /** The filter button: the anchor of the fixed-position filter popover. */
    let filterBtn = $state<HTMLButtonElement | null>(null);

    /** Empty currency min/max map — extracted to avoid generic syntax `<string, …>` in
     *  Svelte template `{@const}` blocks where `<` is parsed as an HTML tag. */
    const EMPTY_CURRENCY_MIN_MAX: Map<string, {min: number; max: number}> = new Map();

    function getColumnLabel(col: ColumnDef<T>): string {
        return typeof col.header === 'function' ? col.header() : col.header;
    }

    function getColumnHeaderHtml(col: ColumnDef<T>): string | null {
        if (!col.headerHtml) return null;
        return typeof col.headerHtml === 'function' ? col.headerHtml() : col.headerHtml;
    }

    function getColumnTooltip(col: ColumnDef<T>): string | null {
        if (!col.headerTooltip) return null;
        return typeof col.headerTooltip === 'function' ? col.headerTooltip() : col.headerTooltip;
    }

    function getHeaderAction(col: ColumnDef<T>): HeaderAction | null {
        if (!col.headerAction) return null;
        return typeof col.headerAction === 'function' ? col.headerAction() : col.headerAction;
    }

    function getColumnTooltipUrl(col: ColumnDef<T>): string | null {
        if (!col.headerTooltipUrl) return null;
        return typeof col.headerTooltipUrl === 'function' ? col.headerTooltipUrl() : col.headerTooltipUrl;
    }

    let sortable = $derived(column.sortable !== false && enableSorting);
    let tooltipText = $derived(getColumnTooltip(column));
    let tooltipUrl = $derived(getColumnTooltipUrl(column));

    function openGuide() {
        if (tooltipUrl) window.open(tooltipUrl, '_blank', 'noopener,noreferrer');
    }

    /** The title is in view when it is neither cut by its cell nor wider than it: then the help needs no name line. */
    function headerTextInView(button: HTMLElement): boolean {
        const text = button.querySelector('.header-text');
        const cell = button.closest('th');
        if (!text) return true;
        if (text.scrollWidth > text.clientWidth + 1) return false;
        return !cell || text.getBoundingClientRect().right <= cell.getBoundingClientRect().right + 1;
    }
</script>

<div class="header-content" style={column.align === 'center' ? 'justify-content:center' : column.align === 'right' ? 'justify-content:flex-end' : ''}>
    {#snippet headerLabel()}
        {#if getColumnHeaderHtml(column)}
            <span class="header-text">{@html getColumnHeaderHtml(column)}</span>
        {:else}
            <span class="header-text">{getColumnLabel(column)}</span>
        {/if}
        {#if sortable}
            <span class="sort-icon">
                {#if sortDir === 'asc'}
                    <ChevronUp size={14} />
                {:else if sortDir === 'desc'}
                    <ChevronDown size={14} />
                {:else}
                    <ChevronsUpDown size={14} />
                {/if}
            </span>
        {/if}
    {/snippet}
    {#if tooltipText}
        <!-- The help sits on the title (85 BTN-9, R2 and R1): no ⓘ, no dots in a head. Sortable: the click sorts, a
             resting mouse and a long press explain. Not sortable: the click, a tap or Enter open and close the help,
             a long press opens the guide. A guide ends the help with a link; Shift+Enter opens it. -->
        <button
            type="button"
            class="header-sort-btn"
            class:explain-only={!sortable}
            data-testid="dt-sort-{column.id}"
            onclick={() => {
                if (sortable) toggleSort(column.id);
            }}
            use:pressable={{
                label: getColumnLabel(column),
                help: tooltipText,
                math: tooltipText.includes('$'),
                wordVisible: headerTextInView,
                explainOnly: !sortable,
                guide: tooltipUrl ? {href: tooltipUrl, label: $_('common.guide')} : undefined,
                onlongpress: !sortable && tooltipUrl ? openGuide : undefined,
            }}
        >
            {@render headerLabel()}
        </button>
    {:else}
        <button type="button" class="header-sort-btn" data-testid="dt-sort-{column.id}" onclick={() => toggleSort(column.id)} disabled={!sortable}>
            {@render headerLabel()}
        </button>
    {/if}

    <!-- The column's action (66 TL-19): outside the sort button, so a click never sorts. -->
    {#if getHeaderAction(column)}
        {@const action = getHeaderAction(column)!}
        <Button variant="ghost" size="xs" display="icon" label={action.label} icon={action.icon} onclick={() => action.onClick()} data-testid={`dt-header-action-${column.id}`} data-state={action.state} />
    {/if}

    <!-- Filter button -->
    {#if column.filterable !== false && enableColumnFilters}
        <button bind:this={filterBtn} type="button" class="filter-btn" class:active={hasFilter} onclick={() => (openFilterColumnId = openFilterColumnId === column.id ? null : column.id)} data-testid={`col-filter-trigger-${column.id}`}>
            <Filter size={12} />
        </button>
    {/if}

    <!-- Resize handle -->
    {#if column.resizable !== false && enableColumnResize}
        <!-- svelte-ignore a11y_no_static_element_interactions -->
        <span class="resize-handle" class:resizing={resizing?.columnId === column.id} onpointerdown={(e) => startResize(column.id, e)}></span>
    {/if}

    <!-- Filter popover -->
    {#if openFilterColumnId === column.id}
        {@const minMax = column.type === 'number' || column.type === 'size' ? getColumnMinMax(column, boundaryData) : {min: 0, max: 100}}
        {@const dynamicEnumOptions = column.type === 'multi-enum' ? (column.enumOptions && column.enumOptions.length > 0 ? getMultiEnumOptionsWithCounts(column, data) : getMultiEnumOptions(column, data)) : column.type === 'enum' ? getEnumOptionsWithCounts(column, data) : (column.enumOptions ?? [])}
        {@const currencyOptions = column.type === 'currency-stack' ? (column.currencyOptions ?? getCurrencyOptions(column, data)) : []}
        {@const currencyMinMaxByCode = column.type === 'currency-stack' ? getCurrencyMinMaxByCode(column, boundaryData) : EMPTY_CURRENCY_MIN_MAX}
        <DataTableColumnFilter
            type={column.type}
            enumOptions={dynamicEnumOptions}
            {currencyOptions}
            {currencyMinMaxByCode}
            numberMin={minMax.min}
            numberMax={minMax.max}
            integerOnly={column.integerOnly ?? false}
            initialValue={columnFilters[column.id]}
            onApply={(filter) => applyColumnFilter(column.id, filter)}
            onClose={() => (openFilterColumnId = null)}
            anchorElement={filterBtn}
        />
    {/if}
</div>

<style>
    .header-content {
        display: flex;
        align-items: center;
        gap: 0.25rem;
    }

    .header-sort-btn {
        display: flex;
        align-items: center;
        gap: 0.25rem;
        background: none;
        border: none;
        padding: 0;
        color: inherit;
        font: inherit;
        cursor: pointer;
    }

    .header-sort-btn:disabled,
    .header-sort-btn.explain-only {
        cursor: default;
    }

    .sort-icon {
        display: flex;
        color: var(--lf-text-muted);
    }

    /* The same rules as the "show selected only" button of DataTable.svelte's selection header, which keeps its own copy. */
    .filter-btn {
        display: flex;
        align-items: center;
        justify-content: center;
        width: 20px;
        height: 20px;
        border: none;
        border-radius: 4px;
        background: transparent;
        color: var(--lf-text-muted);
        cursor: pointer;
        transition: all 0.15s;
    }

    .filter-btn:hover {
        background: var(--lf-surface-neutral);
        color: var(--lf-text-primary);
    }

    .filter-btn.active {
        background: var(--lf-checked);
        color: var(--lf-on-checked);
    }

    .resize-handle {
        position: absolute;
        right: 0;
        top: 0;
        bottom: 0;
        width: 6px;
        background: transparent;
        cursor: col-resize;
        /* A finger dragging the handle resizes the column instead of panning the table (D-Y18). */
        touch-action: none;
        opacity: 0;
        transition: opacity 0.15s;
        z-index: 5;
    }

    /* The th belongs to DataTable.svelte: its hover reaches the handle through :global. */
    :global(th:hover) .resize-handle {
        opacity: 1;
        background: var(--lf-border-input);
    }

    .resize-handle.resizing,
    .resize-handle:active {
        opacity: 1;
        background: var(--lf-checked);
    }
</style>
