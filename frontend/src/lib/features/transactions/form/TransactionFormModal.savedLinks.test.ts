// @vitest-environment jsdom
/**
 * TransactionFormModal — the window before a change of broker or asset undoes a link with a SAVED transaction (project 66,
 * lot TL-12). RED FIRST: `brokenSavedLinks` and the window `tx-form-unlink-saved` do not exist yet.
 *
 * Only a new row changes broker or asset (a saved one has them locked), so the form is mounted as the Bulk hosts it on a
 * new row: `mode: 'create'` with the row handed. Today a pick made in this very opening is dropped in silence, and a link
 * handed by the Bulk (`_charges` with `linkNew`, `parent_transaction_id`) is left on a transaction it can no longer hold.
 *
 *   1. new parent, new charges only            → no window, they follow (TL-3b)
 *   2. new parent, saved charges linked here   → the window names them. Confirm: they leave the section, the change is made.
 *                                                Cancel: the value, the section and the select are as before.
 *   3. new charge, saved parent (handed, or picked here) → the window names the parent. Confirm: `_parent_unlink: true`
 *                                                (handed), no `_parent_link` (picked).
 *   4. new charge, new parent (`_newParent`)   → no window
 *
 * The window is the ConfirmModal with testId `tx-form-unlink-saved` (on its header, so the dialog is the closest
 * `[role="dialog"]`). DLG-5: it draws «The group» (`tx-group-row`); the transactions that stay behind are the rows with
 * `data-affected` (by `data-tx-id`), always on screen. Its shapes, «The change» and «After» are the last describe.
 *
 * What a select shows, by a handle that is not translated: the asset's and the broker's names are this file's own data; the
 * type's trigger has only its icon (`/icons/transactions/<slug>.png`). The three selects write their own `value` when the
 * user chooses: after «Cancel» they must show the OLD value, not the one refused. Elements are read again every time, so a
 * remount is as good as a reset.
 *
 * The «New broker» and «New asset» windows are stand-ins: what the form does with a row just created is its own callback
 * (`oncreated`), and the real windows have their own tests.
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
import {mergeAssets, resetAssetStore} from '$lib/stores/reference/assetStore';
import {mergeBrokers, resetBrokerStore} from '$lib/stores/reference/brokerStore';

const {created} = vi.hoisted(() => ({
    /** The props of the two creation windows the form mounts, as it handed them. */
    created: {broker: null as Record<string, unknown> | null, asset: null as Record<string, unknown> | null},
}));
vi.mock('$lib/features/brokers/BrokerModal.svelte', () => ({
    default: (_anchor: unknown, props: Record<string, unknown>) => {
        created.broker = props;
        return {};
    },
}));
vi.mock('$lib/features/assets/AssetModal.svelte', () => ({
    default: (_anchor: unknown, props: Record<string, unknown>) => {
        created.asset = props;
        return {};
    },
}));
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
// The guide starts in create mode: a neutral stub keeps the real controller out.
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
import {handedNewParent, type HandedGroupCharge} from './txCharges';

// ---------------------------------------------------------------------------------------------------------------
//  Invented data. Broker and asset ids never meet: their options share `search-select-option-<id>`.
// ---------------------------------------------------------------------------------------------------------------

const BROKER = {id: 71, name: 'Invented broker Alfa'};
const BROKER_2 = {id: 72, name: 'Invented broker Beta'};
const BROKER_NEW = {id: 73, name: 'Invented broker Gamma'};
const ASSET = {id: 5, display_name: 'Invented asset five', currency: 'EUR'};
const ASSET_2 = {id: 9, display_name: 'Invented asset nine', currency: 'USD'};
const ASSET_NEW = {id: 12, display_name: 'Invented asset twelve', currency: 'USD'};

const baseType = {doc_slug: 'x', requires_link: false, event_compatible: false, cost_basis_mode: 'forbidden'} as const;

const TYPES_WITH_CHARGE_ROLES = schemas.TXTypesResponse.parse({
    transaction_types: [
        {...baseType, code: 'BUY', name: 'Buy', description: 'Buy', icon_slug: 'buy', asset_mode: 'required', cash_mode: 'required', quantity_mode: 'required', quantity_sign: 'positive', cash_sign: 'negative', charge_role: 'parent'},
        {...baseType, code: 'SELL', name: 'Sell', description: 'Sell', icon_slug: 'sell', asset_mode: 'required', cash_mode: 'required', quantity_mode: 'required', quantity_sign: 'negative', cash_sign: 'positive', charge_role: 'parent'},
        {...baseType, code: 'DEPOSIT', name: 'Deposit', description: 'Deposit', icon_slug: 'deposit', asset_mode: 'forbidden', cash_mode: 'required', quantity_mode: 'forbidden', quantity_sign: 'zero', cash_sign: 'positive', charge_role: 'parent'},
        {...baseType, code: 'FEE', name: 'Fee', description: 'Fee', icon_slug: 'fee', asset_mode: 'optional', cash_mode: 'required', quantity_mode: 'forbidden', quantity_sign: 'zero', cash_sign: 'negative', charge_role: 'charge'},
        {...baseType, code: 'TAX', name: 'Tax', description: 'Tax', icon_slug: 'tax', asset_mode: 'optional', cash_mode: 'required', quantity_mode: 'forbidden', quantity_sign: 'zero', cash_sign: 'negative', charge_role: 'charge'},
        {...baseType, code: 'DIVIDEND', name: 'Dividend', description: 'Dividend', icon_slug: 'dividend', asset_mode: 'required', cash_mode: 'required', quantity_mode: 'forbidden', quantity_sign: 'zero', cash_sign: 'positive', event_compatible: true, charge_role: 'parent'},
        {...baseType, code: 'INTEREST', name: 'Interest', description: 'Interest', icon_slug: 'interest', asset_mode: 'optional', cash_mode: 'required', quantity_mode: 'forbidden', quantity_sign: 'zero', cash_sign: 'positive', event_compatible: true, charge_role: 'parent'},
    ],
    event_types: [],
});

type Row = Record<string, unknown>;
type Draft = Record<string, unknown>;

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
/** A saved FEE linked to nothing, as the picker's candidates come. */
const freeFee = (id: number) => newFee({id, description: `saved fee ${id}`});
/** A saved BUY, a parent candidate. */
const savedBuy = (id: number) => txRow({id});

/** A saved charge linked here (`linkNew`), as the Bulk hands it in `_charges`. */
function savedDraft(id: number, over: Draft = {}): Draft {
    const type = (over.type as string | undefined) ?? 'FEE';
    const values = {type, cash: {amount: '4', code: 'EUR'}, description: `saved fee ${id}`};
    return {key: `saved-${id}`, id, ...values, original: {...values}, state: 'linked', linkNew: true, ...over};
}
/** A new charge of the Bulk, as it hands it in `_charges`. */
const opDraft = (tempId: string): Draft => ({key: `op-${tempId}`, id: null, type: 'FEE', cash: {amount: '2', code: 'EUR'}, description: 'new fee', original: null, state: 'linked'});

/** The candidates of the two pickers, and the parent read by id. */
function answer(opts: {withoutParent?: Row[]; parents?: Row[]; byId?: () => unknown}) {
    queryApi().mockImplementation((async (arg: {queries: {without_parent?: boolean; types?: string[]; ids?: number[]}}) => {
        if (arg.queries.without_parent) return opts.withoutParent ?? [];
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

const rowKeys = () => screen.queryAllByTestId('tx-form-charge-row').map((row) => row.getAttribute('data-charge-key'));
const parentBox = () => screen.getByTestId('tx-form-parent');

/** A new BUY opened with these charges already linked under it (a reopened form: nothing picked here). */
async function reopenedBuy(charges: Draft[], over: Row = {}) {
    const mounted = bulkNewRow({...txRow(over), _charges: charges});
    await waitFor(() => expect(rowKeys()).toEqual(charges.map((draft) => draft.key)));
    await formSettled();
    return mounted;
}

/** The form's own hydration ended: the broker is named on screen (the store is the form's source). */
async function formSettled() {
    await waitFor(() => expect(brokerTrigger()).toHaveTextContent(BROKER.name));
}

// ---------------------------------------------------------------------------------------------------------------
//  The three selects: what they show, and a choice made in them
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

/** Choose `value` in the select of `trigger`; ends on no option left on screen (option ids are shared). */
async function choose(trigger: () => HTMLElement, value: string | number) {
    expect(options(), 'no other list is open').toHaveLength(0);
    await fireEvent.click(trigger());
    await fireEvent.click(await screen.findByTestId(`search-select-option-${value}`));
    await waitFor(() => expect(options()).toHaveLength(0));
}

const showsAsset = (name: string) => waitFor(() => expect(assetTrigger(), 'the asset select').toHaveTextContent(name));
const showsBroker = (name: string) => waitFor(() => expect(brokerTrigger(), 'the broker select').toHaveTextContent(name));
/** The type's trigger is named by a translated label: its icon is the only thing that is not. */
const showsType = (type: string) => waitFor(() => expect(typeTrigger().querySelector('img')?.getAttribute('src'), 'the type select').toBe(getTransactionTypeIconUrl(type)));

/** One change of a new BUY: how the user makes it, what its select shows and what «Apply» carries, before and after. */
const CHANGES = [
    {what: 'asset', make: () => choose(assetTrigger, ASSET_2.id), shows: {old: () => showsAsset(ASSET.display_name), next: () => showsAsset(ASSET_2.display_name)}, payload: {old: {asset_id: ASSET.id}, next: {asset_id: ASSET_2.id}}},
    {what: 'broker', make: () => choose(brokerTrigger, BROKER_2.id), shows: {old: () => showsBroker(BROKER.name), next: () => showsBroker(BROKER_2.name)}, payload: {old: {broker_id: BROKER.id}, next: {broker_id: BROKER_2.id}}},
    {what: 'type (to one with no asset)', make: () => choose(typeTrigger, 'DEPOSIT'), shows: {old: () => showsType('BUY'), next: () => showsType('DEPOSIT')}, payload: {old: {type: 'BUY', asset_id: ASSET.id, quantity: '3'}, next: {type: 'DEPOSIT'}}},
] as const;
const [ASSET_CHANGE, BROKER_CHANGE, TYPE_CHANGE] = CHANGES;

// ---------------------------------------------------------------------------------------------------------------
//  The window, and the other confirmation of this form
// ---------------------------------------------------------------------------------------------------------------

const unlinkWindow = () => screen.queryByTestId('tx-form-unlink-saved');

/** The window is up and names these transactions, all on screen with no click. */
async function windowNames(ids: number[]): Promise<HTMLElement> {
    await waitFor(() => expect(unlinkWindow(), '66 TL-12: the window tx-form-unlink-saved does not open').not.toBeNull());
    const dialog = unlinkWindow()!.closest<HTMLElement>('[role="dialog"]');
    expect(dialog, 'the window is a dialog').not.toBeNull();
    const items = within(dialog!)
        .queryAllByTestId('tx-group-row')
        .filter((row) => row.getAttribute('data-affected') === 'true');
    expect(
        items.map((item) => item.getAttribute('data-tx-id')),
        'the transactions it names, with no click',
    ).toEqual(ids.map(String));
    for (const item of items) {
        expect(item).toBeVisible();
        expect((item.textContent ?? '').trim(), 'an item says which transaction it is').not.toBe('');
    }
    // The catalogue is loaded: a key on screen is a text that was never written.
    expect(dialog!.textContent, 'no text is missing').not.toMatch(/\b(?:transactions|common)(?:\.[A-Za-z]+)+/);
    return dialog!;
}

async function answerWindow(button: 'confirm' | 'cancel') {
    const dialog = unlinkWindow()!.closest<HTMLElement>('[role="dialog"]')!;
    await fireEvent.click(within(dialog).getByTestId(`confirm-modal-${button}`));
    await waitFor(() => expect(unlinkWindow()).toBeNull());
    expect(screen.queryByTestId('confirm-modal-confirm'), 'no other question follows').toBeNull();
}

/** Nothing asks anything: a window would be up by now, since the change itself is on screen. */
function noWindow() {
    expect(unlinkWindow(), 'no window').toBeNull();
    expect(screen.queryByTestId('confirm-modal-confirm'), 'no question').toBeNull();
}

async function applied(onPushDraft: ReturnType<typeof vi.fn>): Promise<Record<string, unknown>> {
    await waitFor(() => expect(screen.getByTestId('tx-form-save')).toBeEnabled());
    await fireEvent.click(screen.getByTestId('tx-form-save'));
    expect(onPushDraft).toHaveBeenCalledTimes(1);
    return onPushDraft.mock.calls[0][0] as Record<string, unknown>;
}

const draftsOf = (payload: Record<string, unknown>) => payload._charges as Draft[];

/** «Cancel» of the form closes it at once: nothing to discard. */
async function closesWithoutAsking(onClose: ReturnType<typeof vi.fn>) {
    await fireEvent.click(screen.getByTestId('tx-form-cancel'));
    await waitFor(() => expect(onClose.mock.calls.length > 0 || screen.queryByTestId('confirm-modal-confirm') !== null).toBe(true));
    expect(screen.queryByTestId('confirm-modal-confirm'), 'nothing to discard').toBeNull();
    expect(onClose).toHaveBeenCalledTimes(1);
}

// ---------------------------------------------------------------------------------------------------------------
//  The pickers
// ---------------------------------------------------------------------------------------------------------------

async function pickIn(id: number) {
    const picker = within(await screen.findByTestId('tx-picker-modal'));
    await fireEvent.click(await picker.findByTestId(`dt-row-checkbox-tx-${id}`));
    await waitFor(() => expect(picker.getByTestId(`dt-row-checkbox-tx-${id}`)).toHaveAttribute('data-state', 'checked'));
}

async function addPicked() {
    await fireEvent.click(screen.getByTestId('tx-picker-add'));
    await waitFor(() => expect(screen.queryByTestId('tx-picker-modal')).toBeNull());
}

/** A new BUY with the saved FEEs `ids` picked in this very opening. */
async function buyWithPicked(ids: number[]) {
    answer({withoutParent: ids.map(freeFee)});
    const mounted = bulkNewRow({...txRow(), _charges: []});
    await formSettled();
    await fireEvent.click(await screen.findByTestId('tx-form-charges-link-existing'));
    for (const id of ids) await pickIn(id);
    await addPicked();
    await waitFor(() => expect(rowKeys().sort()).toEqual(ids.map((id) => `saved-${id}`).sort()));
    return mounted;
}

/** A new FEE with the saved BUY #10 picked as its parent in this very opening. */
async function feeWithPickedParent() {
    answer({parents: [savedBuy(10)]});
    const mounted = bulkNewRow(newFee());
    await formSettled();
    await waitFor(() => expect(parentBox()).toHaveAttribute('data-state', 'empty'));
    await fireEvent.click(screen.getByTestId('tx-form-parent-link'));
    await pickIn(10);
    await addPicked();
    await waitFor(() => expect(parentBox()).toHaveAttribute('data-state', 'pending'));
    return mounted;
}

/** A new FEE the Bulk holds under the saved BUY #10. */
async function feeUnderSavedParent() {
    answer({byId: () => [savedBuy(10)]});
    const mounted = bulkNewRow(newFee({parent_transaction_id: 10}));
    await formSettled();
    await waitFor(() => expect(parentBox()).toHaveAttribute('data-state', 'ready'));
    return mounted;
}

describe('TransactionFormModal — the window before a saved transaction is unlinked (66 TL-12)', () => {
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
        mergeAssets([ASSET, ASSET_2].map((asset) => ({...asset, quote_base_quantity: 1, active: true})) as never);
        mergeBrokers([BROKER, BROKER_2].map((broker) => ({...broker, user_role: 'OWNER'})) as never);
        created.broker = null;
        created.asset = null;
    });

    afterEach(() => {
        cleanup();
        guideAnchors.clear();
        resetAssetStore();
        resetBrokerStore();
    });

    // ---------------------------------------------------------------------------------------------------------
    //  Cell 2, a reopened form: the saved charges come in `_charges`, nothing picked here
    // ---------------------------------------------------------------------------------------------------------

    describe('cell 2, reopened: saved charges handed under a new parent', () => {
        for (const change of CHANGES) {
            it(`${change.what}: the window names the saved charge; Confirm takes it out and makes the change`, async () => {
                const {onPushDraft, onClose} = await reopenedBuy([savedDraft(21)]);

                await change.make();
                await windowNames([21]);
                await answerWindow('confirm');

                await change.shows.next();
                await waitFor(() => expect(rowKeys(), 'the charge left the section').toEqual([]));
                expect(onClose, 'the window closes, not the form').not.toHaveBeenCalled();
                const payload = await applied(onPushDraft);
                expect(payload).toMatchObject(change.payload.next);
                expect(draftsOf(payload), 'no draft about it').toEqual([]);
            });

            it(`${change.what}: Cancel keeps the charge, the value and what the select shows`, async () => {
                const {onPushDraft} = await reopenedBuy([savedDraft(21)]);

                await change.make();
                await windowNames([21]);
                await answerWindow('cancel');

                await change.shows.old();
                expect(rowKeys()).toEqual(['saved-21']);
                const payload = await applied(onPushDraft);
                expect(payload).toMatchObject({type: 'BUY', broker_id: BROKER.id, asset_id: ASSET.id, quantity: '3', cash: {code: 'EUR', amount: '-137'}});
                expect(draftsOf(payload)).toEqual([expect.objectContaining({id: 21, linkNew: true, state: 'linked'})]);
            });

            it(`${change.what}: after Cancel, closing the form asks nothing`, async () => {
                const {onClose} = await reopenedBuy([savedDraft(21)]);

                await change.make();
                await windowNames([21]);
                await answerWindow('cancel');

                await closesWithoutAsking(onClose);
            });
        }

        it('two saved charges: both named, on screen with no click, in the section’s order; Confirm takes both out', async () => {
            const {onPushDraft} = await reopenedBuy([savedDraft(21), savedDraft(22, {type: 'TAX'})]);

            await ASSET_CHANGE.make();
            await windowNames([21, 22]);
            await answerWindow('confirm');

            await waitFor(() => expect(rowKeys()).toEqual([]));
            expect(draftsOf(await applied(onPushDraft))).toEqual([]);
        });

        it('mixed, a saved charge and a new one of the Bulk: only the saved one is named; Confirm keeps the new one linked', async () => {
            const {onPushDraft} = await reopenedBuy([savedDraft(21), opDraft('n-fee')]);

            await ASSET_CHANGE.make();
            await windowNames([21]);
            await answerWindow('confirm');

            await waitFor(() => expect(rowKeys()).toEqual(['op-n-fee']));
            const payload = await applied(onPushDraft);
            expect(payload).toMatchObject({asset_id: ASSET_2.id});
            expect(draftsOf(payload)).toEqual([expect.objectContaining({key: 'op-n-fee', id: null, state: 'linked'})]);
        });

        it('mixed, Cancel: both rows stay, in their order', async () => {
            const {onPushDraft} = await reopenedBuy([savedDraft(21), opDraft('n-fee')]);

            await ASSET_CHANGE.make();
            await windowNames([21]);
            await answerWindow('cancel');

            expect(rowKeys()).toEqual(['saved-21', 'op-n-fee']);
            expect(draftsOf(await applied(onPushDraft)).map((draft) => [draft.key, draft.state])).toEqual([
                ['saved-21', 'linked'],
                ['op-n-fee', 'linked'],
            ]);
        });

        it('refused once, the same change can be made again: the window comes back, and Confirm makes it', async () => {
            const {onPushDraft} = await reopenedBuy([savedDraft(21)]);
            await ASSET_CHANGE.make();
            await windowNames([21]);
            await answerWindow('cancel');
            await ASSET_CHANGE.shows.old();

            await ASSET_CHANGE.make();
            await windowNames([21]);
            await answerWindow('confirm');

            await ASSET_CHANGE.shows.next();
            expect(await applied(onPushDraft)).toMatchObject({asset_id: ASSET_2.id});
        });

        it('from no asset to an asset: it breaks the link too', async () => {
            const {onPushDraft} = await reopenedBuy([savedDraft(21)], {asset_id: null});

            await ASSET_CHANGE.make();
            await windowNames([21]);
            await answerWindow('confirm');

            await waitFor(() => expect(rowKeys()).toEqual([]));
            expect(await applied(onPushDraft)).toMatchObject({asset_id: ASSET_2.id});
        });

        // `setAsset` seeds an empty cash with the new asset's currency. The cash cell falls back on the asset's currency
        // anyway, so the seed is not on screen: what shows it is the form's baseline.
        it('the cash seed of a new asset is not written before Confirm: after Cancel the form is as it was opened', async () => {
            const {onClose} = await reopenedBuy([savedDraft(21)], {cash: null});
            expect(screen.getByTestId('tx-form-cash-currency'), 'premise: the currency of the asset shown').toHaveTextContent(ASSET.currency);

            await ASSET_CHANGE.make();
            await windowNames([21]);
            expect(screen.getByTestId('tx-form-cash-currency'), 'nothing moves while it asks').toHaveTextContent(ASSET.currency);
            await answerWindow('cancel');

            await ASSET_CHANGE.shows.old();
            expect(screen.getByTestId('tx-form-cash-currency')).toHaveTextContent(ASSET.currency);
            await closesWithoutAsking(onClose);
        });

        it('Confirm on an empty cash: the cash cell shows the new asset’s currency', async () => {
            await reopenedBuy([savedDraft(21)], {cash: null});

            await ASSET_CHANGE.make();
            await windowNames([21]);
            await answerWindow('confirm');

            await waitFor(() => expect(screen.getByTestId('tx-form-cash-currency')).toHaveTextContent(ASSET_2.currency));
        });

        it('a broker created from the form: the window, with the creation closed; Confirm takes the new broker', async () => {
            const {onPushDraft} = await reopenedBuy([savedDraft(21)]);
            await fireEvent.click(brokerTrigger());
            await fireEvent.click(await screen.findByTestId('search-select-create-new'));
            await waitFor(() => expect(created.broker?.isOpen, 'premise: the creation is open').toBe(true));
            mergeBrokers([{...BROKER_NEW, user_role: 'OWNER'}] as never);

            (created.broker!.oncreated as (d: {id: number}) => void)({id: BROKER_NEW.id});

            await windowNames([21]);
            await waitFor(() => expect(created.broker?.isOpen, 'the creation is closed').toBe(false));
            await answerWindow('confirm');
            await showsBroker(BROKER_NEW.name);
            await waitFor(() => expect(rowKeys()).toEqual([]));
            expect(await applied(onPushDraft)).toMatchObject({broker_id: BROKER_NEW.id});
        });

        it('a broker created from the form, Cancel: the broker of before, the charge kept, nothing to discard', async () => {
            const {onClose} = await reopenedBuy([savedDraft(21)]);
            mergeBrokers([{...BROKER_NEW, user_role: 'OWNER'}] as never);

            (created.broker!.oncreated as (d: {id: number}) => void)({id: BROKER_NEW.id});

            await windowNames([21]);
            await answerWindow('cancel');
            await showsBroker(BROKER.name);
            expect(rowKeys()).toEqual(['saved-21']);
            await closesWithoutAsking(onClose);
        });

        it('an asset created from the form: the window, with the creation closed; Confirm takes the new asset', async () => {
            const {onPushDraft} = await reopenedBuy([savedDraft(21)]);
            await fireEvent.click(assetTrigger());
            await fireEvent.click(await screen.findByTestId('tx-form-asset-create-new'));
            await waitFor(() => expect(created.asset?.open, 'premise: the creation is open').toBe(true));
            mergeAssets([{...ASSET_NEW, quote_base_quantity: 1, active: true}] as never);

            (created.asset!.oncreated as (id: number) => void)(ASSET_NEW.id);

            await windowNames([21]);
            await waitFor(() => expect(created.asset?.open, 'the creation is closed').toBe(false));
            await answerWindow('confirm');
            await showsAsset(ASSET_NEW.display_name);
            await waitFor(() => expect(rowKeys()).toEqual([]));
            expect(await applied(onPushDraft)).toMatchObject({asset_id: ASSET_NEW.id});
        });

        it('an asset created from the form, Cancel: the asset of before, the charge kept, nothing to discard', async () => {
            const {onClose} = await reopenedBuy([savedDraft(21)]);
            mergeAssets([{...ASSET_NEW, quote_base_quantity: 1, active: true}] as never);

            (created.asset!.oncreated as (id: number) => void)(ASSET_NEW.id);

            await windowNames([21]);
            await answerWindow('cancel');
            await showsAsset(ASSET.display_name);
            expect(rowKeys()).toEqual(['saved-21']);
            await closesWithoutAsking(onClose);
        });
    });

    // ---------------------------------------------------------------------------------------------------------
    //  Cell 2, the same opening: the saved charge picked here, then the change
    // ---------------------------------------------------------------------------------------------------------

    describe('cell 2, same opening: a saved charge picked here', () => {
        it('asset: the window names it; Confirm takes it out, Apply has no draft for it', async () => {
            const {onPushDraft} = await buyWithPicked([21]);

            await ASSET_CHANGE.make();
            await windowNames([21]);
            expect(rowKeys(), 'still there while it asks').toEqual(['saved-21']);
            await answerWindow('confirm');

            await ASSET_CHANGE.shows.next();
            await waitFor(() => expect(rowKeys()).toEqual([]));
            const payload = await applied(onPushDraft);
            expect(payload).toMatchObject({asset_id: ASSET_2.id});
            expect(draftsOf(payload).filter((draft) => draft.id === 21)).toEqual([]);
        });

        it('asset, Cancel: the section, the payload and the select keep the old value', async () => {
            const {onPushDraft} = await buyWithPicked([21]);

            await ASSET_CHANGE.make();
            await windowNames([21]);
            await answerWindow('cancel');

            await ASSET_CHANGE.shows.old();
            expect(rowKeys()).toEqual(['saved-21']);
            const payload = await applied(onPushDraft);
            expect(payload).toMatchObject({asset_id: ASSET.id});
            expect(draftsOf(payload)).toEqual([expect.objectContaining({id: 21, linkNew: true, state: 'linked'})]);
        });

        it('one handed and one picked: both are named, Confirm takes both out', async () => {
            answer({withoutParent: [freeFee(22)]});
            const {onPushDraft} = await reopenedBuy([savedDraft(21)]);
            await fireEvent.click(await screen.findByTestId('tx-form-charges-link-existing'));
            await pickIn(22);
            await addPicked();
            await waitFor(() => expect(rowKeys()).toEqual(['saved-21', 'saved-22']));

            await BROKER_CHANGE.make();
            await windowNames([21, 22]);
            await answerWindow('confirm');

            await waitFor(() => expect(rowKeys()).toEqual([]));
            expect(draftsOf(await applied(onPushDraft))).toEqual([]);
        });

        it('picked, unlinked again, then the asset changed: nothing is linked any more, no window', async () => {
            const {onPushDraft} = await buyWithPicked([21]);
            await fireEvent.click(screen.getByTestId('tx-form-charge-unlink-saved-21'));
            await waitFor(() => expect(rowKeys()).toEqual([]));

            await ASSET_CHANGE.make();

            await ASSET_CHANGE.shows.next();
            noWindow();
            expect(await applied(onPushDraft)).toMatchObject({asset_id: ASSET_2.id});
        });
    });

    // ---------------------------------------------------------------------------------------------------------
    //  No window
    // ---------------------------------------------------------------------------------------------------------

    describe('no window', () => {
        for (const [what, make, shows] of [
            ['asset', () => choose(assetTrigger, ASSET.id), ASSET_CHANGE.shows.old],
            ['broker', () => choose(brokerTrigger, BROKER.id), BROKER_CHANGE.shows.old],
            ['type', () => choose(typeTrigger, 'BUY'), TYPE_CHANGE.shows.old],
        ] as const) {
            it(`the same ${what} chosen again: nothing asked, the saved charge stays, nothing to discard`, async () => {
                const {onClose} = await reopenedBuy([savedDraft(21)]);

                await make();

                await shows();
                noWindow();
                expect(rowKeys()).toEqual(['saved-21']);
                await closesWithoutAsking(onClose);
            });
        }

        it('a type that takes an asset (SELL): the asset stays, nothing asked, the saved charge stays', async () => {
            const {onPushDraft} = await reopenedBuy([savedDraft(21)]);

            await choose(typeTrigger, 'SELL');

            await showsType('SELL');
            noWindow();
            const payload = await applied(onPushDraft);
            expect(payload).toMatchObject({type: 'SELL', asset_id: ASSET.id});
            expect(draftsOf(payload)).toEqual([expect.objectContaining({id: 21, linkNew: true, state: 'linked'})]);
        });

        for (const change of CHANGES) {
            it(`cell 1, only new charges of the Bulk, ${change.what}: the change is made at once, the charges stay`, async () => {
                const {onPushDraft} = await reopenedBuy([opDraft('n-fee'), opDraft('n-fee2')]);

                await change.make();

                await change.shows.next();
                noWindow();
                expect(rowKeys()).toEqual(['op-n-fee', 'op-n-fee2']);
                const payload = await applied(onPushDraft);
                expect(payload).toMatchObject(change.payload.next);
                expect(draftsOf(payload).map((draft) => [draft.key, draft.state])).toEqual([
                    ['op-n-fee', 'linked'],
                    ['op-n-fee2', 'linked'],
                ]);
            });
        }

        it('cell 1, a charge written in this opening (new-N): the asset changes at once, the row stays', async () => {
            await reopenedBuy([]);
            await fireEvent.click(screen.getByTestId('tx-form-charges-add-FEE'));
            await waitFor(() => expect(rowKeys()).toHaveLength(1));
            const [key] = rowKeys();
            expect(key).toMatch(/^new-/);

            await ASSET_CHANGE.make();

            await ASSET_CHANGE.shows.next();
            noWindow();
            expect(rowKeys()).toEqual([key]);
        });

        // Synthetic: a parent with a really saved charge is saved itself, so its broker and asset are locked, and the Bulk
        // marks every saved charge of a NEW parent `linkNew`. The form is handed one without it here.
        it('a saved charge really saved under this parent (no linkNew): no window, as today', async () => {
            const {onPushDraft} = await reopenedBuy([savedDraft(21, {linkNew: undefined})]);

            await ASSET_CHANGE.make();

            await ASSET_CHANGE.shows.next();
            noWindow();
            const payload = await applied(onPushDraft);
            expect(draftsOf(payload).map((draft) => [draft.id, draft.state])).toEqual([[21, 'linked']]);
        });

        for (const change of [ASSET_CHANGE, BROKER_CHANGE]) {
            it(`cell 4, a new charge under a NEW parent of the Bulk (_newParent), ${change.what}: no window, the link stays`, async () => {
                const row = txRow({date: '2024-05-17'});
                const {onPushDraft} = bulkNewRow(newFee({_newParent: {key: 'op-n-buy', ref: 'row 4', row}}));
                await formSettled();
                await waitFor(() => expect(parentBox()).toHaveAttribute('data-state', 'ready'));

                await change.make();

                await change.shows.next();
                noWindow();
                expect(parentBox()).toHaveAttribute('data-state', 'ready');
                const payload = await applied(onPushDraft);
                expect(payload).toMatchObject(change.payload.next);
                expect(payload).not.toHaveProperty('_parent_unlink');
            });
        }

        it('a new charge with no parent: the asset changes at once', async () => {
            const {onPushDraft} = bulkNewRow(newFee());
            await formSettled();
            await waitFor(() => expect(parentBox()).toHaveAttribute('data-state', 'empty'));

            await ASSET_CHANGE.make();

            await ASSET_CHANGE.shows.next();
            noWindow();
            expect(await applied(onPushDraft)).toMatchObject({asset_id: ASSET_2.id});
        });

        it('a new charge already unlinked here from its saved parent: the asset changes at once, the unlink stays', async () => {
            const {onPushDraft} = await feeUnderSavedParent();
            await fireEvent.click(screen.getByTestId('tx-form-parent-unlink'));
            await waitFor(() => expect(parentBox()).toHaveAttribute('data-state', 'unlinked'));

            await ASSET_CHANGE.make();

            await ASSET_CHANGE.shows.next();
            noWindow();
            expect(await applied(onPushDraft)).toMatchObject({asset_id: ASSET_2.id, _parent_unlink: true});
        });

        it('a parent picked, then undone: the asset changes at once', async () => {
            const {onPushDraft} = await feeWithPickedParent();
            await fireEvent.click(screen.getByTestId('tx-form-parent-link-undo'));
            await waitFor(() => expect(parentBox()).toHaveAttribute('data-state', 'empty'));

            await ASSET_CHANGE.make();

            await ASSET_CHANGE.shows.next();
            noWindow();
            expect(await applied(onPushDraft)).not.toHaveProperty('_parent_link');
        });

        it('a FEE under a saved parent turned into a TAX: the asset stays, so does the link', async () => {
            const {onPushDraft} = await feeUnderSavedParent();

            await choose(typeTrigger, 'TAX');

            await showsType('TAX');
            noWindow();
            expect(parentBox()).toHaveAttribute('data-state', 'ready');
            const payload = await applied(onPushDraft);
            expect(payload).toMatchObject({type: 'TAX', asset_id: ASSET.id});
            expect(payload).not.toHaveProperty('_parent_unlink');
        });
    });

    // ---------------------------------------------------------------------------------------------------------
    //  Cell 3: a new charge, its saved parent
    // ---------------------------------------------------------------------------------------------------------

    describe('cell 3: a new charge and its saved parent', () => {
        for (const change of [ASSET_CHANGE, BROKER_CHANGE]) {
            it(`picked here, ${change.what}: the window names the parent; Confirm drops the pick (no _parent_link)`, async () => {
                const {onPushDraft} = await feeWithPickedParent();

                await change.make();
                await windowNames([10]);
                expect(parentBox(), 'not dropped before the answer').toHaveAttribute('data-state', 'pending');
                await answerWindow('confirm');

                await change.shows.next();
                await waitFor(() => expect(parentBox()).toHaveAttribute('data-state', 'empty'));
                expect(screen.getByTestId('tx-form-parent-link'), 'another parent can be picked').toBeInTheDocument();
                const payload = await applied(onPushDraft);
                expect(payload).toMatchObject(change.payload.next);
                expect(payload).not.toHaveProperty('_parent_link');
                expect(payload, 'there was no link to undo').not.toHaveProperty('_parent_unlink');
            });

            it(`picked here, ${change.what}, Cancel: the pick and the value are kept`, async () => {
                const {onPushDraft} = await feeWithPickedParent();

                await change.make();
                await windowNames([10]);
                await answerWindow('cancel');

                await change.shows.old();
                expect(parentBox()).toHaveAttribute('data-state', 'pending');
                expect(await applied(onPushDraft)).toMatchObject({...change.payload.old, _parent_link: 10});
            });

            it(`handed by the Bulk, ${change.what}: the window names the parent; Confirm unlinks it (_parent_unlink)`, async () => {
                const {onPushDraft} = await feeUnderSavedParent();

                await change.make();
                await windowNames([10]);
                expect(parentBox(), 'not unlinked before the answer').toHaveAttribute('data-state', 'ready');
                await answerWindow('confirm');

                await change.shows.next();
                await waitFor(() => expect(parentBox()).toHaveAttribute('data-state', 'unlinked'));
                const payload = await applied(onPushDraft);
                expect(payload).toMatchObject({...change.payload.next, _parent_unlink: true});
                expect(payload).not.toHaveProperty('_parent_link');
            });

            it(`handed by the Bulk, ${change.what}, Cancel: the link and the value are kept, nothing to discard`, async () => {
                const first = await feeUnderSavedParent();
                await change.make();
                await windowNames([10]);
                await answerWindow('cancel');
                await change.shows.old();
                expect(parentBox()).toHaveAttribute('data-state', 'ready');
                await closesWithoutAsking(first.onClose);
                cleanup();

                const second = await feeUnderSavedParent();
                await change.make();
                await windowNames([10]);
                await answerWindow('cancel');
                const payload = await applied(second.onPushDraft);
                expect(payload).toMatchObject(change.payload.old);
                expect(payload).not.toHaveProperty('_parent_unlink');
            });
        }

        // 66 TL-15: a FEE under its saved BUY turned into a DEPOSIT leaves the charge role. The asset goes too, but only the
        // role's window opens (tx-form-role-break, case C4), never this one: the two cases that stood here («handed, the type
        // changed to one with no asset», Cancel and Confirm) moved, reversed, to TransactionFormModal.roleBreak.test.ts.

        for (const button of ['confirm', 'cancel'] as const) {
            it(`handed and still loading: the window names it by its id; ${button}, then the parent arrives`, async () => {
                let land!: (rows: Row[]) => void;
                const pending = new Promise<Row[]>((resolve) => {
                    land = resolve;
                });
                answer({byId: () => pending});
                const {onPushDraft} = bulkNewRow(newFee({parent_transaction_id: 10}));
                await formSettled();
                await waitFor(() => expect(parentBox()).toHaveAttribute('data-state', 'loading'));

                await ASSET_CHANGE.make();
                await windowNames([10]);
                expect(parentBox(), 'premise: still loading').toHaveAttribute('data-state', 'loading');
                await answerWindow(button);
                land([savedBuy(10)]);

                await waitFor(() => expect(parentBox()).toHaveAttribute('data-state', button === 'confirm' ? 'unlinked' : 'ready'));
                await (button === 'confirm' ? ASSET_CHANGE.shows.next() : ASSET_CHANGE.shows.old());
                const payload = await applied(onPushDraft);
                expect(payload.asset_id).toBe(button === 'confirm' ? ASSET_2.id : ASSET.id);
                expect(payload._parent_unlink ?? false).toBe(button === 'confirm');
            });
        }
    });

    // ---------------------------------------------------------------------------------------------------------
    //  The form has another confirmation («discard changes»): the two never mix
    // ---------------------------------------------------------------------------------------------------------

    it('the window refused, then the form cancelled with other changes: the discard question, on its own, and it works', async () => {
        const {onClose} = await reopenedBuy([savedDraft(21)]);
        await ASSET_CHANGE.make();
        await windowNames([21]);
        await answerWindow('cancel');
        await fireEvent.input(screen.getByTestId('tx-form-description'), {target: {value: 'a note of mine'}});

        // Refused: the form stays, and the window can still be answered afterwards.
        await fireEvent.click(screen.getByTestId('tx-form-cancel'));
        await screen.findByTestId('confirm-modal-cancel');
        expect(unlinkWindow(), 'the discard question is not the window').toBeNull();
        expect(onClose).not.toHaveBeenCalled();
        await fireEvent.click(screen.getByTestId('confirm-modal-cancel'));
        await waitFor(() => expect(screen.queryByTestId('confirm-modal-confirm')).toBeNull());
        expect(rowKeys(), 'the discard question unlinks nothing').toEqual(['saved-21']);
        await ASSET_CHANGE.shows.old();

        await ASSET_CHANGE.make();
        await windowNames([21]);
        await answerWindow('confirm');
        await ASSET_CHANGE.shows.next();
        expect(onClose, 'the window’s Confirm discards nothing').not.toHaveBeenCalled();
        expect(screen.getByTestId('tx-form-description')).toHaveValue('a note of mine');

        await fireEvent.click(screen.getByTestId('tx-form-cancel'));
        await fireEvent.click(await screen.findByTestId('confirm-modal-confirm'));
        expect(onClose).toHaveBeenCalledTimes(1);
    });

    // ---------------------------------------------------------------------------------------------------------
    //  66 TL-16 point 1 — row 4 of TL-12's table: a NEW charge under a NEW parent of the Bulk that also holds a
    //  SAVED charge linked there (a mixed group). RED FIRST.
    //
    //  Planned contract: the Bulk hands the saved charges still linked under that parent on `_newParent.savedSiblings`
    //  (`{id, type, cash, description}[]`, never this row). When the form has such a parent, not unlinked, with saved
    //  siblings, a change of broker or asset opens the D-26 window (`tx-form-unlink-saved`) naming each sibling
    //  (DLG-5: `tx-group-row[data-affected][data-tx-id]`). «Unlink» sends `_sibling_unlink: number[]` and applies the change; the
    //  charge itself stays under its new parent. «Cancel» keeps the old value and sends nothing. Today (verified here)
    //  nothing asks: the change is made on this row alone; per the brief the Bulk then flags the charge
    //  (`chargeBrokerMismatch` / `chargeAssetMismatch`) and refuses «Save all» — not exercised by these tests.
    // ---------------------------------------------------------------------------------------------------------

    describe('66 TL-16 point 1: a new charge in a mixed group (new parent, a saved sibling) — the window names the sibling', () => {
        type Sibling = {id: number; type: string; cash: {code: string; amount: string}; description: string};
        const sibling = (id: number): Sibling => ({id, type: 'FEE', cash: {code: 'EUR', amount: '-4'}, description: `saved fee ${id}`});

        /** A new FEE under the new BUY `op-n-buy` of the Bulk, with these saved charges linked there beside it, as the Bulk
         *  hands them (`handedNewParent`: the whole group, DLG-3; `otherCharges` counts them, `savedSiblings` names them). */
        async function feeInMixedGroup(siblings: Sibling[] = [sibling(21)]) {
            const row = txRow({date: '2024-05-17'});
            const group = siblings.map((s) => ({key: `op-saved-${s.id}`, ref: `#${s.id}`, id: s.id, row: txRow({id: s.id, type: s.type, quantity: '0', cash: s.cash, description: s.description})}) as unknown as HandedGroupCharge);
            const mounted = bulkNewRow(newFee({_newParent: handedNewParent({key: 'op-n-buy', ref: 'row 4', row: row as never}, group)}));
            await formSettled();
            await waitFor(() => expect(parentBox()).toHaveAttribute('data-state', 'ready'));
            return mounted;
        }

        /** The window is up, naming exactly these saved siblings. Its message must not say they are linked to the row being
         *  edited (they are its siblings): a text, so it is not asserted here. */
        async function siblingWindow(ids: number[]): Promise<HTMLElement> {
            await waitFor(() => expect(unlinkWindow(), `66 TL-16: no window names the saved sibling — today the change is made on this row alone, ${screen.queryAllByRole('dialog').length} dialog(s) on screen`).not.toBeNull());
            const dialog = await windowNames(ids);
            return dialog;
        }

        for (const change of [ASSET_CHANGE, BROKER_CHANGE]) {
            it(`${change.what}: the window opens and names the saved sibling`, async () => {
                await feeInMixedGroup();
                await change.make();
                await siblingWindow([21]);
            });

            it(`${change.what}, Cancel: the old value, the link kept, nothing about the sibling sent`, async () => {
                const {onPushDraft} = await feeInMixedGroup();
                await change.make();
                await siblingWindow([21]);
                await answerWindow('cancel');

                await change.shows.old();
                expect(parentBox()).toHaveAttribute('data-state', 'ready');
                const payload = await applied(onPushDraft);
                expect(payload).toMatchObject(change.payload.old);
                expect(payload).not.toHaveProperty('_sibling_unlink');
                expect(payload).not.toHaveProperty('_parent_unlink');
            });

            it(`${change.what}, Unlink: the new value and _sibling_unlink with the sibling’s id; this charge stays under its new parent`, async () => {
                const {onPushDraft} = await feeInMixedGroup();
                await change.make();
                await siblingWindow([21]);
                await answerWindow('confirm');

                await change.shows.next();
                expect(parentBox(), 'the charge keeps its own link: only the sibling goes').toHaveAttribute('data-state', 'ready');
                const payload = await applied(onPushDraft);
                expect(payload).toMatchObject({...change.payload.next, _sibling_unlink: [21]});
                expect(payload, 'this row is not unlinked').not.toHaveProperty('_parent_unlink');
            });
        }

        it('two saved siblings: both named; Unlink sends both ids', async () => {
            const {onPushDraft} = await feeInMixedGroup([sibling(21), sibling(22)]);
            await ASSET_CHANGE.make();
            await siblingWindow([21, 22]);
            await answerWindow('confirm');

            const payload = await applied(onPushDraft);
            expect(payload).toMatchObject({asset_id: ASSET_2.id});
            expect([...((payload._sibling_unlink as number[] | undefined) ?? [])].sort()).toEqual([21, 22]);
        });

        // --- guards: green today, and they stay so ---

        for (const [what, make] of [
            ['asset', () => choose(assetTrigger, ASSET.id)],
            ['broker', () => choose(brokerTrigger, BROKER.id)],
        ] as const) {
            it(`guard: the same ${what} chosen again asks nothing and sends nothing about the sibling`, async () => {
                const {onPushDraft} = await feeInMixedGroup();
                await make();
                noWindow();
                const payload = await applied(onPushDraft);
                expect(payload).toMatchObject({asset_id: ASSET.id, broker_id: BROKER.id});
                expect(payload).not.toHaveProperty('_sibling_unlink');
            });
        }

        it('guard: an all-new group (savedSiblings empty): the asset changes at once, nothing asked', async () => {
            const {onPushDraft} = await feeInMixedGroup([]);
            await ASSET_CHANGE.make();
            await ASSET_CHANGE.shows.next();
            noWindow();
            const payload = await applied(onPushDraft);
            expect(payload).toMatchObject({asset_id: ASSET_2.id});
            expect(payload).not.toHaveProperty('_sibling_unlink');
        });

        it('guard: a change of type that ends the role (FEE → DEPOSIT) opens ONLY the role-break window, never this one', async () => {
            await feeInMixedGroup();
            await choose(typeTrigger, 'DEPOSIT');
            await waitFor(() => expect(screen.queryByTestId('tx-form-role-break'), 'premise: the TL-15 window').not.toBeNull());
            expect(unlinkWindow(), 'one window only').toBeNull();
        });

        it('guard: after the role-break «Unlink» (the charge left its parent), a broker change asks nothing about the siblings', async () => {
            const {onPushDraft} = await feeInMixedGroup();
            await choose(typeTrigger, 'DEPOSIT');
            const roleBreak = await screen.findByTestId('tx-form-role-break');
            await fireEvent.click(within(roleBreak.closest<HTMLElement>('[role="dialog"]')!).getByTestId('confirm-modal-confirm'));
            await waitFor(() => expect(screen.queryByTestId('tx-form-role-break')).toBeNull());
            noWindow();
            await showsType('DEPOSIT');

            await BROKER_CHANGE.make();
            await BROKER_CHANGE.shows.next();
            noWindow();
            const payload = await applied(onPushDraft);
            expect(payload).toMatchObject({type: 'DEPOSIT', broker_id: BROKER_2.id, _parent_unlink: true});
            expect(payload).not.toHaveProperty('_sibling_unlink');
        });
    });

    // ---------------------------------------------------------------------------------------------------------
    //  66 DLG-5 — the window's shapes. «The change» (the field, by name, before and after; the two types when a type
    //  takes the asset), one sentence, «The group» with what stays behind `data-affected`, «After» one line for
    //  «Unlink» (who leaves and who follows, or this row leaving alone), the way to keep them together. Texts are read
    //  from the catalogue by key; names of brokers and assets are this file's own data.
    // ---------------------------------------------------------------------------------------------------------

    describe('66 DLG-5: the window’s shapes', () => {
        /** A sentence of the catalogue; «After» always says whether the values before and after exist (DLG-5b). */
        const savedText = (key: string, values: Record<string, unknown> = {}) => {
            const text = get(_)(`transactions.form.savedLinks.${key}`, {values: {hasOld: 'yes', hasNew: 'yes', ...values} as never});
            expect(text, `premise: the catalogue has transactions.form.savedLinks.${key}`).not.toBe(`transactions.form.savedLinks.${key}`);
            return text;
        };
        const links = (key: string, values: Record<string, unknown> = {}) => get(_)(`transactions.links.${key}`, {values: values as never});
        const capFirst = (text: string) => text.charAt(0).toLocaleUpperCase() + text.slice(1);
        const listOf = (names: string[]) => new Intl.ListFormat('en', {type: 'conjunction'}).format(names);
        const named = (type: string, form: 'saved' | 'new' | 'none', ref = '') => links('rowName', {type, form, ref});
        const UNLINK = () => get(_)('transactions.form.charges.unlink');
        const dialogOf = () => unlinkWindow()!.closest<HTMLElement>('[role="dialog"]')!;

        /** «The group», one line per row: role, handle (`#id` saved, the key new, `self` for this row), its badges. */
        const groupOf = (dialog: HTMLElement) =>
            within(dialog)
                .getAllByTestId('tx-group-row')
                .map((row) => {
                    const handle = row.getAttribute('data-tx-id') ? `#${row.getAttribute('data-tx-id')}` : (row.getAttribute('data-row-key') ?? 'self');
                    const flags = ['current', 'saved', 'affected'].filter((flag) => row.getAttribute(`data-${flag}`) === 'true');
                    return [row.getAttribute('data-role'), handle, ...flags].join(' ');
                });
        /** «After»: its parts by name, each with its text. */
        const afterOf = (dialog: HTMLElement) =>
            Object.fromEntries(
                within(dialog)
                    .queryAllByTestId(/^tx-link-after-(leave|follow|selfLeaves)$/)
                    .map((part) => [part.getAttribute('data-testid')!.replace('tx-link-after-', ''), (part.textContent ?? '').trim()]),
            );
        async function shown(shape: string): Promise<HTMLElement> {
            await waitFor(() => expect(unlinkWindow(), '66 TL-12: the window does not open').not.toBeNull());
            expect(unlinkWindow()).toHaveAttribute('data-shape', shape);
            const dialog = dialogOf();
            expect(within(dialog).getByTestId('confirm-modal-message')).toHaveTextContent(savedText('keep'));
            expect(within(dialog).getByTestId('tx-form-unlink-saved-way-out')).toHaveTextContent(savedText('wayOut'));
            expect(within(dialog).getByTestId('confirm-modal-confirm').querySelector('svg'), '«Unlink» has its icon').not.toBeNull();
            expect(within(dialog).getByTestId('tx-link-after-unlink').textContent!.replace(/\s+/g, ' ').trim().startsWith(`${UNLINK()}:`), '«After» names the button').toBe(true);
            return dialog;
        }
        function changeIs(dialog: HTMLElement, attrs: Record<string, string | null>) {
            const box = within(dialog).getByTestId('tx-link-change');
            for (const [name, value] of Object.entries(attrs)) {
                if (value === null) expect(box.hasAttribute(`data-${name}`), `no data-${name}`).toBe(false);
                else expect(box).toHaveAttribute(`data-${name}`, value);
            }
        }

        it('2, a new parent: its saved charge stays behind, its new charge follows; «The change» names the asset and the row', async () => {
            await reopenedBuy([savedDraft(21), {...opDraft('t3'), type: 'TAX', ref: 'row 3'}], {_rowRef: 'row 1'});
            await ASSET_CHANGE.make();
            const dialog = await shown('parent');
            changeIs(dialog, {kind: 'field', field: 'asset_id', from: ASSET.display_name, to: ASSET_2.display_name});
            expect(within(dialog).getByTestId('tx-link-change-ref')).toHaveTextContent('row 1');
            expect(groupOf(dialog)).toEqual(['parent self current', 'charge #21 saved affected', 'charge op-t3']);
            expect(afterOf(dialog)).toEqual({
                leave: savedText('after.leave', {rows: named('FEE', 'saved', '#21'), n: 1, ptype: 'FEE', old: ASSET.display_name}),
                follow: capFirst(savedText('after.follow', {rows: named('TAX', 'new', 'row 3'), n: 1, ptype: 'TAX', new: ASSET_2.display_name})),
            });
        });

        it('2, the broker, two saved charges and no new one: both stay behind, nobody else to name', async () => {
            await reopenedBuy([savedDraft(21), savedDraft(22, {type: 'TAX'})]);
            await BROKER_CHANGE.make();
            const dialog = await shown('parent');
            changeIs(dialog, {kind: 'field', field: 'broker_id', from: BROKER.name, to: BROKER_2.name});
            expect(within(dialog).queryByTestId('tx-link-change-ref'), 'a row with no name has no badge').toBeNull();
            expect(groupOf(dialog)).toEqual(['parent self current', 'charge #21 saved affected', 'charge #22 saved affected']);
            expect(afterOf(dialog)).toEqual({leave: savedText('after.leave', {rows: listOf([named('FEE', 'saved', '#21'), named('TAX', 'saved', '#22')]), n: 2, ptype: 'FEE', old: BROKER.name})});
        });

        it('a type that takes the asset (BUY → DEPOSIT): «The change» shows the two types; the new charge is left with no asset, never «moves to none» (DLG-5b)', async () => {
            await reopenedBuy([savedDraft(21), {...opDraft('t3'), ref: 'row 3'}]);
            await TYPE_CHANGE.make();
            const dialog = await shown('parent');
            changeIs(dialog, {kind: 'type', from: 'BUY', to: 'DEPOSIT'});
            const self = within(dialog).getAllByTestId('tx-group-row')[0];
            expect(within(self).getByTestId('tx-group-type-icon'), 'this row with its type of before').toHaveAttribute('src', getTransactionTypeIconUrl('BUY'));
            expect(afterOf(dialog)).toEqual({
                leave: savedText('after.leave', {rows: named('FEE', 'saved', '#21'), n: 1, ptype: 'FEE', old: ASSET.display_name}),
                follow: capFirst(savedText('after.follow', {rows: named('FEE', 'new', 'row 3'), n: 1, ptype: 'FEE', hasNew: 'no'})),
            });
            expect(afterOf(dialog).follow, 'no «none» as a value').not.toContain(links('none'));
        });

        it('2, from no asset to an asset: the saved charge stays behind with no «, on …» (DLG-5b)', async () => {
            await reopenedBuy([savedDraft(21), {...opDraft('t3'), type: 'TAX', ref: 'row 3'}], {asset_id: null});
            await ASSET_CHANGE.make();
            const dialog = await shown('parent');
            expect(afterOf(dialog)).toEqual({
                leave: savedText('after.leave', {rows: named('FEE', 'saved', '#21'), n: 1, ptype: 'FEE', hasOld: 'no'}),
                follow: capFirst(savedText('after.follow', {rows: named('TAX', 'new', 'row 3'), n: 1, ptype: 'TAX', new: ASSET_2.display_name})),
            });
            expect(afterOf(dialog).leave, 'no «none» as a value').not.toContain(links('none'));
        });

        it('3, a new charge under a saved parent: the parent with its other charge (read), this row leaves alone', async () => {
            queryApi().mockImplementation((async (arg: {queries: {ids?: number[]; parent_ids?: number[]}}) => {
                if (arg.queries.parent_ids) return [txRow({id: 11, type: 'TAX', quantity: '0', cash: {code: 'EUR', amount: '-1'}, parent_transaction_id: 10})];
                if (arg.queries.ids) return [savedBuy(10)];
                return [];
            }) as never);
            bulkNewRow(newFee({parent_transaction_id: 10, _rowRef: 'row 2'}));
            await formSettled();
            await waitFor(() => expect(parentBox()).toHaveAttribute('data-group-state', 'ready'));
            await ASSET_CHANGE.make();
            const dialog = await shown('charge');
            changeIs(dialog, {kind: 'field', field: 'asset_id', from: ASSET.display_name, to: ASSET_2.display_name});
            expect(groupOf(dialog)).toEqual(['parent #10 saved affected', 'charge self current', 'charge #11 saved']);
            expect(afterOf(dialog)).toEqual({
                selfLeaves: savedText('after.selfLeaves', {row: links('selfName', {named: 'yes', ref: 'row 2'}), new: ASSET_2.display_name, rows: listOf([named('BUY', 'saved', '#10'), named('TAX', 'saved', '#11')]), n: 2, ptype: 'BUY'}),
            });
        });

        it('3, a saved parent picked here, the broker: the parent alone stays, «this row» leaves', async () => {
            await feeWithPickedParent();
            await BROKER_CHANGE.make();
            const dialog = await shown('charge');
            expect(groupOf(dialog)).toEqual(['parent #10 saved affected', 'charge self current']);
            expect(afterOf(dialog)).toEqual({selfLeaves: savedText('after.selfLeaves', {row: links('selfName', {named: 'no', ref: ''}), new: BROKER_2.name, rows: named('BUY', 'saved', '#10'), n: 1, ptype: 'BUY'})});
        });

        it('TL-16, a new charge under a new parent with a saved sister: the sister stays behind; the parent, this row and the new sister follow', async () => {
            const sister = (key: string, over: Row) => ({key, ref: over.id ? `#${over.id}` : 'row 3', id: (over.id as number | undefined) ?? null, row: txRow({type: 'TAX', quantity: '0', cash: {code: 'EUR', amount: '-1'}, ...over})}) as unknown as HandedGroupCharge;
            const group = [sister('op-saved-21', {id: 21, type: 'FEE', cash: {code: 'EUR', amount: '-4'}}), sister('op-t3', {})];
            bulkNewRow(newFee({_rowRef: 'row 2', _newParent: handedNewParent({key: 'op-n-buy', ref: 'row 1', row: txRow() as never}, group)}));
            await formSettled();
            await waitFor(() => expect(parentBox()).toHaveAttribute('data-state', 'ready'));
            await ASSET_CHANGE.make();
            const dialog = await shown('sibling');
            expect(groupOf(dialog)).toEqual(['parent op-n-buy', 'charge self current', 'charge #21 saved affected', 'charge op-t3']);
            const leave = savedText('after.leave', {rows: named('FEE', 'saved', '#21'), n: 1, ptype: 'FEE', old: ASSET.display_name});
            const follow = capFirst(savedText('after.follow', {rows: listOf([named('BUY', 'new', 'row 1'), links('selfName', {named: 'yes', ref: 'row 2'}), named('TAX', 'new', 'row 3')]), n: 3, ptype: 'BUY', new: ASSET_2.display_name}));
            expect(afterOf(dialog)).toEqual({leave, follow});
            expect(within(dialog).getByTestId('tx-link-after-unlink').textContent!.replace(/\s+/g, ' ').trim(), 'one line: the button, then the two sentences apart').toBe(`${UNLINK()}: ${leave} ${follow}`);
        });

        it('the texts: every key formats in en, it, fr and es with no brace left; it, fr and es are not English; in French a single plural type name takes a plural verb', async () => {
            const keys: Array<[string, Record<string, unknown>]> = [
                ['keep', {}],
                ...['after.leave', 'after.follow', 'after.selfLeaves'].flatMap((key) =>
                    ['BUY', 'SELL', 'INTEREST', 'FEE', 'TAX', 'DEPOSIT', 'other'].flatMap((ptype) => [1, 3].map((n) => [key, {rows: 'ROWS', row: 'ROW', old: 'OLD', new: 'NEW', hasOld: 'yes', hasNew: 'yes', ptype, n}] as [string, Record<string, unknown>])),
                ),
            ];
            // DLG-5b: a value that is absent (no asset before, none after) is never named: no «none» in the sentence.
            const absent: Array<[string, Record<string, unknown>]> = [
                ...['BUY', 'FEE', 'INTEREST'].flatMap((ptype) =>
                    [1, 3].flatMap(
                        (n) =>
                            [
                                ['after.leave', {rows: 'ROWS', ptype, n, hasOld: 'no', hasNew: 'yes'}],
                                ['after.follow', {rows: 'ROWS', ptype, n, hasOld: 'yes', hasNew: 'no'}],
                                ['after.selfLeaves', {rows: 'ROWS', row: 'ROW', ptype, n, hasOld: 'yes', hasNew: 'no'}],
                            ] as Array<[string, Record<string, unknown>]>,
                    ),
                ),
            ];
            keys.push(...absent);
            const english = new Map<string, string>();
            const format = (key: string, values: Record<string, unknown>) => get(_)(`transactions.form.savedLinks.${key}`, {values: values as never});
            try {
                for (const lang of ['en', 'it', 'fr', 'es']) {
                    locale.set(lang);
                    await waitLocale(lang);
                    for (const [key, values] of keys) {
                        const text = format(key, values);
                        const label = `${lang}: savedLinks.${key} ${JSON.stringify(values)}`;
                        expect.soft(text, label).not.toBe(`transactions.form.savedLinks.${key}`);
                        expect.soft(text, `${label}: a brace is left`).not.toMatch(/[{}]/);
                        expect.soft(text, `${label}: no double space`).not.toMatch(/ {2}/);
                        const sample = `${key} ${JSON.stringify(values)}`;
                        if (lang === 'en') english.set(sample, text);
                        else expect.soft(text, `${label} is not the English text`).not.toBe(english.get(sample));
                    }
                    for (const [key, values] of absent) {
                        const text = format(key, values);
                        const label = `${lang}: savedLinks.${key} ${JSON.stringify(values)}`;
                        expect.soft(text, `${label}: names «none»`).not.toMatch(new RegExp(`\\b${get(_)('transactions.links.none')}\\b`, 'i'));
                        expect.soft(text, `${label}: an empty value is left`).not.toMatch(/(\b(on|su|sur|en|to|a|à)\s*[.,;]|\s[.,])/);
                        expect.soft(text, `${label}: the value given is not used`).not.toMatch(/OLD|NEW|undefined/);
                    }
                    for (const gone of ['message', 'siblingMessage']) expect.soft(format(gone, {n: 1}), `${lang}: savedLinks.${gone} is gone`).toBe(`transactions.form.savedLinks.${gone}`);
                    if (lang === 'fr') {
                        for (const key of ['after.leave', 'after.follow', 'after.selfLeaves']) {
                            const as = (ptype: string, n: number) => format(key, {rows: 'ROWS', row: 'ROW', old: 'OLD', new: 'NEW', hasOld: 'yes', hasNew: 'yes', ptype, n});
                            for (const ptype of ['FEE', 'INTEREST']) expect.soft(as(ptype, 1), `fr ${key}: «les ${ptype}» takes the plural verb`).toBe(as(ptype, 3));
                            expect.soft(as('BUY', 1), `fr ${key}: «l'Achat» takes the singular`).not.toBe(as('BUY', 3));
                        }
                    }
                }
            } finally {
                locale.set('en');
                await waitLocale('en');
            }
        });
    });

    // ---------------------------------------------------------------------------------------------------------
    //  The linked event belongs to the asset: it goes when the asset changes, and only then
    // ---------------------------------------------------------------------------------------------------------

    describe('the linked event goes with its asset', () => {
        const EVENT_ID = 40;
        /** A new dividend of the asset five, linked to one of its events. */
        const DIVIDEND = {type: 'DIVIDEND', quantity: '0', cash: {code: 'EUR', amount: '12'}, asset_event_id: EVENT_ID};

        /** A new row the Bulk hands with no link to another transaction, only with its event. */
        async function rowWithEvent(over: Row = {}) {
            const mounted = bulkNewRow({...txRow({...DIVIDEND, ...over}), _charges: []});
            await formSettled();
            return mounted;
        }

        const linkedEvent = (payload: Record<string, unknown>) => payload.asset_event_id ?? null;

        async function createAsset() {
            await fireEvent.click(assetTrigger());
            await fireEvent.click(await screen.findByTestId('tx-form-asset-create-new'));
            await waitFor(() => expect(created.asset?.open, 'premise: the creation is open').toBe(true));
            mergeAssets([{...ASSET_NEW, quote_base_quantity: 1, active: true}] as never);
            (created.asset!.oncreated as (id: number) => void)(ASSET_NEW.id);
        }

        it('another asset: the link is dropped', async () => {
            const {onPushDraft} = await rowWithEvent();

            await ASSET_CHANGE.make();
            await ASSET_CHANGE.shows.next();

            noWindow();
            const payload = await applied(onPushDraft);
            expect(payload).toMatchObject({asset_id: ASSET_2.id});
            expect(linkedEvent(payload)).toBeNull();
        });

        it('an asset created from the form: the link is dropped', async () => {
            const {onPushDraft} = await rowWithEvent();

            await createAsset();
            await showsAsset(ASSET_NEW.display_name);

            const payload = await applied(onPushDraft);
            expect(payload).toMatchObject({asset_id: ASSET_NEW.id});
            expect(linkedEvent(payload)).toBeNull();
        });

        it('the same asset chosen again: the link stays', async () => {
            const {onPushDraft} = await rowWithEvent();

            await choose(assetTrigger, ASSET.id);

            const payload = await applied(onPushDraft);
            expect(payload).toMatchObject({asset_id: ASSET.id});
            expect(linkedEvent(payload)).toBe(EVENT_ID);
        });

        it('the first asset of a row that had none: the link stays', async () => {
            const {onPushDraft} = await rowWithEvent({type: 'INTEREST', asset_id: null});

            await ASSET_CHANGE.make();
            await ASSET_CHANGE.shows.next();

            const payload = await applied(onPushDraft);
            expect(payload).toMatchObject({asset_id: ASSET_2.id});
            expect(linkedEvent(payload)).toBe(EVENT_ID);
        });

        // The only way the form takes an asset away: the field has no «clear», a type with no asset does.
        it('a type with no asset, then back to one with it: the link does not come back', async () => {
            const {onPushDraft} = await rowWithEvent();

            await choose(typeTrigger, 'DEPOSIT');
            await showsType('DEPOSIT');
            await choose(typeTrigger, 'DIVIDEND');
            await showsType('DIVIDEND');
            await ASSET_CHANGE.make();
            await ASSET_CHANGE.shows.next();

            expect(linkedEvent(await applied(onPushDraft))).toBeNull();
        });

        // A change the window holds back is not a change yet: the link follows the answer.
        const HELD = [
            ['another asset', () => ASSET_CHANGE.make()],
            ['an asset created from the form', createAsset],
        ] as const;

        it.each(HELD)('%s, held by the window and confirmed: the link is dropped', async (_what, change) => {
            const {onPushDraft} = await reopenedBuy([savedDraft(21)], DIVIDEND);

            await change();
            await windowNames([21]);
            await answerWindow('confirm');
            await waitFor(() => expect(rowKeys()).toEqual([]));

            expect(linkedEvent(await applied(onPushDraft))).toBeNull();
        });

        it.each(HELD)('%s, refused at the window: the link stays', async (_what, change) => {
            const {onPushDraft} = await reopenedBuy([savedDraft(21)], DIVIDEND);

            await change();
            await windowNames([21]);
            await answerWindow('cancel');
            await showsAsset(ASSET.display_name);

            const payload = await applied(onPushDraft);
            expect(payload).toMatchObject({asset_id: ASSET.id});
            expect(linkedEvent(payload)).toBe(EVENT_ID);
        });
    });
});
