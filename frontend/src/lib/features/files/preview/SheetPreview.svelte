<!--
    The spreadsheet body of the file preview: a sheet selector, and the rows drawn on a canvas by cheetah-grid, loaded on
    demand; a plain HTML table when the grid cannot start.
-->
<script lang="ts">
    import {browser} from '$app/environment';
    import {t} from '$lib/i18n';
    import {buildDarkSpreadsheetTheme, spreadsheetLightBorders, spreadsheetTargetRowBg} from '$lib/theme/drawnColors';
    import {chartRoles} from '$lib/theme/roleColors';
    import {isDarkTheme, onThemeClassChange} from '$lib/theme/themeMode';
    import type {FilePreviewResponse} from '$lib/types';
    import {Eye} from 'lucide-svelte';
    import PreviewInlineError from './PreviewInlineError.svelte';
    import {normalizeString, normalizeStringArray} from './previewFields';
    import {columnAtBorder, fitColumnWidth, FROZEN_COL_COUNT, GRID_FONT, spreadsheetColumnLabel, type CheetahGridInstance, type CheetahGridModule} from './sheetGrid';

    interface Props {
        open: boolean;
        preview: FilePreviewResponse;
        rows: string[][];
        cols: number;
        /** «rows × columns», as the preview's header writes it too. */
        sizeLabel: string;
        /** 1-based lines in the source file to tint, scrolling to the first of them. */
        highlightRows: number[];
        onSheetChange: (sheetName: string) => void;
    }

    let {open, preview, rows: tableRows, cols: tableCols, sizeLabel, highlightRows, onSheetChange}: Props = $props();

    let tableError: string | null = $state(null);
    let tableHost: HTMLDivElement | null = $state(null);
    let tableToken = 0;
    /** Counts the theme switches seen while a table is open: the grid draws on a canvas, so it is built again (R-7). */
    let themeRevision = $state(0);

    const sheetNames = $derived(normalizeStringArray(preview.sheet_names));
    const showSheetSelector = $derived(sheetNames.length > 1);
    const activeSheetName = $derived(normalizeString(preview.active_sheet_name));

    $effect(() => {
        if (!browser || !open) return;
        const observer = onThemeClassChange(() => {
            themeRevision += 1;
        });
        return () => observer.disconnect();
    });

    $effect(() => {
        const host = tableHost;
        // A theme switch rebuilds the grid with the new colours (R-7)
        void themeRevision;
        const rows = open ? tableRows : [];
        const cols = open ? tableCols : 0;

        if (!browser || !host || rows.length === 0 || cols === 0) {
            if (host) host.replaceChildren();
            // With rows to show, no grid host means the plain table took its place: keep the error. Clearing it here
            // would bring the host back and build the failing grid again, in a loop.
            if (rows.length === 0 || cols === 0) tableError = null;
            return;
        }

        const token = ++tableToken;
        const targets = new Set(highlightRows.filter((line) => line > 0 && line <= rows.length));
        // Jump to the first of them: a highlighted block is read from its start.
        const scrollTo = targets.size > 0 ? Math.min(...targets) : null;
        host.replaceChildren();
        tableError = null;
        let gridInstance: CheetahGridInstance | null = null;

        void (async () => {
            try {
                const cheetahGrid = (await import('cheetah-grid')) as CheetahGridModule;
                if (token !== tableToken) return;
                // The grid draws on a canvas: its colours are the roles read on the grid's own element when the
                // grid is built; a theme switch builds it again (`themeRevision`). Firmer grid lines than the stock theme: with
                // faint borders there is no way to tell a short value from one the column is cutting off.
                const dark = isDarkTheme();
                const roles = chartRoles(dark, host);
                const tableTheme = dark ? buildDarkSpreadsheetTheme(roles) : (cheetahGrid.themes?.MATERIAL_DESIGN?.extends?.({...spreadsheetLightBorders(roles)}) ?? 'MATERIAL_DESIGN');

                // Tinting whole rows, not single cells: the rows are what the caller is
                // pointing at, and a single highlighted cell reads as a selection instead.
                const targetRowBg = spreadsheetTargetRowBg(roles);
                const rowStyle = targets.size === 0 ? undefined : (record: {__rowNumber?: number}) => (record.__rowNumber !== undefined && targets.has(record.__rowNumber) ? {bgColor: targetRowBg} : undefined);

                const records = rows.map((row, rowIndex) => {
                    const record: Record<string, string | number> = {__rowNumber: rowIndex + 1};
                    for (let colIndex = 0; colIndex < cols; colIndex += 1) {
                        record[`c${colIndex}`] = row[colIndex] ?? '';
                    }
                    return record;
                });

                gridInstance = new cheetahGrid.ListGrid({
                    parentElement: host,
                    font: GRID_FONT,
                    frozenColCount: FROZEN_COL_COUNT,
                    defaultRowHeight: 30,
                    theme: tableTheme,
                    header: [
                        {field: '__rowNumber', caption: '#', width: 56, style: rowStyle},
                        ...Array.from({length: cols}, (_, index) => ({
                            field: `c${index}`,
                            caption: spreadsheetColumnLabel(index),
                            width: 140,
                            style: rowStyle,
                        })),
                    ],
                    records,
                });

                // Double-clicking a header widens that column to its content, the way a
                // spreadsheet does. Columns are laid out at a fixed width because their
                // contents are unknown, so long values are cut off far more often here
                // than in a real spreadsheet, and dragging every one of them is tedious.
                gridInstance.listen?.('dblclick_cell', (event) => {
                    if (event.row !== 0 || !gridInstance) return;
                    const target = columnAtBorder(gridInstance, event.col, event.event);
                    gridInstance.setColWidth?.(target, fitColumnWidth(target, records, cols));
                    // The grid caches its own scrollable extent, so a wider column would
                    // otherwise push the columns after it past a scrollbar that still stops
                    // where it did before — the far right of the file becomes unreachable.
                    gridInstance.updateSize?.();
                    gridInstance.updateScroll?.();
                    // Widening a column moves every column after it, and the grid only
                    // repaints the cells it thinks changed — without this the old text
                    // stays on screen until something else forces a redraw.
                    gridInstance.invalidate?.();
                });

                // Row 0 is the header, so file line N sits at grid row N.
                if (scrollTo !== null) gridInstance.makeVisibleCell?.(0, scrollTo);
            } catch (err) {
                if (token === tableToken) {
                    tableError = err instanceof Error ? err.message : 'Failed to render spreadsheet preview';
                    host.replaceChildren();
                }
            }
        })();

        return () => {
            gridInstance?.dispose?.();
            host.replaceChildren();
        };
    });
</script>

<div class="table-stage">
    <div class="table-toolbar">
        {#if showSheetSelector}
            <label>
                <span>{$t('uploads.previewSheet')}</span>
                <select value={activeSheetName} onchange={(event) => onSheetChange((event.currentTarget as HTMLSelectElement).value)} data-testid="file-preview-sheet-select">
                    {#each sheetNames as sheetName}
                        <option value={sheetName}>{sheetName}</option>
                    {/each}
                </select>
            </label>
        {/if}

        <div class="table-summary">
            <Eye size={16} />
            <span>{sizeLabel}</span>
        </div>

        <!-- The gesture is standard in a spreadsheet but invisible here:
             nothing about a canvas suggests its headers can be acted on. -->
        <div class="table-hint" data-testid="file-preview-autofit-hint">{$t('uploads.previewAutofitHint')}</div>
    </div>

    {#if tableError}
        <PreviewInlineError message={$t('uploads.previewFallbackTable')} />
        <div class="table-fallback">
            <table>
                <tbody>
                    {#each tableRows as row}
                        <tr>
                            {#each row as cell}
                                <td>{cell}</td>
                            {/each}
                        </tr>
                    {/each}
                </tbody>
            </table>
        </div>
    {:else}
        <div class="grid-host" bind:this={tableHost} data-testid="file-preview-grid"></div>
    {/if}
</div>

<style>
    .table-stage {
        flex: 1;
        min-height: 0;
        display: flex;
        flex-direction: column;
        gap: 0.75rem;
    }

    .grid-host,
    .table-fallback {
        flex: 1;
        min-height: 0;
        height: auto;
        width: 100%;
        border: 1px solid var(--lf-border-subtle);
        border-radius: 0.75rem;
        background: var(--lf-surface-field);
        overscroll-behavior: contain;
    }

    .table-toolbar {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 1rem;
        color: var(--lf-text-muted);
        font-size: 0.85rem;
    }

    .table-toolbar label {
        display: inline-flex;
        align-items: center;
        gap: 0.5rem;
    }

    .table-toolbar select {
        border: 1px solid var(--lf-border-input);
        border-radius: 0.45rem;
        background: var(--lf-surface-field);
        padding: 0.4rem 0.6rem;
        color: inherit;
        color: var(--lf-text-primary);
    }

    .table-summary {
        display: inline-flex;
        align-items: center;
        gap: 0.4rem;
    }

    .table-hint {
        margin-left: auto;
        font-size: 0.7rem;
        opacity: 0.65;
    }

    .table-fallback {
        overflow: auto;
    }

    .table-fallback table {
        width: max-content;
        min-width: 100%;
        border-collapse: collapse;
    }

    .table-fallback td {
        border: 1px solid var(--lf-border-subtle);
        padding: 0.45rem 0.6rem;
        white-space: nowrap;
    }
</style>
