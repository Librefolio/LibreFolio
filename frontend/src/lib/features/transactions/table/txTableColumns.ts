/**
 * The columns of the transactions table (`TransactionsTable.svelte`).
 *
 * The component builds them inside a `$derived`: what is read while they are built (the rows, the brokers, the
 * translator) rebuilds them, and what a cell reads while it renders comes in as a function, so the cell keeps following it.
 */
import {transactionTypeName} from '$lib/features/transactions/transactionTypeName';
import type {CellContent, CellContext, ColumnDef, HeaderAction} from '$lib/components/table/types';
import BrokerBadge from '$lib/components/ui/display/BrokerBadge.svelte';
import {resolveBrokerName} from '$lib/features/brokers/lots/lotChartShared';
import {getAssetInfo} from '$lib/stores/reference/assetStore';
import {getBrokerInfo, getBrokerRole} from '$lib/stores/reference/brokerStore';
import {getAssetTypeIconUrl} from '$lib/utils/assetTypes';
import {getBrokerColor, type BrokerLike} from '$lib/utils/broker/brokerColors';
import {getBrokerIconCandidates} from '$lib/utils/broker/brokerHelpers';
import {getStringBadgeStyle, getStringColor} from '$lib/utils/colors';
import {escapeHtml} from '$lib/utils/core/escapeHtml';
import {formatCompactCurrencyAmountHtml} from '$lib/utils/currency/currencyFormat';
import {overflowScrollTextClass} from '$lib/utils/overflowScroll';
import TxLinksCell from '../cells/TxLinksCell.svelte';
import TxTypeIconCell from '../cells/TxTypeIconCell.svelte';
import {getTransactionTypeIconUrl, getTxTypeDocUrl, TX_TYPES} from '../transactionTypeStore';
import {formatTxQuantityHtml} from '../txDisplayHelpers';
import type {DisplayRow} from '../txTableRows';
import type {TXReadItem} from '../types';
import {unitPriceCellHtml} from '../unitPriceCell';
import {chargeOfTooltip, eventTooltipText, linkedPairTooltip, type RowTooltipContext, type TableTranslate} from './txRowTooltips';
import {assetIconFallbackAttributes} from '$lib/utils/icons/genericIcon';

export interface TxColumnsContext {
    t: TableTranslate;
    locale: () => string | null | undefined;
    /** The main rows: the filters offer only what they hold. */
    mainRows: TXReadItem[];
    brokers: BrokerLike[];
    isExpanded: (parentId: number) => boolean;
    chargesFolded: () => boolean;
    /** The «open all / close all» button of the Type column's head. */
    typeHeaderAction: () => HeaderAction | null;
    tooltips: () => RowTooltipContext;
    /** The store versions a cell reads to repaint when the store changes. */
    watch: {currency: () => void; assets: () => void; brokers: () => void; types: () => void};
}

export function buildTxColumns({t, locale, mainRows, brokers, isExpanded, chargesFolded, typeHeaderAction, tooltips, watch}: TxColumnsContext): ColumnDef<DisplayRow>[] {
    const brokerName = (brokerId: number) => resolveBrokerName(brokerId, brokers);

    return [
        {
            id: 'date',
            header: () => t('common.date'),
            type: 'date',
            width: 110,
            urlKey: 'date',
            getValue: (d) => (d.followTx ?? d.tx).date,
            cell: (d) => ({type: 'date', value: d.tx.date}),
        },
        {
            id: 'typeIcon',
            header: () => t('common.type'),
            headerAction: () => typeHeaderAction(),
            type: 'enum',
            width: 150,
            sortable: true,
            filterable: true,
            urlKey: 'types',
            enumOptions: TX_TYPES.filter((tt) => mainRows.some((r) => r.type === tt)).map((tt) => ({value: tt, label: transactionTypeName(t, tt), iconUrl: getTransactionTypeIconUrl(tt)})),
            getValue: (d) => d.tx.type,
            cell: (d) => {
                const label = transactionTypeName(t, d.tx.type);
                const url = getTransactionTypeIconUrl(d.tx.type);
                const docUrl = getTxTypeDocUrl(d.tx.type, locale() ?? 'en');
                const count = d.chargeCount ?? 0;
                return {
                    type: 'custom',
                    component: TxTypeIconCell,
                    props: {
                        iconUrl: url,
                        label,
                        docUrl,
                        txId: d.tx.id,
                        isCharge: d.isChargeRow === true,
                        charges: count > 0 ? {label: t('transactions.table.chargesN', {values: {n: count}}) || `${count} charges`, expanded: isExpanded(d.tx.id), interactive: chargesFolded()} : null,
                    },
                };
            },
        },
        {
            id: 'quantity',
            header: () => t('transactions.table.quantity'),
            type: 'number',
            width: 110,
            align: 'right',
            urlKey: 'qty',
            filterable: true,
            getValue: (d) => Number((d.followTx ?? d.tx).quantity),
            // DF-8 (Q2): compact, the whole quantity in `data-copy-text` for «Copy cell» and «Copy row»; its decimals
            // lined up with the column on its page (DF-8h-4b, `ctx`).
            cell: (d, ctx?: CellContext) => ({type: 'html', html: formatTxQuantityHtml(d.tx.quantity, {alignTo: ctx?.fractionDigits})}),
            // DF-8h-4b: a transaction's quantity is not masked (D5′), so every non-zero one counts.
            alignDecimals: (d) => (d.tx.quantity && Number(d.tx.quantity) !== 0 ? d.tx.quantity : null),
        },
        {
            id: 'cash',
            header: () => t('transactions.table.cash'),
            type: 'currency-stack',
            width: 160,
            align: 'right',
            urlKey: 'cash',
            currencyOptions: [...new Set(mainRows.filter((r) => r.cash).map((r) => r.cash!.code))].sort(),
            getValue: (d) => {
                const tx = d.followTx ?? d.tx;
                return tx.cash ? Number(tx.cash.amount) : 0;
            },
            getCurrencyValue: (d) => {
                const tx = d.followTx ?? d.tx;
                return tx.cash ? {code: tx.cash.code, amount: Number(tx.cash.amount)} : null;
            },
            cell: (d) => {
                watch.currency();
                if (!d.tx.cash) return '—';
                const code = d.tx.cash.code;
                // DF-8 (Q2): compact (2 decimals, or the first 2 significant digits of a smaller amount); the whole
                // value is what «Copy cell» and «Copy row» copy.
                const inner = formatCompactCurrencyAmountHtml(d.tx.cash.amount, code, {showSign: true});
                return {
                    type: 'html',
                    html: `<span class="tx-cash-cell" data-testid="tx-cash-cell-${d.tx.id}">${inner}</span>`,
                };
            },
        },
        {
            id: 'unitPrice',
            header: () => t('transactions.table.unitPrice'),
            type: 'custom',
            sortable: false,
            filterable: false,
            width: 120,
            align: 'right',
            cell: (d) => {
                watch.currency();
                watch.assets();
                watch.types();
                return {type: 'html', html: unitPriceCellHtml(d.tx, {testId: `tx-unit-price-cell-${d.tx.id}`, isPairLeg: d.tx.related_transaction_id != null})};
            },
        },
        {
            id: 'links',
            header: () => t('transactions.table.links') || 'Links',
            type: 'custom',
            sortable: false,
            filterable: false,
            resizable: false,
            width: 80,
            cell: (d) => {
                // `void`s here keep the cell reactive on async store loads
                // (eventTooltipText/linkedPairTooltip read currency info).
                watch.currency();
                watch.assets();
                watch.brokers();
                const hasEvent = d.tx.asset_event_id != null;
                const hasLink = d.tx.related_transaction_id != null;
                const chargesToggle = chargesFolded() && (d.chargeCount ?? 0) > 0;
                const isCharge = d.isChargeRow === true;
                if (!hasEvent && !hasLink && !chargesToggle && !isCharge) return '';
                // 85 BTN-3 (G4): TxLinksCell draws standard icon Buttons from these fields: a short name, the long
                // text as `help` (plain), the same `data-*` the click delegation below reads.
                let event: {txId: number; label: string; help?: string} | null = null;
                let link: {kind: 'pair' | 'charge-of' | 'charges-toggle'; txId: number; label: string; help?: string; arrow?: 'up' | 'down' | null; expanded?: boolean} | null = null;
                if (hasEvent) {
                    const label = t('common.linkedEvent') || 'Linked event';
                    const help = eventTooltipText(d.tx.asset_event_id!, tooltips());
                    event = {txId: d.tx.id, label, help: help !== label ? help : undefined};
                }
                const goToLinked = t('transactions.linkTooltip.goToLinked') || 'Go to the linked transaction';
                if (hasLink) {
                    // Direction arrow: giver ⬇, receiver ⬆
                    link = {kind: 'pair', txId: d.tx.id, label: goToLinked, help: linkedPairTooltip(d, tooltips()), arrow: d.pairAnchorId != null ? (d.isReceiver ? 'up' : 'down') : null};
                } else if (isCharge) {
                    // F5: a charge's 🔗 leads to its parent.
                    link = {kind: 'charge-of', txId: d.tx.id, label: goToLinked, help: chargeOfTooltip(d, tooltips())};
                } else if (chargesToggle) {
                    // F5: a parent's 🔗 opens or closes its charges, like its badge.
                    link = {kind: 'charges-toggle', txId: d.tx.id, label: t('transactions.linkTooltip.chargesToggle') || 'Show or hide its charges', expanded: isExpanded(d.tx.id)};
                }
                return {
                    type: 'custom',
                    component: TxLinksCell,
                    props: {event, link},
                };
            },
        },
        {
            id: 'asset',
            header: () => t('common.asset'),
            type: 'enum',
            width: 220,
            urlKey: 'asset_id',
            enumOptions: (() => {
                watch.assets();
                const assetIds = new Set<number | null>();
                for (const r of mainRows) assetIds.add(r.asset_id ?? null);
                const opts: {value: string; label: string; iconUrl?: string; iconCandidates?: string[]}[] = [];
                if (assetIds.has(null)) {
                    opts.push({value: '__null__', label: t('transactions.noAsset') || '(No asset)'});
                }
                for (const aid of assetIds) {
                    if (aid == null) continue;
                    const info = getAssetInfo(aid);
                    const name = info?.display_name ?? `#${aid}`;
                    const iconSrc = info?.icon_url ?? (info?.asset_type ? getAssetTypeIconUrl(info.asset_type) : undefined);
                    const searchText = [info?.identifier_ticker, info?.identifier_isin].filter(Boolean).join(' ');
                    const iconCandidates = info?.icon_url ? [info.icon_url, getAssetTypeIconUrl(info.asset_type)] : undefined;
                    opts.push({value: String(aid), label: name, iconUrl: iconSrc ?? undefined, ...(iconCandidates ? {iconCandidates} : {}), ...(searchText ? {searchText} : {})});
                }
                return opts.sort((a, b) => {
                    if (a.value === '__null__') return -1;
                    if (b.value === '__null__') return 1;
                    return a.label.localeCompare(b.label);
                });
            })(),
            getValue: (d) => {
                const tx = d.followTx ?? d.tx;
                return tx.asset_id ? String(tx.asset_id) : '__null__';
            },
            cell: (d) => {
                watch.assets();
                if (!d.tx.asset_id) return '—';
                const info = getAssetInfo(d.tx.asset_id);
                const nameHtml = escapeHtml(info?.display_name ?? `#${d.tx.asset_id}`);
                const iconSrc = info?.icon_url ?? (info?.asset_type ? getAssetTypeIconUrl(info.asset_type) : null);
                const iconHtml = iconSrc ? `<img src="${escapeHtml(iconSrc)}" alt="" width="20" height="20" loading="lazy" class="inline-block mr-1 align-middle"${assetIconFallbackAttributes(!!info?.icon_url, info?.asset_type)} />` : '';
                return {
                    type: 'html',
                    html: `<span role="link" tabindex="0" data-asset-navigate="${d.tx.asset_id}" class="inline-flex items-center gap-1 min-w-0 cursor-pointer group" data-testid="tx-asset-link-${d.tx.asset_id}">${iconHtml}<span class="min-w-0 ${overflowScrollTextClass}">${nameHtml}</span><span class="shrink-0 opacity-0 group-hover:opacity-60 transition-opacity text-lf-muted text-[10px] ml-0.5">↗</span></span>`,
                };
            },
        },
        {
            id: 'broker',
            header: () => t('transactions.table.broker'),
            type: 'enum',
            width: 160,
            urlKey: 'broker_id',
            enumOptions: brokers.map((b) => {
                const color = getBrokerColor(b.id, brokers);
                return {
                    value: String(b.id),
                    label: b.name ?? `#${b.id}`,
                    iconCandidates: getBrokerIconCandidates(b),
                    dotColor: color.bg,
                };
            }),
            getValue: (d) => String((d.followTx ?? d.tx).broker_id),
            cell: (d) => {
                const name = brokerName(d.tx.broker_id);
                const role = getBrokerRole(d.tx.broker_id);
                return {
                    type: 'custom',
                    component: BrokerBadge,
                    props: {
                        broker: getBrokerInfo(d.tx.broker_id) ?? brokers.find((b) => b.id === d.tx.broker_id) ?? {id: d.tx.broker_id, name},
                        size: 16,
                        showName: true,
                        showRole: true,
                        role,
                        tooltip: name,
                        rootClass: 'tx-broker-cell',
                        nameClass: 'tx-broker-name',
                    },
                };
            },
        },
        {
            id: 'tags',
            header: () => t('common.tags'),
            type: 'multi-enum',
            width: 200,
            urlKey: 'tags',
            enumOptions: (() => {
                const tagSet = new Set<string>();
                for (const r of mainRows) {
                    if (r.tags) for (const tag of r.tags) tagSet.add(tag);
                }
                return [...tagSet].sort().map((tag) => ({value: tag, label: tag, dotColor: getStringColor(tag).bg}));
            })(),
            getValue: (d) => ((d.followTx ?? d.tx).tags ?? []).join(','),
            getMultiValue: (d) => (d.followTx ?? d.tx).tags ?? [],
            cell: (d) => {
                const tags = d.tx.tags ?? [];
                if (tags.length === 0) return '—';
                const html = tags
                    .map((tag) => {
                        const badgeStyle = getStringBadgeStyle(tag);
                        return `<span class="tx-tag-badge" style="${badgeStyle}">${escapeHtml(tag)}</span>`;
                    })
                    .join('');
                return {type: 'html', html: `<span class="tx-tag-list" data-testid="tx-tag-list-${d.tx.id}">${html}</span>`};
            },
        },
        {
            id: 'id',
            header: 'ID',
            type: 'number',
            width: 60,
            urlKey: 'id',
            sortable: true,
            filterable: true,
            integerOnly: true,
            hiddenByDefault: false,
            getValue: (d) => (d.followTx ?? d.tx).id,
            // TODO: filtro composito multi-range per ID (come currency-stack con range multipli)
            // 66 TL-2: a row of the Bulk offered by a picker names itself (`_rowRef`, «row N» for a new one).
            cell: (d) => ({type: 'html', html: `<span class="font-mono text-xs text-lf-muted" data-testid="tx-id-${d.tx.id}">${escapeHtml((d.tx as TXReadItem & {_rowRef?: string})._rowRef ?? `#${d.tx.id}`)}</span>`}),
        },
        {
            id: 'description',
            header: t('common.description') || 'Description',
            type: 'text',
            width: 180,
            urlKey: 'description',
            sortable: true,
            filterable: true,
            hiddenByDefault: false,
            getValue: (d) => (d.followTx ?? d.tx).description ?? '',
            cell: (d) => {
                const desc = d.tx.description ?? '';
                if (!desc) return {type: 'html', html: ''};
                const escaped = escapeHtml(desc);
                const cell: CellContent = {
                    type: 'html',
                    html: `<span class="block truncate w-full text-xs text-lf-secondary" data-testid="tx-desc-${d.tx.id}">${escaped}</span>`,
                };
                // Show tooltip only if text is long enough to potentially truncate
                if (desc.length > 20) {
                    cell.tooltip = {text: desc, position: 'top', maxWidth: '300px'};
                }
                return cell;
            },
        },
    ];
}
