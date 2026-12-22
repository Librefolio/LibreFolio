/**
 * Empty the note and the tags of a saved transaction (1.5, FM-14).
 *
 * The defect: open a saved transaction, empty its note and its tags, save, open it again: the old ones were still there.
 * The path is the user's: the row's own edit from the Transactions page, «Apply» in the Form, «Save» in the Bulk, then the
 * same row opened again after the list has reloaded; the row is read through the API too.
 *
 * It commits, so it works on an account of its own (`fixtures/owned-pair.ts`), deleted at the end with its broker and row.
 */
import {expect, test, type Locator, type Page} from '../fixtures/playwright';
import {navigateTo} from '../fixtures/auth-helpers';
import {waitForSettled} from '../fixtures/app-events';
import {daysAgoIso} from '../fixtures/dates';
import {uniqueSuffix} from '../fixtures/unique';
import {createOwnedBroker} from '../fixtures/onboarding-accounts';
import {cleanupOwnedAccount, commitCreates, emptyOwnedAccount, openOwnedAccount, readTransactions} from '../fixtures/owned-pair';

// The account goes through the real welcome flow before the edit itself.
test.setTimeout(60_000);

const UI_TIMEOUT = 8_000;

/** Open the row's Form from the table (one selected row opens it over the Bulk), its optional section open. */
async function openForm(page: Page, txId: number): Promise<Locator> {
    const checkbox = page.getByTestId('tx-table').getByTestId(`dt-row-checkbox-tx-${txId}`);
    await expect(checkbox).toBeVisible({timeout: UI_TIMEOUT});
    // A checkbox is a toggle: read its state, and click only an unticked one.
    if ((await checkbox.getAttribute('data-state')) !== 'checked') await checkbox.click();
    await expect(checkbox).toHaveAttribute('data-state', 'checked');
    await page.getByTestId('toolbar-action-edit').click();
    const form = page.getByTestId('tx-form-modal');
    await expect(form, 'one selected row opens its Form').toBeVisible({timeout: UI_TIMEOUT});

    const toggle = form.getByTestId('tx-form-optional-toggle');
    const section = toggle.locator('..');
    if ((await section.getAttribute('open')) === null) await toggle.click();
    await expect(section).toHaveAttribute('open', '');
    return form;
}

test.describe('FM-14 — an emptied note and emptied tags stay empty', () => {
    const owned = emptyOwnedAccount();

    // afterEach rather than a `finally`: it also runs after a timeout.
    test.afterEach(async ({page, request}) => {
        await cleanupOwnedAccount(page, request, owned);
    });

    test('empty both, save, open the transaction again', async ({page, request}, testInfo) => {
        const tag = `tcn_${testInfo.project.name}`;
        await openOwnedAccount(page, request, owned, tag);
        const broker = await createOwnedBroker(page, `${tag}-cash`, owned.brokerIds);
        const note = `E2E-clear-note-${uniqueSuffix()}`;
        const [txId] = await commitCreates(page, [{broker_id: broker.id, type: 'DEPOSIT', date: daysAgoIso(5), cash: {code: 'EUR', amount: '12.50'}, description: note, tags: ['alpha', 'beta']}], 'commit the DEPOSIT to edit');

        await navigateTo(page, `/transactions?id_min=${txId}&id_max=${txId}`);
        await waitForSettled(page.getByTestId('transactions-page'), 20_000);

        const form = await openForm(page, txId);
        const description = form.getByTestId('tx-form-description');
        await expect(description, 'premise: the saved note is in the Form').toHaveValue(note);
        const chips = form.locator('[data-testid^="tag-chip-"]:not([data-testid^="tag-chip-remove-"])');
        await expect(chips, 'premise: the saved tags are in the Form').toHaveCount(2);

        await description.fill('');
        const tagField = form.getByTestId('tag-input-field');
        await tagField.focus();
        for (const left of [1, 0]) {
            await tagField.press('Backspace');
            await expect(chips).toHaveCount(left);
        }
        await form.getByTestId('tx-form-save').click();
        await expect(form).toBeHidden({timeout: UI_TIMEOUT});

        const save = page.getByTestId('tx-bulk-commit');
        await expect(save, 'an emptied note is a change to save').toBeEnabled({timeout: UI_TIMEOUT});
        // The wait is set up before the click, on the response: the row is read only once the commit has landed.
        const answered = page.waitForResponse((res) => res.url().includes('/transactions/commit') && res.request().method() === 'POST');
        await save.click();
        const answer = (await (await answered).json()) as {committed: boolean; issues?: unknown[]};
        expect(answer.committed, `the commit is accepted: ${JSON.stringify(answer.issues ?? [])}`).toBe(true);
        await expect(page.getByTestId('tx-bulk-modal')).toBeHidden({timeout: UI_TIMEOUT});

        const saved = (await readTransactions(page, {broker_id: broker.id})).find((tx) => tx.id === txId);
        expect(saved?.description ?? null, 'the stored note').toBeNull();
        expect(saved?.tags ?? [], 'the stored tags').toEqual([]);

        await waitForSettled(page.getByTestId('transactions-page'), 20_000);
        const again = await openForm(page, txId);
        await expect(again.getByTestId('tx-form-description'), 'opened again: no note').toHaveValue('');
        await expect(again.locator('[data-testid^="tag-chip-"]')).toHaveCount(0);
    });
});
