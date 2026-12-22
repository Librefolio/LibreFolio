/**
 * The icons come from the instance (release 1.5, privacy): the API serves an icon kept on another site as an address of
 * its own, so a page that only shows things asks no other site for an image.
 *
 * In test mode the backend fetches nothing: it draws a plain square for every address, and none for a name ending in
 * `.invalid`, which is how a test gets an icon that cannot be read. The browser may then be sent to that address, which
 * never resolves: such a request leaves no machine, and is the only one to another origin these pages may make.
 */
import {waitForSettled} from '../fixtures/app-events';
import {login} from '../fixtures/auth-helpers';
import {expect, test, type Page} from '../fixtures/playwright';
import {TEST_USER} from '../fixtures/test-users';
import {uniqueSuffix} from '../fixtures/unique';

const API = '/api/v1';
const ICONS_PATH = `${API}/icons/`;

// Every record is the test's own and deleted after it, and the image log is the page's own.
test.describe.configure({mode: 'parallel'});

interface Owned {
    brokerIds: number[];
    assetIds: number[];
}

async function createBroker(page: Page, owned: Owned, name: string, iconFields: {icon_url?: string; portal_url?: string}): Promise<number> {
    const response = await page.request.post(`${API}/brokers`, {data: [{name, opened_at: '2020-01-01', ...iconFields}]});
    const created = ((await response.json()) as {results: Array<{broker_id: number | null; name: string; success: boolean}>}).results.find((item) => item.name === name);
    if (!created?.success || typeof created.broker_id !== 'number') throw new Error(`Broker creation failed: ${await response.text()}`);
    owned.brokerIds.push(created.broker_id);
    return created.broker_id;
}

async function createAsset(page: Page, owned: Owned, name: string, iconUrl: string): Promise<number> {
    const response = await page.request.post(`${API}/assets`, {data: [{display_name: name, currency: 'EUR', asset_type: 'STOCK', icon_url: iconUrl}]});
    const created = ((await response.json()) as {results: Array<{asset_id: number | null; display_name: string; success: boolean}>}).results.find((item) => item.display_name === name);
    if (!created?.success || typeof created.asset_id !== 'number') throw new Error(`Asset creation failed: ${await response.text()}`);
    owned.assetIds.push(created.asset_id);
    return created.asset_id;
}

/** The page has its data, and every image it asked for has loaded or failed. */
async function settled(page: Page, pageTestId: string): Promise<void> {
    await expect(page.getByTestId(pageTestId)).toBeVisible({timeout: 15_000});
    await waitForSettled(page, 30_000);
    await page.waitForFunction(() => Array.from(document.images).every((image) => image.complete || image.loading === 'lazy'), undefined, {timeout: 15_000});
}

async function openBrokers(page: Page): Promise<void> {
    await page.goto('/brokers');
    await expect(page.getByTestId('brokers-page')).toHaveAttribute('data-busy', 'false', {timeout: 30_000});
}

test.describe('Icons come from the instance', () => {
    const owned: Owned = {brokerIds: [], assetIds: []};

    test.afterEach(async ({page}) => {
        for (const id of owned.assetIds.splice(0)) await page.request.delete(`${API}/assets?asset_ids=${id}`);
        for (const id of owned.brokerIds.splice(0)) await page.request.delete(`${API}/brokers?ids=${id}&force=true`);
    });

    test('a signed icon draws and its form shows the address it stands for; one that cannot be read gives way to the briefcase', async ({page}) => {
        await login(page, TEST_USER);
        const suffix = uniqueSuffix();
        const address = `https://icons.example.com/${suffix}.png`;
        const withIcon = await createBroker(page, owned, `Instance icon ${suffix}`, {icon_url: address});
        const unreadable = await createBroker(page, owned, `Unreadable icon ${suffix}`, {portal_url: `https://portal-${suffix}.invalid`});

        await openBrokers(page);

        const image = page.getByTestId(`broker-card-${withIcon}`).getByTestId('broker-icon-img');
        await expect(image).toHaveAttribute('src', new RegExp(`^${ICONS_PATH}`));
        await expect.poll(() => image.evaluate((element: HTMLImageElement) => element.naturalWidth), {message: 'the signed address is answered with a picture'}).toBeGreaterThan(0);

        const card = page.getByTestId(`broker-card-${unreadable}`);
        await expect(card.getByTestId('broker-icon-img'), 'every address of the chain has failed').toHaveCount(0, {timeout: 15_000});
        await expect(card.getByTestId('broker-icon-fallback')).toBeVisible();

        await page.getByTestId(`broker-edit-${withIcon}`).click();
        await expect(page.getByTestId('broker-icon-address')).toHaveAttribute('title', address);
    });

    test('pages that only show things ask no other site for an image', async ({page, baseURL}) => {
        const ownOrigin = new URL(baseURL!).origin;
        const elsewhere: string[] = [];
        let instanceIcons = 0;
        page.on('request', (request) => {
            if (request.resourceType() !== 'image') return;
            const url = new URL(request.url());
            if (url.protocol === 'data:' || url.protocol === 'blob:') return;
            if (url.origin === ownOrigin) {
                if (url.pathname.startsWith(ICONS_PATH)) instanceIcons += 1;
            } else if (!url.hostname.endsWith('.invalid')) {
                elsewhere.push(request.url());
            }
        });
        await login(page, TEST_USER);
        const suffix = uniqueSuffix();
        const brokerId = await createBroker(page, owned, `Quiet broker ${suffix}`, {icon_url: `https://icons.example.com/broker-${suffix}.png`, portal_url: 'https://portal.example.com'});
        const assetId = await createAsset(page, owned, `Quiet asset ${suffix}`, `https://icons.example.com/asset-${suffix}.png`);

        await page.goto('/dashboard');
        await settled(page, 'dashboard-page');
        await openBrokers(page);
        await settled(page, 'brokers-page');

        await page.getByTestId(`broker-edit-${brokerId}`).click();
        await settled(page, 'broker-modal');
        await page.getByTestId('broker-modal-close').click();

        await page.goto('/assets');
        await settled(page, 'assets-page');
        await page.goto('/fx');
        await settled(page, 'fx-page');

        await page.goto(`/assets/${assetId}`);
        await settled(page, 'asset-detail-page');
        await page.getByTestId('asset-detail-edit-btn').click();
        await settled(page, 'asset-modal');

        await page.goto('/transactions');
        await settled(page, 'transactions-page');
        await page.getByTestId('tx-import-button').click();
        await waitForSettled(page.getByTestId('import-wizard-step1'), 15_000);
        await settled(page, 'import-wizard-step1');

        expect(instanceIcons, 'premise: these pages do show icons of the instance').toBeGreaterThan(0);
        expect(elsewhere, 'an image asked of another site').toEqual([]);
    });
});
