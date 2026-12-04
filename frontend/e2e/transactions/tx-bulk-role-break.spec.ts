/**
 * A change of TYPE that takes a NEW row of the Bulk out of its role asks first (lane 66, lot TL-15). Spec:
 * `lotti-testlist-20261123-FEE.md`, «TL-15» and its «Contratto (corsia, 01/12)».
 *
 *   (a) C3 + «Delete the buy». A new BUY with a FEE born in its Form, nothing saved. In the FEE's Form the type becomes
 *       DEPOSIT → the window `tx-form-role-break[data-case="charge"]` names the BUY (`data-row-ref`), with Cancel, Unlink and
 *       «Delete…»; «Delete…» + «Apply» → the BUY leaves the Bulk, the changed row stays, top level. «Save all» → on the
 *       server one DEPOSIT with no asset and no parent, and no BUY.
 *   (b) M6 + «Unlink». The same group; in the BUY's Form the type becomes TAX and the day moves → the window
 *       `[data-case="parent"]` names the FEE; «Unlink» + «Apply» → the FEE is a top-level row. «Save all» → the TAX and the
 *       FEE, neither with a parent; the FEE on the broker, asset and DAY the BUY had before.
 *   (c) Phone width, the longest English label: the FEE turned into a BUY under the new BUY gives «Delete the buy row N»;
 *       at 375 px the three buttons are on screen and nothing scrolls sideways. «Cancel» → the FEE again, nothing saved.
 *   66 DLG-2, the footer's rule (`confirm-modal-footer[data-layout]`), in (a) with the short «Delete…» at 1440 px and in
 *       (c) with the long one at 1440 and at 375: the buttons' natural widths, measured here on copies outside the footer,
 *       plus the gaps, against the footer's room → `row` (one line, «Delete…» on the left) or `column` (Cancel, Unlink,
 *       Delete… one under the other, as wide as each other). At 1440 the short label must give a row; at 375 a column,
 *       and the button that had the focus keeps it.
 *   (d) 66 FIX-1 (b), «Delete…» is a preview. The setup of (a); right after «Delete…», with the FEE's Form still open, the
 *       BUY row of the Bulk is drawn as the Bulk's other deletions (`tx-bulk-row-status[data-status="delete"]`); the Form's
 *       «Cancel» (and its discard confirm) → the BUY is `data-status="new"` again with the FEE still under it, and no
 *       commit request was sent. RED until FIX-1: the BUY stays `new` while the Form is open.
 *
 * RED until TL-15: each test stops where the window must open; the message says what is on screen instead.
 *
 * testids relied on: transactions-page · tx-add-button · tx-bulk-modal · tx-bulk-modal-root[data-busy] · tx-bulk-body ·
 * tx-bulk-row-label[data-charge-of] · tx-bulk-row-status[data-status] · tx-bulk-commit · row-actions-<row id> ·
 * context-menu-action-edit-single · tx-form-modal · tx-form-modal-root · tx-form-type · tx-form-broker-wrap ·
 * tx-form-asset(-trigger/-search) · search-select-option-<id> · tx-form-quantity · tx-form-cash-wrap ·
 * tx-form-optional-toggle · tx-form-description · tx-form-date-wrap · single-date-picker-root[data-open][data-invalid] ·
 * tx-form-save · tx-form-cancel · tx-form-charges · tx-form-charges-add-FEE · tx-form-charge-row[data-charge-key] ·
 * tx-form-unlink-saved · tx-form-role-break[data-case] · tx-group-row[data-affected][data-row-key] (66 DLG-4) ·
 * tx-form-role-break-delete · confirm-modal-{cancel,confirm}.
 * Rows are found by the description the test gave them. The verdict is the batch sent and the server, read back by id;
 * never the translated words.
 *
 * Every test works on an account of its own (`../fixtures/linked-charges.ts`): every row on its broker is the test's, so
 * the afterEach deletes them all, then the account.
 */
import {expect, test, type Locator, type Page} from '../fixtures/playwright';
import {navigateTo} from '../fixtures/auth-helpers';
import {waitForSettled} from '../fixtures/app-events';
import {daysAgoIso} from '../fixtures/dates';
import {optionsClosed} from '../fixtures/probe';
import {measureSidewaysOverflow} from '../fixtures/phone-overflow';
import {cleanupOwnedAccount, emptyOwnedAccount, readTransactions} from '../fixtures/owned-pair';
import {COMMIT_PATH, openFundedAccount, readByIds, type ChargeTx, type CommitBody, type FundedAccount} from '../fixtures/linked-charges';

test.setTimeout(120_000);

// ---------------------------------------------------------------------------
// The Bulk
// ---------------------------------------------------------------------------

/** The new rows of the Bulk carrying this description. */
function newRow(bulk: Locator, description: string): Locator {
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

async function expectUnder(row: Locator, parentRowId: string, what: string): Promise<void> {
    await expect(row, `${what}: one row`).toHaveCount(1, {timeout: 10_000});
    await expect(row.getByTestId('tx-bulk-row-label'), `${what} is not under its parent`).toHaveAttribute('data-charge-of', parentRowId, {timeout: 10_000});
}

async function expectTopLevel(row: Locator, what: string): Promise<void> {
    await expect(row, `${what}: one row`).toHaveCount(1, {timeout: 10_000});
    await expect(row.getByTestId('tx-bulk-row-label')).toBeVisible();
    await expect(row.getByTestId('tx-bulk-row-label'), `${what} is still under a parent`).not.toHaveAttribute('data-charge-of', /.*/);
}

/** ⋮ → «Edit row»: the row's Form on top of the Bulk, its broker field on screen. */
async function openRowForm(bulk: Locator, row: Locator): Promise<Locator> {
    const rowId = await rowIdOf(row);
    await bulk.getByTestId(`row-actions-${rowId}`).click();
    const action = bulk.page().getByTestId('context-menu-action-edit-single');
    await expect(action).toBeVisible({timeout: 5_000});
    await action.click();
    const form = bulk.page().getByTestId('tx-form-modal');
    await expect(form).toBeVisible({timeout: 8_000});
    await expect(form.getByTestId('tx-form-broker-wrap')).toBeVisible({timeout: 8_000});
    return form;
}

type SentRow = {id?: number; type?: string; description?: string; asset_id?: number | null; parent_transaction_id?: number; parent_ref?: string; ref?: string};
type Sent = {creates?: SentRow[]; updates?: SentRow[]; deletes?: number[]};

/** «Save all»; the batch must pass. Returns what was sent and the ids it created. */
async function saveAll(bulk: Locator): Promise<{sent: Sent; createdIds: number[]}> {
    const page = bulk.page();
    await waitForSettled(bulk.getByTestId('tx-bulk-modal-root'), 20_000);
    const commit = bulk.getByTestId('tx-bulk-commit');
    await expect(commit).toBeEnabled({timeout: 10_000});
    const requestPromise = page.waitForRequest((req) => req.url().includes('/transactions/commit') && req.method() === 'POST', {timeout: 15_000});
    const responsePromise = page.waitForResponse((resp) => resp.url().includes('/transactions/commit') && resp.request().method() === 'POST', {timeout: 15_000});
    await commit.click();
    const sent = (await requestPromise).postDataJSON() as Sent;
    const body = (await (await responsePromise).json()) as CommitBody;
    expect(body.committed, `the batch rolled back: ${JSON.stringify(body.issues ?? [])} — payload ${JSON.stringify(sent)}`).toBe(true);
    await expect(bulk).toBeHidden({timeout: 10_000});
    return {sent, createdIds: (body.results ?? []).filter((r) => r.operation === 'create').flatMap((r) => r.ids ?? [])};
}

// ---------------------------------------------------------------------------
// The Form
// ---------------------------------------------------------------------------

/** Pick the option `value` in the select opened by `trigger`, and prove the list is gone (option testids are shared). */
async function pickOption(page: Page, trigger: Locator, value: string | number): Promise<void> {
    await expect(trigger).toBeVisible({timeout: 5_000});
    await trigger.click();
    const option = page.getByTestId(`search-select-option-${value}`);
    await expect(option).toBeVisible({timeout: 5_000});
    await option.click();
    await optionsClosed(page);
}

/** The description lives in the collapsible optional `<details>`: read its real `open` state, never click blind. */
async function fillDescription(form: Locator, text: string): Promise<void> {
    const details = form.locator('details:has([data-testid="tx-form-optional-toggle"])');
    await expect(details).toBeVisible({timeout: 5_000});
    if (!(await details.evaluate((element) => (element as HTMLDetailsElement).open))) await form.getByTestId('tx-form-optional-toggle').click();
    await expect(details).toHaveAttribute('open', '');
    const description = form.getByTestId('tx-form-description');
    await description.fill(text);
    await expect(description).toHaveValue(text);
}

/** Fill the Form open on a new row with a BUY of 10 for 100; ends complete, the Form still open. */
async function fillBuy(page: Page, s: FundedAccount, description: string): Promise<Locator> {
    const form = page.getByTestId('tx-form-modal');
    await expect(form).toBeVisible({timeout: 8_000});
    await pickOption(page, form.getByTestId('tx-form-type'), 'BUY');
    await pickOption(page, form.getByTestId('tx-form-broker-wrap').getByRole('combobox'), s.broker.id);
    await expect(form.getByTestId('tx-form-broker-wrap')).toContainText(s.broker.name);
    await form.getByTestId('tx-form-asset-trigger').click();
    const search = form.getByTestId('tx-form-asset-search');
    await expect(search).toBeVisible({timeout: 5_000});
    await search.fill('Ethereum');
    const option = form.getByTestId('tx-form-asset').getByTestId(`search-select-option-${s.assetId}`);
    await expect(option).toBeVisible({timeout: 8_000});
    await option.click();
    await optionsClosed(page);
    const quantity = form.getByTestId('tx-form-quantity');
    await quantity.fill('10');
    await quantity.blur();
    await expect(quantity).not.toHaveValue('');
    const cash = form.getByTestId('tx-form-cash-wrap').locator('input[data-testid$="-amount"]');
    await cash.fill('100');
    await cash.blur();
    await expect(cash).not.toHaveValue('');
    await fillDescription(form, description);
    await expect(form.getByTestId('tx-form-save'), 'the BUY form is not complete').toBeEnabled({timeout: 8_000});
    return form;
}

/** «Apply»; ends on the Form closed. */
async function applyForm(form: Locator): Promise<void> {
    const apply = form.getByTestId('tx-form-save');
    await expect(apply).toBeEnabled({timeout: 8_000});
    await apply.click();
    await expect(form).toBeHidden({timeout: 8_000});
}

/** The date of the Form, typed as a user types it; Enter commits it and puts the calendar away. */
async function setFormDate(form: Locator, date: string): Promise<void> {
    const root = form.getByTestId('tx-form-date-wrap').getByTestId('single-date-picker-root');
    const input = root.locator('input[type="text"]');
    await input.click();
    await input.fill(date);
    await input.press('Enter');
    await expect(root).toHaveAttribute('data-open', 'false');
    await expect(root).toHaveAttribute('data-invalid', 'false');
    await expect(input).toHaveValue(date);
}

/** A new BUY with a FEE born in its Form, applied into the Bulk, nothing saved. */
async function newBuyWithNewFee(page: Page, s: FundedAccount): Promise<{bulk: Locator; buy: Locator; fee: Locator; buyRowId: string; feeRowId: string; buyDescription: string; feeDescription: string}> {
    await navigateTo(page, '/transactions');
    await waitForSettled(page.getByTestId('transactions-page'), 20_000);
    await page.getByTestId('tx-add-button').click();
    const bulk = page.getByTestId('tx-bulk-modal');
    await expect(bulk).toBeVisible({timeout: 8_000});
    const [buyDescription, feeDescription] = [`NewBuy ${s.marker}`, `NewFee ${s.marker}`];
    const form = await fillBuy(page, s, buyDescription);

    const section = form.getByTestId('tx-form-charges');
    await section.getByTestId('tx-form-charges-add-FEE').click();
    const added = section.locator('[data-testid="tx-form-charge-row"][data-charge-id=""]');
    await expect(added, 'the FEE this test added').toHaveCount(1);
    const amount = added.locator('input[data-testid^="tx-form-charge-cash-"][data-testid$="-amount"]');
    await amount.fill('3');
    await amount.blur();
    await expect(amount).not.toHaveValue('');
    const note = added.locator('input[data-testid^="tx-form-charge-note-"]');
    await note.fill(feeDescription);
    await expect(note).toHaveValue(feeDescription);
    await applyForm(form);

    const [buy, fee] = [newRow(bulk, buyDescription), newRow(bulk, feeDescription)];
    const buyRowId = await rowIdOf(buy);
    await expectUnder(fee, buyRowId, 'the new FEE');
    return {bulk, buy, fee, buyRowId, feeRowId: await rowIdOf(fee), buyDescription, feeDescription};
}

// ---------------------------------------------------------------------------
// The window
// ---------------------------------------------------------------------------

/** The role-break window is up, alone, for this case and this new row; returns its dialog. */
async function roleWindow(page: Page, kind: 'charge' | 'parent', rowRef: string): Promise<Locator> {
    const header = page.getByTestId('tx-form-role-break');
    const typeIcon =
        (await page
            .getByTestId('tx-form-type')
            .locator('img')
            .getAttribute('src')
            .catch(() => null)) ?? 'none';
    const tl12 = await page.getByTestId('tx-form-unlink-saved').count();
    await expect(header, `66 TL-15: the window tx-form-role-break does not open — today: tx-form-unlink-saved ${tl12 > 0 ? 'open' : 'closed'}, the type select shows ${typeIcon}`).toBeVisible({timeout: 8_000});
    await expect(header).toHaveAttribute('data-case', kind);
    await expect(page.getByTestId('tx-form-unlink-saved'), 'one window only: never also TL-12’s').toHaveCount(0);
    const dialog = page.getByRole('dialog').filter({has: header}).last();
    // 66 DLG-4: «The group» draws the whole group; the other end of the link carries `data-affected` and its key.
    await expect(dialog.locator(`[data-testid="tx-group-row"][data-affected="true"][data-row-key="${rowRef}"]`), `the window names ${rowRef}`).toBeVisible();
    await expect(dialog.getByTestId('confirm-modal-cancel')).toBeVisible();
    await expect(dialog.getByTestId('confirm-modal-confirm')).toBeVisible();
    return dialog;
}

/**
 * 66 DLG-2: the footer's layout against its rule. The natural widths are measured on copies of the buttons placed
 * outside the footer (absolute, hidden, `max-content`), not on the buttons, which are stretched in a column; the room is
 * the footer's inner width. Then the geometry must match: one line for `row`, a column of equal widths for `column`.
 */
async function expectFooterRule(dialog: Locator, viewport: string): Promise<'row' | 'column'> {
    const footer = dialog.getByTestId('confirm-modal-footer');
    await expect(footer).toHaveAttribute('data-layout', /^(row|column)$/);
    const read = await footer.evaluate((el) => {
        const buttons = [...el.querySelectorAll<HTMLElement>(':scope > button')];
        const host = el.parentElement ?? document.body;
        const natural = buttons.map((button) => {
            const copy = button.cloneNode(true) as HTMLElement;
            copy.removeAttribute('data-testid');
            copy.style.cssText += ';position:absolute;visibility:hidden;left:0;top:0;width:max-content;flex:none';
            host.appendChild(copy);
            const width = copy.getBoundingClientRect().width;
            copy.remove();
            return width;
        });
        const style = getComputedStyle(el);
        const room = el.clientWidth - parseFloat(style.paddingLeft) - parseFloat(style.paddingRight);
        const gap = parseFloat(style.columnGap) || 0;
        const needed = natural.reduce((sum, w) => sum + w, 0) + gap * (natural.length - 1);
        return {
            layout: el.getAttribute('data-layout'),
            expected: needed <= room + 1 ? 'row' : 'column',
            needed,
            room,
            ids: buttons.map((b) => b.getAttribute('data-testid')),
            boxes: buttons.map((b) => {
                const r = b.getBoundingClientRect();
                return {left: r.left, top: r.top, width: r.width};
            }),
        };
    });
    const dump = `${viewport}: ${JSON.stringify(read)}`;
    expect(read.ids, `three buttons in the footer: ${dump}`).toHaveLength(3);
    expect(read.layout, `the layout follows the rule (natural widths + gaps against the room): ${dump}`).toBe(read.expected);
    if (read.layout === 'row') {
        expect(read.ids, `on a row, the order of before: ${dump}`).toEqual(['tx-form-role-break-delete', 'confirm-modal-cancel', 'confirm-modal-confirm']);
        for (const box of read.boxes) expect(Math.abs(box.top - read.boxes[0].top), `one line, never a wrapped row: ${dump}`).toBeLessThan(1);
    } else {
        expect(read.ids, `in a column: Cancel, Unlink, Delete…: ${dump}`).toEqual(['confirm-modal-cancel', 'confirm-modal-confirm', 'tx-form-role-break-delete']);
        for (const box of read.boxes) {
            expect(Math.abs(box.left - read.boxes[0].left), `one column: ${dump}`).toBeLessThan(1);
            expect(Math.abs(box.width - read.boxes[0].width), `as wide as each other: ${dump}`).toBeLessThan(1);
        }
        expect(read.boxes[1].top, `one under the other: ${dump}`).toBeGreaterThan(read.boxes[0].top);
        expect(read.boxes[2].top, `one under the other: ${dump}`).toBeGreaterThan(read.boxes[1].top);
    }
    return read.layout as 'row' | 'column';
}

/** On the server: what this test created, by id. */
async function createdOnServer(page: Page, createdIds: number[]): Promise<ChargeTx[]> {
    return [...(await readByIds(page, createdIds)).values()];
}

// ---------------------------------------------------------------------------

test.describe('Bulk — a change of type that ends a link asks first (66 TL-15)', () => {
    let owned = emptyOwnedAccount();
    let brokerId: number | null = null;

    test.beforeEach(() => {
        owned = emptyOwnedAccount();
        brokerId = null;
    });

    // afterEach, not `finally`: it runs after a timeout too. Every row on the test's own broker is the test's: deleted
    // together, then the account and its brokers.
    test.afterEach(async ({page, request}) => {
        try {
            if (owned.user && brokerId !== null) {
                const left = (await readTransactions(page, {broker_id: brokerId})).map((tx) => tx.id);
                if (left.length > 0) await page.request.post(COMMIT_PATH, {data: {deletes: left}});
            }
        } finally {
            await cleanupOwnedAccount(page, request, owned);
        }
    });

    test('(a) C3: the new FEE turned into a DEPOSIT, «Delete the buy» → «Save all» saves a free DEPOSIT with no asset, and no BUY', async ({page, request}) => {
        const s = await openFundedAccount(page, request, owned, [], 'tl15r1', 'TL15');
        brokerId = s.broker.id;
        const {bulk, buy, fee, buyRowId, feeDescription} = await newBuyWithNewFee(page, s);

        const form = await openRowForm(bulk, fee);
        await expect(form.getByTestId('tx-form-description'), 'premise: the FEE’s Form').toHaveValue(feeDescription);
        await pickOption(page, form.getByTestId('tx-form-type'), 'DEPOSIT');

        const dialog = await roleWindow(page, 'charge', `op-${buyRowId}`);
        const del = dialog.getByTestId('tx-form-role-break-delete');
        await expect(del, 'its only charge under a new BUY: «Delete…» is offered').toBeVisible();
        await expect(del).toHaveAttribute('data-tone', 'danger');
        // DLG-2: the short label at 1440 px fits on one row.
        const size = page.viewportSize() ?? {width: 1280, height: 720};
        await page.setViewportSize({width: 1440, height: 900});
        try {
            await expect(dialog.getByTestId('confirm-modal-footer')).toHaveAttribute('data-layout', 'row', {timeout: 5_000});
            expect(await expectFooterRule(dialog, '1440, short label')).toBe('row');
        } finally {
            await page.setViewportSize(size);
        }
        await del.click();
        await expect(page.getByTestId('tx-form-role-break')).toBeHidden({timeout: 5_000});
        await applyForm(form);

        await expect(buy, 'the BUY left the Bulk').toHaveCount(0, {timeout: 8_000});
        await expectTopLevel(fee, 'the row that changed type');

        const {sent, createdIds} = await saveAll(bulk);
        const wire = `payload ${JSON.stringify(sent)}`;
        expect(
            (sent.creates ?? []).map((row) => row.type),
            `only the DEPOSIT is created: ${wire}`,
        ).toEqual(['DEPOSIT']);
        const created = await createdOnServer(page, createdIds);
        const dump = `created ${JSON.stringify(created)} — ${wire}`;
        expect(created, dump).toHaveLength(1);
        const [deposit] = created;
        expect({type: deposit.type, description: deposit.description, asset: deposit.asset_id ?? null, parent: deposit.parent_transaction_id ?? null}, dump).toEqual({type: 'DEPOSIT', description: feeDescription, asset: null, parent: null});
        expect(
            (await readTransactions(page, {broker_id: s.broker.id})).filter((tx) => tx.type === 'BUY'),
            'no BUY on the broker',
        ).toEqual([]);
    });

    test('(b) M6: the new BUY turned into a TAX on another day, «Unlink» → «Save all» saves both free, the FEE on the BUY’s old day', async ({page, request}) => {
        const s = await openFundedAccount(page, request, owned, [], 'tl15r2', 'TL15');
        brokerId = s.broker.id;
        const {bulk, buy, fee, feeRowId, buyDescription, feeDescription} = await newBuyWithNewFee(page, s);

        const form = await openRowForm(bulk, buy);
        await expect(form.getByTestId('tx-form-description'), 'premise: the BUY’s Form').toHaveValue(buyDescription);
        const oldDay = await form.getByTestId('tx-form-date-wrap').getByTestId('single-date-picker-root').locator('input[type="text"]').inputValue();
        expect(oldDay, 'premise: the BUY has a day').not.toBe('');
        await pickOption(page, form.getByTestId('tx-form-type'), 'TAX');

        const dialog = await roleWindow(page, 'parent', `op-${feeRowId}`);
        await expect(dialog.getByTestId('tx-form-role-break-delete'), 'every charge is new: «Delete…» is offered').toBeVisible();
        await dialog.getByTestId('confirm-modal-confirm').click();
        await expect(page.getByTestId('tx-form-role-break')).toBeHidden({timeout: 5_000});
        // The day moves in the same Apply: the freed FEE must keep the one it showed.
        const newDay = daysAgoIso(3);
        expect(newDay, 'premise: another day').not.toBe(oldDay);
        await setFormDate(form, newDay);
        await applyForm(form);
        await expectTopLevel(fee, 'the FEE freed');

        const {sent, createdIds} = await saveAll(bulk);
        const wire = `payload ${JSON.stringify(sent)}`;
        for (const row of sent.creates ?? []) {
            expect(row, `nothing is sent under a parent: ${wire}`).not.toHaveProperty('parent_ref');
            expect(row, `nothing is sent under a parent: ${wire}`).not.toHaveProperty('parent_transaction_id');
        }
        const created = await createdOnServer(page, createdIds);
        const dump = `created ${JSON.stringify(created)} — ${wire}`;
        const of = (description: string) => created.filter((tx) => tx.description === description);
        expect([of(buyDescription).length, of(feeDescription).length], dump).toEqual([1, 1]);
        const [tax, freed] = [of(buyDescription)[0], of(feeDescription)[0]];
        expect({type: tax.type, date: tax.date, parent: tax.parent_transaction_id ?? null}, dump).toEqual({type: 'TAX', date: newDay, parent: null});
        expect({type: freed.type, broker_id: freed.broker_id, asset_id: freed.asset_id, date: freed.date, parent: freed.parent_transaction_id ?? null}, `the FEE keeps the broker, asset and day the BUY had: ${dump}`).toEqual({
            type: 'FEE',
            broker_id: s.broker.id,
            asset_id: s.assetId,
            date: oldDay,
            parent: null,
        });
    });

    test('(c) at 375 px: the FEE turned into a BUY under the new BUY — three buttons on screen, «Delete the buy row N», no sideways scroll; Cancel keeps the FEE', async ({page, request}) => {
        const s = await openFundedAccount(page, request, owned, [], 'tl15r3', 'TL15');
        brokerId = s.broker.id;
        const {bulk, fee, buyRowId, feeDescription} = await newBuyWithNewFee(page, s);

        const form = await openRowForm(bulk, fee);
        await expect(form.getByTestId('tx-form-description'), 'premise: the FEE’s Form').toHaveValue(feeDescription);
        await pickOption(page, form.getByTestId('tx-form-type'), 'BUY');
        const dialog = await roleWindow(page, 'charge', `op-${buyRowId}`);

        const before = page.viewportSize() ?? {width: 1280, height: 720};
        // DLG-2: the long label at 1440 px — a row or a column, as the rule says, never a wrapped row.
        await page.setViewportSize({width: 1440, height: 900});
        await expectFooterRule(dialog, '1440, long label');
        // The focus on «Unlink», then the phone: the footer turns into a column and the focus stays where it was.
        await dialog.getByTestId('confirm-modal-confirm').focus();
        await page.setViewportSize({width: 375, height: 812});
        try {
            await expect(dialog.getByTestId('confirm-modal-footer')).toHaveAttribute('data-layout', 'column', {timeout: 5_000});
            expect(await expectFooterRule(dialog, '375, long label')).toBe('column');
            await expect(dialog.getByTestId('confirm-modal-confirm'), 'the focus stays on «Unlink» across the reorder').toBeFocused();
            const buttons = [dialog.getByTestId('confirm-modal-cancel'), dialog.getByTestId('confirm-modal-confirm'), dialog.getByTestId('tx-form-role-break-delete')];
            for (const button of buttons) {
                await expect(button).toBeVisible({timeout: 5_000});
                const box = await button.boundingBox();
                expect(box, 'the button has a box').not.toBeNull();
                expect(box!.x, 'the button starts on screen').toBeGreaterThanOrEqual(0);
                expect(box!.x + box!.width, 'the button ends on screen').toBeLessThanOrEqual(375 + 1);
            }
            const whole = await measureSidewaysOverflow(page);
            expect(whole.over, `the page scrolls sideways: ${JSON.stringify(whole)}`).toBeLessThanOrEqual(1);
            const panel = await measureSidewaysOverflow(page, '[role="dialog"]:has([data-testid="tx-form-role-break"]) .modal-content');
            expect(panel.over, `the window scrolls sideways: ${JSON.stringify(panel)}`).toBeLessThanOrEqual(1);
        } finally {
            await page.setViewportSize(before);
        }

        await dialog.getByTestId('confirm-modal-cancel').click();
        await expect(page.getByTestId('tx-form-role-break')).toBeHidden({timeout: 5_000});
        await expect(form.getByTestId('tx-form-type').locator('img'), 'the type is FEE again').toHaveAttribute('src', /\/fee\.png$/);
    });

    test('(d) FIX-1: «Delete the buy» shows the BUY going in the Bulk while the Form is open; the Form cancelled → the BUY is back, the FEE under it, nothing sent', async ({page, request}) => {
        const s = await openFundedAccount(page, request, owned, [], 'fix1d', 'FIX1');
        brokerId = s.broker.id;
        const {bulk, fee, buyRowId, buyDescription, feeDescription} = await newBuyWithNewFee(page, s);
        // From here on nothing may reach the server's commit: the preview changes no operation of the Bulk.
        const commits: string[] = [];
        page.on('request', (req) => {
            if (req.url().includes('/transactions/commit') && req.method() === 'POST') commits.push(req.postData() ?? '');
        });
        // The BUY by its row id, whatever its status: `newRow()` filters on data-status="new", which the preview changes.
        const buyStatus = bulk.getByTestId('tx-bulk-body').locator(`tr[data-row-id="${buyRowId}"]`).getByTestId('tx-bulk-row-status');
        await expect(buyStatus, 'premise: the BUY is a new row of the Bulk').toHaveAttribute('data-status', 'new');

        const form = await openRowForm(bulk, fee);
        await expect(form.getByTestId('tx-form-description'), 'premise: the FEE’s Form').toHaveValue(feeDescription);
        await pickOption(page, form.getByTestId('tx-form-type'), 'DEPOSIT');
        const dialog = await roleWindow(page, 'charge', `op-${buyRowId}`);
        const del = dialog.getByTestId('tx-form-role-break-delete');
        await expect(del, 'its only charge under a new BUY: «Delete…» is offered').toBeVisible();
        await del.click();
        await expect(page.getByTestId('tx-form-role-break')).toBeHidden({timeout: 5_000});
        await expect(form, 'the Form is still open: no «Apply» yet').toBeVisible();

        await expect(buyStatus, '66 FIX-1: after «Delete…», with the Form still open, the Bulk does not show the BUY going (data-status)').toHaveAttribute('data-status', 'delete', {timeout: 8_000});

        // The Form cancelled: it changed the type, so it asks before discarding (always, after «Delete…»).
        await form.getByTestId('tx-form-cancel').click();
        const discard = page.getByTestId('confirm-modal-confirm');
        await expect(discard, 'the Form asks before discarding its changes').toBeVisible({timeout: 5_000});
        await discard.click();
        await expect(form).toBeHidden({timeout: 8_000});

        await expect(buyStatus, 'the Form discarded: the BUY is a new row again').toHaveAttribute('data-status', 'new', {timeout: 8_000});
        await expect(newRow(bulk, buyDescription), 'the BUY is back, once').toHaveCount(1);
        await expectUnder(fee, buyRowId, 'the FEE, still under the BUY');
        await waitForSettled(bulk.getByTestId('tx-bulk-modal-root'), 20_000);
        expect(commits, 'the preview sent no commit').toEqual([]);
    });
});
