/** Columns of the review table (the step before the import): one row per transaction read from the files. */
import type {ColumnDef, EnumOption} from '$lib/components/table/types';
import type {FxMarketLookup} from '$lib/features/fx/fxMarketLookup';
import BrokerBadge from '$lib/components/ui/display/BrokerBadge.svelte';
import {formatCellDate} from '$lib/components/table/dataTableLogic';
import type {ImportPairs} from '$lib/features/transactions/import/importPairs';
import type {AssetResolution, MergedTx} from '$lib/features/transactions/import/importTypes';
import {isFakeAssetId} from '$lib/features/transactions/import/isFakeAssetId';
import {cashOf} from '$lib/features/transactions/import/cashOf';
import {renderFromToHtml} from '$lib/features/transactions/fromToCellHtml';
import ImportPairCashCell from '$lib/features/transactions/import/ImportPairCashCell.svelte';
import {keepsParsedAmount, parsedPairRate} from '$lib/features/transactions/import/pairCellHtml';
import {transactionTypeCellHtml} from '$lib/features/transactions/transactionTypeCell';
import {transactionTypeName} from '$lib/features/transactions/transactionTypeName';
import {getTransactionTypeIconUrl, TX_TYPES} from '$lib/features/transactions/transactionTypeStore';
import {getAssetInfo} from '$lib/stores/reference/assetStore';
import {getBrokerInfo, type BrokerInfo} from '$lib/stores/reference/brokerStore';
import type {TransactionCreateItem} from '$lib/types';
import {getAssetTypeIconUrl} from '$lib/utils/assetTypes';
import {getStringColor} from '$lib/utils/colors';
import {escapeHtml} from '$lib/utils/core/escapeHtml';
import {compactDecimalParts, formatFixed} from '$lib/utils/core/formatFixed';
import {formatCompactCurrencyAmountHtml} from '$lib/utils/currency/currencyFormat';
import type {ParsedFileResult} from './wizardTypes';

/** The component's translator, read at every call so a language change is picked up. */
type Translate = (key: string, options?: {values: Record<string, string | number>}) => string;

/**
 * What the columns read from the wizard. The values are read through the object at every access, so a cell drawn later
 * sees the current state, not the state the columns were built with.
 */
export interface ReviewColumnsContext {
    readonly assetResolutions: AssetResolution[];
    readonly beforeHistoryIndices: Set<number>;
    /** The before-history rows that are so because they were made without an account export (IP-4): another tooltip. */
    readonly representedNoAccountIndices: Set<number>;
    readonly beforeOpeningIndices: Set<number>;
    readonly brokers: BrokerInfo[];
    readonly mergedByIndex: Map<number, MergedTx>;
    readonly mergedTransactions: MergedTx[];
    readonly pairs: ImportPairs;
    readonly parseResults: ParsedFileResult[];
    readonly reviewChargeCounts: Map<number, number>;
    readonly reviewChargeParents: Map<number, number>;
    readonly step4HasCharges: boolean;
    setRowSelected: (index: number, selected: boolean) => void;
    getAssetDisplayName: (assetId: number | null | undefined) => string;
    getBrokerIdForTx: (mt: MergedTx) => number | null;
    openBadgeCompare: (mt: MergedTx) => void;
    openBrokerOpeningEdit: (mt: MergedTx) => void;
    pairPartner: (mt: MergedTx) => MergedTx | undefined;
    /** The market rates of the converted pairs, asked for when a rate's tooltip opens. */
    readonly fxRates: FxMarketLookup;
    /** The neutral cash leg of a row made without its account export, or the row of a leg (IP-4); selection goes together. */
    neutralPartner?: (mt: MergedTx) => MergedTx | undefined;
}

/**
 * Normalize a transaction's `tags` into a clean `string[]`.
 * The generated `TXCreateItem.tags` type is a Zodios union
 * (`string[] | (string[] | null)[] | null`); at runtime BRIM plugins always
 * emit a flat list of strings, so we keep only the string entries.
 */
function txTagsToArray(tags: TransactionCreateItem['tags']): string[] {
    if (Array.isArray(tags)) return tags.filter((t): t is string => typeof t === 'string');
    return [];
}

export function buildReviewColumns(t: Translate, ctx: ReviewColumnsContext): ColumnDef<MergedTx>[] {
    const {getAssetDisplayName, getBrokerIdForTx, openBadgeCompare, openBrokerOpeningEdit, pairPartner} = ctx;
    const doneFilesCount = ctx.parseResults.filter((r) => r.status === 'done').length;
    const columns: ColumnDef<MergedTx>[] = [
        {
            id: 'status',
            header: () => t('common.status'),
            displayName: () => t('common.status'),
            headerHtml: () => `<span class="hidden sm:inline">${t('common.status')}</span>`,
            type: 'enum',
            sortable: true,
            filterable: true,
            width: 170,
            minWidth: 130,
            align: 'center' as const,
            pinned: 'left' as const,
            sortFn: (a: MergedTx, b: MergedTx) => {
                const order = {before_history: 0, before_opening: 0, unresolved: 1, pending_duplicate: 2, pending_possible_duplicate: 3, likely: 4, possible: 5, unique: 6};
                const aKey = (() => {
                    if (ctx.beforeHistoryIndices.has(a.index)) return 'before_history';
                    if (ctx.beforeOpeningIndices.has(a.index)) return 'before_opening';
                    const id = typeof a.tx.asset_id === 'number' ? a.tx.asset_id : null;
                    if (id !== null && isFakeAssetId(id) && !ctx.assetResolutions.find((r) => r.fakeAssetId === id)?.resolvedAssetId) return 'unresolved';
                    return a.duplicateStatus;
                })();
                const bKey = (() => {
                    if (ctx.beforeHistoryIndices.has(b.index)) return 'before_history';
                    if (ctx.beforeOpeningIndices.has(b.index)) return 'before_opening';
                    const id = typeof b.tx.asset_id === 'number' ? b.tx.asset_id : null;
                    if (id !== null && isFakeAssetId(id) && !ctx.assetResolutions.find((r) => r.fakeAssetId === id)?.resolvedAssetId) return 'unresolved';
                    return b.duplicateStatus;
                })();
                return (order[aKey as keyof typeof order] ?? 3) - (order[bKey as keyof typeof order] ?? 3);
            },
            getValue: (mt) => {
                if (ctx.beforeHistoryIndices.has(mt.index)) return 'before_history';
                if (ctx.beforeOpeningIndices.has(mt.index)) return 'before_opening';
                const assetId = typeof mt.tx.asset_id === 'number' ? mt.tx.asset_id : null;
                if (assetId !== null && isFakeAssetId(assetId) && !ctx.assetResolutions.find((r) => r.fakeAssetId === assetId)?.resolvedAssetId) return 'unresolved';
                return mt.duplicateStatus as string;
            },
            enumOptions: [
                {value: 'unique', label: t('importWizard.status.unique')},
                {value: 'possible', label: t('importWizard.status.possibleDup')},
                {value: 'likely', label: t('importWizard.status.likelyDup')},
                {value: 'pending_duplicate', label: t('importWizard.status.pendingDuplicate')},
                {value: 'pending_possible_duplicate', label: t('importWizard.status.possiblePendingDuplicate')},
                {value: 'unresolved', label: t('importWizard.status.unresolved')},
                {value: 'before_opening', label: t('importWizard.status.beforeOpening')},
                {value: 'before_history', label: t('importWizard.reportSet.beforeHistoryStatus')},
            ],
            cell: (mt) => {
                if (ctx.beforeHistoryIndices.has(mt.index)) {
                    return {
                        type: 'html',
                        html: `<span class="inline-flex items-center gap-1 px-2 py-0.5 text-xs font-medium rounded-full whitespace-nowrap bg-lf-neutral text-lf-secondary" data-testid="import-wizard-before-history-badge"><span>⏮</span><span class="hidden sm:inline">${t('importWizard.reportSet.beforeHistoryStatus')}</span></span>`,
                        tooltip: {text: t(ctx.representedNoAccountIndices.has(mt.index) ? 'importWizard.reportSet.representedNoAccountTooltip' : 'importWizard.reportSet.beforeHistoryTooltip'), position: 'top', maxWidth: '300px'},
                    };
                }
                if (ctx.beforeOpeningIndices.has(mt.index)) {
                    return {
                        type: 'html',
                        html: `<span class="inline-flex items-center gap-1 px-2 py-0.5 text-xs font-medium rounded-full whitespace-nowrap bg-lf-neutral text-lf-secondary cursor-pointer"><span>⛔</span><span class="hidden sm:inline">${t('importWizard.status.beforeOpening')}</span><span class="text-lf-muted">· ${t('importWizard.status.editBrokerDate')}</span></span>`,
                        // 85 BTN-3 D15: the help leads with the pill's full name (on a phone the pill shows only ⛔).
                        tooltip: {text: `${t('importWizard.status.beforeOpening')}\n${t('importWizard.status.tooltip.beforeOpening')}`, position: 'top', maxWidth: '280px'},
                        onClick: () => openBrokerOpeningEdit(mt),
                        testId: `import-wizard-edit-broker-opening-${mt.index}`,
                    };
                }
                const assetId = typeof mt.tx.asset_id === 'number' ? mt.tx.asset_id : null;
                const isUnresolved = assetId !== null && isFakeAssetId(assetId) && ctx.assetResolutions.find((r) => r.fakeAssetId === assetId)?.resolvedAssetId == null;
                if (isUnresolved) {
                    return {
                        type: 'html',
                        html: `<span class="inline-block px-2 py-0.5 text-xs font-medium rounded-full whitespace-nowrap bg-lf-danger-soft text-lf-danger-on-soft"><span class="sm:hidden">✗</span><span class="hidden sm:inline">${t('importWizard.status.unresolved')}</span></span>`,
                        tooltip: {
                            html: `<strong>${t('importWizard.status.tooltip.unresolvedReason')}</strong> ${t('importWizard.status.tooltip.unresolvedAction')}`,
                            position: 'top',
                            maxWidth: '280px',
                        },
                    };
                }
                const dupLabels = {date: t('common.date'), type: t('common.type'), amount: t('common.amount'), desc: t('common.description')};
                if (mt.duplicateStatus === 'likely') {
                    return {
                        type: 'html',
                        html: `<span data-duplicate-status="likely" class="inline-block px-2 py-0.5 text-xs font-medium rounded-full whitespace-nowrap bg-lf-warning-soft text-lf-warning-on-soft cursor-pointer"><span class="sm:hidden">⚠</span><span class="hidden sm:inline">${t('importWizard.status.likelyDup')}</span></span>`,
                        // 85 BTN-3 D15: the help leads with the pill's full name (on a phone the pill shows only its symbol).
                        tooltip: {text: `${t('importWizard.status.likelyDup')}\n${t('importWizard.compareModal.openHint')}`, position: 'top', maxWidth: '260px'},
                        onClick: () => openBadgeCompare(mt),
                        testId: `import-wizard-compare-${mt.index}`,
                    };
                }
                if (mt.duplicateStatus === 'pending_duplicate') {
                    return {
                        type: 'html',
                        html: `<span data-duplicate-status="pending_duplicate" class="inline-block px-2 py-0.5 text-xs font-medium rounded-full whitespace-nowrap bg-lf-warning-soft text-lf-warning-on-soft ring-1 ring-lf-warning-line cursor-pointer"><span class="sm:hidden">⧉</span><span class="hidden sm:inline">${t('importWizard.status.pendingDuplicate')}</span></span>`,
                        tooltip: {text: `${t('importWizard.status.pendingDuplicate')}\n${t('importWizard.status.tooltip.pendingDuplicate')}`, position: 'top', maxWidth: '300px'},
                        onClick: () => openBadgeCompare(mt),
                        testId: `import-wizard-compare-${mt.index}`,
                    };
                }
                if (mt.duplicateStatus === 'pending_possible_duplicate') {
                    return {
                        type: 'html',
                        html: `<span data-duplicate-status="pending_possible_duplicate" class="inline-block px-2 py-0.5 text-xs font-medium rounded-full whitespace-nowrap bg-lf-warning-soft text-lf-warning-on-soft ring-1 ring-lf-warning-line cursor-pointer"><span class="sm:hidden">≈</span><span class="hidden sm:inline">${t('importWizard.status.possiblePendingDuplicate')}</span></span>`,
                        tooltip: {text: `${t('importWizard.status.possiblePendingDuplicate')}\n${t('importWizard.status.tooltip.possiblePendingDuplicate')}`, position: 'top', maxWidth: '300px'},
                        onClick: () => openBadgeCompare(mt),
                        testId: `import-wizard-compare-${mt.index}`,
                    };
                }
                if (mt.duplicateStatus === 'possible') {
                    return {
                        type: 'html',
                        html: `<span data-duplicate-status="possible" class="inline-block px-2 py-0.5 text-xs font-medium rounded-full whitespace-nowrap bg-lf-info-soft text-lf-info-on-soft cursor-pointer"><span class="sm:hidden">ℹ</span><span class="hidden sm:inline">${t('importWizard.status.possibleDup')}</span></span>`,
                        tooltip: {text: `${t('importWizard.status.possibleDup')}\n${t('importWizard.compareModal.openHint')}`, position: 'top', maxWidth: '260px'},
                        onClick: () => openBadgeCompare(mt),
                        testId: `import-wizard-compare-${mt.index}`,
                    };
                }
                return {
                    type: 'html',
                    html: `<span class="inline-block px-2 py-0.5 text-xs font-medium rounded-full whitespace-nowrap bg-lf-success-soft text-lf-success-on-soft"><span class="sm:hidden">✓</span><span class="hidden sm:inline">${t('importWizard.status.unique')}</span></span>`,
                };
            },
        },
        {
            id: 'selected',
            header: '',
            type: 'custom',
            sortable: false,
            filterable: false,
            width: 44,
            minWidth: 44,
            cell: (mt) => {
                const beforeOpening = ctx.beforeOpeningIndices.has(mt.index) || ctx.beforeHistoryIndices.has(mt.index);
                const partner = pairPartner(mt);
                const neutral = ctx.neutralPartner?.(mt);
                return {
                    type: 'editable-checkbox',
                    value: beforeOpening ? false : mt.selected && (partner?.selected ?? true) && (neutral?.selected ?? true),
                    disabled: beforeOpening,
                    onchange: (v: boolean) => {
                        if (beforeOpening) return;
                        ctx.setRowSelected(mt.index, v);
                    },
                };
            },
        },
        {
            id: 'date',
            header: () => t('common.date'),
            type: 'date',
            sortable: true,
            filterable: true,
            width: 120,
            minWidth: 100,
            cell: (mt) => ({type: 'date', value: mt.tx.date ?? '', format: 'date'}),
        },
        {
            id: 'type',
            header: () => t('common.type'),
            type: 'enum',
            sortable: true,
            filterable: true,
            width: 140,
            // 66 TL-18: the review lays out `auto`, where only the minimum holds: room for a parent's «N charges» chip.
            minWidth: ctx.step4HasCharges ? 200 : 100,
            getValue: (mt) => String(mt.tx.type ?? ''),
            enumOptions: TX_TYPES.filter((tt) => ctx.mergedTransactions.some((mt) => String(mt.tx.type ?? '') === tt)).map((tt) => ({
                value: tt,
                label: t(`transactions.types.${tt}`) || tt,
                iconUrl: getTransactionTypeIconUrl(tt),
            })),
            cell: (mt) => {
                const type = String(mt.tx.type ?? '');
                // 66 TL-18: the Transactions table's language (TxTypeIconCell) — ↳ before a linked charge, «N charges» after its parent.
                const parentIndex = ctx.reviewChargeParents.get(mt.index);
                const parent = parentIndex === undefined ? undefined : ctx.mergedByIndex.get(parentIndex);
                const chargeArrow = parentIndex === undefined ? '' : `<span class="ml-1 inline-block align-middle text-base leading-none text-lf-muted" data-testid="import-wizard-charge-arrow-${mt.index}" data-charge-of="${parentIndex}" aria-hidden="true">↳</span>`;
                const count = ctx.reviewChargeCounts.get(mt.index) ?? 0;
                const badge =
                    count > 0
                        ? `<span class="inline-flex items-center whitespace-nowrap rounded-full bg-lf-neutral px-2 text-[11px] font-medium leading-5 text-lf-secondary" data-testid="import-wizard-charges-badge-${mt.index}" data-charges-count="${count}">${escapeHtml(t('transactions.table.chargesN', {values: {n: count}}) || `${count}`)}</span>`
                        : '';
                const parentType = parent ? String(parent.tx.type ?? '') : '';
                const tooltip = parent ? {text: t('transactions.linkTooltip.chargeOf', {values: {type: transactionTypeName(t, parentType), date: parent.tx.date ? formatCellDate(parent.tx.date) : ''}}), position: 'top' as const} : undefined;
                return {
                    type: 'html',
                    html: transactionTypeCellHtml(type, t, {iconSize: '1.5rem', before: chargeArrow, after: badge}),
                    ...(tooltip ? {tooltip} : {}),
                };
            },
        },
        {
            id: 'asset',
            header: () => t('common.asset'),
            type: 'enum',
            sortable: true,
            filterable: true,
            width: 200,
            // 66 TL-18b: 130, not 150 — the name truncates first, so the tags keep one line beside the 200 px type column.
            minWidth: 130,
            getValue: (mt) => {
                const assetId = typeof mt.tx.asset_id === 'number' ? mt.tx.asset_id : null;
                if (assetId === null) return '__null__';
                if (isFakeAssetId(assetId)) {
                    const res = ctx.assetResolutions.find((r) => r.fakeAssetId === assetId);
                    // Group under the resolved real asset once assigned; keep distinct per
                    // extracted instrument while still unresolved.
                    if (res?.resolvedAssetId) return String(res.resolvedAssetId);
                    return String(assetId);
                }
                return String(assetId);
            },
            enumOptions: (() => {
                const opts = new Map<string, EnumOption>();
                let hasNull = false;
                for (const mt of ctx.mergedTransactions) {
                    const assetId = typeof mt.tx.asset_id === 'number' ? mt.tx.asset_id : null;
                    if (assetId === null) {
                        hasNull = true;
                        continue;
                    }
                    if (isFakeAssetId(assetId)) {
                        const res = ctx.assetResolutions.find((r) => r.fakeAssetId === assetId);
                        if (res?.resolvedAssetId) {
                            const key = String(res.resolvedAssetId);
                            if (!opts.has(key)) {
                                const rInfo = getAssetInfo(res.resolvedAssetId);
                                const rIcon = rInfo?.icon_url ?? (rInfo?.asset_type ? getAssetTypeIconUrl(rInfo.asset_type) : undefined);
                                opts.set(key, {value: key, label: rInfo?.display_name ?? `#${res.resolvedAssetId}`, iconUrl: rIcon ?? undefined});
                            }
                            continue;
                        }
                        const key = String(assetId);
                        if (!opts.has(key)) {
                            opts.set(key, {value: key, label: getAssetDisplayName(assetId), dotColor: 'var(--lf-danger)'});
                        }
                        continue;
                    }
                    const key = String(assetId);
                    if (!opts.has(key)) {
                        const info = getAssetInfo(assetId);
                        const iconUrl = info?.icon_url ?? (info?.asset_type ? getAssetTypeIconUrl(info.asset_type) : undefined);
                        opts.set(key, {value: key, label: info?.display_name ?? `#${assetId}`, iconUrl: iconUrl ?? undefined});
                    }
                }
                const list = [...opts.values()].sort((a, b) => a.label.localeCompare(b.label));
                if (hasNull) list.unshift({value: '__null__', label: t('transactions.noAsset')});
                return list;
            })(),
            cell: (mt) => {
                const assetId = typeof mt.tx.asset_id === 'number' ? mt.tx.asset_id : null;
                if (assetId === null) return {type: 'html', html: '<span class="text-lf-muted italic">—</span>'};
                if (isFakeAssetId(assetId)) {
                    const res = ctx.assetResolutions.find((r) => r.fakeAssetId === assetId);
                    if (res?.resolvedAssetId) {
                        const rInfo = getAssetInfo(res.resolvedAssetId);
                        const rName = rInfo?.display_name ?? `#${res.resolvedAssetId}`;
                        const rIconUrl = rInfo?.icon_url ?? (rInfo?.asset_type ? getAssetTypeIconUrl(rInfo.asset_type) : null);
                        const rIconHtml = rIconUrl ? `<img src="${escapeHtml(rIconUrl)}" alt="" class="w-4 h-4 rounded-full object-cover shrink-0" data-hide-on-error="display" />` : '';
                        const origName = getAssetDisplayName(assetId);
                        return {type: 'html', html: `<span class="inline-flex items-center gap-1.5 truncate text-lf-success" title="${escapeHtml(origName)} → ${escapeHtml(rName)}">${rIconHtml}<span class="truncate">${escapeHtml(rName)}</span></span>`};
                    }
                    const name = getAssetDisplayName(assetId);
                    return {type: 'html', html: `<span class="text-lf-danger inline-flex items-center gap-1">✗ <span class="truncate">${escapeHtml(name)}</span></span>`};
                }
                const info = getAssetInfo(assetId);
                const name = info?.display_name ?? `#${assetId}`;
                const iconUrl = info?.icon_url ?? (info?.asset_type ? getAssetTypeIconUrl(info.asset_type) : null);
                const iconHtml = iconUrl ? `<img src="${escapeHtml(iconUrl)}" alt="" class="w-4 h-4 rounded-full object-cover shrink-0" data-hide-on-error="display" />` : '';
                return {type: 'html', html: `<span class="inline-flex items-center gap-1.5 truncate">${iconHtml}<span class="truncate">${escapeHtml(name)}</span></span>`};
            },
        },
        {
            id: 'broker',
            header: () => t('common.broker'),
            type: 'enum',
            sortable: true,
            filterable: true,
            width: 160,
            minWidth: 110,
            getValue: (mt) => {
                const brokerId = getBrokerIdForTx(mt);
                return brokerId === null ? '__none__' : String(brokerId);
            },
            enumOptions: (() => {
                const opts = new Map<string, EnumOption>();
                for (const mt of ctx.mergedTransactions) {
                    const brokerId = getBrokerIdForTx(mt);
                    if (brokerId === null) continue;
                    const key = String(brokerId);
                    if (!opts.has(key)) {
                        const b = ctx.brokers.find((x) => x.id === brokerId) ?? getBrokerInfo(brokerId);
                        opts.set(key, {value: key, label: b?.name ?? `#${brokerId}`, iconUrl: b?.icon_url ?? undefined});
                    }
                }
                return [...opts.values()].sort((a, b) => a.label.localeCompare(b.label));
            })(),
            cell: (mt) => {
                const brokerId = getBrokerIdForTx(mt);
                if (brokerId === null) return {type: 'html', html: '<span class="text-lf-muted italic">—</span>'};
                const b = ctx.brokers.find((x) => x.id === brokerId) ?? getBrokerInfo(brokerId);
                const name = b?.name ?? `#${brokerId}`;
                const iconUrl = b?.icon_url ?? null;
                const iconHtml = iconUrl ? `<img src="${escapeHtml(iconUrl)}" alt="" class="w-4 h-4 rounded-full object-cover shrink-0" data-hide-on-error="display" />` : '';
                // For rows blocked by the broker's opening date, surface a discoverable
                // "edit opening date" affordance directly in the destination-broker column.
                if (ctx.beforeOpeningIndices.has(mt.index)) {
                    return {
                        type: 'html',
                        html: `<span class="inline-flex items-center gap-1 cursor-pointer text-lf-secondary hover:text-lf-link">${iconHtml}<span class="truncate">${escapeHtml(name)}</span><span class="shrink-0">✏️</span></span>`,
                        // 85 BTN-3 D15: the old `title` (mouse only) is the cell's help, after the broker's name (it may be cut).
                        tooltip: {text: `${name}\n${t('importWizard.status.editBrokerDate')}`, position: 'top', maxWidth: '260px'},
                        onClick: () => openBrokerOpeningEdit(mt),
                        testId: `import-wizard-broker-edit-${mt.index}`,
                    };
                }
                return {
                    type: 'custom',
                    component: BrokerBadge,
                    props: {broker: b ?? {id: brokerId, name}, size: 18, showName: true, tooltip: name},
                } as const;
            },
        },
        {
            id: 'quantity',
            header: () => t('common.quantity'),
            type: 'number',
            sortable: true,
            filterable: false,
            width: 90,
            minWidth: 70,
            getValue: (mt) => Number(mt.tx.quantity ?? 0),
            cell: (mt) => {
                const q = mt.tx.quantity;
                if (!q || q === '0') return {type: 'html', html: '<span class="text-lf-muted">—</span>'};
                // DF-8e: the compact number of a table; when it drops digits, the whole value rides in `data-copy-text`.
                const parts = compactDecimalParts(String(q), {minFraction: 0});
                if (parts === null) {
                    const n = parseFloat(q);
                    return {type: 'html', html: `<span class="font-mono text-sm">${escapeHtml(isNaN(n) ? q : formatFixed(n, 8, {trim: true}))}</span>`};
                }
                const sign = parts.negative ? '-' : '';
                const copy = parts.whole === null ? '' : ` data-copy-text="${escapeHtml(`${sign}${parts.whole}`)}"`;
                return {type: 'html', html: `<span class="font-mono text-sm"${copy}>${escapeHtml(`${sign}${parts.shown}`)}</span>`};
            },
        },
        {
            id: 'cash',
            header: () => t('common.cash'),
            type: 'currency-stack',
            sortable: true,
            filterable: true,
            width: 220,
            minWidth: 160,
            align: 'right' as const,
            currencyOptions: [...new Set(ctx.mergedTransactions.map((mt) => cashOf(mt.tx)?.code).filter((code): code is string => code !== undefined))].sort(),
            getValue: (mt) => Number(cashOf(mt.tx)?.amount ?? 0),
            getCurrencyValue: (mt) => {
                const c = cashOf(mt.tx);
                return c ? {code: c.code, amount: Number(c.amount)} : null;
            },
            cell: (mt) => {
                const c = cashOf(mt.tx);
                if (c) {
                    const partner = pairPartner(mt);
                    const to = partner ? cashOf(partner.tx) : null;
                    if (to) {
                        const linesHtml = renderFromToHtml(formatCompactCurrencyAmountHtml(String(c.amount), c.code, {showSign: true}), formatCompactCurrencyAmountHtml(String(to.amount), to.code, {showSign: true}), {from: t('common.from'), to: t('common.to')});
                        // The rate is the parse's (DF-8h-8), From the paying leg, while both legs keep the amounts it read;
                        // once the user changed one, undefined: the chip computes it from the amounts in the table.
                        const response = ctx.parseResults.find((r) => r.fileId === mt.sourceFileId)?.response;
                        const read = (leg: MergedTx | undefined) => {
                            const tx = leg?.sourceIndex === undefined ? undefined : response?.transactions?.[leg.sourceIndex];
                            return tx ? cashOf(tx) : null;
                        };
                        const asParsed = keepsParsedAmount(read(mt), c) && keepsParsedAmount(read(partner), to);
                        const rate = asParsed ? parsedPairRate(response?.pair_rates, (mt.tx as {link_uuid?: string | null}).link_uuid, c.code, to.code) : undefined;
                        const props = {linesHtml, from: {code: c.code, amount: String(c.amount)}, to: {code: to.code, amount: String(to.amount)}, rate, date: String(mt.tx.date).slice(0, 10), rates: ctx.fxRates};
                        return {type: 'custom', component: ImportPairCashCell, props};
                    }
                    return {type: 'html', html: formatCompactCurrencyAmountHtml(String(c.amount), c.code, {showSign: true})};
                }
                return {type: 'html', html: '<span class="text-lf-muted">—</span>'};
            },
        },
        {
            id: 'tags',
            header: () => t('common.tags'),
            type: 'multi-enum',
            sortable: true,
            filterable: true,
            width: 160,
            // 66 TL-18b: room for two short tags on one line (`import`, the broker's), at the table's narrowest.
            minWidth: 120,
            enumOptions: (() => {
                const tagSet = new Set<string>();
                for (const mt of ctx.mergedTransactions) {
                    for (const tag of txTagsToArray(mt.tx.tags)) tagSet.add(tag);
                }
                return [...tagSet].sort().map((tag) => ({value: tag, label: tag, dotColor: getStringColor(tag).bg}));
            })(),
            getValue: (mt) => txTagsToArray(mt.tx.tags).join(','),
            getMultiValue: (mt) => txTagsToArray(mt.tx.tags),
            cell: (mt) => {
                const tags = txTagsToArray(mt.tx.tags);
                if (tags.length === 0) return {type: 'html', html: '<span class="text-lf-muted">—</span>'};
                const html = tags
                    .map((tag) => {
                        const escaped = tag.replace(/</g, '&lt;').replace(/>/g, '&gt;');
                        const c = getStringColor(tag);
                        return `<span class="inline-block shrink-0 px-1.5 py-0.5 text-[10px] rounded" style="background:${c.bg};color:${c.text}">${escaped}</span>`;
                    })
                    .join('');
                // 66 TL-18b: one line, so a row keeps its height — a tag past the cell's edge is clipped, the title names them all.
                const all = escapeHtml(tags.join(', '));
                return {type: 'html', html: `<span class="flex flex-nowrap gap-0.5 overflow-hidden" title="${all}" data-testid="import-wizard-tags-${mt.index}">${html}</span>`};
            },
        },
    ];

    // Show source file column only when multiple files were parsed (avoids noise for single-file imports)
    if (doneFilesCount > 1) {
        columns.push({
            id: 'sourceFileId',
            header: () => t('importWizard.sourceFile'),
            displayName: () => t('importWizard.sourceFile'),
            type: 'text',
            sortable: true,
            filterable: true,
            width: 200,
            minWidth: 160,
            getValue: (mt) => ctx.parseResults.find((r) => r.fileId === mt.sourceFileId)?.fileName ?? mt.sourceFileId,
            cell: (mt) => {
                const name = ctx.parseResults.find((r) => r.fileId === mt.sourceFileId)?.fileName ?? mt.sourceFileId;
                return {type: 'html', html: `<span class="text-xs text-lf-muted truncate max-w-[180px] block" title="${escapeHtml(name)}">${escapeHtml(name)}</span>`} as const;
            },
        });
    }

    return columns;
}
