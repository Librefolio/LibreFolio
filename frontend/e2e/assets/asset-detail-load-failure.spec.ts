/**
 * Asset detail: the prices of the chart just asked cannot be read — E2E.
 *
 * The reader changes the currency or the period and the server answers the prices with an error. The chart before must
 * not stay on screen as if it were the one asked: no dollar price under a euro label, no line of another period. The page
 * says the prices could not be read, and shows them again as soon as the server answers.
 *
 * What says it. The page's error banner, asserted by its test id and never by its sentence, and the chart card, which
 * publishes `data-series-state`: `ready` with points on screen, `error` when there are none.
 *
 * When the page already holds a part of the period asked, that part stays on screen, under the same banner.
 *
 * Data. Each test creates a USD asset of its own, without a provider, and deletes it afterwards. «1M» shares no day with the
 * first period, so nothing of it is held; «6M» holds the first period wholly.
 * The euro is offered, and the conversion works, through the EUR-USD route and rates of the mock data; the rates are only
 * read. The error is given in the browser, on `POST /assets/prices/query` alone: nothing fails in the shared backend.
 */
import {expect, test, type Page} from '../fixtures/playwright';
import {waitForChart, waitForSettled} from '../fixtures/app-events';
import {login} from '../fixtures/auth-helpers';
import {daysAgoIso} from '../fixtures/dates';
import {optionsClosed} from '../fixtures/probe';
import {TEST_USER} from '../fixtures/test-users';
import {createOwnedAsset, deleteOwned, type Owned} from './asset-events-owned';
import {goToAssetDetailPage} from './assets-helpers';

/** Ended well before today: no live quote runs on it. It shares no day with «1M» and lies wholly inside «6M». */
const FIRST_PERIOD = {start: daysAgoIso(90), end: daysAgoIso(60)};
const CLOSES = [
    {date: daysAgoIso(85), close: 10},
    {date: daysAgoIso(65), close: 11},
    {date: daysAgoIso(20), close: 20},
    {date: daysAgoIso(5), close: 21},
];

const banner = (page: Page) => page.getByTestId('asset-detail-error-banner');
const chartCard = (page: Page) => page.getByTestId('asset-detail-chart');
const price = (page: Page) => page.getByTestId('asset-detail-live-price');
const priceCurrency = (page: Page) => page.getByTestId('asset-price-summary-currency');

/** Answers the price requests with an error while `failing` is true, and counts those it refused. */
async function routePriceFailure(page: Page): Promise<{failing: boolean; refused: number}> {
    const server = {failing: false, refused: 0};
    await page.route(
        (url) => url.pathname === '/api/v1/assets/prices/query',
        async (route) => {
            if (!server.failing) {
                await route.fallback();
                return;
            }
            server.refused += 1;
            await route.fulfill({status: 500, json: {detail: 'the prices cannot be read'}});
        },
    );
    return server;
}

/** The chart and the header hold no price, and the page says so. */
async function expectNoPriceLeft(page: Page): Promise<void> {
    await expect(banner(page), 'the page says the prices could not be read').toBeVisible({timeout: 15_000});
    await expect(chartCard(page)).toHaveAttribute('data-series-state', 'error', {timeout: 15_000});
    await expect(chartCard(page).locator('[data-chart-ready]'), 'no line is drawn').toHaveCount(0);
    await expect(price(page), 'the header shows no price').toHaveCount(0);
    await expect(priceCurrency(page)).toHaveCount(0);
}

/** The chart is drawn, the header shows a price in `currency`, and the page has nothing to say. */
async function expectChart(page: Page, currency: string): Promise<void> {
    await expect(chartCard(page)).toHaveAttribute('data-series-state', 'ready', {timeout: 15_000});
    await waitForChart(chartCard(page));
    await expect(price(page)).toBeVisible();
    await expect(priceCurrency(page)).toHaveText(currency);
    await expect(banner(page)).toHaveCount(0);
}

/** Picks `code` in the display-currency selector: the only combobox of the filter row, which is checked. */
async function chooseDisplayCurrency(page: Page, code: string): Promise<void> {
    const trigger = page.getByTestId('asset-detail-filter-bar').getByRole('combobox');
    await expect(trigger, 'the display-currency selector is the only combobox of the filter row').toHaveCount(1);
    await expect(trigger).toBeEnabled({timeout: 10_000});
    await optionsClosed(page);
    await expect(async () => {
        if ((await trigger.getAttribute('aria-expanded')) !== 'true') await trigger.press('ArrowDown');
        expect(await trigger.getAttribute('aria-expanded')).toBe('true');
    }).toPass({timeout: 5_000});
    await page.getByTestId(`search-select-option-${code}`).click();
    await expect(trigger, `the selector shows ${code}`).toContainText(code);
    await optionsClosed(page);
}

test.describe('Asset detail — the prices just asked cannot be read', () => {
    // A ceiling, never a delay: a sign-in, an asset of its own and a few round trips.
    test.describe.configure({timeout: 60_000});

    let owned: Owned;

    test.beforeEach(async ({page}) => {
        owned = {assetIds: [], brokerIds: []};
        await login(page, TEST_USER);
    });

    test.afterEach(async ({page}) => {
        await deleteOwned(page, owned);
    });

    /** The asset's page on the first period, in dollars, with its chart drawn. */
    async function openFirstPeriod(page: Page) {
        const asset = await createOwnedAsset(page, owned, {label: 'E2E load failure', closes: CLOSES});
        const server = await routePriceFailure(page);
        await goToAssetDetailPage(page, String(asset.id), FIRST_PERIOD);
        await expectChart(page, 'USD');
        return server;
    }

    /** Chooses a preset of the page's period and returns once it is the one on. */
    async function choosePreset(page: Page, preset: string): Promise<void> {
        const button = page.getByTestId('asset-detail-filter-bar').getByTestId(`date-preset-${preset}`);
        await button.click();
        await expect(button).toHaveAttribute('data-active', 'true');
    }

    async function refresh(page: Page): Promise<void> {
        const button = page.getByTestId('asset-detail-refresh-btn');
        await waitForSettled(button, 20_000);
        await button.click();
    }

    test('another currency: no dollar price stays under the euro, and the chart comes back in euro when the server answers', async ({page}) => {
        const server = await openFirstPeriod(page);

        server.failing = true;
        await chooseDisplayCurrency(page, 'EUR');
        await expect.poll(() => server.refused, {message: 'the prices in euro were asked, and refused'}).toBeGreaterThan(0);
        await expectNoPriceLeft(page);

        server.failing = false;
        await refresh(page);
        await expectChart(page, 'EUR');
    });

    test('another period: the line before does not stay, a failed retry keeps the page empty, and the chart comes back when the server answers', async ({page}) => {
        const server = await openFirstPeriod(page);

        server.failing = true;
        await choosePreset(page, '1m');
        await expect.poll(() => server.refused, {message: 'the prices of the last month were asked, and refused'}).toBeGreaterThan(0);
        await expectNoPriceLeft(page);

        const refused = server.refused;
        await refresh(page);
        await expect.poll(() => server.refused, {message: 'the retry was refused too'}).toBeGreaterThan(refused);
        await expectNoPriceLeft(page);

        server.failing = false;
        await refresh(page);
        await expectChart(page, 'USD');
    });

    test('a wider period: the part already held stays under the banner, and the whole chart comes when the server answers', async ({page}) => {
        const server = await openFirstPeriod(page);
        const lastOfFirstPeriod = await price(page).innerText();

        server.failing = true;
        await choosePreset(page, '6m');
        await expect.poll(() => server.refused, {message: 'the prices of the last six months were asked, and refused'}).toBeGreaterThan(0);
        await expect(banner(page), 'the page says the prices could not be read').toBeVisible({timeout: 15_000});
        await expect(chartCard(page)).toHaveAttribute('data-series-state', 'ready', {timeout: 15_000});
        await waitForChart(chartCard(page));
        await expect(price(page), 'the header still shows the last close held').toHaveText(lastOfFirstPeriod);

        server.failing = false;
        await refresh(page);
        await expect(banner(page)).toHaveCount(0);
        await expect(price(page), 'the header shows the last close of the six months').not.toHaveText(lastOfFirstPeriod, {timeout: 15_000});
        await expectChart(page, 'USD');
    });
});
