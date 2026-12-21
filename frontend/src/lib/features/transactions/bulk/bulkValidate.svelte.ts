/**
 * bulkValidate.svelte.ts — the Bulk editor's validation (1.5, FS-E10b, moved out of `TransactionBulkModal` unchanged):
 * the validate scheduler (a dry run of what «Save all» would send, automatic up to `AUTO_VALIDATE_THRESHOLD` rows), the
 * issues it reports held against the rows they were computed on (`applyIssueSnapshot`), the WAC values and the events it
 * brings back, and the sync of the FX rates a WAC is missing.
 *
 * The state stays the editor's, which draws it: `ctx` reads and writes it through getters and setters.
 */
import {get} from 'svelte/store';
import {_ as t} from '$lib/i18n';
import {zodiosApi} from '$lib/api';
import {toasts} from '$lib/stores/app/toastStore.svelte';
import {todayIso} from '$lib/utils/dateOnly';
import {padSyncRange, pairSlug} from '$lib/utils/sync/syncRange';
import {asFxSyncBusy, fxSyncBusyText, guardedFxSync} from '$lib/features/fx/fxSyncGuard.svelte';
import {isDraftReadyForValidation} from '$lib/features/transactions/transactionTypeStore';
import {createValidateScheduler} from '$lib/features/transactions/useValidateScheduler.svelte';
import {validateTransactions} from '$lib/features/transactions/txCommitApi';
import {buildBatchPayload, upgradeAutoToDetail} from '$lib/features/transactions/txPayloadHelpers';
import type {WacMissingPair} from '$lib/features/transactions/wac/missingPairDays';
import {settleBulkIssueSnapshot, type BulkBatchResult, type BulkIssueRow, type BulkIssueSnapshotEntry, type BulkOperationIndex, type IdentifiedBulkOp} from './bulkDisplay';
import type {ValidationIssue} from '../types';
import type {PendingOp, WacResultEntry} from './txBulkTypes';
import type {PendingPromote, PendingSplit} from './bulkRowActions.svelte';

/** Above this many rows the editor validates only on «Validate now». */
export const AUTO_VALIDATE_THRESHOLD = 50;

export type EventCacheEntry = {type: string; date: string; amount: string; code: string; notes: string | null};

/** What the validation reads and writes of the editor. */
export interface BulkValidateContext {
    ops: PendingOp[];
    issues: ValidationIssue[];
    lastValidatedDraftKey: string;
    issuesDismissed: boolean;
    pendingTxIds: Set<number>;
    wacResults: Map<string, WacResultEntry>;
    eventCache: Map<number, EventCacheEntry>;
    lastOpsIndexMap: BulkOperationIndex;
    lastIssueRows: BulkIssueRow[];
    lastBalanceRows: BulkIssueRow[];
    lastIssueDraftKey: string;
    activeIssue: ValidationIssue | null;
    syncFxLoading: boolean;
    readonly lastDraftKey: string;
    readonly pendingSplits: PendingSplit[];
    readonly pendingPromotes: PendingPromote[];
    readonly fieldIssues: ValidationIssue[];
    deriveStatus(op: PendingOp): 'new' | 'edited' | 'original' | 'delete';
    getPartnerOp(mainTempId: string): PendingOp | undefined;
    resolveOps(opts?: {excludeTempId?: string | null; splitTxIds?: Set<number>; promoteTxIds?: Set<number>}): IdentifiedBulkOp[];
    buildOpsIndexMap(resolved: IdentifiedBulkOp[]): BulkOperationIndex;
    captureIssueSnapshot(resolved: IdentifiedBulkOp[], indexMap: BulkOperationIndex): BulkIssueSnapshotEntry[];
    jumpToFirstAutoCostRefusal(): void;
}

export function createBulkValidate(ctx: BulkValidateContext) {
    const {deriveStatus, getPartnerOp, resolveOps, buildOpsIndexMap, captureIssueSnapshot, jumpToFirstAutoCostRefusal} = ctx;
    const tr = (key: string, options?: Record<string, unknown>): string => get(t)(key, options);

    function applyIssueSnapshot(snapshot: BulkIssueSnapshotEntry[], indexMap: BulkOperationIndex, rawResponse: unknown, sentKey: string) {
        ctx.lastOpsIndexMap = indexMap;
        ctx.lastIssueRows = snapshot.map((entry) => entry.draft);
        const results = (rawResponse as {results?: BulkBatchResult[]} | null)?.results ?? [];
        ctx.lastBalanceRows = settleBulkIssueSnapshot(snapshot, results);
        ctx.lastIssueDraftKey = sentKey;
        ctx.activeIssue = null;
    }

    const scheduler = createValidateScheduler({
        enabled: () =>
            ctx.ops.length > 0 &&
            ctx.ops.length <= AUTO_VALIDATE_THRESHOLD &&
            ctx.ops.some((d) => {
                if (deriveStatus(d) === 'delete') return false;
                if (!isDraftReadyForValidation(d.fields as any)) return false;
                // W3-fix: for paired ops, partner must also be ready (unless inaccessible)
                const pOp = getPartnerOp(d.tempId);
                if (pOp && !(pOp as any).inaccessible && !isDraftReadyForValidation(pOp.fields as any)) return false;
                return true;
            }),
        draftKey: () => ctx.lastDraftKey,
        validateFn: async (reason) => {
            if (ctx.ops.length === 0) {
                ctx.issues = [];
                ctx.lastValidatedDraftKey = ctx.lastDraftKey;
                ctx.issuesDismissed = false;
                return {issuesCount: 0};
            }
            const splitTxIds = new Set(ctx.pendingSplits.flatMap((s) => [s.id_a, s.id_b]));
            // Resolve the same CUD and atomic commands as commit: indices and balance
            // groups must describe the ledger that Save will actually submit.
            const promoteTxIds = new Set(ctx.pendingPromotes.flatMap((p) => [p.id_a, p.id_b].filter(Boolean) as number[]));
            const resolved = resolveOps({splitTxIds, promoteTxIds});
            const payload = buildBatchPayload({
                ops: resolved,
                splits: ctx.pendingSplits.length > 0 ? ctx.pendingSplits.map((s) => ({id_a: s.id_a, id_b: s.id_b})) : undefined,
                promotes: ctx.pendingPromotes.length > 0 ? ctx.pendingPromotes : undefined,
            });
            upgradeAutoToDetail(payload);
            const sentKey = ctx.lastDraftKey;
            const opsMap = buildOpsIndexMap(resolved);
            const issueSnapshot = captureIssueSnapshot(resolved, opsMap);
            const result = await validateTransactions(payload, {fallback: tr('transactions.bulk.saveFailed')});
            // A response that lands after the draft moved on describes a state
            // that no longer exists: applying it overwrites fresher numbers
            // (a WAC cell falling back to its "…" placeholder is the visible
            // symptom). The change that moved the key already armed a newer
            // run, so dropping this one loses nothing.
            if (ctx.lastDraftKey !== sentKey) return {issuesCount: ctx.issues.length};
            if (result.networkError) {
                ctx.issues = [{operation: 'create', index: -1, error: result.networkError}];
            } else {
                ctx.issues = result.issues as unknown as ValidationIssue[];
            }
            ctx.lastValidatedDraftKey = sentKey;
            ctx.issuesDismissed = false;
            applyIssueSnapshot(issueSnapshot, opsMap, result.rawResponse, sentKey);
            // Q-J57-4: an explicit validation (⚡, the import hand-over) leads to the first row refused for an Auto cost;
            // the background ones never move the grid under the user's hands.
            if (reason === 'manual') jumpToFirstAutoCostRefusal();

            // ── Phase C: extract wac_results from validate response ──
            const rawResp = result.rawResponse as Record<string, unknown> | null;

            // Always update pendingTxIds from results (even without WAC data)
            const rawResults = (rawResp?.results as Array<{ids?: number[]; operation?: string; status?: string}> | null) ?? [];
            const pendingIdOps = new Map<number, string>();
            for (const r of rawResults) {
                if (r.status !== 'success') continue;
                for (const id of r.ids ?? []) pendingIdOps.set(id, r.operation ?? 'create');
            }
            if (pendingIdOps.size > 0) ctx.pendingTxIds = new Set(pendingIdOps.keys());

            const rawWacResults = (rawResp?.wac_results as Array<Record<string, unknown>> | null | undefined) ?? null;
            if (rawWacResults && rawWacResults.length > 0) {
                // Map wac_results to tempIds using the opsMap
                const nextMap = new Map<string, WacResultEntry>();
                for (const wr of rawWacResults) {
                    const op = wr.operation as string | null;
                    const idx = wr.index as number | null;
                    if (op == null || idx == null) continue;
                    const key = `${op}:${idx}`;
                    const tempId = opsMap.get(key)?.[0];
                    if (!tempId) continue;
                    const wacVal = (wr.wac as {code: string; amount: string} | null) ?? null;
                    // Annotate qualifying_txs entries that belong to this batch (pending)
                    const rawQtxs = (wr.wac_qualifying_txs as Array<Record<string, any>>) ?? [];
                    const qualifyingTxs =
                        pendingIdOps.size > 0
                            ? rawQtxs.map((q) => {
                                  if (q.tx_id == null) return q;
                                  const pendingOp = pendingIdOps.get(q.tx_id);
                                  return pendingOp ? {...q, is_pending: true, pending_op: pendingOp} : q;
                              })
                            : rawQtxs;
                    const cacheEntry: WacResultEntry = {
                        wac: wacVal,
                        qualifying_txs: qualifyingTxs,
                        missing_pairs: (wr.wac_missing_pairs as WacMissingPair[]) ?? [],
                    };
                    nextMap.set(tempId, cacheEntry);
                    // Write WAC value + cache into the op's fields for cell display (with equality guard)
                    const opObj = ctx.ops.find((o) => o.tempId === tempId);
                    if (opObj) {
                        const needsValueUpdate = wacVal && opObj.fields.cost_basis_mode === 'auto' && (!opObj.fields.cost_basis_override || opObj.fields.cost_basis_override.code !== wacVal.code || opObj.fields.cost_basis_override.amount !== wacVal.amount);
                        const needsCacheUpdate = true; // always update cache with latest result
                        if (needsValueUpdate || needsCacheUpdate) {
                            const mainTempId = opObj.pairedWith; // sender's tempId (receiver points to sender)
                            ctx.ops = ctx.ops.map((o) => {
                                if (o.tempId === tempId) {
                                    const updated = {...o, _wacCache: cacheEntry};
                                    if (needsValueUpdate && wacVal) {
                                        updated.fields = {...o.fields, cost_basis_override: {code: wacVal.code, amount: wacVal.amount}};
                                    }
                                    return updated;
                                }
                                if (mainTempId && o.tempId === mainTempId) {
                                    // Sender: new reference to force DataTable cell re-render
                                    return {...o};
                                }
                                return o;
                            });
                        }
                    }
                }
                ctx.wacResults = nextMap;
            } else {
                // No WAC results — clear (might have been cleared by backend due to pydantic errors)
                if (ctx.wacResults.size > 0) ctx.wacResults = new Map();
            }

            // ── Fetch event cache for rich cell rendering ──
            const eventIdsToFetch = [...new Set(ctx.ops.map((o) => o.fields.asset_event_id).filter((id): id is number => id != null && !ctx.eventCache.has(id)))];
            if (eventIdsToFetch.length > 0) {
                try {
                    const resp = await zodiosApi.get('/api/v1/assets/events', {queries: {ids: eventIdsToFetch}});
                    const nextCache = new Map(ctx.eventCache);
                    for (const item of resp.items ?? []) {
                        for (const ev of item.events ?? []) {
                            const val = ev.value as {code: string; amount: string};
                            nextCache.set(ev.id, {type: ev.type, date: ev.date, amount: val.amount, code: val.code, notes: (ev as any).notes ?? null});
                        }
                    }
                    ctx.eventCache = nextCache;
                } catch {
                    // Non-blocking: cell falls back to #ID
                }
            }

            return {issuesCount: ctx.issues.length};
        },
    });

    /** Sync FX rates for missing pairs referenced in issues, then re-validate. */
    async function handleSyncFx() {
        const fxIssues = ctx.fieldIssues.filter((i) => i.code === 'wacFxUnavailable');
        if (fxIssues.length === 0) return;
        // Collect all unique pairs and date ranges
        const allPairs = [...new Set(fxIssues.flatMap((i) => (i.params?.pairs as string[]) ?? []))];
        if (allPairs.length === 0) return;
        // Gather dates from ops linked to these issues
        const dates: string[] = [];
        for (const issue of fxIssues) {
            const key = `${issue.operation}:${issue.index}`;
            const tempId = ctx.lastOpsIndexMap.get(key)?.[0];
            const op = tempId ? ctx.ops.find((o) => o.tempId === tempId) : null;
            if (op?.fields.date) dates.push(op.fields.date);
        }
        const sortedDates = dates.sort();
        const minDate = sortedDates[0] ?? todayIso();
        const maxDate = sortedDates[sortedDates.length - 1] ?? minDate;
        // A week either side, never past today: the server refuses a sync that ends in the future.
        const {start, end} = padSyncRange({start: minDate, end: maxDate});
        // The sync's own spelling of a pair: "USD/EUR" → "EUR-USD", alphabetical.
        const pairs = [...new Set(allPairs.map(pairSlug).filter((pair): pair is string => pair !== null))];
        ctx.syncFxLoading = true;
        try {
            await guardedFxSync(pairs, () => zodiosApi.post('/api/v1/fx/currencies/sync', {pairs, start, end}));
            toasts.success(tr('transactions.wac.syncSuccess') || 'FX rates synced');
            scheduler.trigger('change');
        } catch (error) {
            // One sync per pair at a time (81 U35): a pair already syncing is said as that, not as a failure.
            const busy = asFxSyncBusy(error);
            if (busy) toasts.warning(fxSyncBusyText(get(t), busy));
            else toasts.error(tr('transactions.wac.syncFailed') || 'Failed to sync FX rates');
        } finally {
            ctx.syncFxLoading = false;
        }
    }

    return {scheduler, applyIssueSnapshot, handleSyncFx};
}
