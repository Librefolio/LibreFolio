<!--
  AssetDataEditorSection — Orchestrator with 2 tabs (Prices / Events).

  Handles:
  - Two DataEditor instances (Prices + Events) with tab switching
  - Converting chartData[] → price DataRow[], events[] → event DataRow[]
  - API calls for upsert + delete (prices via range, events via individual ID)
  - Dirty tracking across both tabs → unified Save/Cancel bar
  - Chart preview (a violet line for the dirty price rows)
  - scrollToDate() API for chart-to-editor navigation

  Uses Svelte 5 runes.
-->
<script lang="ts">
    import {CLEARED_CELL} from '$lib/components/ui/data-editor/DataEditorTypes';
    import {Save, X, DollarSign, CalendarClock} from 'lucide-svelte';
    import {untrack} from 'svelte';
    import {zodiosApi} from '$lib/api';
    import DataEditor from '$lib/components/ui/data-editor/DataEditor.svelte';
    import type {ColumnDef, DataRow} from '$lib/components/ui/data-editor/DataEditorTypes';
    import type {LineDataPoint} from '$lib/components/charts/LineChart.svelte';
    import type {RenderedSignal} from '$lib/features/signals';
    import {SIGNAL_COLORS} from '$lib/theme/chartTheme';
    import {notify} from '$lib/stores/app/notify.svelte';
    import {assetDataSaveSummary, type AssetDataSaveCounts} from './assetDataSaveSummary';
    import PriceDataImportModal from './PriceDataImportModal.svelte';
    import EventDataImportModal from './EventDataImportModal.svelte';
    import DataExportModal from '$lib/components/ui/data-editor/DataExportModal.svelte';
    import {downloadAssetBackup} from '$lib/api/backupDownload';
    import {getCurrencyInfo} from '$lib/stores/reference/currencyStore';
    import {eventSaveErrorMessage} from '$lib/features/transactions/events/eventSaveError';
    import {rejectedMessage, saveErrorText, type Rejection} from '$lib/api/writeRefusal';
    import {logLocalError} from '$lib/api/apiErrorConsole';
    import {_ as t, locale} from '$lib/i18n';
    import {getEventTypeOptions, EVENT_TYPES_ALL} from '$lib/features/transactions/events/eventTypes';
    import {generateUUID} from '$lib/utils/core/uuid';
    import TabBar from '$lib/components/ui/tabs/TabBar.svelte';
    import type {ParsedRow} from '$lib/components/ui/data-editor/CsvEditor.svelte';
    import {toasts} from '$lib/stores/app/toastStore.svelte';
    import {formatDay} from '$lib/utils/core/formatAxisDate';
    import DocsLink from '$lib/components/ui/DocsLink.svelte';
    import {Button} from '$lib/components/ui/button';

    // =========================================================================
    // Props
    // =========================================================================

    interface Props {
        /** Asset ID */
        assetId: number;
        /** Asset native currency (ISO code, e.g. "USD") — used for the "Prices in {currency} {flag}" tab label */
        currency?: string;
        /** Current price chart data from backend query */
        chartData: any[];
        /** Current events from backend query */
        events: any[];
        /** Whether save is in progress */
        saving?: boolean;
        /** Number of dirty rows across both tabs — exposed for parent */
        dirtyCount?: number;
        /** The asset has a data provider: an imported event marked PROVIDER is left out, the provider writes it (W-B16) */
        hasProvider?: boolean;
        /** Called after successful save, with optional expanded date range */
        onsave?: (expandedRange?: {start: string; end: string}) => void;
        /** Called when edit is cancelled */
        oncancel?: () => void;
        /** Dirty price rows emitted as a preview RenderedSignal overlay, in the violet of the stocks */
        onpendingchange?: (previewSignal: RenderedSignal | null) => void;
    }

    let {assetId, currency, chartData, events, hasProvider = false, saving = $bindable(false), dirtyCount = $bindable(0), onsave, oncancel, onpendingchange}: Props = $props();

    /** How long a save's warning about refused prices stays (X-R46): it names dates to enter again. */
    const REFUSAL_TOAST_MS = 20000;

    // Currency flag emoji for tab labels (I-bis #3). Empty when currency missing.
    let currencyFlag = $derived(currency ? getCurrencyInfo(currency).flag_emoji : '');

    // =========================================================================
    // Column definitions
    // =========================================================================
    //
    // Post-Blocco I: the `currency` column has been removed from the prices tab.
    // The backend enforces price.currency == asset.currency at write-time (hard
    // reject 400 on mismatch); the frontend no longer sends currency per-point
    // and no longer needs the column visually — asset.currency is shown once in
    // the price summary strip above the chart.

    let priceColumns: ColumnDef[] = $derived([
        {key: 'close', label: $t('dataEditor.col.close'), type: 'number', editable: true, required: true, step: 0.01, min: 0, placeholder: '145.50'},
        {key: 'open', label: $t('dataEditor.col.open'), type: 'number', editable: true, required: false, step: 0.01, min: 0, placeholder: '144.00', erasable: true},
        {key: 'high', label: $t('dataEditor.col.high'), type: 'number', editable: true, required: false, step: 0.01, min: 0, placeholder: '146.20', erasable: true},
        {key: 'low', label: $t('dataEditor.col.low'), type: 'number', editable: true, required: false, step: 0.01, min: 0, placeholder: '143.80', erasable: true},
        {key: 'volume', label: $t('dataEditor.col.volume'), type: 'number', editable: true, required: false, step: 1, min: 0, placeholder: '1500000', erasable: true},
    ]);

    // F.5 — OHLC/volume columns are flagged `erasable: true`. DataEditor renders
    //   ErasableNumberCell, whose eraser sets 'clear' (CLEARED_CELL, N92) at once, with no
    //   confirm: the row's Revert action is the undo. The save path sends 'clear' and the
    //   backend empties the column in the MERGE upsert. `Delete` on an empty input
    //   does the same. NULL values render as an italic "not set" placeholder.
    //   i18n keys: `dataEditor.cell.{notSet,clearField}` (4 langs).

    let eventTypeOptions = $derived(getEventTypeOptions($t, EVENT_TYPES_ALL));

    // #R5-3 (Policy D): the ``currency`` column has been removed from the events tab.
    // Policy D (phase-07 Batch 3) enforces ``event.currency == asset.currency`` via
    // a backend hard-400 (``EVENT_CURRENCY_MISMATCH``). Letting the user pick a
    // currency per event only to have the save rejected is a bad UX contract; the
    // currency is now inherited from ``asset.currency`` on the backend side (the
    // existing ``default_currency`` fallback in ``_upsert_asset_events``). The
    // asset currency is still shown prominently in the tab label via
    // ``assetDetail.eventsInCurrency`` so the user knows the unit.
    let eventColumns: ColumnDef[] = $derived([
        {key: 'type', label: $t('common.type'), type: 'enum', editable: true, required: true, enumOptions: eventTypeOptions},
        {key: 'amount', label: $t('dataEditor.col.amount'), type: 'number', editable: true, required: true, step: 0.01, placeholder: '1.25'},
        {key: 'notes', label: $t('common.notes'), type: 'string', editable: true, required: false, placeholder: 'Q1 payout'},
    ]);

    // =========================================================================
    // State
    // =========================================================================

    let activeTab: 'prices' | 'events' = $state('prices');
    let priceRows: DataRow[] = $state([]);
    let eventRows: DataRow[] = $state([]);
    let priceEditor: DataEditor | undefined = $state(undefined);
    let eventEditor: DataEditor | undefined = $state(undefined);
    let error: string | null = $state(null);

    let prevChartData: any[] | null = null;
    let prevEvents: any[] | null = null;

    // =========================================================================
    // Convert data → DataRow[]
    // =========================================================================

    function chartDataToPriceRows(data: any[]): DataRow[] {
        return data.map((p) => ({
            rowId: p.date,
            date: p.date,
            status: 'original' as const,
            originalStatus: 'original' as const,
            values: {
                currency: p.currency ?? '',
                close: p.close != null ? Number(p.close) : undefined,
                open: p.open != null ? Number(p.open) : undefined,
                high: p.high != null ? Number(p.high) : undefined,
                low: p.low != null ? Number(p.low) : undefined,
                volume: p.volume != null ? Number(p.volume) : undefined,
            },
            selected: false,
            _originalValues: {
                currency: p.currency ?? '',
                close: p.close != null ? Number(p.close) : undefined,
                open: p.open != null ? Number(p.open) : undefined,
                high: p.high != null ? Number(p.high) : undefined,
                low: p.low != null ? Number(p.low) : undefined,
                volume: p.volume != null ? Number(p.volume) : undefined,
            },
            staleDays: p.backward_fill_info?.days_back ?? 0,
        }));
    }

    function eventsToEventRows(evts: any[]): DataRow[] {
        return evts.map((ev) => ({
            // Use "new-<uuid>" for rows without a DB id so parseInt() cannot silently
            // extract leading digits from a raw UUID (e.g. "83959abc-..." → 83959)
            // and send a fake id to the delete endpoint.
            rowId: ev.id != null ? String(ev.id) : `new-${generateUUID()}`,
            date: ev.date,
            status: 'original' as const,
            originalStatus: 'original' as const,
            values: {
                type: ev.type ?? '',
                amount: ev.value?.amount != null ? Number(ev.value.amount) : undefined,
                notes: typeof ev.notes === 'string' ? ev.notes : Array.isArray(ev.notes) ? (ev.notes[0] ?? '') : '',
            },
            selected: false,
            readonly: ev.is_auto === true,
            readonlyReason: ev.is_auto === true ? $t('dataEditor.autoEvent.tooltip') : undefined,
            _originalValues: {
                type: ev.type ?? '',
                amount: ev.value?.amount != null ? Number(ev.value.amount) : undefined,
                notes: typeof ev.notes === 'string' ? ev.notes : Array.isArray(ev.notes) ? (ev.notes[0] ?? '') : '',
            },
        }));
    }

    /**
     * The imported event lines the editor adds (W-B16): the events export marks each line MANUAL or PROVIDER. With a
     * provider on the asset, a PROVIDER line is left out and the lot is told once, because the provider writes that event
     * at its next sync (a line kept here would come back as a second, manual one). Without a provider nothing else
     * will write it, so the line is added. A line never carries `source` into the editor's rows.
     */
    function withoutProviderEvents(imported: ParsedRow[]): ParsedRow[] {
        let left = 0;
        const kept: ParsedRow[] = [];
        for (const line of imported) {
            const {source, ...values} = line.values;
            if (
                hasProvider &&
                String(source ?? '')
                    .trim()
                    .toUpperCase() === 'PROVIDER'
            ) {
                left += 1;
                continue;
            }
            kept.push({...line, values});
        }
        if (left > 0) toasts.warning($t('dataEditor.importProviderEventsLeftOut', {values: {n: left}}));
        return kept;
    }

    /** The DB id of a saved event row; null for a row the server has never seen, whose
     *  rowId is its date (`2026-03-15`, `2026-03-15#2`) or a `new-<uuid>`. */
    function dbEventId(row: DataRow): number | null {
        return row.originalStatus === 'original' && /^\d+$/.test(row.rowId) ? Number(row.rowId) : null;
    }

    // Initialize/update rows when data changes.
    //
    // The parent reassigns `chartData`/`events` on every `loadChartData()` — always a
    // fresh array, from ~10 call sites (range change, signal change, post-mutation
    // reload, and the page's own initial load). Rebuilding the rows from scratch would
    // discard every row whose `status !== 'original'`, i.e. the user's unsaved edits and
    // delete marks: the dirty count would silently fall to 0 and Save would disable
    // itself mid-edit. So a refresh that lands while the user is editing is held back —
    // `prevChartData`/`prevEvents` stay unconsumed, so the next batch to arrive once the
    // section is clean is applied normally. Same invariant the locale effect below
    // states explicitly.
    $effect(() => {
        if (chartData !== prevChartData && untrack(() => priceDirtyCount) === 0) {
            prevChartData = chartData;
            priceRows = chartDataToPriceRows(chartData);
        }
    });

    $effect(() => {
        if (events !== prevEvents && untrack(() => eventDirtyCount) === 0) {
            prevEvents = events;
            eventRows = eventsToEventRows(events);
        }
    });

    // Re-translate readonlyReason on readonly rows whenever the UI language changes.
    // We don't rebuild eventRows from scratch to preserve the user's pending edits/deletes.
    // NOTE: uses `untrack` around the read+write of `eventRows` to prevent the effect
    // from self-triggering (the `.map()` produces a new array reference each run, which
    // would otherwise flag `eventRows` as a dependency and cause `effect_update_depth_exceeded`).
    $effect(() => {
        // Depend on the locale store so this effect re-runs on language switch
        $locale;
        const newReason = $t('dataEditor.autoEvent.tooltip');
        untrack(() => {
            eventRows = eventRows.map((r) => (r.readonly ? {...r, readonlyReason: newReason} : r));
        });
    });

    // =========================================================================
    // Dirty tracking → chart preview
    // =========================================================================

    let priceDirtyCount = $derived(priceRows.filter((r) => r.status !== 'original').length);
    let eventDirtyCount = $derived(eventRows.filter((r) => r.status !== 'original').length);
    let _dirtyCount = $derived(priceDirtyCount + eventDirtyCount);

    $effect(() => {
        dirtyCount = _dirtyCount;
    });

    /** The dirty prices the chart previews; null until the first edit. */
    let previewPoints = $state.raw<LineDataPoint[] | null>(null);

    function handlePriceDataChange(dirtyRows: DataRow[]) {
        previewPoints = dirtyRows
            .filter((r) => r.status === 'edited' || r.status === 'appended')
            .filter((r) => r.values.close !== undefined && r.values.close !== null)
            .map((r) => ({
                date: r.date,
                value: Number(r.values.close),
            }))
            .sort((a, b) => a.date.localeCompare(b.date));
    }

    // The preview line. An effect, so that a theme switched with edits not saved yet draws it again in that theme's colour.
    $effect(() => {
        if (!previewPoints) return;
        const previewSignal: RenderedSignal | null =
            previewPoints.length === 0
                ? null
                : {
                      id: '__preview__',
                      label: $t('common.preview'),
                      data: previewPoints,
                      color: SIGNAL_COLORS.preview,
                      lineWidth: 3,
                      lineType: 'solid',
                      markerStart: null,
                      markerEnd: null,
                      yAxisIndex: 0,
                      aggregationProfile: 'last_with_range',
                  };
        untrack(() => onpendingchange?.(previewSignal));
    });

    // =========================================================================
    // Save & Cancel
    // =========================================================================

    async function handleSave() {
        // The asset this save started on: `assetId` is a prop, and the page can move to another asset while a request is out
        // (a compared asset's «Detail» keeps the page). Every request of the save goes under the asset its rows belong to.
        const targetAssetId = assetId;
        const dirtyPrices = priceRows.filter((r) => r.status !== 'original');
        const dirtyEvents = eventRows.filter((r) => r.status !== 'original');
        if (dirtyPrices.length === 0 && dirtyEvents.length === 0) return;

        saving = true;
        error = null;
        // A save is up to three requests (prices, deleted prices, events): one that fails after another wrote leaves the
        // asset partly saved, and the message says so (X-R39). Kept outside the `try` for the `catch`.
        const counts: AssetDataSaveCounts = {pricesSaved: 0, pricesRefused: 0, pricesDeleted: 0, pricesSkipped: 0, eventsDeleted: 0, eventsSaved: 0};

        try {
            let refusedPrices: Rejection[] = [];
            let unexplained: string | null = null;

            // ─── PRICES ─────────────────────────────────────
            if (dirtyPrices.length > 0) {
                const upsertPrices = dirtyPrices.filter((r) => r.status === 'edited' || r.status === 'appended');
                const deletePrices = dirtyPrices.filter((r) => r.status === 'deleted');

                // Filter valid upserts (close must be valid)
                // Post-Blocco I: currency is NOT part of the payload anymore — backend
                // derives it from asset.currency and rejects any mismatch defensively.
                // N92: a row whose open, high, low or volume is a negative number (only an imported file can bring one) is not
                // sent, as a close of 0 or less is not: LibreFolio keeps no negative price
                const negativeOptional = (v: unknown): boolean => v !== undefined && v !== null && v !== '' && v !== CLEARED_CELL && Number(v) < 0;
                const validUpserts = upsertPrices.filter((r) => {
                    const close = Number(r.values.close);
                    return !isNaN(close) && close > 0 && !(['open', 'high', 'low', 'volume'] as const).some((key) => negativeOptional(r.values[key]));
                });
                const invalidCount = upsertPrices.length - validUpserts.length;

                if (validUpserts.length > 0) {
                    // N92 — optional OHLC/volume fields:
                    //   undefined/null → omit (the server keeps the stored value)
                    //   'clear'        → send 'clear' (the server empties the stored value)
                    //   other number   → send as-is
                    const optionalField = (v: unknown): number | typeof CLEARED_CELL | undefined => {
                        if (v === undefined || v === null || v === '') return undefined;
                        if (v === CLEARED_CELL) return CLEARED_CELL;
                        const n = Number(v);
                        if (isNaN(n)) return undefined;
                        return n;
                    };
                    const priceItems = validUpserts.map((r) => ({
                        date: r.date,
                        close: Number(r.values.close),
                        open: optionalField(r.values.open),
                        high: optionalField(r.values.high),
                        low: optionalField(r.values.low),
                        volume: optionalField(r.values.volume),
                    }));
                    // X-R46: the server may leave single dates out (`rejected`: a close outside low–high once merged
                    // with the stored row); only `count` prices are saved
                    const response = await zodiosApi.upsert_prices_bulk_api_v1_assets_prices_post([
                        {
                            asset_id: targetAssetId,
                            prices: priceItems,
                        },
                    ]);
                    const result = response.results.find((item) => item.asset_id === targetAssetId);
                    counts.pricesSaved = result?.count ?? 0;
                    refusedPrices = (result?.rejected ?? []).map(({date, reason}) => ({date: String(date), reason}));
                    counts.pricesRefused = refusedPrices.length;
                    // Rows neither saved nor named (the asset gone meanwhile): the server's own sentence says why
                    if (result !== undefined && result.count + refusedPrices.length < validUpserts.length) unexplained = result.message;
                }

                if (deletePrices.length > 0) {
                    // Merge consecutive dates into ranges
                    const sortedDates = deletePrices.map((r) => r.date).sort();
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

                    const deleted = await zodiosApi.delete_prices_bulk_api_v1_assets_prices_delete([
                        {
                            asset_id: targetAssetId,
                            date_ranges: ranges,
                        },
                    ]);
                    // The server's count of the rows it removed, not the number of rows marked (CF-2)
                    counts.pricesDeleted = deleted.results.find((item) => item.asset_id === targetAssetId)?.deleted_count ?? 0;
                }

                counts.pricesSkipped = invalidCount;
            }

            // ─── EVENTS ─────────────────────────────────────
            if (dirtyEvents.length > 0) {
                const upsertEvents = dirtyEvents.filter((r) => r.status === 'edited' || r.status === 'appended');
                const deleteEvents = dirtyEvents.filter((r) => r.status === 'deleted');

                // Only saved events are deleted on the server. A new row deleted before its
                // first save just goes: its rowId is a date, never an id.
                const idsToDelete = deleteEvents.map((r) => dbEventId(r)).filter((id): id is number => id !== null);
                const validEvents = upsertEvents.filter((r) => {
                    const amount = Number(r.values.amount);
                    return !isNaN(amount) && r.values.type;
                });

                if (idsToDelete.length > 0 || validEvents.length > 0) {
                    // #R5-3 (Policy D): an event is in the asset's currency. A row imported from a CSV keeps the
                    // currency it was written in (I-11c): one in another currency is refused by the server, with
                    // its row, instead of being relabelled in silence — its amount would be wrong.
                    const eventCurrency = currency || 'USD';
                    const eventItems = validEvents.map((r) => ({
                        // A saved event travels with its id: the server edits that row
                        // in place, its type included, instead of matching (date, type).
                        id: dbEventId(r) ?? undefined,
                        date: r.date,
                        type: String(r.values.type),
                        value: {
                            code: r.values.currency ? String(r.values.currency) : eventCurrency,
                            amount: Number(r.values.amount),
                        },
                        notes: r.values.notes ? String(r.values.notes) : undefined,
                    }));
                    // One request, one transaction (decision 22): the server deletes first, so an edit can take the
                    // date and type of an event deleted in the same save (I-10), and a refusal keeps nothing — the
                    // deletions included — and says which row stopped it.
                    const resp = await zodiosApi.upsert_events_bulk_api_v1_assets_events_post([{asset_id: targetAssetId, delete_ids: idsToDelete, events: eventItems}]).catch((err: unknown) => {
                        throw new Error(
                            eventSaveErrorMessage(
                                err,
                                $t,
                                eventItems,
                                (type) => $t(`assetDetail.eventType.${type}`) || type,
                                (iso) => formatDay(iso),
                            ),
                        );
                    });

                    const deletedIds = new Set<number>(resp.results?.[0]?.deleted_ids ?? []);
                    if (deletedIds.size > 0) {
                        // Remove the deleted rows from the in-memory table so they don't linger.
                        eventRows = eventRows.filter((row) => {
                            const id = dbEventId(row);
                            return id === null || !deletedIds.has(id);
                        });
                        counts.eventsDeleted = deletedIds.size;
                    }
                    if (validEvents.length > 0) {
                        counts.eventsSaved = validEvents.length;
                    }
                }
            }

            // The event always; the toast only when there is something to report (O-8). A delete fully blocked by
            // RESTRICT (in_use) reports nothing here: the warning toast already informs the user.
            const summary = assetDataSaveSummary(counts, $t);
            // A refused price is named, with its date and reason, in a warning instead of a success (X-R46)
            const refusals = [rejectedMessage(refusedPrices, $t), unexplained].filter((part): part is string => !!part);
            const toast = refusals.length > 0 ? {variant: 'warning' as const, message: [summary, ...refusals].filter(Boolean).join('\n'), duration: REFUSAL_TOAST_MS} : summary === null ? undefined : {variant: 'success' as const, message: summary};
            notify({name: 'assets.data.saved', detail: {...counts}, toast});

            // Compute expanded date range from appended price rows
            const appendedPrices = priceRows.filter((r) => r.status === 'appended');
            let expandedRange: {start: string; end: string} | undefined;
            if (appendedPrices.length > 0 && chartData.length > 0) {
                const chartDates = chartData.map((d: any) => d.date).sort();
                const chartStart = chartDates[0];
                const chartEnd = chartDates[chartDates.length - 1];
                const allDates = [...chartDates, ...appendedPrices.map((r) => r.date)].sort();
                const newStart = allDates[0];
                const newEnd = allDates[allDates.length - 1];
                if (newStart < chartStart || newEnd > chartEnd) {
                    expandedRange = {start: newStart, end: newEnd};
                }
            }

            onsave?.(expandedRange);
        } catch (e: any) {
            logLocalError('Failed to save asset data:', e);
            // X-R46: what the server refused, in the interface language when coded; never Axios's «Request failed …».
            // The events' refusal arrives as an Error already worded by eventSaveErrorMessage, and keeps its text.
            const msg = saveErrorText(e, $t);
            const written = counts.pricesSaved > 0 || counts.pricesDeleted > 0;
            error = $t('dataEditor.saveFailed', {values: {error: msg}}) + (written ? `\n${$t('dataEditor.savePartial', {values: {saved: counts.pricesSaved, deleted: counts.pricesDeleted}})}` : '');
            notify({name: 'assets.data.saveFailed', detail: {error: msg, pricesSaved: counts.pricesSaved, pricesDeleted: counts.pricesDeleted}, toast: {variant: 'error', message: error}});
        } finally {
            saving = false;
        }
    }

    function handleCancel() {
        priceRows = chartDataToPriceRows(chartData);
        eventRows = eventsToEventRows(events);
        previewPoints = null;
        onpendingchange?.(null);
        oncancel?.();
    }

    // =========================================================================
    // Public API
    // =========================================================================

    /** Scroll to a specific date in the editor, optionally switching tab */
    export function scrollToDate(date: string, tab?: 'prices' | 'events') {
        if (tab && tab !== activeTab) {
            activeTab = tab;
            // Wait for tab to render, then scroll
            setTimeout(() => {
                if (tab === 'prices') {
                    priceEditor?.scrollToDate(date);
                } else {
                    eventEditor?.scrollToDate(date);
                }
            }, 250);
        } else if (activeTab === 'prices') {
            priceEditor?.scrollToDate(date);
        } else {
            eventEditor?.scrollToDate(date);
        }
    }
</script>

<div class="space-y-3">
    <!-- Error banner -->
    {#if error}
        <div class="bg-lf-danger-soft border border-lf-danger-line rounded-lg px-4 py-2 text-sm text-lf-danger-on-soft whitespace-pre-line" data-testid="asset-editor-error">
            {error}
        </div>
    {/if}

    <!-- Tab bar -->
    <div class="flex">
        <TabBar
            tabs={[
                {
                    id: 'prices',
                    icon: DollarSign,
                    label: $t('assetDetail.pricesTab'),
                    badge: priceDirtyCount,
                    testId: 'asset-editor-prices-tab',
                },
                {
                    id: 'events',
                    icon: CalendarClock,
                    label: $t('assetDetail.eventsTab'),
                    badge: eventDirtyCount,
                    testId: 'asset-editor-events-tab',
                },
            ]}
            bind:activeTab
            class="flex-1"
        />

        <!-- I-bis #3 — Currency label aligned right: "Prices in USD 🇺🇸" / "Events in USD 🇺🇸" -->
        {#if currency}
            <div class="ml-auto flex items-center gap-1 px-3 py-2 text-xs text-lf-muted" data-testid="asset-editor-currency-label">
                {#if activeTab === 'prices'}
                    {$t('assetDetail.pricesInCurrency', {values: {currency}})}
                {:else}
                    {$t('assetDetail.eventsInCurrency', {values: {currency}})}
                {/if}
                <span class="emoji-flag">{currencyFlag}</span>
            </div>
        {/if}
        <!-- One icon for the whole editor, prices and events (RN-13, B1): its title and ✕ belong to the page. -->
        <div class="flex shrink-0 items-center px-2">
            <DocsLink path="user/assets/detail/data-editor/" label={$t('assetDetail.docsHelp.dataEditor')} icon="book" size={16} testId="asset-editor-docs" />
        </div>
    </div>

    <!-- Data Editor: Prices -->
    {#if activeTab === 'prices'}
        <DataEditor bind:rows={priceRows} bind:this={priceEditor} columns={priceColumns} onchange={handlePriceDataChange}>
            {#snippet exportModal({open, setOpen})}
                <DataExportModal {open} title={$t('dataEditor.exportPrices')} onexport={(format) => downloadAssetBackup(assetId, 'prices', format)} onclose={() => setOpen(false)} />
            {/snippet}
            {#snippet importModal({open, setOpen, onimport})}
                <PriceDataImportModal {open} {currency} {onimport} onclose={() => setOpen(false)} />
            {/snippet}
        </DataEditor>
    {/if}

    <!-- Data Editor: Events -->
    {#if activeTab === 'events'}
        <DataEditor bind:rows={eventRows} bind:this={eventEditor} columns={eventColumns} importMatchKeys={['type']}>
            {#snippet exportModal({open, setOpen})}
                <DataExportModal {open} title={$t('dataEditor.exportEvents')} onexport={(format) => downloadAssetBackup(assetId, 'events', format)} onclose={() => setOpen(false)} />
            {/snippet}
            {#snippet importModal({open, setOpen, onimport})}
                <EventDataImportModal {open} onimport={(imported) => onimport(withoutProviderEvents(imported))} onclose={() => setOpen(false)} />
            {/snippet}
        </DataEditor>
    {/if}

    <!-- Save / Cancel bar -->
    <div class="flex items-center justify-end gap-2 px-1">
        <Button label={$t('dataEditor.save', {values: {n: _dirtyCount}})} icon={Save} variant="primary" disabled={_dirtyCount === 0} busy={saving} busyLabel={$t('dataEditor.saving')} onclick={handleSave} data-testid="asset-editor-save-btn" />
        <Button label={$t('common.cancel')} icon={X} onclick={handleCancel} data-testid="asset-editor-cancel-btn" />
    </div>
</div>
