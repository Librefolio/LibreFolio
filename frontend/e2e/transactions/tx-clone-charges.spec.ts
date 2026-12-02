/**
 * «Clona» carries the linked-charges structure (lane 66, lot TL-3, FEE consultant); a charge cloned without its parent
 * is cloned FREE (lot TL-10, the developer, 25/11: «non lasciamola collegata alla madre e non ricreiamo la madre»).
 *
 * TL-3 made «Clona» on a parent copy its linked charges under the parent's copy, and linked the copy of a charge cloned
 * alone to the same parent. TL-10 reverses the second half — (2), (5), (6) and (9) below: the copy of a charge cloned
 * alone (from the page without its parent, or with «Clona riga» in the Bulk, under its parent or not) has no parent, is a
 * top-level row with no state badge, its parent is not cloned, and nothing is said (no `tx.bulk.clone.charge-free`
 * event, no warning toast). The rest is unchanged:
 *
 *   (1) Transactions page, «Clona» on a BUY with two linked charges → the Bulk holds the BUY copy and one copy of each
 *       charge, under it (`data-charge-of`), the group open, each copy on its original's date; saved → the new BUY has
 *       the two new charges, the originals are unchanged.
 *   (2) Page, «Clona» on a linked FEE alone → TL-10: its copy is free (its Form's «Linked to» is empty, a top-level row,
 *       the BUY not cloned); saved → a FEE with no parent, the BUY keeps its two charges. Was (TL-3): linked to the BUY.
 *   (3) Page, the BUY and one of its charges selected together → the charge copied once, under the BUY copy, the other
 *       charge read and copied too.
 *   (4) Page, the read of the parent's charges fails (GET …/transactions?parent_ids=… → 500, injected) → the BUY copy
 *       alone, event `tx.bulk.clone.charges-read-failed` and a warning toast.
 *   (5) Bulk, «Clona riga» on a charge under its parent → TL-10: the copy is a free top-level row, no badge, the
 *       parent's chip still counts two, nothing said; saved → a FEE with no parent. Was (TL-3): under the same parent.
 *   (6) Bulk, a charge under a parent «del» («Delete all», so the charge is «del» too) → «Clona riga» → the copy is free
 *       (top-level) and TL-10: nothing is said. Was (TL-3): event `tx.bulk.clone.charge-free` (reason `deleted`) and a
 *       warning toast.
 *   (7) Bulk, «Clona riga» on a parent whose group holds one charge «del», one «scollega» and one linked → only the
 *       linked one is copied.
 *   (8) Bulk (📌 consultant, to confirm visually), trash on the parent copy → its untouched charge copies leave with it;
 *       a copy whose amount was changed first stays, a free row.
 *   (9) Page, a linked FEE cloned alone, the copy's asset changed in its Form (row 5 of the lot's table) → TL-10: the copy
 *       is free, so there is no link to ask about: no window, the asset changes at once, and «Save all» saves the copy
 *       free on the other asset. Was: TL-12's window naming the BUY (Cancel / Confirm); before it (TL-3) the link kept,
 *       flagged, «Save all» refused.
 *  (10) Page, a BUY cloned with its two charges, the BUY copy's asset changed in its Form → TL-3b: the BUY copy and its
 *       charge copies are an all-new group, so the charge copies take the new asset too (they stay under it, each on
 *       its own date); «Save all» passes, the originals unchanged (their asset included). Reverses TL-3's «no magic».
 *
 * testids relied on: transactions-page · tx-table · tx-charges-badge-<id>[data-expanded] · dt-row-checkbox-tx-<id> ·
 * row-actions-* · context-menu-action-{clone,mark-delete,edit-single} · selection-toolbar[data-selected-count] ·
 * toolbar-action-{clone,edit} · tx-bulk-modal · tx-bulk-modal-root[data-busy] · tx-bulk-body · tx-bulk-row-label
 * [data-charge-of] · tx-bulk-row-status[data-status] · tx-bulk-charge-state[data-state] · tx-bulk-date[data-date] ·
 * tx-bulk-charges-toggle-<rowId>[aria-expanded][data-charges-count] · dt-row-checkbox-<rowId> · tx-bulk-commit ·
 * tx-charges-modal-content[data-mode] · tx-charges-modal-all · tx-form-modal · tx-form-cancel · tx-form-save ·
 * tx-form-parent[data-parent-id] · tx-form-charges[data-state] · tx-form-charge-row[data-charge-id] ·
 * tx-form-charge-unlink-* · tx-form-cash-wrap · toast-warning · tx-form-asset(-trigger[data-disabled][aria-expanded]
 * /-search) · search-select-option-<id> · tx-form-parent[data-state] · tx-bulk-issues-header · tx-bulk-error ·
 * tx-bulk-issue[data-code] · tx-form-unlink-saved. The events are read from the app's ring (`window.__lf.events`): a
 * state, read after a presence barrier, never a console edge.
 * A saved Bulk row is found by the `#<id>` its ID cell shows; a copy by the description it shares with its original AND
 * the status «new» (`data-status="new"`): the copy of a row is never told apart by position. The verdict is the server:
 * the rows of the test's own broker, read back after the save.
 *
 * Every test works on an account of its own (a disposable user, a broker it owns, funded by its own DEPOSIT): every
 * row on that broker is the test's, so the afterEach deletes them all, then the account. The charges are seeded on days
 * of their own, apart from the BUY's (rule 4: a charge's date is free) and from today, so «the copy keeps its original's
 * date» cannot be told apart from «it took the parent's» or «it was reset to today».
 *
 * A single row cloned from the page opens its Form on top of the Bulk today (`autoForm: 'create'`): the tests that
 * clone one row assert it and close it — they pin that behaviour; the grid is their subject.
 */
import {expect, test, type APIRequestContext, type Locator, type Page} from '../fixtures/playwright';
import {navigateTo} from '../fixtures/auth-helpers';
import {eventSeq, waitForEvent, waitForSettled, type AppEvent} from '../fixtures/app-events';
import {optionsClosed} from '../fixtures/probe';
import {daysAgoIso} from '../fixtures/dates';
import {cleanupOwnedAccount, emptyOwnedAccount, jsonFrom, readTransactions, seededAssetId, type OwnedAccount} from '../fixtures/owned-pair';
import {COMMIT_PATH, openFundedAccount, readByIds, type ChargeTx, type CommitBody, type FundedAccount} from '../fixtures/linked-charges';

test.setTimeout(120_000);

// ---------------------------------------------------------------------------
// Seed: a BUY with linked charges on days of their own
// ---------------------------------------------------------------------------

type ChargeSpec = {key: string; type: 'FEE' | 'TAX'; amount: string; label: string; days: number};
type SeededCharge = ChargeSpec & {id: number; date: string; description: string};
type Seeded = FundedAccount & {buyId: number; buyDate: string; buyDescription: string; charges: Record<string, SeededCharge>; ids: number[]};

/** FEE and TAX on their own days (neither the BUY's nor today). */
const TWO_CHARGES: ChargeSpec[] = [
    {key: 'fee', type: 'FEE', amount: '-5', label: 'Fee A', days: 4},
    {key: 'tax', type: 'TAX', amount: '-2', label: 'Tax', days: 3},
];
/** (7): a second FEE beside them. */
const THREE_CHARGES: ChargeSpec[] = [...TWO_CHARGES, {key: 'feeB', type: 'FEE', amount: '-1', label: 'Fee B', days: 2}];
const BUY_DAYS = 6;

/** A funded account with a BUY and these charges committed linked to it in one batch (`ref` / `parent_ref`). The link
 *  and the dates are read back by id as the premise. */
async function seedBuyWithCharges(page: Page, request: APIRequestContext, owned: OwnedAccount, tag: string, specs: ChargeSpec[]): Promise<Seeded> {
    const funded = await openFundedAccount(page, request, owned, [], tag, 'TL3');
    const {broker, assetId, marker} = funded;
    const buyDate = daysAgoIso(BUY_DAYS);
    const buyDescription = `Buy ${marker}`;
    const body = await jsonFrom<CommitBody>(
        await page.request.post(COMMIT_PATH, {
            data: {
                creates: [
                    {ref: 'p', broker_id: broker.id, asset_id: assetId, type: 'BUY', date: buyDate, quantity: '10', cash: {code: 'USD', amount: '-100'}, description: buyDescription},
                    ...specs.map((c) => ({broker_id: broker.id, asset_id: assetId, type: c.type, date: daysAgoIso(c.days), quantity: '0', cash: {code: 'USD', amount: c.amount}, description: `${c.label} ${marker}`, parent_ref: 'p'})),
                ],
            },
        }),
        'commit the BUY with its linked charges',
    );
    expect(body.committed, `rolled back: ${JSON.stringify(body.issues ?? [])}`).toBe(true);
    const idAt = (index: number): number => {
        const id = body.results?.find((item) => item.operation === 'create' && item.index === index)?.ids?.[0];
        if (typeof id !== 'number') throw new Error(`no id for create #${index}: ${JSON.stringify(body.results)}`);
        return id;
    };
    const buyId = idAt(0);
    const charges: Record<string, SeededCharge> = {};
    specs.forEach((c, at) => {
        charges[c.key] = {...c, id: idAt(at + 1), date: daysAgoIso(c.days), description: `${c.label} ${marker}`};
    });
    const ids = [funded.depositId, buyId, ...Object.values(charges).map((c) => c.id)];

    // The premise, read back rather than inferred: every charge points at the BUY, on its own date; the BUY counts them.
    const back = await readByIds(page, ids);
    for (const c of Object.values(charges)) {
        expect(back.get(c.id)?.parent_transaction_id, `premise: ${c.label} is linked to the BUY`).toBe(buyId);
        expect(back.get(c.id)?.date, `premise: ${c.label} keeps its own date`).toBe(c.date);
        expect(c.date, 'premise: a charge is not on the BUY’s day').not.toBe(buyDate);
    }
    expect(back.get(buyId)?.charges_count, 'premise: the BUY counts its charges').toBe(specs.length);
    // The verdict and the cleanup read the broker's listing: it must return every seeded row, the charges included.
    const listed = new Set((await readTransactions(page, {broker_id: broker.id})).map((tx) => tx.id));
    expect(
        ids.filter((id) => !listed.has(id)),
        'premise: the broker listing returns every seeded row, charges included',
    ).toEqual([]);
    return {...funded, buyId, buyDate, buyDescription, charges, ids};
}

/** Every row on the test's own broker, as the server has it now. */
async function brokerRows(page: Page, s: Seeded): Promise<ChargeTx[]> {
    return (await readTransactions(page, {broker_id: s.broker.id})) as unknown as ChargeTx[];
}

/** The rows of the test's broker that the seed did not write: what the Bulk saved. */
async function newRowsOnBroker(page: Page, s: Seeded): Promise<ChargeTx[]> {
    const seeded = new Set(s.ids);
    return (await brokerRows(page, s)).filter((tx) => !seeded.has(tx.id));
}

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

/** Open the table's fold of the BUY so its charges are rows of the table. */
async function openTableFold(page: Page, s: Seeded): Promise<void> {
    const badge = txRow(page, s.buyId).getByTestId(`tx-charges-badge-${s.buyId}`);
    await expect(badge).toBeVisible({timeout: 8_000});
    if ((await badge.getAttribute('data-expanded')) !== 'true') await badge.click();
    await expect(badge).toHaveAttribute('data-expanded', 'true');
    for (const c of Object.values(s.charges)) await expect(txRow(page, c.id)).toBeVisible({timeout: 5_000});
}

async function ensureChecked(page: Page, id: number): Promise<void> {
    const checkbox = page.getByTestId('tx-table').getByTestId(`dt-row-checkbox-tx-${id}`);
    await expect(checkbox).toBeVisible({timeout: 8_000});
    if ((await checkbox.getAttribute('data-state')) !== 'checked') await checkbox.click();
    await expect(checkbox).toHaveAttribute('data-state', 'checked', {timeout: 5_000});
}

/** ⋮ on a table row → the action `actionId`. */
async function tableRowAction(page: Page, id: number, actionId: string): Promise<void> {
    const row = txRow(page, id);
    await expect(row).toBeVisible({timeout: 8_000});
    await row.hover();
    const kebab = row.getByTestId(/^row-actions-/);
    await expect(kebab).toBeVisible({timeout: 5_000});
    await kebab.click();
    const action = page.getByTestId(`context-menu-action-${actionId}`);
    await expect(action).toBeVisible({timeout: 5_000});
    await action.click();
}

/** The Bulk is open; ends on it visible. */
async function bulkOpened(page: Page): Promise<Locator> {
    const bulk = page.getByTestId('tx-bulk-modal');
    await expect(bulk).toBeVisible({timeout: 8_000});
    return bulk;
}

/** One row cloned from the page opens its Form on top of the Bulk (`autoForm: 'create'`): assert it, close it. */
async function closeCloneForm(page: Page): Promise<Locator> {
    const form = page.getByTestId('tx-form-modal');
    await expect(form, 'a single row cloned opens its Form').toBeVisible({timeout: 8_000});
    await form.getByTestId('tx-form-cancel').click();
    await expect(form).toBeHidden({timeout: 8_000});
    return form;
}

// ---------------------------------------------------------------------------
// The Bulk
// ---------------------------------------------------------------------------

/** The Bulk row of saved transaction `id`, by the `#id` its ID cell shows. */
function savedBulkRow(bulk: Locator, id: number): Locator {
    return bulk
        .getByTestId('tx-bulk-body')
        .locator('tr[data-row-id]')
        .filter({has: bulk.page().locator('td[data-column-id="id"]', {hasText: new RegExp(`#${id}\\b`)})});
}

/** The new rows of the Bulk carrying this description: the copies of the row that has it. */
function copyRows(bulk: Locator, description: string): Locator {
    const page = bulk.page();
    return bulk
        .getByTestId('tx-bulk-body')
        .locator('tr[data-row-id]')
        .filter({has: page.locator('td[data-column-id="description"]', {hasText: description})})
        .filter({has: page.locator('[data-testid="tx-bulk-row-status"][data-status="new"]')});
}

async function rowIdOf(row: Locator): Promise<string> {
    await expect(row).toHaveCount(1, {timeout: 10_000});
    const id = await row.getAttribute('data-row-id');
    if (!id) throw new Error('the Bulk row publishes no data-row-id');
    return id;
}

/** The events named `name` recorded after `since`, read from the app's ring: a state, so reading it after a presence
 *  barrier misses nothing. The ring must be installed, or an empty answer would prove nothing. */
async function eventsSince(page: Page, name: string, since: number): Promise<AppEvent[]> {
    const ring = await page.evaluate(() => (window as unknown as {__lf?: {events?: AppEvent[]}}).__lf?.events ?? null);
    if (!Array.isArray(ring)) throw new Error('the event ring (window.__lf.events) is not installed: an absent event would prove nothing');
    return ring.filter((event) => event.name === name && event.seq > since);
}

/** TL-10: the copy of a charge cloned alone is a free top-level row with no state badge, and nothing was said since
 *  `since` (no `tx.bulk.clone.charge-free`, no warning toast). Soft: the red lists every way it is not. Called after
 *  the copy is drawn (the presence barrier). */
async function expectFreeCopy(page: Page, copy: Locator, what: string, since: number): Promise<void> {
    await expect(copy, `${what} is drawn`).toHaveCount(1, {timeout: 10_000});
    await expect.soft(copy.getByTestId('tx-bulk-row-label'), `TL-10: ${what} is a top-level row`).not.toHaveAttribute('data-charge-of');
    await expect.soft(copy.getByTestId('tx-bulk-charge-state'), `TL-10: ${what} carries no state badge`).toHaveCount(0);
    expect.soft(await eventsSince(page, 'tx.bulk.clone.charge-free', since), `TL-10: ${what} — no tx.bulk.clone.charge-free event`).toEqual([]);
    await expect.soft(page.getByTestId('toast-warning'), `TL-10: ${what} — no warning toast`).toHaveCount(0);
}

/** `row` sits under the parent row `parentRow`: its label names it (`data-charge-of`), and it has its own checkbox (66 TL-4,
 *  P-2 = C: was «no checkbox»). */
async function expectUnder(row: Locator, parentRow: Locator, what: string): Promise<void> {
    const parentId = await rowIdOf(parentRow);
    await expect(row.getByTestId('tx-bulk-row-label'), `${what} is not under its parent`).toHaveAttribute('data-charge-of', parentId, {timeout: 10_000});
    await expect(row.locator('[data-testid^="dt-row-checkbox-"]'), `TL-4: ${what}, under its parent, has its own checkbox`).toHaveCount(1);
}

/** `row` is a top-level row: its label names no parent, and it can be selected. */
async function expectTopLevel(row: Locator, what: string): Promise<void> {
    await expect(row, `${what} is not a row of the Bulk`).toBeVisible({timeout: 10_000});
    await expect(row.getByTestId('tx-bulk-row-label'), `${what} is under a parent`).not.toHaveAttribute('data-charge-of');
    await expect(row.locator('[data-testid^="dt-row-checkbox-"]'), `${what} has no checkbox`).toHaveCount(1);
}

/** The chip of the parent row. */
async function chipOf(bulk: Locator, parentRow: Locator): Promise<Locator> {
    return bulk.getByTestId(`tx-bulk-charges-toggle-${await rowIdOf(parentRow)}`);
}

/** ⋮ on a Bulk row → the action `actionId`. */
async function bulkRowAction(bulk: Locator, row: Locator, actionId: string): Promise<void> {
    const rowId = await rowIdOf(row);
    await bulk.getByTestId(`row-actions-${rowId}`).click();
    const action = bulk.page().getByTestId(`context-menu-action-${actionId}`);
    await expect(action, `the row menu offers no «${actionId}»`).toBeVisible({timeout: 5_000});
    await action.click();
}

/** BUY and all its charges ticked in the table (its fold open) and opened in the Bulk with «Edit»: the group is open. */
async function openAllInBulk(page: Page, s: Seeded): Promise<Locator> {
    await openTable(page);
    await openTableFold(page, s);
    const ids = [s.buyId, ...Object.values(s.charges).map((c) => c.id)];
    for (const id of ids) await ensureChecked(page, id);
    await expect(page.getByTestId('selection-toolbar')).toHaveAttribute('data-selected-count', String(ids.length), {timeout: 5_000});
    const edit = page.getByTestId('toolbar-action-edit');
    await expect(edit).toBeEnabled({timeout: 5_000});
    await edit.click();
    const bulk = await bulkOpened(page);
    await waitForSettled(bulk.getByTestId('tx-bulk-modal-root'), 20_000);
    const chip = await chipOf(bulk, savedBulkRow(bulk, s.buyId));
    await expect(chip, 'premise: the charges brought with their parent open its group').toHaveAttribute('aria-expanded', 'true', {timeout: 10_000});
    return bulk;
}

/** «Save all»; the commit must succeed and the Bulk close. */
async function saveAll(page: Page, bulk: Locator): Promise<unknown> {
    await waitForSettled(bulk.getByTestId('tx-bulk-modal-root'), 20_000);
    const commit = bulk.getByTestId('tx-bulk-commit');
    await expect(commit).toBeEnabled({timeout: 10_000});
    const requestPromise = page.waitForRequest((req) => req.url().includes('/transactions/commit') && req.method() === 'POST', {timeout: 15_000});
    const responsePromise = page.waitForResponse((resp) => resp.url().includes('/transactions/commit') && resp.request().method() === 'POST', {timeout: 15_000});
    await commit.click();
    const payload = (await requestPromise).postDataJSON() as unknown;
    const body = (await (await responsePromise).json()) as CommitBody;
    expect(body.committed, `the batch rolled back: ${JSON.stringify(body.issues ?? [])} — payload ${JSON.stringify(payload)}`).toBe(true);
    await expect(bulk).toBeHidden({timeout: 10_000});
    return payload;
}

/** The single row of `rows` with this type and description. */
function only(rows: ChargeTx[], type: string, description: string, dump: string): ChargeTx {
    const found = rows.filter((tx) => tx.type === type && tx.description === description);
    expect(found, `exactly one new ${type} «${description}»: ${dump}`).toHaveLength(1);
    return found[0];
}

/** The originals are as seeded: each charge still on the BUY, on its own date; the BUY counts them. */
async function expectOriginalsUnchanged(page: Page, s: Seeded, extraCharges = 0): Promise<void> {
    const back = await readByIds(page, s.ids);
    for (const c of Object.values(s.charges)) {
        expect(back.get(c.id)?.parent_transaction_id, `the original ${c.label} still points at the original BUY`).toBe(s.buyId);
        expect(back.get(c.id)?.date).toBe(c.date);
    }
    expect(back.get(s.buyId)?.charges_count, 'the original BUY’s charges').toBe(Object.keys(s.charges).length + extraCharges);
}

// ---------------------------------------------------------------------------
// (9)/(10): a copy given another asset — free and unasked alone (9, TL-10), synced with its all-new group (10, TL-3b)
// ---------------------------------------------------------------------------

/** The seeded asset the copies are moved to: same currency as the BUY's Ethereum, so only the asset differs. */
const OTHER_ASSET = {ticker: 'BTC-USD', search: 'Bitcoin'};

/** The Form's asset select, narrowed by name and picked by id; ends on the list closed. */
async function pickAsset(page: Page, form: Locator, assetId: number): Promise<void> {
    const trigger = form.getByTestId('tx-form-asset-trigger');
    await expect(trigger).toHaveAttribute('data-disabled', 'false', {timeout: 8_000});
    if ((await trigger.getAttribute('aria-expanded')) !== 'true') await trigger.click();
    await expect(trigger).toHaveAttribute('aria-expanded', 'true');
    const search = form.getByTestId('tx-form-asset-search');
    await expect(search).toBeVisible({timeout: 5_000});
    await search.fill(OTHER_ASSET.search);
    const option = form.getByTestId('tx-form-asset').getByTestId(`search-select-option-${assetId}`);
    await expect(option).toBeVisible({timeout: 8_000});
    await option.click();
    await optionsClosed(page);
}

/** «Apply» in a Form open on top of the Bulk; ends on the Form closed. */
async function applyForm(form: Locator): Promise<void> {
    const apply = form.getByTestId('tx-form-save');
    await expect(apply).toBeEnabled({timeout: 8_000});
    await apply.click();
    await expect(form).toBeHidden({timeout: 8_000});
}

type SentCreate = {type?: string; description?: string; asset_id?: number | null; parent_transaction_id?: number; parent_ref?: string; ref?: string};
type RefusedIssue = {operation?: string; index?: number; code?: string; params?: {assetId?: number; parentAssetId?: number}};

/** «Save all», the batch and the answer captured as they are: the caller asserts what was sent before whether it was
 *  saved, so a refusal reads as the field that broke it. */
async function saveCaptured(page: Page, bulk: Locator): Promise<{payload: {creates?: SentCreate[]}; body: {committed?: boolean; issues?: RefusedIssue[]}}> {
    await waitForSettled(bulk.getByTestId('tx-bulk-modal-root'), 20_000);
    const commit = bulk.getByTestId('tx-bulk-commit');
    await expect(commit).toBeEnabled({timeout: 10_000});
    const requestPromise = page.waitForRequest((req) => req.url().includes('/transactions/commit') && req.method() === 'POST', {timeout: 15_000});
    const responsePromise = page.waitForResponse((resp) => resp.url().includes('/transactions/commit') && resp.request().method() === 'POST', {timeout: 15_000});
    await commit.click();
    const payload = (await requestPromise).postDataJSON() as {creates?: SentCreate[]};
    const body = (await (await responsePromise).json()) as {committed?: boolean; issues?: RefusedIssue[]};
    return {payload, body};
}

// ---------------------------------------------------------------------------
// The tests
// ---------------------------------------------------------------------------

test.describe('«Clona» carries the linked charges (TL-3); a charge alone is cloned free (TL-10)', () => {
    let owned = emptyOwnedAccount();
    let seeded: Seeded | null = null;

    test.beforeEach(() => {
        owned = emptyOwnedAccount();
        seeded = null;
    });

    // afterEach, not `finally`: it runs after a timeout too. Every row on the test's own broker is the test's (seeded or
    // saved by the Bulk): deleted together (a parent with its charges), then the account and its brokers.
    test.afterEach(async ({page, request}) => {
        try {
            if (owned.user && seeded) {
                const left = (await brokerRows(page, seeded)).map((tx) => tx.id);
                if (left.length > 0) await page.request.post(COMMIT_PATH, {data: {deletes: left}});
            }
        } finally {
            await cleanupOwnedAccount(page, request, owned);
        }
    });

    test('(1) page «Clona» on a BUY with two charges: three new rows, the copies under the BUY copy on their own dates; saved, the new BUY has two new charges', async ({page, request}) => {
        const s = (seeded = await seedBuyWithCharges(page, request, owned, 'tl3c1', TWO_CHARGES));
        const {fee, tax} = s.charges;

        await openTable(page);
        await tableRowAction(page, s.buyId, 'clone');
        const bulk = await bulkOpened(page);
        await closeCloneForm(page);

        const buyCopy = copyRows(bulk, s.buyDescription);
        await expect(buyCopy).toHaveCount(1, {timeout: 10_000});
        await expect(buyCopy.getByTestId('tx-bulk-date')).toHaveAttribute('data-date', s.buyDate);
        const chip = await chipOf(bulk, buyCopy);
        await expect(chip, 'the BUY copy carries its two charge copies').toHaveAttribute('data-charges-count', '2', {timeout: 10_000});
        await expect(chip, 'the copy’s group starts open').toHaveAttribute('aria-expanded', 'true');
        for (const c of [fee, tax]) {
            const copy = copyRows(bulk, c.description);
            await expect(copy, `one copy of ${c.label}`).toHaveCount(1, {timeout: 10_000});
            await expectUnder(copy, buyCopy, `the ${c.label} copy`);
            await expect(copy.getByTestId('tx-bulk-charge-state')).toHaveAttribute('data-state', 'linked');
            await expect(copy.getByTestId('tx-bulk-date'), `the ${c.label} copy keeps its original’s date`).toHaveAttribute('data-date', c.date);
        }
        // The Bulk holds this clone and nothing else: three rows, a count the test made.
        await expect(bulk.getByTestId('tx-bulk-body').locator('tr[data-row-id]')).toHaveCount(3);

        const payload = await saveAll(page, bulk);

        const fresh = await newRowsOnBroker(page, s);
        const dump = `new rows ${JSON.stringify(fresh)} — payload ${JSON.stringify(payload)}`;
        expect(fresh, dump).toHaveLength(3);
        const newBuy = only(fresh, 'BUY', s.buyDescription, dump);
        const newFee = only(fresh, 'FEE', fee.description, dump);
        const newTax = only(fresh, 'TAX', tax.description, dump);
        expect([newFee.parent_transaction_id, newTax.parent_transaction_id], `the new charges point at the new BUY: ${dump}`).toEqual([newBuy.id, newBuy.id]);
        expect(newBuy.charges_count, dump).toBe(2);
        expect([newBuy.date, newFee.date, newTax.date], 'every copy on its original’s date').toEqual([s.buyDate, fee.date, tax.date]);
        await expectOriginalsUnchanged(page, s);
    });

    // TL-10 reverses TL-3 here: the copy of a charge cloned alone is free, its parent is not cloned.
    test('(2) page «Clona» on a linked FEE alone: the copy is free (its Form links nothing, a top-level row, the BUY not cloned); saved with no parent, the BUY keeps two charges', async ({page, request}) => {
        const s = (seeded = await seedBuyWithCharges(page, request, owned, 'tl10c2', TWO_CHARGES));
        const {fee} = s.charges;

        await openTable(page);
        await openTableFold(page, s);
        const since = await eventSeq(page);
        await tableRowAction(page, fee.id, 'clone');
        const bulk = await bulkOpened(page);
        const form = page.getByTestId('tx-form-modal');
        await expect(form, 'a single row cloned opens its Form').toBeVisible({timeout: 8_000});
        const parent = form.getByTestId('tx-form-parent');
        await expect(parent, 'the copy is a FEE: its Form shows «Linked to»').toBeVisible({timeout: 8_000});
        await expect.soft(parent, 'TL-10: the copy’s Form names no parent').toHaveAttribute('data-state', 'empty', {timeout: 8_000});
        await expect.soft(parent, 'TL-10: no parent id').toHaveAttribute('data-parent-id', '');
        await closeCloneForm(page);

        const copy = copyRows(bulk, fee.description);
        await expectFreeCopy(page, copy, 'the FEE copy', since);
        await expect(copy.getByTestId('tx-bulk-date')).toHaveAttribute('data-date', fee.date);
        await expect(copyRows(bulk, s.buyDescription), 'TL-10: the BUY is not cloned').toHaveCount(0);

        const payload = await saveAll(page, bulk);

        const fresh = await newRowsOnBroker(page, s);
        const dump = `new rows ${JSON.stringify(fresh)} — payload ${JSON.stringify(payload)}`;
        expect(fresh, `only the FEE copy is saved: ${dump}`).toHaveLength(1);
        const newFee = only(fresh, 'FEE', fee.description, dump);
        expect(newFee.parent_transaction_id ?? null, `TL-10: the copy is saved with no parent: ${dump}`).toBeNull();
        expect(newFee.date).toBe(fee.date);
        await expectOriginalsUnchanged(page, s);
    });

    test('(3) page: the BUY and its FEE selected together → the FEE copied once, under the BUY copy; the TAX read and copied too', async ({page, request}) => {
        const s = (seeded = await seedBuyWithCharges(page, request, owned, 'tl3c3', TWO_CHARGES));
        const {fee, tax} = s.charges;

        await openTable(page);
        await openTableFold(page, s);
        await ensureChecked(page, s.buyId);
        await ensureChecked(page, fee.id);
        await expect(page.getByTestId('selection-toolbar')).toHaveAttribute('data-selected-count', '2', {timeout: 5_000});
        await page.getByTestId('toolbar-action-clone').click();
        const bulk = await bulkOpened(page);

        const buyCopy = copyRows(bulk, s.buyDescription);
        await expect(buyCopy).toHaveCount(1, {timeout: 10_000});
        await expect(await chipOf(bulk, buyCopy), 'the BUY copy carries the FEE copy and the TAX copy').toHaveAttribute('data-charges-count', '2', {timeout: 10_000});
        const feeCopy = copyRows(bulk, fee.description);
        await expect(feeCopy, 'the FEE is copied once, as part of the structure').toHaveCount(1);
        await expectUnder(feeCopy, buyCopy, 'the FEE copy');
        await expectUnder(copyRows(bulk, tax.description), buyCopy, 'the TAX copy');
        await expect(bulk.getByTestId('tx-bulk-body').locator('tr[data-row-id]')).toHaveCount(3);

        const payload = await saveAll(page, bulk);

        const fresh = await newRowsOnBroker(page, s);
        const dump = `new rows ${JSON.stringify(fresh)} — payload ${JSON.stringify(payload)}`;
        expect(fresh, dump).toHaveLength(3);
        const newBuy = only(fresh, 'BUY', s.buyDescription, dump);
        expect(only(fresh, 'FEE', fee.description, dump).parent_transaction_id, dump).toBe(newBuy.id);
        expect(only(fresh, 'TAX', tax.description, dump).parent_transaction_id, dump).toBe(newBuy.id);
        await expectOriginalsUnchanged(page, s);
    });

    test('(4) page: the read of the BUY’s charges fails → the BUY copy alone, the event and a warning toast', async ({page, request}) => {
        const s = (seeded = await seedBuyWithCharges(page, request, owned, 'tl3c4', TWO_CHARGES));

        await openTable(page);
        // Installed once the table is settled: only the read of the parent's charges fails, nothing the table needed.
        let hits = 0;
        const isChargesRead = (url: URL): boolean => url.pathname === '/api/v1/transactions' && url.searchParams.has('parent_ids');
        await page.route(isChargesRead, async (route) => {
            if (route.request().method() !== 'GET') return route.continue();
            hits += 1;
            await route.fulfill({status: 500, contentType: 'application/json', body: JSON.stringify({detail: 'injected by tx-clone-charges (4)'})});
        });

        const since = await eventSeq(page);
        await tableRowAction(page, s.buyId, 'clone');
        const event = await waitForEvent(page, 'tx.bulk.clone.charges-read-failed', {since, timeout: 15_000});
        expect(event.name).toBe('tx.bulk.clone.charges-read-failed');
        await expect.poll(() => hits, {message: 'the read of the parent’s charges was attempted'}).toBeGreaterThan(0);
        await expect(page.getByTestId('toast-warning'), 'the user is told the charges were not copied').toBeVisible({timeout: 5_000});

        const bulk = await bulkOpened(page);
        await closeCloneForm(page);
        const buyCopy = copyRows(bulk, s.buyDescription);
        await expect(buyCopy, 'the BUY is copied alone').toHaveCount(1, {timeout: 10_000});
        for (const c of Object.values(s.charges)) await expect(copyRows(bulk, c.description), `no copy of ${c.label}`).toHaveCount(0);
        await expect(bulk.getByTestId('tx-bulk-body').locator('tr[data-row-id]')).toHaveCount(1);
        await page.unroute(isChargesRead);
    });

    // TL-10 reverses TL-3 here: «Clona riga» on a charge under its parent gives a free copy.
    test('(5) Bulk «Clona riga» on a charge under its parent: the copy is a free top-level row, the parent still counts two, nothing said; saved with no parent', async ({page, request}) => {
        const s = (seeded = await seedBuyWithCharges(page, request, owned, 'tl10c5', TWO_CHARGES));
        const {fee} = s.charges;
        const bulk = await openAllInBulk(page, s);
        const buyRow = savedBulkRow(bulk, s.buyId);
        await expectUnder(savedBulkRow(bulk, fee.id), buyRow, 'premise: the FEE');

        const since = await eventSeq(page);
        await bulkRowAction(bulk, savedBulkRow(bulk, fee.id), 'clone');

        const copy = copyRows(bulk, fee.description);
        await expectFreeCopy(page, copy, 'the FEE copy', since);
        await expect(copy.getByTestId('tx-bulk-date')).toHaveAttribute('data-date', fee.date);
        await expect.soft(await chipOf(bulk, buyRow), 'TL-10: the BUY still counts its two charges').toHaveAttribute('data-charges-count', '2');
        await expect(copyRows(bulk, s.buyDescription), 'TL-10: the BUY is not cloned').toHaveCount(0);
        await expectUnder(savedBulkRow(bulk, fee.id), buyRow, 'the original FEE');

        const payload = await saveAll(page, bulk);

        const fresh = await newRowsOnBroker(page, s);
        const dump = `new rows ${JSON.stringify(fresh)} — payload ${JSON.stringify(payload)}`;
        expect(fresh, `only the FEE copy is saved: ${dump}`).toHaveLength(1);
        expect(only(fresh, 'FEE', fee.description, dump).parent_transaction_id ?? null, `TL-10: the copy is saved with no parent: ${dump}`).toBeNull();
        await expectOriginalsUnchanged(page, s);
    });

    // TL-10: the copy was already free here (TL-3: the «Link» rule refused a parent «del»); what changes is that nothing
    // is said any more — the event `tx.bulk.clone.charge-free` and its toast are gone.
    test('(6) Bulk: a charge under a parent «del» → «Clona riga» → the copy is free, and nothing is said (no event, no toast)', async ({page, request}) => {
        const s = (seeded = await seedBuyWithCharges(page, request, owned, 'tl10c6', TWO_CHARGES));
        const {fee} = s.charges;
        const bulk = await openAllInBulk(page, s);
        const buyRow = savedBulkRow(bulk, s.buyId);
        const feeRow = savedBulkRow(bulk, fee.id);

        // The BUY «del» with «Delete all»: its charges go «del» with it and stay under it.
        await bulkRowAction(bulk, buyRow, 'mark-delete');
        const panel = page.getByTestId('tx-charges-modal-content');
        await expect(panel).toHaveAttribute('data-mode', 'deleteParent', {timeout: 8_000});
        await panel.getByTestId('tx-charges-modal-all').click();
        await expect(panel).toBeHidden({timeout: 5_000});
        await expect(buyRow.getByTestId('tx-bulk-row-status')).toHaveAttribute('data-status', 'delete');
        await expectUnder(feeRow, buyRow, 'premise: the FEE');
        await expect(feeRow.getByTestId('tx-bulk-charge-state')).toHaveAttribute('data-state', 'del');

        const since = await eventSeq(page);
        await bulkRowAction(bulk, feeRow, 'clone');

        await expectFreeCopy(page, copyRows(bulk, fee.description), 'the FEE copy', since);
        await expect(feeRow.getByTestId('tx-bulk-charge-state'), 'the original FEE stays «del»').toHaveAttribute('data-state', 'del');
    });

    test('(7) Bulk «Clona riga» on a parent with one charge «del», one «scollega», one linked: only the linked one is copied', async ({page, request}) => {
        const s = (seeded = await seedBuyWithCharges(page, request, owned, 'tl3c7', THREE_CHARGES));
        const {fee, tax, feeB} = s.charges;
        const bulk = await openAllInBulk(page, s);
        const buyRow = savedBulkRow(bulk, s.buyId);

        // Fee A «del» on its own row.
        await bulkRowAction(bulk, savedBulkRow(bulk, fee.id), 'mark-delete');
        await expect(savedBulkRow(bulk, fee.id).getByTestId('tx-bulk-charge-state')).toHaveAttribute('data-state', 'del', {timeout: 5_000});
        // The TAX «scollega» in the BUY's Form.
        await bulkRowAction(bulk, buyRow, 'edit-single');
        const form = page.getByTestId('tx-form-modal');
        await expect(form).toBeVisible({timeout: 8_000});
        const section = form.getByTestId('tx-form-charges');
        await expect(section).toHaveAttribute('data-state', 'ready', {timeout: 8_000});
        const taxChip = section.locator(`[data-testid="tx-form-charge-row"][data-charge-id="${tax.id}"]`);
        await taxChip.locator('[data-testid^="tx-form-charge-unlink-"]').click();
        await expect(taxChip).toHaveCount(0);
        await expect(form.getByTestId('tx-form-save')).toBeEnabled({timeout: 8_000});
        await form.getByTestId('tx-form-save').click();
        await expect(form).toBeHidden({timeout: 8_000});
        await expect(savedBulkRow(bulk, tax.id).getByTestId('tx-bulk-charge-state'), 'premise: the TAX «scollega»').toHaveAttribute('data-state', 'unlink', {timeout: 8_000});
        await expect(savedBulkRow(bulk, feeB.id).getByTestId('tx-bulk-charge-state'), 'premise: Fee B linked').toHaveAttribute('data-state', 'linked');

        await bulkRowAction(bulk, buyRow, 'clone');

        const buyCopy = copyRows(bulk, s.buyDescription);
        await expect(buyCopy).toHaveCount(1, {timeout: 10_000});
        const feeBCopy = copyRows(bulk, feeB.description);
        await expect(feeBCopy, 'the linked charge is copied').toHaveCount(1, {timeout: 10_000});
        await expectUnder(feeBCopy, buyCopy, 'the Fee B copy');
        await expect(await chipOf(bulk, buyCopy), 'one charge copy under the BUY copy').toHaveAttribute('data-charges-count', '1');
        await expect(copyRows(bulk, fee.description), 'a charge «del» is not copied').toHaveCount(0);
        await expect(copyRows(bulk, tax.description), 'a charge «scollega» is not copied').toHaveCount(0);
    });

    // 📌 consultant, to confirm visually: trash on the parent copy takes the charge copies «Clona» brought while they
    // are untouched; a copy changed first stays, a free row.
    test('(8) Bulk: trash on the BUY copy → the untouched charge copy leaves with it; the copy whose amount changed stays, free', async ({page, request}) => {
        const s = (seeded = await seedBuyWithCharges(page, request, owned, 'tl3c8', TWO_CHARGES));
        const {fee, tax} = s.charges;
        const bulk = await openAllInBulk(page, s);

        await bulkRowAction(bulk, savedBulkRow(bulk, s.buyId), 'clone');
        const buyCopy = copyRows(bulk, s.buyDescription);
        await expect(buyCopy).toHaveCount(1, {timeout: 10_000});
        const feeCopy = copyRows(bulk, fee.description);
        const taxCopy = copyRows(bulk, tax.description);
        await expectUnder(feeCopy, buyCopy, 'the FEE copy');
        await expectUnder(taxCopy, buyCopy, 'the TAX copy');
        const buyCopyId = await rowIdOf(buyCopy);
        const taxCopyId = await rowIdOf(taxCopy);

        // The FEE copy's amount changed in its own Form.
        await bulkRowAction(bulk, feeCopy, 'edit-single');
        const form = page.getByTestId('tx-form-modal');
        await expect(form).toBeVisible({timeout: 8_000});
        const cash = form.getByTestId('tx-form-cash-wrap').locator('input[data-testid$="-amount"]');
        await expect(cash).toBeVisible({timeout: 5_000});
        await cash.fill('7');
        await cash.blur();
        await expect(cash).not.toHaveValue('');
        await expect(form.getByTestId('tx-form-save')).toBeEnabled({timeout: 8_000});
        await form.getByTestId('tx-form-save').click();
        await expect(form).toBeHidden({timeout: 8_000});

        await bulkRowAction(bulk, buyCopy, 'mark-delete');

        // Presence first: the changed FEE copy, now a row of its own — the barrier for the absences below.
        await expectTopLevel(copyRows(bulk, fee.description), 'the changed FEE copy');
        const body = bulk.getByTestId('tx-bulk-body');
        await expect(body.locator(`tr[data-row-id="${buyCopyId}"]`), 'the BUY copy left').toHaveCount(0);
        await expect(body.locator(`tr[data-row-id="${taxCopyId}"]`), 'the untouched TAX copy left with it').toHaveCount(0);
    });
    // Row 5 of the lot's table: a cloned charge whose copy gets another asset. TL-10: the copy is free, so there is no link
    // to ask about — no window (TL-12's, which reversed TL-3's «flagged, refused»), the asset changes at once.
    test('(9) page «Clona» on a linked FEE, the copy’s asset changed in its Form: no window, the asset changes at once; «Save all» saves the copy free on the other asset', async ({page, request}) => {
        const s = (seeded = await seedBuyWithCharges(page, request, owned, 'tl10c9', TWO_CHARGES));
        const {fee} = s.charges;
        const otherAssetId = await seededAssetId(page, OTHER_ASSET.ticker);
        expect(otherAssetId, 'premise: the other asset is not the BUY’s').not.toBe(s.assetId);

        await openTable(page);
        await openTableFold(page, s);
        await tableRowAction(page, fee.id, 'clone');
        const bulk = await bulkOpened(page);
        const form = page.getByTestId('tx-form-modal');
        await expect(form, 'a single row cloned opens its Form').toBeVisible({timeout: 8_000});
        const parent = form.getByTestId('tx-form-parent');
        await expect(parent, 'the copy is a FEE: its Form shows «Linked to»').toBeVisible({timeout: 8_000});
        await expect.soft(parent, 'TL-10: the copy is free, its Form names no parent').toHaveAttribute('data-state', 'empty', {timeout: 8_000});
        const trigger = form.getByTestId('tx-form-asset-trigger');
        const assetBefore = ((await trigger.textContent()) ?? '').trim();

        await pickAsset(page, form, otherAssetId);

        // Presence first: the asset on screen is the new one — the barrier for the absence of the window.
        await expect(trigger, 'TL-10: the asset changes at once').not.toHaveText(assetBefore, {timeout: 8_000});
        await expect(page.getByTestId('tx-form-unlink-saved'), 'TL-10: no window — there is no link to break').toBeHidden();
        await applyForm(form);

        const copy = copyRows(bulk, fee.description);
        await expect(copy).toHaveCount(1, {timeout: 10_000});
        await expect.soft(copy.getByTestId('tx-bulk-row-label'), 'TL-10: the copy is a top-level row').not.toHaveAttribute('data-charge-of');
        const payload = (await saveAll(page, bulk)) as {creates?: SentCreate[]};
        const dump = `payload ${JSON.stringify(payload)}`;
        expect(payload.creates, dump).toHaveLength(1);
        const sent = payload.creates?.[0];
        expect([sent?.type, sent?.asset_id, sent?.parent_transaction_id ?? null, sent?.parent_ref ?? null], `the copy is sent free, with the other asset: ${dump}`).toEqual(['FEE', otherAssetId, null, null]);
        const fresh = await newRowsOnBroker(page, s);
        const saved = only(fresh, 'FEE', fee.description, `${dump} — new rows ${JSON.stringify(fresh)}`);
        expect([saved.asset_id, saved.parent_transaction_id ?? null], dump).toEqual([otherAssetId, null]);
        await expectOriginalsUnchanged(page, s);
    });

    // TL-3b (developer's rule, reversing TL-3's «no magic»): the BUY copy and its two charge copies are an all-new group,
    // so the asset changed in the BUY copy's Form is written on the charge copies too. «Save all» passes; each charge copy
    // keeps its own date; the originals are untouched.
    test('(10) page «Clona» on a BUY with two charges, the BUY copy’s asset changed in its Form: the charge copies take it (all-new group); «Save all» passes, each copy on its own date, the originals unchanged', async ({page, request}) => {
        const s = (seeded = await seedBuyWithCharges(page, request, owned, 'tl3c10', TWO_CHARGES));
        const {fee, tax} = s.charges;
        const otherAssetId = await seededAssetId(page, OTHER_ASSET.ticker);
        expect(otherAssetId, 'premise: the other asset is not the BUY’s').not.toBe(s.assetId);

        await openTable(page);
        await tableRowAction(page, s.buyId, 'clone');
        const bulk = await bulkOpened(page);
        await closeCloneForm(page);
        const buyCopy = copyRows(bulk, s.buyDescription);
        await expect(buyCopy).toHaveCount(1, {timeout: 10_000});
        const chip = await chipOf(bulk, buyCopy);
        await expect(chip, 'premise: the BUY copy carries its two charge copies').toHaveAttribute('data-charges-count', '2', {timeout: 10_000});

        // The BUY copy's own Form: its two charges listed, its asset changed, applied.
        await bulkRowAction(bulk, buyCopy, 'edit-single');
        const form = page.getByTestId('tx-form-modal');
        await expect(form).toBeVisible({timeout: 8_000});
        const section = form.getByTestId('tx-form-charges');
        await expect(section).toHaveAttribute('data-state', 'ready', {timeout: 8_000});
        await expect(section.getByTestId('tx-form-charge-row'), 'premise: the Form lists the two charge copies').toHaveCount(2);
        await pickAsset(page, form, otherAssetId);
        await expect(section.getByTestId('tx-form-charge-row'), 'the asset change keeps the charges in the Form').toHaveCount(2);
        await applyForm(form);

        // The grid: both copies still under the BUY copy, linked.
        await expect(chip, 'the BUY copy still carries both copies').toHaveAttribute('data-charges-count', '2');
        for (const c of [fee, tax]) {
            const copy = copyRows(bulk, c.description);
            await expectUnder(copy, buyCopy, `the ${c.label} copy`);
            await expect(copy.getByTestId('tx-bulk-charge-state')).toHaveAttribute('data-state', 'linked');
        }

        const {payload, body} = await saveCaptured(page, bulk);
        const dump = `payload ${JSON.stringify(payload)} — answer ${JSON.stringify(body)}`;
        const creates = payload.creates ?? [];
        expect(creates, dump).toHaveLength(3);
        const sent = (type: string, description: string): SentCreate => {
            const found = creates.filter((item) => item.type === type && item.description === description);
            expect(found, `the payload holds one ${type} «${description}»: ${dump}`).toHaveLength(1);
            return found[0];
        };
        const [buySent, feeSent, taxSent] = [sent('BUY', s.buyDescription), sent('FEE', fee.description), sent('TAX', tax.description)];
        expect(buySent.ref, `the BUY copy carries a ref: ${dump}`).toBeTruthy();
        expect([buySent.asset_id, feeSent.asset_id, taxSent.asset_id], `the whole group is sent with the other asset: ${dump}`).toEqual([otherAssetId, otherAssetId, otherAssetId]);
        expect([feeSent.parent_ref, taxSent.parent_ref], `the charge copies are sent under the BUY copy: ${dump}`).toEqual([buySent.ref, buySent.ref]);
        expect(body.committed, `the batch was refused: ${dump}`).toBe(true);
        await expect(bulk).toBeHidden({timeout: 10_000});

        const fresh = await newRowsOnBroker(page, s);
        const rowsDump = `new rows ${JSON.stringify(fresh)} — ${dump}`;
        expect(fresh, rowsDump).toHaveLength(3);
        const newBuy = only(fresh, 'BUY', s.buyDescription, rowsDump);
        const newFee = only(fresh, 'FEE', fee.description, rowsDump);
        const newTax = only(fresh, 'TAX', tax.description, rowsDump);
        expect([newBuy.asset_id, newFee.asset_id, newTax.asset_id], `saved with the other asset: ${rowsDump}`).toEqual([otherAssetId, otherAssetId, otherAssetId]);
        expect([newFee.parent_transaction_id, newTax.parent_transaction_id], `the new charges point at the new BUY: ${rowsDump}`).toEqual([newBuy.id, newBuy.id]);
        expect([newBuy.date, newFee.date, newTax.date], 'every copy on its original’s date').toEqual([s.buyDate, fee.date, tax.date]);
        // The originals as seeded, their asset included.
        await expectOriginalsUnchanged(page, s);
        const back = await readByIds(page, [s.buyId, fee.id, tax.id]);
        expect(
            [s.buyId, fee.id, tax.id].map((id) => back.get(id)?.asset_id),
            'the originals keep their asset',
        ).toEqual([s.assetId, s.assetId, s.assetId]);
    });
});
