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
    import type {ColumnDef} from './types';

    interface Props {
        rows: T[];
        columns: ColumnDef<T>[];
        getRowId: (row: T) => string;
    }

    let {rows, columns, getRowId}: Props = $props();
</script>

<div class="offscreen-rows" inert aria-hidden="true">
    <table class="datatable">
        <tbody>
            {#each rows as row (getRowId(row))}
                <tr data-copy-row-id={getRowId(row)}>
                    {#each columns as column (column.id)}
                        <td class="td-data"><DataTableCellContent cellContent={column.cell(row)} /></td>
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
