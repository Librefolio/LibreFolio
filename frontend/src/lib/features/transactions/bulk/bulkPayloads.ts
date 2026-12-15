/**
 * What the rows of the Bulk editor mean against the saved ledger: their status, the payload each one sends, the
 * transaction-shaped view the Form reads and the snapshot the issues are placed on.
 *
 * Everything here reads the editor's state, through the getters of the context, and writes none of it.
 */
import {buildBulkOperationIndex, type BulkIssueRow, type BulkIssueSnapshotEntry, type BulkOperationIndex, type IdentifiedBulkOp} from '$lib/features/transactions/bulk/bulkDisplay';
import {getTypeRule, type TransactionTypeCode} from '$lib/features/transactions/transactionTypeStore';
import {applySignRules, buildBatchPayload, buildCreatePayload, buildUpdateDiff, type TxFields, type TxOriginal} from '$lib/features/transactions/txPayloadHelpers';
import {txStoreGet} from '$lib/features/transactions/txStore.svelte';
import type {TXReadItem} from '../types';
import {chargeParentFields, parentNeedsRef} from './bulkCharges';
import {opTxId} from './bulkRowModel';
import {postSplitType, splitHalfType, splitTypeToSend} from './splitTypes';
import type {DraftFields, PendingOp} from './txBulkTypes';

/** What these functions read from the editor. The state members are getters: each call reads the value of that moment. */
export interface BulkPayloadContext {
    readonly ops: PendingOp[];
    readonly pendingSplits: {id_a: number; id_b: number; originalType: string}[];
    readonly pendingPromotes: {id_a?: number; id_b?: number; link_uuid_a?: string; link_uuid_b?: string}[];
    readonly hasChargeLinks: boolean;
    getPartnerOp(mainTempId: string): PendingOp | undefined;
}

export function createBulkPayloads(ctx: BulkPayloadContext) {
    const {getPartnerOp} = ctx;

    function collectCreate(d: PendingOp): Record<string, unknown> {
        // The rule must follow the type actually being sent, not the one on screen:
        // for a mixed promote those differ, and a rule for the wrong type strips or
        // keeps the wrong fields.
        const fields = opToTxFields(d);
        const payload = buildCreatePayload(fields, getTypeRule(fields.type as TransactionTypeCode));
        // `buildCreatePayload` only forwards link_uuid for types whose rule requires a
        // pair, which a pre-promote type by definition does not. Here the uuid is not
        // a pairing marker at all: it is the handle the promote resolves as
        // `link_uuid_b`, so it has to ride along independently of the type's own rule.
        if (d.promoteFromType && d.link_uuid) payload.link_uuid = d.link_uuid;
        // 66 F7-b: a new parent named by a charge carries its tempId as `ref` (36 characters, the schema's limit); a
        // charge names its parent by `parent_ref` or by `parent_transaction_id` (`chargeParentFields`).
        if (ctx.hasChargeLinks && parentNeedsRef(d, ctx.ops)) payload.ref = d.tempId;
        const link = chargeParentFields(d, ctx.ops, txStoreGet);
        if (link) Object.assign(payload, link);
        return payload;
    }

    function collectUpdate(d: PendingOp): Record<string, unknown> | null {
        if (d.op !== 'edit') return null;
        const orig = txStoreGet(d.txId);
        if (!orig) return null;
        const rule = getTypeRule(d.fields.type);
        const origRule = getTypeRule(orig.type as TransactionTypeCode);
        const diff = buildUpdateDiff(opToTxFields(d), orig as unknown as TxOriginal, rule, origRule);
        // 66 F7-b (§11.3): a change of parent is a change of the row: an unlink or a new link alone makes it `edited`.
        const link = chargeParentFields(d, ctx.ops, txStoreGet);
        return link ? {...diff, ...link} : diff;
    }

    /**
     * Build the bulk payload excluding one specific draft (by tempId).
     * Used by FormModal for context-aware validation: the form sends the
     * entire bulk + its own row to /validate, so the balance walk sees
     * all in-flight changes.
     */
    function getBulkContextExcluding(excludeTempId: string | null): {creates: Record<string, unknown>[]; updates: Record<string, unknown>[]; deletes: number[]} {
        const resolved = resolveOps({excludeTempId});
        const result = buildBatchPayload({ops: resolved});
        return {
            creates: (result.creates as Record<string, unknown>[]) ?? [],
            updates: (result.updates as Record<string, unknown>[]) ?? [],
            deletes: (result.deletes as number[]) ?? [],
        };
    }

    /**
     * Resolve all PendingOps into ResolvedOp[] for batch payload building.
     * Handles split-queued type stripping and promote-queued row skipping.
     */
    function resolveOps(opts?: {excludeTempId?: string | null; splitTxIds?: Set<number>; promoteTxIds?: Set<number>}): IdentifiedBulkOp[] {
        const excludeTempId = opts?.excludeTempId ?? null;
        const splitTxIds = opts?.splitTxIds ?? new Set<number>();
        const promoteTxIds = opts?.promoteTxIds ?? new Set<number>();
        const resolved: IdentifiedBulkOp[] = [];

        for (const d of ctx.ops) {
            if (d.pairedWith) continue; // hidden partners are handled via their main op
            if (d.tempId === excludeTempId) continue;
            // 66 F7-b (§4): the parent open in the Form takes its charges out of the context with it, or they would
            // count twice (and name a parent the context does not hold).
            if (excludeTempId !== null && d.chargeOf === excludeTempId) continue;
            const st = deriveStatus(d);

            // Skip split-queued edit rows ONLY if unchanged
            if (d.op === 'edit' && splitTxIds.has((d as any).txId) && st !== 'edited') continue;
            // Skip promote-queued edit rows: the promote itself carries them.
            //
            // But not their hidden partner. In a *mixed* promote (one saved row +
            // one new one) the promote sends `link_uuid_b`, and the backend resolves
            // that uuid only against the creates it receives in the same batch. If
            // the new row happens to be the hidden partner of this edit, the two
            // `continue`s cancel each other out — this one skips the main, line 960
            // skips the partner — and the create is never sent at all. The commit
            // then fails with "Cannot resolve TX B reference", pointing at a row the
            // user filled in and can see on screen.
            if (d.op === 'edit' && promoteTxIds.has((d as any).txId)) {
                const hidden = getPartnerOp(d.tempId);
                if (hidden && hidden.op === 'create') {
                    resolved.push({intent: 'create', tempId: hidden.tempId, payload: collectCreate(hidden), partnerPayload: null});
                }
                continue;
            }

            const pOp = getPartnerOp(d.tempId);

            if (st === 'new') {
                let partnerPayload: Record<string, unknown> | null = null;
                // Only a *new* partner is created alongside. A saved partner (the
                // other half of a mixed promote) already exists in the database:
                // emitting a create payload for it would insert a duplicate of a
                // row the user was merely linking.
                if (pOp && pOp.op === 'create') {
                    partnerPayload = collectCreate(pOp);
                }
                resolved.push({intent: 'create', tempId: d.tempId, partnerTempId: pOp?.tempId, payload: collectCreate(d), partnerPayload});
            } else if (st === 'edited') {
                const upd = collectUpdate(d);
                // A split half: the split gives it its type, so the update names one only when the user swapped it
                // (66 C22e, `splitTypeToSend`); otherwise the type stays out.
                if (upd && splitTxIds.has((d as any).txId)) {
                    const handType = splitTypeToSend(d, ctx.pendingSplits, txStoreGet((d as any).txId) ?? null);
                    if (handType) upd.type = handType;
                    else delete upd.type;
                }
                const payload = upd && Object.keys(upd).length > 1 ? upd : undefined;
                let partnerPayload: Record<string, unknown> | null = null;
                if (pOp && pOp.op === 'edit') {
                    const partnerOrig = txStoreGet(pOp.txId);
                    if (partnerOrig) {
                        const partnerRule = getTypeRule(pOp.fields.type as TransactionTypeCode);
                        const partnerOrigRule = getTypeRule(partnerOrig.type as TransactionTypeCode);
                        const partnerUpd = buildUpdateDiff(opToTxFields(pOp), partnerOrig as unknown as TxOriginal, partnerRule, partnerOrigRule);
                        if (Object.keys(partnerUpd).length > 1) partnerPayload = partnerUpd;
                    }
                }
                if (payload || partnerPayload) {
                    resolved.push({intent: 'update', tempId: d.tempId, partnerTempId: pOp?.tempId, payload: payload ?? undefined, partnerPayload});
                }
            } else if (st === 'delete' && d.op === 'edit') {
                resolved.push({
                    intent: 'delete',
                    tempId: d.tempId,
                    partnerTempId: pOp?.tempId,
                    deleteId: d.txId,
                    partnerDeleteId: pOp?.op === 'edit' ? pOp.txId : null,
                });
            }
        }
        return resolved;
    }

    /** Convert a PendingOp to the shared TxFields interface. */
    function opToTxFields(d: PendingOp): TxFields {
        // In auto mode with currency hint, override becomes the hint sentinel
        const cbo = d.fields.cost_basis_mode === 'auto' && d.wacCurrencyHint ? {code: d.wacCurrencyHint, amount: '0'} : d.fields.cost_basis_override || null;
        // A mixed promote is applied server-side from the two *source* types, so the
        // wire keeps the pre-promote value while the grid shows the promoted one.
        const type = d.promoteFromType ?? d.fields.type;
        return {...followedFields(d), type, cost_basis_override: cbo, link_uuid: d.link_uuid ?? null};
    }

    /** Derive the effective display status of a draft row.
     *  'new' and 'delete' are explicit. 'edited' is derived from diff vs original.
     *  This eliminates "edited falso" bugs — status is always truthful. */
    function deriveStatus(d: PendingOp): 'new' | 'edited' | 'original' | 'delete' {
        if (d.op === 'create') return 'new';
        if (d.op === 'edit' && d.markedDelete) return 'delete';
        // For existing rows: check whether fields differ from txStore original
        if (d.op !== 'edit') return 'original';
        const diff = collectUpdate(d);
        // For split-queued rows, type change is handled by split — ignore it in diff
        if (diff && ctx.pendingSplits.some((s) => s.id_a === d.txId || s.id_b === d.txId)) {
            delete diff.type;
        }
        if (diff && Object.keys(diff).length > 1) return 'edited';
        // Also check partner changes
        const pOp = getPartnerOp(d.tempId);
        if (pOp && pOp.op === 'edit') {
            const partnerOrig = txStoreGet(pOp.txId);
            if (partnerOrig) {
                const partnerRule = getTypeRule(pOp.fields.type as TransactionTypeCode);
                const partnerOrigRule = getTypeRule(partnerOrig.type as TransactionTypeCode);
                const partnerUpd = buildUpdateDiff(opToTxFields(pOp), partnerOrig as unknown as TxOriginal, partnerRule, partnerOrigRule);
                if (Object.keys(partnerUpd).length > 1) return 'edited';
            }
        }
        return 'original';
    }

    /** 66 F7-b (§11.4): a create born in its parent's form takes the parent's broker, asset and date until it is opened
     *  on its own. Read wherever the row is sent or shown to the Form, so the three payloads and the Form agree. */
    function followedFields(d: PendingOp, opArr: readonly PendingOp[] = ctx.ops): DraftFields {
        if (d.op !== 'create' || !d.followsParent || d.chargeOf === undefined) return d.fields;
        const owner = opArr.find((o) => o.tempId === d.chargeOf);
        if (!owner) return d.fields;
        return {...d.fields, broker_id: owner.fields.broker_id, asset_id: owner.fields.asset_id, date: owner.fields.date};
    }

    /** 66 F7-b: the creates that follow their parent (`followsParent`) show its broker, asset and date in the grid too
     *  (the payload reads them through `followedFields` whatever this says). Unchanged rows keep their reference. */
    function syncFollowers(opArr: PendingOp[]): PendingOp[] {
        if (!opArr.some((o) => o.followsParent)) return opArr;
        return opArr.map((d) => {
            const fields = followedFields(d, opArr);
            return fields === d.fields || (fields.broker_id === d.fields.broker_id && fields.asset_id === d.fields.asset_id && fields.date === d.fields.date) ? d : {...d, fields};
        });
    }

    /** 66 F7-b: the parent of a charge as the Bulk holds it — none once unlinked, the owner's saved id (a new owner has
     *  none yet), the saved parent picked in the charge's form, else the saved link. */
    function effectiveParentId(d: PendingOp, orig: TXReadItem | undefined): number | null {
        if (d.parentUnlink) return null;
        if (d.chargeOf !== undefined) {
            const owner = ctx.ops.find((o) => o.tempId === d.chargeOf);
            if (owner) return owner.op === 'edit' ? owner.txId : null;
        }
        if (d.parentLinkId !== undefined) return d.parentLinkId;
        return orig?.parent_transaction_id ?? null;
    }

    /** 66 C22d: the type a half of a queued split will have (`postSplitType`, the one computation). */
    function postSplitTypeForForm(d: PendingOp): string {
        return postSplitType(d, ctx.pendingSplits);
    }

    /** Convert a PendingOp to a TXReadItem-shaped object so it can be fed back to
     *  TransactionFormModal as `initialRow`. We reuse the BulkModal's in-flight
     *  draft state, NOT a server-persisted row, so id/timestamps are synthetic. */
    function opToTxLike(d: PendingOp): TXReadItem {
        const id = opTxId(d);
        const orig = id != null ? txStoreGet(id) : undefined;
        // For paired main, find partner's DB id (if it's an edit op)
        const partnerOp = d.pairedWith ? undefined : getPartnerOp(d.tempId);
        const partnerDbId = partnerOp?.op === 'edit' ? partnerOp.txId : null;
        const fields = followedFields(d);
        return {
            id: id ?? 0,
            broker_id: fields.broker_id,
            asset_id: fields.asset_id,
            type: d.fields.type,
            date: fields.date,
            quantity: d.fields.quantity,
            cash: d.fields.cash,
            related_transaction_id: partnerDbId ?? (partnerOp ? 0 : null),
            // 66 F7-b: the charge's parent as the Bulk holds it now, and the parent's saved count (the Form's section).
            parent_transaction_id: effectiveParentId(d, orig),
            charges_count: orig?.charges_count,
            tags: d.fields.tags,
            description: d.fields.description,
            cost_basis_override: (d.fields.cost_basis_override || null) as any,
            cost_basis_mode: d.fields.cost_basis_mode,
            asset_event_id: d.fields.asset_event_id,
            created_at: orig?.created_at,
            updated_at: orig?.updated_at,
        };
    }

    function opToTxLikeForForm(d: PendingOp): TXReadItem {
        const item = opToTxLike(d);
        item.type = postSplitTypeForForm(d);
        return item;
    }

    /** The row on screen of the saved transaction `txId`: its own, or the visible half of its pair. */
    function findSavedRow(txId: number): PendingOp | undefined {
        const op = ctx.ops.find((d) => d.op === 'edit' && d.txId === txId && !d.inaccessible);
        if (!op?.pairedWith) return op;
        return ctx.ops.find((d) => d.tempId === op.pairedWith);
    }

    /** Whether the Bulk lacks some saved charge of this saved parent: fewer owned rows saved under it than its count. */
    function parentChargesMissing(row: PendingOp): boolean {
        if (row.op !== 'edit' || row.pairedWith || row.inaccessible) return false;
        const count = txStoreGet(row.txId)?.charges_count ?? 0;
        if (count <= 0 || getTypeRule(row.fields.type).chargeRole !== 'parent') return false;
        const held = ctx.ops.filter((d) => d.op === 'edit' && d.chargeOf === row.tempId && txStoreGet(d.txId)?.parent_transaction_id === row.txId).length;
        return held < count;
    }

    function toIssueRow(op: PendingOp, fields: Pick<TxFields, 'type' | 'broker_id' | 'date' | 'quantity' | 'asset_id' | 'cash'>): BulkIssueRow {
        const {signedQty, signedCash} = applySignRules(fields.quantity, fields.cash, getTypeRule(fields.type));
        return {
            tempId: op.tempId,
            pairedWith: op.pairedWith,
            txId: opTxId(op),
            inaccessible: op.inaccessible,
            fields: {type: fields.type, broker_id: fields.broker_id, date: fields.date, asset_id: fields.asset_id ?? null, quantity: signedQty, cash: signedCash},
        };
    }

    function buildOpsIndexMap(resolved: IdentifiedBulkOp[]): BulkOperationIndex {
        return buildBulkOperationIndex(resolved, {
            splits: ctx.pendingSplits.map((split) => ctx.ops.filter((op) => op.op === 'edit' && (op.txId === split.id_a || op.txId === split.id_b)).map((op) => op.tempId)),
            promotes: ctx.pendingPromotes.map((promote) =>
                ctx.ops.filter((op) => (op.op === 'edit' && (op.txId === promote.id_a || op.txId === promote.id_b)) || (op.op === 'create' && !!op.link_uuid && (op.link_uuid === promote.link_uuid_a || op.link_uuid === promote.link_uuid_b))).map((op) => op.tempId),
            ),
        });
    }

    /** Capture the state actually sent. Failed operations fall back to their saved row;
     *  successful deletes disappear from balance groups, but retain field-issue links. */
    function captureIssueSnapshot(resolved: IdentifiedBulkOp[], indexMap: BulkOperationIndex): BulkIssueSnapshotEntry[] {
        const payloads = new Map<string, Record<string, unknown>>();
        const deleted = new Set<string>();
        for (const op of resolved) {
            if (op.payload) payloads.set(op.tempId, op.payload);
            if (op.partnerPayload && op.partnerTempId) payloads.set(op.partnerTempId, op.partnerPayload);
            if (op.deleteId != null) deleted.add(op.tempId);
            if (op.partnerDeleteId != null && op.partnerTempId) deleted.add(op.partnerTempId);
        }
        const keysById = new Map<string, string[]>();
        for (const [key, ids] of indexMap) {
            for (const id of ids) keysById.set(id, [...(keysById.get(id) ?? []), key]);
        }
        return ctx.ops.map((op) => {
            const original = op.op === 'edit' ? txStoreGet(op.txId) : undefined;
            const draft = toIssueRow(op, opToTxFields(op));
            const before = original ? toIssueRow(op, original) : null;
            const operationKeys = keysById.get(op.tempId) ?? [];
            const atomic = operationKeys.some((key) => key.startsWith('split:') || key.startsWith('promote:'));
            const fields = {...(original ?? opToTxFields(op)), ...payloads.get(op.tempId)};
            const ordinaryAfter = deleted.has(op.tempId) ? null : toIssueRow(op, fields);
            let atomicFallback = before;
            if (before && operationKeys.some((key) => key.startsWith('split:'))) {
                const type = splitHalfType(before.fields.type, before.fields);
                if (type) atomicFallback = toIssueRow(op, {...before.fields, type: type as TransactionTypeCode});
            }
            return {before, after: atomic ? toIssueRow(op, op.fields) : ordinaryAfter, ordinaryAfter, atomicFallback, draft, operationKeys};
        });
    }

    return {getBulkContextExcluding, resolveOps, opToTxFields, deriveStatus, followedFields, syncFollowers, opToTxLikeForForm, findSavedRow, parentChargesMissing, buildOpsIndexMap, captureIssueSnapshot};
}
