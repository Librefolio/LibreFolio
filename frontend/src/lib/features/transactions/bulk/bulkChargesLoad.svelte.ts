/**
 * bulkChargesLoad.svelte.ts — the linked charges of the saved parents in the Bulk editor, read when they enter it (1.5,
 * FS-E10b, moved out of `TransactionBulkModal` unchanged; 66 F7-c1, §14.2): the reads in batches, the generation that
 * drops an answer for an editor closed, reopened or reset meanwhile, the charges read joining as unchanged rows (and the
 * close guard's baseline), and the wait of a parent's Form for its charges (66 F7-b).
 *
 * The rows and the two sets the grid shows (`chargesInFlight`, `chargesReadFailed`) stay the editor's: `ctx` reads and
 * writes them through getters and setters. The generation and the reads in flight are this module's.
 */
import {get} from 'svelte/store';
import {_ as t} from '$lib/i18n';
import {zodiosApi} from '$lib/api';
import {notify} from '$lib/stores/app/notify.svelte';
import {txStoreAddExtras, txStoreGet} from '$lib/features/transactions/txStore.svelte';
import type {TXReadItem} from '../types';
import type {PendingOp} from './txBulkTypes';
import {opTxId} from './bulkRowModel';
import {adoptCharges, unlinkCharge} from './bulkCharges';

/** How many parents one read asks for (`GET /transactions?parent_ids=…`): the query string stays short. */
export const CHARGES_READ_BATCH = 100;

/** 66 F7-c1: a toast names at most three parents (`#1, #2, #3 +4`): a read may cover up to 100. */
export function shortIdList(ids: readonly number[]): string {
    const shown = ids
        .slice(0, 3)
        .map((id) => `#${id}`)
        .join(', ');
    return ids.length > 3 ? `${shown} +${ids.length - 3}` : shown;
}

/** What the read of the charges reads and writes of the editor. */
export interface BulkChargesLoadContext {
    ops: PendingOp[];
    expandedParents: Set<string>;
    chargesInFlight: Set<number>;
    chargesReadFailed: Set<number>;
    readonly open: boolean;
    editOpFromTx(txId: number, opts?: {markedDelete?: boolean; addedViaPicker?: boolean; loadedWithParent?: boolean}): PendingOp;
    parentChargesMissing(row: PendingOp): boolean;
    /** The close guard's baseline (`bulkOpen.svelte.ts`), read and replaced. */
    getBaseline(): PendingOp[];
    replaceBaseline(rows: PendingOp[]): void;
}

export function createBulkChargesLoad(ctx: BulkChargesLoadContext) {
    const {editOpFromTx, parentChargesMissing} = ctx;
    const tr = (key: string, options?: Record<string, unknown>): string => get(t)(key, options);

    /** Bumped on every open, reset and «Reset all»: an answer of an older generation changes nothing. */
    let chargesLoadGeneration = 0;
    /** The read in flight for each parent (by `txId`), so the Form of a parent waits for it instead of asking again. */
    const chargesReads = new Map<number, Promise<boolean>>();

    /** A new generation: every read in flight is dropped. Returns the parents (by `txId`) that were waiting, so the
     *  caller can ask for them again. */
    function restartChargesLoad(): Set<number> {
        const waiting = new Set(ctx.chargesInFlight);
        chargesLoadGeneration++;
        chargesReads.clear();
        ctx.chargesInFlight = new Set();
        ctx.chargesReadFailed = new Set();
        return waiting;
    }

    /** Read the charges of the saved parents among `rows` that the Bulk does not hold all of (and is not reading). */
    function loadMissingCharges(rows: readonly PendingOp[], extraTxIds: ReadonlySet<number> = new Set()) {
        const wanted = new Set<number>();
        for (const row of rows) {
            const current = ctx.ops.find((d) => d.tempId === row.tempId) ?? (row.op === 'edit' ? ctx.ops.find((d) => d.op === 'edit' && d.txId === row.txId && !d.pairedWith) : undefined);
            if (current?.op === 'edit' && parentChargesMissing(current)) wanted.add(current.txId);
        }
        for (const txId of extraTxIds) {
            const current = ctx.ops.find((d) => d.op === 'edit' && d.txId === txId && !d.pairedWith);
            if (current && parentChargesMissing(current)) wanted.add(txId);
        }
        const ids = [...wanted].filter((id) => !ctx.chargesInFlight.has(id));
        for (let at = 0; at < ids.length; at += CHARGES_READ_BATCH) void readParentCharges(ids.slice(at, at + CHARGES_READ_BATCH));
    }

    /** One read of the charges of these saved parents. True when they landed; false when the read failed or its answer
     *  belongs to an older generation (dropped). A failure raises an error toast and leaves «del» off on them. */
    function readParentCharges(parentIds: number[]): Promise<boolean> {
        const generation = chargesLoadGeneration;
        ctx.chargesInFlight = new Set([...ctx.chargesInFlight, ...parentIds]);
        const failedBefore = ctx.chargesReadFailed;
        if (parentIds.some((id) => failedBefore.has(id))) ctx.chargesReadFailed = new Set([...failedBefore].filter((id) => !parentIds.includes(id)));
        const read = (async (): Promise<boolean> => {
            let rows: TXReadItem[] | null = null;
            try {
                const answer = (await zodiosApi.query_transactions_api_v1_transactions_get({queries: {parent_ids: parentIds}} as never)) as unknown;
                if (Array.isArray(answer)) rows = (answer as TXReadItem[]).filter((charge) => charge.parent_transaction_id != null && parentIds.includes(charge.parent_transaction_id));
            } catch {
                rows = null;
            }
            // An answer for an editor closed, reopened or reset meanwhile changes nothing.
            if (generation !== chargesLoadGeneration || !ctx.open) return false;
            ctx.chargesInFlight = new Set([...ctx.chargesInFlight].filter((id) => !parentIds.includes(id)));
            for (const id of parentIds) chargesReads.delete(id);
            if (rows === null) {
                ctx.chargesReadFailed = new Set([...ctx.chargesReadFailed, ...parentIds]);
                notify({name: 'tx.bulk.charges.read-failed', detail: {parentIds}, toast: {variant: 'error', message: tr('transactions.bulk.chargesReadFailed', {values: {ids: shortIdList(parentIds)}})}});
                return false;
            }
            addLoadedCharges(rows);
            return true;
        })();
        for (const id of parentIds) chargesReads.set(id, read);
        return read;
    }

    /**
     * The charges read join as unchanged edit rows (`loadedWithParent`), adopted by their parent; under a parent already
     * «del» they are unlinked (§15.1, the F7-b interim), and the group opens. The close guard's baseline takes them too
     * (§14.2), when it holds their parent: an editor nobody changed is still unchanged.
     */
    function addLoadedCharges(rows: TXReadItem[]) {
        txStoreAddExtras(rows);
        const present = new Set(ctx.ops.map((d) => opTxId(d)).filter((id): id is number => id != null));
        const fresh = rows.filter((charge, at) => !present.has(charge.id) && rows.findIndex((other) => other.id === charge.id) === at && txStoreGet(charge.id));
        if (fresh.length === 0) return;
        const added = fresh.map((charge) => editOpFromTx(charge.id, {loadedWithParent: true}));
        ctx.ops = withLoadedCharges(ctx.ops, added);
        const opened = ctx.ops.filter((d) => d.loadedWithParent && d.chargeOf !== undefined && added.some((a) => a.tempId === d.tempId) && ctx.ops.some((p) => p.tempId === d.chargeOf && p.op === 'edit' && p.markedDelete)).map((d) => d.chargeOf!);
        if (opened.length > 0) ctx.expandedParents = new Set([...ctx.expandedParents, ...opened]);
        const baseHeld = new Set(
            ctx
                .getBaseline()
                .map((d) => opTxId(d))
                .filter((id): id is number => id != null),
        );
        const forBaseline = added.filter((op) => {
            const parentId = txStoreGet(op.op === 'edit' ? op.txId : 0)?.parent_transaction_id;
            return op.op === 'edit' && !baseHeld.has(op.txId) && parentId != null && baseHeld.has(parentId);
        });
        if (forBaseline.length > 0) {
            ctx.replaceBaseline(withLoadedCharges(ctx.getBaseline(), $state.snapshot(forBaseline) as PendingOp[]));
        }
    }

    /** `rows` with these charges read added, adopted by their parent, unlinked under a parent already «del» (§15.1). */
    function withLoadedCharges(rows: PendingOp[], added: PendingOp[]): PendingOp[] {
        const addedIds = new Set(added.map((op) => op.tempId));
        const next = adoptCharges([...rows, ...added], txStoreGet);
        return next.map((op) => {
            if (!addedIds.has(op.tempId) || op.chargeOf === undefined) return op;
            const owner = next.find((p) => p.tempId === op.chargeOf);
            return owner?.op === 'edit' && owner.markedDelete ? {...unlinkCharge(op, next, txStoreGet), byParentChoice: true} : op;
        });
    }

    /**
     * 66 F7-b (§10, §11.6): before the Form of a saved parent opens, the Bulk holds every charge of it, so the Form never
     * reads them on its own. The entry load normally has them already; a read still in flight is awaited, otherwise
     * (a read that failed) the charges are read again. True when the charges are in the Bulk, false when the read failed.
     */
    async function ensureParentCharges(tempId: string): Promise<boolean> {
        const row = ctx.ops.find((d) => d.tempId === tempId);
        if (!row || row.op !== 'edit' || !parentChargesMissing(row)) return true;
        return (await (chargesReads.get(row.txId) ?? readParentCharges([row.txId]))) || !parentChargesMissingByTxId(row.txId);
    }

    /** Whether the parent saved as `txId`, as the Bulk holds it now, still lacks some of its charges. */
    function parentChargesMissingByTxId(txId: number): boolean {
        const current = ctx.ops.find((d) => d.op === 'edit' && d.txId === txId && !d.pairedWith);
        return current ? parentChargesMissing(current) : false;
    }

    return {
        restartChargesLoad,
        loadMissingCharges,
        ensureParentCharges,
        /** The generation now: a later answer compares its own with it (`bulkRowActions.svelte.ts`). */
        chargesGeneration: (): number => chargesLoadGeneration,
        /** The read in flight for this parent, if any. */
        chargesReadOf: (txId: number): Promise<boolean> | undefined => chargesReads.get(txId),
    };
}
