/**
 * The form's draft as pure functions: an empty one, one read from a row, the two sides of a pair and the payloads built
 * from them. `TransactionFormModal` owns the state; nothing here reads it.
 */
import {getEditableBrokers} from '$lib/stores/reference/brokerStore';
import {todayIso} from '$lib/utils/dateOnly';
import {getTypeRule, type PairFormLayout, type TransactionTypeCode} from '../transactionTypeStore';
import {applySign, buildDualCreatePayloads, diffDualItem, exactDecimalSign, type PairFormLayout as PayloadPairLayout, type TxDualSide, type TxFields, type TxOriginal} from '../txPayloadHelpers';
import type {TXReadItem} from '../types';
import type {DualDraftTo, FormDraft} from './txFormTypes';

export type FormMode = 'create' | 'edit' | 'view';
export type CostBasisMode = 'auto' | 'manual';
export type PairSides = {draft: FormDraft; dualTo: DualDraftTo};

export function emptyDraftFor(forcedBroker: number | null, defaultBrokerId: number | null): FormDraft {
    const brokers = getEditableBrokers();
    // Bugfix-2 §C9: only auto-pick a broker if exactly one is available;
    // otherwise leave the field empty (0 = unset sentinel) so the user
    // is forced to choose consciously. defaultBrokerId (soft, editable) wins
    // over that heuristic but not over forcedBroker (hard-locked).
    const defaultBroker = forcedBroker ?? defaultBrokerId ?? (brokers.length === 1 ? brokers[0].id : 0);
    return {
        broker_id: defaultBroker,
        asset_id: null,
        type: 'BUY',
        date: todayIso(),
        // Empty on purpose (T1-b): a pre-filled "0" forces the user to
        // cursor around it just to type decimals. Validation already
        // rejects empty/zero until a real quantity is typed.
        quantity: '',
        cash: null,
        tags: [],
        description: '',
        asset_event_id: null,
        cost_basis_override: null,
        link_uuid: null,
    };
}

export function emptyDualTo(): DualDraftTo {
    return {broker_id: 0, cash: null, date: todayIso()};
}

export function draftFromTx(tx: TXReadItem, mode: FormMode): FormDraft {
    const txRule = getTypeRule(tx.type);
    // Auto-sign: show positive values for auto-negated types
    // Also normalize paired types (transfer_asset, transfer_cash) — the dual
    // form always displays absolute values; sign is determined by From/To sides.
    let qty = tx.quantity;
    if (txRule.quantityRule === 'negative' || txRule.pairFormLayout != null) {
        qty = applySign(qty, 'positive');
    }
    let cash = tx.cash ? {code: tx.cash.code, amount: tx.cash.amount} : null;
    // Paired cash editors show magnitudes; the collector signs the two legs.
    if (cash && (txRule.cashSign === 'negative' || (txRule.requiresPair && mode !== 'view'))) {
        cash = {code: cash.code, amount: applySign(cash.amount, 'positive')};
    }
    return {
        broker_id: tx.broker_id,
        asset_id: tx.asset_id ?? null,
        type: tx.type as TransactionTypeCode,
        // T3: the date is always preserved — duplicating is how users fix a
        // misclassified historical row, and resetting to today destroyed
        // exactly the field they needed to keep.
        date: tx.date,
        quantity: qty,
        cash,
        tags: [...(tx.tags ?? [])],
        description: tx.description ?? '',
        asset_event_id: tx.asset_event_id ?? null,
        cost_basis_override: (() => {
            const cbo = tx.cost_basis_override;
            if (!cbo) return null;
            if (typeof cbo === 'object' && cbo !== null) return {code: String((cbo as any).code ?? ''), amount: String((cbo as any).amount ?? '')};
            // Legacy string "42.50" (no currency) → use TX cash code as fallback
            const s = String(cbo).trim();
            if (!s) return null;
            const parts = s.split(/\s+/);
            if (parts.length >= 2) return {amount: parts[0], code: parts[1]};
            return {amount: parts[0], code: tx.cash?.code ?? ''};
        })(),
        link_uuid: null,
    };
}

/** C1-fix: apply partner data to the dual-form "To" side. Shared by
 *  both `fetchPartner` (API) and items[1] injection. The row read may be the receiving leg: then the draft is
 *  rebuilt from the partner. */
export function withPartnerSides(row: TXReadItem, partner: TXReadItem, layout: PairFormLayout, sides: PairSides, mode: FormMode): PairSides {
    let {draft, dualTo} = sides;
    if (layout === 'fx') {
        const myAmount = Number(row.cash?.amount ?? 0);
        const partnerAmount = Number(partner.cash?.amount ?? 0);
        if (myAmount > 0 && partnerAmount < 0) {
            draft = draftFromTx(partner, mode);
            dualTo = {
                broker_id: partner.broker_id,
                cash: row.cash ? {code: row.cash.code, amount: applySign(row.cash.amount, 'positive')} : null,
                date: row.date,
            };
        } else {
            dualTo = {
                broker_id: partner.broker_id,
                cash: partner.cash ? {code: partner.cash.code, amount: applySign(partner.cash.amount, 'positive')} : null,
                date: partner.date,
            };
        }
    } else if (layout === 'transfer_asset') {
        const myQtySign = exactDecimalSign(row.quantity) ?? 0;
        if (myQtySign > 0) {
            // row is receiver (qty>0), partner is sender (qty<0)
            draft = draftFromTx(partner, mode);
            dualTo = {broker_id: row.broker_id, cash: null, date: row.date, cost_basis_override: row.cost_basis_override ? (typeof row.cost_basis_override === 'object' ? (row.cost_basis_override as {code: string; amount: string}) : null) : null};
        } else {
            // row is sender (qty<0), partner is receiver (qty>0)
            dualTo = {broker_id: partner.broker_id, cash: null, date: partner.date, cost_basis_override: partner.cost_basis_override ? (typeof partner.cost_basis_override === 'object' ? (partner.cost_basis_override as {code: string; amount: string}) : null) : null};
        }
        // Sender draft must have empty cost_basis_override
        draft = {...draft, cost_basis_override: null};
        // Dual form always shows absolute qty — sign is determined by From/To sides
        draft = {...draft, quantity: applySign(draft.quantity, 'positive')};
    } else if (layout === 'transfer_cash') {
        const myAmount = Number(row.cash?.amount ?? 0);
        const fromRow = myAmount < 0 ? row : partner;
        const toRow = myAmount < 0 ? partner : row;
        draft = draftFromTx(fromRow, mode);
        if (draft.cash) {
            draft = {...draft, cash: {code: draft.cash.code, amount: applySign(draft.cash.amount, 'positive')}};
        }
        dualTo = {broker_id: toRow.broker_id, cash: null, date: toRow.date};
    }
    // B1-fix: if the pair has mismatched description, concatenate with explanatory note
    const rowDesc = row.description ?? '';
    const partnerDesc = partner.description ?? '';
    if (rowDesc !== partnerDesc) {
        const parts: string[] = [];
        if (rowDesc) parts.push(rowDesc);
        if (partnerDesc) parts.push(partnerDesc);
        draft = {...draft, description: parts.join(' | ') + ' [auto-merged: pair had mismatched descriptions]'};
    }
    // B1-fix: if the pair has mismatched tags, union them
    const rowTags = row.tags ?? [];
    const partnerTags = partner.tags ?? [];
    if (JSON.stringify([...rowTags].sort()) !== JSON.stringify([...partnerTags].sort())) {
        const merged = [...new Set([...rowTags, ...partnerTags])].sort();
        draft = {...draft, tags: merged};
    }
    return {draft, dualTo};
}

/** Convert the form draft to the shared TxFields interface. */
export function txFieldsOf(draft: FormDraft, costBasisMode: CostBasisMode, wacCurrencyHint: string | null): TxFields {
    // Normalize cost_basis_override: treat empty amount as null
    const cbo = draft.cost_basis_override?.amount?.trim() ? draft.cost_basis_override : null;
    // In auto mode, use wacCurrencyHint as currency override (amount=0 sentinel)
    const cbOverride = costBasisMode === 'auto' ? (wacCurrencyHint ? {code: wacCurrencyHint, amount: '0'} : null) : cbo;
    return {
        type: draft.type,
        broker_id: draft.broker_id,
        date: draft.date,
        quantity: draft.quantity,
        asset_id: draft.asset_id,
        cash: draft.cash,
        tags: draft.tags,
        description: draft.description,
        cost_basis_override: cbOverride,
        cost_basis_mode: costBasisMode,
        asset_event_id: draft.asset_event_id,
        link_uuid: draft.link_uuid,
    };
}

/**
 * Build 2 TXCreateItem payloads for dual-form mode, from the "From" side's fields and the "To" side.
 * Shared link_uuid connects them as a pair.
 */
export function dualCreatesOf(pairLayout: PairFormLayout, fields: TxFields, to: DualDraftTo, linkUuid: string): Record<string, unknown>[] {
    const toSide: TxDualSide = {
        broker_id: to.broker_id,
        date: to.date,
        cash: to.cash,
        quantity: to.quantity,
        cost_basis_override: to.cost_basis_override,
    };
    return buildDualCreatePayloads(pairLayout as PayloadPairLayout, fields, toSide, linkUuid);
}

/**
 * Build 2 TXUpdateItem payloads for dual-form edit mode.
 * Only include PATCHABLE fields that actually changed vs the original.
 *
 * The items are payloads of a creation, which leave an empty note and empty tags out. An update that leaves them out keeps
 * the saved ones, so they are put back empty: `diffDualItem` then sends them only for a row that held some.
 */
export function dualUpdatesOf(items: Record<string, unknown>[], pairLayout: PairFormLayout | null, mainRow: TXReadItem, partnerRow: TXReadItem, costBasisMode: CostBasisMode): Record<string, unknown>[] {
    // Determine which original row maps to which item (From=items[0], To=items[1])
    let fromOrig: TXReadItem = mainRow;
    let toOrig: TXReadItem = partnerRow;
    if (pairLayout === 'fx') {
        if (Number(mainRow.cash?.amount ?? 0) > 0) {
            fromOrig = partnerRow;
            toOrig = mainRow;
        }
    } else if (pairLayout === 'transfer_asset') {
        if ((exactDecimalSign(mainRow.quantity) ?? 0) > 0) {
            fromOrig = partnerRow;
            toOrig = mainRow;
        }
    } else if (pairLayout === 'transfer_cash') {
        if (Number(mainRow.cash?.amount ?? 0) >= 0) {
            fromOrig = partnerRow;
            toOrig = mainRow;
        }
    }

    const [fromItem, toItem] = items.map((item) => ({description: null, tags: [], ...item}));
    const allItems = [diffDualItem(fromItem, fromOrig as unknown as TxOriginal, null), diffDualItem(toItem, toOrig as unknown as TxOriginal, costBasisMode)];
    // Only include items that have actual changes (more than just `id`)
    return allItems.filter((item) => Object.keys(item).length > 1);
}
