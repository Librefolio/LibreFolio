/**
 * bulkFormBridge.svelte.ts — the Bulk editor and the Form it opens on a row (1.5, FS-E10b, moved out of
 * `TransactionBulkModal` unchanged): the Form opened on a new row or on a row of the grid (its charges read first, 66
 * F7-b), «Open» from the Form to another row (66 F7-d, TL-11), what the Form hands back on «Apply» written onto the rows
 * (a pair, the linked charges, the links of a change of type, 66 TL-15/TL-16), the rows the Form will remove shown going
 * (66 FIX-1), and the «Link» panel of the selection (66 F7-d, U3).
 *
 * The state stays the editor's, which draws it and binds it to the Form: `ctx` reads and writes it. The row the last
 * «Apply» wrote and the highlight a «restore and edit» carries are this module's.
 */
import {get} from 'svelte/store';
import {_ as t} from '$lib/i18n';
import {zodiosApi} from '$lib/api';
import {notify} from '$lib/stores/app/notify.svelte';
import {txStoreAddExtras, txStoreGet} from '$lib/features/transactions/txStore.svelte';
import {getTypeRule, type TransactionTypeCode} from '$lib/features/transactions/transactionTypeStore';
import {transactionTypeName} from '$lib/features/transactions/transactionTypeName';
import {generateUUID} from '$lib/utils/core/uuid';
import {resolveFormItemsFromOps, type FormModalItems} from '../resolveFormItems';
import {bulkRowOf, type ChargeDraft, type HandedNewParent} from '../form/txCharges';
import type {TXReadItem} from '../types';
import type {DraftFields, PendingOp} from './txBulkTypes';
import {applyFormPayload, opTxId} from './bulkRowModel';
import {remainingTodos} from './bulkTodos';
import {adoptCharges, applyChargeDrafts, chargeDraftsFor, isPairLeg, isUnderParent, linkedChargesOf, linkInBulk, syncNewGroup, unlinkCharge, unlinkSelectedCharges, type BulkLinkSelection} from './bulkCharges';

/** The panel of «Link» while it is open: the parent and the charges by `tempId`, and what it shows. */
export type BulkLinkPanel = {parentId: string; chargeIds: string[]; parent: TXReadItem; charges: TXReadItem[]; parentRef: string; chargeRefs: string[]; linked: TXReadItem[]; linkedRefs: string[]};

/** What the bridge reads and writes of the editor. */
export interface BulkFormBridgeContext {
    ops: PendingOp[];
    expandedParents: Set<string>;
    formOpen: boolean;
    formMode: 'create' | 'edit';
    formItems: FormModalItems | null;
    formEditingTempId: string | null;
    formKey: number;
    formChargeEdits: boolean;
    formHighlightTxId: number | null;
    formHighlightKey: string | null;
    formDeletePreview: ReadonlySet<string>;
    chargesReadRequest: number;
    confirmEditDeleteOpen: boolean;
    confirmEditDeleteRow: PendingOp | null;
    linkPanel: BulkLinkPanel | null;
    readonly open: boolean;
    readonly bulkLinkState: BulkLinkSelection;
    readonly visualRowLabels: ReadonlyMap<string, string>;
    readonly chargesUnder: ReadonlyMap<string, PendingOp[]>;
    readonly scheduler: {trigger(reason: 'change' | 'manual'): void};
    createOpEmpty(): PendingOp;
    syncFollowers(rows: PendingOp[]): PendingOp[];
    deriveStatus(op: PendingOp): 'new' | 'edited' | 'original' | 'delete';
    getPartnerOp(mainTempId: string): PendingOp | undefined;
    followedFields(op: PendingOp): DraftFields;
    bulkRowRef(op: PendingOp): string;
    panelItem(op: PendingOp, parentTxId?: number): TXReadItem;
    removeRow(tempId: string): void;
    openGroup(parentTempId: string): void;
    setRowDeleted(tempId: string, deleted: boolean): void;
    findSavedRow(txId: number): PendingOp | undefined;
    joinBaseline(rows: readonly PendingOp[]): void;
    addSavedRows(txIds: readonly number[]): PendingOp[];
    editOpFromTx(txId: number, opts?: {markedDelete?: boolean; addedViaPicker?: boolean; loadedWithParent?: boolean}): PendingOp;
    nextCreatedSeq(): number;
    opToTxLikeForForm(op: PendingOp): TXReadItem;
    ensureParentCharges(tempId: string): Promise<boolean>;
    handedGroupOf(owner: PendingOp, except: PendingOp | null): HandedNewParent;
    parentChargesMissing(row: PendingOp): boolean;
    clearSelection(): void;
    invalidateSuggest(): void;
}

export function createBulkFormBridge(ctx: BulkFormBridgeContext) {
    const {createOpEmpty, syncFollowers, deriveStatus, getPartnerOp, followedFields, bulkRowRef, panelItem, removeRow, openGroup, setRowDeleted, findSavedRow, joinBaseline, addSavedRows, editOpFromTx, nextCreatedSeq, opToTxLikeForForm, ensureParentCharges, handedGroupOf, parentChargesMissing} = ctx;
    const tr = (key: string, options?: Record<string, unknown>): string => get(t)(key, options);

    /** Apply the form-collected payload to a brand-new draft row; returns its tempId. */
    function addRowFromForm(payload: Record<string, unknown>): string {
        const next = createOpEmpty();
        applyFormPayload(next.fields, payload);
        if (typeof payload.link_uuid === 'string' && next.op === 'create') (next as any).link_uuid = payload.link_uuid;
        // Persist WAC currency hint
        if (typeof payload._wac_currency_hint === 'string') next.wacCurrencyHint = payload._wac_currency_hint;
        ctx.ops = [...ctx.ops, next];
        return next.tempId;
    }

    /** Apply the form-collected payload to an existing draft (deep-edit). */
    function patchRowFromForm(tempId: string, payload: Record<string, unknown>) {
        ctx.ops = ctx.ops.map((d) => {
            if (d.tempId !== tempId) return d;
            const merged = {...d, fields: {...d.fields}};
            applyFormPayload(merged.fields, payload);
            // Persist WAC currency hint from FormModal
            if (typeof payload._wac_currency_hint === 'string') {
                merged.wacCurrencyHint = payload._wac_currency_hint;
            } else if (payload._wac_currency_hint === null) {
                // Null and absent both mean «the backend decides»; absent, as a row starts, so the close guard's key
                // (`serializeOps`, which keeps a null key and drops an absent one) reads no change (W-B65).
                delete merged.wacCurrencyHint;
            }
            // Auto-clear todos whose field has now been filled
            if (merged.todos?.length) {
                merged.todos = remainingTodos(merged.todos, merged.fields);
                if (merged.todos.length === 0) delete merged.todos;
            }
            return merged;
        });
        ctx.ops = syncFollowers(ctx.ops);
    }

    function openAddRowForm() {
        ++ctx.chargesReadRequest;
        ctx.formChargeEdits = true;
        ctx.formHighlightTxId = null;
        ctx.formHighlightKey = null;
        ctx.formMode = 'create';
        ctx.formItems = null;
        ctx.formEditingTempId = null;
        ctx.formKey++;
        ctx.formDeletePreview = new Set();
        lastAppliedTempId = null;
        ctx.formOpen = true;
    }

    /** The highlight the «restore and edit» question carries to the Form it opens (66 F7-d, «Open»). */
    let confirmEditDeleteHighlight: {txId: number | null; key: string | null} = {txId: null, key: null};

    /** B23 Step 4: intercept edit on deleted row — show confirm before restoring. `highlightTxId`: the row the Form
     *  highlights (66 F7-d, the row «Open» came from); `highlightKey` when that row is new (66 TL-11). */
    function handleEditRowClick(row: PendingOp, highlightTxId: number | null = null, highlightKey: string | null = null) {
        // W4b: block edit if partner is inaccessible
        if (getPartnerOp(row.tempId)?.inaccessible) return;
        if (deriveStatus(row) === 'delete') {
            ctx.confirmEditDeleteRow = row;
            confirmEditDeleteHighlight = {txId: highlightTxId, key: highlightKey};
            ctx.confirmEditDeleteOpen = true;
            return;
        }
        openEditRowForm(row, highlightTxId, highlightKey);
    }

    /** B23 Step 4: user confirmed restore-and-edit on a deleted row. */
    function confirmRestoreAndEdit() {
        if (!ctx.confirmEditDeleteRow) return;
        const target = ctx.ops.find((d) => d.tempId === ctx.confirmEditDeleteRow!.tempId);
        if (target) setRowDeleted(target.tempId, false);
        const row = ctx.confirmEditDeleteRow;
        const highlight = confirmEditDeleteHighlight;
        ctx.confirmEditDeleteOpen = false;
        ctx.confirmEditDeleteRow = null;
        confirmEditDeleteHighlight = {txId: null, key: null};
        openEditRowForm(row, highlight.txId, highlight.key);
    }

    /**
     * 66 F7-d (§20.4, §21.4, §22.4): «Open» in the Form, on a parent or a charge with an id. The Form moves to that row
     * by the double-click's entry (`handleEditRowClick`: a row «del» asks «restore and edit»), highlighting the row the
     * user came from.
     *   - present: the row with that `txId` (a hidden partner: the visible row of its pair); under a closed group, the
     *     group opens, so the row is on screen when the Form closes;
     *   - absent: read from the store, else from the server (then added to the store), and added as the picker adds
     *     (`addSavedRows`). It is navigation, not a change: it joins the close guard's baseline;
     *   - a failed read: an error toast; a late answer (the Bulk closed, the Form closed or moved): nothing.
     */
    async function handleFormOpenTransaction(id: number) {
        // 66 FIX-1: after «Apply and go» the Form has just applied its row and closed: that row is the one it came from, and
        // a Form opened meanwhile makes the answer late.
        const applied = !ctx.formOpen;
        const fromTempId = applied ? lastAppliedTempId : ctx.formEditingTempId;
        const fromOp = fromTempId !== null ? ctx.ops.find((d) => d.tempId === fromTempId) : undefined;
        const fromTxId = fromOp ? (opTxId(fromOp) ?? null) : null;
        const request = ctx.chargesReadRequest;
        const stale = () => !ctx.open || request !== ctx.chargesReadRequest || (applied ? ctx.formOpen : !ctx.formOpen || ctx.formEditingTempId !== fromTempId);
        if (!findSavedRow(id)) {
            let row: TXReadItem | null = txStoreGet(id) ?? null;
            if (!row) {
                try {
                    const answer = (await zodiosApi.query_transactions_api_v1_transactions_get({queries: {ids: [id]}} as never)) as unknown;
                    row = Array.isArray(answer) ? ((answer as TXReadItem[]).find((r) => r.id === id) ?? null) : null;
                } catch {
                    row = null;
                }
                if (stale()) return;
                if (!row) {
                    notify({name: 'tx.form.open.failed', detail: {id}, toast: {variant: 'error', message: tr('transactions.form.openFailed')}});
                    return;
                }
                txStoreAddExtras([row]);
            }
            if (stale()) return;
            joinBaseline(addSavedRows([id]));
        }
        const target = findSavedRow(id);
        if (!target) return;
        if (target.chargeOf !== undefined && isUnderParent(target, ctx.ops)) openGroup(target.chargeOf);
        handleEditRowClick(target, fromTxId, fromOp && fromTxId === null ? `op-${fromOp.tempId}` : null);
    }

    /** 66 FIX-1: the row the Form's last «Apply» wrote, the row «Apply and go» comes from. */
    let lastAppliedTempId: string | null = null;

    /** 66 TL-11: «Open» in the Form on a new row of the Bulk, by its `tempId`: the same entry as `handleFormOpenTransaction`,
     *  the group of a charge opened, the row the user came from highlighted (by its id, or its key when it is new too). */
    function handleFormOpenRow(tempId: string) {
        const fromTempId = ctx.formOpen ? ctx.formEditingTempId : lastAppliedTempId;
        const from = fromTempId !== null ? ctx.ops.find((d) => d.tempId === fromTempId) : undefined;
        const target = ctx.ops.find((d) => d.tempId === tempId);
        if (!target) return;
        if (target.chargeOf !== undefined && isUnderParent(target, ctx.ops)) openGroup(target.chargeOf);
        const fromTxId = from ? (opTxId(from) ?? null) : null;
        handleEditRowClick(target, fromTxId, from && fromTxId === null ? `op-${from.tempId}` : null);
    }

    // -------------------------------------------------------------------------
    // 66 F7-c1 (§14.2): the linked charges of a saved parent, read when it enters the Bulk
    // -------------------------------------------------------------------------

    function openEditRowForm(row: PendingOp, highlightTxId: number | null = null, highlightKey: string | null = null) {
        const request = ++ctx.chargesReadRequest;
        const current = ctx.ops.find((d) => d.tempId === row.tempId);
        if (!current || !parentChargesMissing(current)) {
            showRowForm(row.tempId, true, highlightTxId, highlightKey);
            return;
        }
        void ensureParentCharges(row.tempId).then((ok) => {
            if (request !== ctx.chargesReadRequest || !ctx.open) return;
            showRowForm(row.tempId, ok, highlightTxId, highlightKey);
        });
    }

    function showRowForm(tempId: string, chargesEditable: boolean, highlightTxId: number | null = null, highlightKey: string | null = null) {
        const row = ctx.ops.find((d) => d.tempId === tempId);
        if (!row) return;
        ctx.formHighlightTxId = highlightTxId;
        ctx.formHighlightKey = highlightKey;
        // When editing a 'new' draft, open in create mode so type stays editable;
        // formEditingTempId is still set so handleFormPushed patches (not adds).
        ctx.formMode = deriveStatus(row) === 'new' ? 'create' : 'edit';
        ctx.formEditingTempId = row.tempId;
        // Project post-split type before validatePair: handleSplitRow already
        // un-paired split tails, so the mismatch must stop txStore fallback from
        // re-pairing them as the original transfer.
        const items = resolveFormItemsFromOps(row, ctx.ops, opToTxLikeForForm, txStoreGet);
        // 66 F7-b (§11.6): the parent's charges always handed over, `[]` too, so the Form in the Bulk never reads them.
        // 66 DLG-3: the row's name (`_rowRef`), and on each draft that is a row of the Bulk its name, for the windows that
        // draw the group. 66 DLG-4: only a real name — a saved id or a grid label, never the «new» word, which the windows
        // would read as the row's name.
        const named = opTxId(row) != null || ctx.visualRowLabels.has(row.tempId);
        ctx.formItems = items && items.length === 1 ? [{...items[0], ...(named ? {_rowRef: bulkRowRef(row)} : {}), _charges: namedDrafts(chargeDraftsFor(row, ctx.ops, txStoreGet)), ...newParentOf(row)} as TXReadItem] : items;
        ctx.formChargeEdits = chargesEditable;
        ctx.formKey++;
        ctx.formDeletePreview = new Set();
        lastAppliedTempId = null;
        ctx.formOpen = true;
    }

    /** 66 DLG-3: each draft that is a row of the Bulk (`op-<tempId>`) with that row's name; the others as they are. */
    function namedDrafts(drafts: ChargeDraft[]): ChargeDraft[] {
        return drafts.map((draft) => {
            const tempId = bulkRowOf(draft.key);
            const op = tempId === null ? undefined : ctx.ops.find((d) => d.tempId === tempId);
            return op ? {...draft, ref: bulkRowRef(op)} : draft;
        });
    }

    /** 66 TL-11: the parent of a charge under a NEW row, handed to the charge's Form: it has no id the Form could read. */
    function newParentOf(row: PendingOp): {_newParent?: HandedNewParent} {
        if (row.chargeOf === undefined || row.parentUnlink || !isUnderParent(row, ctx.ops)) return {};
        const owner = ctx.ops.find((d) => d.tempId === row.chargeOf);
        if (owner?.op !== 'create') return {};
        // 66 DLG-3: every other charge still linked to it, one by one, for the windows that draw the group. Their count
        // (TL-15, the Form's «Delete» on a change of type) and the saved ones among them (TL-16, which keep their broker and
        // asset) follow from them (`handedNewParent`).
        return {_newParent: handedGroupOf(owner, row)};
    }

    /** 66 TL-16: «Unlink» in the window of a charge's Form takes these saved charges out of its new parent's group
     *  (`_sibling_unlink`), each back as it was before that link (`unlinkCharge`); the group, all new again, then moves
     *  together (`syncNewGroup`). Only charges still linked under that same parent. */
    function unlinkSiblings(tempId: string, payload: Record<string, unknown>) {
        const raw = payload._sibling_unlink;
        if (!Array.isArray(raw)) return;
        const ids = new Set(raw.filter((id): id is number => typeof id === 'number'));
        const ownerTempId = ctx.ops.find((d) => d.tempId === tempId)?.chargeOf;
        if (ids.size === 0 || ownerTempId === undefined) return;
        const before = ctx.ops;
        ctx.ops = ctx.ops.map((d) => (d.op === 'edit' && ids.has(d.txId) && d.chargeOf === ownerTempId && !d.parentUnlink ? unlinkCharge(d, before, txStoreGet) : d));
    }

    /** 66 F7-b: what the Form hands back about the linked charges, onto the operations (`bulkCharges.ts`). */
    function applyChargePayload(tempId: string, payload: Record<string, unknown>, openedOnItself: boolean, parentBefore?: ParentBefore) {
        let target = ctx.ops.find((d) => d.tempId === tempId);
        if (!target) return;
        // §11.4: a create that followed its parent, opened and applied on its own, keeps the values it now shows.
        if (openedOnItself && target.followsParent) {
            const next = {...target};
            delete next.followsParent;
            ctx.ops = ctx.ops.map((d) => (d.tempId === tempId ? next : d));
            target = next;
        }
        if (Array.isArray(payload._charges)) {
            const deps = {
                get: txStoreGet,
                parentBefore: parentBefore ? {broker_id: parentBefore.broker_id, asset_id: parentBefore.asset_id, date: parentBefore.date} : undefined,
                editOpFromTx: (id: number) => (txStoreGet(id) ? editOpFromTx(id) : null),
                newChargeOp: (draft: ChargeDraft, parent: PendingOp): PendingOp => ({
                    op: 'create',
                    tempId: generateUUID(),
                    createdSeq: nextCreatedSeq(),
                    fields: {
                        broker_id: parent.fields.broker_id,
                        asset_id: parent.fields.asset_id,
                        type: draft.type,
                        date: parent.fields.date,
                        quantity: '0',
                        cash: draft.cash ? {code: draft.cash.code, amount: draft.cash.amount} : null,
                        tags: [],
                        description: draft.description,
                        asset_event_id: null,
                        cost_basis_override: null,
                        cost_basis_mode: null,
                    },
                    link_uuid: null,
                }),
            };
            const parentTempId = target.tempId;
            const underBefore = new Set(ctx.chargesUnder.get(parentTempId)?.map((o) => o.tempId) ?? []);
            ctx.ops = adoptCharges(applyChargeDrafts(target, ctx.ops, payload._charges as ChargeDraft[], deps), txStoreGet);
            // 66 F7-c1 (§14.7, §15.6): a charge created or linked in the parent's Form opens the group (the user brought
            // it); a value changed on a charge already under it does not (§15.7).
            if (ctx.ops.some((o) => o.chargeOf === parentTempId && !underBefore.has(o.tempId) && isUnderParent(o, ctx.ops))) openGroup(parentTempId);
        }
        if (payload._parent_unlink === true) {
            // §11.7: the charge keeps its owner (`chargeOf`); only the link goes. 66 C22c: a link made only here is dropped
            // instead (`unlinkCharge`), the charge back as before it.
            const before = ctx.ops;
            const ownerTempId = before.find((d) => d.tempId === tempId)?.chargeOf;
            ctx.ops = ctx.ops.map((d) => (d.tempId === tempId ? unlinkCharge(d, before, txStoreGet) : d));
            // 66 TL-15: «Delete the <type>» of the Form's window (a change of type that ends the role): unlinked first,
            // then its parent, a new row of the Bulk of which it was the last charge, leaves. Never a saved row.
            const owner = payload._parent_delete === true && ownerTempId !== undefined ? ctx.ops.find((d) => d.tempId === ownerTempId) : undefined;
            if (owner?.op === 'create') removeRow(owner.tempId);
        }
        if (typeof payload._parent_link === 'number') {
            const parentId = payload._parent_link;
            const owner = ctx.ops.find((d) => d.op === 'edit' && d.txId === parentId);
            // 66 C22 (path 3): a leg is no parent (rule 8). The Form's picker reads the Bulk's state (66 PARENT-PICK), so it
            // does not offer one; this guard stays for a payload that names one all the same. The link is refused and the
            // charge keeps its own state; its other values apply.
            if (owner && isPairLeg(owner, ctx.ops)) {
                refusePairedParent(tempId, owner, parentId);
                return;
            }
            ctx.ops = ctx.ops.map((d) => {
                if (d.tempId !== tempId) return d;
                const next = {...d};
                delete next.parentUnlink;
                if (owner) {
                    delete next.parentLinkId;
                    next.chargeOf = owner.tempId;
                    // 66 F7-c1: linked from its own Form to a parent of the Bulk, the charge goes under it: the group
                    // opens, or the row the user just applied would vanish from the grid.
                    openGroup(owner.tempId);
                } else {
                    delete next.chargeOf;
                    next.parentLinkId = parentId;
                }
                return next;
            });
        }
    }

    /** A link to a leg of a pair, refused (rule 8): the charge keeps its own state; a warning names the leg. */
    function refusePairedParent(chargeTempId: string, owner: PendingOp, parentTxId: number | null) {
        notify({
            name: 'tx.bulk.charge.link.refused.paired',
            detail: {chargeTempId, parentTempId: owner.tempId, parentTxId},
            toast: {variant: 'warning', message: tr('transactions.chargesLink.reason.paired', {values: {type: transactionTypeName(get(t), owner.fields.type), ref: bulkRowRef(owner)}})},
        });
    }

    /**
     * 66 PARENT-PICK: the parent picked in a charge's Form among the Bulk's new rows (`_parent_link_key`, `op-<tempId>`).
     * The same act as «Link» of the selection bar (`linkInBulk`), the group open. An unknown key is ignored; a leg of a
     * pair is refused (rule 8). Answers the parent's broker and asset at the link, from which the group then follows the
     * charge (`syncNewGroup`, P-30), or `undefined` when nothing was linked.
     */
    function linkToNewParent(tempId: string, payload: Record<string, unknown>): {broker_id: number; asset_id: number | null} | undefined {
        const key = payload._parent_link_key;
        if (typeof key !== 'string') return undefined;
        const ownerTempId = bulkRowOf(key);
        const owner = ownerTempId !== null && ownerTempId !== tempId ? ctx.ops.find((d) => d.tempId === ownerTempId) : undefined;
        const row = ctx.ops.find((d) => d.tempId === tempId);
        if (!owner || !row) return undefined;
        if (isPairLeg(owner, ctx.ops)) {
            refusePairedParent(tempId, owner, null);
            return undefined;
        }
        ctx.ops = linkInBulk(ctx.ops, owner, [row]);
        openGroup(owner.tempId);
        return {broker_id: owner.fields.broker_id, asset_id: owner.fields.asset_id ?? null};
    }

    type ParentBefore = {broker_id: number; asset_id: number | null; date: string};

    /** 66 TL-15b: the form's `_parent_before`, when it is well formed. */
    function parentBeforeOf(payload: Record<string, unknown>): ParentBefore | undefined {
        const raw = payload._parent_before as Partial<ParentBefore> | undefined;
        if (!raw || typeof raw.broker_id !== 'number' || typeof raw.date !== 'string') return undefined;
        return {broker_id: raw.broker_id, asset_id: typeof raw.asset_id === 'number' ? raw.asset_id : null, date: raw.date};
    }

    function handleFormPushed(payload: Record<string, unknown>) {
        const isDual = payload._dual === true;
        let pushedTempId: string | null = ctx.formEditingTempId;
        // 66 TL-3b: the row's broker and asset as shown before this «Apply», to tell what changed (`syncNewGroup`).
        // 66 TL-15: also its date, for the new charges it frees (`parentBefore`), a pair included.
        const editedRow = ctx.formEditingTempId != null ? ctx.ops.find((d) => d.tempId === ctx.formEditingTempId) : undefined;
        const editedBefore = isDual ? undefined : editedRow;
        const rowBefore = editedRow ? followedFields(editedRow) : undefined;
        const before = editedBefore ? rowBefore : undefined;
        // 66 TL-15b: with no row of its own edited («Add row»), what the form says the parent was when «Unlink» freed them.
        const freedBefore: ParentBefore | undefined = rowBefore ?? parentBeforeOf(payload);
        if (ctx.formEditingTempId != null) {
            // §11.4: a create that followed its parent, applied in its own form, keeps what that form gives it. The flag
            // goes before the patch, or `syncFollowers` would write the parent's broker, asset and date back over it
            // (66 TL-15: a pair too, the type of a charge that left its role).
            if (editedRow?.followsParent) {
                const own = {...editedRow};
                delete own.followsParent;
                ctx.ops = ctx.ops.map((d) => (d.tempId === own.tempId ? own : d));
            }
            // Patching an existing draft row
            if (isDual) {
                patchDualRowFromForm(ctx.formEditingTempId, payload);
            } else {
                patchRowFromForm(ctx.formEditingTempId, payload);
            }
        } else {
            // Adding a new draft row
            if (isDual) {
                pushedTempId = addDualRowFromForm(payload);
            } else {
                pushedTempId = addRowFromForm(payload);
            }
        }
        // 66 TL-15: a pair carries the link choices of a change of type too (`_parent_unlink`, `_parent_delete`, `_charges`).
        if (pushedTempId != null) applyChargePayload(pushedTempId, payload, ctx.formEditingTempId != null, freedBefore);
        const linkedFrom = pushedTempId != null ? linkToNewParent(pushedTempId, payload) : undefined;
        if (pushedTempId != null) unlinkSiblings(pushedTempId, payload);
        // 66 PARENT-PICK: linked from its Form to a new parent, the group follows the charge as an all-new group does
        // (TL-3b): the charge's broker and asset against the parent's at the link («Add row» has no row of its own before).
        if (linkedFrom && pushedTempId != null) ctx.ops = syncNewGroup(ctx.ops, pushedTempId, linkedFrom, {effective: (d) => followedFields(d), assetAllowed: (type) => getTypeRule(type as TransactionTypeCode).assetField !== 'forbidden'});
        lastAppliedTempId = pushedTempId;
        // 66 TL-3b (P-30): in an all-new group, the broker or asset changed on one row moves onto the others, both ways.
        if (before && pushedTempId != null) ctx.ops = syncNewGroup(ctx.ops, pushedTempId, {broker_id: before.broker_id, asset_id: before.asset_id}, {effective: (d) => followedFields(d), assetAllowed: (type) => getTypeRule(type as TransactionTypeCode).assetField !== 'forbidden'});
        ctx.formOpen = false;
        ctx.formEditingTempId = null;
        // R3-B2: trigger validation after FormModal pushes a draft
        ctx.scheduler.trigger('change');
        ctx.invalidateSuggest(); // B9: invalidate suggest after form push
    }

    /** Add a paired draft row: single visible draft with partner payload stored. Returns the visible row's tempId (66 TL-15). */
    function addDualRowFromForm(payload: Record<string, unknown>): string {
        const items = payload._items as Record<string, unknown>[];
        if (!items || items.length < 2) {
            return addRowFromForm(payload);
        }

        // Propagate cost_basis_mode to receiver item if present at top level
        if (typeof payload._cost_basis_mode === 'string' && !('_cost_basis_mode' in items[1])) {
            items[1]._cost_basis_mode = payload._cost_basis_mode;
        }

        // "From" side — visible row
        const fromOp = createOpEmpty();
        applyFormPayload(fromOp.fields, items[0]);
        if (typeof items[0].link_uuid === 'string' && fromOp.op === 'create') fromOp.link_uuid = items[0].link_uuid;

        // "To" side — hidden partner op
        const toOp = createOpEmpty();
        applyFormPayload(toOp.fields, items[1]);
        if (typeof items[1].link_uuid === 'string' && toOp.op === 'create') toOp.link_uuid = items[1].link_uuid;
        toOp.pairedWith = fromOp.tempId;
        // Persist WAC currency hint on receiver (the side with WAC calc)
        if (typeof payload._wac_currency_hint === 'string') toOp.wacCurrencyHint = payload._wac_currency_hint;

        ctx.ops = [...ctx.ops, fromOp, toOp];
        return fromOp.tempId;
    }

    /** Patch a paired draft row: update visible draft + hidden partner. */
    function patchDualRowFromForm(tempId: string, payload: Record<string, unknown>) {
        const items = payload._items as Record<string, unknown>[];
        if (!items || items.length < 2) {
            patchRowFromForm(tempId, payload);
            return;
        }

        // Propagate _cost_basis_mode to partner item so applyFormPayload can derive
        // the correct mode on the receiver (e.g. user toggled Auto→Manual in FormModal)
        if (typeof payload._cost_basis_mode === 'string' && !('_cost_basis_mode' in items[1])) {
            items[1]._cost_basis_mode = payload._cost_basis_mode;
        }

        // Update main op
        ctx.ops = ctx.ops.map((d) => {
            if (d.tempId !== tempId) return d;
            const merged = {...d, fields: {...d.fields}};
            applyFormPayload(merged.fields, items[0]);
            // B6: sync link_uuid
            const sharedUuid = (items[0].link_uuid as string) ?? (items[1].link_uuid as string) ?? d.link_uuid;
            if (sharedUuid) merged.link_uuid = sharedUuid;
            // Auto-clear todos whose field has now been filled
            if (merged.todos?.length) {
                merged.todos = remainingTodos(merged.todos, merged.fields);
                if (merged.todos.length === 0) delete merged.todos;
            }
            return merged;
        });

        // Update or create partner op
        let pOp = getPartnerOp(tempId);
        if (pOp) {
            ctx.ops = ctx.ops.map((d) => {
                if (d.tempId !== pOp!.tempId) return d;
                const merged = {...d, fields: {...d.fields}};
                applyFormPayload(merged.fields, items[1]);
                // B6: sync link_uuid on partner
                const sharedUuid = (items[0].link_uuid as string) ?? (items[1].link_uuid as string) ?? d.link_uuid;
                if (sharedUuid) merged.link_uuid = sharedUuid;
                // Persist WAC currency hint on receiver
                if (typeof payload._wac_currency_hint === 'string') merged.wacCurrencyHint = payload._wac_currency_hint;
                else if (payload._wac_currency_hint === null) delete merged.wacCurrencyHint; // absent, as a row starts (W-B65)
                return merged;
            });
        } else {
            // No existing partner (edge case) — create one
            const toOp = createOpEmpty();
            applyFormPayload(toOp.fields, items[1]);
            toOp.pairedWith = tempId;
            const sharedUuid = (items[0].link_uuid as string) ?? (items[1].link_uuid as string);
            if (sharedUuid) toOp.link_uuid = sharedUuid;
            ctx.ops = [...ctx.ops, toOp];
        }
    }

    /** The Form's list, kept as «Apply» would act on it: a new parent, or a new charge of the row the Form edits. */
    function handleFormDeletePreview(tempIds: string[]) {
        const editing = ctx.formEditingTempId;
        const going = !ctx.formOpen
            ? []
            : tempIds.filter((tempId) => {
                  const op = ctx.ops.find((d) => d.tempId === tempId);
                  if (op?.op !== 'create') return false;
                  return op.chargeOf === editing || ctx.ops.find((d) => d.tempId === editing)?.chargeOf === tempId;
              });
        if (going.length === ctx.formDeletePreview.size && going.every((tempId) => ctx.formDeletePreview.has(tempId))) return;
        ctx.formDeletePreview = new Set(going);
    }

    function openLinkPanel() {
        const state = ctx.bulkLinkState;
        if (state.kind !== 'ok') return;
        ctx.linkPanel = {
            parentId: state.parent.tempId,
            chargeIds: state.charges.map((c) => c.tempId),
            parent: panelItem(state.parent),
            charges: state.charges.map((c) => panelItem(c)),
            parentRef: bulkRowRef(state.parent),
            chargeRefs: state.charges.map((c) => bulkRowRef(c)),
            ...linkedOf(state.parent, new Set(state.charges.map((c) => c.tempId))),
        };
    }

    /** DLG-1: the charges the parent already has in the Bulk, but the ones being linked, as the panel shows them. */
    function linkedOf(parent: PendingOp, chosen: ReadonlySet<string>): {linked: TXReadItem[]; linkedRefs: string[]} {
        const own = linkedChargesOf(parent, ctx.ops).filter((c) => !chosen.has(c.tempId));
        return {linked: own.map((c) => panelItem(c)), linkedRefs: own.map((c) => bulkRowRef(c))};
    }

    /** The confirmation: the charges go under the parent (`linkInBulk`), its group opens, the selection empties. */
    function confirmLinkPanel() {
        const panel = ctx.linkPanel;
        ctx.linkPanel = null;
        if (!panel) return;
        const parent = ctx.ops.find((op) => op.tempId === panel.parentId);
        const charges = panel.chargeIds.map((id) => ctx.ops.find((op) => op.tempId === id)).filter((op): op is PendingOp => op !== undefined);
        if (!parent || charges.length === 0) return;
        ctx.ops = linkInBulk(ctx.ops, parent, charges);
        openGroup(parent.tempId);
        ctx.clearSelection();
    }

    /** 66 TL-4: «Scollega» on the selection (`unlinkSelectedCharges`); the selection empties, as after «Link». */
    function unlinkSelectedRows(tempIds: string[]) {
        ctx.ops = unlinkSelectedCharges(ctx.ops, tempIds, txStoreGet);
        ctx.clearSelection();
    }

    return {openAddRowForm, handleEditRowClick, confirmRestoreAndEdit, handleFormOpenTransaction, handleFormOpenRow, openEditRowForm, handleFormPushed, handleFormDeletePreview, openLinkPanel, confirmLinkPanel, unlinkSelectedRows};
}
