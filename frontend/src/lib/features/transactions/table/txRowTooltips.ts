/**
 * The plain texts of the transactions table's row helps: the linked event, the linked pair and the charge's parent.
 *
 * The translator is passed in (`translateOr.ts` explains why), so a cell that calls one of these still reads the
 * component's `$t` while it renders.
 */
import {transactionTypeName} from '$lib/features/transactions/transactionTypeName';
import {resolveBrokerName} from '$lib/features/brokers/lots/lotChartShared';
import {formatCellDate} from '$lib/components/table/dataTableLogic';
import {getBrokerInfo, getBrokerRole} from '$lib/stores/reference/brokerStore';
import type {BrokerLike} from '$lib/utils/broker/brokerColors';
import {getRoleShortLabel} from '$lib/utils/broker/brokerRoleHelpers';
import {formatCompactCurrencyAmountPlain} from '$lib/utils/currency/currencyFormat';
import {getEventTypeEmoji} from '../transactionTypeStore';
import type {DisplayRow} from '../txTableRows';
import type {AssetEvent, TXReadItem} from '../types';

/** svelte-i18n's `$t`, as the table hands it on. */
export type TableTranslate = (key: string, options?: {values: Record<string, string | number>}) => string;

export interface RowTooltipContext {
    t: TableTranslate;
    brokers: BrokerLike[];
    /** Every row the table knows, main and partner, by id. */
    partnerLookup: ReadonlyMap<number, TXReadItem>;
    eventTooltipMap: ReadonlyMap<number, AssetEvent>;
}

export function eventTooltipText(eventId: number, {t, eventTooltipMap}: RowTooltipContext): string {
    const ev = eventTooltipMap.get(eventId);
    if (!ev) return t('common.linkedEvent') || 'Linked event';
    const emoji = getEventTypeEmoji(ev.type);
    const typeName = t(`assetDetail.eventType.${ev.type}`) || ev.type;
    const amount = Number(ev.value);
    // An asset event describes the asset, not this portfolio: its value is public (D5′-c). Compact, as every number
    // of the table (DF-8, Q2).
    const currText = Number.isFinite(amount) ? formatCompactCurrencyAmountPlain(String(ev.value), ev.currency, {sensitivity: 'public'}) : `${ev.value} ${ev.currency}`;
    // Line 1: emoji + translated type name + date
    const line1 = `${emoji} ${typeName} · ${ev.date}`;
    // Line 2: formatted amount
    const line2 = currText + (ev.is_auto ? '  ⚙ auto' : '');
    // Line 3+: notes (if any)
    const lines = [line1, line2];
    if (ev.notes) lines.push(ev.notes);
    return lines.join('\n');
}

/** The partner broker in the 🔗's help: its name and, in words, the user's role on it (85 BTN-3: the help is plain
 *  text, so the role icon and the lock of a broker the user cannot open become a word). */
function brokerLabelText(brokerId: number | null, {t, brokers}: RowTooltipContext): string {
    if (brokerId == null) return '?';
    const name = getBrokerInfo(brokerId)?.name ?? resolveBrokerName(brokerId, brokers);
    const role = getBrokerRole(brokerId);
    const access = role ? getRoleShortLabel(role, (key) => t(key)) : t('transactions.linkTooltip.noAccess');
    return `${name} (${access})`;
}

/** The 🔗's long text, plain (the Button's `help`, escaped by the tooltip). */
export function linkedPairTooltip(d: DisplayRow, context: RowTooltipContext): string {
    const {t, brokers, partnerLookup} = context;
    const type = d.tx.type;
    const partner = d.tx.related_transaction_id != null ? partnerLookup.get(d.tx.related_transaction_id) : null;
    // Bug5-fix: use partner_broker_id when partner row is inaccessible
    const partnerBrokerId = partner?.broker_id ?? d.tx.partner_broker_id ?? null;
    const partnerBrokerLabel = brokerLabelText(partnerBrokerId, context);
    const thisBroker = resolveBrokerName(d.tx.broker_id, brokers);
    const currency = d.tx.cash?.code ?? '?';

    /** Format a cash amount as plain text for tooltips. */
    // DF-8 (Q2): compact, as the cash cell shows it.
    const fmtCash = (code: string, amount: string | undefined): string => {
        const n = Number(amount ?? 0);
        if (!Number.isFinite(n)) return `${amount} ${code}`;
        return formatCompactCurrencyAmountPlain(String(amount ?? '0').replace(/^[-+]/, ''), code);
    };

    if (type === 'TRANSFER') {
        if (d.isReceiver) {
            return `📥 ${t('transactions.linkTooltip.transferIn') || `Received from ${partnerBrokerLabel}`}`.replace('{broker}', partnerBrokerLabel);
        }
        return `📤 ${t('transactions.linkTooltip.transferOut') || `Sent to ${partnerBrokerLabel}`}`.replace('{broker}', partnerBrokerLabel);
    }
    if (type === 'FX_CONVERSION') {
        const thisAmount = fmtCash(currency, d.tx.cash?.amount);
        const partnerCurr = partner?.cash?.code ?? '?';
        const partnerAmount = fmtCash(partnerCurr, partner?.cash?.amount);
        // Show both sides: "Converting 1,000.00 € EUR → 1,090.00 $ USD"
        if (d.isReceiver) {
            return `💱 ${t('transactions.linkTooltip.fxReceive') || `Converted from ${partnerAmount}`}`.replace('{amount}', `${partnerAmount} → ${thisAmount}`);
        }
        return `💱 ${t('transactions.linkTooltip.fxSend') || `Converting to ${partnerAmount}`}`.replace('{amount}', `${thisAmount} → ${partnerAmount}`);
    }
    // Cash transfers between brokers (DEPOSIT↔WITHDRAWAL, or same-type linked)
    if (type === 'DEPOSIT' && partner) {
        return `🏦 ${t('transactions.linkTooltip.depositFrom') || `Cash in from ${partnerBrokerLabel}`}`.replace('{broker}', partnerBrokerLabel).replace('{currency}', currency);
    }
    if (type === 'WITHDRAWAL' && partner) {
        return `🏦 ${t('transactions.linkTooltip.withdrawalTo') || `Cash out to ${partnerBrokerLabel}`}`.replace('{broker}', partnerBrokerLabel).replace('{currency}', currency);
    }
    // Generic fallback — cash transfer / linked pair
    return `🏦 ${t('transactions.linkTooltip.generic') || 'Cash transfer'} — ${thisBroker} ↔ ${partnerBrokerLabel}`;
}

/** F5: «Charge of: <type> · <date>» — the parent of a charge row. */
export function chargeOfTooltip(d: DisplayRow, {t, partnerLookup}: RowTooltipContext): string {
    const parent = partnerLookup.get(d.tx.parent_transaction_id ?? 0);
    if (!parent) return t('transactions.linkTooltip.chargeOfOther') || 'Charge of another transaction';
    const type = transactionTypeName(t, parent.type);
    return t('transactions.linkTooltip.chargeOf', {values: {type, date: formatCellDate(parent.date)}}) || `Charge of: ${type} · ${parent.date}`;
}
