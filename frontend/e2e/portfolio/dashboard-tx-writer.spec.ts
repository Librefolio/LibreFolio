/**
 * The Dashboard's Transactions tab writes, as a broker's tab does (lane 66, TL-13b).
 *
 * The Dashboard mounts the same writer as a broker's page (`createTransactionsWriter` with `lockReadOnlyRows`): the bar
 * of commands (prefix `dashboard-`), the selection's checkboxes and actions, the rows' actions, the view's pencil, the
 * Bulk and «Uploaded reports». Its brokers are those the user owns with a share above 0, so every broker of its filter is
 * editable; a row is read-only only through a pair whose other leg sits in a broker the user only views.
 *
 *   (1) 1280×800 and 375×812 — the bar shows «Uploaded reports», «View in Transactions», «Columns», «Import» and «Add
 *       transaction», each as tall as «Columns» (±0.5 px) and inside the viewport.
 *   (2) The user's rows have checkboxes; a double-click opens the view with the pencil; a tap opens the Bulk in edit on
 *       that row. Nothing is saved.
 *   (3) «Add transaction» with the broker filter on ONE broker: the Bulk's form starts on that broker. With both brokers
 *       (the default, no filter): no broker preselected, the user picks it.
 *       The form publishes no structured value for its broker (`BrokerSearchSelect` gets no test id): the broker is read
 *       as the name the test gave it, shown in `tx-form-broker-wrap` — the account's own data, never a translated word.
 *       The «none preselected» half is an absence, read only after the combobox is on screen and the form settled.
 *   (4) «Uploaded reports» with both brokers: one window, `import-files-modal`, with one section per broker.
 *   (5) The seeded book of `e2e_test_user` (read-only): «[Asym-c]» is a TRANSFER between IB (OWNER 30 %) and DEGIRO
 *       (VIEWER), «[Asym-a]» one between IB and Directa (EDITOR). On the Dashboard, the IB leg of «[Asym-a]» has its
 *       checkbox; the IB leg of «[Asym-c]» has its selection cell but no checkbox.
 *
 * testids relied on: dashboard-page[data-busy] · dashboard-transactions-tab · tx-table · tr[data-row-id="tx-<id>"] ·
 * tx-desc-<id> · dt-select-cell-tx-<id> · dt-row-checkbox-tx-<id> · dashboard-transactions-actions ·
 * dashboard-show-import-history · dashboard-view-in-transactions · column-visibility-toggle ·
 * dashboard-import-transactions · dashboard-new-transaction · broker-filter-trigger · broker-filter-item-<id> ·
 * tx-form-modal · tx-form-modal-root[data-busy] · tx-form-close · tx-form-save · tx-form-switch-edit ·
 * tx-form-description · tx-form-broker-wrap · tx-bulk-modal-root · import-files-modal · import-files-section-<id>[data-busy] ·
 * import-files-upload-toggle-<id> · pagination-next. Never the translated words.
 *
 * (1)–(4) work on an account of their own (`../fixtures/linked-charges.ts`): a disposable user, two brokers it owns, each
 * funded by its own DEPOSIT, whose rows are the barrier that the table has loaded. The afterEach deletes what of its rows
 * is left, then the account. (5) only reads the seeded book.
 */
import {expect, test, type APIRequestContext, type Locator, type Page} from '../fixtures/playwright';
import {login, navigateTo} from '../fixtures/auth-helpers';
import {waitForSettled} from '../fixtures/app-events';
import {appears} from '../fixtures/probe';
import {findAcrossPages} from '../fixtures/paging';
import {TEST_USER} from '../fixtures/test-users';
import {daysAgoIso} from '../fixtures/dates';
import {createOwnedBroker, type OwnedBroker} from '../fixtures/onboarding-accounts';
import {cleanupOwnedAccount, commitCreates, emptyOwnedAccount, listBrokers, seededPair, type OwnedAccount, type TxRow} from '../fixtures/owned-pair';
import {COMMIT_PATH, openFundedAccount, readByIds} from '../fixtures/linked-charges';

test.setTimeout(90_000);

const DESKTOP = {width: 1280, height: 800};
const PHONE = {width: 375, height: 812};
/** The same height, within half a pixel. */
const TOLERANCE_PX = 0.5;
const COLUMNS_ID = 'column-visibility-toggle';

/** The commands of the Dashboard's bar for the owner of its brokers, «Columns» among them. */
const DASHBOARD_COMMANDS = ['dashboard-show-import-history', 'dashboard-view-in-transactions', COLUMNS_ID, 'dashboard-import-transactions', 'dashboard-new-transaction'];

const dashboardRoot = (page: Page) => page.getByTestId('dashboard-page');
const txTab = (page: Page) => page.getByTestId('dashboard-transactions-tab');
const txRow = (page: Page, id: number) => txTab(page).getByTestId('tx-table').locator(`tr[data-row-id="tx-${id}"]`);

type Box = {x: number; y: number; width: number; height: number};

/** The box of every command of `bar`, by test id; null for a command without a box. */
async function commandBoxes(bar: Locator, commandIds: string[]): Promise<Map<string, Box | null>> {
    const boxes = new Map<string, Box | null>();
    for (const id of commandIds) boxes.set(id, await bar.getByTestId(id).boundingBox());
    return boxes;
}

/**
 * Every command of `bar` is visible, as tall as «Columns» (±0.5 px) and inside the viewport's width. A copy of the helper
 * of `../brokers/broker-tx-bar.spec.ts` (a spec cannot import another one). The heights are read until they agree; a red
 * lists every command that differs, with both heights.
 */
async function expectCommandsAsTallAsColumns(bar: Locator, commandIds: string[]): Promise<void> {
    const viewport = bar.page().viewportSize();
    expect(viewport, 'the page has a viewport').not.toBeNull();
    const ids = commandIds.includes(COLUMNS_ID) ? commandIds : [...commandIds, COLUMNS_ID];
    // Presence barrier: the commands are all there before anything is measured.
    for (const id of ids) await expect(bar.getByTestId(id), `the bar shows ${id}`).toBeVisible({timeout: 10_000});

    /** The commands whose height differs from «Columns», each named with both heights; empty when they all agree. */
    const offenders = async (): Promise<string[]> => {
        const boxes = await commandBoxes(bar, ids);
        const columns = boxes.get(COLUMNS_ID);
        if (!columns) return [`${COLUMNS_ID}: no box`];
        const out: string[] = [];
        for (const [id, box] of boxes) {
            if (!box) out.push(`${id}: no box`);
            else if (Math.abs(box.height - columns.height) > TOLERANCE_PX) out.push(`${id}: ${box.height} px vs «Columns» ${columns.height} px`);
        }
        return out;
    };
    await expect.poll(offenders, {message: 'every command of the bar is as tall as «Columns» (±0.5 px)', timeout: 5_000}).toEqual([]);

    const boxes = await commandBoxes(bar, ids);
    for (const [id, box] of boxes) {
        expect(box, `${id} has a box`).not.toBeNull();
        const right = box!.x + box!.width;
        expect.soft(box!.x, `${id} starts inside the viewport (left ${box!.x})`).toBeGreaterThanOrEqual(0);
        expect.soft(right, `${id} ends inside the ${viewport!.width} px viewport (right edge ${right})`).toBeLessThanOrEqual(viewport!.width);
    }
}

/** A disposable account with two brokers it owns, each funded by its own DEPOSIT (ten days ago). */
type TwoBrokers = {a: OwnedBroker; b: OwnedBroker; marker: string; depositA: number; depositB: number};

async function openTwoFundedBrokers(page: Page, request: APIRequestContext, owned: OwnedAccount, committed: number[], tag: string): Promise<TwoBrokers> {
    const funded = await openFundedAccount(page, request, owned, committed, tag, 'DashTx');
    const b = await createOwnedBroker(page, `${tag}b`, owned.brokerIds);
    const [depositB] = await commitCreates(page, [{broker_id: b.id, type: 'DEPOSIT', date: daysAgoIso(10), cash: {code: 'USD', amount: '500'}, description: `Deposit B ${funded.marker}`}], 'fund the second broker');
    committed.push(depositB);
    return {a: funded.broker, b, marker: funded.marker, depositA: funded.depositId, depositB};
}

/** The Dashboard on its Transactions tab; ends with the rows `anchorIds` on screen and the page settled. */
async function openDashboardTransactions(page: Page, anchorIds: number[]): Promise<void> {
    // A full load: the document the onboarding left open knows none of the account's brokers.
    await navigateTo(page, '/dashboard?tab=transazioni');
    await expect(dashboardRoot(page)).toBeVisible({timeout: 20_000});
    await expect(txTab(page)).toBeVisible({timeout: 20_000});
    await expect(txTab(page).getByTestId('tx-table')).toBeVisible({timeout: 30_000});
    for (const id of anchorIds) await expect(txRow(page, id), `the row #${id} is on the Dashboard's tab`).toBeVisible({timeout: 20_000});
    await waitForSettled(dashboardRoot(page), 20_000);
}

/** Scope the Dashboard's broker filter to `broker` alone; ends with the filter closed, its label naming the broker. */
async function filterOnBroker(page: Page, broker: OwnedBroker, other: OwnedBroker): Promise<void> {
    const trigger = page.getByTestId('broker-filter-trigger');
    await trigger.click();
    const item = page.getByTestId(`broker-filter-item-${broker.id}`);
    await expect(item, 'precondition: the filter lists the broker this test created').toBeVisible({timeout: 5_000});
    await expect(page.getByTestId(`broker-filter-item-${other.id}`), 'precondition: and the other one').toBeVisible();
    await item.click();
    // The item is a toggle: the end state is asserted. The label names a broker only when it is the one selected of several.
    await expect(trigger, 'precondition: the filter is scoped to this broker alone').toHaveAccessibleName(broker.name);
    await trigger.click();
    await expect(item, 'the filter panel closed').toBeHidden();
    await waitForSettled(dashboardRoot(page), 20_000);
}

/** «Add transaction»; ends on the Bulk with its create form on screen and settled, the broker field shown. */
async function openNewTransaction(page: Page): Promise<Locator> {
    await txTab(page).getByTestId('dashboard-transactions-actions').getByTestId('dashboard-new-transaction').click();
    await expect(page.getByTestId('tx-bulk-modal-root'), '«Add transaction» opens the Bulk').toBeVisible({timeout: 10_000});
    const form = page.getByTestId('tx-form-modal');
    await expect(form, 'the Bulk opens its create form').toBeVisible({timeout: 10_000});
    await waitForSettled(page.getByTestId('tx-form-modal-root'), 15_000);
    const wrap = form.getByTestId('tx-form-broker-wrap');
    await expect(wrap.getByRole('combobox'), 'the broker of a new row can be chosen').toBeVisible({timeout: 5_000});
    return wrap;
}

test.describe('Dashboard, Transactions tab — the same writer as a broker page (66 TL-13b)', () => {
    let owned = emptyOwnedAccount();
    let committedIds: number[] = [];

    test.beforeEach(() => {
        owned = emptyOwnedAccount();
        committedIds = [];
    });

    // afterEach, not `finally`: it runs after a timeout too. Only the rows still there are deleted, then the account and
    // its brokers.
    test.afterEach(async ({page, request}) => {
        try {
            if (owned.user && committedIds.length > 0) {
                const left = [...(await readByIds(page, committedIds)).keys()];
                if (left.length > 0) await page.request.post(COMMIT_PATH, {data: {deletes: left}});
            }
        } finally {
            await cleanupOwnedAccount(page, request, owned);
        }
    });

    for (const [label, size, tag] of [
        ['(1a) on a computer, 1280 px', DESKTOP, 'dtxd'],
        ['(1b) on a phone, 375 px', PHONE, 'dtxp'],
    ] as const) {
        test(`${label}: the bar's five commands are as tall as «Columns», inside the screen`, async ({page, request}) => {
            // Before anything renders: the runner's projects are 1280×720 (desktop) and 430 px (mobile).
            await page.setViewportSize(size);
            const s = await openTwoFundedBrokers(page, request, owned, committedIds, tag);
            await openDashboardTransactions(page, [s.depositA, s.depositB]);
            expect(await page.evaluate(() => window.innerWidth), `premise: the page is ${size.width} px wide`).toBe(size.width);

            await expectCommandsAsTallAsColumns(txTab(page).getByTestId('dashboard-transactions-actions'), DASHBOARD_COMMANDS);
        });
    }

    test("(2) the user's rows have checkboxes; the view offers the pencil, whose tap opens the Bulk in edit", async ({page, request}) => {
        const s = await openTwoFundedBrokers(page, request, owned, committedIds, 'dtxe');
        await openDashboardTransactions(page, [s.depositA, s.depositB]);

        for (const id of [s.depositA, s.depositB]) {
            const cell = txTab(page).getByTestId(`dt-select-cell-tx-${id}`);
            await expect(cell, `the row #${id} has its selection cell`).toBeVisible({timeout: 10_000});
            await expect(cell.getByTestId(`dt-row-checkbox-tx-${id}`), `the row #${id}, of a broker the user owns, has a checkbox`).toBeVisible();
        }

        await txRow(page, s.depositA).getByTestId(`tx-desc-${s.depositA}`).dblclick();
        await expect(page.getByTestId('tx-form-modal')).toBeVisible({timeout: 8_000});
        await waitForSettled(page.getByTestId('tx-form-modal-root'), 15_000);
        await expect(page.getByTestId('tx-form-close'), 'the view is on screen').toBeVisible();
        await expect(page.getByTestId('tx-form-save'), 'view mode: nothing to save').toBeHidden();
        await expect(page.getByTestId('tx-form-description'), 'the view shows the deposit').toHaveValue(`Deposit ${s.marker}`);

        const pencil = page.getByTestId('tx-form-switch-edit');
        await expect(pencil, "the view, opened from the Dashboard's tab, offers the edit pencil").toBeVisible({timeout: 5_000});
        await pencil.click();

        await expect(page.getByTestId('tx-form-switch-edit'), 'edit mode: the pencil is gone').toHaveCount(0, {timeout: 8_000});
        await expect(page.getByTestId('tx-bulk-modal-root'), 'the edit runs in the Bulk, as «Edit» on the row').toBeVisible({timeout: 10_000});
        await expect(page.getByTestId('tx-form-save'), 'the row is open in edit: Save is offered').toBeVisible({timeout: 10_000});
        await expect(page.getByTestId('tx-form-modal'), 'one form on screen: the view has closed').toHaveCount(1, {timeout: 8_000});
        await expect(page.getByTestId('tx-form-modal').getByTestId('tx-form-description'), 'the edit form is the row the view showed').toHaveValue(`Deposit ${s.marker}`);
    });

    test('(3a) «Add transaction» with the filter on one broker: the Bulk starts on that broker', async ({page, request}) => {
        const s = await openTwoFundedBrokers(page, request, owned, committedIds, 'dtxf');
        await openDashboardTransactions(page, [s.depositA, s.depositB]);
        await filterOnBroker(page, s.a, s.b);
        // The filter reached the tab: A's row is there, then B's is gone.
        await expect(txRow(page, s.depositA), "the filtered tab shows A's row").toBeVisible({timeout: 20_000});
        await expect(txRow(page, s.depositB), "the filtered tab no longer shows B's row").toHaveCount(0, {timeout: 20_000});

        const wrap = await openNewTransaction(page);
        await expect(wrap, 'the new row starts on the one broker of the filter').toContainText(s.a.name, {timeout: 5_000});
        await expect(wrap, 'and not on the other').not.toContainText(s.b.name);
    });

    test('(3b) «Add transaction» with both brokers: no broker preselected', async ({page, request}) => {
        const s = await openTwoFundedBrokers(page, request, owned, committedIds, 'dtxg');
        // The default: no filter, every owned broker, both rows on the tab.
        await openDashboardTransactions(page, [s.depositA, s.depositB]);

        const wrap = await openNewTransaction(page);
        // Absence behind the presence barrier of openNewTransaction: the combobox is on screen and the form settled.
        await expect(wrap, 'no broker preselected: not A').not.toContainText(s.a.name);
        await expect(wrap, 'no broker preselected: not B').not.toContainText(s.b.name);
    });

    test('(4) «Uploaded reports» with both brokers: one window, a section per broker', async ({page, request}) => {
        const s = await openTwoFundedBrokers(page, request, owned, committedIds, 'dtxh');
        await openDashboardTransactions(page, [s.depositA, s.depositB]);

        await txTab(page).getByTestId('dashboard-transactions-actions').getByTestId('dashboard-show-import-history').click();
        const modal = page.getByTestId('import-files-modal');
        await expect(modal, '«Uploaded reports» opens the import files window').toBeVisible({timeout: 10_000});
        for (const broker of [s.a, s.b]) {
            const section = modal.getByTestId(`import-files-section-${broker.id}`);
            await expect(section, `the window has a section for broker ${broker.id}`).toBeVisible({timeout: 10_000});
            await expect(section, `the section of ${broker.id} has read its files`).toHaveAttribute('data-busy', 'false', {timeout: 10_000});
            await expect(section.getByTestId(`import-files-upload-toggle-${broker.id}`), `the section of ${broker.id} has its own upload`).toBeVisible();
        }
        await expect(modal.locator('[data-testid^="import-files-section-"]'), 'one section per broker of the filter').toHaveCount(2);
    });
});

test.describe('Dashboard, Transactions tab — a pair with a leg in a view-only broker has no checkbox (66 TL-13b)', () => {
    test.beforeEach(async ({page}) => {
        await login(page, TEST_USER);
    });

    /** The half of `pair` on a broker the user OWNS (the Dashboard's scope), verified. */
    async function ownedLeg(page: Page, pair: {giver: TxRow; receiver: TxRow}, what: string): Promise<TxRow> {
        const roles = new Map((await listBrokers(page)).map((broker) => [broker.id, broker.user_role ?? null]));
        const legs = [pair.giver, pair.receiver].filter((half) => roles.get(half.broker_id) === 'OWNER');
        expect(legs.length, `premise: exactly one leg of ${what} sits on a broker ${TEST_USER.username} owns`).toBe(1);
        return legs[0];
    }

    /** The Dashboard's tab, walked page by page until the row `id` is on screen. */
    async function findOnDashboard(page: Page, id: number, what: string): Promise<Locator> {
        await navigateTo(page, '/dashboard?tab=transazioni');
        await expect(txTab(page).getByTestId('tx-table')).toBeVisible({timeout: 30_000});
        await waitForSettled(dashboardRoot(page), 30_000);
        const row = txRow(page, id);
        const found = await findAcrossPages(txTab(page), () => appears(row, 2_000));
        expect(found, `${what} #${id} is on the Dashboard's tab (not found in any page)`).not.toBeNull();
        return row;
    }

    test('(5) the IB leg of [Asym-c] (other leg in a view-only broker) has no checkbox; the IB leg of [Asym-a] has one', async ({page}) => {
        const full = await ownedLeg(page, await seededPair(page, '[Asym-a]'), '[Asym-a]');
        const locked = await ownedLeg(page, await seededPair(page, '[Asym-c]', {editable: false}), '[Asym-c]');

        // The control: a pair whose both brokers the user can edit is selectable on the Dashboard.
        await findOnDashboard(page, full.id, '[Asym-a]');
        await expect(txTab(page).getByTestId(`dt-select-cell-tx-${full.id}`).getByTestId(`dt-row-checkbox-tx-${full.id}`), 'the [Asym-a] leg has its checkbox').toBeVisible({timeout: 10_000});

        // The locked pair: the selection column is there for its row (presence barrier), the checkbox is not.
        await findOnDashboard(page, locked.id, '[Asym-c]');
        const cell = txTab(page).getByTestId(`dt-select-cell-tx-${locked.id}`);
        await expect(cell, 'the [Asym-c] leg has its selection cell').toBeVisible({timeout: 10_000});
        await expect(cell.getByTestId(`dt-row-checkbox-tx-${locked.id}`), 'the [Asym-c] leg, paired with a view-only broker, has no checkbox').toHaveCount(0, {timeout: 10_000});
    });
});
