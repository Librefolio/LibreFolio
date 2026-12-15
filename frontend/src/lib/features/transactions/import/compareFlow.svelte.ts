/**
 * The side-by-side comparison of the wizard: the members of a lot duplicate, a pending duplicate against the row of the
 * bulk editor, and a parsed row against the transaction the archive already holds. The wizard keeps the duplicate state and
 * the names of brokers, assets and files; this module builds the columns and holds what the modal shows.
 */
import {zodiosApi} from '$lib/api';
import {toasts} from '$lib/stores/app/toastStore.svelte';
import {formatCurrencyAmountHtml} from '$lib/utils/currency/currencyFormat';
import type {CompareCell, CompareColumn, CompareField} from '$lib/features/transactions/import/TransactionCompareModal.svelte';
import {cmpSourceFromExisting, cmpSourceFromTx, compareTypeCellHtml, type CmpSource} from '$lib/features/transactions/import/importCompare';
import {compareTargetFor} from '$lib/features/transactions/import/importDedup';
import type {DuplicateGroup, MergedTx} from '$lib/features/transactions/import/importTypes';
import {txStoreGet} from '$lib/features/transactions/txStore.svelte';
import type {TXReadItem} from '$lib/features/transactions/types';

export interface CompareFlowDeps {
    /** The component's translator, read at every call so a language change is picked up. */
    t: (key: string, options?: {values?: Record<string, any>}) => string;
    getSourceFileName: (fileId: string) => string;
    getBrokerIdForTx: (mt: MergedTx) => number | null;
    getBrokerName: (brokerId: number) => string;
    getAssetDisplayName: (assetId: number | null | undefined) => string;
    resolverGroupMembers: (group: DuplicateGroup) => MergedTx[];
    resolverSelectionFor: (group: DuplicateGroup, rowIndex: number) => boolean;
    defaultKeeperIndices: (group: DuplicateGroup) => Set<number>;
    /** A "keep which" choice of the modal, written back to the resolver selection. */
    applyLotCompareKeep: (group: DuplicateGroup, keptIds: string[]) => void;
    duplicateGroups: () => DuplicateGroup[];
}

export function createCompareFlow({t, getSourceFileName, getBrokerIdForTx, getBrokerName, getAssetDisplayName, resolverGroupMembers, resolverSelectionFor, defaultKeeperIndices, applyLotCompareKeep, duplicateGroups}: CompareFlowDeps) {
    // N-way compare modal state — side-by-side comparison of lot-duplicate members or parsed-vs-DB rows
    let nwCompareOpen = $state(false);
    let nwCompareTitle = $state('');
    let nwCompareHint = $state<string | undefined>(undefined);
    let nwCompareFields = $state<CompareField[]>([]);
    let nwCompareColumns = $state<CompareColumn[]>([]);
    let nwCompareDefaultKept = $state<string[] | undefined>(undefined);
    let nwCompareResetKept = $state<string[] | undefined>(undefined);
    let nwCompareOnKeep = $state<((keptIds: string[]) => void) | undefined>(undefined);

    // ── N-way compare: shared source/cell/column builders ───────────────────

    /** Build the per-field comparison cells (display + normalized cmp token) for one column. */
    function buildCompareCells(src: CmpSource): Record<string, CompareCell> {
        const amountCell: CompareCell = src.cashAmount != null ? {display: formatCurrencyAmountHtml(src.cashAmount, src.cashCode ?? '', {showSign: true}), cmp: `${src.cashAmount.toFixed(2)}|${src.cashCode ?? ''}`, html: true} : {display: '—', cmp: ''};
        const assetName = getAssetDisplayName(src.assetId);
        return {
            date: {display: src.date || '—', cmp: src.date},
            type: src.type ? {display: compareTypeCellHtml(src.type, t(`transactions.types.${src.type}`) || src.type), cmp: src.type, html: true} : {display: '—', cmp: ''},
            amount: amountCell,
            broker: src.brokerId != null ? {display: getBrokerName(src.brokerId), cmp: String(src.brokerId)} : {display: '—', cmp: ''},
            asset: {display: assetName, cmp: `${src.assetId ?? ''}|${assetName.toLowerCase()}`},
            // Compared whitespace-insensitively, like the duplicate matcher: a description
            // re-wrapped by the bank is the same text and must not be flagged as a difference.
            description: {display: src.description.trim() || '—', cmp: src.description.toLowerCase().replace(/\s+/g, '')},
        };
    }

    function compareFieldDefs(): CompareField[] {
        return [
            {key: 'date', label: t('common.date')},
            {key: 'type', label: t('common.type')},
            // Left-aligned like every other field: the columns are transactions, not a
            // ledger, so nothing lines up under an amount to be read against it.
            {key: 'amount', label: t('common.amount')},
            {key: 'broker', label: t('common.broker')},
            {key: 'asset', label: t('common.asset')},
            {key: 'description', label: t('common.description')},
            {key: 'file', label: t('importWizard.sourceFile')},
        ];
    }

    /** A non-diffing provenance cell (the file column never counts as a "difference"). */
    function fileCell(label: string): CompareCell {
        return {display: label, cmp: ''};
    }

    function columnFromMergedTx(mt: MergedTx): CompareColumn {
        const fileName = getSourceFileName(mt.sourceFileId);
        return {
            id: String(mt.index),
            title: fileName,
            selectable: true,
            cells: {...buildCompareCells(cmpSourceFromTx(mt.tx, getBrokerIdForTx(mt))), file: fileCell(fileName)},
        };
    }

    /** Compare all members of an in-batch duplicate group (opened from step 3 or a step-4 badge). */
    function openLotCompare(group: DuplicateGroup) {
        const members = resolverGroupMembers(group);
        if (members.length < 2) return;
        nwCompareFields = compareFieldDefs();
        nwCompareColumns = members.map(columnFromMergedTx);
        nwCompareDefaultKept = members.filter((mt) => resolverSelectionFor(group, mt.index)).map((mt) => String(mt.index));
        nwCompareResetKept = [...defaultKeeperIndices(group)].map((i) => String(i));
        nwCompareOnKeep = (keptIds: string[]) => applyLotCompareKeep(group, keptIds);
        nwCompareTitle = `🔍 ${t('importWizard.compareModal.title', {values: {n: members.length}})}`;
        nwCompareHint = t('importWizard.compareModal.hint');
        nwCompareOpen = true;
    }

    /** Compare a bulk-modal pending duplicate against the matched unsaved transaction. */
    function openPendingCompare(mt: MergedTx) {
        const match = mt.dupPendingMatch;
        if (!match) return;
        const pendingLabel = t('importWizard.resolver.pendingEditor');
        const fileName = getSourceFileName(mt.sourceFileId);
        nwCompareFields = compareFieldDefs();
        nwCompareColumns = [
            {id: String(mt.index), title: fileName, selectable: false, cells: {...buildCompareCells(cmpSourceFromTx(mt.tx, getBrokerIdForTx(mt))), file: fileCell(fileName)}},
            {id: 'pending', title: pendingLabel, selectable: false, cells: {...buildCompareCells(cmpSourceFromTx(match)), file: fileCell(pendingLabel)}},
        ];
        nwCompareDefaultKept = undefined;
        nwCompareResetKept = undefined;
        nwCompareOnKeep = undefined;
        nwCompareTitle = `🔍 ${t('importWizard.compareModal.title', {values: {n: 2}})}`;
        nwCompareHint = t('importWizard.compareModal.hint');
        nwCompareOpen = true;
    }

    /**
     * Compare a parsed row against the existing transaction already in the database
     * (⚠ likely / ℹ possible). Fetches the existing tx from the store or API.
     */
    async function openDbCompare(mt: MergedTx) {
        if (!mt.dupMatches.length) return;
        const existingId = mt.dupMatches[0].existing_tx_id;
        let existing: TXReadItem | undefined = txStoreGet(existingId);
        if (!existing) {
            try {
                const results = (await zodiosApi.query_transactions_api_v1_transactions_get({
                    queries: {ids: [existingId], limit: 1},
                })) as unknown as TXReadItem[];
                existing = results[0] ?? undefined;
            } catch {
                toasts.error(t('importWizard.dupLoadFailed', {values: {id: String(existingId)}}));
                return;
            }
        }
        if (!existing) {
            toasts.error(t('transactions.errors.txNotFound', {values: {id: `#${existingId}`}}));
            return;
        }
        const fileName = getSourceFileName(mt.sourceFileId);
        const dbLabel = t('importWizard.compareModal.dbColumn', {values: {id: String(existingId)}});
        nwCompareFields = compareFieldDefs();
        nwCompareColumns = [
            {id: String(mt.index), title: fileName, selectable: false, cells: {...buildCompareCells(cmpSourceFromTx(mt.tx, getBrokerIdForTx(mt))), file: fileCell(fileName)}},
            {id: `db-${existingId}`, title: dbLabel, selectable: false, cells: {...buildCompareCells(cmpSourceFromExisting(existing)), file: fileCell('—')}},
        ];
        nwCompareDefaultKept = undefined;
        nwCompareResetKept = undefined;
        nwCompareOnKeep = undefined;
        nwCompareTitle = `🔍 ${t('importWizard.compareModal.title', {values: {n: 2}})}`;
        nwCompareHint = t('importWizard.compareModal.hint');
        nwCompareOpen = true;
    }

    /** Dispatch a step-4 status-badge click to the comparison the badge claims. */
    function openBadgeCompare(mt: MergedTx) {
        const target = compareTargetFor(mt);
        if (target === 'db') {
            void openDbCompare(mt);
            return;
        }
        if (target === 'pending') {
            openPendingCompare(mt);
            return;
        }
        if (target === 'lot') {
            const group = duplicateGroups().find((g) => g.key === mt.dupGroupKey);
            if (group) openLotCompare(group);
        }
    }

    function close() {
        nwCompareOpen = false;
    }

    return {
        get nwCompareOpen() {
            return nwCompareOpen;
        },
        get nwCompareTitle() {
            return nwCompareTitle;
        },
        get nwCompareHint() {
            return nwCompareHint;
        },
        get nwCompareFields() {
            return nwCompareFields;
        },
        get nwCompareColumns() {
            return nwCompareColumns;
        },
        get nwCompareDefaultKept() {
            return nwCompareDefaultKept;
        },
        get nwCompareResetKept() {
            return nwCompareResetKept;
        },
        get nwCompareOnKeep() {
            return nwCompareOnKeep;
        },
        openLotCompare,
        openPendingCompare,
        openDbCompare,
        openBadgeCompare,
        close,
    };
}
