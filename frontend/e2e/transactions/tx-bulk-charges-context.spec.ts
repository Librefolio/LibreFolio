/**
 * The context row of a saved parent above its saved charge unlinked in the Bulk (lane 66, lot TL-14; the developer's
 * D-12). Spec: `lotti-testlist-20261123-FEE.md`, «TL-14» and its «Contratto (corsia, 01/12)».
 *
 *   (a) A saved BUY with its FEE and TAX. Only the FEE is opened in the Bulk (its Form opens by itself); «Scollega» in
 *       its parent section, «Apply» → the BUY's context row `ctx-<buyId>` right above the FEE: status «context», «perde 1»
 *       (`tx-bulk-context-lost[data-count="1"]`); the FEE carries the badge «unlink» and «era sotto #BUY»
 *       (`tx-bulk-was-under[data-parent-id]`). «Save all» sends the FEE's unlink and nothing about the BUY → on the server
 *       the FEE is free, the BUY unchanged and still counting the TAX.
 *   (b) The BUY in the Bulk too (BUY and FEE ticked in the table): the FEE unlinked in its own Form → no context row; the
 *       BUY's own row says «perde 1» (`tx-bulk-parent-lost[data-count="1"]`) and stays «original». «Save all» → the same
 *       server verdict.
 *
 * RED until TL-14: the DOM contract is asserted soft (short timeouts), so each test still runs to «Save all» and its
 * server verdict, which is hard — today's save already gives it, and it must keep doing so.
 *
 * testids relied on: transactions-page[data-busy] · tx-table · tr[data-row-id="tx-<id>"] · dt-row-checkbox-tx-<id> ·
 * tx-charges-badge-<id>[data-expanded] · selection-toolbar[data-selected-count] · toolbar-action-edit · tx-bulk-modal ·
 * tx-bulk-modal-root[data-busy] · tx-bulk-body · tx-bulk-row-label[data-charge-of] · tx-bulk-row-status[data-status] ·
 * tx-bulk-charge-state[data-state] · tx-bulk-context-lost[data-count] · tx-bulk-parent-lost[data-count] ·
 * tx-bulk-was-under[data-parent-id] · row-actions-<rowId> · context-menu-action-edit-single · tx-bulk-commit ·
 * tx-form-modal · tx-form-parent[data-parent-id][data-state] · tx-form-parent-unlink · tx-form-save.
 * The context row is found by its `data-row-id` (`ctx-<buyId>`); an operation's row by the `#<id>` of its ID cell, the
 * context row left out (its ID cell shows the BUY's `#id` too). The verdict is the batch sent and the server, read back.
 *
 * Every test works on an account of its own (`../fixtures/linked-charges.ts`); the afterEach deletes what of its rows is
 * left, together, then the account.
 */
import {expect, test, type Locator, type Page} from '../fixtures/playwright';
import {navigateTo} from '../fixtures/auth-helpers';
import {waitForSettled} from '../fixtures/app-events';
import {cleanupOwnedAccount, emptyOwnedAccount} from '../fixtures/owned-pair';
import {COMMIT_PATH, readByIds, seedLinkedBuy, type ChargeTx, type LinkedBuy} from '../fixtures/linked-charges';

test.setTimeout(90_000);

/** The DOM contract of TL-14, soft: the test goes on to «Save all» and the server. */
const CONTRACT = {timeout: 5_000};

// ---------------------------------------------------------------------------
// The page
// ---------------------------------------------------------------------------

async function openTable(page: Page): Promise<void> {
    await navigateTo(page, '/transactions');
    await waitForSettled(page.getByTestId('transactions-page'), 20_000);
}

function txRow(page: Page, id: number): Locator {
    return page.getByTestId('tx-table').locator(`tbody tr[data-row-id="tx-${id}"]`);
}

async function ensureChecked(page: Page, id: number): Promise<void> {
    const checkbox = page.getByTestId('tx-table').getByTestId(`dt-row-checkbox-tx-${id}`);
    await expect(checkbox).toBeVisible({timeout: 8_000});
    if ((await checkbox.getAttribute('data-state')) !== 'checked') await checkbox.click();
    await expect(checkbox).toHaveAttribute('data-state', 'checked', {timeout: 5_000});
}

/** The table's fold of the BUY open, so its charges are rows that can be ticked. */
async function openTableFold(page: Page, s: LinkedBuy): Promise<void> {
    const badge = txRow(page, s.buyId).getByTestId(`tx-charges-badge-${s.buyId}`);
    await expect(badge).toBeVisible({timeout: 8_000});
    if ((await badge.getAttribute('data-expanded')) !== 'true') await badge.click();
    await expect(badge).toHaveAttribute('data-expanded', 'true');
    await expect(txRow(page, s.feeId)).toBeVisible({timeout: 5_000});
}

/** «Edit» on the selection of `n` rows: the Bulk opens; ends on it settled. */
async function editSelection(page: Page, n: number): Promise<Locator> {
    await expect(page.getByTestId('selection-toolbar')).toHaveAttribute('data-selected-count', String(n), {timeout: 5_000});
    const edit = page.getByTestId('toolbar-action-edit');
    await expect(edit).toBeEnabled({timeout: 5_000});
    await edit.click();
    const bulk = page.getByTestId('tx-bulk-modal');
    await expect(bulk).toBeVisible({timeout: 8_000});
    await waitForSettled(bulk.getByTestId('tx-bulk-modal-root'), 20_000);
    return bulk;
}

// ---------------------------------------------------------------------------
// The Bulk
// ---------------------------------------------------------------------------

/** The row of the operation of transaction `id`, by the `#id` of its ID cell; the context row left out. */
function opRow(bulk: Locator, id: number): Locator {
    return bulk
        .getByTestId('tx-bulk-body')
        .locator('tr[data-row-id]:not([data-row-id^="ctx-"])')
        .filter({has: bulk.page().locator('td[data-column-id="id"]', {hasText: new RegExp(`#${id}\\b`)})});
}

/** The context row of the saved parent `id`. */
function contextRow(bulk: Locator, id: number): Locator {
    return bulk.getByTestId('tx-bulk-body').locator(`tr[data-row-id="ctx-${id}"]`);
}

/** Every context row of the Bulk. */
function contextRows(bulk: Locator): Locator {
    return bulk.getByTestId('tx-bulk-body').locator('tr[data-row-id^="ctx-"]');
}

/** «Scollega» in the parent section of a saved charge's Form, then «Apply»; ends on the Form closed. */
async function unlinkInForm(form: Locator, buyId: number): Promise<void> {
    await expect(form).toBeVisible({timeout: 8_000});
    const parent = form.getByTestId('tx-form-parent');
    await expect(parent, 'the FEE’s Form names its BUY').toHaveAttribute('data-parent-id', String(buyId), {timeout: 8_000});
    await parent.getByTestId('tx-form-parent-unlink').click();
    await expect(parent).toHaveAttribute('data-state', 'unlinked');
    const apply = form.getByTestId('tx-form-save');
    await expect(apply).toBeEnabled({timeout: 8_000});
    await apply.click();
    await expect(form).toBeHidden({timeout: 8_000});
}

type SentRow = {id?: number; parent_transaction_id?: number};
type Sent = {creates?: SentRow[]; updates?: SentRow[]; deletes?: number[]};
type Answer = {committed?: boolean; issues?: unknown[]};

/** «Save all», the batch and the answer captured; ends on the Bulk closed when it committed. */
async function saveCaptured(page: Page, bulk: Locator): Promise<{payload: Sent; body: Answer}> {
    await waitForSettled(bulk.getByTestId('tx-bulk-modal-root'), 20_000);
    const commit = bulk.getByTestId('tx-bulk-commit');
    await expect(commit).toBeEnabled({timeout: 10_000});
    const requestPromise = page.waitForRequest((req) => req.url().includes('/transactions/commit') && req.method() === 'POST', {timeout: 15_000});
    const responsePromise = page.waitForResponse((resp) => resp.url().includes('/transactions/commit') && resp.request().method() === 'POST', {timeout: 15_000});
    await commit.click();
    const payload = (await requestPromise).postDataJSON() as Sent;
    const body = (await (await responsePromise).json()) as Answer;
    return {payload, body};
}

/** The batch: the FEE's unlink, nothing about the BUY. Then the server: the FEE free, the BUY as seeded and counting the TAX. */
async function expectSavedVerdict(page: Page, s: LinkedBuy, seededBuy: ChargeTx | undefined, payload: Sent, body: Answer): Promise<void> {
    const dump = `payload ${JSON.stringify(payload)} — answer ${JSON.stringify(body)}`;
    expect(
        (payload.updates ?? []).filter((row) => row.id === s.feeId).map((row) => row.parent_transaction_id),
        `the FEE is sent unlinked: ${dump}`,
    ).toEqual([0]);
    expect([...(payload.updates ?? []).map((row) => row.id), ...(payload.deletes ?? [])], `nothing is sent about the BUY: ${dump}`).not.toContain(s.buyId);
    expect(payload.creates ?? [], `no create: ${dump}`).toEqual([]);
    expect(body.committed, `the batch was refused: ${dump}`).toBe(true);

    const back = await readByIds(page, [s.buyId, s.feeId, s.taxId]);
    expect(back.get(s.feeId)?.parent_transaction_id ?? null, 'the FEE is free').toBeNull();
    expect(back.get(s.taxId)?.parent_transaction_id, 'the TAX still points at the BUY').toBe(s.buyId);
    expect(back.get(s.buyId)?.charges_count, 'the BUY counts the TAX alone').toBe(1);
    const own = (tx: ChargeTx | undefined) => (tx ? {type: tx.type, broker_id: tx.broker_id, asset_id: tx.asset_id, date: tx.date, quantity: tx.quantity, cash: tx.cash, description: tx.description, parent: tx.parent_transaction_id ?? null} : null);
    expect(own(seededBuy), 'premise: the BUY was read back').not.toBeNull();
    expect(own(back.get(s.buyId)), 'the BUY is otherwise unchanged').toEqual(own(seededBuy));
}

// ---------------------------------------------------------------------------
// The tests
// ---------------------------------------------------------------------------

test.describe('Bulk — the context row of a saved parent above its saved charge unlinked (66 TL-14, D-12)', () => {
    let owned = emptyOwnedAccount();
    let committedIds: number[] = [];

    test.beforeEach(() => {
        owned = emptyOwnedAccount();
        committedIds = [];
    });

    // afterEach, not `finally`: it runs after a timeout too. Only the rows still there are deleted, together, then the
    // account and its brokers.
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

    test('(a) only the FEE in the Bulk, unlinked in its Form: the BUY’s context row above it, «perde 1», «era sotto #BUY»; «Save all» frees the FEE, the BUY unchanged and counting the TAX', async ({page, request}) => {
        const s = await seedLinkedBuy(page, request, owned, committedIds, 'tl14c1', 'TL14');
        const seededBuy = (await readByIds(page, [s.buyId])).get(s.buyId);

        await openTable(page);
        await openTableFold(page, s);
        await ensureChecked(page, s.feeId);
        const bulk = await editSelection(page, 1);
        await unlinkInForm(page.getByTestId('tx-form-modal'), s.buyId);

        const fee = opRow(bulk, s.feeId);
        await expect(fee, 'the FEE is one row').toHaveCount(1, {timeout: 8_000});
        await expect(fee.getByTestId('tx-bulk-row-status'), 'the FEE is changed by its unlink').toHaveAttribute('data-status', 'edited');
        await expect(opRow(bulk, s.buyId), 'the BUY is not an operation of the Bulk').toHaveCount(0);

        const context = contextRow(bulk, s.buyId);
        await expect.soft(context, 'TL-14: the BUY’s context row').toHaveCount(1, CONTRACT);
        await expect.soft(context.getByTestId('tx-bulk-row-status'), 'TL-14: status «context»').toHaveAttribute('data-status', 'context', CONTRACT);
        await expect.soft(context.getByTestId('tx-bulk-context-lost'), 'TL-14: «perde 1»').toHaveAttribute('data-count', '1', CONTRACT);
        await expect.soft(context.locator('[data-testid^="dt-row-checkbox-"]'), 'TL-14: not selectable').toHaveCount(0, CONTRACT);
        // The row drawn right before the FEE is the BUY's context row (the order read once the FEE's row is on screen).
        const order = await bulk
            .getByTestId('tx-bulk-body')
            .locator('tr[data-row-id]')
            .evaluateAll((rows) => rows.map((row) => row.getAttribute('data-row-id')));
        const feeAt = order.indexOf(await fee.getAttribute('data-row-id'));
        expect.soft(feeAt > 0 ? order[feeAt - 1] : null, 'TL-14: the context row right above the FEE').toBe(`ctx-${s.buyId}`);
        await expect.soft(fee.getByTestId('tx-bulk-charge-state'), 'TL-14: the badge «unlink» on the FEE').toHaveAttribute('data-state', 'unlink', CONTRACT);
        await expect.soft(fee.getByTestId('tx-bulk-was-under'), 'TL-14: «era sotto #BUY»').toHaveAttribute('data-parent-id', String(s.buyId), CONTRACT);

        const {payload, body} = await saveCaptured(page, bulk);
        await expectSavedVerdict(page, s, seededBuy, payload, body);
        await expect(bulk).toBeHidden({timeout: 10_000});
    });

    test('(b) the BUY in the Bulk too: no context row; the BUY’s row says «perde 1» and stays original; «Save all» frees the FEE, the BUY unchanged and counting the TAX', async ({page, request}) => {
        const s = await seedLinkedBuy(page, request, owned, committedIds, 'tl14c2', 'TL14');
        const seededBuy = (await readByIds(page, [s.buyId])).get(s.buyId);

        await openTable(page);
        await openTableFold(page, s);
        await ensureChecked(page, s.buyId);
        await ensureChecked(page, s.feeId);
        const bulk = await editSelection(page, 2);

        const buy = opRow(bulk, s.buyId);
        const fee = opRow(bulk, s.feeId);
        await expect(buy, 'the BUY is one row').toHaveCount(1, {timeout: 8_000});
        await expect(fee.getByTestId('tx-bulk-row-label'), 'premise: the FEE the user brought sits under the BUY').toHaveAttribute('data-charge-of', (await buy.getAttribute('data-row-id')) ?? '<none>', {timeout: 8_000});
        const feeRowId = await fee.getAttribute('data-row-id');
        await bulk.getByTestId(`row-actions-${feeRowId}`).click();
        const edit = page.getByTestId('context-menu-action-edit-single');
        await expect(edit).toBeVisible({timeout: 5_000});
        await edit.click();
        await unlinkInForm(page.getByTestId('tx-form-modal'), s.buyId);

        await expect(fee.locator('[data-charge-of]'), 'the FEE unlinked is a top-level row').toHaveCount(0, {timeout: 8_000});
        await expect(fee.getByTestId('tx-bulk-charge-state'), 'with the badge «unlink»').toHaveAttribute('data-state', 'unlink');
        await expect.soft(buy.getByTestId('tx-bulk-parent-lost'), 'TL-14: «perde 1» on the BUY’s own row').toHaveAttribute('data-count', '1', CONTRACT);
        await expect.soft(fee.getByTestId('tx-bulk-was-under'), 'TL-14: «era sotto #BUY»').toHaveAttribute('data-parent-id', String(s.buyId), CONTRACT);
        await expect(contextRows(bulk), 'no context row: the BUY is a row of the Bulk').toHaveCount(0);
        await expect(buy.getByTestId('tx-bulk-row-status'), 'the BUY stays original').toHaveAttribute('data-status', 'original');

        const {payload, body} = await saveCaptured(page, bulk);
        await expectSavedVerdict(page, s, seededBuy, payload, body);
        await expect(bulk).toBeHidden({timeout: 10_000});
    });
});
