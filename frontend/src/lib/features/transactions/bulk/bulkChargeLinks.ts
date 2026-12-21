/**
 * bulkChargeLinks.ts — the links of the Bulk's charges (project 66, F7-b, model H): who owns a charge, «sits under its
 * parent», «leg of a pair», the grid's groups, what a charge's payload names, the group as the Bulk holds it now, «Link» and
 * «Scollega» on the selection, and the two pickers of the forms (TL-2, PARENT-PICK).
 *
 * A charge (a FEE or a TAX) brought into the Bulk is a `PendingOp` of its own, owned by its parent through `chargeOf`
 * (the parent's `tempId`), never through `pairedWith`: the pairs' code is not touched. The link that changes lives on
 * the charge: `parentUnlink` («scollega»: `parent_transaction_id: 0`), `parentLinkId` (a saved parent absent from the
 * Bulk), and a create born in its parent's form carries `followsParent`. Pure; the barrel `bulkCharges.ts` re-exports the
 * public half. `StoreGet`, `ChargeFlag`, `savedParentId`, `without` and `ownerOf` are exported only for the sibling
 * modules (`bulkChargeDrafts.ts`, `bulkChargeDelete.ts`, `bulkChargeClone.ts`).
 */
import type {TXReadItem} from '../types';
import type {DraftFields, PendingOp} from './txBulkTypes';
import {isChargeType} from '../form/txCharges';
import {linkSelection, type LinkOptions, type LinkReason} from '../chargeLinkRules';

export type StoreGet = (id: number) => TXReadItem | undefined;
export type ChargeFlag = 'chargeOf' | 'parentUnlink' | 'parentLinkId' | 'followsParent' | 'byParentChoice' | 'clonedFields';

/** What the payload of a charge carries to name its parent: a create of the batch by its `ref`, or a saved id (0 =
 *  unlink). Never both (`chargeParentTwice`). */
export type ChargeParentFields = {parent_ref: string} | {parent_transaction_id: number};

/** The saved parent of a saved row (`parent_transaction_id`), `null` for none or for a create. */
export function savedParentId(op: PendingOp, get: StoreGet): number | null {
    if (op.op !== 'edit') return null;
    const id = get(op.txId)?.parent_transaction_id ?? null;
    return id != null && id > 0 ? id : null;
}

/** A copy of `op` without these keys: a flag that is off is absent, never `false`, so a round trip changes nothing. */
export function without(op: PendingOp, ...keys: ChargeFlag[]): PendingOp {
    const next = {...op} as PendingOp & Record<string, unknown>;
    for (const key of keys) delete next[key];
    return next;
}

/** What «sits under its parent» reads of a row: the operations of the Bulk, and the rows `buildBulkRowLabels` labels. */
export interface ChargeLinkRow {
    tempId: string;
    op?: 'create' | 'edit';
    markedDelete?: boolean;
    chargeOf?: string;
    parentUnlink?: boolean;
    /** The visible half this hidden half of a pair names (the Bulk's pairs). */
    pairedWith?: string;
}

/** The parent operation `op` names, if present. */
export function ownerOf<R extends ChargeLinkRow>(op: R, ops: readonly R[]): R | undefined {
    if (op.chargeOf === undefined) return undefined;
    return ops.find((other) => other.tempId === op.chargeOf && other !== op);
}

/**
 * 66 C22c: a charge's link undone — the one rule of every path that unlinks a charge (a reset or «Undo split» that makes
 * its parent a leg again, a restore under a parent still «del», «unlink» in its Form or in its parent's Form, «Keep» on
 * a parent's delete). Undoing a link brings the charge back to what it was before that link; `parentUnlink` («unlink»,
 * which sends `parent_transaction_id: 0`) cuts only a SAVED link:
 *   - its saved parent is its current owner (`chargeOf`, or `parentLinkId` naming it) → `parentUnlink`, the owner kept;
 *   - it has a saved parent, but another owner now (unlinked from the saved one, then linked here: «Link» refuses a
 *     charge that still has a parent) → `parentUnlink`, the link made here dropped: unlinked from its saved parent, as
 *     before that link — under that parent again when the Bulk holds it, as it was;
 *   - no saved parent (a link made only in this Bulk, or a new charge) → the link dropped and nothing else: the charge
 *     is back as saved, with no «unlink» badge and nothing to send about a parent (F7 §12.6, F7-d). A new charge that
 *     followed its parent keeps the parent's broker, asset and date as its own, as «Keep» on a parent's delete does.
 * Pure: returns a new operation.
 */
export function unlinkCharge(op: PendingOp, ops: readonly PendingOp[], get: StoreGet): PendingOp {
    const saved = savedParentId(op, get);
    const owner = ownerOf(op, ops);
    if (saved === null) {
        const own = without(op, 'chargeOf', 'parentLinkId', 'parentUnlink', 'followsParent', 'byParentChoice', 'clonedFields');
        if (op.op !== 'create' || !op.followsParent || !owner) return own;
        const {broker_id, asset_id, date} = owner.fields;
        return {...own, fields: {...own.fields, broker_id, asset_id, date}} as PendingOp;
    }
    const savedOwner = owner?.op === 'edit' && owner.txId === saved ? owner : ops.find((other) => other !== op && other.op === 'edit' && other.txId === saved);
    const unlinked = {...without(op, 'chargeOf', 'parentLinkId', 'followsParent', 'clonedFields'), parentUnlink: true} as PendingOp;
    return savedOwner ? ({...unlinked, chargeOf: savedOwner.tempId} as PendingOp) : unlinked;
}

/**
 * A present parent adopts its saved charges: a row whose saved `parent_transaction_id` is P, with no `chargeOf`,
 * `parentUnlink` nor `parentLinkId`, takes as `chargeOf` the edit operation of P, if the Bulk holds it. A `parentLinkId`
 * whose parent arrived becomes `chargeOf`. A `chargeOf` already set is kept. Pairs untouched; idempotent; a new array.
 */
export function adoptCharges(ops: readonly PendingOp[], get: StoreGet): PendingOp[] {
    const byTxId = new Map<number, string>();
    for (const op of ops) if (op.op === 'edit' && !op.inaccessible && !byTxId.has(op.txId)) byTxId.set(op.txId, op.tempId);
    return ops.map((op) => {
        if (op.chargeOf !== undefined) return op;
        if (op.parentLinkId !== undefined) {
            const owner = byTxId.get(op.parentLinkId);
            if (owner === undefined || owner === op.tempId) return op;
            return {...without(op, 'parentLinkId'), chargeOf: owner};
        }
        if (op.parentUnlink) return op;
        const parentId = savedParentId(op, get);
        if (parentId === null) return op;
        const owner = byTxId.get(parentId);
        if (owner === undefined || owner === op.tempId) return op;
        return {...op, chargeOf: owner};
    });
}

/** A reset regenerated a parent's `tempId`: every charge naming the old one names the new one (§11.2). */
export function remapChargeOf(ops: readonly PendingOp[], fromTempId: string, toTempId: string): PendingOp[] {
    return ops.map((op) => (op.chargeOf === fromTempId ? {...op, chargeOf: toTempId} : op));
}

/** 66 C22: the one predicate of «leg of a pair» (rule 8: a leg is neither a parent nor a charge). Every merge of the Bulk —
 *  a saved pair loaded, a merge queued for the save (`pendingPromotes`), two new rows merged — goes through
 *  `collapseIntoPaired`, which names the visible half on the hidden one (`pairedWith`); a saved pair split here loses it.
 *  A hidden half whose partner is missing (a W4b placeholder) is still a leg. */
export function isPairLeg<R extends {tempId: string; pairedWith?: string}>(op: R, ops: readonly R[]): boolean {
    return op.pairedWith !== undefined || ops.some((other) => other.pairedWith === op.tempId);
}

/** The one predicate of «sits under its parent» (§11.7): owned by a present parent and linked to it, or unlinked from a
 *  parent marked for deletion (the state it keeps under it). 66 C21: never under a leg of a pair (rule 8: a leg is no
 *  parent) — a charge «del» or unlinked of a row merged here is a row of its own, never hidden with the leg. */
export function isUnderParent<R extends ChargeLinkRow>(op: R, ops: readonly R[]): boolean {
    const owner = ownerOf(op, ops);
    if (!owner) return false;
    if (isPairLeg(owner, ops)) return false;
    if (!op.parentUnlink) return true;
    return owner.op === 'edit' && owner.markedDelete === true;
}

/**
 * The grid's rows (F7-c1, BK2): the top-level rows in their order, each open parent (`expanded`, by `tempId`) followed by
 * its charges (`isUnderParent`) in the order of the operations. A closed parent's charges are not drawn. A new array;
 * neither input is mutated.
 */
export function foldBulkCharges(top: readonly PendingOp[], ops: readonly PendingOp[], expanded: ReadonlySet<string>): PendingOp[] {
    const under = new Map<string, PendingOp[]>();
    for (const op of ops) {
        if (op.chargeOf === undefined || !expanded.has(op.chargeOf) || !isUnderParent(op, ops)) continue;
        under.set(op.chargeOf, [...(under.get(op.chargeOf) ?? []), op]);
    }
    const rows: PendingOp[] = [];
    for (const row of top) {
        rows.push(row);
        if (expanded.has(row.tempId)) rows.push(...(under.get(row.tempId) ?? []));
    }
    return rows;
}

/**
 * The row on screen that stands for an operation (F7-c1): a charge under its parent is its own row while the group is
 * open, the parent's row while it is closed; any other operation is its visible row (`pairedWith ?? tempId`). The
 * highlight of an issue and the jump to it read it.
 */
export function rowAnchor(op: PendingOp, ops: readonly PendingOp[], expanded: ReadonlySet<string>): string {
    if (op.chargeOf !== undefined && isUnderParent(op, ops)) return expanded.has(op.chargeOf) ? op.tempId : op.chargeOf;
    return op.pairedWith ?? op.tempId;
}

/**
 * How the payload of `op` names its parent; `null` when it sends nothing about it.
 *   - a row marked for deletion: nothing (it is a delete);
 *   - `parentUnlink` on a saved row with a saved parent: `parent_transaction_id: 0`;
 *   - `chargeOf` a create: `parent_ref` = that create's `tempId` (its `ref`, `parentNeedsRef`);
 *   - `chargeOf` a saved parent: its id, unless it is already the saved parent of this row;
 *   - `parentLinkId`: that id, unless already saved.
 */
export function chargeParentFields(op: PendingOp, ops: readonly PendingOp[], get: StoreGet): ChargeParentFields | null {
    if (op.chargeOf === undefined && !op.parentUnlink && op.parentLinkId === undefined) return null;
    if (op.op === 'edit' && op.markedDelete) return null;
    const saved = savedParentId(op, get);
    if (op.parentUnlink) return saved !== null ? {parent_transaction_id: 0} : null;
    const owner = ownerOf(op, ops);
    if (owner) {
        if (owner.op === 'create') return {parent_ref: owner.tempId};
        return saved === owner.txId ? null : {parent_transaction_id: owner.txId};
    }
    if (op.parentLinkId !== undefined) return saved === op.parentLinkId ? null : {parent_transaction_id: op.parentLinkId};
    return null;
}

/** A create carries a `ref` when an operation of the Bulk names it as its parent (`chargeOf`). An unused `ref` is
 *  harmless, so every named one gets it, whatever the state of the charges naming it. */
export function parentNeedsRef(op: PendingOp, ops: readonly PendingOp[]): boolean {
    if (op.op !== 'create') return false;
    return ops.some((other) => other !== op && other.chargeOf === op.tempId);
}

// ---------------------------------------------------------------------------
// The group as the Bulk holds it now: F7-c2 §17.1, 66 DLG-4, TL-14, C21
// ---------------------------------------------------------------------------

/** The charges still linked to a parent (§17.1): under it, not «del», not unlinked; new ones included; in ops order. */
export function linkedChargesOf(parent: PendingOp, ops: readonly PendingOp[]): PendingOp[] {
    return ops.filter((op) => op !== parent && op.chargeOf === parent.tempId && !op.parentUnlink && !(op.op === 'edit' && op.markedDelete) && isUnderParent(op, ops));
}

/**
 * 66 DLG-4: the Bulk's say on the group of a SAVED parent (coordinator's decision, 04/12/2026): the Bulk is a workspace
 * and shows what will be saved. `parent` is the parent's own operation when the Bulk holds it; `charges` the operations
 * linked to it now, in ops order — under it (`linkedChargesOf`), or linked to it while it is absent (`parentLinkId`), or a
 * saved charge of it the Bulk holds untouched — never «del», never unlinked, never `exclude` (the row the form draws as
 * «this row»); `held` every saved id the Bulk holds: for those the Bulk, not the server, decides. Pure.
 */
export function savedGroupInBulk(parentId: number, ops: readonly PendingOp[], get: StoreGet, exclude: string | null): {parent: PendingOp | null; charges: PendingOp[]; held: number[]} {
    const parent = ops.find((op) => op.op === 'edit' && op.txId === parentId) ?? null;
    const linked = (op: PendingOp): boolean => {
        if (op === parent || op.tempId === exclude || op.parentUnlink || (op.op === 'edit' && op.markedDelete)) return false;
        const owner = ownerOf(op, ops);
        if (owner) return owner === parent && isUnderParent(op, ops);
        if (op.parentLinkId !== undefined) return op.parentLinkId === parentId;
        return savedParentId(op, get) === parentId;
    };
    return {parent, charges: ops.filter(linked), held: ops.flatMap((op) => (op.op === 'edit' ? [op.txId] : []))};
}

/**
 * 66 TL-14 (D-12): the saved charges each saved parent loses in this Bulk — the `edit` operations that send «unlink»
 * (`parentUnlink`), not «del», grouped by their SAVED parent id, in the order of the operations, with or without
 * `chargeOf`. A charge linked here to another parent is not lost while that link holds: «Link» drops the unlink. Which
 * parent the Bulk holds (present, «del», a hidden half of a pair) is the editor's question, not this rule's. Pure.
 */
export function lostCharges(ops: readonly PendingOp[], get: StoreGet): Map<number, PendingOp[]> {
    const lost = new Map<number, PendingOp[]>();
    for (const op of ops) {
        if (op.op !== 'edit' || !op.parentUnlink || op.markedDelete) continue;
        const parentId = savedParentId(op, get);
        if (parentId === null) continue;
        lost.set(parentId, [...(lost.get(parentId) ?? []), op]);
    }
    return lost;
}

/**
 * 66 C21: the rows (by `tempId`) that still hold linked charges, so no pair-promote may take them (rule 6): a charge
 * linked under them (`linkedChargesOf`), or a saved charge of theirs the Bulk does not hold yet — the saved count minus
 * the saved charges of that row held here, wherever they sit now (a charge moved to another parent with «Link» is held,
 * so the row it left is free). One pass over `ops`.
 */
export function rowsWithLinkedCharges(ops: readonly PendingOp[], get: StoreGet): Set<string> {
    const byTempId = new Map(ops.map((op) => [op.tempId, op]));
    const heldBySavedParent = new Map<number, number>();
    for (const op of ops) {
        const parentId = savedParentId(op, get);
        if (parentId !== null) heldBySavedParent.set(parentId, (heldBySavedParent.get(parentId) ?? 0) + 1);
    }
    const result = new Set<string>();
    for (const op of ops) {
        // `isUnderParent` holds here: the owner is present and the link not dropped.
        if (op.chargeOf !== undefined && !op.parentUnlink && !(op.op === 'edit' && op.markedDelete)) {
            const owner = byTempId.get(op.chargeOf);
            if (owner && owner !== op) result.add(owner.tempId);
        }
        if (op.op === 'edit' && !op.inaccessible && (get(op.txId)?.charges_count ?? 0) > (heldBySavedParent.get(op.txId) ?? 0)) result.add(op.tempId);
    }
    return result;
}

// ---------------------------------------------------------------------------
// F7-d — U3, «Link» on the Bulk's selection (contract 66-F7 §20.5, corrected by §21.2, §22.2, §23.4)
// ---------------------------------------------------------------------------

/** Why «Link» in the Bulk is off: the page's reasons, and a row marked for deletion in the selection. */
export type BulkLinkReason = LinkReason | 'deleted';

/** What «Link» does with the Bulk's selection; `params` names the first row that breaks the rule. */
export type BulkLinkSelection = {kind: 'hidden'} | {kind: 'disabled'; reason: BulkLinkReason; params: {op: PendingOp; type: string}} | {kind: 'ok'; parent: PendingOp; charges: PendingOp[]};

/**
 * «Link» on the selected rows of the Bulk, by the page's rules (`linkSelection`) read on mirror rows:
 *   - the values are the operation's (broker, asset, type, date); a create has a synthetic id, positive and far
 *     above any saved one (TL-4: a charge under a new parent is linked to it);
 *   - the parent is the one in the Bulk (`chargeOf`), or `parentLinkId`, or the saved one — none after `parentUnlink`
 *     (an unlink already done here: «unlink first» is satisfied);
 *   - a pair is the Bulk's (`pairedWith`), as the payload sends it: a new pair counts, a saved pair split here does not
 *     (§23.4, corrected after the advisor's review).
 * Every `hidden` outcome of `linkSelection` wins; then a selected row marked for deletion turns «Link» off (`deleted`:
 * the backend refuses a deleted parent, and linking a deleted charge means nothing); then the page's reasons.
 */
export function bulkLinkSelection(rows: readonly PendingOp[], ops: readonly PendingOp[], get: StoreGet, opts: LinkOptions, typeOf: (op: PendingOp) => string = (op) => op.fields.type): BulkLinkSelection {
    const synthetic = new Map<string, number>();
    // TL-4: positive, far above any saved id — `linkSelection` reads a parent id only when > 0, so a negative id made a
    // charge under a NEW parent look free (its «Link» offered again, or another parent accepted).
    for (const op of [...ops, ...rows]) if (!synthetic.has(op.tempId)) synthetic.set(op.tempId, Number.MAX_SAFE_INTEGER - synthetic.size);
    const mirrorId = (op: PendingOp): number => (op.op === 'edit' ? op.txId : synthetic.get(op.tempId)!);
    const parentIdOf = (op: PendingOp): number | null => {
        if (op.parentUnlink) return null;
        const owner = ownerOf(op, ops);
        if (owner) return mirrorId(owner);
        if (op.parentLinkId !== undefined) return op.parentLinkId;
        return savedParentId(op, get);
    };
    // Rule 8 (`charges.py`, `row_is_paired`): a leg of a pair is neither a parent nor a charge. The pair is the Bulk's,
    // as the payload sends it: a hidden half names its visible one (`pairedWith`). A new pair counts; a saved pair split
    // here does not (the batch splits it before it links the charges).
    const pairIdOf = (op: PendingOp): number | null => {
        const partner = op.pairedWith !== undefined ? ops.find((d) => d.tempId === op.pairedWith) : ops.find((d) => d.pairedWith === op.tempId);
        if (!partner) return op.pairedWith !== undefined ? -1 : null;
        return mirrorId(partner);
    };
    const byMirror = new Map<TXReadItem, PendingOp>();
    const mirrors = rows.map((op): TXReadItem => {
        const saved = op.op === 'edit' ? get(op.txId) : undefined;
        const mirror: TXReadItem = {
            ...(saved ?? {}),
            id: mirrorId(op),
            broker_id: op.fields.broker_id,
            asset_id: op.fields.asset_id ?? null,
            type: typeOf(op),
            date: op.fields.date,
            related_transaction_id: pairIdOf(op),
            parent_transaction_id: parentIdOf(op),
        } as TXReadItem;
        byMirror.set(mirror, op);
        return mirror;
    });
    const result = linkSelection(mirrors, opts);
    if (result.kind === 'hidden') return result;
    const deleted = rows.find((op) => op.op === 'edit' && op.markedDelete);
    if (deleted) return {kind: 'disabled', reason: 'deleted', params: {op: deleted, type: typeOf(deleted)}};
    if (result.kind === 'disabled') {
        const op = rows[mirrors.findIndex((m) => m.id === result.params.id)] ?? rows[0];
        return {kind: 'disabled', reason: result.reason, params: {op, type: typeOf(op)}};
    }
    return {kind: 'ok', parent: byMirror.get(result.parent)!, charges: result.charges.map((c) => byMirror.get(c)!)};
}

/**
 * The confirmation of «Link» in the Bulk: each charge is owned by the parent (`chargeOf`), its earlier link choices
 * dropped (`parentUnlink`, `parentLinkId`, `byParentChoice`, and a «Clona» copy's `clonedFields`: linked by hand, it no
 * longer leaves with a parent); `followsParent` is kept as it is. A new array.
 */
export function linkInBulk(ops: readonly PendingOp[], parent: PendingOp, charges: readonly PendingOp[]): PendingOp[] {
    const ids = new Set(charges.map((c) => c.tempId));
    return ops.map((op) => (ids.has(op.tempId) && op !== parent ? {...without(op, 'parentUnlink', 'parentLinkId', 'byParentChoice', 'clonedFields'), chargeOf: parent.tempId} : op));
}

// ---------------------------------------------------------------------------
// TL-4 — «Scollega» on the Bulk's selection (P-2 = C)
// ---------------------------------------------------------------------------

/**
 * The ticked rows «Scollega» takes, in their order: the charges still linked under their parent (`isUnderParent`, no
 * `parentUnlink`), one marked «del» too. A parent is not a charge and brings none of its own; a charge already
 * «scollega», a free one, one under a leg of a pair (rule 8) is not taken.
 */
export function unlinkableCharges(rows: readonly PendingOp[], ops: readonly PendingOp[]): PendingOp[] {
    return rows.filter((row) => {
        const op = ops.find((o) => o.tempId === row.tempId) ?? row;
        return op.chargeOf !== undefined && !op.parentUnlink && isUnderParent(op, ops);
    });
}

/**
 * «Scollega» on the selection: each of `tempIds` that `unlinkableCharges` takes is unlinked as its form does
 * (`unlinkCharge`); a «del» one is no longer «del» and no longer the parent's choice (the step Del → Scollega of the
 * 16/11 diagram: restoring the parent later does not link it back). Every other operation keeps its reference.
 */
export function unlinkSelectedCharges(ops: readonly PendingOp[], tempIds: readonly string[], get: StoreGet): PendingOp[] {
    const ids = new Set(tempIds);
    const taken = new Set(
        unlinkableCharges(
            ops.filter((op) => ids.has(op.tempId)),
            ops,
        ).map((op) => op.tempId),
    );
    if (taken.size === 0) return [...ops];
    return ops.map((op) => {
        if (!taken.has(op.tempId)) return op;
        const live = op.op === 'edit' && op.markedDelete ? ({...without(op, 'byParentChoice'), markedDelete: false} as PendingOp) : without(op, 'byParentChoice');
        return unlinkCharge(live, ops, get);
    });
}

// ---------------------------------------------------------------------------
// TL-2 — the charges picker of a parent's form sees the Bulk's rows (FEE consultant, lot TL-2)
// ---------------------------------------------------------------------------

/** What the form tells the Bulk about the parent it shows: its current broker, asset and type. */
export interface BulkChargeProbe {
    broker_id: number;
    asset_id: number | null;
    type: string;
}

/**
 * The Bulk's operations the charges picker of a parent's form may offer (66 TL-2), by the selection's «Link» rule.
 * `parent` is the parent's operation, or `null` while its form creates it (a probe create stands in); the probe carries the
 * form's current broker, asset and type. Every charge (by `typeOf`) other than the parent, not a hidden half of a pair:
 *   - already owned by this parent (`chargeOf`): in its section, neither offered nor excluded;
 *   - owned here by another operation and not unlinked: linked — a new parent of the Bulk has no id the bare rule could
 *     read, so this is said here; a saved one is excluded;
 *   - otherwise `bulkLinkSelection([probe, charge])`: ok → offered; off or hidden → a saved one is excluded (the form drops
 *     it from the database's rows: «del», linked to a parent outside the Bulk).
 * Pure.
 */
export function bulkChargeCandidates(parent: PendingOp | null, probe: BulkChargeProbe, ops: readonly PendingOp[], get: StoreGet, opts: LinkOptions, typeOf: (op: PendingOp) => string = (op) => op.fields.type): {candidates: PendingOp[]; excluded: number[]} {
    const base: DraftFields = parent ? parent.fields : {broker_id: probe.broker_id, asset_id: probe.asset_id, type: probe.type as DraftFields['type'], date: '', quantity: '0', cash: null, tags: [], description: '', asset_event_id: null, cost_basis_override: null, cost_basis_mode: null};
    const probeParent: PendingOp = parent ? ({...parent, fields: {...base, broker_id: probe.broker_id, asset_id: probe.asset_id, type: probe.type as DraftFields['type']}} as PendingOp) : {op: 'create', tempId: '~tl2-probe-parent', createdSeq: Number.MAX_SAFE_INTEGER, fields: base, link_uuid: null};
    const withProbe = parent ? ops.map((op) => (op === parent ? probeParent : op)) : [...ops, probeParent];
    const typeOfProbe = (op: PendingOp): string => (op === probeParent ? probe.type : typeOf(op));
    const candidates: PendingOp[] = [];
    const excluded: number[] = [];
    for (const op of ops) {
        if (op === parent || op.pairedWith !== undefined || !isChargeType(typeOf(op))) continue;
        if (parent && op.chargeOf === parent.tempId) continue;
        const exclude = () => {
            if (op.op === 'edit') excluded.push(op.txId);
        };
        const owner = ownerOf(op, ops);
        if (owner && !op.parentUnlink) {
            exclude();
            continue;
        }
        const verdict = bulkLinkSelection([probeParent, op], withProbe, get, opts, typeOfProbe);
        if (verdict.kind === 'ok') candidates.push(op);
        else exclude();
    }
    return {candidates, excluded};
}

// ---------------------------------------------------------------------------
// 66 PARENT-PICK — the parent picker of a charge's form sees the Bulk's rows (twin of TL-2)
// ---------------------------------------------------------------------------

/**
 * The Bulk's operations the parent picker of a charge's form may offer (66 PARENT-PICK), by the selection's «Link» rule.
 * `charge` is the operation the form edits, or `null` while the form creates it; the probe carries the form's current
 * broker, asset and type. The probe charge is built from those values only and is free: a link the row holds here
 * (`chargeOf`, `parentLinkId`, `parentUnlink`) does not switch every parent off. A hidden half of a pair is never
 * offered, and a saved one is excluded. Every other operation:
 *   - with a parent role (by `typeOf`): `bulkLinkSelection([op, probe charge])` ok with `op` as the parent → offered;
 *     otherwise a saved one is excluded (the form drops it from the database's rows: «del», a leg of a pair, another
 *     broker or asset here), a new one is just not offered;
 *   - without one: a saved one is excluded (the database may still list it under a parent type the Bulk changed).
 * The row the form edits is never offered, and excluded when the database lists it as a parent. Pure.
 */
export function bulkParentCandidates(charge: PendingOp | null, probe: BulkChargeProbe, ops: readonly PendingOp[], get: StoreGet, opts: LinkOptions, typeOf: (op: PendingOp) => string = (op) => op.fields.type): {candidates: PendingOp[]; excluded: number[]} {
    const base: DraftFields = {broker_id: probe.broker_id, asset_id: probe.asset_id, type: probe.type as DraftFields['type'], date: '', quantity: '0', cash: null, tags: [], description: '', asset_event_id: null, cost_basis_override: null, cost_basis_mode: null};
    const probeCharge: PendingOp = {op: 'create', tempId: '~parent-pick-probe-charge', createdSeq: Number.MAX_SAFE_INTEGER, fields: base, link_uuid: null};
    const others = ops.filter((op) => op !== charge);
    const withProbe = [...others, probeCharge];
    const typeOfProbe = (op: PendingOp): string => (op === probeCharge ? probe.type : typeOf(op));
    const candidates: PendingOp[] = [];
    // The row the form edits is no parent of itself, though the database may still list it as one (a saved BUY the form
    // now shows as a FEE).
    const savedType = charge?.op === 'edit' ? get(charge.txId)?.type : undefined;
    const excluded: number[] = charge?.op === 'edit' && savedType !== undefined && opts.roleOf(savedType) === 'parent' ? [charge.txId] : [];
    for (const op of others) {
        const exclude = () => {
            if (op.op === 'edit') excluded.push(op.txId);
        };
        // A hidden half of a pair is no parent either (rule 8); a saved one paired only here is still free in the
        // database, which may list it.
        if (op.pairedWith !== undefined) {
            exclude();
            continue;
        }
        if (opts.roleOf(typeOf(op)) !== 'parent') {
            exclude();
            continue;
        }
        const verdict = bulkLinkSelection([op, probeCharge], withProbe, get, opts, typeOfProbe);
        if (verdict.kind === 'ok' && verdict.parent === op) candidates.push(op);
        else exclude();
    }
    return {candidates, excluded};
}
