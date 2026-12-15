/**
 * The duplicates of the import wizard: the groups the detector found, the resolver (which copy of each group is kept, the
 * file priority, the folds of the panel) and the recheck of the report against the database. The wizard keeps the merged
 * rows, the brokers and the steps; this module keeps what the resolver and its recheck hold, and the functions that
 * change it.
 *
 * The rows are the wizard's: they come in as a getter and a setter, because the resolver marks them in place and the
 * recheck replaces them. Everything else is read through closures at every call.
 */
import {zodiosApi} from '$lib/api';
import {getClientSessionGeneration, isClientSessionCurrent} from '$lib/stores/app/clientSession';
import {extractErrorMessage} from '$lib/utils/trySave';
import {getTypeRule} from '$lib/features/transactions/transactionTypeStore';
import type {BrimDuplicateMatch} from '$lib/types/files';
import type {TransactionCreateItem} from '$lib/types';
import {buildDuplicateRecheckPayload} from '$lib/features/transactions/import/duplicateRecheckPayload';
import {type DuplicateStatus, type DuplicateTier, type DedupKey, type DuplicateGroup, type MergedTx, type AssetResolution} from '$lib/features/transactions/import/importTypes';
import {buildDedupKey, buildDuplicateGroups, dedupKeysMatch, pendingDuplicateStatusFor, rowAfterRecheck} from '$lib/features/transactions/import/importDedup';
import {groupPartitions as groupPartitionsPure, defaultKeeperIndices as defaultKeeperIndicesPure, resolverSelectionFor as resolverSelectionForPure, carryResolverChoices, type GroupPartition, type ResolverChoices} from '$lib/features/transactions/import/importDuplicateResolver';
import type {ParsedFileResult} from './wizardTypes';

export interface DuplicatesStateDeps {
    /** Whether the wizard is open: a recheck that outlives the wizard is dropped. */
    open: () => boolean;
    /** The wizard's data epoch: a recheck started before a reset is dropped. */
    wizardDataEpoch: () => number;
    mergedTransactions: () => MergedTx[];
    setMergedTransactions: (rows: MergedTx[]) => void;
    parseResults: () => ParsedFileResult[];
    assetResolutions: () => AssetResolution[];
    brokers: () => ReadonlyArray<{id: number; opened_at?: string | null}>;
    pendingCreateTransactions: () => TransactionCreateItem[];
    pendingDeleteTxIds: () => number[];
    isBeforeHistory: (mt: MergedTx) => boolean;
}

export function createDuplicatesState({open, wizardDataEpoch, mergedTransactions, setMergedTransactions, parseResults, assetResolutions, brokers, pendingCreateTransactions, pendingDeleteTxIds, isBeforeHistory}: DuplicatesStateDeps) {
    let duplicateGroups = $state<DuplicateGroup[]>([]);
    let duplicateFilePriorityIds = $state<string[]>([]);
    let duplicateResolverTouchedKeys = $state<Set<string>>(new Set());
    let duplicateResolverSelections = $state<Record<number, boolean>>({});
    let expandedDuplicateGroupKeys = $state<Set<string>>(new Set());
    let duplicateResolverCollapsed = $state(false);
    /** Width of the file-priority column, dragged by the user (desktop only). */
    let duplicatePriorityWidth = $state(280);
    /** Tier sub-panels inside the resolver — both start folded (see `resolverTierPanels`). */
    let expandedDuplicateTiers = $state<Set<DuplicateTier>>(new Set());
    let duplicateRecheckRunning = $state(false);
    let duplicateRecheckError = $state<string | null>(null);
    /** True once the duplicate report has been recomputed on the corrected transactions. */
    let duplicateRecheckDone = $state(false);
    /** The request in flight: a newer one, or an `invalidate()`, makes the older answer stale. */
    let duplicateRequestEpoch = 0;

    /** The groups and what the user decided on them: what a fresh parse or a reset throws away. */
    function clearReview() {
        duplicateGroups = [];
        duplicateFilePriorityIds = [];
        duplicateResolverTouchedKeys = new Set();
        duplicateResolverSelections = {};
        expandedDuplicateGroupKeys = new Set();
    }

    /** The recheck's verdict is no longer current; `running` also clears the in-flight flag (a full reset). */
    function clearRecheck({running = false}: {running?: boolean} = {}) {
        if (running) duplicateRecheckRunning = false;
        duplicateRecheckDone = false;
        duplicateRecheckError = null;
    }

    /** Any recheck in flight is stale: its answer is dropped. */
    function invalidate() {
        duplicateRequestEpoch += 1;
        duplicateRecheckRunning = false;
    }

    function syncDuplicateFilePriority() {
        const ids = parseResults()
            .filter((r) => r.status === 'done')
            .map((r) => r.fileId);
        const known = new Set(ids);
        duplicateFilePriorityIds = [...duplicateFilePriorityIds.filter((id) => known.has(id)), ...ids.filter((id) => !duplicateFilePriorityIds.includes(id))];
    }

    function groupPartitions(group: DuplicateGroup, txArr: MergedTx[] = mergedTransactions()): GroupPartition[] {
        return groupPartitionsPure(group, txArr, duplicateFilePriorityIds);
    }

    function defaultKeeperIndices(group: DuplicateGroup, txArr: MergedTx[] = mergedTransactions()): Set<number> {
        return defaultKeeperIndicesPure(group, txArr, duplicateFilePriorityIds);
    }

    function resolverHasManualChoice(group: DuplicateGroup): boolean {
        return duplicateResolverTouchedKeys.has(group.key);
    }

    function resolverSelectionFor(group: DuplicateGroup, rowIndex: number, txArr: MergedTx[] = mergedTransactions()): boolean {
        return resolverSelectionForPure(group, rowIndex, txArr, duplicateFilePriorityIds, resolverHasManualChoice(group), duplicateResolverSelections);
    }

    function applyDuplicateResolverChoice(group: DuplicateGroup, rowIndex: number, selected: boolean) {
        const next = {...duplicateResolverSelections};
        for (const idx of group.memberIndices) {
            next[idx] = resolverSelectionFor(group, idx);
        }
        next[rowIndex] = selected;
        duplicateResolverSelections = next;
        duplicateResolverTouchedKeys = new Set(duplicateResolverTouchedKeys).add(group.key);
        reapplyResolverGroups();
    }

    function resetDuplicateResolverChoice(group: DuplicateGroup) {
        const next = {...duplicateResolverSelections};
        for (const idx of group.memberIndices) delete next[idx];
        duplicateResolverSelections = next;
        const touched = new Set(duplicateResolverTouchedKeys);
        touched.delete(group.key);
        duplicateResolverTouchedKeys = touched;
        reapplyResolverGroups();
    }

    /**
     * Re-apply in-batch duplicate resolution to the already-merged rows after a resolver change
     * (checkbox, reset, priority reorder) so step 3 (member table) and step 4 stay live. Mutates
     * MergedTx in place, then reassigns the array to trigger Svelte reactivity.
     */
    function reapplyResolverGroups() {
        if (mergedTransactions().length === 0 || duplicateGroups.length === 0) return;
        applyPendingDuplicateGroups(mergedTransactions(), duplicateGroups);
        setMergedTransactions([...mergedTransactions()]);
    }

    function applyPendingDuplicateGroups(txArr: MergedTx[], groups: DuplicateGroup[]) {
        for (const group of groups) {
            const partitions = groupPartitions(group, txArr);
            const primaryIndices = new Set(partitions.map((p) => p.primaryIndex));
            for (const idx of group.memberIndices) {
                const mt = txArr.find((row) => row.index === idx);
                if (!mt) continue;
                const isPrimary = primaryIndices.has(idx);
                mt.selected = resolverSelectionFor(group, idx, txArr);
                mt.dupGroupKey = group.key;
                mt.dupTier = group.tier;
                mt.isDupKeeper = isPrimary;
                // The primary keeps its own vs-existing status; every secondary shares its
                // partition's description+key, so it is an exact in-batch duplicate.
                if (!isPrimary) mt.duplicateStatus = 'pending_duplicate';
            }
        }
    }

    /**
     * Record which rows match one of the bulk editor's unsaved rows. Runs before the cross-file
     * resolver, which must know that verdict: a copy the editor already holds is never the one a
     * group keeps by default. `markPendingBulkDuplicates` then shows the verdict on the row.
     */
    function detectPendingBulkDuplicates(txArr: MergedTx[], assetMap: Map<number, AssetResolution>) {
        const pending = pendingCreateTransactions()
            .map((tx) => ({tx, key: buildDedupKey(tx, assetMap)}))
            .filter((entry): entry is {tx: TransactionCreateItem; key: DedupKey} => entry.key !== null);
        for (const mt of txArr) {
            const key = buildDedupKey(mt.tx, assetMap);
            if (!key) continue;
            const match = pending.find((entry) => dedupKeysMatch(key, entry.key));
            if (!match) continue;
            mt.pendingMatchStatus = pendingDuplicateStatusFor(mt.tx, match.tx);
            mt.dupPendingMatch = match.tx;
        }
    }

    function markPendingBulkDuplicates(txArr: MergedTx[]) {
        for (const mt of txArr) {
            if (!mt.pendingMatchStatus || !mt.dupPendingMatch) continue;
            mt.duplicateStatus = mt.pendingMatchStatus;
            // Inside a cross-file group the resolver has already chosen knowing this verdict: a
            // firm match was never kept, and the copy it shows stays listed, as with a database
            // twin. Only the badge changes here, so a first pass and a re-apply agree.
            if (mt.dupGroupKey != null) continue;
            mt.selected = mt.duplicateStatus === 'pending_possible_duplicate';
            mt.isDupKeeper = false;
        }
    }

    /**
     * Turns a per-row duplicate verdict into resolver groups and folds the panel sensibly.
     *
     * With the previous report, the user's resolver choices are carried over to the groups they
     * already arbitrated in the same form; the groups they have not are returned as changed.
     */
    function rebuildDuplicateGroups(txArr: MergedTx[], assetMap: Map<number, AssetResolution>, previous?: {groups: DuplicateGroup[]; rows: MergedTx[]; choices: ResolverChoices}): DuplicateGroup[] {
        // The editor verdict first: the resolver below reads it to choose the keepers.
        detectPendingBulkDuplicates(txArr, assetMap);
        const groups = buildDuplicateGroups(
            txArr.filter((mt) => !isBeforeHistory(mt)),
            assetMap,
        );
        duplicateGroups = groups;
        let changed: DuplicateGroup[] = [];
        if (previous) {
            // Before the resolver runs below: it reads these choices for every group member.
            const carried = carryResolverChoices(previous.groups, previous.choices, groups, {previousRows: previous.rows, nextRows: txArr});
            duplicateResolverTouchedKeys = carried.touchedKeys;
            duplicateResolverSelections = carried.selections;
            changed = carried.changed;
        }
        // Nothing partial to arbitrate ⇒ every group is a total overlap, which the resolver
        // already keeps one copy of. The panel stays available but folded, with a badge that
        // says so — showing an open resolver full of decisions that need no decision buries
        // the cases that do.
        duplicateResolverCollapsed = !groups.some((g) => g.tier === 'probable');
        expandedDuplicateTiers = new Set<DuplicateTier>();
        applyPendingDuplicateGroups(txArr, groups);
        markPendingBulkDuplicates(txArr);
        return changed;
    }

    /**
     * Recomputes the duplicate verdict against the database using the transactions as they
     * stand now — corrections applied, fake asset ids replaced by the user's choices.
     *
     * The report returned by `/parse` answers the question "does the plugin's raw reading of
     * this file already exist?". After the user fixes a row that the plugin misread, that is
     * no longer the question being asked, so the answer is re-requested rather than reused.
     *
     * The resolver choices survive the recheck on the groups the user already arbitrated in
     * the same form. Returns the groups they have not — new, or changed — which is empty when
     * the recheck did not complete.
     */
    async function refreshDuplicateReport(preserveSelection = false): Promise<DuplicateGroup[]> {
        const request = ++duplicateRequestEpoch;
        const context = wizardDataEpoch();
        const session = getClientSessionGeneration();
        const mappingKey = JSON.stringify(assetResolutions().map((resolution) => [resolution.fakeAssetId, resolution.resolvedAssetId]));
        const current = () => open() && request === duplicateRequestEpoch && context === wizardDataEpoch() && isClientSessionCurrent(session) && mappingKey === JSON.stringify(assetResolutions().map((resolution) => [resolution.fakeAssetId, resolution.resolvedAssetId]));
        duplicateRecheckError = null;
        if (mergedTransactions().length === 0) {
            duplicateGroups = [];
            return [];
        }

        // Duplicate detection is scoped to one broker, and an import can span several.
        const byBroker = new Map<number, MergedTx[]>();
        for (const m of mergedTransactions()) {
            const brokerId = parseResults().find((r) => r.fileId === m.sourceFileId)?.brokerId;
            if (typeof brokerId !== 'number') continue;
            const list = byBroker.get(brokerId) ?? [];
            list.push(m);
            byBroker.set(brokerId, list);
        }
        if (byBroker.size === 0) return [];

        const resolvedByFakeId = new Map<number, number>();
        for (const res of assetResolutions()) {
            if (typeof res.resolvedAssetId === 'number') resolvedByFakeId.set(res.fakeAssetId, res.resolvedAssetId);
        }

        duplicateRecheckRunning = true;
        const verdict = new Map<number, {status: DuplicateStatus; matches: BrimDuplicateMatch[]}>();
        try {
            for (const [brokerId, rows] of byBroker) {
                // A row whose instrument is still unresolved is left out of the question
                // entirely — see `buildDuplicateRecheckPayload` for why.
                const asked = buildDuplicateRecheckPayload(rows, resolvedByFakeId, (t) => getTypeRule(t).assetField);
                if (asked.length === 0) continue;
                const report = await zodiosApi.check_duplicates_api_v1_brokers_import_duplicates_post({
                    broker_id: brokerId,
                    transactions: asked.map(({clone}) => clone) as never,
                });
                if (!current()) return [];
                const pendingDeleteSet = new Set(pendingDeleteTxIds());
                const record = (entries: unknown[], status: DuplicateStatus) => {
                    for (const raw of entries as Array<{tx_row_index: number; tx_existing_matches?: BrimDuplicateMatch[]}>) {
                        const all = raw.tx_existing_matches ?? [];
                        const surviving = all.filter((mm) => !pendingDeleteSet.has(mm.existing_tx_id));
                        // Every DB match is queued for deletion ⇒ nothing left to collide with.
                        if (all.length > 0 && surviving.length === 0) continue;
                        const row = asked[raw.tx_row_index]?.row;
                        if (row) verdict.set(row.index, {status, matches: surviving});
                    }
                };
                record(report.tx_likely_duplicates ?? [], 'likely');
                record(report.tx_possible_duplicates ?? [], 'possible');
            }
        } catch (e) {
            if (!current()) return [];
            // A failed re-check must not silently fall back to the stale verdict: say so and
            // keep what we have, so the user can still arbitrate manually.
            duplicateRecheckError = extractErrorMessage(e);
            duplicateRecheckRunning = false;
            return [];
        } finally {
            if (request === duplicateRequestEpoch) duplicateRecheckRunning = false;
        }
        if (!current()) return [];

        const assetMap = new Map<number, AssetResolution>(assetResolutions().map((r) => [r.fakeAssetId, r]));
        const txArr = mergedTransactions().map((m) => {
            // Rows predating the broker's opening date stay out either way.
            const openedAt = brokers().find((b) => b.id === parseResults().find((r) => r.fileId === m.sourceFileId)?.brokerId)?.opened_at ?? null;
            const beforeOpening = openedAt != null && String(m.tx.date ?? '') !== '' && String(m.tx.date ?? '') < openedAt;
            return rowAfterRecheck(m, verdict.get(m.index), {beforeOpening, preserveSelection});
        });

        const previous = {groups: duplicateGroups, rows: mergedTransactions(), choices: {touchedKeys: duplicateResolverTouchedKeys, selections: duplicateResolverSelections}};
        expandedDuplicateGroupKeys = new Set();
        const changed = rebuildDuplicateGroups(txArr, assetMap, previous);
        setMergedTransactions(txArr);
        duplicateRecheckDone = true;
        return changed;
    }

    function startPriorityResize(ev: PointerEvent) {
        ev.preventDefault();
        const startX = ev.clientX;
        const startWidth = duplicatePriorityWidth;
        const onMove = (m: PointerEvent) => {
            duplicatePriorityWidth = Math.min(560, Math.max(180, startWidth + (m.clientX - startX)));
        };
        const onUp = () => {
            window.removeEventListener('pointermove', onMove);
            window.removeEventListener('pointerup', onUp);
        };
        window.addEventListener('pointermove', onMove);
        window.addEventListener('pointerup', onUp);
    }

    function toggleDuplicateGroup(groupKey: string) {
        const next = new Set(expandedDuplicateGroupKeys);
        if (next.has(groupKey)) next.delete(groupKey);
        else next.add(groupKey);
        expandedDuplicateGroupKeys = next;
    }

    function toggleDuplicateTier(tier: DuplicateTier) {
        const next = new Set(expandedDuplicateTiers);
        if (next.has(tier)) next.delete(tier);
        else next.add(tier);
        expandedDuplicateTiers = next;
    }

    /**
     * Drop every manual resolver choice so keepers recompute from the current file priority.
     * Step-3 member checkboxes read `resolverSelectionFor` live; step-4 recomputes on entry.
     */
    function recalcResolverDefaults() {
        duplicateResolverTouchedKeys = new Set();
        duplicateResolverSelections = {};
        reapplyResolverGroups();
    }

    /** Members of a duplicate group as MergedTx rows, in group order. */
    function resolverGroupMembers(group: DuplicateGroup): MergedTx[] {
        return group.memberIndices.map((idx) => mergedTransactions().find((mt) => mt.index === idx)).filter((mt): mt is MergedTx => mt !== undefined);
    }

    /** Apply a "keep which" choice from the compare modal back to the resolver selection. */
    function applyLotCompareKeep(group: DuplicateGroup, keptIds: string[]) {
        const keep = new Set(keptIds);
        const next = {...duplicateResolverSelections};
        for (const idx of group.memberIndices) {
            next[idx] = keep.has(String(idx));
        }
        duplicateResolverSelections = next;
        duplicateResolverTouchedKeys = new Set(duplicateResolverTouchedKeys).add(group.key);
        reapplyResolverGroups();
    }

    return {
        get duplicateGroups() {
            return duplicateGroups;
        },
        get duplicateFilePriorityIds() {
            return duplicateFilePriorityIds;
        },
        set duplicateFilePriorityIds(value: string[]) {
            duplicateFilePriorityIds = value;
        },
        get duplicateResolverCollapsed() {
            return duplicateResolverCollapsed;
        },
        set duplicateResolverCollapsed(value: boolean) {
            duplicateResolverCollapsed = value;
        },
        get duplicatePriorityWidth() {
            return duplicatePriorityWidth;
        },
        get expandedDuplicateGroupKeys() {
            return expandedDuplicateGroupKeys;
        },
        get expandedDuplicateTiers() {
            return expandedDuplicateTiers;
        },
        get duplicateRecheckRunning() {
            return duplicateRecheckRunning;
        },
        get duplicateRecheckError() {
            return duplicateRecheckError;
        },
        get duplicateRecheckDone() {
            return duplicateRecheckDone;
        },
        set duplicateRecheckDone(value: boolean) {
            duplicateRecheckDone = value;
        },
        clearReview,
        clearRecheck,
        invalidate,
        syncDuplicateFilePriority,
        groupPartitions,
        defaultKeeperIndices,
        resolverHasManualChoice,
        resolverSelectionFor,
        applyDuplicateResolverChoice,
        resetDuplicateResolverChoice,
        reapplyResolverGroups,
        applyPendingDuplicateGroups,
        rebuildDuplicateGroups,
        refreshDuplicateReport,
        startPriorityResize,
        toggleDuplicateGroup,
        toggleDuplicateTier,
        recalcResolverDefaults,
        resolverGroupMembers,
        applyLotCompareKeep,
    };
}
