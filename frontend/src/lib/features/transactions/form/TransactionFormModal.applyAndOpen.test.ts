// @vitest-environment jsdom
/**
 * TransactionFormModal — «Apply and go» (project 66, lot FIX-1 (a)).
 *
 * In the Bulk the Form's primary button is «Apply» (`commitOnSave: false`): the row goes to the Bulk's table, nothing is
 * saved. «Open» on a charge or a parent, with unsaved changes, first shows the discard window (ConfirmModal); that
 * window now has a third button, `tx-form-apply-and-open` (`data-tone="primary"`), only when it comes from «Open» and
 * the form is the Bulk's. The cases are in the describe below.
 *
 * Setup: the mock header and the real-roles types of TransactionFormModal.charges.test.ts / .parent.test.ts (the types
 * load once in `beforeAll`; Vitest gives every file its own module graph). Asserted: data-testid / data-* and the
 * callbacks, never a translated label.
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';
import {writable} from 'svelte/store';
import {cleanup, fireEvent, render, screen, setupI18n, waitFor} from '$test/component';
import {zodiosApi} from '$lib/api';
import {schemas} from '$lib/api/generated';
import {ensureTypesLoaded} from '$lib/features/transactions/transactionTypeStore';
import {guideAnchors} from '$lib/features/onboarding/guideAnchors.svelte';

vi.mock('$lib/api', () => {
    const cache = new Map<string, ReturnType<typeof vi.fn>>();
    const zodiosApi = new Proxy(
        {},
        {
            get(_t, prop: string) {
                if (!cache.has(prop))
                    cache.set(
                        prop,
                        vi.fn(async () => undefined),
                    );
                return cache.get(prop);
            },
        },
    );
    return {zodiosApi, ApiError: class ApiError extends Error {}, axiosInstance: {}};
});
vi.mock('$lib/stores/reference/brokerStore', async (importOriginal) => ({
    ...(await importOriginal<typeof import('$lib/stores/reference/brokerStore')>()),
    ensureBrokersLoaded: vi.fn().mockResolvedValue(undefined),
    // The stubbed load «reads» the list (BRK-2).
    areBrokersLoaded: vi.fn(() => true),
    refreshAllBrokers: vi.fn().mockResolvedValue(undefined),
}));
vi.mock('$lib/stores/reference/currencyStore', async (importOriginal) => ({
    ...(await importOriginal<typeof import('$lib/stores/reference/currencyStore')>()),
    ensureCurrenciesLoaded: vi.fn().mockResolvedValue(undefined),
}));
vi.mock('$lib/stores/reference/assetStore', async (importOriginal) => ({
    ...(await importOriginal<typeof import('$lib/stores/reference/assetStore')>()),
    ensureAssetsLoaded: vi.fn().mockResolvedValue(undefined),
    refreshAllAssets: vi.fn().mockResolvedValue(undefined),
}));
vi.mock('$lib/stores/app/toastStore.svelte', () => ({
    toasts: {success: vi.fn(), error: vi.fn(), warning: vi.fn(), info: vi.fn()},
}));
vi.mock('$lib/stores/app/language', () => ({currentLanguage: writable('en')}));
vi.mock('$lib/stores/reference/fxRoutesStore', () => ({
    fxRoutesVersion: writable(0),
    ensureFxRoutesLoaded: vi.fn(async () => undefined),
    getConfiguredCurrencySet: vi.fn(() => new Set(['EUR', 'USD'])),
}));
vi.mock('$lib/features/transactions/txCommitApi', () => ({
    commitTransactions: vi.fn(async () => ({committed: true, results: [], issues: []})),
    validateTransactions: vi.fn(async () => ({committed: true, issues: [], rawResponse: {wac_results: []}})),
}));
// The guide only starts in create mode; these cases are view/edit. A neutral stub keeps the real controller out.
vi.mock('$lib/features/onboarding/onboardingGuide.svelte', async (importOriginal) => ({
    ...(await importOriginal<typeof import('$lib/features/onboarding/onboardingGuide.svelte')>()),
    onboardingGuide: {
        active: null,
        queuedFlow: null,
        queuedFlows: [],
        queuedGuides: [],
        maybeStartContextual: vi.fn(() => false),
        queueContextual: vi.fn(),
        clearQueued: vi.fn(),
        maybeStartQueued: vi.fn(() => false),
        dismissHost: vi.fn(),
    },
}));

import TransactionFormModal from './TransactionFormModal.svelte';

// ---------------------------------------------------------------------------------------------------------------
//  Types with real charge roles (shape of an entry of the minimal fixture of TransactionFormModal.test.ts, validated
//  by the generated schema the store parses).
// ---------------------------------------------------------------------------------------------------------------

const baseType = {doc_slug: 'x', requires_link: false, event_compatible: false, cost_basis_mode: 'forbidden'} as const;

const TYPES_WITH_CHARGE_ROLES = schemas.TXTypesResponse.parse({
    transaction_types: [
        {...baseType, code: 'BUY', name: 'Buy', description: 'Buy', icon_slug: 'buy', asset_mode: 'required', cash_mode: 'required', quantity_mode: 'required', quantity_sign: 'positive', cash_sign: 'negative', charge_role: 'parent'},
        {...baseType, code: 'SELL', name: 'Sell', description: 'Sell', icon_slug: 'sell', asset_mode: 'required', cash_mode: 'required', quantity_mode: 'required', quantity_sign: 'negative', cash_sign: 'positive', charge_role: 'parent'},
        {...baseType, code: 'DEPOSIT', name: 'Deposit', description: 'Deposit', icon_slug: 'deposit', asset_mode: 'forbidden', cash_mode: 'required', quantity_mode: 'forbidden', quantity_sign: 'zero', cash_sign: 'positive', charge_role: 'parent'},
        {...baseType, code: 'FEE', name: 'Fee', description: 'Fee', icon_slug: 'fee', asset_mode: 'optional', cash_mode: 'required', quantity_mode: 'forbidden', quantity_sign: 'zero', cash_sign: 'negative', charge_role: 'charge'},
        {...baseType, code: 'TAX', name: 'Tax', description: 'Tax', icon_slug: 'tax', asset_mode: 'optional', cash_mode: 'required', quantity_mode: 'forbidden', quantity_sign: 'zero', cash_sign: 'negative', charge_role: 'charge'},
        {
            ...baseType,
            code: 'TRANSFER',
            name: 'Asset Transfer',
            description: 'Asset transfer',
            icon_slug: 'transfer',
            doc_slug: 'transfer',
            asset_mode: 'required',
            cash_mode: 'forbidden',
            quantity_mode: 'required',
            requires_link: true,
            quantity_sign: 'nonzero',
            cash_sign: 'zero',
            pair_form_layout: 'transfer_asset',
            cost_basis_pair: ['forbidden', 'required_qty_pos'],
            charge_role: null,
        },
    ],
    event_types: [],
});

// ---------------------------------------------------------------------------------------------------------------
//  Helpers
// ---------------------------------------------------------------------------------------------------------------

const queryApi = () => vi.mocked(zodiosApi.query_transactions_api_v1_transactions_get);

function mount(props: Record<string, unknown> = {}) {
    const onClose = vi.fn();
    return {onClose, ...render(TransactionFormModal, {open: true, mode: 'edit', items: null, onClose, ...props})};
}

function txRow(overrides: Record<string, unknown> = {}) {
    return {
        id: 10,
        broker_id: 17,
        asset_id: 42,
        type: 'BUY',
        date: '2024-03-10',
        quantity: '1',
        cash: {code: 'EUR', amount: '-100'},
        related_transaction_id: null,
        partner_broker_id: null,
        parent_transaction_id: null,
        charges_count: 0,
        tags: [],
        description: '',
        cost_basis_override: null,
        cost_basis_mode: null,
        asset_event_id: null,
        created_at: '2024-03-10T00:00:00Z',
        updated_at: '2024-03-10T00:00:00Z',
        ...overrides,
    };
}

/** Answers the parent fetch (`ids`) and the charges fetch (`parent_ids`) separately. */
function answer(byIds: (ids: number[]) => unknown, byParent: (ids: number[]) => unknown = () => []) {
    queryApi().mockImplementation((async (arg: {queries: {ids?: number[]; parent_ids?: number[]}}) => {
        if (arg.queries.ids) return byIds(arg.queries.ids);
        if (arg.queries.parent_ids) return byParent(arg.queries.parent_ids);
        return [];
    }) as never);
}

/** A charge of the Bulk as its drafts hand it (`chargeDraftsFor`): a new one (`op-<tempId>`). */
const opDraft = (tempId: string, description: string) => ({key: `op-${tempId}`, id: null, type: 'FEE', cash: {amount: '2', code: 'EUR'}, description, original: null, state: 'linked'});
/** A saved one (`saved-<id>`). */
const savedDraft = (id: number) => ({key: `saved-${id}`, id, type: 'TAX', cash: {amount: '5', code: 'EUR'}, description: 'saved tax', original: {type: 'TAX', cash: {amount: '5', code: 'EUR'}, description: 'saved tax'}, state: 'linked'});

/** A saved BUY (#10), and a saved FEE (#11) under it. */
const PARENT_10 = () => txRow({id: 10, type: 'BUY', charges_count: 1});
const FEE_ROW = () => txRow({id: 11, type: 'FEE', asset_id: null, quantity: '0', cash: {code: 'EUR', amount: '-2'}, parent_transaction_id: 10, charges_count: 0});
/** A new BUY of the Bulk as it hands it to a charge's form, and a new FEE under it. */
const NEW_PARENT = () => ({key: 'op-n-buy', ref: 'row 4', row: txRow({id: 0, date: '2024-05-17', cash: {code: 'EUR', amount: '-137'}, description: 'new buy'})});
const newFee = () => txRow({id: 0, type: 'FEE', asset_id: null, quantity: '0', cash: {code: 'EUR', amount: '-2'}, description: 'new fee', _newParent: NEW_PARENT()});

/** The form as the Bulk hosts it: «Apply» hands the row back (`commitOnSave: false`), «Open» asks the host. */
function bulkHosted(item: Record<string, unknown>, extra: Record<string, unknown> = {}) {
    const onPushDraft = vi.fn();
    const onOpenRow = vi.fn();
    const onOpenTransaction = vi.fn();
    const mode = item.id === 0 ? 'create' : 'edit';
    return {onPushDraft, onOpenRow, onOpenTransaction, ...mount({mode, unlockImmutable: true, commitOnSave: false, allowChargeEdits: true, onPushDraft, onOpenRow, onOpenTransaction, items: [item], ...extra})};
}

/** A new BUY in the Bulk's form, its charges handed. */
const newBuyHosted = (charges: unknown[], extra: Record<string, unknown> = {}) => bulkHosted({...txRow({id: 0}), _charges: charges}, extra);

const rows = () => screen.queryAllByTestId('tx-form-charge-row');
const keys = () => rows().map((r) => r.getAttribute('data-charge-key'));

async function waitForKeys(expected: string[]) {
    await waitFor(() => expect(keys()).toEqual(expected));
}

async function typeInto(testid: string, value: string) {
    const input = screen.getByTestId(testid) as HTMLInputElement;
    await fireEvent.input(input, {target: {value}});
    await fireEvent.blur(input);
}

/** The form could «Apply» now: the barrier before the question, so a refusal later is the subject, not a slow load. */
async function canApply() {
    await waitFor(() => expect(screen.getByTestId('tx-form-save')).toBeEnabled());
}

/** «Open» with unsaved changes: ends on the discard window on screen. */
async function openAsks(openTestId: string) {
    await fireEvent.click(screen.getByTestId(openTestId));
    await screen.findByTestId('confirm-modal-confirm');
}

const applyAndGo = () => screen.queryByTestId('tx-form-apply-and-open');

/** «Apply and go»; ends on the window closed. */
async function clickApplyAndGo() {
    const button = applyAndGo();
    expect(button, '66 FIX-1: the discard window reached from «Open» offers no «Apply and go»').not.toBeNull();
    await fireEvent.click(button!);
    await waitFor(() => expect(screen.queryByTestId('confirm-modal-confirm'), 'the window closes').toBeNull());
}

/** The calls happened once each, in this order. */
function expectOrder(...spies: Array<ReturnType<typeof vi.fn>>) {
    for (const spy of spies) expect(spy).toHaveBeenCalledTimes(1);
    const order = spies.map((spy) => spy.mock.invocationCallOrder[0]);
    expect(order, 'onPushDraft, then onClose, then the open').toEqual([...order].sort((a, b) => a - b));
}

/** The amount the form handed back carries the 9 typed (signed as the type wants). */
function expectPushedAmount(onPushDraft: ReturnType<typeof vi.fn>) {
    const payload = onPushDraft.mock.calls[0][0] as {cash?: {amount?: string}};
    expect(Math.abs(Number(payload.cash?.amount)), 'the row handed is the one edited').toBe(9);
}

// ---------------------------------------------------------------------------------------------------------------
//  66 FIX-1 (a) — «Apply and go». In the Bulk (`commitOnSave: false`), «Open» with unsaved changes shows the discard
//  window; it now has a third button, `tx-form-apply-and-open` (`data-tone="primary"`): the row goes to the Bulk as
//  «Apply» takes it (`onPushDraft`, then `onClose`), then the other row is asked for (`onOpenRow` / `onOpenTransaction`).
//  A form that cannot apply stays open with its cells marked, and nothing is called. Never on a plain close, never in
//  the standalone form («Save»). Asserted: data-testid / data-* and the callbacks only, never a translated label.
// ---------------------------------------------------------------------------------------------------------------

describe('TransactionFormModal — «Apply and go» from the discard window of «Open» (66 FIX-1)', () => {
    beforeAll(async () => {
        vi.mocked(zodiosApi.get_transaction_types_api_v1_transactions_types_get).mockResolvedValue(TYPES_WITH_CHARGE_ROLES);
        await setupI18n();
        await ensureTypesLoaded();
    });

    beforeEach(() => {
        queryApi().mockReset();
        queryApi().mockImplementation(async () => []);
        guideAnchors.clear();
    });

    afterEach(() => {
        cleanup();
        guideAnchors.clear();
    });

    // (i)
    it('a new charge of the Bulk: the window offers «Apply and go» (primary); a click applies the row, closes, then opens the charge', async () => {
        const {onPushDraft, onOpenRow, onOpenTransaction, onClose} = newBuyHosted([opDraft('n-fee', 'new fee')]);
        await waitForKeys(['op-n-fee']);
        await typeInto('tx-form-cash-amount', '9');
        await canApply();

        await openAsks('tx-form-charge-open-op-n-fee');
        expect(applyAndGo(), '66 FIX-1: no «Apply and go» in the window of «Open»').not.toBeNull();
        expect(applyAndGo(), 'the way forward, not a deletion').toHaveAttribute('data-tone', 'primary');
        expect(onPushDraft, 'the window alone hands nothing').not.toHaveBeenCalled();

        await clickApplyAndGo();

        await waitFor(() => expect(onOpenRow).toHaveBeenCalledTimes(1));
        expect(onOpenRow.mock.calls[0][0]).toBe('n-fee');
        expectOrder(onPushDraft, onClose, onOpenRow);
        expectPushedAmount(onPushDraft);
        expect(onOpenTransaction).not.toHaveBeenCalled();
    });

    // (ii)
    it('a saved charge of a new BUY: «Apply and go» applies, closes, then opens it by its id', async () => {
        const {onPushDraft, onOpenRow, onOpenTransaction, onClose} = newBuyHosted([savedDraft(12)]);
        await waitForKeys(['saved-12']);
        await typeInto('tx-form-cash-amount', '9');
        await canApply();

        await openAsks('tx-form-charge-open-saved-12');
        await clickApplyAndGo();

        await waitFor(() => expect(onOpenTransaction).toHaveBeenCalledTimes(1));
        expect(onOpenTransaction).toHaveBeenCalledWith(12);
        expectOrder(onPushDraft, onClose, onOpenTransaction);
        expectPushedAmount(onPushDraft);
        expect(onOpenRow).not.toHaveBeenCalled();
    });

    it('a saved FEE and its saved parent: «Apply and go» applies, closes, then opens the parent by its id', async () => {
        answer(() => [PARENT_10()]);
        const {onPushDraft, onOpenRow, onOpenTransaction, onClose} = bulkHosted(FEE_ROW());
        await waitFor(() => expect(screen.getByTestId('tx-form-parent')).toHaveAttribute('data-state', 'ready'));
        await typeInto('tx-form-cash-amount', '9');
        await canApply();

        await openAsks('tx-form-parent-open');
        await clickApplyAndGo();

        await waitFor(() => expect(onOpenTransaction).toHaveBeenCalledTimes(1));
        expect(onOpenTransaction).toHaveBeenCalledWith(10);
        expectOrder(onPushDraft, onClose, onOpenTransaction);
        expectPushedAmount(onPushDraft);
        expect(onOpenRow).not.toHaveBeenCalled();
    });

    it('a new FEE and its new parent: «Apply and go» applies, closes, then opens the parent by its tempId', async () => {
        const {onPushDraft, onOpenRow, onOpenTransaction, onClose} = bulkHosted(newFee());
        await waitFor(() => expect(screen.getByTestId('tx-form-parent')).toHaveAttribute('data-parent-key', 'op-n-buy'));
        await typeInto('tx-form-cash-amount', '9');
        await canApply();

        await openAsks('tx-form-parent-open');
        await clickApplyAndGo();

        await waitFor(() => expect(onOpenRow).toHaveBeenCalledTimes(1));
        expect(onOpenRow.mock.calls[0][0]).toBe('n-buy');
        expectOrder(onPushDraft, onClose, onOpenRow);
        expectPushedAmount(onPushDraft);
        expect(onOpenTransaction).not.toHaveBeenCalled();
    });

    // (iii)
    it('a form that cannot apply (a required quantity emptied): the window closes, the cell is marked, nothing is handed or opened', async () => {
        const {onPushDraft, onOpenRow, onOpenTransaction, onClose} = newBuyHosted([opDraft('n-fee', 'new fee')]);
        await waitForKeys(['op-n-fee']);
        await canApply();
        await typeInto('tx-form-quantity', '');
        await waitFor(() => expect(screen.getByTestId('tx-form-save'), 'premise: «Apply» is off').toBeDisabled());
        expect(document.querySelector('[data-cell="quantity"]'), 'premise: not marked before the user asks').not.toHaveAttribute('data-cell-invalid');

        await openAsks('tx-form-charge-open-op-n-fee');
        await clickApplyAndGo();

        await waitFor(() => expect(document.querySelector('[data-cell="quantity"]'), 'the missing cell is marked').toHaveAttribute('data-cell-invalid', 'required'));
        expect(screen.getByTestId('tx-form-body'), 'the form stays open').toBeInTheDocument();
        expect(screen.getByTestId('tx-form-quantity'), 'what the user typed is kept').toHaveValue('');
        expect(onPushDraft).not.toHaveBeenCalled();
        expect(onClose).not.toHaveBeenCalled();
        expect(onOpenRow).not.toHaveBeenCalled();
        expect(onOpenTransaction).not.toHaveBeenCalled();
    });

    it('a form that cannot apply (a new charge with no amount): the window closes, nothing is handed or opened', async () => {
        const {onPushDraft, onOpenRow, onOpenTransaction, onClose} = newBuyHosted([opDraft('n-fee', 'new fee')]);
        await waitForKeys(['op-n-fee']);
        await canApply();
        await fireEvent.click(screen.getByTestId('tx-form-charges-add-TAX'));
        await waitFor(() => expect(rows()).toHaveLength(2));
        await waitFor(() => expect(screen.getByTestId('tx-form-save'), 'premise: «Apply» is off').toBeDisabled());

        await openAsks('tx-form-charge-open-op-n-fee');
        await clickApplyAndGo();

        expect(screen.getByTestId('tx-form-body'), 'the form stays open').toBeInTheDocument();
        expect(rows(), 'the charge typed is kept').toHaveLength(2);
        expect(onPushDraft).not.toHaveBeenCalled();
        expect(onClose).not.toHaveBeenCalled();
        expect(onOpenRow).not.toHaveBeenCalled();
        expect(onOpenTransaction).not.toHaveBeenCalled();
    });

    // (vi)
    it('«Discard» still opens the other row at once, with nothing handed', async () => {
        const {onPushDraft, onOpenRow, onClose} = newBuyHosted([opDraft('n-fee', 'new fee')]);
        await waitForKeys(['op-n-fee']);
        await typeInto('tx-form-cash-amount', '9');
        await canApply();

        await openAsks('tx-form-charge-open-op-n-fee');
        await fireEvent.click(screen.getByTestId('confirm-modal-confirm'));

        expect(onOpenRow).toHaveBeenCalledTimes(1);
        expect(onOpenRow.mock.calls[0][0]).toBe('n-fee');
        expect(onPushDraft).not.toHaveBeenCalled();
        expect(onClose).not.toHaveBeenCalled();
    });

    // --- guards, green before and after ---

    // (iv)
    it('guard: a plain close with changes — the window has no «Apply and go»', async () => {
        const {onPushDraft, onClose} = newBuyHosted([opDraft('n-fee', 'new fee')]);
        await waitForKeys(['op-n-fee']);
        await typeInto('tx-form-cash-amount', '9');
        await canApply();

        await fireEvent.click(screen.getByTestId('tx-form-cancel'));
        await screen.findByTestId('confirm-modal-confirm');
        expect(screen.getByTestId('confirm-modal-cancel')).toBeInTheDocument();
        expect(applyAndGo()).toBeNull();
        expect(onClose).not.toHaveBeenCalled();
        expect(onPushDraft).not.toHaveBeenCalled();
    });

    it('guard: an «Open» cancelled at the window is forgotten — a later plain close has no «Apply and go»', async () => {
        const {onOpenRow} = newBuyHosted([opDraft('n-fee', 'new fee')]);
        await waitForKeys(['op-n-fee']);
        await typeInto('tx-form-cash-amount', '9');
        await canApply();
        await openAsks('tx-form-charge-open-op-n-fee');
        expect(applyAndGo(), 'premise: offered on «Open»').not.toBeNull();
        await fireEvent.click(screen.getByTestId('confirm-modal-cancel'));
        await waitFor(() => expect(screen.queryByTestId('confirm-modal-confirm')).toBeNull());

        await fireEvent.click(screen.getByTestId('tx-form-cancel'));
        await screen.findByTestId('confirm-modal-confirm');
        expect(applyAndGo()).toBeNull();
        expect(onOpenRow).not.toHaveBeenCalled();
    });

    // (v)
    it('guard: the standalone form («Save», commitOnSave) — the window of «Open» has no «Apply and go»', async () => {
        answer(() => [PARENT_10()]);
        const onOpenTransaction = vi.fn();
        const {onClose} = mount({mode: 'edit', onOpenTransaction, items: [FEE_ROW()]});
        await waitFor(() => expect(screen.getByTestId('tx-form-parent')).toHaveAttribute('data-state', 'ready'));
        await typeInto('tx-form-cash-amount', '9');

        await openAsks('tx-form-parent-open');
        expect(screen.getByTestId('confirm-modal-cancel')).toBeInTheDocument();
        expect(applyAndGo()).toBeNull();

        await fireEvent.click(screen.getByTestId('confirm-modal-confirm'));
        expect(onOpenTransaction, '«Discard» still opens').toHaveBeenCalledWith(10);
        expect(onClose).not.toHaveBeenCalled();
    });
});
