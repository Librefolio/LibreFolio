<!--
  ExposureTable — Holdings snapshot table for open positions at the selected end date.

  Shows open holdings (snapshot at date_to), then, in italics at the bottom, the positions sold out inside the period
  (FB-13): they are no longer holdings, but they were part of the period and the chart of the positions can draw them.
  Columns: Asset, Δ P&L 1D, Δ P&L % 1D, P&L, P&L %, Annualized, YOC, Value,
  Weight, Quantity, Price (hidden), PMC (hidden), Oldest open lot (hidden), Broker.
  Sorted by value descending.

  Pattern: Svelte 5 Runes, DataTable, data-testid, dark mode.
-->
<script lang="ts">
    import {sameIdSet} from '$lib/features/brokers/lots/unifiedLotsTableHelpers';
    import {_} from '$lib/i18n';
    import {onMount, untrack} from 'svelte';
    import {assetRowActions} from './assetActions';
    import type {CellContext, ColumnDef} from '$lib/components/table/types';
    import DataTable from '$lib/components/table/DataTable.svelte';
    import BrokerBadge from '$lib/components/ui/display/BrokerBadge.svelte';
    import YieldOnCostCell from './YieldOnCostCell.svelte';
    import TweenedCell from '$lib/components/table/TweenedCell.svelte';
    import {ensureAssetsLoaded, getAssetInfo} from '$lib/stores/reference/assetStore';
    import type {BrokerLike} from '$lib/utils/broker/brokerColors';
    import {makePositionKey} from '$lib/features/dashboard/positionKey';
    import {watchPointedRow, type PointedPosition} from './rowPointing';
    import BrokerBadgeStack from '$lib/components/ui/display/BrokerBadgeStack.svelte';
    import type {CurrencyAmountFormatOptions} from '$lib/utils/currency/currencyFormat';
    import {tweenedAmountCell} from '$lib/components/table/tweenedCells';
    import {alignedMinFraction, floatDecimalText} from '$lib/utils/core/formatFixed';
    import {formatCompactQuantityHtml} from '$lib/utils/core/quantityHtml';
    import {shouldMaskAmount} from '$lib/utils/privacy/maskable';
    import {getAssetTypeIconUrl} from '$lib/utils/assetTypes';
    import {overflowScrollTextClass} from '$lib/utils/overflowScroll';
    import {attachOverflowMarqueeToDescendants} from '$lib/actions/scrollOnOverflow';
    import {escapeHtml} from '$lib/utils/core/escapeHtml';
    import {safeDecimal, safeNumber, safeScalar, safeString} from '$lib/types';
    import {directionBadgeHtml} from '$lib/features/brokers/lots/directionBadge';
    import {formatPercent} from '$lib/utils/core/formatPercent';
    import {signTone} from '$lib/theme/toneClasses';
    import {translateOr} from '$lib/utils/core/translateOr';
    import {assetIconFallbackAttributes} from '$lib/utils/icons/genericIcon';

    interface Holding {
        asset_id: number;
        asset_name: string;
        asset_ticker?: string | (string | null)[] | null;
        asset_type: string;
        broker_id?: number | (number | null)[] | null;
        broker_name?: string | (string | null)[] | null;
        /** The brokers the row stands for (project 74): several for an asset summed over them («Globale»). */
        broker_ids?: number[];
        quantity?: string | (string | null)[] | null;
        wac_per_unit?: string | (string | null)[] | null;
        current_price?: string | (string | null)[] | null;
        current_value?: string | (string | null)[] | null;
        nav_weight_percent?: string | (string | null)[] | null;
        gain_loss?: string | (string | null)[] | null;
        gain_loss_percent?: string | (string | null)[] | null;
        annualized_return?: string | (string | null)[] | null;
        yield_on_cost: YieldOnCostLike | (YieldOnCostLike | null)[];
        gain_loss_change_1d?: string | (string | null)[] | null;
        gain_loss_change_1d_percent?: string | (string | null)[] | null;
        oldest_open_lot_date?: string | (string | null)[] | null;
        /** `LONG` or `SHORT`, as the backend says: never derived from the quantity's sign. */
        direction?: unknown;
    }

    interface YieldOnCostLike {
        status: 'available' | 'no_income' | 'unavailable';
        value?: string | (string | null)[] | null;
        reason?: string | (string | null)[] | null;
        provenance: {
            window_start: string;
            window_end: string;
            first_pair_transaction_date?: string | (string | null)[] | null;
            gross_income_per_unit?: {code: string; amount: string} | ({code: string; amount: string} | null)[] | null;
            fx?: Array<{
                purpose: 'income' | 'wac';
                rate_date: string;
                from_currency: string;
                to_currency: string;
                days_back: number;
            }>;
            issue_date?: string | (string | null)[] | null;
            issue_pair?: string | (string | null)[] | null;
        };
    }

    /** A position the period's contribution lists as closed by its end (`is_fully_sold`): name, type and broker, nothing to value. */
    export interface SoldPosition {
        asset_id: number;
        asset_name: string;
        asset_ticker?: string | null;
        asset_type: string;
        broker_id?: number | null;
        broker_name?: string | null;
        broker_ids?: number[];
    }

    interface Props {
        holdings: Holding[];
        /** The positions sold out inside the period (FB-13): rows after the open ones, in italics, with no value; one row per position that is not open at the same broker. */
        soldPositions?: SoldPosition[];
        displayCurrency: string;
        brokers?: ReadonlyArray<BrokerLike>;
        onAnalyze?: (assetId: number) => void;
        /** Asset whose lot-analysis panel is open — its row stays tinted (F9). */
        analyzedAssetId?: number | null;
        /** Show a checkbox per row (Y5-2). Off by default: the table behaves as it always did. */
        selectable?: boolean;
        /** Row keys (`makePositionKey`) selected by the parent. Seeds and follows the table's selection WITHOUT calling `onSelectionChange` back; unknown keys are ignored. */
        selectedKeys?: string[];
        /** A user change of the selection: the selected rows in the table's current row order, `[]` when none is left. */
        onSelectionChange?: (rows: SelectedPosition[]) => void;
        /** The row the user points at, with the mouse or with the keyboard's focus; `null` when on none. The charts below light up its position. */
        onPoint?: (row: PointedPosition | null) => void;
    }

    /** One selected row, as `onSelectionChange` reports it. */
    export interface SelectedPosition {
        key: string;
        assetId: number;
        brokerId: number | null;
    }

    interface DisplayRow {
        key: string;
        assetId: number;
        assetName: string;
        assetType: string;
        brokerId: number | null;
        brokerName: string;
        broker: BrokerLike | null;
        /** «Globale» (project 74): the brokers of a row summed over several; one or none otherwise. */
        brokers: BrokerLike[];
        currentValue: number | null;
        navWeight: number | null;
        unrealizedPnl: number | null;
        unrealizedPnlPercent: number | null;
        annualizedReturn: number | null;
        yieldOnCost: YieldOnCostLike;
        yieldOnCostStatus: 'available' | 'no_income' | 'unavailable';
        yieldOnCostValue: number | null;
        gainLossChange1d: number | null;
        gainLossChange1dPercent: number | null;
        quantity: number | null;
        price: number | null;
        wacPerUnit: number | null;
        oldestOpenLotDate: string | null;
        /** A position sold out inside the period: no value, no weight, no yield (FB-13). */
        sold?: boolean;
        /** An open short position (SH-5): the row is badged. */
        short?: boolean;
    }

    // The type stays open: a retired prop (`navAmount`) may still be passed, and is ignored.
    let {holdings = [], soldPositions = [], displayCurrency = 'EUR', brokers = [], onAnalyze, analyzedAssetId = null, selectable = false, selectedKeys = undefined, onSelectionChange, onPoint}: Props & Record<string, unknown> = $props();

    let tableRef: DataTable<DisplayRow> | undefined = $state(undefined);
    let tableWrapperEl: HTMLDivElement | undefined = $state(undefined);

    onMount(async () => {
        await ensureAssetsLoaded();
    });

    // Cells are rendered as raw HTML strings (see the 'name' column below), so `use:` actions
    // can't attach to them directly — scan the wrapper for overflow-marquee candidates instead,
    // re-attaching automatically whenever rows are re-rendered (sort/filter/data refresh).
    onMount(() => {
        if (!tableWrapperEl) return;
        return attachOverflowMarqueeToDescendants(tableWrapperEl);
    });

    // Pointing: the charts below follow the row under the mouse or under the keyboard's focus (`rowPointing.ts`).
    onMount(() => {
        if (!tableWrapperEl) return;
        const positionOf = (rowId: string) => {
            const row = rows.find((candidate) => candidate.key === rowId);
            return row ? {key: row.key, assetId: row.assetId, assetName: row.assetName} : null;
        };
        return watchPointedRow(tableWrapperEl, positionOf, (position) => onPoint?.(position));
    });

    export function getTableRef() {
        return tableRef;
    }

    /**
     * A figure that moves to its new value after a refresh (86 ANIM step 2, `TweenedCell`). Its colour and its sign follow
     * the new value; a new display currency is another figure, so it jumps. Digits of one width (`tabular-nums`), so it does
     * not shake while it moves.
     */
    function figureCell(value: number, format: (shown: number) => string, classes = '') {
        return {type: 'custom' as const, component: TweenedCell, props: {value, format, jumpKey: displayCurrency, class: `tabular-nums ${classes}`}};
    }

    /** An amount of the table, animated and compact, its whole value to copy (DF-8h-3/5, `tweenedAmountCell`). */
    function amountCell(value: number, opts: CurrencyAmountFormatOptions = {}, classes = '') {
        return tweenedAmountCell(value, displayCurrency, opts, classes);
    }

    function signedAmountCell(value: number | null) {
        if (value == null) return '—';
        const classes = signTone(value, 'portfolio');
        return amountCell(value, {showSign: value !== 0}, `font-medium ${classes}`);
    }

    function percentChangeCell(value: number | null) {
        if (value == null) return '—';
        const classes = signTone(value, 'portfolio');
        return figureCell(value, (shown) => formatPercent(shown, {scale: 100}), `font-medium ${classes}`);
    }

    /**
     * A position quantity, compact, its whole value to copy, its decimals lined up with the page (DF-8h-4b, `ctx`);
     * masked under privacy (D5′), with its 📈 marker; an em dash when absent.
     */
    function quantityCell(value: number | null, ctx?: CellContext) {
        const text = value == null ? null : floatDecimalText(value);
        if (text === null) return '—';
        const minFraction = ctx === undefined ? 0 : alignedMinFraction(text, ctx.fractionDigits);
        return {type: 'html' as const, html: `${formatCompactQuantityHtml(text, {masked: true, minFraction})} 📈`};
    }

    /** What the quantity column lines up (DF-8h-4b): nothing while privacy masks it. */
    function quantityAlignText(value: number | null): string | null {
        return value == null || shouldMaskAmount() ? null : floatDecimalText(value);
    }

    /** A price per unit, public, compact: 2 decimals, or the first 2 significant digits of a price under 1 (DF-8h-3). */
    function unitPriceCell(value: number) {
        return amountCell(value, {sensitivity: 'public'});
    }

    function label(key: string, fallback: string): string {
        return translateOr($_, key, fallback);
    }

    /** The brokers of a row's `broker_ids` (project 74), as the panel knows them; an unknown one by its id. */
    function brokersOf(ids: number[] | undefined, brokerMap: Map<number, BrokerLike>): BrokerLike[] {
        return (ids ?? []).map((id) => brokerMap.get(id) ?? {id, name: `#${id}`});
    }

    /** The yield of a row that has none: the table reads a status, and this one says there is nothing to show. */
    const NO_YIELD: YieldOnCostLike = {status: 'unavailable', provenance: {window_start: '', window_end: ''}};

    let rows = $derived.by<DisplayRow[]>(() => {
        const brokerMap = new Map(brokers.map((broker) => [broker.id, broker]));

        const openRows = [...holdings]
            .map((holding) => {
                const brokerId = safeNumber(holding.broker_id);
                const broker = brokerId == null ? null : (brokerMap.get(brokerId) ?? null);
                const currentValue = safeDecimal(holding.current_value);
                const yieldOnCost = safeScalar(holding.yield_on_cost) as YieldOnCostLike;
                return {
                    key: makePositionKey(holding.asset_id, brokerId),
                    assetId: holding.asset_id,
                    assetName: holding.asset_name,
                    assetType: holding.asset_type,
                    brokerId,
                    brokerName:
                        safeString(holding.broker_name) ||
                        broker?.name ||
                        brokersOf(holding.broker_ids, brokerMap)
                            .map((entry) => entry.name)
                            .join(' · ') ||
                        '—',
                    broker,
                    brokers: brokersOf(holding.broker_ids, brokerMap),
                    short: holding.direction === 'SHORT',
                    currentValue,
                    // The backend's weight as it is (W7): null reads «—», never value / NAV computed here.
                    navWeight: safeDecimal(holding.nav_weight_percent),
                    unrealizedPnl: safeDecimal(holding.gain_loss),
                    unrealizedPnlPercent: safeDecimal(holding.gain_loss_percent),
                    annualizedReturn: safeDecimal(holding.annualized_return),
                    yieldOnCost,
                    yieldOnCostStatus: yieldOnCost.status,
                    yieldOnCostValue: safeDecimal(yieldOnCost.value),
                    gainLossChange1d: safeDecimal(holding.gain_loss_change_1d),
                    gainLossChange1dPercent: safeDecimal(holding.gain_loss_change_1d_percent),
                    quantity: safeDecimal(holding.quantity),
                    price: safeDecimal(holding.current_price),
                    wacPerUnit: safeDecimal(holding.wac_per_unit),
                    oldestOpenLotDate: safeString(holding.oldest_open_lot_date),
                };
            })
            .filter((row) => row.quantity == null || row.quantity !== 0)
            .sort((a, b) => (b.currentValue ?? 0) - (a.currentValue ?? 0));

        // The positions sold out inside the period come last, once each, unless the position is open at that broker (FB-13).
        const known = new Set(openRows.map((row) => row.key));
        const soldRows: DisplayRow[] = [];
        for (const position of soldPositions) {
            const brokerId = position.broker_id ?? null;
            const key = makePositionKey(position.asset_id, brokerId);
            if (known.has(key)) continue;
            known.add(key);
            soldRows.push({
                key,
                assetId: position.asset_id,
                assetName: position.asset_name,
                assetType: position.asset_type,
                brokerId,
                brokerName: position.broker_name || (brokerId == null ? null : (brokerMap.get(brokerId)?.name ?? null)) || '—',
                broker: brokerId == null ? null : (brokerMap.get(brokerId) ?? null),
                brokers: brokersOf(position.broker_ids, brokerMap),
                currentValue: null,
                navWeight: null,
                unrealizedPnl: null,
                unrealizedPnlPercent: null,
                annualizedReturn: null,
                yieldOnCost: NO_YIELD,
                yieldOnCostStatus: 'unavailable',
                yieldOnCostValue: null,
                gainLossChange1d: null,
                gainLossChange1dPercent: null,
                quantity: null,
                price: null,
                wacPerUnit: null,
                oldestOpenLotDate: null,
                sold: true,
            });
        }
        return [...openRows, ...soldRows];
    });

    let columns = $derived.by<ColumnDef<DisplayRow>[]>(() => {
        const assetColumn: ColumnDef<DisplayRow> = {
            id: 'asset',
            header: () => $_('common.asset'),
            type: 'text',
            width: 240,
            minWidth: 220,
            maxWidth: 420,
            resizable: true,
            sortable: true,
            getValue: (row) => row.assetName,
            cell: (row) => {
                const info = getAssetInfo(row.assetId);
                const typeIconSrc = info?.icon_url || getAssetTypeIconUrl(row.assetType) || '';
                const nameHtml = escapeHtml(row.assetName);
                const typeIconHtml = typeIconSrc ? `<img src="${escapeHtml(typeIconSrc)}" alt="${escapeHtml(row.assetType)}" class="w-4 h-4 rounded object-contain shrink-0"${assetIconFallbackAttributes(!!info?.icon_url, row.assetType)} />` : '';
                return {
                    type: 'html',
                    html: `<div class="flex items-center gap-1.5 min-w-0">${typeIconHtml}<span class="flex-1 min-w-0 ${overflowScrollTextClass} font-medium text-lf-secondary" title="${nameHtml}">${nameHtml}</span>${row.short ? directionBadgeHtml('SHORT', translateOr($_, 'brokers.lots.directionShort', 'SHORT'), 'shrink-0') : ''}</div>`,
                };
            },
        };

        const brokerColumn: ColumnDef<DisplayRow> = {
            id: 'broker',
            header: () => $_('brokers.title') || 'Broker',
            type: 'text',
            width: 130,
            minWidth: 120,
            maxWidth: 220,
            resizable: true,
            sortable: true,
            getValue: (row) => row.brokerName,
            cell: (row) => {
                // «Globale» (project 74): the brokers of an asset summed over several, as icons
                if (row.brokers.length > 1) return {type: 'custom', component: BrokerBadgeStack, props: {brokers: row.brokers, countLabel: $_('dashboard.groupBy.brokerCount', {values: {count: row.brokers.length}})}};
                // A «Globale» row of one broker names it in `broker_ids` only (project 74): its badge as a per-broker row's
                const broker = row.broker ?? row.brokers[0] ?? null;
                if (!broker && row.brokerId == null) return '—';
                return {
                    type: 'custom',
                    component: BrokerBadge,
                    props: {
                        broker: broker ?? {id: row.brokerId ?? 0, name: row.brokerName},
                        size: 16,
                        showName: true,
                        tooltip: row.brokerName,
                    },
                };
            },
        };

        return [
            assetColumn,
            {
                id: 'pnl-change-1d',
                header: () => $_('dashboard.pnlChange1d') || 'Δ P&L vs yesterday',
                headerTooltip: () => $_('dashboard.pnlChange1dTooltip') || "Change in unrealized P&L vs yesterday, holding today's quantity constant.",
                type: 'number',
                align: 'right',
                width: 190,
                minWidth: 170,
                maxWidth: 300,
                resizable: true,
                sortable: true,
                getValue: (row) => row.gainLossChange1d ?? 0,
                cell: (row) => signedAmountCell(row.gainLossChange1d),
            },
            {
                id: 'pnl-change-1d-percent',
                header: () => $_('dashboard.pnlChange1dPercent') || 'Δ P&L %',
                headerTooltip: () => $_('dashboard.pnlChange1dPercentTooltip') || "Δ P&L vs yesterday as a percentage of yesterday's unrealized P&L.",
                type: 'number',
                align: 'right',
                width: 120,
                minWidth: 110,
                maxWidth: 190,
                resizable: true,
                sortable: true,
                getValue: (row) => row.gainLossChange1dPercent ?? 0,
                cell: (row) => percentChangeCell(row.gainLossChange1dPercent != null ? row.gainLossChange1dPercent / 100 : null),
            },
            {
                id: 'pnl',
                header: () => $_('dashboard.unrealizedPnl'),
                type: 'number',
                align: 'right',
                width: 180,
                minWidth: 160,
                maxWidth: 280,
                resizable: true,
                sortable: true,
                getValue: (row) => row.unrealizedPnl ?? 0,
                cell: (row) => signedAmountCell(row.unrealizedPnl),
            },
            {
                id: 'pnl-percent',
                header: () => $_('dashboard.unrealizedPnlPercent') || 'P&L %',
                headerTooltip: () => $_('dashboard.unrealizedPnlPercentTooltip') || 'Unrealized P&L as a percentage of the residual cost basis (Unrealized P&L / cost basis).',
                type: 'number',
                align: 'right',
                width: 110,
                minWidth: 100,
                maxWidth: 180,
                resizable: true,
                sortable: true,
                getValue: (row) => row.unrealizedPnlPercent ?? 0,
                cell: (row) => percentChangeCell(row.unrealizedPnlPercent),
            },
            {
                id: 'annualized-return',
                header: () => $_('dashboard.annualizedReturn') || 'Annualized',
                headerTooltip: () => $_('dashboard.annualizedReturnTooltip') || 'P&L % annualized (CAGR) over the holding window (from the oldest open lot), for comparison across positions held for different durations.',
                type: 'number',
                align: 'right',
                width: 120,
                minWidth: 100,
                maxWidth: 180,
                resizable: true,
                sortable: true,
                getValue: (row) => row.annualizedReturn ?? 0,
                cell: (row) => percentChangeCell(row.annualizedReturn),
            },
            {
                id: 'yield-on-cost',
                header: () => label('dashboard.yieldOnCost', 'YOC'),
                displayName: () => label('dashboard.yieldOnCostDisplayName', 'Yield on Cost (YOC)'),
                headerTooltip: () => label('dashboard.yieldOnCostTooltip', 'Compares gross dividends and interest recorded over the last year with the average purchase price (WAC).'),
                headerTooltipUrl: '/mkdocs/financial-theory/technical-analysis/performance-metrics/portfolio-engine/yield-on-cost/',
                type: 'number',
                align: 'right',
                width: 120,
                minWidth: 105,
                maxWidth: 180,
                resizable: true,
                sortable: true,
                getValue: (row) => (row.yieldOnCostStatus === 'no_income' ? 0 : row.yieldOnCostStatus === 'available' ? row.yieldOnCostValue : null),
                cell: (row) =>
                    row.sold
                        ? '—'
                        : {
                              type: 'custom',
                              component: YieldOnCostCell,
                              props: {result: row.yieldOnCost},
                          },
            },
            {
                id: 'value',
                header: () => $_('common.value'),
                type: 'number',
                align: 'right',
                width: 180,
                minWidth: 160,
                maxWidth: 280,
                resizable: true,
                sortable: true,
                getValue: (row) => row.currentValue ?? 0,
                cell: (row) => (row.currentValue == null ? '—' : amountCell(row.currentValue)),
            },
            {
                id: 'weight',
                header: () => $_('dashboard.navWeight') || 'Weight',
                type: 'number',
                align: 'right',
                width: 100,
                minWidth: 90,
                maxWidth: 160,
                resizable: true,
                sortable: true,
                getValue: (row) => row.navWeight ?? 0,
                cell: (row) => (row.navWeight == null ? formatPercent(row.navWeight, {signed: false, digits: 1}) : figureCell(row.navWeight, (shown) => formatPercent(shown, {signed: false, digits: 1}))),
            },
            {
                id: 'quantity',
                header: () => $_('dashboard.quantity') || 'Quantity',
                type: 'number',
                align: 'right',
                width: 120,
                minWidth: 100,
                maxWidth: 200,
                resizable: true,
                sortable: true,
                getValue: (row) => row.quantity ?? 0,
                cell: (row, ctx) => quantityCell(row.quantity, ctx),
                alignDecimals: (row) => quantityAlignText(row.quantity),
            },
            {
                id: 'price',
                header: () => $_('dashboard.price') || 'Price',
                type: 'number',
                align: 'right',
                width: 180,
                minWidth: 160,
                maxWidth: 280,
                resizable: true,
                sortable: true,
                hiddenByDefault: true,
                getValue: (row) => row.price ?? 0,
                // Public, like the same quote in AssetTable. Until 2026-09-23 it was masked
                // on purpose: the row also carried `quantity`, visible by D5, and
                // quantity × price reconstructs `value`. D5′ masks the quantity beside it,
                // so the reason is gone, and a market price is not patrimony.
                cell: (row) => (row.price == null ? '—' : unitPriceCell(row.price)),
            },
            {
                id: 'pmc',
                header: () => $_('dashboard.pmc') || 'PMC',
                headerTooltip: () => $_('dashboard.pmcTooltip') || 'Average cost per unit of the currently open position.',
                type: 'number',
                align: 'right',
                width: 180,
                minWidth: 160,
                maxWidth: 280,
                resizable: true,
                sortable: true,
                hiddenByDefault: true,
                getValue: (row) => row.wacPerUnit ?? 0,
                // The WAC per unit is admissible (product owner, 2026-09-22); masked only while the quantity was visible.
                cell: (row) => (row.wacPerUnit == null ? '—' : unitPriceCell(row.wacPerUnit)),
            },
            {
                id: 'oldest-open-lot',
                header: () => $_('dashboard.oldestOpenLotDate') || 'Oldest open lot',
                headerTooltip: () => $_('dashboard.oldestOpenLotDateTooltip') || 'Opening date of the oldest FIFO lot still open for this position.',
                type: 'date',
                align: 'right',
                width: 150,
                minWidth: 130,
                maxWidth: 220,
                resizable: true,
                sortable: true,
                hiddenByDefault: true,
                getValue: (row) => row.oldestOpenLotDate ?? '',
                cell: (row) => (row.oldestOpenLotDate ? {type: 'date' as const, value: row.oldestOpenLotDate, format: 'date' as const} : '—'),
            },
            brokerColumn,
        ];
    });

    let tableEmptyMessage = $derived($_('dashboard.noPositions') || 'No holdings at the selected date');

    // Row selection (Y5-2). `appliedKeys` is what the table holds; `syncingSelection` mutes the
    // callback while the parent's `selectedKeys` are pushed in, so a sync never echoes back.
    // Both are plain variables on purpose: the sync effect must not re-run because of them.
    let syncingSelection = false;
    const seedKeys: string[] = untrack(() => (selectedKeys ?? []).filter((key) => rows.some((row) => row.key === key)));
    let appliedKeys: string[] = seedKeys;

    function handleTableSelectionChange(selectedIds: string[]): void {
        const selected = new Set(selectedIds);
        const rowByKey = new Map(rows.map((row) => [row.key, row]));
        // Table order (the current sort), not click order; keys that are not rows are dropped.
        const orderedKeys = (tableRef?.getSortedRowIds() ?? rows.map((row) => row.key)).filter((key) => selected.has(key) && rowByKey.has(key));
        appliedKeys = orderedKeys;
        if (syncingSelection) return;
        onSelectionChange?.(orderedKeys.map((key) => ({key, assetId: rowByKey.get(key)!.assetId, brokerId: rowByKey.get(key)!.brokerId})));
    }

    $effect(() => {
        if (!tableRef || selectedKeys === undefined) return;
        const validKeys = selectedKeys.filter((key) => rows.some((row) => row.key === key));
        if (sameIdSet(validKeys, appliedKeys)) return;
        syncingSelection = true;
        try {
            tableRef.clearSelection();
            for (const key of validKeys) tableRef.toggleRowSelectionById(key);
        } finally {
            syncingSelection = false;
        }
        appliedKeys = validKeys;
    });

    const rowActions = assetRowActions<DisplayRow>({t: (key) => $_(key), assetIdOf: (row) => row.assetId, onAnalyze: () => onAnalyze});
</script>

<div data-testid="exposure-table" bind:this={tableWrapperEl}>
    <DataTable
        bind:this={tableRef}
        data={rows}
        {columns}
        getRowId={(row) => row.key}
        storageKey="dashboard-holdings-v5"
        enableSelection={selectable}
        selectionMode={selectable ? 'multi' : 'none'}
        initialSelectedIds={selectable ? seedKeys : undefined}
        onSelectionChange={selectable ? handleTableSelectionChange : undefined}
        enableActions={true}
        enablePagination={true}
        defaultPageSize={25}
        enableColumnVisibility={true}
        enableColumnFilters={false}
        enableSorting={true}
        enableColumnResize={true}
        enableContextMenu={true}
        tableLayout="fixed"
        {rowActions}
        getRowClass={(row) => `${row.sold ? 'italic' : ''} ${row.assetId === analyzedAssetId ? 'row-analyzed' : ''}`.trim()}
        emptyMessage={tableEmptyMessage}
    />
</div>
