/**
 * bulkOpen.svelte.ts — the Bulk editor opening on an intent (1.5, FS-E10a, moved out of `TransactionBulkModal` unchanged):
 * the initial rows (`buildInitialOps`, with the charges a «Clona» reads first, 66 TL-3), the nested Form or the import
 * wizard opened by themselves, the rows entering (their groups open, their charges read), and the close guard (the
 * baseline of what the editor opened on, and the question before discarding).
 *
 * The rows stay the editor's: `ctx` reads and writes them through getters and setters, and hands the editor's helpers.
 * The close guard's baseline is this module's.
 */
import {get} from 'svelte/store';
import {_ as t} from '$lib/i18n';
import {zodiosApi} from '$lib/api';
import {notify} from '$lib/stores/app/notify.svelte';
import {txStoreGet} from '$lib/features/transactions/txStore.svelte';
import type {TXReadItem} from '../types';
import type {PendingOp} from './txBulkTypes';
import type {WorkspaceIntent} from './TransactionBulkModal.svelte';
import {opTxId} from './bulkRowModel';
import {serializeOps} from './bulkDisplay';
import {adoptCharges, isUnderParent, unlinkCharge, wireClonedRows} from './bulkCharges';

/** How many parents one read asks for (`GET /transactions?parent_ids=…`): the query string stays short. */
export const CHARGES_READ_BATCH = 100;

/** What the opening reads and writes of the editor. */
export interface BulkOpenContext {
    ops: PendingOp[];
    expandedParents: Set<string>;
    confirmCloseOpen: boolean;
    readonly intent: WorkspaceIntent | undefined;
    readonly committing: boolean;
    editOpFromTx(txId: number, opts?: {markedDelete?: boolean; addedViaPicker?: boolean; loadedWithParent?: boolean}): PendingOp;
    createOpFromClone(tx: TXReadItem, linkUuid?: string | null): PendingOp;
    collapsePairedOps(opArr: PendingOp[]): PendingOp[];
    loadMissingCharges(rows: readonly PendingOp[], extraTxIds?: ReadonlySet<number>): void;
    openEditRowForm(row: PendingOp): void;
    /** The nested Form opened on a new row. */
    openCreateForm(): void;
    openImportWizard(): void;
    shortIdList(ids: readonly number[]): string;
    onClose(): void;
}

export function createBulkOpen(ctx: BulkOpenContext) {
    const {editOpFromTx, createOpFromClone, collapsePairedOps, loadMissingCharges, openEditRowForm, shortIdList} = ctx;
    const tr = (key: string, options?: Record<string, unknown>): string => get(t)(key, options);

    /**
     * The operations of the rows an intent opens on: saved rows as edits (marked for deletion by a delete intent), clones
     * as creates, the pairs collapsed, the charges adopted by their parent (66 F7-b). «Keep the charges» (66 F6, V1:
     * `unlinkIds`) brings each charge kept as a row of its own, owned by its parent and unlinked (`parentUnlink`): the
     * batch sends `parent_transaction_id: 0` beside the parent's deletion. A charge also marked for deletion is a delete.
     * The charges of the page's choice (`chargeIds`, 66 F7-d: «Delete all» or «Keep») are the parent's choice
     * (`byParentChoice`), so «Restore» on the parent takes them back; a charge the user selected is not among them.
     */
    function buildInitialOps(rows: TXReadItem[], initSt: 'delete' | undefined, clone?: {sources: TXReadItem[]; read: TXReadItem[] | null}): PendingOp[] {
        let next: PendingOp[] = initSt === 'delete' ? rows.filter((r) => r.id > 0).map((r) => editOpFromTx(r.id, {markedDelete: true})) : rows.map((r) => (r.id > 0 ? editOpFromTx(r.id) : createOpFromClone(r, (r as any).link_uuid)));
        if (clone) {
            // 66 TL-3: each cloned charge under its parent's clone (66 TL-10: one cloned alone is free), and the charges read
            // of each cloned parent as copies under its clone. Their groups start open: the user brought them.
            const wired = wireClonedRows(clone.sources, next, clone.read, (charge) => createOpFromClone(charge));
            next = wired.ops;
            if (wired.expanded.length > 0) ctx.expandedParents = new Set([...ctx.expandedParents, ...wired.expanded]);
        }
        const unlinkIds = new Set(ctx.intent?.action === 'delete' ? (ctx.intent.unlinkIds ?? []) : []);
        if (unlinkIds.size > 0) {
            const present = new Set(next.map((op) => opTxId(op)).filter((id): id is number => id != null));
            for (const id of unlinkIds) {
                if (present.has(id) || !txStoreGet(id)) continue;
                present.add(id);
                next.push(editOpFromTx(id));
            }
        }
        next = adoptCharges(collapsePairedOps(next), txStoreGet);
        // An intent from before `chargeIds`: the charges unlinked are the parent's choice.
        const chosenIds = new Set(ctx.intent?.action === 'delete' ? (ctx.intent.chargeIds ?? ctx.intent.unlinkIds ?? []) : []);
        if (unlinkIds.size === 0 && chosenIds.size === 0) return next;
        return next.map((op) => {
            if (op.op !== 'edit') return op;
            const unlinked = unlinkIds.has(op.txId) && !op.markedDelete;
            const chosen = chosenIds.has(op.txId) && (unlinked || op.markedDelete);
            if (!unlinked && !chosen) return op;
            // The parent of an intent's charge is its saved one: `unlinkCharge` cuts that link (`parentUnlink`).
            return {...(unlinked ? unlinkCharge(op, next, txStoreGet) : op), ...(chosen ? {byParentChoice: true as const} : {})};
        });
    }

    /** 66 TL-3: bumped on every open, so the charges read for a clone answer only the open that asked for them. */
    let cloneChargesGeneration = 0;

    /** 66 TL-3: the linked charges of the parents a «Clona» copies, read in batches of `CHARGES_READ_BATCH`; `null` when a
     *  read failed (the parents are then copied alone, and a toast says so). */
    async function readCloneCharges(parentIds: number[]): Promise<TXReadItem[] | null> {
        const found: TXReadItem[] = [];
        try {
            for (let at = 0; at < parentIds.length; at += CHARGES_READ_BATCH) {
                const batch = parentIds.slice(at, at + CHARGES_READ_BATCH);
                const answer = (await zodiosApi.query_transactions_api_v1_transactions_get({queries: {parent_ids: batch}} as never)) as unknown;
                if (!Array.isArray(answer)) return null;
                found.push(...(answer as TXReadItem[]).filter((charge) => charge.parent_transaction_id != null && batch.includes(charge.parent_transaction_id)));
            }
        } catch {
            // The API client writes the failure to the console (H-60); the toast tells the user.
            return null;
        }
        return found;
    }

    /** 66 TL-3: the charges of these parents could not be read: each parent was copied alone. */
    function notifyCloneChargesUnread(parentIds: readonly number[]) {
        notify({name: 'tx.bulk.clone.charges-read-failed', detail: {parentIds: [...parentIds]}, toast: {variant: 'warning', message: tr('transactions.bulk.cloneChargesReadFailed', {values: {ids: shortIdList(parentIds)}})}});
    }

    /** Schedule auto-open of the nested FormModal based on the mode. */
    function scheduleAutoOpen(autoForm: string | null, opArr: PendingOp[]) {
        if (autoForm === 'edit' && opArr.length > 0) {
            queueMicrotask(() => openEditRowForm(opArr[0]));
        } else if (autoForm === 'create' && opArr.length > 0) {
            // Clone: row is 'new' so openEditRowForm uses create mode
            queueMicrotask(() => openEditRowForm(opArr[0]));
        } else if (opArr.length === 0 && ctx.intent?.action !== 'import') {
            // Auto-open for brand-new empty grid (not import — bridge opens instead)
            queueMicrotask(() => ctx.openCreateForm());
        } else if (opArr.length === 0 && ctx.intent?.action === 'import') {
            queueMicrotask(() => ctx.openImportWizard());
        }
    }

    /** The close guard's baseline: the rows as the editor opened on them, plus the charges the Bulk read itself since
     *  (66 F7-c1, `addLoadedCharges`). A plain snapshot: the live rows are mutated in place in a few places. */
    let baselineOps: PendingOp[] = [];
    /** The close guard's key of `baselineOps`. */
    let initialOpsKey = $state('');
    function setBaseline(rows: PendingOp[]) {
        baselineOps = $state.snapshot(rows) as PendingOp[];
        initialOpsKey = serializeOps(baselineOps);
    }

    /**
     * 66 F7-c1: rows that entered the editor with the intent. A parent that came with its charges opens its group (§14.7:
     * the user brought them; a parent «del» too), and the charges of every saved parent not all held are read.
     */
    function enterOps(rows: readonly PendingOp[]) {
        const parents = rows.filter((o) => o.chargeOf !== undefined && isUnderParent(o, rows)).map((o) => o.chargeOf!);
        if (parents.length > 0) ctx.expandedParents = new Set([...ctx.expandedParents, ...parents]);
        loadMissingCharges(rows);
    }

    function hasUnsavedChanges(): boolean {
        return serializeOps(ctx.ops) !== initialOpsKey;
    }

    function requestClose() {
        if (ctx.committing) return;
        if (hasUnsavedChanges()) {
            ctx.confirmCloseOpen = true;
            return;
        }
        ctx.onClose();
    }

    function confirmDiscardAndClose() {
        ctx.confirmCloseOpen = false;
        ctx.onClose();
    }

    /** 66 F7-d (§22.4): rows added by navigation join the close guard's baseline, adopted as in the rows, so an editor
     *  nobody changed is still unchanged. */
    function joinBaseline(added: readonly PendingOp[]) {
        if (added.length === 0) return;
        const addedIds = new Set(added.map((d) => d.tempId));
        const current = ctx.ops.filter((d) => addedIds.has(d.tempId) || (d.pairedWith !== undefined && addedIds.has(d.pairedWith)));
        baselineOps = adoptCharges([...baselineOps, ...($state.snapshot(current) as PendingOp[])], txStoreGet);
        initialOpsKey = serializeOps(baselineOps);
    }

    /** 66 TL-3: a new open; its number, for `isCloneGeneration`. */
    function nextCloneGeneration(): number {
        return ++cloneChargesGeneration;
    }

    /** Whether no open came after the one numbered `generation`. */
    function isCloneGeneration(generation: number): boolean {
        return generation === cloneChargesGeneration;
    }

    /** The close guard's baseline as it is now. */
    function getBaseline(): PendingOp[] {
        return baselineOps;
    }

    /** The close guard's baseline replaced by these rows, taken as they are (66 F7-c1, `addLoadedCharges`). */
    function replaceBaseline(rows: PendingOp[]) {
        baselineOps = rows;
        initialOpsKey = serializeOps(baselineOps);
    }

    return {
        buildInitialOps,
        readCloneCharges,
        notifyCloneChargesUnread,
        scheduleAutoOpen,
        setBaseline,
        enterOps,
        hasUnsavedChanges,
        requestClose,
        confirmDiscardAndClose,
        joinBaseline,
        nextCloneGeneration,
        isCloneGeneration,
        getBaseline,
        replaceBaseline,
    };
}
