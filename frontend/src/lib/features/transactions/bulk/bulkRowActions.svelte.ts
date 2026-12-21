/**
 * bulkRowActions.svelte.ts — the Bulk editor's actions on its rows (1.5, FS-E10a, moved out of `TransactionBulkModal`
 * unchanged): «Delete» and «Delete selected» through one plan, with the panel V1 for a parent with linked charges (66
 * F7-c2); «Remove from batch»; «Clone» (66 TL-3); «Reset» of a row and «Reset all» (66 C22); «Split pair» and «Undo split»
 * (DD-R2.1, J-67); the groups' open state (66 F7-c1).
 *
 * The state stays the editor's: `ctx` reads and writes it through getters and setters (`ops`, the open groups, the
 * queued splits and promotes, the charges' reads and their generation, the panel), and hands the editor's own helpers.
 */
import {tick} from 'svelte';
import {get} from 'svelte/store';
import {_ as t} from '$lib/i18n';
import {notify} from '$lib/stores/app/notify.svelte';
import {generateUUID} from '$lib/utils/core/uuid';
import {transactionTypeName} from '$lib/features/transactions/transactionTypeName';
import {getTypeRule, type TransactionTypeCode} from '$lib/features/transactions/transactionTypeStore';
import {magnitudeForRule} from '$lib/features/transactions/txPayloadHelpers';
import {txStoreGet} from '$lib/features/transactions/txStore.svelte';
import type {TXReadItem} from '../types';
import type {DraftFields, PendingOp} from './txBulkTypes';
import {opTxId} from './bulkRowModel';
import {SPLIT_TYPE_MAP, splitHalfType} from './splitTypes';
import {adoptCharges, applyDeleteChoice, cloneChargesUnder, isPairLeg, linkedChargesOf, planBulkDelete, remapChargeOf, unlinkCharge, withoutRows, type BulkDeletePlan, type ChargesUnread} from './bulkCharges';

/** A split of a saved pair waiting for the save. */
export type PendingSplit = {id_a: number; id_b: number; originalType: string};
/** A merge of two rows waiting for the save. */
export type PendingPromote = {id_a?: number; id_b?: number; link_uuid_a?: string; link_uuid_b?: string; resolved_fields?: Record<string, unknown>};

/** 66 F7-c2: the panel V1 open inside the Bulk — the plan it decides, and what it shows. */
export interface BulkDeletePanel {
    plan: BulkDeletePlan;
    parents: TXReadItem[];
    charges: TXReadItem[];
    parentRefs: string[];
    chargeRefs: string[];
    fromSelection: boolean;
}

/** What the row actions read and write of the editor. */
export interface BulkRowActionsContext {
    ops: PendingOp[];
    expandedParents: Set<string>;
    pendingSplits: PendingSplit[];
    pendingPromotes: PendingPromote[];
    chargesReadFailed: Set<number>;
    deletePanel: BulkDeletePanel | null;
    readonly open: boolean;
    readonly chargesInFlight: ReadonlySet<number>;
    /** Bumped on every open, reset and «Reset all» (the charges' load). */
    readonly chargesLoadGeneration: number;
    /** The read in flight of this saved parent's charges, if any. */
    chargesReadOf(txId: number): Promise<boolean> | undefined;
    editOpFromTx(txId: number, opts?: {markedDelete?: boolean; addedViaPicker?: boolean; loadedWithParent?: boolean}): PendingOp;
    nextCreatedSeq(): number;
    collapsePairedOps(opArr: PendingOp[]): PendingOp[];
    syncFollowers(rows: PendingOp[]): PendingOp[];
    getPartnerOp(mainTempId: string): PendingOp | undefined;
    deriveStatus(op: PendingOp): string;
    followedFields(op: PendingOp): DraftFields;
    parentChargesMissing(op: PendingOp): boolean;
    ensureParentCharges(tempId: string): Promise<boolean>;
    restartChargesLoad(): Set<number>;
    loadMissingCharges(rows: readonly PendingOp[], extraTxIds?: ReadonlySet<number>): void;
    notifyCloneChargesUnread(parentIds: readonly number[]): void;
    bulkRowRef(op: PendingOp): string;
    panelItem(op: PendingOp, parentTxId?: number): TXReadItem;
    /** The grid's selection emptied (a delete asked from it). */
    clearSelection(): void;
    /** The promote suggestions are computed again (B9). */
    invalidateSuggest(): void;
}

export function createBulkRowActions(ctx: BulkRowActionsContext) {
    const {editOpFromTx, nextCreatedSeq, collapsePairedOps, syncFollowers, getPartnerOp, deriveStatus, followedFields, parentChargesMissing, ensureParentCharges, restartChargesLoad, loadMissingCharges, notifyCloneChargesUnread, bulkRowRef, panelItem} = ctx;
    const tr = (key: string, options?: Record<string, unknown>): string => get(t)(key, options);

    function removeRow(tempId: string) {
        // A pair is one row on screen and two ops: its hidden half leaves the batch with it.
        const removed = new Set(ctx.ops.filter((d) => d.tempId === tempId || d.pairedWith === tempId).map((d) => d.tempId));
        // 66 F7-c1 (§14.2): the charges the Bulk read itself for this parent leave with it while nobody changed them.
        const takenAlong = new Set(ctx.ops.filter((d) => d.loadedWithParent && d.chargeOf !== undefined && removed.has(d.chargeOf) && deriveStatus(d) === 'original').map((d) => d.tempId));
        // 66 F7-b (§11.2): no `chargeOf` left dangling. The parent's new charges born in its form (`followsParent`, F7-d)
        // leave with it; every other charge stays, owned by nobody (an unlink typed on them stays theirs): `withoutRows`.
        ctx.ops = withoutRows(
            ctx.ops.filter((d) => !takenAlong.has(d.tempId)),
            removed,
        );
    }

    /** 66 F7-c1/F7-c2: whether the charges of this saved row are being read, or could not be read. */
    function chargesUnread(row: PendingOp): ChargesUnread {
        if (row.op !== 'edit') return null;
        if (ctx.chargesInFlight.has(row.txId)) return 'loading';
        if (ctx.chargesReadFailed.has(row.txId) && parentChargesMissing(row)) return 'failed';
        return null;
    }

    /** 66 F7-c1 (§14.2): why «del» on this saved parent is off — its charges are being read, or could not be — or
     *  `null` when it is not. */
    function chargesUnreadReason(row: PendingOp): string | null {
        const state = chargesUnread(row);
        if (state === 'loading') return tr('transactions.form.charges.loading');
        if (state === 'failed') return tr('transactions.chargesDelete.loadFailed');
        return null;
    }

    /**
     * 66 F7-c2 (§17, §18, §19): «Delete» (one row) and «Delete selected» go through one plan (`planBulkDelete`). A parent
     * going «del» with linked charges asks first, in the panel V1, once for every such parent; nothing is marked before
     * the choice. A parent whose charges are being read is waited for; a reset, «Reset all» or the Bulk closed meanwhile
     * cancels the wait. A parent whose read failed is skipped, with a warning; the other rows proceed.
     */
    /** 66 F7-d (§20.3, §21.1): the rows of the delete requests waiting for a read, by `tempId`. A new request leaves them
     *  out and proceeds with the others; each request releases its own rows when it ends, a cut wait included. */
    const deleteHeld = new Set<string>();

    async function requestDelete(tempIds: readonly string[], fromSelection: boolean) {
        const mine = [...new Set(tempIds)].filter((id) => !deleteHeld.has(id));
        // Every row already waits in another request: that one decides, this one changes nothing.
        if (mine.length === 0) return;
        for (const id of mine) deleteHeld.add(id);
        try {
            await planAndAskDelete(mine, fromSelection);
        } finally {
            for (const id of mine) deleteHeld.delete(id);
        }
    }

    async function planAndAskDelete(tempIds: readonly string[], fromSelection: boolean) {
        const generation = ctx.chargesLoadGeneration;
        let plan = planBulkDelete(ctx.ops, tempIds, chargesUnread);
        while (plan.waiting.length > 0) {
            const reads = plan.waiting.map((id) => ctx.ops.find((d) => d.tempId === id)).map((d) => (d?.op === 'edit' ? ctx.chargesReadOf(d.txId) : undefined));
            await Promise.all(reads.map((read) => read ?? Promise.resolve(false)));
            await tick();
            if (generation !== ctx.chargesLoadGeneration || !ctx.open) return;
            // The rows taken at the click, resolved again (§19.7): a row gone meanwhile is simply not there.
            const next = planBulkDelete(ctx.ops, tempIds, chargesUnread);
            if (next.waiting.length > 0 && reads.every((read) => read === undefined)) return;
            plan = next;
        }
        if (plan.skipped.length > 0) {
            notify({
                name: 'tx.bulk.delete.skipped-unread',
                detail: {rowIds: plan.skipped},
                toast: {variant: 'warning', message: tr('transactions.bulk.deleteSkippedUnread', {values: {n: plan.skipped.length}})},
            });
        }
        if (plan.needsChoice.length === 0) {
            applyDelete(plan, 'keep', fromSelection);
            return;
        }
        const parents = plan.needsChoice.map((id) => ctx.ops.find((d) => d.tempId === id)).filter((d): d is PendingOp => d?.op === 'edit');
        const own = new Set([...plan.toggles.map((t) => t.tempId), ...plan.removals]);
        const charges = parents.flatMap((p) =>
            linkedChargesOf(p, ctx.ops)
                .filter((c) => !own.has(c.tempId))
                .map((c) => ({op: c, parentTxId: p.op === 'edit' ? p.txId : undefined})),
        );
        ctx.deletePanel = {
            plan,
            parents: parents.map((p) => panelItem(p)),
            charges: charges.map(({op, parentTxId}) => panelItem(op, parentTxId)),
            parentRefs: parents.map((p) => bulkRowRef(p)),
            chargeRefs: charges.map(({op}) => bulkRowRef(op)),
            fromSelection,
        };
    }

    /** The plan and the choice onto the rows: the groups of the parents gone «del» open, and a selection that asked is
     *  emptied (§19.5). */
    function applyDelete(plan: BulkDeletePlan, choice: 'keep' | 'all', fromSelection: boolean) {
        const deleted = [...plan.needsChoice, ...plan.toggles.filter((t) => t.deleted).map((t) => t.tempId)];
        ctx.ops = applyDeleteChoice(ctx.ops, plan, choice, txStoreGet);
        // 66 C21 (§5.2): a charge back from «del» stays «unlink» when its parent cannot hold it (a leg of a pair, «del»).
        keepUnlinkedFromUnfitParents(new Set(plan.toggles.filter((t) => !t.deleted).map((t) => t.tempId)));
        // 66 F7-c1 (§14.7): a parent marked «del» opens its group, so its charges' state is on screen.
        const opened = deleted.filter((id) => !ctx.expandedParents.has(id) && ctx.ops.some((d) => d.chargeOf === id));
        if (opened.length > 0) ctx.expandedParents = new Set([...ctx.expandedParents, ...opened]);
        if (fromSelection) {
            ctx.clearSelection();
        }
    }

    function chooseDelete(choice: 'keep' | 'all') {
        const panel = ctx.deletePanel;
        ctx.deletePanel = null;
        if (panel) applyDelete(panel.plan, choice, panel.fromSelection);
    }

    /** «Cancel» or Esc on the panel: nothing changes, the selection is kept (§18.5). */
    function cancelDelete() {
        ctx.deletePanel = null;
    }

    /** «Delete» on one row, through the same plan as «Delete selected». */
    function markDelete(tempId: string) {
        const target = ctx.ops.find((d) => d.tempId === tempId);
        if (!target || target.op !== 'edit') return; // can't mark-delete a create — just remove it
        // 66 F7-c1 (§14.2): «del» on a parent waits for its charges to be read (the menu says why).
        if (!target.markedDelete && chargesUnreadReason(target) !== null) return;
        void requestDelete([tempId], false);
    }

    /**
     * Mark a saved row for deletion, or restore it, without asking: a restore (a row reset, «Restore and edit»), or a
     * deletion whose choice is known. 66 F7-c2: a parent «del» no longer unlinks its charges by itself; restoring it
     * takes back only what a delete choice set on them (`byParentChoice`); a charge restored under a parent still «del»
     * is unlinked (`applyDeleteChoice`).
     */
    function setRowDeleted(tempId: string, deleted: boolean, choice: 'keep' | 'all' = 'keep') {
        const target = ctx.ops.find((d) => d.tempId === tempId);
        if (!target || target.op !== 'edit' || target.markedDelete === deleted) return;
        applyDelete(
            planBulkDelete(ctx.ops, [tempId], () => null),
            choice,
            false,
        );
    }

    /**
     * Clone a row as a new row. 66 TL-3: a parent brings a copy of each charge still linked under it (neither «del» nor
     * «scollega»), owned by its copy, whose group opens; a saved parent whose charges are not all read yet is read first,
     * and copied alone if that read fails (a toast says so). A charge cloned alone gives a free copy (66 TL-10). Every copy
     * keeps its original's date.
     */
    async function cloneRow(tempId: string) {
        let src = ctx.ops.find((d) => d.tempId === tempId);
        if (!src) return;
        if (src.op === 'edit' && parentChargesMissing(src)) {
            const read = await ensureParentCharges(tempId);
            src = ctx.ops.find((d) => d.tempId === tempId);
            if (!src) return;
            if (!read) notifyCloneChargesUnread([(src as PendingOp & {txId: number}).txId]);
        }
        const copyOf = (row: PendingOp): PendingOp => ({op: 'create', tempId: generateUUID(), createdSeq: nextCreatedSeq(), fields: structuredClone($state.snapshot(followedFields(row))) as DraftFields, link_uuid: null});
        // T3: the source row's date is preserved (correction workflow) — not reset to today.
        const clone: PendingOp = {...copyOf(src), link_uuid: getTypeRule(src.fields.type as TransactionTypeCode)?.requiresPair ? generateUUID() : null};
        const added: PendingOp[] = [clone];
        // Clone hidden partner if exists
        const srcPartner = getPartnerOp(tempId);
        if (srcPartner) {
            added.push({...copyOf(srcPartner), link_uuid: clone.link_uuid, pairedWith: clone.tempId});
        }
        if (src.fields.type !== 'FEE' && src.fields.type !== 'TAX' && !srcPartner) {
            const charges = cloneChargesUnder(src, clone.tempId, ctx.ops, copyOf);
            added.push(...charges);
            if (charges.length > 0) openGroup(clone.tempId);
        }
        ctx.ops = [...ctx.ops, ...added];
    }

    /** 66 C22 (§5.1): reset rows back to what is saved. A merge still waiting for the save (`pendingPromotes`) that
     *  touches one of them is undone first, both halves, so «Save all» never sends a merge the grid no longer shows, and
     *  the order of the rows does not change the outcome (a charge reset before its parent's merge is undone would
     *  otherwise stay «unlink»). 66 C22b: a split still waiting for the save (`pendingSplits`) that touches one of them is
     *  undone the same way, both halves reset, so the grid's joined pair is never split by the save. */
    function resetRows(tempIds: readonly string[]) {
        const rows = [...new Set(tempIds)];
        const undone: string[] = [];
        const rowTxIds = new Set(rows.map((tempId) => ctx.ops.find((d) => d.tempId === tempId)).flatMap((d) => (d?.op === 'edit' ? [d.txId] : [])));
        const splitsUndone = ctx.pendingSplits.filter((s) => rowTxIds.has(s.id_a) || rowTxIds.has(s.id_b));
        if (splitsUndone.length > 0) {
            ctx.pendingSplits = ctx.pendingSplits.filter((s) => !splitsUndone.includes(s));
            const halves = new Set(splitsUndone.flatMap((s) => [s.id_a, s.id_b]));
            for (const d of ctx.ops) if (d.op === 'edit' && halves.has(d.txId)) undone.push(d.tempId);
            ctx.invalidateSuggest(); // B9: invalidate suggest
        }
        for (const tempId of rows) {
            const row = ctx.ops.find((d) => d.tempId === tempId);
            // The partner is taken before the undo: afterwards neither half names the other.
            const partner = row ? (row.pairedWith !== undefined ? ctx.ops.find((d) => d.tempId === row.pairedWith) : getPartnerOp(row.tempId)) : undefined;
            if (row && partner && undoPendingPromote(row, partner)) undone.push(partner.tempId);
        }
        for (const tempId of new Set([...rows, ...undone])) resetOne(tempId);
    }

    function resetRow(tempId: string) {
        resetRows([tempId]);
    }

    /** Reset one row (and the hidden half of its saved pair) to what is saved. */
    function resetOne(tempId: string) {
        // A saved pair is one row on screen: its hidden half is reset with it, in place, or an edit made through the
        // pair's form would stay on it. A W4b placeholder has nothing to reset: its half is not in the store.
        const partnerTempId = getPartnerOp(tempId)?.tempId;
        // 66 F7-b: a parent reset from «del» is restored, so its charges come back from «del» and «scollega» as with
        // «Restore»; an edited parent keeps what its charges hold.
        const wasDeleted = ctx.ops.some((d) => d.tempId === tempId && d.op === 'edit' && d.markedDelete);
        if (wasDeleted) setRowDeleted(tempId, false);
        const renamed = new Map<string, string>();
        let next = ctx.ops.map((d) => {
            if ((d.tempId !== tempId && d.tempId !== partnerTempId) || d.op !== 'edit' || d.inaccessible) return d;
            const reset = editOpFromTx(d.txId, {addedViaPicker: d.addedViaPicker, loadedWithParent: d.loadedWithParent});
            renamed.set(d.tempId, reset.tempId);
            return reset;
        });
        // 66 F7-b (§11.2): the charges follow their parent's new tempId.
        for (const [from, to] of renamed) next = remapChargeOf(next, from, to);
        remapExpanded(renamed);
        // Re-collapse pairs from txStore, then the charges
        ctx.ops = syncFollowers(adoptCharges(collapsePairedOps(next), txStoreGet));
        const entered = new Set(renamed.values());
        keepUnlinkedFromUnfitParents(entered);
        // 66 F7-c1 (§14.2): the row enters again: its charges are read if they are not all held (a new generation). The
        // reads in flight are asked again; a parent whose read failed and that was not reset keeps «del» off.
        const failedBefore = ctx.chargesReadFailed;
        const waiting = restartChargesLoad();
        const resetTxIds = new Set(ctx.ops.filter((d) => entered.has(d.tempId)).map((d) => opTxId(d)));
        ctx.chargesReadFailed = new Set([...failedBefore].filter((id) => !resetTxIds.has(id)));
        loadMissingCharges(
            ctx.ops.filter((d) => entered.has(d.tempId)),
            waiting,
        );
    }

    /** 66 C21 (§5.2): a reset or restored charge whose parent cannot hold it — «del», or a leg of a pair, saved or pending — stays
     *  «unlink»; the reset brings back its other values only. A pair is named in a toast (the «Link» reason `paired`).
     *  66 C22b: so does a charge of a reset row that the reset made a leg again — a half of a split undone by the reset,
     *  whose charge was linked while the split was queued. 66 C22c: the link is undone by `unlinkCharge` — a saved link is
     *  cut («unlink»), a link made only here is dropped (the charge back as before it). «Undo split» calls it on the two
     *  halves too, with its own event name. */
    function keepUnlinkedFromUnfitParents(resetTempIds: ReadonlySet<string>, eventName = 'tx.bulk.reset.charge.kept-unlinked') {
        const ownerOfReset = (d: PendingOp): PendingOp | undefined => (d.chargeOf !== undefined && !d.parentUnlink && (resetTempIds.has(d.tempId) || resetTempIds.has(d.chargeOf)) ? ctx.ops.find((o) => o.tempId === d.chargeOf && o !== d) : undefined);
        const unfit = (owner: PendingOp | undefined): boolean => !!owner && (isPairLeg(owner, ctx.ops) || (owner.op === 'edit' && owner.markedDelete === true));
        const parent = ctx.ops.map(ownerOfReset).find((owner): owner is PendingOp => !!owner && isPairLeg(owner, ctx.ops));
        const before = ctx.ops;
        ctx.ops = ctx.ops.map((d) => (unfit(ownerOfReset(d)) ? unlinkCharge(d, before, txStoreGet) : d));
        if (parent) {
            notify({
                name: eventName,
                detail: {parentTempId: parent.tempId},
                toast: {variant: 'warning', message: tr('transactions.chargesLink.reason.paired', {values: {type: transactionTypeName(get(t), parent.fields.type), ref: bulkRowRef(parent)}})},
            });
        }
    }

    /** 66 F7-c1: open the group of this parent (never closed by itself). */
    function openGroup(parentTempId: string) {
        if (!ctx.expandedParents.has(parentTempId)) ctx.expandedParents = new Set([...ctx.expandedParents, parentTempId]);
    }

    /** 66 F7-c1: the chip opens and closes the group of this parent. */
    function toggleGroup(parentTempId: string) {
        const next = new Set(ctx.expandedParents);
        if (!next.delete(parentTempId)) next.add(parentTempId);
        ctx.expandedParents = next;
    }

    /** 66 F7-c1: a reset regenerated these parents' `tempId`s: their groups stay as they were. */
    function remapExpanded(renamed: ReadonlyMap<string, string>) {
        if (![...renamed.keys()].some((from) => ctx.expandedParents.has(from))) return;
        ctx.expandedParents = new Set([...ctx.expandedParents].map((id) => renamed.get(id) ?? id));
    }

    function resetAll() {
        // 66 C22 (§1.5): every merge still waiting for the save is undone first, before the reset renames the rows: a
        // reset brings back what is saved, and a queued merge is not (it stayed queued, unseen, and «Save all» sent it).
        for (const hidden of ctx.ops.filter((d) => d.pairedWith !== undefined)) {
            const visible = ctx.ops.find((d) => d.tempId === hidden.pairedWith);
            if (visible) undoPendingPromote(visible, hidden);
        }
        // BUG-C2: also undo pending splits
        // Remove partner rows added by split, then reset remaining edit rows
        ctx.ops = ctx.ops.filter((d) => !(d as any).addedBySplit);
        // K-3: a W4b placeholder has nothing to reset, its half is not in the store (as in `resetRow`).
        const renamed = new Map<string, string>();
        let next = ctx.ops.map((d) => {
            if (d.op !== 'edit' || d.inaccessible) return d;
            const reset = editOpFromTx(d.txId, {addedViaPicker: d.addedViaPicker, loadedWithParent: d.loadedWithParent});
            renamed.set(d.tempId, reset.tempId);
            return reset;
        });
        // 66 F7-b (§11.2): the charges follow their parent's new tempId (the saved ones are adopted again below).
        for (const [from, to] of renamed) next = remapChargeOf(next, from, to);
        remapExpanded(renamed);
        // Re-collapse pairs, then the charges
        ctx.ops = syncFollowers(adoptCharges(collapsePairedOps(next), txStoreGet));
        ctx.pendingSplits = [];
        ctx.pendingPromotes = [];
        // 66 F7-c1 (§15.8): «Reset all» reads again the charges of every saved parent that lacks some.
        restartChargesLoad();
        loadMissingCharges(ctx.ops);
    }

    /** Split a paired row in the BulkModal.
     *  Saved paired → backend split + 2 editable preview rows (DD-R2.1).
     *  New paired (link_uuid shared or pairedWith) → local transformation only. */
    /** «Split pair» on a merge still waiting for the save (`pendingPromotes`: two saved rows, or a saved and a new one):
     *  undo it, whichever row the pair shows (J-67). Each row gets its own type back — a saved row's from the store, a
     *  new row's `promoteFromType` — with its amount in the editor's convention (a withdrawal as its magnitude, as
     *  `fieldsFromTx` reads it); the new row loses the promote's link; both rows are visible; the merge leaves the
     *  queue, so the save sends neither it nor a split. False for any other pair: one saved as such (Case A), two new
     *  rows merged locally (Case B/C). */
    function undoPendingPromote(a: PendingOp, b: PendingOp): boolean {
        const saved = [a, b].filter((op) => op.op === 'edit').map((op) => (op as any).txId as number);
        const created = [a, b].find((op) => op.op === 'create');
        const index = ctx.pendingPromotes.findIndex((promote) =>
            saved.length === 2 ? (promote.id_a === saved[0] && promote.id_b === saved[1]) || (promote.id_a === saved[1] && promote.id_b === saved[0]) : saved.length === 1 && !!created?.link_uuid && promote.id_a === saved[0] && promote.link_uuid_b === created.link_uuid,
        );
        if (index < 0) return false;
        ctx.pendingPromotes = ctx.pendingPromotes.filter((_, at) => at !== index);
        for (const op of [a, b]) {
            const sourceType = op.op === 'edit' ? txStoreGet((op as any).txId)?.type : op.promoteFromType;
            if (sourceType) {
                const rule = getTypeRule(sourceType);
                op.fields.type = sourceType as TransactionTypeCode;
                op.fields.quantity = magnitudeForRule(op.fields.quantity, rule.quantityRule);
                if (op.fields.cash) op.fields.cash = {code: op.fields.cash.code, amount: magnitudeForRule(op.fields.cash.amount, rule.cashSign)};
            }
            op.promoteFromType = null;
            if (op.op === 'create') op.link_uuid = null;
            op.pairedWith = undefined;
        }
        ctx.ops = [...ctx.ops];
        ctx.invalidateSuggest(); // B9: invalidate suggest
        return true;
    }

    function handleSplitRow(row: PendingOp) {
        const partnerOp = getPartnerOp(row.tempId);
        if (partnerOp && undoPendingPromote(row, partnerOp)) return;

        // Splitting undoes the pairing, so any pre-promote type kept for the wire is
        // now stale — left behind it would silently override the standalone type each
        // branch below assigns, and the row would be committed as what it used to be.
        row.promoteFromType = null;
        if (partnerOp) partnerOp.promoteFromType = null;

        if (row.op === 'edit' && partnerOp && partnerOp.op === 'edit') {
            // Case A: Saved paired → backend split + preview editable (DD-R2.1)
            const txId = row.txId;
            const partnerId = partnerOp.txId;
            ctx.pendingSplits = [...ctx.pendingSplits, {id_a: txId, id_b: partnerId, originalType: row.fields.type}];

            // Un-pair: partner becomes visible and independent
            partnerOp.pairedWith = undefined;
            (partnerOp as any).addedBySplit = true;

            // BUG-C1: Insert partner adjacent to main row (not at end)
            const mainIdx = ctx.ops.findIndex((o) => o.tempId === row.tempId);
            const partnerIdx = ctx.ops.findIndex((o) => o.tempId === partnerOp.tempId);
            if (partnerIdx !== mainIdx + 1) {
                // Move partner right after main
                const newOps = ctx.ops.filter((o) => o.tempId !== partnerOp.tempId);
                const insertAt = newOps.findIndex((o) => o.tempId === row.tempId) + 1;
                newOps.splice(insertAt, 0, partnerOp);
                ctx.ops = newOps;
            } else {
                ctx.ops = [...ctx.ops]; // trigger reactivity
            }
            ctx.invalidateSuggest(); // B9: invalidate suggest
        } else if (row.op === 'create' && partnerOp) {
            // Case B/C: New paired (partner is a hidden create op) → local split
            const splitTypes = SPLIT_TYPE_MAP[row.fields.type];
            const rowType = splitHalfType(row.fields.type, row.fields);
            if (!splitTypes || !rowType) return;
            const [fromType, toType] = splitTypes;
            const isFrom = rowType === fromType;

            // Main row → standalone type
            row.fields.type = rowType as TransactionTypeCode;
            row.link_uuid = null;

            // Partner → standalone type, becomes visible
            partnerOp.fields.type = (isFrom ? toType : fromType) as TransactionTypeCode;
            partnerOp.pairedWith = undefined;
            if (partnerOp.op === 'create') partnerOp.link_uuid = null;

            ctx.ops = [...ctx.ops]; // trigger reactivity
        } else if (row.op === 'create' && row.link_uuid) {
            // Case B legacy: link_uuid shared between two visible create ops
            const partner = ctx.ops.find((o) => o !== row && o.op === 'create' && o.link_uuid === row.link_uuid);
            if (partner) {
                partner.promoteFromType = null;
                const splitTypes = SPLIT_TYPE_MAP[row.fields.type];
                const rowType = splitHalfType(row.fields.type, row.fields);
                if (!splitTypes || !rowType) return;
                const [fromType, toType] = splitTypes;
                const isFrom = rowType === fromType;
                row.fields.type = rowType as TransactionTypeCode;
                partner.fields.type = (isFrom ? toType : fromType) as TransactionTypeCode;
                row.link_uuid = null;
                partner.link_uuid = null;
                ctx.ops = [...ctx.ops];
            }
        }
    }

    /** «Undo split» on a half of a saved pair whose split waits for the save: the split leaves the queue and the partner
     *  hides again behind this row. */
    function undoSplit(row: PendingOp) {
        const txId = (row as any).txId as number;
        const splitEntry = ctx.pendingSplits.find((s) => s.id_a === txId || s.id_b === txId);
        if (!splitEntry) return;
        const partnerId = splitEntry.id_a === txId ? splitEntry.id_b : splitEntry.id_a;
        // Remove from pendingSplits
        ctx.pendingSplits = ctx.pendingSplits.filter((s) => s !== splitEntry);
        // Find partner op (was made visible during split) → re-hide it
        const partnerOp = ctx.ops.find((o) => o.op === 'edit' && (o as any).txId === partnerId);
        if (partnerOp) {
            partnerOp.pairedWith = row.tempId;
            (partnerOp as any).addedBySplit = undefined;
        }
        ctx.ops = [...ctx.ops]; // reactivity
        // 66 C22c: a charge linked to a half while the split was queued would now hang under a leg (rule 8): its
        // link is undone as by a reset, with the same `paired` toast.
        keepUnlinkedFromUnfitParents(new Set([row.tempId, ...(partnerOp ? [partnerOp.tempId] : [])]), 'tx.bulk.undo-split.charge.kept-unlinked');
        ctx.invalidateSuggest(); // B9: invalidate suggest
    }

    return {
        removeRow,
        chargesUnread,
        chargesUnreadReason,
        requestDelete,
        chooseDelete,
        cancelDelete,
        markDelete,
        setRowDeleted,
        cloneRow,
        resetRows,
        resetRow,
        keepUnlinkedFromUnfitParents,
        openGroup,
        toggleGroup,
        remapExpanded,
        resetAll,
        undoPendingPromote,
        handleSplitRow,
        undoSplit,
    };
}
