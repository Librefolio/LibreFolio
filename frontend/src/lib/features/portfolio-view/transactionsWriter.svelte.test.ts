// @vitest-environment jsdom
//
// The docblock above is load-bearing: under the default `node` environment a `.svelte.ts` `$derived` returns a stale
// value and `$effect` never runs (`$test/runes.svelte`). `assertEffectsRun()` in `beforeAll` fails the file loudly if
// the docblock is ever lost.
/**
 * transactionsWriter — the "writing" half of a portfolio view's Transactions tab, moved out of the broker page so the
 * Dashboard can reuse it (project 66, lot TL-13a). The behaviour is the broker page's of today, unchanged:
 *
 *   createTransactionsWriter({canWrite, refresh, clearTableSelection}) → {
 *       bulkOpen, bulkIntent, openImport(), openNew(), closeBulk(),
 *       selectedRows, columnFilters,
 *       chargesDelete, chargesLink, chargesUnlink,
 *       bulkCommitted(),
 *       writer: {hideActions, onSelectionChange, onEditRow, onCloneRow, onDeleteRow, onFiltersChange, onLoaded,
 *                selectionActions},
 *   }
 *
 * The three charge flows are the real ones: the cases prove the writer wires them (what opens the Bulk, what empties the
 * selection and reloads), not their own rules, which their own specs cover. The network is stubbed at its edges
 * (`zodiosApi`, `commitTransactions`), the store's `txStoreSetAll` / `txStoreCanEdit` are spied, the rest of the store
 * is real.
 *
 * RED until `./transactionsWriter.svelte` exists: the import below fails and the whole file with it.
 *
 * No translated text is asserted: ids, intents, calls.
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it, onTestFinished, vi} from 'vitest';
import {flushSync} from 'svelte';
import {schemas} from '$lib/api/generated';
import {zodiosApi} from '$lib/api';
import {setupI18n} from '$test/component';
import {assertEffectsRun, effectRoot, reactiveBox, recordReads} from '$test/runes.svelte';
import {commitTransactions, type CommitResult} from '$lib/features/transactions/txCommitApi';
import {toasts} from '$lib/stores/app/toastStore.svelte';
import {ensureTypesLoaded} from '$lib/features/transactions/transactionTypeStore';
import {txStoreCanEdit, txStoreInvalidate, txStoreSetAll} from '$lib/features/transactions/txStore.svelte';
import type {TXReadItem} from '$lib/features/transactions/types';
import type {FilterValue} from '$lib/components/table/types';
import {createTransactionsWriter} from './transactionsWriter.svelte';

vi.mock('$lib/api', () => ({
    zodiosApi: {
        query_transactions_api_v1_transactions_get: vi.fn(),
        get_transaction_types_api_v1_transactions_types_get: vi.fn(),
    },
    ApiError: class ApiError extends Error {},
    axiosInstance: {},
}));
vi.mock('$lib/features/transactions/txCommitApi', () => ({commitTransactions: vi.fn()}));
vi.mock('$lib/stores/app/notify.svelte', () => ({notify: vi.fn()}));
vi.mock('$lib/stores/app/toastStore.svelte', () => ({
    toasts: {success: vi.fn(), error: vi.fn(), warning: vi.fn(), info: vi.fn(), show: vi.fn()},
}));
// Every broker of these rows is editable; which ROW is editable is decided by `txStoreCanEdit` below.
vi.mock('$lib/stores/reference/brokerStore', async (importOriginal) => ({
    ...(await importOriginal<typeof import('$lib/stores/reference/brokerStore')>()),
    canEditBroker: vi.fn(() => true),
    getAllBrokers: vi.fn(() => [{id: 77, name: 'TL13a Broker'}]),
}));
vi.mock('$lib/stores/reference/assetStore', async (importOriginal) => ({
    ...(await importOriginal<typeof import('$lib/stores/reference/assetStore')>()),
    getAllAssets: vi.fn(() => [{id: 101, display_name: 'TL13a Asset'}]),
}));
// The store stays real (the delete flow adds the charges it reads to it); only the two calls the writer owns are spied.
vi.mock('$lib/features/transactions/txStore.svelte', async (importOriginal) => ({
    ...(await importOriginal<typeof import('$lib/features/transactions/txStore.svelte')>()),
    txStoreSetAll: vi.fn(),
    txStoreCanEdit: vi.fn(),
}));

// ---------------------------------------------------------------------------
// Fixtures: ids in the 950000s, so none can be mistaken for a count or an index
// ---------------------------------------------------------------------------

function tx(id: number, type: string, over: Partial<TXReadItem> = {}): TXReadItem {
    return {
        id,
        broker_id: 77,
        asset_id: 101,
        type,
        date: '2026-10-01',
        quantity: type === 'BUY' ? '1' : '0',
        cash: {code: 'EUR', amount: '-10'},
        related_transaction_id: null,
        partner_broker_id: null,
        parent_transaction_id: null,
        charges_count: 0,
        tags: [],
        description: `TL13a writer ${type} ${id}`,
        cost_basis_override: null,
        asset_event_id: null,
        ...over,
    };
}

/** A plain BUY without charges: deleting it opens the Bulk at once. */
const BUY = tx(950_001, 'BUY');
/** A free FEE beside it: with BUY, a selection the link flow accepts. */
const FEE = tx(950_002, 'FEE');
/** A BUY with one charge, and that charge: deleting the parent alone asks first. */
const PARENT = tx(950_011, 'BUY', {charges_count: 1});
const CHILD = tx(950_012, 'FEE', {parent_transaction_id: PARENT.id});
/** A row the user may only view (`txStoreCanEdit` answers false for it). */
const VIEWER_ROW = tx(950_021, 'DEPOSIT', {asset_id: null, cash: {code: 'EUR', amount: '100'}});

function chargeType(code: string, chargeRole: 'charge' | 'parent' | null) {
    return {
        code,
        name: code,
        description: code,
        icon_slug: code.toLowerCase(),
        doc_slug: null,
        asset_mode: 'optional',
        cash_mode: 'required',
        quantity_mode: 'forbidden',
        requires_link: false,
        quantity_sign: 'zero',
        cash_sign: 'negative',
        event_compatible: false,
        charge_role: chargeRole,
        swap_group: [],
    };
}

const TYPES_RESPONSE = schemas.TXTypesResponse.parse({
    transaction_types: [chargeType('BUY', 'parent'), chargeType('FEE', 'charge'), chargeType('TAX', 'charge'), chargeType('DEPOSIT', null)],
    event_types: [],
});

const COMMITTED: CommitResult = {committed: true, issues: [], results: [], rawResponse: {}};

const readMock = () => vi.mocked(zodiosApi.query_transactions_api_v1_transactions_get);
const commitMock = () => vi.mocked(commitTransactions);
const canEditMock = () => vi.mocked(txStoreCanEdit);

type Writer = ReturnType<typeof createTransactionsWriter>;

/**
 * A writer built as the broker page builds it: inside an effect root (the link flow runs an `$effect`), with `canWrite`
 * read through a getter over reactive state, as the page's `canEdit` is a `$derived`.
 */
function mount(opts: {canWrite?: boolean} = {}) {
    const page = reactiveBox<{canWrite: boolean}>({canWrite: opts.canWrite ?? true});
    const calls: string[] = [];
    const clearTableSelection = vi.fn(() => {
        calls.push('clearTableSelection');
    });
    // `refresh` records what the writer's state was when it ran: the selection must already be empty.
    let rowsAtRefresh: number | undefined;
    let w!: Writer;
    const refresh = vi.fn(async () => {
        calls.push('refresh');
        rowsAtRefresh = w.selectedRows.length;
    });
    const root = effectRoot(() => createTransactionsWriter({canWrite: () => page.canWrite, refresh, clearTableSelection}));
    w = root.value;
    flushSync();
    onTestFinished(() => root.stop());
    return {w, page, refresh, clearTableSelection, calls, rowsAtRefresh: () => rowsAtRefresh};
}

/** The selection bar's action with this id; fails loudly when it is missing. */
function actionOf(w: Writer, id: string) {
    const actions = w.writer.selectionActions;
    expect(actions, 'the selection actions are offered').toBeDefined();
    const action = actions!.find((a) => a.id === id);
    expect(action, `the selection action "${id}" exists`).toBeDefined();
    return action!;
}

beforeAll(async () => {
    assertEffectsRun();
    await setupI18n('en');
    vi.mocked(zodiosApi.get_transaction_types_api_v1_transactions_types_get).mockResolvedValue(TYPES_RESPONSE as never);
});

beforeEach(() => {
    readMock().mockReset();
    commitMock().mockReset();
    vi.mocked(txStoreSetAll).mockClear();
    canEditMock().mockReset();
    canEditMock().mockImplementation((id: number) => id !== VIEWER_ROW.id);
    vi.mocked(toasts.error).mockClear();
    vi.mocked(toasts.warning).mockClear();
});

afterEach(() => {
    txStoreInvalidate();
});

// ---------------------------------------------------------------------------
// The Bulk workspace
// ---------------------------------------------------------------------------

describe('transactionsWriter — the Bulk workspace', () => {
    it('starts closed, with no intent and an empty selection and filters', () => {
        const {w} = mount();
        expect(w.bulkOpen).toBe(false);
        expect(w.bulkIntent).toBeUndefined();
        expect(w.selectedRows).toEqual([]);
        expect(w.columnFilters).toEqual({});
    });

    it('openImport opens the Bulk on {action: "import"}; closeBulk closes it and drops the intent', () => {
        const {w} = mount();
        w.openImport();
        expect(w.bulkOpen).toBe(true);
        expect(w.bulkIntent).toEqual({action: 'import'});

        w.closeBulk();
        expect(w.bulkOpen).toBe(false);
        expect(w.bulkIntent).toBeUndefined();
    });

    it('openNew opens the Bulk on {action: "create"}', () => {
        const {w} = mount();
        w.openNew();
        expect(w.bulkOpen).toBe(true);
        expect(w.bulkIntent).toEqual({action: 'create'});
    });

    it('bulkOpen and bulkIntent are reactive: an effect reading them re-runs when the Bulk opens', () => {
        const {w} = mount();
        const open = recordReads(() => w.bulkOpen);
        const intent = recordReads(() => w.bulkIntent);
        onTestFinished(() => {
            open.stop();
            intent.stop();
        });

        w.openNew();
        flushSync();

        expect(open.values).toEqual([false, true]);
        expect(intent.values).toEqual([undefined, {action: 'create'}]);
    });

    it('bulkCommitted empties both selections first, then reloads the view', async () => {
        const {w, refresh, clearTableSelection, calls, rowsAtRefresh} = mount();
        w.writer.onSelectionChange([BUY, FEE]);
        expect(w.selectedRows).toEqual([BUY, FEE]);

        await w.bulkCommitted();

        expect(clearTableSelection).toHaveBeenCalledTimes(1);
        expect(refresh).toHaveBeenCalledTimes(1);
        expect(calls, 'the selection is emptied before the reload').toEqual(['clearTableSelection', 'refresh']);
        expect(rowsAtRefresh(), 'the writer’s own selection is already empty when the view reloads').toBe(0);
        expect(w.selectedRows).toEqual([]);
    });
});

// ---------------------------------------------------------------------------
// The object PortfolioView takes as `transactionsWriter`
// ---------------------------------------------------------------------------

describe('transactionsWriter — writer (PortfolioView’s transactionsWriter)', () => {
    it('onSelectionChange stores the selected rows, reactively', () => {
        const {w} = mount();
        const reads = recordReads(() => w.selectedRows.map((r) => r.id));
        onTestFinished(() => reads.stop());

        w.writer.onSelectionChange([BUY, FEE]);
        flushSync();

        expect(w.selectedRows).toEqual([BUY, FEE]);
        expect(reads.values.at(-1)).toEqual([BUY.id, FEE.id]);
    });

    it('onFiltersChange stores the column filters', () => {
        const {w} = mount();
        const filters: Record<string, FilterValue> = {description: {type: 'text', value: 'TL13a', matchMode: 'contains'}};

        w.writer.onFiltersChange(filters);

        expect(w.columnFilters).toEqual(filters);
    });

    it('onEditRow opens the Bulk on {action: "edit", txIds: [row.id]}', () => {
        const {w} = mount();
        w.writer.onEditRow(BUY);
        expect(w.bulkOpen).toBe(true);
        expect(w.bulkIntent).toEqual({action: 'edit', txIds: [BUY.id]});
    });

    it('onCloneRow opens the Bulk on {action: "clone", txIds: [row.id]}', () => {
        const {w} = mount();
        w.writer.onCloneRow(FEE);
        expect(w.bulkOpen).toBe(true);
        expect(w.bulkIntent).toEqual({action: 'clone', txIds: [FEE.id]});
    });

    it('onDeleteRow on a row without charges goes through the delete flow straight to the Bulk: nothing is read', async () => {
        const {w} = mount();
        w.writer.onDeleteRow(BUY);

        await vi.waitFor(() => expect(w.bulkOpen).toBe(true));
        expect(w.bulkIntent).toEqual({action: 'delete', txIds: [BUY.id]});
        expect(readMock()).not.toHaveBeenCalled();
        expect(w.chargesDelete.panel).toBeNull();
    });

    it('onDeleteRow on a parent with charges reads them and asks first: the panel opens, the Bulk stays closed', async () => {
        readMock().mockResolvedValue([CHILD] as never);
        const {w} = mount();

        w.writer.onDeleteRow(PARENT);

        await vi.waitFor(() => expect(w.chargesDelete.panel).not.toBeNull());
        expect(readMock()).toHaveBeenCalledTimes(1);
        const args = readMock().mock.calls[0][0] as {queries?: {parent_ids?: number[]}};
        expect(args.queries?.parent_ids).toEqual([PARENT.id]);
        expect(w.bulkOpen).toBe(false);
        expect(w.bulkIntent).toBeUndefined();
    });

    it('onLoaded hands the main rows and the partner rows to txStoreSetAll', () => {
        const {w} = mount();
        const partners = [tx(950_031, 'TRANSFER', {related_transaction_id: BUY.id})];

        w.writer.onLoaded([BUY, FEE], partners);

        expect(txStoreSetAll).toHaveBeenCalledTimes(1);
        expect(txStoreSetAll).toHaveBeenCalledWith([BUY, FEE], partners);
    });
});

// ---------------------------------------------------------------------------
// Who may write
// ---------------------------------------------------------------------------

describe('transactionsWriter — canWrite', () => {
    it('a writer: actions shown, the five selection actions in order', () => {
        const {w} = mount({canWrite: true});
        expect(w.writer.hideActions).toBe(false);
        expect(w.writer.selectionActions?.map((a) => a.id)).toEqual(['edit', 'clone', 'link-charges', 'unlink-charges', 'delete']);
    });

    it('a viewer: actions hidden and no selection actions (no checkboxes)', () => {
        const {w} = mount({canWrite: false});
        expect(w.writer.hideActions).toBe(true);
        expect(w.writer.selectionActions).toBeUndefined();
    });

    it('canWrite is read live: flipping it changes hideActions and selectionActions on the next read', () => {
        const {w, page} = mount({canWrite: false});
        expect(w.writer.hideActions).toBe(true);
        expect(w.writer.selectionActions).toBeUndefined();

        page.canWrite = true;
        flushSync();
        expect(w.writer.hideActions).toBe(false);
        expect(w.writer.selectionActions?.map((a) => a.id)).toEqual(['edit', 'clone', 'link-charges', 'unlink-charges', 'delete']);

        page.canWrite = false;
        flushSync();
        expect(w.writer.hideActions).toBe(true);
        expect(w.writer.selectionActions).toBeUndefined();
    });
});

// ---------------------------------------------------------------------------
// The selection bar's actions
// ---------------------------------------------------------------------------

describe('transactionsWriter — selection actions', () => {
    it('link-charges and unlink-charges are the flows’ own actions', () => {
        const {w} = mount();
        const actions = w.writer.selectionActions!;
        expect(actions[2]).toBe(w.chargesLink.action);
        expect(actions[3]).toBe(w.chargesUnlink.action);
    });

    it('edit is the primary action, delete the danger one; both apply to the rows txStoreCanEdit accepts', () => {
        const {w} = mount();
        const edit = actionOf(w, 'edit');
        const del = actionOf(w, 'delete');

        expect(edit.primary).toBe(true);
        expect(del.variant).toBe('danger');

        expect(edit.appliesTo?.(BUY)).toBe(true);
        expect(canEditMock()).toHaveBeenLastCalledWith(BUY.id);
        expect(edit.appliesTo?.(VIEWER_ROW)).toBe(false);
        expect(canEditMock()).toHaveBeenLastCalledWith(VIEWER_ROW.id);

        expect(del.appliesTo?.(FEE)).toBe(true);
        expect(canEditMock()).toHaveBeenLastCalledWith(FEE.id);
        expect(del.appliesTo?.(VIEWER_ROW)).toBe(false);
    });

    it('edit opens the Bulk on the editable rows only, with a warning for the rows left out', async () => {
        const {w} = mount();
        await actionOf(w, 'edit').onClick([BUY, VIEWER_ROW, FEE]);

        expect(w.bulkOpen).toBe(true);
        expect(w.bulkIntent).toEqual({action: 'edit', txIds: [BUY.id, FEE.id]});
        expect(toasts.warning).toHaveBeenCalledTimes(1);
    });

    it('edit on view-only rows alone opens nothing and says why', async () => {
        const {w} = mount();
        await actionOf(w, 'edit').onClick([VIEWER_ROW]);

        expect(w.bulkOpen).toBe(false);
        expect(w.bulkIntent).toBeUndefined();
        expect(toasts.error).toHaveBeenCalledTimes(1);
    });

    it('clone takes every selected row, editable or not', async () => {
        const {w} = mount();
        await actionOf(w, 'clone').onClick([BUY, VIEWER_ROW]);

        expect(w.bulkOpen).toBe(true);
        expect(w.bulkIntent).toEqual({action: 'clone', txIds: [BUY.id, VIEWER_ROW.id]});
    });

    it('delete goes through the delete flow on the editable rows only', async () => {
        const {w} = mount();
        await actionOf(w, 'delete').onClick([BUY, VIEWER_ROW]);

        await vi.waitFor(() => expect(w.bulkOpen).toBe(true));
        expect(w.bulkIntent).toEqual({action: 'delete', txIds: [BUY.id]});
        expect(toasts.warning).toHaveBeenCalledTimes(1);
    });

    it('an empty selection opens nothing, for edit, clone and delete alike', async () => {
        const {w} = mount();
        await actionOf(w, 'edit').onClick([]);
        await actionOf(w, 'clone').onClick([]);
        await actionOf(w, 'delete').onClick([]);

        expect(w.bulkOpen).toBe(false);
        expect(w.bulkIntent).toBeUndefined();
        expect(readMock()).not.toHaveBeenCalled();
    });
});

// ---------------------------------------------------------------------------
// The charge flows: what happens after a link or an unlink lands
// ---------------------------------------------------------------------------

describe('transactionsWriter — charge flows', () => {
    beforeAll(async () => {
        await ensureTypesLoaded();
    });

    it('chargesLink reads the writer’s selection; once linked, both selections empty and the view reloads', async () => {
        commitMock().mockResolvedValue(COMMITTED);
        const {w, refresh, clearTableSelection, calls} = mount();

        w.writer.onSelectionChange([BUY, FEE]);
        flushSync();
        // Precondition, verified: the flow sees the writer's selection and accepts it.
        expect(w.chargesLink.state.kind).toBe('ok');

        await w.chargesLink.action.onClick([BUY, FEE]);
        expect(w.chargesLink.open).toBe(true);
        await w.chargesLink.confirm();

        expect(commitMock()).toHaveBeenCalledTimes(1);
        expect(clearTableSelection).toHaveBeenCalledTimes(1);
        expect(refresh).toHaveBeenCalledTimes(1);
        expect(calls).toEqual(['clearTableSelection', 'refresh']);
        expect(w.selectedRows).toEqual([]);
    });

    it('chargesUnlink: once unlinked, both selections empty and the view reloads', async () => {
        commitMock().mockResolvedValue(COMMITTED);
        const {w, refresh, clearTableSelection, calls} = mount();
        w.writer.onSelectionChange([CHILD]);

        await w.chargesUnlink.action.onClick([CHILD]);
        expect(w.chargesUnlink.open).toBe(true);
        await w.chargesUnlink.confirm();

        expect(commitMock()).toHaveBeenCalledTimes(1);
        expect(clearTableSelection).toHaveBeenCalledTimes(1);
        expect(refresh).toHaveBeenCalledTimes(1);
        expect(calls).toEqual(['clearTableSelection', 'refresh']);
        expect(w.selectedRows).toEqual([]);
    });

    it('chargesDelete: the panel’s choice opens the Bulk on the delete intent', async () => {
        readMock().mockResolvedValue([CHILD] as never);
        const {w} = mount();
        w.writer.onDeleteRow(PARENT);
        await vi.waitFor(() => expect(w.chargesDelete.panel).not.toBeNull());

        w.chargesDelete.choose('all');

        expect(w.chargesDelete.panel).toBeNull();
        expect(w.bulkOpen).toBe(true);
        expect(w.bulkIntent?.action).toBe('delete');
        const intent = w.bulkIntent as {action: 'delete'; txIds: number[]; chargeIds?: number[]};
        expect(intent.txIds).toContain(PARENT.id);
    });
});
