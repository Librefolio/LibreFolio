/**
 * The columns of the Bulk editor's grid, and the cell renderers only they use.
 *
 * The editor's state is read through the getters of the context, when a cell is drawn: building the columns reads none
 * of it, so the grid keeps the same columns while the rows change.
 */
import type {CellContent, ColumnDef} from '$lib/components/table/types';
import {autoCostCellState} from '$lib/features/transactions/bulk/costCellState';
import {getEventTypeEmoji, getTypeRule} from '$lib/features/transactions/transactionTypeStore';
import {calculateTradeValue} from '$lib/features/transactions/form/txTradeAmount';
import {applySign} from '$lib/features/transactions/txPayloadHelpers';
import {txStoreGet} from '$lib/features/transactions/txStore.svelte';
import type {createValidateScheduler} from '$lib/features/transactions/useValidateScheduler.svelte';
import {unitPriceCellHtml} from '$lib/features/transactions/unitPriceCell';
import {getAssetInfo} from '$lib/stores/reference/assetStore';
import type {BrokerInfo} from '$lib/stores/reference/brokerStore';
import {uiLocale} from '$lib/stores/app/uiLocale';
import {getAssetTypeIconUrl} from '$lib/utils/assetTypes';
import {getBrokerIconHtmlById} from '$lib/utils/broker/brokerHelpers';
import {getStringColor} from '$lib/utils/colors';
import {escapeHtml} from '$lib/utils/core/escapeHtml';
import {parseDisplayDate} from '$lib/utils/core/formatAxisDate';
import {formatFixed} from '$lib/utils/core/formatFixed';
import {currencyParts, formatCompactCurrencyAmountHtml} from '$lib/utils/currency/currencyFormat';
import {normalizeDecimalInput, roundToSignificantDigits} from '$lib/utils/core/parseDecimalInput';
import {getUserStorage} from '$lib/utils/storage';
import {opTxId, quantityText} from './bulkRowModel';
import {SPLIT_TYPE_MAP, postSplitType} from './splitTypes';
import type {PendingOp} from './txBulkTypes';

/** What the columns read from the editor. The state members are getters: a cell reads the value of that moment. */
export interface BulkColumnsContext {
    readonly t: (key: string, options?: {values?: Record<string, string | number>}) => string;
    readonly brokers: BrokerInfo[];
    readonly indentedIds: ReadonlySet<string>;
    readonly wasUnderOf: {has(tempId: string): boolean};
    readonly visualRowLabels: ReadonlyMap<string, string>;
    readonly highlightedIssueIds: ReadonlySet<string>;
    readonly splitTxIdsSet: ReadonlySet<number>;
    readonly pendingSplits: {id_a: number; id_b: number; originalType: string}[];
    readonly eventCache: ReadonlyMap<number, {type: string; date: string; amount: string; code: string; notes?: string | null}>;
    readonly scheduler: ReturnType<typeof createValidateScheduler>;
    getPartnerOp(tempId: string): PendingOp | undefined;
    isContextRow(row: PendingOp): boolean;
    shownStatus(row: PendingOp): 'new' | 'edited' | 'original' | 'delete';
    bulkDisplayText(key: string, fallback: string): string;
    typeCell(html: string, row: PendingOp): CellContent;
}

export function buildBulkColumns(ctx: BulkColumnsContext): ColumnDef<PendingOp>[] {
    const {getPartnerOp, isContextRow, shownStatus, bulkDisplayText, typeCell} = ctx;
    // The editor's `$t`, read from the context at each call: the labels follow the language.
    const $t: BulkColumnsContext['t'] = (key, options) => ctx.t(key, options);

    /** Render a Da:/A: dual-line cell for paired rows.
     *  Uses ch-based min-width so the shorter label (e.g. "A:") is padded
     *  to match the longer one (e.g. "From:"), keeping content aligned. */
    function renderDualHtml(fromText: string, toText: string): string {
        const fromLabel = $t('common.from');
        const toLabel = $t('common.to');
        // Pad to the longer label + colon + 1ch spacing
        const maxCh = Math.max(fromLabel.length, toLabel.length) + 2;
        const labelCls = `inline-block text-lf-muted font-medium`;
        const labelStyle = `min-width:${maxCh}ch`;
        return `<div class="flex flex-col gap-0.5 text-xs leading-tight min-h-[2.5rem] justify-center"><span><span class="${labelCls}" style="${labelStyle}">${fromLabel}:</span> ${fromText}</span><hr class="border-lf-subtle my-0.5"/><span><span class="${labelCls}" style="${labelStyle}">${toLabel}:</span> ${toText}</span></div>`;
    }

    /** Readonly type badge with icon. */
    function renderTypeHtml(type: string): string {
        const label = $t(`transactions.types.${type}`) || type;
        const slug = type.toLowerCase().replace(/_/g, '-');
        const isPair = getTypeRule(type).requiresPair;
        const arrow = isPair ? '<span class="shrink-0">↔</span>' : '';
        return `<span class="inline-flex items-center gap-1.5 text-xs leading-snug" style="white-space:normal"><img src="/icons/transactions/${slug}.png" alt="" style="width:1.75rem;height:1.75rem" class="object-contain shrink-0" data-hide-on-error="display"/>${arrow}<span>${label}</span></span>`;
    }

    /**
     * 66 F7-c1 (§13.5, §15.2): the state of a linked charge, beside its own status: `linked`, `unlink` or `del`. On every
     * row under its parent, and on a charge unlinked from a parent that stays (a top-level row); nothing on other rows.
     */
    /** 66 F7-c1: the state of a linked charge (`linked` / `unlink` / `del`), or null for a row that is not one. */
    function chargeState(row: PendingOp): 'linked' | 'unlink' | 'del' | null {
        // 66 C21: a charge «del» of a row merged here is top-level (no parent is a leg of a pair) and keeps its state.
        // 66 TL-14: a saved charge unlinked from a saved parent absent from the Bulk shows «unlink» too (`wasUnderOf`).
        if (!ctx.indentedIds.has(row.tempId) && !(row.chargeOf !== undefined && (row.parentUnlink || (row.op === 'edit' && row.markedDelete))) && !ctx.wasUnderOf.has(row.tempId)) return null;
        return row.op === 'edit' && row.markedDelete ? 'del' : row.parentUnlink ? 'unlink' : 'linked';
    }

    /** Format a cash value as "±amount CODE", compact as the transactions table shows it (DF-8, Q2). */
    function formatCashText(cash: {code: string; amount: string} | null | undefined): string {
        if (!cash) return '—';
        const amt = Number(cash.amount);
        if (isNaN(amt)) return `${cash.amount} ${cash.code}`;
        return formatCompactCurrencyAmountHtml(cash.amount, cash.code, {showSign: true});
    }

    /** H1-fix: Asset name with icon for readonly cells. */
    function renderAssetHtml(assetId: number | null | undefined): string {
        if (assetId == null) return '<span class="text-lf-muted italic">—</span>';
        const info = getAssetInfo(assetId);
        const name = info?.display_name ?? `#${assetId}`;
        // Bug11-fix: use asset type icon as fallback when icon_url is null
        const iconUrl = info?.icon_url ?? (info?.asset_type ? getAssetTypeIconUrl(info.asset_type) : null);
        const iconHtml = iconUrl ? `<img src="${escapeHtml(iconUrl)}" alt="" class="w-4 h-4 rounded-full object-cover shrink-0" data-hide-on-error="display" />` : '';
        return `<span class="inline-flex items-center gap-1.5 text-sm truncate">${iconHtml}${escapeHtml(name)}</span>`;
    }

    /** H1-fix: Broker name with favicon icon for readonly cells. */
    function renderBrokerHtml(brokerId: number): string {
        const name = ctx.brokers.find((br) => br.id === brokerId)?.name ?? '—';
        const iconHtml = getBrokerIconHtmlById(brokerId, ctx.brokers as any[], {
            width: 16,
            height: 16,
            className: 'w-4 h-4 rounded-full object-contain shrink-0',
        });
        return `<span class="inline-flex items-center gap-1.5 text-sm truncate">${iconHtml}${escapeHtml(name)}</span>`;
    }

    return [
        {
            id: 'workspace_row',
            header: () => $t('common.rowN', {values: {n: ''}}).trim(),
            displayName: () => $t('common.rowN', {values: {n: ''}}).trim(),
            headerTooltip: () => $t('transactions.bulk.workspaceRowHint'),
            type: 'text',
            width: 70,
            sortable: false,
            filterable: false,
            cell: (row): CellContent => {
                const partner = getPartnerOp(row.tempId);
                const label = ctx.visualRowLabels.get(row.tempId) ?? '—';
                // 66 F7-c1: a charge under its parent draws `↳` (its label, `<parent>·k`, names it in the banners).
                if (row.chargeOf !== undefined && ctx.indentedIds.has(row.tempId)) {
                    return {type: 'html', html: `<div data-testid="tx-bulk-row-label" data-row-id="${row.tempId}" data-charge-of="${escapeHtml(row.chargeOf)}" data-issue-highlighted="${ctx.highlightedIssueIds.has(row.tempId)}" class="pl-3 text-lf-muted" title="${escapeHtml(label)}">↳</div>`};
                }
                const content = partner ? renderDualHtml(label, ctx.visualRowLabels.get(partner.tempId) ?? '—') : label;
                return {type: 'html', html: `<div data-testid="tx-bulk-row-label" data-row-id="${row.tempId}" data-issue-highlighted="${ctx.highlightedIssueIds.has(row.tempId)}">${content}</div>`};
            },
        },
        {
            id: 'status',
            header: () => $t('common.status'),
            type: 'text',
            // 66 F7-c1: 84, not 70 — the charge chip «Desenlazar» (ES, the longest) fits whole.
            width: 84,
            sortable: false,
            filterable: false,
            // Bugfix-3 §U14: hidden by default — operations are atomic and
            // independent so the new/edit badge is rarely actionable.
            hiddenByDefault: false,
            cell: (row): CellContent => {
                // 66 TL-14: a context row is no operation: its own status, never derived.
                if (isContextRow(row)) {
                    return {
                        type: 'html',
                        html: `<span data-testid="tx-bulk-row-status" data-status="context" class="whitespace-nowrap px-1.5 py-0.5 text-[10px] rounded border border-lf-subtle bg-lf-card text-lf-muted" title="${escapeHtml($t('transactions.bulk.context.tip'))}">${escapeHtml($t('transactions.bulk.context.status'))}</span>`,
                    };
                }
                const st = shownStatus(row);
                // B5: split-queued badge takes priority
                if (row.op === 'edit' && ctx.splitTxIdsSet.has((row as any).txId)) {
                    return {type: 'html', html: '<span data-testid="tx-bulk-row-status" data-status="split" class="px-1.5 py-0.5 text-[10px] rounded bg-purple-100 dark:bg-purple-900/30 text-purple-700 dark:text-purple-400">✂️ split</span>'};
                }
                // 66 F7-c1 (consultant, v5): one chip in the Status cell. A charge «del» shows the row's «🔴 del»; a charge
                // «unlink» shows «Unlink» in place of «edit», drawn as a chip on the tinted row; a linked charge keeps the
                // row's status, with 🔗 beside it. The charge's state rides on a wrapper that draws nothing.
                const charge = chargeState(row);
                const statusHtml =
                    charge === 'unlink'
                        ? `<span data-testid="tx-bulk-row-status" data-status="${st}" class="px-1.5 py-0.5 text-[10px] rounded border border-lf-info-line bg-lf-info-soft text-lf-info-on-soft">${escapeHtml($t('transactions.form.charges.unlink'))}</span>`
                        : st === 'new'
                          ? '<span data-testid="tx-bulk-row-status" data-status="new" class="px-1.5 py-0.5 text-[10px] rounded bg-lf-success-soft text-lf-success-on-soft">new</span>'
                          : st === 'edited'
                            ? '<span data-testid="tx-bulk-row-status" data-status="edited" class="px-1.5 py-0.5 text-[10px] rounded bg-lf-warning-soft text-lf-warning-on-soft">edit</span>'
                            : st === 'delete'
                              ? '<span data-testid="tx-bulk-row-status" data-status="delete" class="px-1.5 py-0.5 text-[10px] rounded bg-lf-danger-soft text-lf-danger-on-soft">🔴 del</span>'
                              : '<span data-testid="tx-bulk-row-status" data-status="original" class="text-lf-muted">·</span>';
                if (!charge) return {type: 'html', html: statusHtml};
                const link = charge === 'linked' ? `<span class="text-lf-muted" title="${escapeHtml($t('transactions.form.charges.title'))}">🔗</span>` : '';
                return {type: 'html', html: `<span data-testid="tx-bulk-charge-state" data-state="${charge}" class="inline-flex items-center gap-1 whitespace-nowrap">${statusHtml}${link}</span>`};
            },
        },
        {
            id: 'id',
            header: 'ID',
            type: 'text',
            width: 90,
            sortable: false,
            filterable: false,
            hiddenByDefault: false,
            cell: (row): CellContent => {
                if (opTxId(row) == null) return {type: 'html', html: '—'};
                const rule = getTypeRule(row.fields.type);
                const pOp = getPartnerOp(row.tempId);
                if (rule.requiresPair && pOp && pOp.op === 'edit') {
                    return {type: 'html', html: renderDualHtml(`#${opTxId(row)}`, `#${pOp.txId}`)};
                }
                return {type: 'html', html: `#${opTxId(row)}`};
            },
        },
        {
            id: 'date',
            header: () => $t('common.date'),
            type: 'text',
            width: 140,
            sortable: true,
            filterable: false,
            getValue: (row) => row.fields.date,
            // 66 F7-c1 (§14.5): one order, ours — `gridRows` is already sorted by date in the header's direction,
            // each open parent followed by its charges. The table's sort is stable, so a constant keeps that order
            // in both directions; the header only sets `dateSortDirection` (`onSortChange`).
            sortFn: () => 0,
            headerTooltip: () => bulkDisplayText('transactions.bulk.dateSortHint', 'Date is primary. Pairs stay together, ordered by earliest leg date, then latest leg date and stable row ID.'),
            cell: (row): CellContent => {
                // Paired rows with different dates → Da:/A:
                const pOp = getPartnerOp(row.tempId);
                const content = pOp && pOp.fields.date !== row.fields.date ? renderDualHtml(row.fields.date, pOp.fields.date) : `<span class="font-mono text-sm text-lf-secondary">${escapeHtml(row.fields.date)}</span>`;
                return {type: 'html', html: `<div data-testid="tx-bulk-date" data-row-id="${row.tempId}" data-date="${escapeHtml(row.fields.date)}" data-partner-date="${escapeHtml(pOp?.fields.date ?? '')}">${content}</div>`};
            },
        },
        {
            id: 'type',
            header: () => $t('common.type'),
            type: 'text',
            width: 155,
            sortable: false,
            filterable: false,
            cell: (row): CellContent => {
                // B5: show type transition preview for split-queued rows
                if (row.op === 'edit' && ctx.splitTxIdsSet.has((row as any).txId)) {
                    // BUG-C4: use originalType from pendingSplits (fields.type may have been edited)
                    const splitEntry = ctx.pendingSplits.find((s) => s.id_a === (row as any).txId || s.id_b === (row as any).txId);
                    const origType = splitEntry?.originalType ?? row.fields.type;
                    if (SPLIT_TYPE_MAP[origType]) {
                        // 66 C22d: the type the split gives this half (`postSplitType`, the one computation), or the
                        // user's own; its charges chip under it, as on any parent.
                        const targetType = postSplitType(row, ctx.pendingSplits);
                        const origSlug = origType.toLowerCase().replace(/_/g, '-');
                        const transition = `<span class="inline-flex items-center gap-1 text-[11px]"><img src="/icons/transactions/${origSlug}.png" alt="" style="width:1.5rem;height:1.5rem" class="object-contain shrink-0" data-hide-on-error="display"/> <span class="text-lf-muted">→</span> ${renderTypeHtml(targetType)}</span>`;
                        return typeCell(transition, row);
                    }
                    return {type: 'html', html: `<span class="text-[11px]">${renderTypeHtml(row.fields.type)} → <span class="text-purple-600 dark:text-purple-400">✂️ ADJUSTMENT</span></span>`};
                }
                // 66 F7-c1: the chip goes under the type, inside the cell (side by side it overflows the column); 66 TL-14:
                // «was under» under them. Both are standard Buttons, so the cell is `TxBulkTypeCell` when it carries one.
                return typeCell(renderTypeHtml(row.fields.type), row);
            },
        },
        {
            id: 'asset',
            header: () => $t('common.asset'),
            type: 'text',
            width: 180,
            sortable: false,
            filterable: false,
            cell: (row): CellContent => {
                if (getTypeRule(row.fields.type).assetField === 'forbidden') {
                    return {type: 'html', html: '<span class="text-lf-muted italic">—</span>'};
                }
                return {type: 'html', html: renderAssetHtml(row.fields.asset_id)};
            },
        },
        {
            id: 'quantity',
            header: () => $t('transactions.table.quantity'),
            type: 'text',
            width: 110,
            sortable: false,
            filterable: false,
            cell: (row): CellContent => {
                if (getTypeRule(row.fields.type).quantityMode === 'forbidden') {
                    return {type: 'html', html: '<span class="text-lf-muted italic">n/a</span>'};
                }
                const qty = row.fields.quantity ?? '0';
                // H2-fix: paired rows with non-zero qty → show Da:/A: with signed values + emoji
                const rule = getTypeRule(row.fields.type);
                const pOp = getPartnerOp(row.tempId);
                if (rule.requiresPair && pOp && Number(qty) !== 0) {
                    const absVal = escapeHtml(quantityText(applySign(String(qty), 'positive')));
                    const fromQty = `-${absVal} 📉`;
                    const toQty = `+${absVal} 📈`;
                    return {type: 'html', html: renderDualHtml(fromQty, toQty)};
                }
                // Trailing zeros removed, the digits as written (C-97b)
                const fmtQty = quantityText(String(qty));
                return {type: 'html', html: `<span class="font-mono text-sm">${escapeHtml(fmtQty)}</span>`};
            },
        },
        {
            id: 'cash',
            header: () => $t('transactions.table.cash'),
            type: 'text',
            width: 160,
            sortable: false,
            filterable: false,
            cell: (row): CellContent => {
                const rule = getTypeRule(row.fields.type);
                if (rule.cashField === 'forbidden') {
                    return {type: 'html', html: '<span class="text-lf-muted italic">—</span>'};
                }
                // Reconstruct display sign: form stores abs, column shows actual sign
                let displayCash = row.fields.cash;
                if (displayCash && rule.cashSign === 'negative') {
                    displayCash = {code: displayCash.code, amount: String(-Math.abs(Number(displayCash.amount)))};
                }
                // Paired row → show Da:/A: dual cash lines
                const pOp = getPartnerOp(row.tempId);
                if (rule.requiresPair && pOp) {
                    return {type: 'html', html: renderDualHtml(formatCashText(displayCash), formatCashText(pOp.fields.cash))};
                }
                return {type: 'html', html: `<span class="text-sm">${formatCashText(displayCash)}</span>`};
            },
        },
        {
            // W2-6: read-only, calculated from the row's own quantity and cash by the helper the transactions table uses.
            id: 'unit_price',
            header: () => $t('transactions.table.unitPrice'),
            type: 'text',
            width: 120,
            sortable: false,
            filterable: false,
            cell: (row): CellContent => {
                // Cash is stored as a magnitude here: the helper reads magnitudes, so the display sign does not matter.
                return {type: 'html', html: unitPriceCellHtml(row.fields, {testId: 'tx-bulk-unit-price', isPairLeg: getPartnerOp(row.tempId) != null})};
            },
        },
        {
            id: 'broker',
            header: () => $t('transactions.table.broker'),
            type: 'text',
            width: 190,
            sortable: false,
            filterable: false,
            hiddenByDefault: false,
            cell: (row): CellContent => {
                const rule = getTypeRule(row.fields.type);
                // Paired row with different brokers → Da:/A:
                const pOp = getPartnerOp(row.tempId);
                if (rule.requiresPair && pOp) {
                    if (pOp.inaccessible) {
                        // W4b: partner on inaccessible broker → show lock
                        const lockHtml = `<span class="text-lf-danger" data-testid="tx-bulk-partner-lock" title="${$t('transactions.bulk.partnerInaccessible')}">🔒</span>`;
                        return {type: 'html', html: renderDualHtml(renderBrokerHtml(row.fields.broker_id), lockHtml)};
                    }
                    if (pOp.fields.broker_id !== row.fields.broker_id) {
                        return {type: 'html', html: renderDualHtml(renderBrokerHtml(row.fields.broker_id), renderBrokerHtml(pOp.fields.broker_id))};
                    }
                }
                return {type: 'html', html: renderBrokerHtml(row.fields.broker_id)};
            },
        },
        {
            id: 'cost_basis_override',
            header: () => $t('transactions.form.costBasis'),
            type: 'text',
            width: 160,
            sortable: false,
            filterable: false,
            hiddenByDefault: false,
            cell: (row): CellContent => {
                // For paired rows (sender visible), cost_basis lives on the receiver (hidden partner)
                const partner = getPartnerOp(row.tempId);
                const source = partner ?? row;
                const mode = source.fields.cost_basis_mode;
                const cbo = source.fields.cost_basis_override;

                // mode null → field not applicable for this type
                if (mode === null) {
                    return {type: 'html', html: '<span class="text-lf-muted italic">—</span>'};
                }

                // Read-only mirror of WacPreviewSection's Total/Per-unit toggle (same
                // 'wacPreviewUnitMode' localStorage key) so this cell stays consistent with
                // whatever the row's own FormModal last showed. `cbo.amount` is always
                // per-unit at rest — only the display here gets multiplied.
                const unitModeStored = getUserStorage('wacPreviewUnitMode', 'unit');
                const qtyAbs = Math.abs(Number(source.fields.quantity ?? '0'));
                const showAsTotal = unitModeStored === 'total' && qtyAbs > 0;
                // DF-8 (Q2): the total is the exact product on the decimal text (the form's own, `txTradeAmount`),
                // and the cell shows it compact, the whole value in `data-copy-text`.
                const quantityDecimalText = String(source.fields.quantity ?? '0').replace(/^[-+]/, '');
                const displayAmount = (amount: string): string =>
                    showAsTotal ? (calculateTradeValue({driver: 'unit_price', quoteBaseQuantity: 1, quantity: quantityDecimalText, amount: '', unitPrice: roundToSignificantDigits(normalizeDecimalInput(amount))?.value ?? amount})?.result ?? amount) : amount;
                const modeSuffix = `<span class="text-[9px] text-lf-muted ml-1">${showAsTotal ? ($t('transactions.wacPreview.unitModeTotal') ?? 'Total') : ($t('transactions.wacPreview.unitModePerUnit') ?? 'Per unit')}</span>`;

                // mode 'auto'
                if (mode === 'auto') {
                    // `…` means the value is still being computed, `—` that it was computed and there is nothing to
                    // propose (a BUY has no cost basis to match, a SELL may find no lot); the lightbulb stays in both
                    // because the cell is still in automatic mode. `validateRuns === 0` belongs with «unknown»: before
                    // the first run nobody has asked yet, so an em-dash would be a verdict the app has not reached.
                    // A cost of 0 is read the same way (W6-2): while the validation is not settled it may be only the
                    // currency hint Auto sends, not a computed value.
                    const unknown = ctx.scheduler.state.isPending || ctx.scheduler.state.isValidating || ctx.scheduler.state.validateRuns === 0;
                    const state = autoCostCellState(cbo?.amount, !unknown);
                    if (cbo && state === 'ready') {
                        return {
                            type: 'html',
                            html: `<span class="text-lf-muted italic" data-testid="tx-bulk-cost-basis-auto" data-state="ready">💡 ${formatCompactCurrencyAmountHtml(displayAmount(cbo.amount), cbo.code)}${modeSuffix}</span>`,
                        };
                    }
                    return {
                        type: 'html',
                        html: `<span class="text-lf-muted italic" data-testid="tx-bulk-cost-basis-auto" data-state="${state}">💡 ${state === 'pending' ? '…' : '—'}</span>`,
                    };
                }

                // mode 'manual'
                if (cbo && cbo.amount) {
                    return {type: 'html', html: `<span class="font-mono text-xs" data-testid="tx-bulk-cost-basis-manual">${formatCompactCurrencyAmountHtml(displayAmount(cbo.amount), cbo.code)}${modeSuffix}</span>`};
                }
                // User explicitly cleared the value
                return {type: 'html', html: '<span class="text-lf-muted italic">—</span>'};
            },
        },
        {
            id: 'asset_event_id',
            header: () => $t('transactions.form.assetEvent'),
            type: 'text',
            width: 160,
            sortable: false,
            filterable: false,
            hiddenByDefault: false,
            cell: (row): CellContent => {
                if (row.fields.asset_event_id == null) return {type: 'html', html: '<span class="text-lf-muted">—</span>'};
                const ev = ctx.eventCache.get(row.fields.asset_event_id);
                if (!ev) return {type: 'html', html: `<span class="font-mono text-xs">#${row.fields.asset_event_id}</span>`};
                const emoji = getEventTypeEmoji(ev.type);
                // A calendar day, read on the local calendar: `new Date('YYYY-MM-DD')` is UTC midnight, the day before west of Greenwich.
                const day = parseDisplayDate(ev.date);
                const shortDate = day?.toLocaleDateString(uiLocale(), {day: 'numeric', month: 'short'}) ?? ev.date;
                const fullDate = day?.toLocaleDateString(uiLocale(), {day: 'numeric', month: 'long', year: 'numeric'}) ?? ev.date;
                const amt = parseFloat(ev.amount);
                let fmtAmt = '';
                if (amt !== 0) {
                    const {symbol, flag} = currencyParts(ev.code);
                    const sym = symbol ? `${symbol} ` : '';
                    const flagHtml = flag ? `<span class="emoji-flag">${flag}</span> ` : '';
                    fmtAmt = `${formatFixed(amt, Number.isInteger(amt) ? 0 : 2)} ${sym}${flagHtml}${ev.code}`;
                }
                // Build rich HTML tooltip
                const typeLabel = $t(`assetDetail.eventType.${ev.type}`) || ev.type.replace(/_/g, ' ');
                let tooltipHtml = `<strong>${emoji} ${typeLabel}</strong><br>${fullDate}`;
                if (amt !== 0) tooltipHtml += `<br>${$t('common.amount')}: <span style="font-family:monospace">${formatFixed(amt, 4)} ${ev.code}</span>`;
                if (ev.notes) tooltipHtml += `<br>📝 ${$t('common.notes')}: ${escapeHtml(ev.notes)}`;
                return {
                    type: 'html',
                    html: `<span class="inline-flex items-center gap-1 text-xs"><span class="text-sm">${emoji}</span><span class="text-lf-secondary">${shortDate}</span>${fmtAmt ? `<span class="font-mono text-lf-muted">${fmtAmt}</span>` : ''}</span>`,
                    tooltip: {html: tooltipHtml, position: 'top'},
                };
            },
        },
        {
            id: 'description',
            header: () => $t('common.description'),
            type: 'text',
            width: 200,
            sortable: false,
            filterable: false,
            hiddenByDefault: false,
            cell: (row): CellContent => {
                if (!row.fields.description) return {type: 'html', html: '<span class="text-lf-muted">—</span>'};
                const escaped = escapeHtml(row.fields.description);
                return {
                    type: 'html',
                    html: `<span class="text-xs text-lf-secondary truncate block leading-tight">${escaped}</span>`,
                    tooltip: {text: row.fields.description, position: 'top', maxWidth: '400px'},
                };
            },
        },
        {
            id: 'tags',
            header: () => $t('common.tags'),
            type: 'text',
            width: 180,
            sortable: false,
            filterable: false,
            hiddenByDefault: false,
            cell: (row): CellContent => {
                if (row.fields.tags.length === 0) return {type: 'html', html: '<span class="text-lf-muted">—</span>'};
                const html = row.fields.tags
                    .map((tag) => {
                        const escaped = escapeHtml(tag);
                        const c = getStringColor(tag);
                        return `<span class="inline-block px-1.5 py-0.5 text-[10px] rounded mr-0.5 mb-0.5" style="background:${c.bg};color:${c.text}">${escaped}</span>`;
                    })
                    .join('');
                return {type: 'html', html: `<span class="flex flex-wrap gap-0.5" data-testid="tx-bulk-tags">${html}</span>`};
            },
        },
        {
            id: 'link_uuid',
            header: () => $t('transactions.form.linkUuid'),
            type: 'text',
            width: 140,
            sortable: false,
            filterable: false,
            hiddenByDefault: false,
            cell: (row): CellContent => {
                const pOp = getPartnerOp(row.tempId);
                if (pOp && pOp.op === 'edit') {
                    const selfId = opTxId(row) ?? '?';
                    return {type: 'html', html: `<code class="text-xs font-mono text-lf-muted">#${selfId} <span class="text-base">⇄</span> #${pOp.txId}</code>`};
                }
                if (pOp && pOp.op === 'create') return {type: 'html', html: '<code class="text-xs font-mono text-indigo-400">new <span class="text-base">⇄</span> new</code>'};
                if (row.op === 'create' && row.link_uuid) return {type: 'html', html: `<code class="text-xs font-mono text-lf-muted">${row.link_uuid.slice(0, 8)}…</code>`};
                return {type: 'html', html: '—'};
            },
        },
        {
            id: 'created_at',
            header: () => $t('common.created'),
            type: 'date',
            width: 160,
            sortable: false,
            filterable: false,
            hiddenByDefault: true,
            cell: (row): CellContent => ({type: 'html', html: (row.op === 'edit' ? txStoreGet(row.txId)?.created_at : undefined) ?? '—'}),
        },
        {
            id: 'updated_at',
            header: () => $t('common.updated'),
            type: 'date',
            width: 160,
            sortable: false,
            filterable: false,
            hiddenByDefault: true,
            cell: (row): CellContent => ({type: 'html', html: (row.op === 'edit' ? txStoreGet(row.txId)?.updated_at : undefined) ?? '—'}),
        },
    ] satisfies ColumnDef<PendingOp>[];
}
