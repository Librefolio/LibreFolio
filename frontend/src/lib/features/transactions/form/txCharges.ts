/**
 * txCharges.ts — the linked charges of a parent in the transaction form (project 66, issue #25).
 *
 * A FEE or a TAX (a *charge*) can point at the transaction it belongs to, its *parent* (a BUY, SELL, DIVIDEND, INTEREST,
 * DEPOSIT or WITHDRAWAL: the type's `chargeRole`). The form of a parent lists its charges in a section of its own: the
 * rows already saved, the rows added in this form, and what the user unlinked or deleted. Every voice is only itself: the
 * parent's amount never holds its charges, and the charges are rows of their own in the batch (developer decisions of
 * 12/11/2026). This module is the section's model, pure: the rows from what the API returns, the rows the form adds and
 * the read-only total under them. The form saves nothing itself: the Bulk editor turns the drafts into its operations
 * (`bulk/bulkChargeDrafts.ts`) and sends them (`bulk/bulkPayloads.ts`).
 *
 * The form shows magnitudes and the type carries the sign (`buildSignedCash`, on the way out), as for every other amount
 * of the form.
 */
import type {TXReadItem} from '../types';
import {magnitudeForRule} from '$lib/features/transactions/txPayloadHelpers';
import {tradeTotalWithCharges, type CashDirection, type CurrencyTotal} from './txTradeAmount';

export type ChargeType = 'FEE' | 'TAX';

/** An amount with its currency, as the form holds it: a magnitude. */
export interface ChargeCash {
    amount: string;
    code: string;
}

/** One row of the section: a saved charge, or one added in this form. */
export interface ChargeDraft {
    /** Stable UI key: `saved-<id>` for a saved row, `new-<n>` for a new one. */
    key: string;
    /** The saved id; `null` for a new row. */
    id: number | null;
    type: ChargeType;
    cash: ChargeCash | null;
    /** The charge's own note (its `description`): `''` when none. */
    description: string;
    /** The values saved, for the diff; `null` for a new row. */
    original: {type: ChargeType; cash: ChargeCash | null; description: string} | null;
    /** A saved charge the picker added to this parent's section (it belongs to no parent yet, lot F4): the batch links it. */
    linkNew?: boolean;
    /** 66 DLG-3: the name of the Bulk's row behind an `op-<tempId>` key («row 3»), for the windows that draw the group. A
     *  name, not a value: it is no part of `chargesKey` and the batch never reads it. Absent elsewhere: a row typed in the
     *  form (`new-<n>`) is «new» in the group. */
    ref?: string;
    /**
     * `linked`: in the section. A saved charge the user took out of it is kept with its state, so the batch and the Bulk
     * (F7) still see it: `unlink` (it stays, as a row of its own, with the changes the user typed) or `delete`. A new row
     * the user trashes simply leaves the list.
     */
    state: ChargeState;
}

export type ChargeState = 'linked' | 'unlink' | 'delete';

/** A charge's parent that is a new row of the Bulk (66 TL-11): its key (`op-<tempId>`), its name there («row 3»), its values. */
export interface HandedNewParent {
    key: string;
    ref: string;
    /** Signed as the ledger, as the Bulk's panels show it. */
    row: TXReadItem;
    /** 66 DLG-3: every OTHER charge of that parent still linked (not unlinked, not «del»), this row aside, in the Bulk's
     *  order. The two fields below follow from it (`handedNewParent`): one source. */
    charges?: HandedGroupCharge[];
    /** 66 TL-15: how many OTHER charges of that parent stay linked (not unlinked, not «del»): «Delete» needs 0. */
    otherCharges?: number;
    /** 66 TL-16: the SAVED charges still linked under that parent, this row aside. They keep their broker and asset, so a
     *  change of either on this row asks first (the window of TL-12) and «Unlink» sends their ids (`_sibling_unlink`). */
    savedSiblings?: HandedSibling[];
}

/** 66 DLG-3: one charge of a new parent's group, as the Bulk hands it: the Bulk's row (`op-<tempId>`), its name, its saved
 *  id (`null` for a new row) and its values, signed as the ledger (a draft of the section holds magnitudes). */
export interface HandedGroupCharge {
    key: string;
    ref: string;
    id: number | null;
    row: TXReadItem;
}

/** 66 DLG-4: what the Bulk says about the group of a SAVED parent (`savedGroupInBulk`): the parent as the Bulk holds it
 *  (`null` when it does not), the charges linked to it there (this row aside), every saved id it holds. */
export interface BulkSavedGroup {
    parent: TXReadItem | null;
    charges: HandedGroupCharge[];
    held: readonly number[];
}

/** 66 DLG-4: the other charges of a saved parent as the windows draw them — the server's rows (`parent_ids`) joined with
 *  the Bulk's say. A row the Bulk holds is the Bulk's: its version where it is still linked, gone where it is not («del»,
 *  unlinked, moved). The server's other rows keep their order; what the Bulk links besides closes the list. */
export function mergeSavedGroup(server: readonly TXReadItem[], bulk: BulkSavedGroup | null): HandedGroupCharge[] {
    const fromServer = (row: TXReadItem): HandedGroupCharge => ({key: `saved-${row.id}`, ref: `#${row.id}`, id: row.id, row});
    if (!bulk) return server.map(fromServer);
    const held = new Set(bulk.held);
    const placed = new Set<string>();
    const out: HandedGroupCharge[] = [];
    for (const row of server) {
        if (!held.has(row.id)) {
            out.push(fromServer(row));
            continue;
        }
        const mine = bulk.charges.find((charge) => charge.id === row.id);
        if (mine) {
            out.push(mine);
            placed.add(mine.key);
        }
    }
    return [...out, ...bulk.charges.filter((charge) => !placed.has(charge.key))];
}

/** 66 DLG-3: a new parent with all its other charges; the count (TL-15) and the saved ones (TL-16) follow from them. */
export function handedNewParent(parent: {key: string; ref: string; row: TXReadItem}, charges: HandedGroupCharge[]): HandedNewParent {
    const savedSiblings: HandedSibling[] = charges.flatMap((charge) => (charge.id === null ? [] : [{id: charge.id, type: charge.row.type, cash: charge.row.cash ? {code: charge.row.cash.code, amount: String(charge.row.cash.amount)} : null, description: charge.row.description ?? ''}]));
    return {...parent, charges, otherCharges: charges.length, savedSiblings};
}

/** A saved charge linked under a new parent of the Bulk, as the window names it (66 TL-16). */
export interface HandedSibling {
    id: number;
    type: string;
    cash: ChargeCash | null;
    description: string;
}

/** The Bulk's row behind a key `op-<tempId>`; `null` for a saved row or one typed in the form. */
export function bulkRowOf(key: string): string | null {
    return key.startsWith('op-') ? key.slice(3) : null;
}

export function isChargeType(type: string): type is ChargeType {
    return type === 'FEE' || type === 'TAX';
}

/** The rows of the section from the charges the API returns (`GET /transactions?parent_ids=…`), by id. */
export function chargesFromRows(rows: readonly TXReadItem[]): ChargeDraft[] {
    return rows
        .filter((row) => isChargeType(row.type))
        .slice()
        .sort((a, b) => a.id - b.id)
        .map((row) => {
            const cash = row.cash ? {amount: magnitudeForRule(String(row.cash.amount), 'negative'), code: row.cash.code} : null;
            const type = row.type as ChargeType;
            const description = row.description ?? '';
            return {key: `saved-${row.id}`, id: row.id, type, cash, description, original: {type, cash, description}, state: 'linked' as const};
        });
}

/** A saved charge picked to be linked to this parent (F4): its row, marked `linkNew`; `null` for a row that is no charge. */
export function chargeFromPicked(row: TXReadItem): ChargeDraft | null {
    const [draft] = chargesFromRows([row]);
    if (!draft) return null;
    // 66 TL-2: a new row of the Bulk (`_bulkKey` = `op-<tempId>`): the Bulk links that very row, never a copy of it.
    const {_bulkKey: bulkKey, _rowRef: ref} = row as TXReadItem & {_bulkKey?: string; _rowRef?: string};
    if (bulkKey) return {key: bulkKey, id: null, type: draft.type, cash: draft.cash, description: draft.description, original: null, state: 'linked', ...(ref ? {ref} : {})};
    return {...draft, linkNew: true};
}

/** A new row of the given type, with no amount yet; `seq` keeps its key unique in the form. */
export function newCharge(type: ChargeType, _defaultCode: string | null, seq: number): ChargeDraft {
    return {key: `new-${seq}`, id: null, type, cash: null, description: '', original: null, state: 'linked'};
}

/** Which way the parent's cash goes, from its type's sign rule: out for a negative amount, in for a positive one. */
export function chargeCashDirection(cashSign: string): CashDirection | null {
    if (cashSign === 'negative') return 'out';
    if (cashSign === 'positive') return 'in';
    return null;
}

/** The rows the section shows and counts: the linked ones. */
export function linkedCharges(charges: readonly ChargeDraft[]): ChargeDraft[] {
    return charges.filter((charge) => charge.state === 'linked');
}

/** «Addebito totale» / «Netto incassato»: the parent's amount with its linked charges, per currency (`tradeTotalWithCharges`). */
export function chargesTotal(direction: CashDirection | null, parentCash: ChargeCash | null, charges: readonly ChargeDraft[]): CurrencyTotal[] | null {
    const linked = linkedCharges(charges);
    if (direction === null || parentCash === null || linked.length === 0) return null;
    return tradeTotalWithCharges(
        direction,
        {amount: parentCash.amount, currency: parentCash.code},
        linked.map((charge) => ({amount: charge.cash?.amount ?? '', currency: charge.cash?.code})),
    );
}

/** The linked rows that cannot be saved yet: no amount. The form marks them and does not save. */
export function chargeRowsMissingAmount(charges: readonly ChargeDraft[]): string[] {
    return linkedCharges(charges)
        .filter((charge) => !charge.cash || charge.cash.amount.trim() === '')
        .map((charge) => charge.key);
}

/** What a link needs equal on its two ends (rules 2 and 3). */
export interface LinkContext {
    broker_id: number;
    asset_id: number | null;
}

/**
 * The links made in this Bulk, not saved yet, that a change of broker or asset would break because their other end is
 * saved and cannot follow (66 TL-12): the saved charges linked under this new parent, or the saved parent of this new
 * charge. A new charge is not among them (an all-new group moves together, TL-3b), nor a charge saved under this parent.
 */
export function brokenSavedLinks<T>(current: LinkContext, next: LinkContext, charges: readonly ChargeDraft[], parent: T | null): {charges: ChargeDraft[]; parent: T | null} {
    if (current.broker_id === next.broker_id && current.asset_id === next.asset_id) return {charges: [], parent: null};
    return {charges: linkedCharges(charges).filter((charge) => charge.id !== null && charge.linkNew === true), parent};
}

/** The section's state as one string, for the form's unsaved-changes baseline and its anti-bounce. */
export function chargesKey(charges: readonly ChargeDraft[]): string {
    return JSON.stringify(charges.map((charge) => [charge.key, charge.state, charge.type, charge.cash?.amount ?? null, charge.cash?.code ?? null, charge.description, charge.linkNew === true]));
}

/** A type's place in a link (`TypeRule.chargeRole`): a charge, a parent (a REWARD too, IP-7a), or neither (the pair types, ADJUSTMENT). */
export type ChargeRole = 'charge' | 'parent' | null;

/** A charge's parent as the form shows it: saved, a new row of the Bulk, picked in this opening, or none (or unlinked). */
export type RoleBreakParent = 'saved' | 'new' | 'picked' | null;

/** What a change of type that ends the row's role must ask (66 TL-15). */
export interface RoleBreak {
    /** `charge`: this charge leaves its parent; `parent`: this parent leaves its linked charges. */
    case: 'charge' | 'parent';
    /** The linked charges that cannot stay (case `parent`), in their order; `[]` for case `charge`. */
    charges: ChargeDraft[];
    /** Whether «Delete…» is offered: only when everything the link joins is new (a saved row never leaves the batch). */
    canDelete: boolean;
}

/**
 * Whether a change of type from `from` to `to` takes the row out of its role in a link (66 TL-15): a charge that stops
 * being one while it has a parent, or a parent that can no longer have charges while some are linked. `null` when nothing
 * breaks (FEE ↔ TAX, a parent type to a parent type, a row with no link).
 *
 * «Delete» is offered for a charge only under a new parent of the Bulk (`parent === 'new'`) of which it is the last
 * linked charge (`otherCharges === 0`), and for a parent only when every linked charge is new.
 */
export function roleBreak(input: {from: ChargeRole; to: ChargeRole; parent: RoleBreakParent; otherCharges?: number; charges: readonly ChargeDraft[]}): RoleBreak | null {
    const {from, to, parent, otherCharges, charges} = input;
    if (from === 'charge' && to !== 'charge') {
        if (parent === null) return null;
        return {case: 'charge', charges: [], canDelete: parent === 'new' && (otherCharges ?? 0) === 0};
    }
    if (from === 'parent' && to !== 'parent') {
        const linked = linkedCharges(charges);
        if (linked.length === 0) return null;
        return {case: 'parent', charges: linked, canDelete: linked.every((charge) => charge.id === null)};
    }
    return null;
}
