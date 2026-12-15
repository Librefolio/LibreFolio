<!--
  DataTableOffscreenRows — rows of a table drawn where nobody sees them, to be read as text (85 BTN-0d, «Copy rows»): the
  selected rows of other pages go through the same cells as the rows on screen, so what is copied is what the screen would
  show — the privacy masks and the formats included — with no second formatter.

  Laid out (never `display: none`, or its cells would have no text «on screen» for `rowCopyText`), out of view, out of the
  focus order and out of the accessibility tree. The rows carry `data-copy-row-id`, never `data-row-id`: a lookup of a
  row of the table must not find them.
-->
<script generics="T" lang="ts">
    import DataTableCellContent from './DataTableCellContent.svelte';
    import type {CellContext, ColumnDef} from './types';
    import {alignedFractionDigits} from '$lib/utils/core/formatFixed';

    interface Props {
        rows: T[];
        columns: ColumnDef<T>[];
        getRowId: (row: T) => string;
    }

    let {rows, columns, getRowId}: Props = $props();

    /** DF-8h-4b: an aligned column counts its decimals on the rows drawn here, as the table counts them on its page —
     *  rows of another page are read as that page would show them; their padding is zeros, never a digit lost. */
    function cellContextOf(column: ColumnDef<T>): CellContext | undefined {
        const read = column.alignDecimals;
        return read ? {fractionDigits: alignedFractionDigits(rows.flatMap((row) => read(row) ?? []))} : undefined;
    }
</script>

<div class="offscreen-rows" inert aria-hidden="true">
    <table class="datatable">
        <tbody>
            {#each rows as row (getRowId(row))}
                <tr data-copy-row-id={getRowId(row)}>
                    {#each columns as column (column.id)}
                        <td class="td-data"><DataTableCellContent cellContent={column.cell(row, cellContextOf(column))} /></td>
                    {/each}
                </tr>
            {/each}
        </tbody>
    </table>
</div>

<style>
    .offscreen-rows {
        position: absolute;
        top: 0;
        left: -99999px;
        width: 1200px;
        pointer-events: none;
    }
</style>
