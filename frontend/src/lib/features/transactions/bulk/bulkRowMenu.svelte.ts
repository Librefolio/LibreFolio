/**
 * bulkRowMenu.svelte.ts — the actions the Bulk editor offers on its rows (1.5, FS-E10b, moved out of
 * `TransactionBulkModal` unchanged): the menu of a row (edit, clone, split and its undo, the suggestion, «del», remove,
 * reset), each shown where it applies and off with its reason where it is blocked, and the actions of the selection on
 * the table's panel (reset, link and unlink the charges, delete, merge into a pair, 77 SEL-E).
 *
 * Both lists are deriveds of this module, read through the getters it returns; their labels read the translator from
 * `ctx`, so a change of language redraws them. The actions themselves are the editor's modules', handed in `actions`.
 */
import {Copy, Lightbulb, Link2, Pencil, Trash2, Undo2, Unlink, X} from 'lucide-svelte';
import type {BulkAction} from '$lib/components/table/types';
import type {PendingOp, PromoteSelection, SuggestEntry} from './txBulkTypes';
import type {BulkLinkSelection} from './bulkCharges';
import {unlinkableCharges} from './bulkCharges';

/** What the menus read of the editor. */
export interface BulkRowMenuContext {
    readonly ops: PendingOp[];
    readonly indentedIds: ReadonlySet<string>;
    readonly splitTxIdsSet: ReadonlySet<number>;
    readonly importableSuggestions: Array<{tempId: string; candidates: Array<{id: number}>}>;
    readonly bannerSuggestions: SuggestEntry[];
    readonly chargesReadFailed: ReadonlySet<number>;
    readonly selectedForPromote: PromoteSelection;
    readonly promoteHint: string;
    readonly bulkLinkState: BulkLinkSelection;
    readonly bulkLinkHint: string;
    /** The translator, read live: the labels follow a change of language. */
    readonly translate: (key: string, options?: Record<string, unknown>) => string;
}

/** The editor's actions the menus run. */
export interface BulkRowMenuActions {
    handleEditRowClick(row: PendingOp): void;
    getPartnerOp(mainTempId: string): PendingOp | undefined;
    cloneRow(tempId: string): unknown;
    handleSplitRow(row: PendingOp): void;
    undoSplit(row: PendingOp): void;
    openSuggestPicker(): void;
    deriveStatus(op: PendingOp): 'new' | 'edited' | 'original' | 'delete';
    markDelete(tempId: string): unknown;
    removeRow(tempId: string): void;
    chargesUnread(row: PendingOp): 'loading' | 'failed' | null;
    chargesUnreadReason(row: PendingOp): string | null;
    resetRow(tempId: string): unknown;
    parentChargesMissing(row: PendingOp): boolean;
    resetRows(tempIds: readonly string[]): void;
    openLinkPanel(): void;
    unlinkSelectedRows(tempIds: string[]): void;
    requestDelete(tempIds: readonly string[], fromSelection: boolean): Promise<void>;
    handlePromoteSelected(): void;
    hasPendingChange(row: PendingOp): boolean;
}

export function createBulkRowMenu(ctx: BulkRowMenuContext, actions: BulkRowMenuActions) {
    const {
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
    } = actions;
    const tr = (key: string, options?: Record<string, unknown>): string => ctx.translate(key, options);

    let rowActions = $derived([
        {
            id: 'edit-single',
            icon: Pencil,
            label: () => tr('transactions.bulk.editSingle') || 'Edit row',
            onClick: (row: PendingOp) => handleEditRowClick(row),
            // A pair whose partner sits on a broker the user cannot read is not edited from here: off, saying why (77 SEL-M)
            blocked: (row: PendingOp) => (getPartnerOp(row.tempId)?.inaccessible ? {hint: () => tr('transactions.bulk.editPartnerInaccessible'), reason: 'partner-inaccessible'} : null),
            // 66 F7-c1: an indented row keeps «Edit row» — on touch and from the keyboard it is the double-click's twin.
        },
        {
            id: 'clone',
            icon: Copy,
            label: () => tr('transactions.bulk.cloneRow') || 'Clone row',
            // 66 TL-3: offered on a charge under its parent again (the FEE consultant); its copy is free (66 TL-10).
            onClick: (row: PendingOp) => void cloneRow(row.tempId),
        },
        {
            id: 'split',
            icon: Unlink,
            label: () => tr('transactions.actions.split') || 'Split pair',
            onClick: (row: PendingOp) => handleSplitRow(row),
            visible: (row: PendingOp) => {
                if (ctx.indentedIds.has(row.tempId)) return false;
                // Hide if already split-queued
                if (row.op === 'edit' && ctx.splitTxIdsSet.has((row as any).txId)) return false;
                // Has a hidden partner → can split
                if (getPartnerOp(row.tempId)) return true;
                // New paired (any kind: link_uuid shared or dual-form)
                if (row.op === 'create') {
                    const t = row.fields.type;
                    if (t === 'TRANSFER' || t === 'CASH_TRANSFER' || t === 'FX_CONVERSION') return true;
                }
                return false;
            },
        },
        {
            id: 'undo-split',
            icon: Undo2,
            label: () => tr('transactions.bulk.undoSplit') || 'Undo split',
            onClick: (row: PendingOp) => undoSplit(row),
            visible: (row: PendingOp) => !ctx.indentedIds.has(row.tempId) && row.op === 'edit' && ctx.splitTxIdsSet.has((row as any).txId),
        },
        {
            id: 'suggest',
            icon: Lightbulb,
            label: () => tr('transactions.bulk.suggestLightbulb') || 'Import suggestion',
            onClick: (row: PendingOp) => {
                // BUG-C7: open suggest picker filtered to this row's importable candidates
                const entry = ctx.importableSuggestions.find((s) => s.tempId === row.tempId);
                if (entry && entry.candidates.length > 0) {
                    // Open picker filtered to just this row's candidates
                    openSuggestPicker();
                } else {
                    // Fallback: scroll to banner
                    const banner = document.querySelector('[data-testid="promote-suggest-banner"]');
                    if (banner) {
                        banner.scrollIntoView({behavior: 'smooth', block: 'center'});
                        banner.classList.add('ring-2', 'ring-lf-success');
                        setTimeout(() => banner.classList.remove('ring-2', 'ring-lf-success'), 1500);
                    }
                }
            },
            visible: (row: PendingOp) => {
                if (ctx.indentedIds.has(row.tempId) || getPartnerOp(row.tempId)) return false;
                // Show if this row (saved or new) has importable DB candidates OR is in banner suggestions
                return ctx.importableSuggestions.some((s) => s.tempId === row.tempId) || ctx.bannerSuggestions.some((s) => s.tempIdA === row.tempId || s.tempIdB === row.tempId);
            },
        },
        {
            id: 'mark-delete',
            icon: Trash2,
            label: (row: PendingOp) => (deriveStatus(row) === 'delete' ? tr('transactions.bulk.unmarkDelete') || 'Restore' : tr('transactions.bulk.markDelete') || 'Mark for deletion'),
            onClick: (row: PendingOp) => {
                if (row.op === 'edit') {
                    // Existing row: toggle delete state
                    markDelete(row.tempId);
                } else {
                    // New draft: just remove from batch
                    removeRow(row.tempId);
                }
            },
            // 66 F7-c1 (§14.2): «del» on a parent waits for its charges to be read, and stays off when they could not be.
            // The reason is reachable at the touch and from the keyboard (77 SEL-M), its code the state of the read.
            blocked: (row: PendingOp) => {
                if (row.op !== 'edit' || row.markedDelete) return null;
                const unread = chargesUnread(row);
                const hint = chargesUnreadReason(row);
                return unread === null || hint === null ? null : {hint, reason: unread === 'loading' ? 'charges-loading' : 'charges-failed'};
            },
            variant: 'danger' as const,
        },
        {
            id: 'remove-from-batch',
            icon: X,
            label: () => tr('transactions.bulk.removeFromBatch') || 'Remove from batch',
            onClick: (row: PendingOp) => removeRow(row.tempId),
            visible: (row: PendingOp) => !ctx.indentedIds.has(row.tempId) && row.op === 'edit' && deriveStatus(row) !== 'delete',
        },
        {
            id: 'reset',
            icon: Undo2,
            label: () => tr('transactions.bulk.resetRow'),
            onClick: (row: PendingOp) => resetRow(row.tempId),
            // 66 F7-c1: also on an untouched parent whose charges could not be read: the reset reads them again (the toast says so).
            visible: (row: PendingOp) => !ctx.indentedIds.has(row.tempId) && row.op === 'edit' && (deriveStatus(row) === 'edited' || deriveStatus(row) === 'delete' || (ctx.chargesReadFailed.has(row.txId) && parentChargesMissing(row))),
        },
    ]);

    /**
     * The selection's actions on the table's panel (77 SEL-E): the bar at the top of the table, the balloon when it scrolls
     * away, each with the number of rows it takes. Hidden where it makes no sense, off with its reason where it is blocked.
     * The test ids stay the Bulk's own.
     */
    let bulkActionsForTable = $derived.by((): BulkAction<PendingOp>[] => [
        {
            id: 'reset-selected',
            testid: 'tx-bulk-reset-selected',
            icon: Undo2,
            label: () => tr('transactions.bulk.resetSelected') || 'Reset selected',
            appliesTo: (row) => hasPendingChange(row),
            // Offered, as before, only when a ticked row is changed or marked for deletion (66 C22b: no reset on a row that
            // reads `original`); then it takes every row the reset undoes something on, and counts them
            pointless: (rows) => !rows.some((row) => ['edited', 'delete'].includes(deriveStatus(row))),
            onClick: (rows) => resetRows(rows.map((row) => row.tempId)),
        },
        {
            id: 'link-charges',
            testid: 'tx-bulk-link-charges',
            icon: Link2,
            label: () => tr('transactions.chargesLink.action') || 'Link the charges',
            shortLabel: () => tr('transactions.chargesLink.actionShort') || 'Link',
            pointless: () => ctx.bulkLinkState.kind === 'hidden',
            blocked: () => (ctx.bulkLinkState.kind === 'disabled' ? {hint: () => ctx.bulkLinkHint, reason: ctx.bulkLinkState.reason} : null),
            onClick: () => openLinkPanel(),
        },
        {
            // 66 TL-4 (P-2 = C): the ticked charges still linked under their parent, unlinked as «Scollega» in their Form
            // does; no panel (nothing is saved before «Save all»; «Reset» links back a saved charge); the selection empties.
            id: 'unlink-charges',
            testid: 'tx-bulk-unlink-charges',
            icon: Unlink,
            label: () => tr('transactions.bulk.unlinkSelected') || 'Unlink the charges',
            shortLabel: () => tr('transactions.form.charges.unlink') || 'Unlink',
            appliesTo: (row) => unlinkableCharges([row], ctx.ops).length > 0,
            pointless: (rows) => unlinkableCharges(rows, ctx.ops).length === 0,
            onClick: (rows) => unlinkSelectedRows(rows.map((row) => row.tempId)),
        },
        {
            id: 'delete-selected',
            testid: 'tx-bulk-delete-selected',
            icon: Trash2,
            label: () => tr('transactions.bulk.deleteSelected') || 'Delete selected',
            shortLabel: () => tr('common.delete') || 'Delete',
            variant: 'danger',
            onClick: (rows) =>
                void requestDelete(
                    rows.map((row) => row.tempId),
                    true,
                ),
        },
        {
            id: 'promote-pair',
            testid: 'promote-toolbar-confirm',
            icon: Link2,
            label: () => (ctx.selectedForPromote.kind === 'hidden' ? tr('transactions.actions.promotePair') : `${tr('transactions.actions.promotePair')}: ${ctx.selectedForPromote.targetLabel}`),
            shortLabel: () => (ctx.selectedForPromote.kind === 'hidden' ? tr('transactions.actions.promotePair') : ctx.selectedForPromote.targetLabel),
            minSelection: 2,
            pointless: () => ctx.selectedForPromote.kind === 'hidden',
            blocked: () => (ctx.selectedForPromote.kind === 'disabled' ? {hint: () => ctx.promoteHint, reason: ctx.selectedForPromote.reason} : null),
            onClick: () => handlePromoteSelected(),
        },
    ]);

    return {
        get rowActions() {
            return rowActions;
        },
        get bulkActionsForTable() {
            return bulkActionsForTable;
        },
    };
}
