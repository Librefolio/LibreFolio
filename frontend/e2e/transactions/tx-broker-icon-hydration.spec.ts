/**
 * C3 — a broker's icon on the Transactions page never asks `GET /api/v1/brokers/{id}`: it waits for
 * the broker list (`GET /api/v1/brokers?include_inaccessible=true`), which answers for every broker,
 * and the page sends that list request once (`brokerStore.ts` › `ensureBrokerIconFieldsLoaded`, pinned
 * at store level by `brokerStoreIconHydration.test.ts`).
 *
 * The user-reported defect: with the Transactions page open, 40–60 requests a second of
 * `GET /api/v1/brokers/1`, for a broker with none of `icon_url`, `portal_url`,
 * `default_import_plugin`. Each broker badge re-ran its icon effect at every broker-store bump, the
 * store read "no icon field" as "not hydrated yet", and merging the answer bumped the store again. A
 * first fix asked by id at most once per broker per cache generation; the contract now is that the
 * list is the whole answer (testlist 02/12), so a by-id request is never made, for any broker.
 *
 * E1: an owned broker created with a name and an opening date only, and one owned DEPOSIT on it.
 *     Once the page has settled and the list's answer has arrived, the broker has been asked by id
 *     zero times, and the list once — and still so after a second round trip of the page.
 * E2: the same for an owned broker that has a `portal_url` (the cache already holds an icon field, so
 *     the icon does not even wait): zero by-id requests, the list once.
 * Each test ends on the control of its own witnesses: a by-id GET sent by hand from the same document
 * is seen by both, so a zero above is a reading of a witness that works, not of a deaf one.
 *
 * The second round trip is the Refresh button, the one control on this page that re-queries the
 * transaction list (filtering, sorting and paging are client-side, W28). While it works the page
 * shows its loading state instead of the table, so the table and its badges are mounted anew; it
 * also clears the URL filters, so the owned row is brought back through the broker column filter,
 * client-side, which mounts the badge once more. Neither step touches the broker cache: the cache
 * generation is the same, so the list is not asked again and no badge asks anything.
 *
 * Counting. `page.on('request')` counts what reached the network for the exact by-id path. It cannot
 * say *when* to look, and a zero read too early is a bet: a badge that would ask by id does so once
 * the list has answered (the store bumps, the effect re-runs), so "the badge is visible" alone can
 * come before that request. The page therefore also keeps its own ledgers of those XHRs (`sent`,
 * `answered`), installed before the app boots — one for the by-id path, one for the list — and each
 * check is taken once the badge is on screen, the list has been asked and every list request has its
 * answer, and any by-id request that left has its answer too. The app's reaction to an answer — merge,
 * version bump, effect, next request — runs in microtasks, so a ledger read from any later task sees
 * its whole outcome. The network counter is then brought level with the ledger (request interception,
 * on for the onboarding view below, can deliver it later than the page reports) and asserted.
 *
 * Owned data: each test creates its broker (unique name) and its DEPOSIT, and deletes exactly those
 * ids in its own cleanup — after leaving the page, so a looping page has stopped asking first.
 *
 * The transactions-page guide is not under test, and its coachmark can sit over the controls
 * clicked here, so the page gets a terminal onboarding view (the `tx-import-flow.spec.ts` pattern):
 * page-scoped, it never writes TEST_USER's onboarding rows.
 *
 * Key data-testids used:
 *   transactions-page [data-busy]            — the page's own "every load wave is in"
 *   tr[data-row-id="tx-{id}"]                — the owned DEPOSIT row
 *   broker-badge-{brokerId}                  — the owned broker's badge in that row
 *   tx-refresh-button                        — re-queries the list, remounts the table
 *   col-filter-trigger-broker / column-filter / filter-enum-search / filter-enum-option-{brokerId}
 */

import {expect, test as base, type Locator, type Page} from '../fixtures/playwright';
import {login, navigateTo} from '../fixtures/auth-helpers';
import {waitForSettled} from '../fixtures/app-events';
import {TEST_USER} from '../fixtures/test-users';
import {uniqueSuffix} from '../fixtures/unique';

const API = '/api/v1';
const TEST_PORT = process.env.TEST_PORT || '6041';
const UI_TIMEOUT = 10_000;

const TERMINAL_ONBOARDING_AT = '2026-01-01T00:00:00Z';
const TERMINAL_ONBOARDING_FLOW_STEPS = [
    {flow: 'welcome', steps: []},
    {
        flow: 'intro_tour',
        steps: ['intro.scene', 'intro.navigation', 'intro.dashboard', 'intro.transactions_nav', 'intro.brokers_nav', 'intro.fx_nav', 'intro.assets_nav', 'intro.tools_nav', 'intro.settings_nav'],
    },
    {flow: 'transactions_page_guide', steps: ['transactions.page.overview', 'transactions.page.add', 'transactions.page.import', 'transactions.page.columns']},
    {flow: 'transaction_create_guide', steps: ['transaction.create.basics', 'transaction.create.amounts', 'transaction.create.details', 'transaction.create.save']},
    {flow: 'transaction_bulk_guide', steps: ['transaction.bulk.workspace', 'transaction.bulk.validation', 'transaction.bulk.selection', 'transaction.bulk.save']},
    {flow: 'import_guide', steps: ['import.upload', 'import.select', 'import.analyze', 'import.assets', 'import.fix', 'import.duplicates', 'import.review', 'import.bulk']},
    {flow: 'broker_page_guide', steps: ['broker.page.overview', 'broker.page.currency', 'broker.page.views', 'broker.page.add']},
    {flow: 'broker_guide', steps: ['broker.overview', 'broker.plugin', 'broker.icon']},
    {flow: 'broker_detail_guide', steps: ['broker.detail.header', 'broker.detail.overview', 'broker.detail.positions', 'broker.detail.allocation', 'broker.detail.transactions', 'broker.detail.info']},
    {flow: 'fx_page_guide', steps: ['fx.page.overview', 'fx.page.filters', 'fx.page.sync', 'fx.page.add']},
    {flow: 'fx_guide', steps: ['fx.currencies', 'fx.providers']},
    {flow: 'fx_detail_guide', steps: ['fx.detail.header', 'fx.detail.provider', 'fx.detail.chart', 'fx.detail.editor']},
    {flow: 'asset_page_guide', steps: ['asset.page.overview', 'asset.page.filters', 'asset.page.sync', 'asset.page.add']},
    {flow: 'asset_guide', steps: ['asset.search', 'asset.identity', 'asset.provider']},
    {flow: 'asset_detail_guide', steps: ['asset.detail.header', 'asset.detail.chart', 'asset.detail.editor', 'asset.detail.metadata', 'asset.detail.risk']},
] as const;
const TERMINAL_ONBOARDING_PROGRESS = {
    flows: TERMINAL_ONBOARDING_FLOW_STEPS.map(({flow, steps}) => ({
        flow,
        status: 'completed',
        version: 1,
        current_version: 1,
        update_available: false,
        created_at: TERMINAL_ONBOARDING_AT,
        updated_at: TERMINAL_ONBOARDING_AT,
        completed_at: TERMINAL_ONBOARDING_AT,
        ...(steps.length > 0
            ? {
                  steps: steps.map((stepId) => ({
                      step_id: stepId,
                      status: 'completed',
                      version: 1,
                      current_version: 1,
                      update_available: false,
                      created_at: TERMINAL_ONBOARDING_AT,
                      updated_at: TERMINAL_ONBOARDING_AT,
                      completed_at: TERMINAL_ONBOARDING_AT,
                  })),
              }
            : {}),
    })),
} as const;

type HttpResponse = {ok(): boolean; status(): number; text(): Promise<string>; json(): Promise<unknown>};

type Owned = {suffix: string; brokerIds: number[]; transactionIds: number[]};

/** The page's own account of one kind of request (`performance.now()` stamps). */
type Ledger = {sent: number; answered: number; sentAt: number[]; answeredAt: number[]};
/** `byId`: the GETs of `/brokers/{id}` for the owned broker; `list`: the GETs of the broker list with its inaccessible brokers. */
type Ledgers = {byId: Ledger; list: Ledger};

type OwnedBroker = {
    brokerId: number;
    name: string;
    transactionId: number;
    /** `page.on('request')`: every GET of the exact by-id path that reached the network. */
    networkRequests: string[];
};

type IconFields = {icon_url?: string; portal_url?: string; default_import_plugin?: string};

async function jsonFrom<T>(response: HttpResponse, purpose: string): Promise<T> {
    expect(response.ok(), `${purpose}: HTTP ${response.status()} ${await response.text()}`).toBeTruthy();
    return (await response.json()) as T;
}

/** Installed before login, so the app's very first onboarding read already sees a terminal state. */
async function installTerminalOnboardingProgress(page: Page): Promise<void> {
    await page.route(
        (url) => url.pathname === `${API}/settings/onboarding` && url.search === '',
        async (route) => {
            if (route.request().method() !== 'GET') {
                await route.continue();
                return;
            }
            await route.fulfill({status: 200, contentType: 'application/json', json: TERMINAL_ONBOARDING_PROGRESS});
        },
    );
}

/**
 * Keep, inside the page, two ledgers of XHR GETs: `byId` for the exact by-id path (any query), `list`
 * for the broker list path asked with `include_inaccessible=true` — the brokerStore's loader. `sent`
 * when the app sends one, `answered` when its answer has arrived — `readyState` DONE, success or
 * error, which fires before the `load`/`loadend` handlers through which the app receives it. Applies
 * from the next navigation on, before any app script runs. The app's HTTP client is axios, whose
 * browser adapter is XHR.
 */
async function installBrokerLedgers(page: Page, byIdPath: string): Promise<void> {
    await page.addInitScript(
        ({byIdPath, listPath}: {byIdPath: string; listPath: string}) => {
            const fresh = () => ({sent: 0, answered: 0, sentAt: [] as number[], answeredAt: [] as number[]});
            const ledgers = {byId: fresh(), list: fresh()};
            (window as unknown as {__lfBrokerLedgers: typeof ledgers}).__lfBrokerLedgers = ledgers;
            const tracked = new WeakMap<XMLHttpRequest, keyof typeof ledgers>();
            const open = XMLHttpRequest.prototype.open as (this: XMLHttpRequest, ...args: unknown[]) => void;
            const send = XMLHttpRequest.prototype.send;
            XMLHttpRequest.prototype.open = function (this: XMLHttpRequest, ...args: unknown[]) {
                const [method, url] = args as [string, string | URL];
                const target = new URL(String(url), location.href);
                tracked.delete(this);
                if (String(method).toUpperCase() === 'GET') {
                    if (target.pathname === byIdPath) tracked.set(this, 'byId');
                    else if (target.pathname === listPath && target.searchParams.get('include_inaccessible') === 'true') tracked.set(this, 'list');
                }
                return open.apply(this, args);
            } as typeof XMLHttpRequest.prototype.open;
            XMLHttpRequest.prototype.send = function (this: XMLHttpRequest, body?: Document | XMLHttpRequestBodyInit | null) {
                const kind = tracked.get(this);
                if (kind) {
                    const ledger = ledgers[kind];
                    ledger.sent += 1;
                    ledger.sentAt.push(performance.now());
                    const onReadyStateChange = () => {
                        if (this.readyState !== XMLHttpRequest.DONE) return;
                        this.removeEventListener('readystatechange', onReadyStateChange);
                        ledger.answered += 1;
                        ledger.answeredAt.push(performance.now());
                    };
                    this.addEventListener('readystatechange', onReadyStateChange);
                }
                return send.call(this, body);
            };
        },
        {byIdPath, listPath: `${API}/brokers`},
    );
}

async function readLedgers(page: Page): Promise<Ledgers> {
    return page.evaluate(() => {
        const ledgers = (window as unknown as {__lfBrokerLedgers?: Record<'byId' | 'list', {sent: number; answered: number; sentAt: number[]; answeredAt: number[]}>}).__lfBrokerLedgers;
        if (!ledgers) throw new Error('the broker request ledgers are not installed in this document');
        const copy = (ledger: {sent: number; answered: number; sentAt: number[]; answeredAt: number[]}) => ({sent: ledger.sent, answered: ledger.answered, sentAt: [...ledger.sentAt], answeredAt: [...ledger.answeredAt]});
        return {byId: copy(ledgers.byId), list: copy(ledgers.list)};
    });
}

/**
 * The page has done all it will do about this broker for now. Called once the badge is on screen
 * (its mount is over). The list must have been asked — the page's own load asks it, and a badge
 * without icon fields waits for it — and every list request must have its answer: a badge that would
 * ask by id does so in the microtasks that follow that answer. Then, if a by-id request left, its
 * answer too, so a loop paced by the network shows its second request. The ledgers are then read from
 * a later task, so the app's reaction to the last answer is complete. Never "nothing sent yet, so
 * done": the zero below is read after the answer that would have caused a request.
 */
async function hydrationSettled(page: Page): Promise<void> {
    await page.waitForFunction(
        () => {
            const list = (window as unknown as {__lfBrokerLedgers?: {list: {sent: number; answered: number}}}).__lfBrokerLedgers?.list;
            return !!list && list.sent >= 1 && list.answered >= list.sent;
        },
        undefined,
        {timeout: UI_TIMEOUT},
    );
    await page.waitForFunction(
        () => {
            const byId = (window as unknown as {__lfBrokerLedgers?: {byId: {sent: number; answered: number}}}).__lfBrokerLedgers?.byId;
            return !!byId && byId.answered >= byId.sent;
        },
        undefined,
        {timeout: UI_TIMEOUT},
    );
}

/** The network count for the by-id path, once it has caught up with every request the page reports having sent. */
async function brokerRequestsSoFar(page: Page, broker: OwnedBroker): Promise<{network: number; ledgers: Ledgers}> {
    const ledgers = await readLedgers(page);
    await expect.poll(() => broker.networkRequests.length, {message: `the network witness catches up with the page ledger (sent ${ledgers.byId.sent})`, timeout: UI_TIMEOUT}).toBeGreaterThanOrEqual(ledgers.byId.sent);
    return {network: broker.networkRequests.length, ledgers};
}

/**
 * The failure message. When by-id requests exist it also says when the first left against the list's
 * answer, and when a second left against the first answer — a loop paced by the network.
 */
function describeCount(moment: string, broker: OwnedBroker, seen: {network: number; ledgers: Ledgers}): string {
    const {byId, list} = seen.ledgers;
    let text = `GET ${API}/brokers/${broker.brokerId} ${moment}: ${seen.network} on the network (page ledger: sent ${byId.sent}, answered ${byId.answered}); the broker list: sent ${list.sent}, answered ${list.answered}`;
    if (byId.sentAt.length >= 1 && list.answeredAt.length >= 1) text += `; the 1st by-id request left ${(byId.sentAt[0] - list.answeredAt[0]).toFixed(1)} ms after the list's answer`;
    if (byId.sentAt.length >= 2 && byId.answeredAt.length >= 1) text += `; the 2nd left ${(byId.sentAt[1] - byId.answeredAt[0]).toFixed(1)} ms after the 1st answer, whose round trip took ${(byId.answeredAt[0] - byId.sentAt[0]).toFixed(1)} ms`;
    return text;
}

/** No by-id request, and the list asked exactly once: the contract, read at one checkpoint. */
async function expectListOnly(page: Page, broker: OwnedBroker, moment: string): Promise<void> {
    await hydrationSettled(page);
    const seen = await brokerRequestsSoFar(page, broker);
    expect(seen.network, describeCount(moment, broker, seen)).toBe(0);
    expect(seen.ledgers.byId.sent, describeCount(moment, broker, seen)).toBe(0);
    expect(seen.ledgers.list.sent, `the page asks the broker list once, the icon shares it: ${describeCount(moment, broker, seen)}`).toBe(1);
}

/**
 * Control of the witnesses: a by-id GET sent by hand from this very document, as the app would send it
 * (XHR, same origin, the session cookie), is counted once by the page ledger and once on the network.
 * Taken last, after every zero: it changes nothing in the app, it only proves the zeros were readable.
 */
async function expectWitnessesSeeAByIdRequest(page: Page, broker: OwnedBroker): Promise<void> {
    const before = await readLedgers(page);
    const networkBefore = broker.networkRequests.length;
    const status = await page.evaluate(
        (path: string) =>
            new Promise<number>((resolve, reject) => {
                const request = new XMLHttpRequest();
                request.open('GET', path);
                request.onloadend = () => resolve(request.status);
                request.onerror = () => reject(new Error(`GET ${path} failed`));
                request.send();
            }),
        `${API}/brokers/${broker.brokerId}`,
    );
    expect(status, 'control: the by-id request sent by hand is answered').toBe(200);
    const after = await readLedgers(page);
    expect(after.byId.sent - before.byId.sent, 'control: the page ledger counts a by-id request').toBe(1);
    await expect.poll(() => broker.networkRequests.length - networkBefore, {message: 'control: the network witness counts a by-id request', timeout: UI_TIMEOUT}).toBe(1);
}

/** Create an owned broker with only the given icon fields, and one owned DEPOSIT on it; arm both witnesses for its by-id path. */
async function ownBrokerWithDeposit(page: Page, owned: Owned, label: string, iconFields: IconFields): Promise<OwnedBroker> {
    const name = `C3 ${label} ${owned.suffix}`;
    const created = await jsonFrom<{results: Array<{broker_id: number | null; name: string; success: boolean}>}>(await page.request.post(`${API}/brokers`, {data: [{name, opened_at: '2020-01-01', ...iconFields}]}), 'create owned broker');
    const broker = created.results.find((item) => item.name === name);
    if (!broker?.success || typeof broker.broker_id !== 'number') throw new Error(`Broker creation failed: ${JSON.stringify(created)}`);
    owned.brokerIds.push(broker.broker_id);
    const brokerId = broker.broker_id;

    // Verify the precondition instead of inferring it from the payload: exactly these icon fields, the others null.
    const detail = await jsonFrom<Record<string, unknown>>(await page.request.get(`${API}/brokers/${brokerId}`), 'read owned broker');
    expect(detail, 'the owned broker carries exactly the icon fields this test gave it').toMatchObject({id: brokerId, icon_url: null, portal_url: null, default_import_plugin: null, ...iconFields});

    const description = `C3 deposit ${label} ${owned.suffix}`;
    const committed = await jsonFrom<{committed: boolean; issues?: unknown; results: Array<{operation: string; ids: number[]}>}>(
        await page.request.post(`${API}/transactions/commit`, {data: {creates: [{broker_id: brokerId, type: 'DEPOSIT', date: '2024-01-02', cash: {code: 'EUR', amount: '100'}, description}]}}),
        'commit owned DEPOSIT',
    );
    expect(committed.committed, `owned DEPOSIT rolled back: ${JSON.stringify(committed.issues ?? [])}`).toBe(true);
    const ids = committed.results.filter((result) => result.operation === 'create').flatMap((result) => result.ids);
    owned.transactionIds.push(...ids);
    expect(ids, 'the commit created exactly the one owned DEPOSIT').toHaveLength(1);

    // Both witnesses are armed before the page that renders the badge is opened. The test's own read
    // above went through `page.request`, outside the page: neither witness sees it.
    const byIdPath = `${API}/brokers/${brokerId}`;
    const networkRequests: string[] = [];
    page.on('request', (request) => {
        if (request.method() === 'GET' && new URL(request.url()).pathname === byIdPath) networkRequests.push(request.url());
    });
    await installBrokerLedgers(page, byIdPath);
    return {brokerId, name, transactionId: ids[0], networkRequests};
}

async function cleanupOwned(page: Page, owned: Owned): Promise<void> {
    const failures: string[] = [];
    const attempt = async (label: string, action: () => Promise<void>) => {
        try {
            await action();
        } catch (error) {
            failures.push(`${label}: ${String(error)}`);
        }
    };
    // Leave the page first: a page that is still asking stops only when it is gone.
    await attempt('leave the page', async () => {
        await page.goto('about:blank');
    });
    if (owned.transactionIds.length > 0) {
        await attempt(`transactions ${owned.transactionIds.join(', ')}`, async () => {
            const result = await jsonFrom<{committed: boolean}>(await page.request.post(`${API}/transactions/commit`, {data: {creates: [], updates: [], deletes: owned.transactionIds}}), 'delete owned DEPOSIT');
            expect(result.committed).toBe(true);
        });
    }
    for (const brokerId of owned.brokerIds) {
        await attempt(`broker ${brokerId}`, async () => {
            const result = await jsonFrom<{results: Array<{id: number; success: boolean}>}>(await page.request.delete(`${API}/brokers?ids=${brokerId}&force=true`), 'delete owned broker');
            expect(result.results.find((item) => item.id === brokerId)?.success).toBe(true);
        });
    }
    expect(failures, 'every cleanup operation is scoped to ids this test created').toEqual([]);
}

const test = base.extend<{owned: Owned}>({
    owned: async ({page}, use, testInfo) => {
        const baseURL = testInfo.project.use.baseURL;
        if (!baseURL || new URL(baseURL).port !== TEST_PORT || !['localhost', '127.0.0.1'].includes(new URL(baseURL).hostname)) {
            throw new Error(`C3 broker icon hydration checks may only use the shared local test backend on port ${TEST_PORT}`);
        }
        const owned: Owned = {suffix: `w${testInfo.workerIndex}-${uniqueSuffix()}`, brokerIds: [], transactionIds: []};
        try {
            await installTerminalOnboardingProgress(page);
            await login(page, TEST_USER);
            await use(owned);
        } finally {
            await cleanupOwned(page, owned);
        }
    },
});

test.setTimeout(60_000);

/** The owned broker's badge inside the owned DEPOSIT row. */
function ownedBadge(page: Page, broker: OwnedBroker): Locator {
    return page.getByTestId('tx-table').locator(`tr[data-row-id="tx-${broker.transactionId}"]`).getByTestId(`broker-badge-${broker.brokerId}`);
}

/** First round trip: the page opened on the owned broker's rows, settled, the owned badge on screen. */
async function openTransactionsFilteredTo(page: Page, broker: OwnedBroker): Promise<void> {
    await navigateTo(page, `/transactions?broker_id=${broker.brokerId}`);
    const transactionsPage = page.getByTestId('transactions-page');
    await expect(transactionsPage).toBeVisible({timeout: UI_TIMEOUT});
    await waitForSettled(transactionsPage);
    await expect(ownedBadge(page, broker)).toBeVisible({timeout: UI_TIMEOUT});
}

/**
 * Second round trip, without leaving the page: Refresh re-queries the transaction list — waited on
 * by its own response — and remounts the table; then the broker column filter, client-side, brings
 * the owned row back, and its badge is mounted anew. Ends with the popover closed and the badge on
 * screen.
 */
async function refreshAndRefilter(page: Page, broker: OwnedBroker): Promise<void> {
    const transactionsPage = page.getByTestId('transactions-page');
    const refresh = page.getByTestId('tx-refresh-button');
    await expect(refresh).toBeEnabled({timeout: UI_TIMEOUT});
    const [listResponse] = await Promise.all([
        page.waitForResponse(
            (response) => {
                const url = new URL(response.url());
                return response.request().method() === 'GET' && url.pathname === `${API}/transactions` && url.search === '';
            },
            {timeout: UI_TIMEOUT},
        ),
        refresh.click(),
    ]);
    expect(listResponse.ok(), `transaction list re-query: HTTP ${listResponse.status()}`).toBeTruthy();
    await waitForSettled(transactionsPage);

    const trigger = page.getByTestId('col-filter-trigger-broker');
    await trigger.click();
    const popover = page.getByTestId('column-filter');
    await expect(popover).toHaveAttribute('data-filter-type', 'enum');
    await popover.getByTestId('filter-enum-search').fill(broker.name);
    const option = popover.getByTestId(`filter-enum-option-${broker.brokerId}`);
    await option.click();
    await expect(option).toHaveAttribute('data-checked', 'true');
    // The popover has no Escape handler: its own trigger toggles it closed.
    await trigger.click();
    await expect(popover).toBeHidden();
    await expect(ownedBadge(page, broker)).toBeVisible({timeout: UI_TIMEOUT});
}

test.describe('Transactions page — broker icon hydration (C3)', () => {
    test('E1: a broker without icon fields is never asked by id: the icon waits for the list, asked once — after the first load and after a second round trip of the page', async ({page, owned}) => {
        const broker = await ownBrokerWithDeposit(page, owned, 'no-icons', {});

        await openTransactionsFilteredTo(page, broker);
        await expectListOnly(page, broker, 'after the first load');

        await refreshAndRefilter(page, broker);
        await expectListOnly(page, broker, 'after a second round trip');

        await expectWitnessesSeeAByIdRequest(page, broker);
    });

    test('E2: a broker with a portal_url is never asked by id either — after the first load and after a second round trip of the page', async ({page, owned, baseURL}) => {
        // A portal on the lane's own origin: its favicon candidate never leaves the machine.
        const broker = await ownBrokerWithDeposit(page, owned, 'portal', {portal_url: `${baseURL}/e2e-c3-broker-portal`});

        // The visible badge is the presence barrier: a request, if any, is sent while it mounts or once the list answers.
        await openTransactionsFilteredTo(page, broker);
        await expectListOnly(page, broker, 'after the first load');

        await refreshAndRefilter(page, broker);
        await expectListOnly(page, broker, 'after a second round trip');

        await expectWitnessesSeeAByIdRequest(page, broker);
    });
});
