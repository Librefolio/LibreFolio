import type {Route} from '@playwright/test';
import {expect, test as base, type Locator, type Page, type Request} from '../fixtures/playwright';
import {login, navigateTo} from '../fixtures/auth-helpers';
import {eventSeq, waitForEvent, waitForSettled} from '../fixtures/app-events';
import {createOwnedBroker, deleteDisposableUser, registerDisposableUser, skipDueFlowsExcept, type DisposableUser} from '../fixtures/onboarding-accounts';
import {TEST_USER} from '../fixtures/test-users';
import {uniqueSuffix} from '../fixtures/unique';
import {t} from '../fixtures/i18n-data';
import {pageLanguage} from '../fixtures/sync-overwrite';

/** A disposable account, and the ids of the brokers it created that are still the teardown's to delete. */
type DisposableOwner = {user: DisposableUser; brokerIds: number[]};

/**
 * The tests that create brokers do it as an account of their own.
 *
 * A broker `TEST_USER` creates is listed by every later spec that reads `TEST_USER`'s brokers, for the rest of the
 * run. So `owner` registers a disposable account and signs the page in past onboarding: every guide is skipped over
 * the API, for this account only, so none takes over the broker page. The teardown runs after a red or a timeout too.
 * It deletes by id the brokers the test recorded, then the account. Deleting the account also deletes every broker it
 * was the last owner of, so a broker whose id the test never got to record does not survive either.
 */
const test = base.extend<{owner: DisposableOwner}>({
    owner: async ({page, request}, use) => {
        const user = await registerDisposableUser(request, 'brokers');
        const owner: DisposableOwner = {user, brokerIds: []};
        try {
            await login(page, user);
            await skipDueFlowsExcept(page, []);
            await use(owner);
        } finally {
            await deleteDisposableUser(request, user, owner.brokerIds);
        }
    },
});

/**
 * The broker the modal has just created, named by its `broker.created` event, recorded for the teardown. `since` is
 * the event counter read before the submit: the ring is retained, so reading it once the modal has closed misses nothing.
 */
async function recordCreatedBroker(page: Page, owner: DisposableOwner, since: number): Promise<number> {
    const created = await waitForEvent(page, 'broker.created', {since});
    const brokerId = created.detail?.brokerId;
    if (typeof brokerId !== 'number') throw new Error(`broker.created carries no broker id: ${JSON.stringify(created.detail)}`);
    owner.brokerIds.push(brokerId);
    return brokerId;
}

/** The broker `TEST_USER` owns in the seed (backend/test_scripts/test_db/populate_mock_data.py, populate_brokers). */
const SEEDED_OWNED_BROKER = 'Interactive Brokers';

/**
 * Open the broker list, wait for the card of `SEEDED_OWNED_BROKER`, and return that broker's id.
 *
 * The read-only card tests act on this card, by id. "The first card" is whichever broker sorts first at that moment,
 * possibly a neighbour's that is about to be deleted. And a card count read once can come back 0 while the list is
 * still loading, and the tests then passed without opening anything.
 */
async function openSeededOwnedCard(page: Page): Promise<number> {
    const response = await page.request.get('/api/v1/brokers');
    expect(response.ok(), `list ${TEST_USER.username}'s brokers: HTTP ${response.status()}`).toBe(true);
    const {items} = (await response.json()) as {items: Array<{id: number; name: string}>};
    const broker = items.find((item) => item.name === SEEDED_OWNED_BROKER);
    if (!broker) throw new Error(`"${SEEDED_OWNED_BROKER}" is not among ${TEST_USER.username}'s brokers: it is seeded by backend/test_scripts/test_db/populate_mock_data.py (populate_brokers)`);
    await navigateTo(page, '/brokers');
    await waitForSettled(page.getByTestId('brokers-page'));
    await expect(page.getByTestId(`broker-card-${broker.id}`)).toBeVisible();
    return broker.id;
}

const REPORT_PATH = '/api/v1/portfolio/report';
const API = '/api/v1';
const BROKERS_PATH = `${API}/brokers`;
/** One broker asked by id (`GET /api/v1/brokers/{id}`): what a broker icon must never send (85). */
const BY_ID_PATH = /^\/api\/v1\/brokers\/\d+$/;
/** The API client's console line for a by-id 404 (`apiErrorConsole.ts`, written at `client_log_level` debug only). */
const BY_ID_404_LINE = /404 GET \/api\/v1\/brokers\/\d+/;
/** A page load, or a round trip to the backend (the report is computed on the spot). A deadline, never a delay. */
const ROUND_TRIP_MS = 30_000;
/** The sign-in, a full page load and a held round trip, with room for one deadline that runs out on a red. */
const REFRESH_TEST_MS = 90_000;

/** What a report asks (`fetchReport`, portfolioStore): the fields read here, and the rest compared whole. */
type ReportBody = Record<string, unknown> & {include_breakdown?: boolean; broker_ids?: number[]};

/** The report of the cards (`loadBrokers`, brokers/+page.svelte): the only report that asks the breakdown by broker. */
function isCardsReport(request: Request): boolean {
    if (request.method() !== 'POST' || new URL(request.url()).pathname !== REPORT_PATH) return false;
    return (request.postDataJSON() as ReportBody | null)?.include_breakdown === true;
}

/** The list of brokers (`refreshAllBrokers`, brokerStore): always asked with the inaccessible ones included. */
function isBrokerList(request: Request): boolean {
    const url = new URL(request.url());
    return request.method() === 'GET' && url.pathname === BROKERS_PATH && url.searchParams.get('include_inaccessible') === 'true';
}

/** What a report asks but its brokers: the rest of the cache key (currency, period, every include flag). */
function questionOf(request: Request): Record<string, unknown> {
    const body: ReportBody = (request.postDataJSON() as ReportBody | null) ?? {};
    const question = {...body};
    delete question.broker_ids;
    return question;
}

/** The brokers a report asks about, in id order. */
function brokersOf(request: Request): number[] {
    return [...((request.postDataJSON() as ReportBody | null)?.broker_ids ?? [])].sort((a, b) => a - b);
}

/** Reports the test holds, and owns until it lets them through. */
interface ReportHold {
    /** Every report held so far, in arrival order. */
    readonly held: Request[];
    /** Lets every held report through as if it had never been held; from then on the hold lets everything through. */
    release(): Promise<void>;
    /** `release()`, then the route goes: for `finally`. */
    dispose(): Promise<void>;
}

/** Holds every `POST /portfolio/report` the page sends from now until `release()`; every other request goes through untouched. */
async function holdReports(page: Page): Promise<ReportHold> {
    const held: Request[] = [];
    const waiting: Route[] = [];
    let open = false;
    const matches = (url: URL): boolean => url.pathname === REPORT_PATH;
    const handler = async (route: Route): Promise<void> => {
        if (open || route.request().method() !== 'POST') {
            await route.fallback();
            return;
        }
        held.push(route.request());
        waiting.push(route);
    };
    await page.route(matches, handler);
    const release = async (): Promise<void> => {
        open = true;
        // A request whose page went away cannot be let through any more, and there is nobody to deliver it to.
        await Promise.all(waiting.splice(0).map((route) => route.fallback().catch(() => undefined)));
    };
    return {
        held,
        release,
        dispose: async () => {
            await release();
            await page.unroute(matches, handler);
        },
    };
}

/** Busy, as the user meets it: the button says it is waiting, and cannot be pressed. */
async function expectBusy(button: Locator, why: string): Promise<void> {
    await expect(button, why).toHaveAttribute('data-busy', 'true');
    await expect(button, why).toBeDisabled();
}

/** Idle: nothing of the page is pending, and the button can be pressed again. A round trip away at most. */
async function expectIdle(button: Locator, why: string): Promise<void> {
    await expect(button, why).toHaveAttribute('data-busy', 'false', {timeout: ROUND_TRIP_MS});
    await expect(button, why).toBeEnabled();
}

// Earned parallel: this file's blocks own the data they touch and wait on published
// state, so they share the backend with their neighbours instead of queueing behind
// them. Verified by a green run of the whole category at 4 workers.
test.describe.configure({mode: 'parallel'});

test.describe('Brokers', () => {
    test.beforeEach(async ({page}) => {
        await login(page, TEST_USER);
    });

    test.describe('Broker List Page', () => {
        test('can access brokers page', async ({page}) => {
            await navigateTo(page, '/brokers');
            await expect(page.getByTestId('brokers-page')).toBeVisible();
        });

        test('add broker button is visible', async ({page}) => {
            await navigateTo(page, '/brokers');
            await expect(page.getByTestId('add-broker-button')).toBeVisible();
        });

        test('refresh button is visible', async ({page}) => {
            await navigateTo(page, '/brokers');
            await expect(page.getByTestId('brokers-refresh')).toBeVisible();
        });

        test('refresh button is named in the interface language, as the other pages’ Refresh (Y-15)', async ({page}) => {
            await navigateTo(page, '/brokers');
            const refresh = page.getByTestId('brokers-refresh');
            await expect(refresh).toBeVisible();
            // The catalogue's `dashboard.syncData`, in the language of the page: not an English literal in the markup. An
            // icon Button (85 BTN-7) carries its name as the accessible name, never as a `title` (a resting mouse shows
            // the name as the design system's tooltip instead).
            await expect(refresh).toHaveAccessibleName(t(await pageLanguage(page), 'dashboard.syncData'));
            await expect(refresh, 'no browser tooltip: the name is the accessible name').not.toHaveAttribute('title');
        });
    });

    test.describe('Broker CRUD', () => {
        test('can open create broker modal', async ({page}) => {
            await navigateTo(page, '/brokers');
            await page.getByTestId('add-broker-button').click();
            await expect(page.getByTestId('broker-modal')).toBeVisible();
        });

        test('can close broker modal', async ({page}) => {
            await navigateTo(page, '/brokers');
            await page.getByTestId('add-broker-button').click();
            await expect(page.getByTestId('broker-modal')).toBeVisible();

            // Press Escape to close the modal
            await page.keyboard.press('Escape');
            await expect(page.getByTestId('broker-modal')).not.toBeVisible();
        });

        test('can open edit modal from broker card', async ({page}) => {
            const brokerId = await openSeededOwnedCard(page);

            // Click edit button on the card
            await page.getByTestId(`broker-edit-${brokerId}`).click();
            await expect(page.getByTestId('broker-modal')).toBeVisible();
        });

        test('can open delete dialog from broker card', async ({page}) => {
            const brokerId = await openSeededOwnedCard(page);

            // Click delete button on the card
            await page.getByTestId(`broker-delete-${brokerId}`).click();
            await expect(page.getByTestId('delete-broker-dialog')).toBeVisible();

            // Cancel to close dialog: the seeded broker stays
            await page.getByTestId('delete-broker-cancel').click();
            await expect(page.getByTestId('delete-broker-dialog')).not.toBeVisible();
        });
    });

    /**
     * Y-14: the list's Refresh recalculates the cards, as the Dashboard's and a broker's page's do: it asks the report of
     * the cards again with `force`, past the page's cache (portfolioStore), where the first load left it fresh. Red today:
     * the Refresh re-reads the list (`refreshAllBrokers`) and asks the report unforced, the fresh cached one answers, and
     * nothing reaches the network — the cards keep the figures of the first load.
     *
     * Fresh: nothing in this document marks the cached report stale between the two loads — no write, no
     * `requestPortfolioRefresh()`, no price catch-up (the E2E backend runs with `--no-scheduler`). The Refresh must ask
     * the same question (checked below), so that only the force can send it. Its brokers are part of the cache key too: a
     * neighbour creating or deleting a broker of TEST_USER between the two loads (brokers-detail, broker-recovery and
     * broker-create-feedback do, in `front-broker all`, and so does this file's «Broker icons ask nothing by id») makes the
     * Refresh miss the cache whatever it forces — a green that does not isolate the force, never a red. The rest of this
     * file creates brokers on disposable accounts only.
     *
     * The report is held (`page.route`, let through with `route.fallback()`), so its pending state belongs to the test.
     * Any `POST /portfolio/report` once the page has settled is the Refresh's: `loadBrokers` is the page's only
     * `fetchReport`, the cards ask nothing, and the page reloads nothing in background (it listens to no portfolio
     * signal). `navigateTo` is a document load: the Dashboard the sign-in landed on is gone, with its reports. Busy or idle
     * is read from `data-busy` and `disabled` only. Read-only: TEST_USER, nothing written; the hold is released and
     * unrouted in `finally`.
     */
    test.describe('Broker List Refresh', () => {
        test.describe.configure({timeout: REFRESH_TEST_MS});

        test('Refresh asks the report of the cards again even when its cache is fresh, and holds its button until it is back (Y-14)', async ({page}) => {
            // The first load, settled: the list, then the report of the cards, answered — so in the page's cache, fresh.
            const firstLoad: Request[] = [];
            const recordCardsReport = (request: Request): void => {
                if (isCardsReport(request)) firstLoad.push(request);
            };
            page.on('request', recordCardsReport);
            await navigateTo(page, '/brokers');
            await waitForSettled(page.getByTestId('brokers-page'), ROUND_TRIP_MS);
            const refresh = page.getByTestId('brokers-refresh');
            await expectIdle(refresh, 'the list of brokers settled with its Refresh button still waiting');
            page.off('request', recordCardsReport);
            expect(firstLoad.length, `precondition: the first load asked the report of the cards (${TEST_USER.username} has brokers: populate_mock_data.py)`).toBeGreaterThan(0);
            // The latest the page asked: the question its cache holds for the page as it stands.
            const cached = firstLoad[firstLoad.length - 1];
            expect((await cached.response())?.ok(), 'precondition: the report of the cards was answered at the first load, so the page cached it').toBe(true);

            const gate = await holdReports(page);
            try {
                const listBack = page.waitForResponse((response) => isBrokerList(response.request()), {timeout: ROUND_TRIP_MS});
                await refresh.click();
                const list = await listBack;
                expect(list.ok(), `the list of brokers Refresh asks again: HTTP ${list.status()}`).toBe(true);
                // The report is asked once the list is in, inside the same Refresh.
                await expect.poll(() => gate.held.length, {message: 'Refresh never asked the report of the cards again: the cached one, still fresh, answered for it (Y-14)', timeout: ROUND_TRIP_MS}).toBeGreaterThan(0);
                const asked = gate.held[0];
                await expectBusy(refresh, 'Refresh asked the report of the cards again, and its button does not wait for it');

                // The question the cache holds, asked again, about the brokers of the refreshed list: the first load's, unless a
                // neighbour changed them (see above).
                expect(questionOf(asked), 'the report Refresh asks is not the question of the cards').toEqual(questionOf(cached));
                const {items = []} = (await list.json()) as {items?: Array<{id: number; user_role?: string | null}>};
                const shown = items
                    .filter((broker) => broker.user_role != null)
                    .map((broker) => broker.id)
                    .sort((a, b) => a - b);
                expect(brokersOf(asked), 'the report Refresh asks is not about the brokers of the refreshed list').toEqual(shown);

                await gate.release();
                await expectIdle(refresh, 'the report of the cards is back, and the Refresh button still waits');
                expect((await asked.response())?.ok(), 'the report of the cards Refresh asked again failed').toBe(true);
            } finally {
                await gate.dispose();
            }
        });
    });

    /**
     * 85: a broker icon never asks its broker by id. `BrokerIcon` used to send `GET /api/v1/brokers/{id}` for every broker
     * it was handed without icon fields: on /brokers one per discovery card — other users' brokers, which TEST_USER cannot
     * read, so a 404 each, with an `[API] 404 GET /api/v1/brokers/N` and a `[brokerStore] Failed to hydrate…` line in the
     * console — asked again as a batch after a delete reloaded the list; on /transactions a useless 200 for an owned broker
     * without icon fields. The store now waits for the broker list (`GET /brokers?include_inaccessible=true`), which
     * answers for every broker.
     *
     * Witnesses, armed before the first navigation and kept across it (`page.on` survives a `goto`): every GET under
     * `/api/v1/brokers` the page sends, and every console line of the shape the defect printed. The by-id GETs must be
     * none; the list GETs must be there, so an empty record means "nothing asked", not "nothing recorded". The request
     * record is the contract. The console is the defect's own symptom, so it is recorded too, but only in part: the
     * `[API] 404` line is written only when the instance logs at `debug` (`apiErrorConsole.ts`), so its absence alone
     * proves little; the `[brokerStore]` line was a plain `console.error`.
     *
     * Barriers, so the zero is not read before the requests could have left: the old requests left when an icon mounted,
     * so each leg waits for the icons it is about — an iconless discovery card on screen, the same after the delete's
     * reload (a list GET counted after the confirm), the owned broker's badge in its DEPOSIT row — and for its page's
     * `data-busy`. The last read follows the badge's mount by a few awaits: a request it sent would already be recorded
     * unless its network event came later than that, a gap narrow enough to accept.
     *
     * Owned data: two brokers of TEST_USER with no icon field (`createOwnedBroker`: a name and an opening date), created
     * over the API before the page loads, so their cards are in the first load. Seeded brokers all carry a portal and a
     * plugin, so without these the transactions leg would assert a zero nothing could break. One is deleted through the
     * UI: a broker without transactions goes at the first confirm (`confirmDelete`, brokers/+page.svelte), no force step.
     * Once `broker.deleted` names it, its id is no longer this test's: SQLite recycles the highest rowid (see the CRUD test
     * above), so its card is checked gone by its unique name. The other keeps one DEPOSIT, so the transactions table,
     * filtered to it, draws its badge. The cleanup deletes the DEPOSIT, then by id only a broker still listed under this
     * test's unique name. No edit modal and no detail page: both read a broker by id legitimately
     * (`BrokerModal.readProfile`, brokers/[id]).
     */
    test.describe('Broker icons ask nothing by id', () => {
        test.describe.configure({timeout: REFRESH_TEST_MS});

        test('no broker is asked by id on the broker list, after a delete there, nor on the transactions page (85)', async ({page}) => {
            const brokerGets: Array<{from: string; path: string; search: string}> = [];
            const consoleLines: string[] = [];
            const pathOf = (url: string): string => new URL(url).pathname;
            page.on('request', (request) => {
                if (request.method() !== 'GET') return;
                const url = new URL(request.url());
                if (url.pathname === BROKERS_PATH || url.pathname.startsWith(`${BROKERS_PATH}/`)) brokerGets.push({from: pathOf(page.url()), path: url.pathname, search: url.search});
            });
            page.on('console', (message) => {
                const text = message.text();
                if (text.includes('[brokerStore]') || BY_ID_404_LINE.test(text)) consoleLines.push(`${pathOf(page.url())} [${message.type()}] ${text}`);
            });
            const byIdGets = (): string[] => brokerGets.filter((get) => BY_ID_PATH.test(get.path)).map((get) => `${get.from} -> GET ${get.path}${get.search}`);
            const listGets = (): number => brokerGets.filter((get) => get.path === BROKERS_PATH && new URLSearchParams(get.search).get('include_inaccessible') === 'true').length;
            const record = (): string => `by-id GETs: ${JSON.stringify(byIdGets(), null, 2)}\nconsole lines: ${JSON.stringify(consoleLines, null, 2)}`;

            // Two owned brokers, both without icon fields (`createOwnedBroker` gives a name and an opening date only): one
            // deleted through the UI, the other kept with one DEPOSIT, so the transactions table draws its badge.
            const ownedIds: number[] = [];
            const owned: Array<{id: number; name: string}> = [];
            const ownedTransactionIds: number[] = [];
            const deleting = await createOwnedBroker(page, 'icons-del', ownedIds);
            owned.push(deleting);
            const keeping = await createOwnedBroker(page, 'icons-tx', ownedIds);
            owned.push(keeping);
            try {
                const committed = await page.request.post(`${API}/transactions/commit`, {
                    data: {creates: [{broker_id: keeping.id, type: 'DEPOSIT', date: '2025-01-02', cash: {code: 'EUR', amount: '100'}, description: `85 icons deposit ${keeping.name}`}]},
                });
                expect(committed.ok(), `commit the owned DEPOSIT: HTTP ${committed.status()} ${await committed.text()}`).toBe(true);
                const commit = (await committed.json()) as {committed: boolean; issues?: unknown; results: Array<{operation: string; ids: number[]}>};
                expect(commit.committed, `the owned DEPOSIT rolled back: ${JSON.stringify(commit.issues ?? [])}`).toBe(true);
                ownedTransactionIds.push(...commit.results.filter((result) => result.operation === 'create').flatMap((result) => result.ids));
                expect(ownedTransactionIds, 'the commit created exactly the one owned DEPOSIT').toHaveLength(1);

                // === /brokers, first load ===
                // The list answered to /brokers, not the one the Dashboard the sign-in landed on may still be asking.
                const listBack = page.waitForResponse((response) => isBrokerList(response.request()) && pathOf(page.url()) === '/brokers', {timeout: ROUND_TRIP_MS});
                await navigateTo(page, '/brokers');
                const list = await listBack;
                expect(list.ok(), `the list of brokers: HTTP ${list.status()}`).toBe(true);
                const {inaccessible = []} = (await list.json()) as {inaccessible?: Array<{id: number; icon_url?: string | null}>};
                // The cards that sent the 404s: other users' brokers with no icon_url (the discovery card passes only that).
                const iconless = inaccessible.filter((item) => !item.icon_url?.trim()).map((item) => item.id);
                if (iconless.length === 0) {
                    throw new Error(`precondition: ${TEST_USER.username} sees no inaccessible broker without icon_url (${inaccessible.length} inaccessible): other users' brokers are seeded by backend/test_scripts/test_db/populate_mock_data.py`);
                }
                const brokersPage = page.getByTestId('brokers-page');
                await waitForSettled(brokersPage, ROUND_TRIP_MS);
                await expect(page.getByTestId('brokers-other-existing'), 'precondition: the other brokers are listed as discovery cards').toBeVisible();
                await expect(page.getByTestId(`broker-discovery-card-${iconless[0]}`), 'precondition: a discovery card without icon fields is on screen').toBeVisible();
                for (const broker of owned) await expect(page.getByTestId(`broker-card-${broker.id}`), `the owned broker ${broker.name} is in the first load`).toBeVisible({timeout: ROUND_TRIP_MS});
                expect(listGets(), 'the recorder saw the list of brokers: it is live').toBeGreaterThan(0);

                // === /brokers, delete through the UI ===
                await page.getByTestId(`broker-delete-${deleting.id}`).click();
                const dialog = page.getByTestId('delete-broker-dialog');
                await expect(dialog).toBeVisible();
                const listsBefore = listGets();
                const since = await eventSeq(page);
                await page.getByTestId('delete-broker-confirm').click();
                const deleted = await waitForEvent(page, 'broker.deleted', {since, timeout: ROUND_TRIP_MS});
                expect(deleted.detail?.brokerId, 'the delete went through for the owned broker').toBe(deleting.id);
                expect(deleted.detail?.transactionCount, 'a broker without transactions is deleted at the first confirm').toBe(0);
                // Gone through the UI: its id is no longer this test's to delete.
                owned.splice(owned.indexOf(deleting), 1);
                await expect(dialog).toBeHidden();
                // The reload after the delete: the moment the old store asked the whole batch again.
                await expect.poll(listGets, {message: 'the page reloads the list of brokers after the delete', timeout: ROUND_TRIP_MS}).toBeGreaterThan(listsBefore);
                await expectIdle(page.getByTestId('brokers-refresh'), 'the reload after the delete never ended');
                await waitForSettled(brokersPage, ROUND_TRIP_MS);
                await expect(page.locator('[data-testid^="broker-card-"]').filter({hasText: deleting.name}), 'the deleted broker is gone from the list').toHaveCount(0, {timeout: ROUND_TRIP_MS});
                await expect(page.getByTestId('brokers-other-existing'), 'the discovery cards are drawn again after the reload').toBeVisible();
                await expect(page.getByTestId(`broker-card-${keeping.id}`), 'the kept broker is drawn again after the reload').toBeVisible();

                // === /transactions, on the kept broker's rows ===
                await navigateTo(page, `/transactions?broker_id=${keeping.id}`);
                await waitForSettled(page.getByTestId('transactions-page'), ROUND_TRIP_MS);
                const keptBadge = page.getByTestId('tx-table').locator(`tr[data-row-id="tx-${ownedTransactionIds[0]}"]`).getByTestId(`broker-badge-${keeping.id}`);
                await expect(keptBadge, 'the owned DEPOSIT row shows the badge of a broker without icon fields').toBeVisible({timeout: ROUND_TRIP_MS});

                expect(byIdGets(), `no broker is asked by id (GET ${BROKERS_PATH}/{id}).\n${record()}`).toEqual([]);
                expect(consoleLines, `no console line of the by-id hydration.\n${record()}`).toEqual([]);
            } finally {
                const failures: string[] = [];
                if (ownedTransactionIds.length > 0) {
                    const removed = await page.request.post(`${API}/transactions/commit`, {data: {creates: [], updates: [], deletes: ownedTransactionIds}});
                    if (!removed.ok()) failures.push(`transactions ${ownedTransactionIds.join(', ')}: HTTP ${removed.status()} ${await removed.text()}`);
                }
                // Only a broker still listed under this test's unique name: an id freed by the UI delete may name a neighbour's now.
                const response = await page.request.get(BROKERS_PATH);
                if (!response.ok()) failures.push(`list ${TEST_USER.username}'s brokers: HTTP ${response.status()}`);
                const {items = []} = response.ok() ? ((await response.json()) as {items?: Array<{id: number; name: string}>}) : {};
                for (const broker of owned) {
                    if (!items.some((item) => item.id === broker.id && item.name === broker.name)) continue;
                    const removed = await page.request.delete(`${BROKERS_PATH}?ids=${broker.id}&force=true`);
                    if (!removed.ok()) failures.push(`broker ${broker.id}: HTTP ${removed.status()} ${await removed.text()}`);
                }
                expect(failures, 'cleanup deletes what this test created, and only that').toEqual([]);
            }
        });
    });
});

test.describe('Broker CRUD on a disposable account', () => {
    // The account's registration, two sign-ins (the browser's, then the teardown's) and the flow share the budget.
    test.setTimeout(60_000);

    test('create broker with name', async ({page, owner}) => {
        await navigateTo(page, '/brokers');
        await page.getByTestId('add-broker-button').click();
        await expect(page.getByTestId('broker-modal')).toBeVisible();

        // Fill required name field. Broker names are unique across the instance: the suffix mixes time, worker and chance.
        const brokerName = `Test Broker ${uniqueSuffix()}`;
        await page.getByTestId('broker-name-input').fill(brokerName);

        // Submit form
        const since = await eventSeq(page);
        await page.getByTestId('broker-form-submit').click();

        // Modal should close and broker should appear in list
        await expect(page.getByTestId('broker-modal')).not.toBeVisible({timeout: 5000});
        const brokerId = await recordCreatedBroker(page, owner, since);

        // The newly created broker must actually appear in the list.
        // Matching on the unique name keeps this independent
        // of any brokers already present.
        const newBrokerCard = page.locator('[data-testid^="broker-card-"]').filter({hasText: brokerName});
        await expect(newBrokerCard).toHaveCount(1, {timeout: 5000});
        await expect(newBrokerCard, 'the card is the broker the creation reported').toHaveAttribute('data-testid', `broker-card-${brokerId}`);
    });

    test('full broker CRUD flow: create, edit, delete', async ({page, owner}) => {
        await navigateTo(page, '/brokers');

        // === CREATE ===
        const brokerName = `CRUD Test Broker ${uniqueSuffix()}`;
        await page.getByTestId('add-broker-button').click();
        await expect(page.getByTestId('broker-modal')).toBeVisible();
        await page.getByTestId('broker-name-input').fill(brokerName);
        const createdSince = await eventSeq(page);
        await page.getByTestId('broker-form-submit').click();
        await expect(page.getByTestId('broker-modal')).not.toBeVisible({timeout: 5000});
        const brokerId = await recordCreatedBroker(page, owner, createdSince);

        // Find the newly created broker card: the one the creation reported
        const newBrokerCard = page.locator('[data-testid^="broker-card-"]').filter({hasText: brokerName});
        await expect(newBrokerCard).toBeVisible({timeout: 5000});
        await expect(newBrokerCard).toHaveAttribute('data-testid', `broker-card-${brokerId}`);

        // === EDIT ===
        const editedName = `${brokerName} EDITED`;
        await page.getByTestId(`broker-edit-${brokerId}`).click();
        await expect(page.getByTestId('broker-modal')).toBeVisible();

        // Clear and fill with new name
        await page.getByTestId('broker-name-input').clear();
        await page.getByTestId('broker-name-input').fill(editedName);
        await page.getByTestId('broker-form-submit').click();
        await expect(page.getByTestId('broker-modal')).not.toBeVisible({timeout: 5000});

        // Verify edited name appears
        const editedBrokerCard = page.locator('[data-testid^="broker-card-"]').filter({hasText: editedName});
        await expect(editedBrokerCard).toBeVisible({timeout: 5000});

        // === DELETE ===
        await page.getByTestId(`broker-delete-${brokerId}`).click();
        await expect(page.getByTestId('delete-broker-dialog')).toBeVisible();

        // Confirm delete
        const deletedSince = await eventSeq(page);
        await page.getByTestId('delete-broker-confirm').click();
        await expect(page.getByTestId('delete-broker-dialog')).not.toBeVisible({timeout: 5000});
        const deleted = await waitForEvent(page, 'broker.deleted', {since: deletedSince});
        expect(deleted.detail?.brokerId, 'the delete went through for this broker').toBe(brokerId);
        // Gone through the UI, so no longer the teardown's: its id may already name a neighbour's new broker.
        owner.brokerIds.splice(owner.brokerIds.indexOf(brokerId), 1);

        // Verify the broker is gone — by the name this test owns, not by its ID.
        // The models declare `INTEGER PRIMARY KEY` with no AUTOINCREMENT, so SQLite
        // recycles the highest rowid: deleting the newest broker frees its ID, and a
        // concurrent create takes it straight back. Asserting "card <id> is absent"
        // then fails on a *different* broker while this one really was deleted.
        await expect(page.locator('[data-testid^="broker-card-"]').filter({hasText: editedName})).toHaveCount(0, {timeout: 5000});
    });
    // 81 U24: in a grid row a card is stretched to the tallest one; the footer must still end on the card's bottom edge, with no band of
    // the card's own colour under it. A broker with a description and one without differ in height, so one of the two is stretched.
    test('the footer of a card ends on the card’s bottom edge beside a taller card, at three widths (81 U24)', async ({page, owner}) => {
        const suffix = uniqueSuffix();
        const ids: number[] = [];
        for (const [label, description] of [
            ['tall', 'A broker with a line of description'],
            ['short', null],
        ] as const) {
            const response = await page.request.post(BROKERS_PATH, {data: [{name: `U24 ${label} ${suffix}`, description}]});
            expect(response.ok(), `create the ${label} broker: HTTP ${response.status()}`).toBe(true);
            const created = ((await response.json()) as {results: Array<{broker_id: number | null}>}).results[0].broker_id;
            if (typeof created !== 'number') throw new Error(`the ${label} broker was not created`);
            owner.brokerIds.push(created);
            ids.push(created);
        }

        await navigateTo(page, '/brokers');
        await waitForSettled(page.getByTestId('brokers-page'));
        for (const id of ids) await expect(page.getByTestId(`broker-card-${id}`)).toBeVisible({timeout: ROUND_TRIP_MS});

        // Both edges are read in ONE evaluate: two awaited reads straddle a reflow (at 390 px the toolbar wraps and the page moves under
        // the second read), and the gap then measures the reflow, not the card. The poll waits for the layout to settle after a resize.
        const edges = (brokerIds: number[]) =>
            page.evaluate((entries) => {
                const bottom = (testId: string) => document.querySelector<HTMLElement>(`[data-testid="${testId}"]`)?.getBoundingClientRect().bottom ?? Number.NaN;
                return entries.map((id) => ({id, card: bottom(`broker-card-${id}`), footer: bottom(`broker-card-footer-${id}`)}));
            }, brokerIds);

        for (const width of [1280, 768, 390]) {
            await page.setViewportSize({width, height: 900});
            // The card's own 1 px border sits under the footer.
            await expect.poll(async () => Math.max(...(await edges(ids)).map((edge) => Math.abs(edge.card - edge.footer))), {message: `at ${width}px a footer does not end on its card's bottom edge`, timeout: 5_000}).toBeLessThanOrEqual(2);
            if (width >= 768) {
                await expect
                    .poll(
                        async () => {
                            const [tall, short] = await edges(ids);
                            return Math.abs(tall.card - short.card);
                        },
                        {message: `at ${width}px the two cards share a row, so they end together`, timeout: 5_000},
                    )
                    .toBeLessThanOrEqual(1);
            }
        }
    });
});
