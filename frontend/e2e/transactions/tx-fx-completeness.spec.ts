/**
 * tx-fx-completeness.spec.ts — FX_CONVERSION dual-form completeness regression.
 *
 * Covers the fix in TransactionFormModal.svelte where the FX "To" broker was
 * tracked on a separate `dualTo.broker_id` field that stayed at its `0`
 * sentinel whenever the user picked a broker *before* switching the type to
 * FX_CONVERSION (single-mode broker field → dual-mode broker field are the
 * same `draft.broker_id`, but the old readiness check read `dualTo.broker_id`
 * instead). The invisible mismatch made `isFormComplete` stay false forever,
 * silently disabling Apply/Validate with no visible cause.
 *
 * The fix introduces `effectiveDualTo` (broker forced from `draft.broker_id`
 * for an editable FX draft) and also tightened `fromTx()` to normalize a
 * paired leg's cash to a positive magnitude — otherwise reopening a staged
 * local FX pair (From leg stored with a negative amount) fed a negative
 * number back into a "positive" sign-hint field and re-blocked Apply on a
 * pair nobody had touched. That normalization is a plain sign-strip
 * (`cash.amount.replace(/^-/, '')`), deliberately not `Math.abs(Number(...))`:
 * the latter round-trips the decimal string through a JS double and silently
 * rounds any amount with more precision than a double can hold. Test 1 used
 * an 18-significant-digit amount to show that loss. Since B-48 the form, like
 * the backend, keeps at most 15 significant digits, and a double holds every
 * such amount, so the loss can no longer be typed here: the sign-strip's
 * exactness is pinned by `applySign`'s own cases (txPayloadHelpers.test.ts).
 * Test 1 now types an amount at the edge of what the backend keeps for one —
 * 15 significant digits (DF-8: no column limits the decimals) — and still asserts that its string
 * survives Apply → reopen unchanged; its subject is the broker, the dates and
 * the staging, not the digits.
 *
 * What this file does NOT assume, and checks instead:
 *  - that the From/To date fields are two independent pieces of state, and
 *    DISTINCT dates are a legitimate FX shape, not an error: the collector
 *    has no equal-dates guard (`txPayloadHelpers.ts`: the "to" item's date is
 *    `to.date || from.date`, never forced equal to the "from" date), and
 *    `effectiveDualTo` only ever forces the *broker* from the source draft,
 *    never the date (see `setDate`/`setDateTo` — neither touches the other
 *    side). Test 1 sets two different, non-today dates and asserts they
 *    reach the wire payload distinctly and both round-trip, unmixed, through
 *    Apply → reopen.
 *  - that Apply (`tx-form-save` with `commitOnSave=false`, as BulkModal always
 *    sets) never calls `/transactions/commit` — verified by a live request
 *    listener, not by inference from the UI staying open.
 *  - that a funded commit and an insufficient-funds commit are told apart by
 *    a real backend balance walk (broker created via API, funded via a real
 *    committed DEPOSIT, default `allow_cash_overdraft=false` — never bypassed).
 *
 * Prerequisites: backend test mode (port 6041), mock data populated.
 * Every broker/transaction this file writes is created through the API with
 * a `uniqueSuffix()`-tagged name; every committed transaction id is deleted
 * in a `finally` block. Tests that never reach `/transactions/commit` (1 and
 * 2) leave nothing behind and skip cleanup entirely.
 */
import {expect, test, type Locator, type Page} from '../fixtures/playwright';
import {navigateTo} from '../fixtures/auth-helpers';
import {deleteDisposableUser, prepareOnboardingAccount, registerDisposableUser, type DisposableUser} from '../fixtures/onboarding-accounts';
import {waitForSettled} from '../fixtures/app-events';
import {optionsClosed} from '../fixtures/probe';
import {uniqueSuffix} from '../fixtures/unique';
import {daysAgoIso, todayIso} from '../fixtures/dates';
import type {TXReadItem} from '../../src/lib/features/transactions/types';

const API = '/api/v1';

test.setTimeout(30_000);

// ---------------------------------------------------------------------------
// Navigation / setup helpers
// ---------------------------------------------------------------------------

async function goToTransactions(page: Page): Promise<void> {
    await navigateTo(page, '/transactions');
    await waitForSettled(page.getByTestId('transactions-page'), 20_000);
    await expect(page.getByTestId('tx-table')).toBeVisible({timeout: 20_000});
}

/** Open the create flow: BulkModal (intent 'create') auto-opens a nested,
 *  empty FormModal because the grid starts empty. */
async function openCreateFlow(page: Page): Promise<{bulkModal: Locator; formModal: Locator}> {
    await page.getByTestId('tx-add-button').click();
    const bulkModal = page.getByTestId('tx-bulk-modal');
    const formModal = page.getByTestId('tx-form-modal');
    await expect(bulkModal).toBeVisible({timeout: 5_000});
    await expect(formModal).toBeVisible({timeout: 5_000});
    return {bulkModal, formModal};
}

async function openSearchSelect(trigger: Locator): Promise<void> {
    await expect(async () => {
        if ((await trigger.getAttribute('aria-expanded')) !== 'true') {
            await trigger.click();
        }
        expect(await trigger.getAttribute('aria-expanded')).toBe('true');
    }).toPass({timeout: 3_000});
}

/** Pick a specific broker by id — BrokerSearchSelect's option testid is the
 *  numeric broker id itself (`search-select-option-{id}`), so this is exact,
 *  never a text match. */
async function pickBroker(page: Page, brokerId: number): Promise<void> {
    const wrap = page.getByTestId('tx-form-broker-wrap');
    await openSearchSelect(wrap.getByRole('combobox'));
    const option = page.getByTestId(`search-select-option-${brokerId}`);
    await expect(option).toBeVisible({timeout: 3_000});
    await option.click();
    await optionsClosed(page);
}

async function selectFxType(page: Page): Promise<void> {
    await openSearchSelect(page.getByTestId('tx-form-type').getByRole('combobox'));
    const option = page.getByTestId('search-select-option-FX_CONVERSION');
    await expect(option).toBeVisible({timeout: 3_000});
    await option.click();
    await optionsClosed(page);
    await expect(page.getByTestId('tx-form-dual-split')).toBeVisible({timeout: 3_000});
}

/** Fill a CompactCashCell's amount and commit it with Tab (fires blur, which
 *  normalizes the decimal separator/format — this is the behaviour under test
 *  for the comma-decimal case, so callers assert the resulting value themselves). */
async function fillCashAmount(page: Page, testid: string, raw: string): Promise<void> {
    const input = page.getByTestId(`${testid}-amount`);
    await expect(input).toBeVisible({timeout: 2_000});
    await input.fill(raw);
    await input.press('Tab');
}

/** SingleDatePicker renders its input with the SAME default testid
 *  ("single-date-picker") whether it is the From or the To side — the
 *  component only guarantees uniqueness when a caller passes an explicit
 *  `testid`, which TransactionFormModal does not for either dual-date field.
 *  So every date lookup here is scoped to its own panel (tx-form-dual-from /
 *  tx-form-dual-to), never a bare page-level getByTestId. */
function dualDateInput(panel: Locator): Locator {
    return panel.getByTestId('single-date-picker-root').getByRole('textbox');
}

/** A cell of the form (V-37b): the wrapper `[data-cell="<name>"]`. It carries `data-cell-invalid` only while it is wrong,
 *  and only after «⚡ Validate now» was clicked. */
function formCell(page: Page, name: string): Locator {
    return page.locator(`[data-cell="${name}"]`);
}

/** Type an ISO date and commit with Enter — Enter both calls `commitTyped()`
 *  and closes the calendar popover in one step, unlike Tab (which commits but
 *  leaves the popover open as a stray overlay for later interactions). */
async function setDualDate(panel: Locator, iso: string): Promise<void> {
    const input = dualDateInput(panel);
    await expect(input).toBeVisible({timeout: 2_000});
    await input.fill(iso);
    await input.press('Enter');
    await expect(input).toHaveValue(iso);
}

async function selectCurrency(page: Page, cashTestid: string, code: string): Promise<void> {
    const wrap = page.getByTestId(cashTestid);
    await openSearchSelect(wrap.getByRole('combobox'));
    const listbox = page.getByRole('listbox');
    await expect(listbox).toBeVisible({timeout: 3_000});
    await expect(listbox).toHaveAttribute('aria-busy', 'false', {timeout: 10_000});
    const searchInput = wrap.getByRole('combobox').getByRole('textbox');
    await expect(searchInput).toBeVisible({timeout: 3_000});
    await searchInput.fill(code);
    const option = page.getByTestId(`search-select-option-${code}`);
    await expect(option).toBeVisible({timeout: 3_000});
    await option.click();
    await optionsClosed(page);
}

// ---------------------------------------------------------------------------
// API helpers — real broker + real funding, no overdraft bypass
// ---------------------------------------------------------------------------

async function createOwnedBroker(page: Page, label: string): Promise<number> {
    const suffix = uniqueSuffix();
    const resp = await page.request.post(`${API}/brokers`, {data: [{name: `TXFX-${label}-${suffix}`}]});
    expect(resp.ok(), `broker setup failed (HTTP ${resp.status()})`).toBeTruthy();
    const body = await resp.json();
    return body.results[0].broker_id as number;
}

const ownedBrokerIds = new WeakMap<Page, number[]>();

function rememberOwnedBroker(page: Page, brokerId: number): void {
    const ids = ownedBrokerIds.get(page) ?? [];
    ids.push(brokerId);
    ownedBrokerIds.set(page, ids);
}

async function cleanupOwnedBrokers(page: Page): Promise<void> {
    const ids = ownedBrokerIds.get(page) ?? [];
    ownedBrokerIds.delete(page);
    for (const brokerId of ids) {
        const resp = await page.request.delete(`${API}/brokers?ids=${brokerId}&force=true`);
        expect(resp.ok(), `cleanup broker ${brokerId} failed (HTTP ${resp.status()})`).toBeTruthy();
        const body = (await resp.json()) as {results?: Array<{id: number; success: boolean}>};
        expect(body.results?.find((result) => result.id === brokerId)?.success, `cleanup broker ${brokerId} was not successful`).toBe(true);
    }
}

/** Fund a broker with a real, committed DEPOSIT in EUR — the source currency
 *  for every FX conversion below. `allow_cash_overdraft` is left at its
 *  schema default (`false`): the balance guard is never disabled, only
 *  legitimately satisfied. Returns the deposit's transaction id (for cleanup). */
async function fundBrokerEur(page: Page, brokerId: number, amount: string, label: string): Promise<number> {
    const resp = await page.request.post(`${API}/transactions/commit`, {
        data: {creates: [{broker_id: brokerId, type: 'DEPOSIT', date: todayIso(), cash: {code: 'EUR', amount}, description: `TXFX seed ${label}`}]},
    });
    const body = await resp.json();
    expect(body.committed, `funding deposit rolled back: ${JSON.stringify(body.issues ?? [])}`).toBe(true);
    return body.results[0].ids[0] as number;
}

async function deleteTx(page: Page, ids: number[]): Promise<void> {
    const real = ids.filter((id) => Number.isInteger(id) && id > 0);
    if (real.length === 0) return;
    await page.request.post(`${API}/transactions/commit`, {data: {deletes: real}});
}

// ---------------------------------------------------------------------------
// Tests
// ---------------------------------------------------------------------------

test.describe('FX_CONVERSION dual-form completeness', () => {
    /** The account the running test writes with: its own, so its brokers and rows are seen by no other spec. */
    let account: DisposableUser | null = null;

    test.beforeEach(async ({page, request}) => {
        account = await registerDisposableUser(request, 'txf');
        await prepareOnboardingAccount(page, account, []);
    });

    test.afterEach(async ({page, request}) => {
        try {
            await cleanupOwnedBrokers(page);
        } finally {
            if (account) await deleteDisposableUser(request, account);
            account = null;
        }
    });

    test('broker chosen before FX type, decimal formats normalize, and Apply stages a linked local pair with no network commit', async ({page}) => {
        const brokerId = await createOwnedBroker(page, 'first');
        rememberOwnedBroker(page, brokerId);

        await goToTransactions(page);

        let commitCalls = 0;
        page.on('request', (req) => {
            if (req.method() === 'POST' && req.url().includes('/transactions/commit')) commitCalls++;
        });

        const {bulkModal, formModal} = await openCreateFlow(page);

        // Regression scenario: broker picked while the form is still in
        // single-mode (default type BUY), THEN the type is switched to
        // FX_CONVERSION. Before the fix, `dualTo.broker_id` (a separate field
        // from `draft.broker_id`) never got synced in this order, so the FX
        // "To" side silently had an unset (0) broker even though the visible
        // shared-broker field showed the correct one.
        await pickBroker(page, brokerId);
        await selectFxType(page);

        const fromPanel = page.getByTestId('tx-form-dual-from');
        const toPanel = page.getByTestId('tx-form-dual-to');
        const saveBtn = page.getByTestId('tx-form-save');
        const validateBtn = page.getByTestId('tx-form-validate-now');

        // Canonical decimal on the From leg (currency defaults to EUR), at the
        // edge of what the backend keeps for an amount: 15 significant digits
        // (DF-8: no column limits the decimals). B-48: it was 123456789012.123456, 18 significant digits —
        // past that edge, refused by the form since B-48. The digits are not
        // this test's subject (see the header): the value only has to be one
        // the form and the backend accept, and it still survives Apply →
        // reopen exactly as typed.
        const FROM_AMOUNT = '123456789.123456';
        await fillCashAmount(page, 'tx-form-cash-from', FROM_AMOUNT);
        await expect(page.getByTestId('tx-form-cash-from-amount')).toHaveValue(FROM_AMOUNT);

        // To leg still untouched — no amount, no currency committed yet. Apply
        // stays closed: this is the "missing leg" case, not a guess. ⚡ Validate
        // now stays available (V-37b): it does not ask the server, it marks the
        // cell that is missing.
        await expect(saveBtn).toBeDisabled();
        await expect(validateBtn).toBeEnabled();
        await expect(formModal.locator('[data-cell-invalid]'), 'nothing is marked before the click').toHaveCount(0);
        await validateBtn.click();
        await expect(formCell(page, 'cashTo')).toHaveAttribute('data-cell-invalid', 'required');
        await expect(page.locator('[data-cell="cash"][data-cell-invalid]'), 'the From leg is complete: not marked').toHaveCount(0);

        // Comma decimal on the To leg (currency defaults to USD) — normalizes
        // to canonical dot form on blur.
        await fillCashAmount(page, 'tx-form-cash-to', '2200,75');
        await expect(page.getByTestId('tx-form-cash-to-amount')).toHaveValue('2200.75');
        await expect(page.locator('[data-cell="cashTo"][data-cell-invalid]'), 'the mark goes away live when the leg is filled').toHaveCount(0);

        // Both legs complete, broker resolved from the source (not a stale
        // separate field), both currencies present and different → the fixed
        // readiness gate opens.
        await expect(validateBtn).toBeEnabled({timeout: 3_000});
        await expect(saveBtn).toBeEnabled({timeout: 3_000});

        // Distinct FX dates are a legitimate shape, not an error: the
        // collector has no equal-dates guard (txPayloadHelpers.ts — the "to"
        // item's date is `to.date || from.date`, never forced equal to it),
        // and `effectiveDualTo` only ever forces the *broker* from the source
        // draft, never the date. Each date editor is independent state (see
        // setDate/setDateTo), and the fix only made both of them *required*.
        const fromDate = daysAgoIso(5);
        const toDate = daysAgoIso(2);
        await setDualDate(fromPanel, fromDate);
        await setDualDate(toPanel, toDate);
        await expect(saveBtn).toBeEnabled(); // still complete: both distinct dates are present, that's all that's required
        await expect(validateBtn).toBeEnabled();

        // The wire payload must carry each leg's own date — captured from the
        // real /validate call the completeness gate enables, not inferred
        // from the UI. Index 0/1 is exact here: this is the only row in an
        // otherwise-empty grid, and buildDualCreatePayloads always returns
        // [fromItem, toItem] in that order.
        const validateRequest = page.waitForRequest((r) => r.method() === 'POST' && r.url().includes('/transactions/validate'));
        await validateBtn.click();
        const req = await validateRequest;
        const validateBody = req.postDataJSON() as {creates?: Array<{date?: string}>};
        expect(validateBody.creates?.[0]?.date, 'the From leg must keep its own date on the wire').toBe(fromDate);
        expect(validateBody.creates?.[1]?.date, 'the To leg must keep its own date on the wire, not the From date').toBe(toDate);

        await saveBtn.click();
        await expect(formModal).not.toBeVisible({timeout: 5_000});
        await expect(bulkModal).toBeVisible();

        // Apply staged exactly the one row this test created — never a commit.
        const appendedRows = bulkModal.locator('tbody tr[data-row-id]');
        await expect(appendedRows).toHaveCount(1, {timeout: 5_000});
        const appended = appendedRows.first();
        await expect(appended).toBeVisible({timeout: 5_000});
        const appendedRowId = await appended.getAttribute('data-row-id');
        expect(appendedRowId, 'the staged FX row must have a row id').toBeTruthy();
        expect(commitCalls, 'Apply (commitOnSave=false) must never reach /transactions/commit').toBe(0);

        // Reopen the local pair: `fromTx()` must hand back a POSITIVE magnitude
        // for the From leg (it is stored internally as a negative amount), or
        // the "positive" sign guard would re-block Apply on a pair nobody edited.
        // It must also hand back the digits it was given. (Since B-48 the amount
        // is one a double holds exactly, so a Number round trip would hand them
        // back too: the plain sign-strip `cash.amount.replace(/^-/, '')` is
        // pinned against Number by `applySign`'s own cases.)
        await appended.hover();
        const kebab = appended.getByTestId(`row-actions-${appendedRowId}`);
        await expect(kebab).toBeVisible({timeout: 2_000});
        await kebab.click();
        await page.getByTestId('context-menu-action-edit-single').click();
        await expect(formModal).toBeVisible({timeout: 5_000});

        // Exact string match: the reopened From leg is the value the user typed.
        await expect(page.getByTestId('tx-form-cash-from-amount')).toHaveValue(FROM_AMOUNT);
        await expect(page.getByTestId('tx-form-cash-to-amount')).toHaveValue('2200.75');
        // Each leg's distinct date must round-trip on its own side — no
        // silent overwrite by the other leg, and no collapse to a shared date.
        await expect(dualDateInput(fromPanel)).toHaveValue(fromDate);
        await expect(dualDateInput(toPanel)).toHaveValue(toDate);
        await expect(page.getByTestId('tx-form-save')).toBeEnabled();
        await expect(page.getByTestId('tx-form-validate-now')).toBeEnabled();

        // Nothing was edited after reopening — Cancel must close directly,
        // no "discard changes?" prompt, no commit anywhere in this test.
        await page.getByTestId('tx-form-cancel').click();
        await expect(formModal).not.toBeVisible({timeout: 3_000});
        expect(commitCalls).toBe(0);
    });

    test('FX guard rails: a missing leg, equal currencies, and a negative or zero amount all keep Apply blocked', async ({page}) => {
        const brokerId = await createOwnedBroker(page, 'second');
        rememberOwnedBroker(page, brokerId);

        await goToTransactions(page);
        await openCreateFlow(page);

        await pickBroker(page, brokerId);
        await selectFxType(page);

        const saveBtn = page.getByTestId('tx-form-save');
        const validateBtn = page.getByTestId('tx-form-validate-now');
        const dualError = page.getByTestId('tx-form-dual-error');

        await fillCashAmount(page, 'tx-form-cash-from', '1000');

        // 1) To leg untouched: missing amount AND currency. Apply is blocked;
        // ⚡ Validate now is available and marks the missing leg (V-37b).
        await expect(saveBtn).toBeDisabled();
        await expect(validateBtn).toBeEnabled();
        await validateBtn.click();
        await expect(formCell(page, 'cashTo')).toHaveAttribute('data-cell-invalid', 'required');

        await fillCashAmount(page, 'tx-form-cash-to', '1050');
        await expect(validateBtn).toBeEnabled({timeout: 3_000});
        await expect(saveBtn).toBeEnabled({timeout: 3_000});

        // 2) Equal currencies: force the To side onto the From side's currency.
        await selectCurrency(page, 'tx-form-cash-to', 'EUR');
        await expect(dualError).toBeVisible({timeout: 3_000});
        await expect(saveBtn).toBeDisabled();
        // ⚡ Validate now marks the To leg as a format problem and leaves the server alone.
        await validateBtn.click();
        await expect(formCell(page, 'cashTo')).toHaveAttribute('data-cell-invalid', 'format');

        // Restore distinct currencies before the next sub-case.
        await selectCurrency(page, 'tx-form-cash-to', 'USD');
        await expect(dualError).not.toBeVisible({timeout: 3_000});
        await expect(saveBtn).toBeEnabled({timeout: 3_000});

        // 3) Negative To amount: finite and non-zero, so isFormComplete alone
        // would allow it — Validate stays enabled, but the receiver-negatives
        // sign guard specifically blocks Save.
        await fillCashAmount(page, 'tx-form-cash-to', '-50');
        await expect(validateBtn).toBeEnabled();
        await expect(saveBtn).toBeDisabled();

        // 4) Zero To amount: a zero is no amount, so Apply stays closed. ⚡ Validate
        // now no longer closes with it (V-37b): it marks the To leg as required.
        await fillCashAmount(page, 'tx-form-cash-to', '0');
        await expect(validateBtn).toBeEnabled();
        await expect(saveBtn).toBeDisabled();
        await validateBtn.click();
        await expect(formCell(page, 'cashTo')).toHaveAttribute('data-cell-invalid', 'required');
    });

    test('single form (V-37b): a missing quantity and a date the picker refuses are marked, the focus goes to the date, and nothing is validated', async ({page}) => {
        const brokerId = await createOwnedBroker(page, 'third');
        rememberOwnedBroker(page, brokerId);

        await goToTransactions(page);

        // «Validate now» with a problem on screen must not ask the server: count the requests that would.
        let validateCalls = 0;
        page.on('request', (req) => {
            if (req.method() === 'POST' && new URL(req.url()).pathname.endsWith('/transactions/validate')) validateCalls++;
        });

        const {formModal} = await openCreateFlow(page);
        await pickBroker(page, brokerId);

        // The create form starts with an empty quantity (default type BUY). The date gets text the picker refuses,
        // and the field is left.
        const dateWrap = page.getByTestId('tx-form-date-wrap');
        const dateInput = dualDateInput(dateWrap);
        await expect(dateInput).toBeVisible({timeout: 2_000});
        await dateInput.fill('abc');
        await dateInput.blur();
        await expect(dateWrap.locator('[data-invalid="true"]'), 'premise: the picker refused the typed text').toHaveCount(1);
        await expect(formModal.locator('[data-cell-invalid]'), 'nothing is marked until the user asks').toHaveCount(0);

        const validateBtn = page.getByTestId('tx-form-validate-now');
        await expect(validateBtn).toBeEnabled();
        await validateBtn.click();

        await expect(formCell(page, 'quantity')).toHaveAttribute('data-cell-invalid', 'required');
        await expect(formCell(page, 'date')).toHaveAttribute('data-cell-invalid', 'format');
        // The date comes first on screen, so the focus is inside its cell.
        await expect(formCell(page, 'date').locator(':focus')).toHaveCount(1);
        expect(validateCalls, 'a form with problems of its own never reaches /transactions/validate').toBe(0);
    });

    test('SaveAll commits a funded FX pair for real, and GET readback proves the linked DB pair', async ({page}) => {
        const label = `c${uniqueSuffix()}`;
        const brokerId = await createOwnedBroker(page, label);
        rememberOwnedBroker(page, brokerId);
        const depositId = await fundBrokerEur(page, brokerId, '500', label);
        let createdIds: number[] = [];

        try {
            await goToTransactions(page);
            const {bulkModal, formModal} = await openCreateFlow(page);

            await pickBroker(page, brokerId);
            await selectFxType(page);

            await fillCashAmount(page, 'tx-form-cash-from', '200');
            await fillCashAmount(page, 'tx-form-cash-to', '220');

            const saveBtn = page.getByTestId('tx-form-save');
            await expect(saveBtn).toBeEnabled({timeout: 3_000});
            await saveBtn.click();
            await expect(formModal).not.toBeVisible({timeout: 5_000});

            const commitBtn = page.getByTestId('tx-bulk-commit');
            await expect(commitBtn).toBeEnabled({timeout: 5_000});
            const commitResponse = page.waitForResponse((r) => r.request().method() === 'POST' && r.url().includes('/transactions/commit'));
            await commitBtn.click();
            const resp = await commitResponse;
            const body = await resp.json();
            expect(body.committed, `funded FX commit rolled back: ${JSON.stringify(body.issues ?? [])}`).toBe(true);

            createdIds = (body.results as Array<{operation: string; ids: number[]}>).filter((r) => r.operation === 'create').flatMap((r) => r.ids);
            expect(createdIds.length, 'a paired FX create must resolve to exactly two rows').toBe(2);

            // A real commit closes the workspace — this is the app's own signal
            // that the batch actually landed, not an assumption on our part.
            await expect(bulkModal).not.toBeVisible({timeout: 10_000});

            const readback = await page.request.get(`${API}/transactions?ids=${createdIds[0]}&ids=${createdIds[1]}`);
            expect(readback.ok()).toBeTruthy();
            const rows = (await readback.json()) as TXReadItem[];
            expect(rows.length).toBe(2);
            for (const row of rows) {
                expect(row.broker_id).toBe(brokerId);
                expect(row.type).toBe('FX_CONVERSION');
            }
            const [a, b] = rows;
            expect(a.date).toBe(b.date);
            expect(a.related_transaction_id).toBe(b.id);
            expect(b.related_transaction_id).toBe(a.id);

            const amounts = rows.map((r) => Number(r.cash?.amount ?? 0)).sort((x, y) => x - y);
            expect(amounts[0], 'the funding-side leg must be negative').toBeLessThan(0);
            expect(amounts[1], 'the receiving-side leg must be positive').toBeGreaterThan(0);
            const codes = new Set(rows.map((r) => r.cash?.code));
            expect(codes.has('EUR') && codes.has('USD')).toBe(true);
        } finally {
            await deleteTx(page, [...createdIds, depositId]);
        }
    });

    test('insufficient funds blocks the commit — no partial rows are created', async ({page}) => {
        const label = `u${uniqueSuffix()}`;
        const brokerId = await createOwnedBroker(page, label);
        rememberOwnedBroker(page, brokerId);
        const depositId = await fundBrokerEur(page, brokerId, '10', label);

        try {
            await goToTransactions(page);
            const {bulkModal, formModal} = await openCreateFlow(page);

            await pickBroker(page, brokerId);
            await selectFxType(page);

            // Far beyond the 10 EUR funded. Apply itself does not see balances
            // (only SaveAll's server-side walk does), so this must reach the
            // grid and only be rejected at commit time.
            await fillCashAmount(page, 'tx-form-cash-from', '5000');
            await fillCashAmount(page, 'tx-form-cash-to', '5400');

            const saveBtn = page.getByTestId('tx-form-save');
            await expect(saveBtn).toBeEnabled({timeout: 3_000});
            await saveBtn.click();
            await expect(formModal).not.toBeVisible({timeout: 5_000});

            const commitBtn = page.getByTestId('tx-bulk-commit');
            await expect(commitBtn).toBeEnabled({timeout: 5_000});
            const commitResponse = page.waitForResponse((r) => r.request().method() === 'POST' && r.url().includes('/transactions/commit'));
            await commitBtn.click();
            const resp = await commitResponse;
            const body = await resp.json();
            expect(body.committed, 'an overdraft must never be silently committed').toBe(false);

            // The workspace stays open with a persistent error banner — this
            // is the product's own contract for a rolled-back batch.
            await expect(bulkModal).toBeVisible();
            await expect(page.getByTestId('tx-bulk-error')).toBeVisible({timeout: 3_000});

            const readback = await page.request.get(`${API}/transactions?broker_id=${brokerId}`);
            expect(readback.ok()).toBeTruthy();
            const rows = (await readback.json()) as Array<{type: string}>;
            expect(
                rows.some((r) => r.type === 'FX_CONVERSION'),
                'a rejected commit must not leave a partial FX row behind',
            ).toBe(false);
        } finally {
            await deleteTx(page, [depositId]);
        }
    });
});
