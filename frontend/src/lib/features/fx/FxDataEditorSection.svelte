<!--
  FxDataEditorSection — FX-specific wrapper around the generic DataEditor.

  Handles:
  - Converting FxDataPoint[] ↔ DataRow[] (with 'rate' column)
  - API calls for upsert (edited + appended) and delete
  - Dirty tracking → chart preview (pending orange points)
  - scrollToDate() API for chart-to-editor navigation

  Replaces FxEditSection.svelte.
  Uses Svelte 5 runes.
-->
<script lang="ts">
    import {Save, X} from 'lucide-svelte';
    import Button from '$lib/components/ui/button/Button.svelte';
    import {zodiosApi} from '$lib/api';
    import DataEditor from '$lib/components/ui/data-editor/DataEditor.svelte';
    import type {ColumnDef, DataRow} from '$lib/components/ui/data-editor/DataEditorTypes';
    import type {LineDataPoint} from '$lib/components/charts/LineChart.svelte';
    import type {FxDataPoint} from '$lib/features/fx/fxStoreRegistry';
    import type {RenderedSignal} from '$lib/features/signals';
    import {toasts} from '$lib/stores/app/toastStore.svelte';
    import {rejectedMessage, saveErrorText, type Rejection} from '$lib/api/writeRefusal';
    import {t} from '$lib/i18n';
    import FxDataImportModal from './FxDataImportModal.svelte';
    import DataExportModal from '$lib/components/ui/data-editor/DataExportModal.svelte';
    import {downloadFxRatesBackup} from '$lib/api/backupDownload';
    import {expandScientificNotation, inverseToSignificantDigits} from '$lib/utils/core/parseDecimalInput';

    // =========================================================================
    // Props
    // =========================================================================

    interface Props {
        /** Base currency code */
        base: string;
        /** Quote currency code */
        quote: string;
        /** Current chart data from TimeSeriesStore */
        chartData: FxDataPoint[];
        /** Whether save is in progress */
        saving?: boolean;
        /** Number of dirty (modified) rows — exposed for parent to read */
        dirtyCount?: number;
        /** Called after successful save, with optional expanded date range */
        onsave?: (expandedRange?: {start: string; end: string}) => void;
        /** Called when edit is cancelled */
        oncancel?: () => void;
        /** Dirty rows emitted as a preview RenderedSignal overlay (purple) */
        onpendingchange?: (previewSignal: RenderedSignal | null) => void;
    }

    let {base, quote, chartData, saving = $bindable(false), dirtyCount = $bindable(0), onsave, oncancel, onpendingchange}: Props = $props();

    // =========================================================================
    // Column definition for FX (single 'rate' column)
    // =========================================================================

    // Derived, so the column label follows a language switch (the app no longer remounts on one).
    let fxColumns: ColumnDef[] = $derived([
        {
            key: 'rate',
            label: $t('fx.rate'),
            type: 'number',
            editable: true,
            required: true,
            step: 0.0001,
            min: 0,
            placeholder: '1.0823',
        },
    ]);

    // =========================================================================
    // State
    // =========================================================================

    let dataEditor: DataEditor | undefined = $state(undefined);
    let rows: DataRow[] = $state([]);
    let error: string | null = $state(null);
    let prevChartData: FxDataPoint[] | null = null;
    /** How long a save's warning about refused rates stays (X-R46): it names dates to enter again. */
    const REFUSAL_TOAST_MS = 20000;

    /**
     * `1 / rate` of an imported rate read the other way round, on its decimal text at 15 significant digits half-even
     * (DF-8), never `1 / Number(rate)`: a float's 17 digits would reach the server and be cut there. NaN when the rate is
     * no number above 0, as `1 / Number(rate)` gave, so the save filter leaves the row out as before.
     */
    function invertedRate(rate: unknown): number {
        const text = String(rate);
        const plain = /[eE]/.test(text) ? expandScientificNotation(text) : text;
        const inverse = plain === null ? null : inverseToSignificantDigits(plain);
        return inverse === null ? Number.NaN : Number(inverse);
    }

    /**
     * The number an opposite-direction import wrote for this row, when the row still shows its inverse: it is saved as the
     * file wrote it, with the file's orientation, so the server alone inverts it. `null` for any other row, or once the
     * user or a later import changed the value.
     */
    function asImported(row: DataRow): number | null {
        const {rate, writtenRate} = row.values;
        return writtenRate !== undefined && invertedRate(writtenRate) === Number(rate) ? Number(writtenRate) : null;
    }

    // =========================================================================
    // Convert FxDataPoint[] → DataRow[]
    // =========================================================================

    function chartDataToRows(data: FxDataPoint[]): DataRow[] {
        return data.map((dp) => ({
            rowId: dp.date,
            date: dp.date,
            status: 'original' as const,
            originalStatus: 'original' as const,
            values: {rate: dp.rate},
            selected: false,
            _originalValues: {rate: dp.rate},
            staleDays: dp.backwardFillInfo?.daysBack ?? 0,
        }));
    }

    // Initialize rows from chartData — only when chartData actually changes (referential)
    $effect(() => {
        if (chartData !== prevChartData) {
            prevChartData = chartData;
            rows = chartDataToRows(chartData);
        }
    });

    // =========================================================================
    // Dirty tracking → chart preview
    // =========================================================================

    function handleDataChange(dirtyRows: DataRow[]) {
        // Convert edited/appended rows to a RenderedSignal overlay for chart preview
        const pendingPoints: LineDataPoint[] = dirtyRows
            .filter((r) => r.status === 'edited' || r.status === 'appended')
            .filter((r) => {
                const rate = Number(r.values.rate);
                return Number.isFinite(rate) && rate > 0;
            })
            .map((r) => ({
                date: r.date,
                value: Number(r.values.rate),
            }));

        if (pendingPoints.length === 0) {
            onpendingchange?.(null);
            return;
        }

        // Build a RenderedSignal overlay (purple preview line)
        const previewSignal: RenderedSignal = {
            id: '__preview__',
            label: $t('common.preview'),
            data: pendingPoints.sort((a, b) => a.date.localeCompare(b.date)),
            color: '#a855f7',
            lineWidth: 3,
            lineType: 'solid',
            markerStart: null,
            markerEnd: null,
            yAxisIndex: 0,
            aggregationProfile: 'last_with_range',
        };

        onpendingchange?.(previewSignal);
    }

    // =========================================================================
    // Save & Cancel
    // =========================================================================

    async function handleSave() {
        const dirty = rows.filter((r) => r.status !== 'original');
        if (dirty.length === 0) return;

        saving = true;
        error = null;

        try {
            // Upsert edited + appended rows
            const upsertRows = dirty.filter((r) => r.status === 'edited' || r.status === 'appended');

            // Validate: filter out rows with invalid rate (undefined, NaN, <= 0)
            const validUpserts = upsertRows.filter((r) => {
                const rate = Number(r.values.rate);
                return !isNaN(rate) && rate > 0;
            });
            const invalidCount = upsertRows.length - validUpserts.length;

            // Delete rows marked as deleted
            const deleteRows = dirty.filter((r) => r.status === 'deleted');

            // If all upserts invalid and no deletes, show error
            if (invalidCount > 0 && validUpserts.length === 0 && deleteRows.length === 0) {
                error = $t('fxDetail.invalidRates', {values: {n: invalidCount}});
                saving = false;
                return;
            }

            let upsertedCount = 0;
            let deletedCount = 0;
            let refused: Rejection[] = [];

            if (validUpserts.length > 0) {
                // The rate as the user reads it, base → quote (or as an imported file wrote it): the server stores it in
                // alphabetical order and inverts it itself, on decimals (DF-8), never `1 / rate` on a float, whose 17 digits
                // it would then cut.
                const rateItems = validUpserts.map((r) => {
                    const written = asImported(r);
                    return written === null ? {base, quote, date: r.date, rate: Number(r.values.rate)} : {base: quote, quote: base, date: r.date, rate: written};
                });
                // X-R46: the server may leave single rates out (`rejected`); only the answered ones are saved
                const response = await zodiosApi.upsert_rates_endpoint_api_v1_fx_currencies_rate_post(rateItems);
                upsertedCount = response.results.length;
                refused = (response.rejected ?? []).map(({date, reason}) => ({date: String(date), reason}));
            }

            if (deleteRows.length > 0) {
                // Merge consecutive dates into ranges for fewer API items
                const baseNormDel = base < quote ? base : quote;
                const quoteNormDel = base < quote ? quote : base;
                const sortedDates = deleteRows.map((dr) => dr.date).sort();
                const ranges: Array<{start: string; end?: string}> = [];
                let rangeStart = sortedDates[0];
                let rangeEnd = sortedDates[0];
                for (let i = 1; i < sortedDates.length; i++) {
                    const prev = new Date(rangeEnd);
                    const curr = new Date(sortedDates[i]);
                    const diffDays = (curr.getTime() - prev.getTime()) / (1000 * 60 * 60 * 24);
                    if (diffDays <= 1) {
                        rangeEnd = sortedDates[i];
                    } else {
                        ranges.push(rangeStart === rangeEnd ? {start: rangeStart} : {start: rangeStart, end: rangeEnd});
                        rangeStart = sortedDates[i];
                        rangeEnd = sortedDates[i];
                    }
                }
                ranges.push(rangeStart === rangeEnd ? {start: rangeStart} : {start: rangeStart, end: rangeEnd});

                const deleteItems = ranges.map((r) => ({
                    from: baseNormDel,
                    to: quoteNormDel,
                    date_range: r,
                }));
                await zodiosApi.delete_rates_endpoint_api_v1_fx_currencies_rate_delete(deleteItems);
                deletedCount = deleteRows.length;
            }

            // Toast success
            const parts: string[] = [];
            if (upsertedCount > 0) parts.push($t('fxDetail.savedCount', {values: {n: upsertedCount}}));
            if (refused.length > 0) parts.push($t('fxDetail.refusedCount', {values: {n: refused.length}}));
            if (deletedCount > 0) parts.push($t('dataEditor.counter.deleted', {values: {n: deletedCount}}));
            if (invalidCount > 0) parts.push($t('fxDetail.skippedCount', {values: {n: invalidCount}}));
            const summary = $t('fxDetail.savedSummary', {values: {details: parts.join(', ')}});
            // A refused rate is named, with its date and reason, in a warning instead of a success
            const refusal = rejectedMessage(refused, $t);
            if (refusal === null) toasts.success(summary);
            else toasts.warning(`${summary}\n${refusal}`, REFUSAL_TOAST_MS);

            // Compute expanded date range if appended rows fall outside current chart range
            const appendedRows = dirty.filter((r) => r.status === 'appended');
            let expandedRange: {start: string; end: string} | undefined;
            if (appendedRows.length > 0 && chartData.length > 0) {
                const chartDates = chartData.map((d) => d.date).sort();
                const chartStart = chartDates[0];
                const chartEnd = chartDates[chartDates.length - 1];
                const allDates = [...chartDates, ...appendedRows.map((r) => r.date)].sort();
                const newStart = allDates[0];
                const newEnd = allDates[allDates.length - 1];
                if (newStart < chartStart || newEnd > chartEnd) {
                    expandedRange = {start: newStart, end: newEnd};
                }
            }

            onsave?.(expandedRange);
        } catch (e: any) {
            console.error('Failed to save rates:', e);
            // X-R46: what the server refused, in the interface language when coded; never Axios's «Request failed …»
            const msg = saveErrorText(e, $t);
            error = $t('dataEditor.saveFailed', {values: {error: msg}});
            toasts.error($t('fxDetail.saveFailed', {values: {error: msg}}));
        } finally {
            saving = false;
        }
    }

    function handleCancel() {
        // Reset rows from original chart data
        rows = chartDataToRows(chartData);
        onpendingchange?.(null);
        oncancel?.();
    }

    // =========================================================================
    // Public API
    // =========================================================================

    /** Scroll to a specific date in the editor */
    export function scrollToDate(date: string) {
        dataEditor?.scrollToDate(date);
    }

    // =========================================================================
    // Derived
    // =========================================================================

    let _dirtyCount = $derived(rows.filter((r) => r.status !== 'original').length);

    // Sync internal dirty count to bindable prop
    $effect(() => {
        dirtyCount = _dirtyCount;
    });
</script>

<div class="space-y-3">
    <!-- Error banner -->
    {#if error}
        <div class="bg-lf-danger-soft border border-lf-danger-line rounded-lg px-4 py-2 text-sm text-lf-danger-on-soft" data-testid="fx-editor-error">
            {error}
        </div>
    {/if}

    <!-- Data Editor -->
    <DataEditor bind:rows bind:this={dataEditor} columns={fxColumns} onchange={handleDataChange}>
        {#snippet exportModal({open, setOpen})}
            <DataExportModal {open} title={$t('dataEditor.exportRates')} onexport={(format) => downloadFxRatesBackup(base, quote, format)} onclose={() => setOpen(false)} />
        {/snippet}
        {#snippet importModal({open, setOpen, onimport})}
            <FxDataImportModal
                {open}
                displayBase={base}
                displayQuote={quote}
                onimport={(rows, direction) => {
                    // Handle inversion if needed
                    const needsInversion = direction.from === quote && direction.to === base;
                    // The table shows every rate the page's way round; an inverted row keeps what the file wrote (`asImported`)
                    const mapped = rows.map((r) => ({
                        ...r,
                        values: needsInversion ? {...r.values, rate: invertedRate(r.values.rate), writtenRate: r.values.rate} : {...r.values, rate: Number(r.values.rate)},
                    }));
                    onimport(mapped);
                }}
                onclose={() => setOpen(false)}
            />
        {/snippet}
    </DataEditor>

    <!-- Save / Cancel bar -->
    <div class="flex items-center justify-end gap-2 px-1">
        <Button label={$t('dataEditor.save', {values: {n: _dirtyCount}})} icon={Save} variant="primary" busy={saving} busyLabel={$t('dataEditor.saving')} disabled={_dirtyCount === 0} onclick={handleSave} data-testid="fx-editor-save-btn" />
        <Button label={$t('common.cancel')} icon={X} onclick={handleCancel} data-testid="fx-editor-cancel-btn" />
    </div>
</div>
