/**
 * tx-wac-formmodal.spec.ts — FormModal WAC Payload E2E Tests (FM1-FM9)
 *
 * Tests WAC cost_basis_mode propagation from FormModal to validate/commit payload.
 * Covers Bug F2 partner rows + Bug 9-10-11 resolution validation.
 *
 * FM1: BUY via FormModal → validate → cost_basis_mode ABSENT
 * FM2: SELL via FormModal → validate → cost_basis_mode ABSENT
 * FM3: TRANSFER pair via FormModal → validate → receiver has cost_basis_mode: "auto"
 * FM4: ADJUSTMENT+ via FormModal → validate → cost_basis_mode: "auto"
 * FM5: ADJUSTMENT- via FormModal → validate → cost_basis_mode ABSENT
 * FM6: DB rows with saved cost_basis_override → BulkModal cell shows manual value
 * FM7: Toggle Auto→Manual on TRANSFER receiver → payload has cost_basis_override, no mode
 * FM8: DEPOSIT via FormModal → validate → no cost_basis_mode
 * FM9: BUY via FormModal → validate OK → no costBasisModeIncompatible issue
 *
 * Prerequisites: backend test mode, mock data populated.
 * Mock data contract: e2e_test_user has OWNER/EDITOR on Interactive Brokers + Directa SIM.
 * Apple (AAPL) is a known asset with price history and existing BUY transactions.
 */
import {expect, test, type Page, type Request} from '../fixtures/playwright';
import {login, navigateTo} from '../fixtures/auth-helpers';
import {waitForSettled, waitForValidateRun} from '../fixtures/app-events';
import {TEST_USER} from '../fixtures/test-users';
import {uniqueSuffix} from '../fixtures/unique';
import {trackTransactionWrites, type TransactionWriteTracker} from '../fixtures/db-cleanup';

test.setTimeout(60_000);

// ---------------------------------------------------------------------------
// Constants
// ---------------------------------------------------------------------------

const BROKER_FROM = 'Interactive Brokers';
const BROKER_TO = 'Directa SIM';
const ASSET_NAME = 'Apple';

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------

async function goToTransactions(page: Page, query = '?page_size=200') {
    await navigateTo(page, `/transactions${query}`);
    await waitForSettled(page.getByTestId('transactions-page'), 20_000);
    await Promise.race([page.getByTestId('tx-table').waitFor({state: 'visible', timeout: 20_000}), page.getByTestId('tx-loading').waitFor({state: 'hidden', timeout: 20_000})]).catch(() => {});
}

async function openCreateFlow(page: Page) {
    await page.getByTestId('tx-add-button').click();
    await expect(page.getByTestId('tx-form-modal')).toBeVisible({timeout: 5_000});
}

/**
 * A SearchSelect has no "I committed" event, but its option list is torn down
 * when a choice lands, and the field cascade the choice triggers re-renders
 * before that. Waiting for the list to go is therefore a real barrier.
 */
async function optionListClosed(page: Page) {
    await expect(page.locator('[data-testid^="search-select-option-"]')).toHaveCount(0, {timeout: 5_000});
}

async function selectType(page: Page, typeCode: string) {
    const typeButton = page.getByTestId('tx-form-type');
    await typeButton.click();
    await page.getByTestId(`search-select-option-${typeCode}`).click();
    await optionListClosed(page);
}

async function pickFirstBroker(page: Page) {
    const brokerWrap = page.getByTestId('tx-form-broker-wrap');
    await brokerWrap.locator('button, [role="combobox"]').first().click();
    const option = page.locator('[data-testid^="search-select-option-"]', {hasText: BROKER_FROM});
    await expect(option.first()).toBeVisible({timeout: 3_000});
    await option.first().click();
    await optionListClosed(page);
}

async function pickBrokerInPanel(page: Page, panelTestid: string, brokerName: string) {
    const panel = page.getByTestId(panelTestid);
    const trigger = panel.locator('[role="combobox"]').first();
    await expect(trigger).toBeVisible({timeout: 3_000});
    await trigger.click();
    const option = page.locator('[data-testid^="search-select-option-"]', {hasText: brokerName});
    await expect(option.first()).toBeVisible({timeout: 3_000});
    await option.first().click();
    await optionListClosed(page);
}

async function pickAssetByName(page: Page, name: string) {
    const assetWrap = page.getByTestId('tx-form-asset-wrap');
    await assetWrap.locator('button, [role="combobox"]').first().click();
    // The asset select searches inline: its search box is the open trigger itself, so
    // it is always there. Probing for it, and clicking "the first asset" when the probe
    // expired, picked whatever sorted first — a neighbour's asset, under concurrency.
    const searchInput = page.getByTestId('tx-form-asset-search');
    await expect(searchInput).toBeVisible({timeout: 3_000});
    await searchInput.fill(name);
    // The list is debounced; the named entry arriving *is* the settle.
    const option = page.locator('[data-testid^="search-select-option-"]', {hasText: name}).first();
    await expect(option).toBeVisible({timeout: 5_000});
    await option.click();
    await optionListClosed(page);
}

async function fillQuantity(page: Page, qty: string) {
    const qtyInput = page.getByTestId('tx-form-quantity');
    await expect(qtyInput).toBeVisible({timeout: 2_000});
    await qtyInput.fill(qty);
    await qtyInput.blur();
    await expect(qtyInput).not.toHaveValue('');
}

async function fillCash(page: Page, amount: string) {
    const cashWrap = page.getByTestId('tx-form-cash-wrap');
    await expect(cashWrap).toBeVisible({timeout: 2_000});
    const cashInput = cashWrap.locator('input[data-testid$="-amount"]').first();
    await expect(cashInput).toBeVisible({timeout: 1_000});
    await cashInput.fill(amount);
    await cashInput.blur();
    await expect(cashInput).not.toHaveValue('');
}

async function applyFormModal(page: Page) {
    const saveBtn = page.getByTestId('tx-form-save');
    await expect(saveBtn).toBeVisible({timeout: 3_000});
    await expect(saveBtn).toBeEnabled({timeout: 5_000});
    await saveBtn.click();
    await expect(page.getByTestId('tx-form-modal')).not.toBeVisible({timeout: 10_000});
}

/** Wait for WAC cell to resolve (not showing "…" placeholder). */
async function waitForWacResolved(page: Page) {
    const root = page.getByTestId('tx-bulk-modal-root');
    // `data-busy` alone is not enough: before the debounce arms nothing is
    // queued and nothing is in flight, so the modal looks settled while the
    // cell still holds its placeholder. `data-validate-runs` is monotonic —
    // "at least one run completed" is a state, safe to read late.
    await expect(root).not.toHaveAttribute('data-validate-runs', '0', {timeout: 25_000});
    await waitForSettled(root, 25_000);
    // Presenza e stato separati: in modalità auto la cella esiste sempre e
    // pubblica 'pending' | 'ready' | 'empty'. Il selettore composto li faceva
    // collassare in «element(s) not found», che non distingue «ancora lento»
    // da «questa riga un WAC non ce l'ha».
    const autoCell = page.locator('[data-testid="tx-bulk-cost-basis-auto"]').first();
    await expect(autoCell).toBeVisible({timeout: 20_000});
    await expect(autoCell).toHaveAttribute('data-state', 'ready', {timeout: 20_000});
}

/**
 * Stamp the draft in the FormModal with a description only this test knows.
 *
 * The BulkModal orders rows of one date by a tie-break the test does not control,
 * so "the TRANSFER is the last row" was a coin toss (C4). The marker is identity:
 * user-entered content, never translated, shared by both legs of a TRANSFER, and
 * carried through every re-edit. It lives in the collapsible optional `<details>`:
 * read its real `open` state rather than clicking blind, which would close it.
 */
async function fillDescription(page: Page, text: string) {
    const details = page.locator('details:has([data-testid="tx-form-optional-toggle"])');
    await expect(details).toBeVisible({timeout: 3_000});
    if (!(await details.evaluate((el) => (el as HTMLDetailsElement).open))) await page.getByTestId('tx-form-optional-toggle').click();
    await expect(details).toHaveAttribute('open', '');
    const description = page.getByTestId('tx-form-description');
    await description.fill(text);
    await expect(description).toHaveValue(text);
}

/** Double-click the one BulkModal row that carries `marker` to open it in the FormModal. */
async function dblClickBulkRow(page: Page, marker: string) {
    const row = page.locator('[data-testid="tx-bulk-modal"] tbody tr[data-row-id]').filter({hasText: marker});
    await expect(row).toHaveCount(1, {timeout: 5_000});
    await row.dblclick();
    await expect(page.getByTestId('tx-form-modal')).toBeVisible({timeout: 5_000});
}

/** Commit the open BulkModal; returns the ids of the rows the commit created. */
async function commitBulkModal(page: Page): Promise<number[]> {
    const commitBtn = page.getByTestId('tx-bulk-commit');
    await expect(commitBtn).toBeEnabled({timeout: 8_000});

    const responsePromise = page.waitForResponse((resp) => resp.url().includes('/transactions/commit') && resp.request().method() === 'POST', {timeout: 15_000});
    await commitBtn.click();
    const resp = await responsePromise;
    const body = await resp.json();
    expect(body.committed).toBe(true);

    await expect(page.getByTestId('tx-bulk-modal')).not.toBeVisible({timeout: 10_000});
    const results = (body.results ?? []) as Array<{operation: string; ids?: number[]; status?: string}>;
    return results.filter((r) => r.operation === 'create' && r.status === 'success').flatMap((r) => r.ids ?? []);
}

/**
 * The TRANSFER pair among the rows a commit created, read back from the backend.
 * The giver is the leg leaving the source broker — negative quantity, the same
 * rule the table uses to put it first.
 */
async function committedTransferPair(page: Page, createdIds: number[]): Promise<{giverId: number; receiverId: number}> {
    const res = await page.request.get(`/api/v1/transactions?${createdIds.map((id) => `ids=${id}`).join('&')}`);
    expect(res.ok(), `GET /transactions?ids=… answered ${res.status()}`).toBe(true);
    const rows = (await res.json()) as Array<{id: number; type: string; quantity: string | number; related_transaction_id?: number | null}>;
    const giver = rows.find((t) => t.type === 'TRANSFER' && Number(t.quantity) < 0);
    expect(giver, `the commit must have created a TRANSFER giver (created ids: ${createdIds.join(', ')})`).toBeTruthy();
    const receiverId = giver!.related_transaction_id;
    expect(receiverId != null && createdIds.includes(receiverId), `the giver's partner ${receiverId} must be a row this commit created`).toBe(true);
    return {giverId: giver!.id, receiverId: receiverId!};
}

/** Intercept the next validate request and return the parsed JSON body. */
async function captureValidatePayload(page: Page, action: () => Promise<void>): Promise<Record<string, unknown>> {
    const requestPromise = page.waitForRequest((req) => req.url().includes('/transactions/validate') && req.method() === 'POST', {timeout: 10_000});
    await action();
    const req = await requestPromise;
    return req.postDataJSON();
}

/** Intercept the next validate response and return the parsed JSON body. */
async function captureValidateResponse(page: Page, action: () => Promise<void>): Promise<Record<string, unknown>> {
    const responsePromise = page.waitForResponse((resp) => resp.url().includes('/transactions/validate') && resp.request().method() === 'POST', {timeout: 10_000});
    await action();
    const resp = await responsePromise;
    return resp.json();
}

// ---------------------------------------------------------------------------
// Tests
// ---------------------------------------------------------------------------

test.describe('FormModal WAC Payload Tests', () => {
    // Whoever commits, cleans up. FM6 commits a real BUY and a TRANSFER pair into
    // TEST_USER's seeded brokers, and `Transaction` is global: left there, they
    // shift the NAV, positions, counts and pages of every later test, and the
    // txHygiene net that used to hide them exists only at one worker. The tracker
    // records the rows this page's commits create and deletes exactly those, at any
    // worker count. It starts after login (it reads through `page.request`, which
    // needs the session cookie) and so before any commit; `afterEach` runs for a
    // red test too.
    let txWrites: TransactionWriteTracker | undefined;

    test.beforeEach(async ({page}) => {
        await login(page, TEST_USER);
        txWrites = await trackTransactionWrites(page);
        await goToTransactions(page);
    });

    test.afterEach(async () => {
        const tracker = txWrites;
        txWrites = undefined;
        await tracker?.cleanup();
    });

    test('FM1 — BUY via FormModal → cost_basis_mode ABSENT', async ({page}) => {
        await openCreateFlow(page);
        await selectType(page, 'BUY');
        await pickFirstBroker(page);
        await pickAssetByName(page, ASSET_NAME);
        await fillQuantity(page, '10');
        await fillCash(page, '500');

        // Intercept validate payload when saving FormModal
        const payload = await captureValidatePayload(page, async () => {
            await applyFormModal(page);
        });

        // BUY does not send cost_basis_mode
        const creates = (payload.creates ?? []) as Record<string, unknown>[];
        expect(creates.length).toBeGreaterThan(0);
        for (const item of creates) {
            expect(item).not.toHaveProperty('cost_basis_mode');
        }
    });

    test('FM2 — SELL via FormModal → cost_basis_mode ABSENT', async ({page}) => {
        await openCreateFlow(page);
        await selectType(page, 'SELL');
        await pickFirstBroker(page);
        await pickAssetByName(page, ASSET_NAME);
        await fillQuantity(page, '1');
        await fillCash(page, '100');

        const payload = await captureValidatePayload(page, async () => {
            await applyFormModal(page);
        });

        const creates = (payload.creates ?? []) as Record<string, unknown>[];
        expect(creates.length).toBeGreaterThan(0);
        for (const item of creates) {
            expect(item).not.toHaveProperty('cost_basis_mode');
        }
    });

    test('FM3 — TRANSFER pair via FormModal → receiver has cost_basis_mode: "auto"', async ({page}) => {
        // First create a BUY so WAC pool exists
        await openCreateFlow(page);
        await selectType(page, 'BUY');
        await pickFirstBroker(page);
        await pickAssetByName(page, ASSET_NAME);
        await fillQuantity(page, '10');
        await fillCash(page, '1000');
        await applyFormModal(page);
        await expect(page.getByTestId('tx-bulk-modal')).toBeVisible({timeout: 5_000});
        // The BUY's apply schedules a validate of its own. `captureValidatePayload`
        // below returns the *next* validate request, whoever caused it — so if the
        // BUY's is still queued when the listener registers, the test inspects a
        // payload containing only the BUY and reports "no TRANSFER receiver".
        // That is the failure seen under load, and it fails fast (3.5 s) precisely
        // because the wrong request arrives early. Let the first run finish.
        await waitForValidateRun(page.getByTestId('tx-bulk-modal-root'), 0);

        // Now add a TRANSFER row; intercept the validate that fires after apply
        await page.getByTestId('tx-bulk-add-row').click();
        await expect(page.getByTestId('tx-form-modal')).toBeVisible({timeout: 5_000});
        await selectType(page, 'TRANSFER');
        await pickBrokerInPanel(page, 'tx-form-dual-from', BROKER_FROM);
        await pickBrokerInPanel(page, 'tx-form-dual-to', BROKER_TO);
        await pickAssetByName(page, ASSET_NAME);
        await fillQuantity(page, '5');

        const payload = await captureValidatePayload(page, async () => {
            await applyFormModal(page);
        });

        // Payload should contain creates for the TRANSFER pair
        const creates = (payload.creates ?? []) as Record<string, unknown>[];
        // Find the receiver item (positive quantity)
        const receiver = creates.find((c) => Number(c.quantity) > 0 && c.type === 'TRANSFER');
        expect(receiver, 'Must find TRANSFER receiver in creates').toBeTruthy();
        expect(receiver!.cost_basis_mode).toBe('auto-detail');

        // Wait for WAC to resolve in BulkModal
        await waitForWacResolved(page);

        // WAC auto cell should show a calculated value
        const autoCell = page.locator('[data-testid="tx-bulk-cost-basis-auto"][data-state="ready"]').first();
        const cellText = await autoCell.textContent();
        expect(cellText).toMatch(/💡\s*[\d.,]+/);
    });

    test('FM4 — ADJUSTMENT+ via FormModal → cost_basis_mode: "auto"', async ({page}) => {
        await openCreateFlow(page);
        await selectType(page, 'ADJUSTMENT');
        await pickFirstBroker(page);
        await pickAssetByName(page, ASSET_NAME);
        await fillQuantity(page, '5');

        // ADJUSTMENT shows the cost basis inline section — default mode is auto
        const costBasisSection = page.getByTestId('tx-form-cost-basis-inline');
        await expect(costBasisSection).toBeVisible({timeout: 3_000});

        const payload = await captureValidatePayload(page, async () => {
            await applyFormModal(page);
        });

        const creates = (payload.creates ?? []) as Record<string, unknown>[];
        expect(creates.length).toBeGreaterThan(0);
        // ADJUSTMENT+ (positive qty) with auto mode should send cost_basis_mode
        const adjItem = creates.find((c) => c.type === 'ADJUSTMENT');
        expect(adjItem, 'Must find ADJUSTMENT in creates').toBeTruthy();
        expect(adjItem!.cost_basis_mode).toBe('auto-detail');
    });

    test('FM5 — ADJUSTMENT- via FormModal → cost_basis_mode ABSENT', async ({page}) => {
        await openCreateFlow(page);
        await selectType(page, 'ADJUSTMENT');
        await pickFirstBroker(page);
        await pickAssetByName(page, ASSET_NAME);
        await fillQuantity(page, '-3');

        const payload = await captureValidatePayload(page, async () => {
            await applyFormModal(page);
        });

        const creates = (payload.creates ?? []) as Record<string, unknown>[];
        expect(creates.length).toBeGreaterThan(0);
        // ADJUSTMENT- (negative qty) should NOT send cost_basis_mode
        const adjItem = creates.find((c) => c.type === 'ADJUSTMENT');
        expect(adjItem, 'Must find ADJUSTMENT in creates').toBeTruthy();
        expect(adjItem).not.toHaveProperty('cost_basis_mode');
    });

    test('FM6 — DB rows with saved cost_basis show manual value in BulkModal', async ({page}) => {
        // Create BUY + TRANSFER with auto WAC, then commit
        await openCreateFlow(page);
        await selectType(page, 'BUY');
        await pickFirstBroker(page);
        await pickAssetByName(page, ASSET_NAME);
        await fillQuantity(page, '10');
        await fillCash(page, '1000');
        await applyFormModal(page);
        await expect(page.getByTestId('tx-bulk-modal')).toBeVisible({timeout: 5_000});

        await page.getByTestId('tx-bulk-add-row').click();
        await expect(page.getByTestId('tx-form-modal')).toBeVisible({timeout: 5_000});
        await selectType(page, 'TRANSFER');
        await pickBrokerInPanel(page, 'tx-form-dual-from', BROKER_FROM);
        await pickBrokerInPanel(page, 'tx-form-dual-to', BROKER_TO);
        await pickAssetByName(page, ASSET_NAME);
        await fillQuantity(page, '5');
        await applyFormModal(page);
        await waitForWacResolved(page);

        // Commit to DB — the answer names the rows this test now owns.
        const createdIds = await commitBulkModal(page);

        // Open the committed pair by those ids. Scanning the table for "the first
        // Apple pair from today" took whichever pair sorted first: a neighbour's
        // under concurrency — one its owner may delete while this test reads it — or
        // a seeded one, and then the manual cell asserted below was somebody else's.
        const {giverId, receiverId} = await committedTransferPair(page, createdIds);
        await goToTransactions(page, `?id_min=${Math.min(giverId, receiverId)}&id_max=${Math.max(giverId, receiverId)}`);

        // Select and open in BulkModal (Edit)
        const giverCheckbox = page.getByTestId('tx-table').getByTestId(`dt-row-checkbox-tx-${giverId}`);
        await expect(giverCheckbox, 'the committed giver row must be on screen').toBeVisible({timeout: 10_000});
        await giverCheckbox.click();
        await expect(giverCheckbox).toHaveAttribute('data-state', 'checked');
        const editBtn = page.locator('[data-testid="toolbar-action-edit"]');
        await expect(editBtn).toBeVisible({timeout: 2_000});
        await editBtn.click();
        await expect(page.getByTestId('tx-bulk-modal')).toBeVisible({timeout: 5_000});
        await waitForSettled(page.getByTestId('tx-bulk-modal-root'));

        // DB-saved cost_basis → cell should show manual value (not "—")
        const manualCell = page.locator('[data-testid="tx-bulk-cost-basis-manual"]').first();
        await expect(manualCell).toBeVisible({timeout: 5_000});
    });

    test('FM7 — Toggle Auto→Manual on TRANSFER receiver propagates override', async ({page}) => {
        const transferMarker = `FM7 transfer ${uniqueSuffix()}`;
        // Create BUY + TRANSFER
        await openCreateFlow(page);
        await selectType(page, 'BUY');
        await pickFirstBroker(page);
        await pickAssetByName(page, ASSET_NAME);
        await fillQuantity(page, '10');
        await fillCash(page, '1000');
        await applyFormModal(page);
        await expect(page.getByTestId('tx-bulk-modal')).toBeVisible({timeout: 5_000});

        await page.getByTestId('tx-bulk-add-row').click();
        await expect(page.getByTestId('tx-form-modal')).toBeVisible({timeout: 5_000});
        await selectType(page, 'TRANSFER');
        await pickBrokerInPanel(page, 'tx-form-dual-from', BROKER_FROM);
        await pickBrokerInPanel(page, 'tx-form-dual-to', BROKER_TO);
        await pickAssetByName(page, ASSET_NAME);
        await fillQuantity(page, '5');
        await fillDescription(page, transferMarker);
        await applyFormModal(page);
        await waitForWacResolved(page);

        // Open the TRANSFER row in FormModal for editing — by its marker: BUY and
        // TRANSFER share a date, so which of the two is "last" is not ours to assume.
        await dblClickBulkRow(page, transferMarker);

        // Toggle to manual mode. That toggle is the subject, and the receiver's cost-basis
        // section renders it whenever the form is editable (WacPreviewSection hides it only
        // when disabled, i.e. in view mode): assert it rather than probe for it — a probe
        // that expired skipped the toggle, and the amount typed below would still have
        // carried the test through.
        const manualToggle = page.getByTestId('tx-form-cost-basis-toggle-manual');
        await expect(manualToggle).toBeVisible({timeout: 3_000});
        await manualToggle.click();
        await expect(manualToggle).toHaveAttribute('aria-checked', 'true');

        // Fill manual cost basis amount
        const amountInput = page.getByTestId('tx-form-cost-basis-input-amount');
        await expect(amountInput).toBeVisible({timeout: 2_000});
        await amountInput.fill('250');
        await amountInput.blur();
        await expect(amountInput).not.toHaveValue('');

        // Save and intercept validate payload
        const payload = await captureValidatePayload(page, async () => {
            await applyFormModal(page);
        });

        // The receiver item should have cost_basis_override and NOT cost_basis_mode: "auto"
        const creates = (payload.creates ?? []) as Record<string, unknown>[];
        const receiver = creates.find((c) => Number(c.quantity) > 0 && c.type === 'TRANSFER');
        expect(receiver, 'Must find TRANSFER receiver in creates').toBeTruthy();
        expect(receiver).not.toHaveProperty('cost_basis_mode');
        // cost_basis_override should contain 250
        const cbo = receiver!.cost_basis_override as {amount?: string} | undefined;
        expect(cbo, 'cost_basis_override should be set').toBeTruthy();
        expect(cbo!.amount).toContain('250');

        // BulkModal cell should now show manual value
        await waitForSettled(page.getByTestId('tx-bulk-modal-root'));
        const manualCell = page.locator('[data-testid="tx-bulk-cost-basis-manual"]').first();
        await expect(manualCell).toBeVisible({timeout: 5_000});
        const text = await manualCell.textContent();
        expect(text).toContain('250');
    });

    test('FM8 — DEPOSIT via FormModal → no cost_basis_mode', async ({page}) => {
        await openCreateFlow(page);
        await selectType(page, 'DEPOSIT');
        await pickFirstBroker(page);
        await fillCash(page, '1000');

        const payload = await captureValidatePayload(page, async () => {
            await applyFormModal(page);
        });

        const creates = (payload.creates ?? []) as Record<string, unknown>[];
        expect(creates.length).toBeGreaterThan(0);
        for (const item of creates) {
            expect(item).not.toHaveProperty('cost_basis_mode');
        }
    });

    test('FM9 — BUY via FormModal → validate OK, no costBasisModeIncompatible issue', async ({page}) => {
        await openCreateFlow(page);
        await selectType(page, 'BUY');
        await pickFirstBroker(page);
        await pickAssetByName(page, ASSET_NAME);
        await fillQuantity(page, '5');
        await fillCash(page, '250');

        const body = await captureValidateResponse(page, async () => {
            await applyFormModal(page);
        });

        // Response should not contain costBasisModeIncompatible issues
        const issues = (body as any).issues ?? [];
        for (const issue of issues) {
            expect(issue.code).not.toBe('costBasisModeIncompatible');
        }
    });

    test('FM10 — ADJUSTMENT mode persist: manual stays manual on re-edit', async ({page}) => {
        // The row is re-opened twice; it is found by a description only this test
        // knows, never as "the last row" of the grid.
        const marker = `FM10 adjustment ${uniqueSuffix()}`;

        // Step 1: Create ADJUSTMENT+ with auto mode (default)
        await openCreateFlow(page);
        await selectType(page, 'ADJUSTMENT');
        await pickFirstBroker(page);
        await pickAssetByName(page, ASSET_NAME);
        await fillQuantity(page, '5');
        await fillDescription(page, marker);
        await applyFormModal(page);
        await expect(page.getByTestId('tx-bulk-modal')).toBeVisible({timeout: 5_000});

        await waitForSettled(page.getByTestId('tx-bulk-modal-root'));

        // Step 2: Re-edit and switch to manual with value 50
        await dblClickBulkRow(page, marker);

        const manualToggle = page.getByTestId('tx-form-cost-basis-toggle-manual');
        await expect(manualToggle).toBeVisible({timeout: 3_000});
        await manualToggle.click();
        await expect(manualToggle).toHaveAttribute('aria-checked', 'true');

        const amountInput = page.getByTestId('tx-form-cost-basis-input-amount');
        await expect(amountInput).toBeVisible({timeout: 2_000});
        await amountInput.fill('50');
        await applyFormModal(page);
        await waitForSettled(page.getByTestId('tx-bulk-modal-root'));

        // Step 3: Re-edit again — should show manual mode with value 50
        await dblClickBulkRow(page, marker);

        // Assert: manual toggle active. aria-checked (a radio, 85 BTN-4) says which mode
        // it is in; the `font-medium` class it used to read was a guess about the look.
        const manualToggle2 = page.getByTestId('tx-form-cost-basis-toggle-manual');
        await expect(manualToggle2).toBeVisible({timeout: 3_000});
        await expect(manualToggle2).toHaveAttribute('aria-checked', 'true');

        // Assert: input still has 50
        const input = page.getByTestId('tx-form-cost-basis-input-amount');
        await expect(input).toHaveValue('50');
    });
});
