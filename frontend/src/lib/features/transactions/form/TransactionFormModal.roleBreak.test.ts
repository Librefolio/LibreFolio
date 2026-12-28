// @vitest-environment jsdom
/**
 * TransactionFormModal — the window before a change of TYPE takes a NEW row out of its role (project 66, lot TL-15).
 * RED FIRST: `roleBreak` (txCharges.ts) and the window `tx-form-role-break` do not exist yet.
 *
 * Only a new row of the Bulk changes its type freely (`mode: 'create'`, the row handed), so the form is mounted as the Bulk
 * hosts it. Today nothing asks: a FEE under a parent turned into a DEPOSIT keeps its link (the service answers
 * `chargeNotACharge`), a BUY with charges turned into a TAX keeps them (`chargeParentTypeNotAllowed`), and when the same
 * change also drops the asset the TL-12 window opens with the wrong reason (broker and asset). Those service codes are
 * not reachable here — the Form only pushes a payload — so each red says what the form shows instead: which window is up,
 * and which type the select shows.
 *
 *   C3  a new charge, its parent a NEW row of the Bulk (`_newParent`), this the parent's only charge left linked
 *       (`_newParent.otherCharges === 0`) → Cancel · Unlink · «Delete the <parent type>»
 *   C3  the same with sisters still linked (`otherCharges > 0`)                            → Cancel · Unlink
 *   C4  a new charge, its parent SAVED (handed, or picked in this opening)                   → Cancel · Unlink
 *   M6  a new parent, every linked charge of its section new (`op-`, `new-`)               → Cancel · Unlink · Delete
 *   M7  a new parent, at least one linked charge saved                                       → Cancel · Unlink
 *
 * The window is the ConfirmModal with testId `tx-form-role-break` (on its header, so the dialog is the closest
 * `[role="dialog"]`) and `data-case` = `charge` | `parent` there. DLG-4: the window draws «The group» (`tx-group-row`), and
 * the rows at the other end carry `data-affected` (they replace `tx-form-role-break-item`): `data-tx-id` for a saved row,
 * `data-row-key` for a new one — the `_newParent.key` (`op-<tempId>`) or the draft's key (`op-<tempId>`, `new-<n>`). «Delete…» is `tx-form-role-break-delete`
 * with `data-tone="danger"`.
 *
 * Payloads (Apply): Cancel → as before. Unlink → the new type; a charge sends `_parent_unlink: true` (handed parent) or
 * drops its pick (no `_parent_link`); a parent sends `_charges` with every linked draft in state `unlink` (a `new-` too,
 * which the Bulk makes a create of its own), even though the new type hides the section. Delete → a charge sends
 * `_parent_unlink: true, _parent_delete: true`; a parent sends `op-` drafts in state `delete` and no `new-` draft at all.
 * The pair branch (`_dual`) carries the same keys.
 *
 * The button's text is read from the catalogue by key, never written here (ASSUMED ICU parameters: `type` for the select
 * on the other row's type code, `ref` for the Bulk's row reference, `n` for the count).
 *
 * data-testid, data-* and payloads only, never a translated text.
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';
import {get, writable} from 'svelte/store';
import {_, locale, waitLocale} from 'svelte-i18n';
import {cleanup, fireEvent, render, screen, setupI18n, waitFor, within} from '$test/component';
import {zodiosApi} from '$lib/api';
import {schemas} from '$lib/api/generated';
import {ensureTypesLoaded, getTransactionTypeIconUrl} from '$lib/features/transactions/transactionTypeStore';
import {guideAnchors} from '$lib/features/onboarding/guideAnchors.svelte';
import {formatCurrencyAmountPlain} from '$lib/utils/currency/currencyFormat';
import {mergeAssets, resetAssetStore} from '$lib/stores/reference/assetStore';
import {mergeBrokers, resetBrokerStore} from '$lib/stores/reference/brokerStore';

vi.mock('$lib/features/brokers/BrokerModal.svelte', () => ({default: () => ({})}));
vi.mock('$lib/features/assets/AssetModal.svelte', () => ({default: () => ({})}));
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
    ensureBrokerIconFieldsLoaded: vi.fn().mockResolvedValue(undefined),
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
vi.mock('$lib/stores/app/notify.svelte', () => ({notify: vi.fn()}));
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
//  Invented data. Broker and asset ids never meet: their options share `search-select-option-<id>`.
// ---------------------------------------------------------------------------------------------------------------

const BROKER = {id: 71, name: 'Invented broker Alfa'};
const ASSET = {id: 5, display_name: 'Invented asset five', currency: 'EUR'};

const baseType = {doc_slug: 'x', requires_link: false, event_compatible: false, cost_basis_mode: 'forbidden'} as const;

/** The types these cases use, with the charge roles TX_TYPE_METADATA declares: six parents (two here), two charges, the
 *  rest none — ADJUSTMENT for a single type, FX_CONVERSION for a pair type. */
const TYPES_WITH_CHARGE_ROLES = schemas.TXTypesResponse.parse({
    transaction_types: [
        {...baseType, code: 'BUY', name: 'Buy', description: 'Buy', icon_slug: 'buy', asset_mode: 'required', cash_mode: 'required', quantity_mode: 'required', quantity_sign: 'positive', cash_sign: 'negative', charge_role: 'parent'},
        {...baseType, code: 'DEPOSIT', name: 'Deposit', description: 'Deposit', icon_slug: 'deposit', asset_mode: 'forbidden', cash_mode: 'required', quantity_mode: 'forbidden', quantity_sign: 'zero', cash_sign: 'positive', charge_role: 'parent'},
        {...baseType, code: 'FEE', name: 'Fee', description: 'Fee', icon_slug: 'fee', asset_mode: 'optional', cash_mode: 'required', quantity_mode: 'forbidden', quantity_sign: 'zero', cash_sign: 'negative', charge_role: 'charge'},
        {...baseType, code: 'TAX', name: 'Tax', description: 'Tax', icon_slug: 'tax', asset_mode: 'optional', cash_mode: 'required', quantity_mode: 'forbidden', quantity_sign: 'zero', cash_sign: 'negative', charge_role: 'charge'},
        {...baseType, code: 'ADJUSTMENT', name: 'Adjustment', description: 'Adjustment', icon_slug: 'adjustment', asset_mode: 'required', cash_mode: 'forbidden', quantity_mode: 'required', quantity_sign: 'nonzero', cash_sign: 'zero', event_compatible: true, cost_basis_mode: 'required_qty_pos'},
        {...baseType, code: 'FX_CONVERSION', name: 'FX Conversion', description: 'FX', icon_slug: 'fx-conversion', asset_mode: 'forbidden', cash_mode: 'required', quantity_mode: 'forbidden', requires_link: true, quantity_sign: 'zero', cash_sign: 'nonzero', pair_form_layout: 'fx'},
    ],
    event_types: [],
});

type Row = Record<string, unknown>;
type Draft = Record<string, unknown>;
type Payload = Record<string, unknown>;

const queryApi = () => vi.mocked(zodiosApi.query_transactions_api_v1_transactions_get);

/** A row as the API gives it; a new BUY (no id) unless `over` says otherwise. */
function txRow(over: Row = {}): Row {
    return {
        id: 0,
        broker_id: BROKER.id,
        asset_id: ASSET.id,
        type: 'BUY',
        date: '2024-03-10',
        quantity: '3',
        cash: {code: 'EUR', amount: '-137'},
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
        ...over,
    };
}

/** A new FEE (no id). */
const newFee = (over: Row = {}) => txRow({type: 'FEE', quantity: '0', cash: {code: 'EUR', amount: '-4'}, ...over});
const savedBuy = (id: number) => txRow({id, description: `saved buy ${id}`});
const savedDeposit = (id: number) => txRow({id, type: 'DEPOSIT', asset_id: null, quantity: '0', cash: {code: 'EUR', amount: '500'}, description: `saved deposit ${id}`});

/** The new BUY of the Bulk a charge is handed under (`_newParent`), with how many OTHER charges of it stay linked. */
function handedParent(otherCharges: number, over: Row = {}) {
    return {key: 'op-tl15-buy', ref: 'row 1', row: txRow({id: -1, description: 'the new buy', ...over}), otherCharges};
}

/** A saved charge linked here (`linkNew`), as the Bulk hands it in `_charges`. */
function savedDraft(id: number): Draft {
    const values = {type: 'FEE', cash: {amount: '4', code: 'EUR'}, description: `saved fee ${id}`};
    return {key: `saved-${id}`, id, ...values, original: {...values}, state: 'linked', linkNew: true};
}
/** A new charge of the Bulk, as it hands it in `_charges`. */
const opDraft = (tempId: string, type = 'FEE'): Draft => ({key: `op-${tempId}`, id: null, type, cash: {amount: '2', code: 'EUR'}, description: `new ${type.toLowerCase()} ${tempId}`, original: null, state: 'linked'});

/** The parent read by id, the picker's candidates. */
function answer(opts: {parents?: Row[]; byId?: () => unknown}) {
    queryApi().mockImplementation((async (arg: {queries: {without_parent?: boolean; types?: string[]; ids?: number[]}}) => {
        if (arg.queries.types) return opts.parents ?? [];
        if (arg.queries.ids) return opts.byId ? opts.byId() : [];
        return [];
    }) as never);
}

/** The form as the Bulk hosts it on a new row. */
function bulkNewRow(row: Row, extra: Record<string, unknown> = {}) {
    const onPushDraft = vi.fn();
    const onClose = vi.fn();
    return {onPushDraft, onClose, ...render(TransactionFormModal, {open: true, mode: 'create', commitOnSave: false, allowChargeEdits: true, onPushDraft, onClose, items: [row], ...extra} as never)};
}

// ---------------------------------------------------------------------------------------------------------------
//  What the form shows
// ---------------------------------------------------------------------------------------------------------------

function comboboxIn(testId: string): HTMLElement {
    const combobox = screen.getByTestId(testId).querySelector<HTMLElement>('[role="combobox"]');
    if (!combobox) throw new Error(`no combobox in ${testId}`);
    return combobox;
}
const brokerTrigger = () => comboboxIn('tx-form-broker-wrap');
const typeTrigger = () => comboboxIn('tx-form-type');
const assetTrigger = () => screen.getByTestId('tx-form-asset-trigger');
const options = () => screen.queryAllByTestId(/^search-select-option-/);
const rowKeys = () => screen.queryAllByTestId('tx-form-charge-row').map((row) => row.getAttribute('data-charge-key'));
const parentBox = () => screen.queryByTestId('tx-form-parent');

/** The type the select shows: its trigger has only its icon (`/icons/transactions/<slug>.png`) that is not translated. */
const typeShown = () => typeTrigger().querySelector('img')?.getAttribute('src') ?? null;
const showsType = (type: string) => waitFor(() => expect(typeShown(), 'the type select').toBe(getTransactionTypeIconUrl(type)));
const showsAsset = (name: string) => waitFor(() => expect(assetTrigger(), 'the asset select').toHaveTextContent(name));

async function formSettled() {
    await waitFor(() => expect(brokerTrigger()).toHaveTextContent(BROKER.name));
}

/** Choose `value` in the select of `trigger`; ends on no option left on screen (option ids are shared). */
async function choose(trigger: () => HTMLElement, value: string | number) {
    expect(options(), 'no other list is open').toHaveLength(0);
    await fireEvent.click(trigger());
    await fireEvent.click(await screen.findByTestId(`search-select-option-${value}`));
    await waitFor(() => expect(options()).toHaveLength(0));
}
const chooseType = (type: string) => choose(typeTrigger, type);

// ---------------------------------------------------------------------------------------------------------------
//  The window
// ---------------------------------------------------------------------------------------------------------------

const roleWindow = () => screen.queryByTestId('tx-form-role-break');
const unlinkSavedWindow = () => screen.queryByTestId('tx-form-unlink-saved');

/** What is on screen instead of the window: the message of every red that waits for it. */
function today(): string {
    const dialogs = screen.queryAllByRole('dialog').length;
    return `today: tx-form-unlink-saved ${unlinkSavedWindow() ? 'OPEN (TL-12, the wrong reason)' : 'closed'}, ${dialogs} dialog(s) on screen, the type select shows ${typeShown()}`;
}

type Expected = {case: 'charge' | 'parent'; txIds?: number[]; rowRefs?: string[]; canDelete: boolean};

/** 66 DLG-4: the rows of «The group» at the other end of the link (`data-affected`), in the window's order. */
const affectedRows = (dialog: HTMLElement) =>
    within(dialog)
        .queryAllByTestId('tx-group-row')
        .filter((row) => row.getAttribute('data-affected') === 'true');

/** The window is up — alone, never with TL-12's — names the rows at the other end, and offers the expected buttons. */
async function windowShows(expected: Expected): Promise<HTMLElement> {
    await waitFor(() => expect(roleWindow(), `66 TL-15: the window tx-form-role-break does not open — ${today()}`).not.toBeNull());
    expect(unlinkSavedWindow(), 'one window only: never also TL-12’s').toBeNull();
    const header = roleWindow()!;
    expect(header).toHaveAttribute('data-case', expected.case);
    const dialog = header.closest<HTMLElement>('[role="dialog"]');
    expect(dialog, 'the window is a dialog').not.toBeNull();
    const items = affectedRows(dialog!);
    expect(
        items.filter((item) => item.hasAttribute('data-tx-id')).map((item) => item.getAttribute('data-tx-id')),
        'the saved rows it names',
    ).toEqual((expected.txIds ?? []).map(String));
    expect(
        items.filter((item) => !item.hasAttribute('data-tx-id')).map((item) => item.getAttribute('data-row-key')),
        'the new rows it names (their key)',
    ).toEqual(expected.rowRefs ?? []);
    expect(items, 'one item per row, each named once').toHaveLength((expected.txIds?.length ?? 0) + (expected.rowRefs?.length ?? 0));
    for (const item of items) {
        expect(item).toBeVisible();
        expect((item.textContent ?? '').trim(), 'an item says which row it is').not.toBe('');
    }
    expect(within(dialog!).getByTestId('confirm-modal-cancel')).toBeVisible();
    expect(within(dialog!).getByTestId('confirm-modal-confirm')).toBeVisible();
    const del = within(dialog!).queryByTestId('tx-form-role-break-delete');
    if (expected.canDelete) {
        expect(del, '«Delete…» is offered').not.toBeNull();
        expect(del, 'with the look of the buttons that delete').toHaveAttribute('data-tone', 'danger');
    } else {
        expect(del, 'no «Delete…» here').toBeNull();
    }
    expect(dialog!.textContent, 'no text is missing').not.toMatch(/\b(?:transactions|common)(?:\.[A-Za-z]+)+/);
    return dialog!;
}

async function answerWindow(button: 'cancel' | 'unlink' | 'delete') {
    const dialog = roleWindow()!.closest<HTMLElement>('[role="dialog"]')!;
    const testId = button === 'cancel' ? 'confirm-modal-cancel' : button === 'unlink' ? 'confirm-modal-confirm' : 'tx-form-role-break-delete';
    await fireEvent.click(within(dialog).getByTestId(testId));
    await waitFor(() => expect(roleWindow()).toBeNull());
    expect(screen.queryByTestId('confirm-modal-confirm'), 'no other question follows').toBeNull();
}

/** Nothing asks anything: a window would be up by now, since the change itself is on screen. */
function noRoleWindow() {
    expect(roleWindow(), 'no role-break window').toBeNull();
}

async function applied(onPushDraft: ReturnType<typeof vi.fn>): Promise<Payload> {
    await waitFor(() => expect(screen.getByTestId('tx-form-save')).toBeEnabled());
    await fireEvent.click(screen.getByTestId('tx-form-save'));
    expect(onPushDraft).toHaveBeenCalledTimes(1);
    return onPushDraft.mock.calls[0][0] as Payload;
}

const draftsOf = (payload: Payload) => payload._charges as Draft[] | undefined;
const statesOf = (payload: Payload) => (draftsOf(payload) ?? []).map((draft) => [draft.key, draft.state]);

/** The text of «Delete…», read from the catalogue by key (never written here). */
function catalogue(key: string, values: Record<string, unknown>): string {
    const text = get(_)(`transactions.form.roleBreak.${key}`, {values: values as never});
    expect(text, `premise: the catalogue has transactions.form.roleBreak.${key}`).not.toBe(`transactions.form.roleBreak.${key}`);
    return text;
}

/** 66 DLG-4: a text of `transactions.links.*`, read from the catalogue by key. */
function links(key: string, values: Record<string, unknown> = {}): string {
    const text = get(_)(`transactions.links.${key}`, {values: values as never});
    expect(text, `premise: the catalogue has transactions.links.${key}`).not.toBe(`transactions.links.${key}`);
    return text;
}
const capFirst = (text: string) => text.charAt(0).toLocaleUpperCase() + text.slice(1);

/** 66 DLG-4: «The group» of the window, one line per row: role, its handle (`#id` saved, the key new, `self` for this
 *  row), then the badges it carries. */
function groupOf(dialog: HTMLElement): string[] {
    return within(dialog)
        .getAllByTestId('tx-group-row')
        .map((row) => {
            const handle = row.getAttribute('data-tx-id') ? `#${row.getAttribute('data-tx-id')}` : (row.getAttribute('data-row-key') ?? 'self');
            const flags = ['current', 'saved', 'affected'].filter((flag) => row.getAttribute(`data-${flag}`) === 'true');
            return [row.getAttribute('data-role'), handle, ...flags].join(' ');
        });
}

/** 66 DLG-4: «After», one entry per button in order: the button's name, then what it does. */
function afterOf(dialog: HTMLElement): Array<[string, string]> {
    return within(dialog)
        .getAllByTestId(/^tx-link-after-/)
        .map((line) => [line.getAttribute('data-testid')!.replace('tx-link-after-', ''), (line.textContent ?? '').replace(/\s+/g, ' ').trim()]);
}

/** 66 DLG-4: the small line saying why «Delete…» is missing; `null` when there is none. */
const whyOf = (dialog: HTMLElement) => within(dialog).queryByTestId('tx-link-why')?.textContent?.trim() ?? null;

// ---------------------------------------------------------------------------------------------------------------
//  The rows the cases start from
// ---------------------------------------------------------------------------------------------------------------

/** A new FEE under the new BUY of the Bulk (C3). */
async function feeUnderNewBuy(otherCharges: number, extra: Record<string, unknown> = {}) {
    const mounted = bulkNewRow(newFee({_newParent: handedParent(otherCharges)}), extra);
    await formSettled();
    await waitFor(() => expect(parentBox()).toHaveAttribute('data-state', 'ready'));
    return mounted;
}

/** A new FEE the Bulk holds under the saved BUY #10 (C4, handed). */
async function feeUnderSavedBuy() {
    answer({byId: () => [savedBuy(10)]});
    const mounted = bulkNewRow(newFee({parent_transaction_id: 10}));
    await formSettled();
    await waitFor(() => expect(parentBox()).toHaveAttribute('data-state', 'ready'));
    return mounted;
}

/** A new FEE with the saved BUY #10 picked as its parent in this very opening (C4, picked). */
async function feeWithPickedBuy() {
    answer({parents: [savedBuy(10)]});
    const mounted = bulkNewRow(newFee());
    await formSettled();
    await waitFor(() => expect(parentBox()).toHaveAttribute('data-state', 'empty'));
    await fireEvent.click(screen.getByTestId('tx-form-parent-link'));
    const picker = within(await screen.findByTestId('tx-picker-modal'));
    await fireEvent.click(await picker.findByTestId('dt-row-checkbox-tx-10'));
    await waitFor(() => expect(picker.getByTestId('dt-row-checkbox-tx-10')).toHaveAttribute('data-state', 'checked'));
    await fireEvent.click(screen.getByTestId('tx-picker-add'));
    await waitFor(() => expect(screen.queryByTestId('tx-picker-modal')).toBeNull());
    await waitFor(() => expect(parentBox()).toHaveAttribute('data-state', 'pending'));
    return mounted;
}

/** A new BUY opened with these charges linked under it. */
async function buyWith(charges: Draft[], extra: Record<string, unknown> = {}) {
    const mounted = bulkNewRow({...txRow(), _charges: charges}, extra);
    // The section shows the linked ones; a draft unlinked or deleted is kept in `_charges`, not on screen.
    await waitFor(() => expect(rowKeys()).toEqual(charges.filter((draft) => draft.state === 'linked').map((draft) => draft.key)));
    await formSettled();
    return mounted;
}

/** A FEE written in the section of this form (`new-<n>`); returns its key. */
async function addFeeHere(amount: string): Promise<string> {
    const before = rowKeys();
    await fireEvent.click(screen.getByTestId('tx-form-charges-add-FEE'));
    await waitFor(() => expect(rowKeys()).toHaveLength(before.length + 1));
    const key = rowKeys().find((k) => !before.includes(k))!;
    expect(key, 'premise: a row written here is keyed new-<n>').toMatch(/^new-/);
    const input = screen.getByTestId(`tx-form-charge-cash-${key}-amount`) as HTMLInputElement;
    await fireEvent.input(input, {target: {value: amount}});
    await fireEvent.blur(input);
    return key;
}

async function setCashAmount(testid: string, amount: string) {
    const input = screen.getByTestId(`${testid}-amount`) as HTMLInputElement;
    await fireEvent.input(input, {target: {value: amount}});
    await fireEvent.blur(input);
}

// ---------------------------------------------------------------------------------------------------------------

describe('TransactionFormModal — the window before a change of type ends a link (66 TL-15)', () => {
    beforeAll(async () => {
        vi.mocked(zodiosApi.get_transaction_types_api_v1_transactions_types_get).mockResolvedValue(TYPES_WITH_CHARGE_ROLES);
        await setupI18n();
        await ensureTypesLoaded();
    });

    beforeEach(() => {
        queryApi().mockReset();
        queryApi().mockImplementation(async () => []);
        guideAnchors.clear();
        resetAssetStore();
        resetBrokerStore();
        mergeAssets([{...ASSET, quote_base_quantity: 1, active: true}] as never);
        mergeBrokers([{...BROKER, user_role: 'OWNER'}] as never);
    });

    afterEach(() => {
        cleanup();
        guideAnchors.clear();
        resetAssetStore();
        resetBrokerStore();
    });

    // -----------------------------------------------------------------------------------------------------------
    //  C3 — a new charge under a new parent of the Bulk
    // -----------------------------------------------------------------------------------------------------------

    describe('C3: a new FEE under the new BUY of the Bulk', () => {
        it('its only charge, → DEPOSIT: the window names the BUY by its key, three buttons', async () => {
            await feeUnderNewBuy(0);
            await chooseType('DEPOSIT');
            await windowShows({case: 'charge', rowRefs: ['op-tl15-buy'], canDelete: true});
        });

        it('its only charge, Cancel: the type is FEE again, the link stays, nothing about the parent is sent', async () => {
            const {onPushDraft} = await feeUnderNewBuy(0);
            await chooseType('DEPOSIT');
            await windowShows({case: 'charge', rowRefs: ['op-tl15-buy'], canDelete: true});
            await answerWindow('cancel');

            await showsType('FEE');
            await showsAsset(ASSET.display_name);
            expect(parentBox()).toHaveAttribute('data-state', 'ready');
            const payload = await applied(onPushDraft);
            expect(payload).toMatchObject({type: 'FEE', asset_id: ASSET.id});
            expect(payload).not.toHaveProperty('_parent_unlink');
            expect(payload).not.toHaveProperty('_parent_delete');
        });

        it('its only charge, Unlink: the type changes, _parent_unlink, the BUY stays', async () => {
            const {onPushDraft} = await feeUnderNewBuy(0);
            await chooseType('DEPOSIT');
            await windowShows({case: 'charge', rowRefs: ['op-tl15-buy'], canDelete: true});
            await answerWindow('unlink');

            await showsType('DEPOSIT');
            const payload = await applied(onPushDraft);
            expect(payload).toMatchObject({type: 'DEPOSIT', _parent_unlink: true});
            expect(payload).not.toHaveProperty('_parent_delete');
        });

        it('its only charge, Delete: the type changes, _parent_unlink and _parent_delete (unlinked first, then the BUY goes)', async () => {
            const {onPushDraft} = await feeUnderNewBuy(0);
            await chooseType('DEPOSIT');
            await windowShows({case: 'charge', rowRefs: ['op-tl15-buy'], canDelete: true});
            await answerWindow('delete');

            await showsType('DEPOSIT');
            expect(await applied(onPushDraft)).toMatchObject({type: 'DEPOSIT', _parent_unlink: true, _parent_delete: true});
        });

        it('with a sister still linked (otherCharges 1): the window, Cancel and Unlink only', async () => {
            const {onPushDraft} = await feeUnderNewBuy(1);
            await chooseType('DEPOSIT');
            await windowShows({case: 'charge', rowRefs: ['op-tl15-buy'], canDelete: false});
            await answerWindow('unlink');

            const payload = await applied(onPushDraft);
            expect(payload).toMatchObject({type: 'DEPOSIT', _parent_unlink: true});
            expect(payload).not.toHaveProperty('_parent_delete');
        });

        it('→ ADJUSTMENT (no role) and → FX_CONVERSION (a pair type): the same window', async () => {
            await feeUnderNewBuy(0);
            await chooseType('ADJUSTMENT');
            await windowShows({case: 'charge', rowRefs: ['op-tl15-buy'], canDelete: true});
            await answerWindow('cancel');
            await showsType('FEE');

            await chooseType('FX_CONVERSION');
            await windowShows({case: 'charge', rowRefs: ['op-tl15-buy'], canDelete: true});
        });

        it('the pair branch: → FX_CONVERSION, Delete, Apply → the _dual payload carries _parent_unlink and _parent_delete', async () => {
            const {onPushDraft} = await feeUnderNewBuy(0);
            await chooseType('FX_CONVERSION');
            await windowShows({case: 'charge', rowRefs: ['op-tl15-buy'], canDelete: true});
            await answerWindow('delete');
            await waitFor(() => expect(screen.getByTestId('tx-form-dual-split')).toBeInTheDocument());
            await setCashAmount('tx-form-cash-from', '4');
            await setCashAmount('tx-form-cash-to', '5');

            const payload = await applied(onPushDraft);
            expect(payload._dual, 'premise: the pair pushes its two legs').toBe(true);
            expect(payload).toMatchObject({_parent_unlink: true, _parent_delete: true});
        });

        it('guard: FEE → TAX keeps the role: no window, the link stays', async () => {
            const {onPushDraft} = await feeUnderNewBuy(0);
            await chooseType('TAX');
            await showsType('TAX');
            noRoleWindow();
            expect(parentBox()).toHaveAttribute('data-state', 'ready');
            expect(await applied(onPushDraft)).not.toHaveProperty('_parent_unlink');
        });

        it('«Delete» names the other row by its type; when this row takes that same type, by its row reference too', async () => {
            await feeUnderNewBuy(0);
            await chooseType('DEPOSIT');
            const dialog = await windowShows({case: 'charge', rowRefs: ['op-tl15-buy'], canDelete: true});
            const plain = catalogue('deleteOne', {type: 'BUY'});
            expect(within(dialog).getByTestId('tx-form-role-break-delete')).toHaveAccessibleName(plain);
            await answerWindow('cancel');
            await showsType('FEE');

            await chooseType('BUY');
            const same = await windowShows({case: 'charge', rowRefs: ['op-tl15-buy'], canDelete: true});
            const withRef = catalogue('deleteOneRow', {type: 'BUY', ref: 'row 1'});
            expect(withRef, 'the row reference tells the two BUYs apart').not.toBe(plain);
            expect(within(same).getByTestId('tx-form-role-break-delete')).toHaveAccessibleName(withRef);
        });

        it('closing the form after «Delete» without Apply sends nothing: the BUY is never deleted', async () => {
            const {onPushDraft, onClose} = await feeUnderNewBuy(0);
            await chooseType('DEPOSIT');
            await windowShows({case: 'charge', rowRefs: ['op-tl15-buy'], canDelete: true});
            await answerWindow('delete');

            await fireEvent.click(screen.getByTestId('tx-form-cancel'));
            await fireEvent.click(await screen.findByTestId('confirm-modal-confirm'));
            await waitFor(() => expect(onClose).toHaveBeenCalledTimes(1));
            expect(onPushDraft, 'nothing reached the Bulk').not.toHaveBeenCalled();
        });
    });

    // -----------------------------------------------------------------------------------------------------------
    //  C4 — a new charge under a SAVED parent
    // -----------------------------------------------------------------------------------------------------------

    describe('C4: a new FEE under a saved transaction', () => {
        // Was TL-12 (savedLinks «handed, the type changed to one with no asset»): the asset goes too, but the reason is
        // the role. One window, this one, never tx-form-unlink-saved.
        it('handed, → DEPOSIT (the asset goes too): ONE window, the role’s, naming #10; no «Delete» for a saved row', async () => {
            await feeUnderSavedBuy();
            await chooseType('DEPOSIT');
            await windowShows({case: 'charge', txIds: [10], canDelete: false});
        });

        it('handed, Cancel: FEE, its asset and its link kept, nothing sent about the parent', async () => {
            const {onPushDraft} = await feeUnderSavedBuy();
            await chooseType('DEPOSIT');
            await windowShows({case: 'charge', txIds: [10], canDelete: false});
            await answerWindow('cancel');

            await showsType('FEE');
            await showsAsset(ASSET.display_name);
            expect(parentBox()).toHaveAttribute('data-state', 'ready');
            const payload = await applied(onPushDraft);
            expect(payload).toMatchObject({type: 'FEE', asset_id: ASSET.id});
            expect(payload).not.toHaveProperty('_parent_unlink');
        });

        it('handed, Unlink: DEPOSIT, and Apply still carries _parent_unlink though the form is no longer a charge', async () => {
            const {onPushDraft} = await feeUnderSavedBuy();
            await chooseType('DEPOSIT');
            await windowShows({case: 'charge', txIds: [10], canDelete: false});
            await answerWindow('unlink');

            await showsType('DEPOSIT');
            const payload = await applied(onPushDraft);
            expect(payload).toMatchObject({type: 'DEPOSIT', _parent_unlink: true});
            expect(payload).not.toHaveProperty('_parent_link');
            expect(payload).not.toHaveProperty('_parent_delete');
        });

        // The TL-12 guard reversed (TransactionBulkModal.test.ts, «a new FEE with no asset under a saved DEPOSIT, turned
        // into a DEPOSIT without unlinking»): no asset on either side, so TL-12 has nothing to say; today nothing asks.
        it('a FEE with no asset under the saved DEPOSIT #30, → DEPOSIT: the window; Unlink sends _parent_unlink', async () => {
            answer({byId: () => [savedDeposit(30)]});
            const {onPushDraft} = bulkNewRow(newFee({asset_id: null, parent_transaction_id: 30}));
            await formSettled();
            await waitFor(() => expect(parentBox()).toHaveAttribute('data-state', 'ready'));

            await chooseType('DEPOSIT');
            await windowShows({case: 'charge', txIds: [30], canDelete: false});
            await answerWindow('unlink');

            expect(await applied(onPushDraft)).toMatchObject({type: 'DEPOSIT', _parent_unlink: true});
        });

        it('picked in this opening, → DEPOSIT: the window names #10, no «Delete»; Unlink drops the pick (no _parent_link, nothing to unlink)', async () => {
            const {onPushDraft} = await feeWithPickedBuy();
            await chooseType('DEPOSIT');
            await windowShows({case: 'charge', txIds: [10], canDelete: false});
            expect(parentBox(), 'not dropped before the answer').toHaveAttribute('data-state', 'pending');
            await answerWindow('unlink');

            const payload = await applied(onPushDraft);
            expect(payload).toMatchObject({type: 'DEPOSIT'});
            expect(payload).not.toHaveProperty('_parent_link');
            expect(payload).not.toHaveProperty('_parent_unlink');
        });

        it('picked, Cancel: the pick and the type are kept', async () => {
            const {onPushDraft} = await feeWithPickedBuy();
            await chooseType('DEPOSIT');
            await windowShows({case: 'charge', txIds: [10], canDelete: false});
            await answerWindow('cancel');

            await showsType('FEE');
            expect(parentBox()).toHaveAttribute('data-state', 'pending');
            expect(await applied(onPushDraft)).toMatchObject({type: 'FEE', _parent_link: 10});
        });

        it('the pair branch: → FX_CONVERSION, Unlink, Apply → the _dual payload carries _parent_unlink', async () => {
            const {onPushDraft} = await feeUnderSavedBuy();
            await chooseType('FX_CONVERSION');
            await windowShows({case: 'charge', txIds: [10], canDelete: false});
            await answerWindow('unlink');
            await waitFor(() => expect(screen.getByTestId('tx-form-dual-split')).toBeInTheDocument());
            await setCashAmount('tx-form-cash-from', '4');
            await setCashAmount('tx-form-cash-to', '5');

            const payload = await applied(onPushDraft);
            expect(payload._dual, 'premise: the pair pushes its two legs').toBe(true);
            expect(payload, 'today the _dual branch carries no _parent_unlink').toMatchObject({_parent_unlink: true});
        });
    });

    // -----------------------------------------------------------------------------------------------------------
    //  M6 / M7 — a new parent that can no longer have charges
    // -----------------------------------------------------------------------------------------------------------

    describe('M6: a new BUY whose linked charges are all new', () => {
        it('one charge of the Bulk, → TAX: the window names it by its key; «Delete» names its type', async () => {
            await buyWith([opDraft('n-fee')]);
            await chooseType('TAX');
            const dialog = await windowShows({case: 'parent', rowRefs: ['op-n-fee'], canDelete: true});
            expect(within(dialog).getByTestId('tx-form-role-break-delete')).toHaveAccessibleName(catalogue('deleteOne', {type: 'FEE'}));
        });

        it('two (one of the Bulk, one written here): «Delete the charges (2)»', async () => {
            await buyWith([opDraft('n-fee')]);
            const key = await addFeeHere('3');
            await chooseType('TAX');
            const dialog = await windowShows({case: 'parent', rowRefs: ['op-n-fee', key], canDelete: true});
            expect(within(dialog).getByTestId('tx-form-role-break-delete')).toHaveAccessibleName(catalogue('deleteMany', {n: 2}));
        });

        it('Cancel: the type is BUY again, both charges linked, sent as they were', async () => {
            const {onPushDraft} = await buyWith([opDraft('n-fee')]);
            const key = await addFeeHere('3');
            await chooseType('TAX');
            await windowShows({case: 'parent', rowRefs: ['op-n-fee', key], canDelete: true});
            await answerWindow('cancel');

            await showsType('BUY');
            expect(rowKeys()).toEqual(['op-n-fee', key]);
            const payload = await applied(onPushDraft);
            expect(payload).toMatchObject({type: 'BUY'});
            expect(statesOf(payload)).toEqual([
                ['op-n-fee', 'linked'],
                [key, 'linked'],
            ]);
        });

        it('Unlink: TAX, and _charges still goes though the section is gone — both in state unlink (the new- one too)', async () => {
            const {onPushDraft} = await buyWith([opDraft('n-fee')]);
            const key = await addFeeHere('3');
            await chooseType('TAX');
            await windowShows({case: 'parent', rowRefs: ['op-n-fee', key], canDelete: true});
            await answerWindow('unlink');

            await showsType('TAX');
            const payload = await applied(onPushDraft);
            expect(payload).toMatchObject({type: 'TAX'});
            expect(draftsOf(payload), 'today a type with no charges section sends no _charges').toBeDefined();
            expect(statesOf(payload)).toEqual([
                ['op-n-fee', 'unlink'],
                [key, 'unlink'],
            ]);
            expect(
                draftsOf(payload)!.find((draft) => draft.key === key),
                'the new- row keeps what was typed',
            ).toMatchObject({type: 'FEE', cash: {amount: '3'}});
        });

        it('Delete: the op- row in state delete, the new- row gone from the list', async () => {
            const {onPushDraft} = await buyWith([opDraft('n-fee')]);
            await addFeeHere('3');
            await chooseType('TAX');
            await answerWindowAfter({case: 'parent', canDelete: true}, 'delete');

            const payload = await applied(onPushDraft);
            expect(payload).toMatchObject({type: 'TAX'});
            expect(statesOf(payload)).toEqual([['op-n-fee', 'delete']]);
        });

        it('the pair branch: → FX_CONVERSION, Unlink → the _dual payload carries _charges in state unlink', async () => {
            const {onPushDraft} = await buyWith([opDraft('n-fee')]);
            await chooseType('FX_CONVERSION');
            await windowShows({case: 'parent', rowRefs: ['op-n-fee'], canDelete: true});
            await answerWindow('unlink');
            await waitFor(() => expect(screen.getByTestId('tx-form-dual-split')).toBeInTheDocument());
            await setCashAmount('tx-form-cash-from', '137');
            await setCashAmount('tx-form-cash-to', '150');

            const payload = await applied(onPushDraft);
            expect(payload._dual, 'premise: the pair pushes its two legs').toBe(true);
            expect(statesOf(payload), 'today the _dual branch carries no _charges').toEqual([['op-n-fee', 'unlink']]);
        });

        it('the pair branch, Delete → the _dual payload carries the op- row in state delete', async () => {
            const {onPushDraft} = await buyWith([opDraft('n-fee')]);
            await chooseType('FX_CONVERSION');
            await answerWindowAfter({case: 'parent', canDelete: true}, 'delete');
            await waitFor(() => expect(screen.getByTestId('tx-form-dual-split')).toBeInTheDocument());
            await setCashAmount('tx-form-cash-from', '137');
            await setCashAmount('tx-form-cash-to', '150');

            const payload = await applied(onPushDraft);
            expect(payload._dual).toBe(true);
            expect(statesOf(payload)).toEqual([['op-n-fee', 'delete']]);
        });

        it('closing the form after «Delete» without Apply sends nothing', async () => {
            const {onPushDraft, onClose} = await buyWith([opDraft('n-fee')]);
            await chooseType('TAX');
            await answerWindowAfter({case: 'parent', canDelete: true}, 'delete');

            await fireEvent.click(screen.getByTestId('tx-form-cancel'));
            await fireEvent.click(await screen.findByTestId('confirm-modal-confirm'));
            await waitFor(() => expect(onClose).toHaveBeenCalledTimes(1));
            expect(onPushDraft).not.toHaveBeenCalled();
        });

        it('guard: BUY → DEPOSIT keeps the role (and new charges follow, TL-3b): no window at all', async () => {
            const {onPushDraft} = await buyWith([opDraft('n-fee')]);
            await chooseType('DEPOSIT');
            await showsType('DEPOSIT');
            noRoleWindow();
            expect(unlinkSavedWindow()).toBeNull();
            expect(statesOf(await applied(onPushDraft))).toEqual([['op-n-fee', 'linked']]);
        });
    });

    // -----------------------------------------------------------------------------------------------------------
    //  66 TL-15b: the charges a parent's «Unlink» sets free keep the broker, asset and date the parent had BEFORE.
    //  The Bulk reads them from the row it edits; a row added with «+ Add row» has none, so the Form says them itself:
    //  `_parent_before: {broker_id, asset_id, date}`, the draft's values at the moment of «Unlink» (before `applyType`
    //  clears an asset the new type forbids), on the normal and on the `_dual` payload (`linkChoices`). Never sent when
    //  nothing was freed (no break, Cancel, «Delete…»). No single (non-pair) type both ends the parent role and forbids
    //  the asset (TX_TYPE_METADATA: FEE/TAX optional, ADJUSTMENT/REWARD required), so the single branch is checked on
    //  BUY → TAX, where the date moved after the break is what tells «at the break» from «as sent».
    // -----------------------------------------------------------------------------------------------------------

    describe('66 TL-15b: _parent_before — what the parent was when «Unlink» set its new charges free', () => {
        const BEFORE = {broker_id: BROKER.id, asset_id: ASSET.id, date: '2024-03-10'};
        const TODAY_NONE = '66 TL-15b: the form sends no _parent_before today — a pair added with «+ Add row» frees its FEE with the leg’s broker and date and no asset';

        /** The date of the form's main row (the single section, or the «from» half of a pair). */
        async function setMainDate(wrapperTestId: 'tx-form-date-wrap' | 'tx-form-dual-from', date: string) {
            const input = within(within(screen.getByTestId(wrapperTestId)).getByTestId('single-date-picker-root')).getByRole('textbox') as HTMLInputElement;
            await fireEvent.input(input, {target: {value: date}});
            await fireEvent.blur(input);
            await waitFor(() => expect(input).toHaveValue(date));
        }

        /** → FX_CONVERSION, the window answered, the pair's two amounts typed. */
        async function toPair(button: 'unlink' | 'delete') {
            await chooseType('FX_CONVERSION');
            await answerWindowAfter({case: 'parent', canDelete: true}, button);
            await waitFor(() => expect(screen.getByTestId('tx-form-dual-split')).toBeInTheDocument());
            await setCashAmount('tx-form-cash-from', '137');
            await setCashAmount('tx-form-cash-to', '150');
        }

        it('the pair branch: → FX_CONVERSION, Unlink → the _dual payload carries _parent_before, the BUY’s broker, asset and date', async () => {
            const {onPushDraft} = await buyWith([opDraft('n-fee')]);
            await toPair('unlink');

            const payload = await applied(onPushDraft);
            expect(payload._dual, 'premise: the pair pushes its two legs').toBe(true);
            expect(payload.asset_id ?? null, 'premise: the row itself lost its asset (FX_CONVERSION forbids one)').toBeNull();
            expect(statesOf(payload), 'premise: the FEE is set free').toEqual([['op-n-fee', 'unlink']]);
            expect(payload._parent_before, TODAY_NONE).toEqual(BEFORE);
        });

        it('the pair branch: a date moved AFTER «Unlink» is sent as the row’s; _parent_before keeps the date of the break', async () => {
            const {onPushDraft} = await buyWith([opDraft('n-fee')]);
            await toPair('unlink');
            await setMainDate('tx-form-dual-from', '2024-03-15');

            const payload = await applied(onPushDraft);
            expect(payload.date, 'premise: the leg takes the new date').toBe('2024-03-15');
            expect(payload._parent_before, TODAY_NONE).toEqual(BEFORE);
        });

        it('the single branch: → TAX, Unlink, then the date moved → _parent_before has the BUY’s values at the break', async () => {
            const {onPushDraft} = await buyWith([opDraft('n-fee')]);
            await chooseType('TAX');
            await answerWindowAfter({case: 'parent', canDelete: true}, 'unlink');
            await showsType('TAX');
            await setMainDate('tx-form-date-wrap', '2024-03-15');

            const payload = await applied(onPushDraft);
            expect(payload, 'premise: the row is sent with its new type and date').toMatchObject({type: 'TAX', date: '2024-03-15'});
            expect(statesOf(payload), 'premise: the FEE is set free').toEqual([['op-n-fee', 'unlink']]);
            expect(payload._parent_before, '66 TL-15b: the form sends no _parent_before today — a row added with «+ Add row» frees its FEE with the date typed after the break').toEqual(BEFORE);
        });

        it('a date moved BEFORE the break is the parent’s date at «Unlink»: _parent_before carries it, not the one the form opened with', async () => {
            const {onPushDraft} = await buyWith([opDraft('n-fee')]);
            await setMainDate('tx-form-date-wrap', '2024-03-12');
            await chooseType('TAX');
            await answerWindowAfter({case: 'parent', canDelete: true}, 'unlink');

            const payload = await applied(onPushDraft);
            expect(payload._parent_before, '66 TL-15b: the form sends no _parent_before today').toEqual({...BEFORE, date: '2024-03-12'});
        });

        it('guard: a plain Apply, no change of type → no _parent_before', async () => {
            const {onPushDraft} = await buyWith([opDraft('n-fee')]);
            const payload = await applied(onPushDraft);
            expect(statesOf(payload), 'premise: the FEE stays linked').toEqual([['op-n-fee', 'linked']]);
            expect(payload).not.toHaveProperty('_parent_before');
        });

        it('guard: Cancel in the window → no _parent_before', async () => {
            const {onPushDraft} = await buyWith([opDraft('n-fee')]);
            await chooseType('TAX');
            await answerWindowAfter({case: 'parent', canDelete: true}, 'cancel');
            await showsType('BUY');
            expect(await applied(onPushDraft)).not.toHaveProperty('_parent_before');
        });

        it('guard: «Delete…» (every charge new, nothing set free) → no _parent_before, single or pair', async () => {
            const single = await buyWith([opDraft('n-fee')]);
            await chooseType('TAX');
            await answerWindowAfter({case: 'parent', canDelete: true}, 'delete');
            const payload = await applied(single.onPushDraft);
            expect(statesOf(payload), 'premise: the FEE goes').toEqual([['op-n-fee', 'delete']]);
            expect(payload).not.toHaveProperty('_parent_before');
            cleanup();

            const pair = await buyWith([opDraft('n-fee')]);
            await toPair('delete');
            const dual = await applied(pair.onPushDraft);
            expect(dual._dual, 'premise: the pair pushes its two legs').toBe(true);
            expect(statesOf(dual), 'premise: the FEE goes').toEqual([['op-n-fee', 'delete']]);
            expect(dual).not.toHaveProperty('_parent_before');
        });
    });

    // -----------------------------------------------------------------------------------------------------------
    //  TL-15 review: a row of the Bulk PICKED with the charges picker in this opening (`pickedKeys`) was a free row
    //  before, not a charge of this parent. The Bulk never removes it on «delete» (`applyChargeDrafts` removes an `op-`
    //  only when it is the parent's own), so «Delete» must not be offered for it. The picker gets the Bulk's rows through
    //  `bulkCandidates` (a mirror keyed `_bulkKey: 'op-<tempId>'`, a synthetic negative id), as the Bulk hands them.
    // -----------------------------------------------------------------------------------------------------------

    describe('M6 with a row of the Bulk picked in this opening', () => {
        /** A free FEE of the Bulk, as `bulkCandidates` mirrors it: same broker and asset as the BUY. */
        const bulkFree = () => newFee({id: -7, description: 'free fee of the bulk', _bulkKey: 'op-n-free', _rowRef: 'row 4'});

        /** A new BUY with `handed` linked, then the Bulk's free FEE picked into its section in this opening. */
        async function buyWithPickedBulkRow(handed: Draft[] = []) {
            const bulkCandidates = vi.fn(() => ({rows: [bulkFree()], exclude: []}));
            const mounted = bulkNewRow({...txRow(), _charges: handed}, {bulkCandidates});
            await waitFor(() => expect(rowKeys()).toEqual(handed.map((draft) => draft.key)));
            await formSettled();
            await fireEvent.click(await screen.findByTestId('tx-form-charges-link-existing'));
            const picker = within(await screen.findByTestId('tx-picker-modal'));
            await fireEvent.click(await picker.findByTestId('dt-row-checkbox-tx--7'));
            await waitFor(() => expect(picker.getByTestId('dt-row-checkbox-tx--7')).toHaveAttribute('data-state', 'checked'));
            await fireEvent.click(screen.getByTestId('tx-picker-add'));
            await waitFor(() => expect(screen.queryByTestId('tx-picker-modal')).toBeNull());
            await waitFor(() => expect(rowKeys(), 'premise: the Bulk row joined the section by its key').toEqual([...handed.map((draft) => draft.key), 'op-n-free']));
            return mounted;
        }

        it('picked alone, → TAX: the window names it, with no «Delete»; Unlink sends it in state unlink', async () => {
            const {onPushDraft} = await buyWithPickedBulkRow();
            await chooseType('TAX');
            const dialog = await windowShows({case: 'parent', rowRefs: ['op-n-free'], canDelete: false});
            // 66 DLG-4, shape «M6 picked»: Unlink only, and the line says why.
            expect(afterOf(dialog).map(([action]) => action)).toEqual(['unlink']);
            expect(whyOf(dialog)).toBe(catalogue('why.chargePicked', {}));
            await answerWindow('unlink');

            const payload = await applied(onPushDraft);
            expect(payload).toMatchObject({type: 'TAX'});
            expect(statesOf(payload)).toEqual([['op-n-free', 'unlink']]);
        });

        it('picked beside a charge of this BUY handed by the Bulk: both named, still no «Delete»', async () => {
            await buyWithPickedBulkRow([opDraft('n-fee')]);
            await chooseType('TAX');
            await windowShows({case: 'parent', rowRefs: ['op-n-fee', 'op-n-free'], canDelete: false});
        });

        it('guard: a charge of this BUY handed by the Bulk (not picked) still gets «Delete»', async () => {
            await buyWith([opDraft('n-fee')]);
            await chooseType('TAX');
            await windowShows({case: 'parent', rowRefs: ['op-n-fee'], canDelete: true});
        });
    });

    describe('M7: a new BUY with at least one saved charge linked', () => {
        it('→ TAX: the window names both, Cancel and Unlink only; Unlink sends both in state unlink', async () => {
            const {onPushDraft} = await buyWith([savedDraft(21), opDraft('n-fee')]);
            await chooseType('TAX');
            await windowShows({case: 'parent', txIds: [21], rowRefs: ['op-n-fee'], canDelete: false});
            await answerWindow('unlink');

            const payload = await applied(onPushDraft);
            expect(payload).toMatchObject({type: 'TAX'});
            expect(statesOf(payload)).toEqual([
                ['saved-21', 'unlink'],
                ['op-n-fee', 'unlink'],
            ]);
        });

        // Today the TL-12 window opens here (a saved charge linked here, and the asset goes): the wrong reason.
        it('→ FX_CONVERSION, which also drops the asset: ONE window, the role’s, never tx-form-unlink-saved', async () => {
            await buyWith([savedDraft(21)]);
            await chooseType('FX_CONVERSION');
            await windowShows({case: 'parent', txIds: [21], canDelete: false});
        });

        it('a saved charge already unlinked or deleted in the section counts as absent: M6 again, «Delete» offered', async () => {
            await buyWith([{...savedDraft(21), state: 'unlink'}, {...savedDraft(22), linkNew: false, state: 'delete'}, opDraft('n-fee')]);
            await chooseType('TAX');
            await windowShows({case: 'parent', rowRefs: ['op-n-fee'], canDelete: true});
        });

        it('guard: BUY → DEPOSIT with a saved charge linked here and the asset dropped: TL-12’s window, not this one', async () => {
            await buyWith([savedDraft(21)]);
            await chooseType('DEPOSIT');
            await waitFor(() => expect(unlinkSavedWindow(), 'TL-12 still asks for its own reason').not.toBeNull());
            noRoleWindow();
        });
    });

    // -----------------------------------------------------------------------------------------------------------
    //  The texts
    // -----------------------------------------------------------------------------------------------------------

    describe('the texts, in the four languages', () => {
        const KEYS: Array<[string, Record<string, unknown>]> = [
            ['title', {}],
            ['chargeMessage', {type: 'Deposit', row: 'row 2'}],
            ['parentMessage', {type: 'Tax', named: 'no', ref: ''}],
            ['noAssetMessage', {type: 'Deposit', row: 'row 2'}],
            ['deleteOne', {type: 'BUY'}],
            ['deleteOneRow', {type: 'BUY', ref: 'row 1'}],
            ['deleteMany', {n: 2}],
        ];

        it('every key of transactions.form.roleBreak, and charges.unlink, is in en, it, fr and es; it, fr and es are not English', async () => {
            const english = new Map<string, string>();
            try {
                for (const lang of ['en', 'it', 'fr', 'es']) {
                    locale.set(lang);
                    await waitLocale(lang);
                    for (const [key, values] of KEYS) {
                        const text = catalogue(key, values);
                        if (lang === 'en') english.set(key, text);
                        else if (key.startsWith('delete')) expect.soft(text, `${lang}: ${key} is not the English text`).not.toBe(english.get(key));
                    }
                    // The window's «Unlink» is the word of the linked rows' own button: one key for both.
                    const unlink = get(_)('transactions.form.charges.unlink');
                    expect(unlink, 'premise: the catalogue has transactions.form.charges.unlink').not.toBe('transactions.form.charges.unlink');
                    if (lang === 'en') english.set('unlink', unlink);
                    else expect.soft(unlink, `${lang}: charges.unlink is not the English text`).not.toBe(english.get('unlink'));
                }
            } finally {
                locale.set('en');
                await waitLocale('en');
            }
        });

        it('«Delete» is a select on the type: BUY and an unknown type read differently (the «other» branch)', () => {
            expect(catalogue('deleteOne', {type: 'BUY'})).not.toBe(catalogue('deleteOne', {type: 'ADJUSTMENT'}));
            expect(catalogue('deleteOne', {type: 'FEE'})).not.toBe(catalogue('deleteOne', {type: 'BUY'}));
        });

        it('TL-12’s window proceeds with the same word: its confirm button reads as charges.unlink', async () => {
            await buyWith([savedDraft(21)]);
            await chooseType('DEPOSIT');
            await waitFor(() => expect(unlinkSavedWindow()).not.toBeNull());
            const dialog = unlinkSavedWindow()!.closest<HTMLElement>('[role="dialog"]')!;
            expect(within(dialog).getByTestId('confirm-modal-confirm')).toHaveAccessibleName(get(_)('transactions.form.charges.unlink'));
        });
    });

    // -----------------------------------------------------------------------------------------------------------
    //  66 TL-16 point 3 — a NEW charge under a NEW DEPOSIT of the Bulk given an asset: the parent cannot take one, so it
    //  cannot follow. RED FIRST (verified here: today nothing asks, the asset is taken; that the Bulk then flags the charge is the brief's claim, not exercised).
    //
    //  Planned: the TL-15 window (`tx-form-role-break`) opens, its header publishing the reason as data
    //  (`data-reason="no-asset"`; `data-case` is not pinned here), naming the DEPOSIT by its key (`data-row-key`), with the
    //  same choices: Cancel (the asset as before, nothing sent) · Unlink (`_parent_unlink`, the asset applies) · «Delete»
    //  (`tx-form-role-break-delete`) only when this FEE is the deposit's only charge (`otherCharges === 0`;
    //  `_parent_unlink` + `_parent_delete`, the asset applies).
    //
    //  Not expressible here: «clearing the asset (null) under a DEPOSIT asks nothing» — the asset field offers no empty
    //  choice (`TxFormAssetField` calls `onchange(number)`), so a FEE's asset reaches null only through a change of type.
    // -----------------------------------------------------------------------------------------------------------

    describe('66 TL-16 point 3: a new FEE under a new DEPOSIT of the Bulk, given an asset — the role-break window, reason no-asset', () => {
        const ASSET_NINE = {id: 9, display_name: 'Invented asset nine', currency: 'USD'};
        const DEP_KEY = 'op-tl16-dep';

        beforeEach(() => {
            mergeAssets([ASSET_NINE].map((asset) => ({...asset, quote_base_quantity: 1, active: true})) as never);
        });

        /** The new DEPOSIT of the Bulk a charge is handed under, with how many OTHER charges of it stay linked. */
        const handedDeposit = (otherCharges: number) => ({key: DEP_KEY, ref: 'row 2', row: txRow({id: -1, type: 'DEPOSIT', asset_id: null, quantity: '0', cash: {code: 'EUR', amount: '500'}, description: 'the new deposit'}), otherCharges});

        /** A new FEE with no asset under the new DEPOSIT of the Bulk. */
        async function feeUnderNewDeposit(otherCharges: number) {
            const mounted = bulkNewRow(newFee({asset_id: null, _newParent: handedDeposit(otherCharges)}));
            await formSettled();
            await waitFor(() => expect(parentBox()).toHaveAttribute('data-state', 'ready'));
            return mounted;
        }

        const chooseAsset = (id: number) => choose(assetTrigger, id);

        /** What is on screen instead of the window. */
        const assetToday = () => `today: nothing asks — the asset select shows «${assetTrigger().textContent?.trim()}», ${screen.queryAllByRole('dialog').length} dialog(s) on screen`;

        /** The window is up, alone, for the reason «no asset», naming the DEPOSIT by its key, with or without «Delete». */
        async function noAssetWindow(canDelete: boolean): Promise<HTMLElement> {
            await waitFor(() => expect(roleWindow(), `66 TL-16: no role-break window for an asset under a DEPOSIT — ${assetToday()}`).not.toBeNull());
            expect(unlinkSavedWindow(), 'one window only: never also TL-12’s').toBeNull();
            const header = roleWindow()!;
            expect(header, 'the reason, published as data').toHaveAttribute('data-reason', 'no-asset');
            const dialog = header.closest<HTMLElement>('[role="dialog"]')!;
            const items = affectedRows(dialog);
            expect(
                items.map((item) => item.getAttribute('data-row-key')),
                'the DEPOSIT, named by its key',
            ).toEqual([DEP_KEY]);
            expect((items[0].textContent ?? '').trim(), 'an item says which row it is').not.toBe('');
            expect(within(dialog).getByTestId('confirm-modal-cancel')).toBeVisible();
            expect(within(dialog).getByTestId('confirm-modal-confirm')).toBeVisible();
            const del = within(dialog).queryByTestId('tx-form-role-break-delete');
            if (canDelete) expect(del, '«Delete the deposit» is offered').not.toBeNull();
            else expect(del, 'no «Delete»: the deposit keeps another charge').toBeNull();
            expect(dialog.textContent, 'no text is missing').not.toMatch(/\b(?:transactions|common)(?:\.[A-Za-z]+)+/);
            return dialog;
        }

        it('its only charge: the window opens for the reason no-asset, names the DEPOSIT, three buttons', async () => {
            await feeUnderNewDeposit(0);
            await chooseAsset(ASSET.id);
            await noAssetWindow(true);
        });

        it('Cancel: the FEE keeps no asset and its link; nothing about the parent is sent', async () => {
            const {onPushDraft} = await feeUnderNewDeposit(0);
            await chooseAsset(ASSET.id);
            await noAssetWindow(true);
            await answerWindow('cancel');

            await waitFor(() => expect(assetTrigger(), 'the refused asset is not left on screen').not.toHaveTextContent(ASSET.display_name));
            expect(parentBox()).toHaveAttribute('data-state', 'ready');
            const payload = await applied(onPushDraft);
            expect(payload).toMatchObject({type: 'FEE'});
            expect(payload.asset_id ?? null, 'no asset').toBeNull();
            expect(payload).not.toHaveProperty('_parent_unlink');
            expect(payload).not.toHaveProperty('_parent_delete');
        });

        it('Unlink: the asset applies and _parent_unlink goes; the DEPOSIT stays', async () => {
            const {onPushDraft} = await feeUnderNewDeposit(0);
            await chooseAsset(ASSET.id);
            await noAssetWindow(true);
            await answerWindow('unlink');

            await showsAsset(ASSET.display_name);
            const payload = await applied(onPushDraft);
            expect(payload).toMatchObject({type: 'FEE', asset_id: ASSET.id, _parent_unlink: true});
            expect(payload).not.toHaveProperty('_parent_delete');
        });

        it('Delete the deposit: the asset applies, _parent_unlink and _parent_delete', async () => {
            const {onPushDraft} = await feeUnderNewDeposit(0);
            await chooseAsset(ASSET.id);
            await noAssetWindow(true);
            await answerWindow('delete');

            await showsAsset(ASSET.display_name);
            expect(await applied(onPushDraft)).toMatchObject({type: 'FEE', asset_id: ASSET.id, _parent_unlink: true, _parent_delete: true});
        });

        it('two charges under the DEPOSIT (otherCharges 1): the window, Cancel and Unlink only', async () => {
            const {onPushDraft} = await feeUnderNewDeposit(1);
            await chooseAsset(ASSET.id);
            await noAssetWindow(false);
            await answerWindow('unlink');

            const payload = await applied(onPushDraft);
            expect(payload).toMatchObject({asset_id: ASSET.id, _parent_unlink: true});
            expect(payload).not.toHaveProperty('_parent_delete');
        });

        // --- guards: green today, and they stay so ---

        it('guard: a FEE under a new BUY (it takes an asset) changing asset asks nothing — it follows (TL-3b)', async () => {
            const {onPushDraft} = await feeUnderNewBuy(0);
            await chooseAsset(ASSET_NINE.id);
            await showsAsset(ASSET_NINE.display_name);
            noRoleWindow();
            expect(unlinkSavedWindow()).toBeNull();
            const payload = await applied(onPushDraft);
            expect(payload).toMatchObject({asset_id: ASSET_NINE.id});
            expect(payload).not.toHaveProperty('_parent_unlink');
        });

        it('guard: the role-break window of a change of TYPE does not publish the reason no-asset', async () => {
            await feeUnderNewBuy(0);
            await chooseType('DEPOSIT');
            await windowShows({case: 'charge', rowRefs: ['op-tl15-buy'], canDelete: true});
            expect(roleWindow()).not.toHaveAttribute('data-reason', 'no-asset');
        });
    });

    // -----------------------------------------------------------------------------------------------------------
    //  66 FIX-1 (b): «Delete…» is a PREVIEW in the Bulk. The Form tells the Bulk, through `onDeletePreview(tempIds)`,
    //  which of the Bulk's NEW rows its «Apply» would remove for the link choices made here, every time that list
    //  changes; the Bulk draws them as its other deletions while the Form is open, and nothing changes before «Apply».
    //  The list holds `tempId`s (the part after `op-` of a key), never a `new-` key typed in this Form (no Bulk row).
    //  An initial call with `[]` is allowed: every assertion reads the LAST call, or the absence of a non-empty one.
    // -----------------------------------------------------------------------------------------------------------

    describe('66 FIX-1: onDeletePreview — the Bulk rows «Apply» would remove, told before «Apply»', () => {
        /** The list of the last call; `[]` when never called (nothing to preview). */
        const lastPreview = (fn: ReturnType<typeof vi.fn>): string[] => (fn.mock.lastCall?.[0] as string[] | undefined) ?? [];
        /** Every non-empty list it was ever called with. */
        const nonEmptyPreviews = (fn: ReturnType<typeof vi.fn>) => fn.mock.calls.map((call) => call[0] as string[]).filter((list) => Array.isArray(list) && list.length > 0);
        const sorted = (list: string[]) => [...list].sort();
        const previews = (fn: ReturnType<typeof vi.fn>, expected: string[]) => waitFor(() => expect(sorted(lastPreview(fn)), `66 FIX-1: the last onDeletePreview list (calls: ${JSON.stringify(fn.mock.calls.map((call) => call[0]))})`).toEqual(sorted(expected)));

        it('charge «Delete…»: the new BUY of the Bulk is listed by its tempId, with the Form still open and nothing pushed', async () => {
            const onDeletePreview = vi.fn();
            const {onPushDraft, onClose} = await feeUnderNewBuy(0, {onDeletePreview});
            await chooseType('DEPOSIT');
            await windowShows({case: 'charge', rowRefs: ['op-tl15-buy'], canDelete: true});
            await answerWindow('delete');

            await previews(onDeletePreview, ['tl15-buy']);
            expect(screen.getByTestId('tx-form-save'), 'the Form is still open').toBeInTheDocument();
            expect(onPushDraft, 'a preview: nothing reached the Bulk').not.toHaveBeenCalled();
            expect(onClose).not.toHaveBeenCalled();
        });

        it('charge «Cancel» lists nothing; a second change answered «Delete…» lists the BUY', async () => {
            const onDeletePreview = vi.fn();
            await feeUnderNewBuy(0, {onDeletePreview});
            await chooseType('DEPOSIT');
            await windowShows({case: 'charge', rowRefs: ['op-tl15-buy'], canDelete: true});
            await answerWindow('cancel');
            await showsType('FEE');
            expect(nonEmptyPreviews(onDeletePreview), 'after Cancel nothing is going').toEqual([]);

            await chooseType('DEPOSIT');
            await windowShows({case: 'charge', rowRefs: ['op-tl15-buy'], canDelete: true});
            await answerWindow('delete');
            await previews(onDeletePreview, ['tl15-buy']);
        });

        it('guard: charge «Unlink» lists nothing (the BUY stays in the Bulk)', async () => {
            const onDeletePreview = vi.fn();
            await feeUnderNewBuy(0, {onDeletePreview});
            await chooseType('DEPOSIT');
            await windowShows({case: 'charge', rowRefs: ['op-tl15-buy'], canDelete: true});
            await answerWindow('unlink');
            await showsType('DEPOSIT');
            expect(nonEmptyPreviews(onDeletePreview), 'Unlink removes no row of the Bulk').toEqual([]);
            expect(lastPreview(onDeletePreview)).toEqual([]);
        });

        it('parent «Delete…»: the handed op- charges are listed by tempId; a charge typed in this Form (new-) is not', async () => {
            const onDeletePreview = vi.fn();
            const {onPushDraft} = await buyWith([opDraft('n-fee'), opDraft('n-tax', 'TAX')], {onDeletePreview});
            const typedHere = await addFeeHere('3');
            await chooseType('TAX');
            await windowShows({case: 'parent', rowRefs: ['op-n-fee', 'op-n-tax', typedHere], canDelete: true});
            await answerWindow('delete');

            await previews(onDeletePreview, ['n-fee', 'n-tax']);
            expect(lastPreview(onDeletePreview), 'a new- key is no row of the Bulk').not.toContain(typedHere);
            expect(lastPreview(onDeletePreview), 'a key with its op- prefix is not a tempId').not.toContain('op-n-fee');
            expect(onPushDraft, 'a preview: nothing reached the Bulk').not.toHaveBeenCalled();
        });

        it('parent «Cancel» lists nothing; a second change answered «Delete…» lists the charge', async () => {
            const onDeletePreview = vi.fn();
            await buyWith([opDraft('n-fee')], {onDeletePreview});
            await chooseType('TAX');
            await windowShows({case: 'parent', rowRefs: ['op-n-fee'], canDelete: true});
            await answerWindow('cancel');
            await showsType('BUY');
            expect(nonEmptyPreviews(onDeletePreview), 'after Cancel nothing is going').toEqual([]);

            await chooseType('TAX');
            await windowShows({case: 'parent', rowRefs: ['op-n-fee'], canDelete: true});
            await answerWindow('delete');
            await previews(onDeletePreview, ['n-fee']);
        });

        it('guard: parent «Unlink» lists nothing (the charges become rows of their own)', async () => {
            const onDeletePreview = vi.fn();
            await buyWith([opDraft('n-fee')], {onDeletePreview});
            await chooseType('TAX');
            await windowShows({case: 'parent', rowRefs: ['op-n-fee'], canDelete: true});
            await answerWindow('unlink');
            await showsType('TAX');
            expect(nonEmptyPreviews(onDeletePreview), 'Unlink removes no row of the Bulk').toEqual([]);
            expect(lastPreview(onDeletePreview)).toEqual([]);
        });

        it('guard: parent «Delete…» with only charges typed here (new-) lists nothing', async () => {
            const onDeletePreview = vi.fn();
            await buyWith([], {onDeletePreview});
            const typedHere = await addFeeHere('3');
            await chooseType('TAX');
            await windowShows({case: 'parent', rowRefs: [typedHere], canDelete: true});
            await answerWindow('delete');
            await showsType('TAX');
            expect(nonEmptyPreviews(onDeletePreview), 'no row of the Bulk is going').toEqual([]);
        });

        it('a new opening (openKey) starts again from []: charge «Delete…» then reopened', async () => {
            const onDeletePreview = vi.fn();
            const row = newFee({_newParent: handedParent(0)});
            const mounted = bulkNewRow(row, {onDeletePreview, openKey: 0});
            await formSettled();
            await waitFor(() => expect(parentBox()).toHaveAttribute('data-state', 'ready'));
            await chooseType('DEPOSIT');
            await windowShows({case: 'charge', rowRefs: ['op-tl15-buy'], canDelete: true});
            await answerWindow('delete');
            await previews(onDeletePreview, ['tl15-buy']);

            await mounted.rerender({open: true, openKey: 1, items: [newFee({_newParent: handedParent(0)})]} as never);
            await showsType('FEE');
            await previews(onDeletePreview, []);
        });

        it('a new opening (openKey) starts again from []: parent «Delete…» then reopened', async () => {
            const onDeletePreview = vi.fn();
            const mounted = await buyWith([opDraft('n-fee')], {onDeletePreview, openKey: 0});
            await chooseType('TAX');
            await windowShows({case: 'parent', rowRefs: ['op-n-fee'], canDelete: true});
            await answerWindow('delete');
            await previews(onDeletePreview, ['n-fee']);

            await mounted.rerender({open: true, openKey: 1, items: [{...txRow(), _charges: [opDraft('n-fee')]}]} as never);
            await showsType('BUY');
            await previews(onDeletePreview, []);
        });
    });

    // -----------------------------------------------------------------------------------------------------------
    //  66 DLG-4 — what the window draws, shape by shape (the plan's table): «The change» (`tx-link-change`), the
    //  sentence, «The group» (this row `current` with its type of before, the other end `affected`, «already saved» on
    //  every row with an id), «After» one line per button (`tx-link-after-<action>`: the button's name, then what it
    //  does), and why «Delete…» is missing (`tx-link-why`). Texts are read from the catalogue by key.
    // -----------------------------------------------------------------------------------------------------------

    describe('66 DLG-4: the window’s shapes', () => {
        const UNLINK = () => get(_)('transactions.form.charges.unlink');
        const BUY_ROW1 = () => links('rowName', {type: 'BUY', form: 'new', ref: 'row 1'});
        const SAVED_BUY10 = () => links('rowName', {type: 'BUY', form: 'saved', ref: '#10'});
        const SELF = () => links('selfName', {named: 'no', ref: ''});
        const dialogOf = () => roleWindow()!.closest<HTMLElement>('[role="dialog"]')!;
        const sister = (over: Row = {}) => ({key: 'op-tl15-tax', ref: 'row 3', id: null, row: txRow({id: 0, type: 'TAX', quantity: '0', cash: {code: 'EUR', amount: '-1.5'}, parent_transaction_id: null, ...over})});

        /** The saved BUY #10 read by id; its other charges (`parent_ids`) as `group` answers. */
        function savedBuyWithGroup(group: () => Promise<Row[]>) {
            queryApi().mockImplementation((async (arg: {queries: {ids?: number[]; parent_ids?: number[]}}) => {
                if (arg.queries.parent_ids) return group();
                if (arg.queries.ids) return [savedBuy(10)];
                return [];
            }) as never);
        }

        it('C3a, its only charge: the change FEE → DEPOSIT, the BUY and this row, two «After» lines, no why', async () => {
            await feeUnderNewBuy(0);
            await chooseType('DEPOSIT');
            const dialog = await windowShows({case: 'charge', rowRefs: ['op-tl15-buy'], canDelete: true});
            const change = within(dialog).getByTestId('tx-link-change');
            expect(change).toHaveAttribute('data-kind', 'type');
            expect(change).toHaveAttribute('data-from', 'FEE');
            expect(change).toHaveAttribute('data-to', 'DEPOSIT');
            expect(within(dialog).queryByTestId('tx-link-change-ref'), 'a row with no name has no badge').toBeNull();
            expect(within(dialog).getByTestId('confirm-modal-message')).toHaveTextContent(catalogue('chargeMessage', {type: get(_)('transactions.types.DEPOSIT'), row: SELF()}));
            expect(groupOf(dialog)).toEqual(['parent op-tl15-buy affected', 'charge self current']);
            const self = within(dialog).getAllByTestId('tx-group-row')[1];
            expect(within(self).getByTestId('tx-group-type-icon'), 'this row with its type of before').toHaveAttribute('src', getTransactionTypeIconUrl('FEE'));
            expect(self.querySelector('[data-badge="ref"]')).toHaveTextContent(get(_)('transactions.bulk.stateNew'));
            expect(afterOf(dialog)).toEqual([
                ['unlink', `${UNLINK()}: ${catalogue('after.chargeUnlink', {parent: BUY_ROW1(), ptype: 'BUY'})}`],
                ['delete', `${catalogue('deleteOne', {type: 'BUY'})}: ${catalogue('after.chargeDelete', {parent: BUY_ROW1(), ptype: 'BUY'})}`],
            ]);
            expect(whyOf(dialog)).toBeNull();
            expect(within(dialog).getByTestId('confirm-modal-confirm').querySelector('svg'), '«Unlink» has its icon').not.toBeNull();
        });

        it('C3a with the row’s name (`_rowRef`): the badge beside «The change», and the sentence says «the row 2»', async () => {
            bulkNewRow(newFee({_rowRef: 'row 2', _newParent: handedParent(0)}));
            await formSettled();
            await waitFor(() => expect(parentBox()).toHaveAttribute('data-state', 'ready'));
            await chooseType('DEPOSIT');
            const dialog = await windowShows({case: 'charge', rowRefs: ['op-tl15-buy'], canDelete: true});
            expect(within(dialog).getByTestId('tx-link-change-ref')).toHaveTextContent('row 2');
            expect(within(dialog).getByTestId('confirm-modal-message')).toHaveTextContent(catalogue('chargeMessage', {type: get(_)('transactions.types.DEPOSIT'), row: links('selfName', {named: 'yes', ref: 'row 2'})}));
        });

        it('C3b, the BUY has another charge: the sister under this row, Unlink only, and why', async () => {
            bulkNewRow(newFee({_newParent: {...handedParent(1), charges: [sister()]}}));
            await formSettled();
            await waitFor(() => expect(parentBox()).toHaveAttribute('data-state', 'ready'));
            await chooseType('DEPOSIT');
            const dialog = await windowShows({case: 'charge', rowRefs: ['op-tl15-buy'], canDelete: false});
            expect(groupOf(dialog)).toEqual(['parent op-tl15-buy affected', 'charge self current', 'charge op-tl15-tax']);
            expect(afterOf(dialog)).toEqual([['unlink', `${UNLINK()}: ${catalogue('after.chargeUnlinkSisters', {parent: BUY_ROW1(), ptype: 'BUY', row: SELF(), n: 1})}`]]);
            expect(whyOf(dialog)).toBe(capFirst(catalogue('why.parentHasCharges', {parent: BUY_ROW1(), ptype: 'BUY'})));
        });

        it('C4, a saved BUY with no other charge: «already saved», «stays as it is», why: already saved', async () => {
            savedBuyWithGroup(async () => []);
            bulkNewRow(newFee({parent_transaction_id: 10}));
            await formSettled();
            await waitFor(() => expect(parentBox()).toHaveAttribute('data-group-state', 'ready'));
            await chooseType('DEPOSIT');
            const dialog = await windowShows({case: 'charge', txIds: [10], canDelete: false});
            expect(groupOf(dialog)).toEqual(['parent #10 saved affected', 'charge self current']);
            expect(afterOf(dialog)).toEqual([['unlink', `${UNLINK()}: ${catalogue('after.chargeUnlinkSaved', {parent: SAVED_BUY10(), ptype: 'BUY'})}`]]);
            expect(whyOf(dialog)).toBe(capFirst(catalogue('why.parentSaved', {parent: SAVED_BUY10(), ptype: 'BUY'})));
            expect(within(dialog).queryByTestId('tx-link-load-failed')).toBeNull();
        });

        it('C4, the saved BUY has another charge (read from the server): the sister, saved, and «keeps the other charge»', async () => {
            savedBuyWithGroup(async () => [txRow({id: 11, type: 'TAX', quantity: '0', cash: {code: 'EUR', amount: '-1'}, parent_transaction_id: 10})]);
            bulkNewRow(newFee({parent_transaction_id: 10}));
            await formSettled();
            await waitFor(() => expect(parentBox()).toHaveAttribute('data-group-count', '1'));
            await chooseType('DEPOSIT');
            const dialog = await windowShows({case: 'charge', txIds: [10], canDelete: false});
            expect(groupOf(dialog)).toEqual(['parent #10 saved affected', 'charge self current', 'charge #11 saved']);
            expect(afterOf(dialog)).toEqual([['unlink', `${UNLINK()}: ${catalogue('after.chargeUnlinkSisters', {parent: SAVED_BUY10(), ptype: 'BUY', row: SELF(), n: 1})}`]]);
            expect(whyOf(dialog)).toBe(capFirst(catalogue('why.parentSaved', {parent: SAVED_BUY10(), ptype: 'BUY'})));
        });

        it('C4, the read of the other charges failed: the window says so, and draws what it knows', async () => {
            savedBuyWithGroup(async () => {
                throw new Error('invented failure');
            });
            bulkNewRow(newFee({parent_transaction_id: 10}));
            await formSettled();
            await waitFor(() => expect(parentBox()).toHaveAttribute('data-group-state', 'error'));
            await chooseType('DEPOSIT');
            const dialog = await windowShows({case: 'charge', txIds: [10], canDelete: false});
            expect(within(dialog).getByTestId('tx-link-load-failed')).toHaveTextContent(links('loadFailed'));
            expect(groupOf(dialog)).toEqual(['parent #10 saved affected', 'charge self current']);
            expect(afterOf(dialog)).toEqual([['unlink', `${UNLINK()}: ${catalogue('after.chargeUnlinkSaved', {parent: SAVED_BUY10(), ptype: 'BUY'})}`]]);
        });

        it('C4 inside the Bulk: the server’s group joined with the Bulk’s say — #11 «del» there goes, #12 stays, a new TAX comes', async () => {
            savedBuyWithGroup(async () => [11, 12].map((id) => txRow({id, type: id === 11 ? 'FEE' : 'TAX', quantity: '0', cash: {code: 'EUR', amount: '-1'}, parent_transaction_id: 10})));
            const bulkSavedGroup = vi.fn(() => ({parent: null, charges: [{...sister(), key: 'op-b-tax', ref: 'row 5'}], held: [11]}));
            bulkNewRow(newFee({parent_transaction_id: 10}), {bulkSavedGroup});
            await formSettled();
            await waitFor(() => expect(parentBox()).toHaveAttribute('data-group-count', '2'));
            await chooseType('DEPOSIT');
            const dialog = await windowShows({case: 'charge', txIds: [10], canDelete: false});
            expect(bulkSavedGroup).toHaveBeenCalledWith(10);
            expect(groupOf(dialog)).toEqual(['parent #10 saved affected', 'charge self current', 'charge #12 saved', 'charge op-b-tax']);
            expect(afterOf(dialog)).toEqual([['unlink', `${UNLINK()}: ${catalogue('after.chargeUnlinkSisters', {parent: SAVED_BUY10(), ptype: 'BUY', row: SELF(), n: 2})}`]]);
        });

        it('C4, the saved parent was never read: a row with no type, named «the transaction #10», still «already saved»', async () => {
            queryApi().mockImplementation((async (arg: {queries: {ids?: number[]; parent_ids?: number[]}}) => {
                if (arg.queries.ids) throw new Error('invented failure');
                return [];
            }) as never);
            bulkNewRow(newFee({parent_transaction_id: 10}));
            await formSettled();
            await waitFor(() => expect(parentBox()).toHaveAttribute('data-state', 'error'));
            await chooseType('DEPOSIT');
            const dialog = await windowShows({case: 'charge', txIds: [10], canDelete: false});
            const parentRow = within(dialog).getAllByTestId('tx-group-row')[0];
            expect(within(parentRow).queryByTestId('tx-group-type-icon'), 'no logo for an unknown type').toBeNull();
            const parent = links('rowName', {type: 'other', form: 'saved', ref: '#10'});
            expect(whyOf(dialog)).toBe(capFirst(catalogue('why.parentSaved', {parent, ptype: 'other'})));
        });

        it('C4 picked: the picked BUY #10 is the other end, saved; why: already saved', async () => {
            await feeWithPickedBuy();
            await chooseType('DEPOSIT');
            const dialog = await windowShows({case: 'charge', txIds: [10], canDelete: false});
            expect(groupOf(dialog)).toEqual(['parent #10 saved affected', 'charge self current']);
            expect(whyOf(dialog)).toBe(capFirst(catalogue('why.parentSaved', {parent: SAVED_BUY10(), ptype: 'BUY'})));
        });

        it('M6, every charge new: this row first, its charges the other end, signed as the ledger; two «After» lines', async () => {
            await buyWith([opDraft('n-fee')]);
            const typedHere = await addFeeHere('3');
            await chooseType('TAX');
            const dialog = await windowShows({case: 'parent', rowRefs: ['op-n-fee', typedHere], canDelete: true});
            expect(groupOf(dialog)).toEqual(['parent self current', 'charge op-n-fee affected', `charge ${typedHere} affected`]);
            const [self, bulkFee] = within(dialog).getAllByTestId('tx-group-row');
            expect(within(self).getByTestId('tx-group-type-icon'), 'this row with its type of before').toHaveAttribute('src', getTransactionTypeIconUrl('BUY'));
            expect(within(bulkFee).getByTestId('tx-group-amount'), 'a draft’s magnitude, signed by its type').toHaveTextContent(formatCurrencyAmountPlain(-2, 'EUR', {showSign: true, sensitivity: 'personal'}));
            expect(within(dialog).getByTestId('confirm-modal-message')).toHaveTextContent(catalogue('parentMessage', {type: get(_)('transactions.types.TAX'), named: 'no', ref: ''}));
            expect(afterOf(dialog)).toEqual([
                ['unlink', `${UNLINK()}: ${catalogue('after.parentUnlink', {n: 2})}`],
                ['delete', `${catalogue('deleteMany', {n: 2})}: ${catalogue('after.parentDelete', {n: 2})}`],
            ]);
            expect(whyOf(dialog)).toBeNull();
        });

        it('M7, a saved charge among them: «already saved» on it, Unlink only, why: one charge already saved', async () => {
            await buyWith([savedDraft(21), opDraft('n-fee')]);
            await chooseType('TAX');
            const dialog = await windowShows({case: 'parent', txIds: [21], rowRefs: ['op-n-fee'], canDelete: false});
            expect(groupOf(dialog)).toEqual(['parent self current', 'charge #21 saved affected', 'charge op-n-fee affected']);
            expect(afterOf(dialog)).toEqual([['unlink', `${UNLINK()}: ${catalogue('after.parentUnlink', {n: 2})}`]]);
            expect(whyOf(dialog)).toBe(catalogue('why.chargeSaved', {n: 1}));
        });

        it('Asset, its only charge: the change is the asset (none → the new one), the DEPOSIT and this row, two «After» lines', async () => {
            const deposit = {key: 'op-tl16-dep', ref: 'row 2', row: txRow({id: -1, type: 'DEPOSIT', asset_id: null, quantity: '0', cash: {code: 'EUR', amount: '500'}}), otherCharges: 0, charges: []};
            bulkNewRow(newFee({asset_id: null, _newParent: deposit}));
            await formSettled();
            await waitFor(() => expect(parentBox()).toHaveAttribute('data-state', 'ready'));
            await choose(assetTrigger, ASSET.id);
            await waitFor(() => expect(roleWindow()).not.toBeNull());
            const dialog = dialogOf();
            const change = within(dialog).getByTestId('tx-link-change');
            expect(change).toHaveAttribute('data-kind', 'field');
            expect(change).toHaveAttribute('data-field', 'asset_id');
            expect(change.hasAttribute('data-from'), 'no asset before').toBe(false);
            expect(change).toHaveAttribute('data-to', ASSET.display_name);
            const depositName = links('rowName', {type: 'DEPOSIT', form: 'new', ref: 'row 2'});
            expect(within(dialog).getByTestId('confirm-modal-message')).toHaveTextContent(catalogue('noAssetMessage', {type: get(_)('transactions.types.DEPOSIT'), row: SELF()}));
            expect(groupOf(dialog)).toEqual(['parent op-tl16-dep affected', 'charge self current']);
            expect(afterOf(dialog)).toEqual([
                ['unlink', `${UNLINK()}: ${catalogue('after.chargeUnlink', {parent: depositName, ptype: 'DEPOSIT'})}`],
                ['delete', `${catalogue('deleteOne', {type: 'DEPOSIT'})}: ${catalogue('after.chargeDelete', {parent: depositName, ptype: 'DEPOSIT'})}`],
            ]);
        });

        it('Asset, the DEPOSIT has another charge: the sister, Unlink only, why: other charges', async () => {
            const deposit = {key: 'op-tl16-dep', ref: 'row 2', row: txRow({id: -1, type: 'DEPOSIT', asset_id: null, quantity: '0', cash: {code: 'EUR', amount: '500'}}), otherCharges: 1, charges: [sister({asset_id: null})]};
            bulkNewRow(newFee({asset_id: null, _newParent: deposit}));
            await formSettled();
            await waitFor(() => expect(parentBox()).toHaveAttribute('data-state', 'ready'));
            await choose(assetTrigger, ASSET.id);
            await waitFor(() => expect(roleWindow()).not.toBeNull());
            const dialog = dialogOf();
            const depositName = links('rowName', {type: 'DEPOSIT', form: 'new', ref: 'row 2'});
            expect(groupOf(dialog)).toEqual(['parent op-tl16-dep affected', 'charge self current', 'charge op-tl15-tax']);
            expect(afterOf(dialog)).toEqual([['unlink', `${UNLINK()}: ${catalogue('after.chargeUnlinkSisters', {parent: depositName, ptype: 'DEPOSIT', row: SELF(), n: 1})}`]]);
            expect(whyOf(dialog)).toBe(capFirst(catalogue('why.parentHasCharges', {parent: depositName, ptype: 'DEPOSIT'})));
        });

        it('the texts: every new key formats in en, it, fr and es with no brace or key left; it, fr and es are not English', async () => {
            const roleBreakKeys: Array<[string, Record<string, unknown>]> = [
                ['chargeMessage', {type: 'Deposit', row: 'row 2'}],
                ['parentMessage', {type: 'Tax', named: 'yes', ref: 'row 1'}],
                ['parentMessage', {type: 'Tax', named: 'no', ref: ''}],
                ['noAssetMessage', {type: 'Deposit', row: 'row 2'}],
                ...['chargeUnlink', 'chargeUnlinkSaved', 'chargeUnlinkSisters', 'chargeDelete', 'parentUnlink', 'parentDelete'].flatMap((key) =>
                    ['BUY', 'SELL', 'INTEREST', 'FEE', 'DEPOSIT', 'ADJUSTMENT', 'other'].flatMap((ptype) => [1, 3].map((n) => [`after.${key}`, {parent: 'P', row: 'R', ptype, n}] as [string, Record<string, unknown>])),
                ),
                ...['parentSaved', 'parentHasCharges', 'chargeSaved', 'chargePicked'].flatMap((key) => ['BUY', 'SELL', 'INTEREST', 'FEE', 'DEPOSIT', 'other'].flatMap((ptype) => [1, 3].map((n) => [`why.${key}`, {parent: 'P', ptype, n}] as [string, Record<string, unknown>]))),
            ];
            const linkKeys: Array<[string, Record<string, unknown>]> = [
                ['change', {}],
                ['none', {}],
                ['selfName', {named: 'yes', ref: 'row 2'}],
                ['selfName', {named: 'no', ref: ''}],
                ...['BUY', 'SELL', 'DIVIDEND', 'INTEREST', 'DEPOSIT', 'WITHDRAWAL', 'FEE', 'TAX', 'TRANSFER', 'FX_CONVERSION', 'ADJUSTMENT', 'CASH_TRANSFER', 'REWARD', 'other'].flatMap((type) =>
                    ['saved', 'new', 'none'].map((form) => ['rowName', {type, form, ref: form === 'saved' ? '#1040' : 'row 1'}] as [string, Record<string, unknown>]),
                ),
            ];
            const english = new Map<string, string>();
            try {
                for (const lang of ['en', 'it', 'fr', 'es']) {
                    locale.set(lang);
                    await waitLocale(lang);
                    for (const [scope, keys] of [
                        ['form.roleBreak', roleBreakKeys],
                        ['links', linkKeys],
                    ] as const) {
                        for (const [key, values] of keys) {
                            const id = `transactions.${scope}.${key}`;
                            const text = get(_)(id, {values: values as never});
                            const label = `${lang}: ${id} ${JSON.stringify(values)}`;
                            expect.soft(text, label).not.toBe(id);
                            expect.soft(text, `${label}: a brace is left`).not.toMatch(/[{}]/);
                            expect.soft(text, `${label}: no double space`).not.toMatch(/ {2}/);
                            const sample = `${id} ${JSON.stringify(values)}`;
                            if (lang === 'en') english.set(sample, text);
                            else if (!/^(P|R|row|#)/.test(text) || key !== 'rowName') expect.soft(text, `${label} is not the English text`).not.toBe(english.get(sample));
                            // The participle agrees with the parent's name: «other» names «the transaction», feminine in
                            // it, fr and es, like SELL; DEPOSIT is masculine in all three.
                            if (lang !== 'en' && (key === 'why.parentSaved' || key === 'after.chargeDelete') && values.ptype === 'other') {
                                const as = (ptype: string) => get(_)(id, {values: {...values, ptype} as never});
                                expect.soft(text, `${label}: «other» agrees as a feminine name`).toBe(as('SELL'));
                                expect.soft(text, `${label}: and not as a masculine one`).not.toBe(as('DEPOSIT'));
                            }
                        }
                    }
                }
            } finally {
                locale.set('en');
                await waitLocale('en');
            }
        });
    });
});

/** The window is up for this case (its items not checked again), then answered. */
async function answerWindowAfter(expected: {case: 'charge' | 'parent'; canDelete: boolean}, button: 'cancel' | 'unlink' | 'delete') {
    await waitFor(() => expect(roleWindow(), `66 TL-15: the window tx-form-role-break does not open — ${today()}`).not.toBeNull());
    expect(roleWindow()).toHaveAttribute('data-case', expected.case);
    await answerWindow(button);
}
