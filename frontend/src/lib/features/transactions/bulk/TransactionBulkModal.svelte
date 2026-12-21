<!--
  TransactionBulkModal.svelte — Unified bulk editor for transactions.

  Built on top of `DataTable.svelte`. Each visible row is a `PendingOp`:
  - op='create' → new draft, committed as CREATE
  - op='edit' + markedDelete=false → DB row (skipped if unchanged, UPDATE if edited)
  - op='edit' + markedDelete=true → DB row marked for deletion, committed as DELETE

  Status is DERIVED by `deriveStatus()` (`bulkPayloads.ts`) — never set manually:
  - 'new' = op='create'
  - 'original' = op='edit', fields unchanged vs txStore
  - 'edited' = op='edit', fields differ from txStore
  - 'delete' = op='edit' + markedDelete

  Originals are NEVER copied — `txStoreGet(op.txId)` is the single source of truth.

  Validation: 100% server-side via POST /transactions/validate. Auto-validate
  is debounced (1 s) + idle-fire (60 s) when N ≤ 50; above that threshold only
  the manual `⚡ Validate now` button works (toolbar shows ⓘ hint).

  Commit: POST /transactions/commit with creates + updates + deletes. On
  `committed=false` the modal stays open with a persistent banner.

  Architecture: Plan C3 — PendingOp refactor (2026-05-11).
-->
<script lang="ts">
    import {transactionTypeName} from '$lib/features/transactions/transactionTypeName';
    import {todayIso} from '$lib/utils/dateOnly';
    import {translateOr} from '$lib/utils/core/translateOr';
    import {onDestroy, tick, untrack} from 'svelte';
    import {_ as t} from '$lib/i18n';
    import {currentLanguage} from '$lib/stores/app/language';
    import {X, Plus, Check, Save, Upload, ChevronDown, ChevronRight, Zap} from 'lucide-svelte';

    import ModalBase from '$lib/components/ui/modals/ModalBase.svelte';
    import Button from '$lib/components/ui/button/Button.svelte';
    import CloseButton from '$lib/components/ui/button/CloseButton.svelte';
    import InfoBanner from '$lib/components/ui/feedback/InfoBanner.svelte';
    import BrimEvidenceTable from '$lib/features/transactions/import/BrimEvidenceTable.svelte';
    import {initialCostBasisMode, remainingTodos, withoutPossibleSplit, possibleSplitEntries as buildSplitEntries, rewardFillCandidates, applyRewardFill, type PossibleSplitEntry, type RewardFillAnswer, type RewardFillCounts} from './bulkTodos';
    import {fetchRewardValues} from '$lib/features/transactions/form/rewardValue';
    import {isPreFloorDateTodo, preFloorEntries as buildPreFloorEntries} from '$lib/features/transactions/preFloorDate';
    import EventCreateMiniModal from '../events/EventCreateMiniModal.svelte';
    import {resolveBrimTodoMessage} from '$lib/features/transactions/resolveBrimNotice';
    import Tooltip from '$lib/components/ui/feedback/Tooltip.svelte';
    import TransactionResultBanner from './TransactionResultBanner.svelte';
    import DataTable from '$lib/components/table/DataTable.svelte';
    import ColumnVisibilityToggle from '$lib/components/table/ColumnVisibilityToggle.svelte';

    import type {ColumnDef, CellContent} from '$lib/components/table/types';
    import {zodiosApi} from '$lib/api';
    import {ensureAssetsLoaded, getAssetInfo, getAllAssets} from '$lib/stores/reference/assetStore';
    import {ensureBrokersLoaded, getAccessibleBrokers, getEditableBrokers, brokerStoreVersion, type BrokerInfo} from '$lib/stores/reference/brokerStore';
    import {getBrokerIconHtmlById} from '$lib/utils/broker/brokerHelpers';
    import {ensureCurrenciesLoaded} from '$lib/stores/reference/currencyStore';
    import {type TransactionTypeCode, getTypeRule, ensureTypesLoaded, isTypesLoaded, getTransactionTypeIconUrl} from '$lib/features/transactions/transactionTypeStore';
    import PromoteMergeModal from './PromoteMergeModal.svelte';
    import {commitTransactions} from '$lib/features/transactions/txCommitApi';
    import {buildCreatePayload, buildBatchPayload, diffDualItem, applySignRules, type ImportTodo} from '$lib/features/transactions/txPayloadHelpers';
    import {buildBulkRowLabels, createBulkDateComparator, firstAutoCostRefusalRowId, isBulkBalanceIssue, resolveBulkIssueRows, type BulkIssueRow, type BulkOperationIndex} from '$lib/features/transactions/bulk/bulkDisplay';
    import {escapeHtml} from '$lib/utils/core/escapeHtml';
    import {resolveIssueMessage, type ResolverContext} from '$lib/features/transactions/resolveValidationMessage';
    import {sanitizeHtml} from '$lib/utils/core/sanitizeHtml';
    import {generateUUID} from '$lib/utils/core/uuid';
    import {formatCurrencyCodeHtml} from '$lib/utils/currency/currencyFormat';
    import TransactionFormModal from '../form/TransactionFormModal.svelte';
    import TransactionPickerModal from './TransactionPickerModal.svelte';
    import ImportWizardModal from '../import/ImportWizardModal.svelte';
    import {txStoreGet, txStoreCount, txStoreAddExtras} from '$lib/features/transactions/txStore.svelte';
    import {adoptCharges, foldBulkCharges, isUnderParent, rowAnchor, linkedChargesOf, bulkLinkSelection, bulkChargeCandidates, bulkParentCandidates, type BulkChargeProbe, newGroupOf, lostCharges, savedGroupInBulk} from './bulkCharges';
    import {postSplitType} from './splitTypes';
    import {txRowRef} from '../chargeLinkRules';
    import {canEditBroker} from '$lib/stores/reference/brokerStore';
    import TxChargesActionModal from '../TxChargesActionModal.svelte';
    import {handedNewParent, type BulkSavedGroup, type HandedGroupCharge, type HandedNewParent} from '../form/txCharges';
    import {toasts} from '$lib/stores/app/toastStore.svelte';
    import {notify} from '$lib/stores/app/notify.svelte';
    import {guideAnchor} from '$lib/features/onboarding/guideAnchors.svelte';
    import {type FormModalItems} from '../resolveFormItems';
    import type {TXReadItem, ValidationIssue} from '../types';
    import type {DraftFields, PendingOp, WacResultEntry} from './txBulkTypes';
    import {costBasisModeAllowed, fieldsFromTx, opTxId} from './bulkRowModel';
    import {linkImportedCharges, linkPairedImportOps, txCreateItemToPendingOp} from './bulkImportRows';
    import {buildBulkColumns} from './bulkColumns';
    import {createBulkPayloads} from './bulkPayloads';
    import {createBulkRowActions, type BulkDeletePanel} from './bulkRowActions.svelte';
    import {createBulkOpen} from './bulkOpen.svelte';
    import {createBulkChargesLoad, shortIdList} from './bulkChargesLoad.svelte';
    import {AUTO_VALIDATE_THRESHOLD, createBulkValidate, type EventCacheEntry} from './bulkValidate.svelte';
    import {createStateContext} from '$lib/utils/core/stateContext';
    import {createBulkRowMenu} from './bulkRowMenu.svelte';
    import {createBulkGuide} from './bulkGuide.svelte';
    import {createBulkPromoteSuggest} from './bulkPromoteSuggest.svelte';
    import {createBulkFormBridge, type BulkLinkPanel} from './bulkFormBridge.svelte';
    import {collapsePairedOps as collapsePairs} from './bulkPairs';
    import {resolveInitialRows} from './bulkInitialRows';
    import BulkConfirmDialogs from './BulkConfirmDialogs.svelte';
    import TxBulkBanners from './TxBulkBanners.svelte';
    import TxBulkToolbar from './TxBulkToolbar.svelte';
    import TxBulkTypeCell from './TxBulkTypeCell.svelte';
    import type {TransactionCreateItem} from '$lib/types';

    // =========================================================================
    // Types
    // =========================================================================

    /** WorkspaceIntent — declarative API for opening the BulkModal.
     *  +page passes only action + txIds; BulkModal resolves data from txStore. A delete after the panel V1 (66 F6) names
     *  the charges to unlink (`unlinkIds`) and the charges chosen with their parent (`chargeIds`, 66 F7-d). */
    export type WorkspaceIntent = {action: 'create'} | {action: 'import'} | {action: 'edit'; txIds: number[]} | {action: 'delete'; txIds: number[]; unlinkIds?: number[]; chargeIds?: number[]} | {action: 'clone'; txIds: number[]};

    interface Props {
        open: boolean;
        intent?: WorkspaceIntent;
        availableTags?: string[];
        /** Pre-populates the broker field for new rows (create) and the global broker
         *  selector (import) — e.g. when opened from a broker-scoped page. The field
         *  stays visible/editable; this only changes its initial value, it never skips
         *  a step or restricts the linked-transaction picker (which always searches
         *  across all brokers, unaffected by this prop). */
        defaultBrokerId?: number;
        onClose: () => void;
        onCommitted?: (resp: unknown) => void;
    }

    let {open, intent, availableTags = [], defaultBrokerId, onClose, onCommitted}: Props = $props();

    // =========================================================================
    // Helpers
    // =========================================================================

    // R3-B5: delta-days filter for suggest banner (persisted in sessionStorage)
    let maxDeltaDays = $state(Number(sessionStorage.getItem('lf-suggest-delta-days') ?? '3'));
    $effect(() => {
        sessionStorage.setItem('lf-suggest-delta-days', String(maxDeltaDays));
    });

    /** Default DraftFields for a brand-new transaction. */
    function defaultFields(): DraftFields {
        const brokers = getEditableBrokers();
        // defaultBrokerId (e.g. opened from a broker-scoped page) wins over the
        // single-broker heuristic; both are just an initial value, still editable.
        const defaultBroker = defaultBrokerId ?? (brokers.length === 1 ? brokers[0].id : 0);
        return {
            broker_id: defaultBroker,
            asset_id: null,
            type: 'BUY',
            date: todayIso(),
            quantity: '0',
            cash: null,
            tags: [],
            description: '',
            asset_event_id: null,
            cost_basis_override: null,
            cost_basis_mode: null,
        };
    }

    /** Monotonic creation stamp for new rows. Their tempId is a random UUID, so it cannot order them. */
    let createdSeqCounter = 0;
    function nextCreatedSeq(): number {
        return createdSeqCounter++;
    }

    /** Create an empty 'create' PendingOp. */
    function createOpEmpty(): PendingOp {
        return {op: 'create', tempId: generateUUID(), createdSeq: nextCreatedSeq(), fields: defaultFields(), link_uuid: null};
    }

    /** Create 'edit' PendingOp from DB transaction (reads txStore, zero copies). */
    function editOpFromTx(txId: number, opts?: {markedDelete?: boolean; addedViaPicker?: boolean; loadedWithParent?: boolean}): PendingOp {
        const tx = txStoreGet(txId)!;
        const op: PendingOp = {op: 'edit', tempId: generateUUID(), createdSeq: nextCreatedSeq(), txId, fields: fieldsFromTx(tx), markedDelete: opts?.markedDelete ?? false, addedViaPicker: opts?.addedViaPicker};
        // 66 F7-c1: set only when true, so a row that was not read with its parent keys as it always did (close guard).
        if (opts?.loadedWithParent) op.loadedWithParent = true;
        return op;
    }

    /** Create 'create' PendingOp by cloning from a TXReadItem. */
    function createOpFromClone(tx: TXReadItem, linkUuid?: string | null): PendingOp {
        const fields = fieldsFromTx(tx);
        // T3: keep the source date — clone is the correction workflow, not "same op today".
        const rule = getTypeRule(tx.type);
        if (rule.quantityRule === 'zero') fields.quantity = '0';
        return {op: 'create', tempId: generateUUID(), createdSeq: nextCreatedSeq(), fields, link_uuid: linkUuid ?? null};
    }

    // =========================================================================
    // State
    // =========================================================================

    let ops = $state<PendingOp[]>([]);
    let dateSortDirection = $state<'asc' | 'desc'>('asc');
    let compareBulkDates = $derived(createBulkDateComparator(ops));
    /** Sort display groups only. The ledger and payload retain their original order. */
    let visibleOps = $derived(ops.filter((o) => !o.pairedWith).sort((a, b) => (dateSortDirection === 'asc' ? 1 : -1) * compareBulkDates(a, b)));
    let visualRowLabels = $derived(buildBulkRowLabels(ops, visibleOps));
    /** 66 F7-c1 (BK2): the parents whose group of linked charges is open, by `tempId`. A group opens by the chip, or by
     *  itself (a parent «del», charges brought with their parent, a charge created or linked in its parent's Form); it
     *  never closes by itself. Remapped when a reset regenerates a parent's `tempId`. */
    let expandedParents = $state<Set<string>>(new Set());
    /** 66 F7-c1 (§14.2): the saved parents (by `txId`) whose charges are being read: «Save all» waits, «del» on them
     *  waits. */
    let chargesInFlight = $state<Set<number>>(new Set());
    /** 66 F7-c1 (§14.2): the saved parents (by `txId`) whose charges could not be read: «del» on them is off, with a
     *  reason. */
    let chargesReadFailed = $state<Set<number>>(new Set());
    /** 66 F7-c1: the operations that sit under their parent (`isUnderParent`): indented rows, drawn only in an open
     *  group. They stay in `visibleOps`, so the labels see them (the title counts `topRows`). */
    let indentedIds = $derived(new Set(ops.filter((o) => o.chargeOf !== undefined && isUnderParent(o, ops)).map((o) => o.tempId)));
    /** 66 F7-c1: the top-level rows, in the date order of `visibleOps`. */
    let topRows = $derived(visibleOps.filter((o) => !indentedIds.has(o.tempId)));
    /** 66 F7-c1: the rows of the grid — the top-level rows, each open parent followed by its charges. One order, ours:
     *  the date column only says which direction (`dateSortDirection`). */
    let gridRows = $derived(foldBulkCharges(topRows, ops, expandedParents));
    /** 66 F7-c1: the charges under each parent, in the order of the operations (the chip counts them). */
    let chargesUnder = $derived.by(() => {
        const under = new Map<string, PendingOp[]>();
        for (const op of ops) if (op.chargeOf !== undefined && indentedIds.has(op.tempId)) under.set(op.chargeOf, [...(under.get(op.chargeOf) ?? []), op]);
        return under;
    });
    // -------------------------------------------------------------------------
    // 66 TL-14 (D-12): a saved charge unlinked here from its saved parent shows that parent
    // -------------------------------------------------------------------------

    /** The `tempId` prefix of a context row: never an operation, so never in `ops`. */
    const CONTEXT_ROW_PREFIX = 'ctx-';
    /** 66 TL-14: the saved charges each saved parent loses here (`lostCharges`), by the parent's id. */
    let lostByParent = $derived(lostCharges(ops, txStoreGet));
    /** 66 TL-14: the edit operation of each saved row the Bulk holds, by `txId` (a hidden half of a pair too). */
    let bulkOpByTxId = $derived.by(() => {
        const byTxId = new Map<number, PendingOp>();
        for (const op of ops) if (op.op === 'edit' && !byTxId.has(op.txId)) byTxId.set(op.txId, op);
        return byTxId;
    });
    /** 66 TL-14: the read by id of a saved parent the store does not hold — one per open, never repeated. */
    let contextParentReads = $state<Map<number, 'loading' | 'ready' | 'error'>>(new Map());
    /** 66 TL-14: the lost charges of the saved parents that are not rows of the Bulk: each gets a context row. */
    let contextGroups = $derived.by(() => {
        const groups = new Map<number, PendingOp[]>();
        for (const [parentId, charges] of lostByParent) if (!bulkOpByTxId.has(parentId)) groups.set(parentId, charges);
        return groups;
    });
    /** 66 TL-14: the context row of each such parent the store holds, with the saved parent's own values. */
    let contextRowByParent = $derived.by(() => {
        const rows = new Map<number, PendingOp>();
        for (const parentId of contextGroups.keys()) {
            const tx = txStoreGet(parentId);
            if (tx) rows.set(parentId, {op: 'edit', tempId: `${CONTEXT_ROW_PREFIX}${parentId}`, createdSeq: 0, txId: parentId, fields: fieldsFromTx(tx), markedDelete: false});
        }
        return rows;
    });
    /** 66 TL-14: the lost charges a context row leads, by `tempId`: they follow it and open no page. */
    let ledByContext = $derived.by(() => {
        const led = new Set<string>();
        for (const parentId of contextRowByParent.keys()) for (const charge of contextGroups.get(parentId) ?? []) led.add(charge.tempId);
        return led;
    });
    /** 66 TL-14: «loses N» on the row of a saved parent the Bulk holds, by its visible row (the pair's, for a half);
     *  nothing on a parent «del»: its charges stay under it, as they did. */
    let lostOnRow = $derived.by(() => {
        const counts = new Map<string, number>();
        for (const [parentId, charges] of lostByParent) {
            const parent = bulkOpByTxId.get(parentId);
            if (!parent || (parent.op === 'edit' && parent.markedDelete)) continue;
            const rowId = parent.pairedWith ?? parent.tempId;
            counts.set(rowId, (counts.get(rowId) ?? 0) + charges.length);
        }
        return counts;
    });
    /** 66 TL-14: «was under #id» on each lost charge, by `tempId` (none under a parent «del»). */
    let wasUnderOf = $derived.by(() => {
        const parentOf = new Map<string, number>();
        for (const [parentId, charges] of lostByParent) {
            const parent = bulkOpByTxId.get(parentId);
            if (parent?.op === 'edit' && parent.markedDelete) continue;
            for (const charge of charges) parentOf.set(charge.tempId, parentId);
        }
        return parentOf;
    });
    /** 66 TL-14: the grid's rows with the context rows: each right above the first of its lost charges in the grid
     *  order, the others right after it. Derived from the operations: undoing the unlink takes it away. */
    let gridRowsShown = $derived.by(() => {
        if (contextRowByParent.size === 0) return gridRows;
        const position = new Map(gridRows.map((row, at) => [row.tempId, at]));
        const leaderOf = new Map<string, number>();
        for (const parentId of contextRowByParent.keys()) for (const charge of contextGroups.get(parentId) ?? []) leaderOf.set(charge.tempId, parentId);
        const rows: PendingOp[] = [];
        const placed = new Set<string>();
        for (const row of gridRows) {
            if (placed.has(row.tempId)) continue;
            const parentId = leaderOf.get(row.tempId);
            if (parentId === undefined) {
                rows.push(row);
                continue;
            }
            rows.push(contextRowByParent.get(parentId)!);
            const led = (contextGroups.get(parentId) ?? []).filter((charge) => position.has(charge.tempId)).sort((a, b) => position.get(a.tempId)! - position.get(b.tempId)!);
            for (const charge of led) {
                rows.push(gridRows[position.get(charge.tempId)!]);
                placed.add(charge.tempId);
            }
        }
        return rows;
    });
    // 66 TL-14: a saved parent of a context row the store does not hold is read by id, once (as «Open» reads it).
    $effect(() => {
        const missing = [...contextGroups.keys()].filter((parentId) => !txStoreGet(parentId));
        untrack(() => {
            for (const parentId of missing) if (!contextParentReads.has(parentId)) void readContextParent(parentId);
        });
    });

    async function readContextParent(parentId: number) {
        const reads = contextParentReads;
        contextParentReads = new Map(reads).set(parentId, 'loading');
        let row: TXReadItem | null = null;
        try {
            const answer = (await zodiosApi.query_transactions_api_v1_transactions_get({queries: {ids: [parentId]}} as never)) as unknown;
            row = Array.isArray(answer) ? ((answer as TXReadItem[]).find((r) => r.id === parentId) ?? null) : null;
        } catch {
            row = null;
        }
        // A new open reset the reads: this answer belongs to the previous one.
        if (!contextParentReads.has(parentId)) return;
        if (row) txStoreAddExtras([row]);
        contextParentReads = new Map(contextParentReads).set(parentId, row ? 'ready' : 'error');
    }

    function isContextRow(row: PendingOp): boolean {
        return row.tempId.startsWith(CONTEXT_ROW_PREFIX);
    }

    /** 66 TL-14: where «was under» jumps: the parent's visible row in the Bulk, or its context row; null while it has none. */
    function wasUnderTarget(parentId: number): string | null {
        const parent = bulkOpByTxId.get(parentId);
        if (parent) return parent.pairedWith ?? parent.tempId;
        return contextRowByParent.has(parentId) ? `${CONTEXT_ROW_PREFIX}${parentId}` : null;
    }

    /** 66 TL-14: «loses N» on a parent's row or a context row (the Type cell, under the type, as the charges chip). */
    function lostChargesHtml(row: PendingOp): string {
        if (isContextRow(row)) {
            const n = row.op === 'edit' ? (contextGroups.get(row.txId)?.length ?? 0) : 0;
            return `<span class="inline-flex items-center whitespace-nowrap rounded-full border border-lf-subtle bg-lf-card px-2 text-[11px] leading-5 text-lf-muted" data-testid="tx-bulk-context-lost" data-count="${n}" title="${escapeHtml($t('transactions.bulk.lostChargesTip'))}">${escapeHtml($t('transactions.bulk.lostCharges', {values: {n}}))}</span>`;
        }
        let html = '';
        const lost = lostOnRow.get(row.tempId);
        if (lost)
            html += `<span class="inline-flex items-center whitespace-nowrap rounded-full border border-lf-subtle bg-lf-card px-2 text-[11px] leading-5 text-lf-muted" data-testid="tx-bulk-parent-lost" data-count="${lost}" title="${escapeHtml($t('transactions.bulk.lostChargesTip'))}">${escapeHtml($t('transactions.bulk.lostCharges', {values: {n: lost}}))}</span>`;
        return html;
    }

    /** 66 TL-14: «↰ was under #id» on a lost charge, as the standard Button of a `custom` cell (`TxBulkTypeCell`). The jump
     *  is caught in capture (`captureChargeChip`), so it never ticks the row. `null` on any other row. */
    function wasUnderOfRow(row: PendingOp): {parentId: number; target: string | null; state: string; label: string; help: string} | null {
        if (isContextRow(row)) return null;
        const parentId = wasUnderOf.get(row.tempId);
        if (parentId === undefined) return null;
        const state = bulkOpByTxId.has(parentId) || txStoreGet(parentId) ? 'ready' : (contextParentReads.get(parentId) ?? 'loading');
        return {parentId, target: wasUnderTarget(parentId), state, label: $t('transactions.bulk.wasUnder', {values: {id: parentId}}), help: $t('transactions.bulk.wasUnderTip')};
    }

    /**
     * The Type cell: `html` (the type, or a split's transition), then the charges chip, «loses N» and «was under». The
     * custom cell `TxBulkTypeCell` when it carries a control (the chip, «was under»: a standard Button cannot live in
     * HTML, 85 BTN-3 G4); HTML otherwise, as before.
     */
    function typeCell(html: string, row: PendingOp): CellContent {
        const charges = chargesChipOf(row);
        const afterHtml = lostChargesHtml(row);
        const wasUnder = wasUnderOfRow(row);
        if (charges || wasUnder) return {type: 'custom', component: TxBulkTypeCell, props: {html, charges, afterHtml, wasUnder}};
        if (afterHtml) return {type: 'html', html: `<div class="flex flex-col items-start gap-1" style="white-space:normal">${html}${afterHtml}</div>`};
        return {type: 'html', html};
    }

    /** 66 F7-b: whether any row is owned by another one (`chargeOf`); spares the scan of `parentNeedsRef` otherwise. */
    let hasChargeLinks = $derived(ops.some((o) => o.chargeOf !== undefined));
    /** Find the hidden partner op for a given main op's tempId. */
    function getPartnerOp(mainTempId: string): PendingOp | undefined {
        return ops.find((o) => o.pairedWith === mainTempId);
    }
    let issues = $state<ValidationIssue[]>([]);
    /** API-array indices map to stable op IDs, never to display/file row numbers. */
    let lastOpsIndexMap = $state<BulkOperationIndex>(new Map());
    let lastIssueRows = $state<BulkIssueRow[]>([]);
    let lastBalanceRows = $state<BulkIssueRow[]>([]);
    let lastIssueDraftKey = $state('');
    let lastDraftKey = $state('');
    let activeIssue = $state<ValidationIssue | null>(null);
    let activeIssueRows = $derived(activeIssue && lastIssueDraftKey === lastDraftKey ? getIssueRows(activeIssue) : []);
    let highlightedIssueIds = $derived(new Set(activeIssueRows.map((row) => issueRowAnchor(row))));
    let formError = $state<string | null>(null);
    let commitFailed = $state(false);
    let committing = $state(false);
    /** Anti-bounce: track last commit draft key + timestamp. */
    let lastCommitDraftKey = $state('');
    let lastCommitAt = $state(0);
    const COMMIT_ANTI_BOUNCE_MS = 10000;
    let tableRef = $state<DataTable<PendingOp> | undefined>(undefined);
    /** Accumulated splits for saved paired TXs (sent in batch.splits). originalType is client-only for preview. */
    let pendingSplits = $state<{id_a: number; id_b: number; originalType: string}[]>([]);
    /** Derived set of all split-queued TX IDs for quick lookup. */
    let splitTxIdsSet = $derived(new Set(pendingSplits.flatMap((s) => [s.id_a, s.id_b])));
    /** Accumulated promotes for saved TXs (sent in batch.promotes). */
    let pendingPromotes = $state<{id_a?: number; id_b?: number; link_uuid_a?: string; link_uuid_b?: string; resolved_fields?: Record<string, unknown>}[]>([]);

    // What the rows mean against the ledger: status, payloads, the Form's view of a row (`bulkPayloads.ts`).
    const {getBulkContextExcluding, resolveOps, opToTxFields, deriveStatus, followedFields, syncFollowers, opToTxLikeForForm, findSavedRow, parentChargesMissing, buildOpsIndexMap, captureIssueSnapshot} = createBulkPayloads({
        get ops() {
            return ops;
        },
        get pendingSplits() {
            return pendingSplits;
        },
        get pendingPromotes() {
            return pendingPromotes;
        },
        get hasChargeLinks() {
            return hasChargeLinks;
        },
        getPartnerOp,
    });
    /** Promote merge modal state. */
    let promoteMergeOpen = $state(false);
    let promoteMergeData = $state<{txA: any; txB: any; targetTypeLabel: string; opA: PendingOp; opB: PendingOp} | null>(null);

    // =========================================================================
    // C6 — Promote Suggest (DB + local candidates)
    // =========================================================================
    let suggestFromDB = $state<Map<number, Array<{id: number; broker_id: number; date: string; type: string}>>>(new Map());
    let suggestTimer: ReturnType<typeof setTimeout> | null = null;
    /** Last JSON key sent to promote-suggest — avoids redundant calls. */
    let lastSuggestKey = '';
    /** The question the rows ask promote-suggest right now ('' when none): an answer to an older one is dropped. */
    let suggestAskedKey = '';

    /** Snapshot of `ops` at modal-open time, used to detect unsaved changes
     *  for the close-confirmation guard (Bugfix-3 §C11). */
    let confirmCloseOpen = $state(false);
    /** B23 Step 4: confirm edit on a row marked for deletion. */
    let confirmEditDeleteOpen = $state(false);
    let confirmEditDeleteRow = $state<PendingOp | null>(null);
    /** Gate: confirm Save when auto-derived "fields to verify" (warning todos) are still un-acknowledged. */
    let confirmWarningsOpen = $state(false);
    /** Save gate for dates before 1900 (D-P4, W5-10): one confirmation for all the rows. */
    let confirmPreFloorOpen = $state(false);
    /**
     * Save gate for merge suggestions nobody looked at: the saved counterparts behind the lightbulb
     * and the banner of complementary rows. Opening the lightbulb, or touching the banner, once is
     * enough; «Save anyway» counts as a look too.
     */
    let suggestPickerSeen = $state(false);
    let promoteBannerSeen = $state(false);
    let confirmSuggestionsOpen = $state(false);
    /** «Merge all» of the banner: one answer for every suggested pair. */
    let promoteAllOpen = $state(false);

    // =========================================================================
    // WAC results — populated from validate response (Phase C: inline WAC)
    // =========================================================================

    let wacResults = $state<Map<string, WacResultEntry>>(new Map());
    /** TX IDs from the last validate response (uncommitted batch) — for pending markers in qualifying tables */
    let pendingTxIds = $state<Set<number>>(new Set());

    // =========================================================================
    // Event cache — populated after validate for rich cell rendering
    // =========================================================================

    let eventCache = $state<Map<number, EventCacheEntry>>(new Map());

    // =========================================================================
    // Initial rows resolution
    // =========================================================================

    // The one context of the editor's modules: its state read and written live, and its helpers (`utils/core/stateContext.ts`).
    const ctx = createStateContext(
        {
            ops: [() => ops, (value) => (ops = value)],
            expandedParents: [() => expandedParents, (value) => (expandedParents = value)],
            pendingSplits: [() => pendingSplits, (value) => (pendingSplits = value)],
            pendingPromotes: [() => pendingPromotes, (value) => (pendingPromotes = value)],
            chargesInFlight: [() => chargesInFlight, (value) => (chargesInFlight = value)],
            chargesReadFailed: [() => chargesReadFailed, (value) => (chargesReadFailed = value)],
            deletePanel: [() => deletePanel, (value) => (deletePanel = value)],
            confirmCloseOpen: [() => confirmCloseOpen, (value) => (confirmCloseOpen = value)],
            open: [() => open],
            intent: [() => intent],
            committing: [() => committing],
            chargesLoadGeneration: [() => chargesGeneration()],
            issues: [() => issues, (value) => (issues = value)],
            lastValidatedDraftKey: [() => lastValidatedDraftKey, (value) => (lastValidatedDraftKey = value)],
            issuesDismissed: [() => issuesDismissed, (value) => (issuesDismissed = value)],
            pendingTxIds: [() => pendingTxIds, (value) => (pendingTxIds = value)],
            wacResults: [() => wacResults, (value) => (wacResults = value)],
            eventCache: [() => eventCache, (value) => (eventCache = value)],
            lastOpsIndexMap: [() => lastOpsIndexMap, (value) => (lastOpsIndexMap = value)],
            lastIssueRows: [() => lastIssueRows, (value) => (lastIssueRows = value)],
            lastBalanceRows: [() => lastBalanceRows, (value) => (lastBalanceRows = value)],
            lastIssueDraftKey: [() => lastIssueDraftKey, (value) => (lastIssueDraftKey = value)],
            activeIssue: [() => activeIssue, (value) => (activeIssue = value)],
            syncFxLoading: [() => syncFxLoading, (value) => (syncFxLoading = value)],
            lastDraftKey: [() => lastDraftKey],
            fieldIssues: [() => fieldIssues],
            formOpen: [() => formOpen, (value) => (formOpen = value)],
            formMode: [() => formMode, (value) => (formMode = value)],
            formItems: [() => formItems, (value) => (formItems = value)],
            formEditingTempId: [() => formEditingTempId, (value) => (formEditingTempId = value)],
            formKey: [() => formKey, (value) => (formKey = value)],
            formChargeEdits: [() => formChargeEdits, (value) => (formChargeEdits = value)],
            formHighlightTxId: [() => formHighlightTxId, (value) => (formHighlightTxId = value)],
            formHighlightKey: [() => formHighlightKey, (value) => (formHighlightKey = value)],
            formDeletePreview: [() => formDeletePreview, (value) => (formDeletePreview = value)],
            chargesReadRequest: [() => chargesReadRequest, (value) => (chargesReadRequest = value)],
            confirmEditDeleteOpen: [() => confirmEditDeleteOpen, (value) => (confirmEditDeleteOpen = value)],
            confirmEditDeleteRow: [() => confirmEditDeleteRow, (value) => (confirmEditDeleteRow = value)],
            linkPanel: [() => linkPanel, (value) => (linkPanel = value)],
            bulkLinkState: [() => bulkLinkState],
            visualRowLabels: [() => visualRowLabels],
            chargesUnder: [() => chargesUnder],
            scheduler: [() => scheduler],
            promoteMergeOpen: [() => promoteMergeOpen, (value) => (promoteMergeOpen = value)],
            promoteMergeData: [() => promoteMergeData, (value) => (promoteMergeData = value)],
            suggestFromDB: [() => suggestFromDB, (value) => (suggestFromDB = value)],
            suggestTimer: [() => suggestTimer, (value) => (suggestTimer = value)],
            lastSuggestKey: [() => lastSuggestKey, (value) => (lastSuggestKey = value)],
            suggestAskedKey: [() => suggestAskedKey, (value) => (suggestAskedKey = value)],
            suggestPickerSeen: [() => suggestPickerSeen, (value) => (suggestPickerSeen = value)],
            promoteBannerSeen: [() => promoteBannerSeen, (value) => (promoteBannerSeen = value)],
            promoteAllOpen: [() => promoteAllOpen, (value) => (promoteAllOpen = value)],
            confirmSuggestionsOpen: [() => confirmSuggestionsOpen, (value) => (confirmSuggestionsOpen = value)],
            maxDeltaDays: [() => maxDeltaDays],
            bulkTableSelectedRows: [() => bulkTableSelectedRows],
            tableRef: [() => tableRef],
            translate: [() => $t],
            indentedIds: [() => indentedIds],
            splitTxIdsSet: [() => splitTxIdsSet],
            importableSuggestions: [() => importableSuggestions],
            bannerSuggestions: [() => bannerSuggestions],
            selectedForPromote: [() => selectedForPromote],
            promoteHint: [() => promoteHint],
            bulkLinkHint: [() => bulkLinkHint],
            importGuideBulkReady: [() => importGuideBulkReady, (value) => (importGuideBulkReady = value)],
            importGuideBulkProgress: [() => importGuideBulkProgress, (value) => (importGuideBulkProgress = value)],
            importWizardOpen: [() => importWizardOpen],
            pickerOpen: [() => pickerOpen],
            suggestPickerOpen: [() => suggestPickerOpen],
            visibleOps: [() => visibleOps],
            commitDisabled: [() => commitDisabled],
            commitButtonEl: [() => commitButtonEl],
            bulkBodyEl: [() => bulkBodyEl],
        },
        {
            editOpFromTx,
            createOpFromClone,
            collapsePairedOps,
            nextCreatedSeq,
            syncFollowers,
            getPartnerOp,
            deriveStatus,
            followedFields,
            parentChargesMissing,
            bulkRowRef,
            panelItem,
            shortIdList,
            resolveOps,
            buildOpsIndexMap,
            captureIssueSnapshot,
            jumpToFirstAutoCostRefusal,
            createOpEmpty,
            findSavedRow,
            addSavedRows,
            opToTxLikeForForm,
            handedGroupOf,
            openSuggestPicker,
            // The modules' own functions, reached when called: the modules are created below.
            loadMissingCharges: (rows: readonly PendingOp[], extraTxIds?: ReadonlySet<number>) => loadMissingCharges(rows, extraTxIds),
            ensureParentCharges: (tempId: string) => ensureParentCharges(tempId),
            restartChargesLoad: () => restartChargesLoad(),
            chargesReadOf: (txId: number) => chargesReadOf(txId),
            notifyCloneChargesUnread: (parentIds: readonly number[]) => notifyCloneChargesUnread(parentIds),
            getBaseline: () => getBaseline(),
            replaceBaseline: (rows: PendingOp[]) => replaceBaseline(rows),
            openEditRowForm: (row: PendingOp) => openEditRowForm(row),
            openCreateForm: () => {
                formOpen = true;
                formMode = 'create';
                formItems = null;
                formEditingTempId = null;
            },
            openImportWizard: () => {
                importWizardOpen = true;
            },
            onClose: () => onClose(),
            removeRow: (tempId: string) => removeRow(tempId),
            openGroup: (parentTempId: string) => openGroup(parentTempId),
            setRowDeleted: (tempId: string, deleted: boolean) => setRowDeleted(tempId, deleted),
            joinBaseline: (rows: readonly PendingOp[]) => joinBaseline(rows),
            clearSelection: () => {
                tableRef?.clearSelection();
                bulkTableSelectedRows = [];
            },
            invalidateSuggest: () => {
                lastSuggestKey = ''; // B9: invalidate suggest
            },
        },
    );

    // The linked charges of the saved parents, read when they enter the Bulk (`bulkChargesLoad.svelte.ts`).
    const {restartChargesLoad, loadMissingCharges, ensureParentCharges, chargesGeneration, chargesReadOf} = createBulkChargesLoad(ctx);

    // The initial rows, the nested Form or wizard opened by themselves, and the close guard (`bulkOpen.svelte.ts`).
    const {buildInitialOps, readCloneCharges, notifyCloneChargesUnread, scheduleAutoOpen, setBaseline, enterOps, requestClose, confirmDiscardAndClose, joinBaseline, nextCloneGeneration, isCloneGeneration, getBaseline, replaceBaseline} = createBulkOpen(ctx);

    // Reset on open — compute `next` locally first, then assign once (avoids
    // [[problems/svelte5-effect-read-write-loop]]).
    $effect(() => {
        if (!open) return;
        // The rows come from the intent; the store is read untracked. Tracked, a row added to the store while the editor
        // is open (66 F7-c1: the charges the Bulk reads, `txStoreAddExtras`) re-ran this whole effect, which rebuilds the
        // rows from the intent: every unsaved edit was lost.
        void intent;
        const {rows, status: initSt, autoForm, cloneSources} = untrack(() => resolveInitialRows(intent));
        // 66 TL-3: «Clona» on a parent with linked charges reads them first (`GET ?parent_ids`), then builds the rows.
        const cloneParents = untrack(() => (cloneSources ?? []).filter((source) => (source.charges_count ?? 0) > 0).map((source) => source.id));
        const cloneGeneration = nextCloneGeneration();
        // K-2: the nested form or wizard opens automatically once per open. Set when it is scheduled before the load
        // ends; the load's end then opens nothing the user may have closed meanwhile.
        let autoOpenScheduled = false;
        untrack(() => {
            issues = [];
            lastOpsIndexMap = new Map();
            lastIssueRows = [];
            lastBalanceRows = [];
            lastIssueDraftKey = '';
            activeIssue = null;
            formError = null;
            commitFailed = false;
            confirmCloseOpen = false;
            formChargeEdits = true;
            ++chargesReadRequest; // a charges read still in flight belongs to the previous open
            restartChargesLoad(); // 66 F7-c1: and so does an entry load
            expandedParents = new Set();
            contextParentReads = new Map(); // 66 TL-14: a read of the previous open is not this one's
            pendingSplits = [];
            pendingPromotes = [];
            promoteMergeOpen = false;
            promoteMergeData = null;
            promoteAllOpen = false;
            suggestPickerSeen = false;
            promoteBannerSeen = false;
            confirmSuggestionsOpen = false;
            suggestFromDB = new Map();
            lastSuggestKey = '';
            if (suggestTimer) {
                clearTimeout(suggestTimer);
                suggestTimer = null;
            }
            // When no initial rows → empty grid; user adds rows via nested FormModal.
            // Collapse paired rows: keep only the "from" half with partner
            // metadata populated. No dependency on isTypesLoaded — pair detection
            // uses related_transaction_id (not getTypeRule().requiresPair).
            let next: PendingOp[] = rows.length > 0 ? buildInitialOps(rows, initSt, cloneSources ? {sources: cloneSources, read: []} : undefined) : [];

            // B4-fix: Build ops eagerly but only assign after types are loaded,
            // because getTypeRule() returns FALLBACK_RULE (requiresPair=false)
            // until _ruleMap is populated → paired rows render as singles.
            if (isTypesLoaded() && cloneParents.length === 0) {
                // Fast path: types already cached → assign + auto-open immediately.
                ops = next;
                setBaseline(next);
                enterOps(next);
                scheduleAutoOpen(autoForm, next);
                autoOpenScheduled = true;
            } else {
                // Slow path: keep ops empty so DataTable doesn't render
                // with FALLBACK_RULE. Ops will be assigned after Promise.all.
                ops = [];
                // The snapshot of what is on screen: no rows. Without initial rows it is never taken again, and an
                // empty key would make an untouched editor ask to discard.
                setBaseline([]);
                if (rows.length === 0 && intent?.action !== 'import') {
                    autoOpenScheduled = true;
                    queueMicrotask(() => {
                        formOpen = true;
                        formMode = 'create';
                        formItems = null;
                        formEditingTempId = null;
                    });
                }
                if (intent?.action === 'import') {
                    autoOpenScheduled = true;
                    queueMicrotask(() => {
                        importWizardOpen = true;
                    });
                }
            }
        });
        void (async () => {
            // K-4: the language read untracked. Tracked, a language change re-ran this whole effect, which rebuilds the
            // rows from the intent: every unsaved edit was lost.
            await Promise.all([ensureBrokersLoaded(), ensureCurrenciesLoaded(untrack(() => $currentLanguage)), ensureAssetsLoaded(), ensureTypesLoaded()]);
            const cloneRead = cloneParents.length > 0 ? await readCloneCharges(cloneParents) : [];
            // An answer for an editor closed or reopened meanwhile changes nothing.
            if (!isCloneGeneration(cloneGeneration) || !untrack(() => open)) return;
            untrack(() => {
                // B4-fix: if ops was deferred (slow path), rebuild + assign now.
                if (ops.length === 0 && rows.length > 0) {
                    const next2 = buildInitialOps(rows, initSt, cloneSources ? {sources: cloneSources, read: cloneRead} : undefined);
                    ops = next2;
                    setBaseline(next2);
                    enterOps(next2);
                    if (cloneRead === null) notifyCloneChargesUnread(cloneParents);
                }
                if (!autoOpenScheduled && !formOpen) {
                    scheduleAutoOpen(autoForm, ops);
                }
            });
        })();
    });

    /** Display lookups (names, icons, issue messages): every broker the user can see, read-only ones
     *  included, so a pair landing on a VIEWER broker names it. New rows default to an editable broker. */
    let brokers = $derived.by<BrokerInfo[]>(() => {
        void $brokerStoreVersion;
        return getAccessibleBrokers();
    });

    // =========================================================================
    // Mutators (always emit a new array reference for reactivity)
    // =========================================================================

    function addRow() {
        // Bugfix-5 §A4: kept as a programmatic helper. The toolbar entrypoint
        // now opens TransactionFormModal (commitOnSave=false) and pushes the
        // resulting draft into the grid via `addRowFromForm`.
        ops = [...ops, createOpEmpty()];
    }
    void addRow;

    /** The pairs collapsed into one visible row (`bulkPairs.ts`), new partners numbered by the editor. */
    function collapsePairedOps(opArr: PendingOp[]): PendingOp[] {
        return collapsePairs(opArr, nextCreatedSeq);
    }

    // =========================================================================
    // Pair operations + row lifecycle
    // =========================================================================

    // «Delete», «Remove», «Clone», «Reset», «Split pair» and the groups' open state (`bulkRowActions.svelte.ts`).
    const {removeRow, chargesUnread, chargesUnreadReason, requestDelete, chooseDelete, cancelDelete, markDelete, setRowDeleted, cloneRow, resetRows, resetRow, openGroup, toggleGroup, resetAll, handleSplitRow, undoSplit} = createBulkRowActions(ctx);

    /** 66 F7-c2: the panel V1 open inside the Bulk — the plan it decides, and what it shows. */
    let deletePanel = $state<BulkDeletePanel | null>(null);

    /** 66 F7-d (§22.1): how a text names a row of the Bulk — `#123` saved, its label («row 3») new, «new» without one.
     *  The labels do not depend on the grid's filters (`visualRowLabels`). */
    function bulkRowRef(op: PendingOp): string {
        const id = opTxId(op) ?? null;
        return txRowRef(id, id === null ? (visualRowLabels.get(op.tempId) ?? null) : null, $t);
    }

    /**
     * 66 TL-2: the Bulk's rows the charges picker of the open Form may offer, read on the Bulk's state by the selection's
     * «Link» rule (`bulkChargeCandidates`; the parent is the row the Form edits, or none while it creates it). 66
     * PARENT-PICK: the parent picker of a charge's Form the same way (`bulkParentCandidates`; the charge is the row the
     * Form edits, judged on the Form's values). Each is a mirror as the panels show it, free: a saved one keeps its id, a
     * new one gets a negative one and its key (`_bulkKey`), and both their name (`_rowRef`). A new parent also carries
     * its group (`_bulkHanded`, as `newParentOf` hands it), for the Form's windows once it is picked.
     */
    function formBulkCandidates(mode: 'charges' | 'parent', probe: BulkChargeProbe): {rows: TXReadItem[]; exclude: number[]} | null {
        const editing = formEditingTempId !== null ? (ops.find((d) => d.tempId === formEditingTempId) ?? null) : null;
        const opts = {roleOf: (type: string) => getTypeRule(type).chargeRole, canEdit: (brokerId: number) => canEditBroker(brokerId)};
        const typeOf = (op: PendingOp) => postSplitType(op, pendingSplits);
        const {candidates, excluded} = mode === 'charges' ? bulkChargeCandidates(editing, probe, ops, txStoreGet, opts, typeOf) : bulkParentCandidates(editing, probe, ops, txStoreGet, opts, typeOf);
        let synthetic = 0;
        const rows = candidates.map((op): TXReadItem => {
            const id = op.op === 'edit' ? op.txId : -++synthetic;
            const mirror: TXReadItem & {_rowRef: string; _bulkKey?: string; _bulkHanded?: HandedNewParent} = {...panelItem(op), id, parent_transaction_id: null, related_transaction_id: null, _rowRef: bulkRowRef(op)};
            if (op.op === 'create') mirror._bulkKey = `op-${op.tempId}`;
            if (mode === 'parent' && op.op === 'create') mirror._bulkHanded = handedGroupOf(op, editing);
            return mirror;
        });
        return {rows, exclude: excluded};
    }

    /** A new parent of the Bulk and the charges linked under it (the row `except` left out), as a charge's Form is handed
     *  it (66 DLG-3, TL-16; `handedNewParent`). */
    function handedGroupOf(owner: PendingOp, except: PendingOp | null): HandedNewParent {
        const charges: HandedGroupCharge[] = linkedChargesOf(owner, ops)
            .filter((o) => o.tempId !== except?.tempId)
            .map((o) => ({key: `op-${o.tempId}`, ref: bulkRowRef(o), id: opTxId(o) ?? null, row: panelItem(o)}));
        return handedNewParent({key: `op-${owner.tempId}`, ref: bulkRowRef(owner), row: panelItem(owner)}, charges);
    }

    /** 66 DLG-4: the Bulk's say on the group of a SAVED parent, for the open Form's windows (coordinator's decision,
     *  04/12/2026: the Bulk is a workspace and shows what will be saved). The Form joins it with the group it reads from
     *  the server (`mergeSavedGroup`); the row the Form edits is «this row», never one of the others. */
    function formSavedGroup(parentId: number): BulkSavedGroup {
        const {parent, charges, held} = savedGroupInBulk(parentId, ops, txStoreGet, formEditingTempId);
        return {parent: parent ? panelItem(parent) : null, charges: charges.map((o) => ({key: `op-${o.tempId}`, ref: bulkRowRef(o), id: opTxId(o) ?? null, row: panelItem(o)})), held};
    }

    /** A row as the panel shows it: the editor's values, signed as the ledger holds them. */
    function panelItem(op: PendingOp, parentTxId?: number): TXReadItem {
        // 66 C22d: a half of a queued split is shown with the type the split gives it (`postSplitType`).
        const item = opToTxLikeForForm(op);
        const {signedQty, signedCash} = applySignRules(item.quantity, item.cash, getTypeRule(item.type));
        return {...item, quantity: signedQty, cash: signedCash, ...(parentTxId !== undefined ? {parent_transaction_id: parentTxId} : {})};
    }

    // =========================================================================
    // Validate scheduler
    // =========================================================================

    // The validate scheduler, the issues held against their rows and the FX sync (`bulkValidate.svelte.ts`).
    const {scheduler, applyIssueSnapshot, handleSyncFx} = createBulkValidate(ctx);

    onDestroy(() => {
        scheduler.dispose();
        if (suggestTimer) clearTimeout(suggestTimer);
    });

    /** Bugfix-4 §U16: track which draft state we last validated, so the UI
     *  can show a "fresh" valid banner only when no edits happened since. */
    let lastValidatedDraftKey = $state('');
    /** User-dismissed flag for the issues banner; reset on every new validate. */
    let issuesDismissed = $state(false);

    let isFreshlyValid = $derived(scheduler.state.lastValidatedAt != null && issues.length === 0 && lastValidatedDraftKey === lastDraftKey && lastDraftKey !== '');
    let showIssuesBanner = $derived(issues.length > 0 && !issuesDismissed);
    let fieldIssues = $derived(issues.filter((i) => !isBulkBalanceIssue(i)));
    let balanceIssues = $derived(issues.filter(isBulkBalanceIssue));
    let hasWacFxIssues = $derived(fieldIssues.some((i) => i.code === 'wacFxUnavailable'));

    /** The FX sync of the rates a WAC is missing, running (`handleSyncFx`). */
    let syncFxLoading = $state(false);

    /** Context for resolving validation issue codes into translated messages. */
    let resolverCtx: ResolverContext = $derived({
        brokers: brokers as unknown as Array<{id: number; name: string}>,
        assets: getAllAssets() as unknown as Array<{id: number; display_name: string; icon_url?: string | null; asset_type?: string | null}>,
        getBrokerIconHtml: (brokerId: number) =>
            getBrokerIconHtmlById(brokerId, brokers as any[], {
                width: 16,
                height: 16,
                style: 'display:inline-block;vertical-align:middle;margin-right:2px;border-radius:2px',
            }),
    });

    $effect(() => {
        if (!open) return;
        const key = JSON.stringify(ops);
        if (key === lastDraftKey) return;
        lastDraftKey = key;
        commitFailed = false;
        activeIssue = null;
        scheduler.trigger('change');
    });

    // =========================================================================
    // Commit
    // =========================================================================

    /**
     * Save-gate: if there are auto-derived "fields to verify" (warning todos) that the user
     * hasn't acknowledged yet, force a confirmation step listing them before committing.
     * Blockers are already gated by `commitDisabled`; this covers non-blocking warnings so the
     * user is prompted to look (e.g. matured-bond nominal quantities) instead of silently saving.
     */
    function requestCommit() {
        if (unseenSuggestionCount > 0) {
            confirmSuggestionsOpen = true;
            return;
        }
        requestCommitPastSuggestions();
    }

    /** The rest of the save gate, once the suggestions are seen or waived: the fields to verify, then the commit. */
    function requestCommitPastSuggestions() {
        if (todoWarningRowCountAll > 0) {
            confirmWarningsOpen = true;
            return;
        }
        requestCommitPastWarnings();
    }

    /** The last gate: dates before 1900 (D-P4, W5-10), asked once for all the rows; then the commit. */
    function requestCommitPastWarnings() {
        if (preFloorEntries.length > 0) {
            confirmPreFloorOpen = true;
            return;
        }
        void commit();
    }

    async function commit() {
        if (committing) return;
        committing = true;
        formError = null;
        commitFailed = false;
        // Anti-bounce: if drafts unchanged and < 10s since last commit attempt, skip.
        const currentKey = lastDraftKey;
        if (currentKey === lastCommitDraftKey && Date.now() - lastCommitAt < COMMIT_ANTI_BOUNCE_MS) {
            committing = false;
            return;
        }

        try {
            const splitTxIds = new Set(pendingSplits.flatMap((s) => [s.id_a, s.id_b]));
            const promoteTxIds = new Set(pendingPromotes.flatMap((p) => [p.id_a, p.id_b].filter(Boolean) as number[]));
            const resolved = resolveOps({splitTxIds, promoteTxIds});

            if (resolved.length === 0 && pendingSplits.length === 0 && pendingPromotes.length === 0) {
                onClose();
                return;
            }

            const payload = buildBatchPayload({
                ops: resolved,
                splits: pendingSplits.length > 0 ? pendingSplits.map((s) => ({id_a: s.id_a, id_b: s.id_b})) : undefined,
                promotes: pendingPromotes.length > 0 ? pendingPromotes : undefined,
            });

            const opsMap = buildOpsIndexMap(resolved);
            const issueSnapshot = captureIssueSnapshot(resolved, opsMap);
            const result = await commitTransactions(payload, {fallback: $t('transactions.bulk.saveFailed')});
            if (result.networkError) {
                formError = result.networkError;
                toasts.error($t('transactions.commit.serverError') || 'Save failed — server error');
                return;
            }
            if (!result.committed) {
                issues = result.issues as unknown as ValidationIssue[];
                applyIssueSnapshot(issueSnapshot, opsMap, result.rawResponse, currentKey);
                issuesDismissed = false;
                commitFailed = true;
                jumpToFirstAutoCostRefusal();
                return;
            }
            onCommitted?.(result.rawResponse);
            pendingSplits = [];
            pendingPromotes = [];
            onClose();
        } finally {
            committing = false;
            lastCommitDraftKey = currentKey;
            lastCommitAt = Date.now();
        }
    }

    // =========================================================================
    // Columns
    // =========================================================================

    // TYPE_OPTIONS removed in Bugfix-2 §C6 — type column now uses
    // TransactionTypeSearchSelect (PNG icons + i18n labels).

    // =========================================================================
    // Grid columns and the chip of a parent's charges
    // =========================================================================

    /**
     * 66 F7-c1 (§13.4, §14.8): the chip of a parent's linked charges in its Type cell, the transactions table's chip
     * (`TxTypeIconCell`, F5): «N charges» with a chevron, N = the charges under it, drawn by `TxBulkTypeCell` as the
     * standard Button (85 BTN-3 G4). A click (caught in capture, `captureChargeChip`) opens and closes the group and does
     * nothing else. `modified` marks a group with a charge that is not unchanged (`data-charges-modified`); the parent's
     * own status stays its own. None when N = 0.
     */
    function chargesChipOf(row: PendingOp): {parentTempId: string; count: number; label: string; help: string; expanded: boolean; modified: boolean} | null {
        const charges = chargesUnder.get(row.tempId) ?? [];
        if (charges.length === 0) return null;
        return {
            parentTempId: row.tempId,
            count: charges.length,
            label: $t('transactions.table.chargesN', {values: {n: charges.length}}) || `${charges.length} charges`,
            help: $t('transactions.linkTooltip.chargesToggle') || 'Show or hide its charges',
            expanded: expandedParents.has(row.tempId),
            modified: charges.some((c) => deriveStatus(c) !== 'original'),
        };
    }

    let columns = $derived.by<ColumnDef<PendingOp>[]>(() =>
        buildBulkColumns({
            get t() {
                return $t;
            },
            get brokers() {
                return brokers;
            },
            get indentedIds() {
                return indentedIds;
            },
            get wasUnderOf() {
                return wasUnderOf;
            },
            get visualRowLabels() {
                return visualRowLabels;
            },
            get highlightedIssueIds() {
                return highlightedIssueIds;
            },
            get splitTxIdsSet() {
                return splitTxIdsSet;
            },
            get pendingSplits() {
                return pendingSplits;
            },
            get eventCache() {
                return eventCache;
            },
            get scheduler() {
                return scheduler;
            },
            getPartnerOp,
            isContextRow,
            shownStatus,
            bulkDisplayText,
            typeCell,
        }),
    );

    // =========================================================================
    // Issue → row navigation
    // =========================================================================

    function bulkDisplayText(key: string, fallback: string, values?: Record<string, string | number>): string {
        return translateOr((k) => $t(k, {values}), key, fallback);
    }

    function getIssueRows(issue: ValidationIssue): BulkIssueRow[] {
        const rows = resolveBulkIssueRows(issue, isBulkBalanceIssue(issue) ? lastBalanceRows : lastIssueRows, lastOpsIndexMap);
        const positions = new Map([...visualRowLabels.keys()].map((id, index) => [id, index]));
        return rows.filter((row) => positions.has(row.tempId)).sort((a, b) => positions.get(a.tempId)! - positions.get(b.tempId)!);
    }

    function issueRowsLabel(issue: ValidationIssue): string {
        const rows = getIssueRows(issue)
            .map((row) => visualRowLabels.get(row.tempId)!)
            .join(', ');
        return bulkDisplayText('transactions.bulk.workspaceRows', `Workspace rows: ${rows}`, {rows});
    }

    /** 66 F7-c1: the row on screen that stands for an issue's row (`rowAnchor`): a charge in a closed group → its parent. */
    function issueRowAnchor(row: {tempId: string; pairedWith?: string}): string {
        const op = ops.find((o) => o.tempId === row.tempId);
        return op ? rowAnchor(op, ops, expandedParents) : (row.pairedWith ?? row.tempId);
    }

    /** 66 F7-c1 (§13.8): the groups to open so these rows are drawn: a charge under a closed parent opens its group. */
    async function openGroupsOf(tempIds: readonly string[]) {
        const parents = tempIds.map((id) => ops.find((o) => o.tempId === id)).filter((o): o is PendingOp => !!o && o.chargeOf !== undefined && indentedIds.has(o.tempId) && !expandedParents.has(o.chargeOf));
        if (parents.length === 0) return;
        expandedParents = new Set([...expandedParents, ...parents.map((o) => o.chargeOf!)]);
        await tick();
    }

    /** Page the grid to the row of a todo and highlight it, as a validation issue does.
     *  `rowId` is the visible row: a hidden partner's todo leads to its paired row; a charge's todo opens its group. */
    async function jumpToTodoRow(rowId: string) {
        await openGroupsOf([rowId]);
        if (!tableRef?.getSortedRowIds().includes(rowId)) {
            notify({
                name: 'tx.bulk.todo.row-hidden',
                detail: {rowIds: [rowId]},
                toast: {variant: 'warning', message: $t('transactions.bulk.issueRowsHidden')},
            });
            return;
        }
        tableRef.navigateToRowId(rowId);
    }

    /** Q-J57-4: page the grid to the first row refused for an Auto cost (`firstAutoCostRefusalRowId`), as a click on its
     *  issue would; nothing when the issues no longer describe the draft or no row is refused for an Auto cost. */
    function jumpToFirstAutoCostRefusal() {
        if (lastIssueDraftKey !== lastDraftKey) return;
        const rowId = firstAutoCostRefusalRowId(issues, getIssueRows);
        if (rowId) void jumpToTodoRow(rowId);
    }

    async function jumpToIssue(issue: ValidationIssue) {
        if (lastIssueDraftKey !== lastDraftKey) return;
        const rows = getIssueRows(issue);
        if (rows.length === 0) return;
        // 66 F7-c1 (§13.8): an issue on a charge of a closed group opens the group, then goes to the charge.
        await openGroupsOf(rows.map((row) => row.tempId));
        const affectedIds = new Set(rows.map((row) => issueRowAnchor(row)));
        activeIssue = isBulkBalanceIssue(issue) ? issue : null;
        const firstVisibleId = tableRef?.getSortedRowIds().find((id) => affectedIds.has(id));
        if (!firstVisibleId) {
            notify({
                name: 'tx.bulk.issue.rows-hidden',
                detail: {code: issue.code, rowIds: [...affectedIds]},
                toast: {variant: 'warning', message: $t('transactions.bulk.issueRowsHidden')},
            });
            return;
        }
        tableRef?.navigateToRowId(firstVisibleId);
    }

    /** Get visual row label for an issue (e.g. "3", "5a", "5b"). */
    function getVisualRowLabel(issue: ValidationIssue): string {
        if (issue.index < 0) {
            // Global issue (balance): use broker name from params
            if (issue.params?.brokerId) {
                const broker = brokers.find((b) => b.id === issue.params!.brokerId);
                return broker ? `🏦 ${broker.name}` : `🏦 #${issue.params.brokerId}`;
            }
            return '⚠️';
        }
        return (
            getIssueRows(issue)
                .map((row) => visualRowLabels.get(row.tempId))
                .join(', ') || '—'
        );
    }

    // =========================================================================
    // Toolbar chips
    // =========================================================================

    // Bugfix-4 §U16: validate chip removed — banners are the single source
    // of truth. Footer keeps only an inline "Validating…" indicator.

    let newCount = $derived(visibleOps.filter((d) => deriveStatus(d) === 'new').length);
    let editedCount = $derived(visibleOps.filter((d) => deriveStatus(d) === 'edited').length);
    let deleteCount = $derived(visibleOps.filter((d) => deriveStatus(d) === 'delete').length);
    /** B23: true when at least one paired row is marked for deletion — show split hint. */
    let hasPairedDelete = $derived(visibleOps.some((d) => deriveStatus(d) === 'delete' && getPartnerOp(d.tempId) != null));

    let actionCount = $derived(newCount + editedCount + deleteCount + pendingSplits.length + pendingPromotes.length);
    let hasTodoBlockers = $derived(ops.some((op) => op.todos?.some((t) => t.severity === 'blocker')));
    /** Blocker todos with their row position, so the banner can name the offending rows.
     *  Without this the user only sees a red row and a disabled Save, never the reason. */
    let todoBlockerEntries = $derived(ops.flatMap((op) => (op.todos ?? []).filter((t) => t.severity === 'blocker').map((todo) => ({rowId: op.pairedWith ?? op.tempId, rowNumber: visualRowLabels.get(op.tempId) ?? '—', date: op.fields.date, todo}))));
    /** Warning todos with their row, so the banner can lead to each of them (D4). */
    /** The warning todos of a row that belong to the «fields to verify»: the one for a date before 1900 has its own banner and its own save gate (D-P4, W5-10). */
    const warningTodos = <T extends {field: string; severity?: string; reasonCode?: string}>(todos: T[] | undefined): T[] => (todos ?? []).filter((todo) => todo.severity === 'warning' && !isPreFloorDateTodo(todo));
    let todoWarningEntries = $derived(ops.flatMap((op) => withoutPossibleSplit(warningTodos(op.todos)).map((todo) => ({rowId: op.pairedWith ?? op.tempId, rowNumber: visualRowLabels.get(op.tempId) ?? '—', todo}))));
    let todoWarningsExpanded = $state(false);
    // Folded by default: with evidence tables attached, an expanded banner can be taller
    // than the viewport and push the grid — the thing the user has to fix — off-screen.
    let todoBlockersExpanded = $state(false);
    let todoWarningRowCountAll = $derived(ops.filter((op) => warningTodos(op.todos).length > 0).length);
    let todoWarningRowCount = $derived(ops.filter((op) => withoutPossibleSplit(warningTodos(op.todos)).length > 0).length);
    let possibleSplitEntries = $derived(buildSplitEntries(ops, (tempId) => visualRowLabels.get(tempId) ?? '—'));
    /** The rows dated before 1900 (D-P4, W5-10): a warning per row in the banner, one confirmation at save. */
    let preFloorEntries = $derived(buildPreFloorEntries(ops, (tempId) => visualRowLabels.get(tempId) ?? '—'));
    let splitCreateEntry = $state<PossibleSplitEntry | null>(null);
    function linkSplitEvent(tempId: string, eventId: number) {
        ops = ops.map((d) => {
            if (d.tempId !== tempId) return d;
            const merged = {...d, fields: {...d.fields, asset_event_id: eventId}};
            if (merged.todos?.length) {
                merged.todos = remainingTodos(merged.todos, merged.fields);
                if (merged.todos.length === 0) delete merged.todos;
            }
            return merged;
        });
    }
    // «Fill from price history» (project 79, STK-4b): the rows with an open `reward_value` todo get the asset's close of
    // that very day, per unit, from the backend's one reader; the outcome is a count shown in the blockers banner.
    let rewardFillPending = $derived(rewardFillCandidates(ops).length);
    let rewardFillRunning = $state(false);
    let rewardFillResult = $state<(RewardFillCounts & {failed: boolean}) | null>(null);
    async function fillRewardsFromHistory() {
        const candidates = rewardFillCandidates(ops);
        if (candidates.length === 0 || rewardFillRunning) return;
        rewardFillRunning = true;
        try {
            const asked = candidates.filter((candidate) => candidate.assetId != null);
            const answers = asked.length > 0 ? await fetchRewardValues(asked.map((candidate) => ({assetId: candidate.assetId as number, date: candidate.date}))) : [];
            if (answers === null) {
                rewardFillResult = {filled: 0, noPrice: 0, noHistory: 0, failed: true};
                return;
            }
            const fill: RewardFillAnswer[] = candidates.map((candidate) => {
                if (candidate.assetId == null) return {tempId: candidate.tempId, status: 'NO_HISTORY', value: null};
                const answer = answers[asked.indexOf(candidate)];
                return {tempId: candidate.tempId, status: answer?.status ?? 'NO_PRICE_THAT_DAY', value: answer?.suggestion ? {code: answer.suggestion.code, amount: answer.suggestion.amount} : null};
            });
            const result = applyRewardFill(ops, fill);
            ops = result.ops;
            rewardFillResult = {...result.counts, failed: false};
            notify({name: 'tx.bulk.rewards.filled', detail: {...result.counts}});
        } finally {
            rewardFillRunning = false;
        }
    }
    let splitCreateAsset = $derived(splitCreateEntry?.assetId != null ? getAssetInfo(splitCreateEntry.assetId) : null);
    /** Human-readable list of the auto-derived fields still awaiting verification (for the Save-gate dialog). */
    let todoWarningItems = $derived(ops.flatMap((op) => warningTodos(op.todos).map((todo) => resolveBrimTodoMessage(todo, $t) || todo.field)));
    // 66 F7-c1 (§14.2): while the charges of a parent are being read, the batch is not complete: «Save all» waits.
    let commitDisabled = $derived(committing || ops.length === 0 || actionCount === 0 || hasTodoBlockers || chargesInFlight.size > 0);

    // -------------------------------------------------------------------------
    // Nested FormModal (Bugfix-5 §A4): "+ Add row" + row-action "Edit single".
    // -------------------------------------------------------------------------
    let formOpen = $state(false);
    let formMode = $state<'create' | 'edit'>('create');
    let formItems = $state<FormModalItems | null>(null);
    /** Set to a tempId when the FormModal is editing an existing draft row.
     *  When null, a successful Save = push as a brand-new row. */
    let formEditingTempId = $state<string | null>(null);
    /** Bug15-fix: monotonic counter incremented on every open to guarantee
     *  the FormModal's $effect re-fires even when `open` stays `true`. */
    let formKey = $state(0);
    /** 66 F7-b: the Form's charges section is editable (`allowChargeEdits`): the Bulk saves what it hands back. Off only
     *  when the charges of the parent it opens on could not be read: the section is then read-only. */
    let formChargeEdits = $state(true);
    /** 66 F7-d: the saved row the Form highlights — the one the user came from with «Open». */
    let formHighlightTxId = $state<number | null>(null);
    /** 66 TL-11: the same for a new row, which has no id: its key (`op-<tempId>`). */
    let formHighlightKey = $state<string | null>(null);
    /** Guards the charges' read before a parent's Form: an answer for an older open is dropped. */
    let chargesReadRequest = 0;

    // PickerModal (Plan B Step 9): "Search & add" existing DB transactions.
    let pickerOpen = $state(false);
    let pickerExcludeIds = $derived(new Set(ops.filter((d) => opTxId(d) != null).map((d) => opTxId(d)!)));
    // PickerModal reads from txStore directly (Plan C Step 2)

    // -------------------------------------------------------------------------
    // ImportWizardModal (Phase 07 Part 5 v5 M1→M4): BRIM Import Wizard → BulkModal bridge.
    // -------------------------------------------------------------------------
    let importWizardOpen = $state(false);
    let importGuideBulkReady = $state(false);
    let importGuideBulkProgress = $state<{current: number; total: number} | undefined>(undefined);
    let pendingCreateTransactions = $derived.by<TransactionCreateItem[]>(() =>
        ops.flatMap((op) => {
            if (op.op !== 'create') return [];
            return [buildCreatePayload(opToTxFields(op), getTypeRule(op.fields.type as TransactionTypeCode)) as TransactionCreateItem];
        }),
    );
    /** DB transaction ids the user has marked for deletion in the bulk editor. Passed to the
     *  import wizard so DB-duplicate detection drops matches against to-be-deleted rows — a
     *  re-imported row is not flagged as a duplicate of a transaction that is about to go. */
    let pendingDeleteTxIds = $derived.by<number[]>(() => ops.flatMap((op) => (op.op === 'edit' && op.markedDelete ? [op.txId] : [])));

    async function onImportBatch(creates: Array<{tx: TransactionCreateItem; todos: ImportTodo[]}>, guideProgress?: {current: number; total: number}) {
        const newOps = creates.map((item) => {
            const op = txCreateItemToPendingOp(item.tx, nextCreatedSeq);
            if (item.todos.length > 0) op.todos = item.todos;
            // Q-J57-5 (a) and Q-J57-1 (c): a row the plugin left without a cost mode starts in Auto where its type takes a
            // cost, so the hand-over's validation costs it or refuses it and leads to it; a cost the plugin wrote, or a
            // blocking cost todo, starts it in Manual.
            op.fields.cost_basis_mode = initialCostBasisMode({mode: op.fields.cost_basis_mode, cost: op.fields.cost_basis_override, costAllowed: costBasisModeAllowed(op.fields), autoAllowed: getTypeRule(op.fields.type).costBasisAuto}, item.todos);
            return op;
        });
        const linked = linkPairedImportOps(newOps);
        ops = linkImportedCharges([...ops, ...linked], creates, newOps, pendingSplits);
        importGuideBulkReady = true;
        importGuideBulkProgress = guideProgress;
        importWizardOpen = false;
        toasts.success($t('importWizard.importedCount', {values: {n: creates.length}}));
        // Every hand-over is validated once, whatever its size (D5): above the auto threshold the
        // editor would otherwise say nothing until "Validate now". Later edits follow the usual rules.
        // The validation checks the state its draft key names, and the key effect names the new rows only once this
        // call has returned: wait for it, or the verdict comes back «stale» and is dropped — nothing shown above the
        // threshold, and no lead to a refused row (Q-J57-4). The manual trigger cancels the run the effect queued.
        await tick();
        scheduler.trigger('manual');
    }

    // BUG-C7: Suggest picker — opens PickerModal filtered to importable candidates
    let suggestPickerOpen = $state(false);
    function openSuggestPicker() {
        suggestPickerOpen = true;
        suggestPickerSeen = true;
    }

    function openPicker() {
        pickerOpen = true;
    }
    /**
     * Saved rows (in the store) join the Bulk as unchanged edits, the way the picker brings them: the pairs collapsed, a
     * parent adopting its charges already here and a charge joining its parent (66 F7-b, §11.6), the group of a charge the
     * user brought opened (F7-c1, §14.7), the charges of a saved parent read (§14.2). Returns the operations added.
     */
    function addSavedRows(txIds: readonly number[]): PendingOp[] {
        const existing = new Set(ops.filter((d) => opTxId(d) != null).map((d) => opTxId(d)!));
        const newOps: PendingOp[] = [];
        for (const id of txIds) {
            if (existing.has(id) || !txStoreGet(id)) continue;
            existing.add(id);
            newOps.push(editOpFromTx(id, {addedViaPicker: true}));
        }
        if (newOps.length === 0) return [];
        const collapsed = collapsePairedOps(newOps);
        const ownedBefore = new Set(ops.filter((d) => d.chargeOf !== undefined).map((d) => d.tempId));
        ops = adoptCharges([...ops, ...collapsed], txStoreGet);
        const brought = ops.filter((d) => d.chargeOf !== undefined && !ownedBefore.has(d.tempId) && !d.loadedWithParent && isUnderParent(d, ops)).map((d) => d.chargeOf!);
        if (brought.length > 0) expandedParents = new Set([...expandedParents, ...brought]);
        loadMissingCharges(collapsed);
        return collapsed;
    }

    function handlePickerAdd(rows: TXReadItem[]) {
        addSavedRows(rows.map((r) => r.id));
        pickerOpen = false;
        suggestPickerOpen = false;
        lastSuggestKey = ''; // BUG-C10: force re-trigger suggest after import
    }

    /** Aggregated tag suggestions: union of tags in current ops +
     *  `availableTags` (sourced from the loaded transactions table). Drives
     *  the autocomplete in the nested FormModal's tag field (Bugfix-5 §U20
     *  client-side MVP). */
    let aggregatedTags = $derived.by<string[]>(() => {
        const seen = new Set<string>(availableTags);
        for (const d of ops) for (const tg of d.fields.tags ?? []) if (tg) seen.add(tg);
        return [...seen].sort((a, b) => a.localeCompare(b));
    });

    // The nested Form: opened on a row, «Open» to another row, «Apply» written onto the rows; the «Link» panel
    // (`bulkFormBridge.svelte.ts`).
    const {openAddRowForm, handleEditRowClick, confirmRestoreAndEdit, handleFormOpenTransaction, handleFormOpenRow, openEditRowForm, handleFormPushed, handleFormDeletePreview, openLinkPanel, confirmLinkPanel, unlinkSelectedRows} = createBulkFormBridge(ctx);

    // Cast to `never` is required because DataTable<T> is generic and Svelte 5
    // template attribute type-checking can't refine through the bind:this ref.
    // Doing this in script keeps the template free of `as` casts (parser-friendly).
    let tableRefForToggle = $derived(tableRef as never);
    // 66 TL-14: a context row has no action, so no ⋮ and no menu.
    let rowActionsForTable = $derived(((row: PendingOp) => (isContextRow(row) ? [] : rowActions)) as never);

    /** 66 FIX-1: the new rows the open Form will remove on «Apply» («Delete…» of its role-break window), shown going
     *  meanwhile. A preview only: `ops` changes on «Apply»; closing the Form clears it. */
    let formDeletePreview = $state.raw<ReadonlySet<string>>(new Set());

    /** The status a row shows: a row the open Form will remove shows as the Bulk's deletions do. */
    function shownStatus(row: PendingOp): 'new' | 'edited' | 'original' | 'delete' {
        return formDeletePreview.has(row.tempId) ? 'delete' : deriveStatus(row);
    }

    /** Row background tint by status for immediate visual recognition.
     *  Color is purely status-based — paired nature is visible from Da:/A: rendering. */
    function getRowClass(row: PendingOp): string {
        if (isContextRow(row)) return 'tx-bulk-row-context';
        const highlight = highlightedIssueIds.has(row.tempId) ? 'highlighted ' : '';
        if (row.todos?.some((t) => t.severity === 'blocker')) return `${highlight}row-todo-blocker`;
        const st = shownStatus(row);
        if (st === 'delete') return `${highlight}row-deleted`;
        if (st === 'new') return `${highlight}row-appended`;
        if (st === 'edited') return `${highlight}row-edited`;
        return highlight;
    }

    /** A row the selection's «Reset» acts on: changed or marked for deletion, or half of a split or a merge still waiting
     *  for the save — `resetRows` undoes those too, and a row in a pending split can read «original» (77 SEL-E). */
    function hasPendingChange(row: PendingOp): boolean {
        const status = deriveStatus(row);
        if (status === 'edited' || status === 'delete') return true;
        if (row.op === 'edit' && pendingSplits.some((s) => s.id_a === row.txId || s.id_b === row.txId)) return true;
        if (row.op === 'edit') return pendingPromotes.some((p) => p.id_a === row.txId || p.id_b === row.txId);
        return !!row.link_uuid && pendingPromotes.some((p) => p.link_uuid_a === row.link_uuid || p.link_uuid_b === row.link_uuid);
    }

    /** The body that scrolls, which holds the table and its selection panel. */
    let bulkBodyEl: HTMLElement | undefined = $state();
    /** The Save button: the Import guide's «save all» step and the Bulk guide's «save» step both point at it. */
    let commitButtonEl: HTMLElement | undefined = $state();
    /** Rows currently selected in the bulk DataTable (for inline toolbar). */
    let bulkTableSelectedRows = $state<PendingOp[]>([]);

    // Merging two rows into a pair: from the selection, from the suggestions, «Merge all» (`bulkPromoteSuggest.svelte.ts`).
    const promote = createBulkPromoteSuggest(ctx);
    const {handlePromoteSelected, onBulkPromoteMergeConfirm, reviewSuggestions, triggerPromoteFromSuggestion, mergeAllSuggestions} = promote;
    let selectedForPromote = $derived(promote.selectedForPromote);
    let promoteHint = $derived(promote.promoteHint);
    let bannerSuggestions = $derived(promote.bannerSuggestions);
    let mergeAllPairs = $derived(promote.mergeAllPairs);
    let importableSuggestions = $derived(promote.importableSuggestions);
    let suggestPickerIncludeIds = $derived(promote.suggestPickerIncludeIds);
    let unseenSuggestionCount = $derived(promote.unseenSuggestionCount);
    let fxMarketCache = $derived(promote.fxMarketCache);
    let allSuggestions = $derived(promote.allSuggestions);

    // The menu of a row and the actions of the selection (`bulkRowMenu.svelte.ts`).
    const rowMenu = createBulkRowMenu(ctx, {
        handleEditRowClick,
        getPartnerOp,
        cloneRow,
        handleSplitRow,
        undoSplit,
        openSuggestPicker,
        deriveStatus,
        markDelete,
        removeRow,
        chargesUnread,
        chargesUnreadReason,
        resetRow,
        parentChargesMissing,
        resetRows,
        openLinkPanel,
        unlinkSelectedRows,
        requestDelete,
        handlePromoteSelected,
        hasPendingChange,
    });
    let rowActions = $derived(rowMenu.rowActions);
    let bulkActionsForTable = $derived(rowMenu.bulkActionsForTable);

    // The onboarding guides: their anchors, the Import guide's hand-over, the Bulk guide's steps (`bulkGuide.svelte.ts`).
    createBulkGuide(ctx);

    /** 66 F7-c1: a charge under its parent never opens a page (`DataTable`'s `opensPage`, `paginateFlat`). */
    function opensGridPage(row: PendingOp): boolean {
        // 66 TL-14: a context row opens a page; the lost charges it leads follow it.
        return !indentedIds.has(row.tempId) && !ledByContext.has(row.tempId);
    }

    /** 66 TL-4 (P-2 = C, was F7-c1 §13.5): every drawn row has its checkbox, a charge under its parent too — ticking the
     *  parent never ticks its charges, nor the reverse. Only the half a merge hides (`pairedWith`) is never selectable. */
    function isGridRowSelectable(row: PendingOp): boolean {
        // 66 TL-14: a context row is no operation: no checkbox, no click, no double-click.
        return row.pairedWith === undefined && !isContextRow(row);
    }

    // 66 C21: the half a merge hides (`pairedWith`) leaves the selection: «Reset selected» would reset it alone and break
    // the pair still waiting for the save. 66 TL-4: a selected row that goes under its parent (a «Restore», a link in the
    // parent's Form) keeps its tick (it was F7-c1 §14.6).
    let hiddenPairHalves = $derived(new Set(ops.filter((op) => op.pairedWith !== undefined).map((op) => op.tempId)));
    $effect(() => {
        const hidden = hiddenPairHalves;
        untrack(() => {
            for (const row of bulkTableSelectedRows) if (hidden.has(row.tempId)) tableRef?.toggleRowSelectionById(row.tempId);
        });
    });

    /**
     * 66 F7-c1: clicks the grid's HTML cells cannot handle themselves, caught in the capture phase before the row's own
     * handlers: the chip of a parent toggles its group and nothing else (no selection, no menu, no Form). A double-click
     * on an indented row reaches the table's own handler (66 TL-4: the row is selectable), so the Form opens once.
     */
    function captureChargeChip(node: HTMLElement) {
        const onClick = (ev: MouseEvent) => {
            // 66 TL-14: «was under» jumps to the parent's row, and nothing else.
            const wasUnder = (ev.target as HTMLElement | null)?.closest?.('[data-tx-bulk-was-under]') as HTMLElement | null;
            if (wasUnder) {
                ev.preventDefault();
                ev.stopPropagation();
                const target = wasUnder.getAttribute('data-tx-bulk-was-under');
                if (target) void jumpToTodoRow(target);
                return;
            }
            const chip = (ev.target as HTMLElement | null)?.closest?.('[data-tx-bulk-charges-toggle]') as HTMLElement | null;
            if (!chip) return;
            ev.preventDefault();
            ev.stopPropagation();
            const parentTempId = chip.getAttribute('data-tx-bulk-charges-toggle');
            if (parentTempId) toggleGroup(parentTempId);
        };
        const onDblClick = (ev: MouseEvent) => {
            const target = ev.target as HTMLElement | null;
            if (target?.closest?.('[data-tx-bulk-charges-toggle], [data-tx-bulk-was-under]')) {
                ev.preventDefault();
                ev.stopPropagation();
            }
        };
        node.addEventListener('click', onClick, true);
        node.addEventListener('dblclick', onDblClick, true);
        return {
            destroy() {
                node.removeEventListener('click', onClick, true);
                node.removeEventListener('dblclick', onDblClick, true);
            },
        };
    }

    function handleBulkTableSelectionChange(selectedIds: string[]) {
        const idSet = new Set(selectedIds);
        bulkTableSelectedRows = ops.filter((d) => idSet.has(d.tempId));
    }

    // -------------------------------------------------------------------------
    // 66 F7-d (§20.5, §21.2, §22): U3, «Link» on the selection — one parent and its charges, saved with «Save all»
    // -------------------------------------------------------------------------

    /** What «Link» does with the selection, on the rows as they are now (`bulkLinkSelection`). */
    let bulkLinkState = $derived.by(() => {
        const selected = bulkTableSelectedRows.map((row) => ops.find((op) => op.tempId === row.tempId)).filter((op): op is PendingOp => op !== undefined);
        return bulkLinkSelection(selected, ops, txStoreGet, {roleOf: (type) => getTypeRule(type).chargeRole, canEdit: (brokerId) => canEditBroker(brokerId)}, (op) => postSplitType(op, pendingSplits));
    });
    /** Why «Link» is off, naming the row by its reference (`bulkRowRef`). */
    let bulkLinkHint = $derived(bulkLinkState.kind === 'disabled' ? $t(`transactions.chargesLink.reason.${bulkLinkState.reason}`, {values: {type: transactionTypeName($t, bulkLinkState.params.type), ref: bulkRowRef(bulkLinkState.params.op)}}) : '');
    /** The open panel of «Link»: the parent and the charges by `tempId`, and what the panel shows — with the charges
     *  the parent already has in the Bulk (`linked`, DLG-1), drawn in «After» before the ones being linked. */
    let linkPanel = $state<BulkLinkPanel | null>(null);

    /** «Delete selected» (66 F7-c2): the rows taken at the click; the selection empties once the choice is made. */
</script>

<ModalBase {open} maxWidth="none" onRequestClose={requestClose} testId="tx-bulk-modal" allowOverflow={true} contentClass="max-w-[95vw] w-[95vw]">
    <div class="flex flex-col max-h-[90vh] min-h-[50vh]" data-testid="tx-bulk-modal-root" data-busy={scheduler.state.isPending || scheduler.state.isValidating || committing} data-validate-runs={scheduler.state.validateRuns}>
        <!-- Header -->
        <div class="flex items-center justify-between p-5 pb-4 border-b border-lf-subtle shrink-0">
            <h2 class="text-lg font-semibold text-lf-primary" data-testid="tx-bulk-title" use:guideAnchor={'transaction.bulk.workspace'}>
                📋 {$t('transactions.bulk.title', {values: {total: topRows.length}})}
                {#if actionCount > 0}
                    <span class="text-sm font-normal text-lf-muted">
                        ({#if newCount > 0}<span class="text-lf-success">{newCount} {$t('transactions.bulk.stateNew')}</span>{/if}{#if newCount > 0 && (editedCount > 0 || deleteCount > 0)}
                            ·
                        {/if}{#if editedCount > 0}<span class="text-lf-warning">{editedCount} {$t('transactions.bulk.stateEdit')}</span>{/if}{#if editedCount > 0 && deleteCount > 0}
                            ·
                        {/if}{#if deleteCount > 0}<span class="text-lf-danger">{deleteCount} {$t('transactions.bulk.stateDel')}</span>{/if}{#if pendingSplits.length > 0}
                            · <span class="text-purple-600 dark:text-purple-400" data-testid="split-queued-badge">⚡ {$t('transactions.bulk.splitQueued', {values: {n: pendingSplits.length}})}</span>{/if})
                    </span>
                {/if}
            </h2>
            <CloseButton onclick={requestClose} data-testid="tx-bulk-close" />
        </div>

        <!-- Banners -->
        <TxBulkBanners
            bind:commitFailed
            bind:formError
            {fxMarketCache}
            {issues}
            bind:issuesDismissed
            {lastDraftKey}
            {lastIssueDraftKey}
            {ops}
            bind:promoteAllOpen
            bind:promoteBannerSeen
            {syncFxLoading}
            {tableRef}
            bind:todoBlockersExpanded
            bind:todoWarningsExpanded
            {allSuggestions}
            {balanceIssues}
            {bannerSuggestions}
            {fieldIssues}
            {hasPairedDelete}
            {hasWacFxIssues}
            {mergeAllPairs}
            {resolverCtx}
            {showIssuesBanner}
            {todoBlockerEntries}
            {todoWarningEntries}
            {todoWarningRowCount}
            {visibleOps}
            {AUTO_VALIDATE_THRESHOLD}
            {bulkDisplayText}
            {getIssueRows}
            {getVisualRowLabel}
            {handleSyncFx}
            {issueRowsLabel}
            {jumpToIssue}
            {jumpToTodoRow}
            {triggerPromoteFromSuggestion}
            {possibleSplitEntries}
            {preFloorEntries}
            onSplitCreate={(entry) => (splitCreateEntry = entry)}
            onSplitLink={linkSplitEvent}
            {rewardFillPending}
            {rewardFillRunning}
            {rewardFillResult}
            onRewardFill={fillRewardsFromHistory}
        />

        <!-- Toolbar (Bugfix-2 §U9: action buttons right-aligned, most important first
             from the right via flex-row-reverse).
             Bugfix-5 §A4: `+ Add row` re-introduced — opens a nested
             TransactionFormModal that pushes its draft into the grid (no
             commit) so the user gets the structured single-row UX while
             staying in the bulk batch. -->
        <TxBulkToolbar bind:importWizardOpen bind:maxDeltaDays {pendingSplits} {importableSuggestions} {tableRefForToggle} {visibleOps} {deriveStatus} {openAddRowForm} {openPicker} {openSuggestPicker} {resetAll} />

        <!-- DataTable body -->
        <div class="flex-1 min-h-0 overflow-y-auto px-3 py-2" data-testid="tx-bulk-body" bind:this={bulkBodyEl} use:captureChargeChip>
            <DataTable
                bind:this={tableRef}
                data={gridRowsShown}
                selectionData={visibleOps}
                opensPage={opensGridPage}
                isRowSelectable={isGridRowSelectable}
                {columns}
                getRowId={(d) => d.tempId}
                storageKey="tx-bulk-modal"
                enableSelection={true}
                enableColumnFilters={false}
                enablePagination={true}
                alwaysShowPagination={true}
                defaultPageSize={25}
                pageSizeOptions={[5, 10, 25, 50, 0]}
                enableSorting={true}
                onSortChange={(sort) => (dateSortDirection = sort?.direction ?? 'asc')}
                enableColumnVisibility={true}
                enableActions={true}
                actionsColumnWidth="64px"
                rowActions={rowActionsForTable}
                bulkActions={bulkActionsForTable}
                selectionPanel={true}
                onSelectionChange={handleBulkTableSelectionChange}
                stickyActions={false}
                {getRowClass}
                onRowDoubleClick={(row) => handleEditRowClick(row)}
            />
        </div>

        <!-- Footer (Bugfix-4 §U16: validate-now on the left, no duplicate chip
             /issue-count — the green/warning banners above are the single
             source of truth for validate state). -->
        <div class="flex items-center justify-between gap-2 px-5 py-3 border-t border-lf-subtle shrink-0 text-xs">
            <div class="flex items-center gap-2 flex-wrap" use:guideAnchor={'transaction.bulk.validation'}>
                <Button label={$t('transactions.validate.now')} icon={Zap} display="auto" hideWordBelow="sm" variant="ghost-strong" size="sm" onclick={() => scheduler.trigger('manual')} data-testid="tx-bulk-validate-now" />
                {#if scheduler.state.isValidating || scheduler.state.isPending}
                    <span class="text-[11px] text-lf-muted" data-testid="tx-bulk-validating">{$t('transactions.validate.validating')}</span>
                {:else if isFreshlyValid && !formError && !commitFailed}
                    <span class="text-lf-success text-xs flex items-center gap-1" data-testid="tx-bulk-valid">
                        <Check size={14} />
                        {$t('transactions.validate.ok')}
                    </span>
                {/if}
            </div>
            <div class="flex items-center gap-2">
                <Button label={$t('common.cancel')} icon={X} display="auto" hideWordBelow="sm" variant="secondary" onclick={requestClose} data-testid="tx-bulk-cancel" />
                <Button
                    bind:element={commitButtonEl}
                    label={$t('common.saveAll')}
                    icon={Save}
                    display="auto"
                    hideWordBelow="sm"
                    variant="primary"
                    disabled={commitDisabled}
                    busy={committing}
                    busyLabel={$t('common.saving')}
                    reason={hasTodoBlockers && !committing ? $t('importWizard.todoBlockerCommitHint') : undefined}
                    reasonCode="todo-blockers"
                    onclick={requestCommit}
                    data-testid="tx-bulk-commit"
                />
            </div>
        </div>
    </div>
</ModalBase>

<!-- The questions before saving, merging, closing or restoring a row (`BulkConfirmDialogs.svelte`). -->
<BulkConfirmDialogs
    bind:confirmWarningsOpen
    bind:confirmPreFloorOpen
    bind:confirmSuggestionsOpen
    bind:suggestPickerSeen
    bind:promoteBannerSeen
    bind:promoteAllOpen
    bind:confirmCloseOpen
    bind:confirmEditDeleteOpen
    bind:confirmEditDeleteRow
    {todoWarningRowCountAll}
    {todoWarningItems}
    {requestCommitPastWarnings}
    {preFloorEntries}
    {commit}
    {unseenSuggestionCount}
    {requestCommitPastSuggestions}
    {reviewSuggestions}
    {mergeAllPairs}
    {mergeAllSuggestions}
    {confirmDiscardAndClose}
    {confirmRestoreAndEdit}
/>

<!-- Bugfix-5 §A4: nested single-row form. `commitOnSave={false}` makes the
     Save button push the collected draft back to the bulk grid instead of
     committing to the backend; `unlockImmutable={true}` lets the user change
     `type` and `broker` even when editing an existing draft (deep-edit). -->
<TransactionFormModal
    open={open && formOpen}
    mode={formMode}
    items={formItems}
    {defaultBrokerId}
    commitOnSave={false}
    unlockImmutable={formMode === 'edit'}
    availableTags={aggregatedTags}
    zIndex={70}
    openKey={formKey}
    getBulkContext={() => getBulkContextExcluding(formEditingTempId)}
    allowChargeEdits={formChargeEdits}
    bulkCandidates={formBulkCandidates}
    bulkSavedGroup={formSavedGroup}
    groupSync={formEditingTempId != null && newGroupOf(ops, formEditingTempId) !== null}
    getWacResult={(tempId) => {
        // Direct lookup (standalone ADJUSTMENT)
        const direct = wacResults.get(tempId);
        if (direct) return direct;
        // Partner lookup (paired TRANSFER — WAC is on the receiver/hidden op)
        const partnerOp = getPartnerOp(tempId);
        if (partnerOp) return wacResults.get(partnerOp.tempId) ?? partnerOp._wacCache ?? null;
        // Fallback to own op's cache (e.g. after Map was cleared)
        const selfOp = ops.find((o) => o.tempId === tempId);
        return selfOp?._wacCache ?? null;
    }}
    editingTempId={formEditingTempId}
    onOpenTransaction={(id) => void handleFormOpenTransaction(id)}
    onOpenRow={handleFormOpenRow}
    onDeletePreview={handleFormDeletePreview}
    highlightTxId={formHighlightTxId}
    highlightKey={formHighlightKey}
    pendingTxIds={pendingTxIds.size > 0 ? pendingTxIds : null}
    onClose={() => {
        formOpen = false;
        formEditingTempId = null;
        formDeletePreview = new Set();
    }}
    onPushDraft={handleFormPushed}
/>

<!-- Plan B Step 9: PickerModal for adding existing DB transactions -->
<!-- 66 F7-c2: the panel V1 inside the Bulk — what to do with the linked charges of the parents being deleted. «already
     saved» marks the saved rows (DLG-1): here new and saved rows mix. -->
<TxChargesActionModal
    open={deletePanel != null}
    mode="deleteParent"
    parents={deletePanel?.parents ?? []}
    charges={deletePanel?.charges ?? []}
    parentRefs={deletePanel?.parentRefs}
    chargeRefs={deletePanel?.chargeRefs}
    counts={deletePanel?.plan.counts}
    markSaved
    onChoose={chooseDelete}
    onCancel={cancelDelete}
    zIndex={70}
/>

<!-- 66 F7-d: «Link» inside the Bulk (U3) — the parent and its charges, linked on «Save all». -->
<TxChargesActionModal
    open={linkPanel != null}
    mode="link"
    parents={linkPanel ? [linkPanel.parent] : []}
    charges={linkPanel?.charges ?? []}
    parentRefs={linkPanel ? [linkPanel.parentRef] : undefined}
    chargeRefs={linkPanel?.chargeRefs}
    linked={linkPanel?.linked ?? []}
    linkedRefs={linkPanel?.linkedRefs}
    onConfirm={confirmLinkPanel}
    onCancel={() => (linkPanel = null)}
    zIndex={70}
/>

<TransactionPickerModal open={pickerOpen} excludeIds={pickerExcludeIds} onAdd={handlePickerAdd} onClose={() => (pickerOpen = false)} />

<!-- BUG-C7: Suggest picker — opens PickerModal filtered to importable candidates -->
<TransactionPickerModal open={suggestPickerOpen} excludeIds={pickerExcludeIds} includeIds={suggestPickerIncludeIds} onAdd={handlePickerAdd} onClose={() => (suggestPickerOpen = false)} />

<!-- Plan D2 Step C4: PromoteMergeModal for resolving divergent fields during promote -->
<PromoteMergeModal
    open={promoteMergeOpen}
    txA={promoteMergeData?.txA}
    txB={promoteMergeData?.txB}
    targetTypeLabel={promoteMergeData?.targetTypeLabel ?? ''}
    {availableTags}
    onConfirm={onBulkPromoteMergeConfirm}
    onCancel={() => {
        promoteMergeOpen = false;
        promoteMergeData = null;
    }}
/>

<!-- Phase 07 Part 5 v5 M1: BRIM Import Wizard -->
<EventCreateMiniModal
    open={splitCreateEntry !== null}
    assetId={splitCreateEntry?.assetId ?? 0}
    assetName={splitCreateAsset?.display_name ?? splitCreateEntry?.ticker ?? ''}
    assetCurrency={splitCreateAsset?.currency ?? 'USD'}
    defaultDate={splitCreateEntry?.date ?? ''}
    suggestedAmount={splitCreateEntry?.suggestedRatio ?? ''}
    defaultEventType="ADJUSTMENT"
    zIndex={80}
    oncreated={(eventId) => {
        if (splitCreateEntry) linkSplitEvent(splitCreateEntry.tempId, eventId);
    }}
    onclose={() => (splitCreateEntry = null)}
/>
<ImportWizardModal open={importWizardOpen} zIndex={70} {defaultBrokerId} {pendingCreateTransactions} {pendingDeleteTxIds} onClose={() => (importWizardOpen = false)} {onImportBatch} />

<style>
    /* 66 TL-14: the context row of a saved parent — grey, as the row's tint of DataTable (`--dt-row-tint`), muted text. */
    :global(tr.tx-bulk-row-context:not(.highlighted)) {
        --dt-row-tint: var(--lf-surface-panel) !important;
    }

    :global(tr.tx-bulk-row-context td) {
        color: var(--lf-text-muted);
    }
</style>
