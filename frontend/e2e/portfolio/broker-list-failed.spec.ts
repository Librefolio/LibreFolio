/**
 * A Broker list that could not be read is said on screen, with «Retry» (BRK-2).
 *
 * `ensureBrokersLoaded()` resolves also when its request fails, so every screen drew an empty list: the Dashboard and the
 * Brokers page showed an empty account. Each screen now shows one notice (`broker-list-failed`): in place of the
 * contents on the Dashboard and the Brokers page, above the rows on Transactions, above the broker reports on Files.
 *
 * Only the list request is answered here, with a 500: `GET /api/v1/brokers`, matched by its exact path. The route is set
 * after the sign-in and before the page is loaded anew, so the app starts with nothing held. Every other request reaches
 * the real server. Nothing is written.
 *
 * The other places of the lot (form, bulk editor, import wizard, Risk picker) are component tests.
 *
 * Registered as `./dev.py test front-portfolio broker-list-failed`.
 */
import {expect, test, type Page} from '../fixtures/playwright';
import {login} from '../fixtures/auth-helpers';
import {TEST_USER} from '../fixtures/test-users';

const LIST_PATH = '/api/v1/brokers';

/** Answers every read of the Broker list with a 500, until the returned function is called. */
async function failBrokerList(page: Page): Promise<() => void> {
    let failing = true;
    await page.route(
        (url) => url.pathname === LIST_PATH,
        async (route) => {
            if (failing && route.request().method() === 'GET') {
                await route.fulfill({status: 500, contentType: 'application/json', body: JSON.stringify({detail: 'E2E broker list unavailable'})});
                return;
            }
            await route.fallback();
        },
    );
    return () => {
        failing = false;
    };
}

const notice = (page: Page) => page.getByTestId('broker-list-failed');

/** Presses «Retry» with the server back, and waits for the notice to go. */
async function retry(page: Page, restore: () => void): Promise<void> {
    restore();
    await notice(page).getByTestId('broker-list-retry').click();
    await expect(notice(page)).toHaveCount(0, {timeout: 10_000});
}

test.describe('the Broker list could not be read', () => {
    test.beforeEach(async ({page}) => {
        await login(page, TEST_USER);
    });

    test('Dashboard: the notice stands in place of the contents, and «Retry» brings them back', async ({page}) => {
        const restore = await failBrokerList(page);
        await page.goto('/dashboard');

        await expect(notice(page)).toHaveAttribute('data-layout', 'box', {timeout: 15_000});
        await expect(page.getByTestId('dashboard-controls')).toHaveCount(0);
        await expect(page.getByTestId('dashboard-page')).toHaveAttribute('data-busy', 'false');

        await retry(page, restore);
        await expect(page.getByTestId('dashboard-controls')).toBeVisible({timeout: 15_000});
    });

    test('Brokers: the notice stands in place of the cards, with no «Add broker» until the list is read', async ({page}) => {
        const restore = await failBrokerList(page);
        await page.goto('/brokers');

        await expect(notice(page)).toHaveAttribute('data-layout', 'box', {timeout: 15_000});
        await expect(page.getByTestId('broker-page-views')).toHaveCount(0);
        await expect(page.getByTestId('add-broker-button')).toHaveCount(0);

        await retry(page, restore);
        await expect(page.getByTestId('add-broker-button')).toBeVisible({timeout: 15_000});
    });

    test('Transactions: the rows stay, and the notice says they may be incomplete', async ({page}) => {
        const restore = await failBrokerList(page);
        await page.goto('/transactions');

        await expect(notice(page)).toHaveAttribute('data-incomplete', 'true', {timeout: 15_000});
        await expect(page.getByTestId('tx-list')).toBeVisible();

        await retry(page, restore);
    });

    test('Files, broker reports: «Retry» brings back the «Upload» button', async ({page}) => {
        const restore = await failBrokerList(page);
        await page.goto('/files?tab=brim');

        await expect(notice(page)).toBeVisible({timeout: 15_000});
        await expect(page.getByTestId('upload-button')).toHaveCount(0);

        await retry(page, restore);
        await expect(page.getByTestId('upload-button')).toBeVisible({timeout: 15_000});
    });
});
