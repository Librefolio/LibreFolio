// @vitest-environment jsdom
/**
 * The Transactions page and the list the session keeps (PERF-5, rule E1).
 *
 * A return to the page draws the list it showed before. With nothing that may have changed it, no list, partner or
 * event is asked. After a write, the rows are drawn at once but cannot be acted on until the fresh answer is applied:
 * the wrapper of the table (`tx-list`) carries `data-stale="true"` and is `inert`, the page stays busy and no loading
 * box covers it. «Aggiorna» and the reloads after a save always ask, «Aggiorna» ageing the kept list even when its
 * read fails; the latest reload wins. A refresh in background that fails keeps the rows, still old, and says so
 * (`tx.list.reload-failed`). `?highlight=` waits for the fresh answer. On a list known old nothing is read from the
 * rows held: a transaction is asked by id, and its view offers no edit. The transaction store, which the editors read
 * outside the inert wrapper, then holds no row of that list, nor what another table had left: only a row just read by
 * id, with its partner. The fresh answer fills it. A page left before the answer lands writes nothing into it.
 * The list is current for ten minutes from the request that read it, whatever else happened (PERF-5a/5c): a return one
 * millisecond past them draws the held rows locked and reads again, as after a write; a return within them asks nothing.
 * Only `Date` is faked in those cases, so the page, the table and the testing library run on their own clocks.
 * While the list stays old with no request on the way, a standing warning (`tx-list-stale-notice`) says so above the
 * table, outside the inert wrapper.
 *
 * How it is tested: the real page, table, stores, list cache and portfolio bus. A return is the page unmounted and
 * mounted again. The API client is a fake server behind `zodiosApi`, whose answers a case can hold or fail. The modals
 * of the page are stand-ins of which only the props are kept: a save is their callback, an opened transaction their
 * items. The other stand-ins are `notify`, the portfolio store's `invalidate` and SvelteKit's `$app` modules.
 *
 * jsdom has no `inert`: it neither reflects the property nor blocks a click. The cases read that the page sets it.
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi, type MockInstance} from 'vitest';
import {render, screen, fireEvent, setupI18n, waitFor} from '$test/component';

interface ModalProps {
    open: boolean;
    items?: Array<{id: number; description?: string | null}> | null;
    onCommitted?: (response?: unknown) => void;
    onlinked?: () => void;
    canEdit?: boolean;
    onOpenTransaction?: (id: number) => unknown;
}

// Node's own `localStorage` global shadows jsdom's and answers undefined: the page's graph reads it as it loads.
vi.hoisted(() => {
    const values = new Map<string, string>();
    const storage = {
        getItem: (key: string) => values.get(key) ?? null,
        setItem: (key: string, value: string) => void values.set(key, String(value)),
        removeItem: (key: string) => void values.delete(key),
        clear: () => values.clear(),
        key: (index: number) => [...values.keys()][index] ?? null,
        get length() {
            return values.size;
        },
    };
    Object.defineProperty(globalThis, 'localStorage', {value: storage, configurable: true, writable: true});
});

const boundary = vi.hoisted(() => ({
    query: vi.fn(),
    events: vi.fn(),
    notify: vi.fn(),
    invalidate: vi.fn(),
    modals: {} as Record<string, unknown>,
}));

vi.mock('$lib/api', () => {
    const programmed: Record<string, unknown> = {
        query_transactions_api_v1_transactions_get: boundary.query,
        get_events_by_ids_api_v1_assets_events_get: boundary.events,
        get_transaction_types_api_v1_transactions_types_get: vi.fn(async () => ({
            transaction_types: ['DEPOSIT', 'WITHDRAWAL', 'DIVIDEND', 'CASH_TRANSFER'].map((code) => ({
                code,
                name: code,
                description: code,
                icon_slug: code.toLowerCase(),
                asset_mode: 'optional',
                cash_mode: 'required',
                quantity_mode: 'optional',
                quantity_sign: 'free',
                cash_sign: 'free',
                event_compatible: code === 'DIVIDEND',
                requires_link: code === 'CASH_TRANSFER',
                pair_form_layout: null,
                cost_basis_mode: 'forbidden',
                cost_basis_pair: null,
                cost_basis_auto: true,
                charge_role: null,
            })),
            event_types: [],
        })),
        list_brokers_api_v1_brokers_get: vi.fn(async () => ({items: [{id: 41, name: 'PERF5 broker', user_role: 'OWNER', portal_url: 'https://owned.example.com', icon_url: null, default_import_plugin: null}], inaccessible: []})),
        list_plugins_api_v1_brokers_import_plugins_get: vi.fn(async () => []),
        list_assets_api_v1_assets_query_get: vi.fn(async () => [{id: 7, display_name: 'PERF5 asset', currency: 'EUR', asset_type: 'ETF', active: true}]),
        list_currencies_api_v1_utilities_currencies_get: vi.fn(async () => ({items: [{code: 'EUR', name: 'Euro', symbol: '€', flag_emoji: '🇪🇺', country_codes: [], country_names: []}]})),
    };
    const others = new Map<string, unknown>();
    const zodiosApi = new Proxy(
        {},
        {
            get(_target, alias: string) {
                if (programmed[alias]) return programmed[alias];
                if (!others.has(alias))
                    others.set(
                        alias,
                        vi.fn(async () => undefined),
                    );
                return others.get(alias);
            },
        },
    );
    return {zodiosApi, ApiError: class ApiError extends Error {}, axiosInstance: {get: vi.fn(async () => ({data: {}})), post: vi.fn(async () => ({data: {}}))}};
});

vi.mock('$app/environment', () => ({browser: true, dev: false, building: false, version: 'test'}));
vi.mock('$app/stores', async () => {
    const {writable, readable} = await import('svelte/store');
    const page = writable({url: new URL('http://localhost/transactions'), params: {}, route: {id: '/(app)/transactions'}, status: 200, error: null, data: {}, form: null, state: {}});
    return {page, navigating: readable(null), updated: {subscribe: readable(false).subscribe, check: async () => false}};
});
vi.mock('$app/navigation', async () => {
    const {page} = await import('$app/stores');
    const {get} = await import('svelte/store');
    const target = page as unknown as import('svelte/store').Writable<{url: URL}>;
    return {
        goto: vi.fn(async () => undefined),
        replaceState: vi.fn((url: string) => target.set({...get(target), url: new URL(url, 'http://localhost')})),
        afterNavigate: () => undefined,
        beforeNavigate: () => undefined,
        onNavigate: () => undefined,
        invalidate: async () => undefined,
        invalidateAll: async () => undefined,
    };
});

vi.mock('$lib/stores/app/notify.svelte', () => ({notify: boundary.notify}));
vi.mock('$lib/stores/portfolio/portfolioStore.svelte', async (importOriginal) => ({...(await importOriginal<object>()), invalidate: boundary.invalidate}));

vi.mock('$lib/features/transactions/form/TransactionFormModal.svelte', () => ({
    default: (_anchor: unknown, props: unknown) => {
        boundary.modals.form = props;
    },
}));
vi.mock('$lib/features/transactions/bulk/TransactionBulkModal.svelte', () => ({
    default: (_anchor: unknown, props: unknown) => {
        boundary.modals.bulk = props;
    },
}));
vi.mock('$lib/features/transactions/EventReconciliationModal.svelte', () => ({
    default: (_anchor: unknown, props: unknown) => {
        boundary.modals.reconcile = props;
    },
}));
vi.mock('$lib/features/transactions/bulk/PromoteMergeModal.svelte', () => ({default: () => undefined}));
vi.mock('$lib/features/transactions/TransactionActionModal.svelte', () => ({default: () => undefined}));
vi.mock('$lib/features/transactions/TxChargesActionModal.svelte', () => ({default: () => undefined}));

import {page} from '$app/stores';
import {get, type Writable} from 'svelte/store';
import {_} from 'svelte-i18n';
import {transitionClientSession} from '$lib/stores/app/clientSession';
import {notifyPortfolioMutation, notifyPricesCaughtUp, requestPortfolioRefresh} from '$lib/stores/portfolio/portfolioMutation';
import {txStoreCanEdit, txStoreGet, txStoreGetAll, txStoreSetAll} from '$lib/features/transactions/txStore.svelte';
import type {TXReadItem} from '$lib/features/transactions/types';
import {zodiosApi} from '$lib/api';
import TransactionsPage from './+page.svelte';

// ---------------------------------------------------------------------------
// The fake server
// ---------------------------------------------------------------------------

const row = (id: number, extra: Partial<TXReadItem> = {}): TXReadItem => ({id, broker_id: 41, asset_id: null, type: 'DEPOSIT', date: '2026-03-10', quantity: '0', cash: {code: 'EUR', amount: '25.00'}, asset_event_id: null, related_transaction_id: null, tags: [], description: `held-${id}`, ...extra});

/** The partner of row 103, not among the rows of the list. */
const PARTNER = row(109, {type: 'CASH_TRANSFER', cash: {code: 'EUR', amount: '10.00'}, related_transaction_id: 103, partner_broker_id: 41});
const FIRST = row(101);
const SECOND = row(102, {type: 'WITHDRAWAL', cash: {code: 'EUR', amount: '-5.00'}});
const PAIRED = row(103, {type: 'CASH_TRANSFER', cash: {code: 'EUR', amount: '-10.00'}, related_transaction_id: 109, partner_broker_id: 41});
const LINKED = row(104, {type: 'DIVIDEND', asset_id: 7, asset_event_id: 501, cash: {code: 'EUR', amount: '3.00'}});
/** A row written after the first visit. */
const NEW = row(105, {description: 'fresh-105'});
/** A row written after `NEW`. */
const NEWER = row(106, {description: 'fresh-106'});

const BEFORE = [FIRST, SECOND, PAIRED, LINKED];
/** The list after the write: 102 is gone, 105 is there. */
const AFTER = [FIRST, PAIRED, LINKED, NEW];
const AFTER_NEWER = [FIRST, PAIRED, LINKED, NEW, NEWER];

interface Gate {
    answer: () => void;
    fail: () => void;
    wait: Promise<void>;
}

const server = {rows: BEFORE, listGates: [] as Gate[], eventGates: [] as Gate[], partnersDown: false, partnerHidden: false};
const openGates: Gate[] = [];

function gate(): Gate {
    let answer!: () => void;
    let fail!: () => void;
    const wait = new Promise<void>((resolve, reject) => {
        answer = () => resolve();
        fail = () => reject(new Error('server-down'));
    });
    wait.catch(() => undefined);
    const made = {answer, fail, wait};
    openGates.push(made);
    return made;
}

/** Holds the next list request until the case answers or fails it. */
function holdList(): Gate {
    const held = gate();
    server.listGates.push(held);
    return held;
}

function holdEvents(): Gate {
    const held = gate();
    server.eventGates.push(held);
    return held;
}

type QueryOptions = {queries?: {ids?: number[]}} | undefined;

async function query(options: QueryOptions): Promise<TXReadItem[]> {
    const ids = options?.queries?.ids;
    if (ids) {
        if (server.partnersDown && ids.includes(PARTNER.id)) throw new Error('partners-down');
        return structuredClone([...server.rows, ...(server.partnerHidden ? [] : [PARTNER])].filter((item) => ids.includes(item.id)));
    }
    // The answer holds the rows as they were when the request arrived.
    const snapshot = structuredClone(server.rows);
    const held = server.listGates.shift();
    if (held) await held.wait;
    return snapshot;
}

async function events() {
    const held = server.eventGates.shift();
    if (held) await held.wait;
    return {items: [{asset_id: 7, events: [{id: 501, type: 'DIVIDEND', date: '2026-03-09', value: {code: 'EUR', amount: '3.00'}, is_auto: false, notes: null}]}]};
}

/** Everything the transaction store holds, by id. */
const storeIds = () =>
    txStoreGetAll()
        .map((item) => item.id)
        .sort((a, b) => a - b);

const idsAsked = () => boundary.query.mock.calls.map(([options]) => (options as QueryOptions)?.queries?.ids);
const listCalls = () => idsAsked().filter((ids) => !ids).length;
const byIdCalls = () => idsAsked().filter(Boolean) as number[][];

function forgetCalls() {
    boundary.query.mockClear();
    boundary.events.mockClear();
    boundary.notify.mockClear();
    boundary.invalidate.mockClear();
}

function expectNothingAsked() {
    expect(listCalls(), 'no list request').toBe(0);
    expect(byIdCalls(), 'no partner request').toEqual([]);
    expect(boundary.events, 'no event request').not.toHaveBeenCalled();
}

// ---------------------------------------------------------------------------
// The page
// ---------------------------------------------------------------------------

/** `waitFor` with room for a loaded machine: a first mount of the page is not cheap. */
const eventually = <T>(check: () => T) => waitFor(check, {timeout: 5_000});
const flush = () => new Promise((resolve) => setTimeout(resolve, 0));
async function turns(count = 4) {
    for (let turn = 0; turn < count; turn += 1) await flush();
}
const frame = () => new Promise<void>((resolve) => requestAnimationFrame(() => resolve()));

const root = () => screen.getByTestId('transactions-page');
const refreshButton = () => screen.getByTestId('tx-refresh-button');
const rowIds = () => [...document.querySelectorAll('tbody tr[data-row-id^="tx-"]')].map((element) => Number(element.getAttribute('data-row-id')!.slice(3))).sort((a, b) => a - b);

/** The rows of a list the table must show; the partner kept outside it may or may not have its own line. */
function expectRows(list: TXReadItem[]) {
    expect(
        rowIds().filter((id) => id !== PARTNER.id),
        'the rows of the table',
    ).toEqual(list.map((item) => item.id));
}

const isInert = (element: HTMLElement) => element.hasAttribute('inert') || (element as HTMLElement & {inert?: unknown}).inert === true;

/** The table is drawn and cannot be acted on: what it shows is old. */
function expectOld() {
    const wrapper = screen.getByTestId('tx-list');
    expect(wrapper).toContainElement(screen.getByTestId('tx-table'));
    expect(wrapper).toHaveAttribute('data-stale', 'true');
    expect(isInert(wrapper), 'the old rows are inert').toBe(true);
}

function expectUsable() {
    const wrapper = screen.getByTestId('tx-list');
    expect(wrapper).toContainElement(screen.getByTestId('tx-table'));
    expect(wrapper.getAttribute('data-stale')).not.toBe('true');
    expect(isInert(wrapper), 'the rows can be acted on').toBe(false);
}

const reloadFailures = () => boundary.notify.mock.calls.map(([notice]) => notice as {name: string; toast?: {variant: string; message: unknown}}).filter((notice) => notice.name === 'tx.list.reload-failed');

async function idle() {
    for (let turn = 0; turn < 3; turn += 1) {
        await eventually(() => {
            expect(root()).toHaveAttribute('data-busy', 'false');
            expect(refreshButton()).toHaveAttribute('data-busy', 'false');
        });
        await flush();
    }
}

function openPage() {
    boundary.modals = {};
    return render(TransactionsPage);
}

async function openWith(list: TXReadItem[]) {
    const view = openPage();
    await eventually(() => expectRows(list));
    await idle();
    return view;
}

/** A first visit, settled and left; what it asked is forgotten. */
async function visitAndLeave() {
    const view = await openWith(BEFORE);
    view.unmount();
    await turns();
    forgetCalls();
}

const commitSignal = () => notifyPortfolioMutation('POST', '/api/v1/transactions/commit');

/** A first visit, then a write elsewhere: the server holds another list and the next list request is held. */
async function writtenSinceTheVisit(after: TXReadItem[] = AFTER) {
    await visitAndLeave();
    commitSignal();
    server.rows = after;
    return holdList();
}

/** Comes back to a page whose list is old: the held rows are on screen while the new list is still awaited. */
async function returnToOldList() {
    const view = openPage();
    await eventually(() => expectRows(BEFORE));
    await eventually(() => expect(listCalls(), 'the list is asked again').toBe(1));
    return view;
}

/** A first visit, a write elsewhere, and a return whose refresh in background fails. */
async function failedReturn() {
    const held = await writtenSinceTheVisit();
    const view = await returnToOldList();
    held.fail();
    await idle();
    await turns();
    return view;
}

/** The catalogue's sentence for a list that could not be refreshed; a missing key would answer the key itself. */
function staleSentence(): string {
    const button = get(_)('transactions.refresh');
    const sentence = get(_)('transactions.reloadFailed', {values: {button}});
    expect(sentence, 'precondition: the catalogue holds the sentence').not.toBe('transactions.reloadFailed');
    expect(sentence, 'it names the button of this page').toContain(button);
    return sentence;
}

const NOTICE = 'tx-list-stale-notice';
const WARNING = '[data-testid="info-banner-warning"]';

/** The standing warning: above the table, outside the wrapper that is inert, with nothing to dismiss it. */
function expectNotice() {
    const notice = screen.getByTestId(NOTICE);
    const wrapper = screen.getByTestId('tx-list');
    expect(notice).toBeVisible();
    expect(notice.matches(WARNING) ? notice : notice.querySelector(WARNING), 'a warning banner').not.toBeNull();
    expect(notice).toHaveTextContent(staleSentence());
    expect(notice.querySelector('[data-testid="info-banner-dismiss"]')).toBeNull();
    expect(wrapper).not.toContainElement(notice);
    expect(notice.compareDocumentPosition(wrapper) & Node.DOCUMENT_POSITION_FOLLOWING, 'the table comes after it').toBeTruthy();
    for (let element: HTMLElement | null = notice; element; element = element.parentElement) expect(isInert(element), 'the warning is not inert').toBe(false);
}

const expectNoNotice = (when?: string) => expect(screen.queryByTestId(NOTICE), when).toBeNull();

const form = () => boundary.modals.form as ModalProps;
const SAVES = [
    {what: 'the form', save: () => form().onCommitted!()},
    {what: 'the bulk editor', save: () => (boundary.modals.bulk as ModalProps).onCommitted!({results: []})},
    {what: '«Relink events»', save: () => (boundary.modals.reconcile as ModalProps).onlinked!()},
];

const store = page as unknown as Writable<Record<string, unknown>>;
function visitUrl(search = '') {
    window.history.replaceState({}, '', `/transactions${search}`);
    store.set({url: new URL(`http://localhost/transactions${search}`), params: {}, route: {id: '/(app)/transactions'}, status: 200, error: null, data: {}, form: null, state: {}});
}

// A case mounts the page up to three times, and two of them count animation frames.
vi.setConfig({testTimeout: 30_000});

let session = 0;
const newSession = () => transitionClientSession(`perf5-page-${(session += 1)}`);
let warn: MockInstance<typeof console.warn>;

beforeAll(async () => {
    await setupI18n();
    // The first transition of a runtime runs no resetter: from here on every one does.
    newSession();
});

beforeEach(() => {
    newSession();
    localStorage.clear();
    visitUrl();
    Object.assign(server, {rows: BEFORE, listGates: [], eventGates: [], partnersDown: false, partnerHidden: false});
    boundary.query.mockReset().mockImplementation(query);
    boundary.events.mockReset().mockImplementation(events);
    boundary.notify.mockReset();
    boundary.invalidate.mockReset();
    warn = vi.spyOn(console, 'warn').mockImplementation(() => undefined);
});

afterEach(async () => {
    // Nothing of one case stays in flight in the next.
    for (const held of openGates.splice(0)) held.answer();
    await turns();
    warn.mockRestore();
});

// ---------------------------------------------------------------------------
// What the page already does, and keeps doing
// ---------------------------------------------------------------------------

describe('as today', () => {
    it('a first visit shows the loading box, then asks the list, its partners and events once', async () => {
        const held = holdList();
        openPage();
        await eventually(() => expect(listCalls()).toBe(1));
        expect(screen.getByTestId('tx-loading')).toBeInTheDocument();
        expect(screen.queryByTestId('tx-table')).toBeNull();
        expect(root()).toHaveAttribute('data-busy', 'true');

        held.answer();
        await eventually(() => expectRows(BEFORE));
        await idle();

        expect(screen.queryByTestId('tx-loading')).toBeNull();
        expect(listCalls()).toBe(1);
        expect(byIdCalls()).toEqual([[PARTNER.id]]);
        expect(boundary.events).toHaveBeenCalledTimes(1);
        expect(txStoreGet(PARTNER.id)).toBeDefined();
    });

    it('a first load that fails shows the error, and the next visit starts over', async () => {
        const held = holdList();
        const view = openPage();
        await eventually(() => expect(listCalls()).toBe(1));

        held.fail();

        await eventually(() => expect(screen.getByTestId('tx-error')).toBeInTheDocument());
        await idle();
        expect(screen.queryByTestId('tx-loading')).toBeNull();
        expect(reloadFailures()).toEqual([]);

        view.unmount();
        forgetCalls();
        holdList();
        openPage();
        await eventually(() => expect(listCalls()).toBe(1));
        expect(screen.getByTestId('tx-loading')).toBeInTheDocument();
    });

    it('«Aggiorna» asks the list again behind the loading box, without touching the portfolio cache', async () => {
        await openWith(BEFORE);
        forgetCalls();
        server.rows = AFTER;
        const held = holdList();

        await fireEvent.click(refreshButton());

        await eventually(() => expect(listCalls()).toBe(1));
        expect(screen.getByTestId('tx-loading')).toBeInTheDocument();
        held.answer();
        await eventually(() => expectRows(AFTER));
        await idle();
        expect(boundary.invalidate).not.toHaveBeenCalled();
    });

    it.each(SAVES)('a save in $what reloads softly: it asks the list and invalidates the portfolio cache', async ({save}) => {
        await openWith(BEFORE);
        forgetCalls();
        server.rows = AFTER;
        const held = holdList();

        commitSignal();
        save();

        await eventually(() => expect(listCalls()).toBe(1));
        expect(screen.queryByTestId('tx-loading')).toBeNull();
        expect(boundary.invalidate).toHaveBeenCalledTimes(1);
        held.answer();
        await eventually(() => expectRows(AFTER));
        await idle();
    });

    it.each([
        {what: '«Aggiorna»', ask: async () => void (await fireEvent.click(refreshButton()))},
        {what: 'the reload after a save', ask: async () => SAVES[0].save()},
    ])('$what that fails shows the error box, not the background message', async ({ask}) => {
        await openWith(BEFORE);
        forgetCalls();
        const held = holdList();
        await ask();
        await eventually(() => expect(listCalls()).toBe(1));

        held.fail();

        await eventually(() => expect(screen.getByTestId('tx-error')).toBeInTheDocument());
        await idle();
        expect(reloadFailures()).toEqual([]);
    });

    it('another account is shown nothing of the previous one', async () => {
        await visitAndLeave();
        newSession();
        holdList();

        openPage();

        await eventually(() => expect(listCalls()).toBe(1));
        expect(screen.getByTestId('tx-loading')).toBeInTheDocument();
        expect(rowIds()).toEqual([]);
    });
});

// ---------------------------------------------------------------------------
// A return with nothing changed
// ---------------------------------------------------------------------------

describe('a return with nothing changed', () => {
    it('draws the rows and asks no list, partner or event', async () => {
        await visitAndLeave();

        await openWith(BEFORE);
        await turns();

        expectNothingAsked();
        expect(screen.queryByTestId('tx-loading')).toBeNull();
        expectUsable();
        expect(reloadFailures()).toEqual([]);
        expect(boundary.invalidate).not.toHaveBeenCalled();
    });

    it('asks nothing either when a partner is one the account cannot see', async () => {
        server.partnerHidden = true;
        await visitAndLeave();

        await openWith(BEFORE);
        await turns();

        expectNothingAsked();
        expectUsable();
    });

    it('fills the transaction store again, after another table replaced it', async () => {
        await visitAndLeave();
        txStoreSetAll([row(900)], []);
        expect(txStoreCanEdit(FIRST.id), 'precondition: the other table took the store').toBe(false);

        await openWith(BEFORE);

        expect(txStoreCanEdit(FIRST.id)).toBe(true);
        expect(txStoreCanEdit(PAIRED.id)).toBe(true);
        expect(txStoreGet(PARTNER.id)).toEqual(PARTNER);
        expect(txStoreGet(900)).toBeUndefined();
        expectNothingAsked();
    });

    it('?highlight= opens the transaction without asking the list', async () => {
        await visitAndLeave();
        visitUrl('?highlight=102');

        openPage();

        await eventually(() => expect(form().open).toBe(true));
        expect(form().items?.map((item) => item.id)).toEqual([102]);
        expect(listCalls()).toBe(0);
    });

    it('«Aggiorna» still asks', async () => {
        await visitAndLeave();
        await openWith(BEFORE);
        server.rows = AFTER;

        await fireEvent.click(refreshButton());

        await eventually(() => expectRows(AFTER));
        await idle();
        expect(listCalls()).toBe(1);
        expect(boundary.invalidate).not.toHaveBeenCalled();
    });

    it('after a «Aggiorna» that succeeds, the return asks nothing', async () => {
        await visitAndLeave();
        const view = await openWith(BEFORE);
        server.rows = AFTER;
        await fireEvent.click(refreshButton());
        await eventually(() => expectRows(AFTER));
        await idle();
        view.unmount();
        await turns();
        forgetCalls();

        await openWith(AFTER);
        await turns();

        expectNothingAsked();
        expectUsable();
    });

    it('after a «Aggiorna» that fails, the next visit asks the list again, the held rows shown as old', async () => {
        await visitAndLeave();
        const view = await openWith(BEFORE);
        const refused = holdList();
        await fireEvent.click(refreshButton());
        await eventually(() => expect(listCalls()).toBe(1));
        refused.fail();
        await eventually(() => expect(screen.getByTestId('tx-error')).toBeInTheDocument());
        await idle();
        view.unmount();
        await turns();
        forgetCalls();
        holdList();

        await returnToOldList();

        expectOld();
    });

    it('after a save, the return draws what the reload after it answered', async () => {
        const view = await openWith(BEFORE);
        server.rows = AFTER;
        commitSignal();
        SAVES[0].save();
        await eventually(() => expectRows(AFTER));
        await idle();
        view.unmount();
        await turns();
        forgetCalls();

        await openWith(AFTER);
        await turns();

        expectNothingAsked();
        expectUsable();
    });
});

// ---------------------------------------------------------------------------
// While the page is open
// ---------------------------------------------------------------------------

describe('a signal while the page is open', () => {
    it('asks nothing and leaves the rows usable; the next visit asks', async () => {
        const view = await openWith(BEFORE);
        forgetCalls();

        commitSignal();
        requestPortfolioRefresh();
        notifyPricesCaughtUp();
        await turns(8);

        expectNothingAsked();
        expectUsable();
        expect(root()).toHaveAttribute('data-busy', 'false');

        view.unmount();
        await turns();
        holdList();
        await returnToOldList();
        expectOld();
    });
});

// ---------------------------------------------------------------------------
// A return after something may have changed the list
// ---------------------------------------------------------------------------

describe('a return after a write', () => {
    it('draws the old rows at once, inert, and busy until the fresh answer is applied', async () => {
        const held = await writtenSinceTheVisit();

        await returnToOldList();
        await turns();

        expectOld();
        expect(screen.queryByTestId('tx-loading')).toBeNull();
        expect(root()).toHaveAttribute('data-busy', 'true');
        expect(refreshButton()).toHaveAttribute('data-busy', 'true');

        held.answer();
        await eventually(() => expectRows(AFTER));
        await idle();

        expectUsable();
        expect(listCalls()).toBe(1);
        expect(txStoreGet(NEW.id)).toBeDefined();
        expect(txStoreGet(SECOND.id)).toBeUndefined();
        expect(boundary.invalidate, 'a refresh in background leaves the portfolio cache alone').not.toHaveBeenCalled();
        expect(reloadFailures()).toEqual([]);
    });

    it.each([
        {what: '«Aggiorna» elsewhere', send: requestPortfolioRefresh},
        {what: 'a price catch-up', send: notifyPricesCaughtUp},
    ])('after $what too', async ({send}) => {
        await visitAndLeave();
        send();
        holdList();

        await returnToOldList();

        expectOld();
    });

    it('stays old until the whole answer is there, events included', async () => {
        const list = await writtenSinceTheVisit();
        const linked = holdEvents();
        await returnToOldList();

        list.answer();
        await eventually(() => expect(boundary.events).toHaveBeenCalledTimes(1));
        await turns();

        expectOld();
        expectRows(BEFORE);
        expect(root()).toHaveAttribute('data-busy', 'true');
        linked.answer();
        await eventually(() => expectRows(AFTER));
        await idle();
        expectUsable();
    });

    it('empties the transaction store while the old rows are on screen, until the fresh answer fills it', async () => {
        const list = await writtenSinceTheVisit();
        const linked = holdEvents();
        txStoreSetAll([row(900)], []);

        await returnToOldList();
        await turns();

        expectRows(BEFORE);
        expect(storeIds(), 'neither the old rows nor what another table left').toEqual([]);
        list.answer();
        await eventually(() => expect(boundary.events).toHaveBeenCalledTimes(1));
        await turns();
        expect(storeIds(), 'still empty while the answer is incomplete').toEqual([]);

        linked.answer();
        await eventually(() => expectRows(AFTER));
        await idle();
        expect(storeIds()).toEqual([...AFTER.map((item) => item.id), PARTNER.id].sort((a, b) => a - b));
    });

    it('a list whose partners could not be read is asked again on the next visit', async () => {
        server.partnersDown = true;
        const view = await openWith(BEFORE);
        expect(screen.queryByTestId('tx-error')).toBeNull();
        expectUsable();
        view.unmount();
        await turns();
        forgetCalls();
        server.partnersDown = false;
        const held = holdList();

        await returnToOldList();
        expectOld();
        held.answer();
        await idle();
        expectUsable();
        expect(txStoreGet(PARTNER.id)).toBeDefined();
    });
});

describe('a refresh in background that fails', () => {
    it('keeps the old rows, still inert, and says so once', async () => {
        await failedReturn();

        expectRows(BEFORE);
        expectOld();
        expect(root()).toHaveAttribute('data-busy', 'false');
        expect(screen.queryByTestId('tx-error')).toBeNull();
        expect(screen.queryByTestId('tx-loading')).toBeNull();
        expect(reloadFailures()).toHaveLength(1);
        expect(reloadFailures()[0].toast).toMatchObject({variant: 'error', message: staleSentence()});
        expect(boundary.invalidate).not.toHaveBeenCalled();
    });

    it('leaves the transaction store empty, until «Aggiorna» brings a good answer', async () => {
        const held = await writtenSinceTheVisit();
        txStoreSetAll([row(900)], []);
        await returnToOldList();

        held.fail();
        await idle();
        await turns();

        expectRows(BEFORE);
        expect(storeIds()).toEqual([]);
        await fireEvent.click(refreshButton());
        await eventually(() => expectRows(AFTER));
        await idle();
        expect(storeIds()).toEqual([...AFTER.map((item) => item.id), PARTNER.id].sort((a, b) => a - b));
    });

    it('is tried again on the next visit', async () => {
        const view = await failedReturn();
        view.unmount();
        await turns();
        forgetCalls();
        holdList();

        await returnToOldList();

        expectOld();
    });

    it('«Aggiorna» asks again, and a good answer frees the table', async () => {
        await failedReturn();
        forgetCalls();

        await fireEvent.click(refreshButton());

        await eventually(() => expectRows(AFTER));
        await idle();
        expect(listCalls()).toBe(1);
        expectUsable();
    });
});

describe('the standing warning of a list that stays old', () => {
    it('is shown after a failed refresh in background, above the table and not inert', async () => {
        await failedReturn();

        expectRows(BEFORE);
        expectOld();
        expectNotice();
    });

    it('stays when the toast has had all the time to go', async () => {
        const held = await writtenSinceTheVisit();
        await returnToOldList();
        vi.useFakeTimers();
        try {
            held.fail();
            await vi.advanceTimersByTimeAsync(100);
            expectNotice();

            await vi.advanceTimersByTimeAsync(10 * 60_000);

            expectNotice();
        } finally {
            vi.useRealTimers();
        }
    });

    it('stays while the user opens things, and through a signal', async () => {
        await failedReturn();
        expectNotice();

        await fireEvent.click(screen.getByTestId('tx-add-button'));
        await eventually(() => expect((boundary.modals.bulk as ModalProps).open).toBe(true));
        expectNotice();

        visitUrl('?highlight=101');
        await eventually(() => expect(form().open).toBe(true));
        await turns();
        expectNotice();

        commitSignal();
        await turns();
        expectNotice();
    });

    it('comes back when the refresh of a later visit fails too', async () => {
        const view = await failedReturn();
        expectNotice();
        view.unmount();
        await turns();
        forgetCalls();
        const held = holdList();

        await returnToOldList();
        expectNoNotice('while the new refresh is in flight');
        held.fail();
        await idle();

        expectNotice();
    });

    it('goes while «Aggiorna» runs, and stays gone after a good answer', async () => {
        await failedReturn();
        expectNotice();
        forgetCalls();
        const held = holdList();

        await fireEvent.click(refreshButton());

        await eventually(() => expect(listCalls()).toBe(1));
        expect(screen.getByTestId('tx-loading')).toBeInTheDocument();
        expectNoNotice('while «Aggiorna» runs');
        held.answer();
        await eventually(() => expectRows(AFTER));
        await idle();
        expectUsable();
        expectNoNotice();
    });

    it.each(SAVES)('goes while the reload after a save in $what runs, and stays gone when it succeeds', async ({save}) => {
        await failedReturn();
        expectNotice();
        forgetCalls();
        const held = holdList();

        commitSignal();
        save();

        await eventually(() => expect(listCalls()).toBe(1));
        await turns();
        expectRows(BEFORE);
        expectNoNotice('while the reload runs');
        held.answer();
        await eventually(() => expectRows(AFTER));
        await idle();
        expectUsable();
        expectNoNotice();
    });

    it.each([
        {what: '«Aggiorna»', ask: async () => void (await fireEvent.click(refreshButton()))},
        {what: 'the reload after a save', ask: async () => SAVES[0].save()},
    ])('gives way to the error box when $what fails on the old list', async ({ask}) => {
        await failedReturn();
        expectNotice();
        forgetCalls();
        const held = holdList();
        await ask();
        await eventually(() => expect(listCalls()).toBe(1));

        held.fail();

        await eventually(() => expect(screen.getByTestId('tx-error')).toBeInTheDocument());
        await idle();
        expectNoNotice();
    });

    it('is not shown on a first load, running or done', async () => {
        const held = holdList();
        openPage();
        await eventually(() => expect(listCalls()).toBe(1));
        expect(screen.getByTestId('tx-loading')).toBeInTheDocument();
        expectNoNotice('while loading');

        held.answer();
        await eventually(() => expectRows(BEFORE));
        await idle();

        expectNoNotice();
    });

    it('is not shown on a current return, nor after a signal on the open page', async () => {
        await visitAndLeave();

        await openWith(BEFORE);
        expectUsable();
        expectNoNotice();
        commitSignal();
        requestPortfolioRefresh();
        await turns();

        expectNoNotice('the open page was not refreshed, and nothing failed');
    });

    it('is not shown while the refresh in background runs, nor after it succeeds', async () => {
        const held = await writtenSinceTheVisit();

        await returnToOldList();
        await turns();
        expectOld();
        expectNoNotice('while the refresh runs');

        held.answer();
        await eventually(() => expectRows(AFTER));
        await idle();
        expectNoNotice();
    });

    it.each([
        {
            what: 'a first load',
            reach: async () => {
                const held = holdList();
                openPage();
                await eventually(() => expect(listCalls()).toBe(1));
                return held;
            },
        },
        {
            what: '«Aggiorna» on a current list',
            reach: async () => {
                await openWith(BEFORE);
                forgetCalls();
                const held = holdList();
                await fireEvent.click(refreshButton());
                await eventually(() => expect(listCalls()).toBe(1));
                return held;
            },
        },
    ])('is not shown when $what fails: that is the error box', async ({reach}) => {
        const held = await reach();

        held.fail();

        await eventually(() => expect(screen.getByTestId('tx-error')).toBeInTheDocument());
        await idle();
        expectNoNotice();
    });
});

describe('the latest reload wins', () => {
    /** A refresh in background is in flight when a save reloads the page; the case ends the two in its own order. */
    async function twoReloads() {
        const older = await writtenSinceTheVisit(AFTER);
        const view = await returnToOldList();
        server.rows = AFTER_NEWER;
        const newer = holdList();
        commitSignal();
        SAVES[1].save();
        await eventually(() => expect(listCalls()).toBe(2));
        return {older, newer, view};
    }

    it('an older answer landing later is not applied', async () => {
        const {older, newer, view} = await twoReloads();

        newer.answer();
        await eventually(() => expectRows(AFTER_NEWER));
        older.answer();
        await idle();
        await turns();

        expectRows(AFTER_NEWER);
        expectUsable();
        expect(txStoreGet(NEWER.id)).toBeDefined();

        view.unmount();
        await turns();
        forgetCalls();
        await openWith(AFTER_NEWER);
        expectNothingAsked();
    });

    it('an older request failing while the newer one runs raises no standing warning', async () => {
        const {older, newer} = await twoReloads();

        older.fail();
        await turns(8);

        expect(screen.getByTestId('tx-list')).toBeInTheDocument();
        expectNoNotice('a request is still on the way');
        newer.answer();
        await eventually(() => expectRows(AFTER_NEWER));
        await idle();
        expectNoNotice();
    });

    it('an older request failing later changes nothing', async () => {
        const {older, newer} = await twoReloads();

        newer.answer();
        await eventually(() => expectRows(AFTER_NEWER));
        older.fail();
        await idle();
        await turns();

        expectRows(AFTER_NEWER);
        expectUsable();
        expect(screen.queryByTestId('tx-error')).toBeNull();
        expect(reloadFailures()).toEqual([]);
    });
});

describe('?highlight= on an old list', () => {
    const CHANGED = [FIRST, {...SECOND, description: 'server-102'}, PAIRED, LINKED, NEW];

    it.each([
        {what: 'a row that changed', id: 102, description: 'server-102'},
        {what: 'a row the write added', id: 105, description: 'fresh-105'},
    ])('waits for the fresh answer: $what', async ({id, description}) => {
        const held = await writtenSinceTheVisit(CHANGED);
        visitUrl(`?highlight=${id}`);
        await returnToOldList();
        // Longer than the sixty frames the page gives the table before it resolves a highlight.
        for (let index = 0; index < 70; index += 1) await frame();

        expect(form().open, 'nothing is opened from the old rows').toBe(false);
        expect(
            byIdCalls().filter((ids) => ids.includes(id)),
            'and nothing is asked by id',
        ).toEqual([]);

        held.answer();
        await eventually(() => expect(form().open).toBe(true));
        expect(form().items?.map((item) => [item.id, item.description])).toEqual([[id, description]]);
        expect(byIdCalls().filter((ids) => ids.includes(id))).toEqual([]);
    });

    it('after a failed refresh, reads the row by id instead of using the old one', async () => {
        const held = await writtenSinceTheVisit(CHANGED);
        visitUrl('?highlight=102');
        await returnToOldList();

        held.fail();

        await eventually(() => expect(form().open).toBe(true));
        expect(byIdCalls()).toContainEqual([102]);
        expect(form().items?.map((item) => [item.id, item.description])).toEqual([[102, 'server-102']]);
    });

    /** A pair written after the first visit. */
    const PAIR_OUT = row(110, {type: 'CASH_TRANSFER', cash: {code: 'EUR', amount: '-7.00'}, related_transaction_id: 111, partner_broker_id: 41, description: 'fresh-110'});
    const PAIR_IN = row(111, {type: 'CASH_TRANSFER', cash: {code: 'EUR', amount: '7.00'}, related_transaction_id: 110, partner_broker_id: 41, description: 'fresh-111'});

    it.each([
        {what: 'a row on its own', id: 105, after: AFTER, read: [105]},
        {what: 'a pair, with its partner', id: 110, after: [...AFTER, PAIR_OUT, PAIR_IN], read: [110, 111]},
    ])('a row the old list lacks: the store takes only what was just read, $what', async ({id, after, read}) => {
        const held = await writtenSinceTheVisit(after);
        txStoreSetAll([row(900)], []);
        visitUrl(`?highlight=${id}`);
        await returnToOldList();

        held.fail();
        await eventually(() => expect(form().open).toBe(true));
        await idle();

        expect(storeIds()).toEqual(read);
        expect(form().items?.map((item) => item.id)).toEqual(read);
        expect(byIdCalls()).toEqual(read.map((asked) => [asked]));
        expect(form().canEdit).toBe(false);
    });

    /** The refresh in background failed, and `?highlight=` opened row 102 on the list known old. */
    async function viewOnOldList() {
        const held = await writtenSinceTheVisit([{...FIRST, description: 'server-101'}, {...SECOND, description: 'server-102'}, PAIRED, LINKED, NEW]);
        visitUrl('?highlight=102');
        await returnToOldList();
        held.fail();
        await eventually(() => expect(form().open).toBe(true));
        await idle();
    }

    it('after a failed refresh, the view offers no edit', async () => {
        await viewOnOldList();

        expectOld();
        expect(form().items?.map((item) => item.id)).toEqual([102]);
        expect(form().canEdit).toBe(false);
    });

    it('after a refresh that succeeds, the view of the same row offers edit', async () => {
        const held = await writtenSinceTheVisit(CHANGED);
        visitUrl('?highlight=102');
        await returnToOldList();

        held.answer();
        await eventually(() => expect(form().open).toBe(true));
        await idle();

        expectUsable();
        expect(form().items?.map((item) => item.id)).toEqual([102]);
        expect(form().canEdit).toBe(true);
    });

    it('a view left open offers edit once «Aggiorna» has refreshed the old list', async () => {
        await viewOnOldList();
        expect(form().canEdit, 'precondition: no edit on the old list').toBe(false);

        await fireEvent.click(refreshButton());

        await eventually(() => expectRows([FIRST, SECOND, PAIRED, LINKED, NEW]));
        await idle();
        expectUsable();
        expect(form().open).toBe(true);
        expect(form().items?.map((item) => item.id)).toEqual([102]);
        expect(form().canEdit).toBe(true);
    });

    it('«Open» in that view asks the transaction by id instead of using the old row', async () => {
        await viewOnOldList();
        expect(byIdCalls(), 'precondition: row 101 was not asked yet').not.toContainEqual([101]);

        await form().onOpenTransaction!(101);

        await eventually(() => expect(form().items?.map((item) => [item.id, item.description])).toEqual([[101, 'server-101']]));
        expect(byIdCalls()).toContainEqual([101]);
        expect(form().canEdit).toBe(false);
    });
});

describe('a page left before the answer lands', () => {
    it.each([
        {what: 'fails', end: (held: Gate) => held.fail()},
        {what: 'succeeds', end: (held: Gate) => held.answer()},
    ])('raises nothing when the request $what', async ({end}) => {
        const held = await writtenSinceTheVisit();
        const view = await returnToOldList();
        view.unmount();

        end(held);
        await turns(8);

        expect(boundary.notify).not.toHaveBeenCalled();
        expect(boundary.invalidate).not.toHaveBeenCalled();
    });

    it('a good answer landing later leaves the transaction store alone, and is kept for the next visit', async () => {
        const held = await writtenSinceTheVisit();
        const view = await returnToOldList();
        view.unmount();
        // Another table is on screen now, and the store is its own.
        txStoreSetAll([row(900)], []);

        held.answer();
        await eventually(() => expect(boundary.events, 'the answer was read to its end').toHaveBeenCalledTimes(1));
        await turns(8);

        expect(txStoreGet(900)).toBeDefined();
        expect(txStoreGet(NEW.id)).toBeUndefined();
        forgetCalls();
        await openWith(AFTER);
        expectNothingAsked();
    });
});

describe('ten minutes from the request', () => {
    const T0 = new Date('2026-12-09T10:00:00.000Z').getTime();
    const TEN_MINUTES = 600_000;
    /** Just past the ten minutes. */
    const PAST = T0 + TEN_MINUTES + 1;

    beforeEach(() => {
        vi.useFakeTimers({toFake: ['Date']});
        vi.setSystemTime(T0);
    });

    afterEach(() => {
        vi.useRealTimers();
    });

    it('a return one millisecond past them draws the held rows locked, reads again, and frees the new ones', async () => {
        await visitAndLeave();
        vi.setSystemTime(PAST);
        server.rows = AFTER;
        const held = holdList();

        await returnToOldList();
        await turns();

        expectOld();
        expect(screen.queryByTestId('tx-loading'), 'rows to show: no loading box').toBeNull();
        expect(root()).toHaveAttribute('data-busy', 'true');
        expect(screen.getByTestId('tx-list')).toHaveAttribute('data-stale', 'true');
        expect(txStoreGetAll(), 'the editors read nothing from rows known old').toEqual([]);

        held.answer();
        await eventually(() => expectRows(AFTER));
        await idle();

        expectUsable();
        expect(screen.getByTestId('tx-list')).toHaveAttribute('data-stale', 'false');
        expect(listCalls()).toBe(1);
        expect(txStoreGet(NEW.id)).toBeDefined();
        expect(reloadFailures()).toEqual([]);
    });

    it('a return after exactly ten minutes asks nothing and leaves the rows usable', async () => {
        await visitAndLeave();
        vi.setSystemTime(T0 + TEN_MINUTES);

        await openWith(BEFORE);
        await turns();

        expectNothingAsked();
        expect(screen.queryByTestId('tx-loading')).toBeNull();
        expect(screen.getByTestId('tx-list')).toHaveAttribute('data-stale', 'false');
        expectUsable();
        expectNoNotice();
    });

    it('a page that stays open does not ask again when the ten minutes pass: time moves nothing by itself', async () => {
        await openWith(BEFORE);
        forgetCalls();

        vi.setSystemTime(PAST + TEN_MINUTES);
        await turns(8);

        expectNothingAsked();
        expectUsable();
        expectNoNotice();
    });

    it('a refresh that fails past the ten minutes keeps the rows locked and says so, as after a write', async () => {
        await visitAndLeave();
        vi.setSystemTime(PAST);
        const held = holdList();
        await returnToOldList();

        held.fail();
        await idle();
        await turns();

        expectRows(BEFORE);
        expectOld();
        expectNotice();
        expect(reloadFailures()).toHaveLength(1);
    });

    it('the refreshed list is current for ten minutes from the request that read it', async () => {
        await visitAndLeave();
        vi.setSystemTime(PAST);
        server.rows = AFTER;
        const held = holdList();
        const first = await returnToOldList();
        held.answer();
        await eventually(() => expectRows(AFTER));
        await idle();
        first.unmount();
        await turns();

        vi.setSystemTime(PAST + TEN_MINUTES);
        forgetCalls();
        const within = await openWith(AFTER);
        await turns();
        expectNothingAsked();
        expect(screen.getByTestId('tx-list')).toHaveAttribute('data-stale', 'false');
        within.unmount();
        await turns();

        vi.setSystemTime(PAST + TEN_MINUTES + 1);
        holdList();
        openPage();
        await eventually(() => expectRows(AFTER));
        await eventually(() => expect(listCalls(), 'ten minutes and a millisecond after the refresh: asked again').toBe(1));
        expectOld();
    });

    it('a return after a write, inside the ten minutes, is old too (a guard of what stays)', async () => {
        await visitAndLeave();
        vi.setSystemTime(T0 + 60_000);
        commitSignal();
        server.rows = AFTER;
        holdList();

        await returnToOldList();

        expectOld();
    });
});

// ---------------------------------------------------------------------------
// BRK-2: a Broker list that could not be read
// ---------------------------------------------------------------------------

describe('a Broker list that could not be read', () => {
    const brokerList = () => vi.mocked(zodiosApi.list_brokers_api_v1_brokers_get);
    let answered: ReturnType<ReturnType<typeof brokerList>['getMockImplementation']>;

    beforeEach(() => {
        answered = brokerList().getMockImplementation();
        brokerList().mockImplementation(async () => {
            throw new Error('server-down');
        });
    });

    afterEach(() => {
        brokerList().mockImplementation(answered!);
    });

    const notice = () => screen.findByTestId('broker-list-failed', undefined, {timeout: 3_000});

    it('is said above the rows, which may be incomplete', async () => {
        await openWith(BEFORE);
        const box = await notice();
        expect(box).toHaveAttribute('data-incomplete', 'true');
        expect(screen.getByTestId('tx-list')).not.toContainElement(box);
    });

    it('«Retry» reads the list again and the notice goes', async () => {
        await openWith(BEFORE);
        await notice();
        brokerList().mockImplementation(answered!);
        await fireEvent.click(screen.getByTestId('broker-list-retry'));
        await eventually(() => expect(screen.queryByTestId('broker-list-failed')).toBeNull());
    });
});
