/**
 * The Bulk editor's row model: a saved transaction, or a Form payload, as the grid's DraftFields, and the pairing of
 * two rows. No component state: everything here depends on its arguments and on the transaction-type rules.
 */
import {type TransactionTypeCode, getCostBasisRule, getTypeRule} from '$lib/features/transactions/transactionTypeStore';
import {exactDecimalSign, magnitudeForRule} from '$lib/features/transactions/txPayloadHelpers';
import {formatDecimalForDisplay} from '$lib/utils/core/formatDecimal';
import type {TXReadItem} from '../types';
import type {DraftFields, PendingOp} from './txBulkTypes';

/** A quantity's digits as the grid shows them, trailing zeros dropped, never in exponent notation (C-97b): through
 *  Number a satoshi read `1e-8`, in the cell and in the payload. Never cut: a value past the budget stays whole, and
 *  the Save says why. */
export function quantityText(value: string): string {
    return formatDecimalForDisplay(value, {maxFrac: value.length});
}

/** Extract display-ready DraftFields from a TXReadItem (auto-sign applied). */
export function fieldsFromTx(tx: TXReadItem): DraftFields {
    const rule = getTypeRule(tx.type);
    // The editor's convention (W-B65): a value whose rule demands a negative is held as its magnitude, exactly; never
    // through Number, which turned a satoshi into `1e-8` (C-97b) and an amount read back with noise into another one.
    const qty = magnitudeForRule(tx.quantity, rule.quantityRule);
    const cash = tx.cash ? {code: tx.cash.code, amount: magnitudeForRule(tx.cash.amount, rule.cashSign)} : null;
    const cbo = tx.cost_basis_override
        ? typeof tx.cost_basis_override === 'object' && tx.cost_basis_override !== null
            ? {code: String((tx.cost_basis_override as any).code ?? ''), amount: String((tx.cost_basis_override as any).amount ?? '')}
            : {amount: String(tx.cost_basis_override), code: tx.cash?.code ?? ''}
        : null;
    // Derive cost_basis_mode from backend rules
    // For DB rows: if cost_basis is present → 'manual'; if absent but applicable → still 'manual'
    // (existing rows without cost_basis were saved intentionally or before the feature existed).
    // Only NEW creates get 'auto' (see applyFormPayload fallback).
    const rawQty = Number(tx.quantity);
    const side: 'from' | 'to' | 'self' = tx.related_transaction_id != null ? (rawQty < 0 ? 'from' : 'to') : 'self';
    const cbRule = getCostBasisRule(tx.type, side);
    let cbMode: 'auto' | 'manual' | null = null;
    // A cost only where units come in: an ADJUSTMENT taking units out has no value (N78-1).
    if (cbRule !== 'forbidden' && !(cbRule === 'required_qty_pos' && rawQty <= 0)) {
        cbMode = 'manual';
    }
    return {
        broker_id: tx.broker_id,
        asset_id: tx.asset_id ?? null,
        type: tx.type as TransactionTypeCode,
        date: tx.date,
        quantity: qty,
        cash,
        tags: [...(tx.tags ?? [])],
        description: tx.description ?? '',
        asset_event_id: tx.asset_event_id ?? null,
        cost_basis_override: cbo,
        cost_basis_mode: cbMode,
    };
}

/** Get DB id from PendingOp (undefined for creates). */
export function opTxId(op: PendingOp): number | undefined {
    return op.op === 'edit' ? op.txId : undefined;
}

/** Collapse two standalone ops into one paired row (main + hidden partner).
 *  Used post-promote (DD-BF2). The "to" op becomes hidden (pairedWith set).
 *  "from" = negative cash or negative qty. */
export function collapseIntoPaired(opA: PendingOp, opB: PendingOp): {main: PendingOp; removeTempId: string} {
    const cashA = Number(opA.fields.cash?.amount ?? 0);
    const cashB = Number(opB.fields.cash?.amount ?? 0);
    const qtyA = Number(opA.fields.quantity ?? 0);
    let from = opA,
        to = opB;
    if (cashA > 0 && cashB <= 0) {
        from = opB;
        to = opA;
    } else if (cashA === 0 && cashB === 0 && qtyA > 0) {
        from = opB;
        to = opA;
    }
    // Mark "to" as hidden partner of "from"
    to.pairedWith = from.tempId;
    return {main: from, removeTempId: ''}; // no removal — to stays in ops but hidden
}

/** Whether a row of these fields takes a cost-basis mode: the guardrail of `applyFormPayload` below, on the exact sign
 *  of the quantity as the payload reads it (`diffDualItem`). */
export function costBasisModeAllowed(fields: DraftFields): boolean {
    const sign = exactDecimalSign(fields.quantity ?? '0') ?? 0;
    const side: 'from' | 'to' | 'self' = sign < 0 ? 'from' : sign > 0 ? 'to' : 'self';
    const cbRule = getCostBasisRule(fields.type, side);
    return cbRule !== 'forbidden' && !(cbRule === 'required_qty_pos' && sign <= 0);
}

/** A Form payload written onto a row's fields, in the editor's convention. */
export function applyFormPayload(target: DraftFields, p: Record<string, unknown>) {
    const prevType = target.type; // Capture before overwrite for type-change detection
    if (typeof p.broker_id === 'number') target.broker_id = p.broker_id;
    if (typeof p.type === 'string') target.type = p.type as TransactionTypeCode;
    if (typeof p.date === 'string') target.date = p.date;
    if (typeof p.quantity === 'string') target.quantity = p.quantity;
    target.asset_id = (p.asset_id as number | null | undefined) ?? null;
    target.cash = (p.cash as DraftFields['cash']) ?? null;
    target.tags = Array.isArray(p.tags) ? (p.tags as string[]) : [];
    target.description = typeof p.description === 'string' ? p.description : '';
    target.asset_event_id = (p.asset_event_id as number | null | undefined) ?? null;
    target.cost_basis_override = p.cost_basis_override && typeof p.cost_basis_override === 'object' && 'code' in (p.cost_basis_override as any) ? (p.cost_basis_override as {code: string; amount: string}) : null;

    // Derive cost_basis_mode with backend-driven guardrail
    const typeChanged = target.type !== prevType;
    const qty = Number(target.quantity ?? 0);
    const side: 'from' | 'to' | 'self' = qty < 0 ? 'from' : qty > 0 ? 'to' : 'self';
    const cbRule = getCostBasisRule(target.type, side);

    if (cbRule === 'forbidden' || (cbRule === 'required_qty_pos' && qty <= 0)) {
        // Guardrail: forbidden OR required_qty_pos with non-positive qty → no cost_basis
        target.cost_basis_mode = null;
        target.cost_basis_override = null;
    } else if (typeof p._cost_basis_mode === 'string') {
        // Explicit mode from FormModal — only accept if backend rule allows it
        // (cbRule is already != 'forbidden' here thanks to the guard above)
        const cbAllowed = !(cbRule === 'required_qty_pos' && qty <= 0);
        target.cost_basis_mode = cbAllowed ? (p._cost_basis_mode as 'auto' | 'manual') : null;
    } else if (target.cost_basis_mode === null || typeChanged) {
        // Re-derive: mode was null (fresh from defaultFields) or type actually changed
        const cbAllowed = !(cbRule === 'required_qty_pos' && qty <= 0);
        if (target.cost_basis_override) {
            target.cost_basis_mode = 'manual';
        } else if (cbAllowed) {
            target.cost_basis_mode = 'auto';
        } else {
            target.cost_basis_mode = null;
        }
    }
    // else: target already has 'auto' or 'manual' and no explicit override → preserve
    // A type whose cost basis is a stated value (`costBasisAuto` false: a REWARD, project 79) never takes Auto
    if (target.cost_basis_mode === 'auto' && !getTypeRule(target.type).costBasisAuto) target.cost_basis_mode = 'manual';

    // Back to the editor's convention, last, so the derivation above reads the Form's payload as it always has
    // (W-B65): the Form pushes signed values, the editor holds a negative-rule value as its magnitude (`fieldsFromTx`),
    // and an untouched «Apply» must land where the row started — its cell, its status and the close guard's key.
    const heldRule = getTypeRule(target.type);
    target.quantity = magnitudeForRule(target.quantity, heldRule.quantityRule);
    if (target.cash) target.cash = {code: target.cash.code, amount: magnitudeForRule(target.cash.amount, heldRule.cashSign)};
}
