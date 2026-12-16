/**
 * The cells of the Lots table (`UnifiedLotsTable.svelte`): each one turns a row into what the table draws, HTML with
 * escaped text. The footer's figures come from `unifiedLotsTableHelpers.ts` (D-MF6(b)).
 */
import {formatCellDate} from '$lib/components/table/dataTableLogic';
import type {CellContent, CellContext, FooterCellContent, HtmlCell} from '$lib/components/table/types';
import {safeDecimal, safeNumber} from '$lib/types';
import type {BrokerLike} from '$lib/utils/broker/brokerColors';
import {getBrokerIconHtmlById} from '$lib/utils/broker/brokerHelpers';
import {escapeHtml} from '$lib/utils/core/escapeHtml';
import {formatPercent as sharedFormatPercent} from '$lib/utils/core/formatPercent';
import {translateOr} from '$lib/utils/core/translateOr';
import {floatDecimalText} from '$lib/utils/core/formatFixed';
import {formatCompactCurrencyAmountHtml, type CurrencyAmountFormatOptions} from '$lib/utils/currency/currencyFormat';
import {SIGN_TEXT} from '$lib/theme/toneClasses';
import type {RewardEntry} from './rewardLotGroups';
import type {DisplayRow, LotSummarySchema} from './unifiedLotsRows';
import {resolveQbqScale, scaleUnitPrice} from './lotWacPriceChartHelpers';
import {formatLotQuantityCellHtml, formatLotQuantityMasked, lotQuantityAlignTexts, lotQuantityHtml, selectionReturn, sumCompleteOrNull, sumNumeric, weightedAverageCompleteOrNull, type LotCostBasisKind, type LotState} from './unifiedLotsTableHelpers';
import {groupCostBasis} from './unifiedLotsRows';

interface LotCellsContext {
    /** A translated text, or the fallback when the key is missing. */
    label: (key: string, fallback: string) => string;
    /** The interface's translator, read at the moment of use. */
    translate: () => (key: string, options?: {values: Record<string, string | number>}) => string;
    currency: () => string;
    /** The asset's quote_base_quantity (e.g. 100 for bonds priced per 100 nominal): unit prices arrive per single unit
     * and are written per this many, as the price chart's axis reads them. */
    quoteBaseQuantity: () => number;
    brokers: () => ReadonlyArray<BrokerLike>;
    brokerName: (brokerId: number | null | undefined) => string;
    isGroupOpen: (rowId: string) => boolean;
    isEntryListOpen: (rowId: string) => boolean;
    toggleGroup: (rowId: string) => void;
    toggleEntries: (rowId: string) => void;
    openCustody: (lot: LotSummarySchema) => void;
}

export function createLotCells(context: LotCellsContext) {
    const {label, brokerName: getBrokerName} = context;
    const _ = (key: string, options?: {values: Record<string, string | number>}): string => context.translate()(key, options);

    /** These come from the API as fractions, hence scale 100. */
    const formatPercent = (value: number | null): string => sharedFormatPercent(value, {scale: 100});

    function stateLabel(state: LotState): string {
        switch (state) {
            case 'OPEN':
                return label('brokers.lots.states.OPEN', 'Open');
            case 'PARTIALLY_CLOSED':
                return label('brokers.lots.states.PARTIALLY_CLOSED', 'Partial');
            case 'CLOSED':
                return label('brokers.lots.states.CLOSED', 'Closed');
            case 'DISTRIBUTED':
                return label('brokers.lots.states.DISTRIBUTED', 'Distributed');
            case 'IN_TRANSIT':
                return label('brokers.lots.states.IN_TRANSIT', 'In transit');
            case 'DEGRADED':
                return label('brokers.lots.states.DEGRADED', 'Degraded');
        }
    }

    function directionLabel(direction: 'LONG' | 'SHORT'): string {
        return direction === 'LONG' ? label('brokers.lots.directionLong', 'LONG') : label('brokers.lots.directionShort', 'SHORT');
    }

    function directionCell(direction: 'LONG' | 'SHORT'): HtmlCell {
        const long = direction === 'LONG';
        /* colour: closest role, to review: LONG/SHORT is a direction, not a state; success and danger tints are the nearest (not gain/loss, rule 7) */
        const classes = long ? 'border border-lf-success-line bg-lf-success-soft text-lf-success-on-soft' : 'border border-lf-danger-line bg-lf-danger-soft text-lf-danger-on-soft';
        const arrow = long ? '↗' : '↘';
        return {
            type: 'html',
            html: `<span class="inline-flex items-center gap-1 rounded-full px-2 py-1 text-xs font-semibold ${classes}">${arrow}<span>${escapeHtml(directionLabel(direction))}</span></span>`,
        };
    }

    /** The first cell of a group row (STK-2c): the open/close chevron, the rewards dot, «N rewards» and the dates. */
    function groupHeadCell(row: DisplayRow): HtmlCell {
        const head = row.groupHead!;
        const open = context.isGroupOpen(row.rowId);
        const title = translateOr((key) => _(key, {values: {n: head.size}}), 'brokers.lots.rewardGroup.title', `${head.size} rewards`);
        const toggle = label(open ? 'brokers.lots.rewardGroup.close' : 'brokers.lots.rewardGroup.open', open ? 'Hide the reward lots' : 'Show the reward lots');
        const day = (value: string): string => formatCellDate(value, 'date', {today: _('date.today') || 'Today', yesterday: _('date.yesterday') || 'Yesterday'});
        const dates = head.firstDate === head.lastDate ? day(head.firstDate) : `${day(head.firstDate)} → ${day(head.lastDate)}`;
        return {
            type: 'html',
            html: `<span class="inline-flex items-start gap-1.5" data-testid="reward-group-head" data-group-id="${escapeHtml(row.rowId)}" data-state="${open ? 'open' : 'closed'}" aria-expanded="${open}" title="${escapeHtml(toggle)}"><span class="w-3 text-lf-secondary" aria-hidden="true">${open ? '▾' : '▸'}</span><span class="reward-group-dot mt-1.5 inline-block size-2 shrink-0 rounded-full" aria-hidden="true"></span><span class="flex flex-col"><span class="font-semibold text-lf-primary">${escapeHtml(title)}</span><span class="text-xs text-lf-muted tabular-nums">${escapeHtml(dates)}</span></span></span>`,
            onClick: () => context.toggleGroup(row.rowId),
        };
    }

    const dayText = (value: string): string => formatCellDate(value, 'date', {today: _('date.today') || 'Today', yesterday: _('date.yesterday') || 'Yesterday'});
    const rewardTag = (): string => `<span class="rounded bg-lf-cat-index-soft px-1 text-[11px] font-medium text-lf-cat-index-on-soft" data-testid="reward-lot-tag">${escapeHtml(label('transactions.types.REWARD', 'Reward'))}</span>`;

    /** The date of a lot: with the reward tag on a lot a REWARD opened (the mockup of STK-2c); on a lot rewards entered, the
     *  chevron that lists them and how many they are; every other lot keeps the plain date cell. */
    function openingDateCell(row: DisplayRow): CellContent {
        const isReward = row.lot.opening_kind === 'REWARD';
        if (!isReward && !row.entryCount) return {type: 'date', value: row.openingDate, format: 'date'};
        const date = `<span class="inline-flex max-w-full flex-wrap items-center gap-x-1.5"><span>${escapeHtml(dayText(row.openingDate))}</span>${isReward ? rewardTag() : ''}</span>`;
        if (!row.entryCount) return {type: 'html', html: date};
        const open = context.isEntryListOpen(row.rowId);
        const count = translateOr((key) => _(key, {values: {n: row.entryCount ?? 0}}), 'brokers.lots.rewardGroup.title', `${row.entryCount} rewards`);
        const toggle = open ? label('brokers.lots.rewardEntry.close', 'Hide the rewards that entered this lot') : label('brokers.lots.rewardEntry.open', 'Show the rewards that entered this lot');
        return {
            type: 'html',
            html: `<span class="inline-flex items-start gap-1.5" data-testid="reward-entries-toggle" data-lot-id="${row.lotId}" data-state="${open ? 'open' : 'closed'}" aria-expanded="${open}" title="${escapeHtml(toggle)}"><span class="w-3 text-lf-secondary" aria-hidden="true">${open ? '▾' : '▸'}</span><span class="flex flex-col items-start text-left">${date}<span class="text-xs text-lf-muted">${escapeHtml(count)}</span></span></span>`,
            onClick: () => context.toggleEntries(row.rowId),
        };
    }

    /** The first cell of a reward that entered a lot: its day, the reward tag and the units the lot took — inside a
     *  sentence, which cannot carry a copy text of its own, so every digit (DF-8h-4). */
    function rewardEntryCell(entry: RewardEntry): HtmlCell {
        const units = entry.quantity == null ? '—' : _('brokers.lots.rewardEntry.units', {values: {quantity: formatLotQuantityMasked(entry.quantity, 'detail')}});
        return {
            type: 'html',
            html: `<span class="flex flex-col items-start text-left" data-testid="reward-entry" data-transaction-id="${entry.transactionId}"><span class="inline-flex max-w-full flex-wrap items-center gap-x-1.5"><span>${escapeHtml(dayText(entry.date))}</span>${rewardTag()}</span><span class="text-xs tabular-nums text-lf-muted" data-testid="reward-entry-units">${escapeHtml(units)}</span></span>`,
        };
    }

    function statusBadgeHtml(state: LotState, secondary: boolean): string {
        /* colour: closest role, to review: lot states on success, warning, neutral, info and danger tints; DISTRIBUTED stays violet (categorical) */
        const classes =
            state === 'OPEN'
                ? 'border border-lf-success-line bg-lf-success-soft text-lf-success-on-soft'
                : state === 'PARTIALLY_CLOSED'
                  ? 'border border-lf-warning-line bg-lf-warning-soft text-lf-warning-on-soft'
                  : state === 'CLOSED'
                    ? 'border border-lf-subtle bg-lf-neutral text-lf-secondary'
                    : state === 'DISTRIBUTED'
                      ? 'border border-violet-200 bg-violet-50 text-violet-700 dark:border-violet-800/70 dark:bg-violet-950/40 dark:text-violet-300'
                      : state === 'IN_TRANSIT'
                        ? 'border border-lf-info-line bg-lf-info-soft text-lf-info-on-soft'
                        : 'border border-lf-danger-line bg-lf-danger-soft text-lf-danger-on-soft';
        const size = secondary ? 'px-1.5 py-0.5 text-[11px]' : 'px-2 py-1 text-xs';
        return `<span class="inline-flex items-center rounded-full font-semibold ${size} ${classes}">${escapeHtml(stateLabel(state))}</span>`;
    }

    function statusCell(row: DisplayRow): HtmlCell {
        const secondary = row.secondaryStates.filter((state) => state !== row.primaryState);
        return {
            type: 'html',
            html: `<div class="flex flex-wrap items-center gap-1.5">${statusBadgeHtml(row.primaryState, false)}${secondary.map((state) => statusBadgeHtml(state, true)).join('')}</div>`,
        };
    }

    /**
     * The open quantity (`open / original` for a partial lot): compact, each number with its whole value to copy, its
     * decimals lined up with the column on its page (DF-8h-4b, `ctx`); masked under privacy (D5′).
     */
    function quantityCell(row: DisplayRow, ctx?: CellContext): HtmlCell | string {
        if (row.primaryState === 'CLOSED') return '—';
        const content = formatLotQuantityCellHtml(row.quantityOpen, row.quantityOriginal, row.primaryState === 'PARTIALLY_CLOSED', {alignTo: ctx?.fractionDigits});
        return {
            type: 'html',
            html: `<span class="font-medium tabular-nums text-lf-secondary">${content}</span>`,
        };
    }

    /** What the open quantity's column lines up (DF-8h-4b): the numbers its cell shows, none for a closed lot or masked. */
    function quantityAlignTexts(row: DisplayRow): string[] | null {
        if (row.primaryState === 'CLOSED') return null;
        return row.primaryState === 'PARTIALLY_CLOSED' ? lotQuantityAlignTexts(row.quantityOpen, row.quantityOriginal) : lotQuantityAlignTexts(row.quantityOpen);
    }

    /** A quantity alone (the original, the footer's sum): compact, its whole value to copy; masked under privacy (D5′). */
    function quantityValueCell(value: number | null, ctx?: CellContext): HtmlCell | string {
        if (value == null) return '—';
        return {
            type: 'html',
            html: `<span class="font-medium tabular-nums text-lf-secondary">${lotQuantityHtml(value, {alignTo: ctx?.fractionDigits})}</span>`,
        };
    }

    /**
     * An amount of a table, compact (DF-8h-5): the double's decimal text (`floatDecimalText`), its whole value to copy
     * when digits were dropped. Personal unless `opts` says otherwise.
     */
    function compactAmountHtml(value: number, opts: CurrencyAmountFormatOptions = {}): string {
        const text = floatDecimalText(value);
        return text == null ? '—' : formatCompactCurrencyAmountHtml(text, context.currency(), opts);
    }

    function currencyCell(value: number | null): HtmlCell | string {
        if (value == null) return '—';
        return {
            type: 'html',
            html: `<span class="font-medium tabular-nums text-lf-secondary">${compactAmountHtml(value)}</span>`,
        };
    }

    /**
     * A price per unit. Public: the product owner ruled that a price is not patrimony and that
     * a purchase price is admissible (2026-09-22). It used to be masked with the other amounts
     * while the open quantity beside it was visible, since quantity × price rebuilds the value;
     * the quantity is masked now (D5′), so the price has nothing left to reveal. Compact, its whole value to copy (DF-8h-1).
     */
    function unitPriceCell(perUnit: number | null): HtmlCell | string {
        // Per single unit as the API sends it, written on the asset's quote scale (a bond quoted per 100: 98.70, not 0.987).
        const value = scaleUnitPrice(perUnit, resolveQbqScale(context.quoteBaseQuantity()));
        if (value == null) return '—';
        return {
            type: 'html',
            html: `<span class="font-medium tabular-nums text-lf-secondary">${compactAmountHtml(value, {sensitivity: 'public'})}</span>`,
        };
    }

    function signedAmountCell(value: number | null): HtmlCell | string {
        if (value == null) return '—';
        const classes = value > 0 ? SIGN_TEXT.portfolio.gain : value < 0 ? SIGN_TEXT.portfolio.loss : SIGN_TEXT.portfolio.zero;
        return {
            type: 'html',
            html: `<span class="font-medium tabular-nums ${classes}">${compactAmountHtml(value, {showSign: value !== 0})}</span>`,
        };
    }

    function signedPercentCell(value: number | null): HtmlCell | string {
        if (value == null) return '—';
        const classes = value > 0 ? SIGN_TEXT.portfolio.gain : value < 0 ? SIGN_TEXT.portfolio.loss : SIGN_TEXT.portfolio.zero;
        return {
            type: 'html',
            html: `<span class="font-medium tabular-nums ${classes}">${escapeHtml(formatPercent(value))}</span>`,
        };
    }

    /** «—» with its reason: a free reward has no percentage, a lot whose cost is not known has no gain (EX-L1). */
    function costBasisDashCell(costBasis: LotCostBasisKind): HtmlCell | null {
        if (costBasis === 'KNOWN') return null;
        const text = costBasis === 'FREE_REWARD' ? label('brokers.lots.freeRewardNoReturn', 'Free reward: a gain with no cost has no percentage') : label('brokers.lots.costUnknown', 'Unknown cost: no gain can be computed');
        return {
            type: 'html',
            html: `<span class="tabular-nums text-lf-muted" data-testid="lot-cost-basis-dash" data-cost-basis="${costBasis}">—</span>`,
            tooltip: {text, position: 'top', maxWidth: '260px'},
        };
    }

    /** A gain: «—» with its reason when the lot's cost is not known. */
    function gainCell(value: number | null, costBasis: LotCostBasisKind): HtmlCell | string {
        return value == null && costBasis === 'UNKNOWN' ? costBasisDashCell(costBasis)! : signedAmountCell(value);
    }

    /** A return: «—» with its reason for a free reward or an unknown cost; the free rewards' gain apart, under it. */
    function returnCell(value: number | null, costBasis: LotCostBasisKind, freeRewardGain: number | null = null): HtmlCell | string {
        if (value == null) {
            const dash = costBasisDashCell(costBasis);
            if (dash) return dash;
        }
        const cell = signedPercentCell(value);
        if (freeRewardGain == null) return cell;
        const percent = typeof cell === 'string' ? `<span class="tabular-nums text-lf-muted">${escapeHtml(cell)}</span>` : cell.html;
        const apart = `<span class="text-[11px] tabular-nums text-lf-secondary" data-testid="lot-free-reward-gain">${escapeHtml(label('brokers.lots.freeRewardGain', 'From free rewards'))}: ${compactAmountHtml(freeRewardGain, {showSign: freeRewardGain !== 0})}</span>`;
        return {type: 'html', html: `<span class="inline-flex flex-col items-end">${percent}${apart}</span>`};
    }

    function netUnavailableCell(): HtmlCell {
        const tip = escapeHtml(label('brokers.lots.netMetricsUnavailable', 'Net metrics unavailable: degraded economic pool'));
        return {
            type: 'html',
            html: `<span class="tabular-nums text-lf-muted" title="${tip}">—</span>`,
        };
    }

    function netAmountCell(row: DisplayRow): HtmlCell | string {
        return row.netMetricsStatus === 'UNAVAILABLE' ? netUnavailableCell() : gainCell(row.netTotalPnl, row.costBasis);
    }

    function netReturnCell(row: DisplayRow): HtmlCell | string {
        return row.netMetricsStatus === 'UNAVAILABLE' ? netUnavailableCell() : returnCell(row.netTotalReturn, row.costBasis);
    }

    function buildCustodyTooltip(row: DisplayRow): string {
        if (row.custodySlices.length === 0) return '';
        const lines = row.custodySlices.map((slice) => {
            const brokerId = safeNumber(slice.broker_id);
            const name = slice.custody_type === 'IN_TRANSIT' && brokerId == null ? label('brokers.lots.inTransit', 'In transit') : getBrokerName(brokerId);
            return `<div class="flex items-center justify-between gap-3"><span>${escapeHtml(name)}</span><span class="font-medium tabular-nums">${escapeHtml(formatLotQuantityMasked(safeDecimal(slice.quantity), 'detail'))}</span></div>`;
        });
        return `<div class="space-y-1"><div class="font-semibold">${escapeHtml(label('brokers.lots.custody', 'Custody'))}</div>${lines.join('')}</div>`;
    }

    function custodyCell(row: DisplayRow): HtmlCell | string {
        const custody = row.custodySlices;
        if (custody.length === 0) return '—';

        const brokerIds = Array.from(new Set(custody.map((slice) => safeNumber(slice.broker_id)).filter((brokerId): brokerId is number => brokerId != null)));
        const hasInTransit = custody.some((slice) => slice.custody_type === 'IN_TRANSIT');
        const tooltip = buildCustodyTooltip(row);

        if (brokerIds.length === 1 && !hasInTransit && custody.length === 1) {
            const brokerId = brokerIds[0];
            const brokerName = getBrokerName(brokerId);
            const brokerIcon = getBrokerIconHtmlById(brokerId, context.brokers(), {
                width: 16,
                height: 16,
                className: 'shrink-0 rounded-full object-cover',
                alt: brokerName,
                style: 'flex-shrink:0;border-radius:9999px;object-fit:cover;',
            });
            return {
                type: 'html',
                html: `<span class="inline-flex max-w-full items-center gap-1.5" data-testid="unified-lots-custody-${row.lotId}"><span class="inline-flex shrink-0 items-center">${brokerIcon}</span><span class="truncate text-sm">${escapeHtml(brokerName)}</span></span>`,
                tooltip: tooltip ? {html: tooltip, position: 'top', maxWidth: '280px'} : undefined,
                onClick: () => context.openCustody(row.lot),
            };
        }

        const distributedLabel = brokerIds.length > 1 ? label('brokers.lots.brokersCount', '{count} brokers').replace('{count}', String(brokerIds.length)) : label('brokers.lots.inTransit', 'In transit');
        /* colour: closest role, to review: the transit badge, sky blue as in the status badge, on the info tint */
        const transitBadge = hasInTransit ? `<span class="rounded-full border border-lf-info-line bg-lf-info-soft px-1.5 py-0.5 text-[11px] font-semibold text-lf-info-on-soft">${escapeHtml(label('brokers.lots.inTransitShort', 'Transit'))}</span>` : '';
        return {
            type: 'html',
            html: `<span class="inline-flex max-w-full items-center gap-1.5" data-testid="unified-lots-custody-${row.lotId}"><span class="rounded-full border border-violet-200 bg-violet-50 px-2 py-1 text-xs font-semibold text-violet-700 dark:border-violet-800/70 dark:bg-violet-950/40 dark:text-violet-300">${escapeHtml(distributedLabel)}</span>${transitBadge}</span>`,
            tooltip: {html: tooltip, position: 'top', maxWidth: '280px'},
            onClick: () => context.openCustody(row.lot),
        };
    }

    function buildFooterCells(footerRows: DisplayRow[]): Record<string, FooterCellContent> {
        // Amounts that can be unknown total only when every row is known; a partial sum would read as complete.
        const totalPnl = sumCompleteOrNull(footerRows, (row) => row.totalPnl);
        const netTotalPnl = sumCompleteOrNull(footerRows, (row) => row.netTotalPnl);
        // One rule with the comparison chart (selectionReturn, EX-L1): the free rewards' gain apart, «—» with an unknown cost.
        const gross = selectionReturn(footerRows.map((row) => ({gain: row.totalPnl, cost: row.openingValue, costBasis: row.costBasis})));
        const net = selectionReturn(footerRows.map((row) => ({gain: row.netTotalPnl, cost: row.openingValue, costBasis: row.costBasis})));
        const costBasis = groupCostBasis(footerRows);

        return {
            'opening-date': label('brokers.lots.footerTotals', label('assets.distribution.total', 'Totals')),
            'total-pnl': gainCell(totalPnl, costBasis),
            'total-return': returnCell(gross.ratio, costBasis, gross.freeRewardGain),
            'asset-income': currencyCell(sumCompleteOrNull(footerRows, (row) => row.assetIncome)),
            'allocated-fees': currencyCell(sumCompleteOrNull(footerRows, (row) => row.allocatedFees)),
            'allocated-taxes': currencyCell(sumCompleteOrNull(footerRows, (row) => row.allocatedTaxes)),
            'net-total-pnl': gainCell(netTotalPnl, costBasis),
            'net-total-return': returnCell(net.ratio, costBasis),
            'current-value': currencyCell(sumCompleteOrNull(footerRows, (row) => row.currentValue)),
            'open-quantity': quantityValueCell(sumNumeric(footerRows, (row) => row.quantityOpen)),
            'opening-price': unitPriceCell(
                weightedAverageCompleteOrNull(
                    footerRows,
                    (row) => row.openingUnitPrice,
                    (row) => row.currentValue,
                ),
            ),
            'open-return': signedPercentCell(
                weightedAverageCompleteOrNull(
                    footerRows,
                    (row) => row.relativeReturn,
                    (row) => row.currentValue,
                ),
            ),
        };
    }

    return {
        stateLabel,
        directionLabel,
        groupHeadCell,
        rewardEntryCell,
        openingDateCell,
        statusCell,
        quantityCell,
        quantityAlignTexts,
        quantityValueCell,
        currencyCell,
        unitPriceCell,
        signedAmountCell,
        signedPercentCell,
        gainCell,
        returnCell,
        netAmountCell,
        netReturnCell,
        custodyCell,
        directionCell,
        buildFooterCells,
    };
}

export type LotCells = ReturnType<typeof createLotCells>;
