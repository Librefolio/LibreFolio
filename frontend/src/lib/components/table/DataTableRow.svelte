<!--
  DataTableRow — one row of a DataTable's body (FS-E11): its cells (the tick, the data, the ⋮) and, under it, the row's
  detail when the caller opens one (`rowDetail`). The table owns the state; the row draws it and hands every gesture back
  through `table`, the one object the table builds for all of its rows.

  Its styles are the rules of the body's rows and cells. The same cell rules are written in DataTable.svelte for the
  cells of the foot and of the loading and empty rows: a scoped style reaches only its own component's elements.
  `DataTable.cellRules.test.ts` keeps the two copies equal.
-->
<script lang="ts" module>
    import type {CellContext, ColumnDef, DataTableProps, RowAction} from './types';

    /** What every row of a table reads from it: the table builds it once, with getters, so it stays live. */
    export interface DataTableRowContext<T> {
        readonly selectionMode: 'multi' | 'single' | 'none';
        readonly visibleColumns: ColumnDef<T>[];
        readonly showActionsColumn: boolean;
        readonly stickyActions: boolean;
        readonly actionsLabel: string;
        readonly focusableRows: boolean;
        /** The row is clickable: a single choice, or the caller listens to the click. */
        readonly clickable: boolean;
        readonly isRowSelectable: DataTableProps<T>['isRowSelectable'];
        readonly getRowSelectionState: DataTableProps<T>['getRowSelectionState'];
        readonly disabledRowTooltip: DataTableProps<T>['disabledRowTooltip'];
        readonly getRowClass: DataTableProps<T>['getRowClass'];
        readonly getRowStyle: DataTableProps<T>['getRowStyle'];
        readonly getRowHref: DataTableProps<T>['getRowHref'];
        readonly rowDetail: DataTableProps<T>['rowDetail'];
        /** The id of the row whose menu is open from its ⋮, or null. */
        readonly menuRowId: string | null;
        /** The number of columns, the tick and the ⋮ included: the span of a cell across the row. */
        readonly columnCount: number;
        cellContextOf: (column: ColumnDef<T>) => CellContext | undefined;
        visibleRowActions: (row: T) => RowAction<T>[];
        /** A click, or Enter and Space on a focusable row: the row is chosen. */
        activate: (row: T) => void;
        doubleClick: (row: T) => void;
        toggleSelection: (rowId: string) => void;
        openMenu: (row: T, anchor: HTMLElement) => void;
        mouseDown: (event: MouseEvent) => void;
        contextMenu: (row: T, event: MouseEvent) => void;
        touchStart: (row: T, event: TouchEvent) => void;
        touchMove: (event: TouchEvent) => void;
        touchEnd: () => void;
    }
</script>

<script generics="T" lang="ts">
    import {t} from '$lib/i18n';
    import {Ban, MoreVertical} from 'lucide-svelte';
    import Tooltip from '$lib/components/ui/feedback/Tooltip.svelte';
    import Button from '$lib/components/ui/button/Button.svelte';
    import DataTableCellContent from './DataTableCellContent.svelte';
    import DataTableCheckbox from './DataTableCheckbox.svelte';

    interface Props {
        row: T;
        rowId: string;
        selected: boolean;
        highlighted: boolean;
        table: DataTableRowContext<T>;
    }

    let {row, rowId, selected, highlighted, table}: Props = $props();

    let visibleRowActions = $derived(table.visibleRowActions(row));
</script>

<!-- svelte-ignore a11y_no_noninteractive_tabindex, a11y_no_noninteractive_element_interactions (focusableRows: the row is a choice, PF-D24) -->
<tr
    data-row-id={rowId}
    data-selected={selected ? 'true' : 'false'}
    data-highlighted={highlighted ? 'true' : 'false'}
    class="{selected ? 'selected' : ''} {table.clickable ? 'clickable' : ''} {highlighted ? 'highlighted' : ''} {table.getRowClass?.(row) ?? ''}"
    style={table.getRowStyle?.(row) ?? ''}
    tabindex={table.focusableRows ? 0 : undefined}
    onclick={() => table.activate(row)}
    onkeydown={(e) => {
        // Only on the row itself: Enter on a button inside it is that button's.
        if (!table.focusableRows || e.target !== e.currentTarget || (e.key !== 'Enter' && e.key !== ' ')) return;
        e.preventDefault();
        table.activate(row);
    }}
    ondblclick={() => table.doubleClick(row)}
    onauxclick={(e) => {
        if (e.button === 1 && table.getRowHref) {
            const href = table.getRowHref(row);
            if (href) window.open(href, '_blank');
        }
    }}
    onmousedowncapture={table.mouseDown}
    oncontextmenu={(e) => table.contextMenu(row, e)}
    ontouchstartcapture={(e) => table.touchStart(row, e)}
    ontouchmovecapture={table.touchMove}
    ontouchendcapture={table.touchEnd}
    ontouchcancelcapture={table.touchEnd}
>
    <!-- Selection cell (multi mode only - shows checkboxes) -->
    {#if table.selectionMode === 'multi'}
        <td class="td-fixed td-select" data-testid="dt-select-cell-{rowId}">
            <div class="flex items-center justify-center gap-1">
                {#if !table.isRowSelectable || table.isRowSelectable(row)}
                    {@const rowPartial = !selected && table.getRowSelectionState?.(row) === 'partial'}
                    <DataTableCheckbox
                        state={selected ? 'checked' : rowPartial ? 'partial' : 'unchecked'}
                        label={$t('table.selectRow')}
                        testid="dt-row-checkbox-{rowId}"
                        onclick={(e) => {
                            e.stopPropagation();
                            table.toggleSelection(rowId);
                        }}
                    />
                {:else}
                    {@const dTooltip = table.disabledRowTooltip?.(row) ?? null}
                    {#if dTooltip}
                        <Tooltip html={dTooltip} label={$t('table.rowNotSelectable')} position="right" maxWidth="280px">
                            <span class="disabled-select-icon"><Ban size={16} /></span>
                        </Tooltip>
                    {:else}
                        <div style="width:28px"></div>
                    {/if}
                {/if}
                <!-- Invisible spacer matching filter button width for alignment -->
                <div class="invisible" style="width:20px" aria-hidden="true"></div>
            </div>
        </td>
    {/if}

    <!-- Data cells, keyed by the column: a hidden or moved column takes its cells with it. -->
    {#each table.visibleColumns as column (column.id)}
        {@const cellContent = column.cell(row, table.cellContextOf(column))}
        <td class="td-data" class:td-fixed={column.pinned != null} class:td-pinned-right={column.pinned === 'right'} style="{column.pinned === 'left' ? 'left: 0;' : column.pinned === 'right' ? 'right: 0;' : ''}{column.align ? ` text-align: ${column.align};` : ''}" data-column-id={column.id}>
            <DataTableCellContent {cellContent} />
        </td>
    {/each}

    <!-- Actions cell -->
    {#if table.showActionsColumn}
        <td class="{table.stickyActions ? 'td-fixed' : ''} td-actions" data-testid="dt-actions-cell-{rowId}">
            <div class="actions-row">
                {#if visibleRowActions.length > 0}
                    <!-- D11: the row's menu. The menu is the table's ContextMenu, so the
                         popup is said by hand, `aria-expanded` always defined. `dense`: a
                         ⋮ per row, one above the other. `row-actions-btn` is a marker: the
                         keyboard's context menu finds the ⋮ by it. -->
                    <Button
                        variant="ghost"
                        size="sm"
                        display="icon"
                        pill
                        dense
                        icon={MoreVertical}
                        label={table.actionsLabel}
                        class="row-actions-btn"
                        aria-haspopup="menu"
                        aria-expanded={table.menuRowId === rowId ? 'true' : 'false'}
                        data-testid="row-actions-{rowId}"
                        onclick={(e) => {
                            e.preventDefault();
                            e.stopPropagation();
                            table.openMenu(row, e.currentTarget as HTMLElement);
                        }}
                    />
                {/if}
            </div>
        </td>
    {/if}
</tr>
{#if table.rowDetail?.open(row)}
    <tr class="dt-row-detail" data-testid="dt-row-detail-{rowId}">
        <td colspan={table.columnCount}>{@render table.rowDetail.content(row)}</td>
    </tr>
{/if}

<style>
    /* Body. A row paints its base, `--dt-row-base` (the card, unless a row class says another opaque role), and, over it,
       the tint of its state, `--dt-row-tint`, as one image layer: whatever its tint, the row is opaque, so a fixed cell (`background: inherit`) shows what the other cells of its row show
       and hides what scrolls under it. A translucent tint is the selection's: it is composited by the browser, over the
       card, from the role itself. A list that tints its own rows sets `--dt-row-tint`, never the row's background
       (AssetTable). Registered, so that a change of state fades and the highlight pulses.
       The rows are this component's; the `tbody` they sit in is the table's, named `:global` so that every rule keeps
       the specificity it had when the rows were drawn by DataTable.svelte (a type selector more than the bare rule). */
    @property --dt-row-tint {
        syntax: '<color>';
        inherits: true;
        initial-value: transparent;
    }

    /* A finger on a row: no text selection and no iOS callout (see `touchOnMenuRow`); a field keeps both. */
    :global(tbody.dt-touching) tr {
        -webkit-user-select: none;
        user-select: none;
        -webkit-touch-callout: none;
    }

    :global(tbody.dt-touching) tr :global(:is(input, textarea, [contenteditable]:not([contenteditable='false']))) {
        -webkit-user-select: text;
        user-select: text;
        -webkit-touch-callout: default;
    }

    :global(tbody) tr {
        --dt-row-base: var(--lf-surface-card);
        --dt-row-tint: transparent;
        background: linear-gradient(var(--dt-row-tint), var(--dt-row-tint)) var(--dt-row-base);
        transition: --dt-row-tint 0.15s;
    }

    /* A coupon of the page's period (getRowClass of the coupon tables): the background the period has in the chart, under
       every state of the row and never in its place (GR-D37). */
    :global(tbody) tr.row-in-period {
        --dt-row-base: var(--lf-period);
    }

    :global(tbody) tr:hover {
        --dt-row-tint: var(--lf-surface-hover);
    }

    :global(tbody) tr.selected {
        --dt-row-tint: var(--lf-selected);
    }

    :global(tbody) tr.clickable {
        cursor: pointer;
    }

    :global(tbody) tr.clickable:hover {
        --dt-row-tint: color-mix(in oklab, var(--lf-selected) 50%, transparent);
    }

    :global(tbody) tr.clickable.selected {
        --dt-row-tint: var(--lf-selected);
    }

    /* Row whose lot-analysis panel is currently open (F9): the steady selection tint, no pulse (persistent
       state, not a navigation flash) */
    :global(tbody) tr.row-analyzed {
        --dt-row-tint: var(--lf-selected);
    }

    :global(tbody) tr.row-analyzed:hover {
        --dt-row-tint: color-mix(in oklab, var(--lf-checked) 20%, transparent);
    }

    @keyframes pulse-highlight {
        0%,
        100% {
            --dt-row-tint: var(--lf-selected);
        }
        50% {
            --dt-row-tint: color-mix(in oklab, var(--lf-checked) 20%, transparent);
        }
    }

    /* Highlighted row (navigateToRowId): the selection tint, pulsing three times on a deeper one. It wins over every
       other state, the pointer included, by coming last at the same specificity: an `!important` beats an animation,
       and stopped this pulse from its introduction (12/07/2026) to 19/10/2026. */
    :global(tbody) tr.highlighted,
    :global(tbody) tr.highlighted:hover {
        --dt-row-tint: var(--lf-selected);
    }

    :global(tbody) tr.highlighted {
        animation: pulse-highlight 0.6s ease-in-out 3;
    }

    /* A row reached by the keyboard (focusableRows): the focus ring drawn inside the row, meant to stay clear of a fixed
       cell (not checked by eye yet: the coupon tables, its first users, have none). */
    :global(tbody) tr:focus-visible {
        outline: 2px solid var(--lf-focus);
        outline-offset: -2px;
    }

    :global(tr.highlighted) td {
        border-bottom-color: color-mix(in oklab, var(--lf-checked) 20%, transparent);
    }

    /* On the selection tint the muted text falls under 4.5:1 (design system, rule 5; TC-15): inside a selected,
       highlighted or analyzed row, a muted caption, a cell's own or one an HtmlCell writes, turns secondary. So does it
       under the pointer on a row of the period, whose base is darker than the card. */
    :global(tbody) tr.row-in-period:hover :global(.text-lf-muted),
    :global(tbody) tr.selected :global(.text-lf-muted),
    :global(tbody) tr.highlighted :global(.text-lf-muted),
    :global(tbody) tr.row-analyzed :global(.text-lf-muted) {
        color: var(--lf-text-secondary);
    }

    @media (prefers-reduced-motion: reduce) {
        :global(tbody) tr.highlighted {
            animation: none;
        }
    }

    /* The cells (the same rules as DataTable.svelte's, for the foot). */
    td {
        padding: 0.625rem 0.5rem;
        font-size: 0.875rem;
        color: var(--lf-text-primary);
        border-bottom: 1px solid var(--lf-border-subtle);
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
        max-width: 0;
    }

    .td-data {
        word-break: break-word;
    }

    /* Allow SimpleSelect dropdown to overflow outside td */
    td:has(:global(.cell-editable-select-wrapper)) {
        overflow: visible;
    }

    /* Ensure table rows with open SimpleSelect dropdown are on top */
    :global(tbody) tr:has(:global(.cell-editable-select-wrapper)) {
        position: relative;
        z-index: 1;
    }

    /* When dropdown is actually open (focus-within), bump z-index above sibling rows */
    :global(tbody) tr:focus-within {
        z-index: 10;
    }

    /* The row's two layers, base and tint, so the cell is opaque and the same colour as its row (see «Body»). */
    .td-fixed {
        position: sticky;
        z-index: 5;
        background: inherit;
    }

    .td-pinned-right {
        right: 0;
    }

    .td-select {
        left: 0;
        text-align: center;
        max-width: none;
    }

    .td-actions {
        right: 0;
        max-width: none;
        white-space: normal;
    }

    .disabled-select-icon {
        display: flex;
        align-items: center;
        justify-content: center;
        width: 24px;
        height: 24px;
        margin: 0 auto;
        color: var(--lf-danger);
        opacity: 0.7;
    }

    /* Actions */
    .actions-row {
        display: flex;
        justify-content: center;
    }

    /* Phones: the pinned selection and actions columns scroll with the table, header and cells alike (D-Y17, C-38).
       Each selector is one class more specific than the pin it undoes. */
    @media (max-width: 768px) {
        :global(.datatable) .td-select,
        :global(.datatable) .td-actions {
            position: static;
        }
    }

    /* Row status classes (used via getRowClass prop) */
    /* A deleted row fades its content, never its background (TC-21): a translucent cell let the content scrolling under
       a fixed cell show through. The cell is opaque, the danger tint at the strength the old 0.55 opacity gave it over
       the card; a veil of that background at 45 % over the content fades it as before, and lets the pointer through. */
    :global(tr.row-deleted) td {
        --dt-deleted-bg: color-mix(in srgb, var(--lf-danger-soft) 55%, var(--lf-surface-card));
        background: var(--dt-deleted-bg) !important;
    }

    :global(tr.row-deleted) td:not(.td-fixed) {
        position: relative;
    }

    :global(tr.row-deleted) td::after {
        content: '';
        position: absolute;
        inset: 0;
        background: color-mix(in srgb, var(--dt-deleted-bg) 45%, transparent);
        pointer-events: none;
    }

    /* Phones unpin the selection and actions cells (`position: static`): the veil needs its cell positioned there too. */
    @media (max-width: 768px) {
        :global(tr.row-deleted) td.td-fixed {
            position: relative;
        }
    }

    :global(tr.row-edited) td {
        background: var(--lf-info-soft) !important;
    }

    :global(tr.row-appended) td {
        background: var(--lf-success-soft) !important;
    }

    :global(tr.row-todo-blocker) td {
        background: var(--lf-danger-soft) !important;
    }

    :global(tr.row-stale) td {
        /* The warning tint, deeper with the stale days: --stale-opacity runs 0.04–0.4 (DataEditor), so the row
           reaches the whole tint at 0.4. */
        background: color-mix(in oklab, var(--lf-warning-soft) calc(var(--stale-opacity, 0.04) * 250%), transparent) !important;
    }
</style>
