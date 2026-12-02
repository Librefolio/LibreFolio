/**
 * transactionsWriter — what writes in the portfolio view's Transactions tab (lot 66 TL-13a): the bulk workspace, the
 * selection, the three charge flows and the selection bar's actions. Moved out of the broker's page, unchanged, so the
 * Dashboard can mount the same (TL-13b).
 *
 *   - `writer`: the object `PortfolioView` takes as `transactionsWriter`. Who cannot write (`canWrite()` false) gets no
 *     row actions and no checkboxes (Q-SEL-16): nothing would act on them. Read live, at each access.
 *   - `openImport()`, `openNew()`, the rows' Edit and Clone: the bulk workspace, as the Transactions page opens it (FB-17).
 *   - `bulkCommitted()`: the workspace saved something; the selection may point at changed or deleted rows, so it is
 *     emptied and the view asks again.
 *
 * The page draws the bulk workspace and the charge panels with `PortfolioTransactionsWriterModals`, bound to this object.
 */
import {fromStore} from 'svelte/store';
import {Copy, Pencil, Trash2} from 'lucide-svelte';
import {_} from '$lib/i18n';
import {toasts} from '$lib/stores/app/toastStore.svelte';
import type {BulkAction, FilterValue} from '$lib/components/table/types';
import type {WorkspaceIntent} from '$lib/features/transactions/bulk/TransactionBulkModal.svelte';
import {createChargesDeleteFlow} from '$lib/features/transactions/chargesDeleteFlow.svelte';
import {createChargesLinkFlow} from '$lib/features/transactions/chargesLinkFlow.svelte';
import {createChargesUnlinkFlow} from '$lib/features/transactions/chargesUnlinkFlow.svelte';
import {guardEditableRows} from '$lib/features/transactions/bulk/selectionGuards';
import {txStoreCanEdit, txStoreSetAll} from '$lib/features/transactions/txStore.svelte';
import type {TXReadItem} from '$lib/features/transactions/types';

export interface TransactionsWriterDeps {
    /** Whether the reader may write here (the broker's page: owner or editor of the broker). */
    canWrite: () => boolean;
    /** The view asks again (after a save). */
    refresh: () => Promise<unknown> | void;
    /** Empty the table's own selection (its checkboxes). */
    clearTableSelection: () => void;
}

export function createTransactionsWriter(deps: TransactionsWriterDeps) {
    const t = fromStore(_);

    let bulkOpen = $state(false);
    let bulkIntent = $state<WorkspaceIntent | undefined>(undefined);
    let selectedRows = $state<TXReadItem[]>([]);
    let columnFilters = $state<Record<string, FilterValue>>({});

    function openBulk(intent: WorkspaceIntent) {
        bulkIntent = intent;
        bulkOpen = true;
    }

    /** Empty both selections: the table's own (the checkboxes) and this one (the bar). */
    function clearSelection() {
        deps.clearTableSelection();
        selectedRows = [];
    }

    /** The selected rows the user can edit, with the reason shown when some or all are left out (`selectionGuards.ts`). */
    function editableSelection(selected: TXReadItem[]): TXReadItem[] | null {
        return guardEditableRows(selected, txStoreCanEdit, toasts, t.current);
    }

    function editSelected(selected: TXReadItem[]) {
        if (selected.length === 0) return;
        const rows = editableSelection(selected);
        if (rows) openBulk({action: 'edit', txIds: rows.map((r) => r.id)});
    }

    function cloneSelected(selected: TXReadItem[]) {
        if (selected.length === 0) return;
        openBulk({action: 'clone', txIds: selected.map((r) => r.id)});
    }

    /** «Delete» from the bar or a row's menu: a parent with charges asks first, as on the Transactions page (66 F7-d). */
    const chargesDelete = createChargesDeleteFlow({
        openBulk: (intent) => openBulk(intent),
        onReadFailed: () => toasts.error(t.current('transactions.chargesDelete.loadFailed') || 'Could not read the charges of this transaction'),
    });

    function deleteSelected(selected: TXReadItem[]) {
        if (selected.length === 0) return;
        const rows = editableSelection(selected);
        if (rows) void chargesDelete.start(rows);
    }

    /** «Link the charges» from the bar, as on the Transactions page (66 TL-5): the same rules, panel and save. */
    const chargesLink = createChargesLinkFlow({
        selection: () => selectedRows,
        onLinked: async () => {
            clearSelection();
            await deps.refresh();
        },
    });

    /** «Unlink the charges» from the bar, as on the Transactions page (66 TL-9). It needs no type rules: one ticked charge is enough. */
    const chargesUnlink = createChargesUnlinkFlow({
        onUnlinked: async () => {
            clearSelection();
            await deps.refresh();
        },
    });

    /** 77 SEL-B: the bulk actions of the table's selection panel. Edit and Delete take the rows the user can edit, with their number; «Link the charges» is decided by the whole selection (66 TL-5); «Unlink the charges» takes the linked ones among the rows (66 TL-9). */
    const bulkActions: BulkAction<TXReadItem>[] = [
        {id: 'edit', icon: Pencil, label: () => t.current('common.edit'), primary: true, appliesTo: (row) => txStoreCanEdit(row.id), onClick: (rows) => editSelected(rows)},
        {id: 'clone', icon: Copy, label: () => t.current('transactions.actions.clone'), onClick: (rows) => cloneSelected(rows)},
        chargesLink.action,
        chargesUnlink.action,
        {id: 'delete', icon: Trash2, label: () => t.current('common.delete'), variant: 'danger', appliesTo: (row) => txStoreCanEdit(row.id), onClick: (rows) => deleteSelected(rows)},
    ];

    /** What the Transactions tab needs of a page that writes: the rows' actions and checkboxes only for who can write. */
    const writer = {
        get hideActions() {
            return !deps.canWrite();
        },
        onSelectionChange: (rows: TXReadItem[]) => (selectedRows = rows),
        onEditRow: (row: TXReadItem) => openBulk({action: 'edit', txIds: [row.id]}),
        onCloneRow: (row: TXReadItem) => openBulk({action: 'clone', txIds: [row.id]}),
        onDeleteRow: (row: TXReadItem) => void chargesDelete.start([row]),
        onFiltersChange: (filters: Record<string, FilterValue>) => (columnFilters = filters),
        // The bulk workspace reads the originals of a selected row from the store (FB-17), as the Transactions page fills it.
        onLoaded: (mainRows: TXReadItem[], partnerRows: TXReadItem[]) => txStoreSetAll(mainRows, partnerRows),
        // Who cannot write gets no checkboxes: nothing would act on them (Q-SEL-16).
        get selectionActions(): BulkAction<TXReadItem>[] | undefined {
            return deps.canWrite() ? bulkActions : undefined;
        },
    };

    return {
        get bulkOpen() {
            return bulkOpen;
        },
        get bulkIntent() {
            return bulkIntent;
        },
        get selectedRows() {
            return selectedRows;
        },
        get columnFilters() {
            return columnFilters;
        },
        chargesDelete,
        chargesLink,
        chargesUnlink,
        writer,
        openImport: () => openBulk({action: 'import'}),
        openNew: () => openBulk({action: 'create'}),
        closeBulk() {
            bulkOpen = false;
            bulkIntent = undefined;
        },
        /** The workspace saved something: the rows the selection pointed at may have changed or gone, and the view asks again. */
        async bulkCommitted() {
            clearSelection();
            await deps.refresh();
        },
    };
}

export type TransactionsWriterController = ReturnType<typeof createTransactionsWriter>;
